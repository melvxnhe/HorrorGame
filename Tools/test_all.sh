#!/usr/bin/env bash
# test_all.sh  -  every test suite, one after another, one table at the end (FR 15-5). Exit code 0 only when every suite passed.
# Usage: Tools/test_all.sh [--all] [--only name,name] [--skip name,name] [--list] [--out <dir>]
#   default   the offline checks, the scene checks and the Editor suites (5 minutes and up; the first Unity start also imports the project, 15 min)
#   --all     also the long ones: UI stress, traffic soak, the scripted train ride and town evening in the Linux player (build it first)
#   --only    just these (any of --list)
# A suite passes when its exit code is 0 AND it printed a result line, so a suite that ran nothing does not count as passed; the log guard
# of run_method.sh fails it on an exception in the log (15-3). Output of each suite: <dir>/<name>.txt, default Logs/tests_<date>.
# One Unity process at a time: close the Editor first. The Python checks need Tools/setup_env.sh.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT" || exit 2
export PATH="$HOME/.local/bin:$PATH"

# name | run by default | command (U = Unity batch method)
SUITES=(
  "offline|yes|bash Tools/verify_all.sh"
  "lookcheck|yes|python3 Tools/test_look_check.py"
  "bakelinks|yes|python3 Tools/world/restore_cafe_ids.py --check"
  "compile|yes|bash Tools/game/compile_check.sh all"
  "validate|yes|U Iwatsuki.EditorTools.IwWorldValidate.ValidateBatch"
  "scenes|yes|U Game.EditorTools.GameSceneChecks.RunBatch"
  "gameplay|yes|U Game.EditorTools.GameplayTests.RunBatch"
  "menu|yes|U Game.EditorTools.MenuTests.RunBatch"
  "phone|yes|U Game.EditorTools.PhoneTests.RunBatch"
  "ride|yes|U Game.EditorTools.RideTests.RunBatch"
  "share|yes|U Game.EditorTools.ShareTests.RunBatch"
  "car|yes|U Game.EditorTools.CarRideTests.RunBatch"
  "transitgame|yes|U Game.EditorTools.TransitGameTests.RunBatch"
  "rail|yes|U Game.EditorTools.RailTests.RunBatch"
  "traffic|yes|U Iwatsuki.EditorTools.IwTrafficTests.RunBatch"
  "train|yes|U Iwatsuki.EditorTools.IwTrainTests.RunBatch"
  "beat|yes|U Iwatsuki.EditorTools.IwBeatTests.RunBatch"
  "transit|yes|U Iwatsuki.EditorTools.IwTransitTests.RunBatch"
  "smalllife|yes|U Iwatsuki.EditorTools.IwSmallLifeTests.RunBatch"
  "gameplayplay|yes|U Game.EditorTools.GameplayTests.RunPlayBatch"
  "gameplayload|yes|U Game.EditorTools.GameplayTests.RunLoadBatch"
  "rideplay|yes|U Game.EditorTools.RideTests.RunPlayBatch"
  "edgeplay|yes|U Game.EditorTools.EdgeRideTests.RunPlayBatch"
  "ui|no|bash Tools/game/ui_stress.sh test_all"
  "soak|no|U Iwatsuki.EditorTools.IwTrafficTests.SoakBatch"
  "railsmoke|no|bash Tools/game/rail_smoke.sh"
  "townsmoke|no|bash Tools/game/town_smoke.sh"
)
RESULT='[0-9]+ (PASS|FAIL|issues)|ALL PASS|FAILED: |not a full run|FTF-(CHECK|RESULT).*(PASS|FAIL|done)|compile_check: |BAKE-LINKS total|RAIL-SMOKE|FTF-SMOKE total|controls as intended'

ALL=0; ONLY=""; SKIP=""; OUT=""
while [ $# -gt 0 ]; do case "$1" in
  --all) ALL=1 ;; --only) ONLY=",$2,"; shift ;; --skip) SKIP=",$2,"; shift ;; --out) OUT="$2"; shift ;;
  --list) for s in "${SUITES[@]}"; do IFS='|' read -r n d c <<<"$s"; printf '%-13s %-4s %s\n' "$n" "$([ "$d" = yes ] && echo "" || echo long)" "${c/#U /Unity: }"; done; exit 0 ;;
  *) sed -n '2,5p' "$0" >&2; exit 2 ;;
esac; shift; done
for n in $(echo "$ONLY$SKIP" | tr ',' ' '); do printf '%s\n' "${SUITES[@]}" | grep -q "^$n|" || { echo "no suite '$n' (see --list)" >&2; exit 2; }; done
if pgrep -fi -- "-projectPath $ROOT( |$)" >/dev/null; then echo "Unity is running on this project: close it first" >&2; exit 2; fi
OUT="${OUT:-$ROOT/Logs/tests_$(date +%Y%m%d_%H%M%S)}"; mkdir -p "$OUT" || exit 2; : > "$OUT/summary.txt"

failed=0; ran=0
for s in "${SUITES[@]}"; do
  IFS='|' read -r n d c <<<"$s"
  if [ -n "$ONLY" ]; then [[ "$ONLY" == *",$n,"* ]] || continue; elif [ "$d" = no ] && [ $ALL = 0 ]; then continue; fi
  [[ "$SKIP" == *",$n,"* ]] && continue
  c="${c/#U /bash Tools/unity/run_method.sh }"
  t0=$(date +%s); echo "... $n"
  $c > "$OUT/$n.txt" 2>&1; rc=$?
  last="$(grep -aE "$RESULT" "$OUT/$n.txt" | tail -1 | sed 's/^ *//' | cut -c1-110)"
  st=PASS; [ $rc = 0 ] || st=FAIL; [ -n "$last" ] || { st=FAIL; last="no result line (exit code $rc)"; }
  [ $st = PASS ] || { failed=$((failed+1)); g="$(grep -a -m1 -E 'LOG-GUARD FAIL' "$OUT/$n.txt" | cut -c1-110)"; [ -n "$g" ] && last="$g"; }
  grep -qa '): repeated once ---$' "$OUT/$n.txt" && last="$last (2nd start: the Editor crashed at the first, run_method.sh)"
  ran=$((ran+1)); printf '%-13s %-4s %5ss  %s\n' "$n" "$st" "$(( $(date +%s)-t0 ))" "$last" | tee -a "$OUT/summary.txt"
done
echo; echo "=== test_all: $ran suites, $failed FAIL ($OUT)" | tee -a "$OUT/summary.txt"
grep -E '^[a-z]+ +FAIL' "$OUT/summary.txt" || true
[ $ran -gt 0 ] && [ $failed = 0 ]
