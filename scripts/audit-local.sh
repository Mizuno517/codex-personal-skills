#!/usr/bin/env bash
# Audit all managed skills without changing either tree.
set -euo pipefail
exec python3 -B "$(dirname "${BASH_SOURCE[0]}")/lib/audit_local.py" "$@"
