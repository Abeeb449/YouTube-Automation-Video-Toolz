"""Turn a scene's visual spec into a normalised silent H.264 clip of an exact length.

Every clip shares resolution, fps, pixel format and encoder settings so the final
video can be joined with a lossless concat (fast even for 15-minute videos).

Visual spec forms (string or mapping):

  assets/photo.jpg                 image with a slow Ken Burns move
  assets/clip.mp4                  video, trimmed/looped to fit
  https://…/file.jpg|mp4           downloaded once, then as above
  "#112233"                        solid colour
  pexels:city at night             stock VIDEO search (Pexels / Pixabay)
  pexels-photo:mountain lake       stock PHOTO search
  remotion:TitleCard               Remotion template (props via mapping form)
  blender:intro                    procedural Blender 3D template

  {image: x.jpg, zoom: in|out|left|right|none, fit: cover|contain}
  {video: x.mp4, start: 12.5, speed: 1.0, fit: cover|contain}
  {color: "#000", text: "Chapter 1", subtext: "The beginning"}
  {stock: "ocean waves", type: video|photo}
  {remotion: BulletList, props: {title: "...", items: [...]}}
  {blender: intro, props: {text: "MY CHANNEL"}}   or   {blender: scenes/logo.blend}
"""
from __future__ import annotations

import json
import re
import os
import shutil
import threading
from pathlib import Path
from typing import Any

from .stock import download, fetch_stock
from .utils import REPO_ROOT, YtautoError, file_fingerprint, find_font, log, run, stable_hash, warn, which

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
ZOOMS = ["in", "out", "left", "right"]

_heavy = threading.Semaphore(1)  # Remotion/Blender already use all cores; run them one at a time


def normalize_spec(spec: Any) -> dict:
    if isinstance(spec, dict):
        spec = dict(spec)
        if "pexels" in spec:
            spec["stock"] = spec.pop("pexels")
        return spec
    if not isinstance(spec, str):
        raise YtautoError(f"Unsupported visual: {spec!r}")
    s = spec.strip()
    low = s.lower()
    if low.startswith("#"):
        return {"color": s}
    for prefix, out in (("pexels-photo:", {"type": "photo"}), ("photo:", {"type": "photo"}),
                        ("pexels:", {"type": "video"}), ("stock:", {"type": "video"})):
        if low.startswith(prefix):
            return {"stock": s[len(prefix):].strip(), **out}
    if low.startswith("remotion:"):
        return {"remotion": s.split(":", 1)[1].strip()}
    if low.startswith("blender:"):
        return {"blender": s.split(":", 1)[1].strip()}
    if low.startswith(("http://", "https://")):
        return {"url": s}
    ext = Path(s).suffix.lower()
    if ext in IMAGE_EXT:
        return {"image": s}
    if ext in VIDEO_EXT:
        return {"video": s}
    raise YtautoError(f"Can't tell what kind of visual {spec!r} is (use a mapping like {{image: ...}})")


_remotion_fp: str | None = None


def remotion_fingerprint() -> str:
    """Hash of the Remotion template sources, so editing a template re-renders its clips."""
    global _remotion_fp
    if _remotion_fp is None:
        import hashlib
        h = hashlib.sha256()
        for d in (REPO_ROOT / "remotion" / "src", Path(os.environ.get("YTAUTO_REMOTION_DIR", "/nonexistent")) / "src"):
            if d.exists():
                for f in sorted(d.rglob("*")):
                    if f.is_file():
                        h.update(f.read_bytes())
                break
        _remotion_fp = h.hexdigest()[:12]
    return _remotion_fp


def sprite_stamp(spec: dict) -> str:
    """The 3D animal pictures a clip draws, by what is in them. A set that is rendered again (a model was fixed)
    gives the clip a new name, so a clip made with the earlier pictures is never taken from the cache."""
    names = set(re.findall(r'"(?:creature|key)": "([A-Za-z0-9_-]+)"', json.dumps(spec.get("props") or {})))
    root = REPO_ROOT / "remotion" / "public" / "sprites"
    parts = []
    for name in sorted(names):
        folder = root / name
        if not folder.is_dir():
            continue
        for view in sorted(x for x in folder.iterdir() if x.is_dir() and not x.name.endswith(".tmp")):
            files = sorted(view.glob("*.webp"))
            parts.append((name, view.name, len(files), sum(f.stat().st_size for f in files)))
    return stable_hash(parts) if parts else ""


