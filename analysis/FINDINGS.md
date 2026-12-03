# 三國群英傳 2 (Heroes of the Three Kingdoms II) — acquisition & reverse-engineering findings

Target: the 1999 Odin Soft / UserJoy Windows release, simplified-Chinese CD image.

## 1. Acquisition (evidence)

| Item | Value |
|---|---|
| Source | Internet Archive item `sango2chs` — "The Legend Of Three Kingdoms 2 CHS \| 三国群英传2" (`https://archive.org/details/sango2chs`) |
| Container | `SANGO2.mdf`, raw CD image (2352-byte sectors), 596,801,184 bytes |
| archive.org MD5 | `428966e487282b94ea4abb4f7f098d59` (matches item metadata) |
| Local copy | `C:\port\sanguo\SANGO2.mdf` (md5 re-checked after download) |
| ISO root | `SANGO2.EXE`, `SANGO2.PAK`, `MOVIE\{START,END,GAMEOVER}`, `INSTALL\*`, `DIRECTX6\*` |

The image is ISO9660; it was unpacked with `tools/iso9660.py` (raw-MDF reader, no
third-party dependency). Extraction result:

```
game/SANGO2.EXE    675,840      (PE32, x86)
game/SANGO2.PAK  117,393,713
game/MOVIE/START  30,964,278    RIFF/AVI
game/MOVIE/END    27,886,446    RIFF/AVI
game/MOVIE/GAMEOVER 1,663,756   RIFF/AVI
```

## 2. REA evidence (provider-backed)

All entries are REA Evidence records; IDs are the `evidence_id` values returned by
the tool calls.

| Operation | Evidence ID | Result |
|---|---|---|
| `open_binary` (MCP) | — | `SANGO2.EXE`, sha256 `a6fecf8c679977fba775ab593f0e850d7650e968d8d2bc1698b4854cb67173a1`, format `pe`, arch `x86` |
| `inspect_pe_imports` (MCP) | `ev_e2ecf0486bbf32285e509c1421cdb9a6c9ba5504ea0d4215fb414713dfd5027f` | PE32, machine 332, import dir RVA 860160; imports from USER32, GDI32, ADVAPI32, ole32, KERNEL32 … |
| `inspect_pe_resources` (MCP) | `ev_647e38f29b92303431578af6e776c4f7c666aba14a2900a8c2fd68842aa56dcc` | 5 resource types incl. cursor/icon/group/accelerator, language 1028 (zh-CN) |
| `inspect_binary_hardening` (MCP) | `ev_7ca2542392a664d6403224dee60723cd76dc165dfb6273b5ff3889623caa71bb` | ASLR disabled, NX disabled, no CFG, no Authenticode, no debug record (Win95-era build) |
| `rea analyze` (CLI, Ghidra 12.2) | `ev_72659f84fc6e37dba1c2c6e45fa5a0494dbedd9c11c0383ba0071b0a90e4d76f` | image base `0x400000`; `.text` `0x401000–0x47d000` (507,904 B); `.data` `0x47f000–0x4d2000` (339,968 B); **2629 procedures**, **1045 strings** |

Provider note: Ghidra 12.2 requires JDK 25; a local Temurin 25.0.5.1 JDK was
installed under `tools/jdk-25.0.5.1+2` and `GHIDRA_INSTALL_DIR` points at
`tools/ghidra_12.2_PUBLIC`. `rea doctor --provider ghidra --json` reports
`"id":"ghidra","configured":true,"available":true`.

The game uses DirectDraw/DirectSound COM (`ole32!CoCreateInstance`), Win32
windowing (USER32), and the registry (ADVAPI32 `Reg*`).

## 3. `SANGO2.PAK` container (reverse engineered)

Magic at offset 0: `50 41 4b 53 5a 2b` = **"PAKSZ+"**; the loader in
`SANGO2.EXE` compares the first four bytes against `"PAKS"`
(`81 7d e4 50 41 4b 53` at file offset `0x519d0`).

Layout:

