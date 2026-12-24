#!/usr/bin/env bash
# Run a static Editor method in batch mode on this project, with graphics (no -nographics, so
# cameras can render screenshots later). Needs a signed-in Unity license (HUMAN_TODO.md);
# without one the Editor exits with code 198.
# Usage: Tools/unity/run_method.sh <Namespace.Class.Method> [extra Unity args...]
# Example: Tools/unity/run_method.sh FtfLook.EditorTools.FtfProjectSetup.ApplyBatch
# The method should call EditorApplication.Exit(code) itself; otherwise -quit ends the run.
# Prints the FTF- lines of the log and the Editor exit code; exits with that code.
# The Editor sometimes dies with a segmentation fault (139) right after its licence check, before it opens the project (four times on
# 2026-12-22, each time while another Editor was starting or ending). Such a run, and only one without a single FTF- line, is repeated once.
set -uo pipefail
[ "$#" -ge 1 ] || { echo "usage: $0 <Namespace.Class.Method> [extra args]" >&2; exit 2; }
source "$(dirname "${BASH_SOURCE[0]}")/editor_env.sh"
source "$(dirname "${BASH_SOURCE[0]}")/log_guard.sh"
METHOD="$1"; shift
mkdir -p "$FTF_PROJECT/Logs"
LOG="$FTF_PROJECT/Logs/run_$(echo "$METHOD" | tr -c 'A-Za-z0-9\n' '_')_$(date +%Y%m%d_%H%M%S).log"
# The Editor's own exit code, not that of xvfb-run, which ends with 5 when it cannot remove its folder in /tmp after a good run (seen 2026-12-22).
run_editor() {
  local f rc own; f="$(mktemp)"
  xvfb-run -a bash -c 'f="$1"; shift; "$@"; echo $? > "$f"' _ "$f" \
    "$UNITY_EDITOR" -batchmode -projectPath "$FTF_PROJECT" -executeMethod "$METHOD" -logFile "$LOG" "$@"
  rc=$?; own="$(cat "$f")"; rm -f "$f"
  return "${own:-$rc}"
}
run_editor "$@"; CODE=$?
if [ "$CODE" -eq 139 ] && ! grep -qa 'FTF-' "$LOG" 2>/dev/null; then
  echo "--- Editor crashed at the start (exit code 139, no FTF line, log $LOG): repeated once ---"
  LOG="${LOG%.log}_2.log"; rm -f "$FTF_PROJECT/Temp/UnityLockfile"
  run_editor "$@"; CODE=$?
fi
echo "--- FTF lines from $LOG ---"
grep -E 'FTF-' "$LOG" 2>/dev/null || echo "(none)"
echo "--- Editor exit code: $CODE ---"
# AM4c RB-1: "Script error" / "error CS" in the log fails the run even when the Editor exit code is 0
if ! ftf_log_guard "$LOG" "$METHOD"; then [ "$CODE" -eq 0 ] && CODE=3; fi
exit "$CODE"
