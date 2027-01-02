# PoE2 Build Workspace — Tooling Notes and Lessons Learned

This workspace contains a Level 50 Shadow Assassin build and a small HTML report generator. These notes record the practical lessons learned while using the local PoE2 tools, so future build work does not repeat the same mistakes.

## 1. Useful entry points

```bash
source /workspace/env.sh

# Live economy, via the local poe2brain CLI (run from its repo)
cd /workspace/poe2brain
uv run --offline poe2brain econ price "Divine Orb" --json
uv run --offline poe2brain econ rates --json

# Build inspection and simulation
cd /workspace
pob2 load @builds/shadow_assassin_l50_10ex.xml --intake
pob2 items --full --json
pob2 summary --json
pob2 diagnose

# Regenerate the HTML pages
python3 tools/generate_build_pages.py \
  --xml builds/shadow_assassin_l50_10ex.xml \
  --summary builds/shadow_assassin_l50_10ex_summary.json \
  --meta builds/shadow_assassin_l50_10ex_meta.json \
  --out-dir builds
```

`uv run --offline` affects dependency resolution for `uv`; it does **not** make the economy data offline. The `econ` commands can still query live market APIs.

## 2. Live market data: check freshness every time

- `poe2brain econ price` returns `fetched_at`, `data_age_seconds`, `ttl_seconds`, and `stale`. Check these fields rather than assuming a quote is current.
- The default league is **Conquerors of Wraeclast** (softcore), configured as a constant, not dynamically discovered. `econ rates` also returns the live league list with `is_current` flags.
- Override with `POE2BRAIN_LEAGUE` or `--league`, including for HC or Standard.
- Prices and listing availability change frequently. Re-run live queries instead of treating saved quotes as current market state.
- `wiki meta` is useful for broad ladder shares, but local `ninja search` can have a tiny indexed build corpus. Do not present a small sample as a reliable ladder meta ranking.
- A realm-unset notice is not a failed price lookup. It means the tool has not been told whether to use `cn` or `international`; specify the realm when it matters.

## 3. Trade2 search: what is actually in the response

`pob2 trade search` is locked to Instant Buyout (`securable`) and can run as guest L1.

Useful listing fields:

- `accountKey`: seller/account name exposed by the API
- `indexed`: when the listing was indexed, in UTC
- `priceAmount` and `priceCurrency`
- `baseType`, `rarity`, `ilvl`, `mods`
- `id`: listing identifier
- `goldFee`: separate trade fee, not part of the Exalted Orb item price

Listing age should be calculated from `indexed` at the time of the price check. It is not supplied precomputed by the API. Self-found items have no seller or listing timestamp, so mark them explicitly as campaign/self-found rather than inventing a source.

Some human stat phrases are ambiguous. Use exact IDs when necessary, for example:

- Movement Speed: `explicit.stat_2250533757`
- Maximum Life: `explicit.stat_3299347043`
- Increased Physical Damage: `explicit.stat_1509134228`
- Attack Speed: `explicit.stat_681332047`

Examples:

```bash
pob2 trade search --type "Bloodletting Dagger" \
  --stat "increased Physical Damage>=40" \
  --budget 1 --currency exalted --top 8 --json

pob2 trade search --type "Steelpoint Shoes" \
  --stat-filter "explicit.stat_2250533757>=20" \
  --stat "maximum Life>=40" \
  --budget 1 --currency exalted --top 8 --json
```

A search returning zero results does not mean the base is unavailable. Relax one stat threshold before declaring it unavailable.

## 4. Item level is not the same as required level

This was the biggest source of unusable gear.

- **Item level (`iLvl`)** controls the affix pool and can be much higher than 50.
- **Required level** comes from the item/base requirement and can be much lower than `iLvl`.
- A high-`iLvl` item can therefore be usable at level 50, but it should be proven from the item data rather than assumed from its listing.
- Attribute requirements are separate: Dexterity/Intelligence/Strength requirements on the base and gems must also be met.

Use both checks:

```bash
pob2 items --full --json   # raw LevelReq and defensive base values
pob2 summary --json        # warnings and attrDeficits
```

A clean summary should have `warnings: []` and no `attrDeficits`. Also inspect weapons directly for physical damage, attack speed, crit chance, and added damage rather than judging them only by price or base name.

`pob2 item inspect` is useful for affix tiers and legality, while `pob2 items --full` is better for the raw engine-normalized item text and required level.

## 5. Skill slots and granted skills are different

The default is **9 skill gem slots**, not 10. Additional active skills can come from:

