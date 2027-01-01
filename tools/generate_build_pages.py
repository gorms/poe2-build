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
/* Inventory-screen style gear panel */
.inventory-wrap { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(300px, .55fr); gap: 16px; align-items: start; }
.inventory-panel {
  background: linear-gradient(180deg, #1c1813, #0e0b08);
  border: 1px solid #5a4a34;
  border-radius: 16px;
  padding: 16px;
  box-shadow: inset 0 0 0 1px #2b2319, var(--shadow);
  position: relative;
}
.inventory-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 10px; flex-wrap: wrap; }
.inventory-title { color: #ead9b8; font-size: 1rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
.inventory-sub { color: #a99b84; font-size: .76rem; }
.equip-stage { display: flex; justify-content: center; padding: 8px 0 4px; }
.equip-grid {
  --cell: clamp(30px, 4.9vw, 48px);
  display: grid;
  grid-template-columns: repeat(8, var(--cell));
  grid-template-rows: repeat(5, var(--cell));
  gap: 5px;
}
.slot-area-weapon1 { grid-column: 1 / span 2; grid-row: 1 / span 3; }
.slot-area-weapon2 { grid-column: 7 / span 2; grid-row: 1 / span 3; }
.slot-area-helmet { grid-column: 3 / span 2; grid-row: 1 / span 2; }
.slot-area-amulet { grid-column: 5; grid-row: 1; }
.slot-area-ring1 { grid-column: 6; grid-row: 1; }
.slot-area-ring2 { grid-column: 5; grid-row: 2; }
.slot-area-belt { grid-column: 5 / span 2; grid-row: 3; }
.slot-area-body { grid-column: 3 / span 2; grid-row: 3 / span 3; }
.slot-area-gloves { grid-column: 1 / span 2; grid-row: 4 / span 2; }
.slot-area-boots { grid-column: 7 / span 2; grid-row: 4 / span 2; }
.inv-slot {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
  min-height: 0;
  padding: 5px;
  border: 2px solid #3d352a;
  border-radius: 7px;
  background: radial-gradient(circle at 50% 45%, #27221c, #100d0a 74%);
  color: var(--text);
  font-family: inherit;
  text-align: center;
  cursor: pointer;
  box-shadow: inset 0 0 0 1px #221c15;
  transition: transform .12s ease, border-color .12s ease, box-shadow .12s ease;
}
.inv-slot:hover, .inv-slot:focus-visible, .inv-slot.active {
  border-color: #d6b36a;
  box-shadow: 0 0 0 2px rgba(214,179,106,.16), 0 0 20px rgba(214,179,106,.16), inset 0 0 0 1px #2b2319;
  transform: translateY(-1px);
  outline: none;
}
.inv-slot.rarity-unique { border-color: #8a5621; background: radial-gradient(circle at 50% 45%, #352414, #110c07 74%); }
.inv-slot.rarity-rare { border-color: #8b7528; background: radial-gradient(circle at 50% 45%, #302b18, #11100a 74%); }
.inv-slot.rarity-magic { border-color: #365d95; background: radial-gradient(circle at 50% 45%, #18253a, #0b1018 74%); }
.slot-label {
  position: absolute;
  top: 4px;
  left: 5px;
  z-index: 3;
  font-size: .52rem;
  text-transform: uppercase;
  letter-spacing: .06em;
  color: #b9a88d;
  line-height: 1;
  text-shadow: 0 1px 2px #000;
  pointer-events: none;
}
.item-art-wrap {
  width: 100%;
  height: 100%;
  min-width: 0;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #e6cf72;
  flex: 1 1 auto;
}
.inv-slot.rarity-unique .item-art-wrap { color: #f0a35a; }
.item-svg, .item-img { width: 100%; height: 100%; object-fit: contain; display: block; filter: drop-shadow(0 5px 5px rgba(0,0,0,.55)); }
.inv-item-name {
  position: absolute;
  left: 4px;
  right: 4px;
  bottom: 4px;
  z-index: 4;
  padding: 1px 3px;
  border-radius: 4px;
  background: rgba(0,0,0,.66);
  color: #f1e6ce;
  font-size: .58rem;
  font-weight: 700;
  line-height: 1.15;
  opacity: 0;
  pointer-events: none;
  transition: opacity .12s ease;
}
.inv-slot.rarity-unique .inv-item-name { color: #ffbd7a; }
.inv-slot.rarity-rare .inv-item-name { color: #f5e27a; }
.inv-slot:hover .inv-item-name, .inv-slot:focus-visible .inv-item-name, .inv-slot.active .inv-item-name { opacity: 1; }
.inv-cost { display: none; }
.slot-tooltip {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 8px);
  transform: translateX(-50%);
  width: 310px;
  max-width: min(310px, 82vw);
  background: #0b0e13;
  border: 1px solid #67573d;
  border-radius: 10px;
  padding: 12px;
  box-shadow: 0 14px 36px rgba(0,0,0,.68);
  z-index: 90;
  text-align: left;
  visibility: hidden;
  opacity: 0;
  pointer-events: none;
  transition: opacity .12s ease;
}
.inv-slot:hover .slot-tooltip, .inv-slot:focus-visible .slot-tooltip { visibility: visible; opacity: 1; }
.tt-name { font-weight: 750; font-size: .9rem; color: #f1e6ce; }
.tt-base { color: var(--muted); font-size: .74rem; margin-top: 2px; }
.tt-mods { list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 3px; font-size: .78rem; color: #cfd8e3; }
.tt-mods li.implicit { color: #9ecbff; }
.tt-cost { margin-top: 8px; color: var(--accent); font-size: .76rem; font-weight: 700; }
.utility-row {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid #30271d;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}
.utility-slot {
  width: 34px;
  height: 34px;
  border: 1px solid #3a3024;
  border-radius: 6px;
  background: #0f0c09;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #6f6250;
  font-size: .5rem;
  text-transform: uppercase;
  letter-spacing: .04em;
}
.utility-sep { width: 10px; }
.inventory-details {
  position: sticky;
  top: 16px;
  min-height: 360px;
  background: linear-gradient(180deg, #17130f, #0d0b08);
  border: 1px solid #5a4a34;
  border-radius: 16px;
  padding: 16px;
  box-shadow: inset 0 0 0 1px #29221a, var(--shadow);
}
.details-hint { color: #a99b84; font-size: .82rem; line-height: 1.5; }
.details-head { display: flex; gap: 12px; align-items: center; }
.details-icon { width: 82px; height: 82px; border: 2px solid #5c4d36; border-radius: 10px; background: radial-gradient(circle at 50% 45%, #2b2720, #100d09 72%); display: flex; align-items: center; justify-content: center; flex: 0 0 auto; overflow: hidden; }
.details-icon .item-art-wrap { width: 100%; height: 100%; padding: 4px; background: transparent; }
.details-title { font-size: 1.1rem; font-weight: 750; color: #f1e6ce; }
.details-title.unique { color: #ffbd7a; }
.details-title.rare { color: #f5e27a; }
.details-base { color: var(--muted); font-size: .8rem; margin-top: 2px; }
.details-meta { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.details-mods { list-style: none; margin: 12px 0 0; padding: 0; display: grid; gap: 5px; font-size: .84rem; color: #d7e0ea; }
.details-mods li { padding-left: 10px; border-left: 2px solid #2e3946; }
.details-mods li.implicit { color: #9ecbff; border-left-color: #2c4a6b; }
.details-note { margin-top: 10px; color: #a99b84; font-size: .76rem; line-height: 1.45; }
.details-source { margin-top: 10px; color: var(--muted); font-size: .76rem; }
@media (max-width: 1000px) {
  .inventory-wrap { grid-template-columns: 1fr; }
  .inventory-details { position: static; min-height: 0; }
}
@media (max-width: 760px) {
  .slot-tooltip { display: none; }
  .equip-grid { --cell: clamp(27px, 7.2vw, 40px); }
}

.tt-stats { list-style: none; margin: 8px 0 0; padding: 0 0 7px; display: grid; gap: 3px; border-bottom: 1px solid #2a3340; font-size: .78rem; color: #f0d48a; }
.tt-stats li strong { color: #fff2cc; }
.details-stats { list-style: none; margin: 12px 0 0; padding: 0 0 10px; display: grid; gap: 5px; border-bottom: 1px solid #2a3340; font-size: .84rem; color: #f0d48a; }
.details-stats li strong { color: #fff2cc; }
.rolls-table td:first-child { white-space: nowrap; color: var(--muted); }
.rolls-table .roll-val { color: #f0d48a; }
.allocated-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.allocated-group { background: #141a21; border: 1px solid var(--border); border-radius: 14px; padding: 16px; }
.allocated-head { display: flex; gap: 12px; align-items: flex-start; }
.allocated-active-icon { width: 64px; height: 64px; border: 2px solid #6b5522; border-radius: 8px; padding: 3px; background: radial-gradient(circle at 50% 40%, #2a2110, #100d08 75%); flex: 0 0 auto; }
.allocated-active-img { width: 100%; height: 100%; object-fit: contain; display: block; border-radius: 5px; }
.allocated-title { font-size: 1.05rem; font-weight: 750; color: #f1e6ce; }
.allocated-sublabel { font-size: .78rem; margin-top: 2px; }
.allocated-role { color: #cfd8e3; font-size: .8rem; margin-top: 6px; }
.allocated-supports { display: grid; gap: 8px; margin-top: 14px; padding-top: 12px; border-top: 1px solid #26303a; }
.allocated-support { display: flex; gap: 9px; align-items: center; }
.allocated-support-icon { width: 34px; height: 34px; border: 1px solid #285a40; border-radius: 6px; padding: 2px; background: #10251a; flex: 0 0 auto; }
.allocated-support-img { width: 100%; height: 100%; object-fit: contain; display: block; border-radius: 4px; }
.allocated-support-name { font-size: .84rem; color: #f1e6ce; font-weight: 650; }
.rotation-icon { width: 44px; height: 44px; border: 2px solid #6b5522; border-radius: 7px; padding: 2px; background: radial-gradient(circle at 50% 40%, #2a2110, #100d08 75%); flex: 0 0 auto; }
.rotation-icon-img { width: 100%; height: 100%; object-fit: contain; display: block; border-radius: 4px; }
.gem-icon-img { width: 22px; height: 22px; flex: 0 0 auto; object-fit: contain; border-radius: 4px; border: 1px solid #3d5a4a; padding: 1px; background: #0c1410; }
.gem-pill.active .gem-icon-img { border-color: #6b5522; background: #1b1508; }
@media (max-width: 760px) { .allocated-grid { grid-template-columns: 1fr; } }
/* Maxroll-style skill order */
.skill-order-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; align-items: start; }
.skill-plan { background: #141a21; border: 1px solid var(--border); border-radius: 14px; padding: 16px; }
.skill-plan-head { display: flex; justify-content: space-between; gap: 10px; align-items: center; margin-bottom: 6px; }
.skill-plan h3 { margin: 0; font-size: 1.05rem; color: var(--accent); text-transform: uppercase; letter-spacing: .05em; }
.skill-summary { color: var(--muted); font-size: .82rem; margin: 0 0 8px; }
.rotation-step { display: flex; gap: 10px; padding: 11px; border: 1px solid #2c3540; border-radius: 10px; background: #10161f; margin-top: 10px; }
.rotation-num { width: 28px; height: 28px; border-radius: 50%; background: #2a2110; border: 1px solid #6b5522; color: #f0d48a; display: flex; align-items: center; justify-content: center; font-weight: 700; flex: 0 0 auto; }
.rotation-body { min-width: 0; flex: 1; }
.rotation-head { display: flex; flex-wrap: wrap; gap: 7px; align-items: baseline; }
.rotation-head strong { color: #f1e6ce; }
.rotation-head .muted { font-size: .76rem; }
.gem-row { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 8px; }
.gem-pill { display: inline-flex; align-items: center; gap: 6px; border: 1px solid #2c4a6b; border-radius: 999px; padding: 3px 9px 3px 5px; background: #101b27; font-size: .76rem; color: #d7e6f4; }
.gem-pill.active { border-color: #6b5522; background: #2a2110; color: #f0d48a; }
.gem-pill.support { border-color: #285a40; background: #10251a; color: #c6f0d4; }
.gem-icon { width: 20px; height: 20px; flex: 0 0 auto; }
.gem-note { color: var(--muted); font-size: .73rem; margin-top: 5px; }
.rotation-text { color: #cfd8e3; font-size: .8rem; margin-top: 7px; }
.plan-notes { margin-top: 12px; padding-top: 10px; border-top: 1px solid #26303a; }
.plan-notes ul { margin: 6px 0 0; padding-left: 18px; color: var(--muted); font-size: .79rem; }
.plan-notes li { margin: 4px 0; }
@media (max-width: 1000px) {
  .inventory-wrap { grid-template-columns: 1fr; }
  .inventory-details { position: static; min-height: 0; }
}
@media (max-width: 760px) {
  .equip-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: auto;
    grid-template-areas:
      "weapon1 weapon2"
      "helmet amulet"
      "body body"
      "gloves boots"
      "ring1 ring2"
      "belt belt";
  }
  .slot-tooltip { display: none; }
  .skill-order-grid { grid-template-columns: 1fr; }
}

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


def item_icon_svg(slot: str) -> str:
    """Return a small stylized inline SVG item illustration for a slot."""
    slot_l = slot.lower()
    if "weapon" in slot_l:
        flip = " scale(-1,1) translate(-64,0)" if "2" in slot_l else ""
        art = (
            f'<g transform="rotate(-24 32 32){flip}">'
            '<path d="M30 4 L36 15 L34 39 L30 47 L26 39 L24 15 Z" fill="currentColor"/>'
            '<path d="M27 15 L31 7 L30 39 L27 43 Z" fill="#fff" opacity=".24"/>'
            '<rect x="17" y="45" width="30" height="5" rx="2" fill="currentColor" opacity=".92"/>'
            '<rect x="29" y="50" width="6" height="10" rx="2" fill="currentColor" opacity=".72"/>'
            '<circle cx="32" cy="61" r="2.4" fill="currentColor"/>'
            '</g>'
        )
    elif "helmet" in slot_l:
        art = (
            '<path d="M12 32 Q14 12 32 10 Q50 12 52 32 L48 48 Q40 56 32 56 Q24 56 16 48 Z" fill="currentColor" opacity=".88"/>'
            '<path d="M18 30 L28 33 L27 39 L19 37 Z" fill="#0b0e13" opacity=".82"/>'
            '<path d="M36 33 L46 30 L45 37 L37 39 Z" fill="#0b0e13" opacity=".82"/>'
            '<path d="M32 10 L38 24 L32 46 L26 24 Z" fill="#fff" opacity=".18"/>'
        )
    elif "body" in slot_l:
        art = (
            '<path d="M18 12 L28 8 L36 8 L46 12 L54 26 L47 34 L45 58 L19 58 L17 34 L10 26 Z" fill="currentColor" opacity=".84"/>'
            '<path d="M28 8 L32 22 L36 8 Z" fill="#0b0e13" opacity=".72"/>'
            '<path d="M32 22 L32 58" stroke="#0b0e13" stroke-width="2" opacity=".55"/>'
            '<path d="M18 12 L12 28 L20 32 Z" fill="#fff" opacity=".15"/>'
        )
    elif "glove" in slot_l:
        art = (
            '<path d="M20 8 L24 8 L25 24 L29 12 L34 13 L34 26 L38 15 L43 17 L41 30 L45 24 L49 27 L45 42 Q41 54 31 55 Q20 55 16 43 L12 32 Q12 27 16 27 L20 34 Z" fill="currentColor" opacity=".86"/>'
            '<path d="M20 34 L25 38 L25 24 L20 8 Z" fill="#fff" opacity=".15"/>'
        )
    elif "boot" in slot_l:
        art = (
            '<path d="M20 8 L44 8 L45 33 L55 40 Q60 44 57 50 L57 54 L16 54 L16 39 Q16 34 20 31 Z" fill="currentColor" opacity=".86"/>'
            '<rect x="16" y="49" width="41" height="6" rx="2" fill="#fff" opacity=".15"/>'
            '<path d="M26 12 L38 12 L38 28 L26 28 Z" fill="#fff" opacity=".12"/>'
        )
    elif "ring" in slot_l:
        art = (
            '<circle cx="32" cy="36" r="17" fill="none" stroke="currentColor" stroke-width="6" opacity=".86"/>'
            '<path d="M32 7 L41 18 L32 29 L23 18 Z" fill="currentColor" opacity=".95"/>'
            '<path d="M28 12 L32 17 L36 12 L32 7 Z" fill="#fff" opacity=".25"/>'
        )
    elif "amulet" in slot_l:
        art = (
            '<path d="M14 10 Q32 28 50 10" fill="none" stroke="currentColor" stroke-width="4" opacity=".75"/>'
            '<path d="M32 26 L43 39 L32 59 L21 39 Z" fill="currentColor" opacity=".9"/>'
            '<path d="M32 26 L36 39 L32 52 L28 39 Z" fill="#fff" opacity=".2"/>'
        )
    elif "belt" in slot_l:
        art = (
            '<rect x="8" y="24" width="48" height="16" rx="5" fill="currentColor" opacity=".8"/>'
            '<rect x="25" y="20" width="14" height="24" rx="3" fill="currentColor" opacity=".95"/>'
            '<rect x="28" y="24" width="8" height="16" rx="2" fill="#0b0e13" opacity=".8"/>'
            '<circle cx="32" cy="32" r="2" fill="#fff" opacity=".35"/>'
        )
    else:
        art = '<path d="M32 6 L48 24 L32 58 L16 24 Z" fill="currentColor" opacity=".88"/>'
    return (
        '<svg class="item-svg" viewBox="0 0 64 64" aria-hidden="true" focusable="false">'
        f"{art}</svg>"
    )


def gem_icon_svg(kind: str) -> str:
    is_active = kind.lower() == "active"
    fill = "#f0b35a" if is_active else "#6fe0a0"
    inner = "#fff2cc" if is_active else "#c6ffd9"
    return (
        '<svg class="gem-icon" viewBox="0 0 32 32" aria-hidden="true" focusable="false">'
        f'<polygon points="16,2 27,11 23,28 9,28 5,11" fill="{fill}" opacity=".9"/>'
        f'<polygon points="16,6 22,12 20,23 12,23 10,12" fill="{inner}" opacity=".55"/>'
        '<polygon points="16,2 16,28 9,28 5,11" fill="#000" opacity=".12"/>'
        "</svg>"
    )


def skill_icon_html(meta: dict[str, object], name: str, kind: str, css_class: str) -> str:
    icons = meta.get("skill_icons", {}) if isinstance(meta.get("skill_icons"), dict) else {}
    href = str(icons.get(name, "")) if isinstance(icons, dict) else ""
    if href:
        return f'<img class="{esc(css_class)}" src="{esc(href)}" alt="{esc(name)} icon" loading="lazy">'
    return gem_icon_svg(kind)


def render_allocated_skills(meta: dict[str, object]) -> str:
    groups = meta.get("allocated_groups")
    if not isinstance(groups, list) or not groups:
        return ""
    cards = []
    total_gems = 0
    active_count = 0
    support_count = 0
    for group in groups:
        if not isinstance(group, dict):
            continue
        gems = group.get("gems", []) if isinstance(group.get("gems"), list) else []
        if not gems:
            continue
        total_gems += len(gems)
        active = next(
            (g for g in gems if isinstance(g, dict) and str(g.get("kind", "")).lower() == "active"),
            gems[0],
        )
        if not isinstance(active, dict):
            continue
        active_name = str(active.get("name", "Active Skill"))
        active_icon = skill_icon_html(meta, active_name, "Active", "allocated-active-img")
        supports = [
            g for g in gems
            if isinstance(g, dict) and str(g.get("kind", "")).lower() == "support"
        ]
        active_count += 1
        support_count += len(supports)
        support_html = []
        for gem in supports:
            gem_name = str(gem.get("name", "Support"))
            gem_icon = skill_icon_html(meta, gem_name, "Support", "allocated-support-img")
            support_html.append(
                '<div class="allocated-support">'
                f'<span class="allocated-support-icon">{gem_icon}</span>'
                '<div>'
                f'<div class="allocated-support-name">{esc(gem_name)} '
                f'<span class="muted">Lv {esc(gem.get("level", "?"))} · Q{esc(gem.get("quality", "0"))} · Support</span></div>'
                f'<div class="allocated-role">{esc(gem.get("role", ""))}</div>'
                '</div></div>'
            )
        supports_block = "".join(support_html) if support_html else '<div class="muted">No support gems allocated.</div>'
        cards.append(
            '<article class="allocated-group">'
            '<div class="allocated-head">'
            f'<div class="allocated-active-icon">{active_icon}</div>'
            '<div>'
            f'<div class="allocated-title">{esc(active_name)}</div>'
            f'<div class="muted allocated-sublabel">{esc(group.get("label", "Allocated group"))} · '
            f'Lv {esc(active.get("level", "?"))} · Q{esc(active.get("quality", "0"))}</div>'
            f'<div class="allocated-role">{esc(group.get("role", ""))}</div>'
            '</div></div>'
            f'<div class="allocated-supports">{supports_block}</div>'
            '</article>'
        )
    if not cards:
        return ""
    return (
        '<section class="panel section">'
        '<h2>Allocated skills and gems</h2>'
        f'<p class="muted" style="margin-top:0;font-size:.84rem">Everything currently allocated in the saved level-50 build: '
        f'{active_count} active skills ({active_count - 1} slotted skill gems + weapon default {esc(meta.get("weapon_default_skill", "attack"))}) '
        f'+ {support_count} support gems across {len(cards)} groups.</p>'
        f'<div class="allocated-grid">{"".join(cards)}</div>'
        '</section>'
    )


def render_skill_order(meta: dict[str, object]) -> str:
    order = meta.get("skill_order")
    if not isinstance(order, dict) or not order:
        return ""

    def render_plan(key: str) -> str:
        plan = order.get(key)
        if not isinstance(plan, dict):
            return ""
        steps = plan.get("steps", []) if isinstance(plan.get("steps"), list) else []
        step_html = []
        for step in steps:
            if not isinstance(step, dict):
                continue
            gems = step.get("gems", []) if isinstance(step.get("gems"), list) else []
            gem_pills = []
            for gem in gems:
                if not isinstance(gem, dict):
                    continue
                kind = str(gem.get("kind", "Support"))
                kind_class = "active" if kind.lower() == "active" else "support"
                gem_pills.append(
                    f'<span class="gem-pill {kind_class}" title="{esc(gem.get("note", ""))}">'
                    f'{skill_icon_html(meta, str(gem.get("name", "?")), kind, "gem-icon-img")}'
                    f'<span>{esc(gem.get("name", "?"))}</span></span>'
                )
            active_name = str(step.get("skill", "Skill"))
            step_icon = skill_icon_html(meta, active_name, "Active", "rotation-icon-img")
            step_html.append(
                '<div class="rotation-step">'
                f'<div class="rotation-num">{esc(step.get("order", ""))}</div>'
                f'<div class="rotation-icon">{step_icon}</div>'
                '<div class="rotation-body">'
                '<div class="rotation-head">'
                f'<strong>{esc(active_name)}</strong>'
                f'<span class="muted">Lv {esc(step.get("gem_level", "?"))} · {esc(step.get("role", ""))}</span>'
                '</div>'
                f'<div class="gem-row">{"".join(gem_pills)}</div>'
                f'<div class="rotation-text"><span class="tag">Use</span>{esc(step.get("rotation", ""))}</div>'
                '</div></div>'
            )
        notes = plan.get("notes", []) if isinstance(plan.get("notes"), list) else []
        notes_html = (
            '<div class="plan-notes"><strong>Notes</strong><ul>'
            + "".join(f"<li>{esc(n)}</li>" for n in notes)
            + "</ul></div>"
            if notes
            else ""
        )
        return (
            '<article class="skill-plan">'
            '<div class="skill-plan-head">'
            f'<h3>{esc(plan.get("title", key.replace("_", " ").title()))}</h3>'
            f'<span class="badge">{len(steps)} steps</span>'
            '</div>'
            f'<p class="skill-summary">{esc(plan.get("summary", ""))}</p>'
            f'{"".join(step_html)}{notes_html}'
            '</article>'
        )

    return (
        '<section class="panel section">'
        '<h2>Skill order - clear and single target</h2>'
        '<p class="muted" style="margin-top:0;font-size:.84rem">Maxroll-style rotation order with skill and support icons. The allocated gem list is in the separate section above; hover a gem pill for its role.</p>'
        '<div class="skill-order-grid">'
        f'{render_plan("clear")}{render_plan("single_target")}'
        '</div>'
        '</section>'
    )


def render_gear(
    items: list[dict[str, object]],
    meta: dict[str, object],
    summary: dict[str, object],
) -> str:
    budget = float(meta.get("budget_ex") or 10)
    item_meta = meta.get("items", {}) if isinstance(meta.get("items"), dict) else {}
    spent = 0.0
    paid_items: list[tuple[str, float]] = []
    slot_buttons: list[str] = []
    rows: list[str] = []
    roll_rows: list[str] = []
    payload: list[dict[str, object]] = []
    area_map = {
        "Weapon 1": "weapon1",
        "Weapon 2": "weapon2",
        "Helmet": "helmet",
        "Body Armour": "body",
        "Gloves": "gloves",
        "Boots": "boots",
        "Ring 1": "ring1",
        "Ring 2": "ring2",
        "Amulet": "amulet",
        "Belt": "belt",
    }
    large_slots = {"Weapon 1", "Weapon 2", "Body Armour", "Helmet", "Boots"}
    for idx, item in enumerate(items):
        name = str(item["name"])
        info = item_meta.get(name, {}) if isinstance(item_meta, dict) else {}
        cost = float(info.get("cost_ex", 0)) if isinstance(info, dict) else 0.0
        source = str(info.get("source", "Unknown")) if isinstance(info, dict) else "Unknown"
        note = str(info.get("note", "")) if isinstance(info, dict) else ""
        icon = str(info.get("icon", "")) if isinstance(info, dict) else ""
        stat_rows = info.get("stats", []) if isinstance(info, dict) and isinstance(info.get("stats"), list) else []
        stats_simple = []
        for stat in stat_rows:
            if isinstance(stat, dict):
                stats_simple.append({"label": str(stat.get("label", "")), "value": str(stat.get("value", ""))})
        stats_tt = "".join(
            f'<li><span class="muted">{esc(x["label"])}:</span> <strong>{esc(x["value"])}</strong></li>'
            for x in stats_simple
        )
        stats_tt_html = f'<ul class="tt-stats">{stats_tt}</ul>' if stats_tt else ""
        icon_html = (
            f'<img class="item-img" src="{esc(icon)}" alt="{esc(name)} item art" loading="lazy">'
            if icon
            else item_icon_svg(slot)
        )
        spent += cost
        if cost > 0:
            paid_items.append((name, cost))
        rarity = str(item["rarity"]).lower()
        rarity_label = str(item["rarity"]).title()
        cost_text = "Self-found" if cost == 0 else f"{cost:g} ex"
        badge_class = rarity if rarity in {"unique", "rare", "magic"} else ""
        slot = str(item.get("slot") or "Unassigned")
        area = area_map.get(slot, "weapon1")
        ilvl = item.get("ilvl")
        ilvl_text = f"iLvl {ilvl}" if ilvl is not None else "iLvl unknown"
        implicits = list(item.get("implicits", []))  # type: ignore[arg-type]
        mods = list(item.get("mods", []))  # type: ignore[arg-type]
        payload.append(
            {
                "slot": slot,
                "name": name,
                "base": str(item["base"]),
                "rarity": rarity_label,
                "ilvl": ilvl_text,
                "implicits": implicits,
                "mods": mods,
                "stats": stats_simple,
                "cost": cost_text,
                "source": source,
                "note": note,
            }
        )
        tooltip_mods = []
        for line in implicits:
            tooltip_mods.append(f'<li class="implicit"><span class="tag">Implicit</span>{esc(line)}</li>')
        for line in mods:
            tooltip_mods.append(f"<li>{esc(line)}</li>")
        tt_stats = "".join(tooltip_mods) if tooltip_mods else '<li class="muted">No modifiers parsed</li>'
        slot_buttons.append(
            f'<div class="inv-slot slot-area-{esc(area)} {"slot-large" if slot in large_slots else ""} rarity-{esc(badge_class)}" '
            f'role="button" tabindex="0" data-index="{idx}" aria-label="{esc(slot)}: {esc(name)}">'
            f'<span class="slot-label">{esc(slot)}</span>'
            f'<span class="item-art-wrap">{icon_html}</span>'
            f'<span class="inv-item-name">{esc(name)}</span>'
            f'<span class="inv-cost">{esc(cost_text)}</span>'
            f'<div class="slot-tooltip"><div class="tt-name">{esc(name)}</div>'
            f'<div class="tt-base">{esc(item["base"])} · {esc(rarity_label)} · {esc(ilvl_text)}</div>'
            f'{stats_tt_html}'
            f'<ul class="tt-mods">{tt_stats}</ul>'
            f'<div class="tt-cost">{esc(cost_text)} · {esc(source)}</div></div>'
            '</div>'
        )
        rows.append(
            f"<tr><td>{esc(slot)}</td><td><strong>{esc(name)}</strong><br><span class=\"muted\">{esc(item['base'])}</span></td>"
            f"<td>{esc(rarity_label)}</td><td class=\"num\">{esc(cost_text)}</td><td>{esc(source)}</td></tr>"
        )
        stat_lines = "<br>".join(
            f'<span class="roll-val">{esc(st["label"])}: {esc(st["value"])}</span>'
            for st in stats_simple
        ) or '<span class="muted">—</span>'
        roll_rows.append(
            f"<tr><td>{esc(slot)}</td><td><strong>{esc(name)}</strong><br><span class=\"muted\">{esc(item['base'])}</span></td><td>{stat_lines}</td></tr>"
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
    char_level = meta.get("character_level")
    level_badge = ""
    if isinstance(char_level, (int, float)):
        max_req = 0
        for item in items:
            info = item_meta.get(str(item["name"]), {}) if isinstance(item_meta, dict) else {}
            req = info.get("level_req", 0) if isinstance(info, dict) else 0
            if isinstance(req, (int, float)):
                max_req = max(max_req, int(req))
        if max_req <= int(char_level):
            level_badge = f'<span class="badge good">All items wearable at Level {int(char_level)}</span>'
        else:
            level_badge = f'<span class="badge warn">Max required level {max_req} exceeds Level {int(char_level)}</span>'
    payload_json = json.dumps(payload, ensure_ascii=True).replace("</", "<\\/")
    script = r'''
(function () {
  const ITEMS = __ITEMS_JSON__;
  const slots = Array.from(document.querySelectorAll(".inv-slot"));
  const details = document.getElementById("item-details");
  let pinned = null;
  function escHtml(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[ch];
    });
  }
  function showItem(index, isPinned) {
    const item = ITEMS[index];
    if (!item || !details) return;
    const icon = slots[index] ? slots[index].querySelector(".item-art-wrap").innerHTML : "";
    const rarityClass = item.rarity.toLowerCase();
    const mods = [];
    item.implicits.forEach(function (line) {
      mods.push("<li class=\"implicit\"><span class=\"tag\">Implicit</span>" + escHtml(line) + "</li>");
    });
    item.mods.forEach(function (line) {
      mods.push("<li>" + escHtml(line) + "</li>");
    });
    const modsHtml = mods.length ? mods.join("") : "<li class=\"muted\">No modifiers parsed</li>";
    const stats = Array.isArray(item.stats) ? item.stats : [];
    const statsHtml = stats.length
      ? "<ul class=\"details-stats\">" + stats.map(function (st) {
          return "<li><span class=\"muted\">" + escHtml(st.label) + ":</span> <strong>" + escHtml(st.value) + "</strong></li>";
        }).join("") + "</ul>"
      : "";
    const noteHtml = item.note ? "<div class=\"details-note\">" + escHtml(item.note) + "</div>" : "";
    const pinLabel = isPinned ? "Pinned" : "Preview — click to pin";
    details.innerHTML =
      "<div class=\"details-head\"><div class=\"details-icon\">" + icon + "</div><div>" +
      "<div class=\"details-title " + escHtml(rarityClass) + "\">" + escHtml(item.name) + "</div>" +
      "<div class=\"details-base\">" + escHtml(item.base) + " · " + escHtml(item.ilvl) + "</div>" +
      "<div class=\"details-meta\"><span class=\"badge " + escHtml(rarityClass) + "\">" + escHtml(item.rarity) + "</span>" +
      "<span class=\"badge\">" + escHtml(item.slot) + "</span><span class=\"badge gold\">" + escHtml(item.cost) + "</span></div>" +
      "</div></div>" + statsHtml + "<ul class=\"details-mods\">" + modsHtml + "</ul>" + noteHtml +
      "<div class=\"details-source\">" + escHtml(item.source) + " · " + pinLabel + "</div>";
  }
  slots.forEach(function (el) {
    const idx = Number(el.dataset.index);
    el.addEventListener("mouseenter", function () { if (pinned === null) showItem(idx, false); });
    el.addEventListener("focus", function () { if (pinned === null) showItem(idx, false); });
    el.addEventListener("click", function () {
      if (pinned === idx) {
        pinned = null;
        slots.forEach(function (s) { s.classList.remove("active"); });
        showItem(idx, false);
      } else {
        pinned = idx;
        slots.forEach(function (s) { s.classList.remove("active"); });
        el.classList.add("active");
        showItem(idx, true);
      }
    });
    el.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        el.click();
      }
    });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      pinned = null;
      slots.forEach(function (s) { s.classList.remove("active"); });
      showItem(0, false);
    }
  });
  showItem(0, false);
})();
'''.replace("__ITEMS_JSON__", payload_json)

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
      {level_badge}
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

<section class="section">
  <div class="inventory-wrap">
    <div class="inventory-panel">
      <div class="inventory-top">
        <div class="inventory-title">Equipment</div>
        <div class="inventory-sub">In-game equipment layout · hover or click a slot to inspect item stats</div>
      </div>
      <div class="equip-stage"><div class="equip-grid">{''.join(slot_buttons)}</div></div>
      <div class="utility-row" aria-label="Utility slots not included in the 10 ex gear plan">
        <span class="utility-slot">Life</span><span class="utility-slot">Mana</span>
        <span class="utility-sep"></span>
        <span class="utility-slot">Charm 1</span><span class="utility-slot">Charm 2</span>
        <span class="utility-slot">Charm 3</span><span class="utility-slot">Charm 4</span>
        <span class="utility-slot">Charm 5</span><span class="utility-slot">Charm 6</span>
      </div>
    </div>
    <aside class="inventory-details" id="item-details" aria-live="polite">
      <div class="details-hint"><strong>Item details</strong><br>Hover or click an equipment slot to inspect its stats.</div>
    </aside>
  </div>
</section>

<section class="panel section">
  <h2>Item stats and rolls</h2>
  <p class="muted" style="margin-top:0;font-size:.82rem">Computed base stats plus selected rolls; hover or click an equipment slot for full modifiers.</p>
  <table class="rolls-table">
    <thead><tr><th>Slot</th><th>Item</th><th>Stats / rolls</th></tr></thead>
    <tbody>{''.join(roll_rows)}</tbody>
  </table>
</section>

<section class="panel section">
  <h2>Budget allocation</h2>
  <div class="budget-bar">{budget_bar}</div>
  <div class="meta-row" style="margin-top:10px">
    {''.join(f'<span class="badge">{esc(name)} · {cost:g} ex</span>' for name, cost in paid_items)}
  </div>
  <p class="muted" style="margin:10px 0 0;font-size:.84rem">Price check: {esc(meta.get("price_checked_at", ""))} · {esc(meta.get("price_sources", ""))}. {esc(meta.get("price_note", ""))}</p>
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

<p class="footer">Generated in English from the PoB2 XML build and summary JSON. Item art is from the poe2db.tw CDN and stored locally under <code>builds/item_icons/</code>; equipment layout follows the Path of Exile 2 inventory screen. Values are simulator outputs unless marked as live market prices.</p>
</div>
<script>{script}</script>'''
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
    allocated_skills_html = render_allocated_skills(meta)
    skill_order_html = render_skill_order(meta)
    if not skill_order_html:
        skill_order_html = (
            '<section class="panel section"><h2>Skills and links</h2>'
            '<table><thead><tr><th>Group</th><th>Gems</th></tr></thead>'
            f'<tbody>{"".join(skill_rows)}</tbody></table>'
            '<p class="muted" style="font-size:.8rem;margin:10px 0 0">Main skill: Viper Strike Lv 12 with Deadly Poison II, Swift Affliction II, and Escalating Poison. Gems are treated as campaign drops/uncut gems and are not counted in the 10 ex gear budget.</p></section>'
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

{allocated_skills_html}
{skill_order_html}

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
