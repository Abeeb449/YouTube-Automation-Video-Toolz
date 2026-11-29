"""Director's notes for "Why Pygmy Killer Whales Are So Terrifying?" → script.yaml.

Built from this script alone: the narration is script.txt word for word, and each passage gets the pictures its
sentences call for. Live 3D shots (`Shot3D`) wherever there is no free footage; the one piece of footage the
script asks for that exists (a real photo of a pygmy killer whale's white scar, scene 6) is used as a photo shot
with the same moving camera and graphics, with the 3D scarred whale as its fallback. The script's two video cues
(a pod off Hawaii, the 2018 stranding on Ninety Mile Beach) found no footage that is free for commercial use, so
those passages are 3D, as the channel's owner asked.

Only the animals of this story are in it: pygmy killer whales (adults, a calf, a scarred one, one with shark bites,
one with its mouth open, its skeleton and skull), the pilot whales and spotted dolphins of the 1963 tank, the false
killer whale (a relative), and squid, fish and mackerel (its food).

    python projects/pygmy-killer-whales-terrifying/direct.py        # rewrites script.yaml beside it
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ytauto.direct3d import (GLOBE, MAP, Direction, animal, at, cam, chapter, count, follow, geo, line, mcam,  # noqa: E402
                             note, pin, school, shot, stamp, tag, tape, title)

d = Direction(__file__)


# ------------------------------------------------------------------------------------------ the animals
def pk(i, L=2.4, path=None, lo=False, model=None, **kw):
    """A pygmy killer whale (2.6 m at most)."""
    return animal(model or ("pygmyKillerLo" if lo else "pygmyKiller"), i, L, path, **kw)


def scarred(i, L=2.4, path=None, **kw):
    return animal("pygmyKillerScarred", i, L, path, **kw)


def gape(i, L=2.4, path=None, **kw):
    return animal("pygmyKillerGape", i, L, path, **kw)


def pilot(i, L=3.8, path=None, **kw):
    return animal("pilotWhale", i, L, path, **kw)


def fkw(i, L=5.6, path=None, **kw):
    return animal("falseKiller", i, L, path, **kw)


def spotted(i, L=2.0, path=None, lo=False, **kw):
    return animal("spottedDolphinLo" if lo else "spottedDolphin", i, L, path, **kw)


def squid(i, L=0.45, path=None, lo=True, **kw):
    return animal("squidLo" if lo else "squid", i, L, path, **kw)


def fish(i, L=0.38, path=None, lo=True, **kw):
    return animal("mackerelLo" if lo else "mackerel", i, L, path, **kw)


BONES = {"xray": {"at": 0, "d": 0.01}, "parts": {"skeleton": {"at": 0}}}     # the skin as glass, the bones inside


def skull(i, pos, heading, L=0.42, **kw):
    return animal("feresaSkull", i, L, pos=pos, heading=heading, pose="still", **kw)


def pod(n, y, prefix="p", lo=True, length=2.4, **kw):
    """n pygmy killer whales cruising slowly through the picture, spread through its depth."""
    return school(lambda i, L, path, **k: pk(i, L, path, lo=lo, **k), n, y, length=length, prefix=prefix, **kw)


def ring_of(n, r, y=-0.32, cx=0.0, cz=0.0, prefix="r", drift=1.6, lo=True, spin=1):
    """A school resting at the surface in a rough circle, drifting slowly round (seen from the air)."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + 0.35 * math.sin(i * 1.7)
        rr = r * (0.78 + 0.4 * ((i * 0.37) % 1.0))
        x, z = cx + rr * math.cos(a), cz + rr * math.sin(a)
        tx, tz = -math.sin(a) * spin, math.cos(a) * spin
        out.append(pk(f"{prefix}{i}", round(2.1 + 0.45 * ((i * 0.53) % 1.0), 2),
                      [(0, [round(x, 2), y, round(z, 2)]), (1, [round(x + tx * drift, 2), y, round(z + tz * drift, 2)])],
                      lo=lo, amp=0.45, beat=0.6, bob=0.4))
    return out


