"""Print the section order of an INI dump with a one-line preview each."""

from __future__ import annotations

import os
import re
import sys

DUMP = r"C:\port\sanguo\analysis\pak_data_dump"


def main() -> None:
    fn = sys.argv[1] if len(sys.argv) > 1 else "Times1.ini"
    path = os.path.join(DUMP, fn + ".txt")
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    out = []
    current = None
    body: list[str] = []
    order: list[tuple[str, list[str]]] = []
    for line in lines:
        if line.startswith("[") and line.endswith("]"):
            if current is not None:
                order.append((current, body))
            current = line[1:-1]
            body = []
        elif current is not None:
            body.append(line)
    if current is not None:
        order.append((current, body))

    for name, body in order:
        preview = "; ".join(x.strip() for x in body[:3] if x.strip())
        out.append(f"[{name}] {preview[:150]}")
    dest = os.path.join(r"C:\port\sanguo\analysis", f"order_{fn}.txt")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print(f"{fn}: {len(order)} sections -> {dest}")


if __name__ == "__main__":
    main()
