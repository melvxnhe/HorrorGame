#!/usr/bin/env bash
# T13: fetch gameplay recordings from archive.org (public, direct download; no login, no bot-check).
# LOCAL ONLY: output goes to $WORK/recordings (never into the repo).
# Per recording R-xx:
#   audio_orig.m4a       original AAC stream, copied without re-encoding (ffmpeg -vn -c:a copy)
#   audio_48k_f32.wav    48 kHz 32-bit float WAV decoded from audio_orig.m4a
#   video_lowres.mp4     low-res, silent video for scene identification (archive.org 480p derivative
#                        where it exists, else a 360p 5 fps transcode made in the same pass)
#   probe.json, sha256.txt
# YouTube is NOT fetched (terms of service); the archive.org items below are third-party re-uploads.
# Usage: fetch.sh [R-id ...]    (no args = all). Parallelism: JOBS=3 (default).
set -euo pipefail
WORK="${WORK:-/home/user/ftf_audio_work}"
OUT="$WORK/recordings"
JOBS="${JOBS:-3}"
SEG="${SEG:-6}"
mkdir -p "$OUT"

# id | archive.org identifier | original file path in the item | derivative (480p) path or '-'
REC=(
"R-E1-a|PC_Longplay_Fears_to_Fathom_Home_Alone|PC_Longplay_Fears_to_Fathom_Home_Alone.mp4|PC_Longplay_Fears_to_Fathom_Home_Alone.ia.mp4"
"R-E1-b|youtube-5OuXQCdB5YQ|5OuXQCdB5YQ.mp4|-"
"R-E2-a|PC_Longplay_Fears_to_Fathom_Norwood_Hitchhike|PC_Longplay_Fears_to_Fathom_Norwood_Hitchhike.mp4|PC_Longplay_Fears_to_Fathom_Norwood_Hitchhike.ia.mp4"
"R-E2-b|youtube-0P72w_PUms8|0P72w_PUms8.mp4|-"
"R-E3-a|PC_Longplay_Fears_To_Fathom_Carson_Home|PC_Longplay_Fears_To_Fathom_Carson_Home.mp4|PC_Longplay_Fears_To_Fathom_Carson_Home.ia.mp4"
"R-E3-b|youtube-OuFfkr_pN_U|OuFfkr_pN_U.mp4|-"
"R-E4-a|pc-longplay-fears-to-fathom-ironbark-lookout_202409|PC_Longplay_Fears_To_Fathom_Ironbark_Lookout/PC_Longplay_Fears_To_Fathom_Ironbark_Lookout.mp4|PC_Longplay_Fears_To_Fathom_Ironbark_Lookout/PC_Longplay_Fears_To_Fathom_Ironbark_Lookout.ia.mp4"
"R-E4-b|youtube-qC01-CW9Cac|qC01-CW9Cac.mp4|-"
"R-E5-a|videoplayback-3_20240921|videoplayback (3).mp4|-"
"R-E5-b|these-fears-are-unfathomable|Jack Plays; FEARS TO FATHOM; WOODBRUY GATAWAY.mp4|-"
"R-E6-a1|fears-to-fathom-scratch-creek-2026.06.20-12.49.11.12.-dvr|Fears To Fathom Scratch Creek 2026.06.20 - 12.33.16.09.DVR.mp4|Fears To Fathom Scratch Creek 2026.06.20 - 12.33.16.09.DVR.ia.mp4"
"R-E6-a2|fears-to-fathom-scratch-creek-2026.06.20-12.49.11.12.-dvr|Fears To Fathom Scratch Creek 2026.06.20 - 12.39.48.10.DVR.mp4|Fears To Fathom Scratch Creek 2026.06.20 - 12.39.48.10.DVR.ia.mp4"
"R-E6-a3|fears-to-fathom-scratch-creek-2026.06.20-12.49.11.12.-dvr|Fears To Fathom Scratch Creek 2026.06.20 - 12.43.31.11.DVR.mp4|Fears To Fathom Scratch Creek 2026.06.20 - 12.43.31.11.DVR.ia.mp4"
"R-E6-a4|fears-to-fathom-scratch-creek-2026.06.20-12.49.11.12.-dvr|Fears To Fathom Scratch Creek 2026.06.20 - 12.49.11.12.DVR.mp4|Fears To Fathom Scratch Creek 2026.06.20 - 12.49.11.12.DVR.ia.mp4"
"R-E6-a5|fears-to-fathom-scratch-creek-2026.06.20-12.49.11.12.-dvr|Fears To Fathom Scratch Creek 2026.06.20 - 12.51.35.13.DVR.mp4|Fears To Fathom Scratch Creek 2026.06.20 - 12.51.35.13.DVR.ia.mp4"
)

