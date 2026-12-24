# c5plants: plants, ground edges, shrine steps (FR-636 to FR-640)

State of each point: what is proven how, and what only the full bake shows, is said in every section. Pictures: `/home/user/fr_work/graphics/r5/c5plants/` (evening, 960x540, present bake), compared with `/home/user/fr_work/graphics/g3/town/`.

## C5B-2: black tufts on lit pavement (FR-637)

- **Cause.** The upright tufts of `streets_edges.tuft()` already read the light texel of the ground at their foot, but the shader multiplies it by the direction of the light and the normal of the card. A card that looks away from the lamp got a fraction of it. Measured on the present evening bake over all 5312 tuft faces, light of the card / light of the ground at its foot: median 0.59, one in ten under 0.39, 27.9 % under half. At (-33.1, 46.6), st_curve: cards 0.010 to 0.037, ground 0.034. At (243.7, -42.1), st_shop_doll: cards 0.042 to 0.175, ground 0.168.
- **Change.** `streets_edges.light_from_ground()`: shading normal straight up on every corner of a tuft. The ratio is 1.00 everywhere, in every time of day.
- **Proof.** Mesh before and after: positions, picture UV and all other normals identical; 15,936 tuft corners from 0 % to 100 % up. **Seen in the game**, darkest pixel of the tuft before and after: st_curve 2.1 -> 12.2 (pavement beside it 17), st_shop_doll 7.6 -> 24.4 and 5.4 -> 28.0 (beside it 40). The black scraps are gone, a soft grass colour is left. (Pictures with the new normals on the old light UV, because the new UV needs the bake.)
- **Cost.** None (38,330 triangles as before, same draws, same textures).

## C5A-3: one pale "leaf drift" piece in walk2_009 (FR-638)

- **Cause.** It is not a leaf piece but a **gravel heap** at (324.36, 5.38), `Streets_Edges_decal_c15_10`: light 0.064 on ground of 0.010. Its light UV is healthy (3.2 x 1.4 texels, not one point as the review guessed). On the light page its neighbour, 1.8 texels away, is a lit piece from (355.87, 33.54) with light 0.30, and the filter of the bake carries that light over.
- **Not a single case.** Of 863 heaps with ground under them 20 are more than twice too bright, 15 too dark. By distance to a much brighter page neighbour: under 1 texel 22 % too bright, 1 to 2 texels 12 %, 2 to 3 texels 3 %, 3 to 4 texels none, farther about 1 %.
- **Change.** The pieces lie 1.3 m = three texels apart on the page (before 0.6 m): `PAGE_GAP` in `streets_edges.py`, new parameter `gap` in `ground_uv2.add()` (**file without an owner in the table, a few lines, default unchanged**). `Streets_Ground_Lots_strip` keeps 0.6 m: its parts are large.
- **New check.** `streets_edges.py --check` (run by `verify_all.sh` and `rebuild_all.sh`) fails when two pieces of different places are nearer than 1.2 m on the page or a tuft is not turned to the sky. The old mesh fails (2058 places, 15,936 corners), the new one passes (0, 0; no base plate in sight either; half a minute).
- **Cost.** Light page of the edge pieces 2151 -> 3767 m2 in 20 chunks, about 10 k texels more in the whole town (0.2 % of one 2048 page); the texel density stays, the factor of `PageFactor` is 3.12 at most (limit 4).
- **Waits for the bake.** The present lightmap belongs to the old light UV. Proven by numbers only; my picture `c5_drift` (the place of walk2_009) still shows the pale piece at x 655, y 385.

## C5C-3: black box under the upper lantern of the shrine steps (FR-636)

- **Cause.** The squared stone at S0 + d 4.75 - perp 1.40: its front turns away from the lantern above it.
- **Change.** `nature_mound.lamp_stone()`: four fern clumps of three cards before it, with their own random seed; nothing else in the mound moves. The ferns are lit by the probe volume of the mound trees, so they need no bake.
- **Proof.** **Seen in the game**: gr_shrine_gate x 112-170, y 305-365 has mean 9.0 -> 26.4; ferns in the light of the lantern stand where the black box was, only slits of the stone show between them. Mean of the whole view unchanged (20.3). The build's own test that no plant stands in a way passes.
- **Cost.** +24 triangles (`Nature_MoundTrees` 154,528 -> 154,552), no draw, no texture.

