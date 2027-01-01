#!/usr/bin/env python3
"""Generate English HTML gear and character-sheet pages from a PoB2 build.

Reads a PoB2 XML build, a `pob2 summary --json` export, and a small metadata
JSON file. Writes two self-contained HTML pages into the output directory.
"""

from __future__ import annotations

import argparse
import html
import json
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

SLOT_ORDER = [
    "Weapon 1",
    "Weapon 2",
    "Helmet",
    "Body Armour",
    "Gloves",
    "Boots",
    "Ring 1",
    "Ring 2",
    "Amulet",
    "Belt",
    "Charm 1",
    "Charm 2",
]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def fmt(value: object, digits: int = 0) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (int, float)):
        if digits == 0:
            return f"{value:,.0f}"
        return f"{value:,.{digits}f}"
    return str(value)


def parse_items(xml_path: Path) -> list[dict[str, object]]:
    root = ET.parse(xml_path).getroot()
    items: dict[str, dict[str, object]] = {}
    for item_el in root.findall("./Items/Item"):
        item_id = item_el.attrib.get("id", "")
        raw = (item_el.text or "").strip("\n")
        lines = [line.strip() for line in raw.splitlines() if line.strip()]
        if len(lines) < 3 or not lines[0].lower().startswith("rarity:"):
            continue
        rarity = lines[0].split(":", 1)[1].strip().upper()
        name = lines[1]
        base_type = lines[2]
        ilvl = None
        implicits_count = 0
        i = 3
        while i < len(lines):
            line = lines[i]
            if line.lower().startswith("item level:"):
                try:
                    ilvl = int(line.split(":", 1)[1].strip())
                except ValueError:
                    ilvl = None
                i += 1
            elif line.lower().startswith("implicits:"):
                try:
                    implicits_count = int(line.split(":", 1)[1].strip())
                except ValueError:
                    implicits_count = 0
                i += 1
            else:
                break
        implicits = lines[i : i + implicits_count]
        mods = lines[i + implicits_count :]
        items[item_id] = {
            "id": item_id,
            "rarity": rarity,
            "name": name,
            "base": base_type,
            "ilvl": ilvl,
            "implicits": implicits,
            "mods": mods,
            "slot": "",
        }
    for slot_el in root.findall("./Items/ItemSet/Slot"):
        item_id = slot_el.attrib.get("itemId", "")
        slot = slot_el.attrib.get("name", "")
        if item_id in items:
            items[item_id]["slot"] = slot
    ordered = sorted(
        items.values(),
        key=lambda item: (
            SLOT_ORDER.index(item["slot"]) if item["slot"] in SLOT_ORDER else 999,
            item["name"],
        ),
    )
    return ordered  # type: ignore[return-value]


def parse_skills(xml_path: Path) -> list[dict[str, object]]:
    root = ET.parse(xml_path).getroot()
    groups: list[dict[str, object]] = []
    for skill_el in root.findall("./Skills/SkillSet/Skill"):
        gems = []
        for gem_el in skill_el.findall("Gem"):
            gems.append(
                {
                    "name": gem_el.attrib.get("nameSpec", "Unknown"),
                    "level": gem_el.attrib.get("level", "?"),
                    "quality": gem_el.attrib.get("quality", "0"),
                }
            )
        if not gems:
            continue
        label = skill_el.attrib.get("label", "").strip() or gems[0]["name"]
        groups.append(
            {
                "label": label,
                "main": skill_el.attrib.get("mainActiveSkill", ""),
                "enabled": skill_el.attrib.get("enabled", "true") != "false",
                "gems": gems,
                "source": skill_el.attrib.get("label", "") == "",
            }
        )
    return groups


