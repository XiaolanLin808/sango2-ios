"""Structural probe for the SANGO2.PAK index (tail of file).

The container starts with the magic "PAKSZ+" and ends with an index whose
names appear on a 64-byte stride.  This script locates that table and prints
candidate fixed-size records around it so the layout can be reconstructed.
"""

from __future__ import annotations

import re
import struct
import sys


def hexdump(data: bytes, base: int, width: int = 16) -> str:
    out = []
    for i in range(0, len(data), width):
        chunk = data[i:i + width]
        hexs = " ".join(f"{b:02x}" for b in chunk)
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        out.append(f"{base + i:012x}  {hexs:<47}  |{text}|")
    return "\n".join(out)


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK"
    data = open(path, "rb").read()
    total = len(data)
    print(f"size={total}")

    # every backslash-name occurrence (the index names)
    names = [(m.start(), m.group().decode("latin-1"))
             for m in re.finditer(rb"[\x20-\x7e]{2,60}\\[\x20-\x7e]{1,40}", data)]
    print(f"backslash-name hits: {len(names)}")
    if not names:
        return
    first, last = names[0][0], names[-1][0]
    print(f"first={first} ({names[0][1]})  last={last} ({names[-1][1]})")
    strides = {}
    for (a, _), (b, _) in zip(names, names[1:]):
        strides[b - a] = strides.get(b - a, 0) + 1
    print("stride histogram:", sorted(strides.items(), key=lambda kv: -kv[1])[:8])

    print("\n--- 512 bytes before first index name ---")
    print(hexdump(data[max(0, first - 512):first], max(0, first - 512)))
    print("\n--- first 512 bytes of index region ---")
    print(hexdump(data[first:first + 512], first))
    print("\n--- last 512 bytes of file ---")
    print(hexdump(data[total - 512:], total - 512))

    # Try to interpret records of stride S ending in the name field.
    S = 64
    print(f"\n--- assuming {S}-byte records (name at offset {S - 32}) ---")
    base = first - (S - 32)
    for i in range(4):
        rec = data[base + i * S: base + (i + 1) * S]
        if len(rec) < S:
            break
        u32 = struct.unpack_from("<8I", rec)
        u64 = struct.unpack_from("<4Q", rec)
        print(f"rec{i}: u32={u32}")
        print(f"       u64={u64}  ascii={rec[32:].split(b'\\x00')[0]!r}")


if __name__ == "__main__":
    main()
