# Sango 2 (1.05+) — 武將技能 (WISE skills) and 內政 monthly update

Source binary: `C:\port\sango2\三国群英传2 原版修正版1.05+\Sango2.exe`  
sha256 `dd50853c0c2878f2c20e4036620aeb7310570eb6c7bcaf5724cfe4b71ac763ec`

Reverse engineered with **REA MCP → Ghidra 12.2** (analysis profile
`cb7a4639…`). Static analysis only — no screen captures, no runtime probing,
no game driving.

Machine-readable twin of this document: **`skills_internal_affairs.json`**
(every table and formula below is reproduced there verbatim).

Game data source: `C:\port\sanguo\analysis\pak105_data2\MAGIC.INI`
(`[WISE]` section, Big5 / cp950).

---

## 1. Scope, method and conventions

* Two deliverables were requested: the **67 general skills** (triggers + effects)
  and the **monthly 內政 (internal affairs) update formula**.
* Every number in this document was read directly out of the Ghidra decompile
  dump in `C:\port\sanguo\analysis\ghidra105_all\functions\*.c`.
  Nothing is taken from the game manual, and nothing is estimated.
* Chinese strings are the **Big5** strings stored in the EXE / PAK; they are
  reproduced here as decoded text, and the raw Big5 bytes of every skill name
  are given in the JSON as `name_big5_hex`.
* Offsets are written `+0xNN`. Hex values are given with their decimal value.
* Where the binary does not determine an answer the item is listed in
  **§9 Undetermined items** with an explicit reason — never guessed.
* Two conventions used throughout:
  * `own` = the casting side, `foe` = the enemy side;
  * `gen` = a general record, `side` = a battle-side record,
    `unit` = a battle-unit record (see §2.3–2.5).

---

## 2. Data model

### 2.1 The WISE skill table

The 67 `[WISE]` records are loaded from `MAGIC.INI` by
`FUN_0042f3c8 @ 0x42f3c8` into a flat array at `DAT_004a61a8`.
The **skill id is the `[WISE] SEQUENCE` value** (1…67); the array index and
the id are the same number.

**`DAT_004a61a8`, stride `0x18` (allocation `FUN_00469df0(0xC00)` = 128 slots × 0x18)**

| offset | meaning |
|---|---|
| `+0x00` | char*  name  (setter FUN_0040a50f / getter FUN_0040a52f) |
| `+0x04` | int    ATTRIB (setter FUN_0040a550 / getter FUN_0040a571) |
| `+0x08` | int    ACTIVE (setter FUN_0040a593 / getter FUN_0040a5b4) |
| `+0x0c` | int    LEVEL  (setter FUN_0040a5d6 / getter FUN_0040a5f7) |
| `+0x10` | int    EXECUTE(setter FUN_0040a619 / getter FUN_0040a63a) |
| `+0x14` | int    WISELEVEL (setter FUN_0040a65c / getter FUN_0040a67d) |

* Index bound check in every accessor is `id < 0x80`.
* `WISELEVEL` (0…3) is **display only** — it is turned into `"(初)"`, `"(中)"`,
  `"(高)"` / `"初"`, `"中"`, `"高"` by `FUN_0040a69f @ 0x40a69f` and
  `FUN_0040a6ff @ 0x40a6ff` and is never used in a formula.
* `ATTRIB` and `ACTIVE` are plain integers for `[WISE]` records. The *string*
  → bit conversions `FUN_0042f2b9 @ 0x42f2b9` (ATTRIB) and
  `FUN_0042f1ad @ 0x42f1ad` (ACTIVE) belong to the `[MAGIC]` records only.

### 2.2 General record

Skill ids live in the general at `+0x5C…+0x63` (8 bytes, one per slot); the
selected slot index is at `+0x64`.

| offset | meaning |
|---|---|
| `+0x0c` | char*  FACE picture object (FUN_0042cf1e) |
| `+0x10` | short  max HP   (體力上限) |
| `+0x12` | short  cur HP   (體力) |
| `+0x14` | short  max MP   (技力上限) |
| `+0x16` | short  cur MP   (技力) |
| `+0x18` | short  BASEHP |
| `+0x1a` | short  BASEMP |
| `+0x2a` | int    BASEEXP |
| `+0x2e` | short  level |
| `+0x30` | short  copy of 武力 (+0x34) |
| `+0x32` | short  copy of 智力 (+0x36) |
| `+0x34` | short  武力 STR |
| `+0x36` | short  智力 INT |
| `+0x38` | short  士氣 morale (init 0x50 = 80) |
| `+0x3a` | short  init 0 |
| `+0x3c` | short  忠誠度 loyalty (init 0x5a = 90) |
| `+0x42` | short  max 步兵數 infantry  (= FUN_00409fb6: level*5, capped 100) |
| `+0x44` | short  cur 步兵數 infantry |
| `+0x46` | short  max 騎兵數 cavalry  (= FUN_00409fd8: max(0,(level-20)*5), capped 100) |
| `+0x48` | short  cur 騎兵數 cavalry |
| `+0x5c..0x63` | byte[8] WISE skill ids |
| `+0x64` | byte   selected WISE slot index (FUN_00406ae7) |
| `+0x8b` | uint   troop-class bitmap |
| `+0x8f` | short  TYPE (INIV key TYPE) |
| `+0x91` | int    general class (1 = 君主 class, 2 = 太守 class) |
| `+0x95` | uint   flags, bit0 = "already acted this month" |
| `+0x99` | short  horse id (0x9b = second horse id) |
| `+0xbf` | pointer to the faction this general is loyal to (LOYAL) |
| `+0xc3` | pointer to the BLOOD record |
| `+0xc7` | short  CONSTANCY (堅定度, default 3) |
| `+0xcb` | pointer to the owning faction |
| `+0xd7` | pointer to the assigned city |
| `+0xe3` | pointer to the next general in the city roster |
| `+0xf3` | pointer to the next general globally |

Troop caps:

```c
short FUN_00409fb6(General g)      // 0x409fb6
{
    return g.level < 0x14 ? g.level * 5 : 100;      // level < 20 ? level*5 : 100
}

uint  FUN_00409fd8(General g)      // 0x409fd8
{
    uint v = (g.level - 0x14) * 5;                  // (level-20)*5
    v = ((int)v < 0) ? 0 : v;
    return v > 100 ? 100 : v;
}
```

### 2.3 Battle-side record

`DAT_004a8a60` = player side, `DAT_004b03a0` = enemy side. In
`FUN_0044d450` these are the locals `local_1c` (own) and `local_14` (enemy).

| offset | meaning |
|---|---|
| `+0x40` | pointer to the owning side |
| `+0x44` | pointer to the general battle-unit sprite |
| `+0x58` | int  total troops alive |
| `+0x5c` | int  copy of total troops |
| `+0x68` | int  approach / formation mode (1..4) |
| `+0x70` | int  attack value (hit-chance numerator, scale 300) |
| `+0x74` | int  general attack bonus (EXEC 41..43) |
| `+0x84` | uint skill-effect flags (see side_skill_flags) |
| `+0x88` | int  regen amount / cost modifier |
| `+0x8c` | int  regen accumulator |
| `+0x90` | int  stamina-gain tier |

**Skill-effect flag word at `side+0x84`**

| mask | meaning | set by |
|---|---|---|
| `0x001` | HP auto-regeneration enabled (EXEC 35..37) | |
| `0x002` | MP auto-regeneration enabled (EXEC 38..40) | |
| `0x004` | ambush - enemy cannot retreat (EXEC 7 uses 0x400 elsewhere; EXEC 44 uses 0x4) | |
| `0x008` | the general may retreat (詐敗, EXEC 45) | |
| `0x010` | soldiers protect the general (EXEC 46) | |
| `0x020` | stamina-gain modifier active, tier in +0x90 (EXEC 50..52, 65..67) | |
| `0x040` | the general may retreat at any time (金蟬脫殼, EXEC 56) | |
| `0x080` | skill stamina-cost modifier active, value in +0x88 (EXEC 61..63) | |
| `0x100` | the enemy general cannot use WISE skills (封武將技, EXEC 64) | |
| `0x200` | general attack bonus active, value in +0x74 (EXEC 41..43) | |
| `0x400` | the enemy general has been persuaded (勸降, EXEC 33) | |
| `0x1000` | fatigue flag (on the UNIT, not the side): unit+0x34 bit12 | |
| `0x2000` | experience-bonus flag (on the UNIT, not the side): unit+0x34 bit13 | |

### 2.4 Battle-unit record (0x48 bytes)

The unit array of a side lives at `side+0x1c + index*0x48`. These records are
the `param_2` / `param_3` arguments of `FUN_0044d450`.

| offset | meaning |
|---|---|
| `+0x00` | pointer to the general record |
| `+0x04` | uint  unit flags (2 = in formation, 5/6 = other states) |
| `+0x0c` | int   deployment style index (0..6) -> 1<<style = formation bitmask |
| `+0x10` | int   rank flag: 0 = 後列 (rear), non-zero = 前列 (front) |
| `+0x14` | int   current 步兵數 (copy of gen+0x44) |
| `+0x18` | int   current 騎兵數 (copy of gen+0x48) |
| `+0x1c` | int   max HP  (copy of gen+0x10) |
| `+0x20` | int   max MP  (copy of gen+0x14) |
| `+0x24` | int   cur HP  (copy of gen+0x12) |
| `+0x28` | int   cur MP  (copy of gen+0x16) |
| `+0x2c` | int   士氣 morale (copy of gen+0x38) |
| `+0x34` | uint  flags: bit12 0x1000 = fatigue applied, bit13 0x2000 = exp bonus active |
| `+0x38` | int   fatigue counter |
| `+0x3c` | int   experience bonus |
| `+0x40` | int   the WISE skill id this unit will use |
| `+0x44` | pointer to the general record |

### 2.5 City record

The city array is `DAT_004a6170`: **64 slots of `0xAA` bytes**
(`FUN_00405080 @ 0x405080`, allocation `0x2A80`), linked globally through
`city+0xA6`.

| offset | meaning |
|---|---|
| `+0x00` | int   node-in-use flag, initialised to 1 (FUN_00405080) |
| `+0x04` | char*  name  (INI "NAME") |
| `+0x10` | pointer to the OWNING FACTION  (set by FUN_00405678; the city king is faction+0x0c) |
| `+0x14` | pointer to the 太守 (major) general - FUN_0040580f; at load time this slot temporarily holds the city number, which is used to build the "CITY%02d\MAJOR" / "CITY%02d\WISE" section names |
| `+0x18` | pointer to the 軍師 (wise/adviser) general - FUN_00405881 |
| `+0x24` | head of the general roster (next general at +0xe3) |
| `+0x28` | int   initialised to 0 (FUN_00405080) |
| `+0x30` | int   number of generals whose class (+0x91) is NOT 1  (FUN_00405989 -> FUN_00405540(city,1)) |
| `+0x34` | int   number of generals whose class (+0x91) is NOT 2  (FUN_00405989 -> FUN_00405540(city,2)); the low 16 bits are read as a signed short in some places |
| `+0x38` | int   strategic value of the city: the sum of the neighbour scores from FUN_004017e1 (0..3 per neighbour, +3 when the neighbour belongs to the player) |
| `+0x3c` | int   second AI evaluation value (FUN_00401864) |
| `+0x44` | short  city level = maximum number of generals |
| `+0x46..0x66` | int*  9 neighbour-city pointers (path graph); appended by FUN_00405939, read by FUN_004054b9, built from the [PATHnnn] sections by FUN_0042df10 -> FUN_00422cce |
| `+0x6a` | short  autonomy mode (0 = off) |
| `+0x6c` | short  RATE (INI "Rate"; 1..5, forced to 3 when outside that range) |
| `+0x6e` | short  map x (INI "POS", first number) |
| `+0x70` | short  map y (INI "POS", second number) |
| `+0x72` | short  map x - 0x18 |
| `+0x74` | short  map y - 0x18 |
| `+0x76` | short  map x + 0x18 |
| `+0x78` | short  map y + 0x10 |
| `+0x7a` | short  flag x (INI "FLAGPOS") |
| `+0x7c` | short  flag y (INI "FLAGPOS") |
| `+0x82` | int   max population / recruitment ceiling (= pop/0x9C4 + 0x6E = pop/2500 + 110, capped 600) |
| `+0x86` | int   預備兵 reserve troops (0 at load time, capped at +0x82) |
| `+0x8a` | int   人口 population (INI "POPULATION"; drives the monthly money formula) |
| `+0x8e` | int   防禦力 defence (INI "DEFENSE") |
| `+0x92` | int   金錢 money (INI "MONEY") |
| `+0x96` | int   city index (FUN_00405080) |
| `+0x9a` | int   population growth timer |
| `+0x9e` | int   FLAGS (INI "FLAGS") - see city_flags |
| `+0xa2` | pointer to the next city in the faction list |
| `+0xa6` | pointer to the next city in the global city list (also the free-list link used by FUN_004051eb) |

**`city+0x9E` FLAGS**

| value | meaning |
|---|---|
| `1` | the city is skipped by the city lists (FUN_00405479 tests "== 1"; FUN_004058b6 tests the bit) |
| `2` |  undeveloped / unfounded city slot ("空城"). In the shipped TIMES*.INI the 12 slots per scenario with FLAGS=2 have no owner, POPULATION=0, MONEY=0, DEFENSE=100. They are excluded from the monthly money income, from the population / defence growth and from the per-city growth timer; they are drawn with the MENU\S02B map icon; battle messages omit the 城 suffix; and the AI faction turn staffs them with generals taken from their neighbours (FUN_0040c34d). |
| `4` | a developed city - owned by the player OR by an AI faction. The player faction's cities are exactly the cities with FLAGS & 4 (FUN_00409c1d(playerFaction, 4) in FUN_00423973 @ 0x423973). |

