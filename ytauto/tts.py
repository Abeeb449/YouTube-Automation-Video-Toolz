"""Text-to-speech engines and per-scene voiceover assembly.

Engines
-------
edge        Microsoft Edge neural voices via the free `edge-tts` package. Best free
            quality, needs internet. Voice ids like "en-US-AndrewNeural".
piper       Fully offline neural TTS (https://github.com/rhasspy/piper). Voice ids
            like "en_US-lessac-medium"; models are downloaded once and cached.
kokoro      Kokoro-82M (Apache 2.0 — free for commercial use). Excellent offline neural voices,
            ~4x faster than real time on CPU. Voices: bm_george, bm_lewis, am_onyx, am_michael…
            Blend voices with "bm_george:0.6,am_onyx:0.4".
qwen        Qwen3-TTS (Apache 2.0) — very natural; direct it in plain English per sentence ("hushed, awed"),
            invent a voice from a description, or clone one. Runs on CPU (slower than real time).
chatterbox  Chatterbox (MIT) — expressive, emotion exaggeration, voice cloning from a 5-10 s clip.
elevenlabs  Premium voices. Needs ELEVENLABS_API_KEY. Voice = ElevenLabs voice id.
espeak      Robotic but always-available offline fallback (espeak-ng).
"""
from __future__ import annotations

import asyncio
import json
import threading
import os
import re
import urllib.request
import wave
from dataclasses import dataclass, field
from pathlib import Path

from .utils import REPO_ROOT, YtautoError, ffprobe_duration, log, run, stable_hash, warn, which

SAMPLE_RATE = 48000

_failed_engines: set[str] = set()


@dataclass
class Cue:
    start: float
    end: float
    text: str


@dataclass
class SceneAudio:
    path: Path
    duration: float          # narration length (without trailing padding)
    cues: list[Cue]          # caption cues relative to the scene start
    words: list[Cue] = field(default_factory=list)  # per-word timings relative to the scene start


# --------------------------------------------------------------------------- text

_SENT_RE = re.compile(r"(?<=[.!?…])[\"')\]]*\s+")


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    parts = [p.strip() for p in _SENT_RE.split(text) if p.strip()]
    # Very long sentences sound fine but make huge captions; split them on commas/semicolons.
    out: list[str] = []
    for p in parts:
        if len(p) > 280:
            out.extend(x.strip() for x in re.split(r"(?<=[,;:])\s+", p) if x.strip())
        else:
            out.append(p)
    return out


_TAG_RE = re.compile(r"\[(pause|speed|emotion|voice|tone|reset)(?:\s+([^\]]+))?\]", re.I)


def strip_directives(text: str) -> str:
    """Narration text without [pause]/[speed …] tags (for captions, kinetic text, cue matching)."""
    return re.sub(r"\s+", " ", _TAG_RE.sub(" ", text)).strip()


def narration_inputs(text: str, voice: dict, st: dict) -> tuple[str, dict, dict]:
    """Apply the project's narration style before voicing a scene.

    settings.narration:
      natural  (default) the voice reads the script as written, the way it naturally speaks: [tone]/[pause] tags
               are dropped, no retakes, no pause editing, default model sampling.
      polished each sentence is listened back, re-voiced when a word breaks, pauses moved to punctuation
               (voice_polish mode "phrasing", ytauto/prosody.py), and [tone …] / [pause] tags are performed.
    """
    if str(st.get("narration", "natural")).lower() != "natural":
        return text, voice, st
    st = {**st, "voice_polish": {"enabled": False}, "sentence_gap": 0.0}
    voice = {k: v for k, v in voice.items() if k != "sampling"}
    voice["fluent"] = False
    if voice.get("delivery") == "steady" and voice.get("engine") == "qwen":
        # A steady read. Lines are recorded one at a time, and left alone the voice picks a different register for
        # each (a pitch that jumps up and down from line to line). So every line is recorded against one fixed clip
        # of the narrator (voices/<name>-steady.wav): same register, pace and energy from the first line to the last.
        anchor = steady_anchor(voice)
        if anchor and not voice.get("reference"):
            voice.update(reference=anchor["reference"], ref_text=anchor["text"], pitch_hz=anchor["pitch_hz"])
            if anchor["pace"]:
                voice["pace"] = anchor["pace"]           # how fast this narrator reads, against the expected length
            if anchor["swing"]:
                voice["swing"] = anchor["swing"]         # how far this narrator's tone moves
            voice["sampling"] = {"temperature": 0.3, "top_p": 0.8, "subtalker_temperature": 0.3}
        else:
            voice["sampling"] = {"temperature": 0.7, "top_p": 0.9, "subtalker_temperature": 0.7}
        voice.setdefault("max_pause", 0.25)      # no gap in the voice longer than this (seconds)
        voice["trim"] = "speech-v2"              # breaths and noise outside the words are taken out
    elif voice.get("delivery") == "told" and voice.get("engine") == "qwen":
        # A told read: how a person tells a true story. A whole paragraph is recorded in one go, so the tone rises and
        # falls inside each sentence and settles at each full stop, the way the voice naturally does, while the
        # register, the pace and the loudness stay the same from the first paragraph to the last. Measured on two
        # well-made documentaries: the tone moves 6 to 9 semitones inside a sentence, words come at about 210 a
        # minute while speaking, sentences are 0.7 s apart and a pause inside a sentence is seldom over 0.3 s.
        # A take is recorded again when it lands in another register, goes flat, stalls or says other words.
        name = str(voice.get("name") or "ryan").lower()
        voice.setdefault("home_hz", TOLD_HOME.get(name, 0))
        voice.setdefault("pitch_band", 3.0)          # further from home than this is another register: recorded again;
        #                                              inside it, the passage is settled onto the home pitch afterwards
        voice.setdefault("swing_band", [5.0, 12.5])
        voice.setdefault("check_words", True)
        voice.setdefault("max_pause", 0.20)          # inside a sentence: a breath at a comma, never a pause
        voice.setdefault("sentence_pause", 0.70)     # between sentences
        voice["trim"] = "told-v2"
        # voice.match (optional): a clip in voices/ (with its words in a .json beside it) whose pitch level, rise and
        # fall and pace every passage is matched to, e.g. "ryan-opening", the opening passage the owner chose as the
        # voice of the whole narration; voice.even_loudness (default on with match): the loudness evened inside each
        # passage. Applied to the recorded takes (match_voice), so it never records anything again.
        voice["fallback"] = None                     # one voice from the first word to the last: if it cannot record,
        #                                              the narration stops rather than fill in with another voice
        st["sentence_gap"] = float(voice["sentence_pause"])   # between two takes of one paragraph
    return strip_directives(text), voice, st


TOLD_HOME = {"ryan": 124.0, "aiden": 136.0}      # where each speaker's voice sits when it simply tells (median Hz)


