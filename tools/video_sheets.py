"""The finished video, one frame every 2.5 seconds, on labelled sheets: the last look before it is handed over.

    python tools/video_sheets.py <video.mp4> <out dir> [seconds between frames, default 2.5]

Read every sheet: words that touch or are cut by the edge, a label lying on the subject, the wrong animal or thing,
an empty, dark or frozen stretch, a number that never lands. Look closer at a full-size frame wherever a sheet
leaves doubt (ffmpeg -ss <time> -i video.mp4 -frames:v 1 frame.jpg).
"""
import glob
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main() -> None:
    video, out = sys.argv[1], Path(sys.argv[2])
    step = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5
    fr = out / "frames"
    fr.mkdir(parents=True, exist_ok=True)
    for old in fr.glob("f_*.jpg"):
        old.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=1/{step},scale=384:216", "-q:v", "4", str(fr / "f_%04d.jpg")], check=True)
    files = sorted(glob.glob(str(fr / "f_*.jpg")))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    per, cols = 40, 5
    for k in range(0, len(files), per):
        group = files[k:k + per]
        rows = (len(group) + cols - 1) // cols
        sheet = Image.new("RGB", (384 * cols, 216 * rows))
        draw = ImageDraw.Draw(sheet)
        for i, f in enumerate(group):
            x, y = (i % cols) * 384, (i // cols) * 216
            sheet.paste(Image.open(f), (x, y))
            t = (k + i) * step
            draw.rectangle([x, y, x + 62, y + 20], fill="black")
            draw.text((x + 3, y + 1), f"{int(t // 60)}:{t % 60:04.1f}", fill="yellow", font=font)
        path = out / f"sheet_{k // per + 1:02d}.jpg"
        sheet.save(path, quality=80)
        print(path)


if __name__ == "__main__":
    main()
