# Project Agent Guide

## Player profile

- Plays on the **international** realm (NA/EU servers), not 国服 (cn). Default all realm-dependent queries to `international` (already set via `poe2 init international`).
- Speaks **English** — reply in English; no need to mirror Chinese realm/UI terms unless quoting the CN client.
- League context: *Conquerors of Wraeclast* (PoE2 1.0).

## Efficiency

- Finish a lookup in one round trip: batch fetch + parse + stats (floor/median/conversion) in a single shell call; don't spend extra calls on unsolicited verification or comparisons.
- Price queries: one `pob2 trade search` with all filters, report source/age/staleness. Cross-check only if the number looks anomalous.
- Test the real command before reading `--help` (e.g. `poe2brain wiki community "Inscribed Ultimatum"`); consult help only for unknown flags. Wiki access: `poe2brain wiki {community,search,mechanic,base,unique,gem,patches}`.
- Prefer local SQLite/poe2brain/wiki over web; parallelize independent calls via codemode `Promise.allSettled`.
- Keep tool output small: parse/filter inline, use targeted reads, avoid dumping large compressed blocks.

## Tools first: do not use raw web search for PoE2 data

This workspace ships local PoE2 tooling that already queries live market and game data. Use these tools instead of `web_search`, browsing, or fetching raw pages for PoE2 prices, currency conversion rates, market listings, meta builds, item/stat data, or gamedata lookups.

Setup (once per shell):

```bash
source /workspace/env.sh
```

### Live market / economy (`poe2brain`)

Run from `/workspace/poe2brain`:

```bash
cd /workspace/poe2brain
uv run --offline poe2brain econ price "Divine Orb" --json   # live Ex/Chaos/Div quote
uv run --offline poe2brain econ rates --json                # Ex/Chaos/Div reference ratios
uv run --offline poe2brain econ chain div ex                # conversion chain / fees
uv run --offline poe2brain econ arbitrage --json            # exchange spreads / recipes
uv run --offline poe2brain econ history "Divine Orb" --json # price history
```

- Quotes are live and cache-bounded (`fetched_at`, `data_age_seconds`, `ttl_seconds`, `stale`); re-run rather than reusing old numbers in later turns.
- Report the league, source, timestamp/age, and whether the snapshot was stale.
- Do not persist market quotes into notes or docs for reuse.

### Pricing any base / rare item at a level (`pob2 trade search`)

`poe2brain econ price` only covers currencies/uniques. For bases, gear, maps, and Inscribed Ultimata use Trade2 directly — "level N" on these items is item level (`misc_filters.ilvl`):

```bash
pob2 trade search --type "<Base>" --ilvl-min 76 --ilvl-max 76 --uncorrupted --top 10 --json
```

- Add `--stat <phrase|id>` / `--stat-filter <spec>` for mods, `--budget <N> --currency exalted|chaos|divine` for a price cap, and `--name` only for uniques (`--type` for base types).
- `--top/--fetch` max is 50. Non-Exalted listings (e.g. Orb of Chance "chance") include converted `priceEx`.

### Build simulation, trade & crafting (`pob2`)

Use `pob2` (from `/workspace/.local/bin`, after `source /workspace/env.sh`) for PoB2 build diagnosis, what-if calculations, crafting plans, and Trade2 search/shopping/tablet/relic queries. Follow the skill at `/workspace/.agents/skills/pob2/SKILL.md` (and its `references/`).

### poe.ninja character fetching

For a character's PoB2 import string, use `firecrawl_scrape` on its public profile URL (`https://poe.ninja/poe2/profile/<account>/<league>/character/<name>`). Direct requests to poe.ninja's protected character API and the local URL importers hit Cloudflare.

Pass these `options` to `firecrawl_scrape` to click **Copy PoB code** in the page and capture its response (tested with `ionlyhaveonebuildtype`):

```json
{
  "formats": [{"type": "network", "urls": ["https://poe.ninja/*"]}],
  "waitFor": 3000,
  "timeout": 60000,
  "actions": [
    {"type": "executeJavascript", "script": "[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Copy PoB code'))?.click()"},
    {"type": "wait", "milliseconds": 4000}
  ]
}
```

Find the `/pob-export/` entry in `network`, parse its JSON `body`, and save its `export` string to `builds/<char>_code.txt`. Run `pob2 load @builds/<char>_code.txt --json` and `pob2 diagnose --json`. Large Firecrawl responses are saved under `/workspace/.pi-dev/firecrawl/`. If capture fails, ask the user to paste the code from the page's button. Markdown scraping still works for the visible profile summary.

### Fallback market history (`poe2price.com`)

Use when `poe2brain econ history` is empty or you need hourly/24h ranges. Works with plain `curl` (no Cloudflare).

- Item page: `https://poe2price.com/item/<slug>?league=<League>` (league = full display name, e.g. `Conquerors of Wraeclast` / `HC Conquerors of Wraeclast`). Page embeds the metadata path the API needs, e.g. `data-item="Metadata/Items/SoulCores/IdolBat"`.
- Hourly JSON: `curl -s "https://poe2price.com/api/history?league=Conquerors+of+Wraeclast&item=<metadata path>&days=7"` → `{"points":[{"time":<epoch s>,"price":<Exalted>,"volume":<n>}]}`. Only `days=7|30|365` work; slice 24h yourself.
- Caveats: GGG hourly digests, ~1–2h lag; price is the highest-volume market (Ex/Chaos/Div) over ~10h, averaged when <200 units/h trade (so it can differ from single-hour quotes such as poe2scout's). About page: `https://poe2price.com/about`.

### When to use the web

Only fall back to web search or raw web pages when:

1. the user explicitly asks you to search the web, or
2. the local tools lack the requested data, return an error/empty result, or are stale and cannot refresh — and say clearly which tool you tried and why it failed before falling back. For hourly price history specifically, try `poe2price.com` (see above) before other web sources.
