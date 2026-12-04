"""Prints a handful of pixels from the capture and the matching art pixels."""
from __future__ import annotations

import os
import sys

from PIL import Image

PROJECT = r"C:\port\sanguo\repo\sango2-ios\unity\Sango2"
ART = os.path.join(PROJECT, "Assets", "Resources", "Art", "MENU")
CAPTURE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJECT, "Screenshots", "frame.png")

shot = Image.open(CAPTURE).convert("RGB")
sp = shot.load()

map_art = Image.open(os.path.join(ART, "D1_1B.png")).convert("RGBA")
mp = map_art.load()
b2 = Image.open(os.path.join(ART, "C3_B2.png")).convert("RGBA")
bp = b2.load()

for y in (337, 345, 360, 384, 389, 395, 407, 415, 420, 435, 449, 460, 470):
    row = []
    for x in (10, 60, 150, 200, 250, 320, 400, 480, 560, 630):
        row.append("%3d,%3d=%s" % (x, y, sp[x, y]))
    print("  ".join(row))

print()
print("map art at those x offsets (y-0, x-139):")
for y in (337, 384, 389, 407, 420):
    row = []
    for x in (150, 200, 250, 320, 400, 480, 560):
        row.append("%s" % (mp[x - 139, y],))
    print(y, "  ".join(row))
