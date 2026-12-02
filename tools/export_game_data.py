"""Export the recovered SANGO2.INI data into JSON for the iOS port.

Inputs  : C:\\port\\sanguo\\analysis\\pak_data\\*.ini
          (Times*.ini  – scenarios / factions / cities / roads / generals
           Things.ini  – battle object definitions
           Magic.ini   – spell definitions
           Sango.ini   – fonts, terrain, items, system config)
Outputs : port/Resources/gamedata.json

The formats were recovered with REA/Ghidra from SANGO2.EXE; the INI dialect is
the classic Windows one with repeated sections, `;` comments and Big5 Chinese
text (the SANGO2.INI loader in the executable reads the same shape).
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ini_parse import parse_ini  # noqa: E402

DEFAULT_DATA = r"C:\port\sanguo\analysis\pak_data"
DEFAULT_OUT = r"C:\port\sanguo\port\Resources\gamedata.json"

# 15 playable factions in the original's flag order.
FACTION_COLORS = [
    "#c0c0c0", "#4c6ef5", "#e03131", "#2f9e44", "#f08c00",
    "#9c36b5", "#1098ad", "#f06595", "#5c7cfa", "#20c997",
    "#fd7e14", "#7048e8", "#22b8cf", "#d6336c", "#51cf66",
]


def section_map(items):
    """Collapse a section's key/value list into {key: [values...]}."""
    out: dict[str, list[str]] = {}
    for key, value in items:
        out.setdefault(key.upper(), []).append(value)
    return out


def first(d: dict, key: str, default: str = "") -> str:
    values = d.get(key.upper())
    return values[0] if values else default


def to_int(value: str, default: int = 0) -> int:
    try:
        return int(str(value).strip(), 0)
    except (TypeError, ValueError):
        return default


def parse_xy(value: str):
    parts = str(value).replace(",", " ").split()
    if len(parts) >= 2:
        try:
            return int(parts[0]), int(parts[1])
        except ValueError:
            pass
    return None


def parse_points(value: str):
    """`1108,90 1066,66 ...` -> [(1108, 90), (1066, 66), ...]"""
    points = []
    for token in str(value).split():
        xy = parse_xy(token)
        if xy:
            points.append([xy[0], xy[1]])
    return points


def parse_skill_list(values):
    out = []
    for value in values:
        for token in str(value).split(","):
            token = token.strip()
            if not token:
                continue
            try:
                out.append(int(token, 0))
            except ValueError:
                pass
    return out


def parse_times(path: str, face_map: dict | None = None):
    sections, enc = parse_ini(path)
    factions, cities, roads, generals = [], [], [], []

    for name, items in sections:
        d = section_map(items)

        if name.upper().startswith("KING"):
            factions.append({
                "id": name,
                "name": first(d, "NAME"),
                "flag": first(d, "FLAGNUM"),
                "select": to_int(first(d, "SELECT"), 0),
                "type": to_int(first(d, "TYPE"), 0),
                "color": FACTION_COLORS[(len(factions)) % len(FACTION_COLORS)],
            })
            continue

        if name.upper().startswith("CITY") or (
            name.upper().startswith("PATH") and "START" not in d and "NAME" in d
        ):
            pos = parse_xy(first(d, "POS"))
            cities.append({
                "id": name,
                "name": first(d, "NAME"),
                "king": first(d, "KING"),
                "major": first(d, "MAJOR"),
                "wise": first(d, "WISE"),
                "population": to_int(first(d, "POPULATION"), 0),
                "defense": to_int(first(d, "DEFENSE"), 0),
                "money": to_int(first(d, "MONEY"), 0),
                "rate": to_int(first(d, "RATE"), 0),
                "flags": to_int(first(d, "FLAGS"), 0),
                "x": pos[0] if pos else 0,
                "y": pos[1] if pos else 0,
            })
            continue

        if name.upper().startswith("PATH") and "START" in d:
            roads.append({
                "from": first(d, "START"),
                "to": first(d, "END"),
                "length": to_int(first(d, "LENGTH"), 0),
                "points": parse_points(first(d, "POINT")),
            })
            continue

        if name.upper() == "GENERAL" or name.upper() == "SYSTEM":
            gname = first(d, "NAME")
            if not gname or gname.startswith("//"):
                continue  # the commented-out template block
            face = first(d, "FACE").replace("\\", "/")
            face_stem = face.rsplit("/", 1)[-1] if face else ""
            if face_map and face_stem:
                # The INI always spells the portrait in upper case, but 248 of
                # the 400 files on disk are lower case (face153.SHP …).  Use the
                # real file name so the bundle lookup matches byte for byte.
                face_stem = face_map.get(face_stem.lower(), face_stem)
            generals.append({
                "seq": first(d, "SEQUENCE"),
                "name": gname,
                "face": face_stem,
                "str": to_int(first(d, "STR"), 0),
                "int": to_int(first(d, "INT"), 0),
                "hp": to_int(first(d, "BASEHP"), 0),
                "mp": to_int(first(d, "BASEMP"), 0),
                "exp": to_int(first(d, "BASEEXP"), 0),
                "loyal": to_int(first(d, "LOYAL"), 0),
                "spirit": to_int(first(d, "SPIRIT"), 0),
                "constancy": to_int(first(d, "CONSTANCY"), 0),
                "type": to_int(first(d, "TYPE"), 0),
                "city": first(d, "CITY"),
                "status": first(d, "STATUS"),
                "weapon": first(d, "WEAPON"),
                "horse": first(d, "HORSE"),
                "thing": first(d, "THING"),
                "loyalKing": first(d, "LOYALKING") or first(d, "LOYAL"),
                "blood": first(d, "BLOOD"),
                "battleArray": first(d, "BATTLEARRAY").split(),
                "force": first(d, "FORCE").split(),
                "timeline": first(d, "POS").split(),
                "skill": parse_skill_list(d.get("SKILL", [])),
                "wiseSkill": parse_skill_list(d.get("WISESKILL", [])),
            })
            continue

    return {"encoding": enc, "factions": factions, "cities": cities,
            "roads": roads, "generals": generals}


