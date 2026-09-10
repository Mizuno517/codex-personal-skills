#!/usr/bin/env bash
# Validate the repository's managed-skill catalog and its skill definitions.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
catalog_path="$repo_root/managed-skills.txt"
skills_root="$repo_root/skills"
temp_dir="$(mktemp -d "${TMPDIR:-/tmp}/codex-skills-validate.XXXXXX")"
trap 'rm -rf "$temp_dir"' EXIT

failures=0
warnings=0

error() {
  echo "ERROR: $*" >&2
  failures=$((failures + 1))
}

warning() {
  echo "WARNING: $*" >&2
  warnings=$((warnings + 1))
}

if [ ! -f "$catalog_path" ]; then
  error "Missing managed skill catalog: $catalog_path"
  exit 1
fi

if [ ! -d "$skills_root" ]; then
  error "Missing skills directory: $skills_root"
  exit 1
fi

catalog_entries="$temp_dir/catalog-entries"
sed -e '/^[[:space:]]*#/d' -e '/^[[:space:]]*$/d' "$catalog_path" > "$catalog_entries"

while IFS= read -r skill_name || [ -n "$skill_name" ]; do
  if [[ ! "$skill_name" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
    error "Invalid skill name in catalog: $skill_name"
  fi
done < "$catalog_entries"

if ! LC_ALL=C sort -c "$catalog_entries" 2>/dev/null; then
  error "managed-skills.txt entries must be sorted"
fi

if [ "$(LC_ALL=C sort -u "$catalog_entries" | wc -l | tr -d ' ')" != "$(wc -l < "$catalog_entries" | tr -d ' ')" ]; then
  error "managed-skills.txt contains duplicate entries"
fi

directory_entries="$temp_dir/directory-entries"
find "$skills_root" -mindepth 1 -maxdepth 1 -type d -exec basename {} \; | LC_ALL=C sort > "$directory_entries"

if ! diff -u "$catalog_entries" "$directory_entries"; then
  error "Catalog entries and skills/ directories must match exactly"
fi

while IFS= read -r skill_name || [ -n "$skill_name" ]; do
  skill_path="$skills_root/$skill_name"
  skill_file="$skill_path/SKILL.md"

  if [ ! -f "$skill_file" ]; then
    error "Missing SKILL.md for catalog entry: $skill_name"
    continue
  fi

  if ! ruby -ryaml -e '
    path, expected_name = ARGV
    contents = File.read(path)
    frontmatter = contents.match(/\A---[ \t]*\r?\n(.*?)^---[ \t]*\r?$/m)&.[](1)
    abort "missing YAML frontmatter" unless frontmatter
    document = YAML.safe_load(frontmatter, permitted_classes: [], aliases: false)
    abort "frontmatter must be a mapping" unless document.is_a?(Hash)
    name = document["name"]
    description = document["description"]
    abort "missing name" unless name.is_a?(String) && !name.empty?
    abort "name does not match directory" unless name == expected_name
    abort "missing description" unless description.is_a?(String) && !description.strip.empty?
  ' "$skill_file" "$skill_name"; then
    error "Invalid YAML frontmatter in ${skill_file#$repo_root/}"
  fi
done < "$catalog_entries"

while IFS= read -r path; do
  error "Unexpected .DS_Store file: ${path#$repo_root/}"
done < <(find "$skills_root" -name .DS_Store -type f -print)

while IFS= read -r path; do
  if [ ! -x "$path" ]; then
    error "Script is not executable: ${path#$repo_root/}"
  fi
  case "$path" in
    *.sh)
      if ! bash -n "$path"; then
        error "Shell syntax error: ${path#$repo_root/}"
      fi
      ;;
  esac
done < <(find "$repo_root/scripts" "$skills_root" -path '*/scripts/*' -type f -print)

if rg -n --glob 'SKILL.md' '/Users/' "$skills_root" >/dev/null; then
  warning "Absolute /Users/ paths found in SKILL.md files; consider configuration variables before sharing this repository"
fi

if [ "$failures" -gt 0 ]; then
  echo "Validation failed with $failures error(s) and $warnings warning(s)." >&2
  exit 1
fi

result="Validation passed for $(wc -l < "$catalog_entries" | tr -d ' ') managed skill(s)"
if [ "$warnings" -gt 0 ]; then
  result="$result with $warnings warning(s)"
fi
echo "$result."
