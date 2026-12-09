# Layout, U1 round 2: parked-car clearance (owner: layout)

Answers REVIEW_U1_1 "Integration" 1-3 (cars through buildings / yard walls, trees and pots through cars, works vans astride the
Pref Rd 2 kerb) and nature 3 (layout side). Layout `meta.version` 3 -> **4** ("U1 r2 car clearance"). Every id is kept; only
10 car props and 14 plants moved; everything else in `iwatsuki_layout.json` is byte-for-byte the same as v3 (checked by a
JSON diff of all lists). Validator: `VALIDATION OK`.

## The checker: `Tools/world/upgrade/check_clearance.py`

```
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py              # all 60 cars, table, exit 1 on any hit (~10 s)
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --suggest    # + the smallest clearing nudge per failing car
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --ids pr_minivan_012 --verbose --grid
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --as-piece pr_minivan_007=Prop_Car_Hatch   # what-if piece
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --json /tmp/clearance.json
```

It assembles the cars like `IwWorldBuilder.Kit` / `preview.py`: piece = `Prop_Instances.json` `fbx` (else `<kit>.fbx`), position =
layout pos, yaw = facing (Blender rot z = 180 - facing, front = -Y), base = the ground snap at the footprint centre (highest upward
collider surface within -0.15 / +0.25 m). The body box is measured from the piece FBX: length of the body, width **without the
door mirrors** (vertices 0.3-0.9 m high; the `Prop_Colliders.json` car boxes include the unfolded mirrors, REVIEW NIT 8), height
0.3-1.2 m above the base. Tyre contact patches are found in the FBX (lowest vertices per corner). Hit kinds:

| kind | test |
|---|---|
| mesh | building meshes `b_*` (incl. `*_detail`), `Streets_Walls`, `Streets_Poles` triangles clipped to the body box (3 cm samples); `depth` = shrink per side to clear (the reviewer's measure) and the nudge front / rear / left / right that clears it |
| prop | another kit prop's `Prop_Colliders.json` box (lock plates and other parts under 0.3 m never count) or another car's body box |
| veg | a layout plant (not weeds / grass patches) whose trunk / pot lies inside the car rectangle + 0.3 m |
| kerb | the ground under the four tyre patches (3 x 3 probes within 0.08 m, highest) and the base differ by more than 0.05 m: a kerb or pad edge under some wheels |
| step | ground higher than base + 0.22 m anywhere under the body (porch steps, plinths, a pavement under the car) |

`--suggest` samples the obstacles into a 5 cm occupancy raster and the ground into a 5 cm height raster around the car and searches
the nudge grid (0.05 m steps, along the car axis +-1.2 m, sideways +-1.0 m, cost |along| + 1.5 |side|) for the cheapest offset with
no mesh / prop / kerb / step hit that does not push a yard car further into a road carriageway. The carriageway itself is not a
reported hit: the layout polylines are chamfered at bends where the built lanes are not (it flagged `pr_keicar_032`, which is fine).

## Findings before the fix (layout v3)

Against the round-1 FBX (13:00): 59 hits on 30 cars, the reviewer's list plus a car standing on a car (`pr_keicar_004` /
`pr_minivan_006`, 0.8-0.9 m) and porch steps / pad edges under many kei cars. Against the buildings round-2 FBX (14:17, yards and
pads now built around the layout cars), most step / kerb hits were gone: **32 hits on 23 cars**:

- house body (incl. detail): `pr_minivan_007` 0.25, `008` 0.30, `009` 0.27, `010` 0.33, `011` 0.63, `012` 0.49, `013` 0.07 m
  (0.34 m as a 4.7 m minivan);
- car on car: `pr_keicar_004` / `pr_minivan_006` (the filler put a minivan on the pinned boxhouse kei car, W§3.5);
- plants: pines `v_pine_niwaki_003 / 004 / 005` in `pr_keicar_019 / 020 / 021`; pots `v_potted_003, 022, 024, 031, 032, 035, 042,
  044, 045, 075, 076`;
- kerb: works vans `pr_minivan_015 / 016` with two wheels on the 0.15 m Pref Rd 2 pavement.

## What moved (all in `build_layout.py`, one post-pass `fix_car_clearance()` after every prop exists, no rng)