def logging(n, y=-0.3, x0=-8.0, z0=-6.0, prefix="l", drift=1.2):
    """Whales resting at the surface side by side, all facing the same way (seen from the air)."""
    out = []
    for i in range(n):
        x = x0 + 3.2 * (i % 5) + 0.9 * ((i * 0.41) % 1.0)
        z = z0 + 4.2 * (i // 5) + 1.1 * ((i * 0.67) % 1.0)
        out.append(pk(f"{prefix}{i}", round(2.15 + 0.4 * ((i * 0.29) % 1.0), 2),
                      [(0, [round(x, 2), y, round(z, 2)]), (1, [round(x + drift, 2), y, round(z + 0.1, 2)])], lo=True, amp=0.3, beat=0.4, bob=0.4))
    return out


def loop(cx, cz, rx, rz, y, n=9, turns=1.0, phase=0.0, dy=0.0):
    """A path round an ellipse (whales circling a tank)."""
    return [(k / (n - 1), [round(cx + rx * math.cos(phase + 2 * math.pi * turns * k / (n - 1)), 2),
                           round(y + dy * math.sin(3 * math.pi * k / (n - 1)), 2),
                           round(cz + rz * math.sin(phase + 2 * math.pi * turns * k / (n - 1)), 2)]) for k in range(n)]


# ------------------------------------------------------------------------------------------ things and people
def boat(i="boat", pos=(0, 0, 0), heading=0, length=8.5, **kw):
    return {"kind": "boat", "id": i, "pos": list(pos), "heading": heading, "length": length, **kw}


def person(i, pos, heading, pose="stand", **kw):
    return {"kind": "person", "id": i, "pos": list(pos), "heading": heading, "pose": pose, **kw}


def MAN(**kw):
    """The man at the far edge of the 1963 tank, inside the rail, facing the water."""
    return person("man", (2.5, 0.45, -4.25), -90, "reach", jacket="#e9ecee", **kw)


def P_(name, point=None):
    """A thing in the shot as an anchor for graphics."""
    return {"prop": name, **({"point": point} if point else {})}


def gfx(kind, when, **kw):
    return {"type": kind, "at": when, **kw}


def dim(when=0.0, to=0.32):
    return {"type": "dim", "at": when, "to": to}


def icons(items, **kw):
    return {"type": "icons", "at": items[0]["at"], "items": items, **kw}


# ------------------------------------------------------------------------------------------ places
OPEN = {"kind": "sea", "depth": 0.3}
BLUE = {"kind": "sea", "depth": 0.18}
DEEP = {"kind": "sea", "depth": 0.7}
NIGHT = {"kind": "sea", "depth": 0.55, "water": "night"}
SURF = {"kind": "surface", "sky": "day", "swell": 0.25}
AIR = {"kind": "aerial", "water": "blue"}
TANK = {"kind": "pool", "pool": [14, 8, 3.4]}
STUDIO = {"kind": "studio"}
SAND = {"kind": "beach", "sky": "overcast", "sun": [0.4, 0.7, 0.6]}
SAND_DUSK = {"kind": "beach", "sky": "dusk", "sun": [-0.78, 0.24, 0.3]}
MARSH = {"kind": "surface", "sky": "overcast", "water": "murky", "swell": 0.04}
OLD = {"grade": "archive"}
NET = "#3e4f48"                   # fishing net, dark green
# the marsh: reeds standing in the shallow water behind the whales, and a low mud bank with reeds where the angler stands
MARSH_REEDS = [{"kind": "reeds", "id": "reeds", "n": 90, "x": [-16, 16], "z": [-16, -6.5], "height": 1.7},
               {"kind": "reeds", "id": "bank", "pos": [-3.6, 0, -1.0], "bank": [2.4, 1.8, 0.33], "n": 14, "x": [-2.4, 1.8], "z": [-1.7, -0.7],
                "height": 1.3, "y": 0.0}]        # events of 1952–1963: old film

# [longitude, latitude]
KONA, OAHU, MAUI, HAWAII_ISLAND = (-156.05, 19.62), (-158.0, 21.47), (-156.33, 20.8), (-155.5, 19.6)
HAWAII = (-157.3, 20.7)
TAIJI, LONDON, AFRICA = (135.94, 33.6), (-0.13, 51.52), (20.0, 4.0)
WAVELAND, NINETY_MILE, NEW_CALEDONIA = (-89.38, 30.29), (173.0, -34.85), (165.6, -21.3)
SULU, PHILIPPINES, BORNEO = (120.6, 8.4), (122.6, 11.6), (116.4, 5.2)
SRI_LANKA, INDIAN_N, E_PACIFIC = (80.7, 7.9), (70.0, 12.0), (-108.0, 10.0)
HAWAII_MAIN = [[-160.4, 18.6], [-154.6, 22.4]]
KONA_BOX = [[-156.7, 18.8], [-154.8, 20.4]]
MAUI_BOX = [[-157.3, 20.2], [-155.8, 21.3]]
JAPAN_KII = [[134.7, 32.9], [137.2, 34.6]]
NZ_NORTH = [[171.6, -36.2], [175.2, -34.0]]
SULU_BOX = [[114.5, 3.0], [127.0, 13.6]]
SRI_BOX = [[77.6, 5.0], [84.2, 10.4]]
E_PAC_BOX = [[-128.0, -4.0], [-78.0, 26.0]]

# the scar photo (scene 6's b-roll): a CC BY 4.0 photo by Stéphane Lesbats (Ifremer), kept in assets/ with its
# licence record beside it, so it is credited in the description; the scar is the pale line behind the eye
SCAR_PHOTO = {"photo": "assets/pygmy-killer-whale-scar.jpg", "focus": [0.6, 0.39], "zoom": [1.05, 1.34], "pan": 1}
SCAR = {"img": [0.565, 0.43]}


# ====================================================================================== HOOK
d.P(3, [
    # off Hawaii: the research boat idles while a few pygmy killer whales roll at the surface beside it
    shot(SURF, [pk(f"w{i}", 2.2 + 0.12 * (i % 3), [(0, [-12 + 3.2 * i, -0.3 - 0.03 * (i % 2), -2.6 - 1.5 * (i % 3)]),
                                                   (1, [-6 + 3.2 * i, -0.28, -2.2 - 1.5 * (i % 3)])], lo=True, amp=0.55) for i in range(5)],
         cam((0, [-9, 1.5, 7], [-4, 0.1, -3], {"fov": 38}), (1, [-5.5, 1.4, 6], [-1, 0.1, -3.2], {"fov": 38})),
         [tag("boat", P_("boat"), "Research boat", "off Hawaii", "ne"),
          count("twenty", 20, suffix="+", kicker="years following them", label="by boat", x=0.8, y=0.62, size=150)],
         props=[boat(pos=(4, 0, -10), heading=200, crew=2)]),
    # 400 whales, each known by its fin
    shot(OPEN, pod(7, -4.5, length=2.4),
         cam((0, [0, -4, 12], [0, -4.4, 0], {"fov": 42}), (1, [2.5, -3.6, 10], [1, -4.4, 0], {"fov": 42})),
         [dim("photographed", 0.3),
          gfx("catalog", "photographed", cols=25, rows=8, n=400, prefix="", d=1.6, title="Photographed", sub="individual whales",
              y=0.12, hot=77, out="met"),
          count("sixty", 60, suffix="+", kicker="met them", label="times", x=0.5, y=0.36, size=200)], cut="They"),
    # and never once seen eating
    shot(NIGHT, [pk("w", 2.4, [(0, [-7, -5.6, -0.5]), (1, [5, -5.3, 0.5])]),
                 *[squid(f"s{i}", 0.45, [(0, [-0.5 + 0.9 * i, -6.3 + 0.35 * (i % 3), 1.2 + 0.4 * (i % 2)]), (1, [-1.2 + 0.9 * i, -6.1 + 0.35 * (i % 3), 1.5 + 0.4 * (i % 2)])])
                   for i in range(5)]],
         cam((0, [-1.5, -5.2, 5.4], [0, -5.8, 0], {"fov": 42}), (1, [1.0, -5.0, 4.8], [1.2, -5.7, 0], {"fov": 42})),
         [{"type": "rows", "at": "never", "title": "In all that time", "side": "left", "y": 0.22, "w": 620,
           "rows": [{"k": "Chasing prey", "v": "never documented", "at": "chasing"},
                    {"k": "Eating a meal", "v": "never documented", "at": "meal", "hot": True}]}], cut="In all"),
], chapter="Intro")

d.P(4, [
    # out of the dark: a reputation
    shot(DEEP, [pk("w", 2.5, [(0, [-0.5, -6.4, -16]), (1, [0.8, -5.6, 5])], shadow={"from": 1, "to": 0.25, "at": "reputation", "d": 1.6})],
         cam((0, [0.4, -5.3, 10], [0, -6, 0], {"fov": 38}), (1, [1.4, -5.0, 9.4], [0.6, -5.8, 0], {"fov": 38})),
         [line("fierce", "A fierce reputation", "fierce")]),
    # 1963: one animal in a tank
    shot(TANK, [pk("t", 2.4, loop(0, 0, 4.2, 2.0, -0.9, n=9, turns=0.6))],
         cam((0, [8.5, 3.6, 6.5], [0.5, -0.8, 0], {"fov": 42}), (1, [6.5, 3.0, 6.0], [0, -0.8, 0], {"fov": 42})),
         [stamp("1963", "1963", "one captive animal")], cut="much", **OLD),
    # it swam at a man's outstretched arm, mouth open
    shot(TANK, [gape("g", 2.4, [(0, [-3.5, -0.7, 1.2]), (1, [2.2, -0.3, -1.9])])],
         cam((0, [-2.0, 2.2, 5.2], [1.8, 0, -2.4], {"fov": 40}), (1, [-0.6, 1.8, 4.3], [2.2, 0, -2.6], {"fov": 40})),
         [tag("mouth", at("g", "mouth"), "Mouth open", dir="sw")],
         props=[MAN(reachAt="outstretched")], cut="That animal", **OLD),
    # the young pilot whale, dead on the floor of the tank
    shot(TANK, [pilot("pw", 2.7, pos=[-0.6, -3.05, 0.4], heading=30, roll=-80, pose="limp")],
         cam((0, [2.6, 2.2, 3.4], [-0.5, -2.9, 0.3], {"fov": 40}), (1, [1.6, 1.7, 2.6], [-0.6, -2.9, 0.3], {"fov": 40})),
         [tag("dead", at("pw", "flank"), "Young pilot whale", "found dead", "ne", out="autopsy"),
          {"type": "ring", "at": "blow", "anchor": at("pw", "melon"), "r": 70},
          tag("blow+0.3", at("pw", "melon"), "A single hard blow to the head", "the autopsy", "nw")], cut="A young", **OLD),
    # reputation against evidence
    shot(OPEN, [pk("w", 2.4, [(0, [-12, -4.4, -3]), (1, [12, -4.0, -1])])],
         cam((0, [0, -4, 11], [0, -4.3, 0], {"fov": 40}), (1, [1.5, -3.7, 10], [0.5, -4.2, 0], {"fov": 40})),
         [dim(0.1, 0.36),
          {"type": "versus", "at": 0.2, "y": 0.32, "size": 150, "left": {"title": "the reputation", "value": "Fierce"},
           "right": {"title": "the evidence", "value": "?", "hot": True, "at": "evidence"}}], cut="This video"),
])

# ====================================================================================== 1. TWO SKULLS
MUSEUM_PROPS = [{"kind": "plinth", "id": "p1", "pos": [-0.75, 0, 0], "width": 0.9}, {"kind": "plinth", "id": "p2", "pos": [0.75, 0, 0], "width": 0.9}]
MUSEUM_CAST = [skull("s1", [-0.75, 1.12, 0], 200), skull("s2", [0.75, 1.12, 0], -20, L=0.40)]

d.P(5, [
    shot(STUDIO, MUSEUM_CAST,
         cam((0, [-1.3, 1.42, 2.5], [0, 1.18, 0], {"fov": 36}), (1, [0.3, 1.36, 2.2], [0, 1.18, 0], {"fov": 36})),
         [chapter(1, "Two skulls and a lost animal"),
          tag("skulls", at("s2", "braincase"), "Two skulls", "all that science had", "ne")], props=MUSEUM_PROPS, **OLD),
    shot(STUDIO, MUSEUM_CAST,
         cam((0, [-1.25, 1.3, 1.05], [-0.75, 1.2, 0], {"fov": 34}), (1, [-0.5, 1.26, 0.95], [-0.75, 1.2, 0], {"fov": 34})),
         [stamp("British", "The British Museum", "London")], props=MUSEUM_PROPS, cut="Both", **OLD),
    shot(STUDIO, MUSEUM_CAST,
         cam((0, [1.0, 1.3, 1.7], [0, 1.18, 0], {"fov": 38}), (1, [-1.0, 1.32, 1.8], [0, 1.18, 0], {"fov": 38})),
         [note("1827", at("s1", "braincase"), "Described 1827", dy=-90),
          note("1874", at("s2", "braincase"), "Described 1874", dy=-90)], props=MUSEUM_PROPS, cut="Scientists", **OLD),
    # the living animal: a shape nobody had seen
    shot(DEEP, [pk("u", 2.4, [(0, [-14, -7.5, -6]), (1, [12, -7.0, -4])], shadow=1)],
         cam((0, [0, -6, 10], [0, -7, 0], {"fov": 40}), (1, [1.5, -5.8, 9], [1.5, -7, 0], {"fov": 40})),
         [line("looked", "What it looked like, where it swam: unknown", "unknown")], cut="Nobody"),
    shot(DEEP, [pk("u", 2.4, [(0, [8, -7.6, -8]), (1, [-10, -7.2, -6])], shadow=1)],
         cam((0, [1, -6, 11], [0, -7, 0], {"fov": 42}), (1, [-1, -6.2, 10], [-1, -7, 0], {"fov": 42})),
         [dim(0.0, 0.34),
          {"type": "timeline", "at": 0.1, "from": 1820, "to": 1960, "y": 0.6, "w": 1400, "title": "Known to science",
           "sub": "from two skulls", "every": 20,
           "marks": [{"year": 1827, "label": "first skull described", "u": 0.08}, {"year": 1874, "label": "second skull", "u": 0.16},
                     {"year": 1952, "label": "a whole animal", "hot": True, "at": "years"}],
           "spans": [{"from": 1874, "to": 1952, "label": "about 75 years", "at": "seventy-five"}]}], cut="That lasted"),
])

d.P(2, [
    # 23 August 1952: the whaling boat Rama Maru
    shot(SURF, [], cam((0, [-14, 2.2, 14], [-4, 1.6, -4], {"fov": 42}), (1, [-8, 1.8, 11], [-3, 1.6, -4], {"fov": 42})),
         [stamp("23", "23 August 1952", "Japan"),
          tag("Rama", P_("whaler", "gun"), "Rama Maru", "a whaling boat", "ne")],
         props=[{"kind": "boat", "id": "whaler", "whaler": True, "length": 14, "color": "#3d3a36", "crew": 3, "pos": [-4, 0, -4], "heading": 15}], **OLD),
    shot(MAP(JAPAN_KII, pins=[pin(TAIJI, "Taiji")]), [],
         mcam((0, (136.0, 33.9), 150, 64, 0), (1, (135.95, 33.62), 80, 50, -8)),
         [tag("town", geo(TAIJI), "Taiji", "a town on the coast of Japan", "ne")], cut="near", **OLD),
    shot(SURF, [], cam((0, [6, 3.6, 13], [-1, 4.2, -4], {"fov": 40}), (1, [4, 3.3, 11.5], [-2, 4.0, -4], {"fov": 40})),
         [{"type": "rows", "at": "logged", "title": "The catch, as logged", "side": "right", "y": 0.16, "w": 640,
           "rows": [{"k": "Caught", "v": "1 dolphin, died at once"}, {"k": "Logged as", "v": "Risso's dolphin", "at": "Risso's", "hot": True}]}],
         props=[{"kind": "boat", "id": "whaler", "whaler": True, "length": 14, "color": "#3d3a36", "crew": 3, "pos": [-4, 0, -4], "heading": 15}],
         cut="The animal", **OLD),
])

d.P(3, [
    # a scientist away for the day, collecting snails on the shore
    shot({"kind": "beach", "sky": "day", "sun": [0.5, 0.7, 0.4]}, [],
         cam((0, [-9.5, 1.9, 13], [0, 0.7, 0], {"fov": 36}), (1, [-7.5, 1.7, 11.5], [0.3, 0.7, 0], {"fov": 36})),
         [tag("Yamada", P_("yam", "head"), "Munesato Yamada", "scientist", "ne"),
          line("snails", "Away for the day, collecting snails", "snails")],
         props=[person("yam", (0.3, 0, 1.0), 200, "crouch", jacket="#d8d2c4")], **OLD),
    shot(SAND_DUSK, [], cam((0, [-6, 1.6, 11], [0, 1.0, -2], {"fov": 40}), (1, [-4.5, 1.5, 10], [0, 1.1, -4], {"fov": 40})),
         [line("evening", "News of the catch, that evening", "that evening")],
         props=[person("yam", (0, 0, 1.2), 180, "stand", jacket="#d8d2c4"),
                {"kind": "boat", "id": "whaler", "whaler": True, "length": 14, "color": "#3d3a36", "crew": 0, "pos": [-14, 0, -40], "heading": 160}],
         cut="He heard", **OLD),
    # two men over the animal on the floor of a shed
    shot(STUDIO, [pk("f", 2.35, pos=[0, 0.28, 0], heading=8, roll=-82, pose="limp")],
         cam((0, [2.8, 2.2, 3.6], [0, 0.35, 0], {"fov": 40}), (1, [1.2, 1.8, 3.4], [0, 0.35, 0], {"fov": 40})),
         [tag("Ogawa", P_("oga", "head"), "Teizo Ogawa", "a colleague", "ne"),
          line("really", "The first to suggest what it really was", "really was")],
         props=[person("oga", (0.9, 0, -1.1), 200, "stand", jacket="#cfc8b8"), person("yam", (-1.0, 0, -1.0), 160, "point", jacket="#d8d2c4")],
         cut="A colleague", **OLD),
])

d.P(3, [
    shot(STUDIO, [pk("b", 2.35, model="pygmyKillerBones", pos=[0, 1.0, 0], heading=0, spin=7, pose="still", **BONES)],
         cam((0, [0.5, 1.6, 4.4], [0, 1.0, 0], {"fov": 38}), (1, [-0.6, 1.4, 3.6], [0, 1.0, 0], {"fov": 38})),
         [tag("skeleton", at("b", "spine"), "The skeleton", "studied by Yamada", "ne")], **OLD),
    # the new skull against the museum's: the same kind of animal
    shot(STUDIO, [skull("a", [-0.75, 1.12, 0], 200), skull("b", [0.75, 1.12, 0], -20, L=0.4)],
         cam((0, [0, 1.42, 2.4], [0, 1.18, 0], {"fov": 36}), (1, [0.3, 1.34, 2.0], [0, 1.18, 0], {"fov": 36})),
         [tag("found", at("a", "braincase"), "Taiji, 1952", None, "nw"),
          tag("old", at("b", "braincase"), "British Museum", None, "ne"),
          line("same", "The same kind of animal", "same kind")], props=MUSEUM_PROPS, cut="He found", **OLD),
    shot(STUDIO, [pk("b", 2.35, model="pygmyKillerBones", pos=[0, 1.0, 0], heading=200, spin=-6, pose="still", **BONES)],
         cam((0, [-2.4, 1.2, 3.0], [0, 1.0, 0], {"fov": 40}), (1, [-1.2, 1.35, 3.4], [0, 1.0, 0], {"fov": 40})),
         [title("complete", ["The first complete specimen", {"text": "and the first from Japan", "accent": True}], size=84, v="bottom")],
         cut="It was", **OLD),
])

d.P(2, [
    shot(STUDIO, [pk("f", 2.35, pos=[0, 0.3, 0], heading=0, roll=-6, pose="still")],
         cam((0, [-1.0, 1.5, 4.6], [0, 0.35, 0], {"fov": 38}), (1, [0.6, 1.2, 4.0], [0, 0.35, 0], {"fov": 38})),
         [tag("female", at("f", "dorsal"), "A full-grown female", None, "ne"),
          tape("2.35", 0, 0, 2.35, 0, "about 2.35 m · nearly 8 ft", decimals=2)], **OLD),
    shot(OPEN, [pk("w", 2.4, [(0, [-12, -4.2, -1]), (1, [12, -3.8, 1])])],
         follow("w", [-2.0, 0.3, 6.5], [1.5, 0.1, 5.8]),
         [stamp("1954", "1954", "Yamada's account"),
          title("name", ["the pygmy killer"], kicker="the name he suggested", size=120, v="bottom")], cut="In 1954"),
])

d.P(2, [
    shot(GLOBE(pins=[pin(HAWAII, "Hawaii")]), [],
         mcam((0, (15, 8), 125, 90, 0), (0.25, (-25, 11), 124, 90, 0), (0.5, (-65, 14), 122, 90, 0), (0.75, (-108, 16), 120, 90, 0),
              (1, (-150, 18), 118, 90, 0)),
         [tag("Africa", geo(AFRICA, 0), "Africa", None, "ne"),
          tag("Hawaii", geo(HAWAII), "Hawaii", None, "ne")]),
    shot(GLOBE(pins=[pin(TAIJI, "Japan"), pin(HAWAII, "Hawaii#2")]), [],
         mcam((0, (170, 28), 92, 90, 0), (1, (180, 26), 80, 90, 0)),
         [stamp("1963", "1963", "captured"),
          tag("fourteen", geo(TAIJI), "14 captured", "Japan", "nw"),
          tag("one", geo(HAWAII), "1 captured", "Hawaii", "ne")], cut="Then"),
])

# ====================================================================================== 2. THE TANK IN HAWAII
d.P(3, [
    shot(NIGHT, [], cam((0, [0, -5, 10], [0, -5.4, 0], {"fov": 42}), (1, [1.2, -4.6, 9], [0.6, -5.4, 0], {"fov": 42})),
         [chapter(2, "The tank in Hawaii"),
          gfx("dots", "fourteen", n=14, cols=7, size=46, gap=20, x=0.5, y=0.36, title="Captured in Japan, 1963",
              sub="all dead within 22 days", **{"from": 14}, lit=[{"at": "died", "to": 0, "d": 2.4}])]),
    shot(TANK, [], cam((0, [7, 2.6, 5.5], [0, -0.5, 0], {"fov": 44}), (1, [5, 2.2, 5.0], [0, -0.6, 0], {"fov": 44})),
         [line("cause", "Cause of death: not in the records", "not in the records")], cut="The records", **OLD),
    shot(TANK, [pk("h", 2.4, loop(0, 0, 4.0, 2.1, -1.1, n=9, turns=0.7, phase=1.0))],
         cam((0, [-6.5, 2.6, 5.8], [0, -0.9, 0], {"fov": 42}), (1, [-4.5, 2.0, 5.2], [0, -0.9, 0], {"fov": 42})),
         [tag("detail", at("h", "dorsal"), "The Hawaii animal", "described in detail", "ne")], cut="The animal taken", **OLD),
])

d.P(4, [
    shot(MAP(KONA_BOX, pins=[pin(KONA, "Kona")]), [],
         mcam((0, (-155.7, 19.7), 150, 66, 0), (1, (-156.1, 19.62), 82, 50, 8)),
         [stamp("6", "6 July 1963", "off the Kona coast · Hawaii")], **OLD),
    shot(SURF, [], cam((0, [-9, 2.0, 11], [0, 1.0, -2], {"fov": 40}), (1, [-6, 1.7, 9], [0.5, 1.0, -2], {"fov": 40})),
         [tag("Taylor", P_("boat"), "Taylor & Karen Pryor", "with Kenneth Norris", "ne")],
         props=[boat(pos=(0, 0, -2), heading=20, length=9, crew=3)], cut="Taylor", **OLD),
    # about fifty, resting at the surface in a rough circle
    shot(AIR, ring_of(26, 11, prefix="r"),
         cam((0, [0, 40, 0.5], [0, 0, 0], {"fov": 42}), (1, [3, 34, 0.5], [3, 0, 0], {"fov": 42})),
         [count("fifty", 50, kicker="a school of about", label="pygmy killer whales", x=0.8, y=0.22, size=150, out="rested"),
          line("kilometre", "Over water more than a kilometre deep", "a kilometre deep", out="rested"),
          line("circle", "Resting at the surface, in a rough circle", "rough circle")], cut="found", **OLD),
    # the boat comes near, and they stay
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [-6 + 3.5 * i, -0.36, -6 - 2.2 * (i % 2)]), {"at": "dived", "p": [-4.5 + 3.5 * i, -0.4, -5.2 - 2.2 * (i % 2)]},
                                   (1, [-3.5 + 3.5 * i, -2.6, -4.6 - 2.2 * (i % 2)])], lo=True, amp=0.5) for i in range(4)],
         cam((0, [-6, 1.6, 7], [0, 0.2, -4], {"fov": 40}), (1, [-3, 1.3, 6], [1.5, 0, -4], {"fov": 40})),
         [tag("stayed", at("w1", "dorsal"), "They stayed", None, "ne", out="circled"),
          line("dived", "Circling and diving close by", "close by")],
         props=[boat(pos=(2, 0, -13), heading=180, length=9, crew=3)], cut="When the boat", **OLD),
])

