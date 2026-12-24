# P4 street things: result of graphics round 2

Branch `fr/p4` (base a5e7d960). Decisions FR-320..FR-324. Pictures: `/home/user/fr_work/graphics/r2/P4/` (left = round 1, right = this branch, same camera, with the filter).

## Built

| Change | What | Where |
|---|---|---|
| Drinks machine (FR-320) | A lit window 9 cm deep with 30 modelled bottles and cans on three shelves, price rails, header, coin panel, hatch, vents, feet; three makes (red, blue, white) with goods and lettering of their own; bins with empties. The picture keeps its colours after the evening gain (it was burnt white) | `streets_vending.py`, `street_things_textures.py` (new), atlas `Streets_Vend_Kit` |
| Poles and cables (FR-321) | Transformer drums on a frame with bushings, cut-outs and hanging leads, switch boxes, thick telephone bundle with slack loops, sleeve and wrap adverts, posters, riser pipes, earth leads, step bolts, pin insulators | `streets_poles.py` (new), atlas `Streets_PoleThings`, hooks in `streets_world.py` |
| Shader `Iwatsuki/Prop` (FR-322) | Wear, splash dirt and dust by world position from the town's noise picture, dark corners from vertex colours, chipped edges, streak of the nearest lamp. For things that stand still | `IwProp.shader`, `streets_ao.py`, `looks/props.json` |
| Small things (FR-323) | Built anew with the old collider and place: stone bollard, 止まれ sign, bicycle shelter, road-works barrier, outdoor unit, plants on the shop rack | `streets_small.py` (new) |
| Clutter at the foot of walls (FR-323) | Bottles against cats (2), bucket and broom, foam boxes, umbrella stand: 20 pieces, ids `pr_p4_001..020`, no collider, within 0.4 m of a wall | `streets_small.py`, `layout/fill_small.py` (hand-made list, no random number of the layout moves) |
| Railing along the mound (FR-324) | Caps, sockets, collars, joint sleeves; one bay is bent away from the road and its post leans | `streets_small.py` `guard_pipe` |
| Second level of detail | 7 kinds that stand in the town in numbers (barrel, shed, hose reel, crates, bin, rack) and all new pieces | `FillKit(limit)` in `streets_fill.py` |

All names and texts are invented; no phone numbers, no brands, nothing of the story. No external files.

## Numbers

