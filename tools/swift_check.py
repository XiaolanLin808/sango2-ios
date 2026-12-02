"""Crude balance check for the Swift sources (Windows has no swiftc)."""
import glob
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

for path in sorted(glob.glob(r"C:\port\sanguo\port\Sources\*.swift")):
    src = open(path, encoding="utf-8").read()
    s = re.sub(r"//[^\n]*", "", src)
    s = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
    bal = {"{": 0, "(": 0, "[": 0}
    pairs = {"}": "{", ")": "(", "]": "["}
    for ch in s:
        if ch in bal:
            bal[ch] += 1
        elif ch in pairs:
            bal[pairs[ch]] -= 1
    status = "OK" if all(v == 0 for v in bal.values()) else "UNBALANCED"
    name = path.rsplit("\\", 1)[-1]
    print(f"{name:32} {status:11} {bal}")

print("--- suspicious patterns ---")
patterns = ["Constant(", "TODO", "FIXME", ".reversed()"]
for path in sorted(glob.glob(r"C:\port\sanguo\port\Sources\*.swift")):
    src = open(path, encoding="utf-8").read()
    for i, line in enumerate(src.splitlines(), 1):
        for pat in patterns:
            if pat in line:
                print(f"{path.rsplit(chr(92),1)[-1]}:{i}: {line.strip()[:120]}")
