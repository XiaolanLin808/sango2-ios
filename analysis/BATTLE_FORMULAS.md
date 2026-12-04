# Sango 2 (1.05+) — Battle simulation formulas

Source: `C:\port\sango2\三国群英传2 原版修正版1.05+\Sango2.exe`
sha256 `dd50853c0c2878f2c20e4036620aeb7310570eb6c7bcaf5724cfe4b71ac763ec`

Reverse engineered with **REA MCP → Ghidra 12.2** (analysis profile
`cb7a4639…`). Static analysis only — no screen captures, no runtime probing.

Machine-readable twin of this document: **`battle_formulas.json`**
(all tables below are reproduced verbatim in that file).

---

## 1. Random numbers

```csharp
static uint PrngStep();                       // FUN_00450132
static int  Roll(int n) => (int)(PrngStep() % (uint)n);   // FUN_00450117, range [0,n)
```

The game uses a plain 32-bit LCG-like generator. To reproduce a battle exactly
the same generator must be ported verbatim; otherwise only the statistical
distribution matches.

---

## 2. Grid

| property | value | source |
|---|---|---|
| columns | 71 (`x` 0…70 = 0x00…0x46) | `FUN_0043af54` |
| rows | 14 (`y` 0…13 = 0x00…0x0d) | `FUN_0043af54` |
| cell size | 96 × 72 px (`0x60` × `0x48`) | `FUN_0043a51d` |
| cell centre | `px = cx*96 + 48`, `py = cy*72 + 36` | `FUN_0043a4e0` |
| px → cell | `cx = px/96`, `cy = py/72` | `FUN_0043a51d` |
| occupancy | `DAT_004b3ca0`, row stride `0x11c` | `FUN_0043af7a` |

```csharp
static bool InBounds(int x, int y) => x >= 0 && x <= 70 && y >= 0 && y <= 13;
static Unit UnitAt(int x, int y) => InBounds(x, y) ? Grid[y * 71 + x] : null;
```

---

## 3. Core structures

### 3.1 Battle side — player `0x4A8A60`, enemy `0x4B03A0`

| offset | meaning |
|---|---|
| `+0x08 / +0x0C` | current cell x / y |
| `+0x10 / +0x14` | cell x / y when the order was issued |
| `+0x1C` | accumulated movement cost (16.16 fixed point) |
| `+0x2C` | unit flags |
| `+0x34` | action mode (`4` = special state, `0x20` = animation playing) |
| `+0x38` | **士氣 morale** of the commanding general (0…100) |
| `+0x3C` | **疲勞度 fatigue** of the commanding general |
| `+0x40` | pointer to owning side |
| `+0x44` | pointer to opposing side |
| `+0x48` | pointer to commanding general |
| `+0x4C` | **氣力 stamina**, 0…120000 |
| `+0x58 / +0x5C` | total troops alive / copy of it |
| `+0x68` | formation mode (1…4) |
| `+0x70` | **attack value** = hit-chance numerator (scale 300) |
| `+0x74` | general attack bonus (WISE EXECUTE 41…43) |
| `+0x80` | side flags (bit `0x10` disables 必殺) |
| `+0x84` | skill-effect flags (see §7) |
| `+0x88` | recovery / multiplier amount |
| `+0x8C` | recovery accumulator |
| `+0x90` | stamina-gain multiplier tier |
| `+0x94` | current target unit id |

### 3.2 Unit

| offset | meaning |
|---|---|
| `+0x08 / +0x0C` | current cell |
| `+0x10 / +0x14` | cell when ordered |
| `+0x1C` | troop-class bitmap |
| `+0x2C` | flags (below) |
| `+0x34` | action timer (`0` = ready) |
| `+0x38` | attacks remaining / cooldown |
| `+0x40` | owning side |
| `+0x44` | owning general-unit |
| `+0x48` | general record |
| `+0x4C` | battle event callback |

Unit flags:

| mask | meaning |
|---|---|
| `0x0001` | attacking / executing (target cannot defend normally) |
| `0x0004` | counter-attack state — second troop table, grants a 2nd hit roll |
| `0x0800` | immune to 必殺 |
| `0x2000` | cannot be selected as a target |
| `0x4000` | special state — stamina drains, different delay, single-direction targeting |
| `0x8000` | cannot act this turn |
| `0x10000` | ignore movement penalty |
| `0x20000` | dead |

