"""Record chosen passages again, several takes each, and keep the best one.

    python tools/retake.py projects/<slug> 7,15,34 [takes per passage, default 4]

A take is kept when it passes the engine's own take check (natural pace, the narrator's pitch and rise and fall,
no stall), sits at a natural pace AS HEARD (0.90-1.10x once the pauses inside sentences are cut, the way the narration
is made), says every word cleanly IN ITS FINISHED FORM (tts.finish_take: trimmed and, with voice.match, matched to the
chosen passage, exactly what the viewer hears; tts.word_faults), and among those, sounds most like the approved
narrator (tools/voicematch.py). With voice.match the pitch level and rise and fall do not rule a take out: the match
sets them. A take with a wrong, dropped or blurred word is never kept while a clean one exists; when none is clean the
passage is reported as WORD FAULT, so record it again with another SEED_BASE.

The passage's current take is found by the engine's own key (the cache can hold older takes of the same words in
other tones), its files are removed from the cache and from narration/, and the narration is packed again.
Env: SEED_BASE (change it for a fresh set of takes), YTAUTO_WHISPER_MODEL=medium.en (word check; small.en is quicker
and less strict).
Run it in the background: about 1 to 1.5 minutes per take on 4 CPUs. Commit narration/ afterwards.
"""
import math
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
from voicematch import VoiceMatch, reference_for  # noqa: E402

from ytauto import tts  # noqa: E402
from ytauto.config import load_project  # noqa: E402
from ytauto.pipeline import narrate  # noqa: E402
from ytauto.sound_director import direct_narration  # noqa: E402
from ytauto.utils import YtautoError, log  # noqa: E402