def load_summary(path: Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


COMMON_CSS = """
:root {
  color-scheme: dark;
  --bg: #0d1117;
  --panel: #161b22;
  --panel-2: #1c232d;
  --border: #30363d;
  --text: #e6edf3;
  --muted: #9da7b3;
  --accent: #d6b36a;
  --accent-2: #7ee0c3;
  --red: #ff7b72;
  --orange: #f0883e;
  --blue: #79c0ff;
  --purple: #d2a8ff;
  --green: #7ee787;
  --shadow: 0 10px 30px rgba(0,0,0,.28);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: radial-gradient(circle at top left, #1a2333 0, var(--bg) 42rem);
  color: var(--text);
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  line-height: 1.45;
}
a { color: var(--blue); text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { max-width: 1220px; margin: 0 auto; padding: 28px 20px 60px; }
header.top { display: flex; gap: 16px; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; margin-bottom: 22px; }
h1 { margin: 0 0 6px; font-size: clamp(1.5rem, 3vw, 2.2rem); letter-spacing: -.02em; }
h2 { margin: 0 0 12px; font-size: 1.15rem; letter-spacing: .01em; }
h3 { margin: 0 0 8px; font-size: 1rem; }
.sub { color: var(--muted); margin: 0; }
.meta-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.badge, .pill {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 10px; border-radius: 999px; border: 1px solid var(--border);
  background: var(--panel-2); color: var(--text); font-size: .78rem; white-space: nowrap;
}
.badge.gold { border-color: #6b5522; color: #f0d48a; background: #2a2110; }
.badge.rare { border-color: #6b5b1f; color: #f5e27a; background: #262210; }
.badge.unique { border-color: #7c4b1f; color: #ffb86b; background: #2b1b0f; }
.badge.free { border-color: #285a40; color: #8ee6b0; background: #10251a; }
.badge.budget { border-color: #6b5522; color: #f0d48a; background: #2a2110; font-weight: 700; }
.badge.warn { border-color: #6b3a2b; color: #ffb2a8; background: #2a1512; }
.nav-links { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.nav-links a { padding: 7px 11px; border: 1px solid var(--border); border-radius: 8px; background: var(--panel); }
.grid { display: grid; gap: 16px; }
.grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.grid-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.panel {
  background: linear-gradient(180deg, var(--panel), #141a21);
  border: 1px solid var(--border); border-radius: 14px; padding: 16px; box-shadow: var(--shadow);
}
.stat-card { min-height: 108px; display: flex; flex-direction: column; justify-content: space-between; }
.stat-label { color: var(--muted); font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; }
.stat-value { font-size: clamp(1.35rem, 2.4vw, 2rem); font-weight: 750; line-height: 1.1; margin-top: 4px; }
.stat-note { color: var(--muted); font-size: .78rem; margin-top: 6px; }
.big { font-size: clamp(1.2rem, 2.2vw, 1.6rem); font-weight: 700; }
.muted { color: var(--muted); }
.section { margin-top: 16px; }
table { width: 100%; border-collapse: collapse; font-size: .9rem; }
th, td { padding: 8px 10px; border-bottom: 1px solid #252c35; text-align: left; vertical-align: top; }
th { color: var(--muted); font-size: .76rem; text-transform: uppercase; letter-spacing: .06em; font-weight: 600; }
tr:last-child td { border-bottom: 0; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.url { word-break: break-all; }
.item-card { display: flex; flex-direction: column; gap: 10px; position: relative; overflow: hidden; }
.item-card::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 4px; background: var(--border); }
.item-card.unique::before { background: var(--orange); }
.item-card.rare::before { background: var(--accent); }
.item-card.magic::before { background: var(--blue); }
.item-head { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; padding-left: 6px; }
.item-slot { color: var(--muted); font-size: .74rem; text-transform: uppercase; letter-spacing: .08em; }
.item-name { font-size: 1.05rem; font-weight: 700; margin-top: 2px; }
.item-base { color: var(--muted); font-size: .84rem; margin-top: 2px; }
.cost { font-weight: 700; color: var(--accent); white-space: nowrap; }
.cost.free { color: var(--green); }
.mods { list-style: none; margin: 0; padding: 0 0 0 6px; display: grid; gap: 3px; font-size: .86rem; }
.mods li { color: #cfd8e3; }
.mods li.implicit { color: #9ecbff; }
.tag { display: inline-block; font-size: .66rem; text-transform: uppercase; letter-spacing: .07em; border: 1px solid #2c4a6b; color: #9ecbff; background: #112033; border-radius: 4px; padding: 1px 5px; margin-right: 5px; vertical-align: 1px; }
.bar-track { height: 10px; background: #222a35; border-radius: 999px; overflow: hidden; border: 1px solid #2c3540; }
.bar-fill { height: 100%; border-radius: 999px; }
.bar-fire { background: linear-gradient(90deg, #ff7b72, #ffb86b); }
.bar-cold { background: linear-gradient(90deg, #79c0ff, #a5e5ff); }
.bar-light { background: linear-gradient(90deg, #d2a8ff, #f0d48a); }
.bar-chaos { background: linear-gradient(90deg, #7ee787, #7ee0c3); }
.bar-row { display: grid; grid-template-columns: 78px 1fr 110px; gap: 10px; align-items: center; margin: 7px 0; font-size: .88rem; }
.budget-bar { display: flex; height: 18px; border-radius: 999px; overflow: hidden; border: 1px solid var(--border); background: #202833; }
.budget-seg { height: 100%; }
.budget-seg:nth-child(1) { background: #f0883e; }
.budget-seg:nth-child(2) { background: #d6b36a; }
.budget-seg:nth-child(3) { background: #79c0ff; }
.budget-seg:nth-child(4) { background: #d2a8ff; }
.budget-seg:nth-child(5) { background: #7ee787; }
.budget-seg:nth-child(6) { background: #ffb86b; }
.budget-seg:nth-child(7) { background: #7ee0c3; }
.budget-seg:nth-child(8) { background: #ff9bc2; }
ul.clean { margin: 6px 0 0; padding-left: 18px; }
ul.clean li { margin: 4px 0; }
.callout { border-left: 4px solid var(--orange); background: #21160f; padding: 12px 14px; border-radius: 8px; }
.callout.info { border-left-color: var(--blue); background: #101d2b; }
.callout.good { border-left-color: var(--green); background: #10251a; }
code { background: #0b1017; border: 1px solid #26303a; border-radius: 4px; padding: 1px 5px; font-size: .86em; }
.tree-img { width: 100%; height: auto; border-radius: 10px; border: 1px solid var(--border); background: #0b1017; }
.footer { margin-top: 24px; color: var(--muted); font-size: .78rem; }
@media (max-width: 900px) {
  .grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 620px) {
  .grid-2, .grid-3, .grid-4 { grid-template-columns: 1fr; }
  .bar-row { grid-template-columns: 68px 1fr; }
  .bar-row .bar-value { grid-column: 2; }
}
"""


def page_shell(title: str, body: str) -> str:
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n"
        "<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{esc(title)}</title>\n"
        f"<style>{COMMON_CSS}</style>\n"
        "</head>\n<body>\n"
        f"{body}\n"
        "</body>\n</html>\n"
    )


