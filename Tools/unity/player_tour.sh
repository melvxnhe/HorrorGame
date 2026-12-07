#!/usr/bin/env bash
# Functional key tour of the LINUX player under Xvfb (software OpenGL): synthetic key presses drive the real Look Lab debug keys
# (LookLabPlayerTour): F1 panel, rig fades, presets, layers, AO/bloom, death stack, UI demos F2-F8, fixed clock, F12, N, M.
# Usage: Tools/unity/player_tour.sh [outDir (default Captures/player-tour)] [WxH (default 1280x720)]
# Prints the FTF-TOUR lines of the player log; exit code = player exit code (0 = every check passed).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/Captures/player-tour}"; RES="${2:-1280x720}"
PLAYER="${PLAYER:-$ROOT/Builds/Linux/LookLab.x86_64}"; GFX_ARG="${GFX_ARG:--force-glcore}"
[ -x "$PLAYER" ] || { echo "player not found: $PLAYER (run Tools/unity/build.sh linux)" >&2; exit 2; }
mkdir -p "$OUT" "$ROOT/Logs"
W="${RES%%x*}"; H="${RES##*x}"; LOG="$ROOT/Logs/player_tour_$(date +%Y%m%d_%H%M%S).log"
xvfb-run -a -s "-screen 0 2560x1440x24" "$PLAYER" -screen-fullscreen 0 -screen-width "$W" -screen-height "$H" "$GFX_ARG" -logFile "$LOG" -ftfKeyTour "$OUT"
rc=$?; echo "player exit code $rc (log $LOG)"; grep -E 'FTF-TOUR|Exception|NullReference|shader|Shader' "$LOG" | grep -v "^Shader\b" | head -150
# AM4c RB-1: "Script error" / "error CS" in the player log fails the tour
source "$HERE/log_guard.sh"; if ! ftf_log_guard "$LOG" "player_tour"; then [ $rc -eq 0 ] && rc=3; fi
exit $rc
