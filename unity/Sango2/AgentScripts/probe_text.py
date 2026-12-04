"""Locates the bright pixels in the info bar of a capture."""
from __future__ import annotations

import collections
import os
import sys

from PIL import Image

PROJECT = r"C:\port\sanguo\repo\sango2-ios\unity\Sango2"
ART = os.path.join(PROJECT, "Assets", "Resources", "Art", "MENU")
CAPTURE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJECT, "Screenshots", "frame.png")

shot = Image.open(CAPTURE).convert("RGB")
sp = shot.load()
b2 = Image.open(os.path.join(ART, "C3_B2.png")).convert("RGBA")
bp = b2.load()

WHITE = (255, 255, 255)
GREY = (131, 129, 131)

rows = collections.Counter()
cols = collections.Counter()
for y in range(333, 480):
    for x in range(0, 640):
        if sp[x, y] == WHITE:
            rows[y] += 1
            cols[x] += 1
print("white rows:", sorted(rows.items()))
print("white cols:", sorted(cols.items())[:40])

print()
print("C3_B2 art white rows (art row = screen row - 333):")
art_rows = collections.Counter()
for y in range(0, 147):
    for x in range(0, 640):
        r, g, b, a = bp[x, y]
        if a and (r, g, b) == WHITE:
            art_rows[y] += 1
print(sorted(art_rows.items()))
