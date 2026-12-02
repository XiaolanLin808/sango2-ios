"""Parse and extract SANGO2.PAK.

Index layout (validated empirically on SANGO2.PAK, 117,393,713 bytes):

  container header at file offset 0 : magic "PAKSZ+" ...
  index block at the end of the file  : array of 64-byte records

  record +0x00  u32  member size (bytes stored in the PAK)
  record +0x04  u32  member offset (absolute file offset)
  record +0x08  u8[16] unknown metadata (all zero in this build)
  record +0x18  char[32] member path, NUL padded, backslash separated
  record +0x38  u8[8]  unknown trailer

Usage:
  python pak_extract.py <pak> --list
  python pak_extract.py <pak> --extract <outdir> [--filter substring]
"""

from __future__ import annotations

import collections
import os
import re
import struct
import sys

NAME_OFF = 0x18
REC_SIZE = 0x40


def find_index(data: bytes):
    total = len(data)
    tail_start = max(0, total - 16 * 1024 * 1024)
    pat = re.compile(rb"[A-Za-z0-9_][A-Za-z0-9_ .\\-]{3,60}\.[A-Za-z0-9]{2,4}")
    names = []
    for m in pat.finditer(data, tail_start):
        nm = m.group().decode("latin-1")
        if "\\" in nm:
            names.append((m.start(), nm))
    if not names:
        raise SystemExit("no index names found")

    best = None
    for delta in range(REC_SIZE):
        bases = [p - delta for p, _ in names]
        residues = {b % REC_SIZE for b in bases}
        if len(residues) != 1:
            continue
        ok = tested = 0
        for b in bases[:: max(1, len(bases) // 400)]:
            if b < 0:
                continue
            tested += 1
            sz, off = struct.unpack_from("<II", data, b)
            if 0 < off < total and 0 < sz < total and off + sz <= total:
                ok += 1
        if tested and ok / tested > 0.95:
            best = (delta, min(bases))
            break
    if best is None:
        raise SystemExit("index layout not confirmed")
    delta, first_base = best
    if delta != NAME_OFF:
        print(f"[warn] derived name offset 0x{delta:x} differs from expected 0x{NAME_OFF:x}")
    return delta, first_base


def parse(path: str):
    data = open(path, "rb").read()
    total = len(data)
    delta, first_base = find_index(data)
    records = []
    pos = first_base
    while pos + REC_SIZE <= total:
        sz, off = struct.unpack_from("<II", data, pos)
        meta = data[pos + 8: pos + 0x18]
        nm = data[pos + delta: pos + REC_SIZE].split(b"\x00")[0].decode("latin-1")
        trailer = data[pos + 0x38: pos + 0x40]
        if not nm and sz == 0 and off == 0:
            pos += REC_SIZE
            continue
        records.append({"size": sz, "offset": off, "meta": meta,
                        "name": nm, "trailer": trailer, "rec": pos})
        pos += REC_SIZE
    return data, total, records, first_base


def main() -> None:
    pak = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "--list"
    data, total, records, first_base = parse(pak)

    print(f"pak={pak} size={total}")
    print(f"index starts at 0x{first_base:x}; {len(records)} records; "
          f"index bytes={total - first_base}")
    print(f"header bytes: {data[:64].hex(' ')}")

    magic_of = collections.Counter()
    for r in records:
        magic_of[data[r["offset"]: r["offset"] + 4]] += 1
    print("payload magic histogram:", [(m.hex(), c) for m, c in magic_of.most_common(10)])

    dirs = collections.Counter(r["name"].split("\\")[0] for r in records)
    print("directories:", dirs.most_common())

    if mode == "--list":
        for r in records:
            print(f"0x{r['offset']:08x} {r['size']:>10} {r['name']}")
        return

    outdir = sys.argv[3]
    filt = sys.argv[4].lower() if len(sys.argv) > 4 else ""
    os.makedirs(outdir, exist_ok=True)
    written = 0
    total_out = 0
    for r in records:
        if filt and filt not in r["name"].lower():
            continue
        dest = os.path.join(outdir, r["name"].replace("\\", os.sep))
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data[r["offset"]: r["offset"] + r["size"]])
        written += 1
        total_out += r["size"]
    print(f"extracted {written} files ({total_out} bytes) into {outdir}")


if __name__ == "__main__":
    main()
