"""Crop/scale a decoded SHP for inspection."""

from __future__ import annotations

import sys

from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
box = tuple(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else None
scale = int(sys.argv[4]) if len(sys.argv) > 4 else 1
img = Image.open(src)
if box:
    img = img.crop(box)
if scale > 1:
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
img.save(dst)
print(f"{src} -> {dst} {img.size}")
