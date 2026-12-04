"""Every shot's cue words resolved against the REAL narration: cut words not found, shots shorter than 1.2 s,
and labels that would be on screen for less than 1.5 s before their shot ends.

    python tools/cuecheck.py projects/<slug>

Run it after every new recording: a brisker read shortens shots, and a label that lands late may no longer be read.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from ytauto.config import load_project  # noqa: E402
from ytauto.cues import find_word_time, resolve_cues  # noqa: E402
from ytauto.pipeline import narrate  # noqa: E402
from ytauto.tts import lead_in  # noqa: E402

READ = 1.5        # seconds a label needs on screen to be read


def main() -> None:
    proj = load_project(sys.argv[1], {})
    audios = narrate(proj)
    st = proj.settings
    audios[0] = lead_in(audios[0], float(st.get("intro") or 0), proj.cache_dir / "tts")
    short, late, n = [], [], 0
    for si, (sc, au) in enumerate(zip(proj.scenes, audios), 1):
        dur = au.duration + float(st["padding"])
        cuts = [0.0]
        for v in sc.visuals[1:]:
            c = v.get("cut")
            t = find_word_time(c, au.words) if isinstance(c, str) else float(c)
            if t is None:
                print(f"P{si}: cut word not found: {c!r}")
            cuts.append(max(0.0, (t or 0) - 0.08))
        cuts.append(dur)
        for vi, v in enumerate(sc.visuals):
            d = cuts[vi + 1] - cuts[vi]
            n += 1
            if d < 1.2:
                short.append(f"{si}.{vi + 1} ({d:.2f}s)")
            props = resolve_cues(v.get("props") or {}, au.words, cuts[vi], d, where=f"{si}.{vi + 1}")
            for g in props.get("gfx") or []:
                at = g.get("at")
                if g.get("type") in ("tag", "note", "measure", "count", "timer", "stamp") and isinstance(at, (int, float)):
                    end = g["out"] if isinstance(g.get("out"), (int, float)) else d
                    if end - at < READ:
                        late.append(f"{si}.{vi + 1} {g['type']} {str(g.get('text') or g.get('label') or '')[:30]!r} ({end - at:.1f}s)")
    print(f"{n} shots checked")
    print("shorter than 1.2 s:", short or "none")
    print(f"on screen for less than {READ} s:", *(late or ["none"]), sep="\n  ")


if __name__ == "__main__":
    main()
