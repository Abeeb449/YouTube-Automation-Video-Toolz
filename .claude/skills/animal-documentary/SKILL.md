---
name: animal-documentary
description: Use for ANY animal documentary on the faceless channel — land, air, rivers, insects, reptiles, birds, mammals or sea life ("make a video about honey badgers", "why nothing hunts the X", "the deadliest X", "danger and wonder video about X"). Turns a title or plain script into a narrated 1080p video with real photo and video B-roll from free sources, 3D close-ups with callouts, typed date cards, highlighted source clippings, infographics, natural narration and ducked music, using ytauto with `preset: nature`.
---

# Animal Documentary (any species)

The complete production playbook for any niche (stack, workflow, rules, checks, render, mistakes to avoid) is
`agent/SYSTEM_PROMPT.md`; the quality-check tools are in `tools/` (`tools/README.md`).

This is the general workflow for every video on the channel. Nothing here is specific to one animal; the
leopard-seal project (`projects/sea-lions-fear-leopard-seals`) is only a worked example. Use the
`ocean-documentary` skill instead when you want the drawn deep-sea look (flat vector creatures, depth meters, sonar).

## The channel's look: live 3D, built for each script

The channel owner's standard, set after the orca video (`projects/two-orcas-great-white-coast`), which is the worked
example of it:

- **Footage where it exists, live 3D where it does not** (the owner's rule for every video after the orca one, which
  stays 3D only because the owner likes it that way):
  1. Collect the b-roll the script asks for first (`python -m ytauto broll <project>`, then read
     `build/broll_report.txt` and look at `build/broll_sheet.jpg`). Only the script's own cues, only material that is
     free for commercial use and passes the picture check.
  2. A cue whose footage was found is shown with that footage; a cue with none is a live 3D shot built for the
     sentence. Found for some cues and not for others: the video mixes the two. Found for none: the whole video is
     3D, like the orca video.
  3. Write each cued shot as the footage with its 3D shot as `fallback_visual`, so what is shown is decided by what
     was really collected, at render time, and a failed download never leaves a hole.
  4. Footage is never a still frame: clips play, photos get a slow camera move, and both carry the same graphics
     (`remotion/src/stage/gfx.tsx`, `GfxLayer`) on the narrator's words as the 3D shots do, so the two kinds of shot
     read as one film. Where a footage template cannot take that graphics layer yet, give it the layer first.
- **A live 3D shot is `Shot3D` (README → "Live 3D shots").** A real place, animals that swim through it, a camera that
  never stands still, graphics pinned to the picture that land on the narrator's words. No flat cut-outs sliding over
  a background, no still frames.
- **Build each video from its own script.** Read the passage, decide what the viewer should be looking at while it is
  said, and build that shot. Do not reuse another video's sequence of shots, and do not rebuild a reference video's
  structure: references show the level of craft to reach, they are not a template.
- **Only the animals of this story.** A shot loads just the models it names (`cast`). Never stand in one animal for
  another; if the script mentions an animal there is no model of, show the place, a map or the numbers instead, or
  build the model (`blender/sealife.py` → `python -m ytauto models3d`).
- **One passage, one or more shots, cut on words.** `P(n, [shot, shot, …])` in the project's `direct.py`; later shots
  start on their `cut` word. Check the result with test frames of every shot before a full render.
- **Graphics in the channel's colours** (`agent/BRAND.md`): white, yellow running into orange, on the picture itself.
- **Narration:** `settings={"padding": 0.55, "voice": dict(CHANNEL_VOICE)}` (`ytauto/config.py`; the presets carry it too): Ryan, told, the
  owner's chosen tone, every passage matched to `voices/ryan-opening` (the opening passage the owner chose), so it is
  one voice from the first passage to the last. The voice is never changed without the owner hearing an MP3 first.
- When something is replaced (a model, a voice, a direction), delete what it replaces in the same change.

The planner path below still exists for a quick first cut from a bare script.

## Fastest path: script only

1. Save the narration as `projects/<slug>/script.txt`. First line `# Title`, blank lines between paragraphs,
   optional `# Chapter` lines. Add a line `Subject: <animal>` if the title doesn't name the animal plainly.
2. `python -m ytauto make projects/<slug>/script.txt --style nature` (or run the GitHub Action with style *nature*).

The planner then, for every beat:
- **names a body part** (teeth, claws, skin, eyes, tentacles, wings, stinger…) → close-up of exactly that part on
  the 3D model with a callout line, where a model exists (`ANATOMY_3D` in `ytauto/planner.py`);
- **gives a year or date** → a typed `DateStamp` (with the place if one is named), then the beat's visual;
- **gives a percentage** → `DotGrid`; another number with a unit → `Counter`;
- **is a short punchy line** → `Statement`;
- **has a `B-roll:` / `Video:` / `Photo:` line under it in the creator's script** → that stock footage, searched
  with the script's own words (`PhotoStory` photos, video clips), with the drawn shot as fallback;
