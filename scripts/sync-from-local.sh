#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"

catalog_path="$repo_root/managed-skills.txt"
if [ ! -f "$catalog_path" ]; then
  echo "Missing managed skill catalog: $catalog_path" >&2
  exit 1
fi

while IFS= read -r skill_name || [ -n "$skill_name" ]; do
  [[ -z "$skill_name" || "$skill_name" == \#* ]] && continue

  if [[ "$skill_name" == */* || "$skill_name" == .* ]]; then
    echo "Invalid skill name in catalog: $skill_name" >&2
    exit 1
  fi

  source_path="$skills_dir/$skill_name"
  target_path="$repo_root/skills/$skill_name"

  if [ ! -d "$source_path" ]; then
    echo "Skipping missing skill: $source_path" >&2
    continue
  fi

  rm -rf "$target_path"
  mkdir -p "$(dirname "$target_path")"
  cp -R "$source_path" "$target_path"
  find "$target_path" -name .DS_Store -delete
done < "$catalog_path"

echo "Synced local skills into $repo_root/skills"