def render_tree_overview_svg(meta: dict[str, object]) -> str:
    """Render a compact English-only passive/ascendancy overview diagram."""
    title = str(meta.get("title", "PoE2 Build"))
    ascendancy = meta.get("ascendancy", []) if isinstance(meta.get("ascendancy"), list) else []
    notables = [str(x) for x in meta.get("key_notables", [])] if isinstance(meta.get("key_notables"), list) else []
    next_asc = str(meta.get("next_ascendancy", "")).split(" (")[0]
    left = notables[:5]
    mid = notables[5:8]
    right = notables[8:]
    asc_lines: list[str] = []
    for entry in ascendancy:
        if isinstance(entry, dict):
            asc_lines.append(str(entry.get("path", "")).split("->")[-1].strip())

    def lines_text(lines: list[str], x: int, y: int, step: int = 24) -> str:
        return "".join(
            f'<text x="{x}" y="{y + i * step}" class="item">{esc(line)}</text>'
            for i, line in enumerate(lines)
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 520" role="img" aria-label="English passive tree overview">
<style>
  .bg {{ fill: #0d1117; }}
  .panel {{ fill: #161b22; stroke: #30363d; stroke-width: 1.5; }}
  .title {{ fill: #e6edf3; font: 700 26px ui-sans-serif, system-ui, sans-serif; }}
  .sub {{ fill: #9da7b3; font: 14px ui-sans-serif, system-ui, sans-serif; }}
  .head {{ fill: #d6b36a; font: 700 16px ui-sans-serif, system-ui, sans-serif; letter-spacing: .06em; }}
  .item {{ fill: #cfd8e3; font: 14px ui-sans-serif, system-ui, sans-serif; }}
  .muted {{ fill: #9da7b3; font: 13px ui-sans-serif, system-ui, sans-serif; }}
  .line {{ stroke: #3a4654; stroke-width: 2; }}
  .dot {{ fill: #7ee0c3; }}
</style>
<rect class="bg" width="1200" height="520" rx="16"/>
<text x="40" y="48" class="title">{esc(title)}</text>
<text x="40" y="74" class="sub">English passive / ascendancy overview - 71 shared points + 4 Ascendancy points, 2 spare passives</text>
<line x1="600" y1="100" x2="600" y2="136" class="line"/>
<circle cx="600" cy="92" r="6" class="dot"/>
<rect class="panel" x="420" y="92" width="360" height="42" rx="10"/>
<text x="600" y="119" text-anchor="middle" class="head">Shadow -&gt; Assassin - Level 50</text>

<rect class="panel" x="40" y="160" width="330" height="230" rx="12"/>
<text x="60" y="190" class="head">Ascendancy (4 points)</text>
{lines_text(asc_lines, 60, 218, 26)}
<text x="60" y="290" class="muted">Next 4 points (third trial):</text>
<text x="60" y="312" class="muted">{esc(next_asc)}</text>
<text x="60" y="346" class="muted">Core: Lethal Venom + Reaper's Touch</text>

<rect class="panel" x="410" y="160" width="360" height="230" rx="12"/>
<text x="430" y="190" class="head">Poison scaling cluster</text>
{lines_text(left, 430, 218, 25)}
<text x="430" y="356" class="muted">Dual-wield daggers + Plaguefinger poison magnitude</text>

<rect class="panel" x="800" y="160" width="360" height="230" rx="12"/>
<text x="820" y="190" class="head">Crit, ambush and utility</text>
{lines_text(mid + right, 820, 218, 25)}
<text x="820" y="356" class="muted">Viper Strike - Deadly Poison II - Swift Affliction II - Escalating Poison</text>

<rect class="panel" x="40" y="420" width="1120" height="66" rx="12"/>
<text x="60" y="447" class="head">Gameplay loop</text>
<text x="60" y="469" class="item">Ambush / Viper Strike -&gt; stack poisons -&gt; Lethal Venom converts expiring poisons into 16s Necrotic Poison -&gt; Reaper's Touch boosts Rare/Unique damage.</text>
</svg>"""
    return svg


def render_gear(
    items: list[dict[str, object]],
    meta: dict[str, object],
    summary: dict[str, object],
) -> str:
    budget = float(meta.get("budget_ex") or 10)
    item_meta = meta.get("items", {}) if isinstance(meta.get("items"), dict) else {}
    spent = 0.0
    paid_items: list[tuple[str, float]] = []
    cards: list[str] = []
    rows: list[str] = []
    for item in items:
        name = str(item["name"])
        info = item_meta.get(name, {}) if isinstance(item_meta, dict) else {}
        cost = float(info.get("cost_ex", 0)) if isinstance(info, dict) else 0.0
        source = str(info.get("source", "Unknown")) if isinstance(info, dict) else "Unknown"
        note = str(info.get("note", "")) if isinstance(info, dict) else ""
        spent += cost
        if cost > 0:
            paid_items.append((name, cost))
        rarity = str(item["rarity"]).lower()
        rarity_label = str(item["rarity"]).title()
        cost_text = "Self-found" if cost == 0 else f"{cost:g} ex"
        cost_class = "free" if cost == 0 else ""
        badge_class = rarity if rarity in {"unique", "rare", "magic"} else ""
        mod_lines = []
        for line in item.get("implicits", []):  # type: ignore[union-attr]
            mod_lines.append(f'<li class="implicit"><span class="tag">Implicit</span>{esc(line)}</li>')
        for line in item.get("mods", []):  # type: ignore[union-attr]
            mod_lines.append(f"<li>{esc(line)}</li>")
        mods_html = "".join(mod_lines) if mod_lines else '<li class="muted">No modifiers parsed</li>'
        slot = str(item.get("slot") or "Unassigned")
        ilvl = item.get("ilvl")
        ilvl_text = f" · iLvl {esc(ilvl)}" if ilvl is not None else ""
        cards.append(
            f'''<article class="panel item-card {esc(badge_class)}">
  <div class="item-head">
    <div>
      <div class="item-slot">{esc(slot)}</div>
      <div class="item-name">{esc(name)}</div>
      <div class="item-base">{esc(item["base"])}{ilvl_text}</div>
    </div>
    <div style="text-align:right">
      <div class="cost {cost_class}">{esc(cost_text)}</div>
      <div class="meta-row" style="justify-content:flex-end;margin-top:6px">
        <span class="badge {esc(badge_class)}">{esc(rarity_label)}</span>
        <span class="badge {'free' if cost == 0 else 'gold'}">{esc(source)}</span>
      </div>
    </div>
  </div>
  <ul class="mods">{mods_html}</ul>
  {f'<div class="muted" style="font-size:.78rem;padding-left:6px">{esc(note)}</div>' if note else ''}
</article>'''
        )
        rows.append(
            f"<tr><td>{esc(slot)}</td><td><strong>{esc(name)}</strong><br><span class=\"muted\">{esc(item['base'])}</span></td>"
            f"<td>{esc(rarity_label)}</td><td class=\"num\">{esc(cost_text)}</td><td>{esc(source)}</td></tr>"
        )

    seg_html = []
    for _, cost in paid_items:
        pct = max(0.0, cost / budget * 100.0) if budget else 0.0
        seg_html.append(f'<div class="budget-seg" style="width:{pct:.4f}%" title="{cost:g} ex"></div>')
    budget_bar = "".join(seg_html)

    files = meta.get("files", {}) if isinstance(meta.get("files"), dict) else {}
    sheet_href = str(files.get("sheet", "shadow_assassin_l50_10ex_character_sheet.html"))
    tree_svg_href = str(files.get("tree_en_svg", "shadow_assassin_l50_10ex_tree_en.svg"))
    plan_href = str(files.get("plan", "shadow_assassin_l50_10ex_plan.md"))
    title = str(meta.get("title", "PoE2 Build Gear"))

    body = f'''<div class="wrap">
<header class="top">
  <div>
    <h1>{esc(title)} — <span style="color:var(--accent)">Gear</span></h1>
    <p class="sub">{esc(meta.get("subtitle", ""))}</p>
    <div class="meta-row">
      <span class="badge gold">League: {esc(meta.get("league", ""))}</span>
      <span class="badge">Realm: {esc(meta.get("realm", ""))}</span>
      <span class="badge budget">Budget: {budget:g} ex</span>
      <span class="badge {'good' if spent <= budget else 'warn'}">Selected spend: {spent:g} ex</span>
    </div>
  </div>
  <nav class="nav-links">
    <a href="{esc(sheet_href)}">Character Sheet</a>
    <a href="{esc(tree_svg_href)}">Tree Overview SVG</a>
    <a href="{esc(plan_href)}">Written Plan</a>
  </nav>
</header>

<div class="grid grid-4">
  <div class="panel stat-card"><div><div class="stat-label">Trade budget</div><div class="stat-value">{budget:g} ex</div></div><div class="stat-note">Exalted Orbs</div></div>
  <div class="panel stat-card"><div><div class="stat-label">Selected spend</div><div class="stat-value">{spent:g} ex</div></div><div class="stat-note">{'On budget' if spent <= budget else 'Over budget'}</div></div>
  <div class="panel stat-card"><div><div class="stat-label">Equipped slots</div><div class="stat-value">{len(items)}</div></div><div class="stat-note">Weapons, armour, jewellery</div></div>
  <div class="panel stat-card"><div><div class="stat-label">Self-found slots</div><div class="stat-value">{sum(1 for i in items if float((item_meta.get(str(i['name']), {}) or {}).get('cost_ex', 0)) == 0)}</div></div><div class="stat-note">Not counted in the 10 ex</div></div>
</div>

<section class="panel section">
  <h2>Budget allocation</h2>
  <div class="budget-bar">{budget_bar}</div>
  <div class="meta-row" style="margin-top:10px">
    {''.join(f'<span class="badge">{esc(name)} · {cost:g} ex</span>' for name, cost in paid_items)}
  </div>
  <p class="muted" style="margin:10px 0 0;font-size:.84rem">Price check: {esc(meta.get("price_checked_at", ""))} · {esc(meta.get("price_sources", ""))}. {esc(meta.get("price_note", ""))}</p>
</section>

<section class="section">
  <h2>Selected gear</h2>
  <div class="grid grid-2">{''.join(cards)}</div>
</section>

<section class="panel section">
  <h2>Gear summary table</h2>
  <table>
    <thead><tr><th>Slot</th><th>Item</th><th>Rarity</th><th class="num">Cost</th><th>Source</th></tr></thead>
    <tbody>{''.join(rows)}<tr><td colspan="3"><strong>Total trade spend</strong></td><td class="num"><strong>{spent:g} ex</strong></td><td>of {budget:g} ex budget</td></tr></tbody>
  </table>
</section>

<section class="panel section">
  <h2>Upgrade priorities</h2>
  <ul class="clean">{''.join(f'<li>{esc(x)}</li>' for x in meta.get("upgrade_priorities", []))}</ul>
</section>

<p class="footer">Generated in English from the PoB2 XML build and summary JSON. Values are simulator outputs unless marked as live market prices. Files are in <code>builds/</code>.</p>
</div>'''
    return page_shell(f"{title} — Gear", body)


def render_sheet(
    xml_path: Path,
    items: list[dict[str, object]],
    skills: list[dict[str, object]],
    summary: dict[str, object],
    meta: dict[str, object],
) -> str:
    build = summary.get("build", {}) if isinstance(summary.get("build"), dict) else {}
    offence = summary.get("offence", {}) if isinstance(summary.get("offence"), dict) else {}
    defence = summary.get("defence", {}) if isinstance(summary.get("defence"), dict) else {}
    core = summary.get("coreStats", {}) if isinstance(summary.get("coreStats"), dict) else {}
    points = build.get("points", {}) if isinstance(build.get("points"), dict) else {}
    files = meta.get("files", {}) if isinstance(meta.get("files"), dict) else {}
    gear_href = str(files.get("gear", "shadow_assassin_l50_10ex_gear.html"))
    tree_svg_href = str(files.get("tree_en_svg", "shadow_assassin_l50_10ex_tree_en.svg"))
    plan_href = str(files.get("plan", "shadow_assassin_l50_10ex_plan.md"))
    title = str(meta.get("title", "PoE2 Character Sheet"))

    def stat_card(label: str, value: object, note: str = "", digits: int = 0) -> str:
        return (
            '<div class="panel stat-card"><div>'
            f'<div class="stat-label">{esc(label)}</div>'
            f'<div class="stat-value">{esc(fmt(value, digits))}</div>'
            f'</div><div class="stat-note">{esc(note)}</div></div>'
        )

    def resist_bar(label: str, key: str, css_class: str, cap: float = 75.0) -> str:
        value = defence.get(key)
        val = float(value) if isinstance(value, (int, float)) else 0.0
        pct = max(0.0, min(100.0, val / cap * 100.0)) if cap else 0.0
        status = "capped" if val >= cap else f"missing {cap - val:.0f}%"
        return (
            f'<div class="bar-row"><div>{esc(label)}</div>'
            f'<div class="bar-track"><div class="bar-fill {css_class}" style="width:{pct:.1f}%"></div></div>'
            f'<div class="bar-value">{val:.0f} / {cap:.0f}% <span class="muted">({esc(status)})</span></div></div>'
        )

    offence_rows = [
        ("Full DPS", fmt(offence.get("FullDPS"), 1)),
        ("Total DoT DPS", fmt(offence.get("TotalDotDPS"), 1)),
        ("Combined hit DPS", fmt(offence.get("CombinedDPS"), 2)),
        ("Total hit DPS", fmt(offence.get("TotalDPS"), 2)),
        ("Average damage", fmt(offence.get("AverageDamage"), 2)),
        ("Attack speed", f'{fmt(offence.get("Speed"), 2)} /s'),
        ("Critical hit chance", f'{fmt(offence.get("CritChance"), 1)}%'),
        ("Critical damage multiplier", f'{fmt(offence.get("CritMultiplier"), 2)}x'),
        ("Hit chance", f'{fmt(offence.get("HitChance"), 1)}%'),
        ("Mana cost", fmt(offence.get("ManaCost"), 0)),
    ]
    defence_rows = [
        ("Life (unreserved)", fmt(defence.get("LifeUnreserved"), 0)),
        ("Energy Shield", fmt(defence.get("EnergyShield"), 0)),
        ("Mana", fmt(defence.get("Mana"), 0)),
        ("Mana (unreserved)", fmt(defence.get("ManaUnreserved"), 0)),
        ("Armour", fmt(defence.get("Armour"), 0)),
        ("Evasion rating", fmt(defence.get("Evasion"), 0)),
        ("Evade chance", f'{fmt(defence.get("EvadeChance"), 0)}%'),
        ("Deflection rating", fmt(defence.get("DeflectionRating"), 0)),
        ("Deflect chance", f'{fmt(defence.get("DeflectChance"), 0)}%'),
        ("Life regeneration", f'{fmt(defence.get("LifeRegenRecovery"), 1)} /s'),
        ("Mana regeneration", f'{fmt(defence.get("ManaRegenRecovery"), 1)} /s'),
        ("Physical max hit", fmt(defence.get("PhysicalMaximumHitTaken"), 0)),
        ("Elemental max hit", fmt(defence.get("EleMaxHit"), 0)),
        ("Chaos max hit", fmt(defence.get("ChaosMaximumHitTaken"), 0)),
    ]

    skill_rows = []
    for group in skills:
        gems = group.get("gems", [])
        gem_text = []
        for index, gem in enumerate(gems):
            if not isinstance(gem, dict):
                continue
            role = "Active" if index == 0 else "Support"
            gem_text.append(
                f'{esc(gem.get("name", "?"))} <span class="muted">Lv {esc(gem.get("level", "?"))} (Q{esc(gem.get("quality", "0"))}, {esc(role)})</span>'
            )
        label = str(group.get("label", "Skill"))
        skill_rows.append(
            f"<tr><td><strong>{esc(label)}</strong></td><td>{'<br>'.join(gem_text) if gem_text else '—'}</td></tr>"
        )

    asc_rows = []
    for entry in meta.get("ascendancy", []):
        if isinstance(entry, dict):
            asc_rows.append(
                f"<tr><td class=\"num\">{esc(entry.get('points', ''))}</td><td>{esc(entry.get('path', ''))}</td><td>{esc(entry.get('why', ''))}</td></tr>"
            )

    red = meta.get("red_gate", {}) if isinstance(meta.get("red_gate"), dict) else {}
    core_red = red.get("core", []) if isinstance(red.get("core"), list) else []
    impactful_red = red.get("impactful", []) if isinstance(red.get("impactful"), list) else []
    core_html = "".join(
        f'<li><strong>{esc(x.get("source", ""))}</strong> — {esc(x.get("detail", ""))}</li>'
        for x in core_red
        if isinstance(x, dict)
    )
    impactful_html = "".join(f"<li>{esc(x)}</li>" for x in impactful_red)
    caveats_html = "".join(f"<li>{esc(x)}</li>" for x in meta.get("caveats", []))
    warnings = summary.get("warnings", [])
    warnings_html = (
        "".join(f"<li>{esc(x)}</li>" for x in warnings)
        if isinstance(warnings, list) and warnings
        else '<li class="muted">No simulator attribute/requirement warnings.</li>'
    )

    body = f'''<div class="wrap">
<header class="top">
  <div>
    <h1>{esc(title)} — <span style="color:var(--accent-2)">Character Sheet</span></h1>
    <p class="sub">{esc(meta.get("subtitle", ""))}</p>
    <div class="meta-row">
      <span class="badge gold">Level {esc(build.get("level", "?"))}</span>
      <span class="badge">{esc(build.get("className", "?"))} / {esc(build.get("ascendClassName", "?"))}</span>
      <span class="badge">League: {esc(meta.get("league", ""))}</span>
      <span class="badge budget">Budget: {esc(meta.get("budget_ex", ""))} ex</span>
      <span class="badge warn">Red-text gate: {'BLOCKED' if red.get('required') else 'CLEAR'}</span>
    </div>
  </div>
  <nav class="nav-links">
    <a href="{esc(gear_href)}">Selected Gear</a>
    <a href="{esc(tree_svg_href)}">Tree Overview SVG</a>
    <a href="{esc(plan_href)}">Written Plan</a>
  </nav>
</header>

<div class="grid grid-4">
  {stat_card("Full DPS", summary.get("primaryDps") or offence.get("FullDPS"), "Main skill: Viper Strike poison", 0)}
  {stat_card("Total EHP", summary.get("totalEhp") or defence.get("TotalEHP"), "Includes small evade/deflect weighting", 0)}
  {stat_card("Life", summary.get("life") or defence.get("Life"), f"ES {fmt(defence.get('EnergyShield'), 0)} · Mana {fmt(defence.get('Mana'), 0)}", 0)}
  {stat_card("Spirit", summary.get("spirit") or defence.get("Spirit"), "Campaign Spirit not allocated in baseline", 0)}
</div>

<div class="grid grid-2 section">
  <section class="panel">
    <h2>Attributes</h2>
    <div class="grid grid-3">
      <div><div class="stat-label">Strength</div><div class="big">{fmt(core.get("Str"), 0)}</div></div>
      <div><div class="stat-label">Dexterity</div><div class="big">{fmt(core.get("Dex"), 0)}</div></div>
      <div><div class="stat-label">Intelligence</div><div class="big">{fmt(core.get("Int"), 0)}</div></div>
    </div>
    <h3 style="margin-top:16px">Point budget</h3>
    <table>
      <tbody>
        <tr><td>Passive points used</td><td class="num">{fmt(points.get("used", "?"), 0)}</td></tr>
        <tr><td>Spare passive points</td><td class="num">{fmt(meta.get("spare_passive_points", "?"), 0)}</td></tr>
        <tr><td>Ascendancy points</td><td class="num">{fmt(points.get("ascUsed", points.get("ascendancyUsed", "?")), 0)} / {fmt(points.get("ascendancyTotal", 8), 0)}</td></tr>
      </tbody>
    </table>
    <h3 style="margin-top:16px">Simulator warnings</h3>
    <ul class="clean">{warnings_html}</ul>
  </section>

  <section class="panel">
    <h2>Resistances</h2>
    {resist_bar("Fire", "FireResist", "bar-fire")}
    {resist_bar("Cold", "ColdResist", "bar-cold")}
    {resist_bar("Lightning", "LightningResist", "bar-light")}
    {resist_bar("Chaos", "ChaosResist", "bar-chaos")}
    <p class="muted" style="font-size:.8rem;margin:12px 0 0">PoB2 applies the endgame −60% resistance penalty even at level 50; the tool warns to calibrate <code>resistancePenalty</code> for the current campaign act. Cold is the weakest slot in this snapshot.</p>
  </section>
</div>

<div class="grid grid-2 section">
  <section class="panel">
    <h2>Offense</h2>
    <table><tbody>{''.join(f'<tr><td>{esc(k)}</td><td class="num">{esc(v)}</td></tr>' for k, v in offence_rows)}</tbody></table>
  </section>
  <section class="panel">
    <h2>Defense</h2>
    <table><tbody>{''.join(f'<tr><td>{esc(k)}</td><td class="num">{esc(v)}</td></tr>' for k, v in defence_rows)}</tbody></table>
  </section>
</div>

<section class="panel section">
  <h2>Skills and links</h2>
  <table>
    <thead><tr><th>Group</th><th>Gems</th></tr></thead>
    <tbody>{''.join(skill_rows)}</tbody>
  </table>
  <p class="muted" style="font-size:.8rem;margin:10px 0 0">Main skill: Viper Strike Lv 12 with Deadly Poison II, Swift Affliction II, and Escalating Poison. Gems are treated as campaign drops/uncut gems and are not counted in the 10 ex gear budget.</p>
</section>

<div class="grid grid-2 section">
  <section class="panel">
    <h2>Ascendancy</h2>
    <table>
      <thead><tr><th class="num">Pts</th><th>Path</th><th>Why</th></tr></thead>
      <tbody>{''.join(asc_rows)}</tbody>
    </table>
    <p class="muted" style="font-size:.82rem;margin:10px 0 0"><strong>Next points:</strong> {esc(meta.get("next_ascendancy", ""))}</p>
  </section>

  <section class="panel">
    <h2>Key passive notables</h2>
    <div class="meta-row">{''.join(f'<span class="badge">{esc(x)}</span>' for x in meta.get("key_notables", []))}</div>
    <p class="muted" style="font-size:.82rem;margin:12px 0 0">{esc(meta.get("subtitle", ""))}</p>
  </section>
</div>

<section class="panel section callout">
  <h2>Red-text gate — not counted in the panel ({esc(red.get("gate_key", ""))})</h2>
  <p style="margin-top:0">PoB2 flags these mechanics as unparsed. Optimization was stopped until the player confirms the mechanics and protected slots.</p>
  <h3>Core suspects</h3>
  <ul class="clean">{core_html}</ul>
  <h3 style="margin-top:12px">Other impactful unparsed lines</h3>
  <ul class="clean">{impactful_html}</ul>
</section>

<div class="grid grid-2 section">
  <section class="panel callout info">
    <h2>Caveats and assumptions</h2>
    <ul class="clean">{caveats_html}</ul>
  </section>
  <section class="panel callout good">
    <h2>Upgrade priorities</h2>
    <ul class="clean">{''.join(f'<li>{esc(x)}</li>' for x in meta.get("upgrade_priorities", []))}</ul>
  </section>
</div>

<section class="panel section">
  <h2>Passive tree visual</h2>
  <img class="tree-img" src="{esc(tree_svg_href)}" alt="English passive tree overview for the level 50 Shadow Assassin">
  <p class="muted" style="font-size:.8rem;margin:8px 0 0">English overview of the selected clusters and Ascendancy. The original PoB2 tree export files are kept in <code>builds/</code> if needed.</p>
</section>

<p class="footer">Generated in English from <code>{esc(xml_path.name)}</code>, <code>shadow_assassin_l50_10ex_summary.json</code>, and <code>shadow_assassin_l50_10ex_meta.json</code>. Generated at {esc(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))}.</p>
</div>'''
    return page_shell(f"{title} — Character Sheet", body)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", required=True, type=Path, help="PoB2 build XML file")
    parser.add_argument("--summary", required=True, type=Path, help="pob2 summary --json file")
    parser.add_argument("--meta", required=True, type=Path, help="Build metadata JSON file")
    parser.add_argument("--out-dir", required=True, type=Path, help="Directory for generated HTML pages")
    parser.add_argument("--gear-name", default="shadow_assassin_l50_10ex_gear.html")
    parser.add_argument("--sheet-name", default="shadow_assassin_l50_10ex_character_sheet.html")
    args = parser.parse_args()

    meta = json.loads(args.meta.read_text(encoding="utf-8"))
    if not isinstance(meta, dict):
        raise SystemExit("Metadata JSON must be an object")
    items = parse_items(args.xml)
    skills = parse_skills(args.xml)
    summary = load_summary(args.summary)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    gear_path = args.out_dir / args.gear_name
    sheet_path = args.out_dir / args.sheet_name
    files_meta = meta.get("files", {}) if isinstance(meta.get("files"), dict) else {}
    tree_en_path = args.out_dir / str(
        files_meta.get("tree_en_svg", "shadow_assassin_l50_10ex_tree_en.svg")
    )
    gear_path.write_text(render_gear(items, meta, summary), encoding="utf-8")
    sheet_path.write_text(render_sheet(args.xml, items, skills, summary, meta), encoding="utf-8")
    tree_en_path.write_text(render_tree_overview_svg(meta), encoding="utf-8")
    print(f"Wrote {gear_path}")
    print(f"Wrote {sheet_path}")
    print(f"Wrote {tree_en_path}")


if __name__ == "__main__":
    main()
