# c8day: day faults of the blind judges (FR-730 to FR-736)

Nothing here was seen in the game: no Unity in this round. Numbers marked "calculated" come from the scripts of this round, not from a capture.

| Fault (judges) | Cause | Change | Proof | Needs |
|---|---|---|---|---|
| `spawn_mound`: pale patch with a cut-out edge (3 of 3 by day; the evening's "hard edge of the lamp light on the wall" lies on the same patch) | The mark is drawn in the transparent queue, which gets no run-time shadow in the Built-in pipeline: it stands in full sun in the shade of the trees. Plus flat art, lighter than the wall (168, wall 148) | FR-731 queue 2500, for the baker 3000 as before; FR-730 new repair cells | `g4` picture: patch 109/108/102, wall in the sun 108/107/102, wall round the patch 50 to 77. Ray test: the pixel is `Nature_Mound_detail [IW_Bldg_WallMarks]` 6 mm before the wall | code + materials |
| `st_lane_corner`: beige blotch (3 of 3) | `patch_pale` on `b_u2_c_034` (white panel wall): one flat tone, one outline | FR-730: coat broken off, with depth, thin ring, cracks, runs | drawn on the wall picture at 128 and at 38 texels per metre, before and after | material |
| `gr_plaza_trees`, `spawn_plaza`: litter like a stippled sticker (3) | leaves of one size at equal distances over bright paving; from 5 m one to three pixels each | FR-732 | cells scaled down with alpha test to the size on the screen | material |
| `li_axis`, `st_start`, `spawn_start`, `spawn_west` halo, `spawn_plaza`, `spawn_crossing` burnt out (3 each) | clouds up to 2 x white near the sun feed the bloom (which is fixed, report 4.1) | FR-733 | calculated, with an approximation of the bloom: white share of the sky 22 -> 1 %, 13 -> 0.5 %, 3.5 -> 0.3 % | sky files; mirrored sky and reflection probes of the day come with its bake |
| `gr_lane_lot`: weeds too yellow (3 by day, 2 in the evening) | pale yellow heads (goldenrod) under a warm sun and a yellow light through the leaf | FR-734 | mean of the brightest twentieth of the cell 142/147/101 -> 101/123/89 | material |
| `in_window`: counter burnt out (3) | sun + three counter lamps at 0.6 on light oak | FR-735 lamps 0.2 by day | share of the lamps not measured: the counter may still touch white in one spot | `cafe_place.py`, bake of the day |
| C7K-2 spill, C7K-3 green curtain | as the day critic wrote | FR-736, FR-734 | wear map: only the spill (97 texels) and two places that follow the lanes file, see below | materials |

## Looked at and left

- `spawn_origin`, wall lamp with a loose shadow (1 judge): right. The shade hangs on its arm 0.9 m before the wall, the sun stands 42 degrees high and comes from the side: the shadow falls about 1.4 m below and 1.2 m beside it, over the edge of the shutter.
- `spawn_crossing`, signal lost against the houses (2 of 3): the view looks 5 degrees beside the sun, so posts and signal are seen from their shaded side before houses in the shade. True, and a brighter signal would be wrong there. The calmer sky takes glare from the picture; look again after the bake.
- `spawn_plaza`, dark band across the paving (1): shadow of a pole.
- `gr_lane_lot`, blue specks in the leaves (1): sky between leaves, smeared by the fixed filter.

## Light it moves

Evening and night: no lamp, no bake value. Marks on walls now lie in the shade the wall has; litter and weeds a little darker or greener. Estimate for the walk means: under 0.03 of 255 each. Triangles, textures: same number, same sizes. Draw calls: same.

## For the integrator

1. Outputs are committed: `Bldg_WallMarks_Color.png`, `TownGround_EdgeAtlas_Color.png`, `Nature_GardenAtlas_Color.png`, `Town_WearMap.png`, `iw_day_sky.exr`, `iw_day_refl.exr`. No mesh generator has to run for them.
2. `cafe_place.py` (file of c8cafe, one line at the end of `lights()`): `cafe.json` is NOT written here, so that it does not clash with c8cafe. Run the café step of the data stage after the merge; then `window_1..3` have `"day": {"intensity": 0.16}`.
3. `Town_WearMap.png` was made with the lanes file of the branch (`iwatsuki_lanes.json`). The main tree has a newer, uncommitted lanes file and wear map: run `town_wear.py` again after the merge (it is a step of `rebuild_all.sh`), else the wheel tracks near the start point (x -20 to 2, z -6 to 11) follow the older lanes.
4. Lines in files of others: `IwWorldSecondLight.cs` (two lines around `Lightmapping.Bake`), `RailScenes.cs` (the same), `cafe_place.py` (one).
5. Run the material builder (`IwMaterialBuilder.Build`) before the bake: it writes the queue. The day scene needs its bake for the reflection probes and the counter; evening and night need none for this package.

## Look at after the bake

- `spawn_mound` by day and in the evening: the patch must have the shade of the wall round it. If it is still pale, look at the queue of `IW_Bldg_WallMarks` (must be 2500 after the bake) before anything else.
- Any wall mark with a dark or missing rectangle: would mean the queue did not go back.
- `spawn_crossing`, `spawn_plaza`: clouds with shape, sky still brighter than the road.
- `in_window`: counter under white.
- `gr_plaza_trees`: heap of leaves with a dark core.
