"""Contact sheets of the frames tools/frames.py wrote: one row per shot, its frames side by side, labelled.

    python tools/sheet.py <frames dir> <out prefix> [shots per sheet, default 8]

Writes <out prefix>_01.jpg, _02.jpg … Look at every sheet: a label on the subject, a word cut by the edge, an
animal facing backwards, an empty or dark frame, the wrong animal, a number that never lands.
"""
import glob
import re
import sys

from PIL import Image, ImageDraw, ImageFont


def main() -> None:
    src, prefix = sys.argv[1], sys.argv[2]
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    shots: dict = {}
    for f in sorted(glob.glob(f"{src}/r*_*_*.jpg")):
        a, b, k = (int(x) for x in re.findall(r"\d+", f.split("/")[-1])[:3])
        shots.setdefault((a, b), []).append((k, f))
    keys = sorted(shots)
    if not keys:
        sys.exit(f"no frames in {src}")
    cols = max(len(v) for v in shots.values())
    w, h = 560, 315
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for n in range(0, len(keys), per):
        group = keys[n:n + per]
        sheet = Image.new("RGB", (w * cols, h * len(group)))
        draw = ImageDraw.Draw(sheet)
        for r, key in enumerate(group):
            for c, (_, f) in enumerate(sorted(shots[key])):
                sheet.paste(Image.open(f).resize((w, h)), (c * w, r * h))
            draw.rectangle([0, r * h, 92, r * h + 30], fill="black")
            draw.text((6, r * h + 3), f"{key[0]}.{key[1]}", fill="yellow", font=font)
        out = f"{prefix}_{n // per + 1:02d}.jpg"
        sheet.save(out, quality=80)
        print(out)


if __name__ == "__main__":
    main()
