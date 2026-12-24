#!/usr/bin/env bash
# render_census.sh  -  what the renderer draws at 8 places x 8 directions (Game.RenderCensus, FR 12-6) in the LINUX game player under Xvfb
# with software OpenGL. The counts do not depend on the machine, so this container can compare versions (frame rate cannot be judged here:
# render_census.bat on Windows). About 200 slow frames, 5 to 15 minutes. Usage:
#   Tools/game/render_census.sh [out.json (default Captures/perf/render_census_<time>.json)] [extra player args, e.g. -censusScene night]
#   BASE=<file>            compare with this result (default Tools/game/render_census_baseline.json when it exists), TOL=<per cent, default 10>
#   SAVE_BASELINE=1        write the result to Tools/game/render_census_baseline.json (then commit it; say in the commit what changed)
# Needs the Linux DEVELOPMENT build: Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev
# Exit code: the player's (2 = could not run, 3 = exception), 3 = bad log line, 1 = a counter grew by more than TOL.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT="${1:-$ROOT/Captures/perf/render_census_$STAMP.json}"; shift $(( $# > 1 ? 1 : $# ))
BASELINE="$HERE/render_census_baseline.json"; BASE="${BASE:-$BASELINE}"
PLAYER="${PLAYER:-$ROOT/Builds/Linux-Game/Iwatsuki.x86_64}"
[ -x "$PLAYER" ] || { echo "player not found: $PLAYER (build it with GameBuild.BuildLinux -ftfDev)" >&2; exit 2; }
command -v xvfb-run >/dev/null || { echo "xvfb-run not installed" >&2; exit 2; }
mkdir -p "$(dirname "$OUT")" "$ROOT/Logs"; LOG="$ROOT/Logs/render_census_$STAMP.log"
timeout "${LIMIT:-3600}" xvfb-run -a -s "-screen 0 1280x720x24" "$PLAYER" -screen-fullscreen 0 -screen-width 640 -screen-height 360 -force-glcore \
  -logFile "$LOG" -renderCensus "$OUT" -censusRes 640x360 "$@"
rc=$?; echo "player exit code $rc (log $LOG)"; grep -E 'RENDER-CENSUS' "$LOG" | tail -14
source "$ROOT/Tools/unity/log_guard.sh"; if ! ftf_log_guard "$LOG" "render_census"; then [ $rc -eq 0 ] && rc=3; fi
[ $rc -eq 0 ] || exit $rc
if [ "${SAVE_BASELINE:-0}" = 1 ]; then cp "$OUT" "$BASELINE"; echo "baseline written: $BASELINE"; python3 "$HERE/render_census.py" "$OUT"; exit $?; fi
if [ -f "$BASE" ]; then python3 "$HERE/render_census.py" "$OUT" "$BASE" --tol "${TOL:-10}"; else python3 "$HERE/render_census.py" "$OUT"; fi
