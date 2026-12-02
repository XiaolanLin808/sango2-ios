"""Determine the exact colour encoding of the TLHS pixel values.

The loader's fix-up pass (FUN_0046afe0) applies

    v' = ((v >> 1) & 0x7FE0) | (v & 0x1F)

when the display mode flag `DAT_004d044c == 2`.  Working backwards, that
transform maps a source word to DirectDraw's 16-bit 555 layout
(R = bits 10..14, G = 5..9, B = 0..4) *iff* the source word is RGB565
(R = 11..15, G = 6..10, B = 1..5).

This script prints the two candidate decodings for real map pixels so the
choice can be made on evidence rather than on guessing.
"""

from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp_decode import Shp  # noqa: E402

MAP = r"C:\port\sanguo\assets\Shape\Map\ChinaMap.SHP"


def rgb555_rhigh(v: int):
    r = (v >> 10) & 0x1F
    g = (v >> 5) & 0x1F
    b = v & 0x1F
    return (r * 255 // 31, g * 255 // 31, b * 255 // 31)


def rgb565_to_555(v: int):
    r = (v >> 11) & 0x1F
    g = (v >> 6) & 0x1F
    b = (v >> 1) & 0x1F
    return (r * 255 // 31, g * 255 // 31, b * 255 // 31)


def rgb555_dib(v: int):
    """R in the low five bits (Windows DIB 16bpp 555)."""
    r = v & 0x1F
    g = (v >> 5) & 0x1F
    b = (v >> 10) & 0x1F
    return (r * 255 // 31, g * 255 // 31, b * 255 // 31)


def main() -> None:
    shp = Shp(MAP)
    rows = list(shp.rows())
    print(f"{MAP}: {len(rows)} rows")

    # Distinct pixel values across the whole map.
    hist = collections.Counter()
    for _idx, segs in rows:
        for _x, count, colours in segs:
            hist.update(colours)
    print(f"distinct values: {len(hist)}")
    print("top 12 values (word, count, rgb555-rhigh, rgb565->555, dib555):")
    for value, count in hist.most_common(12):
        print(f"  0x{value:04x} {count:>8}  {rgb555_rhigh(value)}  "
              f"{rgb565_to_555(value)}  {rgb555_dib(value)}")

    # Sample a few known places on the map: open sea (bottom right), inland
    # plain, and the mountainous west.
    samples = {
        "open sea (1100, 800)": (1100, 800),
        "open sea (60, 600)": (60, 600),
        "plain (700, 500)": (700, 500),
        "mountains (250, 120)": (250, 120),
        "coast (1000, 300)": (1000, 300),
    }
    print("\nsamples:")
    for label, (sx, sy) in samples.items():
        segs = rows[sy][1]
        for x, count, colours in segs:
            if x <= sx < x + count:
                v = colours[sx - x]
                print(f"  {label:<24} word=0x{v:04x}  "
                      f"rhigh={rgb555_rhigh(v)}  rgb565={rgb565_to_555(v)}  "
                      f"dib={rgb555_dib(v)}")
                break

    # Check the transparency sentinel and the "all zero" background.
    print(f"\n0x7FFF occurrences: {hist.get(0x7FFF, 0)}")
    print(f"0x0000 occurrences: {hist.get(0x0000, 0)}")


if __name__ == "__main__":
    main()