d.P(2, [
    shot(SURF, [pk("n", 2.4, pos=[0.5, -0.35, -1.2], heading=-20, pose="swim", amp=0.7, beat=1.4)],
         cam((0, [-4.5, 1.6, 5.5], [0.5, 0, -1.5], {"fov": 40}), (1, [-2.8, 1.3, 4.6], [0.5, 0, -1.5], {"fov": 40})),
         [tag("netted", at("n", "dorsal"), "Netted", "one adult", "ne")],
         props=[boat(pos=(3.5, 0, -5), heading=160, length=9, crew=3), {"kind": "seine", "id": "net", "pos": [0.5, 0, -1.2], "radius": 6, "depth": 5, "scale": 0.4, "color": NET}],
         cut="The team", **OLD),
    # the others stay about thirty metres off, and do not come in
    shot(AIR, [pk("n", 2.4, pos=[0, -0.32, 0], heading=-20, pose="swim", amp=0.6), *ring_of(9, 3.5, cx=28, cz=-4, prefix="o")],
         cam((0, [12, 40, 0.5], [12, 0, 0], {"fov": 44}), (1, [14, 36, 0.5], [14, 0, 0], {"fov": 44})),
         [line("None", "None of the others tried to help it", "None"),
          {"type": "measure", "at": "thirty", "from": {"world": [1.4, 0, 0]}, "to": {"world": [28, 0, -2]}, "value": 30, "decimals": 0, "unit": " m",
           "label": "about 30 m"}],
         props=[boat(pos=(-2, 0, -6), heading=160, length=9, crew=3)], cut="None", **OLD),
])

d.P(3, [
    # snapping at its handlers
    shot(TANK, [gape("g", 2.4, [(0, [1.0, -0.4, -0.8]), (0.35, [2.3, -0.25, -2.6]), (0.6, [1.5, -0.4, -1.4]), (1, [2.5, -0.25, -2.7])])],
         cam((0, [-3.6, 1.8, -0.6], [2.0, -0.1, -2.3], {"fov": 42}), (1, [-2.8, 1.5, -1.0], [2.3, -0.1, -2.5], {"fov": 42})),
         [tag("snapped", at("g", "mouth"), "Snapped at its handlers", None, "sw")],
         props=[person("h1", (2.6, 0.45, -4.25), -90, "kneel", jacket="#e9ecee")], **OLD),
    # growling: air forced out through the blowhole
    shot(TANK, [pk("b", 2.4, pos=[0, -0.9, 0], heading=10, pose="swim", amp=0.3, beat=0.6)],
         cam((0, [1.2, -1.15, 2.2], [0.5, -0.75, 0], {"fov": 40}), (1, [0.8, -1.1, 1.8], [0.6, -0.7, 0], {"fov": 40})),
         [tag("blowhole", at("b", "blowhole"), "Growling", "air forced through the blowhole", "ne")],
         props=[{"kind": "bubbles", "id": "air", "on": {"actor": "b", "point": "blowhole"}, "at": "growled", "n": 30, "size": 0.05}],
         cut="growled", **OLD),
    # a man reaches toward the water; it comes at him, mouth open
    shot(TANK, [gape("g", 2.4, [(0, [-3.8, -0.7, 1.4]), (1, [1.4, -0.35, -1.2])])],
         cam((0, [-3.0, 2.4, 5.0], [1.8, 0, -2.4], {"fov": 40}), (1, [-1.4, 2.0, 4.2], [2.2, 0, -2.6], {"fov": 40})),
         [tag("mouth", at("g", "mouth"), "Mouth open", None, "sw")],
         props=[MAN(reachAt="reached")], cut="When a man", **OLD),
    # he pulls back at about two metres; it shuts its mouth and swims past
    shot(TANK, [gape("g", 2.4, [(0, [1.4, -0.35, -1.2]), (0.3, [2.1, -0.3, -1.8]), (1, [6.2, -0.5, -2.2])], out="closed"),
                pk("c", 2.4, [(0, [1.4, -0.35, -1.2]), (0.3, [2.1, -0.3, -1.8]), (1, [6.2, -0.5, -2.2])], at="closed")],
         cam((0, [-1.2, 2.2, 3.8], [2.4, 0, -2.6], {"fov": 40}), (1, [0.2, 2.0, 3.4], [3.6, 0, -2.6], {"fov": 40})),
         [{"type": "measure", "at": "two", "from": {"actor": "g", "point": "nose"}, "to": {"prop": "man", "point": "hand"}, "value": 2,
           "decimals": 0, "unit": " m", "label": "about 2 m · 6.5 ft", "out": "closed"},
          tag("closed+0.2", at("c", "dorsal"), "Mouth closed", "and swam past", "ne")],
         props=[MAN(reachAt=0, pullAt="pulled")], cut="He pulled", **OLD),
])

d.P(3, [
    # day ten: two pilot whales join it
    shot(TANK, [pilot("p1", 3.6, loop(0, 0, 4.4, 2.2, -1.8, n=9, turns=0.5, phase=2.6)),
                pilot("p2", 2.7, loop(0, 0, 3.6, 1.6, -1.2, n=9, turns=0.55, phase=0.4)),
                pk("k", 2.4, loop(0, 0, 3.9, 1.9, -0.8, n=9, turns=0.6, phase=4.2))],
         cam((0, [5.8, -1.0, 3.4], [0, -1.4, 0], {"fov": 48}), (1, [4.6, -1.2, 3.0], [0, -1.4, 0], {"fov": 48})),
         [stamp("Ten", "Day 10", "two pilot whales join it"),
          tag("pilot", at("p1", "dorsal"), "Pilot whales", None, "ne")], **OLD),
    # it swims constantly, chasing the smaller one
    shot(TANK, [pilot("p2", 2.7, loop(0, 0, 4.2, 2.0, -1.3, n=11, turns=0.8, phase=0.0)),
                pk("k", 2.4, loop(0, 0, 4.2, 2.0, -1.0, n=11, turns=0.8, phase=-0.7))],
         cam((0, [0, 2.8, 6.0], [0, -1.2, 0], {"fov": 46}), (1, [2.0, 2.4, 5.4], [0, -1.2, 0], {"fov": 46})),
         [tag("chased", at("p2", "dorsal"), "The smaller one", "chased", "ne")], cut="It swam", **OLD),
    shot(TANK, [pilot("p2", 2.7, pos=[-0.6, -3.05, 0.4], heading=30, roll=-80, pose="limp")],
         cam((0, [-2.8, 2.0, 3.0], [-0.5, -2.9, 0.3], {"fov": 40}), (1, [-1.8, 1.6, 2.4], [-0.6, -2.9, 0.3], {"fov": 40})),
         [tag("dead", at("p2", "flank"), "Found dead", "one morning", "ne")], cut="One morning", **OLD),
])

d.P(3, [
    shot(TANK, [spotted("d1", 2.0, [(0, [-5, -1.4, 1.5]), (0.5, [-1, -1.0, 2.6]), (1, [5, -1.6, 1.0])]),
                spotted("d2", 1.9, [(0, [-5.5, -2.0, 0.2]), (0.5, [-1.5, -1.8, 1.4]), (1, [4.5, -2.4, -0.2])]),
                pk("k", 2.4, [(0, [-6.5, -1.5, -1.5]), (1, [2.5, -1.6, 0.8])])],
         cam((0, [1.5, -1.3, 3.5], [-0.5, -1.6, 0], {"fov": 60}), (1, [2.5, -1.2, 3.3], [1, -1.6, 0], {"fov": 60})),
         [tag("Spotted", at("d1", "dorsal"), "Spotted dolphins", None, "ne")], **OLD),
    shot(TANK, [pk("k", 2.4, [(0, [-3, -0.6, 0.5]), (1, [1.5, -0.5, -0.2])]),
                *[fish(f"m{i}", 0.38, [(0, [0.3 * i - 0.6, 0.9 - 0.1 * i, -0.3 + 0.25 * i]), (1, [0.3 * i - 0.4, -1.6 - 0.2 * i, -0.1 + 0.25 * i])],
                       pose="limp") for i in range(4)]],
         cam((0, [-2.2, 1.6, 3.6], [0, -0.4, 0], {"fov": 40}), (1, [-1.0, 1.3, 3.0], [0.3, -0.5, 0], {"fov": 40})),
         [count("five", 5, suffix=" kg", kicker="mackerel, up to", label="a day", x=0.8, y=0.24, size=150)], cut="It readily", **OLD),
    shot(TANK, [pk("k", 2.4, [(0, [-5, -1.4, -0.5]), (1, [1.5, -1.2, 0.3])])],
         cam((0, [3.6, -1.1, 0.6], [-1, -1.3, 0], {"fov": 40}), (1, [3.0, -1.0, 0.4], [0.5, -1.2, 0], {"fov": 40})),
         [title("aggressive", ["Unusually aggressive", {"text": "for a whale of its size", "accent": True}], kicker="Pryor, Pryor & Norris, 1965",
                size=96, v="bottom")], cut="The researchers", **OLD),
])

d.P(4, [
    shot(TANK, [pk("k", 2.4, loop(0, 0, 4.0, 2.0, -1.0, n=9, turns=0.5, phase=3.0))],
         cam((0, [6.5, 3.0, 5.5], [0, -0.8, 0], {"fov": 44}), (1, [5.0, 2.5, 5.0], [0, -0.8, 0], {"fov": 44})),
         [dim(0.0, 0.3),
          {"type": "rows", "at": "paper", "title": "Still cited", "side": "left", "y": 0.2, "w": 900,
           "rows": [{"k": "1965", "v": "Pryor, Pryor & Norris · Journal of Mammalogy"},
                    {"k": "June 2026", "v": "a thesis: the source for aggression in captivity", "at": "thesis", "hot": True}]}], **OLD),
    shot(TANK, [pk("k", 2.4, loop(0, 0, 3.0, 1.6, -0.6, n=9, turns=0.45, phase=1.2))],
         cam((0, [0.5, 13, 0.6], [0, 0, 0], {"fov": 46}), (1, [0.5, 11, 0.6], [0, 0, 0], {"fov": 46})),
         [count("One", 1, kicker="the sample", label="animal in a tank", x=0.5, y=0.38, size=230)], cut="One animal", **OLD),
    shot(OPEN, [pk("w", 2.4, [(0, [-10, -3.8, 2]), (1, [10, -3.4, -1])]), pk("w2", 2.2, [(0, [-13, -5, -4]), (1, [7, -4.6, -5])], lo=True)],
         follow("w", [-3.0, 0.4, 6.0], [2.0, 0.2, 5.5]),
         [line("built", "What is this species built for?", "built for")], cut="To judge"),
])

