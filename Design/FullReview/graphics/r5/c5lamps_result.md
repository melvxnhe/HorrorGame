# c5lamps: lamps before the last light bake

Branch `fr/c5lamps`, rows FR-623 .. FR-628. No bake was made; every number here is calculated, or measured on the full bake that the g3 pictures show.

**Method.** Dump of the built evening scene (triangles, lightmap places, lights) and its real lightmap pages. For every pixel of a g3 picture: the surface behind it, its baked light, the lamps before and after with shadow rays; the pixel is changed by the ratio. Two checks of the method: with old = new it gives 0.00; the falloff formula follows the baked wall of `b_mound_boxhouse` within about 10 % from 0.55 to 0.8 of the range.
Not in it: bounced light (evening x 0.55, night x 0.1), so true values lie somewhat higher; probes are a guess (plants, benches, bin).
**The law** (now in LIGHTING.md 14.2): linear light = strength^2.2 x cosine / (1 + 25 d2 / range2), running out from 0.8 of the range to nothing at the range; the picture shows its 1/2.2 power. The findings used the falloff without that power: at 1.5 m "the same light" for range 9 and strength 1.2 is in fact 27 % less.

## Findings

| Finding | Cause | Change | Proof (calculated, evening, luma of 255) |
|---|---|---|---|
| C5E-3 round arch, black risers | right: `lamp_g2_shrine_foot` stands 2.29 m from the wall and ended at 5 m; the risers above the camera lie beyond that | range 9, strength **1.3** (finding: 1.2, takes more from the pool on the ground) (FR-623). `no_arch()` in `lights_r2.py` stops the layout when the light ends on that wall: old values fail, new ones pass | farthest corner of the wall 8.3 m. The arch is a soft fall to the roof edge; upper halves of the risers show, the lower halves stay dark under the tread before them. gr_lane_lot +0.9, gr_shrine_gate +2.9, gr_shrine_steps -1.3 |
| C5D-3 pool on the retaining wall | the pool comes from the weak second light (`Fill`) alone: the cone of `lamp_sec_rail_road_R03` looks away from the wall and gives 0 there at every point above 1.5 m | strength stays **1.0**, the fill of this lamp x 1.4 (new layout field `fill`, FR-624). Different from the order (1.0 to 1.2), see below | wall mean 24.9 -> 28.0, brightest percent 53 -> 58. Strength 1.2: 26.8 and 62, but walk_013 +2.8 against +0.8 (road under the lamp) |
| C5E-6 rent sign | right; no light on the wall | `lamp_g2_wall_rent`: enamel shade on an arm, warm, strength **1.1** (finding: 2.0) (FR-625). Place from the built sign: 3.0 x 2.0 m, middle (-44.596, 2.60, 22.946), upper edge 3.60; lamp 0.75 m above it | the large letters 貸店舗 show in st_junction, the rest of the wall stays dark; +0.2. Free sight from walk_001 to walk_004 |
| C5E-5 plaza benches | right | `lamp_g2_park_row`: post lamp at (367.2, 17.3), strength **0.7** (FR-626) | gr_plaza_trees 15.9 -> 20.0: empty bench with its shadow, planter and bin; trees and the left half stay dark. Glass to the next leaf 0.73 m |
| C5E-7 pillar hall | right, but at the proposed place only a thin strip of floor shows from the pavement (+0.2) | `lamp_g2_pilotis_juku`: round lamp on the slab, 1.3 m right of the middle pillar and 1 m behind the row, strength 1.7 (FR-627) | st_r122_long +1.3: floor, the side of the middle pillar and its shadow towards the street; the lamp itself shows at x 211, y 140; near pillar and ceiling stay dark |
| C5E-8 pinned door lamps | **finding is wrong**: the wall behind the tree is that of the neighbour `b_p2se_09`; the gate lamp of `b_p2se_10` is 1 m high behind a yard wall and cannot see it | none (FR-628) | range 7 and strength x 0.6: 2 % of the black area changes by more than 2; the door in st_lane_corner (a good view) 64 -> 59. The door lamp of `b_p2se_09` would reach the wall; left out, a second lit door beside the first makes the place ordinary |

**Order against result for C5D-3.** 1.0 to 1.2 would cost +0.07 of the +0.1 I may add, nearly all of it on the road. To follow the order after all: `FILL = {}` in `lights_r2.py` and the strength in `build_layout.py` line 1500 for this one pole.

## Walk means (all lamps together, 41 poses)

| | route 1 | route 2 | mean of all poses | largest single poses |
|---|---|---|---|---|
| evening | +0.09 | +0.05 | **+0.07** | walk_013 +0.95, walk2_012 +0.62, walk_021 +0.34, walk_003 +0.32 |
| night (from the coarse night pictures) | +0.12 | +0.04 | **+0.09** | walk_013 +1.23, walk2_012 +0.56, walk_003 +0.47, walk_021 +0.43 |

Night route 1 alone is a little over 0.1. If the night comes out too bright, take the fill back to 1.2 first.

## Cost

- `Light_Fittings` 6,184 triangles (was 5,338) in 24 objects (was 21): 368, 338 and 140 more, each only where one sees it. No new material or texture.
- Run-time lights: none, all baked. Mixed lamps and their overlap unchanged (at most 2 of 4).
- Light probes: at most 126 more round the three lamps plus a few at weeds; 14,143 in the last evening build, budget 14,500.

## For the integrator

What changes in `iwatsuki_layout.json` (whole chain run in this tree, `VALIDATION OK`, nothing else differs, order kept):
- new: `lamp_g2_wall_rent`, `lamp_g2_park_row`, `lamp_g2_pilotis_juku` (72 -> 75 lamps);
- changed: `lamp_g2_shrine_foot` (range, strength), `lamp_sec_rail_road_R03` (`fill` 1.4).

1. Layout chain as usual. The JSON is not in the branch; until it is written `check_docs.py` says 75 against 72 lamps.
2. `nature_build.py`: a few wild plants at the rent sign and on the plaza may change (they are chosen by the lamps).
3. `light_build.py` -> `Assets/Iwatsuki/Art/World/Light_Fittings.fbx`. `light.json` and the paper picture come out the same.
4. World build of all scenes, then the bakes.

Files that are not mine, a few lines each: `Assets/Iwatsuki/Editor/IwLayout.cs` (field `fill`), `Tools/world/layout/validate_layout.py` (a `canopy` lamp may stand under the open half of a house with ground `pilotis`), `Tools/world/upgrade/check_clearance.py` (that lamp's mount is in the ceiling).

Checks run here: `validate_layout.py` OK, `check_walkable.py` PASS (0 failing places), `check_clearance.py` PASS (0 hits, 24 fittings against props), `check_docs.py` 0 FAIL with the new layout, ledger, rebuild order, secrets OK, compile OK. Not run: Unity with the new lamps, `verify_all.sh` as a whole.

## Look at after the full bake

- gr_lane_lot, walk_021: no arch; is the wall of the box house not too evenly lit? Then strength 1.1, not a shorter range.
- gr_shrine_gate and gr_shrine_steps: risers visible, the first steps still warm.
- st_junction, li_junction, walk_003, walk_004: sign readable, not glowing (else 0.9).
- gr_plaza_trees, walk2_012: one pool at the bench; the town map stays the brighter one.
- st_r122_long, evening and night: lamp and floor, near pillar black.
- li_gap, walk_013: pool on the wall; the road as before.
- Night: walk_013 and walk_003.
