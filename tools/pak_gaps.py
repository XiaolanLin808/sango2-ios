"""Report the byte ranges of SANGO2.PAK that are *not* covered by the index.

The 64-byte index only describes the Shape/Sound/Script members; the container
also carries unindexed blobs (the game's configuration files, for example).
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak_extract import parse  # noqa: E402


def main() -> None:
    pak = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK"
    data, total, records, first_base = parse(pak)
    members = sorted(((r["offset"], r["offset"] + r["size"], r["name"]) for r in records))
    # the payload region ends where the index starts
    members = [m for m in members if m[0] < first_base]

    gaps = []
    cursor = 0x40  # after the container header
    for start, end, name in members:
        if start > cursor:
            gaps.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < first_base:
        gaps.append((cursor, first_base))

    print(f"{len(gaps)} unindexed ranges")
    for start, end in gaps:
        blob = data[start:end]
        strings = re.findall(rb"[\x20-\x7e]{4,120}", blob)
        print(f"\n0x{start:08x}-0x{end:08x}  ({end-start} bytes)")
        if strings:
            for s in strings[:12]:
                print("   ", s.decode("latin-1"))
        else:
            print("    ", blob[:48].hex(" "))

    # how big are the gaps in total?
    total_gap = sum(e - s for s, e in gaps)
    print(f"\ntotal unindexed bytes: {total_gap}")


if __name__ == "__main__":
    main()