# ====================================================================================== 3. BUILT FOR
d.P(2, [
    shot(OPEN, [pk("w", 2.4, [(0, [-10, -4, 0]), (1, [10, -3.6, 0.5])])],
         follow("w", [1.5, 0.5, 5.0], [-1.5, 0.3, 4.6]),
         [chapter(3, "What it is built for"),
          tag("small", at("w", "dorsal"), "A small oceanic dolphin", None, "ne")]),
    shot(OPEN, [fkw("f", 5.6, [(0, [-11, -7.0, -1]), (1, [7, -6.7, -1])]),
                pilot("p", 4.4, [(0, [-12.5, -4.4, -1]), (1, [5.5, -4.2, -1])]),
                pk("k", 2.4, [(0, [-13.5, -2.3, -1]), (1, [4.5, -2.1, -1])])],
         cam((0, [-3, -4.4, 12], [-1.5, -4.6, -1], {"fov": 48}), (1, [0, -4.3, 11], [0.5, -4.5, -1], {"fov": 48})),
         [tag("relatives", at("k", "dorsal"), "Pygmy killer whale", None, "ne"),
          tag("false", at("f", "dorsal"), "False killer whale", "a relative", "ne"),
          tag("pilot", at("p", "dorsal"), "Pilot whale", "a relative", "ne")], cut="Among"),
])

d.P(3, [
    shot(STUDIO, [pk("a", 2.6, pos=[0, 0.55, 0], heading=0, pose="swim", amp=0.3)],
         cam((0, [-0.6, 1.4, 5.2], [0, 0.55, 0], {"fov": 38}), (1, [0.6, 1.2, 4.6], [0, 0.55, 0], {"fov": 38})),
         [tape("2.6", 0, 0, 2.6, 0, "up to 8.5 ft"),
          count("225", 225, suffix=" kg", kicker="up to about", label="496 pounds", x=0.8, y=0.2, size=130)]),
    shot(STUDIO, [pk("a", 2.5, pos=[-0.3, 0.6, -0.4], heading=0, pose="swim", amp=0.3), pk("c", 0.8, pos=[0.4, 0.3, 0.55], heading=0, pose="swim", amp=0.5)],
         cam((0, [0.6, 1.0, 3.6], [0.2, 0.4, 0], {"fov": 38}), (1, [0.9, 0.8, 3.0], [0.3, 0.35, 0.2], {"fov": 38})),
         [tag("newborn", at("c", "dorsal"), "A newborn", None, "ne"),
          tape("80", 0.4, 0.55, 0.8, 0, "a newborn", off=0.35, value=80, unit=" cm", decimals=0)], cut="A newborn"),
    shot(STUDIO, [fkw("f", 5.6, pos=[0, 3.0, 0], heading=0, pose="swim", amp=0.25),
                  pilot("p", 4.4, pos=[-0.4, 1.75, 0], heading=0, pose="swim", amp=0.25),
                  pk("k", 2.5, pos=[-1.3, 0.6, 0], heading=0, pose="swim", amp=0.3)],
         cam((0, [0.5, 1.9, 9.5], [0, 1.8, 0], {"fov": 44}), (1, [-0.5, 1.7, 8.6], [-0.3, 1.7, 0], {"fov": 44})),
         [tag("smallest", at("k", "dorsal"), "The smallest 'whale'", "of all the cetaceans called whales", "ne")], cut="It is"),
])

d.P(2, [
    shot(OPEN, [pk("w", 2.4, [(0, [-6, -3.6, 0]), (1, [6, -3.3, 0.4])], amp=0.6)],
         follow("w", [1.6, 0.25, 2.6], [0.2, 0.15, 2.3], fov=36, point="head"),
         [tag("body", at("w", "flank"), "Dark gray to black", None, "se", out="lips"),
          tag("lips", at("w", "lips"), "White lips", None, "sw"),
          tag("fin", at("w", "dorsal"), "A tall dorsal fin", None, "ne")]),
    shot(STUDIO, [skull("sk", [0, 1.12, 0], 0, L=0.42)],
         cam((0, [0.0, 1.26, 0.8], [0.06, 1.14, 0], {"fov": 34}), (1, [0.16, 1.22, 0.62], [0.1, 1.13, 0], {"fov": 34})),
         [tag("fifty", at("sk", "teeth"), "About 50 teeth", "cone-shaped", "ne"),
          note("three", at("sk", "upperTeeth"), "each under 3 cm", dy=-70)],
         props=[{"kind": "plinth", "id": "p", "pos": [0, 0, 0], "width": 0.9}], cut="Close to"),
])

d.P(2, [
    shot(DEEP, pod(3, -5.0, length=2.4),
         cam((0, [0, -4.5, 10], [0, -5, 0], {"fov": 42}), (1, [0, -6.5, 9], [0, -14, -4], {"fov": 42})),
         [line("deep", "Mainly in deep water", "deep water")]),
    shot(DEEP, pod(4, -7.5, length=2.4, prefix="q"),
         cam((0, [2, -7, 11], [0, -7.6, 0], {"fov": 42}), (1, [0, -7.4, 10], [0, -7.8, 0], {"fov": 42})),
         [gfx("depth", 0.2, max=4500, ticks=[0, 1000, 2000, 3000, 4000], title="Seafloor below the whales", x=0.84,
              marks=[{"v": 119, "label": "119 m", "sub": "shallowest", "at": "119"},
                     {"v": 4419, "label": "4,419 m", "sub": "deepest", "at": "4,419"},
                     {"v": 1270, "label": "1,270 m", "sub": "median", "hot": True, "at": "1,270"}])], cut="Hawaii"),
])

d.P(3, [
    shot(NIGHT, [pk("w", 2.4, [(0, [-8, -6, 0]), (1, [-1, -5.8, 0.3])]),
                 *[squid(f"s{i}", 0.45, [(0, [5 + 1.1 * i, -6.2 + 0.4 * (i % 3), -1 + 0.9 * i]), (1, [4.6 + 1.1 * i, -6.0 + 0.4 * (i % 3), -0.8 + 0.9 * i])])
                   for i in range(4)]],
         cam((0, [0, -5.2, 9], [1, -6, 0], {"fov": 42}), (1, [1.5, -5.0, 8], [2, -6, 0], {"fov": 42})),
         [line("sound", "It finds food with sound", "sound")],
         props=[{"kind": "clicks", "id": "k", "on": {"actor": "w", "point": "melon"}, "dir": [1, 0, 0], "spread": 40, "at": "finds",
                 "period": 0.32, "range": 6, "speed": 9, "strength": 0.9}]),
    shot(GLOBE(pins=[pin(INDIAN_N, "northern")]), [],
         mcam((0, (95, 5), 100, 90, 0), (1, (72, 10), 86, 90, 0)),
         [tag("Ocean", geo(INDIAN_N), "Northern Indian Ocean", "wild pods recorded", "ne")], cut="In the northern"),
    shot(OPEN, [pk(f"w{i}", 2.3, [(0, [-12 + 2 * i, -5 - 0.8 * i, -3 + 2.5 * i]), (1, [6 + 2 * i, -4.8 - 0.8 * i, -2 + 2.5 * i])], lo=i > 0) for i in range(3)],
         cam((0, [-3, -4.4, 11], [1, -6, -3], {"fov": 44}), (1, [0, -4.6, 10], [2, -6, -3], {"fov": 44})),
         [tag("microphones", P_("hy", "h3"), "Underwater microphones", None, "ne")],
         props=[{"kind": "hydrophones", "id": "hy", "depth": 12, "n": 5, "pos": [3, 0, -6]},
                {"kind": "clicks", "id": "k", "on": {"actor": "w0", "point": "melon"}, "dir": [1, 0, 0], "spread": 40, "at": 0.3,
                 "period": 0.35, "range": 6, "speed": 9, "strength": 0.9}], cut="with a set"),
    shot(NIGHT, [pk("w", 2.4, [(0, [-6, -6, 1]), (1, [2, -5.8, 0.5])])],
         cam((0, [4, -5.2, 7], [-1, -6, 0], {"fov": 42}), (1, [5, -5.0, 6], [1, -6, 0], {"fov": 42})),
         [dim(0.2, 0.3),
          title("197", [{"text": "197 to 223 dB", "accent": True}], kicker="how loud the clicks were, underwater", size=150)],
         props=[{"kind": "clicks", "id": "k", "on": {"actor": "w", "point": "melon"}, "dir": [1, 0, 0], "spread": 40, "at": 0.2,
                 "period": 0.3, "range": 6, "speed": 9, "strength": 0.9}], cut="The clicks"),
])

d.P(3, [
    shot(NIGHT, [pk("w", 2.4, [(0, [-10, -6, -2]), (1, [8, -5.6, -1])])],
         cam((0, [0, -5, 10], [0, -5.8, 0], {"fov": 42}), (1, [1, -5, 9], [1, -5.8, 0], {"fov": 42})),
         [dim(0.0, 0.34),
          {"type": "versus", "at": "scale", "y": 0.3, "size": 140, "left": {"title": "measured in water", "value": "dB"},
           "right": {"title": "a sound in air", "value": "≠", "hot": True, "at": "air"}},
          line("compared", "Not comparable with a loud noise on land", "Not comparable")]),
    shot(NIGHT, [pk("w", 2.4, [(0, [-5, -6, 0]), (1, [1, -5.9, 0.2])])],
         cam((0, [2, -5.5, 6], [0, -6, 0], {"fov": 40}), (1, [2.5, -5.4, 5.5], [1, -6, 0], {"fov": 40})),
         [dim(0.0, 0.3),
          gfx("wave", "click", x=0.5, y=0.42, w=900, label="25 µs", sub="one click: about 25 millionths of a second", measureAt="25")],
         props=[{"kind": "clicks", "id": "k", "on": {"actor": "w", "point": "melon"}, "dir": [1, 0, 0], "spread": 40, "at": 0.1,
                 "period": 0.4, "range": 6, "speed": 9, "strength": 0.9}], cut="Each click"),
    shot(NIGHT, [pk("w", 2.4, [(0, [-9, -6, 0]), (1, [-1, -5.8, 0.4])]),
                 *[squid(f"s{i}", 0.45, [(0, [4 + 1.2 * i, -6.4 + 0.5 * (i % 2), -1.5 + i]), (1, [3.4 + 1.2 * i, -6.2 + 0.5 * (i % 2), -1.2 + i])]) for i in range(3)],
                 *[fish(f"f{i}", 0.38, [(0, [5 + 0.8 * i, -5.2 - 0.3 * (i % 2), 1.5 - 0.7 * i]), (1, [7 + 0.8 * i, -5.1 - 0.3 * (i % 2), 1.0 - 0.7 * i])]) for i in range(4)]],
         cam((0, [1.5, -5.3, 5.5], [3, -5.8, 0], {"fov": 44}), (1, [2.5, -5.3, 5.0], [3.8, -5.8, 0], {"fov": 44})),
         [line("finding", "Suited to finding and sorting prey", "finding and sorting")],
         props=[{"kind": "clicks", "id": "k", "on": {"actor": "w", "point": "melon"}, "dir": [1, 0, 0], "spread": 40, "at": 0.2,
                 "period": 0.3, "range": 6, "speed": 9, "strength": 0.9}], cut="The researchers"),
])