| item | move | why |
|---|---|---|
| `pr_minivan_007` | 0.30 m towards its rear (Route 122) | rear in `b_r122n_03` front wall / downpipe |
| `pr_minivan_008` | 0.35 m rear | `b_r122n_13` front wall |
| `pr_minivan_009` | 0.35 m rear | `b_rrd_04` front wall |
| `pr_minivan_010` | 0.35 m front | `b_mlse_08` front wall |
| `pr_minivan_011` | 0.65 m front | 0.63 m into `b_p1sl_03` (house + meter box) |
| `pr_minivan_012` | 0.55 m front | into `b_lar_05` (REVIEW: pier through the bonnet) |
| `pr_minivan_013` | 0.50 m rear | `b_southl_03`; 0.10 clears the hatch it is today, 0.50 the 4.7 m minivan |
| `pr_minivan_006` | relocated 177 m to coin-parking bay `pr_lockplate_007` (lot_r122s_11), facing the street | it stood on the pinned `pr_keicar_004`; the boxhouse forecourt holds only its two pinned kei cars; the four coin parks had no car at all |
| `pr_minivan_015`, `016` | 1.36 m into the lane: side 0.6 m off the kerb | `build_roadworks`: offset = -min(0.4 x site half width, road width / 2 - 0.6 - 0.91); Pref Rd 2 is 7.5 m wide, -3.6 put the van astride the kerb at -3.75. `pr_minivan_014` (Route 122 W) is unchanged |
| 3 pines | 1.33-1.34 m sideways across the yard | trunk now >= 0.3 + 0.5 x crown radius (0.95 m) from the car envelope, so the niwaki pads stay out of the car |
| 11 pots | 0.15-1.16 m (median 0.53) | pot >= 0.4 m from the car envelope |

The nudges (`CAR_NUDGE`) are along each car's own axis, the smallest `--suggest` found against the U1 FBX with the widest / longest
piece of the kit (`Prop_Minivan_2`, 1.82 x 4.72 m). Plants are moved generically: every plant (not weeds / grass) inside a car
envelope (`CAR_ENVELOPE`: kei 1.52 x 3.42, minivan 1.82 x 4.72) + its clearance goes to the nearest place sideways (or along the car)
that is not in a building (+0.25 m), on a carriageway (+0.2 m) or in another car's zone. Moved items carry `u1r2_nudge`,
`u1r2_relocated` or `u1r2_moved_from` fields (extra fields, WORLD.md allows them).

## Result (layout v4, `streets_build.py --notex` re-run, 2026-12-09 ~14:40)

```
check_clearance.py                                   60 cars checked, 0 hits on 0 cars  PASS
--as-piece 006-016=Prop_Car_Hatch                    0 hits  PASS    (the vehicles owner's planned 3.95 m hatch for 007-010)
--as-piece 006-016=Prop_Minivan_2                    0 hits  PASS    (4.7 m minivan everywhere)
```

Before / after renders (same camera, day-like sun, Cycles 12 samples, `Tools/world/layout/clearance_closeups.py`):
`Captures/world/upgrade/layout_minivan012_yard_r2.png`, `layout_minivan007_wall_r2.png`, `layout_keicar019_pine_r2.png`,
`layout_minivan015_kerb_r2.png`. The minivan 012 / 007 moves are small and their clashes sit at the far (house) end, so those two
pairs look alike from the lane; the pine and the kerb pairs show the fix directly.

## Notes for the lead

- Order: `build_layout.py` -> `streets_build.py --notex` (Prop_Instances) -> buildings (their round 2 builds pads / yard openings
  around the layout cars, so they must be rebuilt from v4) -> nature (weeds skip car rectangles) -> `check_clearance.py`. The
  0-hit result above is against the buildings FBX of 14:17, built from the v3 car positions; the moves are along each car's axis,
  so the yard openings still fit, but re-run the checker after the full rebuild.
- Suggest adding `check_clearance.py` to the world verification (it exits 1 on any hit, ~10 s); it is the "(b) clearance check"
  of REVIEW Integration 1, kept outside `streets_build.py` because it needs the buildings FBX too.
- Not done here: no per-instance offset in `Prop_Instances.json` (not needed); the coin parks other than lot_r122s_11 stay empty.

---------------------------------------------------------------------------------------------------------------------------

