"""Director's notes for "False Killer Whales Are Way More Terrifying Than You Think" -> script.yaml.

Built from this script alone: the narration is script.txt word for word, and each passage gets the pictures its
sentences call for. Live 3D shots (`Shot3D`) wherever there is no free footage; the two IMAGE cues (the swordfish
photo, the scarred fin photo) are written as photo shots with a 3D fallback, so the picture is used if `ytauto
broll` finds a free-for-commercial-use one and the 3D shot stands in if it does not. The four VIDEO cues are
directed in 3D for the same reason: if a free clip is found it covers that paragraph, otherwise the 3D shot does.

Only the animals of this story are in it: false killer whales, bottlenose dolphins, a humpback calf and its mother,
a family of sperm whales, tuna, mahi-mahi, a swordfish, salmon, squid and small fish, and the diver.

NEW 3D MODELS NEEDED (Phase 4, section 7 of the playbook): no model exists yet for the humpback whale, the
bottlenose dolphin, the yellowfin tuna, the swordfish, the mahi-mahi or the salmon. They are named here as
"humpback", "bottlenose", "yellowfin", "swordfish", "mahiMahi" and "salmon": each needs a builder in
blender/sealife.py, named points in blender/export_glb.py and an entry in ytauto/stage3d.py MODELS before this
direct.py can render. The false killer whale ("falseKiller"), sperm whale ("spermWhale"), squid and mackerel
models already exist. The diver is shown with the engine's `person` prop: upright, treading water at the surface
and on the boat; the Kona encounter itself is filmed from the diver's point of view, so no swimming figure is
needed. A prone swimmer pose for the `person` prop would be a useful engine addition.

SCRIPT NOTE (Phase 1): the docx line "3D footage for the meeting. The B-roll cue below covers the Costa Rica
line only." would have been read aloud by the toolkit, so in script.txt it is written as a "Note:" direction
with the same words. Nothing in the narration was changed.

    python projects/false-killer-whales-terrifying/direct.py        # rewrites script.yaml beside it
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ytauto.direct3d import (GLOBE, MAP, Direction, animal, at, cam, chapter, count, follow, geo, line, mcam,  # noqa: E402
                             note, pin, school, shot, stamp, tag, tape, title)

d = Direction(__file__)


# ------------------------------------------------------------------------------------------ the animals
def fkw(i, L=5.6, path=None, **kw):
    """A false killer whale (6 m in a big male)."""
    return animal("falseKiller", i, L, path, **kw)


def fkw_lo(i, L=5.6, path=None, **kw):
    """A false killer whale in a wide shot (same model; a Lo variant can be added, as for the pygmy killer)."""
    return animal("falseKiller", i, L, path, **kw)


def sperm(i, L=16.0, path=None, **kw):
    """A sperm whale, the largest toothed hunter alive."""
    return animal("spermWhale", i, L, path, **kw)


def sperm_female(i, L=11.0, path=None, **kw):
    return animal("spermWhaleFemale", i, L, path, **kw)


def hump(i, L=14.0, path=None, **kw):
    """A humpback whale. NEW MODEL: build "humpback" before rendering (see the header note)."""
    return animal("humpback", i, L, path, **kw)


def bottlenose(i, L=3.0, path=None, **kw):
    """A bottlenose dolphin. NEW MODEL: build "bottlenose" before rendering."""
    return animal("bottlenose", i, L, path, **kw)


def tuna(i, L=1.8, path=None, **kw):
    """A yellowfin tuna. NEW MODEL: build "yellowfin" before rendering."""
    return animal("yellowfin", i, L, path, **kw)


def sword(i, L=3.0, path=None, **kw):
    """A broadbill swordfish, about three metres. NEW MODEL: build "swordfish" before rendering."""
    return animal("swordfish", i, L, path, **kw)


def mahi(i, L=1.2, path=None, **kw):
    """A mahi-mahi. NEW MODEL: build "mahiMahi" before rendering."""
    return animal("mahiMahi", i, L, path, **kw)


def salmon(i, L=0.8, path=None, **kw):
    """A salmon. NEW MODEL: build "salmon" before rendering."""
    return animal("salmon", i, L, path, **kw)


def squid(i, L=0.45, path=None, **kw):
    return animal("squid", i, L, path, **kw)


def small_fish(i, L=0.35, path=None, **kw):
    """Small unnamed fish at a distance (the mackerel model, used only as distant small fish)."""
    return animal("mackerel", i, L, path, **kw)


def pod(n, y, prefix="p", length=5.6, **kw):
    """n false killer whales cruising through the picture, spread through its depth."""
    return school(lambda i, L, path, **k: fkw(i, L, path, **k), n, y, length=length, prefix=prefix, **kw)


# ------------------------------------------------------------------------------------------ things and people
def boat(i="boat", pos=(0, 0, 0), heading=0, length=9.0, **kw):
    return {"kind": "boat", "id": i, "pos": list(pos), "heading": heading, "length": length, **kw}


def person(i, pos, heading, pose="stand", **kw):
    return {"kind": "person", "id": i, "pos": list(pos), "heading": heading, "pose": pose, **kw}


def P_(name, point=None):
    """A thing in the shot as an anchor for graphics."""
    return {"prop": name, **({"point": point} if point else {})}


def gfx(kind, when, **kw):
    return {"type": kind, "at": when, **kw}


def dim(when=0.0, to=0.32):
    return {"type": "dim", "at": when, "to": to}


# ------------------------------------------------------------------------------------------ places
SUN = [0.3, 0.62, 0.72]                 # the sun behind the camera, so subjects are lit, not silhouettes
SURF = {"kind": "surface", "sky": "day", "swell": 0.3, "sun": SUN}
SURF_DUSK = {"kind": "surface", "sky": "dusk", "swell": 0.3, "sun": [-0.6, 0.3, 0.5]}
OPEN = {"kind": "sea", "depth": 0.3}
BLUE = {"kind": "sea", "depth": 0.18}
DEEP = {"kind": "sea", "depth": 0.7}
NIGHT = {"kind": "sea", "depth": 0.55, "water": "night"}
AIR = {"kind": "aerial", "water": "blue"}
STUDIO = {"kind": "studio"}
SAND = {"kind": "beach", "sky": "overcast", "sun": [0.4, 0.7, 0.6]}
OLD = {"grade": "archive"}

# [longitude, latitude]
LANAI, KONA = (-156.93, 20.83), (-156.05, 19.62)
HAWAII_BOX = [[-160.4, 18.6], [-154.6, 22.4]]
GALAPAGOS, E_PACIFIC = (-90.5, -0.7), (-108.0, 10.0)
GALAPAGOS_BOX = [[-92.5, -2.5], [-88.5, 1.5]]
ARTHUR_RIVER = (144.65, -41.05)
TASMANIA_BOX = [[143.5, -42.5], [146.5, -40.0]]
COCO_BEACH = (-85.70, 10.55)
BRITISH_COLUMBIA = (-125.5, 49.0)

# the two IMAGE cues: real photos if `ytauto broll` finds a free-for-commercial-use one, else the 3D fallback
SWORDFISH_PHOTO = {"photo": "assets/false-killer-whales-swordfish.jpg", "focus": [0.5, 0.5], "zoom": [1.0, 1.08], "pan": 1}
SWORDFISH_PHOTO_CLOSE = {"photo": "assets/false-killer-whales-swordfish.jpg", "focus": [0.65, 0.45], "zoom": [1.08, 1.25], "pan": -1}
FIN_PHOTO = {"photo": "assets/false-killer-whale-fin.jpg", "focus": [0.5, 0.4], "zoom": [1.05, 1.3], "pan": -1}


# ====================================================================================== SCENE 1: HOOK
d.P(3, [
    # seen from a boat: a false killer whale at the surface beside bottlenose dolphins
    shot(SURF, [fkw("w", 5.6, [(0, [-9, -0.7, -3]), (1, [7, -0.7, -2])]),
                bottlenose("b1", 3.0, [(0, [-6, -0.6, 1.5]), (1, [9, -0.6, 2])]),
                bottlenose("b2", 2.8, [(0, [-11, -0.8, -6]), (1, [4, -0.8, -5])])],
         cam((0, [-8, 1.6, 8], [-2, 0, -3], {"fov": 38}), (1, [-4, 1.5, 7], [1, 0, -2.5], {"fov": 38})),
         [tag("boat", P_("boat"), "Research boat", "off Hawaii", "ne"),
          tag("bottlenose", at("b1", "head"), "Bottlenose dolphins", "swim beside them for years", "ne")],
         props=[boat(pos=(5, 0, -11), heading=200, crew=2)]),
    # observers at sea have written down what it attacks: the whale turns toward the boat
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])])],
         follow("w", [-2.0, 0.6, 6.5], [2.0, 0.4, 6.0]),
         [line("attacking", "Observers have written down what it attacks", "attacking")],
         cut="attacking"),
])
d.P(3, [
    # the record, read from the top: fish, then a dolphin, then a humpback calf, then the largest toothed hunter
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])]),
                tuna("t1", 1.8, [(0, [-4, -2.5, 3]), (1, [6, -2.5, 3])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-4, -2.2, 7], [2, -3, 0], {"fov": 40})),
         [{"type": "rows", "at": "record", "title": "The record, so far", "side": "right", "y": 0.16, "w": 620,
           "rows": [{"k": "First", "v": "fish"}, {"k": "Then", "v": "a full-grown dolphin"},
                    {"k": "Then", "v": "a humpback calf"}, {"k": "Then", "v": "the largest toothed hunter"}]}],
         cut="fish"),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])]),
                bottlenose("d1", 3.0, [(0, [-2, -2.8, 2]), (1, [2, -2.8, 2])])],
         cam((0, [-6, -2.0, 8], [0, -3, 0], {"fov": 36}), (1, [-3, -2.0, 7], [0, -3, 0], {"fov": 36})),
         [line("dolphin", "Further down, it holds a full-grown dolphin", "full-grown dolphin")],
         cut="dolphin"),
    shot(OPEN, [hump("c", 4.0, [(0, [-10, -3.5, -2]), (1, [8, -3.5, -2])]),
                hump("m", 14.0, [(0, [-13, -4, -7]), (1, [5, -4, -7])])],
         cam((0, [-8, -2.6, 9], [-1, -3.5, -3], {"fov": 42}), (1, [-4, -2.6, 8], [1, -3.5, -3], {"fov": 42})),
         [line("calf", "And the calf of a humpback whale", "humpback whale")],
         cut="calf"),
    shot(DEEP, [sperm("s", 16.0, [(0, [-14, -6, -4]), (1, [12, -6, -4])])],
         cam((0, [-10, -4.5, 10], [0, -6, -4], {"fov": 40}), (1, [-6, -4.5, 9], [2, -6, -4], {"fov": 40})),
         [tag("hunter", at("s", "head"), "The largest toothed hunter", "on Earth", "ne")],
         cut="hunter"),
])
d.P(2, [
    # one day off Hawaii: a man slips into the water beside a whole pack of them
    shot(SURF, pod(6, -0.8, prefix="g"),
         cam((0, [-10, 2.0, 9], [0, 0, -2], {"fov": 40}), (1, [-6, 1.8, 8], [1, 0, -2], {"fov": 40})),
         [tag("Hawaii", P_("boat"), "Off Hawaii", "one day", "ne")],
         props=[boat(pos=(6, 0, -12), heading=190, crew=2)]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-12, -3, -2]), (1, [10, -3, -2])]),
                fkw("w2", 5.2, [(0, [-10, -5, -6]), (1, [12, -5, -6])])],
         cam((0, [-8, -2.4, 8], [0, -3.5, -3], {"fov": 40}), (1, [-4, -2.4, 7], [1, -3.5, -3], {"fov": 40})),
         [dim("final", 0.32), title("final", ["The final entry"], size=150)],
         cut="final"),
])


# ====================================================================================== SCENE 2: THE FIRST ENTRY
d.P(3, [
    # B-roll IMAGE: the real photo of two false killer whales holding a swordfish off Lanai, July 2024;
    # the 3D fallback shows the same moment, whales and swordfish, if no free photo is found
    shot(SURF, [fkw("w1", 5.6, [(0, [-8, -0.7, -2]), (1, [6, -0.7, -2])]),
                fkw("w2", 5.4, [(0, [-9, -0.9, -5]), (1, [5, -0.9, -5])]),
                sword("s", 3.0, [(0, [-6, -0.8, -1]), (1, [8, -0.8, -1])])],
         cam((0, [-7, 1.6, 8], [0, -0.5, -2], {"fov": 38}), (1, [-4, 1.5, 7], [1, -0.5, -2], {"fov": 38})),
         [chapter(1, "The First Entry"),
          tag("swordfish", at("s", "head"), "A broadbill swordfish", "about three metres long", "ne"),
          tape("three", 0, -1, 3, 90, label="about three metres")],
         props=[boat(pos=(7, 0, -12), heading=180, crew=1)],
         photo=SWORDFISH_PHOTO),
    # the same photo, pushed in closer on the swordfish the two whales are holding between them
    shot(SURF, [fkw("w1", 5.6, [(0, [-8, -0.7, -2]), (1, [6, -0.7, -2])]),
                fkw("w2", 5.4, [(0, [-9, -0.9, -5]), (1, [5, -0.9, -5])]),
                sword("s", 3.0, [(0, [-6, -0.8, -1]), (1, [8, -0.8, -1])])],
         cam((0, [-4, 1.2, 6], [0, -0.6, -1], {"fov": 32}), (1, [-2, 1.1, 5], [1, -0.6, -1], {"fov": 32})),
         [tag("swordfish", at("s", "head"), "Held between them", None, "ne")],
         photo=SWORDFISH_PHOTO_CLOSE),
])
# (the shot above is both: the photo is used when it is collected, the 3D cast in the same shot is the
#  fallback when it is not)
d.P(4, [
    # tuna and mahi-mahi are caught the same way
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -2]), (1, [10, -0.7, -2])]),
                tuna("t1", 1.8, [(0, [-8, -0.6, 1]), (1, [12, -0.6, 1])]),
                mahi("m1", 1.2, [(0, [-10, -0.8, -4]), (1, [8, -0.8, -4])])],
         cam((0, [-9, 1.8, 9], [-2, 0, -2], {"fov": 40}), (1, [-5, 1.6, 8], [1, 0, -2], {"fov": 40})),
         [line("tuna", "Tuna and mahi-mahi are caught the same way", "caught the same way")]),
    # a chase at close to 30 kilometres an hour
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -2]), (1, [10, -0.7, -2])]),
                tuna("t1", 1.8, [(0, [-8, -0.6, 1]), (1, [12, -0.6, 1])])],
         follow("w", [-2.0, 0.6, 6.5], [2.0, 0.4, 6.0]),
         [count("30", 30, suffix=" km/h", kicker="chases at close to", label="about 18 miles an hour", x=0.78, y=0.6, size=150)],
         cut="30"),
    # down it goes, 500 metres, working by sound in water almost no sunlight reaches
    shot(DEEP, [fkw("w", 5.6, [(0, [-8, -4, 0]), (1, [8, -9, -6])])],
         cam((0, [-6, -3.5, 9], [0, -5, -2], {"fov": 42}), (1, [-3, -4.5, 8], [1, -7, -4], {"fov": 42})),
         [{"type": "depth", "at": "500", "from": 0, "to": 500, "label": "metres down"},
          tag("clicks", at("w", "head"), "Sharp clicks", "read the echoes off its prey", "ne")],
         cut="500"),
])
d.P(4, [
    # the body behind those clicks: six metres in a big male, heavier than a tonne, cone teeth
    shot(STUDIO, [fkw("w", 5.6, pos=[0, 0, 0], heading=0, pose="still")],
         cam((0, [-4, 1.2, 7], [0, 0, 0], {"fov": 38}), (1, [-2, 1.1, 6], [0, 0, 0], {"fov": 38})),
         [tape("six", 0, 0, 6, 0, label="six metres in a big male"),
          line("tonne", "Heavier than a tonne", "a tonne")]),
    shot(STUDIO, [fkw("w", 5.6, pos=[0, 0, 0], heading=0, pose="still")],
         cam((0, [2.6, 0.6, 2.2], [3.2, 0.1, 0], {"fov": 30}), (1, [2.4, 0.55, 1.9], [3.2, 0.1, 0], {"fov": 30})),
         [tag("teeth", at("w", "jaw"), "Thick teeth", "shaped like cones", "se")],
         cut="teeth"),
    shot(STUDIO, [fkw("w", 5.6, pos=[0, 0, 0], heading=0, pose="still")],
         cam((0, [2.2, 1.0, 3.0], [2.8, 0.6, 0], {"fov": 32}), (1, [1.8, 0.9, 2.6], [2.8, 0.6, 0], {"fov": 32})),
         [tag("skull", at("w", "head"), "A skull like a killer whale's", "so scientists borrowed the name", "ne"),
          line("dolphin", "The animal itself is a dolphin", "a dolphin")],
         cut="skull"),
])
d.P(6, [
    # after the kill: the hunter holds the fish and waits
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, 0]), (1, [6, -3, 0])]),
                tuna("t1", 1.8, [(0, [-6, -2.8, 1.5]), (1, [4, -2.8, 1.5])])],
         cam((0, [-6, -2.2, 8], [0, -3, 0], {"fov": 40}), (1, [-3, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [tag("mouth", at("w", "jaw"), "Holds the fish and waits", None, "ne")]),
    # and the catch travels from mouth to mouth until every animal has had a share
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, 0]), (1, [6, -3, 0])]),
                fkw("w2", 5.4, [(0, [-4, -3.5, -4]), (1, [8, -3.5, -4])]),
                tuna("t1", 1.8, [(0, [-6, -2.8, 1.5]), (1, [4, -2.8, 1.5])])],
         cam((0, [-6, -2.2, 8], [0, -3, 0], {"fov": 40}), (1, [-3, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [line("mouth", "The catch travels from mouth to mouth", "mouth to mouth")],
         cut="mouth"),
    # a group of forty or fifty, spread across tens of kilometres of sea, kept in touch by their calls
    shot(AIR, pod(7, -0.8, prefix="g"),
         cam((0, [-14, 46, 2], [0, 0, 0], {"fov": 46}), (1, [-10, 42, 2], [2, 0, 0], {"fov": 46})),
         [count("forty", 40, suffix="–50", kicker="a group of", label="whales", x=0.78, y=0.6, size=150),
          line("sharing", "Keep the sharing habit in mind", "sharing habit")],
         cut="forty"),
])
d.P(2, [
    # chasing a free fish is hard work; around Hawaii they have found fish that are already caught
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 38}), (1, [-5, 1.5, 7], [1, 0, -2], {"fov": 38})),
         [line("hard", "Chasing a free fish is hard work", "hard work")]),
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -3]), (1, [6, -0.7, -3])])],
         cam((0, [-9, 2.0, 9], [-2, 0, -3], {"fov": 40}), (1, [-6, 1.8, 8], [0, 0, -3], {"fov": 40})),
         [tag("caught", P_("boat"), "Fish that are already caught", "a working boat", "ne")],
         props=[boat(pos=(8, 0, -12), heading=170, crew=2)], cut="caught"),
])


# ====================================================================================== SCENE 3: THE SECOND ENTRY
d.P(5, [
    # a tuna boat sets one line that can stretch for sixty kilometres, close to three thousand hooks
    shot(MAP(HAWAII_BOX, pins=[pin(KONA, label="Kona")],
             routes=[{"from": [-156.5, 19.9], "to": [-155.8, 20.6], "label": "the line"}]), [],
         mcam((0, (-157.3, 20.7), 900, 55, 0), (1, (-157.0, 20.4), 600, 45, -6)),
         [chapter(2, "The Second Entry"),
          tag("sixty", geo(KONA, 1.4), "One line", "can stretch sixty kilometres", "ne"),
          count("three", 3000, suffix="", kicker="close to", label="baited hooks", x=0.78, y=0.6, size=150)]),
    # the crew winds the line back in, and the whales arrive: sound recorders hear them most often now
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -4]), (1, [6, -0.7, -4])]),
                fkw("w2", 5.4, [(0, [-9, -0.9, -7]), (1, [9, -0.9, -7])])],
         cam((0, [-9, 1.8, 9], [-2, 0, -4], {"fov": 40}), (1, [-5, 1.6, 8], [1, 0, -4], {"fov": 40})),
         [tag("hooks", P_("longline"), "Baited hooks", "hang in deep water", "ne"),
          tag("haul", P_("hydrophones"), "Clicks and whistles", "most often during the haul", "sw")],
         props=[boat(pos=(8, 0, -13), heading=160, crew=2),
                {"kind": "longline", "id": "longline", "pos": [0, -3, -4], "heading": 85, "length": 60},
                {"kind": "hydrophones", "id": "hydrophones", "pos": [-6, 0, 2], "depth": 14, "n": 4}],
         cut="hooks"),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])])],
         follow("w", [-2.0, 0.6, 6.5], [2.0, 0.4, 6.0]),
         [line("sounds", "The whales appear to know what a working boat sounds like", "working boat")],
         cut="sounds"),
])
d.P(4, [
    # B-roll VIDEO (Scripps): a camera fixed to a line filmed a whale taking fish from the hooks;
    # directed in 3D, so the clip covers this paragraph if it is found, else these shots do
    shot(DEEP, [fkw("w", 5.6, [(0, [-9, -5, -2]), (1, [7, -5, -2])])],
         cam((0, [-7, -4.0, 8], [0, -5, -2], {"fov": 40}), (1, [-4, -4.2, 7], [1, -5, -2], {"fov": 40})),
         [tag("camera", P_("longline"), "One camera, fixed to the line", "filmed a whale in the act", "ne")],
         props=[{"kind": "longline", "id": "longline", "pos": [0, -4, -3], "heading": 80, "length": 40},
                {"kind": "camrig", "id": "camrig", "pos": [-6, -4, 2]}]),
    shot(DEEP, [fkw("w", 5.6, [(0, [-9, -5, -2]), (1, [7, -5, -2])]),
                tuna("t1", 1.8, [(0, [-4, -4.5, 1]), (1, [2, -4.5, 1])]),
                tuna("t2", 1.7, [(0, [-5, -5.5, -3]), (1, [1, -5.5, -3])])],
         cam((0, [-7, -4.0, 8], [0, -5, -2], {"fov": 40}), (1, [-4, -4.2, 7], [1, -5, -2], {"fov": 40})),
         [count("three", 3, suffix=" fish", kicker="pulled off", label="in about thirty seconds", x=0.78, y=0.6, size=150)],
         props=[{"kind": "longline", "id": "longline", "pos": [0, -4, -3], "heading": 80, "length": 40}]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [tag("head", P_("hook"), "A hook comes up holding only the head", "of a tuna", "ne"),
          line("half", "A bad haul: more than half the best tuna gone", "more than half")],
         props=[{"kind": "hook", "id": "hook", "pos": [0, -2.5, 0]}],
         cut="head"),
])
d.P(4, [
    # running away rarely helps: the boat moves about 46 kilometres, the whales 335 in a day
    shot(MAP(HAWAII_BOX, pins=[pin(KONA, label="Kona")],
             routes=[{"from": [-156.5, 19.9], "to": [-155.9, 20.8], "label": "46 km"}]), [],
         mcam((0, (-157.3, 20.7), 900, 55, 0), (1, (-157.0, 20.4), 600, 45, -6)),
         [{"type": "measure", "at": "46", "from": {"world": [-4, 0, 0]}, "to": {"world": [41, 0, -2]},
           "value": 46, "decimals": 0, "unit": " km", "label": "the boat moves"}]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-12, -3, 0]), (1, [12, -3, 0])])],
         follow("w", [-2.0, 0.6, 6.5], [2.0, 0.4, 6.0]),
         [count("335", 335, suffix=" km", kicker="tagged whales travelled", label="in a single day",
                x=0.78, y=0.6, size=150)],
         cut="335"),
    shot(MAP(HAWAII_BOX, pins=[pin(KONA, label="Kona")]), [],
         mcam((0, (-157.3, 20.7), 900, 55, 0), (1, (-157.0, 20.4), 700, 50, -4)),
         [{"type": "rows", "at": "400", "title": "Cutting the risk in half", "side": "right", "y": 0.16, "w": 620,
           "rows": [{"k": "Move", "v": "400 kilometres"}, {"k": "Or wait", "v": "nine days with the line out"}]}],
         cut="400"),
])
d.P(3, [
    # this dolphin has learned the routine of a fishing boat, and it can keep pace with one for hours
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -4]), (1, [8, -0.7, -4])])],
         cam((0, [-9, 1.8, 9], [-2, 0, -4], {"fov": 40}), (1, [-5, 1.6, 8], [1, 0, -4], {"fov": 40})),
         [line("routine", "It has learned the routine of a fishing boat", "routine")],
         props=[boat(pos=(6, 0, -12), heading=170, crew=2)]),
    shot(SURF, [fkw("w", 5.6, [(0, [-11, -0.7, -2]), (1, [9, -0.7, -2])]),
                bottlenose("b1", 3.0, [(0, [-7, -0.6, 2]), (1, [11, -0.6, 2])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 38}), (1, [-4, 1.5, 7], [1, 0, -2], {"fov": 38})),
         [tag("hours", at("w", "head"), "Keeps pace with a boat", "for hours", "ne"),
          line("relatives", "Before that, the record moves on to its own relatives", "relatives")],
         cut="hours"),
])


# ====================================================================================== SCENE 4: THE THIRD ENTRY
d.P(4, [
    # around Hawaii they are easy neighbours, swimming among seven other kinds of dolphin and small whale
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])]),
                bottlenose("b1", 3.0, [(0, [-6, -0.6, 2]), (1, [10, -0.6, 2])]),
                bottlenose("b2", 2.8, [(0, [-12, -0.8, -5]), (1, [4, -0.8, -5])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 40}), (1, [-4, 1.5, 7], [1, 0, -2], {"fov": 40})),
         [chapter(3, "The Third Entry"),
          tag("seven", at("b1", "head"), "Seven other kinds", "of dolphin and small whale", "ne")]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, 0]), (1, [6, -3, 0])]),
                bottlenose("b1", 3.0, [(0, [-4, -2.6, 2]), (1, [6, -2.6, 2])]),
                tuna("t1", 1.8, [(0, [-5, -2.8, 0]), (1, [5, -2.8, 0])])],
         cam((0, [-6, -2.2, 8], [0, -3, 0], {"fov": 40}), (1, [-3, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [tag("Bottlenose", at("b1", "head"), "Bottlenose dolphins", "try to pull fish from their mouths", "ne"),
          count("twenty", 20, suffix="+", kicker="the scientist has followed them for more than",
                label="years, and never seen them turn", x=0.78, y=0.6, size=130)],
         cut="Bottlenose"),
])
d.P(5, [
    # B-roll VIDEO: a tuna purse-seine net closing at sea, with dolphins near the net; directed in 3D
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -4]), (1, [8, -0.7, -4])]),
                bottlenose("d1", 3.0, [(0, [-6, -0.6, 0]), (1, [10, -0.6, 0])]),
                bottlenose("d2", 2.8, [(0, [-8, -0.8, -7]), (1, [6, -0.8, -7])])],
         cam((0, [-10, 3.0, 12], [0, 0, -3], {"fov": 44}), (1, [-7, 2.6, 11], [1, 0, -3], {"fov": 44})),
         [tag("nets", P_("seine"), "Huge nets closed around dolphins", "to reach the tuna underneath", "ne")],
         props=[boat(pos=(10, 0, -14), heading=200, length=14, crew=3),
                {"kind": "seine", "id": "seine", "pos": [0, 0, -3], "radius": 18, "depth": 10}]),
    shot(SURF, [fkw("w", 5.6, [(0, [-12, -0.7, -3]), (1, [8, -0.7, -3])]),
                bottlenose("d1", 3.0, [(0, [-8, -0.6, 2]), (1, [10, -0.6, 2])])],
         cam((0, [-9, 1.8, 9], [-1, 0, -2], {"fov": 40}), (1, [-5, 1.6, 8], [1, 0, -2], {"fov": 40})),
         [line("burst", "A whale burst out of the sea", "burst out of the sea")],
         cut="burst"),
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, 0]), (1, [6, -3, 0])]),
                bottlenose("d1", 3.0, [(0, [-2, -2.8, 2]), (1, [2, -2.8, 2])])],
         cam((0, [-5, -2.0, 7], [0, -3, 0], {"fov": 34}), (1, [-3, -2.0, 6.5], [0, -3, 0], {"fov": 34})),
         [tag("dolphin", at("d1", "head"), "A full-grown dolphin", "held crosswise, still struggling", "ne"),
          line("struggling", "That dolphin was still struggling", "still struggling")],
         cut="dolphin"),
])
d.P(3, [
    # nobody recorded a dolphin being eaten; more than eighty stomachs held fish and squid, no dolphin
    shot(STUDIO, [fkw("w", 5.6, pos=[0, 0, 0], heading=0, pose="still")],
         cam((0, [-4, 1.2, 7], [0, 0, 0], {"fov": 38}), (1, [-2, 1.1, 6], [0, 0, 0], {"fov": 38})),
         [{"type": "rows", "at": "Stomachs", "title": "What the stomachs held", "side": "right", "y": 0.16, "w": 620,
           "rows": [{"k": "Stomachs examined", "v": "more than 80"}, {"k": "Held", "v": "fish and squid"},
                    {"k": "Dolphin found", "v": "none"}]}]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [dim("question", 0.3), title("question", ["Why attack, then?"], size=130)],
         cut="question"),
])
d.P(2, [
    # dolphins are small beside the next two names on the record; both of them are whales
    shot(OPEN, [hump("c", 4.0, [(0, [-10, -3.5, -2]), (1, [8, -3.5, -2])]),
                hump("m", 14.0, [(0, [-13, -4, -7]), (1, [5, -4, -7])])],
         cam((0, [-8, -2.6, 9], [-1, -3.5, -3], {"fov": 42}), (1, [-4, -2.6, 8], [1, -3.5, -3], {"fov": 42})),
         [tag("whales", at("m", "head"), "Both of them are whales", None, "ne")]),
    shot(DEEP, [sperm("s", 16.0, [(0, [-14, -6, -4]), (1, [12, -6, -4])]),
                sperm_female("s2", 11.0, [(0, [-12, -7, -8]), (1, [10, -7, -8])])],
         cam((0, [-10, -4.5, 10], [0, -6, -4], {"fov": 40}), (1, [-6, -4.5, 9], [2, -6, -4], {"fov": 40})),
         [line("whales", "Both of them are whales", "whales")],
         cut="whales"),
])


# ====================================================================================== SCENE 5: THE GIANTS
d.P(4, [
    # the humpback calf is born about four metres long, and its mother stays close
    shot(OPEN, [hump("c", 4.0, [(0, [-10, -3.5, -2]), (1, [8, -3.5, -2])]),
                hump("m", 14.0, [(0, [-13, -4, -7]), (1, [5, -4, -7])])],
         cam((0, [-8, -2.6, 9], [-1, -3.5, -3], {"fov": 42}), (1, [-4, -2.6, 8], [1, -3.5, -3], {"fov": 42})),
         [chapter(4, "The Giants"),
          tape("four", 0, -2, 4, 90, label="born about four metres long"),
          tag("mother", at("m", "head"), "Its mother stays close", None, "ne")]),
    shot(OPEN, [hump("c", 4.0, [(0, [-9, -3.5, 0]), (1, [7, -3.5, 0])]),
                fkw("w", 5.6, [(0, [-12, -3, -4]), (1, [6, -3, -4])]),
                fkw("w2", 5.4, [(0, [-10, -4, -8]), (1, [8, -4, -8])])],
         cam((0, [-8, -2.6, 9], [-1, -3.5, -2], {"fov": 42}), (1, [-4, -2.6, 8], [1, -3.5, -2], {"fov": 42})),
         [line("probably", "Early reports: the calf was probably killed", "probably killed"),
          line("sure", "A witness later: nobody could be sure", "nobody could be sure")],
         cut="probably"),
])
d.P(6, [
    # two of them turned on a family of sperm whales near the Galapagos, so a humpback calf is not the limit
    shot(GLOBE(), [], cam((0, [-20, 10, 30], [0, 0, 0], {"fov": 40}), (1, [-12, 8, 24], [0, 0, 0], {"fov": 40})),
         [stamp("Galápagos", "Near the Galápagos Islands", None)],
         cut="Galápagos"),
    shot(MAP(GALAPAGOS_BOX, pins=[pin(GALAPAGOS, "Galápagos")]), [],
         mcam((0, (-91.2, -1.0), 600, 50, 0), (1, (-90.8, -0.7), 420, 44, -5)),
         [count("ten", 10, suffix="×", kicker="one adult outweighs", label="false killer whales",
                x=0.78, y=0.6, size=150),
          line("survived", "Every sperm whale survived", "survived")]),
    shot(DEEP, [sperm("s1", 16.0, [(0, [-14, -6, -4]), (1, [12, -6, -4])]),
                sperm_female("s2", 11.0, [(0, [-11, -7, -9]), (1, [11, -7, -9])]),
                sperm("s3", 14.0, [(0, [-16, -8, -12]), (1, [8, -8, -12])]),
                fkw("w", 5.6, [(0, [-6, -5, 0]), (1, [14, -5, 0])]),
                fkw("w2", 5.4, [(0, [-9, -6, -6]), (1, [11, -6, -6])])],
         cam((0, [-11, -4.5, 11], [0, -6, -5], {"fov": 42}), (1, [-6, -4.5, 10], [2, -6, -5], {"fov": 42})),
         [tag("family", at("s2", "head"), "A family of sperm whales", "attacked and left bleeding", "ne")],
         cut="family"),
])
d.P(2, [
    # on Hawaii the next entry is not a whale at all: a man, in the water, with a camera and a small tank
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -3]), (1, [8, -0.7, -3])]),
                fkw("w2", 5.4, [(0, [-12, -0.9, -6]), (1, [6, -0.9, -6])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -3], {"fov": 40}), (1, [-4, 1.5, 7], [1, 0, -3], {"fov": 40})),
         [tag("man", P_("diver"), "One man", "with a camera and a small air tank", "ne")],
         props=[boat(pos=(6, 0, -12), heading=190, crew=2),
                person("diver", [4.5, 0.9, -10.5], 180, pose="reach")]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [dim("final", 0.32), title("final", ["The final entry"], size=150)],
         cut="final"),
])


# ====================================================================================== SCENE 6: THE LAST ENTRY
d.P(3, [
    # Kona, 1984: the man is in the water with a mask, a small tank and a camera
    shot(MAP(HAWAII_BOX, pins=[pin(KONA, "Kona")]), [],
         mcam((0, (-157.3, 20.7), 900, 55, 0), (1, (-156.6, 19.9), 400, 42, -5)),
         [chapter(5, "The Last Entry"),
          stamp("Kona", "Off the Kona coast", "Hawaii")]),
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -3]), (1, [8, -0.7, -3])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -3], {"fov": 40}), (1, [-4, 1.5, 7], [1, 0, -3], {"fov": 40})),
         [tag("camera", P_("diver"), "Camera in hand", "a small air tank", "ne")],
         props=[boat(pos=(6, 0, -12), heading=190, crew=1),
                person("diver", [4.5, 0.9, -10.5], 180, pose="stand")],
         cut="camera"),
])
d.P(4, [
    # two whales pass under his fins, and a third turns out of the blue and heads straight for him
    # (filmed from the diver's point of view: the camera is the man, so the whales come at the lens)
    shot(OPEN, [fkw("w1", 5.6, [(0, [-14, -5, -4]), (1, [8, -4, -2])]),
                fkw("w2", 5.4, [(0, [-12, -7, -8]), (1, [10, -6, -6])])],
         cam((0, [-2, -3.2, 4], [2, -4, -6], {"fov": 40}), (1, [0, -3.0, 3], [4, -4.5, -4], {"fov": 40})),
         [tag("fins", at("w1", "head"), "Two whales pass under his fins", None, "ne")]),
    shot(OPEN, [fkw("w3", 5.6, [(0, [-16, -5, -10]), (1, [2, -3.5, 4])]),
                tuna("t1", 1.8, [(0, [-14, -4.6, -9]), (1, [3, -3.3, 4.5])])],
         cam((0, [-2, -3.2, 4], [0, -4, -6], {"fov": 40}), (1, [0, -3.0, 3.5], [1, -3.4, 2], {"fov": 40})),
         [tag("third", at("w3", "head"), "A third turns out of the blue", "heads straight for him", "ne"),
          tag("jaws", at("w3", "jaw"), "Something large hangs from its jaws", None, "se")],
         cut="third"),
])
d.P(4, [
    # a couple of metres away it stops, opens its mouth, and the tuna slides to him: about 45 kilograms
    shot(OPEN, [fkw("w", 5.6, [(0, [-6, -3, -2]), (1, [-1, -3, 1])]),
                tuna("t1", 1.8, [(0, [-4, -2.8, -1.5]), (1, [0.5, -2.8, 1.2])])],
         cam((0, [-2, -2.6, 4.5], [0, -3, 0], {"fov": 38}), (1, [-1, -2.5, 4], [0, -3, 0.5], {"fov": 38})),
         [{"type": "measure", "at": "two", "from": {"world": [0, -3, 4.5]}, "to": {"world": [-1, -3, 1]},
           "value": 2, "decimals": 0, "unit": " m", "label": "from his mask"}]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-1, -3, 1]), (1, [0, -3, 2])]),
                tuna("t1", 1.8, [(0, [0.5, -2.8, 1.2]), (1, [0.8, -2.8, 3.5])])],
         cam((0, [-1, -2.5, 4], [0, -3, 1], {"fov": 36}), (1, [-0.5, -2.5, 4.5], [0, -3, 2], {"fov": 36})),
         [tag("mouth", at("w", "jaw"), "It opens its mouth", "and lets go", "ne"),
          count("45", 45, suffix=" kg", kicker="most of a yellowfin tuna", label="about 100 pounds",
                x=0.78, y=0.6, size=150)],
         cut="mouth"),
])
d.P(4, [
    # bubbles stream from the whale, it moves away, and when the man gives the fish back it comes again
    shot(OPEN, [fkw("w", 5.6, [(0, [0, -3, 2]), (1, [10, -3, -4])])],
         cam((0, [-1, -2.5, 4.5], [0, -3, 1], {"fov": 38}), (1, [0, -2.5, 4], [2, -3, -1], {"fov": 38})),
         [tag("Bubbles", P_("bubbles"), "Bubbles stream from the whale", None, "ne")],
         props=[{"kind": "bubbles", "id": "bubbles", "pos": [1, -3, 2], "n": 120}]),
    shot(OPEN, [fkw("w", 5.6, [(0, [10, -3, -4]), (1, [-2, -3, 1])]),
                fkw("w2", 5.4, [(0, [-12, -4, -6]), (1, [-1, -3.5, 0])]),
                fkw("w3", 5.2, [(0, [-14, -5, -8]), (1, [-3, -4, -2])])],
         cam((0, [0, -2.5, 5], [-1, -3, -1], {"fov": 40}), (1, [-1, -2.5, 4.5], [0, -3, 0], {"fov": 40})),
         [tag("returns", at("w", "head"), "It returns and waits beside him", None, "ne"),
          line("together", "The group eats it together", "together")],
         cut="returns"),
])
d.P(2, [
    # this was not a new trick: it was the sharing habit of the first entry, played out with a person
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, 0]), (1, [8, -3, 0])]),
                fkw("w2", 5.4, [(0, [-10, -4.5, -5]), (1, [6, -4.5, -5])])],
         cam((0, [-7, -2.2, 8], [0, -3, -2], {"fov": 40}), (1, [-4, -2.2, 7], [1, -3, -2], {"fov": 40})),
         [line("habit", "The habit from the start of this video", "habit")]),
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 38}), (1, [-5, 1.5, 7], [1, 0, -2], {"fov": 38})),
         [tag("diver", at("w", "head"), "One of its own", "is not a fish", "ne")],
         cut="diver"),
])
d.P(4, [
    # the same animal turns up as far away as Canada and Costa Rica, and it treats people the same way
    shot(MAP([[-129.0, 45.0], [-120.0, 53.0]], pins=[pin(BRITISH_COLUMBIA, label="British Columbia")]), [],
         mcam((0, (-126.0, 49.0), 700, 50, 0), (1, (-125.3, 49.2), 450, 44, -5)),
         [tag("Canada", geo(BRITISH_COLUMBIA, 1.4), "A lone whale off Canada", None, "ne")]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, -2]), (1, [8, -3, -2])]),
                salmon("s1", 0.8, [(0, [-4, -2.8, 0]), (1, [4, -2.8, 0])])],
         cam((0, [-7, -2.2, 8], [0, -3, -1], {"fov": 38}), (1, [-4, -2.2, 7], [1, -3, -1], {"fov": 38})),
         [tag("salmon", at("s1", "head"), "A salmon, dropped and snatched back", "as it sank", "ne")],
         cut="salmon"),
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])]),
                fkw("w2", 5.4, [(0, [-12, -0.9, -6]), (1, [6, -0.9, -6])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 40}), (1, [-4, 1.5, 7], [1, 0, -2], {"fov": 40})),
         [tag("Costa", P_("boat"), "Divers off Costa Rica", "turning circles, blowing bubbles", "ne")],
         props=[boat(pos=(7, 0, -12), heading=200, crew=2),
                {"kind": "bubbles", "id": "bubbles", "pos": [0, -1, -1], "n": 100}]),
])
d.P(3, [
    # the group arrives together, each one holds the diver's eye, and then they move away
    shot(SURF, pod(5, -0.8, prefix="g"),
         cam((0, [-10, 2.0, 9], [0, 0, -2], {"fov": 40}), (1, [-6, 1.8, 8], [1, 0, -2], {"fov": 40})),
         [line("arrives", "The group arrives together", "arrives")]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, -1]), (1, [4, -3, 0])]),
                fkw("w2", 5.4, [(0, [-10, -4, -5]), (1, [2, -4, -4])])],
         cam((0, [-6, -2.4, 7], [0, -3, -1], {"fov": 38}), (1, [-3, -2.4, 6.5], [1, -3, -0.5], {"fov": 38})),
         [tag("eye", at("w", "head"), "Each holds the diver's eye", "before it moves away", "ne")],
         cut="eye"),
])
d.P(2, [
    # no wild false killer whale has ever killed a person; the question is why it feeds strangers at all
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [line("ever", "No wild false killer whale has ever killed a person", "ever killed a person")]),
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 38}), (1, [-5, 1.5, 7], [1, 0, -2], {"fov": 38})),
         [dim("answer", 0.3), title("answer", ["Why feed strangers?"], size=130)],
         cut="answer"),
])


# ====================================================================================== SCENE 7: THE PRICE
d.P(4, [
    # the food belongs to the whole group: the animal that shares with a stranger, fights a sperm whale
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [8, -3, 0])]),
                fkw("w2", 5.4, [(0, [-12, -4.5, -5]), (1, [6, -4.5, -5])])],
         cam((0, [-8, -2.2, 8], [-1, -3, -2], {"fov": 40}), (1, [-4, -2.2, 7], [1, -3, -2], {"fov": 40})),
         [chapter(6, "The Price"),
          line("belongs", "Food belongs to the whole group", "belongs")]),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, -2]), (1, [8, -3, -2])]),
                tuna("t1", 1.8, [(0, [-4, -2.8, 0]), (1, [6, -2.8, 0])])],
         cam((0, [-7, -2.2, 8], [0, -3, -1], {"fov": 40}), (1, [-4, -2.2, 7], [1, -3, -1], {"fov": 40})),
         [tag("Kona", at("w", "head"), "The whale off Kona", "treated a human as one of its own", "ne")],
         cut="Kona"),
    shot(DEEP, [sperm("s", 16.0, [(0, [-14, -6, -4]), (1, [12, -6, -4])]),
                fkw("w", 5.6, [(0, [-8, -5, 0]), (1, [10, -5, 0])]),
                fkw("w2", 5.4, [(0, [-11, -6, -7]), (1, [7, -6, -7])])],
         cam((0, [-10, -4.5, 10], [0, -6, -4], {"fov": 40}), (1, [-6, -4.5, 9], [2, -6, -4], {"fov": 40})),
         [tag("sperm", at("s", "head"), "Willing to take on a sperm whale", "the largest toothed hunter", "ne")],
         cut="sperm"),
])
d.P(3, [
    # B-roll VIDEO: the Tasmania stranding, February 2025, 157 animals on the sand at Arthur River;
    # directed in 3D, so the clip covers this paragraph if a free one is found, else this shot does
    shot(MAP(TASMANIA_BOX, pins=[pin(ARTHUR_RIVER, label="Arthur River")]), [],
         mcam((0, (145.2, -41.3), 700, 50, 0), (1, (144.9, -41.2), 420, 44, -5)),
         [count("157", 157, suffix="", kicker="a whole group came ashore", label="in Tasmania, February 2025",
                x=0.78, y=0.6, size=150)]),
    shot(SAND, [fkw("w", 5.6, pos=[-3, 0.4, 0], heading=20, pose="still"),
                fkw("w2", 5.4, pos=[2, 0.4, -3], heading=160, pose="still"),
                fkw("w3", 5.2, pos=[0, 0.4, -7], heading=90, pose="still")],
         cam((0, [-6, 2.4, 8], [0, 0.5, -2], {"fov": 42}), (1, [-4, 2.2, 7], [0, 0.5, -2], {"fov": 42})),
         [tag("shallows", at("w", "head"), "One sick or lost animal", "swims into the shallows", "ne")],
         props=[person("r1", [-5, 0, 4], 40, pose="kneel"),
                person("r2", [4, 0, 3], 320, pose="point")],
         cut="shallows"),
])
d.P(5, [
    # B-roll IMAGE: the real photo of a Hawaiian false killer whale with a fin bent or cut by fishing line;
    # the 3D fallback shows the scarred fin up close if no free photo is found
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, 0]), (1, [6, -3, 0])])],
         cam((0, [-5, -2.0, 7], [0, -3, 0], {"fov": 36}), (1, [-3, -2.0, 6.5], [0, -3, 0], {"fov": 36})),
         [tag("scars", at("w", "head"), "Almost one in three carries scars", "from fishing gear", "ne")],
         photo=FIN_PHOTO),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [8, -3, 0])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [line("weak", "The hooks are made weak on purpose", "weak on purpose"),
          line("scars", "Almost one in three carries scars from fishing gear", "scars from fishing gear")],
         cut="weak"),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [8, -3, 0])])],
         cam((0, [-8, -2.2, 8], [-1, -3, 0], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, 0], {"fov": 40})),
         [count("ten", 1, suffix=" in 10", kicker="only about one hook in",
                label="has bent as planned", x=0.78, y=0.6, size=150)],
         cut="ten"),
])
d.P(3, [
    # the island whales are down to about 140, falling by more than three per cent a year
    shot(MAP(HAWAII_BOX, pins=[pin(KONA, label="Kona")]), [],
         mcam((0, (-157.3, 20.7), 900, 55, 0), (1, (-157.0, 20.4), 700, 50, -4)),
         [count("140", 140, suffix="", kicker="about", label="island whales are left",
                x=0.78, y=0.6, size=150),
          count("three", 3, suffix="%", kicker="the number falls by more than", label="every year",
                x=0.78, y=0.78, size=120)]),
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 38}), (1, [-5, 1.5, 7], [1, 0, -2], {"fov": 38})),
         [line("three", "No new members in three years", "three years")],
         cut="three"),
])


# ====================================================================================== SCENE 8: PAYOFF
d.P(6, [
    # the recap, in three pictures: it steals from boats, it fights giants, it feeds strangers
    shot(NIGHT, [fkw("w", 5.6, [(0, [-10, -1.0, -2]), (1, [8, -1.0, -2])])],
         cam((0, [-8, 1.4, 8], [-1, 0, -2], {"fov": 40}), (1, [-5, 1.3, 7], [1, 0, -2], {"fov": 40})),
         [chapter(7, "Payoff"),
          title("terrifying", ["More terrifying", {"text": "than you think?", "accent": True}], size=150),
          tag("dark", P_("boat"), "Robs fishing boats in the dark", None, "ne")],
         props=[boat(pos=(7, 0, -12), heading=180, crew=1)]),
    shot(DEEP, [sperm("s", 16.0, [(0, [-14, -6, -4]), (1, [12, -6, -4])]),
                fkw("w", 5.6, [(0, [-8, -5, 0]), (1, [10, -5, 0])])],
         cam((0, [-10, -4.5, 10], [0, -6, -4], {"fov": 40}), (1, [-6, -4.5, 9], [2, -6, -4], {"fov": 40})),
         [tag("fights", at("s", "head"), "Starts fights with the largest toothed hunter", None, "ne")],
         cut="fights"),
    shot(OPEN, [fkw("w", 5.6, [(0, [-6, -3, 0]), (1, [4, -3, 0])]),
                tuna("t1", 1.8, [(0, [-3, -2.8, 1]), (1, [5, -2.8, 1])])],
         cam((0, [-5, -2.2, 7], [0, -3, 0], {"fov": 38}), (1, [-3, -2.2, 6.5], [1, -3, 0], {"fov": 38})),
         [tag("offers", at("w", "head"), "The whale swims up and offers its food", None, "ne")],
         cut="offers"),
])
d.P(2, [
    # the answer is not to fear it, but to give it room: Hawaii asks for fifty yards
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -2]), (1, [8, -0.7, -2])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -2], {"fov": 38}), (1, [-5, 1.5, 7], [1, 0, -2], {"fov": 38})),
         [{"type": "measure", "at": "50", "from": {"world": [-4, 0, 0]}, "to": {"world": [41, 0, 0]},
           "value": 50, "decimals": 0, "unit": " yd", "label": "stay away"}]),
    shot(SURF, [fkw("w", 5.6, [(0, [-10, -0.7, -3]), (1, [8, -0.7, -3])]),
                fkw("w2", 5.4, [(0, [-12, -0.9, -6]), (1, [6, -0.9, -6])])],
         cam((0, [-8, 1.6, 8], [-1, 0, -3], {"fov": 40}), (1, [-5, 1.5, 7], [1, 0, -3], {"fov": 40})),
         [line("kindest", "Keeping that distance is the kindest thing", "kindest")],
         cut="kindest"),
])
d.P(3, [
    # and the question the whole video has been building to
    shot(OPEN, [fkw("w", 5.6, [(0, [-8, -3, -1]), (1, [6, -3, -1])]),
                tuna("t1", 1.8, [(0, [-3, -2.8, 0]), (1, [5, -2.8, 0])])],
         cam((0, [-6, -2.4, 7], [0, -3, 0], {"fov": 38}), (1, [-3, -2.4, 6.5], [1, -3, 0], {"fov": 38})),
         [dim("take", 0.32), title("take", ["Would you take it?"], size=150)],
         cut="take"),
    shot(OPEN, [fkw("w", 5.6, [(0, [-10, -3, 0]), (1, [10, -3, 0])]),
                fkw("w2", 5.4, [(0, [-12, -4.5, -5]), (1, [8, -4.5, -5])])],
         cam((0, [-8, -2.2, 8], [-1, -3, -2], {"fov": 40}), (1, [-5, -2.2, 7], [1, -3, -2], {"fov": 40})),
         [title("Subscribe", ["Subscribe"], kicker="Beast Atlas", size=150)],
         cut="Subscribe"),
])


# ====================================================================================== thumbnail
# black background, real subject in black and white, two to four huge words as a question.
# The photo is the U.S. Navy false killer whale photograph on Wikimedia Commons
# (File:False_killer_whale.jpg, public domain); it must be picture-checked before use.
d.write(
    description="False Killer Whales Are Way More Terrifying Than You Think",
    tags=["false killer whale", "Pseudorca crassidens", "killer whale", "ocean", "deep sea",
          "whale documentary", "Hawaii", "Beast Atlas"],
    settings={"padding": 0.55,
              "voice": {"delivery": "told",
                        "instruct": "A gripping true-story documentary narrator: a low, serious voice with quiet suspense and tension. Steady, flowing and natural, at a brisk storytelling pace. Never stretch a word and never pause in the middle of a sentence."},
              "style": "documentary", "tone": "suspense",
              "music": {"source": "incompetech", "generate": True, "mood": "dark", "volume": 0.5, "duck": 0.4},
              "broll": {"mode": "photo-first"}},
    thumbnail={
        "text": "KILLER OR FRIEND?",
        "use": "killer-or-friend",
        "designs": {
            "killer-or-friend": {"look": "noir", "scheme": "brand", "headline": "KILLER|OR|FRIEND?",
                                 "accent": "OR", "text": {"at": "right", "width": 0.5, "x": 0.965},
                                 "photo": {"file": "thumbnail/false-killer-whale.jpg", "side": "left", "width": 0.72},
                                 "dust": False},
            "would-you-take-it": {"look": "noir", "scheme": "brand", "headline": "WOULD YOU|TAKE IT?",
                                  "accent": "TAKE IT?", "text": {"at": "right", "width": 0.5, "x": 0.965},
                                  "photo": {"file": "thumbnail/false-killer-whale.jpg", "side": "left", "width": 0.72},
                                  "dust": False},
            "feed-the-hunter": {"look": "noir", "scheme": "brand", "headline": "FEED THE|HUNTER?",
                                "accent": "HUNTER?", "text": {"at": "right", "width": 0.5, "x": 0.965},
                                "photo": {"file": "thumbnail/false-killer-whale.jpg", "side": "left", "width": 0.72},
                                "dust": False},
        },
        "credits": ["False killer whale: U.S. Navy, Wikimedia Commons (public domain) - https://commons.wikimedia.org/wiki/File:False_killer_whale.jpg"],
    },
)
