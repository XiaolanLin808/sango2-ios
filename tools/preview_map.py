"""Render the port's strategic map locally, exactly as the iOS view composes it.

Reads the decoded ChinaMap.png plus `gamedata.json` and draws:
  * the road polylines (Times1.ini `[PATHnnn]` → `Point`)
  * the city markers (Times1.ini `[CITYnn]` → `POS`) with the original
    `Shape/Map/City0*.SHP` artwork and a faction colour pip.

If the INI coordinates line up with the map artwork, the cities land on the
towns and the roads follow the drawn roads — that is the visual proof that
the recovered data model is correct.
"""

from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = r"C:\port\sanguo"
MAP_PNG = os.path.join(ROOT, "port", "Resources", "assets", "Shape", "Map", "ChinaMap.png")
GAMEDATA = os.path.join(ROOT, "port", "Resources", "gamedata.json")
CITY_DIR = os.path.join(ROOT, "port", "Resources", "assets", "Shape", "Map")
OUT = os.path.join(ROOT, "analysis", "map_preview.png")


def city_icon_name(city) -> str:
    pop = city["population"]
    if pop >= 250_000:
        return "City04"
    if pop >= 150_000:
        return "City03"
    if pop >= 80_000:
        return "City02"
    return "City01"


def main() -> None:
    data = json.load(open(GAMEDATA, encoding="utf-8"))
    base = Image.open(MAP_PNG).convert("RGBA")
    canvas = Image.new("RGBA", base.size, (0, 0, 0, 255))
    canvas.alpha_composite(base)

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for road in data["roads"]:
        points = [(p[0], p[1]) for p in road["points"]]
        if len(points) >= 2:
            draw.line(points, fill=(245, 245, 245, 115), width=2, joint="curve")

    faction_colors = {f["name"]: f["color"] for f in data["factions"]}

    icons = {}
    for name in ("City01", "City02", "City03", "City04"):
        path = os.path.join(CITY_DIR, name + ".png")
        if os.path.isfile(path):
            icons[name] = Image.open(path).convert("RGBA")

    placed = 0
    for city in data["cities"]:
        x, y = city["x"], city["y"]
        if not (0 <= x < base.width and 0 <= y < base.height):
            continue
        icon = icons.get(city_icon_name(city))
        if icon:
            canvas.alpha_composite(
                icon, (int(x - icon.width / 2), int(y - icon.height / 2))
            )
        color = faction_colors.get(city["king"])
        if color:
            rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
            draw.ellipse(
                [x + icon.width / 2 - 5 if icon else x - 3,
                 y - (icon.height / 2 if icon else 0) - 3,
                 x + icon.width / 2 + 2 if icon else x + 3,
                 y - (icon.height / 2 if icon else 0) + 4],
                fill=rgb + (255,),
            )
        placed += 1

    canvas.alpha_composite(overlay)
    canvas.convert("RGB").save(OUT)
    print(f"wrote {OUT} {canvas.size}")
    print(f"  cities drawn : {placed}/{len(data['cities'])}")
    print(f"  roads drawn  : {len(data['roads'])}")

    # Report the distribution of city sizes so the icon thresholds can be tuned.
    buckets = {"City04": 0, "City03": 0, "City02": 0, "City01": 0}
    for city in data["cities"]:
        buckets[city_icon_name(city)] += 1
    print("  icon buckets :", buckets)


if __name__ == "__main__":
    main()
