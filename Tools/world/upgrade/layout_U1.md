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
