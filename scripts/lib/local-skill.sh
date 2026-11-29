#!/usr/bin/env bash
# Shared checks for installation, single-skill comparison and import commands.

# CDPATH makes cd print the directory it found, which would corrupt $(cd ...).
unset CDPATH

# Print the physical path of an existing directory, or fail.
physical_dir() {
  local path
  path="$(cd -P -- "$1" && pwd -P)" || return 2
  # Newlines are valid in directory names, so only require an absolute path.
  if [[ "$path" != /* ]]; then
    echo "Could not resolve directory: $1" >&2
    return 2
  fi
  printf '%s\n' "$path"
}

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

# Print the physical path of the nearest existing directory at or above a path.
existing_ancestor() {
  local path="$1"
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
    path="$(dirname "$path")"
  done
  # -P resolves ".." after symlinks the same way as rm and cp do.
  physical_dir "$path"
}

# Succeed when existing directory $1 is $2 or inside it. Compare device and
# inode (-ef), not strings, so case-insensitive aliases are detected.
directory_within() {
  local path
  path="$(physical_dir "$1")" || return 2
  while :; do
    [ "$path" -ef "$2" ] && return 0
    [ "$path" = "/" ] && return 1
    path="$(dirname "$path")"
  done
}

# Exit 2 when existing directory $1 is $2 or inside it, or when either path
# cannot be resolved. A resolution failure never counts as "no overlap".
reject_within() {
  local status=0
  directory_within "$1" "$2" || status=$?
  case "$status" in
    1) return 0 ;;
    0) echo "$3" >&2 ;;
    *) echo "Could not check directory overlap: $1" >&2 ;;
  esac
  exit 2
}

# Fail when the installation root and repository skills root are the same
# directory or one contains the other. A missing installation root cannot
# contain the repository, so only its nearest existing ancestor is checked.
reject_root_overlap() {
  local repository="$1" installation="$2" anchor message
  message="Repository and installation skill directories must not overlap."
  anchor="$(existing_ancestor "$installation")" || exit 2
  reject_within "$anchor" "$repository" "$message"
  if [ -d "$installation" ]; then
    reject_within "$repository" "$installation" "$message"
  fi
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
  # Check the roots before adding the skill name; nested roots can hide overlap.
  reject_root_overlap "$repo_root/skills" "$skills_dir"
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
  source_path="$(physical_dir "$source_path")" || exit 2
  target_path="$(physical_dir "$target_path")" || exit 2
  reject_within "$source_path" "$target_path" "Local and repository skill directories must not overlap."
  reject_within "$target_path" "$source_path" "Local and repository skill directories must not overlap."
}
