# Sango 2 (1.05+) — Screen layouts, hit boxes and draw recipes

Source: `C:\port\sango2\三国群英传2 原版修正版1.05+\Sango2.exe`
sha256 `dd50853c0c2878f2c20e4036620aeb7310570eb6c7bcaf5724cfe4b71ac763ec`

Reverse engineered with **REA MCP → Ghidra 12.2**.
Static analysis only — every rectangle and coordinate below is read out of the
decompiled code, never from a screenshot.

Machine-readable twins:

* `ui_windows.json` — all 70 window descriptors and every item table
* `sango2_spec.json` — the consolidated spec (windows + items + screens + palette + battle formulas)
* `battle_formulas.json` — the battle simulation half

---

## 1. The UI framework

### 1.1 Window descriptor — stride `0x40`

| offset | meaning |
|---|---|
| `+0x00` | x (screen pixels) |
| `+0x04` | y (screen pixels) |
| `+0x08` | width |
| `+0x0C` | height |
| `+0x10` | init/draw callback `void cb(window*, int msg)` |
| `+0x14` | flags (bit 3 = "busy", bit 0x18 = visible) |
| `+0x18` | item count |
| `+0x1C` | pointer to the item array |
| `+0x20` | initial focus index |
| `+0x3C` | frame stamp |
| `+0x40` | absolute x (set at open time) |
| `+0x44` | absolute y (set at open time) |

`FUN_0041C889(window)` opens a window: it stores the absolute origin
(`+0x40`, `+0x44`) and calls the init callback with message `2`.

### 1.2 Item descriptor — stride `0x38`

| offset | meaning |
|---|---|
| `+0x00` | x relative to the window origin |
| `+0x04` | y relative to the window origin |
| `+0x08` | width |
| `+0x0C` | height |
| `+0x10`, `+0x14` | auxiliary fields (scroll state, list index …) |
| `+0x18` | click callback `void cb(item*, int msg)` |
| `+0x1C` | owner window pointer |
| `+0x20` | index / data value |

### 1.3 Item rectangle and hit test

```csharp
// FUN_0041CDAA(item, outRect)
rect.x = owner[0x40] + item[0x00];
rect.y = owner[0x44] + item[0x04];
rect.w = Min(owner[0x08], item[0x08]);
rect.h = Min(owner[0x0C], item[0x0C]);

// FUN_0041CF77(item, mouseX, mouseY) - exclusive edges
bool Hit(item, int mx, int my)
{
    var r = Rect(item);
    return r.x < mx && mx < r.x + r.w && r.y < my && my < r.y + r.h;
}
```

The right/bottom edges are **exclusive** — a click exactly on `x + w` misses.

### 1.4 Click dispatch

```csharp
// FUN_0041D160(window, msg)
if (msg == 0x200 && (input[4] & 0x10000) != 0)      // left mouse button
{
    for (int i = 0; i < window.itemCount; i++)
        if (Hit(window.items[i], mouseX, mouseY))
            window.items[i].click(window.items[i], 4);  // msg 4 = "clicked"
}
```

Window callback message codes seen in the dump:

| msg | meaning |
|---|---|
| `1` | open / initialise |
| `2` | draw |
| `4` | item clicked |
| `8` | close |
| `0x400` | focus gained |
| `0x80000` | closed / teardown |
| `0x1000`, `0x2000` | list scroll down / up (world-map HUD) |

### 1.5 Drawing primitives

| function | purpose |
|---|---|
| `FUN_0046B150(name)` | load a shape by name (`MENU\…`, `POLICY\…`, `MAP\…`) |
| `FUN_0046B890(x, y, shape, flags)` | blit a shape |
| `FUN_00437CD9(shape)` | blit a shape full screen |
| `FUN_0041D1E0(x, y, w, h, colour, flags)` | fill a rectangle |
| `FUN_00468A10(x, y, flags, colour, shadow, fmt, arg…)` | printf-style text |
| `FUN_0046CCC0(text, x, y, flags, colour, shadow)` | CJK string (no printf) |
| `FUN_0046C970(x, y, w, h)` / `FUN_0046CA60` / `FUN_0046CAB0` | push / pop the source clip rect |
| `FUN_0046C5B0(4)` / `FUN_0046C6E0()` / `FUN_0046C710()` | begin / end text-draw session |
| `FUN_0041DEF3(item, text, normal, shadow, selected, selectedShadow)` | draw the focused item's label |
| `FUN_004697B0(sound, volume)` | play a sound |
| `FUN_0046CDA0(musicId)` | switch the music track |
| `FUN_0046BEE0(0x40)` | fade out |
| `FUN_0046B580()` | fade in |

The screen background colour is the global `DAT_0048CD2C`
(`0x8F` on most screens, `0x90` on the world map).

### 1.6 Palette (RGB565 in the data, RGB555 on the screen)

