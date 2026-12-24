#!/usr/bin/env bash
# setup_env.sh  -  the Python environments of the generators and checkers, with the versions the committed files were made with (FR 15-11).
# Makes what is missing, repairs what lacks a package, prints the paths. Safe to run again; nothing is written into the repo.
# Usage: Tools/setup_env.sh [--check] [bpy] [audio]     default: both
#   bpy     /home/user/bpyvenv               Blender as a module: world, café, vehicle, train and station models (Tools/world/, Tools/game/map)
#   audio   /home/user/ftf_audio_work/venv   sound synthesis and audio checkers; /home/user/h3venv is the same one (station signs and sounds)
#   --check   only say what is missing (exit code 1), install nothing
#   ENV_HOME=<dir>   other place than /home/user
# bpy 5.3.1 has wheels for Python 3.13 only (PYTHON=<python3.13>).
set -uo pipefail
HOME_DIR="${ENV_HOME:-/home/user}"; PYTHON="${PYTHON:-python3}"; CHECK=0; WHAT=()
for a in "$@"; do case "$a" in --check) CHECK=1 ;; bpy|audio) WHAT+=("$a") ;; *) echo "usage: $0 [--check] [bpy] [audio]" >&2; exit 2 ;; esac; done
[ ${#WHAT[@]} -gt 0 ] || WHAT=(bpy audio)
BPY_PKG="bpy==5.3.1 numpy==2.5.5 scipy==1.18.1 pillow==13.0.0"
AUDIO_PKG="numpy==2.5.5 scipy==1.18.1 soundfile==0.14.0 soxr==1.2.0 pyloudnorm==0.2.0 pillow==13.0.0"
rc=0

missing() {  # $1 = venv, $2 = packages: prints those that are not installed in this version
  "$1/bin/python" - $2 <<'PY'
import sys
from importlib import metadata
for spec in sys.argv[1:]:
    name, want = spec.split("==")
    try:
        have = metadata.version(name)
    except metadata.PackageNotFoundError:
        have = "none"
    if have != want:
        print("%s (installed: %s)" % (spec, have))
PY
}

env() {  # $1 = name, $2 = venv, $3 = packages, $4 = imports for the final test
  local m
  if [ ! -x "$2/bin/python" ]; then
    if [ $CHECK = 1 ]; then echo "MISSING $1: $2"; rc=1; return; fi
    echo "making $1: $2"; mkdir -p "$(dirname "$2")" && "$PYTHON" -m venv "$2" || { rc=1; return; }
  fi
  m="$(missing "$2" "$3")"
  if [ -n "$m" ]; then
    echo "$1 $2 needs: $(echo $m)"
    if [ $CHECK = 1 ]; then rc=1; return; fi
    "$2/bin/python" -m pip install --quiet --disable-pip-version-check $3 || { echo "FAILED $1: pip install"; rc=1; return; }
  fi
  if "$2/bin/python" -c "import $4" >/dev/null 2>&1; then echo "ok $1: $2/bin/python"; else echo "FAILED $1: import $4"; rc=1; fi
}

for w in "${WHAT[@]}"; do
  case "$w" in
    bpy) env bpy "$HOME_DIR/bpyvenv" "$BPY_PKG" "bpy, numpy, scipy.ndimage, PIL" ;;
    audio)
      env audio "$HOME_DIR/ftf_audio_work/venv" "$AUDIO_PKG" "numpy, scipy.signal, soundfile, soxr, pyloudnorm, PIL"
      if [ ! -x "$HOME_DIR/h3venv/bin/python" ]; then
        if [ $CHECK = 1 ]; then echo "MISSING h3venv: $HOME_DIR/h3venv"; rc=1
        elif [ -x "$HOME_DIR/ftf_audio_work/venv/bin/python" ]; then ln -sfn "$HOME_DIR/ftf_audio_work/venv" "$HOME_DIR/h3venv" && echo "ok h3venv: $HOME_DIR/h3venv -> the audio environment"; fi
      else echo "ok h3venv: $HOME_DIR/h3venv/bin/python"; fi ;;
  esac
done
# system programs: named only, installing them needs apt
for p in "git-lfs:git-lfs" "xvfb-run:xvfb" "ffmpeg:ffmpeg" "gcc:gcc"; do command -v "${p%%:*}" >/dev/null || echo "NOTE ${p%%:*} not found: apt install ${p##*:}"; done
python3 -c 'import numpy, PIL' 2>/dev/null || echo "NOTE the system python3 has no numpy or no pillow: pip install numpy pillow (Tools/rebuild_all.sh, Tools/test_all.sh)"
[ -n "$(fc-list :lang=ja 2>/dev/null | head -1)" ] || echo "NOTE no Japanese system font: apt install fonts-noto-cjk (sign textures)"
exit $rc