### 3.3 General

| offset | meaning |
|---|---|
| `+0x10 / +0x12` | max / current 步兵 (infantry) |
| `+0x14 / +0x16` | max / current 技力 (skill points) |
| `+0x2E` | level |
| `+0x34` | 武力 (attack) |
| `+0x36` | 智力 (intellect) |
| `+0x38` | 士氣 (morale) |
| `+0x3C` | 疲勞度 (fatigue) |
| `+0x40` | attack rating used for range maths |
| `+0x42 / +0x46` | hard caps for infantry / cavalry counts |
| `+0x44 / +0x48` | 步兵數 / 騎兵數 |
| `+0x54…+0x5B` | 8 **magic spell** ids (`MAGIC.INI` `[MAGIC]` SCRIPT ids) — used by the battle-prep screen (`FUN_00445603`) |
| `+0x5C…+0x63` | 8 **WISE skill** ids (`MAGIC.INI` `[WISE]` SEQUENCE 1…67) |
| `+0x64` | selected WISE slot index (`FUN_004040F3` picks it, `FUN_00406AE7` resolves it) |
| `+0x8B` | troop-class bitmap |
| `+0x8F` | troop type id (1…15) → battle sprite |
| `+0x99 / +0x9B` | sprite ids |
| `+0x91` | general class (1 = 君主, 2 = 太守) |
| `+0x95` | flags, bit 0 = "already acted this month" |
| `+0xC7` | CONSTANCY (堅定度, default 3) |
| `+0xCB` | pointer to the owning faction |
| `+0xD7` | pointer to the assigned city |

---

## 4. Definitions tables

### 4.1 MagicDef — `DAT_004A61A0`, 128 × `0x16`, parsed from `MAGIC.INI` `[MAGIC]`

| offset | field | INI key |
|---|---|---|
| `+0x00` | NAME | `NAME` |
| `+0x04` | TITLE | `TITLE` |
| `+0x08` | MP | `MP` |
| `+0x0A` | POWER | `POWER` (always 100) |
| `+0x0C` | ATTACK | `Attack` |
| `+0x0E` | ATTRIB mask | `Attrib` |
| `+0x10` | ACTIVE mask | `Active` (9 target kinds) |
| `+0x12` | SCRIPT | `Script` |

### 4.2 WiseDef — `DAT_004A61A8`, 128 × `0x18`, parsed from `MAGIC.INI` `[WISE]` (67 entries)

| offset | field | INI key | range |
|---|---|---|---|
| `+0x00` | NAME | `NAME` | |
| `+0x04` | ATTRIB | `ATTRIB` | 0/1 |
| `+0x08` | ACTIVE | `ACTIVE` | 1/2/4/8 |
| `+0x0C` | Level | `Level` | 120…490 |
| `+0x10` | **Execute** | `Execute` | 1…67 |
| `+0x14` | WiseLevel | `WiseLevel` | 0…3 |

`Execute` selects the battle effect (see §7). `WiseLevel` is the skill tier
(0…3), `Level` the general level needed to learn it.

---

## 5. Core battle formulas

### 5.1 Hit chance — `FUN_0043D400`

```csharp
// chance is a numerator over 300 (150 => 50 %)
int chance = attacker.Side.AttackValue;                 // side+0x70

if ((target.Flags & 0x0001) != 0)                      // target is mid-attack
    chance = 150 - (target.Side.General.Attack * 20) / 100;   // 150 - 武力/5

if (target.X != target.OrderedX || target.Y != target.OrderedY)
    chance = (chance * 2) / 3;                         // target moved since ordered

if (Roll(300) < chance) return Hit;

if ((attacker.Flags & 0x0004) != 0)                    // counter-attack state
    if (Roll(300) < (chance * 2) / 3) return Hit;      // 2nd chance at 2/3

return Miss;
```

The flank/ambush variant `FUN_0043D4CB` instead uses
`150 + 武力/2` (or `150 + 智力/3`) and the same 2/3 movement penalty.

### 5.2 Magic damage — `FUN_0043BAE3`

