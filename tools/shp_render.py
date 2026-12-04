"""Render TLHS (.SHP) runs to PNG, trying the plausible coordinate conventions.

File layout (recovered with REA/Ghidra, see analysis/FINDINGS.md):

    +0x00 "TLHS"
    +0x08 u32 kind (always 2)
    +0x10 u32 h10, +0x14 u32 h14
    +0x18 u32 block count
    +0x1c u32 y anchor (negated by the loader)
    +0x20 u32 x anchor (negated by the loader)
    +0x24 u32[block count] block offsets (relative to file start)

    block = [u16 A][u16 count][count x u16 RGB555 colour][0xffff]

The loader (FUN_0046afe0) swaps A/count and adds the negated y anchor to A, so
the in-memory run is [count, y].  Whether the run's x is implicit or A is an x
coordinate is settled here by rendering every convention.
"""

from __future__ import annotations

import os
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp import Shp  # noqa: E402


def rgb565(v: int):
    """Decode one 16-bit pixel (the TLHS words are RGB565, see shp_decode.py).

    The game narrows them down to five bits per channel for its 555 surface,
    so the blue channel is kept as it is.
    """
    r = (v >> 11) & 0x1F
    g = (v >> 6) & 0x1F
    b = v & 0x1F
    return (r * 255 // 31, g * 255 // 31, b * 255 // 31)


def render(shp: Shp, mode: str) -> Image.Image:
    runs = []
    for _, segs in shp.blocks():
        for a, b, px in segs:
            runs.append((a, b, px))
    if not runs:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))

    xs, ys = [], []
    for a, b, _ in runs:
        if mode == "y":
            xs.append((0, b))
            ys.append((a, 1))
        elif mode == "y-anchor":
            xs.append((0, b))
            ys.append((a - (shp.y_offset & 0xFFFF), 1))
        elif mode == "x":
            xs.append((a, b))
            ys.append((0, 1))
        elif mode == "x-anchor":
            xs.append((a - (shp.x_offset & 0xFFFF), b))
            ys.append((0, 1))
        elif mode == "y-h14":
            xs.append((0, b))
            ys.append((shp.h14 - a, 1))
        else:
            raise ValueError(mode)

    minx = min(x for x, _ in xs)
    miny = min(y for y, _ in ys)
    maxx = max(x + w for x, w in xs)
    maxy = max(y + h for y, h in ys)
    w = max(1, maxx - minx)
    h = max(1, maxy - miny)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for (a, b, colours), (x, _), (y, _) in zip(runs, xs, ys):
        for i, v in enumerate(colours):
            if v == 0x7FFF:
                continue
            xx = x - minx + i
            yy = y - miny
            if 0 <= xx < w and 0 <= yy < h:
                px[xx, yy] = rgb565(v) + (255,)
    return img


def main() -> None:
    shp_path = sys.argv[1]
    outdir = sys.argv[2]
    shp = Shp(shp_path)
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(shp_path))[0]
    print(shp_path, shp.stats(), "h10=", shp.h10, "h14=", shp.h14,
          "yoff=", shp.y_offset, "xoff=", shp.x_offset)
    for mode in ("y", "y-anchor", "x", "x-anchor", "y-h14"):
        img = render(shp, mode)
        out = os.path.join(outdir, f"{base}.{mode}.png")
        img.save(out)
        print(f"  {mode:9s} -> {out} size={img.size}")


if __name__ == "__main__":
    main()
