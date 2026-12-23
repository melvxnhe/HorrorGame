# P6 plants and the shrine: result of graphics round 2

Branch `fr/p6`. Pictures: `/home/user/fr_work/graphics/r2/P6/before/*.jpg` and `after/*.jpg` (game camera and filter). The "after" pictures come from a cut-down copy of the
evening scene with a small bake (64 samples, one bounce) of two places, the mound and the corner P1; three small lamps stand in for P1's lamps at the shrine. Judge the shrine and the
plants in them, never a mean. The newest set also holds P1's fittings and P2's new border pieces, so it shows the three packages together.

## Built

| Change | What | Where |
|---|---|---|
| FR-340 | The shrine as a chunk of its own, `Nature_Shrine.fbx`: 25 worn steps with moss in the corners, each a little out of true; cheek walls with coping, field stones and a dry stone wall down to the lane (before, the steps hung in the air for the first 3.5 m); torii with a curved double lintel, name board, straw rope and paper; small hall with a curved copper roof, rafters, lattice doors with a weak light behind them, bell and rope, offertory box, one lit paper lantern and one torn dead one; two stone lanterns (one without its top, leaning); memorial stone, kōshin stone and two jizō with bibs; pipe hand rail; rope round the old tree | `nature_shrine.py` (new), `nature_shrine_textures.py` (new), `nature_mound.py`, `nature_lib.py` (three materials) |
| FR-340 | Window to the sky behind torii and roof: leaves thinned out on the line of sight from the foot and from the middle of the steps, so both stand as black shapes against the dusk | `nature_mound.sky_window()` |
| FR-341 | Light of it: 10 texels per metre on stone and steps, probe volume for rope, paper and lattice, probes along steps and forecourt, finer volumes in the wood (8 instead of 4 layers). `Nature_Shrine_detail` stays out of the bake: P1's light of the hall sits inside the paper lantern, and the baker took the paper for a wall (1 of 400 directions got out, the hall stood black) | `IwWorldBuilder.Plants.cs`, `.LightmapScale.cs`, `.Probes.cs` (one line), `IwLightmapUv.cs` (one line) |
| FR-342 | Plants where the lamps are: 1,170 tufts along the borders of soft ground with road, pavement and house (from `town_ground_mask.png`), 810 clumps at the feet of walls, morning glory and kudzu on nine chain-link fences, 110 shrubs that look over block walls, ivy over the coping | `nature_border.py` (new), called by `nature_verge.py`; part of `Nature_WeedsVerge.fbx` |
| FR-342 | Light on all weeds: their probe volume samples from 0.45 to 2.25 m over the ground. Fitted to the mesh it lay under 0.4 m, where the next probe is many metres away, and tufts in the middle of a pool of light were black | `IwWorldBuilder.Plants.cs` (`LiftVolume`) |
| FR-343 | Five garden trees 2-5 m from a street lamp beside the walk routes, two of them crape myrtles in bloom: kit pieces `Tree_GardenTree`, `Tree_GardenTree_B`, kind `garden_tree` | `nature_trees.yard_tree()`, `nature_kit.py`, `Tools/world/layout/plants_r2.py` (ids `v_g2_*`), one line in `build_layout.py` |

