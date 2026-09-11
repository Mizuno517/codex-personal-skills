#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
catalog_path="$repo_root/managed-skills.txt"

case "$#" in
  0) ;;
  2)
    if [ "$1" != "--skill" ]; then
      echo "Usage: $0 [--skill <skill-name>]" >&2
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 [--skill <skill-name>]" >&2
    exit 1
    ;;
esac

"$repo_root/scripts/validate.sh"

mkdir -p "$skills_dir"

requested_skill=""
if [ "$#" -eq 2 ]; then
  requested_skill="$2"
  if ! grep -Fxq "$requested_skill" "$catalog_path"; then
    echo "Skill is not listed in managed-skills.txt: $requested_skill" >&2
    exit 1
  fi
fi

while IFS= read -r skill_name || [ -n "$skill_name" ]; do
  [[ -z "$skill_name" || "$skill_name" == \#* ]] && continue
  if [ -n "$requested_skill" ] && [ "$skill_name" != "$requested_skill" ]; then
    continue
  fi
  skill_path="$repo_root/skills/$skill_name"
  rm -rf "$skills_dir/$skill_name"
  cp -R "$skill_path" "$skills_dir/$skill_name"
done < "$catalog_path"

if [ -n "$requested_skill" ]; then
  echo "Installed $requested_skill to $skills_dir"
else
  echo "Installed managed skills to $skills_dir"
fi
