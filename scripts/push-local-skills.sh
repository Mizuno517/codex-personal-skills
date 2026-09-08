#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

if [ "$#" -gt 1 ]; then
  echo "Usage: $0 [commit-message]" >&2
  exit 1
fi

if [ "$(git branch --show-current)" != "main" ]; then
  echo "Stopped: the skills repository must be on main." >&2
  exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
  echo "Stopped: the skills repository has uncommitted changes: $repo_root" >&2
  git status --short
  exit 1
fi

git fetch origin main
if [ "$(git rev-parse HEAD)" != "$(git rev-parse refs/remotes/origin/main)" ]; then
  echo "Stopped: local main and origin/main differ. Reconcile them in $repo_root, then retry." >&2
  exit 1
fi

bash "$repo_root/scripts/sync-from-local.sh"
git add -- managed-skills.txt skills/
if git diff --cached --quiet; then
  echo "No skill changes to commit."
  exit 0
fi

git diff --cached --check
git diff --cached --stat
git commit -m "${1:-Sync custom skills from local Codex installation}"
if ! git push origin HEAD:main; then
  echo "Push failed; the local commit is preserved. Check the remote, then retry git push origin main in $repo_root." >&2
  exit 1
fi
