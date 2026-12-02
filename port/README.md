# 三國群英傳 2 — iOS 移植 (sango2-ios)

Unofficial iOS port slice of **三國群英傳 2 / Heroes of the Three Kingdoms II**
(Odin Soft / UserJoy, 1999), reverse engineered with [REA](https://github.com/morluto/rea)
(Ghidra 12.2 provider) on the original Windows executable and data pack.

> The original game and all extracted assets remain the property of their
> rights holder. This repository is private and is used for personal,
> non-commercial study. Do not redistribute it.

## What is in here

| Path | Purpose |
|---|---|
| `port/project.yml` | XcodeGen spec for the iOS app (UIKit, Swift) |
| `port/Sources/` | Swift app: strategic map, sprite gallery, notes |
| `port/Resources/assets/` | Assets decoded from the original `SANGO2.PAK` (PNG + WAV) |
| `port/Resources/assets.json` | Manifest produced by the converter |
| `tools/` | ISO9660 unpacker, PAK/SHP decoders, asset converter (Python) |

## Build

The app is built on macOS (GitHub Actions runner `macos-14`):

```bash
brew install xcodegen
cd port && xcodegen generate --spec project.yml
xcodebuild -project Sango2iOS.xcodeproj -scheme Sango2iOS \
           -configuration Release -sdk iphoneos \
           CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO
mkdir -p Payload && cp -R build/Build/Products/Release-iphoneos/Sango2iOS.app Payload/
zip -qry Sango2iOS-unsigned.ipa Payload
```

The workflow `.github/workflows/build-ipa.yml` performs exactly these steps and
uploads `Sango2iOS-unsigned.ipa` as a build artifact.

The produced IPA is **unsigned**: install it with AltStore/SideStore or sign it
with your own Apple Developer certificate (or an ad-hoc signature on a Mac)
before installing on a device.

## Reverse-engineering notes (see `../analysis/FINDINGS.md`)

* `SANGO2.PAK` — magic `PAKSZ+`; the tail of the file holds an array of
  64-byte index records (`size`, `offset`, NUL-padded path). 11,083 members,
  stored uncompressed.
* `*.SHP` — magic `TLHS`; each file is a sprite sheet: a header with the
  width at `+0x14` and the row count at `+0x18`, an array of row offsets at
  `+0x24`, and rows made of runs `[x, count, RGB565 colours]` terminated by
  `0xFFFF`. The strategic map (`ChinaMap.SHP`) is 1280×960.
* `*.SO` — `Smart Script` rule scripts (`System.SO`, `Magic.SO`).
* Pixels are 16-bit RGB565; `0x7FFF` is the transparent value.

## Playing it

The app is playable with taps only:

1. Pick your faction on the start screen (city and general counts come from
   `Times1.ini`).
2. On the map, tap one of your generals (the little portraits on the map) —
   the cities it can reach light up.
3. Tap a lit city to walk there; the token follows the original road
   polyline. Walking into a foreign city starts a battle and may capture it.
4. "結束回合" lets the other factions move; "戰報" shows the battle log and
   "換勢力" starts a new game.

Progress is stored in `UserDefaults` and restored on the next launch.

## Converter

```bash
python tools/convert_assets.py            # assets -> port/Resources/assets + assets.json
python tools/pak_extract.py game/SANGO2.PAK --extract assets
python tools/shp_decode.py assets/Shape/Map/ChinaMap.SHP out.png
```
