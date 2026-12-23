# Q3 mound, plants, plaza: result of graphics round 3 and the repairs of review round 4

Branch `fr/q3`. Pictures: `/home/user/fr_work/graphics/r3/Q3/`. DECISIONS rows from FR-450.

| Point | State |
|---|---|
| R4V-6 shrine timber inside out, winding check of all own generators | done (FR-450) |
| R4S-2 garden shrubs and ivy in gates, on car pads, without a wall | done (FR-451) |
| Critic 5 railway wall and fence | done (FR-453, FR-454) |
| Critic 14 tufts on gutter lids | done (FR-452) |
| Critic 7 plaza floor, willow | floor and fitting done (FR-455, FR-456); lamp and bench group: asks to Q1 |
| Critic 16 edge of the wood | done (FR-457), without `gr_lane_lot` |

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
Proof (upright cards whose foot is over a lid, within 20 m of the walk routes): `Nature_WeedsVerge` 792 -> 33 (a wide card that reaches 2 to 8 cm over the edge), `Nature_Weeds` 231 -> 0, `Streets_Edges` 0. Tufts 1,218 -> 948.
`gutter_before_after.jpg` (dusk preview, same camera). Cost: 1,000 triangles fewer. Left out: their light from the ground's lightmap; at the new place they stand before dark ground and no longer show as spots.

## Critic 5, the railway wall and the fence (FR-453, FR-454)

`nature_mound.wall_things` -> object `Nature_Mound_detail` in `Nature_Mound.fbx` (name rule: no collider; 5 cm deep at most, so the 1.5 m of pavement stay). Metres along the wall from its western end:

| Group | Things |
|---|---|
| 19-25, under the first lamp (`spawn_mound`, `st_mound_wall`) | four weep pipes, rough repair in another grey, torn bill of the summer festival with the glue of its lost half, soot from the coping, ivy curtain 3.0 x 2.3 m |
| 33-39, out of the light, behind the bronze plate | drain in a concrete frame, one bar gone and one bent, small number plate with a rust run, four pipes, a panel cast anew and a crack from its corner |
| 49-57, under the second lamp (`li_gap`) | ivy curtain 3.6 x 2.7 m, five pipes, long pale repair, crack |

Between them the wall is bare but for four open joints (12, 26, 40, 54 m). Every pipe sits in a hole the wall's picture already has. Fence (`streets_world.board_fence`): leaning bay at 13 m, hole with chain link and wire at 50 m,
work glove on the post at 33 m, under the relay lamp.
Proof: `wall_start_before_after.jpg`, `wall_end_before_after.jpg`, `wall_things.jpg` (bill, drain), `fence_things.jpg`. Cost: 696 triangles on the wall, about 780 for the curtains, fence see "Cost"; 0 MB, one new material on an existing picture (`IW_Nature_Bill`).

## Critic 7, the plaza (FR-455, FR-456)

Leaves in drifts at the feet of the two benches under the park lamp, of the bench at the museum side and of the willow's flower ring, single ones thinning out up the wind; 64 spots of trodden gum before them. `streets_edges.plaza`, 588 triangles, 0 MB.
The willow is black because nothing lights it, not because of its strands: `willow_before_after.jpg` shows the same tree with the spot. The tin is built (`light_build.ground_spot`, 152 triangles) and appears as soon as the entry is in the layout (Asks).

## Critic 16, the edge of the wood (FR-457)

Three hollows in the leaves with nine bare trunks before them, a bamboo laid across the western one, a broken bough in the southern one, both where a lamp already reaches: west (`gr_mound_foot`), south-east at the lane lamp, over the wall under the
first lamp of the road (`li_lamp`). Trunks get collider records in `nature_baked_ids.json` like the other trees; all stand inside the outline of the mound.
Dropped: trunks for `gr_lane_lot`. No lamp reaches the wood there, they would be black on black, and the steps of the shrine begin 10 m beside it.
