"""Speaker-match server (run with the voice engine's Python, which has torch and transformers):

    $YTAUTO_QWEN_PYTHON tools/voice_server.py <reference narration pack | one clip .wav> <first words of the reference opening>

Reads audio paths on stdin; answers "<match to the reference opening> <match to the centre of all reference
passages>" per line (cosine similarity of WavLM speaker embeddings, 1.0 = the same voice). The reference is a
narration the channel owner approved (by default the orca video's, whose opening passage is the owner's "real Ryan").
Started for you by tools/voicematch.py; you do not run it by hand.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch
from transformers import AutoFeatureExtractor, WavLMForXVector

ref_dir, ref_start = Path(sys.argv[1]), sys.argv[2]
key = hashlib.sha256(f"{ref_dir.resolve()}|{ref_start}".encode()).hexdigest()[:12]
cache = ref_dir.parent / ".cache" / f"voice_ref_{key}.npz"
fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv")
model = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv").eval()
torch.set_num_threads(2)


def load(f) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def emb(x: np.ndarray) -> np.ndarray:
    """Long passages: the mean of the embeddings of 8 s windows (the model was trained on short clips)."""
    win, outs = 16000 * 8, []
    for i in range(0, max(1, len(x) - win // 2), win):
        seg = x[i:i + win]
        if len(seg) < 16000 * 2:
            continue
        inp = fe(seg, sampling_rate=16000, return_tensors="pt", padding=True)
        with torch.no_grad():
            e = model(**inp).embeddings[0]
        outs.append(torch.nn.functional.normalize(e, dim=-1).numpy())
    v = np.mean(outs, axis=0)
    return v / np.linalg.norm(v)


if ref_dir.is_file():                  # one clip (e.g. voices/ryan-opening.wav): it is both the opening and the centre
    r1 = rc = emb(load(ref_dir))
elif cache.exists():
    z = np.load(cache)
    r1, rc = z["r1"], z["rc"]
else:
    items = []
    for j in sorted(ref_dir.glob("scene_*.json")):
        t = " ".join(w["text"] for w in json.loads(j.read_text()).get("words", []))
        if j.with_suffix(".flac").exists():
            items.append((t, j.with_suffix(".flac")))
    E = {f: emb(load(f)) for _, f in items}
    r1 = E[next(f for t, f in items if t.replace(",", "").startswith(ref_start.replace(",", "")))]
    rc = np.mean(list(E.values()), axis=0)
    rc /= np.linalg.norm(rc)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, r1=r1, rc=rc)
print("ready", flush=True)
for line in sys.stdin:
    p = line.strip()
    try:
        e = emb(load(p))
        print(f"{float(e @ r1):.4f} {float(e @ rc):.4f}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"0 0 {exc}", flush=True)