def steady_anchor(voice: dict) -> dict | None:
    """The fixed clip a steady narration is recorded against: voices/<name>-steady.wav with its text and pitch in
    voices/<name>-steady.json. The path is kept relative to the repository, so recordings made on one machine are
    recognised on another."""
    name = re.sub(r"[^a-z0-9]+", "-", str(voice.get("name") or "ryan").lower()).strip("-")
    # voice.anchor names another clip in voices/ (a mood: ryan-dread, ryan-awe); a scene can name its own
    given = str(voice.get("anchor") or "")
    rel = given if "/" in given else "voices/" + re.sub(r"[^a-z0-9-]+", "-", (given or f"{name}-steady").lower())
    try:
        meta = json.loads((REPO_ROOT / f"{rel}.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    if not (REPO_ROOT / f"{rel}.wav").exists():
        return None
    return {"reference": f"{rel}.wav", "text": meta["text"], "pitch_hz": float(meta["pitch_hz"]),
            "pace": float(meta.get("pace") or 0), "swing": float(meta.get("swing") or 0)}


def parse_directives(text: str) -> list[tuple]:
    """Split narration into ("say", sentence, voice_overrides) and ("pause", seconds) items.

    Voice-direction tags, written inline in the script:
      [pause] / [pause 1.2]   silence (default 0.7 s) — dramatic beats
      [speed 0.85]            slower (or faster) delivery from here on
      [emotion 0.8]           Chatterbox exaggeration 0.25–1.0 (calm → intense); Kokoro: slight slow-down when > 0.6
      [voice bm_lewis]        switch voice from here on
      [tone hushed, awed]     Qwen3-TTS: describe how to say it, in plain English
      [reset]                 back to the scene's default voice settings
    Tags stay in effect until the end of the scene (or [reset]).
    """
    items: list[tuple] = []
    over: dict = {}
    pos = 0
    for m in list(_TAG_RE.finditer(text)) + [None]:
        chunk = text[pos:m.start()] if m else text[pos:]
        for sent in split_sentences(chunk):
            items.append(("say", sent, dict(over)))
        if not m:
            break
        pos = m.end()
        tag, arg = m.group(1).lower(), (m.group(2) or "").strip()
        try:
            if tag == "pause":
                items.append(("pause", float(arg) if arg else 0.7))
            elif tag == "speed":
                over["speed"] = float(arg)
            elif tag == "emotion":
                e = float(arg)
                over["exaggeration"] = e
                if "speed" not in over and e > 0.6:
                    over["speed_hint"] = round(1.0 - (e - 0.6) * 0.25, 3)
            elif tag == "voice":
                over["name"] = arg
            elif tag == "tone":  # Qwen3-TTS: plain-English direction, e.g. [tone whispered and tense]
                over["tone"] = arg
            elif tag == "reset":
                over = {}
        except ValueError:
            warn(f"ignoring malformed voice tag {m.group(0)!r}")
    # Kokoro/Edge have no emotion knob: map intensity to a slightly more deliberate pace.
    for it in items:
        if it[0] == "say" and "speed_hint" in it[2]:
            hint = it[2].pop("speed_hint")
            it[2].setdefault("speed", hint)
    return items


def polish(raw: Path, cfg: dict) -> Path:
    """Make generated speech flow like a person talking: trim the silence neural voices leave at the start/end,
    shorten long gaps inside a line (models often pause 0.8-1.3 s mid-sentence) to a natural breath, and
    optionally nudge the tempo. Cached next to the raw take, so re-tuning never re-voices anything."""
    if cfg.get("enabled") is False:
        return raw
    keep = float(cfg.get("keep_gap", 0.12))     # silence kept when a long gap is shortened
    longest = float(cfg.get("max_gap", 0.25))   # gaps longer than this get shortened
    tempo = float(cfg.get("tempo", 1.0))
    out = raw.with_name(f"{raw.stem}.p{stable_hash(keep, longest, tempo)[:6]}.wav")
    if out.exists():
        return out
    af = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse,"
          "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse,"
          f"silenceremove=stop_periods=-1:stop_threshold=-40dB:stop_duration={longest}:stop_silence={keep}")
    if abs(tempo - 1.0) > 0.005:
        af += f",atempo={tempo}"
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", af, "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", out])
    return out


_take_lock = threading.Lock()


def best_take(sent: str, voice: dict, raw: Path, pol: dict) -> Path:
    """Voice a sentence, listen back (prosody.analyse) and ask for another take while it hesitates mid-phrase or
    misreads words; keep the best take, then re-time its pauses so it only breathes at punctuation."""
    from . import prosody
    choice = raw.with_suffix(".take.json")
    best: Path | None = None
    if choice.exists():
        try:
            best = raw.with_name(json.loads(choice.read_text())["file"])
        except (ValueError, KeyError):
            best = None
    if best is None or not _fresh(best) or any(raw.parent.glob(f"{raw.stem}*.fallback")):
        retakes = int(pol.get("retakes", 2))
        prior = sorted(raw.parent.glob(f"{raw.stem}.t*.wav"))   # takes already made by an earlier run
        base = int(voice.get("seed") or pol.get("seed", 1234))
        cands = []
        for k in range(max(retakes, len(prior)) + 1):
            f = raw if k == 0 else raw.with_name(f"{raw.stem}.t{k}.wav")
            if not _fresh(f):
                if k > retakes:
                    break
                synthesize(sent, {**voice, "seed": base + 101 * k}, f)
            try:
                with _take_lock:
                    an = prosody.analyse(f, sent)
            except Exception as exc:  # noqa: BLE001 — no whisper: keep the first take
                warn(f"take check unavailable ({str(exc)[:100]})")
                cands.append((0.0, k, f, None))
                break
            cands.append((an.score(), k, f, an))
            if an.ok():
                break
        sc, k, best, an = min(cands, key=lambda c: (c[0], c[1]))
        if an is not None and not an.ok():
            warn(f"best of {len(cands)} takes still imperfect ({an.summary()}): {sent[:60]}")
        log(f"   voiced ({len(cands)} take{'s' if len(cands) > 1 else ''}): {sent[:70]}")
        choice.write_text(json.dumps({"file": best.name, "score": sc, "takes": len(cands),
                                      "summary": an.summary() if an else ""}))
    with _take_lock:
        return prosody.retime(best, sent, pol)


def merge_passages(items: list[tuple], max_chars: int = 320, short: int = 100) -> list[tuple]:
    """Join consecutive sentences that share the same voice direction into one passage.
    Neural engines sound more natural across sentence boundaries, and each call has a fixed cost,
    so fewer, longer calls are both better-sounding and much faster. Pauses still split passages.
    A paragraph too long for one passage is never cut into a long passage and one short sentence left over (a lone
    short sentence is read faster than the rest): its sentences are shared out evenly instead."""
    out: list[tuple] = []
    runs: list[list[tuple]] = []           # the sentences each passage was joined from
    for it in items:
        if (it[0] == "say" and out and out[-1][0] == "say" and out[-1][2] == it[2]
                and len(out[-1][1]) + 1 + len(it[1]) <= max_chars):
            out[-1] = ("say", f"{out[-1][1]} {it[1]}", out[-1][2])
            runs[-1].append(it)
        else:
            out.append(it)
            runs.append([it])
    for k in range(len(out) - 1, 0, -1):
        a, b = out[k - 1], out[k]
        if a[0] == "say" and b[0] == "say" and a[2] == b[2] and len(b[1]) < short and len(runs[k - 1]) > 1:
            sents = runs[k - 1] + runs[k]
            total = sum(len(x[1]) for x in sents)
            best, cut = None, 1
            for c in range(1, len(sents)):                       # the cut that makes the two halves most alike
                left = sum(len(x[1]) for x in sents[:c]) + c - 1
                if left <= max_chars and (best is None or abs(left - total / 2) < best):
                    best, cut = abs(left - total / 2), c
            out[k - 1] = ("say", " ".join(x[1] for x in sents[:cut]), a[2])
            out[k] = ("say", " ".join(x[1] for x in sents[cut:]), a[2])
            runs[k - 1], runs[k] = sents[:cut], sents[cut:]
    return out


_whisper_model = None
_whisper_lock = threading.Lock()
_whisper_failed = False


def finish_take(raw: Path, sent: str, v: dict, pol: dict | None = None) -> Path:
    """A recorded (checked and levelled) take made into what the viewer hears: pauses inside sentences trimmed, then,
    with voice.match, matched to the narration's chosen passage and trimmed again. tools/retake.py judges candidate
    takes in this finished form, so a word that only blurs once matched is caught before the take is kept."""
    pol = pol if pol is not None else {"enabled": False}
    cut = (lambda w: tighten(w, float(v["max_pause"]), float(v["sentence_pause"]) if v.get("sentence_pause") else None,
                             breaks=sentence_breaks(sent)))
    wav = cut(raw) if v.get("max_pause") else polish(raw, pol)
    anchor = anchor_profile(str(v["match"])) if v.get("delivery") == "told" and v.get("match") else None
    if anchor:
        # every passage sounds like the passage chosen as the voice of the narration (voice.match)
        wav = match_voice(wav, sent, anchor, bool(v.get("even_loudness", True)))
        if v.get("max_pause"):
            wav = cut(wav)
    elif v.get("delivery") == "told" and v.get("home_hz") and v.get("settle") is not False:
        wav = settle_pitch(wav, float(v["home_hz"]))
    if v.get("tempo") and abs(float(v["tempo"]) - 1.0) > 0.005 and pol.get("enabled") is False:
        wav = retime(wav, float(v["tempo"]))      # a calmer (or brisker) read, pitch unchanged
    return wav


def heard_words(wav: Path, mode: str = "auto") -> list[dict] | None:
    """What the recogniser hears in a recording, word by word with times (faster-whisper, MIT). It listens with no
    hint of the text: given the script as a hint it skips or repeats parts of a long passage. Kept beside the
    recording (<wav>.heard.json). None when the recogniser is not available."""
    global _whisper_model, _whisper_failed
    hf = wav.with_suffix(".heard.json")
    if hf.exists() and hf.stat().st_mtime >= wav.stat().st_mtime:
        try:
            return json.loads(hf.read_text())
        except Exception:  # noqa: BLE001
            pass
    if _whisper_failed:
        return None
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        if mode == "on":
            warn("align: on, but faster-whisper isn't installed (pip install faster-whisper)")
        _whisper_failed = True
        return None
    with _whisper_lock:
        if _whisper_failed:
            return None
        if _whisper_model is None:
            try:
                name = os.environ.get("YTAUTO_WHISPER_MODEL", "base.en")
                _whisper_model = WhisperModel(name, device="cpu", compute_type="int8",
                                              download_root=os.environ.get("YTAUTO_WHISPER_DIR"))
            except Exception as exc:  # noqa: BLE001 — no network for the model etc.
                warn(f"word alignment unavailable ({str(exc).splitlines()[0][:120]}); estimating word timings")
                _whisper_failed = True
                return None
        try:
            import subprocess

            import numpy as np
            # decode with ffmpeg ourselves (16 kHz mono float) — avoids PyAV version clashes
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout
            audio = np.frombuffer(raw, dtype=np.float32)
            def listen(part, shift: float) -> list[dict]:
                segs, _ = _whisper_model.transcribe(part, language="en", word_timestamps=True, beam_size=5, vad_filter=False,
                                                    condition_on_previous_text=False)
                return [{"start": round(w.start + shift, 3), "end": round(w.end + shift, 3), "text": w.word.strip()}
                        for seg in segs for w in (seg.words or [])]

            got = listen(audio, 0.0)
            # now and then the recogniser stops before the end (it drops the last sentence of a passage): what is
            # left is listened to on its own and added on
            total = len(audio) / 16000.0
            for _ in range(3):
                last = got[-1]["end"] if got else 0.0
                rest = audio[int(last * 16000):]
                if total - last < 1.0 or float(np.sqrt((rest ** 2).mean())) < 0.01:
                    break
                more = listen(rest, last)
                if not more:
                    break
                got += more
        except Exception as exc:  # noqa: BLE001 — alignment is a nice-to-have; never fail the render
            warn(f"word alignment failed ({str(exc).splitlines()[0][:120]}); estimating word timings")
            _whisper_failed = True
            return None
    hf.write_text(json.dumps(got))
    return got


def said_share(sentence: str, heard: list[dict]) -> float:
    """How much of the text is in what was heard, and nothing else (1.0 = the same words; numbers, dates and
    spellings count as the same however they are written)."""
    import difflib

    from .cues import _norm
    a = [x for x in (_norm(t) for t in sentence.split()) if x]
    b = [x for x in (_norm(w["text"]) for w in heard) if x]
    # a number can be one word in the script and two when heard ("1,110" / "1 110"): compared as one run of letters
    return difflib.SequenceMatcher(None, "".join(a), "".join(b), autojunk=False).ratio() if a and b else 0.0


def _soundex(w: str) -> str:
    codes = {**dict.fromkeys("bfpv", "1"), **dict.fromkeys("cgjkqsxz", "2"), **dict.fromkeys("dt", "3"), "l": "4",
             **dict.fromkeys("mn", "5"), "r": "6"}
    w = "".join(ch for ch in w.lower() if ch.isalpha())
    if not w:
        return ""
    out, last = w[0], codes.get(w[0], "")
    for ch in w[1:]:
        c = codes.get(ch, "")
        if c and c != last:
            out += c
        if ch not in "hw":
            last = c
    return (out + "000")[:4]


def word_faults(sentence: str, heard: list[dict], wav: Path | None = None) -> list[str]:
    """The words of the text that are not in what was heard: dropped, swallowed into the next word, or said as
    another word ("pumps" heard as "palms"). Spellings, joined or split compounds ("whaleship" / "whale ship"),
    plurals and sound-alikes ("rowed" / "rode") are not faults, nor are numbers written one way and said another;
    extra heard words are judged by said_share. With `wav`, one word heard as another is listened to again on its own
    first: the recogniser guesses from the words around it ("a clan with its own dialect of clicks" heard as
    "cliques"), and a word that is heard as written once cut out of its sentence is not a fault, while a slurred one
    ("crews" heard as "Groosk") still is."""
    import difflib

    from .cues import _norm
    def spoken(t: str) -> str:              # the recogniser writes a spoken "percent" or "per cent" as "%"
        return re.sub(r"%", " percent ", t)
    a = [x for x in (_norm(t) for t in spoken(sentence).split()) if x]
    b, at = [], []                          # heard words, and which heard entry each came from
    for k, w in enumerate(heard):
        for t in spoken(w["text"]).split():
            if _norm(t):
                b.append(_norm(t))
                at.append(k)
    def alike(x: str, y: str) -> bool:
        return difflib.SequenceMatcher(None, x, y, autojunk=False).ratio() >= 0.8 or _soundex(x) == _soundex(y)
    faults = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ("equal", "insert"):
            continue
        sa, sb = "".join(a[i1:i2]), "".join(b[j1:j2])
        if any(ch.isdigit() for ch in sa + sb):
            continue
        if tag == "replace":
            if difflib.SequenceMatcher(None, sa, sb, autojunk=False).ratio() >= 0.8:
                continue
            if i2 - i1 == j2 - j1 and all(_soundex(x) == _soundex(y) for x, y in zip(a[i1:i2], b[j1:j2])):
                continue
            if wav is not None and i2 - i1 == 1 and j2 - j1 == 1 and len(a[i1]) > 2:
                w = heard[at[j1]]
                alone = [x for x in (_norm(t) for t in listen_alone(wav, w["start"], w["end"]).split()) if x]
                if any(alike(a[i1], x) for x in alone):
                    continue
        faults.append(" ".join(a[i1:i2]))
    return faults


def listen_alone(wav: Path, start: float, end: float) -> str:
    """What the recogniser hears in one stretch of a recording on its own (60 ms either side, padded with silence),
    without the sentence around it to guess from. Empty when the recogniser is not loaded."""
    if _whisper_model is None:
        return ""
    import subprocess

    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    part = audio[max(0, int((start - 0.06) * 16000)):int((end + 0.06) * 16000)]
    pad = np.zeros(8000, np.float32)
    with _whisper_lock:
        segs, _ = _whisper_model.transcribe(np.concatenate([pad, part, pad]), language="en", beam_size=5,
                                            vad_filter=False, condition_on_previous_text=False)
        return " ".join(seg.text.strip() for seg in segs)


def align_words(sentence: str, wav: Path, mode: str = "auto") -> None:
    """Exact word timings for engines that don't report them (Qwen, Kokoro, Piper, Chatterbox, ElevenLabs): the
    recogniser listens to our own audio, and each word of the script takes the time of the word it matches in what
    was heard; a word with no match (a number written differently, a name spelt another way) takes its place
    between its neighbours. So every word of the script has a time, and a cue on any of them lands. Saved as
    <wav>.words.json; skipped when that file exists or the recogniser isn't available (timings are then estimated)."""
    import difflib

    from .cues import _norm
    wf = wav.with_suffix(".words.json")
    if wf.exists():
        return
    got = heard_words(wav, mode)
    toks = sentence.split()
    if not got or not toks:
        return
    a = [_norm(t) for t in toks]
    b = [_norm(w["text"]) for w in got]
    times: list[tuple[float, float] | None] = [None] * len(toks)
    for i, j, size in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(size):
            if a[i + k]:
                times[i + k] = (got[j + k]["start"], got[j + k]["end"])
    if sum(t is not None for t in times) < 0.3 * len(toks):      # barely recognisable: keep what was heard as it is
        wf.write_text(json.dumps(got))
        return
    dur = ffprobe_duration(wav)
    known = [(-1, 0.0)] + [(i, t[0]) for i, t in enumerate(times) if t] + [(len(toks), max(dur, got[-1]["end"]))]
    data = []
    for i, tok in enumerate(toks):
        if times[i]:
            st, en = times[i]
        else:                                                    # between the nearest matched words, in step
            lo = max(k for k in known if k[0] < i)
            hi = min(k for k in known if k[0] > i)
            lo_end = times[lo[0]][1] if lo[0] >= 0 else 0.0
            span = max(0.0, hi[1] - lo_end)
            n = hi[0] - lo[0] - 1
            st = lo_end + span * (i - lo[0] - 1) / max(1, n)
            en = lo_end + span * (i - lo[0]) / max(1, n)
        data.append({"start": round(st, 3), "end": round(en, 3), "text": tok})
    wf.write_text(json.dumps(data))


def caption_chunks(sentence: str, max_chars: int) -> list[str]:
    """Split a sentence into evenly sized caption chunks of at most two lines of `max_chars`."""
    limit = max_chars * 2
    words = sentence.split()
    if len(sentence) <= limit:
        return [sentence]
    n = -(-len(sentence) // limit)  # ceil
    while True:
        target = len(sentence) / n
        chunks, cur = [], ""
        for w in words:
            if cur and (len(cur) + 1 + len(w) > limit or (len(cur) >= target and len(chunks) < n - 1)):
                chunks.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        chunks.append(cur)
        if all(len(c) <= limit for c in chunks):
            return chunks
        n += 1


def wrap_two_lines(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    words = text.split()
    best, best_diff = text, 10**9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        diff = abs(len(a) - len(b))
        if diff < best_diff:
            best, best_diff = f"{a}\n{b}", diff
    return best


# --------------------------------------------------------------------------- engines

def _to_wav(src: Path, dst: Path) -> None:
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SAMPLE_RATE), "-sample_fmt", "s16", dst])


