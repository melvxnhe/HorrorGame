#!/usr/bin/env bash
# rebuild_all.sh  -  the whole game from the generators to checked scenes, pictures and players: the one rebuild order (FR 15-5, FR-423).
# Usage: Tools/rebuild_all.sh [--from <stage|step>] [--to <stage|step>] [--only a,b] [--quick] [--keep-bakes] [--new] | --list | --status | --dry-run | --check | --selftest
#   Tools/rebuild_all.sh                       goes on with an unfinished run (after an error, a restart of the machine, Ctrl-C), else starts one
#   Tools/rebuild_all.sh --from world          a new run after a change of scene code: world, bakes, assembly, checks, tests, pictures, players
#   Tools/rebuild_all.sh --keep-bakes          code, materials or things that take no baked light changed: patches instead of a new world, no bake
#   Tools/rebuild_all.sh --quick --to checks   coarse bakes (3-9 minutes a scene) to judge a change by: never commit those scenes; no player is built from them
#   Tools/rebuild_all.sh --new ...             drops an unfinished run and starts the given one
# Every step leaves a marker in Logs/rebuild/ when it is done; a run stops at its first failed step and goes on there. A picture run that was killed
# goes on with the next picture. "soft" steps are measured, not a gate. A finished run is moved to Logs/rebuild_<date>/ with the output of every step.
# Rules behind the order: the café patch (cafe_layout.py) comes after build_layout.py, which writes the layout from scratch; the wear map needs layout and
# lanes and writes the plan that streets_edges.py reads, and streets_edges.py is draped over the finished ground, so it is the last model; the rail
# scenes come before the assembly, which links the station doors to them; the bakes come after an assembly, which adds the café and its lights; a
# second assembly ties the baked light of the open café (night) to it; occlusion is the last thing written into a town scene.
# A bake runs alone on the machine (the light baker needs 6-7 GB and is killed silently without them): such a step waits for its turn.
# --check: does every generator under Tools/ have its place here? --selftest: does a broken run go on where it stopped? (both in verify_all.sh)
# Close the Editor first. A fresh container needs git lfs pull and Tools/setup_env.sh. BPY=<python> BAKE_MB=7000 BAKE_WAIT=<s> BAKE_BESIDE=1 (other
# Editors may run beside a bake when the memory is there).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT" || exit 2
export PATH="$HOME/.local/bin:$PATH" BPY="${BPY:-/home/user/bpyvenv/bin/python}" REBUILD_PID=$$

STAGES="layout data textures meshes models import patch world rail bake finish checks tests captures build"
OPTIONAL=" models patch "                                                   # run only when they are named, patch also with --keep-bakes
about() { case "$1" in
  layout) echo "layout JSON with the café patch; check: walkable (10 min)" ;;
  data) echo "what is derived from the layout: lanes, beats, timetables, map, perf routes (10 min)" ;;
  textures) echo "painted wear of the town, ground tiles, skies (3 min)" ;;
  meshes) echo "models and textures of town and café, the borders of the ground last; check: clearance (5 min)" ;;
  models) echo "vehicles, trains, bus, taxi, stops, bike, scooter, station pictures; check: figures (only when named; new FBX time stamps)" ;;
  import) echo "Unity: project settings, import rules, materials, skies, pocket items" ;;
  patch) echo "Unity: the patches of finished scenes, the bakes stay (instead of world, rail and bake; --keep-bakes)" ;;
  world) echo "Unity: the three town scenes, first assembly (removes their bakes)" ;;
  rail) echo "Unity: the six rail scenes, assembled and baked" ;;
  bake) echo "Unity: light of evening, night (café open and closed) and day (35, 70 and 35 min; --quick 3-9 min each)" ;;
  finish) echo "Unity: last assembly, occlusion" ;;
  checks) echo "bake links, world and scene checks" ;;
  tests) echo "Tools/test_all.sh, UI pages" ;;
  captures) echo "Unity: town, rail and menu pictures; look_check, walk means" ;;
  build) echo "Unity: Linux player with both scripted rides, then the Windows player" ;;
