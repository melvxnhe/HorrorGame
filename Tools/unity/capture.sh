#!/usr/bin/env bash
# Capture a named set (see LookLab.EditorTools.LookCapture.Sets) with the Editor in batch mode and list the files.
# Usage: Tools/unity/capture.sh <set> [extra args: -ftfRes 1920x1080 | -ftfOnly <substring> | -ftfOut <dir>]
# Output: Captures/<set>/<scene>_<timeOfDay>_<state>_<pose>_<W>x<H>.png + .json (sidecar for Tools/look_check.py).
# Then:   python3 Tools/look_check.py Captures/<set>/
set -uo pipefail
[ "$#" -ge 1 ] || { echo "usage: $0 <set> [extra args]" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SET="$1"; shift
"$HERE/run_method.sh" LookLab.EditorTools.LookCapture.CaptureSet -ftfSet "$SET" "$@"
CODE=$?
OUT="$(cd "$HERE/../.." && pwd)/Captures/$SET"
echo "--- files in $OUT ---"
ls -l "$OUT" 2>/dev/null || echo "(none)"
exit "$CODE"
