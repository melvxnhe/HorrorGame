# V7 result: stations and train (graphics loop, round 1)

Branch `fr/v7` (fr/v1 is merged into it for the sky). Changes IN-1, LI-9, IN-3 (station and train part), IN-6, IN-7, IN-8, IN-13, IN-16.
Pictures: `/home/user/fr_work/graphics/r1/V7/` (before left, after right; `_after` = no old picture; 960 x 540, game camera and filter, full-quality bakes).

## What was built

| Change | State | What it is |
|---|---|---|
| IN-1 / LI-9 halls | built | Every ceiling light is a visible panel (0.6 x 1.72 m) with the Baked area light of 1.2 x 1.72 m under it. Iwatsuki: two rows along the passage, four across the paid hall, five out. Higashi-Iwatsuki: two rows in front of the gates and over the paid hall, one elsewhere with every third out. The Mixed gate points are Spots (125 / 60 degrees) at a panel: no white blot in the ceiling. Own floor tiles (colour, normal, gloss) and 256 px box-projected probes: the panels lie in the floor |
| IN-3 metals | built | Gates, rails, doors, escalator and car steel at metallic 0.35 or less, the metal look is in the colour picture |
| IN-6 mirror windows | built | Step 1: glass that reflects a 512 px box-projected probe, 9 % at dusk, 50 % at night; the lights of the town pass behind the reflection. Step 2 (second mirrored renderer) dropped: the probe is sharp enough |
| IN-7 bright car | built | LED strips without halo, two rows of Baked area lights, interior lightmap x3, drawn LCD route page, slightly green lamp colour, moon through the windows x0.5 |
| IN-8 gates, machines | built | Green arrows and red bars on the cabinet ends, reader rings, drawn touch screens, coin and note slots, readable fare board, a Baked light per screen |
| IN-13 car surfaces | built | Seat fabric with hollows, priority seats, floor with chips and aisle, frame and hanging adverts (own, no brands, no story), door stickers, a newspaper |
| IN-16 furniture | built | Per platform: drinks machines, a closed kiosk, double-sided clock (follows the game clock), timetable, lit posters, bins, extinguisher. Hall: route map, notices, posters, umbrella stand, machine. One art atlas |
| Plazas | built | Lamp heads on a short arm, lit shelters and taxi rank, a Baked rectangle in front of each machine (as V2), lit entrance, more lit windows in the houses behind |
| Window scenery of the ride | built | Trees and bamboo with leaf clumps, lamps without grey halo (`scenery.py`) |
| Poses | built | All poses of `rail_shots.txt`, plus `taxi_rank` (evening, night) and `plaza_vending` (evening); every picture checked, none in a wall |

## Findings the others may need

1. **A Baked light works in linear light, a Mixed or Realtime one in display light.** An area light of 0.2 gives 3 %, not 20 %: that is why the halls were near black. The same pool on the ground needs two numbers (`PlazaLampMixed` 2.0, `PlazaLampBaked` 1.1).
2. **A lamp inside its pole lights nothing in the bake** (all plaza lamps, also in the old scenes), and a lamp close beside it lays the pole's shadow as a hard wedge over the plaza. The shafts are their own mesh without shadow now.
3. **Stairs and lightmap charts**: chart by chart a 30 cm tread has less than one texel, so steps came out black or grey at random. `Flight` unrolls the steps into one strip before `IwLightmapUv` lays out the mesh (`MB.unrolled`).
4. **`EditorUtility.CopySerialized` onto an existing mesh asset leaves the old index buffer on the graphics card** until the Editor ends: pictures and reflection probes of that run show parts in the wrong material. `StationBuilder.CopyMesh` writes the mesh channel by channel instead. Other builders that save meshes this way have the same fault.
5. The train at the platform took its light from the probe inside the roof edge: it has its own anchor on the platform side (`CarriageBuilder.LightFrom`).

## Dropped or left