def _edge(text: str, voice: dict, out: Path) -> None:
    try:
        import edge_tts
    except ImportError as exc:
        raise YtautoError("edge-tts not installed (pip install edge-tts)") from exc
    tmp = out.with_suffix(".mp3")
    rate = voice.get("rate", "+0%")
    if voice.get("speed"):
        rate = f"{round((float(voice['speed']) - 1) * 100):+d}%"
    kwargs = {"rate": rate, "pitch": voice.get("pitch", "+0Hz")}
    proxy = os.environ.get("YTAUTO_EDGE_PROXY")
    if proxy:
        kwargs["proxy"] = proxy
    try:  # word timings let graphics land exactly on spoken words
        comm = edge_tts.Communicate(text, voice.get("name") or "en-US-AndrewNeural", boundary="WordBoundary", **kwargs)
    except TypeError:  # older edge-tts
        comm = edge_tts.Communicate(text, voice.get("name") or "en-US-AndrewNeural", **kwargs)
    words: list[dict] = []

    async def go():
        with open(tmp, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    st = chunk["offset"] / 1e7
                    words.append({"start": round(st, 3), "end": round(st + chunk["duration"] / 1e7, 3), "text": chunk["text"]})

    asyncio.run(asyncio.wait_for(go(), timeout=90))
    if not tmp.exists() or tmp.stat().st_size == 0:
        raise YtautoError("edge-tts returned no audio")
    _to_wav(tmp, out)
    tmp.unlink(missing_ok=True)
    if words:
        out.with_suffix(".words.json").write_text(json.dumps(words))


def piper_model_dir() -> Path:
    return Path(os.environ.get("YTAUTO_PIPER_DIR", Path.home() / ".cache" / "ytauto" / "piper"))


def ensure_piper_voice(name: str) -> Path:
    """Download a Piper voice from Hugging Face (rhasspy/piper-voices) if missing."""
    d = piper_model_dir()
    d.mkdir(parents=True, exist_ok=True)
    onnx = d / f"{name}.onnx"
    cfg = d / f"{name}.onnx.json"
    if onnx.exists() and cfg.exists():
        return onnx
    try:
        lang_code, speaker, quality = name.split("-", 2)
    except ValueError as exc:
        raise YtautoError(f"Piper voice must look like 'en_US-lessac-medium', got {name!r}") from exc
    family = lang_code.split("_")[0]
    base = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/{family}/{lang_code}/{speaker}/{quality}/{name}"
    log(f"Downloading Piper voice {name} …")
    for url, dst in ((base + ".onnx", onnx), (base + ".onnx.json", cfg)):
        urllib.request.urlretrieve(url, dst)
    return onnx


def _piper(text: str, voice: dict, out: Path) -> None:
    name = voice.get("name") or "en_US-lessac-medium"
    if "Neural" in name:  # an edge voice id leaked in through the fallback chain
        name = "en_US-lessac-medium"
    model = ensure_piper_voice(name)
    try:
        from piper import PiperVoice
    except ImportError as exc:
        raise YtautoError("piper-tts not installed (pip install piper-tts)") from exc
    pv = PiperVoice.load(str(model))
    tmp = out.with_suffix(".raw.wav")
    with wave.open(str(tmp), "wb") as wf:
        if hasattr(pv, "synthesize_wav"):          # piper-tts >= 1.3
            syn_config = None
            length_scale = voice.get("length_scale") or (1 / float(voice["speed"]) if voice.get("speed") else None)
            if length_scale:
                from piper import SynthesisConfig
                syn_config = SynthesisConfig(length_scale=float(length_scale))
            pv.synthesize_wav(text, wf, syn_config=syn_config)
        else:                                      # older piper-tts
            pv.synthesize(text, wf)
    _to_wav(tmp, out)
    tmp.unlink(missing_ok=True)


def _elevenlabs(text: str, voice: dict, out: Path) -> None:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise YtautoError("ELEVENLABS_API_KEY is not set")
    voice_id = voice.get("name") or "21m00Tcm4TlvDq8ikWAM"
    body = json.dumps({
        "text": text,
        "model_id": voice.get("model", "eleven_multilingual_v2"),
        "voice_settings": {"stability": voice.get("stability", 0.5), "similarity_boost": voice.get("similarity", 0.75)},
    }).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=body,
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    tmp = out.with_suffix(".mp3")
    with urllib.request.urlopen(req, timeout=120) as resp:
        tmp.write_bytes(resp.read())
    _to_wav(tmp, out)
    tmp.unlink(missing_ok=True)


def _espeak(text: str, voice: dict, out: Path) -> None:
    exe = which("espeak-ng") or which("espeak")
    if not exe:
        raise YtautoError("espeak-ng not installed")
    tmp = out.with_suffix(".raw.wav")
    name = voice.get("name") or "en-us"
    if "Neural" in name or "_" in name:
        name = "en-us"
    run([exe, "-v", name, "-s", str(voice.get("speed", 165)), "-w", tmp, text])
    _to_wav(tmp, out)
    tmp.unlink(missing_ok=True)


def _speed(voice: dict) -> float:
    """Engine-neutral speed: `speed: 0.9`, or an Edge-style `rate: "-10%"`."""
    if voice.get("speed"):
        return float(voice["speed"])
    m = re.match(r"^([+-]?\d+(?:\.\d+)?)%$", str(voice.get("rate", "")).strip())
    return 1.0 + float(m.group(1)) / 100 if m else 1.0


KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
_kokoro_lock = threading.Lock()
_kokoro_model = None


def kokoro_dir() -> Path:
    return Path(os.environ.get("YTAUTO_KOKORO_DIR", Path.home() / ".cache" / "ytauto" / "kokoro"))


def ensure_kokoro() -> tuple[Path, Path]:
    d = kokoro_dir()
    d.mkdir(parents=True, exist_ok=True)
    for name, url in KOKORO_FILES.items():
        dst = d / name
        if not dst.exists() or dst.stat().st_size == 0:
            log(f"Downloading Kokoro {name} (one time) …")
            urllib.request.urlretrieve(url, dst.with_suffix(".part"))
            dst.with_suffix(".part").rename(dst)
    return d / "kokoro-v1.0.onnx", d / "voices-v1.0.bin"


def _kokoro(text: str, voice: dict, out: Path) -> None:
    global _kokoro_model
    try:
        from kokoro_onnx import Kokoro
        import soundfile as sf
    except ImportError as exc:
        raise YtautoError("kokoro-onnx not installed (pip install kokoro-onnx soundfile)") from exc
    with _kokoro_lock:
        if _kokoro_model is None:
            model, voices = ensure_kokoro()
            _kokoro_model = Kokoro(str(model), str(voices))
    k = _kokoro_model
    name = voice.get("name") or "bm_george"
    if "Neural" in name or "-" in name or ("," not in name and ":" not in name and name not in k.get_voices()):
        name = "bm_george"  # an id from another engine leaked in through a fallback chain
    if "," in name or ":" in name:  # blend, e.g. "bm_george:0.6,am_onyx:0.4"
        style, first = None, None
        for part in name.split(","):
            vid, _, w = part.strip().partition(":")
            first = first or vid
            v = k.get_voice_style(vid) * float(w or 1)
            style = v if style is None else style + v
        speaker, lang_src = style, first
    else:
        speaker, lang_src = name, name
    lang = voice.get("lang") or ("en-gb" if str(lang_src).startswith("b") else "en-us")
    samples, sr = k.create(text, voice=speaker, speed=max(0.5, min(2.0, _speed(voice))), lang=lang)
    tmp = out.with_suffix(".raw.wav")
    sf.write(str(tmp), samples, sr)
    _to_wav(tmp, out)
    tmp.unlink(missing_ok=True)


class _Worker:
    """A long-running TTS worker in its own Python environment (see ytauto/tts_workers/)."""

    def __init__(self, name: str, python: str, script: str):
        self.name, self.python, self.script = name, python, script
        self.proc = None
        self.lock = threading.Lock()

    def _start(self):
        import subprocess

        if not Path(self.python).exists():
            raise YtautoError(f"{self.name} is not installed (expected {self.python}); see README → Voices")
        log(f"Starting {self.name}{'' if 'check' in self.name else ' voice engine'} (first use loads the model, this can take a minute) …")
        # what the worker prints when it fails is kept, so a crash can be explained (out of memory, a missing file …)
        import tempfile
        self.errlog = Path(tempfile.gettempdir()) / f"ytauto-{re.sub(r'[^a-z0-9]+', '-', self.name.lower())}-{os.getpid()}.err"
        self.proc = subprocess.Popen([self.python, "-u", self.script], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=open(self.errlog, "w"), text=True, bufsize=1)
        if self._read() is None:
            raise YtautoError(f"{self.name} worker failed to start")

    def _read(self) -> dict | None:
        """Next JSON line from the worker, skipping anything libraries print to stdout."""
        while True:
            line = self.proc.stdout.readline()
            if not line:
                return None
            line = line.strip()
            if line.startswith("{"):
                try:
                    return json.loads(line)
                except ValueError:
                    pass

    def run(self, job: dict) -> dict:
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                self._start()
            try:
                self.proc.stdin.write(json.dumps(job) + "\n")
                self.proc.stdin.flush()
                res = self._read()
            except (BrokenPipeError, OSError):
                res = None
            why = ""
            if res is None:   # crashed: drop the process so the next call starts a fresh one
                try:
                    code = self.proc.poll()
                    self.proc.kill()
                    tail = [ln.strip() for ln in Path(self.errlog).read_text(errors="replace").splitlines() if ln.strip()][-3:]
                    killed = " (stopped by the system: out of memory?)" if code in (-9, 137) else ""
                    why = f": exit {code}{killed}" + (f" · {' / '.join(tail)[:300]}" if tail else "")
                except Exception:  # noqa: BLE001
                    pass
                self.proc = None
        if res is None:
            raise YtautoError(f"{self.name} worker crashed{why}")
        if not res.get("ok"):
            raise YtautoError(f"{self.name}: {res.get('error')}")
        return res


    def stop(self):
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                try:
                    self.proc.stdin.close()
                    self.proc.wait(timeout=20)
                except Exception:  # noqa: BLE001
                    self.proc.kill()
            self.proc = None


def shutdown_workers() -> None:
    """Free the big voice models (several GB of RAM) before the video rendering starts."""
    for w in (_qwen, _cbox):
        w.stop()


_WORKERS_DIR = Path(__file__).resolve().parent / "tts_workers"
_qwen = _Worker("Qwen3-TTS", os.environ.get("YTAUTO_QWEN_PYTHON", "/opt/tts-qwen/bin/python"), str(_WORKERS_DIR / "qwen_worker.py"))
_cbox = _Worker("Chatterbox", os.environ.get("YTAUTO_CHATTERBOX_PYTHON", "/opt/tts-chatterbox/bin/python"),
                str(_WORKERS_DIR / "chatterbox_worker.py"))

EMOTION_WORDS = [(0.85, "very intense, urgent and dramatic"), (0.7, "tense and gripping"), (0.55, "engaged and expressive"),
                 (0.4, "calm and measured"), (0.0, "soft, quiet and gentle")]


def _qwen_tts(text: str, voice: dict, out: Path) -> None:
    """Qwen3-TTS (Apache 2.0). voice: name = speaker (ryan, aiden, eric, dylan, serena, vivian…) or "design";
    description = the voice to invent for "design"; instruct / [tone …] = how to say it; reference = clone a voice."""
    name = (voice.get("name") or "ryan").lower()
    if "neural" in name or "_" in name and name not in ("uncle_fu", "ono_anna"):
        name = "ryan"
    style = [voice.get("instruct") or "", voice.get("tone") or ""]
    if voice.get("exaggeration") is not None:
        e = float(voice["exaggeration"])
        style.append(next(w for lvl, w in EMOTION_WORDS if e >= lvl))
    sp = voice.get("speed")
    if sp and float(sp) < 0.95:
        style.append("slow, deliberate pace")
    elif sp and float(sp) > 1.05:
        style.append("brisk pace")
    if voice.get("fluent", True):  # neural voices hesitate mid-phrase unless told not to
        style.append("Speak each phrase in one smooth, continuous flow, never hesitating inside a phrase; "
                     "pause only at commas and full stops")
    instruct = ". ".join(x.strip().rstrip(".") for x in style if x and x.strip())
    job = {"text": text, "out": str(out.with_suffix(".raw.wav")), "language": voice.get("language", "English"),
           "sampling": voice.get("sampling"), "seed": voice.get("seed")}
    if voice.get("reference"):
        ref = Path(str(voice["reference"]))
        job.update(model="Base", reference=str(ref if ref.is_absolute() else REPO_ROOT / ref), ref_text=voice.get("ref_text"))
    elif name == "design" or voice.get("description"):
        desc = voice.get("description") or "A deep, warm, mature male narrator voice, like a nature documentary"
        job.update(model="VoiceDesign", instruct=f"{desc}. {instruct}".strip(". "))
    else:
        job.update(model="CustomVoice", speaker=name, instruct=instruct or None)
    _qwen.run(job)
    _to_wav(Path(job["out"]), out)
    Path(job["out"]).unlink(missing_ok=True)


def _chatterbox(text: str, voice: dict, out: Path) -> None:
    """Chatterbox (MIT). model: turbo (faster) | standard (honours exaggeration = emotion);
    reference: a 5-10 s WAV of a voice you own to clone."""
    job = {"text": text, "out": str(out.with_suffix(".raw.wav")), "model": voice.get("model", "turbo"),
           "exaggeration": voice.get("exaggeration", 0.55), "cfg_weight": voice.get("cfg_weight", 0.45)}
    if voice.get("reference"):
        job["reference"] = str(voice["reference"])
    _cbox.run(job)
    _to_wav(Path(job["out"]), out)
    Path(job["out"]).unlink(missing_ok=True)


ENGINES = {"edge": _edge, "kokoro": _kokoro, "qwen": _qwen_tts, "chatterbox": _chatterbox, "piper": _piper,
           "elevenlabs": _elevenlabs, "espeak": _espeak}


_worked_engines: set[str] = set()   # engines that have voiced at least one line in this run


def _fresh(path: Path) -> bool:
    """A cached voice file that the requested engine really made (not a fallback stand-in)."""
    return path.exists() and not path.with_suffix(".fallback").exists()


# ---------------------------------------------------------------------------------------------- take guard
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()


def _num_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + _num_words(n % 100))
    if n < 1_000_000:
        return _num_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + _num_words(n % 1000))
    return "x" * (len(str(n)) * 4)


