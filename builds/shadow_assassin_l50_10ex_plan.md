# Level 50 Shadow Assassin — Campaign Viper Strike Poison Daggers

**Character:** existing Level 50 Shadow Assassin (campaign revision, not a new class)  
**League:** Conquerors of Wraeclast  
**Realm:** International default  
**Budget:** exactly **10 Exalted Orbs**  
**Price checked:** 2027-01-01T06:44:00Z  
**Simulator:** `pob2` 0.28.1 / game patch 1.0.0 / TreeData 1_0

## 1. What was fixed

This version replaces the problematic equipment rather than creating another character. The new set has:

- **No attribute or requirement warnings** in PoB2.
- **Every item required at level 45 or lower**, so all ten slots are usable by a Level 50 character.
- Physical-damage dagger choices instead of relying on inappropriate gear bases.
- **Plaguefinger** retained so physical *and* elemental hit damage contributes to poison magnitude.
- Seller/account name and indexed timestamp for every purchased item, with listing age calculated at the price-check time.
- One legal campaign-found amulet, keeping the total at exactly **10 ex**.

## 2. Gear, requirements and item sources

| Slot | Item | Cost | Required level | Seller / listing age at 2027-01-01T06:44:00Z |
| --- | --- | --- | --- | --- |
| Weapon 1 | **Demon Slicer**, Bloodletting Dagger | 1 ex | 39 | `mininoobkilla#8103` · listed 1d 3h ago · indexed 2026-12-31T03:08:49Z |
| Weapon 2 | **Maelström Razor**, Moon Dagger | 1 ex | 20 | `circadian24-7#6679` · listed 5m ago · indexed 2027-01-01T06:38:11Z |
| Helmet | **Eagle Crown**, Veiled Mask | 1 ex | 28 | `erykk605#9510` · listed 5d 9h ago · indexed 2026-12-26T21:12:45Z |
| Body Armour | **Chimeric Sanctuary**, Pathfinder Coat | 1 ex | 11 | `spiritweaver#2563` · listed 14d 11h ago · indexed 2026-12-17T19:06:40Z |
| Gloves | **Plaguefinger**, Gauze Wraps | 2 ex | 4 | `oreo#6637` · listed 3m ago · indexed 2027-01-01T06:40:18Z |
| Boots | **Anarchy March**, Steelpoint Shoes | 1 ex | 45 | `semivivus8#5703` · listed 3h 44m ago · indexed 2027-01-01T02:59:18Z |
| Ring 1 | **Icefang Orbit**, Iron Ring | 1 ex | 1 | `spacebear_97#3343` · listed 5h 20m ago · indexed 2027-01-01T01:23:09Z |
| Ring 2 | **Vortex Twirl**, Gold Ring | 1 ex | 40 | `gizmo161#1162` · listed 1d 18h ago · indexed 2026-12-30T12:22:01Z |
| Amulet | **Gale Charm**, Jade Amulet | **0 ex, campaign-found** | 8 | No seller or trade listing |
| Belt | **Rage Snare**, Ornate Belt | 1 ex | 31 | `iqbalmasmin#4436` · listed 2h 8m ago · indexed 2027-01-01T04:35:29Z |
| **Total** | | **10 ex** | **Max 45** | |

Trade listings are Instant Buyout (`securable`) results. Seller names are the Trade2 `accountKey` values exposed by the API. Listing ages are relative to the price-check timestamp; re-check live availability before buying.

### Weapon and key item rolls

**Demon Slicer**
- Physical Damage: **21-54** (base 13-34, 58% increased)
- Attacks per Second: **1.70** (base 1.701)
- Critical Hit Chance: **15.00%**
- Accuracy Rating: **+141**
- Approximate physical hit DPS: **64**
- Requires Level 39, 46 Dexterity, 33 Intelligence

**Maelström Razor**
- Physical Damage: **15-32** (base 9-20, 62% increased)
- Added Fire Damage: **6-8**
- Added Cold Damage: **4-9**
- Attacks per Second: **1.80** (base 1.799)
- Critical Hit Chance: **15.00%**
- Critical Damage Bonus: **+11%**
- **+1 to Level of all Melee Skills**
- Approximate physical hit DPS: **42**
- Requires Level 20, 25 Dexterity, 19 Intelligence

**Other key stats**
- Eagle Crown: **119 Evasion / 43 Energy Shield**
- Chimeric Sanctuary: **124 Evasion**, plus deflection equal to 15% of Evasion Rating
- Plaguefinger: **12 Evasion / 8 Energy Shield**, +5% attack speed, 24% chance to poison, +40 Mana rune, Bonded +20 Life and +20 Mana
- Anarchy March: **148 Evasion / 46 Energy Shield**, +25% movement speed
- Icefang Orbit: **7-15 Physical Damage to Attacks**, +25 Dexterity, +33% poison magnitude
- Vortex Twirl: +134 Accuracy, +19 Intelligence
- Gale Charm: +15 Dexterity implicit, +25 Intelligence, +50 Life, +30% Fire and +30% Lightning Resistance
- Rage Snare: **2 Charm Slots**, 12% reduced Charm Charges used, +154 Life

