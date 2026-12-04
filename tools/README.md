# Quality-check tools

The checks used on every video, in the order of the production workflow (`agent/SYSTEM_PROMPT.md`, section 5).
Run them from the repository root. Each one prints what it found; the ones that make pictures say where they wrote them.

| Tool | When | What it does |
|---|---|---|
| `frames.py <project> <dir> all\|3.2,11.1 [n] [--estimated]` | before the narration (`--estimated`) and after every recording | still frames of chosen live 3D shots at the narration's timings (Remotion stills, half size) |
| `sheet.py <dir> <prefix> [per sheet]` | after `frames.py` | contact sheets: one row per shot, labelled |
| `cuecheck.py <project>` | after every recording | cut words not found, shots under 1.2 s, labels on screen for under 1.5 s |
| `tone_samples.py <project> <passage> <dir> tones.json` | before recording a narration in a new tone | that passage in several tones, as MP3s for the owner, with pace, pitch, pauses and voice match |
| `narration_check.py <project> [home Hz]` | after recording | per passage: pace against natural length, longest pause inside a sentence, sentence breaks, pitch, tone movement |
| `voice_match.py <project>` | after recording | match of every passage to the approved narrator (target average about 0.98) |
| `retake.py <project> 7,15 [takes]` | for passages that fail | several takes each; keeps the one that passes every check at a natural pace as heard and sounds most like the narrator |
| `narration_mp3.py <project> <out.mp3>` | before asking the owner | the whole narration as one MP3 |
| `video_sheets.py <video.mp4> <dir>` | on the finished render | one frame every 2.5 s on labelled sheets |

`voicematch.py` and `voice_server.py` are the shared voice-match helper (WavLM speaker embeddings, run in the voice
engine's Python, `YTAUTO_QWEN_PYTHON`). The reference is the approved orca narration by default; set
`YTAUTO_VOICE_REF` and `YTAUTO_VOICE_REF_START` to use another approved narration.

Environment: `YTAUTO_CHROME` (a Chromium for Remotion stills), `J` (parallel stills; 2 while a narration records),
`REBUNDLE=1` (after changing `remotion/src`), `YTAUTO_WHISPER_MODEL=small.en` (word checks), `SEED_BASE` (a fresh set
of retakes).
