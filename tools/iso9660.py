"""Minimal ISO9660 reader for raw MDF/CD images (2352-byte sectors).

Usage:
  python iso9660.py list <image.mdf>
  python iso9660.py extract <image.mdf> <outdir> [name-filter]

Only implements what is needed to enumerate and pull files out of the
SANGO2 CD image: Primary Volume Descriptor -> root directory record ->
recursive directory walk -> extent extraction.
"""

from __future__ import annotations

import os
import sys

SECTOR = 2352  # raw CD sector size used by MDF images


class Iso:
    def __init__(self, path: str):
        self.path = path
        self.f = open(path, "rb")
        self.size = os.path.getsize(path)

    def read_sector(self, lba: int, count: int = 1) -> bytes:
        self.f.seek(lba * SECTOR)
        out = bytearray()
        for _ in range(count):
            raw = self.f.read(SECTOR)
            if len(raw) < SECTOR:
                break
            # user data area of a Mode-1 Form-1 sector
            out += raw[16:16 + 2048]
        return bytes(out)

    def pvd(self) -> bytes:
        data = self.read_sector(16)
        if data[1:6] != b"CD001":
            raise SystemExit("not an ISO9660 image (bad PVD magic)")
        return data

    def root_record(self) -> bytes:
        return self.pvd()[156:190]

    def list_dir(self, extent_lba: int, size: int) -> list[dict]:
        out = []
        nsec = (size + 2047) // 2048
        data = self.read_sector(extent_lba, nsec)
        pos = 0
        while pos < len(data):
            l = data[pos]
            if l == 0:
                # advance to next logical sector
                pos = (pos // 2048 + 1) * 2048
                if pos >= len(data):
                    break
                continue
            rec = data[pos:pos + l]
            extent = int.from_bytes(rec[2:6], "little")
            dsize = int.from_bytes(rec[10:14], "little")
            flags = rec[25]
            idlen = rec[32]
            ident = rec[33:33 + idlen]
            ident = ident.decode("latin-1")
            if idlen == 1 and ident in ("\x00", "\x01"):
                nm = "." if ident == "\x00" else ".."
            else:
                nm = ident.split(";")[0]
            out.append(
                {
                    "name": nm,
                    "raw": ident,
                    "lba": extent,
                    "size": dsize,
                    "is_dir": bool(flags & 0x02),
                }
            )
            pos += l
        return out

    def walk(self):
        root = self.root_record()
        r_lba = int.from_bytes(root[2:6], "little")
        r_size = int.from_bytes(root[10:14], "little")
        stack = [("", r_lba, r_size)]
        while stack:
            prefix, lba, size = stack.pop()
            for e in self.list_dir(lba, size):
                if e["name"] in (".", ".."):
                    continue
                path = prefix + "/" + e["name"]
                if e["is_dir"]:
                    stack.append((path, e["lba"], e["size"]))
                else:
                    yield path, e

    def extract(self, lba: int, size: int, dest: str) -> None:
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        remaining = size
        sector = lba
        with open(dest, "wb") as out:
            while remaining > 0:
                chunk = self.read_sector(sector, 1)
                if not chunk:
                    break
                take = min(remaining, len(chunk))
                out.write(chunk[:take])
                remaining -= take
                sector += 1


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        raise SystemExit(2)
    cmd, image = sys.argv[1], sys.argv[2]
    iso = Iso(image)
    if cmd == "list":
        for path, e in iso.walk():
            print(f"{e['size']:>12}  {'D' if e['is_dir'] else 'F'}  {path}")
    elif cmd == "extract":
        outdir = sys.argv[3]
        filt = sys.argv[4].lower() if len(sys.argv) > 4 else ""
        for path, e in iso.walk():
            if e["is_dir"]:
                continue
            if filt and filt not in path.lower():
                continue
            dest = os.path.join(outdir, path.replace("/", os.sep).lstrip(os.sep))
            print(f"extracting {path} ({e['size']} bytes) -> {dest}", flush=True)
            iso.extract(e["lba"], e["size"], dest)
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
