#!/usr/bin/env bash
# Rebuild the local PoE2 toolchain from pinned commits + committed artifacts.
# Prereqs: git, node >= 26, pnpm (or corepack/npx), uv, python3.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
POB4_BASE=62ca9718ecfed6671367c95faf60eec829b8dcd9
POE2BRAIN_COMMIT=444077700e6d770099b2926c48c976c07270ab9a

run_pnpm() {
  if command -v pnpm >/dev/null 2>&1; then
    pnpm "$@"
  elif command -v corepack >/dev/null 2>&1; then
    corepack pnpm "$@"
  else
    npx --yes pnpm@12.16.1 "$@"
  fi
}

# 1. pob4agents: pinned base + local trade-search patch, then build the SEA binary.
if [ ! -d "$ROOT/pob4agents/.git" ]; then
  git clone https://github.com/Path-of-Agents/pob4agents "$ROOT/pob4agents"
fi
cd "$ROOT/pob4agents"
if ! grep -q -- '--ilvl-min' poe2/apps/cli/src/cli/commands/trade/trade.ts; then
  git checkout -B workspace-poe2 "$POB4_BASE"
  for patch in "$ROOT"/tools/patches/*.patch; do
    git am "$patch"
  done
fi
cd poe2
if [ ! -x node_modules/.bin/tsc ]; then
  run_pnpm install --frozen-lockfile
fi
./node_modules/.bin/tsc -b

BUILD_DIR="$(mktemp -d)"
trap 'rm -rf "$BUILD_DIR"' EXIT
(cd apps/cli && node scripts/build-sea.mjs --out-dir "$BUILD_DIR")
mkdir -p "$ROOT/.local/share/pob4agents2/bin" "$ROOT/.local/bin"
install -m 755 "$BUILD_DIR/pob2" "$ROOT/.local/share/pob4agents2/bin/pob2"

cat > "$ROOT/.local/bin/pob2" <<'SH'
#!/bin/sh
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export LD_LIBRARY_PATH="$ROOT/.local/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export POB2_RUNTIME_DIR="${POB2_RUNTIME_DIR:-$ROOT/.local/share/pob4agents2}"
exec "$ROOT/.local/share/pob4agents2/bin/pob2" "$@"
SH
chmod +x "$ROOT/.local/bin/pob2"
"$ROOT/.local/bin/pob2" bootstrap

# 2. Skills for agent hosts (copied from the pinned pob4agents tree).
for host in .agents .claude .dsh; do
  mkdir -p "$ROOT/$host/skills/pob2"
  cp -a "$ROOT/pob4agents/poe2/skill/SKILL.md" "$ROOT/pob4agents/poe2/skill/references" "$ROOT/$host/skills/pob2/"
done

# 3. poe2brain: pinned clone + uv environment + international realm.
if [ ! -d "$ROOT/poe2brain/.git" ]; then
  git clone https://github.com/lifan-builds/poe2brain "$ROOT/poe2brain"
fi
cd "$ROOT/poe2brain"
if ! git cat-file -e "$POE2BRAIN_COMMIT^{commit}" 2>/dev/null; then
  git fetch origin --tags
fi
git checkout "$POE2BRAIN_COMMIT"
if [ ! -d .venv ]; then
  uv sync --frozen
fi
uv run --offline poe2brain init international

echo "Done. Run: source $ROOT/env.sh"
