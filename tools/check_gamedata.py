"""Sanity-check the exported gamedata.json."""

from __future__ import annotations

import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = sys.argv[1] if len(sys.argv) > 1 else r"C:\port\sanguo\port\Resources\gamedata.json"
d = json.load(open(PATH, encoding="utf-8"))

cities = {c["name"]: c for c in d["cities"]}
print(f"map      : {d['map']['width']}x{d['map']['height']}")
print(f"factions : {len(d['factions'])}")
for f in d["factions"]:
    print(f"   {f['id']} {f['name']:<8} flag={f['flag']:<3} type={f['type']} color={f['color']}")
print(f"cities   : {len(d['cities'])}")
for c in d["cities"][:8]:
    print(f"   {c['id']:<12} {c['name']:<6} ({c['x']:>4},{c['y']:>3}) king={c['king'] or '-':<6} "
          f"pop={c['population']:<7} def={c['defense']:<5} money={c['money']}")
print("   ...")
print(f"roads    : {len(d['roads'])}")
for r in d["roads"][:5]:
    print(f"   {r['from']} -> {r['to']} len={r['length']} points={len(r['points'])}")
print(f"generals : {len(d['generals'])}")
for g in d["generals"][:5]:
    print(f"   {g['seq']:<4} {g['name']:<6} str={g['str']:<3} int={g['int']:<3} hp={g['hp']:<3} "
          f"face={g['face']:<9} city={g['city'] or '-'} status={g['status'] or '-'}")

# checks
missing = [r["from"] for r in d["roads"] if r["from"] not in cities]
missing += [r["to"] for r in d["roads"] if r["to"] not in cities]
print(f"\nroad endpoints missing from city list: {sorted(set(missing))[:10]}")

oob = [c["name"] for c in d["cities"]
       if not (0 <= c["x"] < d["map"]["width"] and 0 <= c["y"] < d["map"]["height"])]
print(f"cities outside the map bounds: {oob[:10]}")

no_pts = [r for r in d["roads"] if len(r["points"]) < 2]
print(f"roads without a polyline: {len(no_pts)}")

faces = {g["face"] for g in d["generals"] if g["face"]}
print(f"distinct general portraits referenced: {len(faces)}")

# how many generals sit in a known city
placed = [g for g in d["generals"] if g["city"] in cities]
print(f"generals with CITY = a known city: {len(placed)}")
timeline = [g for g in d["generals"] if any(t in cities for t in g["timeline"])]
print(f"generals whose timeline names a known city: {len(timeline)}")

owners = {c["king"] for c in d["cities"] if c["king"]}
print(f"distinct city owners: {len(owners)} -> {sorted(owners)[:15]}")
