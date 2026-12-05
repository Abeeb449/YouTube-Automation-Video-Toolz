"""Director's notes for "Sperm Whales are so Terrifying.... Here's Why?" → script.yaml.

Built from this script alone: the narration is script.txt word for word, and each passage gets the pictures its
sentences call for. Live 3D shots (`Shot3D`) wherever there is no free footage. Of the script's five b-roll cues,
one exists and is free to use: Thomas Nickerson's own sketch of the whale striking the Essex (public domain), used
as a photo shot with a moving camera and the same graphics, with a 3D shot as its fallback. The Pacific map is drawn
as a live map. The 2004 giant squid photographs are not free to use, no free footage of killer whales attacking
sperm whales was found, and the 1851 engraving of the Ann Alexander is not in the free libraries: those passages are
3D, as the channel's owner asked.

Only the animals and things of this story: sperm whales (the Essex whale, males, females and calves, a scarred one,
one with its jaw open, the inside of the head, skeletons), killer whales, giant squid and the small squid they eat;
the whaleship Essex, her whaleboats and crew, a second whaleship (the Ann Alexander), a research boat, a deep-sea
camera, and two books (Chase's narrative and Moby-Dick).

    python projects/sperm-whales-terrifying/direct.py        # rewrites script.yaml beside it
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ytauto.direct3d import (GLOBE, MAP, Direction, animal, at, cam, chapter, count, follow, geo, line, mcam, note,  # noqa: E402
                             pin, shot, stamp, tag, title)

d = Direction(__file__)


# ------------------------------------------------------------------------------------------ the animals
def sw(i, path=None, L=16.0, model="spermWhale", lo=False, **kw):
    """A sperm whale (a big male is about 16 m)."""
    return animal("spermWhaleLo" if lo else model, i, L, path, **kw)


def essex_whale(i="w", path=None, **kw):
    """The whale that struck the Essex: a very large male."""
    return animal("spermWhale", i, 17.0, path, **kw)


def fem(i, path=None, L=11.0, lo=True, **kw):
    return animal("spermWhaleFemaleLo" if lo else "spermWhaleFemale", i, L, path, **kw)


def calf(i, path=None, L=4.6, **kw):
    return animal("spermWhaleFemaleLo", i, L, path, **kw)


def orca(i, path=None, L=7.0, male=False, **kw):
    return animal("orcaMaleLo" if male else "orcaLo", i, L, path, **kw)


def gsquid(i, path=None, L=10.0, **kw):
    return animal("giantSquid", i, L, path, **kw)


def squid(i, path=None, L=0.5, **kw):
    return animal("squidLo", i, L, path, **kw)


def family(n, y, cx=0.0, cz=0.0, travel=10.0, prefix="f", calves=2, spread=7.0):
    """A family group of females and calves swimming together, slowly, the calves close beside their mothers."""
    out = []
    for i in range(n):
        x = cx - spread / 2 + spread * ((i * 0.37) % 1.0)
        z = cz - spread / 2 + spread * ((i * 0.61 + 0.2) % 1.0)
        yy = y + 2.0 * ((i * 0.43) % 1.0)
        out.append(fem(f"{prefix}{i}", [(0, [round(x - travel / 2, 2), round(yy, 2), round(z, 2)]),
                                        (1, [round(x + travel / 2, 2), round(yy + 0.3, 2), round(z + 0.6, 2)])], L=round(10 + 1.5 * ((i * 0.29) % 1.0), 1)))
        if i < calves:
            out.append(calf(f"{prefix}c{i}", [(0, [round(x - travel / 2 + 2, 2), round(yy - 1.6, 2), round(z + 2.2, 2)]),
                                              (1, [round(x + travel / 2 + 2, 2), round(yy - 1.3, 2), round(z + 2.6, 2)])]))
    return out


def resting(n, cx=0.0, cz=0.0, prefix="r", spacing=6.0, top=-2.6):
    """Whales asleep, hanging upright in the water with their heads just under the surface."""
    out = []
    for i in range(n):
        x = cx + spacing * ((i % 3) - 1) + 1.5 * ((i * 0.41) % 1.0)
        z = cz + spacing * (i // 3) - spacing / 2 + 1.2 * ((i * 0.73) % 1.0)
        L = 10.5 + 1.6 * ((i * 0.37) % 1.0)
        out.append(animal("spermWhaleFemaleLo", f"{prefix}{i}", L, pos=[round(x, 2), round(top - L * 0.48, 2), round(z, 2)],
                          heading=round(30 * i % 360), pitch=86, pose="still", bob=0.15))
    return out


def marguerite(n=9, r=8.5, prefix="m", y=-1.3):
    """Sperm whales in a circle at the surface with their heads together and their tails out (seen from above)."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        out.append(animal("spermWhaleFemaleLo", f"{prefix}{i}", 10.5, pos=[round(r * math.cos(a), 2), y, round(r * math.sin(a), 2)],
                          heading=round(math.degrees(-a) + 180, 1), pose="swim", beat=0.4, amp=0.35, bob=0.3))
    return out


def circling(n, r, y, prefix="o", turns=0.3, phase=0.0):
    """Killer whales circling round a point."""
    out = []
    for i in range(n):
        p0 = phase + 2 * math.pi * i / n
        keys = []
        for k in range(7):
            a = p0 + 2 * math.pi * turns * k / 6
            rr = r + 2.0 * math.sin(i * 1.3 + k)
            keys.append((k / 6, [round(rr * math.cos(a), 2), round(y - 0.6 * (i % 3), 2), round(rr * math.sin(a), 2)]))
        out.append(orca(f"{prefix}{i}", keys, male=i % 4 == 0, L=6.5 + 1.5 * (i % 4 == 0)))
    return out


# ------------------------------------------------------------------------------------------ things and people
def essex(**kw):
    """The whaleship Essex (27 m on deck): bow toward +x, starboard toward +z."""
    return {"kind": "whaleship", "id": "essex", "pos": [0, 0, 0], "heading": 0, "impactSide": 1, **kw}


def wboat(i, pos=(0, 0, 0), heading=0, **kw):
    return {"kind": "whaleboat", "id": i, "pos": list(pos), "heading": heading, **kw}


def blow(actor, *words, **kw):
    """The whale's blow, slanting forward and to the left, on each of the words given."""
    return {"kind": "blow", "id": f"blow-{actor}", "on": {"actor": actor, "point": "blowhole"}, "times": [{"at": w} for w in words], **kw}


def spray(i, pos, when, power=1.0, n=420):
    return {"kind": "spray", "id": i, "pos": list(pos), "at": when, "power": power, "n": n}


def clicks(i, actor, point="nose", **kw):
    return {"kind": "clicks", "id": i, "on": {"actor": actor, "point": point}, **kw}


def place(where, when, label, sub=None, dir="ne", out=None):
    """A pin on a map and its name beside it, both on the same word (the pin can go again on `out`)."""
    return pin(where, when, **({"out": out} if out else {})), tag(when, geo(where, 1.4), label, sub, dir, **({"out": out} if out else {}))


def mapshot(bbox, places, camera, extra_gfx=(), routes=None, cut=None, globe=False, zones=None):
    """A map (or the globe) with its places named."""
    pins = [p for p, _ in places]
    tags = [tg for _, tg in places]
    env = GLOBE(pins=pins, **({"routes": routes} if routes else {}), **({"zones": zones} if zones else {})) if globe else \
        MAP(bbox, pins=pins, **({"routes": routes} if routes else {}), **({"zones": zones} if zones else {}))
    return shot(env, [], camera, [*tags, *extra_gfx], **({"cut": cut} if cut else {}))


def P_(name, point=None):
    """A thing in the shot as an anchor for graphics."""
    return {"prop": name, **({"point": point} if point else {})}


def gfx(kind, when, **kw):
    return {"type": kind, "at": when, **kw}


def dim(when=0.0, to=0.34):
    return {"type": "dim", "at": when, "to": to}


def measure(when, a, b, value, unit=" m", **kw):
    return {"type": "measure", "at": when, "from": {"world": list(a)}, "to": {"world": list(b)}, "value": value, "unit": unit, **kw}


# ------------------------------------------------------------------------------------------ places
SUN = [0.3, 0.62, 0.72]                                                 # behind the camera, which is mostly on the +z side
SURF = {"kind": "surface", "sky": "day", "swell": 0.3, "sun": SUN}     # a clear morning near the equator
SURF_CALM = {"kind": "surface", "sky": "day", "swell": 0.15, "sun": SUN}
SURF_GREY = {"kind": "surface", "sky": "overcast", "swell": 0.45, "sun": SUN}      # the boats leaving the wreck
SURF_DUSK = {"kind": "surface", "sky": "dusk", "swell": 0.35, "sun": [0.6, 0.25, 0.75]}
SEA = {"kind": "sea", "depth": 0.22}                                     # just under the surface, under the hull
OPEN = {"kind": "sea", "depth": 0.4}
DEEP = {"kind": "sea", "depth": 0.75, "water": "night", "exposure": 1.3}
ABYSS = {"kind": "sea", "depth": 1.0, "water": "night", "exposure": 0.75}
DARK = {"kind": "sea", "depth": 0.9, "water": "night", "exposure": 1.05}       # deep, but light enough to see what happens
STUDIO = {"kind": "studio"}
AIR = {"kind": "aerial", "water": "blue"}

# [longitude, latitude]
NANTUCKET, GALAPAGOS, WRECK = (-70.1, 41.28), (-90.5, -0.6), (-119.0, -0.67)
CAPE_HORN, DOMINICA, CALIFORNIA_OFF = (-67.3, -55.98), (-61.37, 15.41), (-122.4, 34.6)
OGASAWARA, MARQUESAS, SOCIETY = (142.2, 27.1), (-140.0, -9.0), (-149.4, -17.6)
SOUTH_AMERICA, ANN_ALEXANDER = (-73.5, -33.0), (-102.0, -5.8)
AMERICAS = [[-135.0, -58.0], [-40.0, 48.0]]
E_PACIFIC = [[-128.0, -12.0], [-76.0, 8.0]]
S_PACIFIC = [[-155.0, -40.0], [-66.0, 6.0]]
CARIBBEAN = [[-66.5, 11.5], [-57.5, 19.0]]
CALIFORNIA = [[-127.5, 31.5], [-116.0, 38.5]]
JAPAN_S = [[135.0, 24.0], [146.5, 36.5]]

# Thomas Nickerson's sketch of the Essex at the moment of the attack (the script's b-roll for the hook): public domain,
# kept in assets/ with its licence record, so it is credited on screen and in the description
SKETCH = {"photo": "assets/nickerson-essex-sketch.jpg", "focus": [0.6, 0.7], "zoom": [1.0, 1.12], "pan": -1}
SK_WHALE, SK_SHIP = {"img": [0.77, 0.83]}, {"img": [0.38, 0.64]}