def spoken_text(text: str) -> str:
    """The text as it is spoken: figures as words ("1,500" → "one thousand five hundred", years as years)."""
    t = re.sub(r"\[[^\]]*\]", " ", text)
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)
    t = re.sub(r"(\d+)\.(\d+)", lambda m: _num_words(int(m.group(1))) + " point " + " ".join(_ONES[int(c)] for c in m.group(2)), t)

    def year(m):
        y = int(m.group(0))
        if 2000 < y < 2010:
            return "two thousand and " + _num_words(y - 2000)
        return _num_words(y // 100) + " " + (_num_words(y % 100) if y % 100 else "hundred")
    t = re.sub(r"\b(1[1-9]\d\d|20\d\d)\b", year, t)
    t = re.sub(r"\d+", lambda m: _num_words(int(m.group(0))), t)
    return re.sub(r"\s+", " ", t).strip()


def expected_seconds(text: str) -> float:
    """About how long a narrator takes to say this (figures counted as the words they are spoken as)."""
    return 0.45 + len(spoken_text(text)) / 15.0


def syllables(text: str) -> int:
    """About how many syllables the text has when spoken (groups of vowels in each spoken word)."""
    return sum(max(1, len(re.findall(r"[aeiouy]+", w))) for w in re.findall(r"[a-z']+", spoken_text(text).lower()))


TAKE_BAND = (0.86, 1.32)   # a take this much shorter / longer than expected is rushed, dragged, or carries extra sound
TOLD_SLOW = 1.18           # a told passage longer than this against its expected length drags
SPEECH_LEVEL = -20.0       # dB RMS of the spoken parts: every line is brought to this, so the voice never rises or sinks


def level_take(raw: Path) -> None:
    """Give a recorded line the same loudness as every other line: gentle compression (loud syllables come down a
    little), then one gain for the whole line so its spoken parts sit at SPEECH_LEVEL, with a limiter on the peaks."""
    import subprocess

    import numpy as np

    def speech_rms(path: Path) -> float | None:
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True).stdout
        x = np.frombuffer(pcm, dtype=np.float32)
        act = x[np.abs(x) > 0.02]
        return float(20 * np.log10(np.sqrt(np.mean(act ** 2)) + 1e-9)) if len(act) > 1600 else None

    comp = raw.with_name(raw.stem + ".comp.wav")
    out = raw.with_name(raw.stem + ".lev.wav")
    try:
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "acompressor=threshold=-24dB:ratio=2.2:attack=6:release=140:makeup=1",
             "-c:a", "pcm_s16le", comp])
        lvl = speech_rms(comp)
        if lvl is None:
            return
        gain = max(-12.0, min(12.0, SPEECH_LEVEL - lvl))
        run(["ffmpeg", "-y", "-v", "error", "-i", comp, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:attack=3:release=60",
             "-c:a", "pcm_s16le", out])
        out.replace(raw)
    finally:
        comp.unlink(missing_ok=True)
        out.unlink(missing_ok=True)


