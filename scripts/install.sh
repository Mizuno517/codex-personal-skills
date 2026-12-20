#!/usr/bin/env bash
set -euo pipefail
# CDPATH makes cd print the directory it found, which would corrupt $(cd ...).
unset CDPATH

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
exec python3 -B "$repo_root/scripts/lib/install_skills.py" "$@"
