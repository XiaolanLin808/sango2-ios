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
    "preview_map.py", "sync_repo.py", "shp_transparency.py",
    "shp_zero_pixels.py", "swift_check.py", "simulate_game.py",
    "ship_to_phone.py", "publish_install_page.py", "verify_signed_ipa.py",
    "r2_upload.py",
]

# The documents that describe what was recovered from the original game.
ANALYSIS = [
    "FINDINGS.md", "UI_SCREENS.md", "SKILLS_INTERNAL_AFFAIRS.md",
    "SCRIPT_VM.md", "BATTLE_FORMULAS.md", "sango2_spec.json",
    "ui_windows.json", "skills_internal_affairs.json", "script_vm.json",
    "battle_formulas.json",
]


def copy_tree(src: str, dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        target = os.path.join(dst, rel) if rel != "." else dst
        os.makedirs(target, exist_ok=True)
        for name in files:
            shutil.copy2(os.path.join(root, name), os.path.join(target, name))


def report_drift(stage_dir: str, work_dir: str, suffix: str = ".swift") -> None:
    """Warn when the staged copy and the working copy disagree.

    The working tree (`port/`) is the single source of truth; the staged repo
    is only a mirror.  This check makes a stale/older edit in either place
    visible instead of silently shipping it.
    """
    staged = set()
    for root, _dirs, files in os.walk(stage_dir):
        staged.update(f for f in files if f.endswith(suffix))
    working = set()
    for root, _dirs, files in os.walk(work_dir):
        working.update(f for f in files if f.endswith(suffix))
    for name in sorted(staged - working):
        print(f"  !! only in stage : {name}")
    for name in sorted(working - staged):
        print(f"  !! only in work  : {name}")
    for name in sorted(staged & working):
        a = os.path.join(stage_dir, name)
        b = os.path.join(work_dir, name)
        if not os.path.isfile(b) or open(a, "rb").read() != open(b, "rb").read():
            print(f"  !! differs       : {name}")


def main() -> None:
    os.makedirs(STAGE, exist_ok=True)

    # The app itself: sources + resources.
    copy_tree(os.path.join(ROOT, "port", "Sources"), os.path.join(STAGE, "port", "Sources"))
    copy_tree(os.path.join(ROOT, "port", "Resources"), os.path.join(STAGE, "port", "Resources"))
    copy_tree(os.path.join(ROOT, "port", "UITests"), os.path.join(STAGE, "port", "UITests"))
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
    for name in ANALYSIS:
        src = os.path.join(ROOT, "analysis", name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(STAGE, "analysis", name))

    # CI workflow — without this the build-ipa.yml in the working tree is
    # never shipped and the repo keeps running an older recipe.
    workflow_dir = os.path.join(ROOT, ".github", "workflows")
    if os.path.isdir(workflow_dir):
        staged_workflows = os.path.join(STAGE, ".github", "workflows")
        copy_tree(workflow_dir, staged_workflows)
        # Copying does not delete: a workflow that was removed in the working
        # tree would keep running in the repo forever.
        wanted = set(os.listdir(workflow_dir))
        for name in os.listdir(staged_workflows):
            if name not in wanted:
                path = os.path.join(staged_workflows, name)
                print("  -- removed stale workflow:", name)
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)

    print("staged:", STAGE)
    report_drift(os.path.join(STAGE, "port", "Sources"),
                 os.path.join(ROOT, "port", "Sources"))
    result = subprocess.run(["git", "-C", STAGE, "status", "--short"],
                            capture_output=True, text=True)
    lines = result.stdout.strip().splitlines()
    print(f"{len(lines)} changed paths")
    for line in lines[:40]:
        print("  ", line)


if __name__ == "__main__":
    main()
