#!/usr/bin/env bash
# ride_shots.sh  -  pictures from the saddle while riding the bike and the rental scooter (Game.EditorTools.RideCapture, FR 04-17): ahead, down
# at the bar, full lock right and left, in the day, evening and night town (24 pictures), then look_check on them.
# Usage: Tools/game/ride_shots.sh [scenes, e.g. night or day,evening (default all three)] [out dir, default Captures/ride]
# Needs the built, baked and assembled town scenes, and Tools/unity/run_method.sh (license, Xvfb).
# Exit code 1: a picture is missing or BAD (black, not riding, no headlight, bar not at its lock) or look_check fails. The rest is for the eye:
# hands on the grips, nothing cut by the bar at full lock, the road ahead readable at night (roadLuma in the log compares two runs).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
TIMES="${1:-day,evening,night}"; OUT="${2:-$ROOT/Captures/ride}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
timeout "${RIDE_TIMEOUT:-3000}" bash "$ROOT/Tools/unity/run_method.sh" Game.EditorTools.RideCapture.RunPlayBatch -rideTimes "$TIMES" -rideOut "$OUT" ${RIDE_RES:+-rideRes "$RIDE_RES"}
rc=$?; [ $rc -eq 0 ] || echo "ride_shots: capture exit code $rc" >&2
[ -n "$(find "$OUT" -name '*.png' -print -quit)" ] || { echo "ride_shots: no pictures in $OUT" >&2; exit 1; }
python3 "$ROOT/Tools/look_check.py" "$OUT"/*/; lc=$?                      # one folder per scene; look_check does not go into sub-folders
[ $rc -eq 0 ] && exit $lc || exit $rc
