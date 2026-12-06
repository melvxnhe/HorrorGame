#!/usr/bin/env bash
# Build a Look Lab player with the Editor in batch mode (LookLab.EditorTools.LookLabBuild).
# Usage: Tools/unity/build.sh <windows|linux> [extra Unity args, e.g. -ftfDev for a development build]
#   windows -> Builds/Windows/LookLab.exe      (needs the Editor's windows-mono module; the Direct3D 11 check is the human's)
#   linux   -> Builds/Linux/LookLab.x86_64     (to test a real player in this container: Tools/unity/player_capture.sh)
# Writes Builds/build_<target>_report.txt. Exit code = Editor exit code (0 only on BuildResult.Succeeded).
set -uo pipefail
[ "$#" -ge 1 ] || { echo "usage: $0 <windows|linux> [extra args]" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Never build with an ElevenLabs API key in the work tree (Tools/check_secrets.py).
python3 "$HERE/../check_secrets.py" || { echo "build.sh: aborted, a secret was found in the work tree" >&2; exit 1; }
case "$1" in
  windows) METHOD=LookLab.EditorTools.LookLabBuild.BuildWindows; OUT=Builds/Windows ;;
  linux)   METHOD=LookLab.EditorTools.LookLabBuild.BuildLinux;   OUT=Builds/Linux ;;
  *) echo "target must be windows or linux" >&2; exit 2 ;;
esac
shift
ROOT="$(cd "$HERE/../.." && pwd)"
# AM4 (Lead AM3 condition 7): the commit the player is built from, "-dirty" when tracked files outside Captures/ differ from HEAD (as player_capture.sh,
# DECISIONS LL17); written next to the player as build_commit.txt, read by audio_render.sh into every render report.
COMMIT="$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo unknown)"
if [ "$COMMIT" != unknown ] && [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no -- . ':!Captures' 2>/dev/null)" ]; then COMMIT="${COMMIT}-dirty"; fi
"$HERE/run_method.sh" "$METHOD" "$@"
CODE=$?
[ "$CODE" -eq 0 ] && { mkdir -p "$ROOT/$OUT"; echo "$COMMIT" > "$ROOT/$OUT/build_commit.txt"; echo "build commit $COMMIT -> $OUT/build_commit.txt"; }
echo "--- $ROOT/$OUT ---"; ls -l "$ROOT/$OUT" 2>/dev/null || echo "(none)"
exit "$CODE"
