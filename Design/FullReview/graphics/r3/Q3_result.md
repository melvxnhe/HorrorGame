# Q3 mound, plants, plaza: result of graphics round 3 and the repairs of review round 4

Branch `fr/q3`. Pictures: `/home/user/fr_work/graphics/r3/Q3/`. DECISIONS rows from FR-450.

| Point | State |
|---|---|
| R4V-6 shrine timber inside out, winding check of all own generators | done (FR-450); picture `shrine_timber_reviewer.jpg` (the reviewer's, same turn of the faces) |
| R4S-2 garden shrubs and ivy in gates, on car pads, without a wall | done (FR-451) |
| Critic 5 railway wall and fence | done (FR-453, FR-454) |
| Critic 14 tufts on gutter lids | done (FR-452) |
| Critic 7 plaza floor, willow | floor and fitting done (FR-455, FR-456); lamp and bench group: asks to Q1 |
| Critic 16 edge of the wood | built in the west and over the wall (FR-457), small gain, judge it in the engine; without `gr_lane_lot` |

## R4V-6 and what the check found besides (FR-450)

New `Tools/world/blender/winding.py`: every connected part of a mesh is tested against its own middle, its volume, its shading normals and (ground materials) against "up". It is called by the mesh builder of
all nature generators (`nature_lib.MB.to_object`: chunks and kit pieces), by `streets_world.py` for `Streets_Railway` and `Streets_Walls`, and by `streets_edges.py`; a generator stops at the first wrong part.
From the shell on finished files: `/home/user/bpyvenv/bin/python Tools/world/blender/winding.py <fbx>...`. On the FBX of the merged town it fails, on the new ones it passes.

| Found | Cause | Now |
|---|---|---|
| Shrine: 57 + 32 square timbers (the reviewer's numbers) | `Trim.bar()` wound all six faces inwards | turned, texture rows unchanged |
| Shrine: the mossy top of all 122 field stones beside the steps | upper cushion face reversed | turned |
| Shrine: round head of the kōshin stone, front and back | reversed | turned |
| Vegetable plots: both ends of 76 ridges | reversed | turned |
| Bronze plate on the mound wall: its four narrow edges | wrong test in the generator | turned |
| **The whole railway**: 6,214 m² of ballast, the panels of the level crossing, all rails and rail heads looked DOWN and were culled: beside the road lay a black hole with floating sleepers, on the crossing neither panels nor rails | `build_railway` counts offsets to the left, the faces were wound as if to the right (since the first world build) | turned (`track_bed_before_after.jpg`: left as it was in the game, right now) |

Cost: 0 triangles. The railway and the shrine are lightmapped: town bake. No other chunk is touched by this.

## R4S-2, shrubs in gates and on car pads (FR-451)

Cause: `nature_border.shrubs` walked along the wall lines of the plan; the houses leave openings in them (gate, car pad) that the plan does not know, and it never asked what lies under the foot of a shrub.
Now it asks the built chunks: the wall must be seen from the street at five places over 1.2 m and at two heights, the foot must be earth, no pad or step may be near. Ivy lies on a real coping or is left out.
Proof: 103 placed shrubs before, 37 without a full wall behind them and 10 on a pad or a house base; 60 now, none in an opening, all on earth. `gates_before_after.jpg` (`rrd03`, `p2se06`), `gates_before_after_2.jpg` (`p2nw03`).
Cost: about 700 triangles fewer (`Nature_WeedsVerge`). The rule is in the generator, so a new house gets it too.

## Critic 14, tufts on the gutter lids (FR-452)

Cause: border tufts were set on the line between road and soft ground, and that line is the lid; the ground snap lifted them onto it. The kerb tufts of `streets_edges.py` did the same.
Now: a lid refuses every plant (one place for all plants, `Site.fix`), the tufts look for the open joint behind it, patches are twice as long, a third is straw.
Proof (upright cards whose foot is over a lid, within 20 m of the walk routes): `Nature_WeedsVerge` 792 -> 33 (a wide card that reaches 2 to 8 cm over the edge), `Nature_Weeds` 231 -> 0, `Streets_Edges` 0. Tufts 1,128 -> 948.
`gutter_before_after.jpg` (dusk preview, same camera). Cost: 1,000 triangles fewer. Left out: their light from the ground's lightmap; at the new place they stand before dark ground and no longer show as spots.

## Critic 5, the railway wall and the fence (FR-453, FR-454)

`nature_mound.wall_things` -> object `Nature_Mound_detail` in `Nature_Mound.fbx` (name rule: no collider; 5 cm deep at most, so the 1.5 m of pavement stay). Metres along the wall from its western end:

| Group | Things |
|---|---|
| 19-25, under the first lamp (`spawn_mound`, `st_mound_wall`) | four weep pipes, rough repair in another grey, torn bill of the summer festival with the glue of its lost half, soot from the coping, ivy curtain 3.0 x 2.3 m |
| 33-39, out of the light, behind the bronze plate | drain in a concrete frame, one bar gone and one bent, small number plate with a rust run, four pipes, a panel cast anew and a crack from its corner |
| 49-57, under the second lamp (`li_gap`) | ivy curtain 3.6 x 2.7 m, five pipes, long pale repair, crack |

Between them the wall is bare but for four open joints (12, 26, 40, 54 m). Every pipe sits in a hole the wall's picture already has. Fence (`streets_world.board_fence`): leaning bay at 22 m, hole with chain link and wire at 50 m,
work glove on the post at 33 m, under the relay lamp.
Proof: `wall_start_before_after.jpg`, `wall_end_before_after.jpg`, `wall_things.jpg` (bill, drain), `fence_things.jpg`. Cost: 696 triangles on the wall, about 780 for the curtains, fence see "Cost"; 0 MB, one new material on an existing picture (`IW_Nature_Bill`).

## Critic 7, the plaza (FR-455, FR-456)

Leaves in drifts at the feet of the two benches under the park lamp, of the bench at the museum side and of the willow's flower ring, single ones thinning out up the wind; 64 spots of trodden gum before them. `streets_edges.plaza`, 588 triangles, 0 MB.
The willow is black because nothing lights it, not because of its strands: `willow_before_after.jpg` shows the same tree with the spot. The tin is built (`light_build.ground_spot`, 152 triangles) and appears as soon as the entry is in the layout (Asks).

## Critic 16, the edge of the wood (FR-457)

Two hollows in the leaves with six bare trunks before them: west (`gr_mound_foot`), where nine pale culms of bamboo stand and one lies across, and over the wall under the first lamp of the road (`li_lamp`, `spawn_mound`). Trunks (not the culms)
get collider records in `nature_baked_ids.json` like the other trees; everything stands inside the outline of the mound, the generator stops otherwise. Proof: `wood_edge_before_after.jpg` (dusk preview with a brighter sky than in the game, so that one can judge it).
**Small gain, to be judged in the engine**: under my darker dusk preview the western stand is a few faint lines, and `li_lamp` shows hardly a difference (a pale trunk stood there already). If `gr_mound_foot` does not show the bamboo, take `EDGE` out of `nature_mound.py` again: 2,200 triangles.
Dropped: a third hollow at the lane lamp in the south-east (built, rendered, no difference to be seen: the lamp stands on the wrong side), trunks for `gr_lane_lot` (no lamp reaches the wood there, black on black, and the steps of the shrine begin 10 m beside it).

## Cost (triangles of the FBX before -> after)

| Chunk | Before | After |
|---|---|---|
| Nature_Mound (with `Nature_Mound_detail`, 7 materials) | 5,319 | 6,015 |
| Nature_MoundTrees | 152,453 | 154,698 |
| Nature_Weeds / Nature_WeedsVerge | 66,212 / 31,670 | 65,202 / 30,300 |
| Streets_Walls | 101,790 | 102,089 |
| Streets_Edges | 35,348 | 35,904 |

Textures 0 MB. New materials: 1 (`IW_Nature_Bill`). Draws: at most 7 more where the wall is in sight. The spot of the willow, if Q1 takes it: one Mixed lamp in an area that has none.

## Checks

| Check | Result |
|---|---|
| `winding.py` in every generator (nature chunks and kit, `Streets_Railway`, `Streets_Walls`, `Streets_Edges`) | full `nature_build.py`, `streets_world.py Streets_Railway Streets_Walls`, `streets_edges.py` ran through; the old generators stop with it |
| `check_lanes.py` | PASS |
| `check_walkable.py` | PASS, 0 failing stations |
| `check_clearance.py` | cars 0; 2 hits on `pr_p4_020` (umbrella stand in `b_rrd_02`): layout of Q1, whose commit f6d97eb2 names it; none on anything of this package |
| `check_credits.py`, `rebuild_all.sh --check`, `check_secrets.py`, `wcompile.sh` | OK |
| Unity | not run: every point could be shown in Blender. Not seen in the engine, see "Look at" |

## What the integrator runs

1. `Tools/world/blender/streets_world.py Streets_Railway Streets_Walls`, `nature_build.py` (writes `nature_baked_ids.json` with the six trunks), `streets_edges.py` last; with Q1's lamp entry also `light_build.py`.
2. `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch`, the three town bakes (railway, shrine, wall and fence are lightmapped), `PatchPerfBatch`, `OcclusionBatch`, `IwWorldValidate`.
`streets_world.py` was changed in `build_railway` (winding), `build_wall` (kind "board") and `emit` (check); `light_build.py` in `BUILD` and one line of `main`. Both had no owner in the plan.

## Look at

- **The level crossing, on foot, by bike and in the car**: its panels and rails were culled and are real surfaces now, 3.5 cm over the asphalt (panels 0.295, asphalt 0.260, rail head 0.30). Traffic paths did not change (`check_lanes` PASS), but nobody has ridden over it yet.
- The track bed is now seen in every view over the fence: brighter than the black hole before it. Walk means of the railway road.
- The shrine's timber turns from black to its real red-brown in the lantern light (`p6_front`, `p6_midsteps`): the wood round it must still be black.
- `spawn_mound`, `li_gap`: the ivy curtains (probe light) against the lightmapped wall.

## Asks

**Q1, layout** (`lights_r2.py` / `iwatsuki_layout.json`)
1. The lamp under the willow, exact entry (evening and night like the other small lamps, `smallLampScale`; off by day):
   `{"id": "lamp_g2_plaza_willow", "pos": [339.962, 0.34, 8.816], "kind": "votive", "fitting": "ground_spot", "facing": 298.0, "aim": 62.0, "color": "warm", "mixed": true, "range": 7.0, "intensity": 2.0, "pole": null, "label": "I"}`
   Mixed, because the tree is lit by probes and a baked lamp would not reach its strands; there is no other Mixed lamp on the plaza. In `lights_r2.make`: `lamp("plaza_willow", [339.962, 0.34, 8.816], "votive", 298.0, 7.0, 2.0, fitting="ground_spot", aim=62.0, mixed=True)`. Place and colour come from a Blender preview; the intensity has not been seen in the engine. The tin stands in the bed, inside the ring of flowers. If it must be baked, leave it out: it would only light the soil.
2. The group in the empty middle before the museum side, off the axis, seen from `gr_plaza_trees` and the start on the plaza: `Prop_Bench` [365.4, 0, 16.9] facing 235, `Prop_TrashBin` [366.5, 0, 15.5] facing 235, `Prop_Planter` [364.2, 0, 18.5] facing 325. Not placed here, clearance not checked.
**Other owners**: `winding.py` was run on all 232 finished FBX of town and kit (`Tools/world/blender/winding.py <fbx>...` lists the places). Meant to be looked into from inside and therefore no fault: `IW_Pit_Dark`, `IW_Roof_Flat` (inside of a
parapet), shop and store rooms. Worth a look:
- Q1, `buildings.py`: `IW_Bldg_BlockWall`, 93 parts whose faces are wound against each other (rays at one of three tried, `b_mlse_04` at (25.25, 60.80, 0.6), hit the back of a face from outside: there one sees through the wall; at the other two only fronts), `IW_Bldg_Parts` 53 (parapet rings).
- `streets_world.py`: `IW_Grate_Steel` 123 (drain gratings in the road, torn; not changed here, not looked at).
- Q4: `Prop_Minivan`, `Prop_Minivan_2` body and headlamps 4 + 4, `IW_Car_Detail` 18 on `Prop_Car_Hatch`, `Hatch2`, `KeiCar_B2`; `Prop_CurveMirror` 3, `Prop_ACUnit` 2.
- Q7: `IW_Cafe_Food` 13, `IW_Cafe_Plain` 5, `IW_Cafe_Stainless` 4, `IW_Cafe_Brass` 2, `IW_Cafe_ExtPlaster` 1.
- Own rest: six triangles of `Streets_Edges` (of 35,904) fold under the skirt of a heap; not to be seen, left.
