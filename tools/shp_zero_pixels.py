"""Visualise where the 0x0000 pixels sit inside a TLHS sprite.

If 0x0000 is a transparency key it will outline the silhouette; if it is a
real colour it will be the sprite's own black (mane, hooves, …).
"""

from __future__ import annotations

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp_decode import Shp, rgb565  # noqa: E402

OUT = r"C:\port\sanguo\analysis\zero_pixels.png"


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\assets\Shape\force\SHOR0009.SHP"
    out = sys.argv[2] if len(sys.argv) > 2 else OUT
    shp = Shp(src)

    width = max([shp.width] + [s[0] + s[1] for _, segs in shp.rows() for s in segs])
    height = max(shp.row_count, 1)
    img = Image.new("RGB", (width, height), (0, 140, 255))
    px = img.load()

    for y, segs in shp.rows():
        for x, count, colours in segs:
            for i, v in enumerate(colours):
                xx = x + i
                if 0 <= xx < width:
                    px[xx, y] = (255, 0, 255) if v == 0 else rgb565(v)

    scale = max(1, 900 // height)
    img = img.resize((width * scale, height * scale), Image.NEAREST)
    img.save(out)
    print(f"wrote {out} {img.size}  (magenta = 0x0000, blue = not covered by any run)")


if __name__ == "__main__":
    main()