```csharp
void ApplyMagic(Side side, Unit target, int magicId)
{
    if (magicId == 0) return;
    var def = MagicDef[magieIndex(magicId)];

    int troopLoss = def.MP;
    int damage   = (def.Power * 120000) / 100;          // 120000 at Power 100

    if ((side.Flags84 & 0x80) != 0)                      // WISE EXECUTE 61..63
        damage = (damage * side[0x88]) / 100;

    target.General.Troops = Max(0, target.General.Troops - troopLoss);
    side.Stamina          = Max(0, side.Stamina - damage);

    if (def.Script != 0) RunScript(side, def.Script, 0);
}
```

The same function also reduces the defender's **reserve** troops
(`general + 0x16`); the troop pool that the normal attack uses is
`general + 0x12` (current troops) — see §5.2a.

### 5.2a Normal attack damage — `FUN_0043EC54` (recovered)

The damage of a plain attack is computed in the unit event dispatcher
`FUN_0043EF6D` when the **`0x10004` "hit landed"** event arrives
(handler at VA `0x43F376`).

```csharp
int NormalAttackDamage(Sprite defender, Sprite attacker)
{
    if (defender == null || attacker == null) return 0;

    var defenderUnit = defender.Unit;    // sprite + 0x84
    var attackerUnit = attacker.Unit;
    if (defenderUnit == null || attackerUnit == null) return 0;

    // the defender must be a real battle unit
    if ((defenderUnit.Flags & 1) == 0) FatalError(0x54);

    int damage;
    if ((attackerUnit.Flags & 1) != 0) {
        // normal battle unit: roll against the general's STR
        var general = attackerUnit.Side.General;      // side + 0x48
        int atk  = general.Str;                       // general + 0x34 (武力)
        int half = atk / 2;                           // truncating
        damage = (Rand(atk - half) + half) / 10;      // Rand(n) = Rand32() % n
    } else {
        // not a battle unit (world-map army attacking a city)
        int power = attackerUnit.Side.AttackValue;    // side + 0x70
        if ((attackerUnit.Flags & 4) != 0) power = power * 120 / 100;
        damage = (power * 4) / 192;                   // == power / 48
    }
    return damage <= 1 ? 1 : damage;
}

// applied by the same handler:
void ApplyHit(Sprite defender, Sprite attacker)
{
    var general = defender.Unit.Side.General;
    general.Troops = (short)(general.Troops - NormalAttackDamage(defender, attacker));
    if (general.Troops <= 0) {
        general.Troops = 0;
        defender.Callback(defender, 0x10003, attacker);   // death event
    } else {
        SetUnitState(defender, 0x10);                     // hurt animation
    }
}
```

Notes

* `Rand(n)` = `FUN_00450117(n)` = `FUN_00450132() % n`.
* Battle-unit flag bit 0 is set by `FUN_00443498` (player) and
  `FUN_00442EFA` (enemy) while the sides are created; bit 2 gives the 120 %
  bonus used in the non-battle-unit branch.
* The Smart Script side of the same pipeline is `SCRIPT\MAGIC.SO` →
  `Hurt` → native 293 (`ApplyDamage`) → event `0x1000E`, whose handler
  (VA `0x43F41D`) subtracts the stored damage from the very same
  `general + 0x12` pool. See `analysis/SCRIPT_VM.md` §6.

### 5.3 Attack value — `FUN_00443498` (player) / `FUN_00442EFA` (enemy)

```csharp
side[0x70] = 0;
side[0x70] += TroopClassVsTroopClass(attacker.General[0x8B], defender.General[0x8B]); // 13x13
side[0x70] += TerrainVsTroopClass(attacker.General[0x8B], terrainId);                   // 12x13
side[0x70] += ForceVsForce(forceA, forceB);                                            // 11x11
side[0x70] += (commandBonus + 50) / 100;   // commandBonus = battleSetup[0xC] (×100)
side[0x70] += (attacker.General.Morale - 50) / 5;
```

The **WARINFO05** battle panel renders exactly these five numbers:
player column at panel `+0x72`, enemy column at panel `+0x0C`;
rows at `+3`, `+0x13`, `+0x23`, `+0x33` (morale), `+0x44` (troops),
`+0x58` (troops × 150 = total power).

### 5.4 Stamina (氣力) — `FUN_0043E72E`, `FUN_0043E964`, `FUN_0043E847`

