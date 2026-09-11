#!/usr/bin/env bash
# Import one explicitly selected local skill into the repository.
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

source_path="$skills_dir/$skill_name"
target_path="$repo_root/skills/$skill_name"
if [ ! -d "$source_path" ]; then
  echo "Local skill is missing: $source_path" >&2
  exit 1
fi

temp_dir="$(mktemp -d "${TMPDIR:-/tmp}/codex-skill-import.XXXXXX")"
trap 'rm -rf "$temp_dir"' EXIT
cp -R "$source_path" "$temp_dir/$skill_name"
find "$temp_dir/$skill_name" -name .DS_Store -type f -delete

cp -R "$target_path" "$temp_dir/original-skill"
rm -rf "$target_path"
mv "$temp_dir/$skill_name" "$target_path"

if ! "$repo_root/scripts/validate.sh"; then
  rm -rf "$target_path"
  mv "$temp_dir/original-skill" "$target_path"
  echo "Import failed validation; restored the repository version of $skill_name." >&2
  exit 1
fi
echo "Imported $skill_name from $source_path"
