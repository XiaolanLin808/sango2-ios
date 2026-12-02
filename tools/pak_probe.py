"""Probe the SANGO2.PAK container: header layout, entry table and payload encodings.

This is a research probe: it prints candidate structure facts so the format can
be documented and re-implemented for the iOS port.
"""

from __future__ import annotations

import collections
import re
import struct
import sys


def hexdump(data: bytes, base: int = 0, width: int = 16, limit: int | None = None) -> str:
    out = []
    n = len(data) if limit is None else min(limit, len(data))
    for i in range(0, n, width):
        chunk = data[i:i + width]
        hexs = " ".join(f"{b:02x}" for b in chunk)
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        out.append(f"{base + i:08x}  {hexs:<{width * 3}} |{text}|")
    return "\n".join(out)


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.PAK"
    with open(path, "rb") as f:
        head = f.read(4096)
        f.seek(0, 2)
        total = f.tell()

    print(f"file: {path}  size={total}")
    print("--- first 512 bytes ---")
    print(hexdump(head, 0, limit=512))

    # Probe 1: does the file start with a count + table of (name, offset, size)?
    for endian, fmt in (("<", "<I"), (">", ">I")):
        count = struct.unpack_from(fmt, head, 0)[0]
        if 1 <= count <= 20000:
            print(f"[probe] first u32 as {endian} count = {count}")

    # Probe 2: ASCII/GBK names inside the first 64 KiB
    with open(path, "rb") as f:
        chunk = f.read(65536)
    names = re.findall(rb"[\x20-\x7e]{4,32}\.[A-Za-z0-9]{2,4}", chunk)
    print(f"[probe] {len(names)} dotted ASCII names in first 64 KiB; first 30: {[n.decode('latin-1') for n in names[:30]]}")

    # Probe 3: search whole file for common asset extensions and count
    ext_counts = collections.Counter()
    hits = {}
    with open(path, "rb") as f:
        data = f.read()
    for m in re.finditer(rb"[\x20-\x7e]{3,40}\.(bmp|BMP|map|MAP|wav|WAV|pal|PAL|ini|INI|dat|DAT|idx|IDX|txt|TXT|snd|SND|wav|mid|MID|ogg|mp3)", data):
        ext = m.group(1).decode("latin-1").lower()
        ext_counts[ext] += 1
        hits.setdefault(ext, []).append((m.start(), m.group(0).decode("latin-1")))
    print(f"[probe] extension hits across whole file: {dict(ext_counts)}")
    for ext, lst in hits.items():
        print(f"  {ext}: first 8 -> {lst[:8]}")

    # Probe 4: distinct high-frequency byte values (simple entropy smell)
    counts = collections.Counter(data)
    top = counts.most_common(8)
    print(f"[probe] most common bytes: {[(hex(b), c) for b, c in top]}")

    # Probe 5: does a readable region of Chinese/ASCII text exist?
    for needle in (b"Shape", b"Map", b"Sound", b"MUSIC", b"Battle", b"SANGO"):
        pos = data.find(needle)
        print(f"[probe] find {needle!r} -> {pos}")


if __name__ == "__main__":
    main()