# ------------------------------------------------------------------------------------------ the Essex and the whale
# The ship lies at the origin heading +x; the whale comes at her from ahead (+x) and strikes the starboard bow, just
# ahead of the fore chains (x ≈ 10). The camera is mostly on the starboard side (+z).
W_Y = -1.25                       # a whale lying at the surface: the top of its head just out of the water


def ramming(when_hit, start_x=40.0, z=4.5, y=-0.9):
    """The whale's run at the ship's starboard bow, striking on `when_hit` (a word), sliding down after it."""
    return [{"u": 0, "p": [start_x, y, z]}, {"at": when_hit, "p": [12.5, y, 3.9]}, {"u": 1, "p": [9.0, y - 3.5, 2.2]}]


def sketch_shot(gfx_list, fallback):
    s = shot({"kind": "sea"}, [], [], gfx_list, photo=SKETCH)
    s["fallback_visual"] = fallback
    return s


# ====================================================================================== HOOK
d.P(3, [
    sketch_shot([tag("ten", SK_WHALE, "The whale", None, "ne", out="That"),
                 {"type": "timer", "at": "ten", "from": 0, "to": 600, "d": 2.6, "label": "from the first blow", "x": 0.92, "y": 0.12}],
                shot(SURF, [essex_whale("w", ramming("about", start_x=36))],
                     cam((0, [32, 3, 30], [10, 3, 0], {"fov": 38}), (1, [26, 2.6, 26], [8, 3, 0], {"fov": 38})),
                     [{"type": "timer", "at": "ten", "from": 0, "to": 600, "d": 2.6, "label": "from the first blow", "x": 0.92, "y": 0.12}],
                     props=[essex(hits=[{"at": "about"}], sails="top")])),
    # the first mate's guess: the ship going under
    shot(SURF, [],
         cam((0, [40, 4, 46], [0, 1, 0], {"fov": 36}), (1, [30, 3, 40], [0, 0.5, 0], {"fov": 36})),
         [line("guess", "The first mate's own guess", "own guess")],
         props=[essex(sails="top", sink={"at": 0, "d": 9, "pitch": 9, "settle": 3.2}, stoveAt=0.0)], cut="That was"),
    # twenty men in three small boats
    shot(SURF_GREY, [],
         cam((0, [-6, 14, 30], [0, 0, 0], {"fov": 40}), (1, [-2, 12, 24], [1, 0, 0], {"fov": 40})),
         [count("Twenty", 20, kicker="men", label="in three small boats", x=0.22, y=0.24, size=170)],
         props=[wboat("b1", (-6, 0, 2), 20, crew=6, rowing=False, oars=True), wboat("b2", (3, 0, -3), 35, crew=7 - 1, rowing=False, oars=True, seed=3),
                wboat("b3", (9, 0, 5), 10, crew=6, rowing=False, oars=True, seed=6)], cut="Twenty"),
    # more than 1,500 nautical miles from the Galapagos
    mapshot(E_PACIFIC, [place(WRECK, "more", "The boats", None, "nw"), place(GALAPAGOS, "west", "Galapagos Islands", None, "ne")],
            mcam((0, (-100, -3), 160, 62, 0), (1, (-102, -2.5), 130, 58, 4)),
            [count("1,500", 1500, suffix="+", kicker="nautical miles", label="west of the Galapagos", x=0.5, y=0.2, size=150)],
            routes=[{"at": "nautical", "points": [list(WRECK), list(GALAPAGOS)], "d": 1.6, "color": "#FDE302", "arc": 0.05}], cut="more than"),
    # a little bread and some water
    shot(SURF_GREY, [],
         cam((0, [3.2, 3.0, 4.6], [0.4, 0.4, 0], {"fov": 40}), (1, [2.4, 2.6, 4.0], [0.2, 0.4, 0], {"fov": 40})),
         [tag("bread", P_("b1", "cargo"), "A little bread", "and some water", "ne")],
         props=[wboat("b1", (0, 0, 0), 15, crew=5, rowing=False, cargo=True, tortoises=False)], cut="with a little"),
], chapter="Intro")

d.P(2, [
    # out of the blue: a sperm whale
    shot(OPEN, [sw("w", [(0, [0, -12, -40]), (1, [1, -10, 2])], shadow={"from": 1, "to": 0.0, "at": "sperm", "d": 1.6})],
         cam((0, [3, -9, 16], [0, -11, -10], {"fov": 38}), (1, [5, -8.6, 14], [1, -10, -2], {"fov": 38})),
         [tag("did", at("w", "head"), "Sperm whale", None, "ne")]),
    # a hunter of squid, far below
    shot(DEEP, [sw("w", [(0, [-14, -60, 0]), (1, [10, -70, 2])], pitch=-14),
                *[squid(f"s{i}", [(0, [6 + 1.2 * i, -71 + 0.6 * (i % 3), 1 + 0.8 * (i % 2)]), (1, [9 + 1.2 * i, -70.5 + 0.6 * (i % 3), 1.4 + 0.8 * (i % 2)])]) for i in range(6)]],
         cam((0, [-4, -58, 22], [0, -64, 0], {"fov": 42}), (1, [2, -62, 20], [5, -68, 0], {"fov": 42})),
         [line("squid", "A hunter of squid, far below the surface", "far below")], cut="a hunter"),
    # why a wooden ship?
    shot(SURF, [essex_whale("w", pos=[60, W_Y, 2], heading=180, pose="still", bob=0.25)],
         cam((0, [76, 1.1, 6], [45, 2.5, 0], {"fov": 30}), (1, [74, 1.0, 5], [38, 3, 0], {"fov": 30})),
         [line("why", "Why a wooden ship?", "Why")],
         props=[essex(sails="top")], cut="No one"),
])

d.P(2, [
    # that morning
    shot(SURF, [],
         cam((0, [70, 6, 60], [0, 8, 0], {"fov": 36}), (1, [55, 5, 62], [-2, 8, 0], {"fov": 36})),
         [stamp("morning", "1820", "the whaleship Essex")],
         props=[essex(speed=1.2, sails="full")]),
    # what scientists have learned since
    shot(STUDIO, [sw("x", pos=[0, 3, 0], heading=-25, pose="still", model="spermWhaleOrgans", xray={"at": "scientists", "d": 1.2})],
         cam((0, [10, 6, 18], [2.5, 3, 0], {"fov": 36}), (1, [6, 5, 16], [3.5, 3, 0], {"fov": 36})),
         [line("learned", "What scientists have learned", "learned")], cut="what scientists"),
    # judge for yourself
    shot(OPEN, [sw("w", [(0, [-3, -7.6, -5]), (1, [4, -8, -6])], heading=20)],
         follow("w", [6, 1.2, 10], [3, 0.8, 8], fov=34, point="eye"),
         [title("terrifying", "How terrifying?")], cut="By the end"),
])

# ====================================================================================== 1. THE MORNING
# the script's map cue: the Pacific with the Galapagos and the South American coast, drawn as a live map
d.P(2, [
    mapshot(AMERICAS, [place(NANTUCKET, "Nantucket", "Nantucket", "off Massachusetts", "ne"), place(GALAPAGOS, "coast", "Galapagos Islands", None, "nw")],
            mcam((0, NANTUCKET, 90, 60, 0), (0.45, (-78, 10), 160, 58, 0), (1, (-82, -12), 170, 60, 0)),
            [chapter(1, "The morning")],
            routes=[{"at": "Nantucket", "points": [list(NANTUCKET), [-45, 10], [-38, -25], [-62, -58], [-80, -40], [-86, -10], list(GALAPAGOS)], "d": 3.0,
                     "color": "#FDE302", "arc": 0.02}]),
    shot(SURF, [],
         cam((0, [36, 4, 34], [0, 6, 0], {"fov": 38}), (1, [28, 3.5, 30], [-2, 6, 0], {"fov": 38})),
         [tag("Her", P_("essex", "tryworks"), "The Essex", "a whaleship of Nantucket", "se", len=200)],
         props=[essex(speed=1.0, sails="full")], cut="Her crew"),
    shot(STUDIO, [sw("x", pos=[0, 3, 0], heading=-20, pose="still", model="spermWhaleOrgans", xray={"at": 0.1, "d": 0.8},
                     parts={"spermaceti": {"at": "oil", "glow": 1.2}, "junk": {"at": 99}, "skeleton": {"at": 99}})],
         cam((0, [9, 5, 13], [4, 3.4, 0], {"fov": 34}), (1, [7, 4.6, 11], [4.5, 3.4, 0], {"fov": 34})),
         [tag("oil+0.3", at("x", "spermaceti"), "Oil in the head", "burned in lamps", "ne", len=260)], cut="oil in"),
])

d.P(2, [
    shot(SURF, [],
         cam((0, [60, 10, 70], [0, 4, 0], {"fov": 34}), (1, [50, 9, 66], [0, 4, 0], {"fov": 34})),
         [line("never", "The ship itself never chased a whale", "never")],
         props=[essex(sails="top"), wboat("b1", (30, 0, 30), 30, seed=1), wboat("b2", (38, 0, 18), 25, seed=4)]),
    # rowed out in small open boats
    shot(SURF, [],
         [{"u": 0, "pos": [-6, 1.6, 6], "rel": "b1", "look": "b1", "fov": 40}, {"u": 1, "pos": [-2, 1.4, 6.5], "rel": "b1", "look": "b1", "fov": 40}],
         [tag("open", P_("b1", "mid"), "Small open boat", "rowed by hand", "se", len=180)],
         props=[wboat("b1", heading=0, path=[{"u": 0, "p": [-6, 0, 0]}, {"u": 1, "p": [14, 0, 1]}], stroke=0.7)], cut="Whalers"),
    # harpoons from close beside them
    shot(SURF, [sw("w", [(0, [9, -0.95, -4]), (1, [15, -0.9, -4.2])], amp=0.3)],
         cam((0, [-6, 3.2, 9], [7, 0.4, -2], {"fov": 42}), (1, [-4, 3.0, 8], [9, 0.4, -2.4], {"fov": 42})),
         [tag("harpoons+0.4", P_("b1", "harpooner"), "Harpoon", "thrown by hand", "nw")],
         props=[wboat("b1", path=[{"u": 0, "p": [0, 0, 0]}, {"u": 1, "p": [7, 0, 0.3]}], harpoon=True, throwAt="harpoons", target=[11, -0.2, -3.5], stroke=0.6)],
         cut="drove harpoons"),
])

