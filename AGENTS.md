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

Do **not** use raw curl or the local `pob2`/`poe2brain` poe.ninja character fetchers for character data (Cloudflare-blocked; see below). Crawl the public profile page with Firecrawl, such as `https://poe.ninja/poe2/profile/<account>/<league>/character/<name>`, and use Firecrawl in-page JS actions to reach the protected character API when needed. Other public poe.ninja API usage (data/economy endpoints) is fine.

**PoB2 import string — tested workflow (2027-01-01):**

- Do **not** fetch the PoB2 string with `pob2 load <ninja-url>` / `poe2brain ninja character` — both hit the `poe.ninja` Cloudflare challenge (`POE2-FETCH-BLOCKED`, HTTP 403 `cf-mitigated=challenge` / `POE2_BROWSER_VERIFICATION_REQUIRED`), and the public `/poe2/pob/raw/overview/code` endpoint returns 404 for unindexed/campaign characters (e.g. Lv 11 `ionlyhaveonebuildtype`).
- Firecrawl can scrape the public profile page through the `firecrawl_scrape` tool. Per the pi-dev Firecrawl update (verified working 2027-01-01), pass v2 options in the tool's `options` object: `formats: ["rawHtml"]`, `formats: [{type:"network", urls:["https://poe.ninja/api/*"]}]`, `actions` (`executeJavascript` + `wait`), `waitFor`, `timeout`. Tool responses >48 KB are saved under `/workspace/.pi-dev/firecrawl/` and only a pointer is printed. Broker accepts `{url, options}` and forwards the options. Note: when `options` is supplied, `firecrawl_scrape` returns the raw Firecrawl JSON (e.g. `{rawHtml, metadata, ...}`), not markdown.
- **Working PoB-code extraction (tested 2027-01-01, Lv 11 Mercenary `ionlyhaveonebuildtype`):** one `firecrawl_scrape` call on the profile URL with `options: {formats:["rawHtml"], waitFor:3000, timeout:60000, actions:[{type:"executeJavascript", script: <script>}, {type:"wait", milliseconds:4000}]}`. The JS runs in-page (passes Cloudflare): read model version from `performance.getEntriesByType('resource')` URLs matching `/api/protected/characters/poe2/profile/characters/<acct>/<league>/<char>/model/<version>` (e.g. version `2`), then `fetch('/api/protected/characters/poe2/profile/characters/<acct>/<league>/<char>/pob-export/<version>')` → JSON `{"export":"eN..."}` (7084 chars), base64-dump `btoa(unescape(encodeURIComponent(text)))` into a `<pre id="pobdump">` flanked by `B64START...B64END`. Parse that from the returned `rawHtml`, JSON-parse `export`, write to `builds/<char>_code.txt`, then `pob2 load @builds/<char>_code.txt --json` (`loaded: true`, Lv 11, `sourceKind: pob2_code`) and `pob2 diagnose --json`.
- **Pitfalls:** direct Firecrawl scrape of `/api/protected/.../model/<v>` or `/pob-export/<v>` fails with Firecrawl HTTP 500 → broker 502 (Cloudflare challenge on top-level navigation) — the fetch must be an in-page JS action. Plain `rawHtml` of the profile page contains only the `pob2://poeninja/profile/code/<acct>/<league>/<char>` "Open in PoB" link, no code; markdown has neither; `/poe2/api/account/character-pob-export/...` and `/poe2/api/.../pob-export/...` return 404 — the correct path is `/api/protected/.../pob-export/<version>`. The page-load `/model/<version>` response has `hasPathOfBuildingExport: true` but `pathOfBuildingExport: null` — the export is only served by `pob-export/<version>`. `https://poe.ninja/api/events?...` SSE hangs Firecrawl (never closes; direct curl works but not needed). A `click` action with a `:has-text(...)` selector failed (Firecrawl 500); use `executeJavascript`. **Alternative (tested):** `formats:[{type:"network",urls:["https://poe.ninja/*"]}]` + `executeJavascript` that does `[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Copy PoB code'))?.click()` — the app's own click handler fetches `pob-export/<version>`, and the network capture contains the JSON body. Note broker only exposes `/firecrawl/scrape` and `/firecrawl/search` (`/firecrawl/interact`, `/crawl`, `/map`, `/extract` return 404 Unsupported path).
- **Fallback:** if the browser/action path ever stops working, ask the user to click "Copy PoB code" on the profile page and paste/save it to `builds/<char>_code.txt`, then `pob2 load @builds/<char>_code.txt --json` + `pob2 diagnose`. Firecrawl markdown of the profile page is still fine for the numeric summary (level, life/ES, DPS, resists, skills).

### When to use the web

Only fall back to web search or raw web pages when:

1. the user explicitly asks you to search the web, or
2. the local tools lack the requested data, return an error/empty result, or are stale and cannot refresh — and say clearly which tool you tried and why it failed before falling back.
