"""Print the Nth occurrence of a repeated INI section (e.g. the 2nd [GENERAL])."""

from __future__ import annotations

import os
import re
import sys

DUMP = r"C:\port\sanguo\analysis\pak_data_dump"


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    fn = sys.argv[1]
    name = sys.argv[2]
    nth = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    count = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    text = open(os.path.join(DUMP, fn + ".txt"), encoding="utf-8").read()
    positions = [m.start() for m in re.finditer(r"(?m)^\[" + re.escape(name) + r"\]\s*$", text)]
    print(f"{fn}: {len(positions)} occurrences of [{name}]")
    chunks = []
    for i in range(nth, min(nth + count, len(positions))):
        start = positions[i]
        end = text.find("\n[", start + 1)
        chunks.append(text[start:end if end > 0 else start + 2000])
    print("\n\n=====\n\n".join(chunks))


if __name__ == "__main__":
    main()
