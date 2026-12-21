#!/usr/bin/env bash
# rebuild_all.sh  -  the whole game from the generators: the one rebuild order, each stage with its own check (FR 15-5).
# Usage: Tools/rebuild_all.sh [--from <stage>] [--to <stage>] [--only stage,stage] [--dry-run] [--list]
#   Tools/rebuild_all.sh --from world          after a change of scene code: world, rail scenes, assembly, bakes, checks, captures, build
#   Tools/rebuild_all.sh --only assemble       one stage alone; every stage may be repeated
#   Tools/rebuild_all.sh --dry-run             print the commands, start nothing
# A stage stops the run at its first failed command or check and says how to go on. Output: Logs/rebuild_<date>/<stage>.txt.
# Rules behind the order: the café patch (cafe_layout.py) comes after build_layout.py, which writes the layout from scratch; the rail scenes
# come before the assembly, which links the station doors to them; the bakes come after the assembly, which adds the café lights; occlusion
# comes after the bakes. A later run of the assembly alone keeps the bakes (15-1) - build the world again and the scenes need new bakes.
# One Unity process at a time: close the Editor first. A fresh container needs git lfs pull and Tools/setup_env.sh.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT" || exit 2
export PATH="$HOME/.local/bin:$PATH"
BPY="${BPY:-/home/user/bpyvenv/bin/python}"
STAGES=(env layout data meshes import world rail assemble bake occlusion tests captures build)   # "models" runs only when it is named

run()  { echo "  > $*"; [ $DRY = 1 ] || nice "$@"; }                    # a command that must work
unity() { run bash Tools/unity/run_method.sh "$@"; }
soft() { echo "  > $*   (measured, not a gate)"; [ $DRY = 1 ] || nice "$@" || echo "  WARN: exit code $? of $1 $2"; }

about() { case "$1" in
  env) echo "Python environments, LFS files, no open Editor" ;;
  layout) echo "layout JSON with the café patch; check: validator, walkable (10 min)" ;;
  data) echo "what is derived from the layout: lanes, beats, timetables, map, perf routes; check: check_lanes, tests (10 min)" ;;
  meshes) echo "Blender models and textures of the town and the café; check: clearance (5 min)" ;;
  models) echo "vehicles, trains, bus, taxi, stops, bike, scooter, ride body (only with --only models; new FBX time stamps)" ;;
  import) echo "Unity: project settings, import rules, materials" ;;
  world) echo "Unity: the three town scenes (removes their bakes)" ;;
  rail) echo "Unity: the six rail scenes, assembled and baked" ;;
  assemble) echo "Unity: GameRuntime, café, vehicles, station doors in the town scenes" ;;
  bake) echo "Unity: light bakes evening, night, day (10-15 min each); check: every baked object linked" ;;
  occlusion) echo "Unity: occlusion data of the town scenes" ;;
  tests) echo "Tools/test_all.sh" ;;
  captures) echo "Unity: town, rail and menu pictures; check: look_check" ;;
  build) echo "Unity: Linux player (scripted train ride in it), then the Windows player" ;;
esac; }