# Round 3: every prop clear of buildings, eaves and walls (REVIEW_U1_2 Layout 1 MUST, 2 SHOULD)

Layout `meta.version` 4 -> **5** ("U1 r3 prop clearance"). Every id, kit and variant is kept; 62 props moved (field
`u1r3_nudge = [front, left, yaw]`), and the vending-machine / AC emitters follow their props. Cars, plants and every other list
are unchanged from v4. Validator: `VALIDATION OK`.

## The checker now covers every prop (`Tools/world/upgrade/check_clearance.py`)

```
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py                 # 60 cars + 244 props + 36 lamps, exit 1 on any hit (~25 s)
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --props-only --suggest [--prop-reach 2.5 --prop-side 2.0]
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --cars-only     # the round-2 car check alone
/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py --ids pr_bicycle_030,pr_curvemirror_010
```

The car part is unchanged. New, for every non-car kit prop (all but `Prop_LockPlate` in the ground and `Prop_AddressPlate`, which
sits on a wall on purpose), placed like `IwWorldBuilder.Kit` (Prop_Instances fbx, facing, ground snap), against the building meshes
`b_*` (walls, **eaves, door canopies, porch steps, yard walls, gate piers and every `*_detail`**), `Streets_Walls`, `Streets_Poles`,
from 0.06 m above the prop base up (standing on the ground or a yard pad is not a hit):

| kind | test |
|---|---|
| mesh | the prop's **LOD0 mesh**, triangle-triangle overlap (BVH). Depth = the smallest move (0.02 / 0.05 / 0.1 / 0.2 / 0.35 / 0.5 m in 8 plan directions or up) after which it is clear. <= 0.02 m is a touch (a leaning bicycle's tyre on the wall, allowed), more is a pass-through, also for thin obstacles (gate leaf, fence) where a depth along the face normal would stay small; 9.99 = not clear within 0.5 m. Thin / overhead props (curve mirrors, signal arms, ped signals, signs) are tested with their full mesh, so a mirror head in a canopy or a pole in an eave counts. |
| box | the prop's `Prop_Colliders.json` box (via Prop_Instances), clipped against the same triangles, depth as for cars (> 0.01 m). |
| lamp | each street lamp's part of `Streets_Lamps` (grouped per layout lamp) against the buildings only (its pole is its mount). |

`--suggest` searches per failing prop the cheapest nudge on a 5 cm grid (towards its front / left, cost |front| + |left|, x2
sideways for bicycles so they slide along the wall they lean on) plus yaw steps (±8 / 15 / 25 deg; ±90 / 180 only for props whose
orientation does not matter: bicycle, gas cylinder, water heater, AC unit, garbage net, cone, posts; none for shelters, vending
machines, boards), with a 2.5 cm surface-voxel prefilter and then the exact BVH test. A candidate must clear the mesh **with 2 cm
to spare** (the same move 2 cm shorter must be clear too, so a wall prop ends 2-5 cm off the face), clear the collider box, stay
on the ground it belongs on (the lowest ground under its footprint ± 0.06 m: a bicycle standing on a porch step belongs on the
yard), not cross a wall on the way (bicycles: a ray at 0.7 m from the old to the new place), stay out of other props' / cars'
boxes and plants, and a yard prop must not reach further into a carriageway. It prints `PROP_NUDGE` lines for build_layout.py.

## Findings before the fix (layout v4 against the round-2 FBX)

**130 hits on 61 props** (58 mesh, 72 box; lamps 0): 30 bicycles (24 house bicycles: the reviewer's list, the rear half or the
whole rear wheel inside the yard-wall side return, 9 of them also standing on the porch step; 5 rack bicycles at
`b_origin_white_office` with the handlebars 0.1-0.5 m in its wall, `pr_bicycle_005` also through a pole; `pr_bicycle_017` box only),
`pr_curvemirror_010` (right head through the `b_lar_07` door canopy, 0.5 m) and 006 / 011, `pr_trafficsignalarm_004` (pole in the
`b_r122wl_00` eave corner) and 005 (into `b_r122n_16`), 3 ped signals (2 inside a utility pole), garbage nets 004 / 005 (0.35 m in
the house walls), gas cylinders 001 / 003 / 004 (a 1.14 m pair across a 0.5-1 m house gap: through both walls), water heaters
001-004, AC units 001 / 002 / 005 / 006, bicycle shelters 001 / 002 (a 1.96 m deep shelter in a 0.8-1.0 m apartment yard: about 1 m
in the building), vending machines 001 / 002 (0.2 m in the store front) and 007 (0.29 m in the house beside the recess), notice
board 001, orange post 004, chain barrier 001, roadworks barrier 017, stop sign 001.

