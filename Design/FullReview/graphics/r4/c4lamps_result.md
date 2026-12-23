# c4lamps: lamps before the big bake

Branch `fr/c4lamps`, rows FR-576 .. FR-582. Lamp entries: `Tools/world/layout/lights_r2.py`; fittings: `Tools/world/blender/light_build.py`; light: `IwWorldBuilder.Lighting.cs` (`LampKind`), `IwWorldBuilder.LightSources.cs` (`PinnedDoors`).
Positions are proved by rays against the triangles of the built evening scene (`dump` of the frozen base), not by eye. One evening lab with a coarse bake (nine places, 30 views at 960x540) was run with all of it; "before" is `graphics/q3/town`. Numbers from pictures are luma of 255.

## Findings

| Finding | Cause | Change | Proof |
|---|---|---|---|
| C4C-2 willow trunk burns | spot of strength 3.0 stood 1.35 m from the bark | 2.2 m from the trunk on the other side of the flower ring, strength 2.2, 55 degrees up (FR-578). Stays the one Mixed lamp of its box | lab, gr_willow: brightest percent of the trunk 73 (was 171), crown 12.6 on average (was 12.4); calculated light on the bark at most 0.64 (was 1.37); first leaf in the cone 0.85 m, own fitting stops 0 of 4,000 rays, lower edge of the cone 3 degrees over the horizon. The place in the finding (340.757 / 8.393) is 9 mm from a leaf card, so not taken |
| C4C-8 bright foot of the stone lantern | the lantern post has a stone foot (0.24 m) of its own on top of the lantern's block; fittings are lit by probes, the block by the lightmap | no foot when the light box is 1 m or more over the ground; the post goes down to the block (FR-581) | lab, gr_shrine_gate: the pale block beside the steps is gone, the rest of the view is the same; top of the block 4.535, post ends at 4.50 |
| C4A-8, C4D-5, C4F-8 lamp at the flats' gable | fitting behind the roof of the bicycle shelter, light 0.30 m from a pale wall at strength 1.6 | x -27.3, height **2.95** (not 3.2), strength 1.0, light 0.50 m out of the wall (FR-576) | at 3.05 to 3.25 a plank of the stair landing cuts the fitting (20 of 25 rays); at 2.95 all 25 rays free from st_railroad, walk_004, st_start, 20 from walk_003. Lab, st_railroad: the fitting shows as a small white point, the wall is 58 on average, p99 153 (was 79 / 219). Bicycles under it get half the light |
| C4B-4 town map on the plaza | no light at all on the board | lamp on an arm from the board's little roof (FR-579) | lab, walk2_012 and near_board: the map can be read (face 46 to 55 on average), warm pool on the paving, no burnt spot; light 0.49 m from the little roof, 0.58 m before the top of the face; the walk (walk2_010 to 012) sees this side |
| C4D-W2 door lamp of b_p6l_04 | the lamp is there and its glass can burn; the draw of doors for the evening fell on others after the houses changed | pinned by place, after the draw, so that no other door changes (FR-577); the build fails if there is not exactly one lamp there | lab, st_lane_corner: warm door on the left again (96, was 23); light 0.20 m from its wall like every door lamp |
| C4D 'better' gate lamp of b_p2se_10 | the draw of doors knows the lanes only, not the prefectural road | pinned (FR-577) | lab, st_pref2_long: warm light on the front of the house behind the wall (43, was 12), the hedge beside it 24 (was 9); light 0.50 m from the nearest thing (letter box) |
| C4A-W2 bamboo at the foot of the mound | the bamboo has no light; pole_rail_road_R01 is 13 to 15 m away, a security lamp reaches 7 m, the pole is dark on purpose and C4B wants its gap kept | instead a bulkhead lamp on the corner of b_rrd_01 at the car park (FR-577), as C4C 'better' proposed; range 9, strength 1.4 | lab at range 8, strength 1.2, gr_mound_foot: bamboo 10 (was 6), lawn 39, drive 47, stems show as faint lines; raised after that by a sixth, 1.5 times as much light at 6 m, not seen in a picture. Light 0.50 m from the wall, stems at 3.7 to 8 m; 56 of 71 points on stems reached past the trunks, 38 also past the leaves |
| C4F 'better' li_store | asphalt before the shop unlit | seven panels under the canopy, one baked area light 20.4 x 0.5 m for all (FR-580) | lab, li_store: asphalt 44, near the front 72, no pool edges; area light 0.10 m under the soffit it looks away from; everything before it 0.50 m or more away |
| C4F-3 laundry pole | pr_laundrypole_006 stands outside its fence at the lane | left out by `PROP_GONE` in `build_layout.py` (one line in a file that is not mine; FR-581). `u2_skip.json`, as proposed, has no effect: `skipped()` in `fill_u2.py` is not called from anywhere, tried with the whole chain | whole layout chain before and after: 870 to 869 props, no other id or place moves, 3 lamps new and 2 changed, VALIDATION OK |
| C4F-7 dirt on the vans | dirt has the colour of the road, strength 0.85 up to 0.8 m | 0.45 up to 0.5 m; buses keep 0.8 m (FR-582) | picture gr_parked_cars: the bumpers can be seen down to the road; calculated, the bumper of the pale green van keeps 62 to 73 % of the paint (was 34 to 55 %), silver 54 to 63 % (was 32 to 48 %) |
| C4D-W4 pool on the retaining wall in li_gap | in the coarse bake (1 texel per metre) the wall has two or three texels under the lamp | nothing changed: in the last full bake (graphics/g1) the pool on wall and pole is there | lab (coarse): faint pool. Look again after the full bake; if it is missing: strength of `lamp_sec_rail_road_R03` 1.0 to 1.3 |

