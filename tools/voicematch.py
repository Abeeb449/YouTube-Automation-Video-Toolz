"""How much a recording sounds like the channel's approved narrator, for tools/voice_match.py, retake.py and
tone_samples.py. The reference defaults to the channel's voice (voices/ryan-opening.wav, the passage the owner chose);
a project that matches its passages to a clip (settings.voice.match) is measured against that clip;
set YTAUTO_VOICE_REF (a narration/ folder or one .wav) and YTAUTO_VOICE_REF_START (the first words of its opening
passage) to measure against another approved narration."""
import os
import subprocess
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REF = os.environ.get("YTAUTO_VOICE_REF", str(REPO / "voices/ryan-opening.wav"))      # the channel's voice
REF_START = os.environ.get("YTAUTO_VOICE_REF_START", "In May 2017")
PY = os.environ.get("YTAUTO_QWEN_PYTHON", "/opt/tts-qwen/bin/python")


def reference_for(project) -> str:
    """The clip a project's passages are matched to (settings.voice.match, e.g. voices/ryan-opening.wav), when it has
    one; otherwise the default reference narration."""
    try:
        import yaml
        doc = yaml.safe_load((Path(project) / "script.yaml").read_text(encoding="utf-8"))
        name = ((doc.get("settings") or {}).get("voice") or {}).get("match")
        if name and not os.environ.get("YTAUTO_VOICE_REF"):
            rel = name if "/" in str(name) else f"voices/{name}"
            if (REPO / f"{rel}.wav").exists():
                return str(REPO / f"{rel}.wav")
    except Exception:  # noqa: BLE001
        pass
    return REF


class VoiceMatch:
    """score(path) -> (mean, match to the reference opening, match to the centre of the reference passages)."""

    def __init__(self, ref: str = REF, ref_start: str = REF_START):
        self.p = subprocess.Popen([PY, str(REPO / "tools" / "voice_server.py"), ref, ref_start], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        if self.p.stdout.readline().strip() != "ready":
            raise RuntimeError("the voice-match server did not start (needs torch + transformers in YTAUTO_QWEN_PYTHON)")
        self.lock = threading.Lock()

    def score(self, path) -> tuple[float, float, float]:
        with self.lock:
            self.p.stdin.write(f"{path}\n")
            self.p.stdin.flush()
            a, b = self.p.stdout.readline().split()[:2]
        a, b = float(a), float(b)
        return (a + b) / 2, a, b

    def close(self) -> None:
        if self.p.stdin:
            self.p.stdin.close()
        self.p.wait(timeout=30)
