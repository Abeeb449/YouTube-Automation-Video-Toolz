"""Writing a video's direction by hand: the shared helpers behind every project's `direct.py`.

A project's direct.py takes the narration word for word from its script.txt and gives each passage its shots:

    from ytauto.direct3d import Direction, shot, cam, tag, line, stamp …
    d = Direction(__file__)                 # reads script.txt beside it
    d.P(3, [shot(…), shot(…, cut="word")])  # the next three sentences, read as one passage, and their shots
    …
    d.write(settings=…, description=…)      # checks every cue word, then writes script.yaml

Nothing here belongs to one video: places, animals and shots are the project's own (see
.claude/skills/animal-documentary). Live 3D shots are explained in README → "Live 3D shots (`Shot3D`)".
"""
from __future__ import annotations

import math
import os
import re
from pathlib import Path

import yaml

from .config import CHANNEL_VOICE  # noqa: F401  (direct.py files: settings={"voice": dict(CHANNEL_VOICE)})
from .scriptfmt import parse_script
from .utils import warn

SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z"])')



class Direction:
    """The passages of one script and the shots given to them, in order."""

    def __init__(self, direct_py: str | Path, script: str = "script.txt"):
        self.here = Path(direct_py).resolve().parent
        self.script = parse_script((self.here / script).read_text(encoding="utf-8"))
        self.sentences = [s for p in self.script.paras for s in SENTENCE.split(p.text)]
        self.scenes: list[dict] = []
        self.pos = 0

    # ------------------------------------------------------------------------------------------ passages
    def P(self, n: int, shots, chapter: str | None = None, mood: str | None = None, **extra) -> dict:
        """The next n sentences of the script, read as one passage, with their shots (a later shot starts on its
        `cut` word). A passage that opens with a chapter card is a chapter of the video."""
        if self.pos + n > len(self.sentences):
            raise SystemExit(f"passage {len(self.scenes) + 1} asks for {n} sentences; only "
                             f"{len(self.sentences) - self.pos} are left in the script")
        text = " ".join(self.sentences[self.pos:self.pos + n])
        self.pos += n
        shots = shots if isinstance(shots, list) else [shots]
        if not chapter:
            card = next((g for g in (shots[0].get("props") or {}).get("gfx") or [] if g.get("type") == "chapter"), None)
            chapter = card["text"] if card else None
        sc: dict = {}
        if chapter:
            sc["chapter"] = chapter
        if mood:
            sc["mood"] = mood
        sc["text"] = text
        sc["visuals" if len(shots) > 1 else "visual"] = shots if len(shots) > 1 else shots[0]
        sc.update(extra)
        self.scenes.append(sc)
        return sc

    def remaining(self) -> list[str]:
        return self.sentences[self.pos:]

    # ------------------------------------------------------------------------------------------ checks
    def check(self, dip_chapters: bool = True) -> None:
        """Every sentence has a shot; every cue word is in its own passage; chapters open out of dark water."""
        if self.pos != len(self.sentences):
            raise SystemExit(f"{len(self.sentences) - self.pos} sentences of the script have no shot yet, "
                             f"starting with: {self.sentences[self.pos][:80]}")
        for i, sc in enumerate(self.scenes):
            _cue_words({k: v for k, v in sc.items() if k != "text"}, sc["text"], f"passage {i + 1}")
        if dip_chapters:
            for sc in self.scenes[1:]:
                if sc.get("chapter"):
                    first = sc["visuals"][0] if "visuals" in sc else sc["visual"]
                    if first.get("remotion") == "Shot3D":
                        first["props"].setdefault("enter", "dip")

    # ------------------------------------------------------------------------------------------ write
    def write(self, *, description: str, tags: list[str], settings: dict, thumbnail: dict | None = None,
              preset: str = "ocean", youtube: dict | None = None, sample_env: str = "SAMPLE", out_env: str = "OUT",
              partial: bool = False) -> Path:
        """Check, then write script.yaml beside direct.py (or into $OUT; only the first $SAMPLE passages when set).
        partial=True writes the passages given so far (for recording the narration before every shot exists)."""
        if not partial:
            self.check()
        sample = int(os.environ.get(sample_env, "0"))
        out = Path(os.environ.get(out_env, self.here))
        doc = {"preset": preset, "title": self.script.title, "description": description, "tags": tags,
               "sources": self.script.sources, **({"thumbnail": thumbnail} if thumbnail else {}),
               "youtube": youtube or {"privacy": "private", "category_id": 15, "synthetic_media": True},
               "settings": settings, "scenes": self.scenes[:sample] if sample else self.scenes}
        head = (f"# {self.script.title}\n"
                "# Written by direct.py from script.txt (the narration is the script, word for word). Change the shots in\n"
                "# direct.py and run it again; this file is what gets rendered.\n")
        out.mkdir(parents=True, exist_ok=True)
        path = out / "script.yaml"
        path.write_text(head + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=130), encoding="utf-8")
        print(f"{len(doc['scenes'])} passages, {sum(len(s['text'].split()) for s in doc['scenes'])} words → {path}")
        return path


