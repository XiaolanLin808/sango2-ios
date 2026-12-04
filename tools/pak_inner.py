"""Decode the secondary index that sits inside SANGO2.PAK.

The 64-byte record index at the end of the PAK only describes the
Shape/Sound/Script members.  Immediately before it there is a second array of
64-byte records that describes a 3 MB blob starting at file offset 0x18; that
blob holds the game's INI-style data files (Sango.ini, Things.ini, Magic.ini,
Message.ini, Times*.ini, Sango.idx, ...) plus the five bitmap fonts.

Record layout (same as the outer index):
    +0x00 u32 size, +0x04 u32 offset, +0x08 u8[16], +0x18 char[32] path

IMPORTANT: the inner index stores ABSOLUTE file offsets (not offsets relative
to some blob base).  Proof: SANGO.INI's record says off=0x14f7f3 and the byte
"[SYSTEM]" is at exactly 0x14f7f3 in the file; COMBINE.INI's record says
off=0x18 and the file starts with "[SHAPE]" at 0x18.  An earlier version of
this script added 0x40 to every offset, which shifted every data file (and
therefore every bitmap font) by 40 bytes.

Usage:
    python pak_inner.py <pak> [outdir]
"""

from __future__ import annotations

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak_extract import parse  # noqa: E402

OUTER_NAME_OFF = 0x18
REC = 0x40
COUNT = 15


def main() -> None:
    pak = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sango2\Sango2.PAK"
    outdir = sys.argv[2] if len(sys.argv) > 2 else None
    data, total, records, first_base = parse(pak)

    # the inner index is the block right before the outer index
    inner_start = first_base - REC * COUNT
    print(f"outer index at 0x{first_base:x}; inner index candidate at 0x{inner_start:x}")
    print(f"{'offset':>10} {'size':>10}  name")
    entries = []
    for i in range(COUNT):
        base = inner_start + i * REC
        size, off = struct.unpack_from("<II", data, base)
        name = data[base + OUTER_NAME_OFF: base + REC].split(b"\x00")[0].decode("latin-1")
        entries.append((size, off, name))
        print(f"{off:>10} {size:>10}  {name}")

    if not outdir:
        return

    os.makedirs(outdir, exist_ok=True)
    for size, off, name in entries:
        if not name:
            continue
        assert 0 <= off and off + size <= total, (name, hex(off), size)
        blob = data[off: off + size]
        dest = os.path.join(outdir, name.replace("\\", os.sep))
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        with open(dest, "wb") as fh:
            fh.write(blob)
        print(f"  wrote {dest} ({size} bytes @ 0x{off:x})  head={blob[:16].hex(' ')}")


if __name__ == "__main__":
    main()
