#!/usr/bin/env bash
# town_smoke.sh  -  a scripted evening in the town (Game.TownSmoke, FR 15-2) in the LINUX game player: title and New Game, first steps, phone,
# bus, bike, taxi, café, save, pause, scooter, a skip past 19:20, loads into the night and the evening town, the station edge and back, the
# 17:00 chime, midnight. All by a virtual keyboard; what every step does and checks: the header of Assets/Game/Runtime/Perf/TownSmoke.cs.
# Usage: Tools/game/town_smoke.sh [steps, e.g. bike,taxi (default all; "all")] [time scale, default 3] [extra player args]
#   default   -batchmode -nographics: the CPU side only, 4 to 7 minutes for all steps (2026-12-22)
#   TOWN_GFX=1  with a picture (software OpenGL under Xvfb, 480x270, below 1 frame a second on a busy machine: one step, limits x 8)
# Needs the Linux game build with the dev tools: Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev
# Its saves and settings go to <out>/town_smoke_run (TOWN_OUT, default Logs/town_smoke), never to the player's folder.
# Prints the FTF-SMOKE lines; exit code = player exit code (0 every check passed, 1 a check failed, 2 the game was not reached or an unknown
# step, 3 passed but the log has an exception, 4 the player ended without a result, e.g. a build without -ftfDev or the time ran out).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
STEPS="${1:-all}"; SPEED="${2:-3}"; shift $(( $# > 2 ? 2 : $# ))
PLAYER="${PLAYER:-$ROOT/Builds/Linux-Game/Iwatsuki.x86_64}"; OUT="${TOWN_OUT:-$ROOT/Logs/town_smoke}"
[ -x "$PLAYER" ] || { echo "player not found: $PLAYER (build it with GameBuild.BuildLinux -ftfDev)" >&2; exit 2; }
mkdir -p "$ROOT/Logs" "$OUT"; LOG="$ROOT/Logs/town_smoke_$(date +%Y%m%d_%H%M%S).log"
ARGS=(-logFile "$LOG" -townSmoke -townSmokeSpeed "$SPEED" -townSmokeOut "$OUT"); [ "$STEPS" = all ] || ARGS+=(-townSmokeSteps "$STEPS")
if [ "${TOWN_GFX:-0}" = 1 ]; then
  timeout "${TOWN_TIMEOUT:-7200}" xvfb-run -a -s "-screen 0 1280x720x24" "$PLAYER" -screen-fullscreen 0 -screen-width 480 -screen-height 270 -force-glcore "${ARGS[@]}" "$@"
else
  timeout "${TOWN_TIMEOUT:-1800}" "$PLAYER" -batchmode -nographics "${ARGS[@]}" "$@"
fi
rc=$?; echo "player exit code $rc (log $LOG)"
grep -aE 'FTF-SMOKE' "$LOG" | cut -c1-600
if ! grep -aqE 'FTF-SMOKE (total|quit)' "$LOG"; then
  [ $rc -eq 124 ] && echo "town_smoke: the time ran out in the step above" >&2 || echo "town_smoke: no result (a build without -ftfDev ignores -townSmoke; else see the log)" >&2
  rc=4
fi
# an exception in Update or a coroutine leaves the exit code at 0 (FR 15-3)
source "$ROOT/Tools/unity/log_guard.sh"; if ! ftf_log_guard "$LOG" "town_smoke"; then [ $rc -eq 0 ] && rc=3; fi
exit $rc
