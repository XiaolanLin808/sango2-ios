"""Reports which art layer is visible in each region of a capture."""
from __future__ import annotations

import os
import sys

from PIL import Image

PROJECT = r"C:\port\sanguo\repo\sango2-ios\unity\Sango2"
ART = os.path.join(PROJECT, "Assets", "Resources", "Art", "MENU")
CAPTURE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJECT, "Screenshots", "frame.png")

shot = Image.open(CAPTURE).convert("RGB")
W, H = shot.size

LAYERS = [
    ("TITLEBG2", "TITLEBG2.png", (0, 0, 640, 480)),
    ("C3_B1", "C3_B1.png", (0, 0, 140, 333)),
    ("D1_1B", "D1_1B.png", (139, 0, 639, 410)),
    ("C3_B2", "C3_B2.png", (0, 333, 640, 480)),
]

pixels = shot.load()
for name, file, (x0, y0, x1, y1) in LAYERS:
    art = Image.open(os.path.join(ART, file)).convert("RGBA")
    ap = art.load()
    total = 0
    match = 0
    opaque = 0
    for y in range(y0, min(y1, H)):
        for x in range(x0, min(x1, W)):
            r, g, b, a = ap[x - x0, y - y0]
            if a == 0:
                continue
            opaque += 1
            total += 1
            if pixels[x, y] == (r, g, b):
                match += 1
    print("%-10s rect=%-24s opaque=%-7d match=%-7d %.1f%%" %
          (name, (x0, y0, x1, y1), opaque, match, 100.0 * match / max(1, opaque)))
