"""Download the signed IPA from R2 and check that iOS will accept it."""

from __future__ import annotations

import io
import os
import plistlib
import sys
import urllib.request
import zipfile

PUBLIC_R2 = "https://pub-a389a0d7145848308400196fc87d192d.r2.dev"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
SAVE_DIR = r"C:\Users\xAdmin\AppData\Local\Temp\opencode\sango2-ship"


def main() -> None:
    prefix = sys.argv[1] if len(sys.argv) > 1 else "signed/0.2.0-2-qsango2-957db7e6"
    url = f"{PUBLIC_R2}/{prefix}/com.apps.epid.ipa"
    print(f"downloading {url}")
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=1800) as response:
        blob = response.read()
    print(f"  {len(blob) / 1_000_000:.1f} MB")

    # Keep a local copy: the bucket is shared and a build can be removed
    # from it, but the signed IPA is the one thing that cannot be rebuilt
    # without a new signing run.
    os.makedirs(SAVE_DIR, exist_ok=True)
    local = os.path.join(SAVE_DIR, os.path.basename(prefix) + ".ipa")
    with open(local, "wb") as handle:
        handle.write(blob)
    print(f"  saved a copy: {local}")

    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names = archive.namelist()
        print(f"  entries: {len(names)}")
        tops = {n.split("/")[0] for n in names}
        print(f"  top level: {sorted(tops)}")
        assert tops == {"Payload"}, "the IPA must have exactly one top level Payload/"
        assert not any(n.startswith("Payload/Payload/") for n in names), "doubled Payload path"

        apps = {n.split("/")[1] for n in names
                if n.startswith("Payload/") and len(n.split("/")) > 1
                and n.split("/")[1].endswith(".app")}
        print(f"  app bundle: {sorted(apps)}")
        assert len(apps) == 1, "expected exactly one .app"

        app = sorted(apps)[0]
        info = plistlib.loads(archive.read(f"Payload/{app}/Info.plist"))
        for key in ("CFBundleIdentifier", "CFBundleDisplayName", "CFBundleName",
                    "CFBundleVersion", "CFBundleShortVersionString",
                    "MinimumOSVersion", "DTPlatformName", "CFBundleExecutable",
                    "UIRequiredDeviceCapabilities"):
            print(f"  {key}: {info.get(key)}")

        for needed in (f"Payload/{app}/embedded.mobileprovision",
                       f"Payload/{app}/_CodeSignature/CodeResources",
                       f"Payload/{app}/gamedata.json",
                       f"Payload/{app}/assets/Shape/Map/ChinaMap.png",
                       f"Payload/{app}/assets/Shape/FACE/FACE001.png"):
            try:
                data = archive.read(needed)
                print(f"  {needed}: OK ({len(data)} bytes)")
            except KeyError:
                print(f"  {needed}: MISSING")
                raise SystemExit(1)

        binary = archive.read(f"Payload/{app}/{info.get('CFBundleExecutable')}")
        magic = binary[:4]
        print(f"  binary magic: {magic!r} (0xFEEDFACF = 64-bit Mach-O)")
        # CPU type 0x0100000C = arm64, in the little endian header.
        import struct
        cpu = struct.unpack("<I", binary[4:8])[0]
        print(f"  cpu type: 0x{cpu:08X} (0x0100000C = arm64)")
        assert cpu == 0x0100000C, "the binary is not arm64"

    print("\nOK: the signed IPA is a valid arm64 app bundle with its resources.")


if __name__ == "__main__":
    main()