The lab's one FAIL ("Mixed lamps kept Mixed") is the lab itself: it switches the lamps outside its circles to Realtime. The willow lamp has its shadowmask channel. MixedOverlap: at most 2.

## Cost

- Triangles: `Light_Fittings` 5,338 (was 4,766), in at most three views 34 to 396 more; no new material, no texture. Draws: one object each for the map (four materials), the store and the mound foot (two each).
- Lights in the scene at run time: none new (all baked; the willow stays the only Mixed lamp of these).
- Light probes: about 100 more round the new lamps, 13,678 in the lab scene, limit 14,000 in this tree. If other branches add probes, raise the limit once, not the spacing.
- Walk means, evening: walk2_012 about +3.3, walk_008 about +2.2, all other poses under 0.4, walk_004 about -0.5; over all 41 poses about **+0.14** (route 1 +0.09, route 2 +0.22). Night is calculated only (small lamps 0.6 instead of 1.1, gain 2.0 instead of 1.3): about +0.12.

## For the integrator, in this order

1. Layout: `build_layout.py`, `cafe_layout.py`, `validate_layout.py` (or `rebuild_all.sh`, steps of the layout).
2. `nature_build.py` as usual: wild plants near lamps are chosen by the lamps of the layout, so a few sprays at the store, the map and the mound foot may change.
3. `light_build.py` -> `Light_Fittings.fbx`.
4. Materials (`vehicles.json`: car dirt), then the world build of all scenes, then the bakes. `PinnedDoors` puts two rows "pinned door lamp" in the build log; both must be PASS. If the houses b_p6l_04 or b_p2se_10 move, the build fails there on purpose: put the new place in the table.

Files that are not mine, a few lines each: `Assets/Iwatsuki/Editor/IwLayout.cs` (lamp fields `reach`, `aim`, `size`), `Tools/world/layout/build_layout.py` (one id in `PROP_GONE`), `Tools/world/upgrade/check_clearance.py` (map lamp on its board, panels at the soffit of the store; without them the clearance step reports two hits).

## Look at after the full bake

- gr_mound_foot, walk_008: is the bamboo there, and is the drive of b_rrd_01 not the brightest thing (else `mound_foot` back to 1.2)?
- li_gap: pool on the retaining wall as in `graphics/g1`; if not, `lamp_sec_rail_road_R03` 1.0 to 1.3.
- li_store, near the glass: no hard line of the area light on the asphalt. Night: li_store and walk2_012 (no night lab was made).
- st_pref2_long: the hedge beside the gate lamp is green, not glowing.
- Walk means, evening 23.5 +- 0.5: 23.77 before, about 23.9 expected from these lamps alone.
