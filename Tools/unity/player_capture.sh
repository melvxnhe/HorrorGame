#!/usr/bin/env bash
# Player-side capture in this container: runs the LINUX player (Tools/unity/build.sh linux) under Xvfb with software OpenGL and the
# arguments  -ftfCapture <outDir> -ftfCaptureRes WxH, one player run per resolution (the window is started at exactly that size), then
# python3 Tools/look_check.py <outDir>. Captures real player frames incl. real Screen Space - Overlay UI (LookLabPlayerCapture).
# Usage: Tools/unity/player_capture.sh [outDir (default Captures/player)] [resolutions (default 1920x1080,2560x1440)]
# Env:   PLAYER (default Builds/Linux/LookLab.x86_64), GFX_ARG (default -force-glcore; software GL = llvmpipe), SETTLE (frames, default 8),
#        ONLY (substring of the file name to capture only some shots).
# Limits: software rendering is slow (seconds per 1440p frame); this is NOT the Direct3D 11 path (human: Tools/windows_capture.bat).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="${1:-$ROOT/Captures/player}"; RES="${2:-1920x1080,2560x1440}"
PLAYER="${PLAYER:-$ROOT/Builds/Linux/LookLab.x86_64}"
GFX_ARG="${GFX_ARG:--force-glcore}"; SETTLE="${SETTLE:-8}"
[ -x "$PLAYER" ] || { echo "player not found/executable: $PLAYER (run Tools/unity/build.sh linux)" >&2; exit 2; }
command -v xvfb-run >/dev/null || { echo "xvfb-run not installed" >&2; exit 2; }
mkdir -p "$OUT" "$ROOT/Logs"
COMMIT="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo "")"
# provenance (DECISIONS LL17): "-dirty" when tracked files outside Captures/ differ from HEAD
if [ -n "$COMMIT" ] && [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no -- . ':!Captures' 2>/dev/null)" ]; then COMMIT="${COMMIT}-dirty"; fi
status=0
IFS=',' read -ra LIST <<< "$RES"
for r in "${LIST[@]}"; do
  W="${r%%x*}"; H="${r##*x}"
  LOG="$ROOT/Logs/player_capture_${r}_$(date +%Y%m%d_%H%M%S).log"
  echo "== player run $r (log $LOG)"
  ARGS=(-screen-fullscreen 0 -screen-width "$W" -screen-height "$H" "$GFX_ARG" -logFile "$LOG"
        -ftfCapture "$OUT" -ftfCaptureRes "$r" -ftfCaptureSettle "$SETTLE" -ftfCommit "$COMMIT")
  [ -n "${ONLY:-}" ] && ARGS+=(-ftfCaptureOnly "$ONLY")
  xvfb-run -a -s "-screen 0 2560x1440x24" "$PLAYER" "${ARGS[@]}"
  rc=$?; echo "player exit code $rc"; grep -E 'FTF-CAPTURE' "$LOG" 2>/dev/null | tail -60
  [ $rc -eq 0 ] || status=1
done
echo "--- files in $OUT ---"; ls "$OUT" | head -80
python3 "$ROOT/Tools/look_check.py" "$OUT" || status=1
exit $status