esac; }
# stage | step | how | command.   how: run, unity (batch method), bake (a unity step alone on the machine), soft (measured, not a gate)
steps() { cat <<'EOF'
layout|layout|run|$BPY Tools/world/layout/build_layout.py
layout|layout_cafe|run|$BPY Tools/world/cafe/cafe_layout.py
layout|walkable|run|$BPY Tools/world/layout/check_walkable.py
data|lanes|run|python3 Tools/world/traffic/build_lanes.py
data|lanes_check|run|python3 Tools/world/traffic/check_lanes.py && python3 Tools/world/traffic/test_build_lanes.py
data|beats|run|python3 Tools/town_life/place_beats.py
data|timetables|run|python3 Tools/world/trains/timetable.py && python3 Tools/town_life/bus_timetable.py
data|perf_routes|run|python3 Tools/game/make_perf_routes.py
data|map|run|$BPY Tools/game/map/build_map.py && $BPY -m unittest Tools/game/map/test_build_map.py
textures|town_wear|run|$BPY Tools/world/textures/town_wear.py
textures|town_ground|run|$BPY Tools/world/textures/town_ground.py
textures|town_road|run|$BPY Tools/world/textures/town_road.py
textures|town_edges|run|$BPY Tools/world/textures/town_edges.py
textures|street_things|run|$BPY Tools/world/textures/street_things_textures.py
textures|small_life|run|$BPY Tools/world/textures/small_life.py
textures|skies|run|$BPY Tools/world/sky/make_skies.py && $BPY Tools/world/sky/make_skies.py --check
meshes|buildings|run|$BPY Tools/world/blender/buildings.py
meshes|streets|run|$BPY Tools/world/blender/streets_build.py
meshes|nature|run|$BPY Tools/world/blender/nature_build.py
meshes|lamp_fittings|run|$BPY Tools/world/blender/light_build.py
meshes|cafe|run|$BPY Tools/world/cafe/cafe_build.py
meshes|cafe_items|run|$BPY Tools/world/cafe/cafe_items.py
meshes|streets_edges|run|$BPY Tools/world/blender/streets_edges.py
meshes|ground_closed|run|$BPY Tools/world/blender/streets_edges.py --check
meshes|houses_check|run|$BPY Tools/world/blender/check_houses.py
meshes|clearance|run|$BPY Tools/world/upgrade/check_clearance.py
meshes|ways_back|run|$BPY Tools/world/layout/check_ways_back.py
models|vehicles|run|$BPY Tools/world/traffic/vehicles_build.py
models|trains|run|$BPY Tools/world/trains/trains_build.py
models|bus_stops|run|$BPY Tools/world/transit/transit_build.py
models|taxi|run|$BPY Tools/world/transit/taxi_build.py
models|bus|run|$BPY Tools/world/transit/bus_build.py
models|bike|run|$BPY Tools/world/bike/bike_build.py
models|scooter|run|$BPY Tools/world/share/share_signs.py && $BPY Tools/world/share/share_build.py
models|ride_body|run|$BPY Tools/world/car/ride_body_build.py
models|figures|run|$BPY Tools/world/people/check_figures.py
models|station_art|run|$BPY Tools/world/station/signs.py && $BPY Tools/world/station/station_art.py && $BPY Tools/world/station/shell_iwatsuki.py && $BPY Tools/world/station/shell_higashi.py && $BPY Tools/world/station/plaza_wear.py && $BPY Tools/world/station/train_spill.py && $BPY Tools/world/station/scenery.py --missing
import|project|unity|FtfLook.EditorTools.FtfProjectSetup.ApplyBatch
import|reimport|unity|Iwatsuki.EditorTools.IwImportRules.ReimportBatch
import|materials|unity|Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch
import|sky_materials|unity|Iwatsuki.EditorTools.IwWorldBuilder.SkiesBatch
import|items|unity|Game.EditorTools.ItemModelBuilder.BuildBatch
patch|patch_traffic|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchTrafficBatch
patch|patch_trains|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchTrainsBatch
patch|patch_transit|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchTransitBatch
patch|patch_beats|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchBeatsBatch
patch|patch_town|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchTownBatch
patch|patch_props|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchPropsBatch
patch|patch_perf|unity|Iwatsuki.EditorTools.IwWorldBuilder.PatchPerfBatch
patch|carriages|unity|Game.EditorTools.CarriageBuilder.RebuildTilesBatch
world|world|unity|Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch
rail|rail_iwatsuki_evening|bake|Game.EditorTools.RailScenes.BuildIwatsukiBatch -railOnly=evening $RAIL_QUICK
rail|rail_iwatsuki_night|bake|Game.EditorTools.RailScenes.BuildIwatsukiBatch -railOnly=night $RAIL_QUICK
rail|rail_higashi_evening|bake|Game.EditorTools.RailScenes.BuildHigashiBatch -railOnly=evening $RAIL_QUICK
rail|rail_higashi_night|bake|Game.EditorTools.RailScenes.BuildHigashiBatch -railOnly=night $RAIL_QUICK
rail|rail_train|bake|Game.EditorTools.RailScenes.BuildTrainBatch $RAIL_QUICK
bake|assemble_before|unity|Game.EditorTools.GameAssembler.AssembleAllBatch
bake|bake_evening|bake|Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch $TOWN_QUICK
bake|bake_night|bake|Iwatsuki.EditorTools.IwWorldBuilder.BakeNightBatch $TOWN_QUICK
bake|bake_day|bake|Iwatsuki.EditorTools.IwWorldBuilder.BakeDayBatch $TOWN_QUICK
finish|assemble|unity|Game.EditorTools.GameAssembler.AssembleAllBatch
finish|confirm_world|unity|$CONFIRM
finish|occlusion|unity|Iwatsuki.EditorTools.IwWorldBuilder.OcclusionBatch
checks|bake_links|run|python3 Tools/world/restore_cafe_ids.py --check
checks|validate|unity|Iwatsuki.EditorTools.IwWorldValidate.ValidateBatch
checks|scenes|unity|Game.EditorTools.GameSceneChecks.RunBatch $TOWN_QUICK
tests|tests|run|bash Tools/test_all.sh --skip bakelinks,validate,scenes --out $OUT/tests
tests|ui_pages|run|bash Tools/game/ui_stress.sh rebuild
captures|town_pictures|unity|Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch -iwRes ${RES:-960x540} -iwSince $SINCE
captures|rail_pictures|unity|Game.EditorTools.RailCapture.CaptureBatch -iwSince $SINCE
captures|menu_pictures|unity|Game.EditorTools.MenuTownCapture.CaptureBatch
captures|look|run|python3 Tools/look_check.py Captures/world/unity/Iwatsuki_Evening/spawns && python3 Tools/look_check.py Captures/world/unity/Iwatsuki_Night/spawns
captures|look_menu|soft|python3 Tools/look_check.py Captures/menu_town
captures|walk_evening|soft|python3 Tools/walk_mean.py Captures/world/unity/Iwatsuki_Evening/walk Captures/world/unity/Iwatsuki_Evening/walk2 --target 23.5 --tol 0.5
captures|walk_night|soft|python3 Tools/walk_mean.py Captures/world/unity/Iwatsuki_Night/walk Captures/world/unity/Iwatsuki_Night/walk2 --target 12.5 --tol 0.5
build|linux|unity|Game.EditorTools.GameBuild.BuildLinux -ftfDev
build|town_ride|run|bash Tools/game/town_smoke.sh
build|rail_ride|run|bash Tools/game/rail_smoke.sh
build|windows|unity|Game.EditorTools.GameBuild.BuildWindows
EOF
}
# generators and tools with a main of their own that no step starts, and why (--check)
NOT_RUN="
Tools/game/clips/ Tools/game/map/extract_jp_font.py pictures and fonts of the phone, from pictures of the finished town
Tools/game/render_census.py Tools/game/ui_contact_sheet.py part of a script beside them
Tools/town_life/process.py Tools/town_life/traffic_audio.py Tools/town_life/train_audio.py Tools/world/station/rail_audio.py sounds: committed, made from paid or synthetic sources
Tools/world/people/people_prepare.py the figures: committed, their source data is not in the repository
Tools/world/layout/draw_map.py Tools/world/layout/validate_layout.py Tools/world/layout/clearance_closeups.py Tools/world/fill/ layout tools; build_layout.py runs the first two
Tools/world/blender/fbx_diff.py Tools/world/blender/buildings_zfight.py Tools/world/blender/bldg_hash.py Tools/world/blender/bldg_budget.py Tools/world/blender/bldg_views_cost.py Tools/world/layout/backdrop_sight.py Tools/world/station/shell_check.py Tools/world/unity/axis_probe.py measuring tools
Tools/world/blender/bldg_lab.py Tools/world/lab/ Tools/world/station/shell_lab.py the house lab: pictures without Unity
Tools/world/textures/win_ started by bldg_tex/windows.py when their script changed
scenery_view.py _preview.py _gallery.py blender/preview.py cafe_clearance.py cafe_faces.py previews and checks
"