d.P(3, [
    shot(NIGHT, [pk("w", 2.4, [(0, [-10, -5.5, -3]), (1, [9, -5.2, -2])]),
                 *[squid(f"s{i}", 0.45, [(0, [-2 + 1.3 * i, -6.6 + 0.6 * (i % 3), 1.5 + 0.6 * (i % 2)]), (1, [-2.8 + 1.3 * i, -6.4 + 0.6 * (i % 3), 1.8 + 0.6 * (i % 2)])]) for i in range(6)],
                 *[fish(f"f{i}", 0.38, [(0, [3 + 0.7 * i, -4.6 - 0.4 * (i % 3), 2.5]), (1, [5.5 + 0.7 * i, -4.5 - 0.4 * (i % 3), 2.2])]) for i in range(6)]],
         cam((0, [0.5, -5.4, 6.0], [0.5, -5.8, 0], {"fov": 44}), (1, [1.8, -5.3, 5.4], [1.5, -5.8, 0], {"fov": 44})),
         [tag("squid", at("s2", "mantle"), "Squid", None, "sw", out="night"),
          tag("fish", at("f3", "back"), "Fish", None, "ne", out="night"),
          line("night", "Feeding mainly at night", "at night")]),
    shot(MAP(E_PAC_BOX, zones=[{"lon": E_PACIFIC[0], "lat": E_PACIFIC[1], "km": 900, "at": "tuna"}]), [],
         mcam((0, (-104, 12), 160, 66, 0), (1, (-106, 10), 120, 54, 6)),
         [tag("tuna", geo(E_PACIFIC), "Tuna fishing", "eastern Pacific", "ne"),
          line("attack", "One reference book: they sometimes attack other dolphins", "attack other dolphins")], cut="One reference"),
    shot(BLUE, [*[spotted(f"d{i}", 1.9, [(0, [-3 + 1.5 * i, -3 - 0.6 * (i % 3), -1 + 0.8 * (i % 2)]), (1, [-1.5 + 1.5 * i, -3.2 - 0.6 * (i % 3), -0.4 + 0.8 * (i % 2)])], lo=True)
                for i in range(5)],
                pk("u", 2.4, [(0, [-14, -6, -10]), (1, [4, -5.6, -11])], shadow=0.85)],
         cam((0, [0, -2.8, 15], [0, -3.4, -1], {"fov": 50}), (1, [1.5, -3.0, 14], [0.5, -3.6, -1], {"fov": 50})),
         [line("thin", "The details are thin", "thin")],
         props=[{"kind": "seine", "id": "s", "pos": [0.5, 0, -1], "radius": 9, "depth": 8, "color": NET}], cut="The details"),
])

d.P(3, [
    # from below: a mother and calf at the surface
    shot(OPEN, [pk("m", 2.4, [(0, [-7, -1.0, -2]), (1, [5, -0.9, -1])]), pk("c", 1.2, [(0, [-6.4, -1.5, -1.3]), (1, [5.6, -1.4, -0.4])])],
         cam((0, [0, -9, 4], [0, -1, -1.5], {"fov": 46}), (1, [1.5, -8.6, 3.6], [1.5, -1, -1], {"fov": 46})),
         [line("sharks", "Large sharks hunt them too", "Large sharks")]),
    shot(BLUE, [animal("pygmyKillerBitten", "c", 1.3, [(0, [-4, -2.2, 0]), (1, [3, -2.0, 0.3])]),
                pk("m", 2.4, [(0, [-5.2, -2.95, -0.1]), (1, [2.3, -2.75, 0.2])])],
         follow("c", [0.6, -0.1, 3.4], [-0.6, -0.1, 3.1], fov=40),
         [tag("bite", at("c", "bite"), "Shark bite wounds", "a calf off Hawaii", "ne")], cut="A calf"),
    shot(MAP(HAWAII_MAIN, pins=[pin(HAWAII_ISLAND, 0.4), pin(OAHU, 0.7), pin(MAUI, 1.0)]), [],
         mcam((0, (-157.5, 20.6), 170, 66, 0), (1, (-157.2, 20.4), 130, 56, -6)),
         [line("place", "More chances to watch them than any other place", "any other place")], cut="Hawaii has"),
])

# ====================================================================================== 4. WHALES IN THE WILD
# (the script's b-roll here asks for video of a pod off Hawaii; none free for commercial use exists, so it is 3D)
d.P(3, [
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [-9 + 3.4 * i, -0.38 - 0.06 * (i % 2), -4 - 2 * (i % 2)]), (1, [-3 + 3.4 * i, -0.36, -3.2 - 2 * (i % 2)])], lo=True, amp=0.5)
                for i in range(4)],
         cam((0, [-6, 1.4, 8], [1, 0.4, -3], {"fov": 38}), (1, [-3.5, 1.2, 7], [2, 0.3, -3.4], {"fov": 38})),
         [chapter(4, "Whales in the wild"),
          tag("McSweeney", P_("boat"), "Dan McSweeney", "whale researcher", "ne")],
         props=[boat(pos=(7, 0, -10), heading=200, length=8, crew=2)]),
    shot(AIR, [*ring_of(10, 6, cx=4, cz=-2, prefix="r", drift=3)],
         cam((0, [0, 32, 0.5], [0, 0, 0], {"fov": 42}), (1, [3, 28, 0.5], [3, 0, 0], {"fov": 42})),
         [stamp("2000", "2000", "the Cascadia Research Collective joins in")],
         props=[boat(pos=(-8, 0, 4), heading=20, length=8, crew=2)], cut="From 2000"),
    shot(SURF, [pk("f", 2.4, [(0, [-6, -0.38, -2.5]), (1, [2, -0.36, -2.2])], amp=0.5)],
         cam((0, [-2, 0.9, 4.5], [0, 0.3, -2.5], {"fov": 38}), (1, [0, 0.8, 4.0], [1.5, 0.3, -2.4], {"fov": 38})),
         [dim("catalog", 0.4),
          gfx("catalog", "catalog", cols=25, rows=8, n=400, prefix="", d=1.8, title="The catalogue", sub="each whale known by its marks", y=0.12, hot=133)],
         cut="Together"),
])

d.P(3, [
    shot(MAP(HAWAII_MAIN, pins=[pin(HAWAII_ISLAND, "Hawaii Island"), pin(OAHU, "Oahu")],
             zones=[{"lon": -156.2, "lat": 19.7, "km": 40, "at": "Hawaii Island"}, {"lon": -158.15, "lat": 21.35, "km": 30, "at": "Oahu"}]), [],
         mcam((0, (-157.2, 20.5), 170, 66, 0), (1, (-157.0, 20.5), 130, 54, 6)),
         [stamp("resident", "A resident population", "the first evidence anywhere in the world")]),
    shot(SURF, [pk("w", 2.4, [(0, [-6, -0.4, -3]), (1, [3, -0.36, -2.6])], amp=0.5), pk("w2", 2.3, [(0, [-9, -0.42, -6]), (1, [0, -0.4, -5.5])], lo=True)],
         cam((0, [-5, 1.2, 6], [0, 0.3, -3], {"fov": 38}), (1, [-2, 1.0, 5], [1.5, 0.3, -3], {"fov": 38})),
         [count("thirty", 30, suffix="+", kicker="seen again and again for", label="years", x=0.78, y=0.6, size=170)], cut="Some whales"),
    shot(SURF, [pk("w", 2.4, [(0, [-3, -0.4, -2]), (1, [1.5, -0.37, -1.8])], amp=0.5)],
         cam((0, [-1, 0.7, 2.6], [0, 0.35, -2], {"fov": 36}), (1, [0.3, 0.6, 2.3], [0.8, 0.35, -2], {"fov": 36})),
         [dim("63", 0.36),
          gfx("dots", "63", n=63, cols=21, size=26, gap=12, x=0.5, y=0.34, title="One whale", sub="photographed 63 times, 2008 to 2020",
              lit=[{"at": "63", "to": 63, "d": 2.2}])], cut="One was"),
])

d.P(3, [
    shot(AIR, [], cam((0, [-10, 44, 0.5], [-10, 0, 0], {"fov": 42}), (1, [4, 40, 0.5], [4, 0, 0], {"fov": 42})),
         [line("hard", "Hard to find", "Hard to find")],
         props=[boat(pos=(-6, 0, 2), heading=10, length=8, crew=2)]),
    shot(SURF, [pk("w", 2.3, [(0, [-2, -0.4, -9]), (1, [3, -0.38, -8.5])], lo=True)],
         cam((0, [-8, 2.2, 8], [0, 0.6, -6], {"fov": 40}), (1, [-6, 2.0, 7], [1, 0.6, -6], {"fov": 40})),
         [dim("two", 0.25), title("two", [{"text": "2 or 3", "accent": True}], kicker="encounters a year", size=220, v="bottom")],
         props=[boat(pos=(5, 0, -3), heading=60, length=8, crew=2)], cut="The team"),
    shot(OPEN, pod(12, -4.0, length=2.3, prefix="g"),
         cam((0, [0, -3.6, 14], [0, -4, 0], {"fov": 46}), (1, [2, -3.4, 12], [1, -4, 0], {"fov": 46})),
         [count("twelve", 12, kicker="a typical group", label="animals", x=0.8, y=0.22, size=170)], cut="A typical"),
])

d.P(4, [
    shot(OPEN, pod(8, -3.5, length=2.3, prefix="m", travel=4.0),
         cam((0, [-2, -3.2, 12], [0, -3.6, 0], {"fov": 44}), (1, [1, -3.0, 11], [0, -3.6, 0], {"fov": 44})),
         [line("mill", "They mill about and move slowly", "move slowly")]),
    shot(AIR, logging(10, x0=-7.5, z0=-4.5),
         cam((0, [0, 26, 0.5], [0, 0, 0], {"fov": 42}), (1, [1.5, 22, 0.5], [1.5, 0, 0], {"fov": 42})),
         [tag("same", at("l2", "back"), "All facing the same way", None, "ne")], cut="Sometimes"),
    shot(OPEN, [pk("m", 2.5, [(0, [-9, -3.5, 0]), (1, [7, -3.2, 0.4])]), pk("c", 1.2, [(0, [-8.4, -4.0, 0.9]), (1, [7.6, -3.7, 1.3])]),
                pk("a", 2.4, [(0, [-11, -3.0, -2.5]), (1, [5, -2.8, -2.2])], lo=True), pk("b", 2.3, [(0, [-12, -4.6, -4]), (1, [4, -4.3, -3.7])], lo=True)],
         cam((0, [-2, -3.2, 9], [0, -3.6, 0], {"fov": 44}), (1, [0.5, -3.0, 8], [1, -3.6, 0], {"fov": 44})),
         [tag("life", at("m", "dorsal"), "A birth group", "both sexes may stay for life (NOAA)", "ne")], cut="NOAA"),
    shot(MAP(HAWAII_MAIN, flows=[{"from": list(OAHU), "to": list(HAWAII_ISLAND), "via": [list(MAUI)], "at": "moving", "d": 3.0, "n": 6, "spread": 10, "loop": True}]), [],
         mcam((0, (-157.0, 20.6), 165, 66, 0), (1, (-156.9, 20.5), 140, 58, 4)),
         [line("male", "Every one of known sex moving between islands: male", "male")], cut="Among"),
])

d.P(3, [
    shot(AIR, [pk(f"w{i}", 2.3, [(0, [6 + 2.6 * i, -0.34, -3 + 1.6 * (i % 3)]), (0.4, [7 + 2.6 * i, -0.34, -2.6 + 1.6 * (i % 3)]),
                                  (1, [14 + 2.6 * i, -0.36, -8 + 1.6 * (i % 3)])], lo=True) for i in range(5)],
         cam((0, [6, 34, 0.5], [6, 0, 0], {"fov": 44}), (1, [9, 30, 0.5], [9, 0, 0], {"fov": 44})),
         [gfx("gauge", "60", label="Encounters where they moved away", **{"from": 0}, to=0.6, d=1.6, show="60%", x=0.08, y=0.76, w=620)],
         props=[boat(pos=(-6, 0, 2), heading=10, length=8, crew=2)]),
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [-2 + 3 * i, -0.38, -5 - 1.5 * i]), {"at": "dived", "p": [0 + 3 * i, -0.45, -6 - 1.5 * i]}, (1, [1 + 3 * i, -2.8, -7.5 - 1.5 * i])],
                   lo=True) for i in range(3)],
         cam((0, [-3.5, 0.9, 1.5], [1, 0.1, -5.5], {"fov": 40}), (1, [-2.5, 0.8, 0.8], [2, 0, -6.5], {"fov": 40})),
         [tag("turned", at("w0", "dorsal"), "Turning slowly", None, "ne", out="dived"), line("dived", "Turning slowly, or diving", "diving")], cut="They turned"),
    # riding the bow wave: the boat rides on an unseen guide that moves it through the water
    shot(BLUE, [pk("guide", 1.0, [(0, [-12, 0, 0]), (1, [12, 0, 0])], at=999, bob=0),
                pk("b1", 2.3, [(0, [-9.8, -1.2, 0.6]), (1, [14.2, -1.1, 0.7])], amp=0.7, beat=1.3),
                pk("b2", 2.2, [(0, [-10.2, -1.6, -0.7]), (1, [13.8, -1.5, -0.6])], amp=0.7, beat=1.3)],
         follow("b1", [1.5, -0.6, 4.5], [0.5, -0.5, 4.0], fov=44),
         [tag("bow", at("b1", "dorsal"), "Riding the bow wave", None, "ne")],
         props=[boat("rb", pos=(0, 0, 0), heading=0, length=8, crew=2, on={"actor": "guide"})], cut="In some"),
])