> The `FLAGS` column of `TIMES*.INI` is *not* a player/AI marker. The player
> faction's cities are exactly the cities with `FLAGS & 4`
> (`FUN_00409c1d(playerFaction, 4)` in `FUN_00423973 @ 0x423973`).

Helpers:

* `is_undeveloped_city` — FUN_00405499 @ 0x405499 : city+0x9e == 2  (this is NOT "player city" - see city_flags)
* `is_skipped_city` — FUN_00405479 @ 0x405479 : city+0x9e == 1
* `recount_generals` — FUN_00405989 @ 0x405989 : writes +0x30 and +0x34 via FUN_00405540
* `count_generals` — FUN_00405540 @ 0x405540 : mask 1 = count of class!=1, mask 2 = count of class!=2, mask 0x10 = current infantry of class!=1, mask 0x100 = max infantry of class!=1, mask 0x80 = current HP of class==1
* `set_autonomy` — FUN_0040589e @ 0x40589e : writes +0x6a
* `set_owner` — FUN_00405678 @ 0x405678 : city+0x10 = faction, moves the city between faction city lists
* `set_major` — FUN_0040580f @ 0x40580f : city+0x14 = major general
* `set_wise` — FUN_00405881 @ 0x405881 : city+0x18 = adviser general
* `get_neighbour` — FUN_004054b9 @ 0x4054b9 : returns the n-th neighbour, skipping neighbours with FLAGS==1

### 2.6 Faction record

The faction array is `DAT_004a6190`: **32 records of `0x34A` bytes**
(`FUN_004091c0 @ 0x4091c0`, allocation `0x6940`), linked through
`faction+0x346`.

| offset | meaning |
|---|---|
| `+0x00` | char*  faction name (INI [KINGnn] "NAME"); matched by FUN_004093f1, resolved to a general by FUN_0042deb1 |
| `+0x0c` | pointer to the faction king (君主) general |
| `+0x24` | int   FLAGNUM (INI [KINGnn] "FLAGNUM") |
| `+0x28` | int   AI turn timer; FUN_0041aec6 decrements it and runs FUN_0040d751 when it drops below 1, then adds 0x78 (120) |
| `+0x30` | int   Type (INI [KINGnn] "Type", default 2) - selects the AI policy record at DAT_00481070 + Type*0x40 |
| `+0x338` | pointer to the first city of the faction (the next city is at city+0xa2) |
| `+0x340` | short  SELECT (INI [KINGnn] "Select") |
| `+0x346` | pointer to the next faction (the 32 records are pre-linked into a list) |

* `is_king` — FUN_0040975e @ 0x40975e : gen == faction(gen->owner)->king
* `by_id` — FUN_0040945b @ 0x40945b : id < 0x20 -> faction record
* `by_name` — FUN_004093f1 @ 0x4093f1 : faction name lookup
* `index` — FUN_00409430 @ 0x409430 : (faction - DAT_004a6190) / 0x34A

---

## 3. How a skill is triggered

### 3.1 Slot table and selection — `FUN_004040f3 @ 0x4040f3`

Called from `FUN_004042ed @ 0x4042ed`; it writes the chosen skill id to
`side+0x458` and the chosen slot index to `gen+0x64`.

```c
int w[8];
for (int i = 0; i < 8; i++) {
    int id = general[0x5C + i];          // 8 WISE slot bytes
    if (id == 0) { w[i] = 0; continue; }
    if (ACTIVE(id) == 1 && general.infantry + general.cavalry == 0) w[i] = 0;
    else w[i] = LEVEL(id);              // 120..490
}
int max = max(w[0..7]);
for (int i = 0; i < 8; i++) if (w[i] < (max/100)*100) w[i] = 0;   // tier filter
int slot = FUN_00468740(w, 8);        // weighted pick, weight = LEVEL
if (slot == -1 || general[0x5C + slot] == 0) {
    // fallback: re-pick without the tier filter
    for (int i = 0; i < 8; i++) w[i] = (general[0x5C+i]) ? LEVEL(general[0x5C+i]) : 0;
    slot = FUN_00468740(w, 8);
}
general[0x64] = (byte)slot;           // selected slot
side[0x458]  = FUN_00406ae7(general); // selected skill id
```
* ACTIVE == 1 is the only ACTIVE value with an engine effect: the skill is unusable when the general has no soldiers (gen+0x44 + gen+0x48 == 0).
* ACTIVE values 2 / 4 / 8 are stored and displayed but are never read by the selection code.
* The tier filter keeps only skills whose LEVEL is at least floor(maxLEVEL/100)*100, so a general with a level-490 skill can only use level-400..490 skills.

`FUN_00468740 @ 0x468740` is the weighted picker: it sums the eight weights,
draws `Roll(sum)` and returns the index whose cumulative range contains the
draw. `FUN_00450117 @ 0x450117` is `PRNG() % n` (range `[0,n)`).

### 3.2 Contest — `FUN_0044d3e0 @ 0x44d3e0`

```c
int a = ATTRIB(ownSkillId);      // FUN_0040a571
int b = ATTRIB(enemySkillId);
bool contested = (a == 1 && ownSkillId == enemySkillId)
              || (a == 3 && b == 3)
              || (a == 2 || b == 2);
if (!contested) return 1;                       // effect applies
return (enemyGeneral.INT < ownGeneral.INT) ? 1 : 0;   // higher 智力 wins, ties lose
```
| ATTRIB | contest rule |
|---|---|
| `0` | never contested |
| `1` | contested only when BOTH sides use the SAME skill id (後選出陣 / 勸降) |
| `2` | always contested (化解計策) |
| `3` | contested only when BOTH sides have ATTRIB 3 (包圍/偷襲/逼近) |

* A lost contest prints "策略失敗!!" from 0x491bb8 and the effect is skipped entirely.
* FUN_00449fcd additionally cancels the PLAYER's skill when the enemy picked EXECUTE 34 (後選出陣) and wins that contest.

### 3.3 Dispatcher — `FUN_0044d450 @ 0x44d450`

Called twice from `FUN_0043a1c4 @ 0x43a1c4` (once per side) at battle start.
The switch is on `EXECUTE - 1`, so EXECUTE 1 → case 0 … EXECUTE 67 → case 66.

```c
int ownSkill = unit->skillId;      // unit+0x40
if (!FUN_0044d3e0(ownSkill, enemyUnit->skillId, unit->general, enemyUnit->general)) {
    Print(0x491bb8, "策略失敗!!");   // contest lost
    return;
}
if (sideIndex == 0) { own = &DAT_004a8a60; foe = &DAT_004b03a0;
                     ownGen = DAT_004a664c; foeGen = DAT_004a6650; }
else               { own = &DAT_004b03a0; foe = &DAT_004a8a60;
                     ownGen = DAT_004a6650; foeGen = DAT_004a664c; }
switch (EXECUTE(ownSkill) - 1) { ... 67 cases ... }
```
| side flag | consumer |
|---|---|
| `0x001 HP regen` | FUN_0043e847 @ 0x43e847 (regen threshold 6000, +1 HP) |
| `0x002 MP regen` | FUN_0043e847 @ 0x43e847 |
| `0x004 ambush block` | battle retreat logic |
| `0x008 can retreat` | battle retreat logic |
| `0x010 protect general` | battle targeting logic |
| `0x020 stamina tier (+0x90)` | FUN_0043e72e @ 0x43e72e -> x130/x150/x200 for tiers 1/2/3, x50/x66/x75 for -1/-2/-3 |
| `0x040 retreat anytime` | battle retreat logic |
| `0x080 skill cost (+0x88)` | skill stamina cost calculation |
| `0x100 skill seal` | FUN_00443b556-style check on the enemy side flags |
| `0x200 general attack bonus (+0x74)` | FUN_0043d4cb @ 0x43d4cb (hit chance numerator) |
| `0x400 persuaded` | general switches faction |

---

## 4. The 67 general skills

### 4.1 Master table

`EXEC` is the `[WISE] Execute` value and therefore the switch case of the
dispatcher (`case = EXEC-1`). `L` = `Level`, `WL` = `WiseLevel`,
`A` = `ATTRIB`, `Ac` = `ACTIVE`.