```csharp
int gain = Min(general.Attack, general.Intellect);
if ((side.Flags84 & 0x20) != 0)                       // WISE EXECUTE 50..52 / 65..67
    gain = gain * tier switch {
        1 => 130, 2 => 150, 3 => 200,
        -3 =>  50, -2 =>  66, -1 =>  76
    } / 100;

side.Stamina = Min(side.Stamina + gain, 120000);
```

* If the acting unit has flag `0x4000` the stamina **drains** by 50 instead.
* `FUN_0043E847` converts stamina into resources:
  * `side.Flags84 & 0x01` → MP recovery: `side[0x8C] += side[0x88]`, and every
    6000 points restores **1 步兵** (general `+0x12`, capped by `+0x10`).
  * `side.Flags84 & 0x02` → TP recovery: same but restores **1 技力**
    (general `+0x16`, capped by `+0x14`).
* **必殺 (full stamina)** — `FUN_0043B887` returns true when
  `side[0x4C] == 120000` and neither `DAT_004A6660` nor `DAT_004A6664` is 1 and
  neither `side.Flags84 & 0x100` nor `side.Flags80 & 0x10` is set.
  `FUN_004443E01` then: `general[0x14] = 99`, `general[0x12] = min(+1, +0x10)`,
  `general[0x16] = min(+1, +0x14)`, `side.Stamina = min(+1000, 120000)`;
  at full stamina either the built-in skill **700** fires (when the side has
  fewer than 51 troops) or, with probability 1/16, a random magic
  (`Roll(120)`) with a SCRIPT is applied.

### 5.5 Action delay — `FUN_0043B574`

```csharp
unit[0x34] -= 1;
if (unit[0x34] >= 1) return Wait;
unit[0x34] = 0;
if (unit[0x3C] != 0) return enemySide.Callback(enemySide, 0x1000D, 0);
unit[0x34] = 40;                                       // 0x28
if ((unit.Flags & 0x4000) != 0) {
    unit[0x34] = 46;                                   // 0x2E
    unit[0x34] += (enemyRange - ownRange) * 2;         // general+0x40
}
return Ready;
```

### 5.6 Target selection — `FUN_0043BCA7` / `FUN_0043BBE6`

```csharp
unit[0x38] -= 1;                       // attacks remaining
if (unit[0x38] >= 1) return NoTarget;

if ((unit.Flags & 0x4000) == 0) {
    int dir = ((int)(PrngStep() & 1) * 2) - 1;          // -1 or +1
    for (int i = 0; i < 2; i++) {
        int d = ScanAdjacent(unit, dir);
        if (d != 0) return d;
        dir = -dir;
    }
} else {
    int dir = (enemySide[0x2C] == 0) ? 1 : -1;
    int d = ScanAdjacent(unit, dir);
    if (d != 0) return d;
}
```

`ScanAdjacent` walks cells in direction `dir`; a cell is a valid target when it
is in bounds, occupied, not flagged `0x2000`, and belongs to the other side.

### 5.7 Movement penalty — `FUN_0043CD48`

```csharp
if (side[0x34] == 8) return;
RestoreOriginCell(side);
if ((side.Flags30 & 0x10000) == 0 && side[0x10] > 0)
    side[0x1C] -= 0x5000;              // -20480 in 16.16 fixed point
else if (side[0x10] < 0)
    { side[0x10] = 0; side[0x1C] = 0; }
```

### 5.8 Formation placement — `FUN_00442CB6`

```csharp
row = baseRow;                                          // DAT_0048E4D0
col = formationId + (200 - totalTroops) / 25;
switch (side[0x68]) {
    case 1: col += 12; break;
    case 2: col += 12; break;
    case 3: col = formationId; break;
    case 4: col = 34 - col; break;
}
if (isPlayerSide) col = 71 - col;      // player side is mirrored
col = Min(col, 70);
```

### 5.9 Troop sprite selection — `FUN_004428CA`

```csharp
int sprite = (troopTypeId - 1) in 0..14 && index in 0..3
           ? (isEnemy ? 800 : 600) + index + (troopTypeId - 1) * 4
           : 600;
```

---

## 6. Troop-type multiplier tables

All three tables are signed percentages added to the attack value.
They are the "troop type multipliers" of the original game.

### 6.1 Troop class vs troop class — `DAT_0048CD88` (13 × 13)

Row = attacker class, column = defender class. Antisymmetric
(`m[a][b] == -m[b][a]`), range −68…+68.

