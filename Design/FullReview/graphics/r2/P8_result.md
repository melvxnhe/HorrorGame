# P8 result: stations and train, outside and inside (graphics loop, round 2)

Branch `fr/p8`. Decisions FR-360..FR-367. Pictures: `/home/user/fr_work/graphics/r2/P8/` (`before/` = round 1, `after/`, 960 x 540, game camera and filter; the names are those of `Tools/world/station/shots.json`).
All pictures of `after/` were made with the quick bake (2 texels per metre, few samples): the soft black patches on the walls at the bottom of `Iwatsuki_Station_Night_n_bench` and `n_kiosk` probably come from that; no full bake was made here, so look at these two views after yours.

## Built

| Part | What it is | Decision |
|---|---|---|
| Platform edge and track bed | Track bed, sleepers, rust and oil are one drawn picture with a normal map (`T_Track`); real sleeper tops only within 6 m of the platforms. Coping, white line, studs, yellow blocks with 25 dots and the inner bar are one picture (`T_Edge`). Under the slab the dark hollow between the piers with cables (`T_PlatFace`) | FR-360 |
| Canopies | Folded sheet from below (`T_Canopy`), round columns, beams, speakers, cameras; tube fittings in two rows over the island, one over platform 1, tubes of different age. At night every second group is off: pools of light with the dark between them | FR-361 |
| Benches, gates, machines | Four moulded seats per bench half; gate cabinets with rounded edges, black glass top and a light line; ticket machines with a sunk screen and slots; drinks drawn one by one in the vending machines; posters and adverts on printed paper | |
| Halls | Tiled dado with panels above and its own gloss (`T_HallWall`), dado along the stairs, mineral-wool ceiling (`T_HallCeil`), floor back light on the ceiling, one reflection probe per hall floor. The violet / green patch at the Higashi gates is gone | FR-364 |
| Entrances of Higashi-Iwatsuki | Lit name board and warm lamp over both street stairs (before: a dark roof without a name), gutter along the eave (it stops the bright line on the wall) | FR-367 |
| Plazas | Asphalt and paving of the town (shared textures), lumpy bushes, trees with crowns of nine lumps, clipped hedges, houses round both stations with the town's facades and lit windows, the four houses across the west street of Higashi too, frames and sills in the windows of its shops; bike park of Iwatsuki with tubes and light on three floors | FR-363 |
| Train outside | Rounded front with raked windscreen, round lamps, destination display, apron and anti-climber; side skin with brushed steel, stripes, rubbers, runs and brake dust; crew doors with grab rails; destination display in the side | FR-362 |
| Car inside | Moulded seats, wall with kick plate, partitions with frosted glass, lamp covers in pieces of 1.2 m instead of one white strip | FR-365, FR-366 |
| Ride scenery | Trees as leaf masses on boughs instead of balls, bushes behind the railway fence | |
| Tools | `RailScenes.SeqBatch` (`-railSeq=build:Higashi:evening;shot:...;test`, `-railQuick`); the capture log prints triangles and draws of each view; 20 more views in `shots.json` | |

## Dropped

- Sleepers with end faces and sleepers of their own along the whole line (FR-360).
- 800 window quads on the houses (FR-363: the emission picture does it).
- Night tubes that burn 1.3 times as strong as the rule of FR-20 allows: the platforms were twice as bright as in round 1.
- Moulded seats in the running trains (only the car one rides in has them, FR-366).
- Lit shop interiors at Higashi: not started, the shops are 25 m beyond the invisible wall.

## Numbers

**Geometry** (indices of the mesh assets, 190 files of both stations and the cars): 196,900 -> 152,500 triangles (-23 %). Vertices of a station when it is built: Iwatsuki 148,000 -> 89,200, Higashi 170,100 -> 136,600;
renderers 152 -> 151 and 131 -> 131. Colliders unchanged (183, 176).

**Per view** (station meshes in the picture, nothing hidden by walls; worked out from the mesh assets, without the trains: all meshes of the cars together went from 38.4k to 40.0k, their number of renderers is the same, 172 a train):

