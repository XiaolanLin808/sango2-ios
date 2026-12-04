"""Decode a TLHS (.SHP) sprite into an RGBA image.

Layout recovered with REA/Ghidra from SANGO2.EXE (analysis/FINDINGS.md):

  header
    +0x00 char[4] "TLHS"
    +0x04 u32 0
    +0x08 u32 2                (kind)
    +0x0c u32 0
    +0x10 u32 build/unknown
    +0x14 u32 width in pixels
    +0x18 u32 row count
    +0x1c u32 y anchor (negated by the loader)
    +0x20 u32 x anchor (negated by the loader)
    +0x24 u32[row count] block offsets (relative to file start)

  block (one sprite row)
    repeated segment: [u16 x][u16 count][count x u16 RGB555 colour]
    terminated by 0xFFFF

The loader (FUN_0046afe0) swaps x/count and adds the negated y anchor to x;
the renderer walks the rows in file order.
"""

from __future__ import annotations

import os
import struct
import sys

from PIL import Image

TRANSPARENT = 0x7FFF


class Shp:
    def __init__(self, path: str):
        self.path = path
        self.data = open(path, "rb").read()
        if self.data[:4] != b"TLHS":
            raise ValueError(f"{path}: not a TLHS file")
        (self.version, self.kind, self.f0c, self.build, self.width,
         self.row_count, self.y_anchor, self.x_anchor) = struct.unpack_from("<8I", self.data, 4)
        self.offsets = list(struct.unpack_from(f"<{self.row_count}I", self.data, 0x24)) \
            if self.row_count else []

    def rows(self):
        """Yield (row_index, [segments]) with segment = (x, count, colours)."""
        for bi, off in enumerate(self.offsets):
            pos = off
            segs = []
            while pos + 4 <= len(self.data):
                x, count = struct.unpack_from("<HH", self.data, pos)
                if x == 0xFFFF:
                    break
                if pos + 4 + 2 * count > len(self.data):
                    break
                colours = list(struct.unpack_from(f"<{count}H", self.data, pos + 4)) if count else []
                segs.append((x, count, colours))
                pos += 4 + 2 * count
            yield bi, segs

    def stats(self):
        pixels = 0
        segments = 0
        max_idx = 0
        max_x = 0
        for _, segs in self.rows():
            for x, count, colours in segs:
                segments += 1
                pixels += count
                max_x = max(max_x, x + count)
                if colours:
                    max_idx = max(max_idx, max(colours))
        return {"rows": self.row_count, "segments": segments, "pixels": pixels,
                "width_field": self.width, "max_x": max_x, "max_colour": max_idx,
                "height": self.row_count}


def rgb565(v: int):
    """Decode one 16-bit pixel.

    The TLHS pixel words are **RGB565**, not RGB555: the loader's fix-up pass
    (FUN_0046B3D0) applies

        v' = ((v >> 1) & 0x7FE0) | (v & 0x1F)

    which converts RGB565 into DirectDraw's 16-bit 555 layout
    (R = bits 10..14, G = 5..9, B = 0..4) - the component extraction in
    FUN_0046D330 likewise reads red from `v >> 8 & 0xF8`, i.e. source bits
    11..15.  The running game really uses that 555 surface
    (`DAT_004d25cc` is 2), so the colours on the screen are

        red   = (v >> 11) & 0x1F
        green = (v >> 6)  & 0x1F
        blue  =  v        & 0x1F

    Note that the blue channel is *not* shifted: the fix-up keeps it.
    """
    r = (v >> 11) & 0x1F
    g = (v >> 6) & 0x1F
    b = v & 0x1F
    return (r * 255 // 31, g * 255 // 31, b * 255 // 31)


def to_image(shp: Shp, transparent: int = TRANSPARENT) -> Image.Image:
    width = max([shp.width] + [s[0] + s[1] for _, segs in shp.rows() for s in segs])
    height = max(shp.row_count, 1)
    img = Image.new("RGBA", (max(width, 1), max(height, 1)), (0, 0, 0, 0))
    px = img.load()
    for y, segs in shp.rows():
        for x, count, colours in segs:
            for i, v in enumerate(colours):
                if v == transparent:
                    continue
                xx = x + i
                if 0 <= xx < img.width:
                    px[xx, y] = rgb565(v) + (255,)
    return img


def main() -> None:
    shp_path = sys.argv[1]
    out_path = sys.argv[2]
    shp = Shp(shp_path)
    print(shp_path, shp.stats(), "anchors:", shp.y_anchor, shp.x_anchor)
    img = to_image(shp)
    img.save(out_path)
    print(f"wrote {out_path} size={img.size}")


if __name__ == "__main__":
    main()