def _decode(path: Path, rate: int):
    import subprocess

    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(rate), "-"],
                         capture_output=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def _speech_frames(x, sr: int):
    """Which 10 ms frames of a (levelled) recording are the narrator speaking. A neural voice also makes sounds that
    are not speech: a faint breath or noise before the first word, between sentences, after the last word. Speech is
    every stretch that is clearly voice (louder than -32 dB for 50 ms or more), widened by up to 120 ms on each side
    while there is still sound, so soft first and last consonants stay. Everything else counts as silence."""
    import numpy as np
    hop = sr // 100
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12))
    loud = db > -32.0
    speech = np.zeros(n, dtype=bool)
    i, found = 0, False
    while i < n:
        if loud[i]:
            j = i
            while j < n and loud[j]:
                j += 1
            if j - i >= 5:
                found = True
                a = i
                while a > 0 and i - a < 12 and db[a - 1] > -45.0:
                    a -= 1
                b = j
                while b < n and b - j < 12 and db[b] > -45.0:
                    b += 1
                speech[a:b] = True
            i = j
        else:
            i += 1
    return speech if found else None


def speech_seconds(path: Path) -> float:
    """How long the narrator takes from the first word to the last (breaths and noise at the ends not counted)."""
    import numpy as np
    sp = _speech_frames(_decode(path, 16000), 16000)
    if sp is None:
        return ffprobe_duration(path)
    idx = np.flatnonzero(sp)
    return float(idx[-1] - idx[0] + 1) / 100.0


SILENCE_DB = -50.0         # quieter than this (on a levelled take) is silence; anything louder joined to speech is speech


def tighten(raw: Path, cap: float, long_cap: float | None = None, breaks: int | None = None) -> Path:
    """The same take with no gap longer than `cap` seconds: silence at its start and end is trimmed, and every
    longer silence inside it is cut down to `cap` (the middle of the silence is taken out, never any speech).
    Kept next to the raw take, so changing the cap never records anything again.

    long_cap: the pause kept between two sentences. `breaks` is how many sentence ends there are inside the take
    (a passage of four sentences has three): its that-many longest silences are the sentence breaks and keep up
    to long_cap; every other silence is inside a sentence and is cut down to `cap`, however long the voice made
    it. Without `breaks`, a silence of 0.42 s or more is taken for a sentence end (a long pause at a comma then
    stays in: the reason `breaks` is given wherever the text is known)."""
    import wave

    import numpy as np
    out = raw.with_name(f"{raw.stem}.t2s{int(round(cap * 1000))}" + (f"l{int(round(long_cap * 1000))}" if long_cap else "")
                        + (f"b{breaks}" if long_cap and breaks is not None else "") + ".wav")
    if out.exists() and out.stat().st_mtime >= raw.stat().st_mtime:
        return out
    sr = SAMPLE_RATE
    x = _decode(raw, sr).copy()
    hop = sr // 100                                    # 10 ms
    n = len(x) // hop
    if n < 20:
        return raw
    speech = _speech_frames(x, sr)
    if speech is None:
        return raw
    # Only true silence is ever taken out. Any sound joined to the speech (a softly spoken last word such as "at her",
    # a soft consonant at the end or start of a word) belongs to it, however quiet: before, everything under the
    # speech detector's -32 dB counted as silence, and soft endings were cut off with the silence after them.
    fdb = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12))
    sound = fdb > SILENCE_DB
    i = 0
    while i < n:
        if sound[i]:
            j = i
            while j < n and sound[j]:
                j += 1
            if speech[i:j].any():
                speech[max(0, i - 2):min(n, j + 2)] = True
            i = j
        else:
            i += 1
    quiet = ~speech
    edge, keep = 3, max(2, int(round(cap * 100)))      # frames kept at the ends / of every inner silence
    fade = int(sr * 0.006)
    pieces, i = [], 0
    runs = []                                          # (start, end) of silent runs, in frames
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    cut = []                                           # frame ranges to remove
    inner = [(a, b) for a, b in runs if a != 0 and b != n]
    ends = set(sorted(inner, key=lambda r: r[1] - r[0], reverse=True)[:breaks]) if long_cap and breaks is not None else None
    for a, b in runs:
        if a == 0:
            if b - a > edge:
                cut.append((a, b - edge))
        elif b == n:
            if b - a > edge:
                cut.append((a + edge, b))
        else:
            is_end = (a, b) in ends if ends is not None else bool(long_cap and b - a >= 42)
            k = max(keep, int(round(long_cap * 100))) if long_cap and is_end else keep
            if b - a > k:
                h = k // 2
                cut.append((a + h, b - (k - h)))
    if not cut:
        return raw
    pos = 0
    for a, b in cut:
        seg = x[pos * hop:a * hop].copy()
        if len(seg) > fade:
            seg[-fade:] *= np.linspace(1.0, 0.0, fade)
        pieces.append(seg)
        pos = b
    tail = x[pos * hop:].copy()
    pieces.append(tail)
    for k in range(1, len(pieces)):
        if len(pieces[k]) > fade:
            pieces[k][:fade] *= np.linspace(0.0, 1.0, fade)
    y = np.clip(np.concatenate(pieces), -1.0, 1.0)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((y * 32767.0).astype("<i2").tobytes())
    return out


def sentence_breaks(text: str) -> int:
    """How many sentences end inside this text before its last word (a full stop, ? or ! followed by more words)."""
    t = re.sub(r"\b(?:Mr|Mrs|Ms|Dr|St|Capt|Lt|vs|etc|e\.g|i\.e|a\.m|p\.m)\.", "", strip_directives(text))
    return len(re.findall(r"[.!?][\"'”’)]*\s+(?=\S)", t))


def retime(wav: Path, tempo: float) -> Path:
    """The same recording a little slower or faster (tempo 0.9 = 10 % slower), with the pitch left as it is.
    Kept next to the take, so changing the tempo never records anything again."""
    tempo = max(0.75, min(1.25, tempo))
    out = wav.with_name(f"{wav.stem}.t{int(round(tempo * 100))}.wav")
    if not (out.exists() and out.stat().st_mtime >= wav.stat().st_mtime):
        run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", f"atempo={tempo:.3f}", "-ar", str(SAMPLE_RATE), "-ac", "1",
             "-sample_fmt", "s16", out])
    return out


def voice_pitch(path: Path) -> float | None:
    """The narrator's pitch in a recording: the middle (median) of its voiced pitch, in Hz. Lines recorded apart
    can come out in different registers; this is how they are told apart."""
    tone = voice_tone(path)
    return tone[0] if tone else None


