#!/usr/bin/env bash
# Dev helper (M2): rebuild the evening set and capture the debug views. Usage: Tools/unity/dev_cycle.sh [capture-set] [extra capture args]
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SET="${1:-evdebug}"; shift || true
"$HERE/run_method.sh" LookLab.EditorTools.SetBuilder.BuildEveningBatch | grep -E "FTF-(CHECK|BUILD)|exit code"
"$HERE/capture.sh" "$SET" -ftfRes 1920x1080 "$@" | grep -E "FTF-CAPTURE (ok|BAD|done)|exit code"
