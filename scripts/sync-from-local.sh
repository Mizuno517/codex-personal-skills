#!/usr/bin/env bash
# Keep old shortcuts from silently running a bulk import.
set -euo pipefail
echo "Removed: bulk local import is no longer supported. Use scripts/diff-local.sh <skill-name>, then scripts/import-local.sh <skill-name>." >&2
exit 1