```
        0    1    2    3    4    5    6    7    8    9   10   11   12
 0 [    0  -42  -58   44  -47   47   21   14  -51  -31   22   -8   10]
 1 [   42    0  -12  -58  -23  -53   60   49   27   66   44  -52   39]
 2 [   58   12    0  -66   22  -64   63   53  -14   68   68  -18  -43]
 3 [  -44   58   66    0   54    8  -56  -36   47  -54   28   32  -29]
 4 [   47   23  -22  -54    0  -48  -26   36   13   65   37  -45   32]
 5 [  -47   53   64   -8   48    0  -55  -39   39  -67  -24   56  -32]
 6 [  -21  -60  -63   56   26   55    0    8   42   16   33  -18    6]
 7 [  -14  -49  -53   36  -36   39   -8    0  -41   17  -62  -10   30]
 8 [   51  -27   14  -47  -13  -39  -42   41    0   64   41  -28   36]
 9 [   31  -66  -68   54  -65   67  -16  -17  -64    0   21    8   26]
10 [  -22  -44  -68  -28  -37   24  -33   62  -41  -21    0  -24   56]
11 [    8   52   18  -32   45  -56   18   10   28   -8   24    0   12]
12 [  -10  -39   43   29  -32   32   -6  -30  -36  -26  -56  -12    0]
```

### 6.2 Terrain vs troop class — `DAT_0048D030` (12 × 13)

Row = terrain id (`SANGO.INI` `[TERRAIN]` `Sequence` = 0…11),
column = troop class.

```
 0 [   0   0   0  10   0   0   0  -8   0  -5   0   0   0]
 1 [   0   0   0  10   0   0   0  -8   0  -5   0   0   0]
 2 [   0   0   0  10   0   0   0  -8   0  -5   0   0   0]
 3 [   0  -2  -5  25  -5  15   5 -24  -5   0   0  10   6]
 4 [   2  15  13   4   9   6  -6  12  13  -5   6   3   5]
 5 [   3  13  12   5  10   6  -9   7  12  -4   5   3   5]
 6 [   7  -8  -3 -15  -5 -11   4  12  -6  13   7  -5 -11]
 7 [   5  -4  -3 -25 -10 -12   4  10  -9  11  14 -10 -13]
 8 [ -14  -7  -6 -21  11 -11 -18  14   6  24 -10  -8  12]
 9 [  -8  -6  -7  -5 -10  -5  12 -15 -10 -25 -14  -5 -12]
10 [   3   0   0  10   0   7   4   0   0   0   2   5   7]
11 [   0   0   0  12   0   5   2  -9   0  -9  -9   7   0]
```

### 6.3 Force vs force — `DAT_0048D2A0` (11 × 11)

Row = force id A, column = force id B.

```
 0 [   0   7 -18  19  13  -6  23 -23 -15   7  25]
 1 [  -7   0 -12  22  21   6  12 -24 -18  -6  25]
 2 [  18  12   0 -19 -11  25 -25  -7   6   8  25]
 3 [ -19 -22  19   0  -5 -11   3  15  20  -5  25]
 4 [ -13 -21  11   5   0 -18  -6  24  19  -5  25]
 5 [   6  -6 -25  11  18   0  23 -10 -17   6  25]
 6 [ -23 -12  25  -3   6 -23   0  14  15  -6  25]
 7 [  23  24   7 -15 -24  10 -14   0 -12   7  25]
 8 [  15  18  -6 -20 -19  17 -15  12   0  -6  25]
 9 [  -7   6  -8   5   5  -6   6  -7   6   0  25]
10 [ -25 -25 -25 -25 -25 -25 -25 -25 -25 -25   0]
```

### 6.4 Formation table — `DAT_00485DB2` (33 × `0xC`)

First short of each row is the formation id consumed by §5.8.
Full 33 × 6 short matrix is in `battle_formulas.json`
(`tables.formation_table.values`).

### 6.5 Troop class records — `DAT_004862B8` (13 × `0x38`)

