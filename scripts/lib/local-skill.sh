#!/usr/bin/env bash
# Shared checks for installation, single-skill comparison and import commands.

# Print the installation skills directory for an agent target.
target_skills_dir() {
  case "$1" in
    codex) printf '%s\n' "${CODEX_HOME:-$HOME/.codex}/skills" ;;
    claude) printf '%s\n' "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" ;;
    *)
      echo "Invalid --target: $1 (expected codex or claude)" >&2
      return 2
      ;;
  esac
}

# Print a physical path, resolving the nearest existing ancestor of a missing path.
physical_path() {
  local path="$1" suffix="" base
  while [ ! -d "$path" ]; do
    if [ -e "$path" ] || [ -L "$path" ]; then
      echo "Expected a directory or a missing path: $path" >&2
      return 2
    fi
    # Missing components cannot be resolved, so ".." could escape the overlap check.
    case "$(basename "$path")" in
      . | ..)
        echo "Missing path must not contain . or ..: $1" >&2
        return 2
        ;;
    esac
    suffix="/$(basename "$path")$suffix"
    path="$(dirname "$path")"
  done
  base="$(cd "$path" && pwd -P)" || return 2
  [ "$base" = "/" ] && base=""
  printf '%s%s\n' "$base" "$suffix"
}

# Fail when either physical directory equals or contains the other.
reject_overlap() {
  case "$1/" in
    "$2/"*) echo "$3" >&2; exit 2 ;;
  esac
  case "$2/" in
    "$1/"*) echo "$3" >&2; exit 2 ;;
  esac
}

prepare_local_skill() {
  local target="codex"
  if [ "${1:-}" = "--target" ] && [ "$#" -ge 2 ]; then
    target="$2"
    shift 2
  fi
  if [ "$#" -ne 1 ] || [[ ! "$1" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
    echo "Usage: $0 [--target codex|claude] <managed-skill-name>" >&2
    exit 2
  fi
  skill_name="$1"
  repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
  skills_dir="$(target_skills_dir "$target")" || exit 2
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
  reject_overlap "$source_path" "$target_path" "Local and repository skill directories must not overlap."
}