| id | 名稱 | EXEC | case | L | WL | A | Ac | category | target | message |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 鼓舞士氣 | 4 | `0x3` | 120 | 1 | 0 | 1 | own_morale | own general | `0x491658` 我方士氣上昇%d點 |
| 2 | 降敵士氣 | 1 | `0x0` | 120 | 1 | 0 | 4 | enemy_morale | enemy general | `0x49161c` 敵方士氣下降%d點 |
| 3 | 後選出陣 | 34 | `0x21` | 130 | 0 | 1 | 8 | message_only | none | `0x491900` 成功 |
| 4 | 擾亂敵將 | 9 | `0x8` | 140 | 1 | 0 | 8 | enemy_fatigue | enemy general | `0x4916b8` 敵將疲勞度增加 |
| 5 | 減少疲勞 | 12 | `0xb` | 140 | 1 | 0 | 2 | own_fatigue | own general | `0x4916e8` 我方疲勞度減少 |
| 6 | 離間計 | 30 | `0x1d` | 160 | 1 | 0 | 8 | enemy_loyalty | enemy general | `0x491874` 敵將忠誠度降低%d |
| 7 | 減緩集氣 | 65 | `0x40` | 160 | 1 | 0 | 8 | enemy_stamina_gain | enemy side | `0x491b7c` 敵將集氣減慢%d%% |
| 8 | 保留氣力 | 61 | `0x3c` | 160 | 1 | 0 | 2 | own_skill_cost | own side | `0x491b14` 施武將技所需氣力減少 |
| 9 | 快速集氣 | 50 | `0x31` | 160 | 1 | 0 | 2 | own_stamina_gain | own side | `0x491a44` 武將集氣增快%d%% |
| 10 | 詐敗 | 45 | `0x2c` | 170 | 0 | 0 | 2 | own_retreat | own side | `0x4919e8` 武將可以後退 |
| 11 | 恢復體力 | 35 | `0x22` | 170 | 1 | 0 | 2 | own_hp_regen | own side | `0x491908` 武將體力自動恢復 |
| 12 | 恢復技力 | 38 | `0x25` | 180 | 1 | 0 | 2 | own_mp_regen | own side | `0x491944` 武將技力自動恢復 |
| 13 | 增加技力 | 18 | `0x11` | 180 | 1 | 0 | 2 | own_mp | own general | `0x491754` 武將技力增加%d點 |
| 14 | 增加體力 | 15 | `0xe` | 180 | 1 | 0 | 2 | own_hp | own general | `0x491718` 武將體力增加%d點 |
| 15 | 混亂敵軍 | 27 | `0x1a` | 190 | 1 | 0 | 4 | both_attack_value | own + enemy side | `0x491820` 敵方攻擊力降%2d  禦力降%d |
| 16 | 強化士兵 | 24 | `0x17` | 190 | 1 | 0 | 4 | enemy_attack_value | enemy side | `0x4917d8` 我方士兵防禦力上昇%d |
| 17 | 增強攻擊 | 21 | `0x14` | 190 | 1 | 0 | 1 | own_attack_value | own side | `0x491790` 我方士兵攻擊力上昇%d |
| 18 | 鼓舞士氣 | 5 | `0x4` | 200 | 2 | 0 | 1 | own_morale | own general | `0x49166c` 我方士氣上昇%d點 |
| 19 | 降敵士氣 | 2 | `0x1` | 200 | 2 | 0 | 4 | enemy_morale | enemy general | `0x491630` 敵方士氣下降%d點 |
| 20 | 喝阻敵軍 | 58 | `0x39` | 210 | 1 | 0 | 4 | enemy_troop_rout | enemy general | `0x491ad8` 敵方士兵逃走%d人 |
| 21 | 增加經驗 | 53 | `0x34` | 220 | 1 | 0 | 2 | own_experience | own unit | `0x491a80` 經驗值增加%d%% |
| 22 | 強化武將 | 41 | `0x28` | 230 | 1 | 0 | 2 | own_general_attack | own side | `0x491980` 武將攻擊力上昇%d |
| 23 | 逼近敵軍 | 49 | `0x30` | 230 | 0 | 3 | 1 | own_formation | own side | `0x491a30` 我方逼近敵方成功 |
| 24 | 化解計策 | 57 | `0x38` | 230 | 0 | 2 | 2 | message_only | none | `0x491ac4` 化解敵方軍師策略 |
| 25 | 擾亂敵將 | 10 | `0x9` | 240 | 2 | 0 | 8 | enemy_fatigue | enemy general | `0x4916c8` 敵將疲勞度增加 |
| 26 | 包圍敵軍 | 47 | `0x2e` | 240 | 0 | 3 | 1 | own_formation | both sides | `0x491a0c` 我方包圍敵方 |
| 27 | 減少疲勞 | 13 | `0xc` | 240 | 2 | 0 | 2 | own_fatigue | own general | `0x4916f8` 我方疲勞度減少 |
| 28 | 亂陣 | 7 | `0x6` | 250 | 0 | 0 | 4 | formation | enemy side | `0x491694` 敵方陣型潰散 |
| 29 | 太公陣 | 8 | `0x7` | 250 | 0 | 0 | 1 | formation | own side | `0x4916a4` 我方使用太公陣型 |
| 30 | 偷襲敵軍 | 48 | `0x2f` | 250 | 0 | 3 | 1 | enemy_formation | enemy side | `0x491a1c` 我方偷襲敵方成功 |
| 31 | 保護主將 | 46 | `0x2d` | 250 | 0 | 0 | 1 | own_protect | own side | `0x4919f8` 士兵可以保護主將 |
| 32 | 勸降 | 33 | `0x20` | 260 | 0 | 1 | 8 | persuade | enemy general | `0x4918b0` 策略失敗!! ; `0x4918bc` 策略失敗!! ; `0x4918c8` 策略失敗!! ; `0x4918d4` 策略失敗!! ; `0x4918e0` 說服敵將投靠我方 ; `0x4918f4` 策略失敗!! |
| 33 | 金蟬脫殼 | 56 | `0x37` | 270 | 0 | 0 | 2 | own_retreat | own side | `0x491ab0` 武將可以隨時撤退 |
| 34 | 離間計 | 31 | `0x1e` | 270 | 2 | 0 | 8 | enemy_loyalty | enemy general | `0x491888` 敵將忠誠度降低%d |
| 35 | 減緩集氣 | 66 | `0x41` | 280 | 2 | 0 | 8 | enemy_stamina_gain | enemy side | `0x491b90` 敵將集氣減慢%d%% |
| 36 | 保留氣力 | 62 | `0x3d` | 280 | 2 | 0 | 2 | own_skill_cost | own side | `0x491b2c` 施武將技所需氣力減少 |
| 37 | 快速集氣 | 51 | `0x32` | 280 | 2 | 0 | 2 | own_stamina_gain | own side | `0x491a58` 武將集氣增快%d%% |
| 38 | 鼓舞士氣 | 6 | `0x5` | 300 | 3 | 0 | 1 | own_morale | own general | `0x491680` 我方士氣上昇%d點 |
| 39 | 降敵士氣 | 3 | `0x2` | 300 | 3 | 0 | 4 | enemy_morale | enemy general | `0x491644` 敵方士氣下降%d點 |
| 40 | 恢復體力 | 36 | `0x23` | 320 | 2 | 0 | 2 | own_hp_regen | own side | `0x49191c` 武將體力自動恢復 |
| 41 | 恢復技力 | 39 | `0x26` | 320 | 2 | 0 | 2 | own_mp_regen | own side | `0x491958` 武將技力自動恢復 |
| 42 | 增加技力 | 19 | `0x12` | 340 | 2 | 0 | 2 | own_mp | own general | `0x491768` 武將技力增加%d點 |
| 43 | 增加體力 | 16 | `0xf` | 340 | 2 | 0 | 2 | own_hp | own general | `0x49172c` 武將體力增加%d點 |
| 44 | 混亂敵軍 | 28 | `0x1b` | 350 | 2 | 0 | 4 | both_attack_value | own + enemy side | `0x49183c` 敵方攻擊力降%2d  禦力降%d |
| 45 | 強化士兵 | 25 | `0x18` | 360 | 2 | 0 | 4 | enemy_attack_value | enemy side | `0x4917f0` 我方士兵防禦力上昇%d |
| 46 | 增強攻擊 | 22 | `0x15` | 360 | 2 | 0 | 1 | own_attack_value | own side | `0x4917a8` 我方士兵攻擊力上昇%d |
| 47 | 增加經驗 | 54 | `0x35` | 370 | 2 | 0 | 2 | own_experience | own unit | `0x491a90` 經驗值增加%d%% |
| 48 | 喝阻敵軍 | 59 | `0x3a` | 380 | 2 | 0 | 4 | enemy_troop_rout | enemy general | `0x491aec` 敵方士兵逃走%d人 |
| 49 | 強化武將 | 42 | `0x29` | 390 | 2 | 0 | 2 | own_general_attack | own side | `0x491994` 武將攻擊力上昇%d |
| 50 | 減少疲勞 | 14 | `0xd` | 400 | 3 | 0 | 2 | own_fatigue | own general | `0x491708` 我方疲勞度減少 |
| 51 | 擾亂敵將 | 11 | `0xa` | 400 | 3 | 0 | 8 | enemy_fatigue | enemy general | `0x4916d8` 敵將疲勞度增加 |
| 52 | 快速集氣 | 52 | `0x33` | 410 | 3 | 0 | 2 | own_stamina_gain | own side | `0x491a6c` 武將集氣增快%d%% |
| 53 | 減緩集氣 | 67 | `0x42` | 410 | 3 | 0 | 8 | enemy_stamina_gain | enemy side | `0x491ba4` 敵將集氣減慢%d%% |
| 54 | 十面埋伏 | 44 | `0x2b` | 420 | 0 | 0 | 8 | ambush | enemy side | `0x4919bc` 敵方無法退兵 ; `0x4919cc` 敵將騎%s，破解我方埋伏。 |
| 55 | 離間計 | 32 | `0x1f` | 420 | 3 | 0 | 8 | enemy_loyalty | enemy general | `0x49189c` 敵將忠誠度降低%d |
| 56 | 保留氣力 | 63 | `0x3e` | 420 | 3 | 0 | 2 | own_skill_cost | own side | `0x491b44` 施武將技所需氣力減少 |
| 57 | 恢復體力 | 37 | `0x24` | 430 | 3 | 0 | 2 | own_hp_regen | own side | `0x491930` 武將體力自動恢復 |
| 58 | 恢復技力 | 40 | `0x27` | 430 | 3 | 0 | 2 | own_mp_regen | own side | `0x49196c` 武將技力自動恢復 |
| 59 | 封武將技 | 64 | `0x3f` | 450 | 0 | 0 | 8 | enemy_skill_seal | enemy side | `0x491b5c` 敵將無法使用武將技 ; `0x491b70` 策略失敗!! |
| 60 | 增加技力 | 20 | `0x13` | 450 | 3 | 0 | 2 | own_mp | own general | `0x49177c` 武將技力增加%d點 |
| 61 | 增加體力 | 17 | `0x10` | 450 | 3 | 0 | 2 | own_hp | own general | `0x491740` 武將體力增加%d點 |
| 62 | 混亂敵軍 | 29 | `0x1c` | 460 | 3 | 0 | 4 | both_attack_value | own + enemy side | `0x491858` 敵方攻擊力降%2d  禦力降%d |
| 63 | 強化士兵 | 26 | `0x19` | 460 | 3 | 0 | 4 | enemy_attack_value | enemy side | `0x491808` 我方士兵防禦力上昇%d |
| 64 | 增強攻擊 | 23 | `0x16` | 460 | 3 | 0 | 1 | own_attack_value | own side | `0x4917c0` 我方士兵攻擊力上昇%d |
| 65 | 增加經驗 | 55 | `0x36` | 470 | 3 | 0 | 2 | own_experience | own unit | `0x491aa0` 經驗值增加%d%% |
| 66 | 喝阻敵軍 | 60 | `0x3b` | 480 | 3 | 0 | 4 | enemy_troop_rout | enemy general | `0x491b00` 敵方士兵逃走%d人 |
| 67 | 強化武將 | 43 | `0x2a` | 490 | 3 | 0 | 2 | own_general_attack | own side | `0x4919a8` 武將攻擊力上昇%d |

The `Execute` values of the 67 rows are a permutation of 1…67 — every
dispatcher case is reachable and every case is used by exactly one skill.

### 4.2 Effect catalogue

One block per skill. `own`/`foe` are the battle sides, `ownGen`/`foeGen` the
commanding generals, `unit` the casting unit (`param_2`), `foeUnit` the enemy
unit (`param_3`).

---

#### 1. 鼓舞士氣 — EXECUTE 4 (case `0x3`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3`
* data row: `Level`=120, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=1
* category: **own_morale**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownGen.morale += 15;                 // gen+0x38
if (ownGen.morale > 100) ownGen.morale = 100;
Print(MSG, 15);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| morale points added | `0xf` | 15 | morale points added |
| morale cap | `0x64` | 100 | morale cap |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491658` | 我方士氣上昇%d點 | `15` |

---

#### 2. 降敵士氣 — EXECUTE 1 (case `0x0`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x0`
* data row: `Level`=120, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_morale**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeGen.morale -= 15;                 // gen+0x38
if (foeGen.morale < 0) foeGen.morale = 0;
Print(MSG, 15);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| morale points removed | `0xf` | 15 | morale points removed |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49161c` | 敵方士氣下降%d點 | `15` |

---

#### 3. 後選出陣 — EXECUTE 34 (case `0x21`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x21`
* data row: `Level`=130, `WiseLevel`=0, `ATTRIB`=1, `ACTIVE`=8
* category: **message_only**, target: none
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
Print(0x491900,"成功");      // no state change at all
```
**constants**

_no constants_

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491900` | 成功 | - |

> **Note.** "後選出陣" is additionally handled outside the dispatcher: FUN_00449900/FUN_00449fcd cancel the PLAYER's skill when the enemy also picked EXECUTE 34 and wins the contest.

---

#### 4. 擾亂敵將 — EXECUTE 9 (case `0x8`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x8`
* data row: `Level`=140, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_fatigue**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeUnit.flags |= 0x1000;                 // unit+0x34
foeUnit.fatigue += 1;                   // unit+0x38
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag: fatigue applied | `0x1000` | 4096 | unit flag: fatigue applied |
| fatigue added | `0x1` | 1 | fatigue added |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4916b8` | 敵將疲勞度增加 | - |

---

#### 5. 減少疲勞 — EXECUTE 12 (case `0xb`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0xb`
* data row: `Level`=140, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_fatigue**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
unit.flags |= 0x1000;                    // unit+0x34
unit.fatigue += (-1);                    // unit+0x38
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag: fatigue applied | `0x1000` | 4096 | unit flag: fatigue applied |
| fatigue added (negative) | `0x-1` | -1 | fatigue added (negative) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4916e8` | 我方疲勞度減少 | - |

---

#### 6. 離間計 — EXECUTE 30 (case `0x1d`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1d`
* data row: `Level`=160, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_loyalty**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeGen.loyalty += (-8);                   // gen+0x3c
if (foeGen.loyalty < 0) foeGen.loyalty = 0;
Print(MSG, 8);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| loyalty points removed | `0x8` | 8 | loyalty points removed |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491874` | 敵將忠誠度降低%d | `8` |

---

#### 7. 減緩集氣 — EXECUTE 65 (case `0x40`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x40`
* data row: `Level`=160, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_stamina_gain**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.flags |= 0x20;                   // side+0x84 bit5 = stamina-gain modifier
foeSide.staminaTier += (-1);             // side+0x90
Print(MSG, 30);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit5 | `0x20` | 32 | side flag bit5 |
| stamina tier decrement | `0x-1` | -1 | stamina tier decrement |
| %% printed in the message | `0x1e` | 30 | %% printed in the message |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b7c` | 敵將集氣減慢%d%% | `30` |

---

#### 8. 保留氣力 — EXECUTE 61 (case `0x3c`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3c`
* data row: `Level`=160, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_skill_cost**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x80;                   // side+0x84 bit7 = MP-cost modifier
ownSide.costModifier = 66;               // side+0x88
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit7 | `0x80` | 128 | side flag bit7 |
| skill cost modifier value | `0x42` | 66 | skill cost modifier value |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b14` | 施武將技所需氣力減少 | - |

---

#### 9. 快速集氣 — EXECUTE 50 (case `0x31`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x31`
* data row: `Level`=160, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_stamina_gain**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x20;                   // side+0x84 bit5 = stamina-gain modifier
ownSide.staminaTier += 1;               // side+0x90
Print(MSG, 30);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit5 | `0x20` | 32 | side flag bit5 |
| stamina tier increment | `0x1` | 1 | stamina tier increment |
| %% printed in the message | `0x1e` | 30 | %% printed in the message |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a44` | 武將集氣增快%d%% | `30` |

---

#### 10. 詐敗 — EXECUTE 45 (case `0x2c`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2c`
* data row: `Level`=170, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=2
* category: **own_retreat**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x8;                       // side+0x84 bit3 = may retreat (詐敗)
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit3: can retreat | `0x8` | 8 | side flag bit3: can retreat |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4919e8` | 武將可以後退 | - |

---

#### 11. 恢復體力 — EXECUTE 35 (case `0x22`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x22`
* data row: `Level`=170, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_hp_regen**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x1;                    // side+0x84 bit0 = HP auto-regen
ownSide.regenAmount = 40;                // side+0x88
ownSide.regenAccum  = 0;                 // side+0x8c
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit0: HP regen | `0x1` | 1 | side flag bit0: HP regen |
| HP points per regen tick | `0x28` | 40 | HP points per regen tick |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491908` | 武將體力自動恢復 | - |

---

#### 12. 恢復技力 — EXECUTE 38 (case `0x25`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x25`
* data row: `Level`=180, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_mp_regen**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x2;                    // side+0x84 bit1 = MP auto-regen
ownSide.regenAmount = 30;                // side+0x88
ownSide.regenAccum  = 0;                 // side+0x8c
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit1: MP regen | `0x2` | 2 | side flag bit1: MP regen |
| MP points per regen tick | `0x1e` | 30 | MP points per regen tick |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491944` | 武將技力自動恢復 | - |

---

#### 13. 增加技力 — EXECUTE 18 (case `0x11`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x11`
* data row: `Level`=180, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_mp**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int d = (ownGen.maxMP * 25) / 100;        // gen+0x14
ownGen.maxMP  += d;                       // gen+0x14
ownGen.curMP  += d;                       // gen+0x16
if (ownGen.maxMP < ownGen.curMP) ownGen.curMP = ownGen.maxMP;
Print(MSG, d);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of max MP | `0x19` | 25 | percent of max MP |
| percent divisor | `0x64` | 100 | percent divisor |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491754` | 武將技力增加%d點 | `d` |

---

#### 14. 增加體力 — EXECUTE 15 (case `0xe`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0xe`
* data row: `Level`=180, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_hp**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int d = (ownGen.maxHP * 20) / 100;        // gen+0x10
ownGen.maxHP  += d;                       // gen+0x10
ownGen.curHP  += d;                       // gen+0x12
if (ownGen.maxHP < ownGen.curHP) ownGen.curHP = ownGen.maxHP;
Print(MSG, d);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of max HP | `0x14` | 20 | percent of max HP |
| percent divisor | `0x64` | 100 | percent divisor |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491718` | 武將體力增加%d點 | `d` |

---

#### 15. 混亂敵軍 — EXECUTE 27 (case `0x1a`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1a`
* data row: `Level`=190, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=4
* category: **both_attack_value**, target: own + enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.attack += 5;                     // side+0x70
foeSide.attack -= 5;                     // side+0x70
Print(MSG, 5, 5);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value shifted own+ / enemy- | `0x5` | 5 | attack value shifted own+ / enemy- |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491820` | 敵方攻擊力降%2d  禦力降%d | `5, 5` |

---

#### 16. 強化士兵 — EXECUTE 24 (case `0x17`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x17`
* data row: `Level`=190, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_attack_value**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.attack += (-10);                   // side+0x70
Print(MSG, 10);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value removed from the ENEMY side | `0xa` | 10 | attack value removed from the ENEMY side |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4917d8` | 我方士兵防禦力上昇%d | `10` |

> **Note.** MISMATCH: the message says "our soldiers defence up" but the code subtracts from the ENEMY side attack value (side+0x70).

---

#### 17. 增強攻擊 — EXECUTE 21 (case `0x14`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x14`
* data row: `Level`=190, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=1
* category: **own_attack_value**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.attack += 10;                     // side+0x70
Print(MSG, 10);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value added (hit-chance numerator, scale 300) | `0xa` | 10 | attack value added (hit-chance numerator, scale 300) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491790` | 我方士兵攻擊力上昇%d | `10` |

---

#### 18. 鼓舞士氣 — EXECUTE 5 (case `0x4`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x4`
* data row: `Level`=200, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=1
* category: **own_morale**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownGen.morale += 25;
if (ownGen.morale > 100) ownGen.morale = 100;
Print(MSG, 25);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| morale points added | `0x19` | 25 | morale points added |
| morale cap | `0x64` | 100 | morale cap |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49166c` | 我方士氣上昇%d點 | `25` |

---

#### 19. 降敵士氣 — EXECUTE 2 (case `0x1`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1`
* data row: `Level`=200, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_morale**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeGen.morale -= 25;                 // gen+0x38
if (foeGen.morale < 0) foeGen.morale = 0;
Print(MSG, 25);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| morale points removed | `0x19` | 25 | morale points removed |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491630` | 敵方士氣下降%d點 | `25` |

---

#### 20. 喝阻敵軍 — EXECUTE 58 (case `0x39`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x39`
* data row: `Level`=210, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_troop_rout**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int inf = (foeGen.infantry  * 10) / 100;  // gen+0x44
int cav = (foeGen.cavalry  * 10) / 100;  // gen+0x48
foeGen.infantry -= inf;                 // gen+0x44
foeGen.cavalry -= cav;                  // gen+0x48
if (foeGen.infantry < 0) foeGen.infantry = 0;
if (foeGen.cavalry  < 0) foeGen.cavalry  = 0;
Print(MSG, inf + cav);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of the enemy troop count that deserts | `0xa` | 10 | percent of the enemy troop count that deserts |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491ad8` | 敵方士兵逃走%d人 | `inf + cav` |

---

#### 21. 增加經驗 — EXECUTE 53 (case `0x34`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x34`
* data row: `Level`=220, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_experience**, target: own unit
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
unit.flags |= 0x2000;                    // unit+0x34 bit13 = exp bonus active
unit.expBonus = 30;                      // unit+0x3c
Print(MSG, 30);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag bit13: experience bonus | `0x2000` | 8192 | unit flag bit13: experience bonus |
| experience bonus percent | `0x1e` | 30 | experience bonus percent |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a80` | 經驗值增加%d%% | `30` |

---

#### 22. 強化武將 — EXECUTE 41 (case `0x28`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x28`
* data row: `Level`=230, `WiseLevel`=1, `ATTRIB`=0, `ACTIVE`=2
* category: **own_general_attack**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x200;                  // side+0x84 bit9 = general attack bonus
ownSide.generalAttackBonus = 10;         // side+0x74
Print(MSG, 10);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit9 | `0x200` | 512 | side flag bit9 |
| hit-chance numerator bonus | `0xa` | 10 | hit-chance numerator bonus |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491980` | 武將攻擊力上昇%d | `10` |

---

#### 23. 逼近敵軍 — EXECUTE 49 (case `0x30`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x30`
* data row: `Level`=230, `WiseLevel`=0, `ATTRIB`=3, `ACTIVE`=1
* category: **own_formation**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.approach = 1;                       // side+0x68
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| own approach mode (close in) | `0x1` | 1 | own approach mode (close in) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a30` | 我方逼近敵方成功 | - |

---

#### 24. 化解計策 — EXECUTE 57 (case `0x38`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x38`
* data row: `Level`=230, `WiseLevel`=0, `ATTRIB`=2, `ACTIVE`=2
* category: **message_only**, target: none
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
Print(0x491ac4,"化解敵方軍師策略");   // no state change at all
```
**constants**

_no constants_

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491ac4` | 化解敵方軍師策略 | - |