d.P(3, [
    # a clear November morning near the equator
    mapshot(None, [place(WRECK, "equator", "Near the equator", "the middle of the Pacific", "ne")],
            mcam((0, (-100, 8), 26, 25, 0), (1, (-116, 0), 22, 30, 0)),
            [stamp("November", "November 1820", "a clear morning")], globe=True),
    # the lookout at the masthead
    shot(SURF, [],
         cam((0, [-14, 16, 30], [1.2, 24, 0], {"fov": 30}), (1, [-10, 17, 27], [1.2, 25, 0], {"fov": 30})),
         [tag("lookout", P_("essex", "lookout"), "The lookout", "at the top of the mast", "ne")],
         props=[essex(sails="top")], cut="a lookout"),
    # whales blowing in the distance, about eight o'clock
    shot(SURF, [sw(f"w{i}", pos=[150 + 25 * i, W_Y, -60 + 30 * i], heading=150 + 10 * i, pose="still", lo=True, bob=0.3) for i in range(4)],
         cam((0, [1.2, 28, 0], [140, 0, -20], {"fov": 26}), (1, [1.2, 28, 0], [160, 0, -10], {"fov": 24})),
         [stamp("eight", "About 8 a.m.", "whales sighted")],
         props=[blow("w0", "whales", "eight"), blow("w1", "whales+0.8"), blow("w2", "It"), blow("w3", "o'clock")], cut="saw"),
    # all three boats lowered
    shot(SURF, [],
         cam((0, [6, 4, -24], [0, 2, 0], {"fov": 42}), (1, [3, 3.6, -21], [-1, 2, 0], {"fov": 42})),
         [line("lowered", "All three boats lowered", "three boats")],
         props=[essex(sails="top", lowerAt="lowered")], cut="The crew"),
])

d.P(3, [
    # Owen Chase takes the second boat and the harpoon
    shot(SURF, [],
         [{"u": 0, "pos": [5, 1.8, 6], "rel": "b2", "look": "b2", "fov": 40, "point": "harpooner"}, {"u": 1, "pos": [7, 1.7, 4], "rel": "b2", "look": "b2", "fov": 40}],
         [tag("Chase", P_("b2", "harpooner"), "Owen Chase", "first mate, with the harpoon", "ne")],
         props=[wboat("b2", path=[{"u": 0, "p": [-5, 0, 0]}, {"u": 1, "p": [10, 0, 0]}], harpoon=True, seed=2)]),
    # a whale rises in front of him, and he strikes it
    shot(SURF, [sw("w", [{"u": 0, "p": [12, -6, -1]}, {"at": "rose", "p": [11, -1.3, -1.5]}, {"u": 1, "p": [17, -1.4, -2]}], amp=0.4)],
         cam((0, [-3, 2.6, 7], [6, 0.6, -1], {"fov": 40}), (1, [-1, 2.4, 6], [8, 0.6, -1.4], {"fov": 40})),
         [tag("struck", at("w", "back"), "Struck", None, "ne")],
         props=[wboat("b2", path=[{"u": 0, "p": [0, 0, 0]}, {"u": 1, "p": [4, 0, 0]}], harpoon=True, throwAt="struck", target=[12.5, 0.1, -1.6], seed=2),
                blow("w", "rose+0.4")], cut="Close to"),
    # the tail smashes a hole in the boat
    shot(SURF, [sw("w", [(0, [6, -1.5, -5]), (1, [-2, -1.8, -9])], beat=2.6, amp=1.1)],
         cam((0, [4, 2.2, 8], [0, 0.4, -1], {"fov": 42}), (1, [3, 2.0, 7], [0, 0.3, -1], {"fov": 42})),
         [tag("smashed+0.4", P_("b2", "hole"), "A hole near the waterline", None, "ne")],
         props=[wboat("b2", heading=10, holeAt="smashed", holeSide=1, harpoon=True, throwAt=0.0, target=[6, -0.5, -5], rowing=False, oars=True, seed=2),
                spray("thrash", [1, 0, -5], "thrashed", 1.2), spray("tail", [-1, 0, -7], "tail", 1.6)], shake=2.5, cut="thrashed"),
])

d.P(2, [
    # cut free, the hole stuffed with jackets, one man bailing
    shot(SURF, [],
         cam((0, [2.8, 1.3, 5.6], [0.9, 0.3, 0.8], {"fov": 40}), (1, [2.2, 1.1, 5.0], [0.9, 0.3, 0.9], {"fov": 40})),
         [tag("hatchet", P_("b2", "bow"), "Line cut", "with a hatchet", "nw", out="jackets"),
          tag("jackets+0.5", P_("b2", "hole"), "Jackets stuffed in", "one man bailing", "ne")],
         props=[wboat("b2", heading=0, holeAt=0.0, holeSide=1, jacketsAt="jackets", bail=True, harpoon=True, throwAt=0.0, cutAt="cut",
                      target=[9, -0.5, -4], rowing=False, oars=True, seed=2)]),
    # back to the Essex
    shot(SURF, [],
         cam((0, [-30, 4, 32], [-14, 3, 10], {"fov": 38}), (1, [-24, 3.6, 28], [-8, 3, 6], {"fov": 38})),
         [line("rowed", "Back to the Essex", "Essex")],
         props=[essex(sails="top", boats=1), wboat("b2", path=[{"u": 0, "p": [-34, 0, 22]}, {"u": 1, "p": [-20, 0, 9]}], holeAt=0.0, holeSide=1,
                                                   jacketsAt=0.0, stroke=0.45, seed=2)], cut="They rowed"),
    # hauled up onto the deck
    shot(SURF, [],
         cam((0, [-14, 9, 13], [-2, 2.5, 0], {"fov": 42}), (1, [-11, 8, 11], [-2, 2.2, 0], {"fov": 42})),
         [tag("onto", P_("essex", "deckBoat"), "Hauled onto the deck", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True)], cut="hauled"),
])

d.P(2, [
    # the other two boats keep chasing
    shot(SURF, [sw(f"w{i}", [(0, [24 + 10 * i, -1.0, -6 - 8 * i]), (1, [34 + 10 * i, -1.0, -8 - 8 * i])], lo=True) for i in range(2)],
         cam((0, [-12, 2.4, 12], [10, 0.8, -4], {"fov": 40}), (1, [-8, 2.2, 10], [16, 0.8, -6], {"fov": 40})),
         [tag("other", P_("b1", "mid"), "The other two boats", "still chasing", "nw", out="harpooned"),
          line("harpooned", "Another whale harpooned", "another whale")],
         props=[blow("w0", "chasing", "harpooned"),
                wboat("b1", path=[{"u": 0, "p": [0, 0, 0]}, {"u": 1, "p": [14, 0, -3]}], harpoon=True, throwAt="harpooned", target=[30, -0.2, -7], seed=1),
                wboat("b3", path=[{"u": 0, "p": [-4, 0, -12]}, {"u": 1, "p": [10, 0, -15]}], seed=5)]),
    # nailing canvas over the hole
    shot(SURF, [],
         cam((0, [-4, 6.5, 7], [-2, 2.2, 1.5], {"fov": 40}), (1, [-3, 6, 6], [-2, 2.2, 1.5], {"fov": 40})),
         [tag("canvas+0.4", P_("essex", "deckBoat"), "Canvas nailed over the hole", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, patchAt="canvas")], cut="Chase and"),
])

# ====================================================================================== 2. THE WHALE
d.P(2, [
    # Chase looks up: far off the bow, something dark lies on the water
    shot(SURF, [essex_whale("w", pos=[118, W_Y, 3], heading=180, pose="still", bob=0.2)],
         cam((0, [11, 4.6, 5.5], [60, 2, 3], {"fov": 26}), (1, [12, 4.4, 5.5], [110, 0.5, 3], {"fov": 14})),
         [chapter(2, "The whale")],
         props=[essex(sails="top", boats=1, deckBoat=True)]),
    # a very large whale, a hundred metres off the bow, its head toward her
    shot(SURF, [essex_whale("w", pos=[113, W_Y, 3], heading=180, pose="still", bob=0.2)],
         cam((0, [62, 34, 98], [62, 0, 2], {"fov": 46}), (1, [62, 30, 90], [62, 0, 2], {"fov": 46})),
         [measure("hundred", [14.5, 0.4, 3], [104, 0.4, 3], 100, label="about", decimals=0),
          tag("its head", at("w", "head"), "Head toward the ship", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True)], cut="A very"),
])

d.P(2, [
    # it blows a few times and slips under
    shot(SURF, [essex_whale("w", [{"u": 0, "p": [96, -0.7, 3]}, {"at": "slipped", "p": [94, -0.75, 3], "ease": "linear"},
                                  {"u": 1, "p": [84, -3.5, 3], "ease": "in"}], amp=0.3)],
         cam((0, [101, 4.2, 20], [93, 0, 3], {"fov": 36}), (1, [99, 3.8, 19], [91.5, -0.2, 3], {"fov": 36})),
         [tag("blew", at("w", "blowhole"), "The blow", "slanting forward and left", "ne", out="slipped-0.25")],
         props=[blow("w", "blew", "few", "times")]),
    # up again a ship's length away, straight at the Essex at three knots
    shot(SURF, [essex_whale("w", [{"u": 0, "p": [48, -4, 4]}, {"at": "again", "p": [42, -0.75, 4]}, {"u": 1, "p": [20, -0.7, 4]}], amp=0.5, pitch=3)],
         [{"u": 0, "pos": [15, 1.6, 7], "rel": "w", "look": "essex", "fov": 36}, {"u": 1, "pos": [13, 1.4, 6], "rel": "w", "look": "essex", "fov": 36}],
         [count("three", 3, suffix=" knots", kicker="straight at the ship", label="a brisk walking pace", x=0.24, y=0.2, size=130)],
         props=[essex(sails="top", boats=1, deckBoat=True), blow("w", "again+0.3")], cut="Two or three"),
])

d.P(2, [
    # the boy at the helm
    shot(SURF, [essex_whale("w", [(0, [34, -0.9, 4]), (1, [24, -0.9, 4])], amp=0.5)],
         cam((0, [-16.5, 4.6, 1.2], [20, 2.5, 0], {"fov": 50}), (1, [-15.8, 4.5, 0.9], [20, 2.5, 0], {"fov": 50})),
         [tag("helm", P_("essex", "helm"), "The boy at the helm", "turn her away", "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, turns=[{"at": "turn", "by": 8, "d": 6}])]),
    # too late
    shot(SURF, [essex_whale("w", [(0, [24, -0.8, 4.2]), (1, [15, -0.8, 4.0])], amp=0.55)],
         cam((0, [30, 0.6, 9], [14, 1.5, 3], {"fov": 36}), (1, [27, 0.5, 8.5], [12, 1.8, 3], {"fov": 36})),
         [line("late", "Too late", "late")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6)], cut="It was too"),
])

d.P(3, [
    # the blow: head into the starboard bow, just ahead of the fore rigging
    shot(SURF, [essex_whale("w", ramming("hit", start_x=24))],
         cam((0, [24, 3.5, 30], [9, 3, 2], {"fov": 38}), (1, [22, 3.2, 28], [9, 3, 2], {"fov": 38})),
         [tag("rigging", P_("essex", "forechains"), "Just ahead of the front rigging", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, hits=[{"at": "hit", "power": 1.3}]), spray("impact", [12, 0, 6.5], "hit", 1.3)],
         shake=2.2),
    # thrown onto their faces; stopped as if on a rock
    shot(SURF, [],
         cam((0, [-6, 6.0, 5], [8, 3.5, 0], {"fov": 46}), (1, [-5, 5.8, 4.5], [8, 3.6, 0], {"fov": 46})),
         [line("rock", "Stopped as if she had struck a rock", "rock")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, hits=[{"at": 0.05, "power": 1.4}])], shake=4.0, cut="Nearly"),
    # shook like a leaf
    shot(SURF, [],
         cam((0, [44, 5, 50], [2, 7, 0], {"fov": 36}), (1, [40, 4.6, 46], [2, 7, 0], {"fov": 36})),
         [line("leaf", "She shook for a few seconds like a leaf", "like a leaf")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, hits=[{"at": 0.0, "power": 0.9}])], shake=2.0, cut="Chase wrote"),
])

