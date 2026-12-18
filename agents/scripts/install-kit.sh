#!/usr/bin/env bash
# usage: agents/scripts/install-kit.sh <target-repo> [--repo|--update|--user]
#   --repo (default): copy AGENTS.md, CLAUDE.md, agents/, .github/copilot-instructions.md, .github/prompts/
#                     (and .claude/settings.json if absent) into the repo; hide them via .git/info/exclude.
#   --update: refresh an earlier --repo install. Replaces only untracked, kit-made files (old copies go to .kit-backup/),
#             keeps the filled-in agents/PROJECT_SETUP.md, never touches projects/, agent-control/, app code or tracked files.
#   --user: copy the kit to ~/doug-kit and add "@~/doug-kit/AGENTS.md" to ~/.claude/CLAUDE.md (no repo footprint
#           for Claude); Copilot still needs .github/copilot-instructions.md in the repo, so it adds only that.
# Never overwrites: if a target file exists, it appends an import/link line instead.
set -euo pipefail
KIT="$(cd "$(dirname "$0")/../.." && pwd)"
TARGET="${1:?usage: install-kit.sh <target-repo> [--repo|--update|--user]}"; MODE="${2:---repo}"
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

if [ "$MODE" = "--update" ]; then
  [ "$KIT" != "$TARGET" ] || { echo "refusing: run this from the kit clone, not from the installed copy"; exit 1; }
  [ -f "$TARGET/agents/PROJECT_SETUP.md" ] && [ -d "$TARGET/agents/shared" ] || { echo "refusing: no earlier kit install in $TARGET/agents; use --repo"; exit 1; }
  BACKUP="$TARGET/.kit-backup/$(date +%Y%m%d-%H%M%S)-$$"; n=0
  for p in .kit-backup/ projects/ agent-control/; do exclude "$p"; done
  kit_made() {  # is the existing file ours? (a file of theirs that only got a link line appended is not)
    case "$1" in
      agents/*) return 0 ;;
      AGENTS.md) grep -q "Agent instructions: root file" "$TARGET/$1" ;;
      CLAUDE.md) grep -qx "@AGENTS.md" "$TARGET/$1" && [ "$(wc -l < "$TARGET/$1")" -le 3 ] ;;
      .github/copilot-instructions.md) grep -q "^# Copilot instructions" "$TARGET/$1" && grep -q "agents/README.md" "$TARGET/$1" && ! grep -q "(agent kit)" "$TARGET/$1" ;;
      .github/prompts/*) grep -qxF ".github/prompts/" "$EXCLUDE" ;;
    esac
  }
  while IFS= read -r f; do
    dst="$TARGET/$f"
    if git -C "$TARGET" ls-files --error-unmatch "$f" >/dev/null 2>&1; then echo "skipped (tracked by the repo): $f"; continue; fi
    if [ -L "$dst" ]; then echo "skipped (symlink): $f"; continue; fi
    if [ -e "$dst" ]; then
      cmp -s "$KIT/$f" "$dst" && continue
      if [ "$f" = "agents/PROJECT_SETUP.md" ]; then
        cp -p "$KIT/$f" "$TARGET/agents/PROJECT_SETUP.new.md"; echo "kept your agents/PROJECT_SETUP.md; new version beside it: agents/PROJECT_SETUP.new.md (copy over what you need, then delete it)"; continue
      fi
      kit_made "$f" || { echo "skipped (not made by the kit): $f"; continue; }
      mkdir -p "$(dirname "$BACKUP/$f")"; cp -p "$dst" "$BACKUP/$f"
    elif [[ "$f" = .github/prompts/* ]] && [ -d "$TARGET/.github/prompts" ] && ! grep -qxF ".github/prompts/" "$EXCLUDE"; then continue
    fi
    mkdir -p "$(dirname "$dst")"; cp -p "$KIT/$f" "$dst"; n=$((n + 1)); echo "updated $f"
  done < <(cd "$KIT" && find AGENTS.md CLAUDE.md agents .github/copilot-instructions.md .github/prompts -type f ! -path '*/__pycache__/*' | sort)
  (cd "$TARGET" && find agents -type f ! -path '*/__pycache__/*' ! -name PROJECT_SETUP.new.md | sort) | while IFS= read -r f; do [ -e "$KIT/$f" ] || echo "left alone (not in the new kit): $f"; done
  echo "Update done: $n file(s) written.$([ -d "$BACKUP" ] && echo " Replaced versions: $BACKUP")"
  echo "Next, in $TARGET: agents/scripts/wt.py migrate && agents/scripts/wt-sync-kit --all && agents/scripts/wt.py check"
  echo "migrate moves every old EVIDENCE.md into evidence_tracking_log.md, word for word, and starts a new EVIDENCE.md that lists what is missing. Then fill it: wt.py fresh + wt.py api (agents/shared/EVIDENCE.md). Set WT_SEED_CMD in agents/PROJECT_SETUP.md section 6."
  exit 0
fi
case "$MODE" in --repo) ;; *) echo "unknown option $MODE; use --repo, --update or --user"; exit 1 ;; esac

[ -e "$TARGET/agents" ] && { echo "refusing: $TARGET/agents already exists. If it is an earlier install of this kit, use --update"; exit 1; }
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