> **Note.** "化解計策" is message-only in the dispatcher; the real counter-action is the ATTRIB=2 contest handled by FUN_0044d3e0.

---

#### 25. 擾亂敵將 — EXECUTE 10 (case `0x9`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x9`
* data row: `Level`=240, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_fatigue**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeUnit.flags |= 0x1000;                 // unit+0x34
foeUnit.fatigue += 2;                   // unit+0x38
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag: fatigue applied | `0x1000` | 4096 | unit flag: fatigue applied |
| fatigue added | `0x2` | 2 | fatigue added |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4916c8` | 敵將疲勞度增加 | - |

---

#### 26. 包圍敵軍 — EXECUTE 47 (case `0x2e`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2e`
* data row: `Level`=240, `WiseLevel`=0, `ATTRIB`=3, `ACTIVE`=1
* category: **own_formation**, target: both sides
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.approach = 3;                       // side+0x68
foeSide.approach = 2;                       // side+0x68
unit.rank = 2;                              // unit+0x10 != 0 -> 前列 (front)
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| own approach mode | `0x3` | 3 | own approach mode |
| enemy approach mode | `0x2` | 2 | enemy approach mode |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a0c` | 我方包圍敵方 | - |

---

#### 27. 減少疲勞 — EXECUTE 13 (case `0xc`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0xc`
* data row: `Level`=240, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_fatigue**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
unit.flags |= 0x1000;                    // unit+0x34
unit.fatigue += (-2);                    // unit+0x38
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag: fatigue applied | `0x1000` | 4096 | unit flag: fatigue applied |
| fatigue added (negative) | `0x-2` | -2 | fatigue added (negative) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4916f8` | 我方疲勞度減少 | - |

---

#### 28. 亂陣 — EXECUTE 7 (case `0x6`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x6`
* data row: `Level`=250, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=4
* category: **formation**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.formation = FUN_00429dd8(0x400);   // -> 10  ("特殊陣型")
FUN_0043a0f6(sideIndex ^ 1, foeSide.formation);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| formation bitmask -> index 10 = 特殊陣型 | `0x400` | 1024 | formation bitmask -> index 10 = 特殊陣型 |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491694` | 敵方陣型潰散 | - |

---

#### 29. 太公陣 — EXECUTE 8 (case `0x7`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x7`
* data row: `Level`=250, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=1
* category: **formation**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.formation = FUN_00429dd8(0x200);   // -> 9   ("亂    陣")
FUN_0043a0f6(sideIndex, ownSide.formation);
unit.rank = 0;                              // unit+0x10 = 0 -> 後列
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| formation bitmask -> index 9 = 亂陣 | `0x200` | 512 | formation bitmask -> index 9 = 亂陣 |
| unit+0x10 rank flag: 0 = 後列 (rear) | `0x0` | 0 | unit+0x10 rank flag: 0 = 後列 (rear) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4916a4` | 我方使用太公陣型 | - |

---

#### 30. 偷襲敵軍 — EXECUTE 48 (case `0x2f`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2f`
* data row: `Level`=250, `WiseLevel`=0, `ATTRIB`=3, `ACTIVE`=1
* category: **enemy_formation**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.approach = 4;                       // side+0x68
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| enemy approach mode (sneak attack) | `0x4` | 4 | enemy approach mode (sneak attack) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a1c` | 我方偷襲敵方成功 | - |

---

#### 31. 保護主將 — EXECUTE 46 (case `0x2d`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2d`
* data row: `Level`=250, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=1
* category: **own_protect**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x10;                      // side+0x84 bit4 = soldiers protect the general
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit4: protect general | `0x10` | 16 | side flag bit4: protect general |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4919f8` | 士兵可以保護主將 | - |

---

#### 32. 勸降 — EXECUTE 33 (case `0x20`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x20`
* data row: `Level`=260, `WiseLevel`=0, `ATTRIB`=1, `ACTIVE`=8
* category: **persuade**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
// --- outer gate, all in FUN_0044d450 case 0x20 ---
if (FUN_0040975e(foeGen) != 0) { Print(0x4918b0,"策略失敗!!"); break; }  // target is own king
if (Roll(3) != 0)          { Print(0x4918bc,"策略失敗!!"); break; }        // 1/3 chance to even try
if (foeGen.loyalty >= 91 || foeGen.constancy >= 6)
                            { Print(0x4918c8,"策略失敗!!"); break; }
if (foeGen.constancy >= 4 && Roll(2) == 0)
                            { Print(0x4918d4,"策略失敗!!"); break; }

