"""How much a recording sounds like the channel's approved narrator, for tools/voice_match.py, retake.py and
tone_samples.py. The reference defaults to the orca video's narration (its opening passage is the owner's
"real Ryan"); set YTAUTO_VOICE_REF (a narration/ folder) and YTAUTO_VOICE_REF_START (the first words of its opening
passage) to measure against another approved narration."""
import os
import subprocess
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REF = os.environ.get("YTAUTO_VOICE_REF", str(REPO / "projects/two-orcas-great-white-coast/narration"))
REF_START = os.environ.get("YTAUTO_VOICE_REF_START", "In May 2017")
PY = os.environ.get("YTAUTO_QWEN_PYTHON", "/opt/tts-qwen/bin/python")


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