def voice_tone(path: Path) -> tuple[float, float] | None:
    """(median pitch in Hz, how far the pitch moves in semitones: the span between its lowest and highest tenth).
    A calm, even read moves 4 to 7 semitones; a line that swings much further sounds like another mood."""
    import math

    import numpy as np
    sr = 16000
    x = _decode(path, sr)
    win, hop, lo, hi = 640, 160, sr // 260, sr // 60
    vals = []
    for i in range(0, len(x) - win, hop):
        fr = x[i:i + win]
        if np.sqrt((fr ** 2).mean()) < 0.01:
            continue
        fr = fr - fr.mean()
        ac = np.correlate(fr, fr, "full")[win - 1:]
        if ac[0] <= 0:
            continue
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] / ac[0] > 0.55:
            vals.append(sr / k)
    if len(vals) < 15:
        return None
    med = float(np.median(vals))
    # a creaky syllable reads an octave low and a breathy one an octave high: those are not the tone moving
    near = [v for v in vals if med / 1.5 <= v <= med * 1.5]
    if len(near) < 15:
        near = vals
    return med, 12 * math.log2(float(np.percentile(near, 90)) / float(np.percentile(near, 10)))


PITCH_BAND = 1.0           # semitones: a take further than this from the narrator's pitch is in another register
SWING_MAX = 7.0            # semitones: a take whose pitch moves further than this is too lively for an even read
PACE_BAND = (0.80, 1.22)   # against the narrator's own pace: slower or faster than this is not the same read
PITCH_KEEP = 0.35          # semitones: closer than this is the same voice to the ear; nothing is corrected


def match_pitch(raw: Path, target: float) -> None:
    """Bring a take that is a little higher or lower onto the narrator's pitch (at most 2.5 semitones, the shape of
    the voice kept), so lines recorded apart sit in one register."""
    import math
    hz = voice_pitch(raw)
    if not hz or not target:
        return
    off = 12 * math.log2(hz / target)
    if abs(off) <= PITCH_KEEP or abs(off) > 2.5:
        return
    out = raw.with_name(raw.stem + ".pit.wav")
    try:
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
             f"rubberband=pitch={target / hz:.5f}:formant=preserved:pitchq=quality:transients=smooth",
             "-c:a", "pcm_s16le", out])
        out.replace(raw)
    except YtautoError:
        pass                      # this ffmpeg has no pitch tool: the take stays as recorded
    finally:
        out.unlink(missing_ok=True)


SAID_MIN = 0.90            # a take in which less than this share of the text is heard has dropped or changed words
MAX_PAUSE = 0.9            # a silence this long inside a take is a stall, not a breath (between sentences it is ~0.65 s)


def _psola(src: Path, dst: Path, ratio: float) -> bool:
    """A recording with its pitch moved by `ratio` and nothing else changed (Praat's overlap-add: the voice's own
    wave periods are spaced a little closer or wider). The speaker stays the speaker, and every sound keeps its place
    in time. False when the Praat library is not installed."""
    try:
        import parselmouth
        from parselmouth.praat import call
    except Exception:  # noqa: BLE001
        return False
    snd = parselmouth.Sound(str(src))
    man = call(snd, "To Manipulation", 0.01, 60, 400)
    tier = call(man, "Extract pitch tier")
    call(tier, "Multiply frequencies", snd.xmin, snd.xmax, ratio)
    call([tier, man], "Replace pitch tier")
    out = call(man, "Get resynthesis (overlap-add)")
    # as loud as it was recorded (the resynthesis comes out a fraction quieter), and never a clipped sample
    import numpy as np
    was, now = float(np.sqrt((snd.values ** 2).mean())), float(np.sqrt((out.values ** 2).mean()))
    peak = float(abs(out.values).max())
    if now > 0 and peak > 0:
        out.values[:] = out.values * min(was / now, 0.98 / peak)
    out.save(str(dst), "WAV")
    return True


_NO_PSOLA_WARNED = False


def settle_pitch(wav: Path, target: float, keep: float = 0.6) -> Path:
    """A told passage brought into the narrator's home register when it sits a little above or below it, so one
    passage never sounds higher or lower than the next. Only the pitch moves: the voice itself, what it does inside
    the passage (its rise and fall), every pause and the passage's length stay exactly as recorded. A derived file
    beside the take; the take itself is kept.

    The pitch is moved by overlap-add (PSOLA), which leaves the speaker's voice as it is. (A phase-vocoder move,
    used here before, kept the register even but changed the voice: a speaker-recognition model put moved passages
    at 0.67 to 0.93 of the unmoved ones, and a listener heard "more than one voice". With overlap-add they sit at
    0.97 to 0.99, the same as passages that were never moved.) Without the Praat library the passage is left as
    recorded: a register a little off is better than another voice."""
    import math
    global _NO_PSOLA_WARNED
    out = wav.with_name(f"{wav.stem}.q{int(round(target))}.wav")
    if out.exists() and out.stat().st_mtime >= wav.stat().st_mtime:
        return out
    hz = voice_pitch(wav)
    if not hz or not target:
        return wav
    off = 12 * math.log2(hz / target)
    if abs(off) <= keep or abs(off) > 4.2:
        return wav
    tmp = out.with_name(out.stem + ".new.wav")
    try:
        if not _psola(wav, tmp, target / hz):
            if not _NO_PSOLA_WARNED:
                _NO_PSOLA_WARNED = True
                warn("narration: the Praat library is not installed (pip install praat-parselmouth), so passages "
                     "recorded a little high or low stay in their own register")
            return wav
        tmp.replace(out)
    except Exception as exc:  # noqa: BLE001 — a passage that cannot be moved stays as recorded
        tmp.unlink(missing_ok=True)
        warn(f"narration: a passage's pitch could not be moved ({str(exc)[:80]}); it stays as recorded")
        return wav
    return out


def voice_profile(path: Path, text: str) -> dict | None:
    """How a told passage sounds, in the numbers the ear hears most: its pitch level (median, Hz), how far its pitch
    rises and falls (semitones between its lowest and highest tenth) and its pace (syllables per second of speech)."""
    import math

    import numpy as np
    try:
        import parselmouth
    except Exception:  # noqa: BLE001
        return None
    snd = parselmouth.Sound(str(path)).convert_to_mono()
    f0 = snd.to_pitch_ac(time_step=0.01, pitch_floor=70, pitch_ceiling=300).selected_array["frequency"]
    v = f0[f0 > 0]
    if len(v) < 30:
        return None
    return {"hz": float(np.median(v)), "move": 12 * math.log2(float(np.percentile(v, 90)) / float(np.percentile(v, 10))),
            "sps": syllables(text) / max(0.5, speech_seconds(path))}


_ANCHORS: dict = {}


def anchor_profile(name: str) -> dict | None:
    """The profile of the clip every told passage is matched to: voices/<name>.wav with its words in
    voices/<name>.json (e.g. the opening passage the owner chose: voices/ryan-opening)."""
    rel = name if "/" in name else f"voices/{name}"
    if rel not in _ANCHORS:
        try:
            meta = json.loads((REPO_ROOT / f"{rel}.json").read_text(encoding="utf-8"))
            _ANCHORS[rel] = voice_profile(REPO_ROOT / f"{rel}.wav", meta["text"])
        except Exception as exc:  # noqa: BLE001
            warn(f"narration: the voice to match ({rel}) could not be read ({str(exc)[:80]}); passages stay as recorded")
            _ANCHORS[rel] = None
    return _ANCHORS[rel]


def _even_loudness(x, sr: int):
    """The loudness evened inside a passage, a word or two at a time, so the end of a sentence never fades. Gentle
    (80 % of the difference, at most +7 / -4 dB) and smoothed, so it never pumps; silence is left alone."""
    import numpy as np
    hop = sr // 100
    n = len(x) // hop
    if n <= 30:
        return x
    rms = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-9
    db = 20 * np.log10(rms)
    speech = db > (np.percentile(db, 95) - 30)
    if not speech.any():
        return x
    env = np.full(n, np.nan)
    half = 17                                      # a 0.35 s window: a word or two
    for i in range(n):
        a, b = max(0, i - half), min(n, i + half + 1)
        sel = speech[a:b]
        if sel.sum() >= 3:
            env[i] = 10 * np.log10(np.mean(rms[a:b][sel] ** 2))
    target = float(np.nanmedian(env[speech]))
    gain = np.where(np.isnan(env), 0.0, np.clip((target - env) * 0.8, -4.0, 7.0))
    ker = np.hanning(15)
    gain = np.convolve(gain, ker / ker.sum(), mode="same")
    g = np.repeat(10 ** (gain / 20), hop)
    g = np.concatenate([g, np.full(len(x) - len(g), g[-1])])
    y = x * g
    return y * min(1.0, 0.98 / max(1e-9, float(np.abs(y).max())))


def match_voice(wav: Path, text: str, anchor: dict, even: bool = True) -> Path:
    """A told passage made to sound like the anchor clip (the passage the owner chose as the voice of the whole
    narration): its pitch level moved to the anchor's, its rise and fall brought down to the anchor's when it moves
    more, its pace brought to the anchor's (slowed when it runs faster, by at most 25 %; quickened by at most 8 %), and
    its loudness evened so sentence ends never fade. Pitch and pace are changed together by Praat's overlap-add, which
    keeps the speaker's own voice (a speaker-recognition model hears matched passages as the same voice, 0.95-0.97).
    A derived file beside the take; the take itself is kept."""
    import wave

    import numpy as np
    prof = voice_profile(wav, text)
    if not prof or not anchor:
        return wav
    k = min(1.0, anchor["move"] / max(0.1, prof["move"]))
    dur = max(0.92, min(1.25, prof["sps"] / anchor["sps"]))
    tag = stable_hash(round(anchor["hz"], 1), round(anchor["move"], 2), round(anchor["sps"], 3), even)[:8]
    out = wav.with_name(f"{wav.stem}.m{tag}.wav")
    if out.exists() and out.stat().st_mtime >= wav.stat().st_mtime:
        return out
    import parselmouth
    from parselmouth.praat import call
    snd = parselmouth.Sound(str(wav)).convert_to_mono()
    man = call(snd, "To Manipulation", 0.01, 60, 400)
    tier = call(man, "Extract pitch tier")
    call(tier, "Formula", f"{anchor['hz']} * (self / {prof['hz']}) ^ {k}")
    call([tier, man], "Replace pitch tier")
    if abs(dur - 1.0) > 0.01:
        dt = call("Create DurationTier", "pace", snd.xmin, snd.xmax)
        call(dt, "Add point", snd.xmin, dur)
        call(dt, "Add point", snd.xmax, dur)
        call([man, dt], "Replace duration tier")
    res = call(man, "Get resynthesis (overlap-add)")
    sr = int(res.sampling_frequency)
    x = res.values[0].copy()
    was, now = float(np.sqrt((snd.values ** 2).mean())), float(np.sqrt((x ** 2).mean()))
    if now > 0:
        x *= was / now
    if even:
        x = _even_loudness(x, sr)
    x *= min(1.0, 0.98 / max(1e-9, float(np.abs(x).max())))
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767.0).astype("<i2").tobytes())
    return out


