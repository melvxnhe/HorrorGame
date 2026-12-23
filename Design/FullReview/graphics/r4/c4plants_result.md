# c4plants result: plants before the big bake (critics' round 4)

Branch `fr/c4plants`. Decisions FR-555 .. FR-561. Pictures: `/home/user/fr_work/graphics/r4/c4plants/`.

**Nothing here has been seen in Unity.** The picture run waited 47 minutes for a slot and got none. `rail`, `ivy`, `aoki` and `steps` are Blender renders of the new meshes, `plaza_mock` is a calculation; the rest is numbers from the checks.

| Finding | Cause, change | Proof |
|---|---|---|
| C4F-1, C4D-6, C4C-7 weeds on the guard rail (FR-555) | The ray for the ground met the lower bar (0.42 m). `Site.ground()` skips bars, posts, nets, signs (`BARS`); a clump on the rim of a plinth is left out. | New check `Site.floating()` in the generator (weeds and verge): old rule 49 clumps in the air, new 0. `rail.jpg`: the tufts stand at the feet of the posts. |
| C4F-4 shrubs too high, before the door (FR-556) | Tops 0.1 to 0.4 m over the wall (was 0.35 to 0.85), heads of leaves of 0.9 m instead of cards of 2 m (leaf 10 to 17 cm, was 40), none within 8 m before a front door or a lit window. | Rays through the two green areas the critic named: cards before the houses 94 % -> 35 % (st_pref2_long), 93 % -> 25 % (st_lane_corner); the ray through pixel 888,240 is free again. 61 shrubs before, 32 now; highest 2.05 m (was 2.6). (260.5,-32.2): out, the next one ends 1.71 m high, under the eye. (67.3,106.2): 1.56 and 1.69 m (was 2.12). In the good views that were compared the shrubs that go or get lower stand 30 m away and more; `gr_shrine_gate`, `gr_junipers`, `spawn_start` and `spawn_west` were not compared. |
| C4A-5 ivy rags (FR-560) | Three or four sheets of 0.5 m side by side that overlap, two on the coping; 9 places in the whole town, one of them on the wall of `b_mlse_04`. | `ivy.jpg` |
| C4A-6, C4D-2 neon green (FR-558) | aoki 49/86/27 -> 60/82/35 (green : red 1.77 -> 1.36), yatsude 46/80/29 -> 57/76/32 (1.72 -> 1.34); every fifth leaf old and dark. | `aoki.jpg`; the other six cells are the same pixel for pixel |
| C4C-3 leaves across the shrine steps (FR-557) | The first 3.1 m of the steps stand before the outline of the mound, where its height is 0. The free way is measured from the treads now. | New check `way_blocked()`: old 9 cards at face height, new 0; 170 triangles less. `steps.jpg` |
| C4D-1, C4G-8 tree in the signal (FR-559) | `v_g2_p1_south` is out. `v_g2_p6_cross` 1.06 m further from the mirror, `v_g2_lane_mound_far` 0.5 m from a pole (found by the new check). | `plants_r2.crowns()` in `validate_layout.py`: old layout 4 errors, new OK |
| C4B-3 core of the plaza crowns (FR-560) | `_Inside` of IW_Tree_StreetLeafAtlas 0.35 -> 0.20 (`materials/nature.json`). All street trees. | None: a guess at the value, never rendered. Look at `walk2_012` and `walk2_015` first; if the crowns turn black, 0.27. |
| Front of the plaza (FR-561) | 71 flat pieces of leaves in two layers: along the slot drain (it runs through nearly every plaza view), on the western border, at the edge of a zelkova crown, at the notice board, one crescent before the benches at (362.5,15.5). | `plaza_mock.jpg`: the present pictures with the leaves laid in by calculation (left now, right new, 1.9 times brighter); view means -0.1 to -0.3 in the lower part. A first thin version could not be seen there. |

The bamboo at the foot of the mound is untouched.

**Cost**: nature 333,962 -> 333,328 triangles; leaves on the plaza +1,280, only there. Textures 0 MB (one picture repainted, same size). No new material, no new draw. Mesh names as before.

## What the integrator runs
1. Layout: `build_layout.py` + `cafe_layout.py` (or `plants_r2.py` alone on the committed file: replaces only `v_g2_*`). Four garden trees now. `check_walkable.py` (PASS, 0 failing stations) and `check_clearance.py --cars-only` (PASS, 75 cars) ran on the new trees; `check_ways_back.py`, the prop part of `check_clearance.py` and a full `build_layout.py` did not.
2. `nature_build.py` **after** `buildings.py` and `streets_build.py` (it reads their chunks for the ground, doors and lit windows), then `streets_edges.py` last.
3. Materials (`_Inside`), town scenes, bake. The shrubs cast baked shadow.

If the lit windows change (c4houses), another place may get or lose a shrub: that is meant.

## Files of others touched
- `Tools/world/blender/streets_edges.py` (c4ground): `FRONT`, `CRESCENT`, `plaza_front()` before `build()` and one call after `plaza(...)`. When a bench of the group at (365,17) moves, move `CRESCENT` with it: about 3 m before the bench.
- `Tools/world/layout/validate_layout.py`: one import, one check.

## What to look at after the bake
- `gr_plaza_trees`, `li_plaza`, `walk2_009` to `walk2_012`: leaves must read as dark patches on the setts, not as dirt on the picture.
- `st_pref2_long`, `st_lane_corner`: the porch lamps over the walls are free, the shrubs are the darker part.
- `walk2_012`, `walk2_015`: the dogwood beside the phone box has a dark middle and still glows at the rim.

## Seen, not changed
- `lamp_g2_park_square` (lights_r2.py, c4lamps) stands 1.65 m from the trunk of `v_street_tree_004`: nine leaf cards within 35 cm of its head. A place needs 2.5 m; the bench `pr_bench_003` stands on the other side.
