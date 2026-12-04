"""Parse the game's INI data files (GBK/Big5 text) with correct decoding.

The INI files recovered from SANGO2.PAK use Windows INI syntax with a handful
of repeated sections ([TERRAIN], [ITEM], [OBJECT], [KINGxx] ...) and Chinese
text in a legacy codepage.  This module detects the codepage and exposes the
data as plain Python structures.
"""

from __future__ import annotations

import codecs
import os
import re
import sys

SECTION_RE = re.compile(r"^\[(?P<name>[^\]\r\n]*)\]\s*$", re.M)
KEY_RE = re.compile(r"^(?P<key>[A-Za-z_][A-Za-z0-9_ ]*)\s*=\s*(?P<value>.*?)\s*$")


def detect_encoding(data: bytes) -> str:
    """Pick the codepage that decodes the most Chinese text cleanly.

    The 1.05+ release mixes Big5 files (the scenarios) with a GBK file
    (TIMES5.INI), so the encoding has to be decided per file.  Decoding is
    done with replacement characters so that a single odd byte cannot make
    an otherwise good candidate fail.
    """
    best = ("cp1252", -1)
    for enc in ("big5", "gbk", "gb18030", "cp950", "cp936"):
        text = data.decode(enc, errors="replace")
        han = sum(1 for ch in text if "一" <= ch <= "鿿")
        bad = text.count("�")
        score = han - bad * 10
        if score > best[1]:
            best = (enc, score)
    return best[0]


def strip_comment(value: str) -> str:
    """Remove a trailing `;` comment (the game writes them after the value)."""
    out = []
    for ch in value:
        if ch == ";":
            break
        out.append(ch)
    return "".join(out).strip()


def parse_ini(path: str, encoding: str | None = None):
    """Return (sections, encoding).

    `sections` is a list of (name, [(key, value), ...]) preserving order and
    duplicate section names, exactly like the game's own loader sees them.
    """
    data = open(path, "rb").read()
    enc = encoding or detect_encoding(data)
    text = data.decode(enc, errors="replace")

    sections: list[tuple[str, list[tuple[str, str]]]] = []
    current_name = ""
    current: list[tuple[str, str]] = []
    have_section = False
    for raw_line in text.splitlines():
        line = raw_line.strip("\r\n")
        if not line.strip():
            continue
        if line.lstrip().startswith(";") or line.lstrip().startswith("#"):
            continue
        if line.lstrip().startswith("["):
            m = re.match(r"^\s*\[([^\]]*)\]", line)
            if m:
                # The values belong to the section that was opened before,
                # so the previous one is closed here.
                if have_section or current:
                    sections.append((current_name, current))
                current_name = m.group(1).strip()
                current = []
                have_section = True
                continue
        m = KEY_RE.match(line)
        if m:
            key = m.group("key").strip()
            value = strip_comment(m.group("value"))
            current.append((key, value))
    if have_section or current:
        sections.append((current_name, current))
    return sections, enc


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    path = sys.argv[1]
    sections, enc = parse_ini(path)
    print(f"{path}: encoding={enc} sections={len(sections)}")
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    for name, items in sections[:limit]:
        print(f"\n[{name}]")
        for k, v in items[:40]:
            print(f"  {k} = {v}")


if __name__ == "__main__":
    main()