// --- FUN_00404344(actingFaction, foeGen) ---
if (FUN_00404344(ownGen.owner /*faction*/, foeGen) == 1) {
    foeSide.flags |= 0x400;                  // side+0x84  -> "persuaded"
    Print(0x4918e0,"說服敵將投靠我方");
} else {
    Print(0x4918f4,"策略失敗!!");
}
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| Roll(3) outer gate | `0x3` | 3 | Roll(3) outer gate |
| Roll(2) gate for constancy 4..5 | `0x2` | 2 | Roll(2) gate for constancy 4..5 |
| loyalty ceiling | `0x5b` | 91 | loyalty ceiling |
| constancy ceiling | `0x6` | 6 | constancy ceiling |
| side flag: persuaded | `0x400` | 1024 | side flag: persuaded |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4918b0` | 策略失敗!! | - |
| `0x4918bc` | 策略失敗!! | - |
| `0x4918c8` | 策略失敗!! | - |
| `0x4918d4` | 策略失敗!! | - |
| `0x4918e0` | 說服敵將投靠我方 | - |
| `0x4918f4` | 策略失敗!! | - |

> **Note.** Full resolution of FUN_00404344 is in section 4.5 of the markdown.

---

#### 33. 金蟬脫殼 — EXECUTE 56 (case `0x37`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x37`
* data row: `Level`=270, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=2
* category: **own_retreat**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x40;                      // side+0x84 bit6 = retreat at any time
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit6 | `0x40` | 64 | side flag bit6 |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491ab0` | 武將可以隨時撤退 | - |

---

#### 34. 離間計 — EXECUTE 31 (case `0x1e`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1e`
* data row: `Level`=270, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_loyalty**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeGen.loyalty += (-15);                   // gen+0x3c
if (foeGen.loyalty < 0) foeGen.loyalty = 0;
Print(MSG, 15);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| loyalty points removed | `0xf` | 15 | loyalty points removed |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491888` | 敵將忠誠度降低%d | `15` |

---

#### 35. 減緩集氣 — EXECUTE 66 (case `0x41`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x41`
* data row: `Level`=280, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_stamina_gain**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.flags |= 0x20;                   // side+0x84 bit5 = stamina-gain modifier
foeSide.staminaTier += (-2);             // side+0x90
Print(MSG, 50);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit5 | `0x20` | 32 | side flag bit5 |
| stamina tier decrement | `0x-2` | -2 | stamina tier decrement |
| %% printed in the message | `0x32` | 50 | %% printed in the message |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b90` | 敵將集氣減慢%d%% | `50` |

---

#### 36. 保留氣力 — EXECUTE 62 (case `0x3d`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3d`
* data row: `Level`=280, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_skill_cost**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x80;                   // side+0x84 bit7 = MP-cost modifier
ownSide.costModifier = 50;               // side+0x88
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit7 | `0x80` | 128 | side flag bit7 |
| skill cost modifier value | `0x32` | 50 | skill cost modifier value |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b2c` | 施武將技所需氣力減少 | - |

---

#### 37. 快速集氣 — EXECUTE 51 (case `0x32`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x32`
* data row: `Level`=280, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_stamina_gain**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x20;                   // side+0x84 bit5 = stamina-gain modifier
ownSide.staminaTier += 2;               // side+0x90
Print(MSG, 50);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit5 | `0x20` | 32 | side flag bit5 |
| stamina tier increment | `0x2` | 2 | stamina tier increment |
| %% printed in the message | `0x32` | 50 | %% printed in the message |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a58` | 武將集氣增快%d%% | `50` |

---

#### 38. 鼓舞士氣 — EXECUTE 6 (case `0x5`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x5`
* data row: `Level`=300, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=1
* category: **own_morale**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownGen.morale += 40;
if (ownGen.morale > 100) ownGen.morale = 100;
Print(MSG, 40);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| morale points added | `0x28` | 40 | morale points added |
| morale cap | `0x64` | 100 | morale cap |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491680` | 我方士氣上昇%d點 | `40` |

---

#### 39. 降敵士氣 — EXECUTE 3 (case `0x2`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2`
* data row: `Level`=300, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_morale**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeGen.morale -= 40;                 // gen+0x38
if (foeGen.morale < 0) foeGen.morale = 0;
Print(MSG, 40);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| morale points removed | `0x28` | 40 | morale points removed |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491644` | 敵方士氣下降%d點 | `40` |

---

#### 40. 恢復體力 — EXECUTE 36 (case `0x23`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x23`
* data row: `Level`=320, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_hp_regen**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x1;                    // side+0x84 bit0 = HP auto-regen
ownSide.regenAmount = 60;                // side+0x88
ownSide.regenAccum  = 0;                 // side+0x8c
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit0: HP regen | `0x1` | 1 | side flag bit0: HP regen |
| HP points per regen tick | `0x3c` | 60 | HP points per regen tick |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49191c` | 武將體力自動恢復 | - |

---

#### 41. 恢復技力 — EXECUTE 39 (case `0x26`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x26`
* data row: `Level`=320, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_mp_regen**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x2;                    // side+0x84 bit1 = MP auto-regen
ownSide.regenAmount = 50;                // side+0x88
ownSide.regenAccum  = 0;                 // side+0x8c
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit1: MP regen | `0x2` | 2 | side flag bit1: MP regen |
| MP points per regen tick | `0x32` | 50 | MP points per regen tick |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491958` | 武將技力自動恢復 | - |

---

#### 42. 增加技力 — EXECUTE 19 (case `0x12`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x12`
* data row: `Level`=340, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_mp**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int d = (ownGen.maxMP * 40) / 100;        // gen+0x14
ownGen.maxMP  += d;                       // gen+0x14
ownGen.curMP  += d;                       // gen+0x16
if (ownGen.maxMP < ownGen.curMP) ownGen.curMP = ownGen.maxMP;
Print(MSG, d);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of max MP | `0x28` | 40 | percent of max MP |
| percent divisor | `0x64` | 100 | percent divisor |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491768` | 武將技力增加%d點 | `d` |

---

#### 43. 增加體力 — EXECUTE 16 (case `0xf`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0xf`
* data row: `Level`=340, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_hp**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int d = (ownGen.maxHP * 35) / 100;        // gen+0x10
ownGen.maxHP  += d;                       // gen+0x10
ownGen.curHP  += d;                       // gen+0x12
if (ownGen.maxHP < ownGen.curHP) ownGen.curHP = ownGen.maxHP;
Print(MSG, d);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of max HP | `0x23` | 35 | percent of max HP |
| percent divisor | `0x64` | 100 | percent divisor |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49172c` | 武將體力增加%d點 | `d` |

---

#### 44. 混亂敵軍 — EXECUTE 28 (case `0x1b`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1b`
* data row: `Level`=350, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=4
* category: **both_attack_value**, target: own + enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.attack += 10;                     // side+0x70
foeSide.attack -= 10;                     // side+0x70
Print(MSG, 10, 10);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value shifted own+ / enemy- | `0xa` | 10 | attack value shifted own+ / enemy- |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49183c` | 敵方攻擊力降%2d  禦力降%d | `10, 10` |

---

#### 45. 強化士兵 — EXECUTE 25 (case `0x18`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x18`
* data row: `Level`=360, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_attack_value**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.attack += (-20);                   // side+0x70
Print(MSG, 20);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value removed from the ENEMY side | `0x14` | 20 | attack value removed from the ENEMY side |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4917f0` | 我方士兵防禦力上昇%d | `20` |

> **Note.** MISMATCH: the message says "our soldiers defence up" but the code subtracts from the ENEMY side attack value (side+0x70).

---

#### 46. 增強攻擊 — EXECUTE 22 (case `0x15`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x15`
* data row: `Level`=360, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=1
* category: **own_attack_value**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.attack += 20;                     // side+0x70
Print(MSG, 20);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value added (hit-chance numerator, scale 300) | `0x14` | 20 | attack value added (hit-chance numerator, scale 300) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4917a8` | 我方士兵攻擊力上昇%d | `20` |

---

#### 47. 增加經驗 — EXECUTE 54 (case `0x35`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x35`
* data row: `Level`=370, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_experience**, target: own unit
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
unit.flags |= 0x2000;                    // unit+0x34 bit13 = exp bonus active
unit.expBonus = 50;                      // unit+0x3c
Print(MSG, 50);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag bit13: experience bonus | `0x2000` | 8192 | unit flag bit13: experience bonus |
| experience bonus percent | `0x32` | 50 | experience bonus percent |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a90` | 經驗值增加%d%% | `50` |

---

#### 48. 喝阻敵軍 — EXECUTE 59 (case `0x3a`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3a`
* data row: `Level`=380, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_troop_rout**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int inf = (foeGen.infantry  * 15) / 100;  // gen+0x44
int cav = (foeGen.cavalry  * 15) / 100;  // gen+0x48
foeGen.infantry -= inf;                 // gen+0x44
foeGen.cavalry -= cav;                  // gen+0x48
if (foeGen.infantry < 0) foeGen.infantry = 0;
if (foeGen.cavalry  < 0) foeGen.cavalry  = 0;
Print(MSG, inf + cav);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of the enemy troop count that deserts | `0xf` | 15 | percent of the enemy troop count that deserts |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491aec` | 敵方士兵逃走%d人 | `inf + cav` |

---

#### 49. 強化武將 — EXECUTE 42 (case `0x29`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x29`
* data row: `Level`=390, `WiseLevel`=2, `ATTRIB`=0, `ACTIVE`=2
* category: **own_general_attack**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x200;                  // side+0x84 bit9 = general attack bonus
ownSide.generalAttackBonus = 15;         // side+0x74
Print(MSG, 15);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit9 | `0x200` | 512 | side flag bit9 |
| hit-chance numerator bonus | `0xf` | 15 | hit-chance numerator bonus |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491994` | 武將攻擊力上昇%d | `15` |

---

#### 50. 減少疲勞 — EXECUTE 14 (case `0xd`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0xd`
* data row: `Level`=400, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_fatigue**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
unit.flags |= 0x1000;                    // unit+0x34
unit.fatigue += (-3);                    // unit+0x38
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag: fatigue applied | `0x1000` | 4096 | unit flag: fatigue applied |
| fatigue added (negative) | `0x-3` | -3 | fatigue added (negative) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491708` | 我方疲勞度減少 | - |

---

#### 51. 擾亂敵將 — EXECUTE 11 (case `0xa`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0xa`
* data row: `Level`=400, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_fatigue**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeUnit.flags |= 0x1000;                 // unit+0x34
foeUnit.fatigue += 3;                   // unit+0x38
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag: fatigue applied | `0x1000` | 4096 | unit flag: fatigue applied |
| fatigue added | `0x3` | 3 | fatigue added |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4916d8` | 敵將疲勞度增加 | - |

---

#### 52. 快速集氣 — EXECUTE 52 (case `0x33`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x33`
* data row: `Level`=410, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_stamina_gain**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x20;                   // side+0x84 bit5 = stamina-gain modifier
ownSide.staminaTier += 3;               // side+0x90
Print(MSG, 100);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit5 | `0x20` | 32 | side flag bit5 |
| stamina tier increment | `0x3` | 3 | stamina tier increment |
| %% printed in the message | `0x64` | 100 | %% printed in the message |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491a6c` | 武將集氣增快%d%% | `100` |

---

#### 53. 減緩集氣 — EXECUTE 67 (case `0x42`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x42`
* data row: `Level`=410, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_stamina_gain**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.flags |= 0x20;                   // side+0x84 bit5 = stamina-gain modifier
foeSide.staminaTier += (-3);             // side+0x90
Print(MSG, 100);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit5 | `0x20` | 32 | side flag bit5 |
| stamina tier decrement | `0x-3` | -3 | stamina tier decrement |
| %% printed in the message | `0x64` | 100 | %% printed in the message |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491ba4` | 敵將集氣減慢%d%% | `100` |

---

#### 54. 十面埋伏 — EXECUTE 44 (case `0x2b`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2b`
* data row: `Level`=420, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=8
* category: **ambush**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
if (FUN_0040918a(foeGen) == 0) {            // enemy mounted -> breaks the ambush
    foeSide.flags |= 0x4;                   // side+0x84 bit2 = cannot retreat
    Print(0x4919bc,"敵方無法退兵");
} else {
    Print(0x4919cc,"敵將騎%s，破解我方埋伏。", FUN_004086d1(foeGen.horse /*+0x99*/));
}
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit2: ambush block / cannot retreat | `0x4` | 4 | side flag bit2: ambush block / cannot retreat |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4919bc` | 敵方無法退兵 | - |
| `0x4919cc` | 敵將騎%s，破解我方埋伏。 | `horse name` |

---

#### 55. 離間計 — EXECUTE 32 (case `0x1f`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1f`
* data row: `Level`=420, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_loyalty**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeGen.loyalty += (-25);                   // gen+0x3c
if (foeGen.loyalty < 0) foeGen.loyalty = 0;
Print(MSG, 25);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| loyalty points removed | `0x19` | 25 | loyalty points removed |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49189c` | 敵將忠誠度降低%d | `25` |

---

#### 56. 保留氣力 — EXECUTE 63 (case `0x3e`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3e`
* data row: `Level`=420, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_skill_cost**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x80;                   // side+0x84 bit7 = MP-cost modifier
ownSide.costModifier = 25;               // side+0x88
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit7 | `0x80` | 128 | side flag bit7 |
| skill cost modifier value | `0x19` | 25 | skill cost modifier value |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b44` | 施武將技所需氣力減少 | - |

---

#### 57. 恢復體力 — EXECUTE 37 (case `0x24`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x24`
* data row: `Level`=430, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_hp_regen**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x1;                    // side+0x84 bit0 = HP auto-regen
ownSide.regenAmount = 80;                // side+0x88
ownSide.regenAccum  = 0;                 // side+0x8c
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit0: HP regen | `0x1` | 1 | side flag bit0: HP regen |
| HP points per regen tick | `0x50` | 80 | HP points per regen tick |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491930` | 武將體力自動恢復 | - |

---

#### 58. 恢復技力 — EXECUTE 40 (case `0x27`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x27`
* data row: `Level`=430, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_mp_regen**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x2;                    // side+0x84 bit1 = MP auto-regen
ownSide.regenAmount = 70;                // side+0x88
ownSide.regenAccum  = 0;                 // side+0x8c
Print(MSG);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit1: MP regen | `0x2` | 2 | side flag bit1: MP regen |
| MP points per regen tick | `0x46` | 70 | MP points per regen tick |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49196c` | 武將技力自動恢復 | - |

---

#### 59. 封武將技 — EXECUTE 64 (case `0x3f`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3f`
* data row: `Level`=450, `WiseLevel`=0, `ATTRIB`=0, `ACTIVE`=8
* category: **enemy_skill_seal**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
if (Roll(3) == 0) {
    foeSide.flags |= 0x100;                 // side+0x84 bit8 = enemy cannot use WISE skills
    Print(0x491b5c,"敵將無法使用武將技");
} else {
    Print(0x491b70,"策略失敗!!");
}
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| Roll(3) success chance = 1/3 | `0x3` | 3 | Roll(3) success chance = 1/3 |
| side flag bit8: skill seal | `0x100` | 256 | side flag bit8: skill seal |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b5c` | 敵將無法使用武將技 | - |
| `0x491b70` | 策略失敗!! | - |

---

#### 60. 增加技力 — EXECUTE 20 (case `0x13`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x13`
* data row: `Level`=450, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_mp**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int d = (ownGen.maxMP * 60) / 100;        // gen+0x14
ownGen.maxMP  += d;                       // gen+0x14
ownGen.curMP  += d;                       // gen+0x16
if (ownGen.maxMP < ownGen.curMP) ownGen.curMP = ownGen.maxMP;
Print(MSG, d);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of max MP | `0x3c` | 60 | percent of max MP |
| percent divisor | `0x64` | 100 | percent divisor |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x49177c` | 武將技力增加%d點 | `d` |

---

#### 61. 增加體力 — EXECUTE 17 (case `0x10`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x10`
* data row: `Level`=450, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_hp**, target: own general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int d = (ownGen.maxHP * 50) / 100;        // gen+0x10
ownGen.maxHP  += d;                       // gen+0x10
ownGen.curHP  += d;                       // gen+0x12
if (ownGen.maxHP < ownGen.curHP) ownGen.curHP = ownGen.maxHP;
Print(MSG, d);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of max HP | `0x32` | 50 | percent of max HP |
| percent divisor | `0x64` | 100 | percent divisor |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491740` | 武將體力增加%d點 | `d` |

---

#### 62. 混亂敵軍 — EXECUTE 29 (case `0x1c`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x1c`
* data row: `Level`=460, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=4
* category: **both_attack_value**, target: own + enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.attack += 15;                     // side+0x70
foeSide.attack -= 15;                     // side+0x70
Print(MSG, 15, 15);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value shifted own+ / enemy- | `0xf` | 15 | attack value shifted own+ / enemy- |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491858` | 敵方攻擊力降%2d  禦力降%d | `15, 15` |

---

#### 63. 強化士兵 — EXECUTE 26 (case `0x19`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x19`
* data row: `Level`=460, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_attack_value**, target: enemy side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
foeSide.attack += (-30);                   // side+0x70
Print(MSG, 30);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value removed from the ENEMY side | `0x1e` | 30 | attack value removed from the ENEMY side |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491808` | 我方士兵防禦力上昇%d | `30` |

> **Note.** MISMATCH: the message says "our soldiers defence up" but the code subtracts from the ENEMY side attack value (side+0x70).

---

#### 64. 增強攻擊 — EXECUTE 23 (case `0x16`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x16`
* data row: `Level`=460, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=1
* category: **own_attack_value**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.attack += 30;                     // side+0x70
Print(MSG, 30);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| attack value added (hit-chance numerator, scale 300) | `0x1e` | 30 | attack value added (hit-chance numerator, scale 300) |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4917c0` | 我方士兵攻擊力上昇%d | `30` |

---

#### 65. 增加經驗 — EXECUTE 55 (case `0x36`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x36`
* data row: `Level`=470, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_experience**, target: own unit
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
unit.flags |= 0x2000;                    // unit+0x34 bit13 = exp bonus active
unit.expBonus = 100;                      // unit+0x3c
Print(MSG, 100);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| unit flag bit13: experience bonus | `0x2000` | 8192 | unit flag bit13: experience bonus |
| experience bonus percent | `0x64` | 100 | experience bonus percent |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491aa0` | 經驗值增加%d%% | `100` |

---

#### 66. 喝阻敵軍 — EXECUTE 60 (case `0x3b`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x3b`
* data row: `Level`=480, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=4
* category: **enemy_troop_rout**, target: enemy general
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
int inf = (foeGen.infantry  * 25) / 100;  // gen+0x44
int cav = (foeGen.cavalry  * 25) / 100;  // gen+0x48
foeGen.infantry -= inf;                 // gen+0x44
foeGen.cavalry -= cav;                  // gen+0x48
if (foeGen.infantry < 0) foeGen.infantry = 0;
if (foeGen.cavalry  < 0) foeGen.cavalry  = 0;
Print(MSG, inf + cav);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| percent of the enemy troop count that deserts | `0x19` | 25 | percent of the enemy troop count that deserts |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x491b00` | 敵方士兵逃走%d人 | `inf + cav` |

---

#### 67. 強化武將 — EXECUTE 43 (case `0x2a`)

* handler: `FUN_0044d450` @ `0x44d450`, `switch(EXECUTE-1)`, case `0x2a`
* data row: `Level`=490, `WiseLevel`=3, `ATTRIB`=0, `ACTIVE`=2
* category: **own_general_attack**, target: own side
* trigger: battle start; the general must hold this skill id in one of its 8 WISE slots (gen+0x5C..0x63); the skill is chosen by FUN_004040f3; a contest may cancel it (FUN_0044d3e0)
* evidence: `0x44d450.c`

```c
ownSide.flags |= 0x200;                  // side+0x84 bit9 = general attack bonus
ownSide.generalAttackBonus = 20;         // side+0x74
Print(MSG, 20);
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| side flag bit9 | `0x200` | 512 | side flag bit9 |
| hit-chance numerator bonus | `0x14` | 20 | hit-chance numerator bonus |

