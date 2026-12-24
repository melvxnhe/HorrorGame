# c4houses result: light round lit windows, shade of framed plates, cable hooks, poles (graphics round 4)

Branch `fr/c4houses`. Decisions FR-562 to FR-567. Pictures before | after: `/home/user/fr_work/scratch/c4houses/pair_ev/` (evening), `pair_3/` (`n_*` night, `e_*` small quick bake) (real game camera and filter, new meshes and materials in the scenes of round 3, no new bake).

## The one rule for the light round windows (FR-562)
Light adds: **wall's own picture x its colour x light of the room x size x fall-off** is laid on top of what the wall has (`Blend One One`, before: multiplied). Size k = min(1, sqrt(lit area / 1.6 m2)) scales reach and strength; lit area = the window below its blind, the pane of a door. Two windows side by side give a sum, a lamp on the same wall changes nothing, the hue is the room's own, night uses the light the same window has at night. One knob for the whole town: `RIM` in `buildings.py`.

| Finding | Cause | Change | Proof (R/G/B of 255 at the place named in the finding) |
|---|---|---|---|
| C4A-3 strip between two windows brighter than the windows | the shader multiplied, (1+a)(1+b) | additive rule | walk_005 strip 168/137/81 -> 78/62/44, windows beside it 76/60/47 and 81/68/52 |
| C4C-4 wall under a porch lamp burnt out | rim multiplied the lamp's light; the lamp list did not know the porch lamps | additive rule, lamp list taken out | spawn_west evening wall under the sill 159/111/52 -> 77/58/42, window 179/139/98 |
| C4F-6 too strong at night | strength 24 at night, wall lamps of round 3 on the same wall | no strength of its own for the night; no light above the edge of a blind that is down | spawn_west night 207/103/54 -> 82/63/47; li_home 50/23/11 -> 35/18/9, the orange frame is gone |
| C4D-3 halo too large round small windows | same reach for every size | k | li_junction bathroom window 46/51/44 -> 34/34/32 |
| C4A-4 greenish | a red reduction made for warm rooms, on all rooms | the light of the cell itself, no tint | walk_002 37/41/36 -> 28/29/27; walk_003 38/40/34 -> 30/30/28; walk_014 54/34/29 -> 44/28/25 |
| C4A-7 no light at lit doors | `IW_Window_LitDoor` was not in the list | doors note their pane (`entrances.py`) and follow the same rule | walk_000 wall round the door 4/4/4 -> 7/6/5: the frame can be seen now, but the wall is nearly black paint and takes little light. Better, not bright |
| C4A-2 framed plates black | contact shade measured 4 mm inside the corner, that is under the frame; glass and grids counted as walls | `streets_ao.py`: measured in the middle of the corner's quarter, large faces at five places; coplanar neighbours share by area; glass 0, grid half (FR-563) | error against the true shade on every sixth kit piece 0.36 -> 0.09, area that is more than 0.25 too dark 36 % -> 0.6 %; walk_016 back of the stop sign 8/6/7 -> 11/8/8, an even plate instead of an empty wire triangle |
| C4F-2 cable hooks on panes and signs | `drop_hooks` did not look at the material | 0.2 m away from glass, doors, blinds, shutters, signs; second, finer round of places (FR-564) | 42 of 156 hooks before, 0 of 158 now; 111 -> 113 house cables, 5 -> 2 that needed another pole; gr_vending pair |
| C4D-4 poles cut in two | two causes: the sheet and four posters are dark; and as foils among the small parts they had less than one texel of baked light, read from what lay beside them on the page | sheet as light as the concrete, posters round poles only with a light ground; both are bands of the shaft now and share its light (FR-565) | colour alone: li_junction 17 -> 20, concrete above 35. With both, small quick bake: li_junction band 17/15/14 -> 26/24/24 with 29/28/30 above it, li_axis 22/20/18 -> 33/30/28 with 39/33/28 above it |
| C4C-9 orange notice | pure orange | faded ochre (FR-566) | spawn_origin notice 155/84/24 -> 72/37/16, shutter 59/38/21 |

New check `Tools/world/blender/check_houses.py` (22 s, step `houses` of `verify_all.sh`): sum of window light on one wall point at most half of white (now 0.24), reach by window size, shade of eight framed plates, hooks 0.2 m away from glass, doors and signs. PASS here, FAIL in all three parts on the meshes of round 3.

Not judged in a picture: the phone box (its glass no longer shades it: vertex shade of the frame 0.13 -> 0.21, glass 0.23 -> 0.86), folding boards, bus stop timetable, carport and recycling cage: measured on the meshes only. The day scene was not rendered. The trial scenes of my tree carry the new materials by a throwaway script (deleted); they are not for the merge.

## Cost
- Triangles in the whole town: light round windows +114 (3,770), poles +1,080, two more house cables. No view gains 0.1 %.
- Draws: the light needs one material per wall picture (7, before 1): 33 in the whole town instead of 7, at most six per chunk. Pole shafts: +14 in the whole town.
- Texture memory: 0 (the wall pictures are used again; two pictures changed, same size).
- View means: 16 evening pictures 27.59 -> 27.50, 6 night pictures 22.7 -> 22.6 (single views at most -0.4).

## Files outside my list
- `Tools/world/blender/entrances.py` (nobody's): `rim` in `bind`, one call in `doorset`.
- `Tools/world/blender/streets_poles.py` (`shaft` is new, `build_poles` in `streets_world.py` calls it), `Tools/world/textures/street_things_textures.py`, `shop_textures.py`: posters, sheet and notice.
- `Assets/Iwatsuki/Editor/IwImportRules.cs`: one line in `OnPostprocessModel`: meshes named `_glow_decal` keep their second UV set (it holds the wall's uv; they have no lightmap).
- `Assets/Iwatsuki/Shaders/IwWindowRim.shader` (rewritten), `Tools/verify_all.sh` (one step).

## What the integrator runs, in this order
1. Pictures are committed (`Streets_PoleThings_Color.png`, `Bldg_WallMarks_Color.png`); a full texture run gives the same.
2. `buildings.py`, then `streets_build.py --notex` (all kits, `Streets_Wires.fbx`, `Streets_Poles.fbx`; it reads the finished houses for the hooks, so never before them), then `streets_edges.py` and what else follows it in `rebuild_all.sh`.
3. `check_houses.py`.
4. Materials: `IwMaterialBuilder.BuildBatch` (7 new `IW_Window_LitRim_<picture>` and their `_Night`; `IW_Window_LitRim`, `_Night` and `Generated/Day/IW_Window_LitRim_Day` are no longer used: delete them if they stay behind).
5. World build of all town scenes (sets the night slots of the new materials and the material list of the poles), then the bake; it is needed for the poles, whose lightmap layout changed. The light round windows is not in the bake; the kits' shade is not either (vertex colours).

## What to look at after the full bake
- Light on walls: walk_005 (left, first floor), walk_002 / 003 (small window), spawn_west evening and night, li_home night, li_junction, gr_vending. By day nothing may be left of it.
- Kits get lighter where they were wrongly black: walk_016 (stop sign), folding boards on the main street, bus stop timetable, carport roof, cage of the recycling place, phone box. The good views gr_vending and li_vending hold vending machines: their panes are lighter than before.
- Cables: gr_vending, li_store (no bracket on glass or sign).
- Poles: li_junction, li_axis, li_lamp, spawn_west: one shaft from the ground up, no dark band. Until the world build has set the materials of `Streets_Poles` again the band shows the yellow and black stripe (the shaft has one more material now).
- Means of the walks: see above; expected change under 0.3.
