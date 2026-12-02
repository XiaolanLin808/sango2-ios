"""Scan the INI dumps for section-name shapes and dump representative blocks."""

from __future__ import annotations

import os
import re
import sys
from collections import Counter

DUMP = r"C:\port\sanguo\analysis\pak_data_dump"


def main() -> None:
    fn = sys.argv[1] if len(sys.argv) > 1 else "Times1.ini"
    path = os.path.join(DUMP, fn + ".txt")
    text = open(path, encoding="utf-8").read()
    secs = re.findall(r"(?m)^\[(.*?)\]\s*$", text)
    counter = Counter(secs)
    print(f"{fn}: {len(secs)} section headers, {len(counter)} distinct")
    for name, count in counter.most_common(25):
        print(f"  {name!r}: {count}")

    # show a representative block for each of the first few distinct prefixes
    prefixes: list[str] = []
    for name in secs:
        pref = re.sub(r"\d+$", "", name)
        if pref not in prefixes:
            prefixes.append(pref)
    print("prefixes:", prefixes[:20])

    out = []
    for pref in prefixes[:8]:
        for name in secs:
            if re.sub(r"\d+$", "", name) != pref:
                continue
            i = text.find("[" + name + "]")
            j = text.find("\n[", i + 1)
            out.append(text[i:j if j > 0 else i + 900])
            break
    dest = os.path.join(r"C:\port\sanguo\analysis", f"samples_{fn}.txt")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write("\n\n=====\n\n".join(out))
    print("wrote", dest)


if __name__ == "__main__":
    main()
