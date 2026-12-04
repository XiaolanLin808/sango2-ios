"""Reports colour histograms per region of a captured frame."""
from __future__ import annotations

import collections
import sys

from PIL import Image

path = sys.argv[1] if len(sys.argv) > 1 else "Screenshots/frame.png"
im = Image.open(path).convert("RGB")
W, H = im.size
px = im.load()

regions = {
    "panel(0..139,0..333)": (0, 0, 140, 333),
    "map(139..639,0..410)": (139, 0, 640, 410),
    "infobar(0..640,333..480)": (0, 333, 640, 480),
    "stats_left(140..313,385..425)": (140, 385, 314, 425),
    "stats_mid(314..475,385..425)": (314, 385, 476, 425),
    "stats_right(476..640,385..425)": (476, 385, 640, 425),
    "list(17..97,56..336)": (17, 56, 97, 336),
}

for name, (x0, y0, x1, y1) in regions.items():
    hist = collections.Counter()
    for y in range(y0, min(y1, H)):
        for x in range(x0, min(x1, W)):
            hist[px[x, y]] += 1
    top = hist.most_common(6)
    print("%-32s %s" % (name, top))
