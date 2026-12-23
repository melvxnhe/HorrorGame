# Q8 code: repairs of review round 4 (result)

Branch `fr/q8`. State per finding; "row" = the test row that fails on the old code.

| Finding | Cause | Change | Proof | State |
|---|---|---|---|---|
| R4M-1 dock marks Messages | `RefreshDock` left the loop at an icon that already had its alpha, before digit and plate | own field `dockShown`: digit and plate are set once per change of the app and always the first time | `PhoneTests` "dock: a phone that comes up with an app of the save marks that app": old FAIL, new PASS | done |
| R4M-2 feed without its dark top edge | the strip is turned over round its upper edge, so it stood above the screen | turned over round its lower edge, which lies on the top of the screen (`FeedApp.cs`) | `PhoneTests` "feed: the upper shade is dark at the top edge ...": old FAIL (192 units over the edge), new PASS | done; **the scenes hold the phone: `GameAssembler.AssembleAllBatch`** |
| R4M-3 test without a sub page | page id "audio" does not exist | `MenuSettingsTable.Audio`, and the row asks that the page is really open | the row itself | done |
| R4_build unsure: "Shader error in" | the guard did not know the line | `log_guard.sh` stops at it; `Tools/unity/tests/log_guard_test.sh` (7 lines, step in `verify_all.sh`) | old guard rc 0, new rc 1 on the same log | done |
| R4L-3 quick or trial bakes could be shipped | the bake settings go back into the asset, nothing in the scene told | `IwWorldStamp.bake` = full / quick / trial, written after every town bake (`IwWorldSecondLight.cs`, `BakeStates`); `triedValues` stays in a scene whose lamps stand with `-iwBalance` / a lab run's "balance", so a full bake of it is still a trial; `GameSceneChecks.BakeProblem` refuses both. Rail scenes: judged by their `.lighting` (a quick bake leaves its sample counts there), no change in `RailScenes.cs`. A town scene that says nothing: WARN. `rebuild_all.sh --quick` tells its scene check (`-iwBakeQuick`), there a quick bake is a WARN; `GameBuild` never takes one without `-allowIncomplete`. `Scenes/Lab` is in `.gitignore`. No file of the world hash changed: no scene goes stale | `GameplayTests` "R4L-3: a quick bake, ...": PASS (the old code has nothing to ask); no bake was run here | done |
| R4T-1 cars through each other beside the standing bus | an oncoming car that came round the corner after the other one had started to pass swung out 0.5 m for a bicycle | `IwTrafficSim.WaitsBehind`: it stays behind the two-wheeler while somebody who passes a standing ride comes towards it within 60 m; not when it is beside it already or cannot brake any more (the checker's trial fix lacked that: cars ran 0.1 m into a bicycle that stood at the lane start) | new soak row "a minivan behind a bicycle does not swing out ...": 40 starts, old code 14 touch, new 0. Numbers below | done offline |
| R4T-2 soak rows depend on the colour of a light | the lights stood still in `TimetableBus` | `sig.clockOffset += Dt` in its step | the checker: 5 of 12 seeds fail without, 0 with | done offline |
| R4_travel unsure: ear and cabin zone from two frames | both scripts had order 0 | `IwTownSoundscape` has order -50 (after `IwTimeOfDay` -100, before the vehicles) | `IwTrafficTests` "sound: the ear is compared ...": PASS; the old order was 0 against 0 | done |
| R4A-2 joints cut the departure melody | pool of 8 in turn, playing or not | `RailSounds.Free`: a silent source, else the one with the least left; `poolSize` stays, no scene change | `GameplayTests` play "R4A-2: twelve rail joints ...": old FAIL (a joint plays where the melody was), new PASS | done |
| R4_sound unsure: device change in the pause menu | **not a fault**: the pause survives the change | nothing had to be repaired; the volume is set again after a change as a precaution | `GameplayTests` play "R4 sound: ..." (2 rows): PASS with the old code too | done |
| R4_flow unsure: R3F-3 at program start | the focus event comes on a change only | `MenuSettingsApplier.LateUpdate` compares the real focus every frame | `MenuTests` "R3F-3 ... the sound comes with the focus, also when no event says so": old FAIL, new PASS | done |
| R4B-1 windows without their sun glint in the player | `Iwatsuki/Window` stood in the trim table as "reads no normal without _NORMALMAP", but the shader writes `o.Normal` in both cases | taken out of `IwMeshTrim.Shaders`: those meshes keep normals and tangents | `IwWorldValidate` CheckTrim now also finds `o.Normal =` outside `#ifdef _NORMALMAP` for every shader in the table: with the window shader back in the table FAIL, without PASS | done, player picture: integrator |
| R4B-2 texture coordinates cut to 16 bits | the player keeps uv0 as Float16; far from 0 its step is 1/32 to 1/4 of a repeat | FR-502, `IwMeshTrim`: every connected piece of a mesh is moved by whole repeats of its texture (all maps of the material) towards 0. Same picture, 0 MB more (full precision: about 25 MB per town). Only for the shaders that repeat (`Standard`, `IW/Town`, `IW/Interior`) and pieces beyond 8 repeats. The key of the merged casters knows it | numbers and pictures below; `IwWorldValidate.CheckCoordinates` | done; computed picture, no player was built |
| R4_build unsure: casters after a file was made again | the build could reuse the scenes of the last build, which point at ids of the old file | `ShadowCasters.id`: ids of the last build; other ids or none = the scenes are made again | `IwWorldValidate` "casters in a file that was made again: ..." | guard done; whether Unity's own cache would have gone wrong is not tested |

## R4T-1 in numbers (offline, 12 seeds x 40 stands x 2 poles x 60 and 20 steps a second = 1,920 stands of 125 s)

| | car against car | with a two-wheeler | queue behind the bus: mean / most / longest wait | passed |
|---|---|---|---|---|
| before | 36 | 0 | 1.56 / 7 / 47 s | 18,933 |
| after | 0 | 1 | 1.58 / 7 / 34 s | 18,902 |

- The one left: a van that waited 0.4 m behind a standing scooter swings out at 0.5 m/s and brushes it for 0.12 s. Not repaired.
- **Limits of the queue row changed**: average 3 -> 4, at any time 6 -> 8 (45 s stays). In Unity the row failed with 3.4 on average, 5 at most. That was chance, not the repair: with 60 other seeds (120 rows) the old code fails the old limits 5 times, the new code 3 times; the new limits 0 of 240. The fault the row guards (nobody drives round the bus, `PassStanding` taken out) still fails 14 of 14: 4.4 to 10.8 on average, waits of 116 s and more.
- Whole traffic suite, old against new simulation: every row without a standing bus is the same to the digit (junctions, crossing, red lights, parked car, rides). New: 173 PASS, 0 FAIL.
- Found on the way: the row placed its bus 4 m into the lane even while a car stood at the end of the turn (20 to 34 false contacts "0 s after it stopped" in 1,920 stands). It now waits for a free place: 0.

## R4B-2 in numbers

552 meshes have coordinates beyond 8, the largest 394 (kerbs, gutters, stones, rails in the east of the town: coordinates are metres from the origin).

| Area stretched by more than 25 % | before | after |
|---|---|---|
| `IW_Kerb_Joint` | 92.5 % | 0.4 % |
| `IW_Gutter_Apron` | 47.3 % | 0 % |
| `IW_Rail_Head` | 34.2 % | 0.6 % |
| `IW_Nature_Stone` | 25.2 % | 0 % |
| `IW_Kerb_Concrete` | 11.3 % | 0 % |
| all | 0.30 % | 0.00 % |

Largest rounding 0.24 -> 0.014 of a repeat. Cost: 0 MB; the time it adds to a build was not measured (it runs once per mesh in the scene step). Pictures (computed with the town's meshes and textures, not by Unity), gutter at Pref Road 2:
`/home/user/fr_work/graphics/r3/Q8/gutter_pref2_{full,before,after}.jpg` and `_b_`: pixels visibly off full precision 17.7 % -> 0.8 % and 20.3 % -> 0.9 %.

## DECISIONS

FR-500 to FR-507 (written).

## What the integrator runs

1. `GameAssembler.AssembleAllBatch`: the shade at the top of the feed is stored in the scenes (R4M-2).
2. A full bake of every town scene: writes the word "full". Until then the scene checks warn (no word), they do not fail.
3. The first player build runs without the cache of the last one (no `ShadowCasters.id` yet). `log_guard.sh` now stops a build at "Shader error in".

## What he must look at

- The phone's feed: dark top edge under the status line.
- In the built player: kerbs and gutters along Pref Road 2 in the east, window glint in the evening. No player was built here.
- A pause with a change of the output device on a real computer; the test only calls Unity's event.

## Asks

None.

## Unity suites (each in its own Editor session)

| Suite | Result |
|---|---|
| `PhoneTests` | 137 PASS, 0 FAIL |
| `GameplayTests.RunBatch` | 231 PASS, 0 FAIL |
| `GameplayTests.RunPlayBatch` | 0 FAIL |
| `IwTrafficTests` with the soak | 173 PASS, 0 FAIL |
| `MenuTests` | 128 PASS, **3 FAIL**: the menu's camera place (34.2 m, 3/5, 8). The scenes of this worktree are those of round 1; the same rows pass on the merged town (main checkout, `AssembleAllBatch` 13:41: 22.0 m, 5/5, 0) |
| `IwWorldValidate` | **11 FAIL**, none in a row of this package: far versions, flat chunks, prop materials, baked sun. All are read from the scenes of round 1; to be run again on the merged town |

- First runs of `GameplayTests` (edit and play) failed and `IwWorldValidate` had 12 more FAILs: the Library of this worktree had lost the script links of `Assets/FtfLook` ("referenced script is missing"). A forced reimport of that folder repaired it, no file changed. The cause is not known; if a fresh worktree shows a null reference in `TestPlayer`, look there first.
- Old runtime files under the new tests: `PhoneTests` 2 FAIL, `MenuTests` 1 more FAIL, play 1 FAIL, exactly the rows named above.
