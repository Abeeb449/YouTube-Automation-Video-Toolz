"""Still frames of chosen live 3D shots, to look at before anything is rendered for real.

    python tools/frames.py projects/<slug> <out dir> all            # every shot, 3 frames each, real narration timings
    python tools/frames.py projects/<slug> <out dir> 4.2,11.1 6      # two shots, 6 frames each
    python tools/frames.py projects/<slug> <out dir> all 3 --estimated   # before the narration exists: timings estimated

Real timings come from the recorded narration (python -m ytauto narrate; nothing is recorded again when it is there).
Estimated timings read the words of script.yaml at a narrator's pace, so the direction can be checked first.
Frames are written as r<scene>_<shot>_<k>.jpg (half size). Make sheets of them with tools/sheet.py.
Needs node + remotion (npm ci in remotion/) and a Chromium: set YTAUTO_CHROME to its path when Remotion cannot find one.
Env: J = parallel stills (default 3; keep it at 2 while the narration is being recorded), REBUNDLE=1 after engine edits.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import yaml  # noqa: E402

from ytauto import stage3d  # noqa: E402
from ytauto.cues import find_word_time, resolve_cues  # noqa: E402

R = REPO / "remotion"
PAD = 0.55        # the pause after each passage (settings.padding)
LEAD = 4.0        # music and picture before the first word


def estimated_words(text: str, lead: float):
    from ytauto.tts import Cue
    t, out = lead + 0.1, []
    for w in text.split():
        d = 0.27 + 0.035 * len(re.sub(r"\W", "", w))
        out.append(Cue(t, t + d, w))
        t += d + 0.04
        t += 0.5 if re.search(r"[.!?]$", w) else 0.18 if re.search(r"[,:;]$", w) else 0.0
    return out, t


def stage_photo(props: dict, project: Path) -> None:
    """A photo shot's picture is copied where the page can load it (the real render does the same)."""
    ph = props.get("photo")
    if not ph or str(ph.get("photo", "")).startswith(("ytauto/", "stock:", "http")):
        return
    src = project / ph["photo"]
    pub = R / "public" / "ytauto"
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, pub / src.name)
    ph["photo"] = f"ytauto/{src.name}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("out")
    ap.add_argument("shots", help='"all" or scene.shot numbers, e.g. 3.2,11.1')
    ap.add_argument("frames", nargs="?", type=int, default=3, help="frames per shot, spread through it")
    ap.add_argument("--estimated", action="store_true", help="estimate word timings instead of using the narration")
    a = ap.parse_args()
    project, out = Path(a.project), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    want = None if a.shots == "all" else {tuple(int(x) for x in w.split(".")) for w in a.shots.split(",")}

    if a.estimated:
        doc = yaml.safe_load((project / "script.yaml").read_text(encoding="utf-8"))
        pad = float((doc.get("settings") or {}).get("padding", PAD))
        timed = []
        for i, sc in enumerate(doc["scenes"]):
            words, end = estimated_words(sc["text"], LEAD if i == 0 else 0.0)
            timed.append((sc.get("visuals") or [sc["visual"]], words, end + pad))
    else:
        from ytauto.config import load_project
        from ytauto.pipeline import narrate
        from ytauto.tts import lead_in
        proj = load_project(str(project), {})
        audios = narrate(proj)
        st = proj.settings
        audios[0] = lead_in(audios[0], float(st.get("intro") or 0), proj.cache_dir / "tts")
        timed = [(sc.visuals, au.words, au.duration + float(st["padding"])) for sc, au in zip(proj.scenes, audios)]

    jobs = []
    for si, (visuals, words, dur) in enumerate(timed, 1):
        cuts = [0.0]
        for v in visuals[1:]:
            c = v.get("cut")
            t = find_word_time(c, words) if isinstance(c, str) else float(c)
            if t is None:
                print(f"shot {si}.{len(cuts) + 1}: cut word not found: {c!r}")
            cuts.append(max(0.0, (t or 0) - 0.08))
        cuts.append(dur)
        for vi, v in enumerate(visuals):
            if want is not None and (si, vi + 1) not in want:
                continue
            d = cuts[vi + 1] - cuts[vi]
            props = stage3d.with_models(resolve_cues(v["props"], words, cuts[vi], d, where=f"{si}.{vi + 1}"))
            stage_photo(props, project)
            props.update(durationInSeconds=round(d, 2), width=1920, height=1080, fps=30)
            pf = out / f"r{si:02d}_{vi + 1}.json"
            pf.write_text(json.dumps(props))
            print(f"shot {si}.{vi + 1}: {d:.1f}s")
            for k in range(a.frames):
                f = max(0, min(int(d * 30) - 1, int(d * 30 * (k + 0.5) / a.frames)))
                jobs.append((pf, out / f"r{si:02d}_{vi + 1}_{k}.jpg", f))

    bundle = out / "bundle"
    if not bundle.exists() or os.environ.get("REBUNDLE"):
        shutil.rmtree(bundle, ignore_errors=True)
        subprocess.run(["npx", "remotion", "bundle", "src/index.ts", f"--out-dir={bundle.resolve()}", "--log=error"], cwd=R, check=True)
    chrome = os.environ.get("YTAUTO_CHROME")
    if not chrome:      # a Chromium already on the machine (Playwright's), so Remotion does not try to download one
        found = sorted(Path("/opt/pw-browsers").glob("chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))
        chrome = str(found[-1]) if found else None

    def still(job):
        pf, img, frame = job
        cmd = ["npx", "remotion", "still", str(bundle.resolve()), "Shot3D", str(img.resolve()), f"--props={pf.resolve()}",
               f"--frame={frame}", "--gl=angle-egl", "--log=error", "--image-format=jpeg", "--jpeg-quality=82", "--scale=0.5"]
        if chrome:
            cmd.append(f"--browser-executable={chrome}")
        r = subprocess.run(cmd, cwd=R, capture_output=True, text=True)
        return None if r.returncode == 0 else f"FAILED {img.name}: {(r.stderr or r.stdout)[-300:]}"

    failed = 0
    with cf.ThreadPoolExecutor(int(os.environ.get("J", "3"))) as ex:
        for res in ex.map(still, jobs):
            if res:
                failed += 1
                print(res, flush=True)
    print(f"done: {len(jobs) - failed} of {len(jobs)} frames in {out}" + (f", {failed} FAILED" if failed else ""))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
