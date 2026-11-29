"""Render a project end-to-end: voiceover → clips → concat → mix → captions → final MP4."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .config import Project
from .cues import find_word_time, resolve_cues
from .music import MOODS, build_duck_envelope, build_score, speech_from_audio
from .sound import ALLOWED, BUILTIN, TRANSITION, TRANSITION_FILE, build_track
from .tts import Cue, SceneAudio, build_scene_audio, lead_in, narration_inputs, shutdown_workers, strip_directives
from .utils import REPO_ROOT, YtautoError, find_font, fmt_ts, log, run, stable_hash, warn
from .visuals import ClipRenderer


@dataclass
class ScenePlan:
    scene_index: int
    start: float
    duration: float
    audio: SceneAudio
    clip_frames: list[int]


def _workers(settings: dict) -> int:
    w = int(settings.get("workers") or 0)
    return w if w > 0 else max(1, (os.cpu_count() or 2) // 2)


def _srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ass_time(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _shift_numeric_cues(spec, by: float):
    """Add `by` seconds to every cue written as a number (`at`, `…At`), in the visual and its fallbacks."""
    if isinstance(spec, list):
        return [_shift_numeric_cues(x, by) for x in spec]
    if not isinstance(spec, dict):
        return spec
    out = {}
    for k, v in spec.items():
        if (k == "at" or k.endswith("At")) and isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = v + by
        else:
            out[k] = _shift_numeric_cues(v, by)
    return out


def _with_narration_text(spec, text: str):
    """KineticText with no text of its own shows the scene's narration, wherever it sits (the visual itself or
    any fallback_visual / fallback inside it)."""
    if isinstance(spec, list):
        return [_with_narration_text(x, text) for x in spec]
    if not isinstance(spec, dict):
        return spec
    out = {k: (_with_narration_text(v, text) if k in ("fallback_visual", "fallback") else v) for k, v in spec.items()}
    if out.get("remotion") == "KineticText" and not (out.get("props") or {}).get("text"):
        out["props"] = {**(out.get("props") or {}), "text": text}
    return out


def write_captions(cues: list[Cue], build: Path, settings: dict) -> tuple[Path, Path]:
    srt = build / "captions.srt"
    srt.write_text("".join(f"{i}\n{_srt_time(c.start)} --> {_srt_time(c.end)}\n{c.text}\n\n"
                           for i, c in enumerate(cues, 1)), encoding="utf-8")
    sub = settings["subtitles"]
    W, H = settings["width"], settings["height"]
    scale = min(W, H) / 1080   # sizes are for a 1080-pixel short side (16:9 1080p, or a 1080x1920 Short)
    box = bool(sub.get("box"))
    style = ",".join(str(x) for x in [
        "Default", sub["font"], int(sub["font_size"] * scale), sub["primary_color"], "&H000000FF",
        sub["outline_color"], "&H80000000", -1, 0, 0, 0, 100, 100, 0, 0, 3 if box else 1,
        sub["outline"], 0 if box else 1, 2, 60, 60, int(sub["margin_v"] * scale), 1])
    ass = build / "captions.ass"
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
        f"PlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding\n"
        f"Style: {style}\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + "".join(f"Dialogue: 0,{_ass_time(c.start)},{_ass_time(c.end)},Default,,0,0,0,,{c.text.replace(chr(10), chr(92) + 'N')}\n"
                  for c in cues),
        encoding="utf-8")
    return srt, ass


def chapters(project: Project, plans: list[ScenePlan]) -> list[tuple[float, str]]:
    marks = [(p.start, project.scenes[p.scene_index].chapter) for p in plans if project.scenes[p.scene_index].chapter]
    # YouTube needs the first chapter at 0:00 — the first chapter absorbs any leading scenes.
    if marks:
        marks[0] = (0.0, marks[0][1])
    return marks


DESC_LIMIT = 4900       # YouTube allows 5000 characters in a description; a little room is kept


@dataclass
class YoutubeDescription:
    text: str
    sources: list[str]      # the full source list, links included ("- Author 2024, Journal: https://…")
    sources_moved: bool     # the links (or the whole list) are only in build/sources.txt, for a pinned comment
    credits_fit: bool       # every licence-required photo/clip credit is in the description


def _source_name(line: str) -> str:
    """'- Author 2024, Journal 4:55-60: https://… and https://…' → '- Author 2024, Journal 4:55-60'."""
    name = re.sub(r"[\s:,;(—–-]+$", "", re.split(r"https?://", line, maxsplit=1)[0])
    if len(name) > 2:
        return name
    link = re.search(r"https?://([^/\s]+)", line)       # the line was only a link: keep the site's name
    return "- " + (link.group(1).removeprefix("www.") if link else line.strip("- "))


def youtube_description(text: str, *, music=(), providers=(), thumb_credits=(), credit_lines=(), required_lines=(),
                        chapters: str = "") -> YoutubeDescription:
    """The upload description: the project's text (its 'Sources:' list included), then music, stock sites,
    thumbnail photos, photo/video credits and chapters, inside YouTube's 5000 characters. When it is too long,
    in this order: the source links move to the pinned comment (the names stay), optional credits (CC0, public
    domain) go, then the source names go too. Licence-required credits are cut only if nothing else is left."""
    head, sep, tail = text.strip().partition("\nSources:\n")
    lines = tail.split("\n") if sep else []
    end = next((i for i, ln in enumerate(lines) if not ln.strip()), len(lines))
    src, after = [ln for ln in lines[:end] if ln.strip()], "\n".join(lines[end:]).rstrip()
    after = ("\n" + after) if after else ""
    variants = [("full", "\nSources:\n" + "\n".join(src))] if src else [("full", "")]
    if any(re.search(r"https?://", ln) for ln in src):
        variants.append(("names", "\nSources (links to each one are in the pinned comment):\n"
                         + "\n".join(_source_name(ln) for ln in src)))
    if src:
        variants.append(("none", "\nSources: listed in the pinned comment."))
    extra = ""
    if music:
        extra += "\n\nMusic:\n" + "\n".join(music)
    if providers:
        extra += "\n\nStock footage and photos: " + ", ".join(providers)
    if thumb_credits:       # the photos in the thumbnail are credited like the ones in the video
        extra += "\n\nThumbnail photos:\n" + "\n".join(f"- {c}" for c in thumb_credits)

    def block(cs):
        return ("\n\nPhoto/video credits:\n" + "\n".join(f"- {c}" for c in cs)) if cs else ""

    tries = [(variants[0], credit_lines)]
    for v in variants[1:2]:
        tries += [(v, credit_lines), (v, required_lines)]
    tries.append((variants[0], required_lines))
    for v in variants[2:]:
        tries += [(v, credit_lines), (v, required_lines)]
    for (mode, sources), cs in tries:
        out = head + sources + after + extra + block(cs) + chapters
        if len(out) <= DESC_LIMIT:
            return YoutubeDescription(out, src, mode != "full", True)
    # nothing else left to shorten: keep as many licence-required credits as fit
    mode, sources = variants[-1]
    base = head + sources + after + extra + chapters
    keep = []
    for c in required_lines:
        if len(base + block([*keep, c])) > DESC_LIMIT:
            break
        keep.append(c)
    return YoutubeDescription(head + sources + after + extra + block(keep) + chapters, src, mode != "full",
                              len(keep) == len(required_lines))


def _with_sprites(spec: dict, man: dict) -> dict:
    """Hand the 3D sprite manifest to templates that draw creatures (including a scene's fallback visual)."""
    if spec.get("remotion") in ("OceanScene", "Anatomy"):
        spec = {**spec, "props": {**(spec.get("props") or {}), "sprites": man}}
    fb = spec.get("fallback_visual")
    if isinstance(fb, dict):
        spec = {**spec, "fallback_visual": _with_sprites(fb, man)}
    return spec


# Every sound effect is softened and capped well below the narrator (peak about -20 dBFS against a voice
# around -26 dB RMS / -8 dB peaks), so no effect can ever jump out over the voice.
SFX_SAFE = "lowpass=f=9000,acompressor=threshold=-30dB:ratio=6:attack=3:release=150,alimiter=limit=0.1:attack=2:release=200"


def _resolve_spec_cues(spec, words, offset: float, dur: float, where: str):
    if not isinstance(spec, dict):
        return spec
    out = dict(spec)
    if isinstance(out.get("props"), dict):
        out["props"] = resolve_cues(out["props"], words, offset, dur, where=where)
    fb = out.get("fallback_visual")
    if isinstance(fb, dict):
        out["fallback_visual"] = _resolve_spec_cues(fb, words, offset, dur, where)
    elif isinstance(fb, list):
        out["fallback_visual"] = [_resolve_spec_cues(x, words, offset, dur, where) for x in fb]
    return out


_FX_LEN = {"whoosh": 0.7, "swell": 1.6, "riser": 2.5, "hit": 1.6, "thud": 1.2, "boom": 3.0, "tick": 0.1, "ticks": 3.0,
           "typing": 1.0, "glitch": 0.4, "beep": 0.2, "alarm": 2.0}


def _fx_windows(synth_events, file_events) -> list[tuple[float, float]]:
    """(start, end) of every sound effect the script asked for, over its full length."""
    from .utils import ffprobe_duration
    win = [(t, t + float(dur or _FX_LEN.get(name, 2.0))) for t, name, _vol, dur in synth_events]
    for t, path, _vol in file_events:
        try:
            win.append((t, t + ffprobe_duration(path)))
        except Exception:  # noqa: BLE001
            win.append((t, t + 3.0))
    return win


def audio_qc(mix: Path, voice: Path, report: Path, planned: list[tuple[float, float]] | None = None) -> list[float]:
    """Find sudden sounds that are NOT the narrator: moments where the mix jumps > 6 dB within 50 ms while the
    voice doesn't, and rises clearly above the voice. Returns their times (also written to `report`)."""
    import numpy as np
    import soundfile as sf

    def frames(path: Path):
        y, sr = sf.read(str(path), always_2d=True, dtype="float32")
        y = y.mean(1)
        n = int(0.05 * sr)
        k = len(y) // n
        return np.maximum(20 * np.log10(np.sqrt((y[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9), -70.0)
    m, v = frames(mix), frames(voice)
    k = min(len(m), len(v))
    m, v = m[:k], v[:k]
    jump_m = np.diff(m, prepend=m[0])
    jump_v = np.diff(v, prepend=v[0])
    bad = np.where((jump_m > 6) & (jump_v < 3) & (m > v + 3) & (m > -40))[0]
    times, last = [], -9.0
    for i in bad:
        t = i * 0.05
        if any(a - 0.3 <= t <= b + 0.5 for a, b in planned or []):   # a sound effect the script asked for
            continue
        if t - last > 1.0:
            times.append(round(t, 2))
            last = t
    lines = [f"{int(t) // 60}:{int(t) % 60:02d}.{int((t % 1) * 10)}" for t in times]
    report.write_text(("Sudden non-voice sounds:\n" + "\n".join(lines)) if lines else "No sudden non-voice sounds.\n")
    if times:
        warn(f"audio check: {len(times)} sudden non-voice sound(s) at " + ", ".join(lines[:10]) + " (see build/audio_check.txt)")
    else:
        log("   audio check: no sudden non-voice sounds")
    return times


NARRATION_DIR = "narration"     # <project>/narration/: narration recorded ahead of the render (kept with the project)


def restore_narration(project: Project) -> int:
    """Put narration that was recorded ahead (`ytauto narrate`) into the cache, so the render reuses it line for line
    instead of starting the voice engine. Returns how many scenes were restored."""
    src = project.root / NARRATION_DIR
    if not src.is_dir():
        return 0
    dst = project.cache_dir / "tts"
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(src.glob("scene_*.flac")):
        wav, meta = dst / (f.stem + ".wav"), src / (f.stem + ".json")
        if not meta.exists():
            continue
        # The recording kept with the project is the one that counts. A copy already in the cache is used only when
        # it was made from this very file (a line recorded again keeps its name, so an older run's cache could
        # otherwise hand back the earlier take).
        stamp = dst / (f.stem + ".from")
        mark = f"{f.stat().st_size}:{hashlib.sha256(f.read_bytes()).hexdigest()[:16]}"
        if wav.exists() and stamp.exists() and stamp.read_text() == mark and (dst / meta.name).exists():
            continue
        run(["ffmpeg", "-y", "-v", "error", "-i", f, "-c:a", "pcm_s16le", wav])
        shutil.copyfile(meta, dst / meta.name)
        stamp.write_text(mark)
        n += 1
    if n:
        log(f"   narration recorded ahead: {n} scene(s) taken from {src.name}/")
    return n


def narrate(project: Project, pack: bool = False) -> list:
    """The narration of every scene, exactly as a render makes it (cached per scene). pack=True also stores it in
    <project>/narration/ so a render on another machine (GitHub) uses these recordings."""
    st = project.settings
    from .sound_director import direct_narration
    direct_narration(project)   # how the narrator sounds, from the script's own content
    if (st.get("voice") or {}).get("engine") in ("qwen", "chatterbox"):
        log(f"   narrator: {st['voice'].get('instruct')}")
    voice_cache = project.cache_dir / "tts"
    restore_narration(project)
    # One narrator, one sitting: the clip every line is recorded against, chosen by the script's mood; and, when
    # the project asks for it, the scenes of each paragraph recorded in one breath (ytauto/passages.py).
    from . import passages
    passages.mood_anchor(project)
    inputs = [narration_inputs(scene.text, {**st["voice"], **(scene.voice or {})}, st) for scene in project.scenes]
    if (st.get("voice") or {}).get("passages"):
        passages.record_passages(project, inputs, voice_cache)

    def do_audio(pair):
        scene, (text, voice, sst) = pair
        return build_scene_audio(text, voice, voice_cache, sst, scene.duration)

    with ThreadPoolExecutor(max_workers=4) as ex:
        audios = list(ex.map(do_audio, zip(project.scenes, inputs)))
    shutdown_workers()  # release voice-model memory before rendering
    if pack:
        out = project.root / NARRATION_DIR
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        for au in audios:
            meta = au.path.with_suffix(".json")
            if not meta.exists() or (out / (au.path.stem + ".flac")).exists():
                continue
            run(["ffmpeg", "-y", "-v", "error", "-i", au.path, "-c:a", "flac", "-compression_level", "8", out / (au.path.stem + ".flac")])
            shutil.copyfile(meta, out / meta.name)
        log(f"   narration stored in {out} ({sum(f.stat().st_size for f in out.iterdir()) / 1e6:.0f} MB): commit it and the "
            "render will use it")
    return audios


# ---------------------------------------------------------------------------------------------------------------
# Parallel rendering: the same video, rendered scene by scene on several machines and joined on one
# ---------------------------------------------------------------------------------------------------------------
def _prepared(project: Project) -> dict:
    f = project.cache_dir / "parallel" / "plan.json"
    try:
        return json.loads(f.read_text())
    except Exception:  # noqa: BLE001
        raise YtautoError("The prepare step has not run for this project (ytauto render <project> --prepare), or its "
                          "results did not reach this machine.") from None


def _hand_over(project: Project, shard: tuple[int, int], todo: list, clips: list[Path], job_scene: list[int],
               marks: list[str], digest: str) -> None:
    """This machine's finished clips, with a list saying which place in the video each one takes."""
    from . import stock
    if stock.UNPREPARED:
        raise YtautoError("This machine needed material the prepare step did not collect, so its clips are not "
                          "handed over:\n - " + "\n - ".join(sorted(set(stock.UNPREPARED))[:20]))
    k, n = shard
    out = project.cache_dir / "shards" / str(k)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    entries = []
    for (seq, _spec, d, _fi, _fo), path in zip(todo, clips):
        name = f"{seq:05d}_{path.name}"
        try:
            os.link(path, out / name)
        except OSError:
            shutil.copyfile(path, out / name)
        side = path.with_suffix(".credits.json")
        credits = json.loads(side.read_text()) if side.exists() else []
        entries.append({"seq": seq, "scene": job_scene[seq] + 1, "file": name, "job": marks[seq],
                        "frames": round(d * int(project.settings["fps"])), "credits": credits})
    (out / "manifest.json").write_text(json.dumps({"shard": k, "of": n, "plan": digest, "clips": entries}, indent=1))


def _frames_in(path: Path) -> int:
    try:
        return int(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", path]).strip().split(",")[0])
    except Exception:  # noqa: BLE001
        return -1


def _collect_shards(project: Project, jobs: list, job_scene: list[int], marks: list[str], digest: str) -> list[Path]:
    """Every clip of the video, in script order, from what the machines handed over. Any clip that is missing,
    doubled, cut short or made from a different plan stops the build: no video with gaps, no stand-ins."""
    from . import stock
    fps = int(project.settings["fps"])
    root = project.cache_dir / "shards"
    report = project.build_dir / "parallel_report.txt"
    manifests = []
    for f in sorted(root.glob("*/manifest.json")):
        try:
            manifests.append((f.parent, json.loads(f.read_text())))
        except Exception:  # noqa: BLE001
            pass
    problems: list[str] = []
    n = max((m["of"] for _d, m in manifests), default=0)
    got = sorted(m["shard"] for _d, m in manifests)
    have: dict[int, list] = {}
    for d, m in manifests:
        if m.get("plan") != digest or m["of"] != n:
            problems.append(f"machine {m['shard'] + 1} rendered from a different plan; its clips are not used")
            continue
        for e in m["clips"]:
            have.setdefault(int(e["seq"]), []).append((d / e["file"], e, m["shard"]))
    if not manifests:
        problems.append("no machine handed over any clips")
    for k in range(n):
        if k not in got:
            problems.append(f"machine {k + 1} of {n} handed over nothing")
    clips: list[Path] = []
    bad_scenes: set[int] = set()
    first_of: dict[int, int] = {}
    for seq, _spec, d, _fi, _fo in jobs:
        scene = job_scene[seq] + 1
        shot = seq - first_of.setdefault(scene, seq) + 1
        where = f"scene {scene}, shot {shot}" + (f" (machine {job_scene[seq] % n + 1} of {n})" if n else "")
        found = have.get(seq) or []
        why = None
        if not found:
            why = "missing"
        elif len(found) > 1:
            why = "handed over by more than one machine"
        else:
            path, e, _k = found[0]
            want = round(d * fps)
            if e.get("job") != marks[seq]:
                why = "made for a different place in the video"
            elif not path.exists() or path.stat().st_size == 0:
                why = "listed but the file did not arrive"
            elif _frames_in(path) != want:
                why = f"wrong length ({_frames_in(path)} frames instead of {want})"
        if why:
            problems.append(f"{where}: {why}")
            bad_scenes.add(scene)
            continue
        clips.append(path)
        stock.register(e.get("credits") or [])
    if problems:
        lines = [f"PARALLEL RENDER STOPPED — no video was built.",
                 f"{len(jobs) - len(clips)} of {len(jobs)} clips are missing or wrong"
                 + ((", in scene" + ("s " if len(bad_scenes) != 1 else " ") + ", ".join(str(x) for x in sorted(bad_scenes)))
                    if bad_scenes else "") + ".", ""]
        lines += [f" - {p_}" for p_ in problems]
        lines += ["", "Run the failed machine again (Actions → this run → Re-run failed jobs), or render with "
                      "parallel switched off."]
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        raise YtautoError("\n".join(lines[:2] + lines[3:3 + 40]))
    per = {k: sorted({e["scene"] for _d, m in manifests if m["shard"] == k for e in m["clips"]}) for k in got}
    lines = [f"PARALLEL RENDER — all {len(clips)} clips of {len(set(job_scene))} scenes are present, each the right "
             f"length, and joined in script order.", ""]
    lines += [f"machine {k + 1} of {n}: {len(per[k])} " + ("scenes" if len(per[k]) != 1 else "scene")
              + " (" + ", ".join(str(x) for x in per[k]) + ")" for k in got]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"   all {len(clips)} clips from {n} machines are present and in script order")
    return clips


def render_project(project: Project, preview: bool = False, keep_cache: bool = True,
                   mode: str | None = None, shard: tuple[int, int] | None = None,
                   picture: Path | None = None) -> Path | None:
    """picture: a finished video of this project whose picture is kept as it is, frame for frame, while its sound is
    made again (the narration as it is now, the music, the mix). Only when the narration takes exactly the time it
    took when that picture was made; otherwise the cuts would no longer sit on the words and this stops.

    mode None renders the whole video on this machine. The other modes split the same render over several
    machines without changing a frame of it (only which machine renders which scene):
      "prepare"   collect the b-roll, the narration and the 3D pictures once, for all machines
      "shard"     render this machine's share of the scenes (shard = (k, n): share k of n, counted from 0)
      "assemble"  take the clips of all machines, check that every one is there and in script order, and build
                  the video; stops with the list of missing scenes instead of building a video with gaps"""
    t0 = time.time()
    st = project.settings
    fps = int(st["fps"])
    build = project.build_dir
    build.mkdir(parents=True, exist_ok=True)
    cache = project.cache_dir
    log(f"Project: {project.title} — {len(project.scenes)} scenes, {st['width']}x{st['height']}@{fps}"
        + (" (PREVIEW)" if preview else ""))

    # 1) Voiceover --------------------------------------------------------------------------
    from . import stock
    stock.species_photos = bool(st.get("species_photos", True))
    stock.APPROVED = set(st["stock_approved"]) if st.get("stock_approved") else None
    # 1) B-roll first: every stock photo/clip the script asks for is searched, checked and downloaded before any
    #    voice or picture is made, so the edit starts with all its material on disk (build/broll_report.txt)
    from .broll import collect_broll
    if mode in ("shard", "assemble"):
        prepared = _prepared(project)          # stops here when the prepare step has not run
        stock.use_prepared(cache)              # only what the prepare step collected; nothing is searched again
    if mode == "shard":
        log(f"Step 1/6: b-roll — using what the prepare step collected (machine {shard[0] + 1} of {shard[1]})")
    else:
        log("Step 1/6: collecting b-roll (search, check, download)")
        collect_broll(project)
    log("Step 2/6: generating voiceover")
    voice_cache = cache / "tts"
    audios = narrate(project)

    # The opening: `intro` seconds of music and picture before the first word. Silent scenes at the top (an intro
    # with its own visuals) count toward it; the rest is added in front of the first narrated scene, whose opening
    # shot simply starts that much earlier.
    lead, lead_scene = 0.0, None
    intro = float(st.get("intro") or 0)
    if intro > 0:
        silent = 0.0
        for k, scene in enumerate(project.scenes):
            if scene.text:
                lead, lead_scene = max(0.0, intro - silent), k
                break
            silent += audios[k].duration
        if lead > 0.05 and lead_scene is not None:
            audios[lead_scene] = lead_in(audios[lead_scene], lead, voice_cache)
            project.scenes[lead_scene].raw["_lead"] = lead
            log(f"   opening: {intro:.0f}s of music and picture before the first word")
        else:
            lead, lead_scene = 0.0, None

    plans: list[ScenePlan] = []
    t = 0.0
    for k, (scene, audio) in enumerate(zip(project.scenes, audios)):
        dur = audio.duration + (float(st["padding"]) if scene.text else 0.0)
        if scene.duration:
            dur = max(dur, scene.duration + (lead if k == lead_scene else 0.0))
        total_frames = max(len(scene.visuals), round(dur * fps))
        n = len(scene.visuals)
        lead_frames = min(total_frames - n, round(lead * fps)) if k == lead_scene else 0
        base, extra = divmod(total_frames - lead_frames, n)
        frames = [base + (1 if i < extra else 0) for i in range(n)]
        frames[0] += lead_frames   # the opening shot carries the intro
        # shots that say where they start (`cut: "word"` or seconds): the scene is cut on the narrator's words
        cuts = [v.get("cut") if isinstance(v, dict) else None for v in scene.visuals]
        if n > 1 and all(c is not None for c in cuts[1:]):
            marks, ok = [0], True
            for c in cuts[1:]:
                tc = find_word_time(c, audio.words) if isinstance(c, str) else float(c) + (lead if k == lead_scene else 0.0)
                if tc is None:
                    warn(f"scene {scene.index + 1}: the cut word {c!r} is not in the narration; its shots share the time equally")
                    ok = False
                    break
                marks.append(round(max(0.0, tc - 0.08) * fps))        # a cut sits a breath before its word
            marks.append(total_frames)
            if ok and all(b - a >= round(0.6 * fps) for a, b in zip(marks, marks[1:])):
                frames = [b - a for a, b in zip(marks, marks[1:])]
            elif ok:
                warn(f"scene {scene.index + 1}: a shot would be shorter than 0.6 s with these cut words; its shots share the time equally")
        dur = total_frames / fps  # snap to whole frames so audio and video never drift
        plans.append(ScenePlan(scene.index, t, dur, audio, frames))
        t += dur
    total = t
    log(f"   narration ready — video length will be {fmt_ts(total)} ({total:.1f}s)")

    # 2) Visual clips -----------------------------------------------------------------------
    if picture is not None:
        picture = Path(picture).resolve()
        have, want = _frames_in(picture), round(total * fps)
        if have != want:
            raise YtautoError(f"New sound on the finished picture is not possible: the picture is {have} frames long "
                              f"and the narration as it is now needs {want}, so the cuts and labels would no longer "
                              "sit on the narrator's words. Render the video instead.")
        log("Step 3/6: the finished picture is kept as it is (every frame); only the sound is made again")
        clips: list[Path] = []
    else:
        log("Step 3/6: rendering visuals")
        renderer = ClipRenderer(project)
        sprite_man = {}
        if st.get("render3d", True):
            from .sprites import keep_set, manifest, render_set, restore_set, sprite_ready, SETS, used_sprites
            for creature, view in sorted(used_sprites(project)):
                if mode in ("shard", "assemble"):
                    restore_set(creature, view, cache)       # the set the prepare step rendered, not a new one
                fresh = mode == "prepare" and not sprite_ready(creature, view)
                try:
                    render_set(creature, view, SETS[creature][view])
                except YtautoError as exc:
                    warn(f"3D sprite {creature}/{view} unavailable ({exc}); using the drawn version")
                if fresh:
                    keep_set(creature, view, cache)
            sprite_man = manifest()
        jobs = []
        job_scene: list[int] = []     # which scene each clip belongs to
        seq = 0
        for plan in plans:
            scene = project.scenes[plan.scene_index]
            offset_frames = 0
            for vi, (spec, fr) in enumerate(zip(scene.visuals, plan.clip_frames)):
                # Remotion KineticText with no explicit text uses the narration.
                # Also inside fallbacks: a stock shot that can't be found falls back to KineticText, which was blank.
                spec = _with_narration_text(spec, strip_directives(scene.text))
                # 3D creature sprites (Blender) replace the flat drawings when available.
                if isinstance(spec, dict) and st.get("render3d", True) and sprite_man:
                    spec = _with_sprites(spec, sprite_man)
                # Word cues (at: "Hiroshima") → seconds within this clip, in the visual AND in its fallbacks
                # (a fallback that still held cue words crashed the animation when a stock search failed).
                # In the scene that carries the opening, timings written in seconds count from the first word, not from
                # the start of the music (a label "at 0.2" must not pop up before the narrator speaks).
                if vi == 0 and scene.raw.get("_lead"):
                    spec = _shift_numeric_cues(spec, float(scene.raw["_lead"]))
                spec = _resolve_spec_cues(spec, plan.audio.words, offset_frames / fps, fr / fps, f"scene {plan.scene_index + 1}")
                jobs.append((seq, spec, fr / fps, vi == 0, vi == len(scene.visuals) - 1))
                job_scene.append(plan.scene_index)
                offset_frames += fr
                seq += 1

        # Parallel rendering: every machine works out the same list of clips from the same plan, narration and
        # collected material. The fingerprints prove it: a machine whose list differs stops instead of rendering.
        todo = jobs
        if mode:
            marks_ = [stable_hash("job-v1", s_, round(d_ * fps), fi_, fo_, spec_) for s_, spec_, d_, fi_, fo_ in jobs]
            digest = stable_hash("plan-v1", marks_, round(total * fps))
        if mode == "prepare":
            for s_, spec_, *_rest in jobs:      # ask for every clip's material exactly as the render will
                try:
                    renderer.collect(spec_, s_)
                except Exception:  # noqa: BLE001 — what is not found is reported by the collection above
                    pass
            stock.save_missing(cache)
            pdir = cache / "parallel"
            pdir.mkdir(parents=True, exist_ok=True)
            (pdir / "plan.json").write_text(json.dumps({"plan": digest, "clips": len(jobs), "scenes": len(plans),
                                                        "seconds": round(total, 3)}, indent=1))
            log(f"Prepared in {time.time() - t0:.0f}s: {len(jobs)} clips in {len(plans)} scenes, {fmt_ts(total)} of video, "
                "ready to be rendered on several machines")
            return None
        if mode in ("shard", "assemble") and prepared.get("plan") != digest:
            raise YtautoError("This machine worked out a different list of clips than the prepare step (the plan, the "
                              "narration or the collected material is not the same here). Nothing was rendered.")
        if mode == "shard":
            k, n = shard
            todo = [j for j in jobs if job_scene[j[0]] % n == k]
            log(f"   machine {k + 1} of {n}: {len(todo)} of {len(jobs)} clips "
                f"({len({job_scene[j[0]] for j in todo})} of {len(plans)} scenes)")

        done = [0]

        def do_clip(job):
            s, spec, d, fi, fo = job
            try:
                path = renderer.render(spec, d, s, fi, fo)
            except YtautoError as exc:
                raise YtautoError(f"Visual #{s + 1} ({spec!r}): {exc}") from exc
            done[0] += 1
            if done[0] % 10 == 0 or done[0] == len(todo):
                log(f"   clips {done[0]}/{len(todo)}")
            return path

        if mode == "assemble":
            clips = _collect_shards(project, jobs, job_scene, marks_, digest)
            if stock.UNPREPARED:
                raise YtautoError("The video was not built: this machine needed material the prepare step did not "
                                  "collect:\n - " + "\n - ".join(sorted(set(stock.UNPREPARED))[:20]))
        else:
            with ThreadPoolExecutor(max_workers=_workers(st)) as ex:
                clips = list(ex.map(do_clip, todo))
        if mode == "shard":
            _hand_over(project, shard, todo, clips, job_scene, marks_, digest)
            log(f"Machine {shard[0] + 1} of {shard[1]} done in {time.time() - t0:.0f}s: {len(clips)} clips handed over")
            return None

    # 3) Join video + narration ------------------------------------------------------------
    from .verify import shutdown as _verify_shutdown
    _verify_shutdown()   # free the picture-check model before the heavy joins
    log("Step 4/6: joining clips and narration")
    work = cache / "work"
    work.mkdir(parents=True, exist_ok=True)
    video = work / "video.mp4"
    if picture is not None:
        # only its picture stream, so nothing of the old sound or its chapter marks can come along
        run(["ffmpeg", "-y", "-v", "error", "-i", picture, "-map", "0:v:0", "-c", "copy", "-an", "-map_chapters", "-1", video])
    else:
        vlist = work / "video_list.txt"
        vlist.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", vlist, "-c", "copy", video])

    padded = []
    for plan in plans:
        pth = work / f"vo_{plan.scene_index:04d}.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", plan.audio.path, "-af", f"apad=whole_dur={plan.duration:.4f}",
             "-t", f"{plan.duration:.4f}", "-ar", "48000", "-ac", "1", pth])
        padded.append(pth)
    alist = work / "audio_list.txt"
    alist.write_text("".join(f"file '{p.resolve()}'\n" for p in padded))
    narration = work / "narration.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", narration])

    # 4) Audio mix: narration + sfx + ducked music + loudness normalisation -----------------
    log("Step 5/6: mixing audio")
    _apply_sound_director(project, plans)
    # Mix, then check: if any sudden non-voice sound remains, the music track playing at that moment is banned
    # and the music is rebuilt without it (up to 3 rounds). Moments right at a planned effect are not counted.
    from . import music_library as _ml
    mfile = None
    for _round in range(3):
        mfile = None
        inputs = ["-i", narration]
        filters = ["[0:a]aresample=48000,aformat=channel_layouts=stereo[vo]"]
        mix = ["[vo]"]
        idx = 1
        synth_events, file_events = collect_sfx(project, plans)
        snd = st.get("sound") or {}
        if synth_events or float(snd.get("drone", 0) or 0) > 0:
            track = build_track(total, synth_events, float(snd.get("drone", 0) or 0), work / "sound_design.wav")
            inputs += ["-i", track]
            filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={float(snd.get('volume', 1.0))},{SFX_SAFE}[sd]")
            mix.append("[sd]")
            idx += 1
        for at, path, vol in file_events:
            inputs += ["-i", path]
            ms = int(max(0, at) * 1000)
            filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},{SFX_SAFE},adelay={ms}|{ms}[s{idx}]")
            mix.append(f"[s{idx}]")
            idx += 1
        music = st.get("music")
        if isinstance(music, str):
            music = {"file": music}
        music_credits: list[str] = []
        if music and (music.get("file") or music.get("generate") or music.get("source") or music.get("library")):
            mfile, generated = None, False
            source = music.get("source") or ("library" if music.get("library") else None)
            if source in ("incompetech", "openverse", "library") and not music.get("file"):
                segs = mood_segments(project, plans, music.get("mood", "wonder"))
                try:
                    mfile, used = real_music_bed(project, segs, total, music, source)
                    music_credits = [t.credit() for t in used if t.license != "own"]
                except Exception as exc:  # noqa: BLE001 — offline, site down… never fail the render over music
                    warn(f"music {source}: {exc} — using the generated score instead")
                    mfile = None
                    music = {**music, "generate": True}
            if music.get("file"):
                mfile = project.resolve(music["file"])
                if not mfile.exists():
                    warn(f"music file not found: {mfile} — " + ("using the generated score" if music.get("generate") else "rendering without music"))
                    mfile = None
            if mfile is None and music.get("generate"):
                segs = mood_segments(project, plans, music.get("mood", "wonder"))
                key = stable_hash("score-v1", segs, round(total, 2), music.get("seed", 0))
                mfile = cache / "music" / f"score_{key}.wav"
                if not mfile.exists():
                    mfile.parent.mkdir(parents=True, exist_ok=True)
                    log("   composing background score (" + ", ".join(sorted({m for _, _, m in segs})) + ")")
                    build_score(total, segs, mfile, seed=int(music.get("seed", 0)))
                generated = True
            if mfile is not None:
                inputs += ["-stream_loop", "-1", "-i", mfile]
                vol = float(music.get("volume", 0.5))
                space = ",aecho=0.8:0.55:90|170|290:0.32|0.22|0.14" if generated else ""
                # Normalise any track to the same loudness first, so `volume` means the same for every song.
                level = "loudnorm=I=-20:TP=-2" if not music.get("source") or generated else "volume=2dB"
                filters.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,{level}{space},"
                               f"volume={vol},atrim=0:{total:.3f},afade=t=in:d=2,afade=t=out:st={max(0, total - 7):.3f}:d=7[mus]")
                idx += 1
                duck = music.get("duck", 0.4)
                if duck is True:
                    duck = 0.45
                if duck:
                    speech = speech_from_audio(narration)  # exact for every voice engine
                    env = build_duck_envelope(total, speech, float(duck), work / "duck_envelope.wav")
                    inputs += ["-i", env]
                    filters.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[env]")
                    filters.append("[mus][env]amultiply[musd]")
                    mix.append("[musd]")
                    idx += 1
                else:
                    mix.append("[mus]")
        lufs = st.get("loudness", -14)
        filters.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0[aout]")
        premix = work / "premix.wav"
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "[aout]",
             "-t", f"{total:.3f}", "-c:a", "pcm_s16le", premix])
        fx_windows = _fx_windows(synth_events, file_events)
        try:
            sudden = audio_qc(premix, narration, build / "audio_check.txt", fx_windows)
        except Exception as exc:  # noqa: BLE001 — a check must never stop the render
            warn(f"audio check skipped: {exc}")
            sudden = []
        tl = None
        if sudden and mfile is not None and Path(str(mfile)).with_suffix(".timeline.json").exists():
            tl = json.loads(Path(str(mfile)).with_suffix(".timeline.json").read_text())
        culprits = {title for t in sudden for a0, b0, title in (tl or []) if title and a0 - 4 <= t <= b0 + 4}
        if not culprits:
            break
        warn(f"audio check: removing music that made sudden sounds ({', '.join(sorted(culprits))}) and rebuilding")
        _ml.BANNED |= culprits
    # Two-pass loudness normalisation. One fixed gain for the whole video when its peaks allow that; when they do
    # not (narration peaks a few dB under full level usually do not), ffmpeg's loudnorm levels it as it goes instead.
    meas = run(["ffmpeg", "-v", "info", "-i", premix, "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json",
                "-f", "null", "-"])
    try:
        m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
        ln = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError):
        ln = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    mixed = work / "mix.m4a"
    # A last ceiling at -3 dB: the encoder overshoots the sharpest word starts by a decibel or more, and the finished
    # file must stay under -1 dB true peak. It touches a few peaks in the whole video and nothing else.
    run(["ffmpeg", "-y", "-v", "error", "-i", premix, "-af",
         f"{ln},alimiter=limit=0.708:attack=4:release=60:level=false,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo",
         "-ac", "2", "-c:a", "aac", "-b:a", "192k", mixed])
    try:  # what the finished sound measures, written beside the audio check
        summ = run(["ffmpeg", "-v", "info", "-nostats", "-i", mixed, "-af", "ebur128=peak=true", "-f", "null", "-"])
        summ = summ[summ.rindex("Summary:"):]
        loud = re.search(r"I:\s*(-?[\d.]+) LUFS", summ)
        peak = re.search(r"Peak:\s*(-?[\d.]+) dBFS", summ)
        if loud and peak:
            line = f"Finished sound: {loud.group(1)} LUFS, true peak {peak.group(1)} dB."
            log("   " + line[0].lower() + line[1:])
            with (build / "audio_check.txt").open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            if float(peak.group(1)) > -0.9:
                warn(f"the sound peaks at {peak.group(1)} dB true peak (it should stay under -1 dB)")
    except Exception as exc:  # noqa: BLE001 — a measurement must never stop the render
        warn(f"sound measurement skipped: {exc}")

    # 5) Captions, watermark, chapters, final mux -----------------------------------------
    log("Step 6/6: captions + final encode")
    all_cues = [Cue(round(p.start + c.start, 3), round(p.start + c.end, 3), c.text) for p in plans for c in p.audio.cues]
    srt, ass = write_captions(all_cues, build, st)

    marks = chapters(project, plans)
    meta = work / "chapters.txt"
    meta_lines = [";FFMETADATA1", f"title={project.title}"]
    for i, (start, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else total
        meta_lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(start * 1000)}", f"END={int(end * 1000)}", f"title={name}"]
    meta.write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

    sub = st["subtitles"]
    burn = sub.get("enabled", True) and sub.get("burn", True) and all_cues
    wm = st.get("watermark")
    wm_path = project.resolve(wm["file"] if isinstance(wm, dict) else wm) if wm else None
    if wm_path and not wm_path.exists():
        warn(f"watermark not found: {wm_path}")
        wm_path = None

    final = build / f"{_slug(project.title)}.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-stats", "-i", video, "-i", mixed, "-i", meta]
    vchain = "[0:v]"
    fparts = []
    if wm_path:
        cfg = wm if isinstance(wm, dict) else {}
        cmd += ["-i", wm_path]
        w = int(st["width"] * float(cfg.get("scale", 0.08)))
        m = int(st["width"] * 0.025)
        pos = {"top-right": f"W-w-{m}:{m}", "top-left": f"{m}:{m}", "bottom-right": f"W-w-{m}:H-h-{m}",
               "bottom-left": f"{m}:H-h-{m}"}.get(cfg.get("position", "top-right"), f"W-w-{m}:{m}")
        fparts.append(f"[3:v]scale={w}:-1,format=rgba,colorchannelmixer=aa={float(cfg.get('opacity', 0.8))}[wm]")
        fparts.append(f"{vchain}[wm]overlay={pos}[v1]")
        vchain = "[v1]"
    if burn:
        fparts.append(f"{vchain}subtitles=captions.ass[v2]")
        vchain = "[v2]"
    if fparts:
        cmd += ["-filter_complex", ";".join(fparts), "-map", vchain,
                "-c:v", "libx264", "-preset", st["preset"], "-crf", str(st["crf"]),
                *(["-tune", st["tune"]] if st.get("tune") else []), "-pix_fmt", "yuv420p",
                "-g", str(fps * 2)]
    else:
        cmd += ["-map", "0:v", "-c:v", "copy"]
    # (a finished picture keeps its very last frame too: nothing is trimmed to the sound's length)
    cmd += ["-map", "1:a", "-c:a", "copy", "-map_metadata", "2", "-map_chapters", "2",
            "-movflags", "+faststart", *([] if picture is not None else ["-shortest"]), str(final.resolve())]
    run(cmd, cwd=build)

    # Description with chapters + metadata for upload ------------------------------------
    desc = project.description.strip()
    short = [n for i, (s, n) in enumerate(marks) if (marks[i + 1][0] if i + 1 < len(marks) else total) - s < 10]
    if short:
        warn(f"YouTube ignores chapters when any is under 10s: {', '.join(short)}")
    from .stock import credits, providers_used, write_credits
    chapter_block = ("\n\nChapters:\n" + "\n".join(f"{fmt_ts(s)} {n}" for s, n in marks)) if len(marks) >= 3 else ""
    thumb_credits = (project.thumbnail or {}).get("credits") if isinstance(project.thumbnail, dict) else None
    yt = youtube_description(desc, music=music_credits, providers=providers_used(), thumb_credits=thumb_credits or (),
                             credit_lines=credits(), required_lines=credits(required_only=True), chapters=chapter_block)
    desc = yt.text
    if yt.sources:          # the full list with links always goes here, ready to paste as a pinned comment
        (build / "sources.txt").write_text("Sources:\n" + "\n".join(yt.sources) + "\n", encoding="utf-8")
    if yt.sources_moved:
        log("   The description is long: build/sources.txt holds the source links (paste it as a pinned comment).")
    if not yt.credits_fit:
        warn("Not all photo credits fit in the YouTube description (5000 characters); see build/credits.json")
    write_credits(build / "credits.json")
    (build / "description.txt").write_text(desc + "\n", encoding="utf-8")
    thumb = make_thumbnail(project, clips, build)
    try:
        contact_sheet(final, plans, build / "contact_sheet.jpg")
    except YtautoError as exc:
        warn(f"contact sheet failed: {exc}")
    manifest = {
        "title": project.title, "description": desc, "tags": project.tags,
        "video": final.name, "captions": srt.name, "thumbnail": thumb.name if thumb else None,
        "duration_seconds": round(total, 2), "chapters": [{"start": s, "title": n} for s, n in marks],
        "youtube": project.youtube,
    }
    (build / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if not keep_cache:
        shutil.rmtree(work, ignore_errors=True)
    size = final.stat().st_size / 1e6
    log(f"Done in {time.time() - t0:.0f}s → {final} ({fmt_ts(total)}, {size:.1f} MB)")
    return final


def stable_seed(text: str) -> int:
    return int(stable_hash(text), 16) % 100000


def real_music_bed(project: Project, segs, total: float, music: dict, source: str):
    """Assemble real tracks (Openverse or a local library folder) following the scene moods."""
    from .music_library import assemble, incompetech_tracks, library_tracks, openverse_tracks

    cache = project.cache_dir
    seed = int(music.get("seed", 0))
    queries = music.get("queries") or {}
    found: dict[str, list] = {}

    def pick(mood: str, occurrence: int):
        if mood not in found:
            if source == "library":
                folder = project.resolve(music.get("library", "assets/music"))
                found[mood] = library_tracks(folder, mood) if folder.exists() else []
                if not found[mood]:
                    warn(f"music library: no tracks for mood '{mood}' in {folder}")
            elif source == "incompetech":
                used_titles = {t.title for lst in found.values() for t in lst}
                found[mood] = incompetech_tracks(mood, cache, want=1 + int(total // 420), seed=seed + stable_seed(project.title), avoid=used_titles)
            else:
                found[mood] = openverse_tracks(mood, cache, want=2, seed=seed, extra_query=queries.get(mood))
        lst = found[mood]
        # one track per mood; long videos rotate to a second track every few returns of that mood
        return lst[(occurrence // 3 + seed) % len(lst)] if lst else None

    # Real songs need room to breathe: fold mood sections shorter than 15 s into the previous section.
    merged: list[tuple[float, float, str]] = []
    for a, b, m in segs:
        if merged and (b - a < 15 or merged[-1][2] == m):
            merged[-1] = (merged[-1][0], b, merged[-1][2])
        else:
            merged.append((a, b, m))
    if len(merged) > 1 and merged[0][1] - merged[0][0] < 15:
        merged[1] = (0.0, merged[1][1], merged[1][2])
        merged.pop(0)
    segs = merged
    from .music_library import BANNED
    key = stable_hash("bed-v9", source, segs, round(total, 2), seed, queries, music.get("library"), sorted(BANNED))
    out = cache / "music" / f"bed_{key}.wav"
    meta = out.with_suffix(".json")
    if out.exists() and meta.exists():
        from .music_library import Track
        return out, [Track(**t) for t in json.loads(meta.read_text())]
    out.parent.mkdir(parents=True, exist_ok=True)
    log(f"   building music bed from {source} (" + ", ".join(sorted({m for _, _, m in segs})) + ")")
    out, used = assemble(total, segs, pick, out)
    meta.write_text(json.dumps([t.__dict__ for t in used]))
    return out, used


def mood_segments(project: Project, plans: list[ScenePlan], default: str) -> list[tuple[float, float, str]]:
    """Scene `mood:` → (start, end, mood). A scene without a mood keeps the previous one."""
    segs: list[tuple[float, float, str]] = []
    cur = default
    for p in plans:
        m = project.scenes[p.scene_index].raw.get("mood")
        if m:
            if m not in MOODS:
                warn(f"scene {p.scene_index + 1}: unknown mood {m!r} (use {', '.join(MOODS)})")
            else:
                cur = m
        if segs and segs[-1][2] == cur:
            segs[-1] = (segs[-1][0], p.start + p.duration, cur)
        else:
            segs.append((p.start, p.start + p.duration, cur))
    return segs


def _apply_sound_director(project: Project, plans: list[ScenePlan]) -> None:
    """Moods and effects from what each scene says (ytauto/sound_director.py). Hand-written mood:/sfx: win."""
    snd = project.settings.get("sound") or {}
    if snd.get("director", True) is False:
        return
    from .sound_director import direct
    order = [p.scene_index for p in plans]
    seen = list(dict.fromkeys(order))
    dur = {i: 0.0 for i in seen}
    for p in plans:
        dur[p.scene_index] += p.duration
    scenes = [project.scenes[i] for i in seen]
    moods, sfx, trans = direct([s.text or "" for s in scenes], [s.chapter for s in scenes],
                               [s.raw.get("mood") for s in scenes], [bool(s.sfx) for s in scenes],
                               durations=[dur[i] for i in seen])
    # a silent opening scene plays the mood of the first words, so the music doesn't change when the voice comes in
    k = next((i for i, sc in enumerate(scenes) if sc.text), 0)
    if k > 0 and not scenes[0].raw.get("mood"):
        moods[0] = moods[k] or scenes[k].raw.get("mood") or moods[0]
        for j in range(1, k + 1):
            if not scenes[j].raw.get("mood"):
                moods[j] = None      # the same mood simply continues
    n_fx = 0
    for s, m, fx, tr in zip(scenes, moods, sfx, trans):
        if m and not s.raw.get("mood"):
            s.raw["mood"] = m
        if fx and not s.sfx:
            s.sfx = fx
            n_fx += len(fx)
        s.raw["_transition"] = tr
    log(f"   sound director: {sum(1 for m in moods if m)} mood changes, {n_fx} effects "
        f"(from the script's own words; no transition sounds)")


def collect_sfx(project: Project, plans: list[ScenePlan]):
    """Scene `sfx` → (synth events, file events). Transition-style sounds are never included."""
    snd = project.settings.get("sound") or {}
    synth: list[tuple[float, str, float, float | None]] = []
    files: list[tuple[float, Path, float]] = []
    if snd.get("effects", True) is False:   # a project can switch every effect off with sound: {effects: false}
        return synth, files
    # No transition sounds, ever: no whoosh on cuts or chapter changes (the old `whoosh_on_cut` setting is ignored)
    # and any whoosh / swell / riser / glitch a script still lists is left out of the mix.
    dropped = 0
    for plan in plans:
        raw = project.scenes[plan.scene_index].sfx
        if not raw:
            continue
        items = raw if isinstance(raw, list) else [raw]
        for it in items:
            if isinstance(it, str):
                it = {"sound": it} if it in BUILTIN else {"file": it}
            at = it.get("at", 0)
            if not isinstance(at, str):   # seconds count from the first word when the scene carries the opening
                at = float(at) + float(project.scenes[plan.scene_index].raw.get("_lead") or 0)
            if isinstance(at, str):
                wt = find_word_time(at, plan.audio.words)
                if wt is None:
                    warn(f"scene {plan.scene_index + 1}: sfx cue {at!r} not found in narration")
                    wt = 0.0
                at = wt
            t = max(0.0, plan.start + float(at) + float(it.get("offset", 0)))
            vol = float(it.get("volume", 0.7))
            if it.get("sound"):
                if it["sound"] in TRANSITION:
                    dropped += 1
                    continue
                if it["sound"] not in BUILTIN:
                    warn(f"unknown built-in sound {it['sound']!r} (have: {', '.join(sorted(ALLOWED))})")
                    continue
                synth.append((t, it["sound"], vol, it.get("dur")))
            elif it.get("file"):
                if TRANSITION_FILE.search(Path(str(it["file"])).name):
                    dropped += 1
                    continue
                path = project.resolve(it["file"])
                if path.exists():
                    files.append((t, path, vol))
                else:
                    warn(f"sfx not found: {path}")
    if dropped:
        log(f"   left out {dropped} transition-style sound(s) the script listed (whoosh/swell/riser/glitch are never used)")
    return synth, files


def contact_sheet(video: Path, plans: list[ScenePlan], out: Path, cols: int = 4) -> Path | None:
    """One frame from the middle of each scene, tiled — a quick QC overview of the whole video."""
    times = [p.start + p.duration * 0.6 for p in plans][:48]
    if not times:
        return None
    tmp = out.parent / ".sheet"
    tmp.mkdir(exist_ok=True)
    frames = []
    for i, t in enumerate(times):
        f = tmp / f"{i:03d}.jpg"
        try:
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                 "-vf", f"scale=480:-2,drawtext=text='{i + 1}':x=10:y=10:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6", f])
            frames.append(f)
        except YtautoError:
            pass
    if not frames:
        return None
    rows = -(-len(frames) // cols)
    run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", tmp / "%03d.jpg",
         "-vf", f"tile={cols}x{rows}:padding=4:color=black", "-frames:v", "1", "-q:v", "3", out])
    for f in frames:
        f.unlink()
    tmp.rmdir()
    return out


def _slug(s: str) -> str:
    out = "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-")
    while "--" in out:
        out = out.replace("--", "-")
    return out[:80] or "video"


def _headline(text: str) -> tuple[str, str]:
    """A title cut into two or three short lines for a thumbnail, and the line to highlight (the last one)."""
    words = re.sub(r"[^\w\s'’,-]", "", str(text)).upper().split()
    lines: list[str] = []
    for w in words:
        if lines and len(lines[-1]) + 1 + len(w) <= 11:
            lines[-1] += " " + w
        else:
            lines.append(w)
    lines = lines[:3]
    return "|".join(lines), (lines[-1] if len(lines) > 1 else "")


def thumbnail_design(project: Project, clips: list[Path]) -> dict | None:
    """What the thumbnail shows. `thumbnail.design` in script.yaml is used as written (see remotion/src/Thumbnail.tsx).
    Without one a design is made from the video itself: the headline from `thumbnail.text` (or the title), and
    either the animals the video uses most, big, on a bright backdrop, or a frame of the video behind the words."""
    cfg = project.thumbnail or {}
    if isinstance(cfg.get("designs"), dict) and cfg["designs"]:      # several designs; `use` names the one in force
        name = cfg.get("use") if cfg.get("use") in cfg["designs"] else next(iter(cfg["designs"]))
        return dict(cfg["designs"][name])
    if isinstance(cfg.get("design"), dict):
        return dict(cfg["design"])
    headline, accent = _headline(cfg.get("text") or project.title)
    design: dict = {"headline": headline, "accent": cfg.get("accent", accent), "side": "left"}
    if cfg.get("kicker"):
        design["kicker"] = cfg["kicker"]
    counts: dict[str, int] = {}
    try:
        from .sprites import SETS, sprite_ready
        for sc in project.scenes:
            for v in sc.visuals:
                if isinstance(v, dict) and v.get("remotion") == "OceanScene":
                    for a in (v.get("props") or {}).get("actors") or []:
                        c = a.get("creature")
                        if c in SETS and not a.get("silhouette"):
                            counts[c] = counts.get(c, 0) + 1
        picks = []
        for c, _n in sorted(counts.items(), key=lambda kv: -kv[1]):
            view = next((v for v in ("three_quarter", "side") if v in SETS[c] and sprite_ready(c, v)), None)
            if view and c.rstrip("0123456789") not in {p[0].rstrip("0123456789") for p in picks}:
                picks.append((c, view))
            if len(picks) == 2:
                break
    except Exception:  # noqa: BLE001
        picks = []
    if picks:
        design["backdrop"] = "sea"
        design["actors"] = [{"creature": picks[0][0], "view": picks[0][1], "x": 0.70, "y": 0.62, "w": 0.68}]
        if len(picks) > 1:
            design["actors"].insert(0, {"creature": picks[1][0], "view": picks[1][1], "x": 0.80, "y": 0.22, "w": 0.44,
                                        "flip": True, "dim": 0.1, "blur": 1.2})
    elif cfg.get("image") or clips:
        design["photo_file"] = str(project.resolve(cfg["image"])) if cfg.get("image") else None
        design["backdrop"] = "night"
    else:
        design["backdrop"] = "night"
    return design


def render_thumbnail(project: Project, design: dict, clips: list[Path], out: Path) -> Path:
    """Draw the thumbnail design as a 1280x720 JPG (Remotion still)."""
    cfg = project.thumbnail or {}
    rdir = REPO_ROOT / "remotion"
    if not (rdir / "node_modules").exists() and os.environ.get("YTAUTO_REMOTION_DIR"):
        rdir = Path(os.environ["YTAUTO_REMOTION_DIR"])
    if not (rdir / "node_modules").exists():
        raise YtautoError("Remotion is not installed")
    design = dict(design)
    work = project.cache_dir / "thumb"
    work.mkdir(parents=True, exist_ok=True)
    photo = design.pop("photo_file", None)
    own = design.get("actors") or design.get("photo") or design.get("images") or design.get("look") == "noir"
    if (photo or clips) and not own:
        # a frame of the video (or the project's own picture) behind the words; a design that brings its own pictures
        # (animals, a photo, cut-outs on black) is left exactly as written
        staged = rdir / "public" / "ytauto" / f"thumb_{stable_hash(str(project.root), str(photo))[:10]}.jpg"
        staged.parent.mkdir(parents=True, exist_ok=True)
        if photo:
            run(["ffmpeg", "-y", "-v", "error", "-i", photo, "-frames:v", "1", "-q:v", "2", staged])
        else:
            clip_i = min(int(cfg.get("from_clip", 0)), len(clips) - 1)
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(cfg.get("at", 1.0)), "-i", clips[clip_i], "-frames:v", "1", "-q:v", "2", staged])
        design["photo"] = f"ytauto/{staged.name}"
    # pictures kept with the project (thumbnail/…: real photos, cut out and toned) are put where the page can load them
    def stage(rel: str) -> str:
        src = project.resolve(rel)
        if not src.exists():
            raise YtautoError(f"thumbnail picture not found: {src}")
        dst = rdir / "public" / "ytauto" / "thumb" / f"{stable_hash(str(src.resolve()), src.stat().st_size)[:10]}{src.suffix}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        return f"ytauto/thumb/{dst.name}"
    design["images"] = [{**{k: v for k, v in im.items() if k != "file"}, "image": stage(im["file"])} if im.get("file") else im
                        for im in design.get("images") or []]
    if isinstance(design.get("photo"), dict) and design["photo"].get("file"):
        design["photo"] = {**{k: v for k, v in design["photo"].items() if k != "file"}, "image": stage(design["photo"]["file"])}
    comp = "ThumbnailNoir" if design.pop("look", None) == "noir" else "Thumbnail"
    props = work / "thumbnail.props.json"
    props.write_text(json.dumps(design))
    png = work / "thumbnail.png"
    cmd = ["npx", "remotion", "still", "src/index.ts", comp, str(png.resolve()), f"--props={props.resolve()}", "--log=error"]
    if os.environ.get("YTAUTO_CHROME"):
        cmd.append(f"--browser-executable={os.environ['YTAUTO_CHROME']}")
    run(cmd, cwd=rdir)
    run(["ffmpeg", "-y", "-v", "error", "-i", png, "-frames:v", "1", "-q:v", "2", out])
    return out