# ------------------------------------------------------------------ --check, --selftest
check_places() { steps | python3 -c '
import os, re, sys
steps = sys.stdin.read(); skip = [w for l in sys.argv[1].splitlines() for w in l.split() if "/" in w or w.endswith(".py")]
files = [os.path.join(d, f).replace(os.sep, "/") for top in ("Tools/world", "Tools/town_life", "Tools/game") for d, _, fs in os.walk(top) for f in fs if f.endswith(".py")]
text = {f: open(f, encoding="utf-8").read() for f in files}
run, todo = set(), [f for f in files if f in steps]
while todo:                                                                  # what a step starts, and what that starts (a main or build call, a sub process)
    f = todo.pop()
    if f in run: continue
    run.add(f)
    for g in files:
        n = os.path.basename(g)[:-3]; a = re.search(r"import %s as (\w+)" % n, text[f]); a = a.group(1) if a else n
        if g not in run and (re.search(r"(?<![\w.])%s\.(main|run|build|write)\w*\(" % a, text[f]) or "\"%s.py\"" % n in text[f] or "/textures/" not in f and re.search(r"(import|from) %s\b" % n, text[f])): todo.append(g)       # a texture script borrows functions of others
missing = sorted(f for f in files if "__main__" in text[f] and f not in run and not any(s in f for s in skip) and not os.path.basename(f).startswith(("test_", "check_")))
for f in missing: print("  no step starts " + f + ": give it a place in steps() or a reason in NOT_RUN")
gone = sorted(set(p for p in re.findall(r"Tools/[\w/]+\.(?:py|sh)", steps) if not os.path.exists(p)))
for p in gone: print("  a step starts " + p + ", which is not there")
methods = "".join(open(os.path.join(d, f), encoding="utf-8").read() for d, _, fs in os.walk("Assets") for f in fs if f.endswith(".cs") and "Editor" in d)
lost = [m for m in re.findall(r"\|(?:unity|bake)\|[\w.]+\.(\w+)", steps) if not re.search(r"static void %s\(" % m, methods)]
for m in lost: print("  no batch method " + m)
# a check that no script starts breaks unseen (FR-544): every check_*.py, test_*.py and *Tests.RunBatch is started by the rebuild, test_all.sh or verify_all.sh
started = steps + "".join(open("Tools/" + f, encoding="utf-8").read() for f in ("test_all.sh", "verify_all.sh", "audio_check_set.sh"))
idle = [f for f in (os.path.join(d, f).replace(os.sep, "/") for d, _, fs in os.walk("Tools") for f in fs) if re.search(r"/(check|test)(_\w+)?\.py$", f) and f not in started]
for d, _, fs in os.walk("Assets"):
    for f in fs:
        if f.endswith("Tests.cs") and "static void RunBatch(" in open(os.path.join(d, f), encoding="utf-8").read() and "." + f[:-3] + ".RunBatch" not in started: idle.append(os.path.join(d, f))
for f in idle: print("  nothing starts the check " + f + ": give it a line in test_all.sh or verify_all.sh")
bad = len(missing) + len(gone) + len(lost) + len(idle)
print("rebuild_all --check: %d generators and tools, %d with a place, %d FAIL" % (len(files), len(run), bad))
sys.exit(1 if bad else 0)' "$NOT_RUN"; }

self_test() {   # a made-up list of steps in a temporary folder: stop at an error, go on, kill, go on, finish, start anew
  local d me fails=0; d="$(mktemp -d)"; me="$ROOT/Tools/rebuild_all.sh"
  printf '%s\n' "a|one|run|echo x >> $d/one" "a|two|run|echo x >> $d/two; [ -e $d/fixed ]" "a|try|soft|false" "b|three|run|echo x >> $d/three; echo \$SINCE >> $d/since; [ -e $d/again ] || { touch $d/again; kill -9 \$REBUILD_PID; exit 1; }" "b|four|run|echo x >> $d/four" > "$d/steps"
  t() { local what="$1" want="$2"; shift 2; REBUILD_STEPS="$d/steps" REBUILD_DIR="$d/run" bash "$me" "$@" > "$d/out" 2>&1; local rc=$?; [ $rc = "$want" ] && echo "  PASS $what" || { echo "  FAIL $what: exit code $rc, not $want"; sed 's/^/    /' "$d/out"; fails=$((fails+1)); }; }
  n() { local have; have="$(cat "$d/$1" 2>/dev/null | wc -l)"; [ "$have" = "$2" ] && echo "  PASS step $1 ran $2 x" || { echo "  FAIL step $1 ran $have x, not $2"; fails=$((fails+1)); }; }
  t "stops at a failed step" 1; t "another run beside an unfinished one is refused" 2 --from b; touch "$d/fixed"
  t "killed in step three" 137; sleep 1; t "goes on after the kill and ends" 0; n one 1; n two 2; n three 2; n four 1
  [ "$(sort -u "$d/since" | wc -l)" = 1 ] && echo "  PASS the start of a killed step stays, and so its pictures" || { echo "  FAIL a killed step forgets when it began"; fails=$((fails+1)); }
  [ ! -d "$d/run" ] && echo "  PASS the finished run is put aside" || { echo "  FAIL the finished run is still there"; fails=$((fails+1)); }
  t "a new run after it" 0 --only four; n four 2; t "an unknown step is refused" 2 --only nothing
  rm -rf "$d"; echo "rebuild_all --selftest: $fails FAIL"; [ $fails = 0 ]
}

# ------------------------------------------------------------------ requirements, checked at every start
requirements() {
  bash Tools/setup_env.sh --check || return 1
  command -v gcc >/dev/null && python3 -c 'import numpy, PIL' 2>/dev/null || { echo "  the steps need gcc (check_ways_back.py) and a python3 with numpy and pillow (lanes, picture checks)"; return 1; }
  if pgrep -fi -- "-projectPath $ROOT( |$)" >/dev/null; then echo "  Unity is running on this project: close it first"; return 1; fi
  rm -f Temp/UnityLockfile
  local p; p="$(find Assets Tools -type f ! -name '*.meta' -size -200c -exec grep -lam1 '^version https://git-lfs' {} + 2>/dev/null | head -3)"
  if [ -n "$p" ]; then echo "  LFS pointers instead of files (git lfs pull):"; echo "$p"; return 1; fi
}

# The light baker is a process of its own beside the Editor. Without memory the kernel ends it, and the scene comes back dark.
alone() {
  local t=0 mb others limit="${BAKE_WAIT:-14400}"
  exec 7>/tmp/iw_rebuild_bake.lock
  while :; do
    mb=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); others=$(ps -eo comm= | grep -cxE 'LightBaker'); [ "${BAKE_BESIDE:-0}" = 1 ] || others=$(ps -eo comm= | grep -cxE 'LightBaker|Unity')
    [ "$others" = 0 ] && [ "$mb" -ge "${BAKE_MB:-7000}" ] && flock -n 7 && return 0
    [ $t = 0 ] && echo "  waits for its turn: $others other Editors or bakers, $mb MB free (needs none and ${BAKE_MB:-7000} MB)"
    [ $t -ge "$limit" ] && { echo "  gave up after $limit s"; return 1; }
    sleep 20; t=$((t+20))
  done
}
one() {  # one <how> <command>
  local how="$1" c="$2" rc f
  case "$how" in unity|bake) c="bash Tools/unity/run_method.sh $c" ;; esac
  echo "  > $(eval "echo \"$(sed 's/[\\"`]/\\&/g' <<<"$c")\"")"
  if [ "$how" != bake ]; then
    nice bash -c "$c"; rc=$?
    [ $rc = 137 ] && [ "$how" = unity ] && { echo "  killed for lack of memory: once more"; nice bash -c "$c"; rc=$?; }
    return $rc
  fi
  f="$(mktemp)"
  for try in 1 2; do
    alone || { rm -f "$f"; return 1; }
    nice bash -c "$c" 2>&1 7>&- | tee "$f"; rc=${PIPESTATUS[0]}; exec 7>&-
    [ $rc = 0 ] && break
    [ $try = 1 ] && { [ $rc = 137 ] || grep -qa 'the light baker was killed' "$f"; } && echo "  killed for lack of memory: once more" && continue
    break
  done
  rm -f "$f"; return $rc
}

# ------------------------------------------------------------------ options
DRY=0; FROM=""; TO=""; ONLY=""; QUICK=0; KEEP=0; NEW=0; STATUS=0; ARGS=""
[ -z "${REBUILD_STEPS:-}" ] || { steps() { cat "$REBUILD_STEPS"; }; STAGES="a b"; requirements() { :; }; about() { case "$1" in a|b) echo "test" ;; esac; }; }
known() { case " $STAGES " in *" $1 "*) return ;; esac; steps | cut -d'|' -f2 | grep -qx -- "$1" || { echo "no stage or step '$1' (see --list)" >&2; exit 2; }; }
while [ $# -gt 0 ]; do case "$1" in
  --dry-run) DRY=1 ;; --new) NEW=1 ;; --status) STATUS=1 ;; --quick) QUICK=1; ARGS+=" --quick" ;; --keep-bakes) KEEP=1; ARGS+=" --keep-bakes" ;;
  --from) FROM="${2:-}"; known "$FROM"; ARGS+=" --from $FROM"; shift ;; --to) TO="${2:-}"; known "$TO"; ARGS+=" --to $TO"; shift ;; --only) ONLY="${2:-}"; ARGS+=" --only $ONLY"; shift ;;
  --list) for s in $STAGES; do printf '%-10s %s\n' "$s" "$(about "$s")"; steps | awk -F'|' -v s="$s" '$1 == s { printf "    %-24s %s\n", $2, $4 }'; done; exit 0 ;;
  --check) check_places; exit $? ;; --selftest) self_test; exit $? ;;
  *) sed -n '3,9p' "$0" >&2; exit 2 ;;
esac; shift; done
[ -z "$ONLY" ] || [ -z "$FROM$TO" ] || { echo "--only goes without --from / --to" >&2; exit 2; }
for s in ${ONLY//,/ }; do known "$s"; done

DIR="${REBUILD_DIR:-$ROOT/Logs/rebuild}"
if [ $DRY = 0 ]; then
  if [ $STATUS = 1 ]; then [ -d "$DIR" ] || { echo "no unfinished run"; exit 0; }; echo "run:$(cat "$DIR/args")"; cat "$DIR/log"; exit 0; fi
  if [ $NEW = 1 ] && [ -d "$DIR" ]; then mv "$DIR" "${DIR}_dropped_$(date +%Y%m%d_%H%M%S)"; fi
  if [ -f "$DIR/args" ]; then
    [ -z "$ARGS" ] || [ "$ARGS" = "$(cat "$DIR/args")" ] || { echo "an unfinished run is there (options:$(cat "$DIR/args")): Tools/rebuild_all.sh goes on with it, --new$ARGS drops it" >&2; exit 2; }
    ARGS="$(cat "$DIR/args")"; set -- $ARGS; FROM=""; TO=""; ONLY=""; QUICK=0; KEEP=0
    while [ $# -gt 0 ]; do case "$1" in --quick) QUICK=1 ;; --keep-bakes) KEEP=1 ;; --from) FROM="$2"; shift ;; --to) TO="$2"; shift ;; --only) ONLY="$2"; shift ;; esac; shift; done
    echo "=== goes on with the unfinished run (options:${ARGS:- none}), $(ls "$DIR" | grep -c '\.ok$') steps are done"
    was="$(cat "$DIR/commit" 2>/dev/null)"; now="$(git rev-parse --short HEAD 2>/dev/null)"
    [ "$was" = "$now" ] || echo "    the code moved from $was to $now meanwhile: if that concerns a step that is done, start again with --new --from <step>"
  else
    mkdir -p "$DIR" || exit 2; git rev-parse --short HEAD > "$DIR/commit" 2>/dev/null; echo "$ARGS" > "$DIR/args.new"; mv "$DIR/args.new" "$DIR/args"
  fi
  exec 9>"$DIR/lock"; flock -n 9 || { echo "a rebuild is running here already" >&2; exit 2; }
fi

# ------------------------------------------------------------------ the steps of this run
TODO=(); on=0; [ -n "$FROM" ] || on=1
while IFS='|' read -r stage name how cmd; do
  if [ -n "$ONLY" ]; then [[ ",$ONLY," == *",$stage,"* || ",$ONLY," == *",$name,"* ]] && TODO+=("$stage|$name|$how|$cmd"); continue; fi
  [ -n "$TO" ] && [ "${ended:-}" = 1 ] && [ "$stage" != "$TO" ] && break
  { [ "$stage" = "$FROM" ] || [ "$name" = "$FROM" ]; } && on=1
  if [ $on = 1 ]; then
    skip=0
    if [[ "$OPTIONAL" == *" $stage "* ]] && [ "$stage" != "$FROM" ] && [ "$stage" != "$TO" ]; then skip=1; fi
    if [ $KEEP = 1 ]; then case "$stage" in patch) skip=0 ;; layout|data|textures|meshes|world|rail|bake) skip=1 ;; esac; fi
    [ $KEEP = 1 ] && [ "$name" = reimport ] && skip=1                        # new lightmap UVs would not fit the kept bakes
    [ $skip = 1 ] || TODO+=("$stage|$name|$how|$cmd")
  fi
  [ "$name" = "$TO" ] && break; [ "$stage" = "$TO" ] && ended=1
done < <(steps)
[ ${#TODO[@]} -gt 0 ] || { echo "nothing to do: --from $FROM comes after --to $TO, or --keep-bakes leaves it out" >&2; [ $DRY = 1 ] || rm -rf "$DIR"; exit 2; }
export OUT="$DIR" RAIL_QUICK="" TOWN_QUICK="" CONFIRM="Game.EditorTools.GameSceneChecks.ConfirmWorldBatch"
if [ $QUICK = 1 ]; then RAIL_QUICK="-railQuick" TOWN_QUICK="-iwBakeQuick"; echo "=== quick bakes: to judge a change, never commit these scenes"; fi
has() { printf '%s\n' "${TODO[@]}" | cut -d'|' -f1,2 | tr '|' '\n' | grep -qx -- "$1"; }
[ $DRY = 1 ] || requirements || { echo "=== not ready"; exit 1; }

last=""
for s in "${TODO[@]}"; do
  IFS='|' read -r stage name how cmd <<<"$s"
  [ "$stage" = "$last" ] || { echo "=== $stage: $(about "$stage")"; last="$stage"; }
  # the stamp of a world is confirmed by hand only where patches brought finished scenes up to date; new scenes carry the right one, and the scene checks prove it
  if [ "$name" = confirm_world ] && ! has patch; then continue; fi
  if [ $DRY = 1 ]; then echo "  $name ($how): $cmd" | sed "s#\$BPY#$BPY#g; s#\$RAIL_QUICK#$RAIL_QUICK#; s#\$TOWN_QUICK#$TOWN_QUICK#; s#\$CONFIRM#$CONFIRM#"; continue; fi
  [ -e "$DIR/$name.ok" ] && { echo "--- $name: done before"; continue; }
  t0=$(date +%s); echo "$(date -u +%H:%M:%S) start $name" >> "$DIR/log"
  [ -e "$DIR/$name.begun" ] || touch "$DIR/$name.begun"; export SINCE="$(stat -c %Y "$DIR/$name.begun")"        # pictures newer than this are not taken again after a kill
  one "$how" "$cmd" 2>&1 9>&- | tee "$DIR/$name.txt" | grep -aE '^  > |^  WARN|^  waits|once more|FAIL|ERROR|(^|[^A-Za-z])error CS|exit code: [1-9]|Traceback|PASS$'
  rc=${PIPESTATUS[0]}; took=$(( $(date +%s)-t0 ))
  if [ $rc = 0 ] || [ "$how" = soft ]; then
    [ $rc = 0 ] && word=ok || word="WARN exit code $rc (measured, not a gate)"
    echo "$(date -u +%H:%M:%S) $word $name (${took} s)" >> "$DIR/log"; touch "$DIR/$name.ok"; echo "--- $name $word ($took s)"; continue
  fi
  echo "$(date -u +%H:%M:%S) FAIL $name (exit code $rc)" >> "$DIR/log"; [ $rc = 137 ] || rm -f "$DIR/$name.begun"
  echo "=== $name FAILED after $took s (exit code $rc): $DIR/$name.txt"; tail -5 "$DIR/$name.txt" | sed 's/^/    /'
  echo "    after the fix: Tools/rebuild_all.sh goes on with $name; Tools/rebuild_all.sh --new --from <step>${TO:+ --to $TO} when an earlier step has to run again"; exit 1
done
[ $DRY = 1 ] && exit 0
echo "$(date -u +%H:%M:%S) done" >> "$DIR/log"; end="${DIR}_$(date +%Y%m%d_%H%M%S)"; mv "$DIR" "$end"
echo "=== rebuild_all: ${#TODO[@]} steps ok ($end)"
