#!/bin/bash
# usage: run_one.sh <rec_id>  -> writes stream.json and seg.json into t15/out/<id>/
set -u
ID="$1"
R=/home/user/ftf_audio_work/recordings/$ID
O=/tmp/claude-0/s/505954910198/scratchpad/t15/out/$ID
M=/home/user/HorrorGame/docs/fears-to-fathom-audio/tools/audiometrics.py
PY=/home/user/ftf_audio_work/venv/bin/python
mkdir -p "$O"
DUR=$(python3 -c "import json,sys;print(json.load(open('$R/probe_audio.json'))['format']['duration'])" 2>/dev/null || $PY -c "import json;print(json.load(open('$R/probe_audio.json'))['format']['duration'])")
START=$($PY -c "d=float('$DUR');print(max(0,d/2-30))")
END=$($PY -c "d=float('$DUR');print(min(d,d/2+30))")
$PY -I "$M" measure "$R/audio_48k_f32.wav" --json --stream > "$O/stream.json" 2> "$O/stream.err" || echo "stream failed" >> "$O/stream.err"
$PY -I "$M" segment "$R/audio_48k_f32.wav" --start "$START" --end "$END" --json --out "$O/chunk.wav" > "$O/seg.json" 2> "$O/seg.err" || echo "seg failed" >> "$O/seg.err"
rm -f "$O/chunk.wav"
echo "done $ID" > "$O/DONE"