| offset | accessor | meaning |
|---|---|---|
| `+0x04` | `FUN_004066AD(bmp,0)` | infantry count |
| `+0x08` | `FUN_004066AD(bmp,1)` | cavalry count |
| `+0x10` | `FUN_00406499(bmp,0)` | infantry template id |
| `+0x14` | `FUN_00406499(bmp,1)` / `FUN_00406501(bmp,0)` | cavalry template id |
| `+0x18` | `FUN_00406569(bmp,0)` | stat A |
| `+0x22` | `FUN_00406569(bmp,1)` | stat A (2nd variant) |
| `+0x20` | `FUN_00406717(bmp,0,0)` | attacks per turn |
| `+0x24` | `FUN_00406717(bmp,0,1)` | attacks per turn (critical) |
| `+0x28` | `FUN_00406717(bmp,1,0)` | attacks per turn (counter) |
| `+0x2C` | `FUN_00406717(bmp,1,1)` | attacks per turn (counter + critical) |

Full 13-record matrix is in `battle_formulas.json`.

---

## 7. WISE `Execute` effect table (67 effects)

Dispatcher: `FUN_0044D450`. Switch key = `WiseDef[0x10]` − 1.
`ownSide` = acting side, `enemySide` = opposing side.

| id | text | effect |
|---|---|---|
| 1 | 敵方士氣下降%d點 | `enemyGen[0x38] -= 15` (min 0) |
| 2 | 敵方士氣下降%d點 | `enemyGen[0x38] -= 25` |
| 3 | 敵方士氣下降%d點 | `enemyGen[0x38] -= 40` |
| 4 | 我方士氣上昇%d點 | `ownGen[0x38] += 15` (max 100) |
| 5 | 我方士氣上昇%d點 | `ownGen[0x38] += 25` |
| 6 | 我方士氣上昇%d點 | `ownGen[0x38] += 40` |
| 7 | 敵方陣型潰散 | replace the enemy formation id |
| 8 | 我方使用太公陣型 | apply formation 0x200; `param[0x10] = 0` |
| 9–11 | 敵將疲勞度增加 | `param[0x34] |= 0x1000`; `param[0x38] += 1/2/3` |
| 12–14 | 我方疲勞度減少 | `param[0x34] |= 0x1000`; `param[0x38] -= 1/2/3` |
| 15–17 | 武將體力增加%d點 | `Δ = ownGen[0x10] * 20/35/50 %`; `ownGen[0x10] += Δ`; `ownGen[0x12] += Δ` |
| 18–20 | 武將技力增加%d點 | `Δ = ownGen[0x14] * 25/40/60 %`; `ownGen[0x14] += Δ`; `ownGen[0x16] += Δ` |
| 21–23 | 我方士兵攻擊力上昇%d | `ownSide[0x70] += 10/20/30` |
| 24–26 | 我方士兵防禦力上昇%d | `enemySide[0x70] -= 10/20/30` *(upstream label mismatch)* |
| 27–29 | 敵方攻擊力降%2d 禦力降%d | `ownSide[0x70] += 5/10/15`; `enemySide[0x70] -= 5/10/15` |
| 30–32 | 敵將忠誠度降低%d | `enemyGen[0x3C] -= 8/15/25` (min 0) |
| 33 | 說服敵將投靠我方 / 策略失敗!! | 1/3 roll + level checks → `enemySide[0x84] |= 0x400` |
| 34 | 成功 | message only |
| 35–37 | 武將體力自動恢復 | `ownSide[0x84] |= 1`; `ownSide[0x88] = 40/60/80`; `ownSide[0x8C] = 0` |
| 38–40 | 武將技力自動恢復 | `ownSide[0x84] |= 2`; `ownSide[0x88] = 30/50/70` |
| 41–43 | 武將攻擊力上昇%d | `ownSide[0x84] |= 0x200`; `ownSide[0x74] = 10/15/20` |
| 44 | 敵方無法退兵 / 敵將騎%s，破解我方埋伏。 | `enemySide[0x84] |= 4` |
| 45 | 武將可以後退 | `ownSide[0x84] |= 8` |
| 46 | 士兵可以保護主將 | `ownSide[0x84] |= 0x10` |
| 47 | 我方包圍敵方 | `ownSide[0x68] = 3`; `enemySide[0x68] = 2`; `param[0x10] = 2` |
| 48 | 我方偷襲敵方成功 | `enemySide[0x68] = 4` |
| 49 | 我方逼近敵方成功 | `ownSide[0x68] = 1` |
| 50–52 | 武將集氣增快%d%% | `ownSide[0x84] |= 0x20`; `ownSide[0x90] += 1/2/3` |
| 53–55 | 經驗值增加%d%% | `param[0x34] |= 0x2000`; `param[0x3C] = 30/50/100` |
| 56 | 武將可以隨時撤退 | `ownSide[0x84] |= 0x40` |
| 57 | 化解敵方軍師策略 | message only |
| 58–60 | 敵方士兵逃走%d人 | `enemyGen[0x44/0x48] -= 10/15/25 %` |
| 61–63 | 施武將技所需氣力減少 | `ownSide[0x84] |= 0x80`; `ownSide[0x88] = 66/50/25` |
| 64 | 敵將無法使用武將技 / 策略失敗!! | 1/3 roll → `enemySide[0x84] |= 0x100` |
| 65–67 | 敵將集氣減慢%d%% | `enemySide[0x84] |= 0x20`; `enemySide[0x90] -= 1/2/3` |