d.P(2, [
    # under the hull
    shot(SEA, [essex_whale("w", [(0, [10, -6, 5]), (1, [-6, -8, -2])], amp=0.6)],
         cam((0, [6, -14, 16], [2, -4, 0], {"fov": 44}), (1, [2, -14, 14], [-2, -5, 0], {"fov": 44})),
         [tag("slid", at("w", "head"), "Under the hull", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, foam=False)]),
    # lying beside the ship, as if stunned, then away
    shot(SURF, [essex_whale("w", [{"u": 0, "p": [-4, W_Y, -12]}, {"at": "swam", "p": [-6, W_Y, -12.3], "ease": "linear"}, {"u": 1, "p": [-20, W_Y - 0.3, -20], "ease": "in"}], amp=0.2, beat=0.3)],
         cam((0, [6, 9, -34], [-4, 1, -8], {"fov": 40}), (1, [3, 8, -31], [-6, 1, -9], {"fov": 40})),
         [{"type": "timer", "at": "minute", "from": 0, "to": 60, "d": 2.2, "label": "lying still, as if stunned", "x": 0.92, "y": 0.12}],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6)], cut="It lay"),
])

d.P(3, [
    # how big? Chase's guess against the measured whales
    shot(STUDIO, [sw("x", pos=[0, 3, 0], heading=0, pose="still", L=16)],
         cam((0, [0, 5, 34], [0, 4, 0], {"fov": 38}), (1, [1, 4.6, 31], [0, 3.8, 0], {"fov": 38})),
         [dim("guessed", 0.25),
          {"type": "bars", "at": "85", "title": "How long?", "y": 0.13, "w": 1300, "max": 28,
           "bars": [{"label": "Chase's guess", "value": 26, "show": "26 m (85 ft)", "at": "85", "hot": True},
                    {"label": "Longest that scientists list", "value": 18, "show": "18 m", "at": "18"}]}]),
    # a big male: 16 m, 40 tonnes
    shot(STUDIO, [sw("x", pos=[0, 3, 0], heading=-12, pose="still", L=16)],
         cam((0, [3, 4.6, 26], [0, 3, 0], {"fov": 38}), (1, [5, 4.4, 24], [0, 3, 0], {"fov": 38})),
         [measure("16", [-8.0, 0.05, 3.2], [8.0, 0.05, 3.2], 16, label="a big male", decimals=0),
          count("around", 40, d=0.9, suffix=" t", kicker="weighs around", label="tonnes", x=0.78, y=0.2, size=140)], cut="A big male"),
])

d.P(3, [
    # a third of its length is head; most of the head is waxy oil and tissue, in front of the skull
    shot(STUDIO, [sw("x", pos=[0, 3, 0], heading=-8, pose="still", L=16, model="spermWhaleOrgans", xray={"at": "block", "d": 1.0},
                     parts={"spermaceti": {"at": "waxy", "glow": 1.1}, "junk": {"at": "tissue", "glow": 0.9}, "skeleton": {"at": "skull", "glow": 0.7}})],
         cam((0, [2, 4.5, 24], [1.5, 3, 0], {"fov": 36}), (1, [6, 4.2, 15], [4, 3.2, 0], {"fov": 36})),
         [measure("third", [2.7, 0.05, 3.2], [8.0, 0.05, 3.2], 5.3, label="about a third of its length", decimals=1, out="block"),
          tag("waxy+0.3", at("x", "spermaceti"), "Waxy oil", "the spermaceti organ", "ne", out="Some"),
          tag("tissue+0.3", at("x", "junk"), "Oil and tissue", "the junk", "se", out="Some"),
          tag("front", at("x", "skull"), "The skull", None, "nw", out="Some")]),
    # a battering ram?
    shot(OPEN, [sw("m1", [(0, [-16, -8, 0]), (1, [-3.6, -8, 0])], beat=1.6), sw("m2", [(0, [16, -8, 0.4]), (1, [3.6, -8, 0.4])], beat=1.6)],
         cam((0, [0, -6, 26], [0, -8, 0], {"fov": 40}), (1, [0, -6.5, 20], [0, -8, 0], {"fov": 40})),
         [line("ram", "A battering ram?", "battering ram"), tag("fight", at("m1", "head"), "Males fighting", "over females", "nw")], cut="Some scientists"),
    # still controversial
    shot(OPEN, [sw("w", [(0, [-2, -6.6, -3]), (1, [5, -7, -4])], heading=20)],
         follow("w", [7, 0.5, 6], [5, 0.3, 5], fov=34, point="forehead"),
         [line("controversial", "The idea is still controversial", "controversial")], cut="The idea"),
])

# ====================================================================================== 3. THE DEEP
d.P(3, [
    # pumps rigged; she begins to settle at the bow
    shot(SURF, [],
         cam((0, [-1, 6.2, 6], [1, 2.4, 0], {"fov": 44}), (1, [0, 6.0, 5.5], [1, 2.4, 0], {"fov": 44})),
         [chapter(3, "The deep"), tag("pumps", P_("essex", "pumps"), "The pumps", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, pumps=True, stoveAt=0.0, sink={"at": "sink", "d": 14, "pitch": 3, "settle": 0.8})]),
    # 500 metres downwind: thrashing, snapping its jaws
    shot(SURF, [essex_whale("w", [(0, [-4, -1.0, -1]), (1, [2, -1.0, 0])], heading=20, beat=2.4, amp=1.0, pose="swim")],
         cam((0, [16, 2.4, 22], [0, 0.5, 0], {"fov": 38}), (1, [13, 2.2, 19], [-2, 0.5, 0], {"fov": 38})),
         [tag("500", at("w", "head"), "About 500 m from the ship", "downwind", "ne")],
         props=[spray("t1", [-4, 0, -1], "thrashing", 1.6, 600), spray("t2", [3, 0, 1], "snapping", 1.4, 600)], cut="He looked"),
    # snapping its jaws: it looked like rage
    shot(SEA, [animal("spermWhaleGape", "g", 17.0, [(0, [6, -3.6, 0]), (1, [4, -3.4, 0.3])], pitch=6, beat=1.8, amp=0.8)],
         cam((0, [-2, -3.0, 13], [-3, -4.4, 0], {"fov": 40}), (1, [-3, -3.1, 11.5], [-3.5, -4.4, 0], {"fov": 40})),
         [tag("jaws", at("g", "teeth"), "Snapping its jaws", None, "ne", out="rage"), line("rage", "To Chase, it looked like rage", "rage")],
         props=[{"kind": "bubbles", "id": "bub", "on": {"actor": "g", "point": "jaw"}, "at": "jaws", "n": 120}], cut="snapping"),
])

d.P(3, [
    # flukes up: the dive
    shot(SURF, [sw("w", [{"u": 0, "p": [-6, -1.0, 0]}, {"u": 0.4, "p": [0, -1.2, 0]}, {"u": 0.7, "p": [2, -6, 0]}, {"u": 1, "p": [3, -20, 0]}], amp=0.4)],
         cam((0, [-26, 1.3, 12], [-2, 1.2, 0], {"fov": 34}), (1, [-24, 1.1, 11], [0, 1.0, 0], {"fov": 34})),
         [line("lives", "Where it normally lives", "normally lives")]),
    # most of its life far below
    shot(OPEN, [sw("w", [(0, [-8, -20, 0]), (1, [8, -38, 1])], pitch=-30)],
         cam((0, [-6, -16, 22], [0, -26, 0], {"fov": 40}), (1, [2, -24, 22], [4, -34, 0], {"fov": 40})),
         [line("below", "Most of its life, far below the surface", "far below")], cut="A sperm whale spends"),
    # dives to a kilometre, 45 minutes; the deepest past two kilometres
    shot(DEEP, [sw("w", [(0, [-10, -90, 0]), (1, [10, -110, 2])], pitch=-22)],
         cam((0, [-6, -84, 24], [0, -96, 0], {"fov": 40}), (1, [4, -96, 24], [6, -106, 0], {"fov": 40})),
         [{"type": "depth", "at": "dives", "max": 2500, "ticks": [0, 500, 1000, 1500, 2000, 2500], "x": 0.86, "y": 0.12, "h": 0.74,
           "marks": [{"v": 1000, "label": "About 1 km", "sub": "a usual hunting dive", "at": "kilometre"},
                     {"v": 2100, "label": "Past 2 km", "sub": "the deepest on record", "at": "two", "hot": True}]},
          {"type": "timer", "at": "45", "from": 0, "to": 2700, "d": 2.4, "label": "a dive lasts around", "x": 0.06, "y": 0.12, "align": "left"}],
         cut="Its hunting"),
])

d.P(2, [
    # completely dark: it finds its way with sound
    shot(ABYSS, [sw("w", [(0, [-10, -900, 0]), (1, [8, -902, 1])], shadow=0.6)],
         cam((0, [-2, -896, 22], [0, -900, 0], {"fov": 42}), (1, [3, -897, 20], [3, -900, 0], {"fov": 42})),
         [line("dark", "Completely dark", "dark")],
         props=[clicks("ck", "w", "nose", at="sound", every=0.7, dir=[1, 0, 0], spread=50)]),
    # the loudest clicks of any animal
    shot(DEEP, [sw("w", [(0, [-6, -300, 0]), (1, [4, -300.5, 0.5])]), sw("far", [(0, [70, -306, -60]), (1, [74, -306, -58])], lo=True, shadow=0.7)],
         cam((0, [-10, -296, 26], [8, -300, -10], {"fov": 48}), (1, [-8, -296, 24], [14, -301, -14], {"fov": 48})),
         [count("236", 236, suffix=" dB", kicker="the loudest of any animal", label="underwater", x=0.26, y=0.2, size=150),
          tag("tens", at("far", "head"), "Heard tens of km away", None, "ne")],
         props=[clicks("ck", "w", "nose", at="clicks", every=0.6)], cut="Its clicks"),
])

