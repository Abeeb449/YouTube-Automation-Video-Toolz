"""Every recorded passage measured: its pace against its natural length, the longest pause inside a sentence,
the pauses between sentences, and the narrator's pitch and tone movement.

    python tools/narration_check.py projects/<slug> [home pitch in Hz, default 124 for Ryan]

Flags: PAUSE (a pause inside a sentence over 0.25 s), SLOW (over 1.12x natural length: it drags), FAST (under
0.86x: rushed), PITCH (more than 1.5 semitones off the narrator's home pitch: another register), FLAT (the tone
moves less than 5 semitones). Record flagged passages again with tools/retake.py.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import yaml  # noqa: E402

from ytauto import tts  # noqa: E402


def main() -> None:
    project = Path(sys.argv[1])
    home = float(sys.argv[2]) if len(sys.argv) > 2 else 124.0
    texts = [s["text"] for s in yaml.safe_load((project / "script.yaml").read_text(encoding="utf-8"))["scenes"]]
    norm = lambda s: "".join(c for c in s.lower() if c.isalnum())  # noqa: E731
    pack = {norm(" ".join(w["text"] for w in json.loads(j.read_text())["words"])): j.with_suffix(".flac")
            for j in (project / "narration").glob("scene_*.json")}
    paces, inner_max, flagged = [], 0.0, 0
    for i, t in enumerate(texts, 1):
        f = pack.get(norm(t))
        if not f:
            print(f"P{i:02d} not recorded"); flagged += 1
            continue
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(f), "-af", "silencedetect=n=-40dB:d=0.1", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
        lens = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r)]
        d = tts.ffprobe_duration(f)
        inner = sorted((x for s, x in zip(starts, lens) if s > 0.05 and s + x < d - 0.05), reverse=True)
        nb = tts.sentence_breaks(t)
        breaks, rest = inner[:nb], inner[nb:]
        hz, swing = tts.voice_tone(f) or (home, 0.0)
        pace = tts.speech_seconds(f) / tts.expected_seconds(t)
        flags = [name for name, bad in (("PAUSE", bool(rest) and rest[0] > 0.25), ("SLOW", pace > 1.12), ("FAST", pace < 0.86),
                                        ("PITCH", abs(12 * math.log2(hz / home)) > 1.5), ("FLAT", swing < 5.0)) if bad]
        flagged += bool(flags)
        paces.append(pace)
        inner_max = max(inner_max, rest[0] if rest else 0.0)
        print(f"P{i:02d} pace {pace:.2f}  pause in a sentence {rest[0] if rest else 0:.2f}s  breaks {[round(x, 2) for x in breaks]}  "
              f"{hz:.0f} Hz swing {swing:.1f}  {' '.join(flags)}  | {t[:50]}")
    if paces:
        print(f"\n{len(paces)} passages · pace {min(paces):.2f}-{max(paces):.2f} (mean {sum(paces) / len(paces):.2f}) · "
              f"longest pause inside a sentence {inner_max:.2f}s · {flagged} flagged")


if __name__ == "__main__":
    main()
