#!/usr/bin/env bash
# Explicitly import exactly one managed skill; never commit or push.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/local-skill.sh"
prepare_local_skill "$@"

"$repo_root/scripts/validate.sh"
# Stage on the same filesystem so replacement uses rename, not recursive copy.
stage_dir="$(mktemp -d "$repo_root/.skill-import.XXXXXX")"
cleanup() {
  if [ -d "$stage_dir/original" ] && [ ! -e "$target_path" ]; then
    mv "$stage_dir/original" "$target_path" || {
      echo "Restore failed; original skill preserved at $stage_dir/original" >&2
      return 1
    }
  fi
  rm -rf "$stage_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -p "$stage_dir/skills" "$stage_dir/scripts"
cp -R "$source_path" "$stage_dir/skills/$skill_name"
find "$stage_dir/skills/$skill_name" -name .DS_Store -type f -delete
cp "$repo_root/scripts/validate.sh" "$stage_dir/scripts/validate.sh"
printf '%s\n' "$skill_name" > "$stage_dir/managed-skills.txt"
# Validate the complete candidate before moving the existing repository skill.
"$stage_dir/scripts/validate.sh"
if diff -qr "$target_path" "$stage_dir/skills/$skill_name" >/dev/null; then
  echo "No changes to import: $skill_name"
  exit 0
fi
mv "$target_path" "$stage_dir/original"
mv "$stage_dir/skills/$skill_name" "$target_path"
echo "Imported $skill_name. Review git diff and validate before committing."
