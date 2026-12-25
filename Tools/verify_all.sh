#!/usr/bin/env bash
# Run every cheap, Editor-free check of the repo: secrets, licences and credits, picture look check, audio checker tests, audiometrics
# tests, the game's own foley clips, the level table and mix check of the whole game, the clips of town, taxi and bus, the bake links of the
# generated scenes, the prop list of the streets generator, the people in the vehicles, the unit tests that run outside the Editor, the guard
# over Unity logs, the rebuild order, the zip script, the ledger, the names and numbers in the papers.
# Usage: Tools/verify_all.sh            (about 4 minutes; exit 0 only if every step ran and passed, 1 = a step failed, 2 = not a full run)
# A step that has nothing to work with (LFS pointers instead of files, no bpy, no Editor for its compiler) says NOT CHECKED and is named
# at the end: a fresh clone needs git lfs pull and Tools/setup_env.sh for a full run.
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
FAILED=(); SKIPPED=()
BPY="${BPY:-/home/user/bpyvenv/bin/python}"                 # Python with Blender's bpy (HANDOVER.md "Phase W")
source Tools/unity/editor_env.sh                            # UNITY_DATA: the compiler of the unit tests
step() { # step <name> [-lfs <file>]... [-exe <program>] <command...>   -lfs: a file that has to be there for real, -exe: a program it needs
  local name="$1" why="" rc; shift
  while :; do case "$1" in
    -lfs) [ -e "$2" ] && head -c 60 "$2" | grep -qa '^version https://git-lfs' && why="git lfs pull first"; shift 2 ;;
    -exe) [ -x "$2" ] || why="$2 is not there"; shift 2 ;;
    *) break ;;
  esac; done
  echo "=== $name"
  if [ -n "$why" ]; then rc=77; else "$@"; rc=$?; why="git lfs pull first"; fi
  case $rc in
    0) echo "--- $name: PASS" ;;
    77) echo "--- $name: NOT CHECKED ($why)"; SKIPPED+=("$name") ;;
    *) echo "--- $name: FAIL"; FAILED+=("$name") ;;
  esac
}
step check_secrets "$PY" Tools/check_secrets.py
step check_credits "$PY" Tools/check_credits.py
step check_credits_selftest "$PY" Tools/check_credits.py --selftest
step look_check -lfs "$(ls Captures/evening/*.png 2>/dev/null | head -1)" "$PY" Tools/look_check.py Captures/evening/
step test_audio_check "$PY" Tools/test_audio_check.py
step test_audiometrics bash -c "cd docs/fears-to-fathom-audio/tools && '$PY' test_audiometrics.py"
WAV=Assets/Iwatsuki/Audio/Town/town_vending_hum.wav
step game_foley -lfs $WAV "$PY" Tools/audio_synth/game_foley.py --check
step audio_levels -lfs $WAV "$PY" Tools/audio_levels.py
step audio_levels_selftest -lfs $WAV "$PY" Tools/audio_levels.py --selftest
step town_clips -lfs $WAV "$PY" -I Tools/town_audio/check.py
step transit_clips -lfs $WAV "$PY" -I Tools/transit_audio/check.py
bake_links() { # exit code 2 = the bake files are LFS pointers
  "$PY" Tools/world/restore_cafe_ids.py --check; local rc=$?
  [ $rc -eq 2 ] && return 77; return $rc
}
step bake_links bake_links
step prop_instances -lfs Assets/Iwatsuki/Art/Kit/Prop_Bicycle.fbx -exe "$BPY" "$BPY" Tools/world/blender/streets_kit.py --check
step ground_textures -lfs Assets/Iwatsuki/Art/Textures/TownRoad/TownRoad_Blocks_Color.png -exe "$BPY" "$BPY" Tools/world/textures/town_road.py --check
step ground_closed -lfs Assets/Iwatsuki/Art/World/Streets_Edges.fbx -exe "$BPY" bash -c '"$0" Tools/world/blender/streets_edges.py --check | grep "^.world"; exit ${PIPESTATUS[0]}' "$BPY"      # no hole in the ground beside a house (FR-574)
houses() { # light round the lit windows, corner shade of framed plates, cable hooks off windows and signs (FR-562 to FR-564)
  "$BPY" Tools/world/blender/check_houses.py | grep -v '^FBX version'; return ${PIPESTATUS[0]}
}
step window_recipes -exe "$BPY" "$BPY" Tools/world/blender/test_window_uv.py
step houses -lfs Assets/Iwatsuki/Art/World/Bldg_Pref2.fbx -lfs Assets/Iwatsuki/Art/Kit/Prop_SignStop.fbx -exe "$BPY" houses
figures() { # arms, legs and passengers as the player sees them in the built vehicles (R4V-1 to R4V-4); exit code 2 = a model is only an LFS pointer
  "$BPY" Tools/world/people/check_figures.py | grep '^\[figures\]'; local rc=${PIPESTATUS[0]}
  [ $rc -eq 2 ] && return 77; return $rc
}
step figures -lfs Assets/Game/Art/Bike/PlayerBike.fbx -exe "$BPY" figures
station_pictures() { # the view from the train has no joints and stays dark enough; the printed timetables show the trains of the boards (R4R-3)
  "$BPY" Tools/world/station/scenery_view.py --check && "$BPY" Tools/world/station/station_art.py --check
}
step station_pictures -lfs Assets/Iwatsuki/Station/Scenery/scenery_far_evening.png -lfs Tools/world/sky/src/clouds.png -exe "$BPY" station_pictures
unit_tests() { # the eight suites that compile game code beside stubs, about 2 s each: town_audio did not compile for a day and nobody saw it (FR-544)
  local t bad=0 out; out="$(mktemp -d)"
  for t in Tools/unity/tests/*/run.sh; do
    if OUT_DIR="$out" bash "$t" > "$out/log" 2>&1; then echo "$t: $(tail -1 "$out/log")"; else echo "$t: FAIL"; grep -aE 'FAIL|error' "$out/log" | head -5 || tail -5 "$out/log"; bad=1; fi
  done
  rm -rf "$out"; return $bad
}
step unit_tests -exe "$UNITY_DATA/NetCoreRuntime/dotnet" unit_tests
step log_guard bash Tools/unity/tests/log_guard_test.sh
step rebuild_order bash Tools/rebuild_all.sh --check                       # every generator has its place in the one rebuild order (FR-423)
step rebuild_resume bash Tools/rebuild_all.sh --selftest
step zip_split python3 Tools/unity/zip_split.py --selftest                 # packs the Windows build, refuses a lost file (FR-543)
step ledger python3 Tools/fr_ledger.py --check
step docs python3 Tools/check_docs.py                                     # the papers name files, entry points and light numbers that exist (FR-605)
echo
[ "${#SKIPPED[@]}" -eq 0 ] || echo "NOT CHECKED: ${SKIPPED[*]}"
[ "${#FAILED[@]}" -eq 0 ] || { echo "verify_all: FAILED: ${FAILED[*]}"; exit 1; }
[ "${#SKIPPED[@]}" -eq 0 ] || { echo "verify_all: not a full run: ${#SKIPPED[@]} steps NOT CHECKED, the others PASS"; exit 2; }
echo "verify_all: ALL PASS"
