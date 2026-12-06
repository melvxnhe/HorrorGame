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
"$HERE/run_method.sh" "$METHOD" "$@"
CODE=$?
ROOT="$(cd "$HERE/../.." && pwd)"
echo "--- $ROOT/$OUT ---"; ls -l "$ROOT/$OUT" 2>/dev/null || echo "(none)"
exit "$CODE"
