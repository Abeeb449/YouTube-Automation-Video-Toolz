"""Voice match of every recorded passage against the channel's approved narrator (tools/voicematch.py).

    python tools/voice_match.py projects/<slug>

The target is an average of about 0.98 against the reference centre with no passage far below the rest (the
approved orca narration scores 0.984 against itself). Record the weakest passages again with tools/retake.py.
"""
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from voicematch import VoiceMatch, reference_for  # noqa: E402


def main() -> None:
    project = Path(sys.argv[1])
    texts = [s["text"] for s in yaml.safe_load((project / "script.yaml").read_text(encoding="utf-8"))["scenes"]]
    norm = lambda s: "".join(c for c in s.lower() if c.isalnum())[:60]  # noqa: E731
    pack = {norm(" ".join(w["text"] for w in json.loads(j.read_text())["words"])): j.with_suffix(".flac")
            for j in (project / "narration").glob("scene_*.json")}
    vm = VoiceMatch(reference_for(project))
    rows = []
    for i, t in enumerate(texts, 1):
        f = pack.get(norm(t))
        if not f:
            print(f"P{i:02d}: not recorded")
            continue
        m, a, b = vm.score(f)
        rows.append((i, a, b))
        print(f"P{i:02d}  vs opening {a:.3f}  vs reference centre {b:.3f}  {f.name}")
    vm.close()
    if rows:
        A = [r[1] for r in rows]
        B = [r[2] for r in rows]
        print(f"\n{len(rows)} passages · vs opening: mean {sum(A) / len(A):.3f} min {min(A):.3f} · "
              f"vs reference centre: mean {sum(B) / len(B):.3f} min {min(B):.3f}")
        weak = sorted(rows, key=lambda r: r[2])[:8]
        print("weakest:", ", ".join(f"P{i} {b:.3f}" for i, _, b in weak))


if __name__ == "__main__":
    main()
