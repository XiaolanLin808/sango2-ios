# 三國群英傳 2 — iOS 移植 (sango2-ios)

Unofficial iOS port slice of **三國群英傳 2 / Heroes of the Three Kingdoms II**
(Odin Soft / UserJoy, 1999), reverse engineered with [REA](https://github.com/morluto/rea)
(Ghidra 12.2 provider) against the original Windows executable and data pack.

> The original game and every extracted asset remain the property of their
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
| `analysis/FINDINGS.md` | Reverse-engineering findings with REA evidence IDs |

## Build

The app is built on macOS (GitHub Actions runner `macos-14`):

```bash
# XcodeGen
curl -sL "$(curl -s https://api.github.com/repos/yonaskolb/XcodeGen/releases/latest \
  | grep -o 'https://[^"]*xcodegen.zip' | head -n 1)" -o xcodegen.zip && unzip -q xcodegen.zip
sudo mv bin/xcodegen /usr/local/bin/

cd port && xcodegen generate --spec project.yml
xcodebuild -project Sango2iOS.xcodeproj -scheme Sango2iOS \
           -configuration Release -sdk iphoneos \
           CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO
mkdir -p Payload && cp -R build/Build/Products/Release-iphoneos/Sango2iOS.app Payload/
zip -qry Sango2iOS-unsigned.ipa Payload
```

`.github/workflows/build-ipa.yml` performs exactly these steps and uploads
`Sango2iOS-unsigned.ipa` as a build artifact.

The produced IPA is **unsigned**: install it through AltStore/SideStore, or
sign it with your own Apple Developer certificate (or an ad-hoc signature on a
Mac) before installing it on a device.

## Reverse-engineering notes (see `analysis/FINDINGS.md`)

* `SANGO2.PAK` — magic `PAKSZ+`; the tail of the file holds an array of
  64-byte index records (`size`, `offset`, NUL-padded path). 11,083 members,
  stored uncompressed.
* `*.SHP` — magic `TLHS`; each file is a sprite sheet: a header with the
  width at `+0x14` and the row count at `+0x18`, an array of row offsets at
  `+0x24`, and rows made of runs `[x, count, RGB555 colours]` terminated by
  `0xFFFF`. The strategic map (`ChinaMap.SHP`) is 1280×960.
* `*.SO` — `Smart Script` rule scripts (`System.SO`, `Magic.SO`).
* Pixels are 15-bit RGB555; `0x7FFF` is the transparent value.

## Converter

```bash
python tools/pak_extract.py game/SANGO2.PAK --extract assets
python tools/shp_decode.py assets/Shape/Map/ChinaMap.SHP out.png
python tools/convert_assets.py       # assets -> port/Resources/assets + assets.json
```
