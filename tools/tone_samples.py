"""One passage recorded in several tones, through the narration's own path, for the owner to choose from before the
whole narration is recorded.

    python tools/tone_samples.py projects/<slug> 1 <out dir> tones.json

tones.json maps a name to the narrator's direction (an empty string = no direction), for example:
    {"A-plain": "", "B-suspense": "A gripping true-story documentary narrator: a low, serious voice with quiet
     suspense and tension. Steady, flowing and natural, at a brisk storytelling pace. Never stretch a word and never
     pause in the middle of a sentence."}
Writes <name>.mp3 for each and prints its length against natural, pitch, pauses and voice match. Send the MP3s to
the owner; put the chosen direction in direct.py's settings (voice.instruct) and record the narration. The chosen
sample's take can be kept as that passage's take (see agent/SYSTEM_PROMPT.md, "Narration").
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
from voicematch import VoiceMatch, reference_for  # noqa: E402

from ytauto import tts  # noqa: E402
from ytauto.config import load_project  # noqa: E402
from ytauto.sound_director import direct_narration  # noqa: E402


def main() -> None:
    P, n, out = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    tones = json.loads(Path(sys.argv[4]).read_text())
    out.mkdir(parents=True, exist_ok=True)
    proj = load_project(str(P), {})
    direct_narration(proj)
    st = proj.settings
    text = proj.scenes[n - 1].text
    vm = VoiceMatch(reference_for(P))
    for name, instruct in tones.items():
        t, v, sst = tts.narration_inputs(text, {**st["voice"], "instruct": instruct or None}, st)
        raw = out / f"{name}.raw.wav"
        for old in out.glob(f"{name}.*"):
            old.unlink()
        tts.synthesize(t, v, raw)
        tts.guard_take(t, v, raw)
        if v.get("pitch_hz"):
            tts.match_pitch(raw, float(v["pitch_hz"]))
        tts.level_take(raw)
        wav = tts.tighten(raw, float(v.get("max_pause") or 0.2), float(v.get("sentence_pause") or 0.7), breaks=tts.sentence_breaks(t))
        if v.get("home_hz"):
            wav = tts.settle_pitch(wav, float(v["home_hz"]))
        final = out / f"{name}.wav"
        shutil.copyfile(wav, final)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-c:a", "libmp3lame", "-b:a", "192k", str(out / f"{name}.mp3")], check=True)
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(final), "-af", "silencedetect=n=-38dB:d=0.12", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        pauses = [round(float(x), 2) for x in re.findall(r"silence_duration: ([\d.]+)", r)]
        hz, swing = tts.voice_tone(final) or (0, 0)
        print(f"{name}: {tts.ffprobe_duration(final):.1f}s ({tts.speech_seconds(raw) / tts.expected_seconds(t):.2f}x natural before "
              f"trimming), {hz:.0f} Hz swing {swing:.1f}, pauses {pauses}, match {vm.score(final)[0]:.3f}", flush=True)
    tts.shutdown_workers()
    vm.close()


if __name__ == "__main__":
    main()
