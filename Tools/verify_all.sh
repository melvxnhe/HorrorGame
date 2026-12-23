#!/usr/bin/env bash
# Run every cheap, Editor-free check of the repo: secrets, licences and credits, picture look check, audio checker tests, audiometrics
# tests, the game's own foley clips, the level table and mix check of the whole game, the bake links of the generated scenes, the prop list
# of the streets generator, the people in the built vehicles, the guard over Unity logs, the rebuild order.
# Usage: Tools/verify_all.sh            (about 3 minutes; exit 0 only if every step passes)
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
step check_credits "$PY" Tools/check_credits.py
step check_credits_selftest "$PY" Tools/check_credits.py --selftest
step look_check "$PY" Tools/look_check.py Captures/evening/
step test_audio_check "$PY" Tools/test_audio_check.py
step test_audiometrics bash -c "cd docs/fears-to-fathom-audio/tools && '$PY' test_audiometrics.py"
step game_foley "$PY" Tools/audio_synth/game_foley.py --check
step audio_levels "$PY" Tools/audio_levels.py
step audio_levels_selftest "$PY" Tools/audio_levels.py --selftest
bake_links() { # exit code 2 = the bake files are LFS pointers: nothing to check here, not a failure
  "$PY" Tools/world/restore_cafe_ids.py --check; local rc=$?
  if [ $rc -eq 2 ]; then echo "bake_links: NOT CHECKED (git lfs pull first)"; return 0; fi
  return $rc
}
step bake_links bake_links
BPY="${BPY:-/home/user/bpyvenv/bin/python}"                 # Python with Blender's bpy (HANDOVER.md "Phase W")
prop_instances() {
  if [ ! -x "$BPY" ]; then echo "prop_instances: NOT CHECKED (no bpy: BPY=/path/to/python)"; return 0; fi
  "$BPY" Tools/world/blender/streets_kit.py --check
}
step prop_instances prop_instances
station_pictures() { # the view from the train has no joints and stays dark enough; the printed timetables show the trains of the boards (R4R-3)
  if [ ! -x "$BPY" ]; then echo "station_pictures: NOT CHECKED (no bpy)"; return 0; fi
  "$BPY" Tools/world/station/scenery_view.py --check && "$BPY" Tools/world/station/station_art.py --check
}
step station_pictures station_pictures
figures() { # arms, legs and passengers as the player sees them in the built vehicles (R4V-1 to R4V-4, R5V-1); exit code 2 = a model is only an LFS pointer
  if [ ! -x "$BPY" ]; then echo "figures: NOT CHECKED (no bpy)"; return 0; fi
  "$BPY" Tools/world/people/check_figures.py | grep '^\[figures\]'; local rc=${PIPESTATUS[0]}
  if [ $rc -eq 2 ]; then echo "figures: NOT CHECKED in full (git lfs pull first)"; return 0; fi
  return $rc
}
step figures figures
step log_guard bash Tools/unity/tests/log_guard_test.sh
step rebuild_order bash Tools/rebuild_all.sh --check                       # every generator has its place in the one rebuild order (FR-423)
step rebuild_resume bash Tools/rebuild_all.sh --selftest
echo
if [ "${#FAILED[@]}" -eq 0 ]; then echo "verify_all: ALL PASS"; exit 0; fi
echo "verify_all: FAILED: ${FAILED[*]}"; exit 1
