#!/usr/bin/env bash
# audio_check_set.sh - every S§11.3 render check on one capture set (Captures/audio/amN/), as logged in AUDIO_LOG.md.
#   Tools/audio_check_set.sh [capture dir, default Captures/audio/am1]
# Renders are found by name (S§11.2 scenarios): <scenario>.wav = the mix, <scenario>_<Stem>.wav = a stem render with its own event
# log <scenario>_<Stem>.csv (DECISIONS A15). A missing render skips its block with a SKIP line. Bed gains are judged against the
# source clip (--ref-clip, DECISIONS A17). A-TP runs on every WAV of the set, A-SPEC on the Beds stems of the walk renders (AM1 Lead).
# Interpreter: $PY, else the audio venv, else python3 (numpy, scipy, soundfile, soxr). Exit code 1 when any check FAILs.
set -u
cd "$(dirname "$0")/.."
A="${1:-Captures/audio/am1}"
PY="${PY:-}"; if [ -z "$PY" ]; then if [ -x /home/user/ftf_audio_work/venv/bin/python ]; then PY=/home/user/ftf_audio_work/venv/bin/python; else PY=python3; fi; fi
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
BED_E=Assets/FtfAudio/Audio/Ambience/FtfBed_Evening.wav; BED_N=Assets/FtfAudio/Audio/Ambience/FtfBed_Night.wav
fails=0
# stem dirs: $T/<scenario>/<Stem>.wav -> symlinks to the stem renders
for f in "$A"/*_*.wav; do [ -e "$f" ] || continue; b=$(basename "$f" .wav); r=${b%%_*}; s=${b#*_}; mkdir -p "$T/$r"; ln -sf "$(pwd)/$f" "$T/$r/$s.wav"; done
main() { if [ -e "$A/$1.wav" ]; then echo "$A/$1.wav"; elif [ -e "$A/$1_Beds.wav" ]; then echo "$A/$1_Beds.wav"; fi; }
run() { echo "### $*"; out=$("$PY" Tools/audio_check.py render "$@" 2>&1); echo "$out"; echo "$out" | grep -q "^FAIL" && fails=$((fails + 1)); }
blk() { local r=$1; shift; local m; m=$(main "$r"); if [ -z "$m" ]; then echo "SKIP $r: no render in $A"; return; fi; run "$m" --stem-dir "$T/$r" --events "${m%.wav}.csv" "$@"; }
blk e-walk --target A-ANCH,A-BED,A-HUM,A-LRA --tod e
blk n-walk --target A-BED,A-LRA --tod n
[ -e "$A/e-walk_Beds.wav" ] && run "$A/e-walk_Beds.wav" --target A-SPEC --tod e
[ -e "$A/n-walk_Beds.wav" ] && run "$A/n-walk_Beds.wav" --target A-SPEC --tod n
blk e-quiet --target A-QUIET --tod e
blk n-quiet --target A-QUIET,A-SIL --tod n
blk e-step --target A-STEP-BED,A-RAMP --tod e --cue-regex '^level$' --ref-clip $BED_E
blk n-step --target A-STEP-BED,A-RAMP --tod n --cue-regex '^level$' --ref-clip $BED_N
[ -e "$A/n-open_Beds.wav" ] && run "$A/n-open_Beds.wav" --target A-DRONE --tod n --stem-dir "$T/n-open" --events "$A/n-open_Beds.csv"
# AM2 footsteps (Footsteps stem renders, S§11.2 AR-*-feet): clock 2-32 s walk on wood, 32-47 s rug, 47-62 s sprint on wood, 62-66 s standing.
# A-INT is judged on the wood walk (3-32 s) and the sprint (48-62 s); the rug leg brushes the coffee table once per lap (one 0.9 s step gap), see AUDIO_LOG.
for t in e n; do
  F="$A/$t-feet_Footsteps"
  [ -e "$F.wav" ] || { echo "SKIP $t-feet: no render in $A"; continue; }
  if [ "$t" = e ]; then run "$F.wav" --target A-FEET-E --tod e --events "$F.csv"
  else run "$F.wav" --target A-FEET-N --tod n --events "$F.csv" --ref "$A/e-feet_Footsteps.wav" --ref-events "$A/e-feet_Footsteps.csv"; fi
  run "$F.wav" --target A-INT --mode walk --window 3,32 --events "$F.csv"
  run "$F.wav" --target A-INT --mode sprint --window 48,62 --events "$F.csv"
  run "$F.wav" --target A-STILL,A-REP,A-JIT --window 63,66 --events "$F.csv"
done
blk e-rig --target A-RIG --tod e --segments 3,13.5,23.5 --seg-len-rig 6 --cue-regex '^rig$' --ref-clip $BED_E
blk e-loop --target A-LOOP --ref-clip $BED_E
blk n-loop --target A-LOOP --ref-clip $BED_N
if [ -e "$A/e-roll.wav" ]; then T0=$(awk -F, '$3=="roll"{print $1; exit}' "$A/e-roll.csv"); run "$A/e-roll.wav" --target A-ROLL --t "$T0" --seg-len 3 --dists 1,2,4,8; fi
echo "### A-TP on every WAV"; for f in "$A"/*.wav; do run "$f" --target A-TP; done
echo "### extra (cars, rig switch durations, A-LIST lines)"; "$PY" Tools/audio_check_extra.py "$A" || fails=$((fails + 1))
echo "SET-SUMMARY blocks with a FAIL: $fails"
[ "$fails" -eq 0 ]
