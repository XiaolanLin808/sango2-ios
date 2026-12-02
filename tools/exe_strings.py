"""Dump printable strings and search for format markers in the game executable.

Usage: python exe_strings.py <exe> [--out file] [--min N] [--find NEEDLE ...]
"""

from __future__ import annotations

import re
import sys


def main() -> None:
    args = sys.argv[1:]
    path = args[0]
    out = None
    minlen = 4
    needles = []
    i = 1
    while i < len(args):
        if args[i] == "--out":
            out = args[i + 1]
            i += 2
        elif args[i] == "--min":
            minlen = int(args[i + 1])
            i += 2
        elif args[i] == "--find":
            needles.append(args[i + 1].encode("latin-1"))
            i += 2
        else:
            i += 1

    data = open(path, "rb").read()
    print(f"# file={path} size={len(data)}")

    for needle in needles:
        pos = 0
        found = []
        while True:
            p = data.find(needle, pos)
            if p < 0:
                break
            found.append(p)
            pos = p + 1
            if len(found) > 200:
                break
        print(f"# find {needle!r}: {len(found)} hits -> {found[:40]}")

    # ASCII strings
    ascii_re = re.compile(rb"[\x20-\x7e]{%d,}" % minlen)
    lines = []
    for m in ascii_re.finditer(data):
        lines.append((m.start(), m.group().decode("latin-1")))

    # GBK-ish strings: lead byte 0x81-0xFE followed by 0x40-0xFE
    gbk_re = re.compile(rb"(?:[\x81-\xfe][\x40-\xfe]){2,}")
    gbk = []
    for m in gbk_re.finditer(data):
        try:
            txt = m.group().decode("gbk")
        except UnicodeDecodeError:
            continue
        gbk.append((m.start(), txt))

    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(f"# ASCII strings ({len(lines)}) and GBK strings ({len(gbk)}) from {path}\n")
            for off, s in lines:
                f.write(f"0x{off:08x} A {s}\n")
            for off, s in gbk:
                f.write(f"0x{off:08x} C {s}\n")
        print(f"# wrote {out}: {len(lines)} ascii + {len(gbk)} gbk strings")
    else:
        for off, s in lines[:400]:
            print(f"0x{off:08x} A {s}")
        for off, s in gbk[:100]:
            print(f"0x{off:08x} C {s}")


if __name__ == "__main__":
    main()
