# P8 result: stations and train, outside and inside (graphics loop, round 2)

Branch `fr/p8`. Pictures: `/home/user/fr_work/graphics/r2/P8/` (`before/`, `after/`, 960 x 540, game camera and filter).
**State: being built** (the numbers and the last pictures follow).

## What was built

| Part | What it is |
|---|---|
| Platform edge and track bed | Track bed, sleepers, rust and oil are one drawn picture with a normal map (`T_Track`); real sleeper tops and loose stones only near the platforms. Coping, white line, studs, yellow blocks with 25 dots and the inner bar are one picture (`T_Edge`). Under the slab the dark hollow between the piers with cables (`T_PlatFace`) |
| Canopy | Folded sheet from below, round columns, beams, speakers, cameras; LED fittings in two rows over the island, one over platform 1. At night every third group is off: pools of light |
| Benches, gates, machines | Four moulded seats per bench half; gate cabinets with rounded edges, black glass top and a light line; machine front with a sunk screen and slots |
| Halls | Tiled dado with panels above and its own gloss (`T_HallWall`), dado along the stairs, mineral-wool ceiling |
| Train outside | Rounded front with raked windscreen, round lamps, destination display, apron and anti-climber; side skin with brushed steel, stripes, rubbers, runs and brake dust; crew doors with grab rails; destination display in the side |
| Car inside | Moulded seats, wall with kick plate, partitions with frosted glass, LED covers in 1.2 m pieces instead of one white strip |
| Ride scenery | Trees as leaf masses on boughs instead of balls, bushes behind the railway fence |
| Plazas | Asphalt and paving of the town (shared textures), lumpy bushes, clipped hedges |

## The integrator must run

1. `RailScenes.BuildIwatsukiBatch`, `BuildHigashiBatch`, `BuildTrainBatch` (full bakes; all six scenes, both times of day).
2. `RailTests.RunBatch` (135 checks), `RailCapture.CaptureBatch`.
3. Nothing to run for the art: `station_art.py` (calls `station_surfaces.py`) and `scenery.py` were run, their pictures are committed.