d.P(4, [
    # sixteen skeletons from museums
    shot(STUDIO, [sw(f"k{i}", pos=[[-9, -9, 9, 9, 0][i], 2.6, [-7, 6, -7, 6, -0.5][i]], heading=-8, pose="still", L=14 - 2 * (i == 4), model="spermWhaleBones",
                     xray={"at": 0, "d": 0.01}, parts={"skeleton": {"at": 0, "glow": 0.5}, "necrosis": {"at": "dead", "glow": 1.6} if i < 4 else {"at": 999}})
                  for i in range(5)],
         cam((0, [-6, 22, 30], [0, 1.5, 0], {"fov": 46}), (1, [4, 20, 27], [0, 1.5, 0], {"fov": 46})),
         [count("16", 16, kicker="skeletons from museums", x=0.22, y=0.18, size=150),
          tag("dead+0.4", at("k1", "necrosis"), "Dead bone", "in the larger, older whales", "ne")], cut="Researchers"),
    # only the calves looked normal
    shot(STUDIO, [sw("c", pos=[0, 2.4, 0], heading=-15, pose="still", L=4.6, model="spermWhaleBones", xray={"at": 0, "d": 0.01},
                     parts={"skeleton": {"at": 0, "glow": 0.5}, "necrosis": {"at": 999}})],
         cam((0, [1.5, 3.4, 8], [0, 2.4, 0], {"fov": 38}), (1, [2.5, 3.2, 7], [0, 2.4, 0], {"fov": 38})),
         [tag("calves", at("c", "spine"), "A calf", "normal bone", "ne")], cut="Only the calves"),
    # nitrogen bubbles: the bends
    shot(DEEP, [sw("w", [(0, [-6, -60, 0]), (1, [4, -48, 1])], pitch=26, model="spermWhaleBones", xray={"at": "nitrogen", "d": 1.0},
                   parts={"skeleton": {"at": "nitrogen", "glow": 0.5}, "necrosis": {"at": "bubbles", "glow": 1.6}})],
         cam((0, [-4, -56, 20], [0, -56, 0], {"fov": 40}), (1, [2, -48, 18], [3, -50, 0], {"fov": 40})),
         [line("bends", "Nitrogen bubbles: the bends", "bends")],
         props=[{"kind": "bubbles", "id": "bub", "on": {"actor": "w", "point": "spine"}, "at": "bubbles", "n": 160}], cut="The most likely"),
])

d.P(2, [
    # squid half a metre long, one to three kilograms
    shot(DEEP, [sw("w", [(0, [-16, -500, 0]), (1, [-4, -500.5, 0.5])]),
                *[squid(f"s{i}", [(0, [2 + 0.9 * i, -500 + 0.6 * (i % 3), -1 + 0.8 * (i % 2)]), (1, [4.5 + 0.9 * i, -499.7 + 0.6 * (i % 3), -0.6 + 0.8 * (i % 2)])], L=0.6) for i in range(8)]],
         cam((0, [3, -498.8, 6], [5, -499.8, 0], {"fov": 44}), (1, [5, -499, 5.5], [8, -499.8, 0], {"fov": 44})),
         [tag("half", at("s3", "mantle"), "Squid", "half a metre, 1–3 kg", "ne")]),
    # now and then, a giant squid
    shot(DARK, [gsquid("g", [(0, [6, -800, -6]), (1, [0, -799, -3])], shadow={"from": 1, "to": 0.15, "at": "meets", "d": 1.0}),
                 sw("w", [(0, [-30, -801, 4]), (1, [-16, -800, 2])], shadow=0.5)],
         cam((0, [4, -796, 12], [2, -800, -4], {"fov": 42}), (1, [2, -797, 10], [0, -800, -3], {"fov": 42})),
         [tag("giant", at("g", "mantle"), "Giant squid", None, "ne")], cut="Now and then"),
    # round scars like sucker marks
    shot(OPEN, [sw("s", [(0, [-1, -5.8, -0.6]), (1, [3, -6, -1])], model="spermWhaleScarred", heading=20)],
         follow("s", [8, 0.8, 7], [6, 0.6, 5], fov=32, point="scars"),
         [tag("scars", at("s", "scars"), "Round scars", "like sucker marks", "ne")], cut="some"),
])

d.P(3, [
    # 2004, off Japan
    mapshot(JAPAN_S, [place(OGASAWARA, "Japanese", "Ogasawara Islands", "Japan", "ne")],
            mcam((0, (140.5, 30), 160, 62, 0), (1, (141.5, 28.5), 120, 56, 4)),
            [stamp("2004", "2004", "the first photographs of a live giant squid")]),
    # a line with a camera and a small squid as bait
    shot(DARK, [squid("bait", pos=[0, -902.6, 0], heading=90, pitch=-80, pose="still")],
         cam((0, [2.0, -900.9, 4.8], [0, -901.3, 0], {"fov": 44}), (1, [1.6, -901.2, 4.3], [0, -901.6, 0], {"fov": 44})),
         [tag("camera", P_("cr", "camera"), "A camera on a line", None, "ne", out="bait"), tag("bait+0.2", at("bait", "mantle"), "A small squid", "as bait", "se"),
          {"type": "depth", "at": "900", "max": 1200, "ticks": [0, 300, 600, 900, 1200], "x": 0.86, "y": 0.12, "h": 0.72,
           "marks": [{"v": 900, "label": "900 m", "at": "900", "hot": True}]}],
         props=[{"kind": "camrig", "id": "cr", "pos": [0, -900, 0], "drop": 2.4, "firstAt": "camera", "every": 2.4}], cut="They lowered"),
    # a giant squid attacks the bait
    shot(DARK, [squid("bait", pos=[0, -902.6, 0], heading=90, pitch=-80, pose="still"),
                 gsquid("g", [(0, [9, -904.3, -5]), (1, [1.5, -902.8, -0.6])], heading=150)],
         cam((0, [5, -900.8, 11], [3, -902.8, -1.5], {"fov": 46}), (1, [4, -901.2, 9.5], [1.5, -902.7, -0.8], {"fov": 44})),
         [tag("giant", at("g", "eye"), "Giant squid", "900 metres down", "ne")],
         props=[{"kind": "camrig", "id": "cr", "pos": [0, -900, 0], "drop": 2.4, "firstAt": "attacked", "every": 1.6}], cut="a giant squid attacked"),
    # the whales had pointed the way
    shot(DEEP, [sw("s", [(0, [-14, -700, 0]), (1, [6, -701, 1])], model="spermWhaleScarred")],
         cam((0, [-6, -697, 18], [0, -700, 0], {"fov": 40}), (1, [2, -698, 16], [4, -700.5, 0], {"fov": 40})),
         [line("pointed", "The whales had pointed the way", "pointed")], cut="whales had"),
])

d.P(1, [
    # that is the animal that swam toward the Essex
    shot(SEA, [essex_whale("w", [(0, [40, -10, 3]), (1, [22, -3, 3])], pitch=12, amp=0.5)],
         cam((0, [48, -14, 18], [22, -2, 2], {"fov": 42}), (1, [40, -12, 16], [16, -1, 2], {"fov": 42})),
         [line("Essex", "The animal that swam toward the Essex", "Essex")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, foam=False)]),
    shot(OPEN, [sw("w", [(0, [-2, -5.7, -1.4]), (1, [4, -6, -2])], heading=20)],
         follow("w", [6, 1.2, 6], [5, 1.0, 4.5], fov=34, point="head"),
         [tag("brain", at("w", "head"), "The biggest brain", "of any animal alive", "ne")], cut="with the biggest"),
])

# ====================================================================================== 4. THE SECOND BLOW
d.P(2, [
    # across the bow
    shot(SURF, [essex_whale("w", [(0, [6, -0.6, 26]), (1, [30, -0.6, -14])], amp=0.4)],
         cam((0, [-12, 30, 34], [10, 0, 4], {"fov": 44}), (1, [-6, 28, 30], [14, 0, 2], {"fov": 44})),
         [chapter(4, "The second blow")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, pumps=True, stoveAt=0.0, sink={"at": 0, "d": 1, "pitch": 3, "settle": 0.8})]),
    # men at the pumps
    shot(SURF, [],
         cam((0, [-1.5, 6.0, 5.5], [1, 2.4, 0], {"fov": 44}), (1, [-0.5, 5.8, 5], [1, 2.4, 0], {"fov": 44})),
         [tag("kept", P_("essex", "pumps"), "Still at the pumps", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, pumps=True, stoveAt=0.0, sink={"at": 0, "d": 1, "pitch": 3.2, "settle": 0.9})], cut="Chase kept"),
])

d.P(2, [
    # 500 metres ahead, coming back
    shot(SURF, [essex_whale("w", [(0, [160, -0.7, 6]), (1, [128, -0.7, 6])], amp=0.6)],
         cam((0, [16, 5.0, 1.5], [160, 0, 6], {"fov": 9}), (1, [16, 5.0, 1.5], [130, 0, 6], {"fov": 9})),
         [tag("ahead", at("w", "head"), "500 m straight ahead", "coming back", "ne")],
         props=[spray("bw1", [140, 0, 6], "coming", 0.8, 300), blow("w", "seen")]),
    # twice its usual speed, head half out of the water
    shot(SURF, [essex_whale("w", [(0, [80, -0.55, 6]), (1, [36, -0.55, 6])], pitch=5, beat=2.0, amp=0.8)],
         [{"u": 0, "pos": [10, 1.6, 12], "rel": "w", "look": "w", "fov": 36, "point": "head"}, {"u": 1, "pos": [6, 1.3, 11], "rel": "w", "look": "w", "fov": 36, "point": "head"}],
         [count("twice", 2, suffix="×", kicker="its usual speed", label="by Chase's judgment", x=0.24, y=0.2, size=140),
          tag("half", at("w", "forehead"), "Head half out of the water", None, "ne")],
         props=[spray("bow1", [70, 0, 6], "judgment", 0.7, 300), spray("bow2", [52, 0, 6], "half", 0.8, 300)], cut="By Chase's"),
])

d.P(2, [
    # hard up!
    shot(SURF, [],
         cam((0, [-16.5, 4.6, 1.2], [20, 2.5, 0], {"fov": 50}), (1, [-15.8, 4.5, 0.9], [20, 2.5, 0], {"fov": 50})),
         [tag("helm", P_("essex", "helm"), "Hard up!", "the helm", "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6, stoveAt=0.0, sink={"at": 0, "d": 1, "pitch": 3.4, "settle": 1.0},
                      turns=[{"at": "hard", "by": 10, "d": 6}])]),
    # the second blow: the bow stove in
    shot(SURF, [essex_whale("w", [{"u": 0, "p": [36, -0.6, 1]}, {"at": "hit", "p": [16.2, -0.6, 0.5]}, {"u": 1, "p": [13, -4.5, -0.5]}], pitch=4)],
         cam((0, [34, 2.6, 22], [12, 1.8, 0], {"fov": 38}), (1, [31, 2.4, 20], [12, 1.6, 0], {"fov": 38})),
         [tag("bow", P_("essex", "bow"), "The bow stove in", None, "ne")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=10, hits=[{"at": "hit", "power": 1.5}], stoveAt="stove",
                      sink={"at": "stove", "d": 16, "pitch": 7, "settle": 2.0}), spray("impact2", [15, 0, 1], "hit", 1.6, 600)],
         shake=2.6, cut="The ship had"),
])

