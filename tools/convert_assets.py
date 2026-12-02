"""Convert the extracted 三國群英傳 2 assets into iOS-ready PNGs + a manifest.

Inputs  : C:\\port\\sanguo\\assets   (unpacked SANGO2.PAK)
Outputs : C:\\port\\sanguo\\port\\Resources\\assets\\...  (PNG / WAV)
          C:\\port\\sanguo\\port\\Resources\\assets.json  (manifest)

The .SHP (TLHS) container was decoded with REA/Ghidra (see analysis/FINDINGS.md):
each file is a sprite sheet; row r holds runs [x, count, RGB555 colours].

Usage:
  python convert_assets.py [--all] [--limit-per-dir N] [--out DIR] [--assets DIR]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image  # noqa: E402

from shp_decode import Shp, to_image  # noqa: E402

# Curated selection: directories that make up the playable vertical slice.
INCLUDE_DIRS = [
    ("Shape\\Map", None),
    ("Shape\\BG", None),
    ("Shape\\MENU", None),
    ("Shape\\FACE", None),
    ("Shape\\force", 240),
    ("Shape\\Major\\Body", 240),
    ("Shape\\Major\\Horse", 60),
    ("Shape\\Major\\Weapon", 120),
    ("Shape\\Policy", None),
]
AUDIO_DIR = "Sound"


def convert_shp(src: str, dst: str):
    shp = Shp(src)
    img = to_image(shp)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    img.save(dst, optimize=True)
    return {
        "width": img.width,
        "height": img.height,
        "x_anchor": shp.x_anchor,
        "y_anchor": shp.y_anchor,
        "rows": shp.row_count,
    }


def convert_tga(src: str, dst: str):
    img = Image.open(src)
    img = img.convert("RGBA")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    img.save(dst, optimize=True)
    return {"width": img.width, "height": img.height}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", default=r"C:\port\sanguo\assets")
    ap.add_argument("--out", default=r"C:\port\sanguo\port\Resources\assets")
    ap.add_argument("--manifest", default=r"C:\port\sanguo\port\Resources\assets.json")
    ap.add_argument("--limit-per-dir", type=int, default=0,
                    help="0 = use the per-directory limits in INCLUDE_DIRS")
    ap.add_argument("--all", action="store_true", help="convert every SHP")
    args = ap.parse_args()

    entries = []
    total_bytes = 0

    if args.all:
        plan = []
        for root, _dirs, files in os.walk(args.assets):
            rel = os.path.relpath(root, args.assets)
            if rel.startswith("Sound"):
                continue
            for f in sorted(files):
                if f.lower().endswith(".shp"):
                    plan.append((os.path.join(root, f), rel, f, None))
    else:
        plan = []
        for rel, limit in INCLUDE_DIRS:
            folder = os.path.join(args.assets, rel)
            if not os.path.isdir(folder):
                continue
            files = sorted(f for f in os.listdir(folder) if f.lower().endswith(".shp"))
            if limit:
                files = files[:limit]
            for f in files:
                plan.append((os.path.join(folder, f), rel, f, limit))

    print(f"converting {len(plan)} sprite files")
    for i, (src, rel, fname, _limit) in enumerate(plan, 1):
        out_rel = os.path.join(rel, os.path.splitext(fname)[0] + ".png")
        dst = os.path.join(args.out, out_rel)
        try:
            meta = convert_shp(src, dst)
        except Exception as exc:  # keep going, report at the end
            print(f"  !! {src}: {exc}")
            continue
        meta.update({"name": out_rel.replace(os.sep, "/").replace(".png", ""),
                     "file": "assets/" + out_rel.replace(os.sep, "/"),
                     "kind": "sprite"})
        entries.append(meta)
        total_bytes += os.path.getsize(dst)
        if i % 250 == 0:
            print(f"  {i}/{len(plan)} sprites, {total_bytes/1e6:.1f} MB")

    # Targa backgrounds
    for root, _dirs, files in os.walk(os.path.join(args.assets, "Shape")):
        for f in sorted(files):
            if not f.lower().endswith(".tga"):
                continue
            src = os.path.join(root, f)
            rel = os.path.relpath(src, args.assets)
            dst = os.path.join(args.out, os.path.splitext(rel)[0] + ".png")
            meta = convert_tga(src, dst)
            meta.update({"name": os.path.splitext(rel)[0].replace(os.sep, "/"),
                         "file": "assets/" + os.path.splitext(rel)[0].replace(os.sep, "/") + ".png",
                         "kind": "texture"})
            entries.append(meta)
            total_bytes += os.path.getsize(dst)

    # Audio (WAV plays natively on iOS)
    audio_dir = os.path.join(args.assets, AUDIO_DIR)
    if os.path.isdir(audio_dir):
        for f in sorted(os.listdir(audio_dir)):
            if not f.lower().endswith(".wav"):
                continue
            src = os.path.join(audio_dir, f)
            rel = os.path.join(AUDIO_DIR, f)
            dst = os.path.join(args.out, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            with open(src, "rb") as fh:
                riff = fh.read(44)
            rate = struct.unpack_from("<I", riff, 24)[0] if len(riff) >= 28 else 0
            entries.append({"name": os.path.splitext(rel)[0].replace(os.sep, "/"),
                            "file": "assets/" + rel.replace(os.sep, "/"),
                            "kind": "audio", "sample_rate": rate})
            total_bytes += os.path.getsize(dst)

    manifest = {
        "game": "三國群英傳 2 / Heroes of the Three Kingdoms II",
        "source": "SANGO2.PAK (Internet Archive item sango2chs)",
        "asset_count": len(entries),
        "assets": entries,
    }
    os.makedirs(os.path.dirname(args.manifest), exist_ok=True)
    with open(args.manifest, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    print(f"wrote {args.manifest}: {len(entries)} entries, {total_bytes/1e6:.1f} MB of assets")


if __name__ == "__main__":
    main()
