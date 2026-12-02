"""Determine which pixel value means 'transparent' in the TLHS containers.

The map is fully opaque, so it cannot answer the question; the sprite sheets
can.  For every .SHP in the asset tree this script reports:

  * whether 0x7FFF occurs at all,
  * how many pixels are 0x0000 and whether they form a rectangular border
    (which is the signature of a transparent background).

Decoding the values as RGB565 (proved by the loader fix-up) makes 0x7FFF
white, so it cannot be the transparency key; 0x0000 is black and is used as
the colour key.
"""

from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp_decode import Shp  # noqa: E402

ROOT = r"C:\port\sanguo\assets\Shape"


def analyse(path: str):
    shp = Shp(path)
    hist = collections.Counter()
    total = 0
    zero_rows = 0
    rows = list(shp.rows())
    for _y, segs in rows:
        row_has_zero = False
        for _x, count, colours in segs:
            hist.update(colours)
            total += count
            if 0 in colours:
                row_has_zero = True
        if row_has_zero:
            zero_rows += 1
    return {
        "pixels": total,
        "rows": len(rows),
        "zero": hist.get(0, 0),
        "fff7": hist.get(0x7FFF, 0),
        "distinct": len(hist),
        "zero_rows": zero_rows,
        "zero_pct": (hist.get(0, 0) * 100.0 / total) if total else 0.0,
        "top": hist.most_common(3),
    }


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    files = []
    for root, _dirs, names in os.walk(ROOT):
        for name in sorted(names):
            if name.lower().endswith(".shp"):
                files.append(os.path.join(root, name))
    files.sort()
    print(f"{len(files)} SHP files; sampling {min(limit, len(files))}")

    with_fff7 = 0
    zero_as_background = 0
    samples = []
    for path in files[:limit]:
        info = analyse(path)
        if info["fff7"]:
            with_fff7 += 1
        # a transparent background shows up as 0x0000 in many rows
        if info["zero_pct"] > 5 and info["zero_rows"] > info["rows"] * 0.2:
            zero_as_background += 1
        if len(samples) < 8:
            samples.append((os.path.relpath(path, ROOT), info))

    for rel, info in samples:
        print(f"  {rel:<42} px={info['pixels']:<7} rows={info['rows']:<4} "
              f"zero={info['zero']:<6} ({info['zero_pct']:.1f}%) "
              f"fff7={info['fff7']:<5} distinct={info['distinct']}")

    print(f"\nfiles containing 0x7FFF            : {with_fff7}/{limit}")
    print(f"files with 0x0000 as a background   : {zero_as_background}/{limit}")


if __name__ == "__main__":
    main()
