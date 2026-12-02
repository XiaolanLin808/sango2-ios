"""Parse the SANGO2.PAK index and validate the record layout.

Layout hypothesis (derived from the file tail):
  record = 64 bytes
      +0x00 u32 size      (stored/compressed length of the member)
      +0x04 u32 offset    (absolute byte offset of the member in the PAK)
      +0x08 u8[8]         (unknown / padding)
      +0x10 char name[48] (NUL-padded, backslash separated path)

The script validates every record against the file size and reports which
payloads look like plain (uncompressed) formats versus compressed blobs.
"""

from __future__ import annotations

import collections
import re
import struct
import sys

NAME_OFF = 0x10
REC_SIZE = 0x40


def parse(path: str):
    data = open(path, "rb").read()
    total = len(data)

    # Locate the index: the last N records all carry a name in the name field.
    def name_at(off: int) -> str:
        raw = data[off + NAME_OFF: off + REC_SIZE]
        return raw.split(b"\x00")[0].decode("latin-1")

    # find start of index by scanning backwards over 64-byte aligned records
    # whose name field looks like a path.
    end = total
    # align to record grid: try each of the 64 possible phase offsets
    best = None
    for phase in range(REC_SIZE):
        start = end - phase
        # walk back while records look valid
        pos = start
        count = 0
        while pos - REC_SIZE >= 0:
            rec = pos - REC_SIZE
            nm = name_at(rec)
            sz = struct.unpack_from("<I", data, rec)[0]
            off = struct.unpack_from("<I", data, rec + 4)[0]
            if not nm or ("\\" not in nm and "." not in nm):
                break
            if sz == 0 and off == 0:
                break
            if off >= total:
                break
            count += 1
            pos = rec
        if count > 1000 and (best is None or count > best[0]):
            best = (count, pos, phase)

    if not best:
        raise SystemExit("index layout not confirmed")

    count, index_start, phase = best
    print(f"index: {count} records, starts at 0x{index_start:x}, phase={phase}")

    records = []
    pos = index_start
    while pos + REC_SIZE <= total:
        sz = struct.unpack_from("<I", data, pos)[0]
        off = struct.unpack_from("<I", data, pos + 4)[0]
        extra = data[pos + 8: pos + 0x10]
        nm = name_at(pos)
        records.append({"size": sz, "offset": off, "extra": extra, "name": nm, "rec": pos})
        pos += REC_SIZE

    bad = [r for r in records if r["offset"] + r["size"] > total]
    print(f"records parsed: {len(records)}  out-of-range: {len(bad)}")
    if bad[:3]:
        print("  first bad:", bad[:3])

    dirs = collections.Counter(r["name"].split("\\")[0] for r in records)
    print("top-level buckets:", dirs.most_common(20))
    exts = collections.Counter(r["name"].rsplit(".", 1)[-1].upper() for r in records if "." in r["name"])
    print("extensions:", exts.most_common(20))

    print("\nfirst 12 records:")
    for r in records[:12]:
        print(f"  0x{r['offset']:08x} +{r['size']:<10} {r['name']}")

    print("\nlast 6 records:")
    for r in records[-6:]:
        print(f"  0x{r['offset']:08x} +{r['size']:<10} {r['name']}")

    # payload shape sampling
    magic_counts = collections.Counter()
    for r in records[:2000]:
        chunk = data[r["offset"]: r["offset"] + 8]
        magic_counts[chunk[:4]] += 1
    print("\nfirst-4-byte payload histogram (first 2000 records):")
    for m, c in magic_counts.most_common(12):
        print(f"  {m!r}: {c}")

    # Check ordering: are offsets ascending?
    asc = sum(1 for a, b in zip(records, records[1:]) if b["offset"] >= a["offset"])
    print(f"\nascending offsets: {asc}/{len(records)-1}")

    # Zero-sized / duplicate names
    zero = sum(1 for r in records if r["size"] == 0)
    dup = len(records) - len({r["name"] for r in records})
    print(f"zero-size records: {zero}; duplicate names: {dup}")
    return records, data


if __name__ == "__main__":
    parse(sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK")
