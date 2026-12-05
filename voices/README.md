# The channel's voice

| File | What it is |
|---|---|
| `ryan-opening.wav` / `.json` | The first two sentences of the opening passage of "Sperm Whales are so Terrifying.... Here's Why?" (Qwen3-TTS speaker Ryan, the owner's chosen tone). The owner chose this passage as the voice of every narration: every passage of every video is matched to its pitch level, rise and fall, pace and even loudness (`settings.voice.match`, `CHANNEL_VOICE` in `ytauto/config.py`). The `.json` holds its words. |

Only this clip is kept, so nothing else can find its way into a narration. Replace it only when the owner chooses a new
voice (from MP3 samples), and send them the new narration as an MP3 before anything is rendered with it.