d.P(3, [
    shot(BLUE, [pk("t", 2.4, [(0, [-8, -2.6, 0]), (1, [6, -2.3, 0.4])])],
         follow("t", [1.2, 0.6, 4.2], [-0.8, 0.5, 3.8], fov=38),
         [count("eleven", 11, kicker="satellite tags", label="deployed", x=0.8, y=0.22, size=170)],
         props=[{"kind": "tag", "id": "tg", "on": {"actor": "t", "point": "dorsal"}, "size": 1.2}]),
    shot(BLUE, [pk("t", 2.4, [(0, [-5, -2.6, 0]), (1, [5, -2.4, 0.3])]), pk("o", 2.3, [(0, [-6.2, -2.0, 1.1]), (0.5, [-0.4, -2.05, 0.5]), (1, [5.6, -2.6, 1.6])])],
         follow("t", [0.8, 0.8, 4.6], [-0.6, 0.6, 4.2], fov=40),
         [gfx("dots", "five", n=11, cols=11, size=40, gap=16, x=0.5, y=0.2, title="Tags", sub="5 pulled off within 50 minutes",
              **{"from": 11}, lit=[{"at": "pulled", "to": 6, "d": 1.6}])],
         props=[{"kind": "tag", "id": "tg", "on": {"actor": "t", "point": "dorsal"}, "size": 1.2, "dropAt": "pulled"}], cut="Other whales"),
    shot(BLUE, [pk("t", 2.4, [(0, [-2, -2.6, -2]), (1, [8, -2.4, -2.5])], lo=True)],
         cam((0, [0, -2.4, 4.5], [0, -3, 0], {"fov": 40}), (1, [0.4, -3.2, 4.2], [0.2, -4.2, 0], {"fov": 40})),
         [title("highest", ["The highest rate", {"text": "of the 12 species they tagged", "accent": True}], size=96, v="bottom")],
         props=[{"kind": "tag", "id": "tg", "pos": [0, -2.4, 0], "size": 1.2, "dropAt": 0.0}], cut="The authors"),
])

d.P(3, [
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [6 + 3 * i, -0.38, -12 - 1.5 * (i % 2)]), (1, [12 + 3 * i, -0.38, -14 - 1.5 * (i % 2)])], lo=True) for i in range(4)],
         cam((0, [-8, 2.0, 8], [4, 0.4, -10], {"fov": 40}), (1, [-6, 1.8, 7], [6, 0.4, -11], {"fov": 40})),
         [line("distance", "A social animal that keeps its distance", "keeps its distance")],
         props=[boat(pos=(-2, 0, -2), heading=30, length=8, crew=2)]),
    shot(TANK, [pk("k", 2.4, loop(0, 0, 4.2, 2.1, -1.0, n=9, turns=0.5, phase=0.5))],
         cam((0, [6.5, 3.2, 5.5], [0, -0.8, 0], {"fov": 44}), (1, [5.5, 2.8, 5.0], [0, -0.8, 0], {"fov": 44})),
         [dim(0.0, 0.3),
          {"type": "versus", "at": "group", "y": 0.3, "size": 140, "left": {"title": "at sea", "value": "A group"},
           "right": {"title": "1963", "value": "A tank", "hot": True, "at": "tank"}}], cut="A whale", **OLD),
    shot(BLUE, [scarred("s", 2.4, [(0, [-5, -2.4, 0]), (1, [4, -2.2, 0.3])], amp=0.6)],
         follow("s", [1.4, 0.2, 2.6], [-0.4, 0.2, 2.2], fov=38),
         [line("else", "Something else on their bodies", "something else")], cut="The photographs"),
])

# ====================================================================================== 5. THE SCARS
# the script's b-roll: a close photo of a pygmy killer whale with white scars (a real one, with the 3D scarred whale
# as the fallback if the photo cannot be used)
SCAR_FALLBACK = shot(BLUE, [scarred("s", 2.4, [(0, [-4, -2.2, 0]), (1, [3, -2.0, 0.3])], amp=0.6)],
                     follow("s", [1.0, 0.3, 2.4], [-0.2, 0.25, 2.0], fov=36, point="head"),
                     [chapter(5, "The scars"),
                      tag("white", at("s", "scar"), "Scars heal white", "against dark skin", "ne")])
scar_photo = shot({"kind": "sea"}, [], [],
                  [chapter(5, "The scars"),
                   tag("white", SCAR, "Scars heal white", "against dark skin", "se")], photo=SCAR_PHOTO)
scar_photo["fallback_visual"] = SCAR_FALLBACK
d.P(3, [
    scar_photo,
    shot(BLUE, [scarred("s", 2.4, [(0, [-3, -2.2, 0]), (1, [2.5, -2.0, 0.2])], amp=0.5)],
         follow("s", [0.9, 0.15, 1.9], [0.3, 0.1, 1.7], fov=34, point="head"),
         [tag("mouths", at("s", "lips"), "The edges of the mouth", None, "sw", out="62"),
          dim("62", 0.4),
          gfx("dots", "62", n=100, cols=20, size=22, gap=10, x=0.5, y=0.22, title="62%", sub="injuries from human causes", titleSize=72,
              lit=[{"at": "62", "to": 62, "d": 1.8}]),
          line("half", "About half of those: fishing gear", "fishing gear")], cut="In one study"),
])

d.P(4, [
    shot(SURF, [scarred(f"s{i}", 2.3, [(0, [-5 + 3 * i, -0.3, -3 - 1.4 * (i % 2)]), (1, [-2.6 + 3 * i, -0.28, -2.8 - 1.4 * (i % 2)])], amp=0.5) for i in range(3)],
         cam((0, [-4, 1.5, 5], [0, 0.1, -3], {"fov": 42}), (1, [-3, 1.4, 4.4], [0.6, 0.1, -3], {"fov": 42})),
         [stamp("June", "June 2026", "a thesis"),
          count("547", 547, kicker="dorsal fins checked", x=0.28, y=0.58, size=140),
          count("124", 124, kicker="mouths checked", x=0.72, y=0.58, size=140)]),
    shot(BLUE, [scarred("s", 2.4, [(0, [-6, -2.6, -1]), (1, [5, -2.3, -0.6])], amp=0.5)],
         cam((0, [0, -2.2, 6], [0, -2.6, 0], {"fov": 40}), (1, [1, -2.1, 5.5], [0.5, -2.6, 0], {"fov": 40})),
         [dim(0.0, 0.4),
          {"type": "bars", "at": "19", "title": "Injuries consistent with fishing gear", "y": 0.3, "w": 1200, "max": 50,
           "bars": [{"label": "Dorsal fins", "value": 19, "show": "19%", "at": "19"},
                    {"label": "Mouths", "value": 23, "show": "23%", "at": "23", "hot": True},
                    {"label": "Dorsal fins, counting possible cases", "value": 27, "show": "27%", "at": "27"},
                    {"label": "Mouths, counting possible cases", "value": 37, "show": "37%", "at": "37", "hot": True}]}], cut="About 19"),
    shot(AIR, [*ring_of(5, 3.0, cx=-12, cz=-5, prefix="a", drift=2.5), *ring_of(5, 3.0, cx=2, cz=6, prefix="b", drift=2.5), *ring_of(5, 3.0, cx=14, cz=-7, prefix="c", drift=2.5)],
         cam((0, [0, 46, 0.5], [0, 0, 0], {"fov": 44}), (1, [2, 40, 0.5], [2, 0, 0], {"fov": 44})),
         [line("widespread", "Widespread, and fairly even across groups", "Widespread")], cut="The author"),
])

d.P(3, [
    shot(BLUE, [scarred("s", 2.4, [(0, [-7, -3.9, -0.8]), (1, [4, -3.7, -0.5])], amp=0.5)],
         cam((0, [1.5, -3.2, 5], [0, -3.4, 0], {"fov": 40}), (1, [2.2, -3.1, 4.4], [1, -3.4, 0], {"fov": 40})),
         [tag("hook-and-line", P_("h", "hook"), "Hook-and-line fishing", None, "ne")],
         props=[{"kind": "hook", "id": "h", "depth": 3.6, "pos": [0.8, 0, 0.6], "bait": True}]),
    shot(SAND, [scarred("d", 2.3, pos=[0, 0.2, 2.2], heading=80, roll=-15, pose="limp")],
         cam((0, [3.5, 0.9, 6.5], [0, 0.3, 2.2], {"fov": 36}), (1, [1.5, 0.8, 5.6], [0, 0.3, 2.2], {"fov": 36})),
         [stamp("2006", "Oahu, 2006", "found dead"),
          tag("injury", at("d", "lips"), "A hook-and-line injury", "in its mouth", "ne")], cut="One whale"),
    shot(SURF, [scarred("w", 2.3, [(0, [-6, -0.4, -4]), (1, [3, -0.38, -3.6])], amp=0.5)],
         cam((0, [-5, 1.3, 5], [0, 0.3, -4], {"fov": 40}), (1, [-3, 1.2, 4.5], [1, 0.3, -4], {"fov": 40})),
         [dim("boat", 0.3),
          icons([{"icon": "boat", "label": "Boat strikes", "at": "boat"}, {"icon": "bullet", "label": "Bullets", "at": "bullets"}], y=0.62)],
         cut="A few"),
])

d.P(3, [
    shot(MAP(SRI_BOX, pins=[pin(SRI_LANKA, "Sri")]), [],
         mcam((0, (80.8, 7.6), 150, 66, 0), (1, (80.6, 7.8), 110, 54, 6)),
         [dim("four", 0.4),
          gfx("dots", "four", n=100, cols=20, size=22, gap=10, x=0.5, y=0.2, title="Up to 4%", sub="of the dolphins and whales caught in drift nets",
              titleSize=72, lit=[{"at": "four", "to": 4, "d": 0.8}])]),
    shot(BLUE, [pk("c", 1.25, [(0, [-1.5, -2.8, 0]), (0.5, [1.0, -2.6, 1.2]), (1, [-0.5, -3.0, 2.0])], amp=0.8, beat=1.4)],
         cam((0, [0, -1.8, 8], [0, -3, 0], {"fov": 50}), (1, [1, -2.0, 6.5], [0, -3, 0.6], {"fov": 50})),
         [stamp("May", "May 1967", "off Costa Rica"),
          tag("young", at("c", "dorsal"), "A very young male", None, "ne")],
         props=[{"kind": "seine", "id": "s", "pos": [0, 0, 0], "radius": 7, "depth": 7, "purse": True, "color": NET}], cut="In May"),
    shot(BLUE, [pk("m", 2.4, [(0, [8, -4, -4]), (1, [22, -4.4, -8])]), pk("c", 1.25, [(0, [0, -3, 1]), (1, [-0.6, -3.1, 1.6])], amp=0.8)],
         cam((0, [2, -2.8, 10], [6, -3.6, -3], {"fov": 50}), (1, [3, -3, 9], [10, -3.8, -4], {"fov": 50})),
         [tag("escaped", at("m", "dorsal"), "Its mother?", "probably escaped", "ne")],
         props=[{"kind": "seine", "id": "s", "pos": [0, 0, 0], "radius": 7, "depth": 7, "purse": True, "color": NET}], cut="The scientists"),
])

d.P(3, [
    shot(BLUE, [scarred("s", 2.4, [(0, [-6, -3, 0]), (1, [5, -2.8, 0.4])], amp=0.5)],
         cam((0, [0, -2.6, 7], [0, -3, 0], {"fov": 40}), (1, [1, -2.5, 6.4], [0.5, -3, 0], {"fov": 40})),
         [dim("harm", 0.38),
          title("harm", ["The harm people documented", {"text": "was done to the whales", "accent": True}], size=90)]),
    shot(SURF, [scarred("s", 2.3, [(0, [-6, -0.4, -4]), (1, [3, -0.38, -3.6])], amp=0.5)],
         cam((0, [-5, 1.3, 5], [0, 0.3, -4], {"fov": 40}), (1, [-3, 1.2, 4.5], [1, 0.3, -4], {"fov": 40})),
         [dim("Fishing", 0.32),
          icons([{"icon": "hook", "label": "Hooks", "at": "Fishing"}, {"icon": "net", "label": "Nets", "at": "gear"},
                 {"icon": "harpoon", "label": "Harpoons", "at": "harpoons"}], y=0.6)], cut="Fishing"),
    shot(SAND, [pk("w", 2.3, [(0, [-3, -0.15, -3.2]), (1, [-1.5, -0.1, -2.4])], amp=0.3, beat=0.5)],
         cam((0, [4, 1.2, 7], [-1, 0.1, -2], {"fov": 40}), (1, [2.5, 1.0, 6], [-1.5, 0.1, -2.2], {"fov": 40})),
         [line("ashore", "Whales that come ashore", "come ashore")], cut="Then"),
])

# ====================================================================================== 6. ASHORE
d.P(3, [
    shot(SAND, [pk("w", 2.3, [(0, [-1.5, -0.12, -2.6]), (1, [-0.8, -0.1, -2.2])], amp=0.35, beat=0.5)],
         cam((0, [3.2, 0.8, 4.0], [-1, 0.1, -2.4], {"fov": 38}), (1, [2.0, 0.7, 3.4], [-1, 0.1, -2.4], {"fov": 38})),
         [chapter(6, "When whales come ashore"),
          tag("alive", at("w", "dorsal"), "Alive", None, "ne")]),
    shot(MARSH, [pk("a", 2.3, pos=[0, -0.28, -3], heading=20, pose="swim", amp=0.25, beat=0.4),
                 pk("b", 2.1, pos=[2.4, -0.28, -4.2], heading=-10, pose="swim", amp=0.25, beat=0.4)],
         cam((0, [-6.5, 1.7, 4.5], [0.4, 0.1, -3.4], {"fov": 44}), (1, [-6.0, 1.6, 4.0], [1.6, 0.1, -3.6], {"fov": 44})),
         [stamp("September", "Early September 2015", "a marsh near Waveland, Mississippi"),
          tag("angler", P_("angler", "head"), "An angler", None, "ne")],
         props=[*MARSH_REEDS, person("angler", (-3.4, 0.08, -1.2), -30, "stand", jacket="#6b7a52")], cut="In early"),
    shot(MARSH, [pk("a", 2.3, pos=[0, -0.28, -3], heading=20, pose="swim", amp=0.25, beat=0.4),
                 pk("b", 2.1, pos=[2.4, -0.28, -4.2], heading=-10, pose="swim", amp=0.25, beat=0.4)],
         cam((0, [1.2, 1.6, 2.6], [1.2, 0, -3.6], {"fov": 42}), (1, [1.4, 1.4, 2.0], [1.2, 0, -3.6], {"fov": 42})),
         [tag("142", at("a", "dorsal"), "About 142 kg", "313 lb", "nw"),
          tag("112", at("b", "dorsal"), "About 112 kg", "247 lb", "ne")], props=MARSH_REEDS, cut="They weighed"),
])

