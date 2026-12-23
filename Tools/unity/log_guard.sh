#!/usr/bin/env bash
# Source me:  source "$(dirname "${BASH_SOURCE[0]}")/log_guard.sh"
# ftf_log_guard <logfile> <what>: fails (returns 1, prints the lines) when a Unity run log contains
#   - "Script error" or "error CS<n>" (AM4c RB-1): Unity logs "Script error (<Class>): Start() can not take parameters." on every domain load /
#     player start for a MonoBehaviour whose Start has parameters (it hid in FtfAudioPlayer for four milestones: the build report counts
#     only BuildReport errors);
#   - an exception, a failed assertion or a native crash (FR 15-3): Unity catches an exception in Update or a coroutine, logs it and runs
#     on, so the exit code of a test or a player run stays 0;
#   - "Shader error in '<name>'" (R4_build): a shader that does not compile for the platform of a build (D3D11 is compiled on Linux for the first
#     time in the Windows build) is pink or gone in the game; the build itself says Succeeded;
#   - "... is not supported because the module ... is disabled in the build" (FR-155): the build leaves the data out and succeeds.
# A run whose log has such a line must not count as passed, whatever the process exit code was. Known harmless ones: log_allow.txt (one
# regular expression per line, matched against the exception line and the 12 lines of its stack below it).
FTF_LOG_BAD='Script error|Shader error in|error CS[0-9]+|^[A-Za-z_.]*Exception(:| |$)|^Unhandled|NullReferenceException|MissingReferenceException|IndexOutOfRangeException|Assertion failed|^Caught fatal signal|^Crash!!!|is not supported because the module'
FTF_LOG_ALLOW="$(dirname "${BASH_SOURCE[0]}")/log_allow.txt"
ftf_log_guard() {
  local log="$1" what="${2:-run}" bad n
  [ -f "$log" ] || return 0
  bad=$(LC_ALL=C awk -v bad="$FTF_LOG_BAD" -v allowfile="$FTF_LOG_ALLOW" '
    BEGIN { while ((getline l < allowfile) > 0) if (l !~ /^#/ && l != "") allow[++na] = l }
    { sub(/\r$/, ""); line[NR] = $0 }
    END {
      for (i = 1; i <= NR; i++) {
        if (line[i] !~ bad) continue
        ok = 0
        for (k = i; k <= i + 12 && k <= NR && !ok; k++) for (a = 1; a <= na; a++) if (line[k] ~ allow[a]) { ok = 1; break }
        if (!ok) print "  " i ": " substr(line[i], 1, 240) (line[i+1] != "" ? "  <  " substr(line[i+1], 1, 160) : "")
      }
    }' "$log")
  [ -n "$bad" ] || return 0
  n=$(printf '%s\n' "$bad" | wc -l)
  echo "LOG-GUARD FAIL: $what: $n line(s) with a script error, an exception, a failed assertion or a crash in $log (first lines below)" >&2
  printf '%s\n' "$bad" | head -5 >&2
  return 1
}