st_env() {
  run bash Tools/setup_env.sh --check || return 1
  if pgrep -fi -- "-projectPath $ROOT( |$)" >/dev/null; then echo "  Unity is running on this project: close it first"; [ $DRY = 1 ] || return 1; fi
  local p; p="$(find Assets -type f \( -name '*.fbx' -o -name '*.png' -o -name '*.wav' -o -name '*.asset' -o -name '*.exr' \) -size -200c \
    -exec grep -lam1 '^version https://git-lfs' {} + 2>/dev/null | head -3)"
  if [ -n "$p" ]; then echo "  LFS pointers instead of files (git lfs pull):"; echo "$p"; [ $DRY = 1 ] || return 1; fi
}
st_layout() {
  run "$BPY" Tools/world/layout/build_layout.py &&
  run "$BPY" Tools/world/cafe/cafe_layout.py &&
  run "$BPY" Tools/world/layout/check_walkable.py
}
st_data() {
  run python3 Tools/world/traffic/build_lanes.py &&
  run python3 Tools/world/traffic/check_lanes.py &&
  run python3 Tools/world/traffic/test_build_lanes.py &&
  run python3 Tools/town_life/place_beats.py &&
  run python3 Tools/world/trains/timetable.py &&
  run python3 Tools/town_life/bus_timetable.py &&
  run python3 Tools/game/make_perf_routes.py &&
  run "$BPY" Tools/game/map/build_map.py &&
  run "$BPY" -m unittest Tools/game/map/test_build_map.py
}
st_meshes() {
  run "$BPY" Tools/world/blender/buildings.py &&
  run "$BPY" Tools/world/blender/streets_build.py &&
  run "$BPY" Tools/world/blender/nature_build.py &&
  run "$BPY" Tools/world/cafe/cafe_build.py &&
  run "$BPY" Tools/world/upgrade/check_clearance.py
}
st_models() {
  local s
  for s in traffic/vehicles_build trains/trains_build transit/transit_build transit/taxi_build transit/bus_build bike/bike_build share/share_build car/ride_body_build; do
    run "$BPY" "Tools/world/$s.py" || return 1
  done
}
st_import() {
  unity FtfLook.EditorTools.FtfProjectSetup.ApplyBatch &&
  unity Iwatsuki.EditorTools.IwImportRules.ReimportBatch &&
  unity Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch
}
st_world()     { unity Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch; }
st_rail()      { unity Game.EditorTools.RailScenes.BuildAllBatch; }
st_assemble()  { unity Game.EditorTools.GameAssembler.AssembleAllBatch; }
st_bake() {
  unity Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch &&
  unity Iwatsuki.EditorTools.IwWorldBuilder.BakeNightBatch &&
  unity Iwatsuki.EditorTools.IwWorldBuilder.BakeDayBatch &&
  run python3 Tools/world/restore_cafe_ids.py --check
}
st_occlusion() { unity Iwatsuki.EditorTools.IwWorldBuilder.OcclusionBatch; }
st_tests()     { run bash Tools/test_all.sh; }
st_captures() {
  unity Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch -iwRes "${RES:-960x540}" &&
  unity Game.EditorTools.RailCapture.CaptureBatch &&
  unity Game.EditorTools.MenuTownCapture.CaptureBatch &&
  run python3 Tools/look_check.py Captures/world/unity/Iwatsuki_Evening/spawns &&
  run python3 Tools/look_check.py Captures/world/unity/Iwatsuki_Night/spawns &&
  run python3 Tools/look_check.py Captures/menu_town || return 1
  soft python3 Tools/walk_mean.py Captures/world/unity/Iwatsuki_Evening/walk --target 23.5 --tol 0.5
  soft python3 Tools/walk_mean.py Captures/world/unity/Iwatsuki_Night/walk --target 12.5 --tol 0.5
}
st_build() {
  unity Game.EditorTools.GameBuild.BuildLinux -ftfDev &&
  run bash Tools/game/rail_smoke.sh &&
  unity Game.EditorTools.GameBuild.BuildWindows
}

DRY=0; FROM=""; TO=""; ONLY=""
while [ $# -gt 0 ]; do case "$1" in
  --dry-run) DRY=1 ;; --from) FROM="${2:-}"; shift ;; --to) TO="${2:-}"; shift ;; --only) ONLY="${2:-}"; shift ;;
  --list) for s in "${STAGES[@]}" models; do printf '%-10s %s\n' "$s" "$(about "$s")"; done; exit 0 ;;
  *) sed -n '2,6p' "$0" >&2; exit 2 ;;
esac; shift; done
known() { [ -n "$(about "$1")" ] || { echo "no stage '$1' (see --list)" >&2; exit 2; }; }
TODO=()
if [ -n "$ONLY" ]; then
  [ -z "$FROM$TO" ] || { echo "--only goes without --from / --to" >&2; exit 2; }
  for s in ${ONLY//,/ }; do known "$s"; TODO+=("$s"); done
else
  for s in $FROM $TO; do known "$s"; [ "$s" != models ] || { echo "models runs only with --only models" >&2; exit 2; }; done
  on=0; [ -n "$FROM" ] || on=1
  for s in "${STAGES[@]}"; do
    [ "$s" = "$FROM" ] && on=1
    [ $on = 1 ] && TODO+=("$s")
    [ "$s" = "$TO" ] && break
  done
  [ ${#TODO[@]} -gt 0 ] || { echo "--from $FROM comes after --to $TO" >&2; exit 2; }
  [ "${TODO[0]}" = env ] || TODO=(env "${TODO[@]}")                      # the requirements are checked on every longer run
fi
OUT="$ROOT/Logs/rebuild_$(date +%Y%m%d_%H%M%S)"; [ $DRY = 1 ] || mkdir -p "$OUT" || exit 2
for s in "${TODO[@]}"; do
  t0=$(date +%s); echo "=== $s: $(about "$s")"
  if [ $DRY = 1 ]; then st_$s; continue; fi
  st_$s 2>&1 | tee "$OUT/$s.txt" | grep -aE '^  > |^  WARN|FAIL|ERROR|(^|[^A-Za-z])error CS|exit code|Traceback|PASS$|done'
  if [ "${PIPESTATUS[0]}" -ne 0 ]; then
    echo "=== $s FAILED after $(( $(date +%s)-t0 )) s: $OUT/$s.txt"; tail -5 "$OUT/$s.txt" | sed 's/^/    /'
    echo "    after the fix: Tools/rebuild_all.sh $([ -n "$ONLY" ] && echo "--only $s" || echo "--from $s${TO:+ --to $TO}")"; exit 1
  fi
  echo "=== $s ok ($(( $(date +%s)-t0 )) s)"
done
[ $DRY = 1 ] || echo "=== rebuild_all: ${TODO[*]} ok ($OUT)"