Fallback text (unknown Execute): `DAT_00491BB8` = 策略失敗!!

### Side skill flags (`side[0x84]`)

| mask | meaning |
|---|---|
| `0x01` | MP auto recovery (rate `side[0x88]`) |
| `0x02` | TP auto recovery (rate `side[0x88]`) |
| `0x04` | enemy cannot retreat |
| `0x08` | general may retreat |
| `0x10` | soldiers protect the commander |
| `0x20` | stamina gain multiplier active (tier `side[0x90]`) |
| `0x40` | general may withdraw at any time |
| `0x80` | damage multiplier active (value `side[0x88]`) |
| `0x100` | enemy general cannot use WISE skills |
| `0x200` | general attack bonus (`side[0x74]`) |
| `0x400` | enemy general won over |

---

## 8. Event / round flow

Message dispatcher `FUN_0043DDC8`:

| code | meaning |
|---|---|
| `0x10000` | attack — ±1 on the attack-direction flag |
| `0x10001` | walk |
| `0x10002` | wait |
| `0x10003` | death / action finished → `FUN_00421E1B(state, 0x20)` |
| `0x10004` | hit landed |
| `0x10007` | attack resolved (bit 0 = hit) |
| `0x1000A` | miss |
| `0x1000C` | counter request |
| `0x1000D` | enemy asks for the action delay |

Hit wrappers:

* `FUN_0043D686` — target at `unit[0x08]+delta, unit[0x0C]`, emits `0x10004`/`0x1000A`
* `FUN_0043D862` — straight hit roll through `FUN_0043D400`
* `FUN_0043D9C0` — hit roll without emitting an event
* `FUN_0043D76C` — flank/ambush hit through `FUN_0043D4CB`

Round tick `FUN_0043D125`: decrement timers → pick target → roll hit →
emit `0x10007` → advance the order. `FUN_0043E964` is the post-hit variant
that also drains stamina for `0x4000` units.

---

## 9. Palette (DirectDraw RGB555, red in the low 5 bits)

| value | RGB | use |
|---|---|---|
| `0xFFFF` | 255,255,255 | normal text |
| `0x8410` | 128,64,16 | text shadow / borders |
| `0xF904` | 32,64,240 | selected text |
| `0x8082` | 16,32,128 | selected text shadow |
| `0x2104` | 64,32,8 | second-level shadow |

---

## 10. Open items

1. The **normal attack damage** has been recovered (§5.2a) and the Smart
   Script VM that carries the magic side of the pipeline is documented in
   `SCRIPT_VM.md`; the remaining gap is the exact x87 rounding of the float
   opcodes.
2. `general[0x54…0x5B]` hold the 8 **magic spell** ids and
   `general[0x5C…0x63]` the 8 **WISE skill** ids (both verified:
   `FUN_00445603` and `FUN_004040F3`/`FUN_00406AE7`).
   `FUN_004429AC` reads bytes `+0x55/+0x56/+0x57` of the same record as a
   troop weapon class; its only caller discards the result, so the risk
   is low.
3. The 13 troop classes (`DAT_004862B8`) and the 11 force ids are not yet
   mapped to the Chinese troop names used in the scenario files
   (刀 弓 飛 籐 …).
4. `DAT_0048E4D0` (base formation row) and the meaning of the `side[0x68]`
   formation modes need one more pass through the battle-prep screen code.
