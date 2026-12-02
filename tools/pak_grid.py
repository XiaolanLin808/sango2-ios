"""Locate the SANGO2.PAK index grid empirically and report the record layout."""

from __future__ import annotations

import collections
import re
import struct
import sys


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK"
    data = open(path, "rb").read()
    total = len(data)

    tail_start = max(0, total - 8 * 1024 * 1024)
    pat = re.compile(rb"[A-Za-z0-9_][A-Za-z0-9_ .\\-]{3,60}\.[A-Za-z0-9]{2,4}")
    hits = [(m.start(), m.group().decode("latin-1")) for m in pat.finditer(data, tail_start)]
    # keep only names with a directory component
    hits = [h for h in hits if "\\" in h[1]]
    print(f"name-like hits in tail: {len(hits)}; first={hits[0] if hits else None}; last={hits[-1] if hits else None}")

    if not hits:
        return

    # For each candidate offset of the name field inside a 64-byte record,
    # test whether the implied (size, offset) u32 pair is plausible.
    for name_delta in range(0, 0x40):
        bases = [p - name_delta for p, _ in hits]
        # all bases must be congruent mod 64
        residues = {b % 64 for b in bases}
        if len(residues) != 1:
            continue
        # test a sample of records for plausibility
        ok = 0
        tested = 0
        for b in bases[:: max(1, len(bases) // 500)]:
            if b < 0:
                continue
            tested += 1
            sz = struct.unpack_from("<I", data, b)[0]
            off = struct.unpack_from("<I", data, b + 4)[0]
            if 0 < off < total and 0 < sz < total and off + sz <= total:
                ok += 1
        if tested and ok / tested > 0.9:
            print(f"[candidate] name at record+0x{name_delta:02x}, residue={residues.pop()}, plausible={ok}/{tested}")

    # Detailed dump using the best candidate found manually below.
    name_delta = 0x10
    bases = [p - name_delta for p, _ in hits]
    bases = sorted(set(bases))
    print(f"\nrecords with name at +0x{name_delta:02x}: {len(bases)}")
    print("first 8:")
    for b in bases[:8]:
        sz, off = struct.unpack_from("<II", data, b)
        nm = data[b + name_delta: b + 0x40].split(b"\x00")[0].decode("latin-1")
        print(f"  base=0x{b:08x} size={sz:<10} off=0x{off:08x} name={nm}")
    print("last 4:")
    for b in bases[-4:]:
        sz, off = struct.unpack_from("<II", data, b)
        nm = data[b + name_delta: b + 0x40].split(b"\x00")[0].decode("latin-1")
        print(f"  base=0x{b:08x} size={sz:<10} off=0x{off:08x} name={nm}")

    sizes = [struct.unpack_from("<I", data, b)[0] for b in bases]
    offs = [struct.unpack_from("<I", data, b + 4)[0] for b in bases]
    print(f"\nsize: min={min(sizes)} max={max(sizes)} sum={sum(sizes)}")
    print(f"off : min={min(offs)} max={max(offs)}")
    inrange = sum(1 for b in bases if struct.unpack_from("<I", data, b + 4)[0] + struct.unpack_from("<I", data, b)[0] <= total)
    print(f"records with off+size<=file: {inrange}/{len(bases)}")
    mono = sum(1 for a, b in zip(offs, offs[1:]) if b >= a)
    print(f"ascending offsets: {mono}/{len(offs)-1}")


if __name__ == "__main__":
    main()