**messages**

| message VA | Big5 text | argument |
|---|---|---|
| `0x4919a8` | 武將攻擊力上昇%d | `20` |

---

### 4.3 勸降 (EXECUTE 33) in full — `FUN_00404344 @ 0x404344`

The dispatcher case 0x20 only gates the call; the actual probability lives in
`FUN_00404344`.

```c
// FUN_00404344(faction *actingOwner, General *target)  -> 1 = persuaded
_DAT_004c6cec = 1;
if (target.loyalty < 0x19) return 1;                 // loyalty < 25  -> automatic success

int mod = (target.constancy < 3) ? -1
           : (target.constancy < 5) ?  0
                            :  1;

if (target.loyalFaction != NULL) {                  // target+0xbf
    General *lord   = target.loyalFaction->king;     // faction+0x0c
    if (target.loyalFaction == actingOwner) { _DAT_004c6cec = 6; return 1; }
    if (lord->owner == target.loyalFaction)  mod += 2;          // lord still with his own faction
    else if (lord->owner == actingOwner && lord->class == 1) { _DAT_004c6cec = 2; return 1; }
}

if (mod < 0) {          // constancy < 3  -> two chances
    _DAT_004c6cec = 3;
    if (Roll(100) >= target.loyalty) return 1;
    if (Roll(100) >= target.loyalty) return 1;
} else if (mod == 0) {  // constancy 3..4 -> one chance
    _DAT_004c6cec = 1;
    if (Roll(100) >= target.loyalty) return 1;
} else {                // constancy >= 5, or +2 bonus -> one chance plus a 2/3 roll
    if (Roll(100) >= target.loyalty && Roll(3) != 0) return 1;
}

// failure: pick the failure message code from the loyalty band
if (mod < 2) {
    if (target.loyalty < 0x5B) {                     // < 91
        if (target.loyalty < 0x47) {                 // < 71
            if (target.loyalty > 0x32) _DAT_004c6cec = 0x13;   // > 50
        } else _DAT_004c6cec = 0x12;                 // 71..90
    } else _DAT_004c6cec = 0x11;                     // >= 91
} else _DAT_004c6cec = 0x10;
return 0;
```
The outer gate in `FUN_0044d450` case 0x20 (all four gates must pass):

```c
if (FUN_0040975e(foeGen) != 0)              -> "策略失敗!!"  (0x4918b0)  target is his own king
if (Roll(3) != 0)                            -> "策略失敗!!"  (0x4918bc)  2/3 chance to fail immediately
if (foeGen.loyalty >= 91 || foeGen.constancy >= 6)
                                            -> "策略失敗!!"  (0x4918c8)
if (foeGen.constancy >= 4 && Roll(2) == 0)  -> "策略失敗!!"  (0x4918d4)
otherwise run FUN_00404344:
    success -> foeSide.flags |= 0x400 and "說服敵將投靠我方" (0x4918e0)
    failure -> "策略失敗!!" (0x4918f4)
```
---

## 5. 內政 — the monthly update

### 5.1 Calendar and month tick

```c
// FUN_004238af @ 0x4238af   (entered from the 內政 screen, FUN_00423973 @ 0x423973 case 0)
if (_DAT_004a64fc == 1) {
    DAT_004bd390++;            // day counter, shown as "%3d年%2d月%2d日" (0x4898e4)
    FUN_00423885();
    _DAT_004a64fc = 0;
}

// FUN_00423885 @ 0x423885
FUN_00423681();      // seasonal events
FUN_00423765();      // clear the "acted this month" flag of every general
FUN_0042379e();      // empty in this build
FUN_004237a6();      // every AI faction runs its per-city decision pass
if (DAT_004a6444 == 0) FUN_00423824();   // AI city money income
```

The map screen decrements the internal-affairs timer `DAT_004c30e0`
(`FUN_0041b699 @ 0x41b699`); when it reaches 0 it sets `_DAT_004a64fc = 1`
and prints `"%D200%內政時間到了....%k%%e%"` (0x48984c). The month-end
dispatcher is `FUN_0041b94a @ 0x41b94a` case 2, which runs
`FUN_0041aefe → FUN_0041b127 → FUN_0041b184 → FUN_0041b613`.

**Season table — `FUN_00423020 @ 0x423020`**

```c
if (DAT_004bd390 < 0xBB) return 0;            // 187
if (DAT_004bd390 < 0xC3) return (DAT_004bd390 == 0xC2) ? 0x10001 : 1;
if (DAT_004bd390 < 0xCD) return (DAT_004bd390 == 0xCC) ? 0x10002 : 2;
if (DAT_004bd390 < 0xD6) return (DAT_004bd390 == 0xD5) ? 0x10003 : 3;
return 4;
```
**Season events — `FUN_00423681 @ 0x423681`**

```c
int season = FUN_00423020();
int prob = DAT_0048a238[season & 0xFFFF];    // table at 0x48a238
for (each general g) {
    if (g[0x91] != 8 && g[0x91] != 0x2000) continue;
    int city = FUN_00405450(g[0x4A + (season & 0xFFFF)*2]);
    if (FUN_004230ac(g, city) == 1) {
        if ((season & 0x10000) == 0) { if (Roll(prob) == 0) FUN_004235ea(g, city); }
        else FUN_004235ea(g, city);       // forced on the year-end day
    }
}
```
Season probability table at `0x48a238`: `0x48a238` → 3, `0x48a23c` → 7, `0x48a240` → 9, `0x48a244` → 8, `0x48a248` → 12

### 5.2 Per-city update — `FUN_0041afab @ 0x41afab`

Driven by `FUN_0041b127 @ 0x41b127`, which walks every city of every faction.

```c
if (!FUN_00405499(city)) {                    // city+0x9e != 2  (not an undeveloped city slot)
    city.growthTimer--;                       // city+0x9a
    if (city.growthTimer < 1) {
        FUN_0041af58(city);                   // spend 100 money for one reserve soldier
        city.growthTimer = 0x1374 / city.maxPop;          // 4980 / maxPop
        city.growthTimer += (city.growthTimer * (999 - city.defence)) / 0xBB5;  // 2997
    }
}
if (city.majorGeneral == NULL) {              // city+0x14 == 0
    city.reserveTroops = 0;                   // city+0x86
    city.money = 0;                           // city+0x92
}
if (DAT_004a79c8 & 2) {                      // debug/developer flag
    if (city.owner != NULL) city.money += 10;  // city+0x92
    FUN_00405989(city);                       // recount generals
    int n = city.class1Count;                 // city+0x30
    for (g = city.generalList; g; g = g->nextInCity) {
        if (n >= city.level) break;           // city+0x44
        if (g[0x91] == 2) { FUN_00406f3f(g); n++; }
    }
}
if (city.reserveTroops > city.maxPop) city.reserveTroops = city.maxPop;  // +0x86 vs +0x82
```
**constants**

| constant | hex | dec | meaning |
|---|---|---|---|
| 4980 - growth timer base numerator | `0x1374` | 4980 | 4980 - growth timer base numerator |
| 2997 - growth timer divisor | `0xbb5` | 2997 | 2997 - growth timer divisor |
| defence scale (999 = maximum) | `0x3e7` | 999 | defence scale (999 = maximum) |
| money spent per reserve soldier | `0x64` | 100 | money spent per reserve soldier |
| debug money bonus (DAT_004a79c8 & 2) | `0xa` | 10 | debug money bonus (DAT_004a79c8 & 2) |

**Reserve soldier purchase — `FUN_0041af58 @ 0x41af58`**

```c
if (city.money > 99 && city.reserveTroops < city.maxPop) {
    city.reserveTroops++;                 // city+0x86
    city.money -= 100;                     // city+0x92
}
```
**Monthly money income — `FUN_00423824 @ 0x423824`**

EVERY developed city (FLAGS == 4) of EVERY faction - player cities included. The function performs no ownership test; it only skips the undeveloped city slots (FLAGS == 2).

```c
for (city = firstCity; city; city = city->nextInGlobal) {
    if (FUN_00405499(city)) continue;      // skip the FLAGS==2 undeveloped slots
    city.money += 0x8CA + (city.population * 0x4B) / 10000;   // 2250 + pop*75/10000
}
```
| constant | hex | dec | meaning |
|---|---|---|---|
| 2250 - flat monthly income | `0x8ca` | 2250 | 2250 - flat monthly income |
| 75 - income per 10000 population | `0x4b` | 75 | 75 - income per 10000 population |
| population divisor | `0x2710` | 10000 | population divisor |

**Cross-validation against the shipped scenario data**

The shipped scenario files give every developed city its starting POPULATION and MONEY. If FUN_00423824 is the monthly income, then MONEY must equal 2250 + POPULATION*75/10000 for every developed city (the file was produced by running one month of the income formula).

**Result: 240 / 240 developed cities in TIMES1.INI .. TIMES5.INI match EXACTLY; 0 mismatches.**