The shape data and the colour constants are stored as **RGB565** (red in the
high bits), but the running game renders into a **RGB555** DirectDraw
surface (`DAT_004D25CC` is 2, `DAT_0049D7FC` is 1 and the surface mask
`_DAT_0049DD48` is `0x7BDE`).  Every colour is therefore narrowed down to
five bits per channel before it reaches the screen:

```
((value >> 1) & 0x7FE0) | (value & 0x1F)
```

`FUN_0046B3D0` does that to the shape pixels and `FUN_00455F8B` does it to
the palette constants, so the port decodes the colours the same way:
`r = (v >> 10) & 0x1f`, `g = (v >> 5) & 0x1f`, `b = v & 0x1f` on the
narrowed value, with `c * 255 / 31` widening a channel to eight bits.

| value | on the screen | use |
|---|---|---|
| `0xFFFF` | 255,255,255 | normal text |
| `0x8410` | 131,131,131 | text shadow, panel borders |
| `0xF904` | 255,164,32 | selected text |
| `0x8082` | 131,16,16 | selected text shadow |
| `0x2104` | 16,16,16 | second-level shadow (triple-text mode) |
| `0x84D2` | 131,164,164 | muted text used in `D1_1B` triple-text mode |
| `0x008F` | 0,0,123 | panel fill colour (`DAT_0048CD2C` on the menu screens) |
| `0x0090` | 0,0,131 | panel fill colour on the world map |

### 1.7 Fonts (from `SANGO.INI`)

| section | Chinese font | cell | bytes/line | ASCII font | cell | bytes/line |
|---|---|---|---|---|---|---|
| `FONTS01` | `SANGO.20` + `SANGO.IDX` | 20×20 | 60 (3 B/row) | `MINGASC.20` | 10×20 | 40 (2 B/row) |
| `FONTS02` | — | — | — | shape font `WP` | 8×10 | — |
| `FONTS03` | — | — | — | shape font `MNUM` | 10×15 | — |
| `FONTS04` | `SANGO.15` + `SANGO.IDX` | 16×15 | 30 (2 B/row) | `OLDASC.15` | 8×15 | 15 (1 B/row) |
| `FONTS05`, `FONTS06`, `FONTS07` | — | — | — | shape fonts (`WS`, `TNUM`, …) | | |

Bitmap font decoding (validated pixel-exactly, IoU 1.000 for 15/16 glyphs):
`cell = rows × bytes/row`, MSB-first, glyph slot =
`(lead − 0x81) × 157 + (trail < 0x7F ? trail − 0x40 : trail − 0x62)`.

The pen advance is **not** the cell width by accident: `FUN_0042E400` reads
`ChineseWidth` and `EnglishWidth` out of `SANGO.INI` and stores them in
`DAT_004C8924` (Han) and `DAT_004C8940` (ASCII); `FUN_0046CCC0` adds the
matching one after every character.

| font | Han advance | ASCII advance |
|---|---|---|
| `FONTS01` (`SANGO.20`) | 20 | 10 |
| `FONTS04` (`SANGO.15`) | 16 | 8 |

The era labels are stored with a space between every Han character, so they
advance 20 + 10 = **30 pixels** each, which is the pitch the 30 pixel row
pitch of the lists comes from.

---

## 2. Screen registry

The screen dispatcher tables are:

| table | ids |
|---|---|
| `DAT_0048CD50` | 1 → `FUN_0041B94A` (world map), 2 → `FUN_00444459` (battle), 3 → `FUN_00423973` (internal affairs), 4 → `FUN_00447F39` (battle prep) |
| `DAT_0048CD70` | 5 → `FUN_00435840`, 6 → `FUN_00435FB7`, 7 → `FUN_00436320` |
| `DAT_0048CD68` | battle entry |

Draw mode global `DAT_004A648C`:

| value | renderer |
|---|---|
| 1 | `FUN_0046B800` |
| 2 | `FUN_0046BE40(…, 1, 0, 0x280, 0x1E0, …)` |
| 3 | `FUN_0046BE40(…, 1−x, −y, 0x280, 0x1E0, …)` — scrolled world map |
| else | `FUN_0046B7D0` |

---

## 3. Title screen

**Window** `0x4899F8` — `(0, 0) 640 × 480`, init `FUN_0041E1EC`, 4 items.

| # | rect (x, y, w, h) | callback | action |
|---|---|---|---|
| 0 | 179, 180, 125, 28 | `FUN_0041E2E9` | MAIN01 — 開始遊戲 → era select |
| 1 | 348, 182, 125, 28 | `FUN_0041E42E` | MAIN02 |
| 2 | 178, 211, 128, 29 | `FUN_0041E4F3` | MAIN03 |
| 3 | 345, 210, 128, 30 | `FUN_0041EE5E` | MAIN04 |

Draw recipe (`FUN_0041E1EC`, message 2):

```csharp
BlitFullScreen(LoadShape("MENU\\TITLEBG"));
BeginText(); SetTextMode(4);
DrawText(600, 0x1D0, 0x400, 0xFFFF, 0x8410, "%s", "V1.05");
EndText();
```