| Item | Round 1 | Round 2 P4 |
|---|---|---|
| 36 fixed views, evening (`IwDrawCount`; control = the same patch with the old pieces), nothing hidden by houses | | triangles -1.3 % mean, worst +2.1 % (`st_backdrop_row`, a small view: 73k, its draws -9 %); draws -2.3 % mean, worst +0.8 % |
| The same with occlusion data | | triangles -0.4 % mean, worst +2.1 %; draws -1.4 % mean, worst +2.6 % (`li_shopfront`, 390) |
| Shadow casters within 40 m | | triangles -0.9 %, draws -0.2 % |
| Streets_Poles / _Wires / _Walls | 102.9k / 59.8k / 97.1k | 102.2k / 48.6k / 101.8k |
| Drinks machine | 298, 10 materials | 1488, 7 materials (second level 312) |
| Textures of the registries (Unity's sum) | limit 290 MB | 280.4 MB |

## P9's title picture

Eye (234.28, 1.52, -47.05), yaw 25.7: **no pole and no sign was moved, added or taken away there**; the signal masts and signs are untouched. What changed on the poles that stood there already:

| Pole | In the picture | New on it |
|---|---|---|
| `pole_pref2_R02` (248.6, -34.3), same pavement | right, behind the entries | wrap advert at 2.8 to 4.15 m, line switch box under the arms, telephone joint box, bundle to the next pole; no sleeve sign, no riser pipe |
| `pole_pref2_L02` (231.6, -36.2), café side | outside on the left | riser pipe, joint box; no advert |
| `pole_pref2_R01` (218.4, -55.4) | behind the eye | sleeve sign |

Umbrella stand `pr_p4_019` (252.0, -37.4) stands at the wall of the doll shop, near the right edge. It has no collider, so `MenuPoseFinder` finds the same pose.

## Changes in files of P2

- `streets_lib.py`: records of `IW_Vend_Front_*`, `IW_Vend_Kit`, `IW_Vend_Goods`, `IW_Pole_Things`.
- `streets_world.py`: `build_poles` calls `streets_poles.py`; step bolts with three sides; thin cables with 3-4 sides; the mound railing calls `SM.guard_pipe`.
- `streets_textures.py`: `tex_vending` removed (the three old fronts are gone).

Generated files that are changed in this tree and **not committed on purpose** (the steps below write them again): `Art/Kit/Prop_*.fbx(.meta)`, `Prop_Instances.json`, `Prop_Colliders.json`, `Generated/Kit/*.prefab`, `Materials/IW_*.mat`, `Generated/Light/*`, scenes. `Editor/ZzP4Probe.cs` is a scratch tool and stays out.

## The integrator must run

1. Merge `fr/p4`. Textures with their `.meta`, registry, looks, shader and layout are committed; FBX, prefabs, materials, scenes and `Prop_Instances.json` / `Prop_Colliders.json` are not.
2. `streets_kit.py` (all kits; writes both JSON files; five new kits and `VendingMachine_B / _C (+ _BinsR)`), then `streets_kit.py --check`.
3. `streets_world.py Streets_Poles Streets_Wires Streets_Walls`.
4. `IwMaterialBuilder.BuildBatch`, world build, game assembly, `PatchPerfBatch`, `OcclusionBatch`, `IwWorldValidate`.
5. Full bakes evening, night and day: all poles and the mound railing have new meshes.
6. `build_layout.py --small` only if the layout is written again (a full layout run calls it by itself).

## Checks

| Check | Result |
|---|---|
| `check_clearance.py --props-only`, all things, last state | PASS, 707 props + 44 lamps, 0 hits (first run: a pipe of `pole_pref2_L05` touched a pedestrian signal; pipes now go up on the other side) |
| `validate_layout.py`, `check_walkable.py`, `check_lanes.py`, `streets_kit.py --check` | PASS |
| Collider boxes old against new | the same for every old piece; the 20 new ones have none |
| Unity: compile, materials, patch of kits and three chunks, evening / night / day | 12 assemblies ok; 0 FAIL, 0 WARN, no missing material |
| `check_secrets.py` | OK before every commit |

**Bake.** The new pole and railing meshes were only seen without baked light: in the evening pictures `ba_st_start`, `ba_st_mound_wall`, `ba_li_gap` and `ba_pole_xfmr` the shafts are black where round 1
shows a lit one. That is the missing bake, not the look. Two quick bakes were started; the first was ended by the restart of the machine, the second got no free Unity slot. What is known without it: the
import packs the lightmap UVs of all 36 pole meshes without a warning (`FTF-BUILD lightmap UVs Streets_Poles`: 813 charts, 1118 of 3256 m2; round 1: 651 charts, 893 of 2848 m2, so +14 % of page).
**Look at these four views first after the full bake**, and at the title.

Not run here: full bakes, walk means, `IwWorldValidate`, the built player.

## Numbers for P1 (light)

- The lit front of the drinks machine gives about 6 % less light than before; `IW_Vend_Front_*` is still the material the light source is made from. The machine itself is far less bright in the picture (no white panel any more), so views close to one get darker by themselves.
- `IW_Vend_Kit` has a night twin (0.6), like the fronts.

## Not built, not good enough

- Bus stops, benches, boards, signals, crossing gear, the post box and the planters keep their shape; they only got the new shader (what is in `looks/props.json`). The curved mirror and the recycling cage are untouched.
- The clutter is hardly seen in dark lanes in the evening (cat bottles and the umbrella stand by a lit shop are seen). It pays off by day and near lamps.
- `IW_Small_Pet` (cat bottles, vinyl umbrellas) looked like china in the dusk; darker, with light at the edges only, since commit 69b0a932; not seen in a picture yet.
- Sleeve adverts hang at 4.6 m and are read only when lit from below; they work as an outline, not as a sign.
- The bent bay of the railing is seen by day only.

## Lines for the tracking files

- LOOK_LOG: `P4 street things, 35 evening + 8 night + 24 day pictures (patch, no full bake), 0 FAIL; look_check not run (no walk set)`.
- HANDOVER traps: `Iwatsuki/Prop` reads the noise by world position, so it must not be used for things that move (they keep `Iwatsuki/Paint`). `streets_ao.py` skips meshes that already have a "Col" layer.