- otherwise → the style's animated/drawn shot.
**B-roll is only what the script asks for.** Never pick search words yourself and never add stock footage to a
scene the script didn't mark (`--broll auto` exists for the old behaviour, off by default). The whole script's
b-roll is collected before the edit (`python -m ytauto broll <project>` → `build/broll_report.txt`,
`build/broll_sheet.jpg`): every item is checked by the picture check (real photo, right species not a look-alike,
wild not captive, the scene the search words describe, nothing graphic). Look at the sheet before rendering.

Then run `python -m ytauto check projects/<slug>` (originality against your other videos, unsourced facts, shot
variety, YouTube readiness) and **review `script.yaml` before rendering** and sharpen it by hand (or ask any AI assistant with
`agent/SYSTEM_PROMPT.md` + `agent/SKILL.md`): pin the best photos under `assets/`, add `mark:` circles on the
detail being described, add `ClipCard`s for studies you actually cite, add maps for places.

## Rules that make it look professional (from the reference videos and the documentary-explainer skill)

- **Show exactly what is being said, at the word it is said.** Teeth → teeth. A place → a map or date card.
  A study → a clipping with the key phrase highlighted. Never a closed mouth during a line about teeth, never a
  swimming animal when the line says it rests on land.
- A new shot every 3–6 seconds; nothing is ever static (Ken Burns, parallax, camera push-ins on everything).
- Cuts land on phrase boundaries. Pauses in the voice only after complete thoughts.
- Real photos for real animals, places and events; 3D or drawings for what cameras rarely capture
  (inside a mouth, hunting from below, scale comparisons).
- Monochrome that blooms into colour for reveals; typed date cards with ticks; light leaks on photo cuts.
- Music 18–22 dB under the voice, ducked under every sentence; no drums.
- Facts on screen must be real. Never invent quotes or sources; `ClipCard` only for sources you can cite.

## Assets for a new animal

| Need | Free option |
|---|---|
| Photos | automatic (`stock:<query>`: iNaturalist for the exact species, then Unsplash with a key, Openverse, Wikimedia Commons, NASA; Pexels/Pixabay with a key) or your own files in `assets/` |
| Video clips | automatic (`stock:<query>` as a visual; Commons / NASA; Pexels/Pixabay with a key) |
| Cut-out for parallax | automatic with `parallax: true` (rembg) or `python -m ytauto cutout photo.jpg` |
| 3D close-up | add a builder to `blender/creatures3d.py` + an entry in `ytauto/sprites.py` SETS and `ANATOMY_3D` |
| Drawn animal | `image: assets/x.png` (transparent PNG) on any OceanScene actor, or a LottieFiles `lottie:` |

Licences are checked automatically: only CC0, public domain and CC BY (plus the Unsplash/Pexels/Pixabay licences);
never NC or ND. Each photo's author, licence and link go into the video description automatically, and
`build/credits.json` keeps the full licence record. Use a species' common name in `stock:` queries ("stock:honey
badger") so iNaturalist can match the exact animal.

## Voice

Two narration styles (`settings.narration`):
- `natural` (default): the voice reads the script as written, the way it naturally speaks. `[tone …]` and
  `[pause]` tags are ignored.
- `polished`: each sentence is listened back, re-voiced if a word breaks or is misread, its pauses moved to
  punctuation, and `[tone …]` / `[pause 0.4]` tags are performed.

Narrator: Qwen Ryan, natural read (the channel voice; no audio watermark). Check the narration alone before
rendering: `python -m ytauto voiceover projects/<slug>` → `build/voiceover.mp3`.

## Before handing a video over

A render that finished is not yet a video that is ready. Look at the finished file itself, every time:

1. One frame every 2.5 seconds of the whole video, on labelled sheets (ffmpeg `select='not(mod(n\,75))'`, `tile`), and
   read them all: words that touch each other, a label cut by the edge of the picture or lying on an animal, a shot
   that shows the wrong animal, an empty or frozen stretch. Look closer (a larger frame) wherever a sheet leaves doubt.
2. `build/thumbnail.jpg` must be the designed thumbnail. A warning "DESIGNED THUMBNAIL NOT DRAWN" in the log means it
   is the plain stand-in: fix the cause, never hand that one over.
3. `build/audio_check.txt`: no sudden sounds, and the true peak under -1 dB. `build/parallel_report.txt`: every clip
   present. The description under 5,000 characters, with the thumbnail photo credits.
4. The narration alone (`python -m ytauto narrate <project>` → `build/narration.mp3`): one voice throughout. A change
   to the voice goes to the owner as an MP3 first, and nothing is rendered again until the owner says so. When the
   approved change leaves every scene's length and word timings as they were, put the new sound on the finished
   picture (`render --picture <the approved video>`) and check the picture packet for packet against the approved
   file; when timings change, it is a render.
5. What is wrong is fixed in the engine when it can happen again (so the next video cannot have it), in the script's
   direction when it belongs to this one shot, previewed on the changed shots, and the video is rendered again.

Full reference for every template and prop: `agent/SKILL.md`.
