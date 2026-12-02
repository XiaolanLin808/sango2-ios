"""Render one sprite under several candidate colour encodings, side by side.

Used to settle the TLHS pixel format empirically: the fix-up pass in
FUN_0046afe0 and the component extraction in FUN_0046d330 both point at
RGB565, but the picture has to look like the original game art.
"""

from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp_decode import Shp  # noqa: E402

OUT = r"C:\port\sanguo\analysis\color_compare.png"


def enc_rgb555_rhigh(v):
    return ((v >> 10) & 0x1F, (v >> 5) & 0x1F, v & 0x1F)


def enc_rgb565(v):
    return ((v >> 11) & 0x1F, (v >> 6) & 0x1F, (v >> 1) & 0x1F)


def enc_rgb565_b0(v):
    """R 11..15, G 5..10, B 0..4 (the layout implied by FUN_0046d330)."""
    return ((v >> 11) & 0x1F, (v >> 5) & 0x1F, v & 0x1F)


def enc_bgr555_rlow(v):
    return (v & 0x1F, (v >> 5) & 0x1F, (v >> 10) & 0x1F)


def enc_rgb565_bgr(v):
    return ((v >> 1) & 0x1F, (v >> 6) & 0x1F, (v >> 11) & 0x1F)


ENCODINGS = [
    ("rgb555 R-high", enc_rgb555_rhigh),
    ("rgb565", enc_rgb565),
    ("rgb565 B@0", enc_rgb565_b0),
    ("rgb555 R-low", enc_bgr555_rlow),
    ("bgr565", enc_rgb565_bgr),
]


def scale(rgb, factor=8):
    return tuple(min(255, c * factor) for c in rgb)


def render(shp: Shp, encoder) -> Image.Image:
    width = max([shp.width] + [s[0] + s[1] for _, segs in shp.rows() for s in segs])
    height = max(shp.row_count, 1)
    img = Image.new("RGB", (max(width, 1), max(height, 1)), (24, 24, 32))
    px = img.load()
    for y, segs in shp.rows():
        for x, count, colours in segs:
            for i, v in enumerate(colours):
                if v == 0x7FFF:
                    continue
                xx = x + i
                if 0 <= xx < img.width:
                    px[xx, y] = scale(encoder(v))
    return img


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\assets\Shape\Map\ChinaMap.SHP"
    crop_box = None
    if len(sys.argv) > 3:
        crop_box = tuple(int(x) for x in sys.argv[2].split(","))
        out = sys.argv[3]
    else:
        out = OUT

    shp = Shp(src)
    tiles = []
    for label, encoder in ENCODINGS:
        img = render(shp, encoder)
        if crop_box:
            img = img.crop(crop_box)
        img = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
        tiles.append((label, img))
        print(f"{label:<14} {img.size}")

    pad = 4
    label_h = 16
    w = max(t.width for _, t in tiles)
    h = sum(t.height + label_h + pad for _, t in tiles)
    sheet = Image.new("RGB", (w, h), (12, 12, 16))
    draw = ImageDraw.Draw(sheet)
    y = 0
    for label, t in tiles:
        draw.text((4, y + 2), label, fill=(255, 255, 0))
        y += label_h
        sheet.paste(t, (0, y))
        y += t.height + pad
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