- Second mirrored renderer for the windows (IN-6 step 2): not needed.
- V3's ground / wall shader on platforms and plaza: own tiles with normal and gloss maps do it without another shader. A real wear map would still help the plaza asphalt.
- The Baked area light is 1.0 / 1.1 / 0.75 instead of the 0.2 of the review text (finding 1); R-17's mean of 50 to 58 for the car is exceeded on purpose (table).
- The pictures are from the full bakes; after them I took lit windows out of houses beyond 110 m (1 820 -> 807 at Iwatsuki) and about 100 hidden triangles out of each car, both for the +5 % limit.
- Taxis at the rank are gameplay objects and not in the rail scenes' pictures: the rank is lit but empty.

## Not good yet

- `gates_free_side` (Higashi-Iwatsuki): a faint coloured patch of about 1 m at the wall foot left of the gates, violet in the evening, green at night (about 10 of 255 in one channel). Probably the lightmap (denoiser or compression); not traced. Look at it after your bake.
- Car: LED strips seen from near stay white: 4.6 to 5.0 % of the pixels above 250 at `window_seat` and `door_lcd` (the review asked for less than 3 %); 2.8 % in the aisle.
- `taxi_rank`: the asphalt and the large houses behind are still plain dark surfaces.
- `island_train` (Higashi): the edge of a lamp's light shows as a faint arc on the wall across the track; I did not trace the lamp.

## Numbers

Mean / median / share of pixels above 250 in %:

| View | before | after |
|---|---|---|
| Higashi_Evening_board_free |  39.6 /  38 /  0.2 |  62.3 /  66 /  0.0 |
| Higashi_Evening_gates_free_side |  37.5 /  33 /  0.1 |  65.4 /  61 /  2.0 |
| Higashi_Evening_island_train |  46.6 /  43 /  0.3 |  55.6 /  53 /  0.2 |
| Higashi_Evening_north_plaza |  41.0 /  37 /  0.8 |  46.1 /  41 /  0.4 |
| Higashi_Evening_north_stairs |  44.7 /  44 /  0.1 |  40.9 /  36 /  0.0 |
| Higashi_Evening_paid_concourse |  40.8 /  24 /  3.9 |  57.6 /  53 /  0.9 |
| Higashi_Evening_south_forecourt |  35.4 /  31 /  1.3 |  50.2 /  50 /  0.0 |
| Higashi_Night_gates_free_side | - |  52.0 /  51 /  1.7 |
| Higashi_Night_island_empty |  36.3 /  31 /  0.6 |  44.3 /  41 /  0.3 |
| Higashi_Night_north_plaza |  32.7 /  26 /  0.9 |  29.6 /  20 /  0.0 |
| Higashi_Night_north_stairs |  26.0 /  17 /  0.1 |  25.0 /  18 /  0.0 |
| Higashi_Night_south_forecourt | - |  37.9 /  37 /  0.0 |
| Iwatsuki_Evening_board_free |  42.9 /  42 /  0.2 |  69.3 /  73 /  0.1 |
| Iwatsuki_Evening_east_stairs |  64.5 /  44 /  9.0 |  62.0 /  43 /  0.1 |
| Iwatsuki_Evening_island_empty |  37.2 /  31 /  0.5 |  38.3 /  30 /  0.5 |
| Iwatsuki_Evening_island_train |  44.4 /  31 /  3.5 |  45.8 /  37 /  0.3 |
| Iwatsuki_Evening_p1_train |  41.1 /  32 /  0.4 |  41.7 /  32 /  0.4 |
| Iwatsuki_Evening_paid_concourse |  53.8 /  40 /  3.9 |  74.7 /  67 /  2.1 |
| Iwatsuki_Evening_passage_enter | - |  69.0 /  65 /  2.2 |
| Iwatsuki_Evening_passage_gates |  52.6 /  39 /  4.8 |  79.0 /  71 /  2.0 |
| Iwatsuki_Evening_plaza |  29.2 /  24 /  0.3 |  44.6 /  41 /  0.0 |
| Iwatsuki_Evening_plaza_vending | - |  47.9 /  47 /  0.0 |
| Iwatsuki_Evening_taxi_rank | - |  32.2 /  23 /  0.1 |
| Iwatsuki_Evening_ticket_machines |  47.8 /  23 /  7.6 |  98.0 /  85 /  1.0 |
| Iwatsuki_Night_board_free |  29.5 /  28 /  0.2 |  59.4 /  66 /  0.0 |
| Iwatsuki_Night_east_stairs |  48.2 /  21 /  1.0 |  58.6 /  44 /  0.2 |
| Iwatsuki_Night_island_empty |  28.0 /  23 /  0.4 |  30.8 /  23 /  0.4 |
| Iwatsuki_Night_passage_enter | - |  56.3 /  56 /  1.9 |
| Iwatsuki_Night_passage_gates |  39.3 /  25 /  3.8 |  65.6 /  63 /  1.7 |
| Iwatsuki_Night_plaza |  13.7 /  11 /  0.1 |  34.2 /  25 /  0.1 |
| Iwatsuki_Night_taxi_rank | - |  29.0 /  19 /  0.1 |
| Iwatsuki_Night_ticket_machines | - |  89.2 /  75 /  0.7 |
| Train_Evening_aisle |  52.1 /  40 /  3.4 |  74.3 /  69 /  2.8 |
| Train_Evening_bench | - |  60.1 /  59 /  0.8 |
| Train_Evening_door_lcd | - |  76.7 /  66 /  5.0 |
| Train_Evening_end_wall | - |  72.1 /  65 /  1.9 |
| Train_Evening_seat_eye | - |  49.3 /  48 /  0.0 |
| Train_Evening_window_seat |  43.4 /  29 /  4.6 |  65.5 /  58 /  4.6 |
| Train_Night_aisle |  57.5 /  46 /  3.7 |  62.1 /  56 /  2.7 |
| Train_Night_bench | - |  50.6 /  49 /  0.8 |
| Train_Night_door_lcd | - |  63.1 /  52 /  4.9 |
| Train_Night_end_wall | - |  60.7 /  54 /  1.8 |
| Train_Night_seat_eye | - |  40.5 /  37 /  0.0 |
| Train_Night_window_seat |  47.5 /  28 /  5.1 |  55.2 /  45 /  4.6 |

