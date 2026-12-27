#!/bin/zsh
# Sends the latest rules, scripts, code and voice folder to the GitHub repo, which is PUBLIC since 2026-12-26: anyone can read what is sent.
# Usage: zsh "Project files/backup/backup.sh"
set -e
cd "${0:A:h}/../.."
export PATH="$HOME/.local/gh/bin:$PATH"
M="$HOME/.claude/projects/$(pwd | sed 's/[^A-Za-z0-9]/-/g')/memory"
if [ -d "$M" ]; then mkdir -p "Project files/backup/claude-memory"; cp "$M"/*.md "Project files/backup/claude-memory/"; fi
git add -A
# Stop if something looks like a password or key, or a file is too big for GitHub.
if git diff --cached | grep -qE '^\+.*(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|hf_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY)'; then
  echo "STOPPED: something looks like a secret key. Nothing was sent."; exit 1; fi
big=$(git diff --cached --name-only --diff-filter=AM -z | while IFS= read -r -d '' f; do [ $(stat -f %z "$f") -gt 50000000 ] && echo "$f"; done; true)
[ -z "$big" ] || { echo "STOPPED: too big: $big"; exit 1; }
git diff --cached --quiet && echo "No new changes." || git commit -q -m "Backup $(date +%F\ %H:%M)"
git push -q origin main && echo "Backup sent."
