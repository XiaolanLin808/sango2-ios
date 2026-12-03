# 三國群英傳 2 — iOS 移植 (sango2-ios)

Unofficial iOS port slice of **三國群英傳 2 / Heroes of the Three Kingdoms II**
(Odin Soft / UserJoy, 1999), reverse engineered with [REA](https://github.com/morluto/rea)
(Ghidra 12.2 provider) on the original Windows executable and data pack.

> The original game and all extracted assets remain the property of their
> rights holder. This repository is used for personal, non-commercial study.
> Do not redistribute it.
>
> The repository is **public** because GitHub only gives macOS runners to
> public repositories for free — the private version could not build an iOS
> app at all ("job cancelled", no runner assigned).  The same applies to
> `XiaolanLin808/ipa-web-signer`, whose `certs/` folder holds the signing
> certificate that the OTA install uses.

## What is in here

| Path | Purpose |
|---|---|
| `port/project.yml` | XcodeGen spec for the iOS app (UIKit, Swift) |
| `port/Sources/` | Swift app: strategic map, sprite gallery, notes |
| `port/Resources/assets/` | Assets decoded from the original `SANGO2.PAK` (PNG + WAV) |
| `port/Resources/assets.json` | Manifest produced by the converter |
| `tools/` | ISO9660 unpacker, PAK/SHP decoders, asset converter (Python) |

## Build

The app is built on macOS (GitHub Actions runner `macos-15`):

```bash
brew install xcodegen
cd port && xcodegen generate --spec project.yml
xcodebuild -project Sango2iOS.xcodeproj -scheme Sango2iOS \
           -configuration Release -sdk iphoneos \
           CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO
mkdir -p Payload && cp -R build/Build/Products/Release-iphoneos/Sango2.app Payload/
zip -qry Sango2iOS-unsigned.ipa Payload
```

The workflow `.github/workflows/build-ipa.yml` performs exactly these steps and
uploads `Sango2iOS-unsigned.ipa` as a build artifact.  It also checks that the
bundle really contains `gamedata.json`, the map and the portraits before it
packages the IPA — XcodeGen has **no** `resources:` key (it prints
`Unknown key "resources" ... will be ignored`), so the resources have to be
listed as sources with an explicit `buildPhase: resources`.

The produced IPA is **unsigned**: install it with AltStore/SideStore or sign it
with your own Apple Developer certificate (or an ad-hoc signature on a Mac)
before installing on a device.

## Installing on the iPhone

`tools/ship_to_phone.py` runs the whole path from a green build to an
install link:

```bash
python tools/ship_to_phone.py all
```

1. `sango2-ios` builds the unsigned IPA on a macOS runner.
2. The IPA is uploaded to the R2 bucket through the Cloudflare Worker proxy
   (`/api/r2/upload`, no credentials needed).
3. The `ipa-web-signer` repository signs it with the certificate in `certs/`
   and publishes the signed IPA, an OTA `manifest.plist` and an install page
   back to the bucket.
4. `tools/verify_signed_ipa.py` downloads the result and checks that it is a
   signed arm64 app bundle with all its resources.

The result is an `itms-services://` link.  Open the install page on the iPhone
(Safari) and tap **Install**; if iOS complains that the app cannot be
verified, trust the developer profile under
*Settings → General → VPN & Device Management*.

The page, the manifest and a copy of the signed IPA are published under
`sango2/` as well, so the link keeps working even when a published build is
removed from the bucket again.

The signed build is also listed on the KORRIDOR hub under **Games** (the
`ship_to_phone.py` step `approve` publishes it in the admin registry), so the
phone can download the IPA from the hub itself.

Current build:

| | |
|---|---|
| Install page (stable) | `https://pub-a389a0d7145848308400196fc87d192d.r2.dev/sango2/install.html` |
| Version | 0.2.0 (build 3) |
| Bundle id | `com.apps.epid` (the provisioning profile decides it) |
| Size | 29.8 MB |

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

## The UI test (proof that it is playable)

`port/UITests/PlayabilityUITests.swift` plays the game on a simulator and
checks every step through the app's accessibility tree:

1. the faction picker appears and lists the factions of `Times1.ini`,
2. tapping a faction opens the map (the status line says whose turn it is),
3. tapping one of our generals selects it,
4. the cities it can reach are marked, tapping one moves the general there
   (the test reads back the city the general stands in),
5. "結束回合" hands over to the AI and the turn counter advances.

The workflow `.github/workflows/ui-test.yml` runs it on a macOS runner
(`xcodebuild test`) and uploads a screenshot of the map.

Two launch switches help the automation:

| Switch | Effect |
|---|---|
| `-sango2.reset YES` | wipe the saved game before starting |
| `SANGO2_AUTOSTART=1` | skip the faction picker and start the scenario |

## How a tap on the map is resolved

At the default zoom the 1280×960 map is shown at 0.3×, so a city marker is
only 7 screen points across and neighbouring markers are only a few points
apart.  Enlarging every button to a 44 point touch target makes those
targets overlap, and UIKit gives the tap to whichever marker happens to be
drawn on top — tapping a city could select a general standing next to it.

The canvas therefore handles every tap itself and gives it to the marker
whose centre is nearest to the touch (within 24 screen points).  A tap on a
city icon always selects that city, a tap on a portrait always selects that
general.  The last action is shown in the line above the toolbar.

## Converter

```bash
python tools/convert_assets.py            # assets -> port/Resources/assets + assets.json
python tools/pak_extract.py game/SANGO2.PAK --extract assets
python tools/shp_decode.py assets/Shape/Map/ChinaMap.SHP out.png
```
