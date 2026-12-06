#!/usr/bin/env bash
# Run every cheap, Editor-free check of the repo: secrets, picture look check, audio checker tests, audiometrics tests.
# Usage: Tools/verify_all.sh            (about 2 minutes; exit 0 only if every step passes)
# PY=/path/to/python overrides the interpreter (default: the audio venv if present, else python3;
# needs numpy, scipy, soundfile, Pillow).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PY="${PY:-}"
if [ -z "$PY" ]; then
  if [ -x /home/user/ftf_audio_work/venv/bin/python ]; then PY=/home/user/ftf_audio_work/venv/bin/python; else PY=python3; fi
fi
cd "$ROOT" || exit 2
FAILED=()
step() { # step <name> <command...>
  local name="$1"; shift
  echo "=== $name"
  if "$@"; then echo "--- $name: PASS"; else echo "--- $name: FAIL"; FAILED+=("$name"); fi
}
step check_secrets "$PY" Tools/check_secrets.py
step look_check "$PY" Tools/look_check.py Captures/evening/
step test_audio_check "$PY" Tools/test_audio_check.py
step test_audiometrics bash -c "cd docs/fears-to-fathom-audio/tools && '$PY' test_audiometrics.py"
echo
if [ "${#FAILED[@]}" -eq 0 ]; then echo "verify_all: ALL PASS"; exit 0; fi
echo "verify_all: FAILED: ${FAILED[*]}"; exit 1
