#!/usr/bin/env bash
# Compare the repository (left/-) with the local installation (right/+).
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/local-skill.sh"
prepare_local_skill "$@"
# diff returns 0 for equal, 1 for differences, and 2 for an error.
diff -ru -x .DS_Store "$target_path" "$source_path"
