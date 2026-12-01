"""Director's notes for "Sperm Whales are so Terrifying.... Here's Why?" → script.yaml.

Built from this script alone: the narration is script.txt word for word, and each passage gets the pictures its
sentences call for.

    python projects/sperm-whales-terrifying/direct.py        # rewrites script.yaml beside it
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ytauto.direct3d import Direction, shot  # noqa: E402

d = Direction(__file__)

# The passages: each is read in one take (told delivery). Shots are written below as they are built.
SPLITS = [
    3, 2, 2,        # hook
    2, 2,           # the Essex
    3, 3,           # the morning, the first whale
    2, 2,           # back to the ship
    2, 2,           # the whale appears
    2, 3,           # the first blow
    2, 3,           # under the hull; its size
    3,              # the head
    3,              # sinking at the front; rage
    3, 2,           # the deep; clicks
    4,              # bone damage
    2, 3,           # squid; giant squid 2004
    1,              # the biggest brain
    2, 2,           # coming back
    2, 2,           # the second blow
    3,              # abandon ship
    4,              # the captain
    3,              # why; Melville
    3, 2, 2,        # clans; codas
    2, 2,           # killer whales 1997
    2, 2,           # whalers
    3,              # the boats leave
    3,              # 117 days; Nickerson
    2, 2,           # the count
    2, 3,           # the answer; Ann Alexander
    2, 2,           # resting
    2,              # the end
]

PLACEHOLDER = shot("sea", [], [{"t": 0, "pos": [0, 2, 12], "look": [0, 0, 0], "fov": 38}])
for n in SPLITS:
    d.P(n, [PLACEHOLDER])

d.write(
    description="",
    tags=[],
    settings={"padding": 0.55, "voice": {"delivery": "told"}},
    partial=True,
)
