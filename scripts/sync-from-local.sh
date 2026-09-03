#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"

skills=(
  create-csa-mistake-notes
  grilling
  hatch-pet
  i-have-adhd
  json-canvas
  knowledgebase-ingest
  markdown-to-pptx
  monthly-retrospective-from-dailynote
  obsidian-bases
  obsidian-markdown
  weekly-retrospective-from-dailynote
)

for skill_name in "${skills[@]}"; do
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
done

echo "Synced local skills into $repo_root/skills"
