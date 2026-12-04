"""Dump and decode the Big5 / ASCII string tables embedded in Sango2.exe.

The game keeps its UI labels as raw Big5 bytes in the .data section.  This
walks the image, finds runs of printable Big5 (lead 0xA1-0xF9, trail
0x40-0x7E/0xA1-0xFE) and ASCII bytes, and decodes them.

Usage:
    python tools/exe_strings.py                 # every string
    python tools/exe_strings.py 0x48e000 0x490000   # only a VA range
    python tools/exe_strings.py --grep 選擇
"""
from __future__ import annotations

import re
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8")

EXE = r"C:\port\sango2\三国群英传2 原版修正版1.05+\Sango2.exe"
IMAGE_BASE = 0x400000


def sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    optsize = struct.unpack_from("<H", data, pe + 20)[0]
    opt = pe + 24
    sec = opt + optsize
    out = []
    for i in range(nsec):
        off = sec + i * 40
        name = data[off:off + 8].rstrip(b"\0").decode("latin1")
        vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", data, off + 8)
        out.append((name, vaddr, vsize, raddr, rsize))
    return out


def main():
    args = sys.argv[1:]
    grep = None
    if "--grep" in args:
        i = args.index("--grep")
        grep = args[i + 1]
        args = args[:i] + args[i + 2:]
    data = open(EXE, "rb").read()
    secs = sections(data)
    lo, hi = 0, len(data)
    if len(args) >= 2:
        lo_va, hi_va = int(args[0], 16), int(args[1], 16)
        for name, vaddr, vsize, raddr, rsize in secs:
            if name.startswith(".data"):
                lo = raddr + (lo_va - (IMAGE_BASE + vaddr))
                hi = raddr + (hi_va - (IMAGE_BASE + vaddr))
    elif len(args) == 1:
        va = int(args[0], 16)
        for name, vaddr, vsize, raddr, rsize in secs:
            if IMAGE_BASE + vaddr <= va < IMAGE_BASE + vaddr + vsize:
                lo = raddr + (va - (IMAGE_BASE + vaddr))
                hi = lo + 0x400

    # a Big5 char: lead A1-F9, trail 40-7E or A1-FE
    big5 = re.compile(rb"(?:[\xa1-\xf9][\x40-\x7e\xa1-\xfe])")
    i = lo
    seen = set()
    while i < hi:
        m = big5.match(data, i)
        if not m:
            i += 1
            continue
        # collect a run of Big5 chars (allow ASCII spaces between them)
        j = i
        chars = []
        while j < hi:
            if big5.match(data, j):
                chars.append(data[j:j + 2])
                j += 2
            elif data[j:j + 1] == b" " and j + 1 < hi and big5.match(data, j + 1):
                chars.append(b" ")
                j += 1
            else:
                break
        if len(chars) >= 2:
            raw = b"".join(chars)
            try:
                txt = raw.decode("big5")
            except UnicodeDecodeError:
                txt = raw.decode("big5", "replace")
            va = None
            for name, vaddr, vsize, raddr, rsize in secs:
                if raddr <= i < raddr + rsize:
                    va = IMAGE_BASE + vaddr + (i - raddr)
            key = (i, txt)
            if key not in seen:
                seen.add(key)
                if grep is None or grep in txt:
                    print("0x%08x  %-28s  %s" % (va if va else 0, raw.hex(" "), txt))
        i = max(j, i + 2)


if __name__ == "__main__":
    main()
