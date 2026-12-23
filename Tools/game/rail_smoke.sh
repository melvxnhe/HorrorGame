#!/usr/bin/env bash
# rail_smoke.sh  -  the scripted ride (Game.RailSmoke, train ride R7) in the LINUX game player: 岩槻 (way up, gate) -> carriage (seat) ->
# 東岩槻 (bench) and back, station -> town -> station by the edge portals in the evening and at 20:00, a called taxi from the museum
# to the station, the last-train taxi, a load and the way to the title during a pull-out. The whole list: the header of Assets/Game/Runtime/Rail/RailSmoke.cs. Default -batchmode
# -nographics (CPU side only; the trains, the ride controller, the scene loads and the card all run). Usage:
#   Tools/game/rail_smoke.sh [HH:MM start clock, default 18:50] [time scale, default 3] [extra player args]
# Needs the Linux game build: Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev
# Prints the RAIL-SMOKE lines; exit code = player exit code (0 = every check passed; 3 = passed, but the log has an exception; 4 = the player ended without a result).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
CLOCK="${1:-18:50}"; SPEED="${2:-3}"; shift $(( $# > 2 ? 2 : $# ))
PLAYER="${PLAYER:-$ROOT/Builds/Linux-Game/Iwatsuki.x86_64}"
[ -x "$PLAYER" ] || { echo "player not found: $PLAYER (build it with GameBuild.BuildLinux)" >&2; exit 2; }
mkdir -p "$ROOT/Logs"; LOG="$ROOT/Logs/rail_smoke_$(date +%Y%m%d_%H%M%S).log"
timeout 2400 "$PLAYER" -batchmode -nographics -logFile "$LOG" -railSmoke -railSmokeClock "$CLOCK" -railSmokeSpeed "$SPEED" "$@"
rc=$?; echo "player exit code $rc (log $LOG)"; grep -E 'RAIL-SMOKE|Exception|NullReference' "$LOG" | head -150
if ! grep -aq 'RAIL-SMOKE total' "$LOG"; then echo "rail_smoke: no result (a build without -ftfDev ignores -railSmoke, or the time ran out; else see the log)" >&2; [ $rc -eq 0 ] && rc=4; fi
# an exception in Update or a coroutine leaves the exit code at 0 (FR 15-3)
source "$ROOT/Tools/unity/log_guard.sh"; if ! ftf_log_guard "$LOG" "rail_smoke"; then [ $rc -eq 0 ] && rc=3; fi
exit $rc