def _norm(w: str) -> str:
    return re.sub(r"[^\w]", "", w.lower())


def _has(phrase: str, text: str) -> bool:
    phrase = re.sub(r"(#\d+)?([+-]\d+(\.\d+)?)?$", "", phrase)
    toks, want = [_norm(w) for w in text.split()], [_norm(w) for w in phrase.split() if _norm(w)]
    return any(all(toks[i + j] == want[j] or (j == len(want) - 1 and toks[i + j].startswith(want[j])) for j in range(len(want)))
               for i in range(len(toks) - len(want) + 1))


def _cue_words(node, text: str, where: str) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            if (k in ("at", "out", "cut") or k.endswith("At")) and isinstance(v, str):
                if not _has(v, text):
                    raise SystemExit(f"{where}: the word {v!r} is not in the passage: {text}")
            else:
                _cue_words(v, text, where)
    elif isinstance(node, list):
        for v in node:
            _cue_words(v, text, where)


# ---------------------------------------------------------------------------------------------- shots
def shot(env, cast, camera, gfx=None, cut=None, props=None, **kw) -> dict:
    """A live 3D shot: a place (env), the animals in it (cast), a moving camera, graphics on the narrator's words."""
    v = {"remotion": "Shot3D", "props": {"env": env, "cast": cast, "camera": camera, "gfx": gfx or [],
                                         **({"props": props} if props else {}), **kw}}
    if cut is not None:
        v["cut"] = cut
    return v


def animal(model: str, ident: str, length: float, path=None, **kw) -> dict:
    a = {"id": ident, "model": model, "length": length, **kw}
    h = float(kw.get("heading") or 0)
    if path and abs((h + 180) % 360 - 180) > 90 and "squid" not in model.lower():
        # on a path the animal already faces the way it moves; heading only turns it from there
        warn(f"{ident}: heading {h:g} on a path turns the animal round, so it would swim backwards. Leave heading out "
             "(or keep it under 90) and reverse the path to change which way it faces")
    if path:   # (u, point) pairs, or {"at": "word", "p": point} for a turn that comes on a word of the narration
        a["path"] = [k if isinstance(k, dict) else {"u": k[0], "p": k[1]} for k in path]
    return a


def cam(*keys) -> list[dict]:
    """Camera keys: (u, position, look-at[, extra]). Positions in metres, y up, the sea surface at y = 0."""
    out = []
    for k in keys:
        d = {"u": k[0], "pos": k[1], "look": k[2]}
        if len(k) > 3:
            d.update(k[3])
        out.append(d)
    return out


def follow(actor: str, a, b, fov: float = 38, point=None, mid=None) -> list[dict]:
    """A camera that travels with an animal: where it sits beside it at the start (and middle) and at the end."""
    keys = [{"u": 0, "pos": a, "rel": actor, "look": actor, "fov": fov}]
    if mid:
        keys.append({"u": 0.5, "pos": mid, "rel": actor, "look": actor, "fov": fov})
    keys.append({"u": 1, "pos": b, "rel": actor, "look": actor, "fov": fov})
    if point:
        for k in keys:
            k["point"] = point
    return keys


