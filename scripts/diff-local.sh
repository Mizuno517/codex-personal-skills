#!/usr/bin/env bash
# Compare one managed skill in this repository with its installed local copy.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
catalog_path="$repo_root/managed-skills.txt"

if [ "$#" -ne 1 ]; then
  echo "Usage: $0 <skill-name>" >&2
  exit 1
fi

skill_name="$1"
if ! grep -Fxq "$skill_name" "$catalog_path"; then
  echo "Skill is not listed in managed-skills.txt: $skill_name" >&2
  exit 1
fi

repo_skill="$repo_root/skills/$skill_name"
local_skill="$skills_dir/$skill_name"
if [ ! -d "$local_skill" ]; then
  echo "Local skill is missing: $local_skill" >&2
  exit 1
fi

set +e
diff -ru --exclude=.DS_Store "$repo_skill" "$local_skill"
result=$?
set -e

case "$result" in
  0) echo "No differences: $skill_name" ;;
  1) echo "Differences found: $skill_name" ;;
  *) echo "Could not compare: $skill_name" >&2; exit "$result" ;;
esac
