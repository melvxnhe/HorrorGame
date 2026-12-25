# Plants in Unity: what to run, in this order

For the lead, once the Editor is signed in. One Unity process at a time, no other agent's heavy work beside it (an Editor with a town scene needs about 3 GB, a bake 4 GB, the night bake 6 to 7 GB).
Every command can simply be given again after a crash or a restart: imports, materials and prefabs are made anew in the same way, picture runs go on with `-iwSince`. Logs: `Logs/run_*.log`, exit code 0 = good.
**The times are guesses** for this machine (4 cores, no graphics card) unless a source is named: nothing of this has run in Unity yet. Steps 1 to 6 change no scene file; the town is judged there with its old light.

```
cd /home/user/HorrorGame
B=/home/user/bpyvenv/bin/python;  V=Design/FullReview/graphics/views;  R=Logs/plants/r1                # R: one new folder per round (Logs/ is not committed)
U() { nice -n 5 bash Tools/unity/run_method.sh "$@"; };  mkdir -p $R;  date +%s > $R/since              # the start of the round; NOT again when a run goes on
```

## 1. Without Unity (3 minutes)

```
$B Tools/world/plants/build.py --merge                       # kit entries of all families into materials/nature_baked_ids.json: the importer and the builder read them there
python3 Tools/world/plants/variants.py                       # which piece stands where, so that no twins stand side by side (after every merge); commit Assets/Iwatsuki/Layout/plants/variants.json
python3 Tools/world/plants/shader_check.py                   # leaf and depth-normals shader against Unity's CGIncludes: "PASS: 374 compiles, 0 failed, 0 problem(s)" (needs DXC, --dxc PATH)
bash Tools/world/plants/offline_compile.sh all               # all C# against the real DLLs: "compile_check: PASS (all)"
$B Tools/world/plants/census.py                              # triangles, draws and picture memory of the plants at all fixed views beside main's; which family is over its budget
```

## 2. Licence and first import (15 minutes or more by HANDOVER.md, plus about 1 minute per new 4096 picture: BC7 is packed by the processor)

`unity auth login` is a step in the browser that only the owner can do. Without it every command below ends with exit code 198.

```
U Iwatsuki.EditorTools.IwWorldBuilder.PlantImportBatch       # the first start imports the whole project; then the plants alone: "plant files imported: PASS, N files, pictures X MB"
```

Compare X with the budget of BRIEF.md. Killed in the middle: the same command goes on, finished files stay in `Library/`. Later rounds: 2 to 5 minutes; changed files import by themselves, so it is only needed after a change of a rule.

## 3. Materials, kit prefabs, files (3 minutes)

```
U Iwatsuki.EditorTools.IwWorldBuilder.PlantPrefabsBatch      # materials of the registry, prefabs of Tree_* and Plant_*; "plant prefabs: N, L with levels, I of them instanced"
U Iwatsuki.EditorTools.IwWorldBuilder.PlantCheckBatch -iwAssetsOnly
```

The check names what is wrong: leaf shader does not compile, order or distances of the levels, no `_Surf` picture, no vertex colours, material without instancing, prefab missing.
**Look at the shader first.** This is the first time that Unity's own generator and its two compilers see it. An error stands in the log as `Shader error in 'IW/Foliage'`, and all leaves are magenta.
The second new shader, `Hidden/IW/DepthNormals`, draws the picture from which the contact shadows of **everything** take their normals: if it fails, walls and people lose theirs too. Way back in one step: Project Settings > Graphics > Depth Normals = built-in.
From here on the present town scenes show the new prefabs whenever they are opened, because they hold prefab instances: do not save a town scene by hand.

## 4. The street as it was, with the new shader only (evening 10 minutes)

```
U Iwatsuki.EditorTools.IwPlantStage.CaptureBatch -iwScene Evening -iwSwap none -iwViews $V/ground_evening.json,$V/streets_evening.json -iwNoWalk -iwRes 960x540 -iwAA 1 -iwOut $R/none -iwSince $(cat $R/since)
python3 Tools/unity/picture_diff.py Captures/world/unity/Iwatsuki_Evening/views $R/none/Iwatsuki_Evening/gfx --min-step 4     # "missing" lines are normal: more views lie there than these
```

This separates two things: views without plants must be the same as the committed ones, contact shadows included (if not, this container draws differently, and nothing below can be compared with them); in views with plants it shows what
the shader alone does. New prefabs already show here, on the places of the old scene: for the shader by itself run this step before step 3.

## 5. The new plants in the town, three times of day (evening 15, night 10, day 10 minutes; walks 15 more)

```
stage() { U Iwatsuki.EditorTools.IwPlantStage.CaptureBatch -iwRes 960x540 -iwSince $(cat $R/since) "$@"; }
stage -iwScene Evening -iwViews $V/ground_evening.json,$V/streets_evening.json,$V/light_evening.json -iwNoWalk -iwOut $R/new
stage -iwScene Night   -iwViews $V/ground_night.json,$V/streets_night.json,$V/light_night.json       -iwNoWalk -iwOut $R/new
stage -iwScene Day     -iwViews $V/ground_day.json,$V/streets_day.json,$V/light_day.json             -iwNoWalk -iwOut $R/new
```