| View | Triangles | Draws | | View | Triangles | Draws |
|---|---|---|---|---|---|---|
| Iwatsuki island_empty | 57.5k -> 43.3k (-25 %) | 166 -> 163 | | Higashi island_empty | 70.8k -> 63.8k (-10 %) | 190 -> 186 |
| Iwatsuki passage_gates | 42.0k -> 29.8k (-29 %) | 106 -> 104 | | Higashi paid_concourse | 63.4k -> 59.5k (-6 %) | 178 -> 178 |
| Iwatsuki taxi_rank | 45.1k -> 33.2k (-26 %) | 119 -> 115 | | Higashi taxi_rank | 54.8k -> 46.4k (-15 %) | 127 -> 121 |
| Iwatsuki plaza | 41.5k -> 42.3k (+2 %) | 145 -> 148 | | Higashi north_plaza | 61.6k -> 64.6k (+5 %) | 192 -> 196 |
| Iwatsuki n_kiosk | 28.5k -> 31.4k (+10 %) | 94 -> 94 | | Higashi north_stairs | 59.0k -> 62.8k (+6 %) | 189 -> 193 |

Over the +2 % of a view: the views without track in them (n_kiosk +3.0k, n_train_side +1.5k, n_vending +1.2k, north_stairs +3.8k, north_plaza +3.1k) and the car from a seat (up to +1.7k, FR-366).

**Texture memory**: +4.2 MB in the station scenes (track 2.0, edge 0.5, canopy 0.5, dado with gloss in its alpha 0.7, ceiling 0.17, platform face 0.17, name board of Higashi 0.2); ground and facades are shared with the town (0 MB).
The town scenes load none of them.

**In the game's own count** (all renderers in the picture with the two trains, signs and doors): Higashi evening 102k triangles / 432 draws at north_plaza, 167k / 695 at island_train, 76k / 310 at paid_concourse; the capture log prints
it for every view from now on.

**Brightness** (mean luma of the picture, round 1 -> now): Higashi evening 49 -> 63 (8 views), night 36 -> 48 (7); Iwatsuki evening 53 -> 62 (15), night 48 -> 53 (16); train evening 61 -> 64, night 50 -> 53. The stations are 9 to 35 % brighter: white canopies, the lit name boards and
paler paving at Higashi. The platforms at night are close to round 1 (n_edge 21 -> 24, n_bench 26 -> 31). `StationBuilder.Cfg.CanopyLightIntensity` (1.0) and `HallBounceIntensity` (0.24) turn it down further.

**White pixels** (luma 250 and more): train aisle 2.7 -> 2.0 %, train door_lcd 5.0 -> 2.9 %, window_seat 4.6 -> 3.2 %; name board of Higashi 0.3 % of the picture (4.1 % before it was toned down).

## Checks

`RailTests` on the four stations as built now: **137 PASS, 0 FAIL** (135 before the round; new: only tubes of the canopies and the bike park may be off at night, one per station; the rule "night emission x 0.65" leaves out materials whose night
twin has a picture of its own, the town's facades). Builds: 0 FAIL in every scene. Compile check: all assemblies ok. `look_check.py` on the station pictures: 48 of 48 PASS (bleed and luma left out, as in all rail views). `check_secrets`: OK. The train scenes were built before the last changes, which touch station code only.

## The integrator must run

1. `RailScenes.BuildIwatsukiBatch`, `BuildHigashiBatch`, `BuildTrainBatch` without `-railQuick`: builds the six scenes and bakes them (all six bakes are needed: geometry, lamps and materials changed; evening and night). They also write the
   materials and meshes of the stations, the moving trains and the `.lighting` files again; those are not committed.
2. `RailTests.RunBatch`, then `RailCapture.CaptureBatch` (64 views) for the committed picture set.
3. Nothing for the art: `station_art.py` (calls `station_surfaces.py`), `scenery.py` and `signs.py` were run, their pictures are committed.
4. No town scene, no town bake.

## Not happy with

- The shop windows on the north edge of the Higashi plaza are bright pictures without depth (`north_shops`), and the shop blocks behind them stay plain.
- The parked cars and bicycles of the station plazas are still boxes; P5's models would do it (new meshes in the station scenes, so not in this package).
- Higashi entrances: the name board is very large in the picture from the stair foot. It is 5.1 m wide.

## Asks

- None to other packages. P2 / P3: the stations take `Streets_PlazaStone`, `Streets_Asphalt2` and `Bldg_Facade` (Color, Normal, Emission, EmissionNight) by name from the town textures: do not rename them.