def make_thumbnail(project: Project, clips: list[Path], build: Path) -> Path | None:
    """1280x720 JPG. The designed thumbnail (big 3D animals or a frame of the video, a short heavy headline with one
    highlighted word); if that cannot be drawn, the plain one: a frame of the video with the text over it."""
    cfg = project.thumbnail or {}
    if cfg is False:
        return None
    out = build / "thumbnail.jpg"
    try:
        design = thumbnail_design(project, clips)
        if design:
            return render_thumbnail(project, design, clips, out)
    except Exception as exc:  # noqa: BLE001 — the plain thumbnail below is always possible
        # the reason is at the end of what the renderer printed, so that is the part shown
        why = " ".join(str(exc).split())
        warn(f"DESIGNED THUMBNAIL NOT DRAWN, the plain one is used instead: {why[:120]} … {why[-420:] if len(why) > 540 else why[120:]}")
    if not clips and not cfg.get("image"):
        return None
    text = cfg.get("text", project.title)
    if cfg.get("image"):
        src = ["-i", project.resolve(cfg["image"])]
    else:
        clip_i = min(int(cfg.get("from_clip", 0)), len(clips) - 1)
        src = ["-ss", str(cfg.get("at", 1.0)), "-i", clips[clip_i]]
    font = find_font(bold=True)
    txt = project.cache_dir / "text" / f"thumb_{stable_hash(text)}.txt"
    txt.parent.mkdir(parents=True, exist_ok=True)
    # Simple word wrap at ~18 chars per line for punchy thumbnails.
    lines, cur = [], ""
    for w in str(text).split():
        if cur and len(cur) + 1 + len(w) > 18:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    txt.write_text("\n".join(lines[:4]), encoding="utf-8")
    size = int(cfg.get("font_size", 110 if len(lines) <= 2 else 86))
    color = cfg.get("color", "white")
    fontopt = f"fontfile='{font}':" if font else ""
    vf = ("scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=brightness=-0.12:saturation=1.3,"
          f"drawtext={fontopt}textfile='{txt}':fontsize={size}:fontcolor={color}:line_spacing=10:"
          f"borderw=8:bordercolor=black:x=60:y=(h-text_h)/2")
    try:
        run(["ffmpeg", "-y", "-v", "error", *src, "-frames:v", "1", "-vf", vf, "-q:v", "2", out])
        return out
    except YtautoError as exc:
        warn(f"thumbnail failed: {exc}")
        return None
