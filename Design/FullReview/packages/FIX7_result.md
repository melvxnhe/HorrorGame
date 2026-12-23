# FIX7 build and speed: result (branch fr/f3, base 0b6b8fdc)

Decisions FR-420..FR-426. No scene, no bake, no FBX and no texture changed. All sizes: Linux **development** player (LZ4), built with `-allowIncomplete`
because my scenes carry old stamps and no day bake. The Windows player and a release build were not made.

| Point | Status | How | Check |
|---|---|---|---|
| 1 shared shadow casters (FR-420) | done | `IwShadowMerge.Prepare` (called by `GameBuild`) writes each different caster once into `Generated/Casters/ShadowCasters.asset` (537 meshes, not in git); the three town scenes point at it. **1041.3 -> 995.5 MB**, `data.unity3d` 896.6 -> 848.4 MB | IwWorldValidate "two scenes with the same house share its shadow caster"; the build log says "0 of them in the scene itself" |
| 2 CL-5 low things (FR-422) | done | `IwDrawDistance.LowDistance`: half the distance of small things, never under 60 m: High 100, Medium 60, Low 60 m | IwWorldValidate "low things end at ..." (4) |
| 2 CL-6 old casters (FR-421) | done | A print per town scene (casters, materials, places, switches, trimmed meshes, the code of both steps) is compared with that of the last player (`Library/IwShadowCasters`); different, unknown or a killed build = `CleanBuildCache`. Tried in three builds: unchanged tree from the cache (65 s in all), one material made cut-out -> "without the cache", 537 -> 616 casters, no warning | IwWorldValidate "another mesh or material gives another print", "the cache of a build is used only when ..." |
| 3 `Tools/rebuild_all.sh` (FR-423) | done, **no full run** | Table of steps in 15 stages with a marker each, `--from/--to/--only`, `--quick`, `--keep-bakes`, `--status`, `--dry-run`. New in the order: `town_wear.py`, `streets_edges.py` after the meshes, `cafe_items.py` + `ItemModelBuilder.BuildBatch`, `make_skies.py` + `SkiesBatch`, rail scenes one by one, both states of the night bake, `ConfirmWorldBatch`, occlusion last. A bake waits until no other Editor or baker runs and 7 GB are free | `--check` (every generator has a place or a reason; every batch method exists), `--selftest` (stop, kill, go on); both in `verify_all.sh` |
| 4 pictures without memory kills (FR-424) | done as far as it goes | See below | "ok" lines name the memory; `--selftest` "the start of a killed step stays" |
| 5 trimmed static meshes (FR-426) | done | `IwMeshTrim`: static meshes lose tangents without a normal map and lightmap coordinates without a lightmap, in the player only. 3174 renderers, about 52 MB less per town scene (263 -> 212 MB of batches), **995.5 -> 903.9 MB** | IwWorldValidate "the shaders whose meshes lose vertex data ...", "a static mesh keeps ...", "the trimmed copy lacks nothing else" |
| 5 scene loads (FR-425) | done | `SceneLoadLog.Begin` lets Unity use whole frames while the picture is black. Town scene, four loads each, cameras off: mean **1.64 -> 0.97 s**; longest frame 0.16 s, behind black. A disk that is slower than memory is not in it | log line `FTF-LOAD` |

Together **1041 -> 904 MB (-13 %)**, `data.unity3d` 897 -> 752 MB.

## Same picture

- Editor, evening, six views at 640 x 360 (`-iwShadowMerge` = casters and meshes of a player). Own casters against shared ones: no pixel over 3 of 255. Own casters, untrimmed, against shared and trimmed: four views the same to the bit, `li_vending` 27 pixels by 1, `st_r122_long` 67 pixels by at most 4.
- Player, evening, the 64 views of the census at 640 x 360, untrimmed against trimmed: triangles, shadow casters and visible renderers the same, draw calls 6736 -> 6750 (+0.2 %), batches 5396 -> 5384, SetPass 3865 -> 3863.
  Pictures: 0 to 1 % of the pixels over 4 of 255, nearly all of it leaves that sway (the same player against itself: up to 0.8 %). **One real difference:** the cream van by the home (24.3, 71.0) is 3 to 7 of 255 darker
  (single pixels up to 12). It stands between light and dark, is not batched any more and takes its light probe 3 cm from where it did, as in the Editor. A bicycle row at p7 changes by 3 over a few pixels.
- Not compared: night, day and rail pictures, 1920 x 1080, a real graphics card.

## Memory of a picture run

What the integrator's evening run showed (19 pictures at 960 x 540): 3.3 GB after the fourth picture, the same after the nineteenth. **Nothing grows per picture**; the first pictures fill it, because a mesh
or texture is copied to the software renderer when it is first seen. Render targets are 30 MB at 640 x 360. The Editor needs 1.2 GB before it opens anything. The kills come from the sum: two or three Editors and a baker.

