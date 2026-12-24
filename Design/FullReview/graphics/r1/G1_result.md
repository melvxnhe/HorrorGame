# G1 result: V1 to V4 on one branch (graphics loop, round 1, first half)

Branch `fr/g1` (from `fr/v2`; V3, V1, V4 merged into it). Local only. Pictures: `/home/user/fr_work/graphics/r1/G1/<view>_<time>.jpg` (960 x 540, game camera and filter).
Evening pictures: full bake. Night and day pictures: quick bake (1 texel per metre, 1 bounce); pools and shadows get sharper in the final bake.

## Merge notes

- V3: no conflict. V1: one conflict, the header comment of `IwImportRules.cs` (both kept). V4: no conflict. `SetBakedOcclusion` (V3), `SetPlantLight` (V4), `SetStatic(inst, true, 1f)` (V3) are all in.
- DECISIONS: FR-160..167 (V1), FR-170..177 (V2), FR-180..186 (V3), FR-190..199 (V4), FR-230..236 (this branch). FR-220..229 stay free for V7.
- CREDITS: V1's two rows, own rows for the wild plant atlas and the wear / ground textures. `check_credits.py` OK.
- Generated files are committed here (chunks, kit, materials, kit and vehicle prefabs, `Generated/Light` meshes). Scenes and light bakes are not. `TL_BeamMesh.asset` and `TL_HeadBeam.mat` are deleted (nothing used them).
- `git lfs checkout Assets Tools` after each merge; no pointer left in `Assets`.

## Repairs between the packages