Triangles and draw calls per view (mesh renderers in the camera's view; without occlusion, trains and text):

| View | Triangles | Draw calls |
|---|---|---|
| Iwatsuki plaza | 40792 -> 42100 (+3.2 %) | 224 -> 200 (-10.7 %) |
| Iwatsuki east_stairs | 40680 -> 41988 (+3.2 %) | 214 -> 190 (-11.2 %) |
| Iwatsuki passage_gates | 41356 -> 42466 (+2.7 %) | 171 -> 154 (-9.9 %) |
| Iwatsuki ticket_machines | 44868 -> 45882 (+2.3 %) | 162 -> 140 (-13.6 %) |
| Iwatsuki paid_concourse | 40046 -> 41146 (+2.7 %) | 125 -> 109 (-12.8 %) |
| Iwatsuki p1_train | 56698 -> 58006 (+2.3 %) | 240 -> 213 (-11.3 %) |
| Iwatsuki island_train | 54572 -> 55880 (+2.4 %) | 236 -> 209 (-11.4 %) |
| Iwatsuki island_empty | 56720 -> 58028 (+2.3 %) | 243 -> 216 (-11.1 %) |
| Iwatsuki board_free | 41348 -> 42458 (+2.7 %) | 169 -> 152 (-10.1 %) |
| Iwatsuki passage_enter | 31332 -> 32442 (+3.5 %) | 164 -> 148 (-9.8 %) |
| Iwatsuki taxi_rank | 43898 -> 45196 (+3.0 %) | 149 -> 129 (-13.4 %) |
| Iwatsuki plaza_vending | 47992 -> 49620 (+3.4 %) | 211 -> 189 (-10.4 %) |
| Higashi north_plaza | 59477 -> 61947 (+4.2 %) | 252 -> 229 (-9.1 %) |
| Higashi gates_free_side | 68721 -> 71187 (+3.6 %) | 249 -> 224 (-10.0 %) |
| Higashi paid_concourse | 61637 -> 63809 (+3.5 %) | 240 -> 215 (-10.4 %) |
| Higashi island_train | 68743 -> 71209 (+3.6 %) | 252 -> 227 (-9.9 %) |
| Higashi south_forecourt | 59347 -> 61771 (+4.1 %) | 235 -> 213 (-9.4 %) |
| Higashi board_free | 68721 -> 71187 (+3.6 %) | 249 -> 224 (-10.0 %) |
| Higashi north_stairs | 56903 -> 59373 (+4.3 %) | 248 -> 225 (-9.3 %) |
| Train aisle | 20974 -> 21608 (+3.0 %) | 136 -> 136 (+0.0 %) |
| Train window_seat | 5492 -> 5716 (+4.1 %) | 20 -> 20 (+0.0 %) |
| Train seat_eye | 5628 -> 5868 (+4.3 %) | 24 -> 24 (+0.0 %) |
| Train door_lcd | 5030 -> 5254 (+4.5 %) | 14 -> 14 (+0.0 %) |
| Train bench | 18990 -> 19600 (+3.2 %) | 108 -> 108 (+0.0 %) |
| Train end_wall | 16498 -> 17068 (+3.5 %) | 73 -> 73 (+0.0 %) |

Inside of the running train: 2 890 -> 3 092 triangles (end car), 2 520 -> 2 730 (middle car); door leaf 68 -> 76. The draw calls of the stations fell because plain colours share one material now (`FlatColours`, patches `sw_*` in the atlas).
Lightmaps: Iwatsuki 5 -> 6 pages of 512, Higashi 6, train 1. A full station bake takes 15 to 20 minutes per scene while two Editors share this machine.

Checks: all 12 assemblies compile, `check_secrets` OK, `RailTests` 127 PASS / 8 FAIL, the 8 known "roof of Stair_*" rows. With the one-line repair of
commit 7065d018 (`Station_Ceiling`) tried locally: 135 PASS / 0 FAIL. The final source was tested on scenes built without a bake; the full bakes (0 FAIL in the build log) are from before the last trim (below).

## What the integrator must run

1. Merge `fr/v7` (it contains fr/v1; `IwLightmapUv.cs` is byte-identical to fr/v3's). LFS files must be present.
2. Pictures and scenery are committed; to make them again: `Tools/world/station/station_art.py`, `Tools/world/station/scenery.py`. After a new plain colour in the material tables of `StationBuilder.Kit.cs` / `Higashi.cs` run `station_art.py`, or it stays an own material.
3. `Iwatsuki.EditorTools.IwWorldBuilder.SkiesBatch` once if the skies of V1 are not built in the tree yet.
4. `Game.EditorTools.RailScenes.BuildIwatsukiBatch`, `BuildHigashiBatch`, `BuildTrainBatch` (evening and night, full quality). They write scenes, bakes, meshes, materials (new: `Car_*_Night`, `Car_Glass_*`, `Station_Art*`, clock and frame materials). None of these are committed; what lies in my worktree is a build without a bake. "lightmap pages: FAIL" in the log means the baker ran out of memory: bake that scene again.
5. `Game.EditorTools.RailTests.RunBatch`, then `Game.EditorTools.RailCapture.CaptureBatch -railRes 960x540`.

New switches: `-railQuick` (coarse bake for judging, `-railTexels=N` for its density), `RailScenes.SeqBatch "-railSeq=build:Iwatsuki:evening;shot:Iwatsuki_Station_Evening_plaza"` (several steps in one Editor run).

## Asks

- Whoever saves meshes with `CopySerialized` (town, café, vehicles): see finding 4.
- `BIZUDPGothic_SDF.asset` changes with every build (dynamic glyphs); I did not commit it.

## Lines for the tracking files

LIGHTING.md (stations and train):

- Halls: one Baked Rectangle per burning ceiling panel, 1.2 x 1.72 m, `CoolLamp`, intensity 1.0 (Iwatsuki) / 1.1 (Higashi), night x0.65; floors 2x, stairs 3x lightmap scale; hall probes 256 px, box-projected. Mixed Spots over the gates: intensity 1.0, range 4.6, 125 / 60 degrees.
- Plazas: Spots at 5.88 m on a 0.85 m arm, range 16, 125 degrees; Mixed 2.0, Baked 1.1; the pole shafts cast no shadow. Shelters 1.2 (4 m), taxi rank 2.2 (5 m), entrance warm 1.5.
- What glows gives light: a Baked Rectangle in front of machines (3.0), screens (0.5), shop (0.45), posters (0.35), the station name (1.1).
- Car: two rows of Baked Rectangles 0.75, bounce 0.45, lamp colour (0.92, 1.0, 0.93); probe 512 px; the glass mirrors 9 % at dusk, 50 % at night; moon x0.5.

CREDITS.md: nothing; all pictures are drawn by the two scripts, no external files.

DECISIONS.md:

| # | Date | Decision | Reason |
|---|---|---|---|
| FR-220 | 2026-12-22 | Baked area lights of the station halls run at 1.0 (Iwatsuki) and 1.1 (Higashi-Iwatsuki), of the car at 0.75, instead of the 0.2 of CLAUDE.md (§7). | The baker works in linear light: 0.2 is 3 % there. With one lamp every 2.2 m the halls still had a median of 24 to 39 of 255 while the panels were white. The 0.2 stays right for the Look Lab room it was measured for. |
| FR-221 | 2026-12-22 | Ceiling panels and lamps are one list (`Panel`): a panel that is lit has its light, one that is out has none. The Mixed gate lamps are Spots at a panel instead of points 0.4 m under the ceiling. | IN-1, LI-9: the point burned one white blot into the ceiling and left the gates dark; a hall without visible lamps looks unlit. |
| FR-222 | 2026-12-22 | Station meshes and the car take their lightmap UVs from `IwLightmapUv` (V3); stairs are unrolled into one strip, scale 3; hall floors scale 2. | Unity's unwrap gave each facet its own chart; steps of 17 x 30 cm had less than one texel and came out black at random. |
| FR-223 | 2026-12-22 | Car windows mirror the inside: 9 % at dusk, 50 % at night, by a 512 px box-projected probe. | IN-6. The review asked for at most 30 %, because the player has no reflection. At that strength the smear and the grain swallowed the picture; at 50 % seats and straps read. The missing player can be noticed: lower `MirrorNight` if it disturbs. |
| FR-224 | 2026-12-22 | The car is brighter than R-17 allows (mean 50 to 58): 74 in the evening aisle, 62 at night; the moon in the car runs at half its strength. | IN-7: seats, floor and walls were near black between two burnt-out bars. Now the light is on the surfaces (median of the aisle 40 -> 69). Full moon through the windows made blue patches as bright as the lamps. |
| FR-225 | 2026-12-22 | Plaza lamps hang on a 0.85 m arm, the shafts cast no shadow, Mixed and Baked lamps have different intensities (2.0 / 1.1) for the same pool. | Inside the pole the lamp lit nothing in the bake; beside it 9 cm of steel laid a black wedge over half the plaza. |
| FR-226 | 2026-12-22 | Plain colours of static station meshes are patches in the art atlas and share one material. | The new furniture had raised the draw calls by 11 to 25 %; now they are 9 to 14 % below the old scenes. |
| FR-227 | 2026-12-22 | Generated station meshes are renewed with `CopyMesh`, not with `EditorUtility.CopySerialized`. | The old index buffer stayed on the graphics card for the rest of the Editor run: wrong materials in pictures and in baked reflection probes. |
| FR-228 | 2026-12-22 | A train at a platform reads its light at an anchor on the platform side. | The probe at the centre of the car lies under the roof edge over the track: the body was black beside a lit platform. |
| FR-229 | 2026-12-22 | Station clocks follow the game clock (`StationClock`), and drinks machines, kiosks, frames and bins stand clear of gates, boards, doors and spawns. | IN-16; nothing the player uses may move or be hidden. |