def longest_pause(path: Path) -> float:
    """The longest silence inside a recording, in seconds (the quiet at its very start and end does not count)."""
    import subprocess
    try:
        dur = ffprobe_duration(path)
        proc = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "silencedetect=noise=-42dB:d=0.5",
                               "-f", "null", "-"], capture_output=True, text=True)
    except Exception:  # noqa: BLE001
        return 0.0
    longest, start = 0.0, None
    for m in re.finditer(r"silence_(start|end): ([0-9.]+)", proc.stderr):
        if m.group(1) == "start":
            start = float(m.group(2))
        elif start is not None:
            end = float(m.group(2))
            if start > 0.15 and end < dur - 0.15:
                longest = max(longest, end - start)
            start = None
    return longest


def guard_take(text: str, voice: dict, raw: Path, tries: int = 4) -> None:
    """A neural voice now and then rushes a line, drags it, stalls in the middle of it, or adds a sound that is not
    in the script (a hum, an 'ah', extra words). Such a take is far from the length its words need, or has a long
    silence inside it: it is recorded again (new seed) and the take closest to a natural, unbroken pace is kept."""
    import math
    import shutil
    if voice.get("engine") not in ("qwen", "chatterbox") or voice.get("guard") is False or len(text.split()) < 2:
        return
    exp = expected_seconds(text)
    target = float(voice.get("pitch_hz") or voice.get("home_hz") or 0)
    told = voice.get("delivery") == "told"
    usual = float(voice.get("pace") or (1.0 if voice.get("reference") else 1.1))   # this voice's usual pace
    band = (usual * PACE_BAND[0], usual * PACE_BAND[1]) if voice.get("pace") else TAKE_BAND
    if told and not voice.get("pace"):
        band = (TAKE_BAND[0], TOLD_SLOW)        # a told passage that drags (words drawn out, stops inside sentences) is redone
    PITCH_BAND = float(voice.get("pitch_band") or globals()["PITCH_BAND"])
    MAX_PAUSE = 1.5 if told else globals()["MAX_PAUSE"]          # a told paragraph breathes at its full stops
    swing_min, swing_max = 0.0, max(SWING_MAX, float(voice.get("swing") or 0) + 3.0)   # a longer passage moves a little more
    if voice.get("swing_band"):
        swing_min, swing_max = (float(x) for x in voice["swing_band"])

    def said(p: Path) -> float:           # how much of the text is really in the take (1 = every word)
        if not voice.get("check_words"):
            return 1.0
        heard = heard_words(p)
        if not heard:
            return 1.0
        share = said_share(text, heard)
        # a dropped or garbled word fails the take even when nearly every letter is there ("at her" lost from a
        # long passage still scores 0.97 on letters)
        return min(share, SAID_MIN - 0.02) if word_faults(text, heard, p) else share

    def measure(p: Path) -> tuple[float, float, float, float, float]:
        off, swing = 0.0, 0.0             # semitones above/below the narrator's pitch; how far the pitch moves
        if target:
            tone = voice_tone(p)
            if tone:
                off, swing = 12 * math.log2(tone[0] / target), tone[1]
            else:
                off = 99.0                # no voice in it at all (the engine now and then returns silence)
        took = speech_seconds(p) if target else ffprobe_duration(p)
        return took / exp, longest_pause(p), off, swing, said(p)

    def good(m: tuple[float, float, float, float, float]) -> bool:
        return (band[0] <= m[0] <= band[1] and m[1] <= MAX_PAUSE and abs(m[2]) <= PITCH_BAND
                and swing_min <= m[3] <= swing_max and m[4] >= SAID_MIN)

    def score(m: tuple[float, float, float, float, float]) -> float:   # a stall counts heavily; so does another register
        return (abs(math.log(max(m[0], 0.05) / usual)) + (1.0 + m[1] if m[1] > MAX_PAUSE else 0.0)
                + (0.5 * abs(m[2]) if abs(m[2]) > PITCH_BAND else 0.1 * abs(m[2]))
                + (0.15 * (m[3] - swing_max) + 0.3 if m[3] > swing_max else 0.0)
                + (0.2 * (swing_min - m[3]) + 0.3 if m[3] < swing_min else 0.0)
                + (4.0 * (SAID_MIN - m[4]) + 0.5 if m[4] < SAID_MIN else 0.0))
    best = measure(raw)
    if good(best):
        return
    first = best
    for k in range(1, tries + 1):
        alt = raw.with_name(f"{raw.stem}.take{k}.wav")
        try:
            synthesize(text, {**voice, "seed": 4000 + 37 * k + len(text)}, alt)
        except YtautoError:
            break
        m = measure(alt)
        if score(m) < score(best):
            shutil.copyfile(alt, raw)
            best = m
        alt.unlink(missing_ok=True)
        if good(best):
            break
    if best != first:
        if first[4] < SAID_MIN:
            log(f"   retook a passage that did not say its words ({first[4]:.2f} → {best[4]:.2f} of them): {text[:60]}")
        elif abs(first[2]) > PITCH_BAND and band[0] <= first[0] <= band[1] and first[1] <= MAX_PAUSE:
            log(f"   retook a line that came out {'higher' if first[2] > 0 else 'lower'} than the narrator's voice "
                f"({first[2]:+.1f} → {best[2]:+.1f} semitones): {text[:60]}")
        elif first[3] > swing_max and band[0] <= first[0] <= band[1] and first[1] <= MAX_PAUSE:
            log(f"   retook a line whose tone swung too far ({first[3]:.1f} → {best[3]:.1f} semitones): {text[:60]}")
        elif first[1] > MAX_PAUSE:
            log(f"   retook a line with a {first[1]:.1f} s silence in it (now {best[1]:.1f} s, {best[0]:.2f}x of its "
                f"natural length): {text[:60]}")
        else:
            log(f"   retook a {'dragged' if first[0] > 1 else 'rushed'} line ({first[0]:.2f}x → {best[0]:.2f}x of its "
                f"natural length): {text[:60]}")
    if not good(best):
        what = ("missing or changing some words" if best[4] < SAID_MIN
                else "broken by a " + format(best[1], ".1f") + " s silence" if best[1] > MAX_PAUSE
                else "off its natural pace" if not band[0] <= best[0] <= band[1]
                else format(best[2], "+.1f") + " semitones off the narrator's pitch (it is corrected next)"
                if abs(best[2]) > PITCH_BAND else f"swinging {best[3]:.1f} semitones in tone")
        warn(f"narration: this line is still {what} after {tries} more takes — listen to it: {text[:70]}")


def synthesize(text: str, voice: dict, out: Path) -> str:
    """Synthesize `text` into `out` (wav). Returns the engine actually used."""
    engine = voice.get("engine", "edge")
    chain = [engine]
    fb = voice.get("fallback")
    if fb and fb != engine:
        chain.append(fb)
    last: Exception | None = None
    for eng in chain:
        if eng in _failed_engines and eng != chain[-1]:
            continue
        if eng != engine and engine in _worked_engines:
            # The narrator already voiced part of this video: never switch to another voice mid-video.
            raise YtautoError(f"{engine} failed on: {text[:80]!r} ({last}); stopping rather than mixing voices")
        fn = ENGINES.get(eng)
        if not fn:
            raise YtautoError(f"Unknown TTS engine {eng!r}. Choose from {', '.join(ENGINES)}")
        try:
            v = voice if eng == engine else {**voice, "name": voice.get("fallback_name")}
            # model workers (Qwen, Chatterbox) can crash on a long run: restart and retry the same line
            tries = 5 if eng in ("qwen", "chatterbox") else 1
            for k in range(tries):
                try:
                    fn(text, v, out)
                    break
                except YtautoError as exc:
                    if k == tries - 1 or not re.search(r"crashed|failed to start|Broken pipe", str(exc)):
                        raise
                    warn(f"{eng} worker stopped ({exc}); restarting it and retrying this line ({k + 2}/{tries})")
                    import time as _t
                    _t.sleep(5)
            _worked_engines.add(eng)
            marker = out.with_suffix(".fallback")
            if eng != engine:   # cached under the primary engine's key: mark it so a later run retries the real engine
                marker.write_text(eng)
            else:
                marker.unlink(missing_ok=True)
            return eng
        except Exception as exc:  # noqa: BLE001 — fall through to the fallback engine
            last = exc
            if eng not in _failed_engines:
                warn(f"TTS engine '{eng}' failed ({str(exc).splitlines()[0][:200]})"
                     + (f"; falling back to '{chain[-1]}'" if eng != chain[-1] else ""))
            _failed_engines.add(eng)
    raise YtautoError(f"All TTS engines failed: {last}")


def _silence(path: Path, seconds: float) -> None:
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anullsrc=r={SAMPLE_RATE}:cl=mono",
         "-t", f"{max(seconds, 0.01):.3f}", "-sample_fmt", "s16", path])


def lead_in(audio: SceneAudio, seconds: float, cache: Path) -> SceneAudio:
    """The same scene audio with `seconds` of silence in front (the video's opening: music and picture only, then
    the first word). Caption and word timings move with it, so every cue still lands on its word."""
    if seconds <= 0:
        return audio
    out = cache / f"lead_{stable_hash('lead-v1', audio.path.name, round(seconds, 3))}.wav"
    if not out.exists():
        sil = cache / f"leadsil_{stable_hash(round(seconds, 3))}.wav"
        _silence(sil, seconds)
        lst = cache / f"leadlist_{out.stem}.txt"
        lst.write_text(f"file '{sil.resolve()}'\nfile '{audio.path.resolve()}'\n")
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
        lst.unlink(missing_ok=True)
    sh = lambda c: Cue(round(c.start + seconds, 3), round(c.end + seconds, 3), c.text)   # noqa: E731
    return SceneAudio(out, audio.duration + seconds, [sh(c) for c in audio.cues], [sh(w) for w in audio.words])


