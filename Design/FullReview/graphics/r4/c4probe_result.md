# c4probe: light of the plants, probes, backs of the machines (FR-550 to FR-554)

## The main thing first

**The black tufts and the evenly glowing shrubs were in our pictures, not in the game.** The engine fills light probe volumes in a step of its player loop. A batch capture (`Camera.Render`) never reaches that step, so every picture until today showed each 60 m cell of weeds, shrubs and wood in ONE light, that of the middle of the cell.

Proof (evening scene as it was, plain camera, tufts at the post in walk_013):

| State | Green pixels in the crop | Mean of the crop |
|---|---|---|
| capture as until today | 172 | 21.3 |
| capture with filled volumes | 1079 | 28.7 |
| play mode, nothing called | 1077 (first run) | same as filled |

At night the green slab of walk2_002 goes from 4753 green pixels to 7 with the scene unchanged.

**So every judgement of plants made on older pictures is doubtful**, also those of the other seven builders and all rounds before (weeds, shrubs, wood on the mound; not trees of the kit, not potted plants).

## Per finding

| Finding | Cause | Change | Proof |
|---|---|---|---|
| C4A-1, C4C-6, C4D-7, C4G-2 black weeds | Picture: capture error. In the game a smaller real fault: the lowest layer of the volume lay in the ground | FR-554 capture; FR-550 lower layer at 0.4 m; FR-552 a probe over each patch of weeds near a light | Calculated on the baked probes, plants in the brightest 15 %: black 22 % -> 0 % (evening, night). Engine: lane_lot, the tuft still dark in the game is lit |
| C4B-1 glowing shrubs | Capture error; the game was right within 2 to 3 of 255 | FR-554; same box as the weeds. Not cut into 8 m pieces | Error 0.9 / 1.4 / 1.5 (night, evening, day); pieces would have 2.8 / 4.3 / 3.4 and 108 more renderers |
| C4C-5 back of the machine | Real: one light for the whole body, half of it from its own window | FR-553 two points in depth for machines with free space behind | Back 154 -> 102 before the look. **Only partly solved**: 20-30 was asked for |

Safety net in `IwFoliage.shader`: not added. "Never darker than the flat ambient" would lie above the median of the evening probes and lift plants outside the pools; with 0 % black plants there is nothing left for it to catch.

## Probe positions (they are baked for four hours)

| | Evening | Night | Day |
|---|---|---|---|
| probes before -> now (budget 14500) | 13278 -> 13988 | 13134 -> 14037 | 12442 -> 12983 |
| new places | 721 | 913 | 552 |
| nearest face, smallest | 0.09 m | 0.09 m | 0.09 m |
| height over the surface under it | 0.23-0.48 m | 0.22-0.48 m | 0.23-0.48 m |
| inside a solid | 0 | 0 | 0 |

- Checked against the 1.65 million faces of the models, independent of the engine's own test. Up to four places per scene see garden walls from behind; looked at one by one: open sky above, ground 0.4 m below, older probes beside them. The walls are modelled on one side.
- Distance to the nearest light: median 4.8 m, evening at most 7.3 m.
- About 10 older places per scene are gone. That is not this change (new ones are added last); the scenes in this tree were built before the present props.
- Known lamp light, evening: mean error in the pools 16.2 -> 10.0 of 255, outside 2.5 -> 1.3. A few more plants are dim: under half their light 3.3 -> 6.0 %, none of them black.

**Not proven:** the new probes have no baked light yet, so their effect is calculated, not seen. In the full bake the weeds shade their surroundings (the trial bake leaves them out); places among leaves are left out for that reason.

## Cost

No triangles and no texture files. About 0.08 to 0.1 MB of probe data per scene; the volumes of the weeds have half the points they had. 71 empty renderers without a material (nothing is drawn). Draw calls were not counted: the weeds had volumes before, so nothing changes there; the five free-standing machines can no longer share a batch with others, which is a few draws at most where one is in view.

## Files of others that I touched (a few lines each)

- `IwEditorUtil.cs`: `FillProbeVolumes`, called at the end of `BindLightingNow`
- `IwWorldCapture.cs`: one line after the `BeforeCapture` hook
- `IwWorldBuilder.Perf.cs`: `PatchPerf` repairs volumes and machines in existing scenes
- `IwWorldRelight.cs`: one line, volumes are renewed before the probes are placed

## For the integrator

1. Merge, then the normal order of `rebuild_all.sh`: world build, assembly, bakes. Nothing extra: the world build and a relight both set volumes, machines and probes.
2. **Look at the line "light probes within the budget of 14500" before starting the four hours.** Night has 463 free. A new street lamp costs about 42 probes, new weeds some more. If it fails, raise `ProbeBudget`: it limits memory only (0.1 MB per 1000).
3. Existing scenes without a new build: `IwWorldBuilder.PatchPerfBatch` sets the volumes and machines. The new probes need a bake.
4. In every capture log: `FTF-CAPTURE light probe volumes: N filled`. An error there means that the plants in those pictures are wrong again.

## To look at after the full bake

- **Measure both night walks and both evening walks again, before anything is tuned.** The old numbers (12.4 and 23.77) contain the capture error. Four views measured with the look: night walk2_002 10.73 -> 10.10 and walk_018 13.78 -> 13.24, evening walk_013 26.75 -> 27.0 to 27.2, walk_020 17.31 -> 17.37. I did not measure whole walks. The night mean may fall towards the lower limit of 12.0; that would be the true value of the game, not a new darkness.
- Weeds in lamp pools: walk_013 (post on the right), gr_lane_lot, walk_020; by day li_axis.
- Shrubs at night: walk2_002 (right), walk_018 (left).
- gr_willow: back of the machine, left of the willow.
- gr_vending, li_vending: machines as before; only a few weeds beside them are lit now.
