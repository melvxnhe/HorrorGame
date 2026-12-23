# Q3 mound, plants, plaza: result of graphics round 3 and the repairs of review round 4

Branch `fr/q3`. Pictures: `/home/user/fr_work/graphics/r3/Q3/`. DECISIONS rows from FR-450.

| Point | State |
|---|---|
| R4V-6 shrine timber inside out, winding check of all own generators | done (FR-450) |
| R4S-2 garden shrubs and ivy in gates, on car pads, without a wall | open |
| Critic 5 railway wall and fence | open |
| Critic 14 tufts on gutter lids | open |
| Critic 7 plaza floor, willow | open |
| Critic 16 edge of the wood | open |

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