def parse_magic(path: str):
    sections, enc = parse_ini(path)
    out = []
    for name, items in sections:
        if name.upper() != "MAGIC":
            continue
        d = section_map(items)
        out.append({
            "name": first(d, "NAME"),
            "title": first(d, "TITLE"),
            "mp": to_int(first(d, "MP"), 0),
            "power": to_int(first(d, "POWER"), 0),
            "level": to_int(first(d, "LEVEL"), 0),
            "attrib": to_int(first(d, "ATTRIB"), 0),
            "shape": first(d, "SHAPE"),
            "script": first(d, "SCRIPT"),
            "wiseLevel": to_int(first(d, "WISELEVEL"), 0),
        })
    return out


def parse_objects(path: str):
    sections, enc = parse_ini(path)
    out = []
    for name, items in sections:
        if name.upper() != "OBJECT":
            continue
        d = section_map(items)
        directory = first(d, "DIRECTORY")
        out.append({
            "name": first(d, "NAME"),
            "sequence": to_int(first(d, "SEQUENCE"), 0),
            "type": first(d, "TYPE"),
            "space": first(d, "SPACE"),
            "directory": directory.replace("\\", "/"),
            "hp": to_int(first(d, "HP"), 0),
            "attack": to_int(first(d, "ATTACK"), 0),
            "defense": to_int(first(d, "DEFENSE"), 0),
            "exp": to_int(first(d, "EXP"), 0),
            "mp": to_int(first(d, "MP"), 0),
        })
    return out


def parse_terrain(path: str):
    sections, enc = parse_ini(path)
    out = []
    for name, items in sections:
        if name.upper() != "TERRAIN":
            continue
        d = section_map(items)
        out.append({
            "name": first(d, "NAME"),
            "sequence": to_int(first(d, "SEQUENCE"), 0),
            "soundTrack": to_int(first(d, "SOUNDTRACK"), 0),
            "floor": first(d, "FLOOR").replace("\\", "/"),
            "background": [p.replace("\\", "/") for p in d.get("BACKGROUND", [])],
            "midground": [p.replace("\\", "/") for p in d.get("MIDGROUND", [])],
            "foreground": [p.replace("\\", "/") for p in d.get("FOREGROUND", [])],
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DEFAULT_DATA)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--scenario", type=int, default=1)
    ap.add_argument("--faces", default=r"C:\port\sanguo\assets\Shape\FACE",
                    help="directory with the FACE*.SHP portraits, for case-exact names")
    args = ap.parse_args()

    face_map: dict[str, str] = {}
    if args.faces and os.path.isdir(args.faces):
        for name in os.listdir(args.faces):
            stem, ext = os.path.splitext(name)
            if ext.lower() == ".shp":
                face_map[stem.lower()] = stem

    times = os.path.join(args.data, f"Times{args.scenario}.ini")
    scenario = parse_times(times, face_map)
    enc = scenario["encoding"]

    out = {
        "game": "三國群英傳 2",
        "scenario": args.scenario,
        "encoding": enc,
        "map": {"width": 1280, "height": 960,
                "background": "assets/Shape/Map/ChinaMap.png"},
        "factions": scenario["factions"],
        "cities": scenario["cities"],
        "roads": scenario["roads"],
        "generals": scenario["generals"],
    }

    magic_path = os.path.join(args.data, "Magic.ini")
    if os.path.isfile(magic_path):
        out["magic"] = parse_magic(magic_path)
    objects_path = os.path.join(args.data, "Things.ini")
    if os.path.isfile(objects_path):
        out["objects"] = parse_objects(objects_path)
    sango_path = os.path.join(args.data, "Sango.ini")
    if os.path.isfile(sango_path):
        out["terrain"] = parse_terrain(sango_path)

    # sanity: every road endpoint should be a known city
    city_names = {c["name"] for c in out["cities"]}
    unknown = set()
    for road in out["roads"]:
        for end in ("from", "to"):
            if road[end] and road[end] not in city_names:
                unknown.add(road[end])

    # Some towns only ever appear as a road endpoint (no [CITY] section).
    # Their map position is the first/last point of the road polyline.
    for road in out["roads"]:
        points = road["points"]
        for end, pick in (("from", 0), ("to", -1)):
            name = road[end]
            if not name or name in city_names or not points:
                continue
            x, y = points[pick]
            out["cities"].append({
                "id": "PATH-" + name,
                "name": name,
                "king": "", "major": "", "wise": "",
                "population": 0, "defense": 0, "money": 0,
                "rate": 0, "flags": 0,
                "x": x, "y": y,
            })
            city_names.add(name)
            unknown.discard(name)
    out["unlinked_road_endpoints"] = sorted(unknown)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)

    print(f"wrote {args.out}")
    print(f"  factions : {len(out['factions'])}")
    print(f"  cities   : {len(out['cities'])}")
    print(f"  roads    : {len(out['roads'])}")
    print(f"  generals : {len(out['generals'])}")
    if "magic" in out:
        print(f"  magic    : {len(out['magic'])}")
    if "objects" in out:
        print(f"  objects  : {len(out['objects'])}")
    if "terrain" in out:
        print(f"  terrain  : {len(out['terrain'])}")
    if unknown:
        print(f"  !! road endpoints not matching a city: {sorted(unknown)[:12]}")


if __name__ == "__main__":
    main()
