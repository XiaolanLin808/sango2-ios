"""Dump the raw bytes of the first blocks of a TLHS file for manual decoding."""

from __future__ import annotations

import struct
import sys


def main() -> None:
    path = sys.argv[1]
    nblocks = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    span = int(sys.argv[3]) if len(sys.argv) > 3 else 48
    data = open(path, "rb").read()
    (ver, kind, f0c, h10, h14, count, yoff, xoff) = struct.unpack_from("<8I", data, 4)
    print(f"{path}: size={len(data)} ver={ver} kind={kind} f0c={f0c} h10={h10} h14={h14} "
          f"blocks={count} yoff={yoff} xoff={xoff}")
    offs = struct.unpack_from(f"<{count}I", data, 0x24)
    print("block offsets:", [hex(o) for o in offs[:12]], "...")
    for i, off in enumerate(offs[:nblocks]):
        chunk = data[off:off + span]
        hx = " ".join(f"{b:02x}" for b in chunk)
        u16s = struct.unpack_from(f"<{len(chunk)//2}H", chunk)
        print(f"\nblock {i} @0x{off:x}")
        print("  hex:", hx)
        print("  u16:", [f"{v:04x}" for v in u16s[:16]])
        print("  u8 :", list(chunk[:32]))


if __name__ == "__main__":
    main()
