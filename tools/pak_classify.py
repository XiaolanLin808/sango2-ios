"""Classify every SANGO2.PAK member by payload magic and report the file kinds."""

from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak_extract import parse  # noqa: E402

MAGICS = {
    b"TLHS": "SHP shape (TLHS)",
    b"RIFF": "RIFF audio",
    b"Smart": "Smart Script (.SO)",
    b"\x00\x00\x02\x00": "Targa image (.tga, uncompressed RGB)",
    b"\x0a\x05\x01\x08": "custom texture/mask (.TEX/.MSK?)",
    b"BM": "Windows bitmap",
}


def main() -> None:
    pak = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK"
    data, total, records, first_base = parse(pak)
    by_magic = collections.defaultdict(list)
    for r in records:
        head = data[r["offset"]: r["offset"] + 4]
        by_magic[head].append(r)

    print(f"{'magic':<12} {'count':>6}  description")
    for magic, rs in sorted(by_magic.items(), key=lambda kv: -len(kv[1])):
        desc = MAGICS.get(magic, "unknown")
        print(f"{magic.hex(' '):<12} {len(rs):>6}  {desc}")

    print("\nexamples per class:")
    for magic, rs in by_magic.items():
        print(f"  {magic.hex(' ')} ({MAGICS.get(magic, 'unknown')}):")
        for r in rs[:6]:
            print(f"      {r['size']:>9}  {r['name']}")

    exts = collections.Counter(os.path.splitext(r["name"])[1].lower() for r in records)
    print("\nextensions:", dict(exts))


if __name__ == "__main__":
    main()