## C5C-4: grey-blue strip at the right cheek of the shrine steps (FR-640)

- **Cause, proven.** The strip is the inner side of the coping, 0.20 m high. `IwLightmapUv` gives a piece that narrow (area / diagonal 0.115, limit 0.18) no texels of its own but those of the nearest larger piece: here a second sheet 2 mm behind it that lies under the treads. All 18 triangles of the right cheek have no page area; 17 of them read that hidden sheet: light 16.0 / 12.7 / 12.8 (red to blue 1.25), while the top of the coping beside it has 30 / 10.3 / 2.5 (12).
- **Change.** In `nature_shrine.py`, not in `IwLightmapUv.cs` (**nothing for c5fence to do**): the side of the coping goes 0.38 m down behind the treads as one face, the hidden sheet is gone. The face is now wide enough for its own texels.
- **Proof that it touches nothing else.** 3227 of 3264 faces identical, 37 gone (20 of the sheet, 17 sides), 17 new sides at the same place. The treads are higher than the top of the old sheet along the whole flight, so nobody could see it. Layout computed with the real `IwLightmapUv.Layout`: all 18 + 16 triangles of the two sides have texels of their own. The light page gets smaller (278 -> 258 m2).
- **Cost.** 40 triangles fewer (6503 -> 6463).
- **Waits for the bake.** Proven by numbers only.

## Extra: ivy and ferns in the green of the town (FR-639)

- **What.** The ivy over the mound wall (st_mound_wall, gr_rail_verge) and the ferns (shrine steps) were the last two saturated greens: green to blue 3.02 and 2.94, while the plants repainted in round 4 have about 2.3. Now 2.33 and 2.31, at the same brightness (71.8 -> 73.0, 69.0 -> 70.7). Every fifth ivy leaf is aged, one of eleven fronds dry.
- **Change.** `nature_wild_textures.py`, `Nature_WildAtlas_Color.png` repainted (committed). The outline (alpha) and the other six cells are unchanged.
- **Proof.** **Seen in the game**: ivy in gr_rail_verge green to blue 2.2 -> 1.9, in st_mound_wall 1.65 -> 1.54, brightness the same (20.4 -> 20.8, 30.3 -> 30.5). A small gain: it no longer stands out as a clean green patch over the brown wall. Not touched: the small grass clumps at the feet of the guard rail (gr_rail_verge x 920-958, y 455-485) are another part and still a fresh green.
- **Cost.** None: same size of texture, no triangle, no bake.

## For the integrator

1. Layout: nothing from me.
2. Textures: nothing to run, the repainted atlas is committed.
3. Meshes, in the order of `Tools/rebuild_all.sh`: `nature_build.py` (writes `Nature_MoundTrees`, `Nature_Shrine`), last `streets_edges.py`, then `streets_edges.py --check`.
4. World, scenes, **full bake of all states**. The new light UVs of `Streets_Edges` and `Nature_Shrine` do not fit the present lightmaps: a picture between the build and the bake shows wrong light on them.

FBX, scenes and materials are not committed. `ground_uv2.py` is the only file of somebody else.

## To look at after the full bake (960x540)

| View | Where | Expected |
|---|---|---|
| walk2_009 | x 424-470, y 245-272 | the pale piece is as dark as the ground |
| gr_shrine_gate, gr_shrine_steps | x 735-820, y 340-535, and the left cheek | no grey-blue strip, the side as warm as its top |
| gr_shrine_gate | under the upper lantern | ferns, no black box |
| st_curve | x 892-914, y 480-494 | tufts as bright as the pavement |
| st_shop_doll | x 290-310, y 440-455 and x 340-358, y 470-482 | the same |
| st_mound_wall, gr_rail_verge | the ivy | olive, not bright green |
