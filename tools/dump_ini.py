"""Dump the structure of the recovered INI files to UTF-8 text for inspection."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ini_parse import parse_ini  # noqa: E402

DATA = r"C:\port\sanguo\analysis\pak_data"
OUT = r"C:\port\sanguo\analysis\pak_data_dump"


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for fn in sorted(os.listdir(DATA)):
        path = os.path.join(DATA, fn)
        sections, enc = parse_ini(path)
        lines = [f"# {fn}  encoding={enc}  sections={len(sections)}", ""]
        for name, items in sections:
            lines.append(f"[{name}]")
            for k, v in items:
                lines.append(f"{k} = {v}")
            lines.append("")
        dest = os.path.join(OUT, fn + ".txt")
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        print(f"{fn}: {enc} sections={len(sections)} -> {dest}")


if __name__ == "__main__":
    main()