class ClipRenderer:
    def __init__(self, project):
        self.p = project
        st = project.settings
        self.W, self.H, self.fps = int(st["width"]), int(st["height"]), int(st["fps"])
        self.cache = project.cache_dir
        self.clip_dir = self.cache / "clips"
        self.clip_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ encoding
    def enc_args(self) -> list[str]:
        st = self.p.settings
        tune = ["-tune", st["tune"]] if st.get("tune") else []
        return ["-c:v", "libx264", "-preset", st["preset"], "-crf", str(st["crf"]), *tune, "-pix_fmt", "yuv420p",
                "-r", str(self.fps), "-g", str(self.fps * 2), "-video_track_timescale", "90000",
                "-movflags", "+faststart", "-an"]

    def frames(self, duration: float) -> int:
        return max(1, round(duration * self.fps))

    def _fade(self, duration: float, fade_in: bool, fade_out: bool) -> str:
        st = self.p.settings
        if st.get("transition", "fade") != "fade":
            return ""
        fd = min(float(st["fade_duration"]), duration / 3)
        parts = []
        if fade_in:
            parts.append(f"fade=t=in:st=0:d={fd:.3f}")
        if fade_out:
            parts.append(f"fade=t=out:st={duration - fd:.3f}:d={fd:.3f}")
        return ("," + ",".join(parts)) if parts else ""

    def _fit(self, fit: str) -> str:
        W, H = self.W, self.H
        if fit == "contain":
            return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                    f"boxblur=30:3,eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                    f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
        return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"

    # ------------------------------------------------------------------ public
    def render(self, spec: Any, duration: float, seq: int, fade_in: bool, fade_out: bool) -> Path:
        """Render one clip; the credits of any stock photos/clips in it are kept next to the cached clip."""
        from . import stock
        with stock.track() as ids:
            out = self._render(spec, duration, seq, fade_in, fade_out, ids)
        return out

    def _render(self, spec: Any, duration: float, seq: int, fade_in: bool, fade_out: bool, ids: list) -> Path:
        from . import stock
        spec = self._settle(spec, seq)
        fingerprint = None
        for k in ("image", "video"):
            if k in spec:
                fingerprint = file_fingerprint(Path(spec[k]))
        if "remotion" in spec:
            fingerprint = (fingerprint, remotion_fingerprint(), sprite_stamp(spec))
            if spec.get("remotion") == "Shot3D":
                from . import stage3d
                fingerprint = (*fingerprint, stage3d.stamp(spec))
        elif "blender" in spec:
            fingerprint = (fingerprint, file_fingerprint(REPO_ROOT / "blender" / "render.py"))
        key = stable_hash("clip-v4", spec, fingerprint, round(duration, 3), self.W, self.H, self.fps,
                          self.p.settings["crf"], self.p.settings["preset"], self.p.settings["transition"],
                          self.p.settings["fade_duration"], fade_in, fade_out, seq % len(ZOOMS),
                          self.p.settings.get("theme"))
        out = self.clip_dir / f"clip_{key}.mp4"
        side = out.with_suffix(".credits.json")
        stock_inside = "remotion" in spec and re.search(r'"(?:stock|photo|pexels-photo|pexels|pixabay):',
                                                         json.dumps(spec.get("props") or {}))
        if out.exists() and out.stat().st_size > 0:
            if side.exists():
                stock.register(json.loads(side.read_text()))
                return out
            if not stock_inside:   # older cached clip without stock photos inside: nothing to credit
                return out
            # older cached clip with stock photos but no credit record: render once more to record its credits
        tmp = out.with_suffix(".tmp.mp4")
        if "image" in spec:
            self._image(spec, duration, seq, tmp, fade_in, fade_out)
        elif "video" in spec:
            self._video(spec, duration, tmp, fade_in, fade_out)
        elif "remotion" in spec:
            with _heavy:
                self._remotion(spec, duration, tmp, fade_in, fade_out)
        elif "blender" in spec:
            with _heavy:
                self._blender(spec, duration, tmp, fade_in, fade_out)
        elif "color" in spec or "text" in spec:
            self._color(spec, duration, tmp, fade_in, fade_out)
        else:
            raise YtautoError(f"Unknown visual spec {spec}")
        tmp.rename(out)
        side.write_text(json.dumps(stock.records_for(ids)))
        return out

    # ------------------------------------------------------------------ which visual is actually shown
    def _rdir(self) -> Path:
        rdir = REPO_ROOT / "remotion"
        if not (rdir / "node_modules").exists() and os.environ.get("YTAUTO_REMOTION_DIR"):
            rdir = Path(os.environ["YTAUTO_REMOTION_DIR"])
        return rdir

    def _settle(self, spec: Any, seq: int) -> dict:
        """Walk a visual's fallback chain to the first one whose material is really there: a stock clip that
        passed the check, else (say) a photo, else a clip of the other kind, else the drawn/3D shot. Any mix of
        stock video, photo templates and drawn scenes can follow one another as fallbacks."""
        spec = self._resolve_sources(normalize_spec(spec), seq)
        fb = spec.get("fallback_visual") if isinstance(spec, dict) else None
        if isinstance(spec, dict) and "remotion" in spec and isinstance(fb, (dict, str)) and re.search(
                r'"(?:stock|photo|pexels-photo|pexels|pixabay):', json.dumps(spec.get("props") or {})):
            try:
                self._stage_assets(spec.get("props") or {}, self._rdir())
            except YtautoError as exc:
                warn(f"{spec['remotion']}: {str(exc)[:200]}. Using the fallback visual instead.")
                return self._settle(fb, seq)
        return spec

    # ------------------------------------------------------------------ collecting b-roll before the edit
    def collect(self, spec: Any, seq: int) -> None:
        """Find, check and download every stock photo/clip this visual needs, exactly as the render will ask for it
        (same search, same checks, same fallbacks), without rendering anything. The answers are remembered, so the
        render uses these very files."""
        from . import stock
        with stock.track():
            self._settle(spec, seq)

    # ------------------------------------------------------------------ sources
    def _resolve_sources(self, spec: dict, seq: int) -> dict:
        spec = dict(spec)
        if "url" in spec:
            url = spec.pop("url")
            ext = Path(url.split("?")[0]).suffix.lower() or ".bin"
            local = download(url, self.cache / "downloads" / f"{stable_hash(url)}{ext}")
            spec["image" if ext in IMAGE_EXT else "video"] = str(local)
        if "model" in spec:
            # a 3D model of the subject (free-licence library or the creator's own file) → the 3D shot that shows it
            from .models3d import model_shot
            try:
                shot = model_shot(spec, self.p, seq)
                if isinstance(spec.get("fallback_visual"), (dict, str)):
                    shot["fallback_visual"] = spec["fallback_visual"]
                return shot
            except Exception as exc:  # noqa: BLE001
                fb = spec.get("fallback_visual")
                if isinstance(fb, (dict, str)):
                    warn(f"3D model '{spec['model']}': {str(exc)[:220]}. Using the fallback visual instead.")
                    return self._resolve_sources(normalize_spec(fb), seq)
                raise YtautoError(f"3D model '{spec['model']}': {exc}") from exc
        if "stock" in spec:
            query = spec.pop("stock")
            kind = "image" if spec.pop("type", "video") in ("photo", "image") else "video"
            try:
                local, kind = fetch_stock(query, kind, self.cache, self.W, nth=seq, wanted=spec.pop("verify", None))
                spec[kind] = str(local)
            except Exception as exc:  # noqa: BLE001
                fb = spec.get("fallback_visual")
                if isinstance(fb, (dict, str)):
                    warn(f"Stock '{query}': {exc}. Using the fallback visual instead.")
                    return self._resolve_sources(normalize_spec(fb), seq)
                warn(f"Stock '{query}': {exc}. Using a text card instead.")
                spec = {"color": self.p.settings["default_visual"].get("color", "#0f172a"), "text": query.title()}
        for k in ("image", "video"):
            if k in spec:
                path = self.p.resolve(spec[k])
                if not path.exists():
                    raise YtautoError(f"Visual file not found: {path}")
                from .stock import register_file
                register_file(path)      # credited in the description when its licence record is beside it
                spec[k] = str(path)
        return spec

    # ------------------------------------------------------------------ kinds
    def _image(self, spec, duration, seq, out, fade_in, fade_out):
        W, H, fps = self.W, self.H, self.fps
        n = self.frames(duration)
        zoom = spec.get("zoom") or ZOOMS[seq % len(ZOOMS)]
        amount = float(spec.get("zoom_amount", 0.12))
        # Pre-scale to 2x output so zoompan's integer positions don't jitter visibly.
        W2, H2 = W * 2, H * 2
        if spec.get("fit") == "contain":
            pre = f"{self._fit('contain').replace(f'{W}:{H}', f'{W2}:{H2}')}"
        else:
            pre = f"scale={W2}:{H2}:force_original_aspect_ratio=increase,crop={W2}:{H2}"
        cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
        if zoom == "out":
            z, x, y = f"{1 + amount}-{amount}*on/{n}", cx, cy
        elif zoom == "left":
            z, x, y = f"{1 + amount}", f"(iw-iw/zoom)*(1-on/{n})", cy
        elif zoom == "right":
            z, x, y = f"{1 + amount}", f"(iw-iw/zoom)*on/{n}", cy
        elif zoom == "none":
            z, x, y = "1", "0", "0"
        else:
            z, x, y = f"1+{amount}*on/{n}", cx, cy
        vf = (f"{pre},zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={fps},setsar=1,format=yuv420p"
              + self._fade(duration, fade_in, fade_out))
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(fps), "-i", spec["image"],
             "-filter_complex", vf, "-frames:v", str(n), *self.enc_args(), out])

    def _video(self, spec, duration, out, fade_in, fade_out):
        n = self.frames(duration)
        speed = float(spec.get("speed", 1.0))
        pts = f"setpts={1 / speed:.4f}*PTS," if speed != 1.0 else ""
        vf = (f"{pts}{self._fit(spec.get('fit', 'cover'))},fps={self.fps},setsar=1,format=yuv420p"
              + self._fade(duration, fade_in, fade_out))
        cmd = ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1"]
        if spec.get("start"):
            cmd += ["-ss", str(spec["start"])]
        cmd += ["-i", spec["video"], "-filter_complex", vf, "-frames:v", str(n), *self.enc_args(), out]
        run(cmd)

    def _color(self, spec, duration, out, fade_in, fade_out):
        W, H, fps = self.W, self.H, self.fps
        color = str(spec.get("color", "#0f172a")).replace("#", "0x")
        vf = "format=yuv420p"
        font = find_font(bold=True)
        txt_dir = self.cache / "text"
        txt_dir.mkdir(parents=True, exist_ok=True)

        def drawtext(text: str, size: int, y: str, color_: str) -> str:
            f = txt_dir / f"{stable_hash(text)}.txt"
            f.write_text(text, encoding="utf-8")
            fontopt = f"fontfile='{font}':" if font else ""
            return (f",drawtext={fontopt}textfile='{f}':fontsize={size}:fontcolor={color_}:"
                    f"x=(w-text_w)/2:y={y}:shadowcolor=black@0.5:shadowx=3:shadowy=3")

        s = W / 1920
        if spec.get("text"):
            vf += drawtext(str(spec["text"]), int(spec.get("size", 110) * s), "(h-text_h)/2-40*" + f"{s:.3f}",
                           spec.get("text_color", "white"))
        if spec.get("subtext"):
            vf += drawtext(str(spec["subtext"]), int(54 * s), f"(h/2)+{int(70 * s)}", spec.get("accent", "0xfacc15"))
        vf += self._fade(duration, fade_in, fade_out)
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={W}x{H}:r={fps}",
             "-vf", vf, "-frames:v", str(self.frames(duration)), *self.enc_args(), out])

    def _normalize(self, src: Path, duration: float, out: Path, fade_in: bool, fade_out: bool, pre: str = ""):
        """Re-encode an externally rendered clip to the shared format and exact length."""
        vf = (f"{pre}{self._fit('cover')},fps={self.fps},setsar=1,tpad=stop_mode=clone:stop_duration={duration:.3f},"
              f"format=yuv420p" + self._fade(duration, fade_in, fade_out))
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", vf,
             "-frames:v", str(self.frames(duration)), *self.enc_args(), out])

    def _remotion(self, spec, duration, out, fade_in, fade_out):
        # Prefer the repo's templates when their deps are installed; otherwise use the copy
        # baked into the Docker image (YTAUTO_REMOTION_DIR).
        rdir = REPO_ROOT / "remotion"
        if not (rdir / "node_modules").exists() and os.environ.get("YTAUTO_REMOTION_DIR"):
            rdir = Path(os.environ["YTAUTO_REMOTION_DIR"])
        if not (rdir / "node_modules").exists():
            raise YtautoError(f"Remotion not installed. Run: cd {rdir} && npm install")
        comp = spec["remotion"]
        try:
            props = self._stage_assets(spec.get("props") or {}, rdir)
        except YtautoError as exc:
            fb = spec.get("fallback_visual")
            if not isinstance(fb, dict) or "remotion" not in fb:
                raise
            warn(f"{comp}: {exc}. Using the fallback visual instead.")
            return self._remotion(fb, duration, out, fade_in, fade_out)
        if comp == "Shot3D":
            from . import stage3d
            props = stage3d.with_models(props)
        theme = {**(self.p.settings.get("theme") or {}), **(props.get("theme") or {})}
        # Vertical video (Shorts): the motion-graphics kit is laid out for a wide frame, so it is drawn on a square stage
        # the width of the frame and set in the middle over a blurred, darkened copy of itself (the usual Shorts look)
        stage = self.H > self.W * 1.2
        sw, sh = (self.W, self.W) if stage else (self.W, self.H)
        props.update({"durationInSeconds": duration, "width": sw, "height": sh, "fps": self.fps, "theme": theme})
        props_file = out.with_suffix(".props.json")
        props_file.write_text(json.dumps(props))
        raw = out.with_suffix(".remotion.mp4")
        # A live 3D shot needs nothing staged per clip (its models and fonts are part of the templates), so the
        # templates are packed once for the whole render instead of once for every clip.
        entry = self._bundle(rdir) if comp == "Shot3D" else "src/index.ts"
        if comp == "Shot3D":
            self._into_bundle(props, rdir, Path(entry))
        cmd = ["npx", "remotion", "render", entry, comp, str(raw), f"--props={props_file}",
               "--log=error", "--codec=h264", "--crf=10"]
        chrome = os.environ.get("YTAUTO_CHROME")
        if chrome:
            cmd.append(f"--browser-executable={chrome}")
        if os.environ.get("YTAUTO_REMOTION_CONCURRENCY"):
            cmd.append(f"--concurrency={os.environ['YTAUTO_REMOTION_CONCURRENCY']}")
        log(f"Remotion: rendering {comp} ({duration:.1f}s)")
        if comp == "Shot3D":
            # live 3D is drawn by the browser's own 3D engine; on machines without a graphics card it runs in software.
            # Which software mode works here is found out once, before the first clip (see _pick_gl); should the chosen
            # one still fail on a clip, the next one takes over.
            self._pick_gl(rdir, entry)
            modes = [os.environ["YTAUTO_GL"]] if os.environ.get("YTAUTO_GL") else list(ClipRenderer._gl_modes)
            for i, gl in enumerate(modes):
                try:
                    run([*cmd, f"--gl={gl}", "--timeout=180000"], cwd=rdir)
                    break
                except YtautoError as exc:
                    if i == len(modes) - 1:
                        fb = spec.get("fallback_visual")
                        if isinstance(fb, dict) and "remotion" in fb:     # e.g. the 3D version of a photo shot
                            warn(f"{comp}: {str(exc)[-200:]}. Using the fallback visual instead.")
                            props_file.unlink(missing_ok=True)
                            return self._remotion(fb, duration, out, fade_in, fade_out)
                        raise
                    warn(f"3D drawing mode {gl} did not work on this machine; using {modes[i + 1]} from here on")
                    ClipRenderer._gl_modes = [m for m in ClipRenderer._gl_modes if m != gl] or ["swangle"]   # not tried again
        else:
            run(cmd, cwd=rdir)
        # Remotion templates fade themselves; don't double-fade.
        pre = (f"[0:v]split[fg][bgsrc];[bgsrc]scale={self.W}:{self.H}:force_original_aspect_ratio=increase,"
               f"crop={self.W}:{self.H},gblur=sigma=40,eq=brightness=-0.18[bg];[bg][fg]overlay=0:(H-h)/2-H*0.06,"
               if stage else "")
        self._normalize(raw, duration, out, False, False, pre)
        raw.unlink(missing_ok=True)
        props_file.unlink(missing_ok=True)

    _bundle_lock = __import__("threading").Lock()
    _gl_modes = ["angle-egl", "swangle"]        # fastest first; "swangle" is the one every browser build has
    _gl_lock = __import__("threading").Lock()
    _gl_picked = False

    def _pick_gl(self, rdir: Path, entry: str) -> None:
        """Once per render: which of the browser's 3D drawing modes work on this machine. Each is asked for one small
        frame of a test shot. A faster mode is used only when its frame shows the same picture as the frame of the mode
        every machine has, so a mode that cannot start (or draws nothing) costs a few seconds here instead of minutes
        on the first clips, and never a wrong picture."""
        with ClipRenderer._gl_lock:
            if ClipRenderer._gl_picked or os.environ.get("YTAUTO_GL"):
                return
            ClipRenderer._gl_picked = True
            try:
                import subprocess

                import numpy as np
                from PIL import Image

                from . import stage3d
                work = self.cache / "glprobe"
                shutil.rmtree(work, ignore_errors=True)
                work.mkdir(parents=True)
                models = sorted(stage3d.MODEL_DIR.glob("*.glb")) if stage3d.MODEL_DIR.exists() else []
                cast = [{"id": "a", "model": models[0].stem, "length": 4, "pos": [0, -5, 0], "heading": 20}] if models else []
                props = stage3d.with_models({
                    "env": {"kind": "sea"}, "cast": cast,
                    "camera": [{"u": 0, "pos": [0, -4.4, 9], "look": [0, -5, 0], "fov": 40}],
                    "gfx": [], "durationInSeconds": 1, "width": 960, "height": 540, "fps": 30})
                pf = work / "probe.json"
                pf.write_text(json.dumps(props))
                chrome = [f"--browser-executable={os.environ['YTAUTO_CHROME']}"] if os.environ.get("YTAUTO_CHROME") else []

                def frame(gl: str):
                    png = work / f"{gl}.png"
                    r = subprocess.run(["npx", "remotion", "still", entry, "Shot3D", str(png), f"--props={pf}", "--frame=6",
                                        f"--gl={gl}", "--timeout=45000", "--log=error", *chrome],
                                       cwd=rdir, capture_output=True, text=True, timeout=110)
                    if r.returncode != 0 or not png.exists():
                        return None, " ".join(((r.stderr or "") + " " + (r.stdout or "")).split())[-200:]
                    return np.asarray(Image.open(png).convert("RGB").resize((320, 180)), dtype=np.float32), ""

                ref, why = frame("swangle")
                if ref is None or float(ref.std()) < 4.0:
                    return                      # nothing to compare with: the modes are tried clip by clip, as before
                good, said = [], []
                for gl in [m for m in ClipRenderer._gl_modes if m != "swangle"]:
                    try:
                        pic, why = frame(gl)
                    except subprocess.TimeoutExpired:
                        pic, why = None, "it did not start within 110 seconds"
                    if pic is not None and float(np.abs(pic - ref).mean()) < 9.0:
                        good.append(gl)
                    else:
                        said.append(f"{gl} cannot be used here ({why or 'its picture is not the same'})")
                ClipRenderer._gl_modes = good + ["swangle"]
                log(f"   3D drawing mode on this machine: {ClipRenderer._gl_modes[0]}" + ("; " + "; ".join(said) if said else ""))
            except Exception as exc:  # noqa: BLE001 — finding the mode must never stop a render
                warn(f"3D drawing modes not tested ({str(exc)[:120]}); they are tried clip by clip")
            finally:
                shutil.rmtree(self.cache / "glprobe", ignore_errors=True)

    def _bundle(self, rdir: Path) -> str:
        """The Remotion templates packed once (kept in the project's cache, named by what is in them)."""
        from . import stage3d
        models = sorted(stage3d.MODEL_DIR.glob("*.glb")) if stage3d.MODEL_DIR.exists() else []
        name = stable_hash("bundle-v1", remotion_fingerprint(), [(m.name, m.stat().st_size) for m in models])
        out = self.cache / "remotion-bundle" / name
        with ClipRenderer._bundle_lock:
            if not (out / "index.html").exists():
                shutil.rmtree(out.parent, ignore_errors=True)        # an older pack is of no use any more
                out.parent.mkdir(parents=True, exist_ok=True)
                log("Remotion: packing the templates once for this render")
                run(["npx", "remotion", "bundle", "src/index.ts", f"--out-dir={out}", "--log=error"], cwd=rdir)
        return str(out)

    @staticmethod
    def _into_bundle(props: Any, rdir: Path, bundle: Path) -> None:
        """A 3D shot that shows a real photo (or any other staged file) renders from the packed templates, which
        only hold what was in public/ when they were packed, often on another machine. Copy each file the shot uses
        into the pack, so it is there however the render was split."""
        names: set[str] = set()

        def walk(v: Any) -> None:
            if isinstance(v, dict):
                for x in v.values():
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)
            elif isinstance(v, str) and v.startswith("ytauto/") and ".." not in v:
                names.add(v)
        walk(props)
        for name in names:
            src, dst = rdir / "public" / name, bundle / "public" / name
            if src.is_file() and not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)

    def _publish(self, src: Path, rdir: Path) -> str:
        pub = rdir / "public" / "ytauto"
        pub.mkdir(parents=True, exist_ok=True)
        name = f"{stable_hash(file_fingerprint(src))}{src.suffix.lower()}"
        if not (pub / name).exists():
            shutil.copyfile(src, pub / name)
        return f"ytauto/{name}"

    def _cutout(self, src: Path) -> Path | None:
        """Subject cut-out (rembg) for 2.5D parallax; None when rembg isn't available."""
        out = self.cache / "cutouts" / f"{stable_hash(file_fingerprint(src))}.png"
        if out.exists():
            return out
        try:
            from rembg import remove
            from PIL import Image
        except ImportError:
            return None
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            from rembg import new_session
            sess = new_session(os.environ.get("YTAUTO_REMBG_MODEL", "isnet-general-use"))
            remove(Image.open(src).convert("RGB"), session=sess).save(out)
            return out
        except Exception as exc:  # noqa: BLE001
            warn(f"cut-out failed for {src.name}: {exc}")
            return None

    def _stage_assets(self, obj, rdir: Path):
        """Copy local files referenced by `image:` props into remotion/public so templates can load them."""
        if isinstance(obj, list):
            out_list, errors = [], []
            for v in obj:
                try:
                    out_list.append(self._stage_assets(v, rdir))
                except YtautoError as exc:
                    if not (isinstance(v, dict) and "photo" in v):
                        raise
                    errors.append(str(exc))      # one photo of several missing: show the others
                    warn(str(exc)[:200])
            if errors and not out_list:
                raise YtautoError("; ".join(errors))
            return out_list
        if not isinstance(obj, dict):
            return obj
        out = {}
        for k, v in obj.items():
            if k in ("image", "lottie", "footage") and isinstance(v, str) and not v.startswith(("http://", "https://")):
                low = v.lower()
                if k == "footage" and low.startswith(("pexels:", "stock:", "pexels-photo:")):
                    query = v.split(":", 1)[1].strip()
                    try:
                        src, _ = fetch_stock(query, "video", self.cache, self.W, nth=len(query),
                                             wanted=obj.get("footage_verify"))
                    except Exception as exc:  # noqa: BLE001 — no key / no network: fall back to the drawn backdrop
                        warn(f"B-roll '{query}': {exc}. Using the drawn background instead.")
                        for fk, fv in (obj.get("fallback") or {}).items():  # e.g. drawn actors for the same beat
                            out.setdefault(fk, self._stage_assets(fv, rdir))
                        continue
                else:
                    src = self.p.resolve(v)
                if not src.exists():
                    raise YtautoError(f"{k} file not found: {src}")
                pub = rdir / "public" / "ytauto"
                pub.mkdir(parents=True, exist_ok=True)
                name = f"{stable_hash(file_fingerprint(src))}{src.suffix.lower()}"
                if not (pub / name).exists():
                    shutil.copyfile(src, pub / name)
                out[k] = f"ytauto/{name}"
            elif k == "photo" and isinstance(v, str):
                # PhotoStory: local file or a free stock photo ("stock:leopard seal"), credited automatically
                low = v.lower()
                if low.startswith(("stock:", "photo:", "pexels-photo:")):
                    query = v.split(":", 1)[1].strip()
                    try:
                        src, _ = fetch_stock(query, "image", self.cache, self.W, nth=int(obj.get("pick", 0)),
                                             wanted=obj.get("verify"))
                    except Exception as exc:  # noqa: BLE001
                        raise YtautoError(f"photo '{query}': {exc}") from exc
                    from .stock import credit_for
                    cr = credit_for(src)
                    if cr and not obj.get("credit"):
                        out["credit"] = cr
                else:
                    src = self.p.resolve(v)
                    if src.exists():     # a photo kept in the project, with its licence record beside it
                        from .stock import register_file
                        cr = register_file(src)
                        if cr and not obj.get("credit"):
                            out["credit"] = cr
                if not src.exists():
                    raise YtautoError(f"photo file not found: {src}")
                out[k] = self._publish(src, rdir)
                if obj.get("parallax"):
                    cut = self._cutout(src)
                    if cut:
                        out["cutout"] = self._publish(cut, rdir)
            elif k == "fallback":
                continue  # only used when footage can't be fetched
            else:
                out[k] = self._stage_assets(v, rdir)
        return out

    def _blender(self, spec, duration, out, fade_in, fade_out):
        exe = os.environ.get("YTAUTO_BLENDER") or which("blender")
        if not exe:
            raise YtautoError("Blender not found (install it or set YTAUTO_BLENDER)")
        target = spec["blender"]
        frames_dir = out.parent / f"{out.stem}_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        props = spec.get("props") or {}
        args = ["--out", str(frames_dir), "--duration", f"{duration:.3f}", "--width", str(self.W),
                "--height", str(self.H), "--fps", str(self.fps),
                "--samples", str(spec.get("samples", os.environ.get("YTAUTO_BLENDER_SAMPLES", 16))),
                "--props", json.dumps(props)]
        script = REPO_ROOT / "blender" / "render.py"
        if target.endswith(".blend"):
            blend = self.p.resolve(target)
            if not blend.exists():
                raise YtautoError(f"Blender file not found: {blend}")
            cmd = [exe, "-b", blend, "-P", script, "--", "--mode", "file", *args]
        else:
            cmd = [exe, "-b", "--factory-startup", "-P", script, "--", "--mode", "template", "--template", target, *args]
        log(f"Blender: rendering {target} ({duration:.1f}s) — CPU render, this can take a few minutes")
        run(cmd)
        pngs = sorted(frames_dir.glob("frame_*.png"))
        if not pngs:
            raise YtautoError("Blender produced no frames")
        raw = out.with_suffix(".blender.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-framerate", str(self.fps), "-i", frames_dir / "frame_%05d.png",
             "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", raw])
        self._normalize(raw, duration, out, fade_in, fade_out)
        raw.unlink(missing_ok=True)
        for p in pngs:
            p.unlink()
        frames_dir.rmdir()