## What moved (`build_layout.py`: `PROP_NUDGE` table + `fix_prop_clearance()`, after `fix_car_clearance()`, no rng)

| props | move (prop frame) | why |
|---|---|---|
| 11 house bicycles (012, 016, 017, 019, 021, 022, 024, 028, 031, 037, 038) | 0.50-0.70 m along their own axis, away from the side return | still leaning along the house front, rear wheel now clear of the yard wall |
| 9 house bicycles (009, 013, 018, 023, 025, 026, 030, 032, 035) | 0.5 along + 0.70-0.75 towards the lane | they stood on the porch steps beside the side return: now on the yard in front of the steps |
| 033, 036, 029, 034 | 0.25-0.35 towards the lane (033 / 036 also 0.5 along) | porch step / meter box |
| 039 | 2.25 m along | the door side of that yard is full (steps, meter box) |
| rack bicycles 001-004 / 005 | 0.15 m back from the office wall; 005 also 0.30 m and turned 25 deg | handlebars in the wall, 005 in a pole |
| `pr_curvemirror_010` | 0.30 m forward, 0.15 m right | mirror head out of the `b_lar_07` door canopy (006 / 011: 0.15-0.2 m) |
| `pr_trafficsignalarm_004` / 005 | 0.35 / 0.65 m sideways | pole out of the eave corner / house |
| gas cylinders 001 / 003 / 004, water heater 003 | turned 90 deg, 0.15-0.35 m | they now stand along the side wall of the gap, 2-5 cm off it |
| water heaters 002 / 004, AC units, garbage nets 004 / 005 | 0.05-0.35 m off the wall | 2-5 cm gap to the face |
| water heater 001 | 1.15 m along its gap | the gap is too narrow for it where it stood |
| bicycle shelters 001 / 002 | 2.0 m along the frontage / 1.5 m out of the house front | the apartment yards are 0.8-1.0 m deep, the shelter 1.96 m |
| vending machines 001 / 002; 006 + 007 | 0.2 m out of the store wall; the recess pair 0.3 m along the recess together | |
| ped signals 007 / 010 / 016, sign 001, notice board 001, orange post 004, chain / roadworks barrier | 0.15-0.4 m | out of a utility pole / wall |

## Result (layout v5; rebuilt `buildings.py --no-tex` -> `streets_build.py --notex` -> `nature_build.py`, 2026-12-09 ~16:55)

```
check_clearance.py     60 cars checked, 0 hits on 0 cars; 244 props + 36 lamps checked, 0 hits on 0 props   PASS (25 s)
```

Before / after renders (same camera, eye height 1.6 m, day-like sun, Cycles 12 samples, `clearance_closeups.py --round r3
--before <v4 layout>`): `Captures/world/upgrade/layout_bicycle031_yardwall_r3.png`, `layout_bicycle012_yardwall_r3.png` (the
reviewer's two: rear wheel out of the side return), `layout_bicycle030_porch_r3.png` (off the porch step, behind the gate),
`layout_curvemirror010_canopy_r3.png`, `layout_signalarm004_eave_r3.png`, `layout_waterheater002_wall_r3.png`.

## Notes for the lead

- The buildings depend only on the cars and poles of the layout (`buildings.py` CTX.cars / CTX.poles), so these prop moves do not
  change the building geometry; the nudges were measured against the round-2 FBX and re-checked after the full rebuild above. If
  the buildings owner changes yards, porch steps or eaves again, re-run `check_clearance.py`; a new hit is fixed by adding a
  `PROP_NUDGE` line from `--suggest`.
- Judgement calls worth a look: the two bicycle shelters now stand partly on the pavement in front of their apartments (there is
  no 2 m yard for them); `pr_bicycle_005` (end of the station rack) is turned 25 deg; the 9 porch-step bicycles now stand in front
  of the steps, between the steps and the yard wall.
- Suggest adding `check_clearance.py` (no arguments, ~25 s, exit 1 on any hit) to the world verification.