enc() { python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe="/"))' "$1"; }

fetch_one() {
  local id="$1" ident="$2" path="$3" deriv="$4"
  local d="$OUT/$id"; mkdir -p "$d"
  local url="https://archive.org/download/$ident/$(enc "$path")"
  if [ ! -s "$d/audio_orig.m4a" ] || [ ! -s "$d/video_lowres.mp4" ]; then
    if [ "$deriv" != "-" ]; then
      # ffmpeg reads only the audio chunks over HTTP range requests (the 6-11 GB video is never downloaded), but it is
      # latency-bound (about 1.2 s of audio per second), so the file is cut into SEG time segments fetched in parallel
      # and joined with the concat demuxer (stream copy; seam error at most one AAC packet, 21 ms).
      local dur seglen i
      dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$url") || return 1
      seglen=$(python3 -c "import math,sys;print(math.ceil(float(sys.argv[1])/int(sys.argv[2])))" "$dur" "$SEG")
      : > "$d/concat.txt"
      for ((i=0;i<SEG;i++)); do
        ( ffmpeg -nostdin -v error -y -ss $((i*seglen)) -t "$seglen" -i "$url" -vn -c:a copy -f ipod "$d/seg$i.m4a" ) &
        echo "file 'seg$i.m4a'" >> "$d/concat.txt"
      done
      wait || true
      for ((i=0;i<SEG;i++)); do [ -s "$d/seg$i.m4a" ] || return 1; done
      ffmpeg -nostdin -v error -y -f concat -safe 0 -i "$d/concat.txt" -c copy -f ipod "$d/audio_orig.m4a.part" || return 1
      ffprobe -v error -show_format -show_streams -of json "$url" > "$d/probe_source.json" || true
      rm -f "$d"/seg*.m4a "$d/concat.txt"
      mv "$d/audio_orig.m4a.part" "$d/audio_orig.m4a"
      curl -sS -L --fail -C - -o "$d/video_lowres_src.mp4" "https://archive.org/download/$ident/$(enc "$deriv")" || return 1
      ffmpeg -nostdin -v error -y -i "$d/video_lowres_src.mp4" -an -c:v copy -f mp4 "$d/video_lowres.mp4.part" || return 1
      mv "$d/video_lowres.mp4.part" "$d/video_lowres.mp4"; rm -f "$d/video_lowres_src.mp4"
    else
      ffmpeg -nostdin -v error -y -i "$url" \
        -vn -c:a copy -f ipod "$d/audio_orig.m4a.part" \
        -an -vf "scale=-2:360,fps=5" -c:v libx264 -preset veryfast -crf 32 -f mp4 "$d/video_lowres.mp4.part" || return 1
      mv "$d/audio_orig.m4a.part" "$d/audio_orig.m4a"; mv "$d/video_lowres.mp4.part" "$d/video_lowres.mp4"
    fi
  fi
  [ -s "$d/audio_48k_f32.wav" ] || ffmpeg -nostdin -v error -y -i "$d/audio_orig.m4a" -ar 48000 -c:a pcm_f32le "$d/audio_48k_f32.wav" || return 1
  ffprobe -v error -show_format -show_streams -of json "$d/audio_orig.m4a" > "$d/probe_audio.json"
  [ -s "$d/probe_source.json" ] || ffprobe -v error -show_format -show_streams -of json "$url" > "$d/probe_source.json" || true
  (cd "$d" && sha256sum audio_orig.m4a audio_48k_f32.wav video_lowres.mp4 > sha256.txt)
  echo "DONE $id"
}

want=("$@")
pids=()
for row in "${REC[@]}"; do
  IFS='|' read -r id ident path deriv <<<"$row"
  if [ ${#want[@]} -gt 0 ] && [[ ! " ${want[*]} " == *" $id "* ]]; then continue; fi
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do sleep 5; done
  ( fetch_one "$id" "$ident" "$path" "$deriv" > "$OUT/$id.log" 2>&1 || echo "FAILED $id" >> "$OUT/$id.log" ) &
done
wait
echo "all done"
