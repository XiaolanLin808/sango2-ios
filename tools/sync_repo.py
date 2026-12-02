"""Sync the working tree into the git staging repo at repo/sango2-ios.

Mirrors port/, the tools/ and analysis/ folders and the CI workflow, then
leaves the staging repo ready for `git add -A && git commit`.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = r"C:\port\sanguo"
STAGE = os.path.join(ROOT, "repo", "sango2-ios")

TOOLS = [
    "iso9660.py", "pak_extract.py", "pak_classify.py", "pak_grid.py",
    "pak_index_probe.py", "pak_parse.py", "pak_probe.py", "pak_gaps.py",
    "pak_inner.py", "shp.py", "shp_blocks.py", "shp_decode.py", "shp_probe.py",
    "shp_render.py", "convert_assets.py", "peutil.py", "exe_strings.py",
    "hexpeek.py", "crop.py", "ini_parse.py", "dump_ini.py", "scan_ini.py",
    "ini_order.py", "ini_nth.py", "export_game_data.py", "check_gamedata.py",
    "make_icons.py", "shp_color_probe.py", "shp_color_compare.py",
    "preview_map.py", "sync_repo.py",
]


def copy_tree(src: str, dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        target = os.path.join(dst, rel) if rel != "." else dst
        os.makedirs(target, exist_ok=True)
        for name in files:
            shutil.copy2(os.path.join(root, name), os.path.join(target, name))


def main() -> None:
    os.makedirs(STAGE, exist_ok=True)

    # The app itself: sources + resources.
    copy_tree(os.path.join(ROOT, "port", "Sources"), os.path.join(STAGE, "port", "Sources"))
    copy_tree(os.path.join(ROOT, "port", "Resources"), os.path.join(STAGE, "port", "Resources"))
    for name in ("project.yml", "Info.plist", "README.md"):
        src = os.path.join(ROOT, "port", name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(STAGE, "port", name))

    # Tools.
    os.makedirs(os.path.join(STAGE, "tools"), exist_ok=True)
    for name in TOOLS:
        src = os.path.join(ROOT, "tools", name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(STAGE, "tools", name))

    # Analysis.
    os.makedirs(os.path.join(STAGE, "analysis"), exist_ok=True)
    src = os.path.join(ROOT, "analysis", "FINDINGS.md")
    if os.path.isfile(src):
        shutil.copy2(src, os.path.join(STAGE, "analysis", "FINDINGS.md"))

    print("staged:", STAGE)
    result = subprocess.run(["git", "-C", STAGE, "status", "--short"],
                            capture_output=True, text=True)
    lines = result.stdout.strip().splitlines()
    print(f"{len(lines)} changed paths")
    for line in lines[:40]:
        print("  ", line)


if __name__ == "__main__":
    main()
