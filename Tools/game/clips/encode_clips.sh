#!/usr/bin/env bash
# encode_clips.sh  -  step 2 of the real スキマ clips (PLAN C7; step 1 = Game.EditorTools.PhoneClipRender.RenderBatch).
# For every folder <in>/<clip id>/ of PNG frames (frame_00000.png ...) writes Assets/Game/Art/Phone/Feed/<clip id>.webm:
#   540x960, 30 fps, VP8 (libvpx, constant quality), no audio track (VideoPlayer audio is not routed to the mixer yet, see the
#   phone report), with the "phone camera" treatment of make_stills.py in ffmpeg terms: auto-exposure lift (gamma + gain,
#   stronger with --night), saturation x1.12, over-sharpening (unsharp 5x5, 1.4), temporal luminance noise and a low bit rate
#   so the compression shows a little. Deterministic for a given ffmpeg build (noise seed fixed).
# Usage: Tools/game/clips/encode_clips.sh [frames dir, default Temp/phone_clips] [--night]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
IN="${1:-$ROOT/Temp/phone_clips}"; NIGHT=0
for a in "$@"; do [ "$a" = "--night" ] && NIGHT=1; done
OUT="${CLIP_OUT:-$ROOT/Assets/Game/Art/Phone/Feed}"; mkdir -p "$OUT"   # CLIP_OUT: other output folder (tests)
if [ "$NIGHT" = 1 ]; then GAMMA=1.25; GAIN=0.10; NOISE=10; else GAMMA=1.14; GAIN=0.06; NOISE=6; fi
n=0
for d in "$IN"/*/; do
  id="$(basename "$d")"; [ -f "$d/frame_00000.png" ] || continue
  ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$d/frame_%05d.png" \
    -vf "scale=540:960:flags=bicubic,eq=gamma=$GAMMA:brightness=$GAIN:saturation=1.12,unsharp=5:5:1.4:5:5:0,noise=alls=$NOISE:allf=t:all_seed=7,format=yuv420p" \
    -c:v libvpx -crf 30 -b:v 900k -deadline good -cpu-used 2 -an "$OUT/$id.webm"
  echo "encoded $id -> $OUT/$id.webm"; n=$((n+1))
done
echo "$n clip(s) encoded"