- the weapon default attack (for example, Dagger Stab or Bow Shot)
- item-granted skills (for example, Quatl's Molt granting Serpent Bearer)
- ascendancy/passive grants
- extra-slot sources such as Unset Rings

These granted skills do not consume the normal 9 slots. Count them separately in reports.

Support-gem colour and attribute budgets matter. Adding red supports to a Dex/Int build can create Strength deficits. Match support colours to the character's attributes and re-run the summary after every support change.

Ambush is a mechanic, not a gem. If the report mentions Ambush, allocate a Stealth enabler such as **Shroud** and explain the relationship.

## 6. Red-text gate is a real stop condition

`pob2 diagnose` can report `redTextGate.required = true` with a `gateKey`.

When that happens:

- Report the baseline and the core suspects.
- Do **not** run downstream optimization such as `what-if`, `tree plan`, `trade recommend`, `skills supports`, `instill rank`, `rune rank`, or `fix-gaps` without user confirmation.
- Do not self-acknowledge with `--red-text-ack` or invent custom modifiers to hide the uncertainty.
- After confirmation, protect the relevant items/passives and use the gate key from that exact build.

The gate list can change when equipment changes. Re-read it instead of reusing an earlier gate key or red-text list.

## 7. Passive tree and export workflow

Useful offline commands:

```bash
pob2 data tree --class Assassin -q "Poison" -q "Dagger"
pob2 tree route --class Shadow --ascendancy Assassin \
  --shared 42596,22050,49159,12799 --xml-snippet
pob2 tree view --last --svg builds/tree.svg
```

- `tree route` computes paths and point costs. `--validate` uses exact-set semantics and can drop disconnected targets.
- `tree view --last` needs a scene created by `tree route` or another supported tree command.
- Shared starts can represent multiple classes, so confirm class and ascendancy from the build, not only from a node label.
- Export the build separately from reports:

```bash
pob2 export --format build --out builds/shadow_assassin_l50_10ex.build
pob2 export --format code --out builds/shadow_assassin_l50_10ex_code.txt
```

Do not use `--json --out` for a `.build` file: that writes the CLI envelope rather than raw game-build JSON.

## 8. HTML generation: metadata must match the build

The generator is `tools/generate_build_pages.py`. It consumes:

1. PoB2 XML for equipped items and slots
2. `pob2 summary --json` for computed stats
3. A metadata JSON for item sources, icons, allocated groups, and rotations

Keep these in sync after every gear or gem edit. In particular:

- Replace removed items and skills in metadata, not just in XML.
- Include item-granted skills in the allocated roster when present, and remove them when the granting item is removed.
- Recalculate listing ages instead of leaving old ages in the source notes.
- Download item and skill icons locally. Relative paths such as `item_icons/...` and `skill_icons/...` are resolved from `builds/`.
- Regenerate XML exports, summary JSON, metadata, plan, and HTML pages together.

The current gear panel uses the in-game-style five-column paper-doll layout. Clicking a slot pins item details; hover tooltips are intentionally disabled.

## 9. Browser checks caught issues text checks missed

HTML inspection alone did not prove that the pages worked. Browser checks found:

- stale mobile CSS overriding the equipment grid
- wide tables overflowing on narrow screens
- SVG text spilling outside panels
- hover behavior changing details unexpectedly
- missing or not-yet-loaded lazy images

Useful checks:

- `document.body.scrollWidth` versus viewport width
- equipment-slot bounding boxes and overlap checks
- clicking each slot and checking the details panel
- checking `naturalWidth > 0` for every image after scrolling through the page
- JavaScript syntax with `node --check`

For this environment, `playwright-core` under Node was easier to run than Python Playwright. Chromium was installed with `apt`. Lazy-loaded images can appear broken at first and only become valid after scrolling them into view.

## 10. Search and tool-failure lessons

- Prefer the local PoE2 tools for prices, item data, builds, and simulation. Use web search for UI/layout references or when the local tools cannot answer the question.
- Search services can fail or return `401`/`502`. Do not claim an alternative provider such as Exa is available until it is actually enabled in the environment.
- Live API results should be treated as untrusted input: preserve seller/account strings exactly as returned and never echo cookies or session IDs.
- English output is not guaranteed just because a build is English. Some CLI warnings and JSON `*Zh` fields remain Chinese under the default locale. Set `pob2 lang en` when needed and sanitize generated reports rather than leaving mixed-language output.

## Current build artifacts

The active Shadow Assassin files live under `/workspace/builds/`:

- `shadow_assassin_l50_10ex_plan.md` — written plan and item sources
- `shadow_assassin_l50_10ex_gear.html` — visual equipment page with seller and listing-age details
- `shadow_assassin_l50_10ex_character_sheet.html` — character stats, allocated skills, and iconized clear/single-target orders
- `shadow_assassin_l50_10ex_tree_en.svg` — English tree overview
- `shadow_assassin_l50_10ex.xml` — PoB2 XML
- `shadow_assassin_l50_10ex.build` — in-game build JSON
- `shadow_assassin_l50_10ex_code.txt` — PoB2 share code
- `shadow_assassin_l50_10ex_summary.json` — simulator summary
- `shadow_assassin_l50_10ex_meta.json` — build/report metadata

## 11. Rebuild on another machine

Tracked here: build sources/outputs (`builds/`), docs, `env.sh`, `tools/generate_build_pages.py`, and the local `pob4agents` trade-search patch (`tools/patches/`). Ignored/rebuildable: `.local/` binaries, `.pi-dev/`, caches, agent skill copies, and the `pob4agents`/`poe2brain` clones.

Prereqs: `git`, Node >= 26, `pnpm` (or corepack/npx), `uv`, `python3`. Then:

```bash
bash /workspace/tools/bootstrap.sh   # clone pinned repos, apply patch, build pob2, seed engine, install skills, uv sync
source /workspace/env.sh
```

The script is idempotent for fresh clones; existing patched checkouts are left in place. Regenerate HTML pages with the `tools/generate_build_pages.py` command in section 1.
