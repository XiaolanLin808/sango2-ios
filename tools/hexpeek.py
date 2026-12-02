"""Hexdump an arbitrary region of a file: python hexpeek.py <file> <offset> [length]"""

from __future__ import annotations

import sys


def main() -> None:
    path = sys.argv[1]
    off = int(sys.argv[2], 0)
    length = int(sys.argv[3], 0) if len(sys.argv) > 3 else 256
    data = open(path, "rb").read()[off:off + length]
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        hexs = " ".join(f"{b:02x}" for b in chunk)
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"{off + i:08x}  {hexs:<47}  |{text}|")


if __name__ == "__main__":
    main()