* TIMES2.INI CITY06 平原 (the player 劉備's city): POPULATION=335000 -> 2250 + 335000*75/10000 = 2250 + 2512 = 4762 = the MONEY value in the file.
* TIMES2.INI CITY11 洛陽 (董卓): POPULATION=430000 -> 2250 + 3225 = 5475 = MONEY.
* TIMES1.INI CITY49 易京 (an undeveloped FLAGS==2 slot): POPULATION=0, MONEY=0 - excluded from the formula.

**Conclusion.** The player receives the same monthly income formula as the AI; the 12 FLAGS==2 slots per scenario are the undeveloped city slots and are skipped.

> **This is the only automatic monthly money income in the EXE. The Smart-Script "policy" executor FUN_00438e59 can add a further, script-defined amount (see policies.script_policy_executor).**

### 5.3 AI city growth — population and defence

**Population — `FUN_00427a84 @ 0x427a84`**

every developed city (FLAGS == 4) of every faction, player cities included; the FLAGS==2 undeveloped slots are skipped

```c
if (FUN_00405499(city)) return 0;          // never for the FLAGS==2 undeveloped slots
if (city.population >= 1000000) return 0;   // city+0x8a
int gain  = Roll(3000);                    // FUN_00450117(3000)
gain += (actingGeneral.INT * 1000) / 10;   // gen+0x36 * 100
gain += (gain * (city.majorGeneral.INT - 70) * 2) / 300;   // city+0x14 -> +0x36
city.population += gain;                   // city+0x8a
if (city.population > 999999) city.population = 1000000;
city.maxPop = city.population / 2500 + 110; // city+0x82 = pop/0x9C4 + 0x6E
if (city.maxPop > 600) city.maxPop = 600;
FUN_00406056(city);                        // city level 5..15
return gain;
```
| constant | hex | dec | meaning |
|---|---|---|---|
| random spread of the population gain | `0xbb8` | 3000 | random spread of the population gain |
| INT * 1000 / 10 = INT * 100 | `0x3e8` | 1000 | INT * 1000 / 10 = INT * 100 |
| INT offset of the 太守 | `0x46` | 70 | INT offset of the 太守 |
| multiplier | `0x2` | 2 | multiplier |
| divisor | `0x12c` | 300 | divisor |
| population hard cap | `0xf4240` | 1000000 | population hard cap |
| population -> maxPop divisor | `0x9c4` | 2500 | population -> maxPop divisor |
| population -> maxPop offset | `0x6e` | 110 | population -> maxPop offset |
| maxPop cap | `0x258` | 600 | maxPop cap |

**Defence — `FUN_00427947 @ 0x427947`**

every developed city (FLAGS == 4) of every faction, player cities included

```c
if (city.defence >= 999) return 0;          // city+0x8e
int gain  = Roll(12);
gain += (actingGeneral.STR * 4) / 10;      // gen+0x34
gain += (gain * (city.majorGeneral.INT - 70) * 2) / 300;
city.defence += gain;                      // city+0x8e
if (city.defence > 999) city.defence = 999;
return gain;
```
| constant | hex | dec | meaning |
|---|---|---|---|
| random spread | `0xc` | 12 | random spread |
| STR * 4 / 10 | `0x4` | 4 | STR * 4 / 10 |
| defence cap | `0x3e7` | 999 | defence cap |
| INT offset of the 太守 | `0x46` | 70 | INT offset of the 太守 |
| multiplier | `0x2` | 2 | multiplier |
| divisor | `0x12c` | 300 | divisor |

**City level — `FUN_00406056 @ 0x406056`**

```c
if (city.population < 30001) city.level = 5;       // 0x7531
else city.level = (city.population - 30000) / 70000 + 6;
if (city.level < 5)  city.level = 5;
if (city.level >= 15) city.level = 15;
```
Both growth functions refuse to touch the `FLAGS == 2` undeveloped city slots.

### 5.4 AI decision — `FUN_00402004 @ 0x402004`

Reached through `FUN_00402711 @ 0x402711` from `FUN_004237a6 @ 0x4237a6` for
every faction whose king is alive.

```c
for (g in faction.generals) {
    if (g.city == NULL) continue;
    int choice;
    if (g.STR < 0 || g.INT < 0) {            // gen+0x34 / gen+0x36
        choice = (g.STR < 0) ? ((g.INT >= 0) ? 2 : 1) : 1;
    } else {
        choice = 2 - (PRNG() & 1);          // 50 / 50
    }
    if (choice == 1) FUN_00426d8c(g.city, g);      // 搜索 (search items)
    else { FUN_00427a84(g.city, g); FUN_00427947(g.city, g); }   // 開發 (develop)
}
```
> **FUN_004237a6 iterates the whole faction list without excluding the player faction, so a general of the player who has not yet acted this month is also driven by this AI pass. The autonomy command (§6) is the player-controlled variant of the same decision.**

### 5.5 Per-general update — `FUN_0041b1bf @ 0x41b1bf`

Driven by `FUN_0041b613 @ 0x41b613`.

```c
if (g.city != NULL) {
    int defScale = 999 - g.city.defence;        // city+0x8e
    // --- HP regeneration ---
    if (g.curHP < g.maxHP) {
        if (--g.hpTimer < 1) {                  // gen+0x1c
            g.curHP++;
            g.hpTimer = 0x1E;                    // 30
            g.hpTimer += (g.hpTimer * defScale) / 0xBB5;   // 2997
        }
    }
    // --- MP regeneration ---
    if (g.curMP < g.maxMP) {
        if (--g.mpTimer < 1) {                  // gen+0x1e
            g.curMP++;
            g.mpTimer = 0x28;                    // 40
            g.mpTimer += (g.mpTimer * defScale) / 0xBB5;
        }
    }
    // --- 疲勞 (fatigue) decays, morale penalty ---
    if (g.fatigue > 0) {                       // gen+0x3a
        if (--g.fatigueTimer < 1) {             // gen+0x20
            g.fatigue--;
            g.fatigueTimer = 0x2D;              // 45
            g.fatigueTimer += (g.fatigueTimer * defScale) / 0xBB5;
        }
    }
    // --- morale grows while fatigue is low ---
    if (g.fatigue < 0x3C) {                    // 60
        if (g.morale < 0x46 && --g.moraleTimer < 1) {   // 70, gen+0x24
            g.morale++;
            g.moraleTimer = 0x168;              // 360
            if (g.morale >= 100) g.morale = 100;
        }
    } else {
        if (--g.moraleDropTimer < 1) {          // gen+0x22
            g.morale--;
            g.moraleDropTimer = 100;
            if (g.morale < 0) g.morale = 0;
        }
    }
    // --- 忠誠度 (loyalty) ---
    if (g.morale < 0x28) {                     // 40
        if (--g.loyaltyTimer < 1) {             // gen+0x26
            g.loyalty--;                        // gen+0x3c
            g.loyaltyTimer = 0x96;              // 150
            if (g.loyalty < 0) g.loyalty = 0;
        }
    } else if (g.loyalty < 0x5A) {            // 90
        if (--g.loyaltyUpTimer < 1) {           // gen+0x28
            g.loyalty++;
            g.loyaltyUpTimer = (g.loyalty < 30) ? 300
                                  : (g.loyalty < 50) ? 0x1C2   // 450
                                  : (g.loyalty < 70) ? 900
                                  : 0x708;                      // 1800
            if (g.loyalty >= 100) g.loyalty = 100;
        }
    }
}
// --- final clamps ---
if (g.curHP < 2) g.curHP = 1;
if (g.curMP < 2) g.curMP = 1;
if (g.infantry > g.infantryMax) g.infantry = g.infantryMax;
if (g.cavalry  > g.cavalryMax)  g.cavalry  = g.cavalryMax;
```
| constant | hex | dec | meaning |
|---|---|---|---|
| 30 - HP regen timer | `0x1e` | 30 | 30 - HP regen timer |
| 40 - MP regen timer | `0x28` | 40 | 40 - MP regen timer |
| 45 - fatigue decay timer | `0x2d` | 45 | 45 - fatigue decay timer |
| 360 - morale growth timer | `0x168` | 360 | 360 - morale growth timer |
| 150 - loyalty decay timer | `0x96` | 150 | 150 - loyalty decay timer |
| loyalty recovery timer (loyalty < 30) | `0x12c` | 300 | loyalty recovery timer (loyalty < 30) |
| 450 - loyalty recovery timer (loyalty < 50) | `0x1c2` | 450 | 450 - loyalty recovery timer (loyalty < 50) |
| loyalty recovery timer (loyalty < 70) | `0x384` | 900 | loyalty recovery timer (loyalty < 70) |
| 1800 - loyalty recovery timer | `0x708` | 1800 | 1800 - loyalty recovery timer |
| 2997 - defence scaling divisor | `0xbb5` | 2997 | 2997 - defence scaling divisor |
| defence scale | `0x3e7` | 999 | defence scale |
| 60 - fatigue threshold | `0x3c` | 60 | 60 - fatigue threshold |
| 70 - morale cap before growth | `0x46` | 70 | 70 - morale cap before growth |
| 40 - morale threshold | `0x28` | 40 | 40 - morale threshold |
| 90 - loyalty cap | `0x5a` | 90 | 90 - loyalty cap |

### 5.6 搜索 (search items) — `FUN_00426d8c @ 0x426d8c`

```c
int rate = city.rate;                       // city+0x6c, 1..5
int kind = FUN_004687a0(                    // weighted pick, weights from 0x48a260
        TABLE_A[rate][0], TABLE_A[rate][1], TABLE_A[rate][2], -1);
if (kind == 0) {                            // no item found yet
    // pick one of the two remaining kinds
    FUN_004687a0(TABLE_B[rate][0], TABLE_B[rate][1], -1);
    ...
    // may also attempt to persuade / switch a general (FUN_00426c69)
}
if (found) { int item = FUN_00408ee2(general); FUN_00409793(general.owner, item); return item | 0x1000; }
```
| table | base | weights |
|---|---|---|
| A | `0x48a260 + rate*0x14` | [50, 30, 20]  (0x32, 0x1E, 0x14) - identical for rate 1..5 |
| B | `0x48a270 + rate*0x14` | [66, 33]      (0x42, 0x21)          - identical for rate 1..5 |

the whole 0x48a260..0x48a2D7 block repeats the same five dwords {0x32,0x1E,0x14,0x21,0x42} for every rate 1..5

---

## 6. Policies — 城市自治 (city autonomy)

Autonomy is the only in-engine "policy" system that the player controls.
The mode is stored per city at `city+0x6a` and is set from the map menu by
`FUN_004411be4 @ 0x411be4` → `FUN_0040589e @ 0x40589e`.

### 6.1 Autonomy modes

`FUN_00427701 @ 0x427701` runs every not-yet-acted general of every city whose
mode is non-zero, then prints `"執行城市自治完畢!!%K%"` (0x48b354).

| mode | label | build weight | search weight |
|---|---|---|---|
| 1 | 搜 索 為 主 | 20 (`0x14`) | 80 (`0x50`) |
| 2 | 建 設 為 主 | 80 (`0x50`) | 20 (`0x14`) |
| 3 | 平 均 施 行 | 50 (`0x32`) | 50 (`0x32`) |
| 4 | 方 式 不 限 | `Roll(0x3C)+0x14` (20…59) | `100 - build` |
| 0 | 取 消 自 治 | – | – |

Common loop (`FUN_00427701`):

```c
for (city = playerFaction->firstCity; city; city = city->nextInFaction) {
    if (city.autonomyMode == 0) continue;
    switch (city.autonomyMode) { ... pick (buildWeight, searchWeight) ... }
    for (g = city.generalList; g; g = g->nextInCity) {
        if (!(g[0x95] & 1)) {                       // not yet acted this month
            if (Roll(buildWeight + searchWeight) < buildWeight)
                FUN_00427b9e(g, 0);              // 開發: population + defence
            else
                FUN_00426f2c(g, 2);              // 搜索: search items
        }
        g[0x95] |= 1;                              // mark as acted this month
    }
}
```
`FUN_00427b9e @ 0x427b9e` prints `"%s城"`, `"人口增加%d人 "` (0x48b3ac) and
`"防禦力增加%d。"` (0x48b3bc) — it is the same population/defence growth pair
used by the AI in §5.3.

The "acted this month" flag is `gen+0x95` bit 0; it is cleared for every
general at the start of each month by `FUN_00423765 @ 0x423765`.

### 6.2 Per-faction-type AI policy table — `DAT_00481070`

The engine also carries a hard-coded table of AI behaviour parameters, one
record per **faction type**. The type is the `[KINGnn] "Type"` key of
`TIMES*.INI` (default 2), stored at `faction+0x30`; the record is selected by
`DAT_004c6ce8 = &DAT_00481070 + faction->Type * 0x40` in
`FUN_0040d751 @ 0x40d751`.

Five records of `0x40` bytes (16 dwords) each:

| type | dwords |
|---|---|
| 0 | 0 70 20000 7 2 6 2 40 50 30 20 2 20 30 50 400 |
| 1 | 200 78 17000 6 2 6 2 45 60 35 30 3 30 30 40 500 |
| 2 | 500 85 14000 5 2 6 2 50 70 45 35 4 35 30 35 600 |
| 3 | 2000 90 11000 5 2 6 2 55 80 50 40 5 40 30 30 700 |
| 4 | 4000 99 8000 4 2 6 2 60 85 55 50 6 60 30 10 800 |

| offset | use |
|---|---|
| `0x00` | money threshold - FUN_0040bfce: the city only helps a neighbour when city.money < this value |
| `0x04` | cavalry ratio in percent - FUN_0040bfce: (current cavalry * 100) / (max cavalry) <= this value |
| `0x08` | neighbour money threshold - FUN_0040bfce: neighbour.money must be > this value before the city is allowed to help it |
| `0x0c` | neighbour general-count threshold - FUN_0040bfce: neighbour+0x30 >= this value |
| `0x10` | FUN_0040c157: a neighbour with city+0x30 <= this value is never considered |
| `0x14` | FUN_0040c157: a neighbour with city+0x38 == 0 is only considered when city+0x30 < this value |
| `0x18` | FUN_0040c157 / FUN_0040c1e4: the general-transfer weight (neighbour value difference * this value) |
| `0x20` | FUN_0040c47c: minimum troop percentage (current troops * 100 / max troops) for a general to be considered healthy |
| `0x24` | FUN_0040c47c: minimum HP percentage (cur HP * 100 / max HP) |
| `0x28` | FUN_0040c47c: minimum MP percentage (cur MP * 100 / max MP) |

```c
// FUN_0040c47c - "is this general healthy?" (called for every 君主-class general of the city)
bool healthy(General g) {
    if ((g.infantry + g.cavalry) * 100 < (g.maxInfantry + g.maxCavalry) * P[0x20]) return false;
    if (g.curHP * 100 < g.maxHP * P[0x24]) return false;
    if (g.curMP * 100 < g.maxMP * P[0x28]) return false;
    return true;
}
// FUN_0040c1e4 - move generals from a weaker neighbouring city
if (city.strategicValue != 0 && city.generalCount < city.level) {
    for (n = 0; n < 9; n++) {
        City nb = FUN_004054b9(city, n);
        if (nb == 0) break;
        if (FUN_0040c157(city, nb)) {
            int move = ((city.value - nb.value) * P[0x18] - (city.generalCount - nb.generalCount)) / 2;
            if (city.level - city.generalCount <= move) move = city.level - city.generalCount;
            if (move > nb.generalCount - 1) move = nb.generalCount - 1;
            if (move > 5) move = 5;
            if (move > 0) FUN_0040be2f(3, nb, city, 0, move, 0, 0x50);
        }
    }
}
```
### 6.3 Smart Script policy executor — `FUN_00438e59 @ 0x438e59`

This is the only other positive writer of city+0x92. The amount (record+0x20) and the period come from the Smart Script bytecode, i.e. from the scenario script files - not from the EXE.

```c
// FUN_00439329 @ 0x439329 dispatches one script event record
int city = record[0x40];                      // the target city
if (record[0x48] == 0 && record[0x3c] == city) {
    if (city[0x10] == 0 || record[0x08] == city[0x10])
        FUN_00438e59(record, city);
    return 0;
}
// otherwise the record is a periodic event: the dispatcher advances
// record[0x54] (the period counter) and re-arms the record

// FUN_00438e59
if (city != 0) {
    int have = FUN_00405540(city, 1);
    int want = FUN_004389f4(record, 1);
    if (have + want <= city[0x44]) {
        if (have == 0 || FUN_0040975e(record[0x0c]) == 1)
            FUN_0040580f(city, record[0x0c]);          // city+0x14 = major general
        if (have == 0) FUN_00405881(city, record[0x10]);   // city+0x18 = adviser general
        FUN_00405678(city, city[0x14][0xcb]);               // city+0x10 = owner faction
        for (int i = 0; i < FUN_004389f4(record, 3); i++)
            FUN_00406d93(FUN_00438b8c(record, 3, 0)[i], city);
        city[0x92] += record[0x20];                  // money
        FUN_0041220c(record);
    }
}
```
Periodicity: the record carries a period range (record+0x4C start, record+0x50 current, record+0x54 next, record+0x58 mode); the dispatcher also rolls a 1/0x20000 chance per period tick (local_8 * 0x20000 < PRNG)

---

## 7. Anomalies and mismatches

### message_effect_mismatch_24_25_26

* skills: 強化士兵
* description: The three 強化士兵 skills print "我方士兵防禦力上昇%d" (our soldiers defence rises) but the code subtracts 10 / 20 / 30 from the ENEMY side attack value (side+0x70). There is no defence field being raised and the own side is not touched.
* evidence: `0x44d450.c`

### message_only_34_57

* skills: 後選出陣 / 化解計策
* description: Both skills have no state change inside FUN_0044d450; they only print a message. Their real effect is carried by the ATTRIB-based contest (ATTRIB 1 for 後選出陣, ATTRIB 2 for 化解計策) and by the special-case handler FUN_00449fcd.
* evidence: `0x44d450.c`, `0x449fcd.c`, `0x44d3e0.c`

### active_field_semantics

* description: The [WISE] ACTIVE column (1 / 2 / 4 / 8) looks like a target selector, but only ACTIVE == 1 is read by the engine (FUN_004040f3 requires troops). ACTIVE 2 / 4 / 8 are stored and never consulted, so the group semantics must not be asserted.
* evidence: `0x4040f3.c`, `0x42f3c8.c`

### wise_level_display_only

* description: WISELEVEL (0..3) is only used for the "(初)/(中)/(高)" display strings; it does not scale any effect.
* evidence: `0x40a69f.c`, `0x40a6ff.c`

### city_flags_semantics

* description: city+0x9E (the INI "FLAGS" key) is NOT a player/AI marker. FLAGS == 2 marks the 12 undeveloped city slots per scenario (no owner, POPULATION=0, MONEY=0, DEFENSE=100); they are skipped by the monthly income and by the population/defence growth. FLAGS == 4 marks a developed city, owned either by the player or by an AI - the player faction's cities are exactly the cities with FLAGS & 4 (FUN_00409c1d(playerFaction, 4) in FUN_00423973). An earlier first-pass reading of this field as "2 = player city" was wrong; it was corrected by the TIMES*.INI cross-validation of the money formula.
* evidence: `0x405499.c`, `0x405479.c`, `0x409c1d.c`, `0x423973.c`, `0x42d8f0.c`

### city_10_is_owner_faction

* description: city+0x10 is a pointer to the OWNING FACTION (FUN_00405678), not to the city king. The king is faction+0x0C. city+0x14 is the 太守 (major) general and city+0x18 the 軍師 (adviser) general.
* evidence: `0x405678.c`, `0x40580f.c`, `0x405881.c`, `0x42d589.c`

---

## 8. Corrected structure notes

These offsets were re-verified against the 1.05+ binary and differ from the
first-pass notes used elsewhere in this repository:

| field | value |
|---|---|
| general `+0x10 / +0x12` | **max HP / current HP** (not the other way round) |
| general `+0x14 / +0x16` | **max MP / current MP** |
| general `+0x42 / +0x44` | **max / current 步兵數 (infantry)** — *not* 武力/智力 |
| general `+0x46 / +0x48` | **max / current 騎兵數 (cavalry)** — *not* 武力/智力 |
| general `+0x3C` | **忠誠度 (loyalty)** — *not* 疲勞度; fatigue lives on the battle unit (`unit+0x38`) and at `gen+0x3A` |
| general `+0x5C…+0x63` | the 8 WISE skill id bytes (`+0x54…+0x5B` is wrong) |
| general `+0x64` | selected WISE slot index |
| general `+0xC7` | CONSTANCY 堅定度 (default 3) |
| general `+0xBF` | pointer to the **faction** the general is loyal to (LOYAL) |
| general `+0xCB` | pointer to the owning **faction** |
| faction `+0x00` | faction name (INI `[KINGnn] NAME`) |
| faction `+0x0C` | the faction king (君主) |
| faction `+0x30` | faction **Type** (INI `[KINGnn] Type`) — selects the AI policy record at `DAT_00481070` |
| city `+0x10` | pointer to the **owning faction** (not the king — the king is `faction+0x0C`) |
| city `+0x14` | 太守 (major) general; temporarily the city number at load time |
| city `+0x18` | 軍師 (adviser) general |
| city `+0x30` | number of generals whose class is **not** 1 |
| city `+0x34` | number of generals whose class is **not** 2 |
| city `+0x46…+0x66` | the 9 neighbour-city pointers (path graph) |
| city `+0x82` | max population / recruitment ceiling |
| city `+0x86` | 預備兵 reserve troops |
| city `+0x8A` | 人口 population (drives the monthly money formula) |
| city `+0x9E` | FLAGS; `4` = a developed city (player **or** AI), `2` = an undeveloped city slot, `1` = skipped in the city lists |
| city `+0xA2` | next city in the faction list |
| city `+0xA6` | next city in the global city list |

---

## 9. Undetermined items

### script_policy_amounts

* topic: 內政 - the money amounts added by the Smart-Script policy executor
* status: **undetermined**
* what **is** known:
  * The base monthly income is fully determined: every developed city (FLAGS == 4) of every faction, player included, gets money += 2250 + population*75/10000 (FUN_00423824 @ 0x423824). This is confirmed against all 240 developed cities of TIMES1.INI .. TIMES5.INI.
  * FUN_00438e59 @ 0x438e59 adds a further amount to city+0x92: city.money += record+0x20, where record is a Smart Script event record dispatched by FUN_00439329 @ 0x439329.
  * The same executor can also move generals into the city and change its owner and its major/adviser generals.
  * The SCRIPT folder of Sango2.PAK contains only MAGIC.SO and SYSTEM.SO (plus .OLD copies); the shipped scenario scripts that carry the actual policy records are not part of the PAK, and SYSTEM.SO's EnterPolicy procedure (event id 52) has an empty body in this build.
* what is missing: The numeric value of record+0x20 and the period of each policy event, because they live in the scenario script bytecode rather than in the EXE.
* evidence: `0x423824.c`, `0x438e59.c`, `0x439329.c`, `disasm_system.json`

### policy_naming

* topic: 內政 policy names (農業 / 商業 / 礦業 ...)
* status: **undetermined**
* what **is** known:
  * No 農業 / 商業 / 礦業 / 收入 / 支出 / 稅 strings exist in the EXE.
  * SHAPE\POLICY\PALAIS01..05.SHP are only background art chosen by the number of AI cities (FUN_00423973 @ 0x423973).
  * The Smart Script does contain a function named EnterPolicy (SYSTEM.SO, event id 52) whose body is empty in the shipped script.
* what is missing: The human readable name and effect of each in-game 政策 (policy) - the labels live in the script data / shape files, not in the executable.
* evidence: `0x423973.c`, `disasm_system.json`

### unit_10_field

* topic: battle unit +0x10 before it is touched by skills
* status: **partially determined**
* what **is** known:
  * unit+0x10 is a rank flag: the war-preparation screen prints 後列 when it is 0 and 前列 otherwise (FUN_00449900 @ 0x449900, strings 0x4914e8 / 0x4914f0).
  * EXECUTE 8 (太公陣) sets it to 0 (rear) and EXECUTE 47 (包圍敵軍) sets it to 2 (front).
* what is missing: Who writes unit+0x10 during normal deployment, and whether the value 2 differs from any other non-zero value.
* evidence: `0x449900.c`, `0x44d450.c`

### general_0x91_semantics

* topic: general +0x91 (class) versus +0x8f (TYPE)
* status: **partially determined**
* what **is** known:
  * +0x8f is the INI key TYPE (FUN_0042d1a3).
  * +0x91 is a class used to count city generals (FUN_00405989 counts class 1 into city+0x30 and class 2 into city+0x34) and to filter general lists (FUN_00409892, FUN_0041afab recruitment).
  * FUN_004404344 compares the loyal faction king's +0x91 against 1.
* what is missing: The exact human readable meaning of every +0x91 value.
* evidence: `0x42d1a3.c`, `0x405989.c`, `0x409892.c`

---

## 10. Evidence index

All under `C:\port\sanguo\analysis\ghidra105_all\functions\`.

| file | what it proves |
|---|---|
| `0x42f3c8.c` | MAGIC.INI → WISE table loader; table field layout |
| `0x40a50f.c / 0x40a52f.c / 0x40a550.c / 0x40a571.c / 0x40a593.c / 0x40a5b4.c / 0x40a5d6.c / 0x40a5f7.c / 0x40a619.c / 0x40a63a.c / 0x40a65c.c / 0x40a67d.c` | name / ATTRIB / ACTIVE / LEVEL / EXECUTE / WISELEVEL accessors |
| `0x40a69f.c / 0x40a6ff.c` | WISELEVEL → "(初)/(中)/(高)" display strings |
| `0x4040f3.c` | skill slot table, weighted pick, tier filter, ACTIVE==1 troop requirement |
| `0x406ae7.c` | selected slot → skill id |
| `0x468740.c / 0x4687a0.c` | weighted pickers |
| `0x44d3e0.c` | contest rules keyed on ATTRIB and 智力 |
| `0x44d450.c` | the 67-case effect dispatcher and every message string address |
| `0x43a1c4.c` | battle start: calls the dispatcher once per side; copies general stats into the unit |
| `0x449fcd.c` | the special 後選出陣 (EXECUTE 34) handler |
| `0x404344.c` | 勸降 probability and loyalty bands |
| `0x40918a.c / 0x408752.c / 0x4086d1.c` | 十面埋伏 horse check and horse name |
| `0x42d1a3.c` | general record construction and field offsets |
| `0x42d8f0.c / 0x42d589.c / 0x42db46.c / 0x42d60e.c / 0x42d7b3.c / 0x42e233.c / 0x42deb1.c / 0x42dd7f.c` | city / faction INI loaders: NAME, KING, MAJOR, WISE, MONEY, DEFENSE, POPULATION, POS, FLAGPOS, RATE, FLAGS |
| `0x405080.c / 0x4051eb.c` | city array (64 slots of 0xAA) and the city free list |
| `0x405678.c / 0x40580f.c / 0x405881.c / 0x4054b9.c / 0x405939.c / 0x422cce.c / 0x42df10.c` | city owner / major / adviser setters and the 9-neighbour path graph |
| `0x405540.c / 0x405989.c` | city general counters (+0x30, +0x34) |
| `0x40d751.c / 0x40bfce.c / 0x40c157.c / 0x40c1e4.c / 0x40c47c.c / 0x40caf1.c / 0x40c34d.c / 0x40cbb6.c` | AI faction turn and the per-faction-type AI policy table at DAT_00481070 |
| `0x409c1d.c / 0x405479.c / 0x405499.c / 0x4058b6.c / 0x4265a1.c / 0x4011ae.c / 0x40eab8.c / 0x4134bb.c` | city FLAGS semantics (player cities are the FLAGS&4 cities; FLAGS==2 = undeveloped slot) |
| `0x43031d.c / 0x41ac66.c / 0x412360.c` | game start (the player faction is 劉備), city king assignment, search cost |
| `0x409fb6.c / 0x409fd8.c / 0x40f23c.c / 0x442efa.c` | infantry / cavalry caps and clamping |
| `0x4238af.c / 0x423885.c / 0x423681.c / 0x423020.c / 0x423765.c / 0x4237a6.c / 0x423824.c` | month tick, season events, flag reset, AI faction pass, AI city income |
| `0x41b94a.c / 0x41b699.c / 0x41b127.c / 0x41b613.c / 0x41b184.c / 0x41aefe.c / 0x41aec6.c / 0x41ac66.c` | month-end driver and the internal-affairs timer |
| `0x41afab.c / 0x41af58.c` | per-city monthly update and reserve-soldier purchase |
| `0x41b1bf.c` | per-general monthly update (HP/MP/fatigue/morale/loyalty) |
| `0x402004.c / 0x402711.c / 0x40d751.c / 0x4016ec.c` | AI decision pass and AI faction turn |
| `0x427a84.c / 0x427947.c / 0x406056.c / 0x427b9e.c` | AI population / defence growth and city level |
| `0x426d8c.c / 0x426f2c.c / 0x426c69.c` | 搜索 (search) weighted tables and persuasion |
| `0x427701.c / 0x427893.c / 0x411be4.c / 0x40589e.c / 0x4276c5.c` | city autonomy modes and the map-menu entry |
| `0x405499.c / 0x405479.c / 0x405989.c / 0x409c1d.c / 0x4058b6.c` | city flag helpers (player city, general counts) |
| `0x42f1ad.c / 0x42f2b9.c` | MAGIC (not WISE) ATTRIB / ACTIVE string→bit conversion |
| `0x438e59.c / 0x439329.c / 0x43955a.c / 0x438d84.c` | Smart-Script policy executor (the only other writer of city money) |
| `0x449900.c` | unit+0x10 = 前列 / 後列 rank flag |
| `0x43a0f6.c / 0x429dd8.c / 0x429d95.c` | formation index and formation-name table |
| `0x43e847.c / 0x43e72e.c / 0x43d4cb.c / 0x4103de.c` | consumers of the side+0x84 flags and side+0x70/+0x74/+0x90 values |

Data files

| file | what it provides |
|---|---|
| `C:\port\sanguo\analysis\pak105_data2\MAGIC.INI` | the 67 `[WISE]` rows: SEQUENCE, NAME, Execute, WiseLevel, ATTRIB, Level, ACTIVE |
| `C:\port\sanguo\analysis\pak105_data2\TIMES1.INI` … `TIMES5.INI` | city data: NAME, KING, MONEY, DEFENSE, POPULATION, FLAGS, RATE — used to cross-validate the monthly money formula (240/240 cities match exactly) |
| `C:\port\sanguo\analysis\disasm_system.json` | Smart Script `SYSTEM.SO` disassembly (shows the `EnterPolicy` hook and no monthly-income code) |
