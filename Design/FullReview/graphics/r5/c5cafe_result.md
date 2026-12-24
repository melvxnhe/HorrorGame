# c5cafe result: café before the last bake (critics' round 5)

Branch `fr/c5cafe`, decisions FR-629, FR-631 .. FR-635 (FR-630 not used). Findings C5D-2, C5D-4, C5D-5, C5D-6, C5D-7.
**State**: STATE_LINE

| Point | Cause | Change | Proof |
|---|---|---|---|
| C5D-2 kitchen and staff room too bright (FR-629) | as the critic says: the two switch lamps were tuned on quick bakes, the full bake gives small white rooms a fifth more bounce | `cafe_place.py`: `mixed_2` 1.25 -> 1.05, `mixed_3` 1.1 -> 0.92, each also for the wall switch of the closed café | by proportion: `in_kitchen` 87 -> 73 of 255 (wanted 74), `in_staff` 53.5 -> 45 (45); kitchen through the hatch in `in_siphon` 200 -> about 168. The open night café has no change of its own: its shares (`LATE_WHITE`) are factors of the same lamps and were set on the same quick bakes, so the cut corrects them by the same fifth. **Not baked.** |
| C5D-4 rice sack (FR-631) | confirmed: 60 facets, each a chart of one texel (0.61 x 0.75) | one strip per side, 4 x 5 texels. The same search over the whole café found four more places: printed bands of three noodle cups, the jacket on the sofa; same repair | new stop in `cafe_build.py` (`cafe_lightmap.patchwork`): old content 6 places, now 0 |
| C5D-5 floating lids (FR-632) | confirmed | hoppers full (gap under the lid 8 cm -> 2 cm); jars 12.4 / 13.6 / 14.8 cm full instead of 9 / 13.5 / 18, all below the shoulder of the glass; their beans have a top (one looked into an open tube) | Blender pictures before / after |
| C5D-6 clocks (FR-633, FR-634) | (a) confirmed, but the kitchen clock had a case: it was hidden behind its card. (b) confirmed. The picture is shared by **four** clocks: bar, guest room (over the booths), kitchen, staff room; the last one was mirrored too | all four: one function `cafe_shapes.wall_clock` (rim, recessed round face, pin, 24 sides), numerals 1 to 12 and a minute track, hands out of the picture; three stood 1 cm before their wall and now touch it. `cafe.json` "clocks" gives the places, the new `GameAssembler.CafeClocks.cs` builds two thin bars per clock, one component turns all of them when the game's minute changes. **No new component**: `Game.StationClock` of the stations does exactly this and is used. Captures: the hook that sets the light switches sets the clocks too (18:40 / 10:00 / 22:30, open night café 20:30) | `cafe_faces.py` new part: 4 clocks, round, right way round, nothing beyond the case, wall behind. TEST_LINE |
| C5D-7 menu boards (FR-635) | confirmed | bold letters: coffee 24 -> 38 px (28 -> 45 mm), the others 42 to 46 px (before 40, thin); title 56 px; rows reach down to the frame; more air on the boards with few rows. Words and prices are the same lists as before | BOARD_LINE |

**Cost**: café chunks 71.2k -> 71.9k triangles, hands 96 more. Eight small draws (two per clock), at most four in one view; the hands end at 24 m in the front, 6.8 m in the kitchen, 5.6 m in the staff room and cast no shadow. Textures 0 MB (three pictures changed, same size). Lightmap 763k -> 761k texels.
**Unchanged**: 36 interactables, 57 props, 91 lights, 210 light probes, collision (`cafe_clearance.py` OK). IDS_LINE

## What the integrator runs
1. `Tools/world/cafe/cafe_build.py --skip-textures` (about 30 s, all checks inside). The three pictures (`Cafe_Menu` colour and emission, `Cafe_Paper`) and `cafe.json` are committed; after a merge with other café changes let it write `cafe.json` again. No new FBX, no change in the materials registry (`IwMaterialBuilder` is not needed for this branch).
2. Town scenes as usual, then `GameAssembler.AssembleAllBatch`: look for `cafe: the wall clocks have hands and show the game's time (C5D-6): PASS`. It will WARN `baked light changed` for `Light_mixed_2` / `Light_mixed_3` until the bake.
3. Full bakes (evening, night, day). The lightmap pages of six café objects changed, so **the café looks wrong between step 2 and the bake**.
4. `python3 Tools/world/restore_cafe_ids.py --check`, `GameplayTests.RunBatch`, `GameplayTests.RunPlayBatch` (two new rows in the night town).

## What to look at after the full bake
- `in_kitchen` near 74, `in_staff` near 45 of 255, evening and open night café (`-cafeState open`). Off by more than 8: change the two numbers in `cafe_place.py` in proportion; for the night only, `LATE_WHITE`.
- `in_siphon`: the hatch no longer the first thing one sees. `in_kitchen`: sack smooth, clock round at 18:40. `in_queue`: clock over the bar shelf, coffee board readable, hoppers. `in_sofa`: jacket on the arm.
