"""The whole narration as one MP3, passages in script order with the video's breath between them: the file the
owner listens to (and approves) before anything is rendered.

    python tools/narration_mp3.py projects/<slug> <out.mp3> [gap seconds, default 0.55]
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


def main() -> None:
    project, out = Path(sys.argv[1]), Path(sys.argv[2])
    gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.55
    norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())[:60]  # noqa: E731
    by = {}
    for j in (project / "narration").glob("scene_*.json"):
        by[norm(" ".join(w["text"] for w in json.loads(j.read_text()).get("words", [])))] = j.with_suffix(".flac")
    texts = [s["text"] for s in yaml.safe_load((project / "script.yaml").read_text(encoding="utf-8"))["scenes"]]
    files, missing = [], []
    for i, t in enumerate(texts, 1):
        f = by.get(norm(t))
        (files.append(f) if f else missing.append(i))
    if missing:
        sys.exit(f"passages not recorded: {missing}")
    with tempfile.TemporaryDirectory() as td:
        silence = Path(td) / "gap.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(gap), str(silence)], check=True)
        lst = Path(td) / "list.txt"
        lines = []
        for k, f in enumerate(files):
            wav = Path(td) / f"p{k:03d}.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-ar", "24000", "-ac", "1", str(wav)], check=True)
            lines += [f"file '{wav}'", f"file '{silence}'"]
        lst.write_text("\n".join(lines[:-1]) + "\n")        # no gap after the last passage
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:a", "libmp3lame",
                        "-b:a", "192k", str(out)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True).stdout or 0)
    print(f"{len(files)} passages → {out} ({dur / 60:.1f} min)")


if __name__ == "__main__":
    main()
