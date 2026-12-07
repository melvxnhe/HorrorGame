#!/usr/bin/env bash
# Audio render in the BUILT Linux player (S§11.1): AudioRenderer delivers nothing in this container, so the capture is the real-time
# tap on the AudioListener (FtfAudioCaptureMode.ListenerTap, S§14 R3 b; DECISIONS A-rows), cameras off so frames keep 50 fps:
# runs Builds/Linux/LookLab.x86_64 under Xvfb (FMOD falls back to its real-time "nosound" output: no device here) and
#   -ftfAudioRender <scenario> -ftfAudioOut <wav>   (LookLabAudioCapture). Event log: <wav>.csv, report: <wav>.txt.
# Usage: Tools/unity/audio_render.sh <scenario> [out.wav (default Captures/audio/<scenario>/<scenario>.wav)] [extra player args]
# Env: PLAYER (default Builds/Linux/LookLab.x86_64), GFX_ARG (default -force-glcore), RES (default 640x360: the picture is not judged here)
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
[ "$#" -ge 1 ] || { echo "usage: $0 <scenario> [out.wav] [extra args]" >&2; exit 2; }
SC="$1"; shift
OUT="${1:-$ROOT/Captures/audio/$SC/$SC.wav}"; [ "$#" -ge 1 ] && shift
PLAYER="${PLAYER:-$ROOT/Builds/Linux/LookLab.x86_64}"; GFX_ARG="${GFX_ARG:--force-glcore}"; RES="${RES:-640x360}"
[ -x "$PLAYER" ] || { echo "player not found: $PLAYER (run Tools/unity/build.sh linux)" >&2; exit 2; }
mkdir -p "$(dirname "$OUT")" "$ROOT/Logs"
LOG="$ROOT/Logs/audio_render_${SC}_$(date +%Y%m%d_%H%M%S).log"
W="${RES%%x*}"; H="${RES##*x}"
# AM4: the commit of the build (build.sh writes build_commit.txt next to the player) goes into the report's first line
BC="$(cat "$(dirname "$PLAYER")/build_commit.txt" 2>/dev/null || echo unknown)"
xvfb-run -a -s "-screen 0 1280x720x24" "$PLAYER" -screen-fullscreen 0 -screen-width "$W" -screen-height "$H" "$GFX_ARG" -logFile "$LOG" \
  -ftfAudioRender "$SC" -ftfAudioOut "$OUT" -ftfCommit "$BC" "$@"
rc=$?
echo "player exit code $rc (log $LOG)"; grep -E 'FTF-AUDIO' "$LOG" | tail -40
# AM4c RB-1: "Script error" / "error CS" in the player log fails the render
source "$HERE/log_guard.sh"; if ! ftf_log_guard "$LOG" "audio_render $SC"; then [ $rc -eq 0 ] && rc=3; fi
exit $rc
