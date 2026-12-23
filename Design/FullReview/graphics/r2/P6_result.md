# P6 plants and the shrine: result of graphics round 2

Branch `fr/p6`. Pictures: `/home/user/fr_work/graphics/r2/P6/before/*.jpg` and `after/*.jpg` (game camera and filter). The "after" pictures come from a cut-down copy of the
evening scene with a small bake (64 samples, one bounce) of two places, the mound and the corner P1; three small lamps stand in for P1's lamps at the shrine. Judge the shrine and the
plants in them, never a mean.

## Built

| Change | What | Where |
|---|---|---|
| FR-340 | The shrine as a chunk of its own, `Nature_Shrine.fbx`: 25 worn steps with moss in the corners, each a little out of true; cheek walls with coping, field stones and a dry stone wall down to the lane (before, the steps hung in the air for the first 3.5 m); torii with a curved double lintel, name board, straw rope and paper; small hall with a curved copper roof, rafters, lattice doors with a weak light behind them, bell and rope, offertory box, one lit paper lantern and one torn dead one; two stone lanterns (one without its top, leaning); memorial stone, kōshin stone and two jizō with bibs; pipe hand rail; rope round the old tree | `nature_shrine.py` (new), `nature_shrine_textures.py` (new), `nature_mound.py`, `nature_lib.py` (three materials) |
| FR-340 | Window to the sky behind torii and roof: leaves thinned out on the line of sight from the foot and from the middle of the steps, so both stand as black shapes against the dusk | `nature_mound.sky_window()` |
| FR-341 | Light of it: 10 texels per metre on stone and steps, probe volume for rope, paper and lattice, probes along steps and forecourt, finer volumes in the wood (8 instead of 4 layers) | `IwWorldBuilder.Plants.cs`, `.LightmapScale.cs`, `.Probes.cs` (one line), `IwLightmapUv.cs` (one line) |
| FR-342 | Plants where the lamps are: 1,170 tufts along the borders of soft ground with road, pavement and house (from `town_ground_mask.png`), 810 clumps at the feet of walls, morning glory and kudzu on nine chain-link fences, 110 shrubs that look over block walls, ivy over the coping | `nature_border.py` (new), called by `nature_verge.py`; part of `Nature_WeedsVerge.fbx` |
| FR-343 | Five garden trees 2-5 m from a street lamp beside the walk routes, two of them crape myrtles in bloom: kit pieces `Tree_GardenTree`, `Tree_GardenTree_B`, kind `garden_tree` | `nature_trees.yard_tree()`, `nature_kit.py`, `Tools/world/layout/plants_r2.py` (ids `v_g2_*`), one line in `build_layout.py` |

## Numbers

TODO
