"""PE section map + RVA/file-offset helpers for SANGO2.EXE (no external deps)."""

from __future__ import annotations

import struct
import sys


class PE:
    def __init__(self, path: str):
        self.path = path
        self.data = open(path, "rb").read()
        e_lfanew = struct.unpack_from("<I", self.data, 0x3C)[0]
        assert self.data[e_lfanew:e_lfanew + 4] == b"PE\0\0"
        coff = e_lfanew + 4
        self.n_sections = struct.unpack_from("<H", self.data, coff + 2)[0]
        self.optional_size = struct.unpack_from("<H", self.data, coff + 16)[0]
        opt = coff + 20
        self.image_base = struct.unpack_from("<I", self.data, opt + 28)[0]
        self.entry_rva = struct.unpack_from("<I", self.data, opt + 16)[0]
        sec_off = opt + self.optional_size
        self.sections = []
        for i in range(self.n_sections):
            o = sec_off + i * 40
            name = self.data[o:o + 8].rstrip(b"\0").decode("latin-1")
            vsize, vaddr, rawsize, rawptr = struct.unpack_from("<IIII", self.data, o + 8)
            self.sections.append({"name": name, "vsize": vsize, "vaddr": vaddr,
                                  "rawsize": rawsize, "rawptr": rawptr})

    def rva_to_off(self, rva: int) -> int:
        for s in self.sections:
            if s["vaddr"] <= rva < s["vaddr"] + max(s["vsize"], s["rawsize"]):
                return s["rawptr"] + (rva - s["vaddr"])
        raise ValueError(f"rva 0x{rva:x} not mapped")

    def off_to_rva(self, off: int) -> int:
        for s in self.sections:
            if s["rawptr"] <= off < s["rawptr"] + s["rawsize"]:
                return s["vaddr"] + (off - s["rawptr"])
        raise ValueError(f"offset 0x{off:x} not mapped")

    def va_to_off(self, va: int) -> int:
        return self.rva_to_off(va - self.image_base)

    def read_va(self, va: int, n: int) -> bytes:
        return self.data[self.va_to_off(va): self.va_to_off(va) + n]

    def read_u32_va(self, va: int) -> int:
        return struct.unpack_from("<I", self.read_va(va, 4))[0]

    def dump(self, va: int, n: int = 128, base_label: str = "") -> str:
        off = self.va_to_off(va)
        chunk = self.data[off:off + n]
        lines = [f"{base_label} va=0x{va:08x} file_off=0x{off:x}"]
        for i in range(0, len(chunk), 16):
            c = chunk[i:i + 16]
            hx = " ".join(f"{b:02x}" for b in c)
            tx = "".join(chr(b) if 32 <= b < 127 else "." for b in c)
            lines.append(f"  {va + i:08x}  {hx:<47}  |{tx}|")
        return "\n".join(lines)

    def map(self) -> str:
        out = [f"image_base=0x{self.image_base:08x} entry_rva=0x{self.entry_rva:x} "
               f"entry_va=0x{self.image_base + self.entry_rva:08x}"]
        for s in self.sections:
            out.append(f"  {s['name']:<8} vaddr=0x{s['vaddr']:08x} vsize=0x{s['vsize']:x} "
                       f"rawptr=0x{s['rawptr']:x} rawsize=0x{s['rawsize']:x} "
                       f"va=0x{self.image_base + s['vaddr']:08x}")
        return "\n".join(out)


if __name__ == "__main__":
    pe = PE(sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\game\SANGO2.EXE")
    print(pe.map())
    for va in [int(x, 0) for x in sys.argv[2:]]:
        print(pe.dump(va, 96))