def _take_key(v: dict, sent: str) -> str:
    """The name one recorded take is kept under: everything that decides how the line sounds, and the line."""
    parts = [v.get("engine"), v.get("name"), v.get("rate"),
             v.get("pitch"), v.get("length_scale"), v.get("speed"), v.get("lang"),
             v.get("exaggeration"), v.get("cfg_weight"), v.get("reference"), v.get("tone"),
             v.get("instruct"), v.get("description"), v.get("model"), sent]
    if v.get("sampling") or v.get("fluent") is not None or v.get("engine") == "qwen":
        parts += [v.get("sampling"), v.get("fluent", True), "sent-v2"]
    if v.get("engine") == "chatterbox":
        parts.append("cbox-v2")   # earlier Chatterbox clone takes were silently Kokoro fallbacks
    if v.get("delivery") == "told":
        parts.append("told-v1")
    if v.get("pitch_hz"):          # the narrator's clip itself: a changed clip means new takes
        parts += [v.get("pitch_hz"), v.get("pace"), v.get("ref_text")]
    return stable_hash("sent-v1", *parts)


def _scene_items(text: str, voice: dict, settings: dict, fixed_duration: float | None) -> tuple[list[tuple], str]:
    """What a scene is voiced from (its passages and pauses) and the name its finished audio is kept under."""
    items = parse_directives(text)
    pol = settings.get("voice_polish") or {}
    phrasing = pol.get("mode") == "phrasing" and pol.get("enabled", True) is not False
    if voice.get("engine") in ("qwen", "chatterbox", "elevenlabs") and (not phrasing or pol.get("merge")):
        items = merge_passages(items)
    # v8: a told passage's pitch is moved by overlap-add (the voice stays the voice); v9: the pause trimmer keeps every
    # soft sound joined to the speech (soft last words were cut off before). Audio made the earlier ways is not reused.
    key = stable_hash("scene-audio-v9" if voice.get("delivery") == "told" else "scene-audio-v7", voice, items, float(settings["sentence_gap"]), fixed_duration,
                      settings["subtitles"]["max_chars"], settings.get("align"),
                      settings.get("voice_polish"), settings.get("pause_scale"),
                      *(["cbox-v2"] if voice.get("engine") == "chatterbox" else []))
    return items, key


def scene_take(text: str, voice: dict, cache: Path, settings: dict, fixed_duration: float | None):
    """For a scene read as one take: (the line, its voice, where the take is kept, whether the scene's finished
    audio is already there). None when the scene is made of several takes or pauses."""
    items, key = _scene_items(text, voice, settings, fixed_duration)
    if len(items) != 1 or items[0][0] != "say":
        return None
    _, sent, over = items[0]
    v = {**voice, **over}
    done = (cache / f"scene_{key}.wav").exists() and (cache / f"scene_{key}.json").exists()
    return sent, v, cache / f"sent_{_take_key(v, sent)}.wav", done


def build_scene_audio(text: str, voice: dict, cache: Path, settings: dict, fixed_duration: float | None) -> SceneAudio:
    """Voice every sentence of a scene, join them, and compute caption cues."""
    cache.mkdir(parents=True, exist_ok=True)
    sub = settings["subtitles"]
    gap = float(settings["sentence_gap"])
    pol = settings.get("voice_polish") or {}
    phrasing = pol.get("mode") == "phrasing" and pol.get("enabled", True) is not False
    items, key = _scene_items(text, voice, settings, fixed_duration)
    out = cache / f"scene_{key}.wav"
    meta = cache / f"scene_{key}.json"
    m = json.loads(meta.read_text()) if out.exists() and meta.exists() else {}
    if m and not m.get("fallback"):
        return SceneAudio(out, m["duration"], [Cue(**c) for c in m["cues"]], [Cue(**w) for w in m.get("words", [])])

    pieces: list[Path] = []
    cues: list[Cue] = []
    words: list[Cue] = []
    t = 0.0

    def silence(sec: float) -> Path:
        f = cache / f"gap_{int(round(sec * 1000))}.wav"
        if not f.exists():
            _silence(f, sec)
        return f

    pause_scale = float(settings.get("pause_scale", 1.0))
    used_fallback = False
    for i, item in enumerate(items):
        if item[0] == "pause":
            prev = items[i - 1] if i else None
            ends = bool(prev and prev[0] == "say" and re.search(r"[.!?][\"'”’)]*$", prev[1].strip()))
            dur = max(0.12, item[1] * pause_scale, gap if (phrasing and ends) else 0.0)
            pieces.append(silence(dur))
            t += dur
            continue
        _, sent, over = item
        v = {**voice, **over}
        raw = cache / f"sent_{_take_key(v, sent)}.wav"
        if phrasing:
            wav = best_take(sent, v, raw, pol)
        else:
            if not _fresh(raw):
                # recorded, checked and levelled under another name, and only then put in place: a run that is
                # stopped half-way never leaves an unchecked take behind
                new = raw.with_name(raw.stem + ".new.wav")
                synthesize(sent, v, new)
                guard_take(sent, v, new)
                if v.get("pitch_hz"):
                    match_pitch(new, float(v["pitch_hz"]))
                if v.get("engine") in ("qwen", "chatterbox") and v.get("level") is not False:
                    level_take(new)
                for mark in new.parent.glob(new.stem + "*.fallback"):
                    mark.replace(raw.with_suffix(".fallback"))
                new.replace(raw)
            wav = finish_take(raw, sent, v, pol)
        used_fallback = used_fallback or any(raw.parent.glob(f"{raw.stem}*.fallback"))
        d = ffprobe_duration(wav)
        if settings.get("align", "auto") != "off":
            align_words(sent, wav, settings.get("align", "auto"))
        sw = sentence_words(sent, d, wav.with_suffix(".words.json"))
        words.extend(Cue(round(t + w.start, 3), round(t + w.end, 3), w.text) for w in sw)
        chunks = caption_chunks(sent, int(sub["max_chars"]))
        total_chars = sum(len(c) for c in chunks) or 1
        ct = t
        exact = len(sw) == len(sent.split())  # word timings line up with our tokens
        wi = 0
        for ci, c in enumerate(chunks):
            n = len(c.split())
            if exact:
                c0 = t + sw[wi].start if ci else t
                c1 = t + (sw[wi + n].start if wi + n < len(sw) else d)
                cues.append(Cue(round(c0, 3), round(c1, 3), wrap_two_lines(c, int(sub["max_chars"]))))
                wi += n
            else:
                cd = d * len(c) / total_chars
                cues.append(Cue(round(ct, 3), round(ct + cd, 3), wrap_two_lines(c, int(sub["max_chars"]))))
                ct += cd
        pieces.append(wav)
        t += d
        nxt = items[i + 1] if i + 1 < len(items) else None
        if gap > 0 and nxt is not None and nxt[0] == "say":
            pieces.append(silence(gap))
            t += gap

    if fixed_duration and fixed_duration > t:
        pad = cache / f"pad_{key}.wav"
        _silence(pad, fixed_duration - t)
        pieces.append(pad)
        t = fixed_duration
    if not pieces:
        _silence(out, fixed_duration or 1.0)
        t = fixed_duration or 1.0
    else:
        lst = cache / f"list_{key}.txt"
        lst.write_text("".join(f"file '{p.resolve()}'\n" for p in pieces))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
        lst.unlink(missing_ok=True)
        t = ffprobe_duration(out)

    meta.write_text(json.dumps({"duration": t, "cues": [c.__dict__ for c in cues], "words": [w.__dict__ for w in words],
                                "fallback": used_fallback}))
    return SceneAudio(out, t, cues, words)


def sentence_words(sentence: str, duration: float, words_file: Path) -> list[Cue]:
    """Word timings for one voiced sentence: exact from Edge TTS, otherwise estimated by length."""
    if words_file.exists():
        try:
            data = json.loads(words_file.read_text())
            # Edge reports words without punctuation; map back onto our tokens when counts match.
            toks = sentence.split()
            if len(data) == len(toks):
                return [Cue(w["start"], w["end"], tok) for w, tok in zip(data, toks)]
            return [Cue(w["start"], w["end"], w["text"]) for w in data]
        except (ValueError, KeyError):
            pass
    toks = sentence.split()
    weights = [len(re.sub(r"\W", "", w)) + 2 for w in toks]
    total = sum(weights) or 1
    out, acc = [], 0.0
    for tok, wgt in zip(toks, weights):
        d = duration * wgt / total
        out.append(Cue(round(acc, 3), round(acc + d * 0.9, 3), tok))
        acc += d
    return out


def list_voices(engine: str, locale: str | None = None) -> list[str]:
    if engine == "edge":
        import edge_tts

        voices = asyncio.run(edge_tts.list_voices())
        rows = [f"{v['ShortName']:<34} {v['Gender']:<7} {v['Locale']}" for v in voices
                if not locale or v["Locale"].lower().startswith(locale.lower())]
        return sorted(rows)
    if engine == "piper":
        url = "https://huggingface.co/rhasspy/piper-voices/resolve/main/voices.json"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.loads(r.read())
        return sorted(k for k in data if not locale or k.lower().startswith(locale.lower().replace("-", "_")))
    if engine == "kokoro":
        from kokoro_onnx import Kokoro

        model, voices = ensure_kokoro()
        names = sorted(Kokoro(str(model), str(voices)).get_voices())
        hint = {"a": "US English", "b": "UK English"}
        return [f"{n:<16} {'female' if n[1] == 'f' else 'male':<7} {hint.get(n[0], n[0])}" for n in names
                if not locale or (locale.lower().startswith("en-gb") and n[0] == "b") or (locale.lower().startswith("en-us") and n[0] == "a")
                or locale.lower() == "en" and n[0] in "ab"]
    if engine == "espeak":
        return run([which("espeak-ng") or "espeak", "--voices"]).splitlines()
    return ["ElevenLabs: see https://elevenlabs.io/app/voice-library (use the voice id)"]