d.P(2, [
    # under the ship once more
    shot(SEA, [essex_whale("w", [(0, [14, -7, 6]), (1, [-10, -9, -6])], amp=0.6)],
         cam((0, [8, -16, 18], [2, -5, 0], {"fov": 46}), (1, [2, -16, 16], [-4, -6, 0], {"fov": 46})),
         [line("downwind", "Away downwind", "downwind")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=10, stoveAt=0.0, sink={"at": 0, "d": 1, "pitch": 7, "settle": 2.0}, foam=False)]),
    # never seen again
    shot(SURF, [essex_whale("w", [(0, [-60, W_Y, -50]), (1, [-110, W_Y, -80])], amp=0.4)],
         cam((0, [30, 5, 34], [-40, 2, -30], {"fov": 34}), (1, [28, 4.6, 32], [-55, 1.5, -40], {"fov": 34})),
         [line("never", "Never seen again", "Never")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=10, stoveAt=0.0, sink={"at": 0, "d": 1, "pitch": 8, "settle": 2.4}), blow("w", "crew")],
         cut="The crew never"),
])

d.P(3, [
    # save yourselves: what they saved
    shot(SURF, [],
         cam((0, [-8, 7, 12], [2, 2.5, 0], {"fov": 44}), (1, [-6, 6.5, 10], [2, 2.5, 0], {"fov": 44})),
         [dim("steward", 0.3),
          {"type": "rows", "at": "steward", "title": "Saved from the ship", "side": "left", "y": 0.2, "w": 660,
           "rows": [{"k": "Quadrants", "v": "2", "at": "quadrants"}, {"k": "Navigation books", "v": "2", "at": "books"},
                    {"k": "Compasses", "v": "2", "at": "compasses", "hot": True}]}],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=10, stoveAt=0.0, sink={"at": 0, "d": 14, "pitch": 9, "settle": 3.0})]),
    # the Essex capsizes
    shot(SURF, [],
         cam((0, [24, 6, 52], [0, 1, 0], {"fov": 36}), (1, [20, 5, 48], [0, 0.5, 0], {"fov": 36})),
         [line("capsized", "The Essex capsized", "capsized")],
         props=[essex(sails="furled", boats=0, heading=10, stoveAt=0.0, sink={"at": 0, "d": 1, "pitch": 9, "settle": 3.0},
                      capsize={"at": "capsized", "d": 5, "side": -1}),
                wboat("b2", (12, 0, 22), 160, holeAt=0.0, holeSide=1, jacketsAt=0.0, rowing=False, oars=True, seed=2)], cut="Soon"),
])

d.P(4, [
    # the captain's boat comes back
    shot(SURF, [],
         cam((0, [36, 3, 30], [10, 1, 10], {"fov": 38}), (1, [30, 2.6, 26], [6, 1, 8], {"fov": 38})),
         [tag("captain", P_("b1", "officer"), "The captain's boat", None, "ne")],
         props=[essex(sails="furled", boats=0, heading=10, capsize={"at": 0, "d": 0.5, "side": -1}),
                wboat("b1", path=[{"u": 0, "p": [60, 0, 26]}, {"u": 1, "p": [34, 0, 18]}], stroke=0.6, seed=1)]),
    # Captain George Pollard, pale and silent
    shot(SURF, [],
         cam((0, [4, 2.6, 6], [-2.5, 1.3, 0], {"fov": 38}), (1, [3, 2.4, 5], [-3, 1.3, 0], {"fov": 38})),
         [tag("Pollard", P_("b1", "officer"), "Captain George Pollard", "pale, without a word", "ne")],
         props=[wboat("b1", (0, 0, 0), 0, rowing=False, oars=True, seed=1)], cut="Captain George"),
    # what is the matter?
    shot(SURF, [],
         cam((0, [16, 6, 24], [2, 0.5, 0], {"fov": 40}), (1, [13, 5.4, 21], [2, 0.5, 0], {"fov": 40})),
         [line("stove", "A whale had stove in the ship", "whale")],
         props=[essex(sails="furled", boats=0, heading=10, pos=[-30, 0, -26], capsize={"at": 0, "d": 0.5, "side": -1}),
                wboat("b1", (0, 0, 0), -20, rowing=False, oars=True, seed=1),
                wboat("b2", (2.5, 0, 3.4), -10, holeAt=0.0, holeSide=1, jacketsAt=0.0, rowing=False, oars=True, seed=2)], cut="Then he asked"),
])

# ====================================================================================== 5. WHY DID IT DO IT?
TWO_BOOKS = [{"kind": "plinth", "id": "p1", "pos": [-0.32, 0, 0], "width": 0.5}, {"kind": "plinth", "id": "p2", "pos": [0.32, 0, 0], "width": 0.5},
             {"kind": "book", "id": "chase", "pos": [-0.32, 1.06, 0], "title": "NARRATIVE|OF THE MOST|EXTRAORDINARY|AND DISTRESSING|SHIPWRECK|OF THE|WHALE-SHIP|ESSEX", "titleSize": 34,
              "author": "Owen Chase", "year": 1821, "cover": "#3b2a1f", "heading": 12, "showAt": "wrote"},
             {"kind": "book", "id": "moby", "pos": [0.32, 1.06, 0], "title": "MOBY-DICK|or,|THE WHALE", "author": "Herman Melville", "year": 1851,
              "cover": "#23384a", "heading": -12, "showAt": "Melville"}]

d.P(3, [
    shot(OPEN, [sw("w", [(0, [-1, -6.8, -0.5]), (1, [3, -7, -1])], heading=20)],
         follow("w", [5, 0.6, 4.5], [4, 0.5, 3.6], fov=32, point="eye"),
         [chapter(5, "Why did it do it?"), title("Why", "Why?")]),
    shot(SURF, [essex_whale("w", [(0, [40, -0.8, 4]), (1, [26, -0.8, 4])], amp=0.5)],
         cam((0, [52, 0.8, 10], [20, 2.5, 2], {"fov": 34}), (1, [46, 0.7, 9], [16, 2.5, 2], {"fov": 34})),
         [line("purpose", "On purpose, Chase thought", "purpose")],
         props=[essex(sails="top", boats=1, deckBoat=True, heading=6)], cut="Chase thought"),
    shot(STUDIO, [],
         cam((0, [0, 1.42, 1.05], [0, 1.17, 0], {"fov": 36}), (1, [0.12, 1.38, 0.9], [0, 1.17, 0], {"fov": 36})),
         [note("wrote+0.4", P_("chase", "top"), "Owen Chase, 1821", dy=-70),
          note("Melville+0.4", P_("moby", "top"), "Herman Melville, 1851", dy=-70),
          line("grudge", "A book about a whale with a grudge", "grudge")], props=TWO_BOOKS, cut="Back in"),
])

d.P(3, [
    shot(STUDIO, [sw("x", pos=[0, 3, 0], heading=-20, pose="still", model="spermWhaleOrgans", xray={"at": 0.1, "d": 0.6},
                     parts={"spermaceti": {"at": 0.2}, "junk": {"at": 0.2}, "skeleton": {"at": 0.2}})],
         cam((0, [8, 4.6, 14], [3.5, 3, 0], {"fov": 36}), (1, [6, 4.4, 12], [4, 3, 0], {"fov": 36})),
         [line("settled", "Not settled", "settled")]),
    shot(OPEN, [sw("m1", [(0, [-15, -8, 0]), (1, [-3.8, -8, 0])], beat=1.6), sw("m2", [(0, [15, -8, 0.4]), (1, [3.8, -8, 0.4])], beat=1.6)],
         cam((0, [6, -7, 22], [0, -8, 0], {"fov": 40}), (1, [3, -7, 18], [0, -8, 0], {"fov": 40})),
         [line("idea", "The battering ram: one idea", "one idea")], cut="The battering"),
    shot(OPEN, family(4, -10, calves=2),
         cam((0, [0, -8, 26], [0, -9, 0], {"fov": 42}), (1, [3, -8, 24], [2, -9, 0], {"fov": 42})),
         [line("live", "How sperm whales live", "live")], cut="What they do"),
])

d.P(2, [
    mapshot(CARIBBEAN, [place(DOMINICA, "Dominica", "Dominica", "families followed by researchers", "ne")],
            mcam((0, (-62, 15.2), 160, 62, 0), (1, (-61.5, 15.3), 110, 54, 4)),
            [line("groups", "Females stay in family groups", "family groups")]),
    shot(OPEN, family(5, -10, calves=2, travel=8),
         cam((0, [-4, -8, 24], [0, -9, 0], {"fov": 42}), (1, [0, -8, 22], [2, -9, 0], {"fov": 42})),
         [tag("clan", at("f1", "head"), "A clan", "with its own dialect of clicks", "ne")],
         props=[clicks("c1", "f0", "nose", at="dialect", every=0.9), clicks("c2", "f2", "nose", at="clicks", every=1.1)], cut="each one"),
    shot(OPEN, [fem("a", pos=[-6, -8, 0], heading=0, lo=False, pose="still", bob=0.1), fem("b", pos=[6, -8, 0.4], heading=180, lo=False, pose="still", bob=0.1)],
         cam((0, [0, -7, 15], [0, -8, 0], {"fov": 42}), (1, [0, -7.2, 13], [0, -8, 0], {"fov": 42})),
         [{"type": "pulses", "at": "codas", "title": "Codas", "sub": "short patterns of clicks", "x": 0.5, "y": 0.6, "w": 760,
           "rows": [{"clicks": [0, 0.18, 0.36, 0.54, 0.9]}, {"clicks": [0, 0.34, 0.5, 0.66, 0.82], "at": "Morse"}]}],
         props=[clicks("c1", "a", "nose", at="codas", every=0.75, dir=[1, 0, 0], spread=40), clicks("c2", "b", "nose", at="Morse", every=0.75, dir=[1, 0, 0], spread=40)],
         cut="The clicks"),
])

d.P(2, [
    shot(OPEN, family(4, -10, calves=1, travel=6),
         cam((0, [2, -8, 22], [0, -9, 0], {"fov": 42}), (1, [-1, -8, 20], [0, -9, 0], {"fov": 42})),
         [dim("150", 0.36), count("150", 150, prefix="", suffix="+", kicker="codas known", x=0.5, y=0.16, size=150),
          {"type": "pulses", "at": "parts", "title": "Built from smaller parts", "x": 0.5, "y": 0.5, "w": 800, "titleSize": 44,
           "rows": [{"clicks": [0, 0.2, 0.4, 0.6, 1.0]}, {"clicks": [0, 0.2, 0.4, 0.6, 1.25]}, {"clicks": [0, 0.15, 0.3, 0.45, 1.0]}]}]),
    shot(OPEN, [fem("a", [(0, [-8, -7, 0]), (1, [4, -6.6, 0.5])], lo=False)],
         follow("a", [6, 1.0, 9], [4, 0.8, 7], fov=36),
         [line("saying", "What are they saying?", "saying")], cut="Nobody"),
])

