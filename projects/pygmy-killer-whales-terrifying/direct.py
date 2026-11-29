"""Direction for "Why Pygmy Killer Whales Are So Terrifying?" → script.yaml.

The narration is script.txt word for word. Each P(n, shots) gives the next n sentences, read as one passage, their
shots. The grouping of sentences into passages is fixed: the narration is recorded passage by passage, so changing
a grouping means recording that passage again. Shots can change freely.

    python projects/pygmy-killer-whales-terrifying/direct.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ytauto.direct3d import Direction, cam, shot  # noqa: E402

d = Direction(__file__)

# The passages (sentences per passage) and the chapters they open. Shots follow in the full direction.
GROUPS = [3, 4, 5, 2, 3, 3, 2, 2, 3, 4, 2, 3, 3, 3, 4, 2, 3, 2, 2, 3, 3, 3, 3, 3, 3, 3, 4, 3, 3, 3, 3, 4, 3, 3, 3,
          3, 4, 5, 1, 3, 3, 2, 2, 3, 2, 3, 3, 2, 3]
CHAPTERS = {1: "Intro", 3: "Two skulls and a lost animal", 9: "The tank in Hawaii", 16: "What it is built for",
            24: "Whales in the wild", 31: "The scars", 36: "When whales come ashore", 41: "A kind nobody has named",
            46: "The answer"}
for i, n in enumerate(GROUPS, 1):
    d.P(n, shot({"kind": "sea"}, [], cam((0, [0, -4, 10], [0, -4, 0]))), chapter=CHAPTERS.get(i))

d.write(description="(written with the full direction)", tags=[], settings={"padding": 0.55, "voice": {"delivery": "told"}})