| Six evening views at 960 x 540, one Editor each | Steady | Peak | Seconds |
|---|---|---|---|
| as before | 3160 MB | 3163 MB | 452 |
| memory handed back, idle C# compiler ended | 3102 MB | 3102 MB | 434 |
| the same with fixed glibc thresholds (not kept) | 3103 MB | 3103 MB | 502 |

So the Editor itself hardly shrinks (-2 %); larger are the idle compiler (63 to 564 MB, by how long ago it compiled) and what a build or another scene left behind (0.6 GB). What helps against a kill: a killed picture run
is started once more by `rebuild_all.sh` and goes on with the next picture (`-iwSince`), and a bake waits until nothing else runs. What is left (an estimate): textures and meshes lie twice in the memory of an Editor without
a graphics card, 0.6 GB; Unity has no switch for it. **Pictures beside a bake still do not fit into 16 GB with a third Editor.**

## Cheap gains that are left, not done

| What | Size | Why not |
|---|---|---|
| Static batches, the largest item | 212 MB raw per town, 634 of the player's 1.5 GB | Every copy of a prop is written out. Without batching for props with many copies (instancing) it shrinks, but draw calls rise: needs a frame time on a real graphics card |
| Window scenery of the train, 34 pictures 4096 x 512 | 93 MB raw | Half the width would do for the night set at 15 m/s; a look decision |
| Phone map day / night, uncompressed | 33 MB raw | On purpose (thin lines, kana). BC7 would make it 11 MB; needs a look at 1080p |
| Vertex colours of static meshes whose shader reads none | about 7 MB raw per town | Same way as FR-426, one more flag |
| Café normal maps `Cafe_TileGrey`, `Cafe_PlankDark` at 2048 | 11 MB raw | 1024 saves 8 MB; look at the counter from close by |
| Batches that two scenes hold twice | 19 MB raw | Falls out of Unity's batching, no switch |
| Audio 34 MB, shaders 12.8 MB, fonts 9 MB | - | Compressed already; `Resources` holds nothing large but the Japanese font (4.4 MB), which is in use |

## The integrator must run

1. Merge notes: fr/p10 changes one line of `IwShadowMerge.cs` (list `NoShadow`), fr/p1 and fr/p10 touch `IwWorldCapture.cs`, fr/p1 `IwWorldValidate.cs`. A **new shader on static things** (fr/p10 "Iwatsuki/Hidden", others) needs no entry in
   `IwMeshTrim.Shaders`: its meshes just stay whole. `rebuild_all.sh --check` names generators without a place after a merge (four scripts of fr/int, p1, p4, p10 have theirs already).
2. No batch on the scenes. `IwWorldValidate.ValidateBatch`, then a player build; its log must show per town "0 of them in the scene itself" and "mesh trim ... MB less", and no "FTF-BUILD WARN".
3. The first build of each kind runs without the cache (about 3.5 minutes here instead of 1).
4. The census moves by less than 1 % in the mean and 4 % in a single view: the baseline of the last round can stay (TOL 10).

## Checks

Compile 12 x ok before every commit, `check_secrets.py` OK. `IwWorldValidate`: 0 FAIL, 1 WARN (no day bake in my copy). `rebuild_all.sh --check` 0 FAIL here and on fr/p1, p3..p8, p10, fr/int; `--selftest` 0 FAIL.
Real steps run through the script: walkable, lanes_check, perf_routes, clearance. A killed picture run was tried by hand: the second start kept all six pictures (17 s). **Not run through the script: any Unity step, any bake, `--quick`.**

## A tester should look at

Holes in fences and leaves and their shadows (cut-out casters), the van by the home, walls with normal maps in raking light, café and shop rooms at night, everything on Low graphics between 30 and 60 m; the first second after a scene load (sound, stutter).

## Lines for the tracking files

- HANDOVER.md (setup / rebuild): "`Tools/rebuild_all.sh` is the rebuild order (FR-423). `--list` shows it, `--quick --to checks` judges a change with coarse bakes, a stopped run goes on by itself."
- HANDOVER.md (performance): "A player holds one set of shadow casters for the three towns (`Generated/Casters`, made by every build) and static meshes without unused tangents and lightmap coordinates (`IwMeshTrim`). A normal map or
  lightmap that is right in the Editor and wrong in the player: look there; `IwWorldCapture -iwShadowMerge` shows both in the Editor."
- HANDOVER.md (traps): "`Resources.UnloadUnusedAssets` in an Editor batch destroys what only a local variable holds (render targets): grey pictures with a mean of 205 that still count as ok." and "In a copied Library scripts can lack their class
  ('missing or no valid script'): force a reimport of `Assets/Iwatsuki/Scripts` and `Assets/Game/Runtime`, or IwWorldValidate reports 9 false FAILs."
- CLAUDE.md (layout, Tools): "rebuild_all.sh: the rebuild order, resumable".