- The stage draws with 2 samples for each pixel like the game (`-iwAA 1|2`, default 2; the line `FTF-CAPTURE samples:` must say 2 wanted and 2 drawn). The committed pictures have one: for a fair pair beside them, and for step 4, add `-iwAA 1`.
- Names and camera are those of the committed pictures: `$R/new/Iwatsuki_Evening/gfx/<name>.png` beside `Captures/world/unity/Iwatsuki_Evening/views/<name>.png`. For the blind vote copy pairs under neutral names.
- What is swapped: `-iwSwap veg` (plants of the layout), `places` (`Assets/Iwatsuki/Layout/plants/*.json`), `chunks` (all `Nature_*`; `chunks:Nature_Weeds+Nature_WeedsVerge` = only these). Default: all three.
- **Large pictures for judging detail:** `-iwRes 1920x1080 -iwOnly gr_ -iwOut $R/large`.
- **Levels:** the same views with `-iwLod 1` and `-iwLod 2` into their own folders: outline and brightness must stay the same; `picture_diff.py` between them shows where they do not.
- **What the player build draws** (simple casters): `-iwPlayer` into its own folder; the shade must not change visibly.
- **One plant close up**, new beside old, without a place in the layout:

```
cat > $R/look.json <<'J'
{ "pieces": [ { "piece": "Tree_StreetTree_B", "instead": ["v_street_tree_003"], "scale": 1 } ],
  "looks":  [ { "name": "tree_near", "of": "v_street_tree_003", "away": 3, "bearing": 200, "eye": 1.56, "up": 2.5 }, { "name": "tree_far", "of": "v_street_tree_003", "away": 20, "bearing": 200, "eye": 1.56, "up": 3 } ] }
J
stage -iwScene Evening,Night,Day -iwPieces $R/look.json -iwNoWalk -iwOut $R/look        # all formats: head of Assets/Iwatsuki/Editor/IwPlantStage.cs
```

What these pictures cannot show: the light bake is the old one. The plants themselves take light probes and are right; the shade of a new crown on ground and walls is missing at evening and night, that of a crown that went
is still there. By day the sun is live. A still picture has no wind and no change between levels.

Brightness and filter, with the walks (leave `-iwNoWalk` away):

```
stage -iwScene Evening,Night -iwOut $R/walk
python3 Tools/walk_mean.py $R/walk/Iwatsuki_Evening/walk $R/walk/Iwatsuki_Evening/walk2 --target 23.5 --tol 0.5
python3 Tools/walk_mean.py $R/walk/Iwatsuki_Night/walk $R/walk/Iwatsuki_Night/walk2 --target 12.5 --tol 0.5
python3 Tools/look_check.py $R/new/Iwatsuki_Evening/gfx
```

## 6. Cost (2 minutes)

`U Iwatsuki.EditorTools.IwDrawCount.CountBatch -iwScene Evening -iwViews $V/ground_evening.json,$V/streets_evening.json -iwOut $R/count` counts the scene **file**: levels of plants of the layout are in it (prefabs), new places and chunks only
after step 7. Run it once before step 3 for the old numbers; `census.py` (step 1) says what to expect. The log line `FTF-CAPTURE stage` of step 5 gives the vertex memory of the plants before and after. Frame rate cannot be measured here.

## 7. The real scenes: first with a coarse bake (1.5 to 3 hours for all nine scenes)

Thread C owns the scenes and the shared files: agree on the moment, and let the changes listed in `Design/AssetQuality/plants/results/unity.md` go in first.
Commit everything before; **this removes the bakes of the working copy**, and a scene with a coarse bake is never committed.

```
Tools/rebuild_all.sh --new --quick --from world --to checks   # after a stop plain Tools/rebuild_all.sh goes on; --status shows how far it is
watch -n 20 free -m                                           # in a second terminal while bake_evening runs; its lines in the log begin with FTF-BAKE
```

The point of the coarse bake is its **memory and time**: the light baker sees level 1 of the heavy plants, about 2 million triangles instead of 0.5 (results/unity.md, task 2; the log line `FTF-BAKE plants:` says how many). It leaves out what is lower than 1.3 m, so count on more in the full bake.
Above 9 GB, or killed: lower `BakeWhole` in `Assets/Iwatsuki/Editor/IwPlantBake.cs`, do not start the full bake. `FTF-BAKE the plants are not as they were` is an error of the restore: the scene was not saved, tell the engine builder.
`light of the plants:` in the same log names the plants that got a light volume (about 60 in the evening, 25 at night, 20 by day); `plant_light.py --list` says what to expect from the last bake.
**Look at the shade once:** a full bake of the evening with and one without `-iwBakeWhole` (needs the memory), same views, `picture_diff.py`: ground under trees and hedges must agree.

## 8. Tests

```
U Iwatsuki.EditorTools.IwWorldBuilder.PlantCheckBatch                                                       # files and all town scenes, 4 minutes
Tools/rebuild_all.sh --only validate,scenes                                                                 # Iwatsuki.EditorTools.IwWorldValidate and Game.EditorTools.GameSceneChecks, 10 minutes
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py && /home/user/bpyvenv/bin/python Tools/world/layout/check_walkable.py
bash Tools/verify_all.sh                                                                                    # 4 minutes
```

`check_walkable.py` reads the layout, not `Assets/Iwatsuki/Layout/plants/*.json`. `PlantCheckBatch` checks that those plants stand where their file says and on the ground; that none stands in a door, a lane or a wall is checked by nobody
but the builder and the pictures.

## 9. Full bakes, pictures, player (6 to 9 hours; bakes: evening 35, night 70, day 35 minutes by `rebuild_all.sh`, the rail scenes extra)

```
Tools/rebuild_all.sh --new --from world                       # world, rail, bakes, assembly, occlusion last, checks, tests, pictures, players; after a stop plain Tools/rebuild_all.sh goes on
```

Only here: shade of the new crowns, the final pictures in `Captures/world/unity/`, the player with cross-fade, simple casters and trimmed meshes. After any later patch of a town scene `IwWorldBuilder.OcclusionBatch` is the last step.
For the owner's Windows machine (nothing here can show it): leaf edges and leaf shadows on Direct3D 11, the half second between two levels, wind and the push of the legs, frame rate on Low, Medium and High.