def main() -> None:
    P = Path(sys.argv[1])
    nums = [int(x) for x in sys.argv[2].split(",")]
    N = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    cache, pack = P / ".cache" / "tts", P / "narration"

    proj = load_project(str(P), {})
    direct_narration(proj)
    st = proj.settings
    targets = []
    for n in nums:
        sc = proj.scenes[n - 1]
        t, v, sst = tts.narration_inputs(sc.text, {**st["voice"], **(sc.voice or {})}, st)
        items, key = tts._scene_items(t, v, sst, sc.duration)
        says = [it for it in items if it[0] == "say"]
        if len(says) != 1:
            sys.exit(f"P{n}: recorded as {len(says)} takes; this tool handles one take per passage (told delivery)")
        targets.append((n, f"scene_{key}", "sent_" + tts._take_key({**v, **says[0][2]}, says[0][1])))
    print("targets:", targets, flush=True)
    for n, scene, sent in targets:
        for g in list(cache.glob(sent + "*")) + list(cache.glob(scene + "*")) + list(pack.glob(scene + "*")):
            g.unlink()

    vm = VoiceMatch(reference_for(P))
    report = []
    seed0 = int(os.environ.get("SEED_BASE", "9100"))

    def choose(text, voice, raw, tries=4):
        exp = tts.expected_seconds(text)
        target = float(voice.get("pitch_hz") or voice.get("home_hz") or 0)
        told = voice.get("delivery") == "told"
        matched = bool(told and voice.get("match"))      # pitch level and rise and fall are set by the match
        usual = float(voice.get("pace") or (1.0 if voice.get("reference") else 1.1))
        band = (usual * tts.PACE_BAND[0], usual * tts.PACE_BAND[1]) if voice.get("pace") else (tts.TAKE_BAND[0], tts.TOLD_SLOW if told else tts.TAKE_BAND[1])
        PB = float(voice.get("pitch_band") or tts.PITCH_BAND)
        MP = 1.5 if told else tts.MAX_PAUSE
        smin, smax = 0.0, max(tts.SWING_MAX, float(voice.get("swing") or 0) + 3.0)
        if voice.get("swing_band"):
            smin, smax = (float(x) for x in voice["swing_band"])

        def measure(p):
            off, swing = 0.0, 0.0
            if target:
                tone = tts.voice_tone(p)
                off, swing = (12 * math.log2(tone[0] / target), tone[1]) if tone else (99.0, 0.0)
            took = tts.speech_seconds(p) if target else tts.ffprobe_duration(p)
            return took / exp, tts.longest_pause(p), off, swing

        def words(c):
            """(share of the words heard, faults) in the take's finished form: levelled, trimmed, matched."""
            fin_in = c.with_name(f"{c.stem}.fin.wav")
            shutil.copyfile(c, fin_in)
            if voice.get("engine") in ("qwen", "chatterbox") and voice.get("level") is not False:
                tts.level_take(fin_in)
            fin = tts.finish_take(fin_in, text, voice)
            h = tts.heard_words(fin)
            out = (tts.said_share(text, h), tts.word_faults(text, h, fin)) if h else (1.0, [])
            for g in c.parent.glob(f"{c.stem}.fin*"):
                g.unlink(missing_ok=True)
            return out

        def good(m):
            tone_ok = matched or (abs(m[2]) <= PB and smin <= m[3] <= smax)
            return band[0] <= m[0] <= band[1] and m[1] <= MP and tone_ok

        def score(m):
            pb, lo, hi = (PB + 3.0, 0.0, smax + 4.0) if matched else (PB, smin, smax)
            return (abs(math.log(max(m[0], 0.05) / usual)) + (1.0 + m[1] if m[1] > MP else 0.0)
                    + (0.5 * abs(m[2]) if abs(m[2]) > pb else 0.1 * abs(m[2]))
                    + (0.15 * (m[3] - hi) + 0.3 if m[3] > hi else 0.0) + (0.2 * (lo - m[3]) + 0.3 if m[3] < lo else 0.0))

        cands = [raw.with_name(f"{raw.stem}.cand0.wav")]
        shutil.copyfile(raw, cands[0])
        for k in range(1, N):
            alt = raw.with_name(f"{raw.stem}.cand{k}.wav")
            try:
                tts.synthesize(text, {**voice, "seed": seed0 + 131 * k + len(text)}, alt)
                cands.append(alt)
            except YtautoError as exc:
                print("   take failed:", exc, flush=True)
        rows = []
        for c in cands:
            m = measure(c)
            said, faults = words(c)
            clean = said >= tts.SAID_MIN and not faults
            s = vm.score(c)
            tw = tts.tighten(c, float(voice.get("max_pause") or 0.2), float(voice.get("sentence_pause") or 0.7),
                             breaks=tts.sentence_breaks(text))
            tp = tts.speech_seconds(tw) / exp
            if tw != c:
                tw.unlink(missing_ok=True)
            ok = clean and good(m) and 0.90 <= tp <= 1.10
            rows.append({"c": c, "good": ok, "clean": clean, "sim": s, "tp": tp, "faults": faults,
                         "score": score(m) + 4 * abs(math.log(tp)) + (12 * math.log(tp / 1.10) if tp > 1.10 else 0.0)})
            print(f"   {text[:40]!r} {c.name[-9:-4]}: pace {m[0]:.2f} heard {tp:.2f} pitch {m[2]:+.1f} swing {m[3]:.1f} "
                  f"words {'clean' if clean else 'FAULT ' + '; '.join(faults)[:80]} passes {ok} match {s[0]:.3f}", flush=True)
        passing = [r for r in rows if r["good"]]
        pool = [r for r in rows if r["clean"]] or rows      # a wrong word is never kept while a clean take exists
        best = max(passing, key=lambda r: r["sim"][0]) if passing else min(pool, key=lambda r: r["score"] - 20 * (r["sim"][0] - 0.97))
        shutil.copyfile(best["c"], raw)
        for c in cands:
            c.unlink(missing_ok=True)
        report.append((text[:60], "passes" if best["good"] else ("closest" if best["clean"] else "WORD FAULT: " + "; ".join(best["faults"])),
                       round(best["sim"][0], 3), round(best["tp"], 2)))
        log(f"   kept take {rows.index(best)} of {len(rows)} (match {best['sim'][0]:.3f}, heard pace {best['tp']:.2f}, "
            f"{'checks pass' if best['good'] else 'words clean, closest' if best['clean'] else 'WORD FAULT, record again'}): {text[:60]}")

    tts.guard_take = choose
    narrate(load_project(str(P), {}), pack=True)
    vm.close()
    print("\nKEPT (passage, result, match, heard pace):")
    for r in report:
        print(" ", r)


if __name__ == "__main__":
    main()
