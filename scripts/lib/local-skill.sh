#!/usr/bin/env bash
# Shared read-only checks for the single-skill comparison and import commands.
prepare_local_skill() {
  if [ "$#" -ne 1 ] || [[ ! "$1" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
    echo "Usage: $0 <managed-skill-name>" >&2
    exit 2
  fi
  skill_name="$1"
  repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
  skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
  if ! [ -f "$repo_root/managed-skills.txt" ] ||
     ! sed -e '/^[[:space:]]*#/d' -e '/^[[:space:]]*$/d' "$repo_root/managed-skills.txt" | LC_ALL=C grep -Fx -- "$skill_name" >/dev/null; then
    echo "Not a managed skill: $skill_name" >&2
    exit 2
  fi
  source_path="$skills_dir/$skill_name"
  target_path="$repo_root/skills/$skill_name"
  for path in "$source_path" "$target_path"; do
    if [ ! -d "$path" ] || [ -L "$path" ] || [ ! -f "$path/SKILL.md" ]; then
      echo "Expected a real skill directory with SKILL.md: $path" >&2
      exit 2
    fi
    # Do not copy links to external files, broken links, or linked subdirectories.
    links="$(find "$path" -type l -print)"
    if [ -n "$links" ]; then
      echo "Symlinks are not supported in skill directories: $path" >&2
      exit 2
    fi
  done
  source_path="$(cd "$source_path" && pwd -P)"
  target_path="$(cd "$target_path" && pwd -P)"
  case "$source_path/" in
    "$target_path/"*) echo "Local and repository skill directories must not overlap." >&2; exit 2 ;;
  esac
  case "$target_path/" in
    "$source_path/"*) echo "Local and repository skill directories must not overlap." >&2; exit 2 ;;
  esac
}