d.P(4, [
    shot({**TANK, "pool": [10, 6, 2.2]}, [pk("a", 2.3, loop(0, 0, 2.6, 1.2, -0.7, n=9, turns=0.4)), pk("b", 2.1, loop(0, 0, 2.6, 1.2, -0.9, n=9, turns=0.4, phase=3.1))],
         cam((0, [5.5, 2.4, 4.5], [0, -0.5, 0], {"fov": 44}), (1, [4.5, 2.0, 4.0], [0, -0.5, 0], {"fov": 44})),
         [count("ten", 10, kicker="cared for", label="months", x=0.2, y=0.6, size=170)],
         props=[person("r1", (1.2, 0.45, -3.25), -90, "kneel", jacket="#2e6db4"), person("r2", (-1.6, 0.45, -3.3), -90, "stand", jacket="#2e6db4")]),
    shot(SURF, [], cam((0, [-30, 6, 34], [10, 3, -10], {"fov": 40}), (1, [-24, 5, 30], [12, 3, -10], {"fov": 40})),
         [stamp("11", "11 July 2016", "more than 60 miles offshore"),
          tag("cutter", P_("cg"), "Coast Guard cutter", None, "ne")],
         props=[{"kind": "boat", "id": "cg", "cutter": True, "length": 30, "crew": 0, "pos": [10, 0, -10], "heading": -10}], cut="On 11"),
    shot(BLUE, [pk("a", 2.3, [(0, [-2, -2.4, 0]), (1, [9, -3.4, -2])]), pk("b", 2.1, [(0, [-3, -3.2, 1.6]), (1, [8, -4.0, 0.5])])],
         cam((0, [-3, -2.0, 6], [1, -2.8, 0], {"fov": 42}), (1, [-1, -2.2, 5.5], [4, -3.2, 0], {"fov": 42})),
         [tag("tags", at("a", "dorsal"), "Satellite tags", None, "ne")],
         props=[{"kind": "tag", "id": "t1", "on": {"actor": "a", "point": "dorsal"}, "size": 1.1}, {"kind": "tag", "id": "t2", "on": {"actor": "b", "point": "dorsal"}, "size": 1.1}],
         cut="released"),
    shot(BLUE, [pk("a", 2.3, [(0, [-4, -3, 0]), (1, [6, -3.6, -1])])],
         follow("a", [1.4, 0.6, 4.6], [-0.6, 0.5, 4.2], fov=40),
         [dim("88", 0.36),
          gfx("dots", "88", n=88, cols=22, size=24, gap=11, x=0.5, y=0.22, title="One tag", sub="signals for at least 88 days",
              lit=[{"at": "88", "to": 88, "d": 2.2}])],
         props=[{"kind": "tag", "id": "t1", "on": {"actor": "a", "point": "dorsal"}, "size": 1.1}], cut="One whale"),
    shot(DEEP, [pk("b", 2.1, [(0, [-1, -5, 0]), (1, [3, -9, -10])], out="survived")],
         cam((0, [0, -4.4, 6], [0, -5.4, -2], {"fov": 40}), (1, [0.5, -4.8, 5], [1, -7, -4], {"fov": 40})),
         [line("survived", "The other: fate unknown", "unknown")],
         props=[{"kind": "tag", "id": "t2", "on": {"actor": "b", "point": "dorsal"}, "size": 1.1}], cut="The other"),
])

# the script's b-roll here asks for video of the 2018 stranding on Ninety Mile Beach; none free for commercial use
# exists, so it is 3D
STRANDED = [pk(f"s{i}", round(2.15 + 0.12 * (i % 3), 2), pos=[-7.5 + 1.7 * i, 0.19, 1.6 + 1.2 * (i % 2) + 0.3 * (i % 3)], heading=82 + 9 * ((i * 7) % 5),
               roll=-12, pose="limp") for i in range(10)]
d.P(5, [
    shot(SAND, STRANDED,
         cam((0, [-4, 3.6, 13], [0, 0.4, 2], {"fov": 44}), (1, [1, 3.0, 12], [1, 0.4, 2], {"fov": 44})),
         [line("groups", "Whole groups strand too", "Whole groups")]),
    shot(MAP(NZ_NORTH, pins=[pin(NINETY_MILE, "Ninety")]), [],
         mcam((0, (173.4, -35.1), 160, 66, 0), (1, (173.05, -34.9), 90, 52, -6)),
         [stamp("November", "November 2018", "Ninety Mile Beach · New Zealand"),
          count("ten", 10, kicker="came ashore", label="pygmy killer whales", x=0.8, y=0.6, size=150)], cut="In November"),
    shot(SAND, STRANDED,
         cam((0, [6, 1.1, 6.5], [0, 0.3, 2], {"fov": 40}), (1, [2.5, 0.9, 5.5], [-1.5, 0.3, 2], {"fov": 40})),
         [title("first", ["The first stranding", {"text": "of the species in New Zealand", "accent": True}], size=84, v="bottom")], cut="Reports"),
    shot(SAND, STRANDED,
         cam((0, [0, 4.2, 15], [0, 0.6, 2], {"fov": 46}), (1, [2, 3.6, 13], [1, 0.6, 2], {"fov": 46})),
         [count("300", 300, suffix="+", kicker="people helped", label="release the whales", x=0.78, y=0.2, size=160)],
         props=[{"kind": "crowd", "id": "c", "n": 46, "x": [-10, 10], "z": [-0.5, 7], "face": [0, 2]}], cut="More than"),
    shot(SAND, [pk(f"r{i}", 2.2, [(0, [-4 + 3 * i, -0.3, -9 - (i % 2)]), (0.5, [-3.8 + 3 * i, -0.2, -5]), (1, [-3.5 + 3 * i, -0.05, -2.6])], amp=0.4, beat=0.6)
                for i in range(3)],
         cam((0, [6, 1.4, 6], [-1, 0, -4], {"fov": 42}), (1, [4.5, 1.2, 5], [-1, 0, -3.5], {"fov": 42})),
         [tag("returned", at("r1", "dorsal"), "Back to the beach", None, "ne")],
         props=[{"kind": "crowd", "id": "c", "n": 14, "x": [-12, -5], "z": [-1.5, 1.5], "face": [0, -4]}], cut="Several"),
])

d.P(1, [
    shot(SAND_DUSK, [pk("h", 2.3, [(0, [-0.5, -0.12, -2.2]), (1, [-0.6, -0.15, -3.4])], amp=0.4, beat=0.6)],
         cam((0, [4, 1.2, 4.5], [-0.5, 0.2, -2.6], {"fov": 40}), (1, [3, 1.0, 4], [-0.5, 0.2, -3], {"fov": 40})),
         [stamp("2014", "A 2014 study", "New Caledonia")],
         props=[person("p1", (-1.4, 0, -1.4), 160, "crouch", jacket="#c9433a"), person("p2", (0.6, 0, -1.3), 200, "crouch", jacket="#2e6db4")]),
    shot(SAND_DUSK, [pk("s", 2.3, pos=[0.4, 0.16, 0.6], heading=95, roll=-14, pose="limp"), pk("h", 2.2, pos=[-2.6, -0.1, -1.6], heading=60, pose="swim", amp=0.25, beat=0.4)],
         cam((0, [3.0, 1.1, 5.0], [-0.9, 0.1, -0.4], {"fov": 42}), (1, [2.2, 1.0, 4.4], [-0.9, 0.1, -0.4], {"fov": 42})),
         [tag("sick", at("s", "flank"), "A sick companion", None, "ne"),
          tag("stay", at("h", "dorsal"), "It stays", None, "nw")], cut="and may stay"),
])

d.P(3, [
    shot(MAP(MAUI_BOX, pins=[pin(MAUI, "Maui")]), [],
         mcam((0, (-156.4, 20.75), 150, 66, 0), (1, (-156.35, 20.8), 110, 54, -6)),
         [{"type": "timeline", "at": "1981", "from": 1975, "to": 2025, "y": 0.72, "w": 1400, "title": "Strandings off Maui", "every": 10,
           "marks": [{"year": 1981, "label": "1981", "at": "1981"}, {"year": 1988, "label": "1988", "at": "1988"},
                     {"year": 2009, "label": "2009", "at": "2009", "hot": True}, {"year": 2019, "label": "2019", "at": "2019", "hot": True}]}]),
    shot(STUDIO, [], cam((0, [0, 1.2, 8], [0, 0, 0], {"fov": 42}), (1, [0.8, 1.0, 7], [0, 0, 0], {"fov": 42})),
         [{"type": "rows", "at": "match", "title": "Genetic samples", "side": "right", "y": 0.22, "w": 640,
           "rows": [{"k": "2009 group", "v": "no match to the residents"}, {"k": "2019 group", "v": "no match to the residents", "hot": True}]},
          line("elsewhere", "From somewhere else?", "somewhere else")],
         props=[{"kind": "dna", "id": "dna", "pos": [-2.6, 0, 0], "n": 16, "spin": 0.4}], cut="Genetic"),
    shot(GLOBE(), [], mcam((0, (-160, 15), 100, 90, 0), (1, (-110, 10), 96, 90, 0)),
         [dim(0.1, 0.3), title("many", ["How many kinds", {"text": "of pygmy killer whale?", "accent": True}], size=120)], cut="Genetic#2"),
])

# ====================================================================================== 7. A KIND NOBODY HAS NAMED
d.P(3, [
    shot(STUDIO, [], cam((0, [0, 1.6, 8], [0, 0, 0], {"fov": 42}), (1, [-1, 1.2, 6.8], [0, 0, 0], {"fov": 42})),
         [chapter(7, "A kind nobody has named"),
          line("2026", "2026 · NOAA, Cascadia and other institutions", "2026")],
         props=[{"kind": "dna", "id": "dna", "n": 26, "spin": 0.5}]),
    shot(STUDIO, [], cam((0, [2.5, 0.6, 6.5], [0, 0, 0], {"fov": 42}), (1, [1.5, 0.4, 5.5], [0, 0, 0], {"fov": 42})),
         [count("89", 89, kicker="the same stretch of DNA, read in", label="samples from around the world", x=0.75, y=0.3, size=180)],
         props=[{"kind": "dna", "id": "dna", "n": 16, "spin": 0.5, "pos": [-2.4, 0, 0]}], cut="They read"),
    shot(MAP(SULU_BOX, pins=[pin(SULU, "Sulu")]), [],
         mcam((0, (121.0, 8.0), 170, 66, 0), (1, (120.6, 8.3), 120, 54, 6)),
         [tag("Sulu", geo(SULU), "Sulu Sea", "three samples", "ne"),
          tag("Philippines", geo(PHILIPPINES, 3), "Philippines", None, "ne"),
          tag("Borneo", geo(BORNEO, 3), "Borneo", None, "sw"),
          line("apart", "Three samples stood apart", "stood apart")], cut="Three"),
])

d.P(2, [
    shot(NIGHT, [], cam((0, [0, -5, 10], [0, -5.4, 0], {"fov": 42}), (1, [1, -4.8, 9], [0.6, -5.4, 0], {"fov": 42})),
         [gfx("sequence", 0.2, rows=9, cols=32, odd=[6, 7, 8], diffs=[4, 11, 19, 26], gap=15, diffAt="four", gapAt="gap",
              title="The same stretch of DNA", sub="89 samples · three from the Sulu Sea", oddLabel="Sulu Sea")]),
    shot(DEEP, [pk("w", 2.4, [(0, [-10, -7, -4]), (1, [8, -6.6, -3])], lo=True)],
         cam((0, [0, -6, 10], [0, -6.6, 0], {"fov": 42}), (1, [1, -6, 9], [1, -6.6, 0], {"fov": 42})),
         [dim(0.0, 0.4),
          line("subspecies", "Larger than between many recognised subspecies", "subspecies", out="ten"),
          {"type": "bars", "at": "ten", "title": "How different", "y": 0.32, "w": 1200, "max": 10,
           "bars": [{"label": "Sulu Sea and all the others", "value": 10, "show": "10×", "hot": True, "at": "ten"},
                    {"label": "Pacific and western Atlantic", "value": 1, "show": "1×", "at": "Pacific"}]}], cut="That difference"),
])

