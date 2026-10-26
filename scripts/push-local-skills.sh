#!/usr/bin/env bash
# Keep old shortcuts from silently importing, committing, or pushing to main.
set -euo pipefail
echo "Removed: automatic local import and push is no longer supported. Use scripts/diff-local.sh <skill-name> and scripts/import-local.sh <skill-name>, then review, validate, commit and push on a work branch." >&2
exit 1