def mcam(*keys) -> list[dict]:
    """Map and globe camera keys: (u, [lon, lat], distance, tilt, bearing[, extra])."""
    out = []
    for k in keys:
        d = {"u": k[0], "over": list(k[1]), "dist": k[2], "tilt": k[3], "bearing": k[4], "fov": 34}
        if len(k) > 5:
            d.update(k[5])
        out.append(d)
    return out


def MAP(bbox, **kw) -> dict:
    return {"kind": "map", "map": {"bbox": bbox, **kw}}


def GLOBE(**kw) -> dict:
    return {"kind": "globe", "map": kw}


def pin(place, when=None, **kw) -> dict:
    return {"lon": place[0], "lat": place[1], **({"at": when} if when is not None else {}), **kw}


def geo(place, h: float = 7) -> dict:
    return {"geo": list(place), "h": h}


def at(actor: str, point=None) -> dict:
    return {"actor": actor, **({"point": point} if point else {})}


# ---------------------------------------------------------------------------------------------- graphics
def tag(when, anchor, text, sub=None, dir="ne", **kw) -> dict:
    return {"type": "tag", "at": when, "anchor": anchor, "text": text, **({"sub": sub} if sub else {}), "dir": dir, **kw}


def line(when, text, hi=None, **kw) -> dict:
    return {"type": "line", "at": when, "text": text, **({"hi": hi} if hi else {}), **kw}


def stamp(when, text, sub=None, **kw) -> dict:
    return {"type": "stamp", "at": when, "text": text, **({"sub": sub} if sub else {}), **kw}


def chapter(n: int, text: str) -> dict:
    return {"type": "chapter", "at": 0.25, "n": f"{n:02d}", "text": text}


def note(when, anchor, text, **kw) -> dict:
    return {"type": "note", "at": when, "anchor": anchor, "text": text, **kw}


def count(when, to, **kw) -> dict:
    return {"type": "count", "at": when, "to": to, **kw}


def title(when, lines, **kw) -> dict:
    return {"type": "title", "at": when, "lines": lines if isinstance(lines, list) else [lines], **kw}


# ---------------------------------------------------------------------------------------------- movement
def across(y, z0=0.0, z1=0.0, x0=-14.0, x1=12.0, rise=0.5, bow=1.5):
    """A swim past the camera from left to right (or right to left with x0 > x1), in a gentle curve."""
    return [(0, [x0, y, z0]), (0.5, [(x0 + x1) / 2, y + rise / 2, (z0 + z1) / 2 + bow]), (1, [x1, y + rise, z1])]


def tape(when, x, z, length, heading, label=None, off=0.75, **kw) -> dict:
    """A measuring line on the ground along something lying at (x, z), on the camera's side of it (camera at +z)."""
    c, sn = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    a = [round(x - length / 2 * c, 2), 0.03, round(z + length / 2 * sn + off, 2)]
    b = [round(x + length / 2 * c, 2), 0.03, round(z - length / 2 * sn + off, 2)]
    if a[0] > b[0]:
        a, b = b, a
    return {"type": "measure", "at": when, "from": {"world": a}, "to": {"world": b}, "value": length, "unit": " m", "off": 0,
            **({"label": label} if label else {}), **kw}


def school(make, n, y, x_span=22.0, z_near=6.0, z_far=-9.0, travel=9.0, length=2.2, prefix="s", **kw) -> list[dict]:
    """n animals cruising slowly to and fro through the picture, spread through its depth. make(id, length, path, **kw)."""
    out = []
    for i in range(n):
        d = 1 if i % 2 else -1
        x0 = -x_span / 2 + x_span * ((i * 0.37) % 1.0)
        z = z_near + (z_far - z_near) * ((i * 0.61 + 0.2) % 1.0)
        yy = y + 0.9 * ((i * 0.43) % 1.0)
        out.append(make(f"{prefix}{i}", round(length * (0.88 + 0.24 * ((i * 0.29) % 1.0)), 2),
                        [(0, [round(x0 - d * travel / 2, 2), round(yy, 2), round(z, 2)]),
                         (0.5, [round(x0, 2), round(yy + 0.15, 2), round(z + 0.8 * d, 2)]),
                         (1, [round(x0 + d * travel / 2, 2), round(yy, 2), round(z + 0.3, 2)])], **kw))
    return out
