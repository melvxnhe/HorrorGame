# Round 8, light outside (`c8light`, rows FR-700 to FR-709)

All numbers are calculated: the lamps of the present scenes, the exported meshes and the last pictures, relit with the measured law of the baker (FR-623) and with the
run-time law for the Mixed lamps. No Unity, no bake. Where a picture is clipped or black the relit value is only a sign of the direction; there the profile of the light counts.

| Fault (judges) | Cause | Change | Proof | Row |
|---|---|---|---|---|
| `gr_willow` trunk a wedge on a black foot (6) | lower edge of the cone 3 degrees over the horizon, meets the bark at 0.46 m, hard rim of Unity's own cookie | aim 45 (55), cone 124 (104), soft cookie, strength 2.4 (2.2) | trunk at 0 / 0.5 / 1 m: 5 / 13 / 40 -> 21 / 31 / 43; flower bed 14.9 -> 15.2, p95 22.8 -> 23.3 | FR-700 |
| `gr_mound_foot` grove green without a lamp (6) | the lamp hung on the side wall round the corner, never seen | front wall of b_rrd_01, strength 1.0 (1.4); in the picture near (925, 147) | grove right half 24.9 -> 18.4, left 17.9 -> 14.8 | FR-701 |
| hard edge on the wall, `spawn_mound`, `li_lamp` | the fill of R02 is a point light, its sphere of 7.5 m ends on the wall: 0.23 -> 0.00 within 1 m | `throw`: a second Baked cone with a soft rim in place of the fill | 0.37 / 0.13 / 0.08 / 0.04 / 0 over 8 m, no step | FR-702 |
| hard rim of the nearest pools | Mixed spots at run time: Unity's cookie | cookie with the fall of the baked cones, `MixedCoreBoost` 1.8 (1.5) | road p99 76.5 -> 81.5, 101.4 -> 105.7 | FR-703 |
| `st_backdrop_row`, `spawn_crossing`: barrier and sign lost (5) | they stand just outside the cone of R04 | `throw` from R04 at them | stripes, sign and deck readable; view +0.4 / +0.5 | FR-704 |
| `li_vending` white upper wall (3) | pale house 2.4 m from the head of L04, its fill gives 295 of 255 | fill 0.35 | 295 -> 103, view -0.8 | FR-705 |
| glowing weeds (b1 in five views) | clump at (-3.2, 94) 2.7 m under the relay lamp; the lamp is in those pictures but shows only an edge | strength 1.2 (1.5), opal bowl 7.5 cm deep | weeds x 0.8 | FR-706 |
| `st_shop_doll` night, light stops hard | the post shades the right shutter; the bulb seems to hang behind the glass | bulb before the post | both shutters lit, view +1.2 | FR-707 |
| `li_plaza` night, nothing readable in front (6) | bench, bin, planter black before black | post lamp `lamp_g2_park_bench2` between bench and bin, seen at (621, 138) | view 9.2 -> 10.0 | FR-708 |
| `spawn_crossing` night, van flat orange (5) | one probe for the whole car, 3.3 m from a door lamp | at night a door lamp ends 0.6 m before the middle of a parked car (2.4 m at least); 21 of 69 doors | direct light at the middle of the car gone, near probes keep some | FR-709 |
| `st_lane_corner` night, orange wall strong (2) | door lamp | night factor 0.42 (0.5) | wall x 0.84 | FR-709 |

## Light pools with no lamp in the picture (a2, a3): all have a lamp, just outside the picture; left as they are