## 3. Allocated skills, gems and skill order

PoE2 gives **9 skill gem slots** by default. This build fills all 9 slots and uses the free weapon default Dagger Stab: **10 active skills + 17 support gems across 10 groups**.

| Active skill | Lv | Supports allocated | Role |
| --- | --- | --- | --- |
| **Viper Strike** | 12 | Deadly Poison II, Swift Affliction II, Escalating Poison | Main poison attack; Ambush triggers Virulent Burst |
| **Shroud** | 4 | Magnified Area I, Conceal | Enters Stealth and enables Ambush; kept low level for Mana cost |
| **Blade of Night** | 12 | Rapid Attacks I, Momentum | Ambush clear; applies Engulfed in Darkness |
| **Shadow Extraction** | 12 | Rapid Attacks I, Close Combat I | Consumes Engulfed in Darkness; creates Shades and backstabs |
| **Ethereal Knives** | 12 | Longshot I, Ricochet I | Ranged Spectral Impale from Stealth; alternative to Shrapnel Trap |
| **Shrapnel Trap** | 12 | Brutality I, Rearm I | Stacks Impale from Stealth |
| **Freezing Trap** | 12 | Ice Bite I | Consumes Impales for ice bursts and Freeze |
| **Whispers of the Damned** | 12 | Magnified Area I | Warcry empower opener; does not break Stealth |
| **Shadow Assault** | 12 | Crescendo II, Close Combat I | Ambush burst; Crescendo II repeats final strike; Shades repeat dash |
| **Dagger Stab** | 12 | none | Free weapon default attack; optional filler/trap trigger |

Support gems are campaign/uncut-gem drops and are not counted in the 10 ex gear budget. The saved build has no attribute/requirement warnings across all 9 slotted skills.

### Clear skill order
1. **Shroud** Lv 4 — enter Stealth and position; an Ambush kill resets Shroud.
2. **Blade of Night** Lv 12 — Ambush from Stealth into the pack; sweeps enemies and applies Engulfed in Darkness.
3. **Shadow Extraction** Lv 12 — use on survivors to consume Engulfed in Darkness and create Shades that finish the target.
4. **Dagger Stab** Lv 12 — optional filler to finish stragglers or trigger traps; repeat from Shroud when ready.

### Single-target skill order
1. **Whispers of the Damned** Lv 12 — cast before the burst to empower subsequent attacks with extra Chaos damage.
2. **Shroud** Lv 4 — enter Stealth; traps placed in Stealth do not break it.
3. **Shrapnel Trap** Lv 12 — throw 1-4 times from Stealth to stack Impales.
4. **Ethereal Knives** Lv 12 — alternative to Shrapnel Trap: throw 1-2 times from Stealth for Spectral Impales without breaking Stealth.
5. **Freezing Trap** Lv 12 — use 1-2 times to consume Impales and create ice bursts/Freeze.
6. **Viper Strike** Lv 12 — Ambush from Stealth; triggers Virulent Burst and detonates the trap setup.
7. **Shadow Assault** Lv 12 — Ambush in; Crescendo II repeats the final strike and Shades repeat the dash.
8. **Blade of Night** Lv 12 — one hit to apply Engulfed in Darkness.
9. **Shadow Extraction** Lv 12 — use 1-3 times on the boss; repeat from Shroud when it comes off cooldown.

**Shroud** is the allocated Stealth skill; **Ambush** is the attack-from-Stealth mechanic that Shroud enables. **Ethereal Knives** is an alternative to **Shrapnel Trap**, not required in the same loop.

## 4. Ascendancy (4 points at level 50)

At level 50 the expectation is **two Ascension Trials = 4 Ascendancy points**.

| Points | Path | Choice |
| --- | --- | --- |
| 2 | `#42596 Poison Damage` → `#22050` | **Lethal Venom** — poisons deal damage 30% faster; 50% chance to re-inflict as 16s Necrotic Poison on expiry |
| 2 | `#49159 Crit vs Unique` → `#12799` | **Reaper's Touch** — 15% more damage vs Rare/Unique; gains Reaper's Touch stacks from slain Rare/Unique enemies |

**Next 4 points (third trial):** `#25344 Reduced Enemy Detection Range` → `#11312 Into the Shadows` → `#40007 Movement Speed while Stealthed` → `#63282 Dark Fortune`.

