# Project Agent Guide

## Player profile

- Plays on the **international** realm (NA/EU servers), not 国服 (cn). Default all realm-dependent queries to `international` (already set via `poe2 init international`).
- Speaks **English** — reply in English; no need to mirror Chinese realm/UI terms unless quoting the CN client.
- League context: *Conquerors of Wraeclast* (PoE2 1.0).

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
- Realm is **international** (player confirmed); only ask if a query is clearly realm-specific and the data disagrees.
- Do not persist market quotes into notes or docs for reuse.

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

### When to use the web

Only fall back to web search or raw web pages when:

1. the user explicitly asks you to search the web, or
2. the local tools lack the requested data, return an error/empty result, or are stale and cannot refresh — and say clearly which tool you tried and why it failed before falling back.
