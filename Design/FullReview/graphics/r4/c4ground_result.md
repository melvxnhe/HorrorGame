# c4ground: paving, holes in the ground, hydrant lids, front of the plaza (FR-570 to FR-575)

| Finding | Cause | Change | Proof |
|---|---|---|---|
| C4A-W1 = C4D-W1 = C4F-5: Prefectural Road 2 is one brown field | FR-496 left a difference in hue between the stones; under warm lamps hue is gone, the smear to the right takes the edges within a row, and the joints were 5 mm wide and nearly as light as the stone | `town_road.blocks`: line round each stone (dirt 5 mm, shaded bevel 7 mm), red redder and 25 % darker, grey in three batches, same mean colour; `IwImportRules.CalmMips`: small mip levels keep 0.93 / 0.64 / 0.52 / 0.45 of their contrast, trilinear instead of bilinear | Town through the game camera, six variants (below); walk of 1.5 m/s simulated with 16 x anisotropy and the numpy port of the filter |
| C4D-9, C4G-6: black teeth and wedges beside houses | as found, and more: 1040 m2 of the base plate stood open in about 5000 places | `streets_edges.open_plate`: cells of 6 cm instead of 12.5, every tile with one open cell, and inside a house's plan what a flood fill from outside reaches between the finished walls | `streets_edges.py --check`: 1043 m2 in 5079 places before, 0.00 m2 now; the five measured points of the critics are covered |
| C4D-8: blank hydrant lid | letters 0.31, ground 0.37 | larger letters, studs and rim in bare dark iron (0.14), more yellow left (0.42) | `town_road.py --check` fails on the old picture; Unity picture st_lane_tomare |
| Empty front of the plaza | nothing lay there, the setts repeat after 3.6 m | `town_wear.plaza_wear` (clusters of worn / exchanged setts, four places laid again, spills, wheel marks, all in `Town_WearMap`), and a second group bench + planter + bin (`fill_small.PLAZA`, ids pr_p4_plaza_4 to _6) at (338.6, 0.6). The first group stays: gr_plaza_trees lives from it | Unity pictures walk2_010 and gr_plaza_trees; `check_walkable.py` PASS, no other id moves |

**Which paving.** The critics' values were rendered in the town beside mine. Red alone darker (C4A-W1, C4D-W1): still a brown field, only faint patches near by. C4F-5: joints come back a little. What reads as blocks is the dark line between the rows. That line would flicker further off, therefore the calmed mip levels. Contrast of the pavement / change from frame to frame of a walk, in % of the local brightness:

| distance | 540 lines: round 1 | before FR-496 | FR-496 | now | 1080 lines: round 1 | before FR-496 | FR-496 | now |
|---|---|---|---|---|---|---|---|---|
| 4-6 m | 15.3 / 8.0 | 12.1 / 6.0 | 7.6 / 4.6 | 11.6 / 7.9 | 18.5 / 11.7 | 14.6 / 8.7 | 10.5 / 7.9 | 19.0 / 14.9 |
| 6-8 m | 12.1 / 4.3 | 9.3 / 3.3 | 5.4 / 2.2 | 6.3 / 2.8 | 15.3 / 7.9 | 12.3 / 6.0 | 7.9 / 4.5 | 13.2 / 8.5 |
| 8-10 m | 9.1 / 2.8 | 6.7 / 2.0 | 3.8 / 1.4 | 3.8 / 1.6 | 12.8 / 4.8 | 10.3 / 4.1 | 6.2 / 2.7 | 9.1 / 4.4 |
| 10-14 m | 6.5 / 1.3 | 5.2 / 1.1 | 3.4 / 0.8 | 3.2 / 0.8 | 10.1 / 3.3 | 7.8 / 2.4 | 4.6 / 1.7 | 5.6 / 2.4 |
| 14-20 m | 4.8 / 0.8 | 4.1 / 0.6 | 3.5 / 0.3 | 3.4 / 0.3 | 7.7 / 1.5 | 5.8 / 1.4 | 3.6 / 0.9 | 3.6 / 1.1 |

The table is simulated with trilinear sampling. The town's textures are bilinear, and there the first Unity picture by day showed what the numbers could not: the blocks stopped at one hard line about 6 m ahead. This paving is therefore trilinear now (colour and normal). Measured in li_pref2 by day, contrast between y = 372 and 378: 6.9 to 11.4 before; now 7.8 to 9.8, reaching 12.2 only 36 rows further down. So the hard line is a soft passage; it is still there if one looks for it by day. The other town textures are still bilinear and have the same switch, weaker.

**Confirmed in Unity** (game camera and filter, 960 x 540, final textures through the real import): evening st_pref2_long, li_lantern, li_shopfront, walk2_009, _010, _012, gr_plaza_trees; night li_lantern, li_plaza, st_pref2_long; day li_pref2, gr_plaza_trees. Trilinear only on li_pref2 (day), st_pref2_long and li_lantern (evening); mean brightness of the two evening views unchanged (20.59 / 20.58 and 30.45 / 30.45). The new ground strips and the bench group's light were **not** seen baked: the strips are checked by geometry only, the group stood in the pictures as a placed kit.

**Open observation, not from this work, cause not found**: li_pref2 by day came out 11 % brighter as the first scene of an Editor run than as the third (after evening and night); unchanged road +22 % and block wall +31 %, sky and far houses equal. Take day pictures in a run of their own when brightness is compared.

Near by the change is the pattern itself passing the eye, not flicker. Honest limit: past about 14 m one sees tone, no single stones (a row is one pixel high there at 1080 lines).

**Cost.** Ground strips 9474 instead of 8326 triangles, 25 instead of 28 objects; their lightmap area 9470 instead of 6000 m2 at 2 to 2.5 texels per metre (about 20 000 texels more in the whole town). Bench group: three props of the kit. Textures: same sizes, 0 MB more.

**For the integrator, in this order**
1. Layout: `build_layout.py` (or `--small`) brings pr_p4_plaza_4 to _6.
2. Textures: `town_wear.py` after the layout (my committed `Town_WearMap.png` was made with the old layout; `town_ground_mask.png` does not change). `town_road.py` is committed, no need to run it.
3. Meshes: `streets_edges.py` last, after buildings, streets and nature (it now reads the walls of the finished houses, 40 s), then `streets_edges.py --check`: 0.00 m2.
4. Unity: the first start imports **all** textures once more (about 1040 files, 2 minutes), because `IwImportRules` now has an `OnPostprocessTexture`. World, bake.

Files of others touched: `town_wear.py` (one new function and its call), `IwImportRules.cs` (one table, one method), `verify_all.sh` (two steps), `rebuild_all.sh` (one step). c4plants works on `streets_edges.PLAZA` (leaves), I did not touch that part.

**Look at after the full bake**: st_pref2_long, li_lantern, li_shopfront (blocks near by, calm behind); st_lane_dark, st_r122_long, st_shop_doll, st_lane_corner by day (no black teeth: the new tiles under balconies have light of their own only after the bake); li_plaza by night and walk2_010 (group dark before the hall), gr_plaza_trees (spill and leaves together not too much).