# the script's video cue (killer whales attacking sperm whales): no free footage was found, so these are 3D
d.P(2, [
    shot(OPEN, [*family(4, -10, calves=1, travel=4), *[orca(f"o{i}", [(0, [-30 + 4 * i, -8 - 2 * (i % 2), -20]), (1, [-16 + 4 * i, -8.5 - 2 * (i % 2), -14])],
                                                            shadow={"from": 1, "to": 0.3, "at": "enemies", "d": 1.4}) for i in range(4)]],
         cam((0, [6, -7, 26], [-4, -9, -6], {"fov": 46}), (1, [4, -7.5, 24], [-6, -9, -8], {"fov": 46})),
         [line("enemies", "Sperm whales have enemies", "enemies")]),
    mapshot(CALIFORNIA, [place(CALIFORNIA_OFF, "130", "130 km off California", None, "nw")],
            mcam((0, (-121.5, 35), 160, 62, 0), (1, (-122, 34.8), 120, 56, 4)),
            [stamp("1997", "1997", "off California"),
          {"type": "rows", "at": "35", "title": "Four hours", "side": "right", "y": 0.18, "w": 560,
           "rows": [{"k": "Killer whales", "v": "about 35", "at": "35"}, {"k": "Sperm whales", "v": "9", "at": "nine", "hot": True},
                    {"k": "The attack lasted", "v": "4 hours", "at": "four"}]}], cut="In 1997"),
])

d.P(2, [
    shot(AIR, [*marguerite(9), *circling(12, 22, -1.0, turns=0.25)],
         cam((0, [0, 70, 2], [0, 0, 0], {"fov": 44}), (1, [4, 62, 2], [0, 0, 0], {"fov": 44})),
         [tag("circle", at("m0", "head"), "Heads together", "tails out", "ne")]),
    shot(OPEN, [*[fem(f"f{i}", pos=[-3 + 3 * i, -6 - 0.8 * (i % 2), -2 + 1.2 * i], heading=60 + 40 * i, pose="swim", beat=0.4) for i in range(3)],
                *[orca(f"o{i}", [(0, [-20 + 6 * i, -7 - (i % 2), -16 + 4 * i]), (1, [-8 + 6 * i, -6.6 - (i % 2), -8 + 4 * i])]) for i in range(4)]],
         cam((0, [6, -5, 22], [0, -7, 0], {"fov": 44}), (1, [3, -5.4, 20], [0, -7, 0], {"fov": 44})),
         [line("wounded", "One killed; the rest badly wounded", "wounded")], cut="One was"),
])

d.P(2, [
    shot(SURF, [sw(f"w{i}", [(0, [18 + 6 * i, W_Y, -6 - 7 * i]), (1, [38 + 6 * i, W_Y, -8 - 7 * i])], lo=True) for i in range(3)],
         cam((0, [-10, 4, 14], [16, 1, -8], {"fov": 40}), (1, [-6, 3.6, 12], [22, 1, -10], {"fov": 40})),
         [line("another", "A danger of another kind", "another kind")],
         props=[wboat("b1", path=[{"u": 0, "p": [0, 0, 0]}, {"u": 1, "p": [16, 0, -3]}], stroke=0.7, seed=1),
                wboat("b3", path=[{"u": 0, "p": [-4, 0, -12]}, {"u": 1, "p": [12, 0, -16]}], stroke=0.7, seed=5), blow("w0", "danger"), blow("w2", "Whalers")]),
    mapshot(None, [place((165.0, 40.0), "North", "North Pacific", "new hunting grounds", "ne")],
            mcam((0, (170, 30), 26, 30, 0), (1, (175, 38), 22, 38, 0)),
            [stamp("Logbooks", "Whalers' logbooks", "the North Pacific")], globe=True,
            zones=[{"at": "hunting", "lon": 150.0, "lat": 38.0, "km": 900, "color": "#FB9002"}, {"at": "grounds", "lon": -175.0, "lat": 45.0, "km": 900, "color": "#FB9002"}],
            cut="Logbooks"),
])

d.P(2, [
    shot(OPEN, [sw(f"w{i}", [(0, [-12 + 5 * i, -6 - 1.5 * (i % 2), -4 + 3 * i]), (1, [-2 + 5 * i, -5.6 - 1.5 * (i % 2), -3 + 3 * i])], lo=True) for i in range(3)],
         cam((0, [0, -4, 24], [0, -6, 0], {"fov": 42}), (1, [2, -4.4, 22], [2, -6, 0], {"fov": 42})),
         [dim("two", 0.38),
          {"type": "bars", "at": "share", "title": "Whales that crews could harpoon", "y": 0.18, "w": 1200, "max": 100,
           "bars": [{"label": "In new hunting grounds", "value": 100, "show": "100%", "at": "share"},
                    {"label": "Within two years", "value": 42, "show": "−58%", "at": "58", "hot": True}]}]),
    shot(SURF, [sw(f"w{i}", [(0, [6 + 5 * i, W_Y, -4 - 4 * i]), (1, [40 + 5 * i, W_Y, -10 - 4 * i])], lo=True, beat=1.6) for i in range(2)]
         + [essex_whale("t", [(0, [40, -0.8, 8]), (1, [12, -0.8, 4])])],
         cam((0, [-14, 5, 20], [12, 1, -2], {"fov": 42}), (1, [-10, 4.6, 18], [14, 1, -2], {"fov": 42})),
         [tag("fleeing", at("w0", "back"), "Fleeing upwind", None, "ne", out="attacking"), tag("attacking", at("t", "head"), "Or attacking the boats", None, "ne")],
         props=[wboat("b1", path=[{"u": 0, "p": [0, 0, 2]}, {"u": 1, "p": [6, 0, 1]}], stroke=0.7, seed=1)], cut="Whalers believed"),
])

# ====================================================================================== 6. THE BOATS AND THE COUNT
d.P(3, [
    shot(SURF_GREY, [],
         cam((0, [20, 7, 40], [-6, 2, 0], {"fov": 40}), (1, [16, 6, 36], [-8, 2, 0], {"fov": 40})),
         [chapter(6, "The boats and the count"), stamp("left", "Two days later", "leaving the wreck")],
         props=[essex(sails="furled", boats=0, heading=10, pos=[-34, 0, -30], capsize={"at": 0, "d": 0.5, "side": -1}, foam=False),
                wboat("b1", path=[{"u": 0, "p": [-10, 0, -6]}, {"u": 1, "p": [10, 0, 6]}], sail=True, cargo=True, crew=6, seed=1),
                wboat("b2", path=[{"u": 0, "p": [-16, 0, 2]}, {"u": 1, "p": [4, 0, 14]}], sail=True, cargo=True, crew=6, seed=2),
                wboat("b3", path=[{"u": 0, "p": [-20, 0, -14]}, {"u": 1, "p": [0, 0, -2]}], sail=True, cargo=True, crew=6, seed=5)]),
    shot(SURF_GREY, [],
         cam((0, [1.2, 4.4, 8.1], [-2.8, 0.5, 2.1], {"fov": 42}), (1, [0.85, 4.0, 7.5], [-3.15, 0.1, 1.5], {"fov": 42})),
         [dim("bread", 0.42),
          {"type": "rows", "at": "bread", "title": "In the boats", "side": "left", "y": 0.2, "w": 620,
           "rows": [{"k": "Hard bread", "v": "about 600 lb", "at": "600"}, {"k": "Water", "v": "casks", "at": "water"},
                    {"k": "A musket", "v": "1", "at": "musket"}, {"k": "Giant tortoises", "v": "from the Galapagos", "at": "tortoises", "hot": True}]},
          tag("tortoises+0.4", P_("b1", "tortoise"), "Giant tortoise", None, "se", len=170)],
         props=[wboat("b1", (0, 0, 0), 20, sail=True, cargo=True, crew=5, seed=1)], cut="They carried"),
    mapshot(S_PACIFIC, [place(WRECK, "chose", "The wreck", None, "ne"), place(MARQUESAS, "passed", "Marquesas", "nearer", "nw"),
                        place(SOCIETY, "nearer", "Society Islands", "nearer", "nw"), place(SOUTH_AMERICA, "South", "South America", None, "nw")],
            mcam((0, (-118, -12), 120, 56, 0), (1, (-108, -18), 130, 60, 0)),
            [count("2,000", 2000, kicker="nautical miles", label="toward South America", x=0.76, y=0.18, size=140)],
            routes=[{"at": "sail", "points": [list(WRECK), [-118, -14], [-110, -27], [-90, -34], list(SOUTH_AMERICA)], "d": 3.2, "color": "#FDE302", "arc": 0.02}],
            cut="The men chose"),
])

d.P(3, [
    shot(SURF_DUSK, [],
         cam((0, [-30, 6, 30], [0, 2, 0], {"fov": 34}), (1, [-24, 5, 26], [2, 2, 0], {"fov": 34})),
         [count("117", 117, kicker="days after the sinking", label="Captain Pollard's boat picked up", x=0.74, y=0.18, size=150)],
         props=[wboat("b1", path=[{"u": 0, "p": [-4, 0, 0]}, {"u": 1, "p": [6, 0, -2]}], sail=True, crew=3, seed=1)]),
    shot(SURF_DUSK, [],
         cam((0, [0, 30, 17], [0, 0, -9], {"fov": 40}), (1, [0, 26, 13], [0, 0, -9], {"fov": 40})),
         [dim("eight", 0.42), gfx("dots", "eight", n=20, cols=10, size=40, gap=18, x=0.5, y=0.27, title="8 of 20", sub="men who lived", titleSize=82,
                                  lit=[{"at": "eight", "to": 8, "d": 1.4}])],
         props=[wboat("b1", (0, 0, 0), 40, sail=True, crew=3, seed=1)], cut="Only eight"),
    sketch_shot([stamp("1876", "1876", "Thomas Nickerson's own account"), tag("drew", SK_WHALE, "His drawing", "the whale hitting the ship", "nw")],
                shot(SURF, [essex_whale("w", ramming("drew", start_x=30))],
                     cam((0, [30, 3, 28], [10, 3, 0], {"fov": 38}), (1, [26, 2.6, 25], [8, 3, 0], {"fov": 38})),
                     [stamp("1876", "1876", "Thomas Nickerson's own account")], props=[essex(hits=[{"at": "drew"}])])) | {"cut": "Cabin boy"},
])