## 5. Passive tree

**71 shared points + 4 Ascendancy points**, with 2 spare passive points for levels 51/52.

Key notables taken:
- **Low Tolerance** — 60% increased poison magnitude vs unpoisoned targets
- **Leeching Toxins** — 30% increased poison magnitude + life recovery on killing poisoned enemies
- **Crippling Toxins** — 25% increased poison magnitude + maim utility
- **Building Toxins** — +1 poison stack
- **Blighted Blade** — 50% chance to Wither on Ambushing Dagger hits
- **Assassinate** — crit chance vs low life / crit damage bonus
- **From the Shadows** — ambush damage / evasion / stealth movement
- **Nimble Hands**, **Shadewalk**, **Adrenaline Rush** — skill/attack speed, movement, attributes
- **Reaping** — life recovery on kill / opening blow

Visual tree: `builds/shadow_assassin_l50_10ex_tree_en.svg`.

## 6. `pob2` baseline simulation

Saved snapshot has **no attribute deficits** (`warnings: []`), **71/73 passive points**, **4/8 Ascendancy points**, and **all items required at level 45 or lower**.

| Metric | Baseline value |
| --- | --- |
| **Full DPS** | **1,506** |
| Total DoT DPS | 1,452 |
| Combined hit DPS | 14.1 |
| Total hit DPS | 51.0 |
| Crit chance | 13.5% (crit multi 3.055x) |
| Hit chance | 90.0% |
| Attack/cast rate | 1.81/s |
| **Total EHP** | **1,333** |
| Life / ES / Mana | 1,112 / 107 / 423 |
| Evasion / Deflect | 490 (5% evade) / 73.5 (1% deflect) |
| Life regen | 0/s |
| Mana regen | 22.8/s |
| Fire / Cold / Lightning / Chaos Res | 14 / 31 / 1 / 0 |
| Str / Dex / Int | 7 / 69 / 65 |
| Raw max hit | 1,219 Physical / 1,219 Elemental / 1,166 Chaos |

Notes:
- PoB2 applies the **endgame -60% resistance penalty** even at level 50; it also warns to calibrate `resistancePenalty` for the current campaign act. Raise **Fire and Lightning** resistance before maps.
- Total EHP includes small evade/deflect weighting; raw max hit is **1,219 Physical / 1,219 Elemental**.
- Mana is sustainable at +0 gem level; Viper Strike hits the OOM redline at +2 gem level (max sustainable delta +1).
- Campaign Spirit (+100 total) is not allocated in this baseline; no persistent Spirit buffs are enabled.

## 7. Red-Text Gate

`pob2` reports `redTextGate.required = true`, `gateKey = ad1308b83ef9`, state **BLOCKED**. Per the PoB2 workflow, no downstream optimization (`what-if`, `tree plan`, `trade recommend`, `skills supports`, `fix-gaps`) was run without confirmation.

**Core suspects (not counted in the PoB2 panel):**
1. **Assassin: Lethal Venom** — non-Necrotic Poison limit; 50% chance to re-inflict as 16s Necrotic Poison on expiry (DPS/mechanics uncertain).
2. **Assassin: Reaper's Touch** — "Gain 1 Reaper's Touch per Power of slain Rare or Unique Enemies" (panel likely understated; native config hint `conditionEnemyRareOrUnique` exists).

**Other impactful unparsed lines (8 total):** Assassinate low-life crit and mana-on-crit-kill, Blighted Blade Wither on ambush, Crippling Toxins maim, From the Shadows ambush damage, Leeching Toxins life recovery, Demon Slicer Corrupted Blood on Ambushing Hits, and Maelström Razor's Lunaris Boosted Ambushing Strikes.

Please confirm these mechanics and protected slots before requesting optimization with `--red-text-ack ad1308b83ef9`.

## 8. Output files written to workspace

All files are in `/workspace/builds/`:

| File | Purpose |
| --- | --- |
| `shadow_assassin_l50_10ex_plan.md` | This written build plan |
| `shadow_assassin_l50_10ex_tree_en.svg` | English passive/ascendancy overview visual |
| `shadow_assassin_l50_10ex.build` | In-game `.build` planner export |
| `shadow_assassin_l50_10ex.xml` | PoB2 XML source |
| `shadow_assassin_l50_10ex_code.txt` | PoB2 share code |
| `shadow_assassin_l50_10ex_gear.html` | Visual gear page with item art, stats, sources, sellers and listing ages |
| `shadow_assassin_l50_10ex_character_sheet.html` | Visual character sheet with allocated skills and iconized skill order |
| `shadow_assassin_l50_10ex_summary.json` | Full machine-readable baseline stats |
| `shadow_assassin_l50_10ex_meta.json` | Structured build metadata and item source/listing data |