| What | Repair |
|---|---|
| Black strips in front of the doll shops, at port A, at the machines (V2's first ask) | New object `Streets_Ground_Lots_strip_decal` in `Streets_Edges.fbx` (`streets_edges.py`, step "4 strips"): 0.5 m tiles 4 mm over the base plate wherever the plate is the highest ground within 7 m of a road, pavement or lot; the lots' lightmap density. 4 321 m2, 8.3 k triangles, 28 cells. FR-230 |
| Black band of 10 cm between gutter and yard | V3's earth rim had its texels half under the gutter. Its lower edge now reads the light of the yard's edge (`ground_uv2.py`, `lip`). FR-230 |
| Weeds on the trodden path of the empty lots (V4's ask to V3) | `nature_ground.py`: tufts nearer than 0.42 m to `lot_path` are left out; all other weeds stand where they stood |
| Track bed check (V2) | First sample 5 cm inside the line (`IwWorldBuilder.Trains.cs`) |
| Plants on chunks renewed by `RelightBatch` lost their probe volume | `SetPlantLight` also in `RenewChunk` (`IwWorldRelight.cs`) |
| Green cycle strip glowed in the shade | Colour (0.22, 0.36, 0.265) instead of (0.27, 0.48, 0.32). FR-232 |
| Purple dusk sky away from the sun, also in the glass | Far side of the painted sky blue-grey, same luma (`make_skies.py`; both dusk files written again). FR-233 |
| Draws at the shrine (+9 %), the curve and the plaza (+5 %) | Contact shadows end at 95 m, ground edges and strips at 110 m (one LODGroup level per cell). FR-234 |
| Black weeds beside lit goldenrod (`gr_lane_lot`): V4's proxy volumes had a point every 3.75 m, V2's post lamp a pool of 4 m | 32 x 4 x 32 points per weed cell (every 1.9 m). FR-236 |
| Vending machine fronts burnt out at night | `night_emission` 0.6 in `looks/night.json`: twin material `_Night`; the light on the street stays. FR-235 |
| Bicycle chrome (V1's mirror 0.6) stood light mauve in the dark of the plaza (`gr_bikes`) | mirror 0.32 / edge 0.6 for `IW_Prop_Chrome` only (`looks/vehicles.json`) |

Left to others: light of the machines at the stations (V7), café glass and café lightmap charts (V6), speckle band at the building feet and the store's black door (V5).

## Final balance

`IwTimeSet` in `Assets/Iwatsuki/Editor/IwWorldConfig.cs` ("THE LIGHT BALANCE"). Only what differs from V2's recipe is marked with (G1).

| | Evening | Night | Day |
|---|---|---|---|
| Sky exposure | **0.76** (G1, was 0.85) | **0.55** (G1, was 0.6) | 0.55 |
| Sun or moon | 0.48 at 287 / 6 | 0.25 at 120 / 25 | 0.85 at 245 / 42 |
| Indirect | 0.55 | 0.1 | 1.0 |
| Pole / lane / security / lantern / port | 2.3 / 2.5 / 2.2 / 1.9 / 1.35 | **0.80 / 0.82 / 0.9 / 0.9 / 0.55** (G1) | off |
| Shop / sign / machines / booth / porch | 0.85 / 0.85 / 1 / 1 / 1 | 0.45 / 0.45 / **0.7** (G1) / 0.55 / 0.5 | - |

Walk means (`Tools/walk_mean.py`, 41 frames, one every 12 s, both routes; 480 x 270):

| | route 1 | route 2 | all frames | mean of the two routes | highest p1 of a frame (limit 6) | bake |
|---|---|---|---|---|---|---|
| Evening before (r0 pictures, 21 frames) | 23.60 | 23.92 | 23.74 | 23.76 | - | old bake |
| **Evening, final** (sky 0.76) | 22.39 | 24.99 | **23.46** | **23.69** | 4.4 | full |
| Evening, sky 0.80 | 22.67 | 25.37 | 23.79 | 24.02 | 4.4 | full |
| Night before (r0 pictures, 21 frames) | 13.24 | 12.54 | 12.94 | 12.89 | - | old bake |
| Night, V2's recipe on the merged town | 13.31 | 13.54 | 13.41 | 13.43 | 1.3 | quick |
| **Night, final** | 12.48 | 13.02 | **12.71** | **12.75** | 1.3 | quick |

The two routes differ by 2.6 in the evening because route 2 passes the shop fronts. Single routes are therefore outside +-0.5; the average is what was asked for.

Tried and taken back: night indirect 0.2 gave +1.7 on the walk and did not help the dark places (`st_shop_doll` 3.3 to 3.9).

Day: no lamp, sun strength or ambient was changed. The mean of 17 day views goes from 81.7 to 78.4. Views that differ by more than 5: `spawn_mound` 105 to 81 (the turned sky takes the glare out of the
view, and the old asphalt is darker), `st_scaffold_cafe` 98 to 75 and `gr_parked_cars` 65 to 61 (shop glass does not glow by day any more), `gr_plaza_trees` 127 to 115 and `li_pref2` 124 to 112 (darker setts and
road, turned sky), `spawn_crossing` 80 to 88, `st_lane_corner` 88 to 94 and `spawn_plaza` 107 to 112 (sky brighter there).

## The full evening bake

20.5 minutes with three other agents working. 0 FAIL, black probes under 1 %. It lies in the worktree (`Iwatsuki_Evening`). After it only the sky exposure (0.80 to 0.76, no part of the bake) and the bicycle chrome changed.

## Cost

Counted in the Editor on the built scenes: triangles and draws of all renderers in the view after LOD and the small-prop distance, without occlusion culling (the state before had none in this count either); shadow triangles within the
shadow distance. Same code before and after. This is not the renderer's own counter: `render_census.sh` was not run (it needs a player with final bakes).

All views together: triangles -7 %, draws +1 %, shadow triangles -8 to -9 %. Over the limit of +5 % (marked **), draws only:

- `gr_shrine_steps` (+29 evening, +28 night) and `gr_shrine_gate` (+27): few draws in total. The extra ones are cells with a single draw each: weed verge and low belt 6, strips 3, edges 2, contact shadows 3, split lots, one door glow. Nearly all
  lie behind the box house and the mound, so occlusion culling should take them out at run time (not measured; it works in a player only with the Umbra module of FR-155, branch `fr/t`). Contact shadows and ground edges beyond 95 / 110 m are already switched off (FR-234).
- `li_plaza` at night (+16 of 319): edges and weeds round the plaza, visible, kept. Its triangles are 14 % down.

### Evening

| View | Triangles (k) | | Draws | | Shadow triangles (k) | |
|---|---|---|---|---|---|---|
| gr_lane_lot | 525 -> 513 | -2.3 % | 992 -> 1034 | +4.2 % | 595 -> 558 | -6.2 % |
| gr_shrine_steps ** | 258 -> 261 | +0.9 % | 340 -> 369 | +8.5 % | 575 -> 542 | -5.7 % |
| gr_shrine_gate ** | 251 -> 254 | +1.3 % | 294 -> 321 | +9.2 % | 554 -> 523 | -5.5 % |
| gr_mound_foot | 1759 -> 1631 | -7.3 % | 7080 -> 7130 | +0.7 % | 414 -> 388 | -6.3 % |
| gr_rail_verge | 372 -> 369 | -0.8 % | 895 -> 937 | +4.7 % | 412 -> 389 | -5.6 % |
| gr_plaza_trees | 162 -> 148 | -9.2 % | 490 -> 503 | +2.7 % | 278 -> 229 | -17.5 % |
| gr_willow | 1843 -> 1705 | -7.5 % | 6975 -> 7105 | +1.9 % | 274 -> 225 | -17.8 % |
| gr_bikes | 220 -> 200 | -9.3 % | 868 -> 886 | +2.1 % | 335 -> 282 | -15.7 % |
| gr_parked_cars | 2155 -> 2006 | -6.9 % | 8535 -> 8671 | +1.6 % | 313 -> 276 | -11.8 % |
| gr_vending | 592 -> 541 | -8.5 % | 2373 -> 2395 | +0.9 % | 439 -> 394 | -10.3 % |
| gr_junipers | 1846 -> 1686 | -8.7 % | 8072 -> 8114 | +0.5 % | 491 -> 447 | -9.1 % |
| in_tables | 501 -> 458 | -8.6 % | 2399 -> 2425 | +1.1 % | 358 -> 329 | -8.1 % |
| in_front | 458 -> 419 | -8.6 % | 2229 -> 2247 | +0.8 % | 330 -> 303 | -8.1 % |
| in_queue | 366 -> 347 | -5.3 % | 1369 -> 1387 | +1.3 % | 338 -> 308 | -8.8 % |
| in_behindbar | 1583 -> 1475 | -6.8 % | 6024 -> 6109 | +1.4 % | 341 -> 312 | -8.6 % |
| in_siphon | 505 -> 457 | -9.4 % | 2383 -> 2401 | +0.8 % | 323 -> 296 | -8.3 % |
| in_booths | 548 -> 493 | -10.1 % | 2704 -> 2723 | +0.7 % | 359 -> 330 | -8.2 % |
| in_boothtable | 650 -> 621 | -4.4 % | 2156 -> 2191 | +1.6 % | 351 -> 324 | -7.6 % |
| in_sofa | 2271 -> 2082 | -8.3 % | 9784 -> 9864 | +0.8 % | 359 -> 330 | -8.2 % |
| in_kitchen | 620 -> 570 | -8.1 % | 3132 -> 3152 | +0.6 % | 317 -> 291 | -8.3 % |
| in_staff | 1272 -> 1156 | -9.2 % | 6235 -> 6237 | +0.0 % | 323 -> 295 | -8.5 % |
| in_street | 1383 -> 1285 | -7.1 % | 5036 -> 5127 | +1.8 % | 337 -> 308 | -8.6 % |
| li_axis | 389 -> 378 | -2.9 % | 1345 -> 1369 | +1.8 % | 454 -> 411 | -9.4 % |
| li_junction | 273 -> 266 | -2.7 % | 735 -> 756 | +2.9 % | 459 -> 416 | -9.3 % |
| li_shopfront | 206 -> 197 | -4.4 % | 876 -> 881 | +0.6 % | 352 -> 327 | -7.0 % |
| li_shopwalk | 682 -> 627 | -8.0 % | 3438 -> 3463 | +0.7 % | 362 -> 338 | -6.7 % |
| li_lantern | 319 -> 274 | -14.4 % | 1265 -> 1281 | +1.3 % | 339 -> 290 | -14.4 % |
| li_lamp | 582 -> 556 | -4.5 % | 1984 -> 2025 | +2.1 % | 401 -> 380 | -5.2 % |
| li_gap | 288 -> 280 | -2.7 % | 1004 -> 1035 | +3.1 % | 341 -> 322 | -5.5 % |
| li_vending | 881 -> 805 | -8.6 % | 3730 -> 3747 | +0.5 % | 438 -> 392 | -10.5 % |
| st_start | 389 -> 378 | -2.9 % | 1345 -> 1369 | +1.8 % | 454 -> 411 | -9.4 % |
| st_origin_fronts | 1486 -> 1356 | -8.7 % | 6098 -> 6140 | +0.7 % | 466 -> 424 | -9.1 % |
| st_junction | 273 -> 266 | -2.7 % | 735 -> 756 | +2.9 % | 459 -> 416 | -9.3 % |
| st_railroad | 580 -> 564 | -2.6 % | 1530 -> 1573 | +2.8 % | 413 -> 383 | -7.2 % |
| st_scaffold_cafe | 1656 -> 1531 | -7.5 % | 6746 -> 6778 | +0.5 % | 409 -> 386 | -5.5 % |
| st_curve | 424 -> 417 | -1.7 % | 862 -> 900 | +4.4 % | 418 -> 399 | -4.6 % |
| st_mound_wall | 523 -> 513 | -2.0 % | 1726 -> 1773 | +2.7 % | 414 -> 391 | -5.6 % |
| st_backdrop_row | 56 -> 55 | -1.5 % | 190 -> 198 | +4.2 % | 370 -> 352 | -4.9 % |
| st_lane_tomare | 1949 -> 1768 | -9.3 % | 8857 -> 8888 | +0.4 % | 377 -> 359 | -4.8 % |
| st_lane_corner | 1767 -> 1590 | -10.0 % | 8170 -> 8184 | +0.2 % | 462 -> 441 | -4.5 % |
| st_lane_dark | 1345 -> 1254 | -6.8 % | 5634 -> 5654 | +0.4 % | 523 -> 496 | -5.3 % |
| st_shop_doll | 301 -> 283 | -6.1 % | 1204 -> 1220 | +1.3 % | 352 -> 327 | -7.2 % |
| st_pref2_long | 567 -> 518 | -8.7 % | 2731 -> 2754 | +0.8 % | 350 -> 305 | -12.7 % |
| st_r122_long | 2016 -> 1858 | -7.8 % | 9106 -> 9143 | +0.4 % | 477 -> 429 | -10.1 % |
| **all views** | | -7.2 % | | +1.0 % | | -8.2 % |

### Night

| View | Triangles (k) | | Draws | | Shadow triangles (k) | |
|---|---|---|---|---|---|---|
| gr_shrine_steps ** | 258 -> 260 | +0.7 % | 340 -> 368 | +8.2 % | 575 -> 542 | -5.7 % |
| gr_bikes | 220 -> 200 | -9.3 % | 868 -> 886 | +2.1 % | 335 -> 282 | -15.7 % |
| gr_parked_cars | 2155 -> 2005 | -6.9 % | 8534 -> 8669 | +1.6 % | 313 -> 276 | -11.8 % |
| gr_vending | 592 -> 541 | -8.6 % | 2373 -> 2394 | +0.9 % | 439 -> 394 | -10.3 % |
| in_tables | 501 -> 458 | -8.6 % | 2407 -> 2433 | +1.1 % | 358 -> 329 | -8.1 % |
| in_behindbar | 1583 -> 1475 | -6.8 % | 6028 -> 6112 | +1.4 % | 341 -> 312 | -8.6 % |
| in_booths | 548 -> 493 | -10.1 % | 2707 -> 2726 | +0.7 % | 359 -> 330 | -8.2 % |
| in_corridor | 915 -> 855 | -6.6 % | 3252 -> 3302 | +1.5 % | 320 -> 294 | -8.2 % |
| in_staff | 1272 -> 1155 | -9.2 % | 6237 -> 6238 | +0.0 % | 323 -> 295 | -8.5 % |
| in_yard | 639 -> 578 | -9.6 % | 3234 -> 3252 | +0.6 % | 331 -> 305 | -7.8 % |
| li_junction | 273 -> 265 | -2.9 % | 735 -> 755 | +2.7 % | 459 -> 416 | -9.3 % |
| li_lamp | 582 -> 555 | -4.5 % | 1984 -> 2024 | +2.0 % | 401 -> 380 | -5.2 % |
| li_gap | 288 -> 280 | -2.9 % | 1004 -> 1034 | +3.0 % | 341 -> 322 | -5.5 % |
| li_lantern | 319 -> 274 | -14.4 % | 1265 -> 1281 | +1.3 % | 339 -> 290 | -14.4 % |
| li_vending | 881 -> 805 | -8.7 % | 3729 -> 3745 | +0.4 % | 438 -> 392 | -10.5 % |
| li_store | 210 -> 187 | -10.8 % | 768 -> 769 | +0.1 % | 463 -> 419 | -9.6 % |
| li_plaza ** | 162 -> 140 | -13.7 % | 319 -> 335 | +5.0 % | 345 -> 292 | -15.3 % |
| li_home | 500 -> 475 | -5.0 % | 1781 -> 1813 | +1.8 % | 604 -> 566 | -6.2 % |
| st_start | 389 -> 377 | -3.1 % | 1345 -> 1368 | +1.7 % | 454 -> 411 | -9.4 % |
| st_junction | 273 -> 265 | -2.9 % | 735 -> 755 | +2.7 % | 459 -> 416 | -9.3 % |
| st_mound_wall | 523 -> 512 | -2.1 % | 1726 -> 1772 | +2.7 % | 414 -> 391 | -5.6 % |
| st_lane_corner | 1767 -> 1590 | -10.1 % | 8169 -> 8182 | +0.2 % | 462 -> 441 | -4.5 % |
| st_shop_doll | 301 -> 283 | -6.1 % | 1204 -> 1220 | +1.3 % | 352 -> 327 | -7.2 % |
| st_pref2_long | 567 -> 518 | -8.7 % | 2731 -> 2754 | +0.8 % | 350 -> 305 | -12.7 % |
| **all views** | | -7.5 % | | +1.1 % | | -8.8 % |

### Day

| View | Triangles (k) | | Draws | | Shadow triangles (k) | |
|---|---|---|---|---|---|---|
| gr_lane_lot | 525 -> 512 | -2.4 % | 992 -> 1033 | +4.1 % | 595 -> 558 | -6.2 % |
| gr_plaza_trees | 162 -> 148 | -9.2 % | 490 -> 503 | +2.7 % | 278 -> 229 | -17.5 % |
| gr_parked_cars | 2155 -> 2002 | -7.1 % | 8533 -> 8661 | +1.5 % | 313 -> 276 | -11.8 % |
| in_tables | 501 -> 458 | -8.6 % | 2397 -> 2423 | +1.1 % | 358 -> 329 | -8.1 % |
| in_window | 261 -> 248 | -4.6 % | 1152 -> 1164 | +1.0 % | 356 -> 327 | -8.2 % |
| li_axis | 389 -> 375 | -3.7 % | 1345 -> 1364 | +1.4 % | 454 -> 411 | -9.4 % |
| li_pref2 | 507 -> 461 | -9.0 % | 2386 -> 2412 | +1.1 % | 371 -> 330 | -10.9 % |
| st_start | 389 -> 375 | -3.7 % | 1345 -> 1364 | +1.4 % | 454 -> 411 | -9.4 % |
| st_junction | 273 -> 263 | -3.7 % | 735 -> 751 | +2.2 % | 459 -> 416 | -9.3 % |
| st_scaffold_cafe | 1656 -> 1530 | -7.6 % | 6744 -> 6772 | +0.4 % | 409 -> 386 | -5.5 % |
| st_lane_corner | 1767 -> 1588 | -10.1 % | 8168 -> 8178 | +0.1 % | 462 -> 441 | -4.5 % |
| **all views** | | -7.3 % | | +1.0 % | | -8.7 % |

## Final build: the commands

One Unity process at a time in the project folder. No generator beside a bake (memory). Python generators with `/home/user/bpyvenv/bin/python`.

1. Generators, only if V5, V6 or V7 changed layout, buildings or ground (their output is committed otherwise):
   `Tools/world/textures/town_wear.py` (only after a layout change), `Tools/world/blender/streets_build.py --notex`, the building generators of V5, `Tools/world/blender/nature_build.py`, `Tools/world/cafe/cafe_build.py` (V6),
   `Tools/world/blender/streets_edges.py` **last** (draped over the finished chunks), `Tools/world/sky/make_skies.py --check` (must PASS).
   Then `Tools/world/upgrade/check_clearance.py`, `Tools/world/layout/check_walkable.py`, `Tools/world/traffic/check_lanes.py`: all PASS.
2. `git lfs checkout Assets Tools`; no pointer may be left: `find Assets Tools -type f -size -300c -print0 | xargs -0 grep -l "^version https://git-lfs"` prints nothing.
3. `bash Tools/unity/run_method.sh <method>` in this order:
   1. `Iwatsuki.EditorTools.IwImportRules.ReimportChunksBatch` (lightmap layouts are made in the import)
   2. `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch` (materials, looks, `_Night` twins; a look that matches nothing is a WARN)
   3. `Iwatsuki.EditorTools.IwWorldBuilder.SkiesBatch`
   4. `Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch` (0 FAIL expected)
   5. `Game.EditorTools.RailScenes.BuildAllBatch` (V7; builds and bakes the stations and trains)
   6. `Game.EditorTools.GameAssembler.AssembleAllBatch` (three town and six rail scenes; 0 FAIL)
   7. `Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch`, `BakeNightBatch`, `BakeDayBatch`: one Editor run each, **without** `-iwBakeQuick`, nothing else running (11 minutes alone, 20 under load; needs 3 to 4 GB beside the Editor)
   8. `Iwatsuki.EditorTools.IwWorldBuilder.OcclusionBatch` (after the bakes)
   9. `Iwatsuki.EditorTools.IwWorldValidate.ValidateBatch` (on this branch it reports 3 false FAILs "occlusion data: none", see Checks), `Game.EditorTools.GameSceneChecks.RunBatch`: 0 FAIL
4. `git checkout ProjectSettings/QualitySettings.asset Assets/Game/Fonts` if they changed (the runs write the font atlas).
5. Walk means: evening 23.5 +- 0.5, night 12.5 +- 0.5. If V5's new fronts move them: first `SkyDuskExposure` / `SkyNightExposure` (10 % = 0.6 to 0.9 evening, 0.3 to 0.4 night, no bake), then `shopLight`, then `poleLampScale` / `laneLampScale`.
6. `Game.EditorTools.GameBuild.BuildLinux -ftfDev`, then `Tools/game/render_census.sh` (no baseline in the repo yet).

Try the balance without a full bake: `Iwatsuki.EditorTools.IwWorldBuilder.RelightAndCaptureBatch -iwScene Night -iwBakeQuick -iwBalance "poleLampScale=0.8"`. Never commit a quick bake.

## Checks and state of the worktree

- Compile check 12 x ok, `check_secrets.py` OK, `check_clearance.py` PASS (0 hits), `check_walkable.py` PASS (0 failing, 18 waived), `check_lanes.py` PASS, `check_credits.py` OK, `make_skies.py --check` PASS.
- World build of the three scenes and the assembly of the nine scenes: 0 FAIL (warnings as before the round).
- `OcclusionBatch`: PASS for the three scenes (5.5 MB each). `IwWorldValidate`: everything PASS except three times "occlusion data: none". That is a false alarm: the check on this branch reads `umbraDataSize`, which is 0 in a batch run; the asset names
  the right scene and holds the data. Fixed on `fr/t` (cfe80f8d, 576f400c). When `fr/t` and this branch meet: `IwWorldValidate.cs` keeps V2's block "light in the town" **and** takes the new call `CheckPerf(n, IwWorldConfig.ScenePath(ts))`.
- Worktree `/home/user/fr_work/wt/v2`: `Iwatsuki_Evening` with the full bake, `Iwatsuki_Night` with a quick bake, `Iwatsuki_Day` built but not baked. None of them is committed. The station and train scenes are the committed ones.

## What still looks weak

Dark:
- `in_yard` at night (27 to 11): the back wall of the cafe is pure black since the moon moved, `li_lamp` at night (19 to 8): the near part of the mound wall. True blacks, but large. A security lamp each would help.
- `gr_shrine_steps`, `gr_shrine_gate` in the evening (4.5 and 5.0 of 255; 3 before): silhouettes only, the steps cannot be seen. At night the moon shows them (5.2, before 2.2). No lamp is anywhere near. One weak lantern at the gate would do it (round 2).
- `st_shop_doll` at night (9.2 before, 3.9 now): the shops are closed and nothing is lit. Before, the old moon in the WNW shone on these fronts. It needs a lamp or one window left on (V5).
- `gr_plaza_trees`, `gr_bikes`, `li_plaza`: the floor between the lanterns is nearly one flat dark grey; the setts of V3 are lost there.
- `gr_rail_verge`: the railway fence is **not** back at 30 after the full bake (V4's question): 19 to 20 of 255 against 31 before. The plants are not the cause (V4 tested that), and the full bake does not cure it. Most likely the lamp's new cone
  ends in front of the fence, but V4 saw the same with the old lamps, so the cause is not proven. The road in front is brighter than before.
- Kitchen and staff room of the cafe are 7 to 8 darker in the evening (45 to 37, 37 to 30): baked ambient occlusion in small rooms. For V6.

Repeats and patterns:
- Crack lines are strong and thick in lamp light: `gr_rail_verge`, `li_axis`, `st_start`. They do not repeat within a view, but they read as painted.
- Worn paint on stop lines has hard flakes (`st_start`, first metres).
- Moon shadows of poles on the junction (`li_junction` at night) look a little like skid marks.

Fronts (V5):
- `st_shop_doll`, `st_scaffold_cafe`, `li_shopfront`: every shop shows the same book shelves; the shop doors and the store's door are black holes (`li_store`).
- `li_store` at night: the sign band is burnt out.
- Speckled dark band at the feet of buildings (`st_start`, left house).

Not tested: wind of the plants and the breath of the signals in motion, frame time, the built player, the rail scenes with the new sky and moon, night and day with a full bake.
My pictures were taken without anisotropic filtering, so road texture far away is a little softer than in the game.

## Notes for V5, V6, V7 and the lead

- V5: new lit materials: fronts named like the existing shop / sign materials get their Baked light by themselves (`IwWorldBuilder.LightSources.cs`). What burns out at night goes into `looks/night.json` (`night_emission`). New chunks need a row in `IwWorldBuilder.LightmapScale.cs`.
- V6: cafe glass and lightmap charts are untouched here. The cafe pictures are 1 to 2 of 255 darker than before (AO), kitchen and staff room more.
- V7: moon 0.25 (was 0.48), sky 0.76 / 0.55 and the blue-grey far side also reach the station and train scenes: judge them again. The machines at both stations light nothing yet, and the station scenes have no `IwNightEmissives`:
  their machine fronts stay burnt out at night unless V7 puts the `IW_Vend_Front_*_Night` materials (0.6) on them.
  I did not rebuild or commit rail scenes.
- Lead: `IwWorldConfig.cs` changed after the evening scene was built (sky exposure only), so the world stamp is stale until `BuildAllBatch` runs again.

Lines for the tracking files (not touched by me):

- HANDOVER: "Light balance, bake order and checks of the graphics loop: LIGHTING.md section 14 and `Design/FullReview/graphics/r1/G1_result.md`."
- CLAUDE.md, folder layout: `Tools/world/materials/looks/` (looks over the material registries), `Assets/Iwatsuki/Shaders/` (sky, town, foliage, paint, glass, light pools).
- LOOK_LOG: evening walk 23.46 (full bake), night walk 12.71 (quick bake), 41 frames each, both PASS.

