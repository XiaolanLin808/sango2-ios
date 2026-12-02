"""Decode the secondary index that sits inside SANGO2.PAK.

The 64-byte record index at the end of the PAK only describes the
Shape/Sound/Script members.  Immediately before it there is a second array of
64-byte records that describes a 3 MB blob starting at file offset 0x40; that
blob holds the game's INI-style data files (Sango.ini, Things.ini, Magic.ini,
Message.ini, Times*.ini, Sango.idx, ...).

Record layout (same as the outer index):
    +0x00 u32 size, +0x04 u32 offset, +0x08 u8[16], +0x18 char[32] path
"""

from __future__ import annotations

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak_extract import parse  # noqa: E402

OUTER_NAME_OFF = 0x18
REC = 0x40


def main() -> None:
    pak = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK"
    outdir = sys.argv[2] if len(sys.argv) > 2 else None
    data, total, records, first_base = parse(pak)

    # the inner index is the block right before the outer index
    inner_start = first_base - 0x40 * 15
    print(f"outer index at 0x{first_base:x}; inner index candidate at 0x{inner_start:x}")
    print(f"{'offset':>10} {'size':>10}  name")
    entries = []
    for i in range(15):
        base = inner_start + i * REC
        size, off = struct.unpack_from("<II", data, base)
        name = data[base + OUTER_NAME_OFF: base + REC].split(b"\x00")[0].decode("latin-1")
        entries.append((size, off, name))
        print(f"{off:>10} {size:>10}  {name}")

    if outdir:
        os.makedirs(outdir, exist_ok=True)
        for size, off, name in entries:
            if not name:
                continue
            for base in (0x40, 0):
                blob = data[base + off: base + off + size]
                if len(blob) != size:
                    continue
                head = blob[: min(len(blob), 8192)]
                # text-ish: mostly printable ASCII / CR / LF / high bytes (GBK)
                printable = sum(1 for b in head if (32 <= b < 127) or b in (9, 10, 13) or b >= 0x80)
                if not head or printable / len(head) < 0.95:
                    continue
                dest = os.path.join(outdir, name.replace("\\", os.sep))
                os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.write(blob)
                print(f"  wrote {dest} ({size} bytes, base 0x{base:x})")
                break
            else:
                dest = os.path.join(outdir, name.replace("\\", os.sep))
                os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.write(data[0x40 + off: 0x40 + off + size])
                print(f"  wrote {dest} ({size} bytes, binary @ 0x{0x40 + off:x})")


if __name__ == "__main__":
    main()