d.P(2, [
    shot(DEEP, [sw("w", [(0, [-12, -40, 0]), (1, [6, -41, 1])], shadow=0.35)],
         cam((0, [-4, -36, 20], [0, -40, 0], {"fov": 40}), (1, [2, -37, 18], [3, -40.5, 0], {"fov": 40})),
         [line("price", "A far higher price", "higher price")]),
    shot(AIR, [sw(f"w{i}", [(0, [-30 + 12 * (i % 6), -1.2, -18 + 12 * (i // 6)]), (1, [-26 + 12 * (i % 6), -1.2, -17 + 12 * (i // 6)])], lo=True, L=13) for i in range(12)],
         cam((0, [0, 80, 2], [0, 0, 0], {"fov": 44}), (1, [0, 70, 2], [0, 0, 0], {"fov": 44})),
         [dim("estimate", 0.45), count("300,000", 300000, kicker="killed by whalers", label="in the 1700s and 1800s", x=0.5, y=0.34, size=170)], cut="Historians"),
])

d.P(2, [
    shot(AIR, [sw(f"w{i}", [(0, [-30 + 12 * (i % 6), -1.2, -18 + 12 * (i // 6)]), (1, [-26 + 12 * (i % 6), -1.2, -17 + 12 * (i // 6)])], lo=True, L=13) for i in range(12)],
         cam((0, [0, 70, 2], [0, 0, 0], {"fov": 44}), (1, [0, 60, 2], [0, 0, 0], {"fov": 44})),
         [dim(0.0, 0.5),
          {"type": "bars", "at": "count", "title": "Sperm whales killed by whalers", "y": 0.22, "w": 1300, "max": 800000,
           "bars": [{"label": "1700s and 1800s", "value": 300000, "show": "about 300,000", "at": "count"},
                    {"label": "The twentieth century", "value": 761000, "show": "about 761,000", "at": "761,000", "hot": True}]}]),
    shot(OPEN, [fem("m", [(0, [-8, -7, 0]), (1, [4, -6.6, 0.5])], lo=False), calf("c", [(0, [-6, -8.6, 2.2]), (1, [6, -8.2, 2.6])])],
         cam((0, [0, -5, 18], [0, -7, 0], {"fov": 42}), (1, [2, -5.4, 16], [2, -7, 0], {"fov": 42})),
         [stamp("Vulnerable", "Vulnerable", "to extinction: the IUCN Red List")], cut="Today"),
])

# ====================================================================================== 7. THE ANSWER
d.P(2, [
    shot(ABYSS, [sw("w", [(0, [-10, -1000, 0]), (1, [8, -1001, 1])], shadow=0.5)],
         cam((0, [-2, -996, 22], [0, -1000, 0], {"fov": 42}), (1, [3, -997, 20], [3, -1000, 0], {"fov": 42})),
         [chapter(7, "The answer"), line("loudest", "The loudest sound of any animal", "loudest")],
         props=[clicks("ck", "w", "nose", at="loudest", every=0.7, dir=[1, 0, 0], spread=50)]),
    shot(SURF, [sw("w", [(0, [6, -1.4, -5]), (1, [-2, -1.7, -9])], beat=2.6, amp=1.1)],
         cam((0, [4, 2.2, 8], [0, 0.4, -1], {"fov": 42}), (1, [3, 2.0, 7], [0, 0.3, -1], {"fov": 42})),
         [line("smash", "Once harpooned: a whaleboat smashed", "smash")],
         props=[wboat("b", heading=10, holeAt="smash", holeSide=1, harpoon=True, throwAt=0.0, target=[6, -0.5, -5], rowing=False, oars=True, seed=4),
                spray("tail", [-1, 0, -7], "smash", 1.8)], shake=2.5, cut="Once harpooned"),
])

# the script's image cue (the 1851 engraving of the Ann Alexander) is not in the free libraries: 3D
d.P(3, [
    shot(SURF_GREY, [sw("w", [{"u": 0, "p": [40, -0.7, 4]}, {"at": "rammed", "p": [12.6, -0.7, 3.8]}, {"u": 1, "p": [9, -4, 2]}])],
         cam((0, [28, 3.4, 30], [8, 3, 0], {"fov": 38}), (1, [25, 3.2, 27], [8, 3, 0], {"fov": 38})),
         [gfx("versus", "Essex", y=0.8, size=96, left={"title": "1820", "value": "Essex"}, right={"title": "1851", "value": "Ann Alexander", "hot": True, "at": "Ann"})],
         props=[{"kind": "whaleship", "id": "ship", "pos": [0, 0, 0], "heading": 0, "impactSide": 1, "sails": "top", "hits": [{"at": "rammed"}], "stoveAt": "sunk"},
                spray("imp", [12, 0, 6], "rammed", 1.2)], shake=1.5),
    mapshot(E_PACIFIC, [place(ANN_ALEXANDER, "1851", "Ann Alexander", "1851", "ne"), place(WRECK, "same", "Essex", "1820", "nw"),
                        place(GALAPAGOS, "same", "Galapagos", None, "ne")],
            mcam((0, (-104, -2), 160, 62, 0), (1, (-106, -2.5), 130, 58, 4)),
            [line("same", "The same part of the Pacific", "same part")], cut="The Ann Alexander went"),
    shot(SURF, [sw("w", [(0, [10, -0.95, -4]), (1, [17, -0.9, -4.2])], amp=0.3)],
         cam((0, [-6, 3.2, 9], [7, 0.4, -2], {"fov": 42}), (1, [-4, 3.0, 8], [9, 0.4, -2.4], {"fov": 42})),
         [line("hunting", "Both ships were hunting whales", "hunting")],
         props=[wboat("b1", path=[{"u": 0, "p": [0, 0, 0]}, {"u": 1, "p": [7, 0, 0.3]}], harpoon=True, throwAt="happened", target=[13, -0.2, -3.6], stroke=0.6, seed=3)],
         cut="ships were"),
])

d.P(2, [
    shot(SEA, resting(6),
         cam((0, [0, -6, 26], [0, -6, 0], {"fov": 44}), (1, [3, -5.6, 22], [0, -6, 0], {"fov": 44})),
         [line("quieter", "A quieter picture", "quieter")]),
    shot(SEA, resting(6),
         cam((0, [-6, -3.5, 14], [0, -5, 0], {"fov": 40}), (1, [-3, -3.4, 12], [0, -5, 0], {"fov": 40})),
         [tag("upright", at("r1", "head"), "Resting upright", "heads just under the surface", "ne"),
          {"type": "timer", "at": "ten", "from": 600, "to": 900, "d": 2.2, "label": "at a time", "x": 0.92, "y": 0.12}], cut="Sperm whales rest"),
])

d.P(2, [
    shot(SURF_CALM, resting(6, cx=2, top=-0.15),
         cam((0, [14, 7, 22], [0, 0, 0], {"fov": 40}), (1, [11, 6, 19], [0, 0, 0], {"fov": 40})),
         [tag("touched", P_("rb", "bow"), "The boat touched one", None, "ne")],
         props=[{"kind": "boat", "id": "rb", "pos": [-3, 0, -1], "heading": 20, "length": 9, "crew": 3}]),
    shot(SURF_CALM, [fem(f"r{i}", pos=[-8 + 6 * (i % 3), -1.2, -6 + 6 * (i // 3)], heading=30 * i, pose="still", bob=0.35) for i in range(6)],
         cam((0, [16, 8, 24], [0, 0, 0], {"fov": 40}), (1, [13, 7, 21], [0, 0, 0], {"fov": 40})),
         [{"type": "timer", "at": "fifteen", "from": 0, "to": 900, "d": 2.2, "label": "back at the surface within", "x": 0.92, "y": 0.12}],
         props=[blow("r0", "bobbing"), blow("r4", "surface")], cut="They moved"),
])

d.P(2, [
    shot(SURF, [],
         cam((0, [40, 5, 46], [0, 1.5, 0], {"fov": 36}), (1, [34, 4, 42], [0, 1, 0], {"fov": 36})),
         [line("one", "One whale, one ship", "one ship"),
          {"type": "timer", "at": "sank", "from": 0, "to": 590, "d": 1.8, "label": "in less than", "x": 0.92, "y": 0.12}],
         props=[essex(sails="top", stoveAt=0.0, sink={"at": 0, "d": 14, "pitch": 9, "settle": 3.4})]),
    shot(OPEN, [sw("w", [(0, [-6, -8, 0]), (1, [16, -9.5, -5])])],
         cam((0, [-2, -7, 18], [0, -8, 0], {"fov": 40}), (1, [0, -7.4, 21], [7, -8.8, -2], {"fov": 40})),
         [count("killed", 1000000, suffix="+", kicker="sperm whales killed", label="by people", x=0.5, y=0.2, size=150)], cut="People"),
])

# ------------------------------------------------------------------------------------------ thumbnail
# A real sperm whale seen from the air (NOAA, public domain), cut out in black and white so it sits naturally on black;
# a question in two or three huge words, one of them in colour.
_T = "thumbnail/"
_WHALE = {"file": _T + "sperm-whale.png", "rim": 0}
_LAYOUTS = {
    "ship-killer": {"headline": "SHIP|KILLER?", "accent": "KILLER", "text": {"at": "left", "width": 0.47, "y": 0.29},
                    "images": [{**_WHALE, "x": 0.6, "y": 0.63, "w": 0.8}]},
    "why-ram-ships": {"headline": "WHY RAM|SHIPS?", "accent": "RAM", "text": {"at": "left", "width": 0.5, "y": 0.28},
                      "images": [{**_WHALE, "x": 0.6, "y": 0.64, "w": 0.8}]},
    "pure-rage": {"headline": "PURE|RAGE?", "accent": "RAGE", "text": {"at": "left", "width": 0.42, "y": 0.29},
                  "images": [{**_WHALE, "x": 0.6, "y": 0.63, "w": 0.8}]},
}
THUMBNAIL = {
    "text": "SHIP KILLER?",
    "use": "ship-killer-red",
    "designs": {f"{name}-{scheme}": {"look": "noir", "scheme": scheme, "dust": False, **layout}
                for name, layout in _LAYOUTS.items() for scheme in ("red", "brand")},
    "credits": [
        "Sperm whale from the air: Tim Cole, NMFS/NOAA (public domain), cut out and shown in black and white — "
        "https://commons.wikimedia.org/wiki/File:Sperm_whale_Tim_Cole_NMFS_crop.jpg",
    ],
}

d.write(
    thumbnail=THUMBNAIL,
    description=(
        "On a November morning in 1820 a sperm whale struck the whaleship Essex twice. By the first mate's own guess she "
        "went under about ten minutes after the first blow, more than 1,500 nautical miles west of the Galapagos. This "
        "documentary follows that morning through his account, and asks what scientists have learned about the animal "
        "since: the deepest dives and the "
        "loudest clicks of any animal, the giant squid, the family clans of Dominica and their codas, killer whales, the "
        "whalers who killed more than a million sperm whales, and the whales that sleep hanging upright in the sea.\n\n"
        "The animals and ships in this video are 3D models built for it; the drawing of the whale striking the Essex is "
        "Thomas Nickerson's own."
    ),
    tags=["sperm whale", "Physeter macrocephalus", "Essex", "whaleship Essex", "Moby-Dick", "whales", "giant squid",
          "ocean documentary", "animal documentary", "Beast Atlas"],
    # the narrator's tone for this story: the owner heard the opening in four tones and chose this one (quiet suspense)
    # every passage matched to the opening passage, the voice the owner chose for the whole narration (voices/ryan-opening)
    settings={"padding": 0.55, "voice": {"delivery": "told", "match": "ryan-opening",
                                         "instruct": "A gripping true-story documentary narrator: a low, serious voice with quiet suspense and tension. Steady, flowing and natural, at a brisk storytelling pace. Never stretch a word and never pause in the middle of a sentence."}},
)