| View | Lamp | Where |
|---|---|---|
| `spawn_start`, `st_start`, `li_axis` | `lamp_lane_a_L00` (-2.8, 4.7, -6.2) | overhead |
| `spawn_crossing`, `st_backdrop_row` lower right | `lamp_rail_road_R04` (44.9, 7.1, 131.0) | above the picture |
| `spawn_mound`, `st_mound_wall`, `gr_rail_verge` | `lamp_rail_road_R02` (-6.5, 7.1, 83.0) | above the picture |
| `spawn_plaza` warm paving | `lamp_g2_plaza_map` (359.6, 2.2, 12.5), over the town map | 39 px left of the edge |
| `spawn_west` right wall and road | door lamp (-1.0, 1.7, 7.8) and `lamp_g2_wall_garage` (2.2, 3.1, 6.7) | right of the edge |
| `st_lane_tomare` near road | `lamp_sec_p6_cross_L01` (48.3, 4.4, 124.3) and R04; the hard edge across the road is the rim of R04, softer now (FR-703) | above the picture |
| `gr_bikes` | `lamp_g2_park_bikes` (329.8, 3.4, 14.5) | 20 px above the edge |
| `gr_junipers` | `lamp_g2_wall_garage` (2.2, 3.1, 6.7) | behind the shoulder |
| `spawn_plaza` bench light | `lamp_g2_park_benches` (351.0, 3.4, 18.4) | in the picture at (473, 182) |

Also left: the far edge of the pool in `st_lane_corner` in the evening (one judge: a soft baked cone seen at a flat angle); the grey disc in `gr_willow` (one judge: the pole clock);
the bulb at the shop ceiling in `li_shopfront` (one judge: a real bulb under the eaves of b_p2se_08, its post does not shade anything).

## Walk means

Calculated over the 41 poses: evening route 1 -0.27, route 2 +0.03, **mean of both -0.12** (23.48 -> about 23.36); night -0.25 and -0.02, **-0.13** (12.72 -> about 12.6).
The largest poses: `walk_010` -2.2, `walk_008` -1.7, `walk_011` -1.4, `walk2_010` +0.9 (evening).

## Cost

One light post more (338 triangles) and 16 on the relay lamp; two Baked cones for one Baked point; four cookies of 16 KB (`Assets/Iwatsuki/Generated/Light/LampCookie_74 / _86 / _96 / _124.asset`,
made by the builder: **commit them with their .meta**). No draw, no variant, still 7 Mixed lamps (at most 2 overlap). At most 42 probes more (budget 14,500, last count about 14,140).

## What the integrator runs, in this order

1. `/home/user/bpyvenv/bin/python Tools/world/blender/light_build.py` (needs the real font `KleeOne-Regular.ttf`): `Light_Fittings.fbx`, 26 objects. The layout JSON is committed; do not run `build_layout.py` for it
   (it would give the same lamps: `lights_r2.py` is part of it).
2. The town scenes from the builder, evening, night and day. Evening and night **need the full bake**; day has its lamps off and only gets the new post and probes.
3. Nothing else depends on these lamps. The rail scenes, the station and the café lamps are not touched.

Checks run here: `wcompile` clean, `validate_layout` OK, `check_clearance --props-only` 0 hits (709 props, 70 lamps, with the new fittings), `check_walkable` PASS, `check_docs` 0 FAIL, `check_secrets` OK.

## What to look at after the bake

`gr_willow` (foot of the trunk, no red embers in the flowers), `gr_mound_foot` (lamp at the right edge, wall round it not burnt: calculated mean 45, brightest hundredth 87), `spawn_mound` and `li_lamp` (no arch on
the retaining wall, pavement under it not black), `spawn_crossing` and `st_backdrop_row` night (barrier, sign; the van neither orange nor a hole), `li_vending` (upper wall), `li_plaza` night, `st_shop_doll` night,
night door lamps beside cars (their light on the house wall ends nearer: no new hard arch), walk means of both routes. In the build log: `MixedOverlap<=4` PASS and `0 demoted`.
If a mean is off, `MixedCoreBoost` is the lever for the seven pools near the player.

## Lines in files that are not mine

`IwLayout.cs` (field `throw`), `LIGHTING.md` 14.2 and 14.3, `WORLD.md` (layout schema). `light_build.py` and `lights_r2.py` belong to the small lamps.