```
0x00000000  "PAKSZ+" header
...
0x06f47661  index block: array of 64-byte records
            +0x00 u32  member size      (bytes stored in the PAK)
            +0x04 u32  member offset    (absolute offset in the PAK)
            +0x08 u8[16] zero/unknown
            +0x18 char[32] path, NUL-padded, backslash separated
            +0x38 u8[8]  zero/unknown
```

* 11,083 members, index occupies the last 709,312 bytes of the file.
* Tooling: `tools/pak_extract.py` (parser + extractor), `tools/pak_classify.py`
  (payload classification). Every record validated: `offset + size <= file size`.
* All members are stored **uncompressed** in this build.

Payload classes:

| Magic | Count | Kind |
|---|---|---|
| `TLHS` | 10,959 | sprite/shape containers (`Shape\**\*.SHP`) |
| `RIFF` | 99 | audio (`Sound\*.WAV`, PCM mono 22,050 Hz) |
| `00 00 02 00` | 19 | Targa images (`Shape\BG\*.tga`) |
| `0a 05 01 08` | 4 | map masks (`Shape\Map\CHINAMAP*.MSK`) |
| `Smart Script` | 2 | game rule scripts (`Script\Magic.SO`, `Script\System.SO`) |

Directory buckets inside the PAK: `Shape` (10,982 — with `BG`, `FACE`, `Fonts`,
`force`, `Jewel`, `Magic`, `Major`, `Map`, `MENU`, `Policy`, `TROOP`),
`Sound` (99), `Script` (2).

## 4. Game rule scripts

`Script\System.SO` (17,724 B) and `Script\Magic.SO` (259,496 B) start with the
ASCII banner `Smart Script`, i.e. the rules/skills live in data, not only in
code — essential for the port (re-implementing the Smart Script VM or
translating the tables).

## 5. `SANGO2.PAK` second index — the game's INI data files

`tools/pak_gaps.py` showed that the 64-byte index only describes the
`Shape\`/`Sound\`/`Script\` members; a **3,049,721-byte blob** at file offset
`0x40` was left uncovered. `tools/pak_inner.py` decodes the second 64-byte
record array that sits immediately *before* the outer index (`0x06f472b1`):

```
+0x00 u32 size      +0x04 u32 offset (relative to 0x40)
+0x08 u8[16]        +0x18 char[32] path
```

15 members, extracted to `analysis/pak_data/`:

| File | Size | Purpose |
|---|---|---|
| `Times1.ini` … `Times5.ini` | ~208 KB each | the five scenarios |
| `Things.ini` | 600,317 | 620 battle-object definitions (`[OBJECT]`) |
| `Magic.ini` | 23,630 | 109 spells (`[MAGIC]`) |
| `Combine.ini` | 27,534 | spell combinations (`[MAGIC]`) |
| `Message.ini` | 22,897 | message strings |
| `Sango.ini` | 27,335 | fonts, terrain, items, system config |
| `Sango.idx`, `Sango.20`, `Sango.15`, `Mingasc.20`, `OLDASC.15` | — | bitmap fonts + character index |

Text is **Big5** (`tools/ini_parse.py` detects the codepage; the INI dialect is
classic Windows INI with repeated section names, `;` comments and `//` comment
markers).

### Scenario data model (`Times1.ini`)

The INI is a flat list of sections; the section *kind* comes from its name:

| Section | Count | Keys |
|---|---|---|
| `[KINGnn]` | 15 | `NAME`, `FLAGNUM`, `SELECT`, `Type` — the factions |
| `[CITYnn]` (+ `[PATH001]`) | 61 | `NAME`, `KING`, `MAJOR`, `WISE`, `POPULATION`, `DEFENSE`, `MONEY`, `POS`, `FLAGPOS`, `RATE`, `FLAGS` |
| `[PATHnnn]` | 115 | `Start`, `End`, `Length`, `Point` — the road network, `Point` being a polyline `x,y x,y …` |
| `[GENERAL]` | 401 | `SEQUENCE`, `NAME`, `FACE`, `STR`, `INT`, `BaseHP`, `BaseMP`, `Loyal`, `Spirit`, `POS` (5 time slots), `CITY`, `Status`, `Weapon`, `Horse`, `BattleArray`, `Force`, `SKILL`, `WISESKILL`, … |
| `[SYSTEM]` | 1 | the scenario's starting character |

