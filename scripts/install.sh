#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$repo_root/scripts/lib/local-skill.sh"
catalog_path="$repo_root/managed-skills.txt"

target="codex"
if [ "$#" -eq 2 ] && [ "$1" = "--target" ]; then
  target="$2"
elif [ "$#" -gt 0 ]; then
  echo "Usage: $0 [--target codex|claude]" >&2
  exit 1
fi
skills_dir="$(target_skills_dir "$target")" || exit 1

# Check before validation and mkdir so a bad target never touches the repository.
source_root="$(physical_path "$repo_root/skills")" || exit 1
install_root="$(physical_path "$skills_dir")" || exit 1
( reject_overlap "$source_root" "$install_root" "Repository and installation skill directories must not overlap." ) || exit 1

"$repo_root/scripts/validate.sh"

mkdir -p "$skills_dir"

while IFS= read -r skill_name || [ -n "$skill_name" ]; do
  [[ -z "$skill_name" || "$skill_name" == \#* ]] && continue
  skill_path="$repo_root/skills/$skill_name"
  rm -rf "$skills_dir/$skill_name"
  cp -R "$skill_path" "$skills_dir/$skill_name"
done < "$catalog_path"

echo "Installed skills to $skills_dir"
