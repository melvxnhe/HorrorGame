#!/usr/bin/env bash
# Source me:  source "$(dirname "${BASH_SOURCE[0]}")/log_guard.sh"
# ftf_log_guard <logfile> <what>: fails (returns 1, prints the lines) when a Unity run log contains "Script error" or "error CS".
# AM4c RB-1: Unity logs "Script error (<Class>): Start() can not take parameters." on every domain load / player start for a MonoBehaviour
# whose Start has parameters (it hid in FtfAudioPlayer for four milestones: the build report counts only BuildReport errors).
# A run whose log has such a line must not count as passed, whatever the process exit code was.
ftf_log_guard() {
  local log="$1" what="${2:-run}" n
  [ -f "$log" ] || return 0
  n=$(grep -cE 'Script error|error CS[0-9]+' "$log" 2>/dev/null || true)
  if [ "${n:-0}" -gt 0 ]; then
    echo "LOG-GUARD FAIL: $what: $n line(s) with 'Script error' or 'error CS' in $log (first lines below)" >&2
    grep -E 'Script error|error CS[0-9]+' "$log" | head -5 >&2
    return 1
  fi
  return 0
}