The four menu labels are **shape pairs** (`MENU\MAIN01A` / `MENU\MAIN01B`, …);
the highlighted item swaps to the `B` variant. The focus index is stored at
`param_1[0x24]` and the "hovered ruler id" at `DAT_004A6494`.

---

## 4. Era select

**Window** `0x48E1C0` — `(233, 92) 174 × 226`, init `FUN_00437FC0`, 5 items.

| # | rect | absolute | data | callback |
|---|---|---|---|---|
| 0 | 33, 56, 120, 30 | 266, 148 | 0 | `FUN_00437EDA` |
| 1 | 33, 92, 120, 30 | 266, 184 | 1 | `FUN_00437EDA` |
| 2 | 33, 128, 120, 30 | 266, 220 | 2 | `FUN_00437EDA` |
| 3 | 33, 164, 120, 30 | 266, 256 | 3 | `FUN_00437EDA` |
| 4 | 33, 200, 120, 30 | 266, 292 | 4 | `FUN_00437EDA` |

Absolute rows are `148 + 36 · row`.

Draw recipe:

```csharp
BlitFullScreen(LoadShape("MENU\\TITLEBG2"));
FillRect(win.x + 0x1C, win.y + 4,  0x78, 0x20, bg);   // title strip
FillRect(win.x + 4,  win.y + 0x30, 0xA6, 0xAE, bg);   // list body
Blit(win.x, win.y, LoadShape("MENU\\C3_A"));
```

Item text (`FUN_00437EDA`, message 2) uses the pointer table at `0x48E068`:

| data | label (Big5, spaces between glyphs) | scenario file (table at `0x48E080`) |
|---|---|---|
| 0 | 黃 巾 之 亂 | `Times1.INI` |
| 1 | 討 伐 董 卓 | `Times2.INI` |
| 2 | 群 雄 割 據 | `Times3.INI` |
| 3 | 赤 壁 之 戰 | `Times4.INI` |
| 4 | 三 國 鼎 立 | `Times5.INI` |

(`Times6.INI` exists at `0x48E2F4` but the menu only exposes 5 eras.)

Selected label colours: normal `0xFFFF` / shadow `0x8410`,
selected `0xF904` / shadow `0x8082`.

Clicking an era (message 4):

```csharp
PlaySound("ACCEPT");
PushClip(item.owner);
FUN_0042E233(scenarioFileName);         // load the scenario
DAT_004A64F4 = FUN_004093F1(&DAT_0048E360);
OpenWindow(&DAT_0048E220);              // faction select
OpenWindow(&DAT_0048AD10);              // faction map
OpenWindow(&DAT_0048AE40);              // faction info
```

A second era-select variant lives at `0x489CB0` — `(100, 100) 174 × 226`,
items `0x489B98` with the same 120×30 rows but absolute x 133 and y
156/192/228/264/300 and per-item callbacks `FUN_0041F302`, `FUN_0041EFB4`,
`FUN_0041F3A1`, `FUN_0041F426`, `FUN_0041F4C7`.

---

## 5. Faction / ruler select

