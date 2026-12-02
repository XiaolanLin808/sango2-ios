"""Parse a TLHS (.SHP) sprite container and render it to PNG.

Structure recovered with REA/Ghidra from SANGO2.EXE:

    FUN_0046ab10  – loads a shape file, checks magic 0x53484c54 ("TLHS")
    FUN_0046afe0  – per-block fix-up:
                      * block list at base+0x24, count at base+0x18
                      * base+0x1c is a y offset (stored positive, negated on load)
                      * base+0x20 is a second offset
                      * each block = sequence of segments [u16 A, u16 B, B u16 pixels]
                        terminated by A == 0xFFFF; the fix-up swaps A/B and adds
                        the y offset to A, so the loaded segment is
                        [count, y, count x u16 palette index]
    FUN_0046ca40  – replaces every u16 palette index with LUT[index]

This module implements the file-side layout and renders each block as a row
strip, which is what the loaded representation describes.
"""

from __future__ import annotations

import os
import struct
import sys

from PIL import Image

MAGIC = b"TLHS"


class Shp:
    def __init__(self, path: str):
        self.path = path
        self.data = open(path, "rb").read()
        if self.data[:4] != MAGIC:
            raise ValueError(f"{path}: not a TLHS file")
        (self.version, self.kind, self.f0c, self.h10, self.h14,
         self.block_count, self.y_offset, self.x_offset) = struct.unpack_from("<8I", self.data, 4)
        self.offsets = list(struct.unpack_from(f"<{self.block_count}I", self.data, 0x24)) \
            if self.block_count else []

    def blocks(self):
        """Yield (index, [segments]) where a segment is (y, count, pixels)."""
        for bi, off in enumerate(self.offsets):
            pos = off
            segs = []
            while pos + 4 <= len(self.data):
                a, b = struct.unpack_from("<HH", self.data, pos)
                if a == 0xFFFF:
                    break
                if pos + 4 + 2 * b > len(self.data):
                    break
                pixels = list(struct.unpack_from(f"<{b}H", self.data, pos + 4)) if b else []
                segs.append((a, b, pixels))
                pos += 4 + 2 * b
            yield bi, segs

    def stats(self):
        max_idx = 0
        total = 0
        ys = []
        for _, segs in self.blocks():
            for a, b, px in segs:
                total += b
                ys.append(a)
                if px:
                    max_idx = max(max_idx, max(px))
        return {"blocks": len(self.offsets), "segments": len(ys), "pixels": total,
                "max_index": max_idx, "y_range": (min(ys), max(ys)) if ys else None}


def render(shp: Shp, palette: list[tuple[int, int, int]], bg=(0, 0, 0)) -> Image.Image:
    """Render the shape: every segment is a horizontal run at row y."""
    width = max((b for _, segs in shp.blocks() for _, b, _ in segs), default=0)
    height = (max(a for _, segs in shp.blocks() for a, _, _ in segs) + 1) if shp.offsets else 1
    width = max(width, 1)
    height = max(height, 1)
    img = Image.new("RGB", (width, height), bg)
    px = img.load()
    for _, segs in shp.blocks():
        for a, b, pixels in segs:
            y = a
            for x, idx in enumerate(pixels):
                if idx < len(palette):
                    px[x, y] = palette[idx]
    return img


def load_static_palette(exe_path: str, va: int = 0x4A5AD0, count: int = 256):
    """Read the 256-entry RGB555 table that sits at `va` in the executable."""
    import peutil
    pe = peutil.PE(exe_path)
    out = []
    for i in range(count):
        v = struct.unpack("<H", pe.read_va(va + i * 2, 2))[0]
        r = (v >> 10) & 0x1F
        g = (v >> 5) & 0x1F
        b = v & 0x1F
        out.append((r * 255 // 31, g * 255 // 31, b * 255 // 31))
    return out


def grey_palette(count: int = 256):
    return [(i * 255 // (count - 1),) * 3 for i in range(count)]


def main() -> None:
    shp_path = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else "out.png"
    palette_mode = sys.argv[3] if len(sys.argv) > 3 else "static"
    exe = r"C:\port\sanguo\game\SANGO2.EXE"

    shp = Shp(shp_path)
    print(shp_path, shp.stats())
    if palette_mode == "static":
        pal = load_static_palette(exe)
    elif palette_mode == "grey":
        pal = grey_palette()
    else:
        pal = grey_palette()
    img = render(shp, pal)
    img.save(out_path)
    print(f"wrote {out_path} size={img.size}")


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
