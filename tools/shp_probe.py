"""Structural probe for the TLHS (.SHP) sprite container.

Hypothesis under test (from raw headers):

    +0x00 char[4] "TLHS"
    +0x04 u32     version / flags (0)
    +0x08 u32     kind (2)
    +0x0c u32     ?
    +0x10 u32     ?            (0 for Default.SHP, 2016 for Rain001.SHP)
    +0x14 u32     ?            (8 / 14)
    +0x18 u32     ?            (9 / 31)
    +0x1c u32     ?            (3 / 7)
    +0x20 u32     table count  (4 / 15)
    +0x24 u32[]   ascending table (offsets / dimensions)

The script checks invariants over every .SHP in the extracted tree so the
layout can be fixed before writing a converter.
"""

from __future__ import annotations

import collections
import glob
import os
import struct
import sys


def u32s(data: bytes, count: int, off: int = 0):
    return list(struct.unpack_from(f"<{count}I", data, off))


def probe(path: str) -> dict:
    data = open(path, "rb").read()
    if data[:4] != b"TLHS":
        return {}
    size = len(data)
    h = u32s(data, 12)
    info = {
        "path": path,
        "size": size,
        "h4": h[1], "h8": h[2], "hc": h[3], "h10": h[4],
        "h14": h[5], "h18": h[6], "h1c": h[7], "h20": h[8],
    }
    # find the ascending run of u32 starting at 0x24
    run = []
    pos = 0x24
    while pos + 4 <= size:
        v = struct.unpack_from("<I", data, pos)[0]
        if v == 0xFFFFFFFF:
            break
        if run and v <= run[-1]:
            break
        run.append(v)
        pos += 4
    info["ascending_run_len"] = len(run)
    info["ascending_run_last"] = run[-1] if run else None
    info["first_after_run"] = struct.unpack_from("<I", data, pos)[0] if pos + 4 <= size else None
    info["h20_equals_run"] = (len(run) == h[8])
    info["h18_equals_run"] = (len(run) == h[6])
    info["tail_ff"] = data[pos:].count(b"\xff")
    return info


def main() -> None:
    root = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\assets\Shape"
    files = glob.glob(os.path.join(root, "**", "*.SHP"), recursive=True) + \
        glob.glob(os.path.join(root, "**", "*.shp"), recursive=True)
    files = sorted(set(files))
    print(f"probing {len(files)} SHP files")
    rows = []
    for f in files:
        r = probe(f)
        if r:
            rows.append(r)
    print(f"parsed {len(rows)}")

    print("\nheader field distinct values (field: value -> count)")
    for key in ("h4", "h8", "hc", "h10", "h14", "h18", "h1c", "h20"):
        c = collections.Counter(r[key] for r in rows)
        print(f"  {key}: {c.most_common(8)}")

    eq20 = sum(1 for r in rows if r["h20_equals_run"])
    eq18 = sum(1 for r in rows if r["h18_equals_run"])
    print(f"\nascenting-run length == h20 : {eq20}/{len(rows)}")
    print(f"ascending-run length == h18 : {eq18}/{len(rows)}")

    print("\nsample rows:")
    for r in rows[:15]:
        print("  {size:>8} h10={h10:<8} h14={h14:<5} h18={h18:<5} h1c={h1c:<4} h20={h20:<4} "
              "run={ascending_run_len:<4} last={ascending_run_last} after={first_after_run} "
              "ff_tail={tail_ff} :: {path}".format(**r))

    # relation between the ascending table and the file size
    print("\nchecking table/size relations")
    rel = collections.Counter()
    for r in rows:
        last = r["ascending_run_last"]
        if last is None:
            continue
        rel["last+4==size" if last + 4 == r["size"] else
            "last==size" if last == r["size"] else
            "last<size" if last < r["size"] else "last>size"] += 1
    print(" ", dict(rel))

    print("\nfiles where run length != h20 (first 10):")
    n = 0
    for r in rows:
        if not r["h20_equals_run"]:
            print(f"  {r['size']:>8} h18={r['h18']} h1c={r['h1c']} h20={r['h20']} run={r['ascending_run_len']} :: {r['path']}")
            n += 1
            if n >= 10:
                break


if __name__ == "__main__":
    main()
