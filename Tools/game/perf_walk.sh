#!/usr/bin/env bash
# perf_walk.sh  -  the perf walk (Game.PerfWalk, Living Iwatsuki M0) in the LINUX game player under Xvfb (software OpenGL, no GPU).
# In the cloud container only the CPU side means something (default: -batchmode -nographics; PERF_GFX=1 renders with software GL) (main-thread ms, GC bytes, town-life ms); frame rate is the human's
# Windows run (Tools/game/perf_walk.bat, HUMAN_TODO). Usage:
#   Tools/game/perf_walk.sh [outDir (default Captures/perf/<timestamp>)] [scene: evening|night (default evening)] [WxH (default 1280x720)] [extra player args]
# Needs the Linux game build: Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev (development build: draw-call and
# GC counters only exist there). Prints the PERF-WALK lines; exit code = player exit code.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/Captures/perf/$(date +%Y%m%d_%H%M%S)}"; SCENE="${2:-evening}"; RES="${3:-1280x720}"; shift $(( $# > 3 ? 3 : $# ))
PLAYER="${PLAYER:-$ROOT/Builds/Linux-Game/Iwatsuki.x86_64}"
[ -x "$PLAYER" ] || { echo "player not found: $PLAYER (build it with GameBuild.BuildLinux)" >&2; exit 2; }
mkdir -p "$OUT" "$ROOT/Logs"
W="${RES%%x*}"; H="${RES##*x}"; LOG="$ROOT/Logs/perf_walk_${SCENE}_$(date +%Y%m%d_%H%M%S).log"
if [ "${PERF_GFX:-0}" = 1 ]; then   # with rendering: software OpenGL is many seconds per frame here, only useful for a few frames
  xvfb-run -a -s "-screen 0 2560x1440x24" "$PLAYER" -screen-fullscreen 0 -screen-width "$W" -screen-height "$H" -force-glcore \
    -logFile "$LOG" -perfWalk "$OUT" -perfScene "$SCENE" -perfRes "$RES" "$@"
else                                # default in the cloud: no rendering (-batchmode -nographics): the CPU side of the game and of
  "$PLAYER" -batchmode -nographics \
    -logFile "$LOG" -perfWalk "$OUT" -perfScene "$SCENE" "$@"   # the town-life systems; draw calls read 0 (H26 measures them on Windows)
fi
rc=$?; echo "player exit code $rc (log $LOG)"; grep -E 'PERF-WALK|Exception|NullReference' "$LOG" | head -60
source "$ROOT/Tools/unity/log_guard.sh"; if ! ftf_log_guard "$LOG" "perf_walk"; then [ $rc -eq 0 ] && rc=3; fi
exit $rc
