"""Sofa Fluff Denial: draws the picture with the standard library alone and writes /output/entry.png."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from raster import Canvas  # noqa: E402
from scene import paint  # noqa: E402

SIZE = 1024
OUT_PATH = os.environ.get("ENTRY_PATH", "/output/entry.png")


def main():
    canvas = Canvas(SIZE, SIZE, (253, 232, 200))
    paint(canvas)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(canvas.png())


if __name__ == "__main__":
    main()
