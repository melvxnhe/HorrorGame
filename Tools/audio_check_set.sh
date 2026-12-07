#!/usr/bin/env bash
# audio_check_set.sh - every S§11.3 render check on one capture set (Captures/audio/amN/), as logged in AUDIO_LOG.md.
#   Tools/audio_check_set.sh [capture dir, default Captures/audio/am1]
# Renders are found by name (S§11.2 scenarios): <scenario>.wav = the mix, <scenario>_<Stem>.wav = a stem render with its own event
# log <scenario>_<Stem>.csv (DECISIONS A15). A missing render skips its block with a SKIP line. Bed gains are judged against the
# source clip (--ref-clip, DECISIONS A17). A-TP runs on every WAV of the set, A-SPEC on the Beds stems of the walk renders (AM1 Lead).
# Interpreter: $PY, else the audio venv, else python3 (numpy, scipy, soundfile, soxr). Exit code 1 when any check FAILs, when a checker call exits
# non-zero (a crash counts as a FAIL block, AM2 Lead condition 3) or when no block ran. The capture dir may be relative or absolute. The last
# line gives the PASS total and the number of blocks run.
# AM4b: STRICT=1 (default when the folder is named "final") turns every SKIP into a FAIL: the final set must hold every S§11.2 render. SUPP=1 (default
# with STRICT) also prints, after the set, the two checks that are not renders and have their own entry point: `audio_check.py step0` on
# Captures/audio/step0/step0_player_tap.wav (A-PAN, A-ROLL, mixer; the calibration render, not repeated per set) and `audio_check.py assets` on
# Assets/FtfAudio/Audio (A-ASSET, A-LOOP, A-SPEC, A-WIDTH, A-FEET-SET, A-UNIQ count, A-STING-SPEC, A-T20, A-RISE of the assets); they are listed as SUPP
# lines and never change the set's exit code (the two known asset FAILs, DECISIONS A85, would otherwise hide the render result).
# S§11.3 coverage (target ID -> block): A-ANCH,A-BED(-E/-N),A-HUM,A-LRA e-walk/n-walk | A-SPEC e-walk_Beds/n-walk_Beds | A-QUIET,A-SIL e-quiet/n-quiet |
# A-STEP-BED,A-RAMP e-step/n-step | A-DRONE n-open(+Beds,Underscore) | A-FEET-E/-N,A-CARPET,A-INT,A-STILL,A-REP,A-JIT e-feet/n-feet | A-SURF,A-UNIQ(played),
# A-2PC extra block | A-RIG e-rig,e-rigopt (Beds stem + AM4c RA-9 hum step on the Positional stem; + rig durations, extra) | A-LOOP e-loop/n-loop | A-ROLL e-roll | A-PRE,A-K,A-RISE,A-TAIL e-k/n-k | A-Y e-y/n-y |
# A-U e-u/n-u (+ n-u_Located3D A-TAIL, e/n-unear A-TP) | A-X n-x, n-tour | A-NOTIF e-f4,e-f6opt (AM4c: F4 and F6-option start timing) ,n-tour | A-SILENT-UI e-f5,e-f6 | A-MENU e-f7 | A-VOICE e-voice |
# A-TP every WAV | A-LIST every report (extra) | A-MIC unit tests. Not render checks (SUPP): A-PAN step0; A-ASSET,A-FEET-SET,A-UNIQ(count),A-WIDTH,A-STING-SPEC,
# A-T20 assets; A-LOOK look suite (Tools/unity, HANDOVER); A-LOOP/A-SPEC/A-RISE also on the assets.
set -u
cd "$(dirname "$0")/.."
A="$(realpath "${1:-Captures/audio/am1}")" || exit 2
[ -d "$A" ] || { echo "no such capture dir: ${1:-Captures/audio/am1}"; exit 2; }
PY="${PY:-}"; if [ -z "$PY" ]; then if [ -x /home/user/ftf_audio_work/venv/bin/python ]; then PY=/home/user/ftf_audio_work/venv/bin/python; else PY=python3; fi; fi
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
BED_E=Assets/FtfAudio/Audio/Ambience/FtfBed_Evening.wav; BED_N=Assets/FtfAudio/Audio/Ambience/FtfBed_Night.wav
STRICT="${STRICT:-}"; [ -z "$STRICT" ] && { [ "$(basename "$A")" = final ] && STRICT=1 || STRICT=0; }
SUPP="${SUPP:-$STRICT}"
fails=0; blocks=0; passes=0; skips=0
skip() { echo "SKIP $*"; skips=$((skips + 1)); if [ "$STRICT" = 1 ]; then echo "FAIL missing render (STRICT): $*"; fails=$((fails + 1)); fi; }
count() { passes=$((passes + $(printf '%s\n' "$1" | grep -c "^PASS"))); }
# stem dirs: $T/<scenario>/<Stem>.wav -> symlinks to the stem renders
for f in "$A"/*_*.wav; do [ -e "$f" ] || continue; b=$(basename "$f" .wav); r=${b%%_*}; s=${b#*_}; mkdir -p "$T/$r"; ln -sf "$f" "$T/$r/$s.wav"; done
main() { if [ -e "$A/$1.wav" ]; then echo "$A/$1.wav"; elif [ -e "$A/$1_Beds.wav" ]; then echo "$A/$1_Beds.wav"; fi; }
run() {
  echo "### $*"; blocks=$((blocks + 1))
  out=$("$PY" Tools/audio_check.py render "$@" 2>&1); rc=$?
  echo "$out"; count "$out"
  if [ "$rc" -ne 0 ]; then echo "FAIL block exited with code $rc: $*"; fails=$((fails + 1)); elif echo "$out" | grep -q "^FAIL"; then fails=$((fails + 1)); fi
}
blk() { local r=$1; shift; local m; m=$(main "$r"); if [ -z "$m" ]; then skip "$r: no render in $A"; return; fi; run "$m" --stem-dir "$T/$r" --events "${m%.wav}.csv" "$@"; }
blk e-walk --target A-ANCH,A-BED,A-HUM,A-LRA --tod e
blk n-walk --target A-BED,A-LRA --tod n
if [ -e "$A/e-walk_Beds.wav" ]; then run "$A/e-walk_Beds.wav" --target A-SPEC --tod e; else skip "e-walk_Beds: no render in $A"; fi
if [ -e "$A/n-walk_Beds.wav" ]; then run "$A/n-walk_Beds.wav" --target A-SPEC --tod n; else skip "n-walk_Beds: no render in $A"; fi
blk e-quiet --target A-QUIET --tod e
blk n-quiet --target A-QUIET,A-SIL --tod n
blk e-step --target A-STEP-BED,A-RAMP --tod e --cue-regex '^level$' --ref-clip $BED_E
blk n-step --target A-STEP-BED,A-RAMP --tod n --cue-regex '^level$' --ref-clip $BED_N
if [ -e "$A/n-open_Beds.wav" ]; then run "$A/n-open_Beds.wav" --target A-DRONE --tod n --stem-dir "$T/n-open" --events "$A/n-open_Beds.csv"; else skip "n-open_Beds: no render in $A"; fi
# AM2 footsteps (Footsteps stem renders, S§11.2 AR-*-feet): clock 2-32 s walk on wood, 32-47 s rug, 47-62 s sprint on wood, 62-66 s standing.
# A-INT is judged on the intervals whose lowest measured speed since the previous step (step note "minspd") stays within 5 % of 1.5 m/s (walk) or
# 2.0 m/s (sprint), over the whole render, rug leg included (AM2 Lead condition 5); the rug leg brushes the coffee table, those intervals drop out.
for t in e n; do
  F="$A/$t-feet_Footsteps"
  [ -e "$F.wav" ] || { skip "$t-feet: no render in $A"; continue; }
  if [ "$t" = e ]; then run "$F.wav" --target A-FEET-E --tod e --events "$F.csv"
  else run "$F.wav" --target A-FEET-N --tod n --events "$F.csv" --ref "$A/e-feet_Footsteps.wav" --ref-events "$A/e-feet_Footsteps.csv"; fi
  # AM2 logs (no minspd in the step note) keep the time windows of the AM2 sign-off: wood walk 3-32 s, sprint 48-62 s
  if grep -q "minspd" "$F.csv"; then WW=(); WS=(); else WW=(--window 3,32); WS=(--window 48,62); fi
  run "$F.wav" --target A-INT --mode walk "${WW[@]}" --events "$F.csv"
  run "$F.wav" --target A-INT --mode sprint "${WS[@]}" --events "$F.csv"
  run "$F.wav" --target A-STILL,A-REP,A-JIT --window 63,66 --events "$F.csv"
done
blk e-rig --target A-RIG --tod e --segments 3,13.5,23.5 --seg-len-rig 6 --cue-regex '^rig$' --ref-clip $BED_E --hum-pos 1.0,0.9,5.0
blk e-loop --target A-LOOP --ref-clip $BED_E
blk n-loop --target A-LOOP --ref-clip $BED_N
if [ -e "$A/e-roll.wav" ]; then T0=$(awk -F, '$3=="roll"{print $1; exit}' "$A/e-roll.csv"); run "$A/e-roll.wav" --target A-ROLL --t "$T0" --seg-len 3 --dists 1,2,4,8; else skip "e-roll: no render in $A"; fi
# AM3d events (S§11.2 AR-K / AR-Y / AR-U / AR-X-N / AR-F4..F7 / AR-RIG-opt / voice). Deviations are written ones (A-Y evening rise: FtfSting_Soft rises in
# 1070 ms in isolation) and print as WAIVE, not FAIL. AM4: no A-K waive (A58 corrected: the layered big sting meets M max -8 +- 1 at -1 dBTP).
blk e-k --target A-PRE,A-K,A-TAIL --tod e
blk n-k --target A-PRE,A-K,A-TAIL --tod n
blk e-y --target A-Y,A-TAIL --tod e
blk n-y --target A-Y,A-TAIL --tod n
blk e-u --target A-U --tod e
blk n-u --target A-U --tod n
# AM4 (DECISIONS A83): the U event from the nearest reachable point to the emitter (e-unear / n-unear, emitter at 90 degrees right): A-TP on the mix
for t in e n; do if [ -e "$A/$t-unear.wav" ]; then run "$A/$t-unear.wav" --target A-TP; else skip "$t-unear: no render in $A"; fi; done
# A-TAIL on the located events: the night glass break (the evening dog asset has 28.7 dB of decay range, below the 35 dB the Schroeder fit needs, S§11.3 review B-22)
U="$A/n-u_Located3D.wav"
if [ -e "$U" ]; then mm=$(main n-u); run "$mm" --stem-dir "$T/n-u" --events "${mm%.wav}.csv" --target A-TAIL --tod n --stem-name Located3D --cue-regex glass; else skip "n-u_Located3D: no render in $A"; fi
blk n-x --target A-X --tod n
blk e-f4 --target A-NOTIF --tod e
blk e-f5 --target A-SILENT-UI --tod e
blk e-f6 --target A-SILENT-UI --tod e
blk e-f6opt --target A-NOTIF --tod e
# AM4 (Lead AM3 condition 8): A-MENU is timed from the `rig` swap rows (the frame the menu rig became active), not the DSP-stamped `menu` rows; no warm-up cycle
# any more (the game path warms the panels, A64 superseded), so the render's two swaps are the checked ones. Hover / click M max (S§6.1) on the UI stem.
# Older sets (AM3) keep their warm-up cycle: there the checked cycle is the last two `rig` rows.
# Each stem render is timed from its own log (its own frame clock): --cue-regex '^rig$', last two rows (audio_check t_menu).
blk e-f7 --target A-MENU --tod e --cue-regex '^rig$'
blk e-rigopt --target A-RIG --tod e --segments 3,13.5,23.5 --seg-len-rig 6 --cue-regex '^rig$' --ref-clip $BED_E --hum-pos 1.0,0.9,5.0
blk e-voice --target A-VOICE --tod e
# AM3e AR-TOUR (S§11.2: night, every key of S§10.3 in sequence, 300 s from scene load with the drone): A-TP <= -1 dBTP and A-LRA >= 20 LU on the whole mix
# (S§11.3); A-LIST is read from its report by the extra block below; the render guards (frames vs DSP clock, frame times, DECISIONS A15) from its report here.
blk n-tour --target A-TP,A-LRA --tod n --mode tour --waive A-LRA.lra_lu=A76
# AM4 (Lead AM3 condition 4, A80): start timing of every X and F4 of the tour on the mix (start minus stamp, start minus the visual frame)
blk n-tour --target A-X,A-NOTIF --tod n --mode tour
if [ -e "$A/n-tour.txt" ]; then
  echo "### n-tour render guards"; blocks=$((blocks + 1)); g=$(grep "^guards:" "$A/n-tour.txt" | tail -1)
  if [ -n "$g" ] && [ "${g%PASS}" != "$g" ]; then echo "PASS n-tour render guards: $g"; passes=$((passes + 1)); else echo "FAIL n-tour render guards: ${g:-no guards line}"; fails=$((fails + 1)); fi
else skip "n-tour: no report in $A"; fi
# A-MIC (S§11.3): the microphone logic on synthetic buffers (unit tests, no device: Tools/unity/tests/mic, FtfMicCore + FtfAudioMath); not a render, run with every set
echo "### A-MIC unit tests (Tools/unity/tests/mic)"; blocks=$((blocks + 1))
mo=$(bash Tools/unity/tests/mic/run.sh 2>&1); mrc=$?; ms=$(printf '%s\n' "$mo" | grep "^SUMMARY A-MIC" | tail -1)
printf '%s\n' "$mo" | grep -E "^CHECK A-MIC .*: FAIL" || true
if [ "$mrc" -eq 0 ] && [ -n "$ms" ]; then echo "PASS A-MIC: ${ms#SUMMARY A-MIC }"; passes=$((passes + 1)); else echo "FAIL A-MIC: ${ms:-unit tests did not run (exit $mrc)}"; printf '%s\n' "$mo" | tail -5; fails=$((fails + 1)); fi
echo "### A-TP on every WAV"; for f in "$A"/*.wav; do run "$f" --target A-TP; done
echo "### extra (step bursts in stems, cars, rig switch durations, A-LIST lines)"; blocks=$((blocks + 1))
out=$("$PY" Tools/audio_check_extra.py "$A" 2>&1); rc=$?; echo "$out"; count "$out"
if [ "$rc" -ne 0 ]; then echo "FAIL extra exited with code $rc"; fails=$((fails + 1)); fi
if [ "$SUPP" = 1 ]; then
  echo "### SUPP (not render checks, not counted in the set exit code): A-PAN / A-ROLL on the Step 0 calibration render"
  "$PY" Tools/audio_check.py step0 Captures/audio/step0/step0_player_tap.wav 2>&1 | grep -E "^(PASS|FAIL|WAIVE)" | sed 's/^/SUPP step0 /' | awk '{print} /FAIL/{f++} /PASS/{p++} END{print "SUPP step0: " p+0 " PASS, " f+0 " FAIL"}'
  echo "### SUPP: asset checks (A-ASSET, A-LOOP, A-SPEC, A-WIDTH, A-FEET-SET, A-UNIQ count, A-STING-SPEC, A-T20, A-RISE)"
  "$PY" Tools/audio_check.py assets Assets/FtfAudio/Audio/ 2>&1 | grep -E "^(PASS|FAIL|WAIVE)" | sed 's/^/SUPP assets /' | awk '/FAIL/{print} /FAIL/{f++} /PASS/{p++} END{print "SUPP assets: " p+0 " PASS, " f+0 " FAIL"}'
fi
echo "SET-SUMMARY blocks with a FAIL: $fails; skipped renders: $skips (STRICT=$STRICT)"
echo "SET-TOTAL $passes PASS in $blocks blocks run ($A)"
[ "$blocks" -gt 0 ] && [ "$fails" -eq 0 ]