d.P(2, [
    shot(DEEP, [pk("u", 2.4, [(0, [-12, -6.5, -3]), (1, [10, -6.1, -2])], shadow=0.8)],
         cam((0, [0, -5.8, 9], [0, -6.4, 0], {"fov": 40}), (1, [1, -5.6, 8.5], [1, -6.3, 0], {"fov": 40})),
         [tag("recognised", at("u", "dorsal"), "A kind not yet recognised?", None, "ne")]),
    shot(DEEP, [pk("u", 2.4, [(0, [8, -7, -5]), (1, [-10, -6.6, -4])], shadow=0.8)],
         cam((0, [0, -6, 10], [0, -6.8, 0], {"fov": 42}), (1, [-1, -6, 9], [-1, -6.8, 0], {"fov": 42})),
         [dim(0.0, 0.34),
          gfx("dots", "three", n=3, cols=3, size=60, gap=34, x=0.5, y=0.3, title="3 samples", lit=[{"at": "three", "to": 3, "d": 0.8}]),
          title("first", ["A first sign"], size=130, v="bottom")], cut="With only"),
])

d.P(3, [
    shot(OPEN, pod(6, -4.0, length=2.3, prefix="g"),
         cam((0, [0, -3.6, 12], [0, -4, 0], {"fov": 44}), (1, [2, -3.4, 11], [1, -4, 0], {"fov": 44})),
         [stamp("Least", "Least Concern", "the IUCN Red List")]),
    shot(SURF, [], cam((0, [-6, 2.0, 8], [4, 0.6, -10], {"fov": 42}), (1, [-3, 1.8, 7], [6, 0.6, -10], {"fov": 42})),
         [dim(0.0, 0.3),
          {"type": "versus", "at": "rising", "y": 0.3, "size": 170, "left": {"title": "rising", "value": "?"},
           "right": {"title": "falling", "value": "?", "at": "falling"}},
          line("impossible", "Too few sightings to tell", "Too few")], cut="Researchers"),
    shot(AIR, [*ring_of(8, 4, cx=-6, cz=-3, prefix="a", drift=2)],
         cam((0, [0, 36, 0.5], [0, 0, 0], {"fov": 42}), (1, [2, 32, 0.5], [2, 0, 0], {"fov": 42})),
         [dim("956", 0.36),
          gfx("range", "956", value="956", title="Pygmy killer whales in Hawaiian waters", label="a very wide margin of error", bandAt="margin")],
         cut="The estimate"),
])

# ====================================================================================== 8. THE ANSWER
d.P(2, [
    shot(DEEP, [pk("w", 2.5, [(0, [0, -6.2, -16]), (1, [0.6, -5.7, 4])])],
         cam((0, [0.3, -5.4, 9.5], [0, -6, 0], {"fov": 38}), (1, [1.0, -5.2, 9], [0.4, -5.8, 0], {"fov": 38})),
         [chapter(8, "The answer"),
          title("terrifying", ["Terrifying?"], size=200, v="bottom")]),
    shot(TANK, [gape("g", 2.4, [(0, [-3.8, -0.7, 1.4]), (1, [1.6, -0.35, -1.5])])],
         cam((0, [-3.0, 2.4, 5.0], [1.8, 0, -2.4], {"fov": 40}), (1, [-1.4, 2.0, 4.2], [2.2, 0, -2.6], {"fov": 40})),
         [stamp("1963", "1963", "the tank")],
         props=[MAN(reachAt=0.2)], cut="Much", **OLD),
])

d.P(3, [
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [3 + 3 * i, -0.38, -9 - 1.5 * (i % 2)]), (1, [9 + 3 * i, -0.38, -12 - 1.5 * (i % 2)])], lo=True) for i in range(4)],
         cam((0, [-7, 2.0, 7], [3, 0.4, -9], {"fov": 40}), (1, [-5, 1.8, 6], [5, 0.4, -10], {"fov": 40})),
         [line("turn", "Groups that turn away from boats", "turn away")],
         props=[boat(pos=(-2, 0, -2), heading=30, length=8, crew=2)]),
    shot(NIGHT, [pk("w", 2.4, [(0, [-9, -5.5, -1]), (1, [6, -5.3, 0])]),
                 *[squid(f"s{i}", 0.45, [(0, [-1 + 1.3 * i, -6.2 + 0.5 * (i % 3), 1.5]), (1, [-1.6 + 1.3 * i, -6.0 + 0.5 * (i % 3), 1.8])]) for i in range(5)]],
         cam((0, [0, -5.3, 6], [0, -5.7, 0], {"fov": 44}), (1, [1, -5.3, 5.5], [1, -5.7, 0], {"fov": 44})),
         [line("night", "Squid and fish, at night", "at night")], cut="feed"),
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [-4 + 3 * i, -0.38, -6 - 1.2 * (i % 2)]), (1, [2 + 3 * i, -0.38, -6.4 - 1.2 * (i % 2)])], lo=True) for i in range(3)],
         cam((0, [-11, 2.6, 9], [0, 0.5, -6], {"fov": 40}), (1, [-9.5, 2.4, 8.2], [1.5, 0.5, -6], {"fov": 40})),
         [dim("attack", 0.32),
          icons([{"icon": "noattack", "label": "No attack on a person", "at": "attack", "hot": True}], y=0.58)],
         props=[boat(pos=(-3, 0, -1), heading=40, length=8, crew=2)], cut="The Hawaii"),
    shot(BLUE, [scarred("s", 2.4, [(0, [-6, -3, 0]), (1, [5, -2.8, 0.4])], amp=0.5)],
         cam((0, [0, -2.6, 7], [0, -3, 0], {"fov": 40}), (1, [1, -2.5, 6.4], [0.5, -3, 0], {"fov": 40})),
         [dim("hooks", 0.34),
          icons([{"icon": "hook", "label": "Hooks", "at": "hooks"}, {"icon": "net", "label": "Nets", "at": "nets"},
                 {"icon": "harpoon", "label": "Harpoons", "at": "harpoons"}, {"icon": "tank", "label": "The tank", "at": "tank", "hot": True}], y=0.6)],
         cut="In the record"),
])

d.P(3, [
    shot(OPEN, [pk("w", 2.4, [(0, [-10, -4, -1]), (1, [10, -3.6, 0])])],
         follow("w", [-2.0, 0.6, 6.5], [2.0, 0.4, 6.0]),
         [dim("short", 0.34), title("short", ["The short answer"], size=150)]),
    shot(TANK, [pk("k", 2.4, loop(0, 0, 4.0, 2.0, -1.0, n=9, turns=0.5, phase=2.0))],
         cam((0, [6.5, 3.0, 5.5], [0, -0.8, 0], {"fov": 44}), (1, [5.0, 2.6, 5.0], [0, -0.8, 0], {"fov": 44})),
         [count("One", 1, kicker="in a tank", label="captive animal showed aggression", x=0.5, y=0.36, size=220)], cut="One captive", **OLD),
    shot(DEEP, [pk(f"w{i}", 2.3, [(0, [-3 + 2.5 * i, -5 - 0.6 * i, 2 - 1.5 * i]), (1, [1 + 2.5 * i, -11 - 0.6 * i, -12 - 1.5 * i])], lo=True,
                   out="unknown") for i in range(4)],
         cam((0, [0, -4.4, 9], [0, -6, 0], {"fov": 42}), (1, [0.5, -4.8, 8], [1, -8, -6], {"fov": 42})),
         [line("species", "Still unknown: how many species exist", "how many species")], cut="Wild"),
])

d.P(2, [
    shot(AIR, [*ring_of(7, 3.5, cx=36, cz=-2, prefix="g", drift=2)],
         cam((0, [16, 48, 0.5], [16, 0, 0], {"fov": 46}), (1, [18, 44, 0.5], [18, 0, 0], {"fov": 46})),
         [line("NOAA", "NOAA: stay at least 50 yards away", "50 yards"),
          {"type": "measure", "at": "45", "from": {"world": [-4, 0, 0]}, "to": {"world": [41, 0, -2]}, "value": 45, "decimals": 0, "unit": " m",
           "label": "about 45 m"}],
         props=[boat(pos=(-8, 0, 0), heading=0, length=8, crew=2)]),
    shot(SURF, [pk(f"w{i}", 2.3, [(0, [8 + 2.6 * i, -0.38, -9 + 1.4 * (i % 2)]), (1, [-6 + 2.6 * i, -0.38, -6 + 1.4 * (i % 2)])], lo=True) for i in range(3)],
         cam((0, [-12, 3.0, 10], [1, 0.5, -5], {"fov": 40}), (1, [-11, 2.8, 9], [-1, 0.5, -5], {"fov": 40})),
         [tag("neutral", P_("boat"), "Engine in neutral", None, "ne")],
         props=[boat(pos=(-2, 0, -2), heading=70, length=8, crew=2)], cut="If they"),
])

d.P(3, [
    shot(OPEN, pod(7, -4.0, length=2.3, prefix="g"),
         cam((0, [0, -3.6, 12], [0, -4, 0], {"fov": 44}), (1, [2, -3.4, 11], [1, -4, 0], {"fov": 44})),
         [dim("surprised", 0.3),
          title("surprised", ["Which part", {"text": "surprised you most?", "accent": True}], size=110),
          line("comments", "Tell me in the comments", "comments")]),
    shot(BLUE, [pk(f"w{i}", 2.3, [(0, [-1 + 1.6 * i, -2.6 - 0.5 * i, 2 - 1.2 * i]), (1, [3 + 1.6 * i, -4 - 0.5 * i, -14 - 1.2 * i])], lo=i > 0) for i in range(4)],
         cam((0, [0, -2.2, 7], [0, -3, -2], {"fov": 42}), (1, [0.5, -2.4, 6], [1, -4, -8], {"fov": 42})),
         [title("subscribe", ["Subscribe"], kicker="Beast Atlas", size=170)], cut="If you want", exit="fade"),
])

# ------------------------------------------------------------------------------------------ thumbnail
# Real photos of pygmy killer whales, cut out and turned black and white (thumbnail/), on black, with two to four huge
# words: the look of the owner's reference thumbnails. Each layout in white + red and in the channel's colours.
# `use` names the one that is drawn; `python -m ytauto thumbnail <project> --all` draws them all.
_T = "thumbnail/"
_LAYOUTS = {
    "pygmy-killer": {"headline": "PYGMY|KILLER", "accent": "KILLER", "text": {"at": "left", "width": 0.42, "y": 0.5},
                     "images": [{"file": _T + "three-whales.png", "x": 0.72, "y": 0.52, "w": 0.58}],
                     "spot": {"x": 0.72, "y": 0.5, "r": 0.45, "strength": 0.07}},
    "terrifying": {"headline": "TERRIFYING?", "accent": "TERRIFYING", "text": {"at": "top", "width": 0.9},
                   "images": [{"file": _T + "three-whales.png", "x": 0.5, "y": 0.64, "w": 0.8}],
                   "spot": {"x": 0.5, "y": 0.68, "r": 0.5, "strength": 0.06}},
    "small-but-fierce": {"headline": "SMALL|BUT|FIERCE?", "accent": "FIERCE", "text": {"at": "left", "width": 0.4, "y": 0.5},
                         "images": [{"file": _T + "one-whale.png", "x": 0.7, "y": 0.55, "w": 0.62}],
                         "spot": {"x": 0.72, "y": 0.55, "r": 0.42, "strength": 0.07}},
}
THUMBNAIL = {
    "text": "PYGMY KILLER",
    "use": "pygmy-killer-red",
    "designs": {f"{name}-{scheme}": {"look": "noir", "scheme": scheme, **layout} for name, layout in _LAYOUTS.items() for scheme in ("red", "brand")},
    "credits": [
        "Three pygmy killer whales off Guam: Adam U, NOAA/NMFS Pacific Islands Fisheries Science Center (public domain), cut out and "
        "shown in black and white — https://commons.wikimedia.org/wiki/File:Pygmy_killer_whales_(Feresa_attenuata)_off_of_Guam_(anim252384854)_(cropped).jpg",
        "Pygmy killer whale: Stéphane Lesbats (Ifremer), CC BY 4.0, cut out and shown in black and white — "
        "https://commons.wikimedia.org/wiki/File:Orques_pygm%C3%A9es_(Feresa_attenuata)_(Ifremer_00574-68627_-_46057).jpg",
    ],
}

d.write(
    thumbnail=THUMBNAIL,
    description=(
        "A pygmy killer whale is a small, dark dolphin with white lips that most people have never heard of, and its name "
        "comes with a fierce reputation. Much of that reputation goes back to one animal in a tank in Hawaii in 1963. "
        "This documentary follows the evidence: two skulls in a London museum, a lone animal caught off Japan in 1952, "
        "the 1963 tank, two decades of research off Hawaii, the white scars that fishing gear leaves on these whales, "
        "strandings from Mississippi to New Zealand, and a 2026 genetic study that may point to a kind of pygmy killer "
        "whale nobody has named yet.\n\n"
        "The animals in this video are 3D models built for it; the photo of the scarred whale is real."
    ),
    tags=["pygmy killer whale", "Feresa attenuata", "whales", "dolphins", "Hawaii", "marine biology", "ocean documentary",
          "animal documentary", "Beast Atlas", "Cascadia Research Collective"],
    settings={"padding": 0.55, "voice": {"delivery": "told"}},
)
