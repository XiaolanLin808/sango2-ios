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

## 5. Port plan (iOS)

1. **Assets** — decode `TLHS` sprites, convert TGA → PNG, WAV → AAC/m4a, MSK →
   PNG masks; emit atlas + JSON metadata (tools in `tools/`).
2. **Engine** — re-implement the Win95 DirectDraw game in a portable core
   (Swift/CoreGraphics for the iOS shell, shared C core if needed), driven by
   the decoded rule tables.
3. **Packaging** — Xcode project + CI workflow that builds an unsigned `.ipa`
   on a macOS runner (Windows host cannot run `xcodebuild`).

Legal note: the original game is © 1999 Odin Soft / UserJoy. The extracted
assets are used here only for private, non-commercial reverse engineering;
redistributing them (or a build containing them) requires the rights holder's
permission.