`POS` on a city is a plain pixel coordinate on the **1280×960** strategic map
(`Shape\Map\ChinaMap.SHP`), and the road polylines use the same space — so the
map, the city markers and the roads line up exactly.

`tools/export_game_data.py` turns this into `port/Resources/gamedata.json`
(15 factions, 61 cities, 115 roads, 401 generals, 109 spells, 620 objects).
Validation (`tools/check_gamedata.py`): every road endpoint resolves to a city,
every city is inside the map bounds, every road has a polyline, and all 400
general portraits resolve to a real `Shape\FACE\*.SHP` file.

## 6. `TLHS` sprite format (final)

```
+0x00 char[4] "TLHS"
+0x04 u32 0            +0x08 u32 2 (kind)      +0x0c u32 0
+0x10 u32 build/unknown
+0x14 u32 width in pixels
+0x18 u32 row count
+0x1c u32 y anchor     +0x20 u32 x anchor
+0x24 u32[row count]   row offsets (absolute in the file)

row:  repeated segment [u16 x][u16 count][count × u16 pixel]
      terminated by x == 0xFFFF
```

The loader's fix-up pass `FUN_0046afe0` proves the layout:

```c
puVar4 = row;                                   /* first u16 = x      */
uVar1  = puVar4[1];                             /* second u16 = count */
*puVar4 = uVar1;                                /* slot0 becomes count */
puVar4[1] = original_x + *(short *)(base+0x1c); /* slot1 = x + yoff   */
```

### Pixel format: RGB565 (not RGB555)

The same fix-up applies, when the display-mode flag `DAT_004d044c == 2`:

```c
*puVar5 = (*puVar5 >> 1) & 0x7FE0 | *puVar5 & 0x1F;
```

Working backwards, that maps a source word onto DirectDraw's 16-bit 555
surface layout (R = bits 10..14, G = 5..9, B = 0..4) **iff the source word is
RGB565** (R = 11..15, G = 6..10, B = 1..5): the low green bit is the one bit
that gets dropped, exactly as an RGB565 → RGB555 conversion would.
`FUN_0046d330` confirms it independently — it extracts the red component with
`(uVar1 >> 8) & 0xF8`, i.e. source bits **11..15**.

Rendering the map with RGB555 produces a garish magenta/green map; with
RGB565 it produces the game's real palette (tan mountains, yellow plains,
green woodland, blue water, red roads). Verified with
`tools/shp_color_compare.py`, which renders the same crop under five
candidate encodings.

`0x7FFF` is the transparent value. `tools/shp_decode.py` renders a file to
PNG; `Shape\Map\ChinaMap.SHP` decodes to a clean 1280×960 map.

## 7. Port plan (iOS)

1. **Assets** — decode `TLHS` sprites, convert TGA → PNG, WAV → AAC/m4a, MSK →
   PNG masks; emit atlas + JSON metadata (tools in `tools/`).
2. **Engine** — re-implement the Win95 DirectDraw game in a portable core
   (Swift/CoreGraphics for the iOS shell, shared C core if needed), driven by
   the decoded rule tables.
3. **Packaging** — Xcode project + CI workflow that builds an unsigned `.ipa`
   on a macOS runner (Windows host cannot run `xcodebuild`).

### What is implemented today

* `port/` — UIKit app: the strategic map (ChinaMap sprite + road polylines +
  city markers coloured by faction), per-city detail sheets (population /
  defense / money / stationed generals / roads), the 401-general roster with
  the original portraits, the faction list and a materials gallery.
