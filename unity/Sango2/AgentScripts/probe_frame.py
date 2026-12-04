"""Quick numeric probe of a captured frame (no image display needed)."""
from __future__ import annotations

import sys

from PIL import Image

path = sys.argv[1] if len(sys.argv) > 1 else "Screenshots/frame.png"
im = Image.open(path).convert("RGB")
print("size", im.size)
pts = [
    (0, 0), (10, 10), (5, 5), (50, 100), (200, 100), (300, 200),
    (145, 390), (150, 395), (320, 395), (480, 395), (60, 420),
    (19, 347), (100, 350), (639, 479), (640 - 1, 333),
]
for p in pts:
    if p[0] < im.width and p[1] < im.height:
        print(p, im.getpixel(p))