Dropped: a hall one can look into (the lattice shows a weak glow only), gravel as geometry, moths at the lantern, more trees along the plaza (P1's lamps do more for it), new
shader work (the leaves already pass light through; what was missing was light near leaves). Taken out: four materials nobody uses any more (`IW_Nature_ShrineWood`, `_ShrineRoof`,
`_ShrineDark`, `_ToriiRed`), 2,024 leaf faces deep inside the wood of the mound that no view shows (`thin_inside`).

## Numbers

| Piece | Triangles before | after |
|---|---|---|
| Nature_Mound | 7,481 (with the old shrine) | 5,319 |
| Nature_MoundTrees | 156,602 | 152,453 |
| Nature_Shrine | - | 8,477 (6,503 with collider, 1,974 detail) |
| Nature_WeedsVerge (+ Low) | 21,776 | 31,670: tufts 4,128, wall feet 2,904, climbers 1,422, shrubs 1,250 |
| All nature chunks | 322,043 | 334,103 |
| Garden trees | - | 2,662 / 2,106 each near, 502 / 422 far |

Draws: shrine 4 (one atlas on stone, cloth and lantern materials), 14 more cells of the verge chunk over the whole town (a view holds two to four of them); the low half of
the verge now ends at 110 m, which takes far cells away again. No new Mixed lamp, no change of a look value.
Fixed views, evening (`IwDrawCount`, 36 views, fresh chunks and trees in the round-1 scene, against the round-1 chunks): triangles + 0.8 % mean, worst + 2.4 % (`gr_shrine_gate`,
`gr_shrine_steps`), draws + 0.5 % mean, worst + 5.4 % (`st_backdrop_row`, 222 -> 234). Counted before the last 2,024 leaf faces of the wood went out; those stand in both shrine views.
Texture memory: + 2.7 MB colour + 1.3 MB normal (shrine atlas), - 4.0 MB (`Nature_PlantAtlas` at half size, FR-344) = 0. Lightmap: about 18,000 texels for the shrine.

## The integrator must run

The branch merges with fr/p1 to fr/p10 and fr/int without a conflict (tested with `git merge-tree` on 2026-12-23, 08:40).

1. After the merge of all packages: the generators of P2 and P4 first (`streets_build.py --notex`, ...: the weeds keep clear of what stands there), then
   `/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py` (4 minutes on a loaded machine; writes the shrine atlas, `nature.json`, `nature_baked_ids.json`, all `Nature_*` chunks and the
   kit), then `streets_edges.py` last, as always.
2. New files to commit with their `.meta`: `Assets/Iwatsuki/Art/World/Nature_Shrine.fbx`, `Assets/Iwatsuki/Art/Kit/Tree_GardenTree.fbx`, `Tree_GardenTree_B.fbx`, their two prefabs in `Generated/Kit/`,
   `IW_Nature_Shrine.mat`, `IW_Nature_ShrineCloth.mat`, `IW_Lamp_LanternShrine.mat`.
3. Only if the layout JSON is written again from another branch: `python3 Tools/world/layout/plants_r2.py` puts the five `v_g2_*` trees back and touches nothing else.
4. Unity: `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch` (new chunk, new probes, new volumes), then all three town bakes (evening, night, day: shrine and mound have new lightmap
   places), `PatchPerfBatch`, `OcclusionBatch`, `IwWorldValidate`. The station scenes need no bake for this package.

## Checks

`check_clearance.py` PASS (687 props + 44 lamps, 0 hits), `check_walkable.py` PASS (0 failing stations), `check_lanes.py` PASS, `wcompile` all assemblies ok, `check_credits.py` 0 FAIL,
`check_secrets.py` OK. A walker (radius 0.3 m) up the steps on three lines: see the log of the lab run, `FTF-P6 walk`.

With P1 (fr/p1): same three lights, same names (`lamp_g2_shrine_foot`, `_top`, `_hall`), same places to 2 mm. Fittings against the new shrine: no overlap, nearest stone 0.48 m (foot) and 0.68 m (top).
The bank falls 0.35 m under the foot of the upper lantern, one corner hung 16 cm in the air: it now stands on a squared stone let into the bank (in `Nature_Shrine`).

With P2 (fr/p2): its heaps carry 767 tufts of 6-16 cm. 1.7 % of our low weeds stand within 0.2 m of one of them, 8 % of its tufts have one of ours that near, so nothing is planted twice; 15 %
of ours grow out of one of its heaps, which is what the heaps are for. Nothing had to go.

## Not happy with

- The mound beside the steps is a black mass in the evening: that is the picture we want at the edge of the light, but from the lane one sees little of the ferns and the stone wall right of the steps.
- The garden trees are round and neat; a real 金木犀 beside a road is cut flatter on the street side.
- The night and day scenes were not looked at with the new pieces.

## Asks

- P2: `garden_tree` may join the tree lists of `streets_edges.py` and `town_wear.py` (leaves on the ground; variant 1 = petals).

## Lines for the tracking files

- HANDOVER, plants: "The shrine is `nature_shrine.py` + `nature_shrine_textures.py` (chunk `Nature_Shrine`); border plants near lamps are `nature_border.py`; trees beside lamps are `plants_r2.py` (`v_g2_*`)."
- CREDITS: "Shrine atlas (own drawing) | `Tools/world/textures/nature_shrine_textures.py` (deterministic; lettering in Noto Serif CJK JP and Klee One) | Own work | Own (repo owner) | 2026-12-23 | `Assets/Iwatsuki/Art/Textures/Nature_ShrineAtlas/`".
- DECISIONS: FR-340 to FR-344 are in the table of this branch.