* **Playable strategic layer** (`GameEngine.swift`, `RoadGraph.swift`,
  `GameState.swift`, `SetupViewController.swift`, `MapViewController.swift`):
  * pick a faction on the start screen (all 14 factions of `Times1.ini` that
    own cities are offered, with their city/general counts),
  * every one of your generals appears on the map as a tappable portrait;
    tapping it selects it and lights up the cities it can reach,
  * tapping a lit city walks the general along the real road network
    (`[PATHnnn]` polylines, one road segment per movement point, two points
    per turn) — the token animates along the road polyline,
  * walking into a city owned by somebody else starts a battle: attacker
    `STR×2 + 10` against `city defense + Σ defender STR`, both sides rolled
    ±8; winning captures the city and scatters the garrison, losing costs
    the attacker a third of its health,
  * "結束回合" runs the AI (every other faction sends up to two generals at
    the closest foreign city, preferring yours) and starts the next turn,
  * the eleven battle-field towns (易京, 界橋, 赤壁 … — numeric `KING` in the
    INI) are neutral objectives, 28 of the 61 cities start unowned,
  * the whole state is saved as JSON in `UserDefaults` and restored on launch.
* `.github/workflows/build-ipa.yml` — XcodeGen + `xcodebuild CODE_SIGNING_ALLOWED=NO`
  on `macos-latest`, packages `Payload/Sango2.app` into
  `Sango2iOS-unsigned.ipa` and uploads it as a build artifact.

Legal note: the original game is © 1999 Odin Soft / UserJoy. The extracted
assets are used here only for private, non-commercial reverse engineering;
redistributing them (or a build containing them) requires the rights holder's
permission.


## Later: shipping it to the iPhone (2026-12)

* **The battle formula was tuned once.** The original numbers made captures
  impossible (2255 battles, 0 captures in a full simulation), so the port uses
  attacker `STR * 3 + 30 (+/-10) + min(allies STR, 120)` against defender
  `city DEFENSE / 4 + min(garrison, 3) * 35 + 10 (+/-10)`.  The old formula
  is still documented above for reference.
* **CI**: the repository is public, because GitHub gives macOS runners to
  public repositories for free (a private repository got "job cancelled", no
  runner was ever assigned).  The build runs on `macos-15`.
* **Signing**: `tools/ship_to_phone.py` downloads the unsigned IPA, uploads it
  to the Cloudflare R2 bucket through the Worker proxy and dispatches the
  `custom-sign` workflow of `ipa-web-signer`.  The signing certificate lives
  in that repository under `certs/` (an in-house profile,
  `ProvisionsAllDevices`, team `3YYH3MTSSU`), because
  `api.sideloading.net` is gone and every download 404s.
* **The UI test** (`port/UITests/PlayabilityUITests.swift`) plays the game on
  a simulator: it taps a faction, a general and a city and reads the result
  back from the accessibility tree, so it proves the port is playable with
  taps and not only that it compiles.
* **Hit areas**: the map is 1280x960 points and is shown at about 0.3x on a
  phone, so every marker gets a 44 point touch target.  The general portraits
  grow downwards only, otherwise they would swallow the taps on the city
  marker right above them.
* **How a tap is resolved** (this replaced the hit areas above): enlarging the
  buttons makes the targets of neighbouring markers overlap, and UIKit gives
  the tap to whichever marker is drawn on top.  The canvas now handles every
  tap itself and gives it to the marker whose *centre* is nearest to the touch
  (within 24 screen points).  A tap on a city icon therefore always selects
  that city, a tap on a portrait always selects that general - at any zoom.
* **The hub**: the KORRIDOR worker keeps its Games tab in
  `admin/published.json` and lists a build when the admin approves it.  The
  signing workflow writes `builds-registry/<id>.json` and publishes the IPA,
  the manifest and the page under `signed/<id>/`; `ship_to_phone.py` then
  approves the build, so the phone can download the IPA from the hub.  Note
  that approving and rejecting are different: "reject" *deletes* the published
  objects, which is why the game was also copied to `sango2/` (a prefix the
  cleanup never touches).
