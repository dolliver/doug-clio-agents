#!/usr/bin/env bash
# usage: agents/scripts/install-kit.sh <target-repo> [--repo|--user]
#   --repo (default): copy AGENTS.md, CLAUDE.md, agents/, .github/copilot-instructions.md, .github/prompts/
#                     (and .claude/settings.json if absent) into the repo; hide them via .git/info/exclude.
#   --user: copy the kit to ~/doug-kit and add "@~/doug-kit/AGENTS.md" to ~/.claude/CLAUDE.md (no repo footprint
#           for Claude); Copilot still needs .github/copilot-instructions.md in the repo, so it adds only that.
# Never overwrites: if a target file exists, it appends an import/link line instead.
set -euo pipefail
KIT="$(cd "$(dirname "$0")/../.." && pwd)"
TARGET="${1:?usage: install-kit.sh <target-repo> [--repo|--user]}"; MODE="${2:---repo}"
TARGET="$(cd "$TARGET" && pwd)"; git -C "$TARGET" rev-parse --git-dir >/dev/null
EXCLUDE="$(git -C "$TARGET" rev-parse --git-path info/exclude)"; [[ "$EXCLUDE" = /* ]] || EXCLUDE="$TARGET/$EXCLUDE"
mkdir -p "$(dirname "$EXCLUDE")"; touch "$EXCLUDE"

exclude() { grep -qxF "$1" "$EXCLUDE" || echo "$1" >> "$EXCLUDE"; }
append_once() { grep -qF "$2" "$1" 2>/dev/null || printf '\n%s\n' "$2" >> "$1"; echo "appended to $1: $2"; }
place() {  # place <src> <dst> <line-to-append-if-dst-exists>
  if [ -e "$2" ]; then append_once "$2" "$3"; else mkdir -p "$(dirname "$2")"; cp -R "$1" "$2"; echo "added $2"; fi
}
copilot() {
  place "$KIT/.github/copilot-instructions.md" "$TARGET/.github/copilot-instructions.md" "Also follow AGENTS.md and agents/README.md (agent kit)."
  exclude ".github/copilot-instructions.md"
}

if [ "$MODE" = "--user" ]; then
  DEST="$HOME/doug-kit"; mkdir -p "$DEST"; cp -Rn "$KIT/." "$DEST/" 2>/dev/null || true
  mkdir -p "$HOME/.claude"; append_once "$HOME/.claude/CLAUDE.md" "@~/doug-kit/AGENTS.md"
  copilot
  echo "User-level install done. Claude reads ~/doug-kit/AGENTS.md everywhere; links in it point to ~/doug-kit/agents/."
  exit 0
fi

[ -e "$TARGET/agents" ] && { echo "refusing: $TARGET/agents already exists"; exit 1; }
cp -R "$KIT/agents" "$TARGET/agents"; echo "added agents/"; exclude "agents/"
place "$KIT/AGENTS.md" "$TARGET/AGENTS.md" "See also agents/README.md and the kit rules in agents/ (agent kit root: this repo's agents/)."
[ -e "$TARGET/AGENTS.md" ] && grep -q "Agent instructions: root file" "$TARGET/AGENTS.md" && exclude "AGENTS.md"
place "$KIT/CLAUDE.md" "$TARGET/CLAUDE.md" "@AGENTS.md"
grep -qx "@AGENTS.md" "$TARGET/CLAUDE.md" && [ "$(wc -l < "$TARGET/CLAUDE.md")" -le 3 ] && exclude "CLAUDE.md"
copilot
if [ ! -e "$TARGET/.github/prompts" ]; then cp -R "$KIT/.github/prompts" "$TARGET/.github/prompts"; exclude ".github/prompts/"; fi
if [ ! -e "$TARGET/.claude/settings.json" ]; then mkdir -p "$TARGET/.claude"; cp "$KIT/.claude/settings.json" "$TARGET/.claude/settings.json"; exclude ".claude/settings.json"; echo "added .claude/settings.json (optional; delete if unwanted)"; fi
for p in .env .wt/ "*.db" .venv/ projects/ agent-control/; do exclude "$p"; done   # projects/ + agent-control/ = artefacts and coordination in the main checkout, never committed
echo "Repo-level install done. Hidden from commits via $EXCLUDE (files that already existed and were appended to are NOT hidden; review them)."
