#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
catalog_path="$repo_root/managed-skills.txt"

if [ "$#" -gt 0 ]; then
  echo "Usage: $0" >&2
  exit 1
fi

"$repo_root/scripts/validate.sh"

mkdir -p "$skills_dir"

while IFS= read -r skill_name || [ -n "$skill_name" ]; do
  [[ -z "$skill_name" || "$skill_name" == \#* ]] && continue
  skill_path="$repo_root/skills/$skill_name"
  rm -rf "$skills_dir/$skill_name"
  cp -R "$skill_path" "$skills_dir/$skill_name"
done < "$catalog_path"

echo "Installed skills to $skills_dir"