`FUN_00437EDA` (the era item's callback) opens three windows, in this order,
and the draw order follows the opening order:

| window | rect | init | items |
|---|---|---|---|
| `0x48E220` | 0, 0, 200, 360 | `FUN_0043821E` | `0x48AD70` (2) |
| `0x48AD10` | 139, 0, 350, 450 | `FUN_00428231` | — |
| `0x48AE40` | 0, 333, 640, 147 | `FUN_004285B2` | — |

Shared item table `0x48AD70`:

| # | rect | callback |
|---|---|---|
| 0 | 17, 56, 80, 280 | `FUN_004258BB` — the ruler list |
| 1 | 118, 42, 18, 287 | `FUN_004261DE` — scrollbar (aux2 = 1) |

The pop-up menu `0x489D80` (0, 0, 68, 59) with the item table `0x489D10`
is opened on top of them.

### The panel window `FUN_0043821E`

| message | what it does |
|---|---|
| 1 | `FUN_00438179` builds the ruler list; `window[0x34]` = count, `window[0x30]` = list, `window[0x2C]` = scroll = 0, `window[0x28]` = 9 visible rows, `window[0x24]` = 0x1E row pitch, `window[0x38]` = selected = 0 |
| 2 | `FUN_00437CD9(TITLEBG2)` (the full screen background), `FillRect(x+4, y+4, 0x84, 0x145, DAT_0048CD2C)`, `Blit(x, y, MENU\C3_B1)` (140 × 333) |
| 4 | plays `ACCEPT`, opens the pop-up `0x489D80` at `(150, (selected − scroll) * 0x1E + 0x32)` with `FUN_0041BED5(popup, 0x96, …)` |
| 8 | `DAT_004BD5AC = FUN_004283A4(selected)` — the ruler whose portrait and statistics are shown |
| 0x800 | starts the game: `DAT_004A64F0 = FUN_004093F1(list[selected])`, `_DAT_004A64FC = 1`, `DAT_004A64BC = 0`, `DAT_004A6444 = 1`, then `FUN_0043014B(&DAT_0048CD50)` switches to the world map |
| 0x80000 | closes the three windows and opens the era select window `0x48E1C0` again |
| 0x20 | frees the ruler list |
| 0x400 | cursor housekeeping only |

### Which rulers are in the list — `FUN_00438179`

A faction is kept when both of these hold:

* `FUN_0040975E(faction + 0xC) == 1` — the king really rules his own
  faction (his officer is in service **and** sits in a city the king owns);
* `faction + 0x340` (the `SELECT` count) is not zero.

The faction objects are the 0x34A byte `KING` nodes.  The resulting counts
are **14, 18, 8, 8 and 5** for the five scenarios, and `FUN_004283A4`
(index → faction) agrees with the visible list in every scenario.

### The ruler list — `FUN_004258BB`

Nine rows of 30 pixels, drawn at `(item.x, 56 + row * 30)`:

| state | colour | shadow |
|---|---|---|
| the row's flag is −1 (greyed out) | `0x8410` | `0x2104` |
| the selected row | `0xF904` | `0x8082` |
| every other row | `0xFFFF` | `0x8410` |

The names are **not** clipped — the item's draw does not set a clip
rectangle.  Message `0x200` (mouse) follows the mouse with the selection
and dispatches the click when the button is released.

### The name layout — `FUN_0040821D`

The original measures the Big5 name in **bytes**:

| bytes | Han characters | result |
|---|---|---|
| 4 | 2 | `" X  Y"` |
| 6 | 3 | `" XYZ"` |
| 8 | 4 | verbatim |

### The statistics — `FUN_004285B2` (message 2)

```csharp
FillRect(4, 337, 0x84, 0x8B,  bg);
FillRect(140, 414, 0x1F0, 0x3E, bg);
Blit(0, 333, LoadShape("MENU\\C3_B2"));      // 640 x 147
Blit(19, 347, the ruler's portrait);          // 100 x 120
DrawText(146, 389, "城數   %d",   cities);
DrawText(146, 407, "關卡數 %d",   passes);
DrawText(314, 389, "武將數 %d",   generals);
DrawText(314, 407, "總兵數 %d",   troops);
DrawText(476, 389, "人口 %d人",   population);
DrawText(476, 407, "金錢 %d",     money);
```

The formats live in the binary at `DAT_0048B484 .. DAT_0048B4C0`, the
offsets are relative to the window's origin (0, 333), and the portrait is
the faction king's shape at `(x + 0x13, y + 0x0E)`.

| statistic | function | how it counts |
|---|---|---|
| 城數 | `FUN_00409C1D(faction, 4)` | the faction's cities with `flags & 4` |
| 關卡數 | `FUN_00409C1D(faction, 2)` | the faction's cities with `flags & 2` |
| 武將數 | `FUN_00409D19` | the faction's officers with `general + 0x91 == 1` (登 / 登用) |
| 總兵數 | `FUN_00409D5F` | the sum of `general + 0x48 + general + 0x44` over the same officers |
| 人口 | `FUN_00409C6A` | the sum of `city + 0x8A` over **all** the faction's cities |
| 金錢 | `FUN_00409CAD` | the sum of `city + 0x92` plus the second list's `entry + 0x20` |

Two consequences that are easy to get wrong:

* the pass cities carry `KING = "1".."12"`, and those names do not resolve
  through `FUN_004093F1`, so a pass has no owner faction — **關卡數 is 0
  for every ruler** and the passes are always dimmed on the map;
* `general + 0x44` and `general + 0x48` are never initialised, so
  **總兵數 is 0** at the start of a scenario.

`general + 0x91` is the status class (`FUN_0042C376`): 未 → `0x2000`,
登 / 登用 → 1, 野 / 在野 → 8, 俘 / 俘虜 → 2, anything else → 8.
`FUN_0042C21E` gives an employed officer the owner faction of the city he
sits in (`general + 0xCB = city + 0x10`).

### The map panel — `FUN_00428231` (message 2)

```csharp
Blit(139, 0, LoadShape("MENU\\D1_1B"));      // 500 x 410, NOT clipped
```

`FUN_0042810F` then draws one marker per city:

* cities with `flags == 1` are skipped (`FUN_00405479`);
* `flags == 2` is a pass and gets `MENU\S02B`, every other city gets
  `MENU\S01B` (`FUN_00405499`);
* `x = 139 + 4 + posX * 0x1EC / 0x500`, `y = 0 + 5 + posY * 0x192 / 0x3C0`;
* the map positions are raw shorts at `city + 0x6E` and `city + 0x70`
  (`FUN_0042D60E`), and the map is 1280 × 960;
* a city whose owner (`city + 0x10`) is not the selected ruler is drawn
  with `FUN_00455E4A(8)` and the mode is restored with
  `FUN_00455E4A(0x10)`.

### The blend mode 8 — half brightness

`FUN_00457A73(0x10)` builds 17 runtime tables and `FUN_00457D12` computes
the scale `mode * 255 / 16` (mode 8 → 127).  From the assembly of
`FUN_00457D12`:

```
low[u]  = ((((u<<3)&0xf8) * scale)/255 & 0xf8) >> 3) | ((((u>>2)&0x38) * scale)/255 & 0xf8) << 2
high[u] = ((((u<<1)&0xf8) * scale)/255 & 0xf8) << 7) | ((((u>>6)&0xc0) * scale)/255 & 0xf8) << 2
dimmed  = low[V & 0xff] + high[0x200 + ((V >> 8) & 0xff)]
```

The tables are **added**, and they work on the 555 surface value `V`.

### The scroll bar — `FUN_0041D446` (message 2)

The thumb height is `(287 − 0x30) * visible / total` and the thumb offset
is `scroll * 239 / total`; for the first scenario that is a thumb of
`239 * 9 / 14 = 153` pixels.

```csharp
Blit(118, 42,           "MENU\\SB_V6");        // up arrow, 19 x 25
Blit(118, 305,          "MENU\\SB_V7");        // down arrow, 19 x 25
Clip(122, 66 + off, 18, thumb);
Blit(122, 66 + off,     "MENU\\SB_V0");        // the thumb, 11 wide
Clip(118, 65, 24, 241);
Blit(118, 65,           "MENU\\SB_V1");        // the track, 19 x 417
Blit(122, 66 + off + thumb, "MENU\\SB_V5");    // the cap, 11 x 5
```

The thumb is drawn **before** the body, and `SB_V1`'s columns 4..14 are
transparent, so the thumb shows through the frame.  A pressed arrow uses
`SB_V2` / `SB_V3`.

The widget state (`FUN_0041D37B`): `+0x20` = thumb pixel offset, `+0x24` =
visible, `+0x28` = scroll row, `+0x2C` = thumb height, `+0x30` = total,
`+0x34` = drag start Y, `+0x36` = drag start offset; the flags at `+0x14`
are `0x10` dragging, `0x20` up pressed, `0x40` down pressed.

The mouse handling (`FUN_0041D446` message `0x200` and `FUN_004261DE`)
uses `0x1000` up, `0x2000` down, `0x4000` page up and `0x8000` page down,
all clamped.  A mouse Y less than 24 pixels below the item's top is the up
arrow, 24 pixels above the bottom is the down arrow, and the track in
between splits into page up, thumb and page down.

### The pop-up — `0x489D80`

| # | rect | callback | art | on click |
|---|---|---|---|---|
| 0 | 0, 0, 68, 30 | `FUN_0041F62D` | `MENU\BUTTON09A` / `BUTTON09B` | plays `ACCEPT`, closes the pop-up (`FUN_0041CAB5(window, 0x400)`), then calls `DAT_004A6498` = `FUN_00438207` → `FUN_0041CAB5(0x48E220, 0x800)` — the game starts |
| 1 | 0, 30, 68, 29 | `FUN_0041F6AA` | `MENU\BUTTON10A` / `BUTTON10B` | closes the pop-up |

`FUN_0041E07C` clips the button art to the item's rectangle, so the cancel
button, whose art is 30 pixels high, loses its last row.

### The window framework

`FUN_0041CFCA(window, message)` sends the cancel message `0x80000` when it
receives a right button mouse event (flags `0x20000`) or a key event with
the flag `0x200000`; the faction panel's `0x80000` handler goes back to the
era select screen.

`FUN_0041C889` opens a window, but only one window is the "current" one
(`DAT_004A6478`).  While `DAT_004C2CE0 & 2` is set the opening is deferred
to `FUN_0041BDCD`, which opens the queued windows in order, so the **last**
one that was opened becomes the current window.  `FUN_0041C08A` (draw)
draws the saved window stack and then the current window, and for each of
them it calls the window's callback (message 2) and then its items
(message 2).

### Verification

The Unity port reproduces this screen **pixel for pixel**: the reference
image is rebuilt from the original art, the original fonts and the rules
above (`tools/check_faction_capture.py`), and the capture of the port
differs in **0 of 307,200 pixels** — the panel, the ruler list, the scroll
bar, the map, the information bar and the pop-up included.

---

## 6. World map

**Background**: `MAP\CHINAMAP` shape + `MAP\CHINAMAP1.MSK` mask +
`MAP\TEXTURE.TEX` (`FUN_0041AC66` / `FUN_0041AABF`).
Draw mode 3 scrolls the map (`DAT_004A648C = 3`).

**City markers** are sprite objects (`FUN_0041AB49`):

```csharp
marker = SpawnSprite(city.x, city.y, 0, 0x80, 0x33);   // 16.16 map coords
marker.owner = city;
flag   = SpawnSprite(city.x, city.y - 0x18, 0, 0, cityFlagShape[city.kind]);
```

**HUD window** `0x48A888` — `(0, 0) 640 × 480`, init `FUN_00428FEF`, 8 items
(table `0x48A6C8`):

| # | rect | callback | panel |
|---|---|---|---|
| 0 | 0, 0, 640, 138 | `FUN_00429634` | `MENU\D12A` — general status |
| 1 | 579, 14, 24, 24 | `FUN_00429AD3` | `MENU\D12K` / `MENU\D12H` |
| 2 | 600, 14, 24, 24 | `FUN_00429C34` | `MENU\D12L` / `MENU\D12I` |
| 3 | 522, 138, 118, 342 | `FUN_0042A1F3` | `MENU\D12B` |
| 4 | 112, 138, 410, 108 | `FUN_0042A318` | `MENU\D12C` |
| 5 | 112, 246, 410, 118 | `FUN_0042A5AF` | `MENU\D12D` |
| 6 | 0, 138, 112, 342 | `FUN_0042A86B` | `MENU\D12E` |
| 7 | 113, 365, 410, 114 | `FUN_0042A70D` | `MENU\D12J` |

Panel fills (background colour `DAT_0048CD2C`):

| item | fill rect (relative to the item origin) | shape |
|---|---|---|
| 0 | `(4, 4, 0x278, 0x82)` | `MENU\D12A` |
| 3 | `(3, 4, 0x6F, 0x14E)` | `MENU\D12B` |
| 4 | `(3, 3, 0x193, 0x66)` | `MENU\C12C` → `MENU\D12C` |
| 5 | `(3, 3, 0x193, 0x70)` | `MENU\D12D` |
| 6 | `(4, 3, 0x68, 0x14F)` | `MENU\D12E` |
| 7 | `(3, 4, 0x193, 0x6B)` | `MENU\D12J` |

### General status panel (`FUN_00429634`, item 0)

```csharp
FillRect(x + 4,  y + 4, 0x278, 0x82, bg);
Blit (x,      y,      LoadShape("MENU\\D12A"));
Blit (x + 10, y + 9,  rulerPortrait);
DrawText(x + 0x070, y + 0x10, "%s",  rulerName);
DrawText(x + 0x124, y + 0x10, "戰績   %d勝 %d敗", wins, losses);
DrawText(x + 0x07A, y + 0x28, "君主   %s",  lordName);
DrawText(x + 0x07A, y + 0x40, "等級   %d",  level);
DrawText(x + 0x07A, y + 0x58, "忠誠度 %d", loyalty);   // or "忠誠度 ---"
DrawText(x + 0x07A, y + 0x70, "疲勞度 %d", fatigue);
DrawText(x + 0x124, y + 0x28, "武力   %d", attack);
DrawText(x + 0x124, y + 0x40, "智力   %d", intellect);
DrawText(x + 0x124, y + 0x58, "士氣   %d", morale);
DrawText(x + 0x124, y + 0x70, "經驗值 %d", experience);
DrawText(x + 0x1DA, y + 0x28, "體力   %d", hp);
DrawText(x + 0x1DA, y + 0x40, "技力   %d/%d", tp, tpMax);
DrawText(x + 0x1DA, y + 0x58, "帶兵數 %d/%d", troops, troopMax);
```

All text uses colour `0xFFFF` with shadow `0x8410`.

### Left panel (item 6, `MENU\D12E`)

```csharp
FillRect(x + 4, y + 3, 0x68, 0x14F, bg);
Blit(x,      y,      LoadShape("MENU\\D12E"));
Blit(x + 0x1A, y + 0x34, LoadShape("MENU\\D12E"));
DrawText(x + 6, y + 0x070, label1);
Blit(x + 0x1A, y + 0x90, LoadShape("MENU\\D12E"));
DrawText(x + 6, y + 0x0CC, label2);
Blit(x + 0x1A, y + 0xED, LoadShape("MENU\\D12E"));
DrawText(x + 6, y + 0x129, label3);
```

### World-map menu and dialogs

| window | rect | init | items | panel |
|---|---|---|---|---|
| `0x489D80` | 0, 0, 68, 59 | `FUN_0041F5A9` | `0x489D10` (2) | — |
| `0x48AF38` | 114, 54, 412, 315 | `FUN_00428CB9` | `0x48AEA0` (1) | `MENU\D1_8B` + `MENU\D1_8C` |
| `0x48AED8` | 114, 54, 412, 315 | `FUN_00428A22` | `0x48AEA0` (1) | `MENU\D1_8A` + `MENU\D1_8C` |

Dialog draw (`FUN_00428CB9`):

```csharp
BlitFullScreen(LoadShape("MENU\\TITLEBG2"));
FillRect(x + 0x44, y + 4,   0x110, 0x27,  bg);
Blit   (x + 0x40, y,        LoadShape("MENU\\D1_8B"));
FillRect(x + 0x41, y + 0x36, 0x157, 0x101, bg);
Blit   (x,        y + 0x32, LoadShape("MENU\\D1_8C"));
```

### Settings

**Window** `0x489B38` — `(204, 240) 231 × 143`, init `FUN_0041E59C`,
4 items (table `0x489A58`).

```csharp
FillRect(x + 0x30, y + 4, 0x8B, 0x27, bg);
Blit(x, y, LoadShape("MENU\\C4"));
```

---

## 7. Internal affairs (內政) / policy

**Handler** `FUN_00423973`.

```csharp
DAT_0048CD2C = 0x8F;       // screen background colour
DAT_004A648C = 2;          // draw mode
FadeIn();
FUN_004238AF();
FUN_0041F740(0, 0x34, 0);

int palace = FUN_00409C1D(DAT_004A64F0, 4);
if      (palace < 0x09) { PlayMusic(0x0D); bg = LoadShape("POLICY\\PALAIS01"); }
else if (palace < 0x12) { PlayMusic(0x10); bg = LoadShape("POLICY\\PALAIS02"); }
else if (palace < 0x1A) { PlayMusic(0x0B); bg = LoadShape("POLICY\\PALAIS03"); }
else if (palace < 0x25) { PlayMusic(0x0C); bg = LoadShape("POLICY\\PALAIS04"); }
else                    { PlayMusic(0x0E); bg = LoadShape("POLICY\\PALAIS05"); }
BlitFullScreen(bg);
```

Two panels are opened:

| window | rect | init | items |
|---|---|---|---|
| `0x48A598` | 167, 88, 112 × 303 | `FUN_00423F12` | `0x48A3A0` (9) |
| `0x48A340` | 286, 88, 187 × 303 | `FUN_00423BAA` | `0x48A308` (1) |

**Menu items** (`0x48A3A0`), all `100 × 20` at x 18, y 50 + 28·row:

| # | absolute rect | callback | sound |
|---|---|---|---|
| 0 | 185, 138, 100, 20 | `FUN_00427893` | `ACCEPT` |
| 1 | 185, 166, 100, 20 | `FUN_00426508` | `ACCEPT` |
| 2 | 185, 194, 100, 20 | `FUN_004279EB` | `ACCEPT` |
| 3 | 185, 222, 100, 20 | `FUN_004240CF` | `ACCEPT` |
| 4 | 185, 250, 100, 20 | `FUN_00425CA2` | `ACCEPT` |
| 5 | 185, 278, 100, 20 | `FUN_0042807A` | `ACCEPT` |
| 6 | 185, 306, 100, 20 | `FUN_004288C3` | `ACCEPT` |
| 7 | 185, 334, 100, 20 | `FUN_0042893E` | `ACCEPT` |
| 8 | 185, 362, 100, 20 | `FUN_00427FE0` | `ACCEPT` |

**Right panel** (`0x48A308`) item 0 is the whole panel
(`0, 0, 640, 480`, callback `FUN_00423C46`):

```csharp
FillRect(x + 4, y + 4, 0xB3, 0x127, bg);
Blit(x, y, LoadShape("MENU\\D1B_B"));
Blit(x + 0x0B, y + 9, lordPortrait);
DrawText(x + 0x10, y + 0x08C, "時間   %d年", year);
DrawText(x + 0x10, y + 0x0A0, "君主   %s",  lordName);
DrawText(x + 0x10, y + 0x0B4, "城數   %d",   cities);
DrawText(x + 0x10, y + 0x00C8, "關卡數 %d",   passes);
DrawText(x + 0x10, y + 0x0DC, "武將數 %d人", generals);
DrawText(x + 0x10, y + 0x0F0, "總兵數 %d人", soldiers);
DrawText(x + 0x10, y + 0x104, "金  錢 %d",   money);
DrawText(x + 0x10, y + 0x118, "人  口 %d人", population);
```

**Policy yield panel** — shape `POLICY\YIELD` (`FUN_0044E9C2`),
items `0x491BC8`:

| # | absolute rect | callback |
|---|---|---|
| 0 | 162, 76, 100, 22 | `FUN_0044EC57` |
| 1 | 162, 100, 100, 22 | `FUN_0044ED1D` |
| 2 | 162, 124, 100, 22 | `FUN_0044EE0F` |

**Sub-panel A** (`FUN_0044EA26`, shape `MENU\D8_A`):

```csharp
FillRect(x + 4, y + 4,    0x68, 0x1E, bg);
FillRect(x + 4, y + 0x2C, 0x68, 0x5A, bg);
Blit(x, y, LoadShape("MENU\\D8_A"));
```

**Sub-panel B** (`FUN_0044EEA6`, shape `MENU\D8_B`):

```csharp
FillRect(x + 4, y + 4, 0xDA, 0x1A8, bg);
Blit(x, y, LoadShape("MENU\\D8_B"));
Blit(x + 0x0B, y + 9, portrait);
DrawText(x + 0x0E, y + 0x08C, "%s", generalName);
DrawText(x + 0x0E, y + 0x0A4, "忠誠度   %d",   loyalty);   // or "忠誠度   ---"
DrawText(x + 0x0E, y + 0x0BC, "等  級   %d",   level);
DrawText(x + 0x0E, y + 0x0D4, "武  力   %d",   attack);
DrawText(x + 0x0E, y + 0x0EC, "智  力   %d",   intellect);
DrawText(x + 0x0E, y + 0x104, "士  氣   %d",   morale);
DrawText(x + 0x0E, y + 0x11C, "疲勞度   %d",   fatigue);
DrawText(x + 0x0E, y + 0x134, <item name>);
DrawText(x + 0x0E, y + 0x14C, "馬  匹   %s",   horse);
DrawText(x + 0x0E, y + 0x164, "物  品   %s",   item);      // or "物  品   ---"
DrawText(x + 0x0E, y + 0x17C, "勝場數   %d",   wins);
DrawText(x + 0x0E, y + 0x194, "敗場數   %d",   losses);
```

---

## 8. Battle

**Handler** `FUN_00444459`; init `FUN_00443B84`, draw `FUN_00443C57`.

```csharp
DAT_0048CD2C = 0x8F;
DAT_004A648C = 1;
FUN_00443B84();     // layout
FUN_00443C57();     // draw
```

**Layout** (`FUN_00443B84`):

```csharp
Clip(0, 0, 0x280, 0x158);            // 640 x 344 battle field
DAT_004A8A48 = 0x26C;                // battle field width  (620)
DAT_004A8A54 = 8;
DAT_004A8A5C = 0xEE;                 // battle field height (238)
DAT_004AC368 = 4000;
DAT_004AC370 = 0x153;
```

### Battle panels

| panel | shape | draw function | notable fills / text |
|---|---|---|---|
| left column | `MENU\E1_B` | `FUN_00444667` | fills `0x68 × 0x1E` and `0x68 × 0x128` |
| right column | `MENU\E1_C` | `FUN_00445782` | fills `0x68 × 0x1E` and `0x68 × 0xD6` |
| war info 03 | `MENU\WARINFO03` | `FUN_00445BCE` | blit at `+0x11E, +0xE4` |
| war info 05 | `MENU\WARINFO05` | `FUN_00445DBF` | six numeric rows (see §5.3 of BATTLE_FORMULAS.md) |
| war info 02 | `MENU\WARINFO02` | `FUN_0044646B` | |
| war info 01 | `MENU\WARINFO01` | `FUN_0044661F` | |
| war info 04 | `MENU\WARINFO04` | `FUN_004467D9` | `使用%s` / `%s` labels |
| battle prep | `MENU\WARPREP01` | `FUN_00448159` | `%s軍` at x 0x40 / 0x1F1, y 4 / 0x18 / 0x2D / 0x41 |
| D0_C | `MENU\D0_C` | `FUN_0044A0FC` | |
| D0_B | `MENU\D0_B` | `FUN_0044A487` | |
| D0_D | `MENU\D0_D` | `FUN_0044A687` | |

**WARINFO05 rows** (all text is plain `"%3d"`, the Chinese labels are baked
into the shape art):

| row offset | content |
|---|---|
| `+0x03` | troop-class vs troop-class modifier |
| `+0x13` | terrain modifier + command bonus |
| `+0x23` | force vs force modifier |
| `+0x33` | general morale |
| `+0x44` | total troops |
| `+0x58` | total troops × 150 (total power) |

Player column x = panel `+0x72`, enemy column x = panel `+0x0C`.

---

## 9. Remaining windows

| window | rect | init | items | notes |
|---|---|---|---|---|
| `0x48DCD0` | 0, 0, 640, 480 | `FUN_00435A5C` | — | full-screen modal |
| `0x48DC70` | 0, 0, 640, 480 | `FUN_004358B5` | — | full-screen modal |
| `0x491C70` | 0, 0, 0, 0 | `FUN_0044E9C2` | `0x491BC8` (3) | policy yield |
| battle-prep windows | 26 of them | — | — | `battle_prep`, `battle_prep2` in `ui_windows.json` |

The complete list of 70 windows with all item tables is in `ui_windows.json`
and in the consolidated `sango2_spec.json`.

---

## 10. Open items

1. The world-map city marker sprite ids come from `DAT_00487318` indexed by
   `city[0x24]`; the mapping to the individual marker shapes is not yet
   tabulated.
2. `FUN_0041F5A9` (world-map menu) and `FUN_0041F302`/`FUN_0041EFB4`/… (era
   select variant) have no direct draw calls — they delegate to shared helpers
   that still need to be followed.
3. The 26 `battle_prep` windows are tabulated in `ui_windows.json` but their
   individual draw recipes have not been dumped one by one.
