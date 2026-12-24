# Package A: result (branch fr/a)

| Finding | Status | How | Check |
|---|---|---|---|
| 01-1 menu load during a ride | done | `RailTravel.Go` asks for a scene only in play; `RideController.OnMode` stops the ride's routines at Loading / Menu; every timed step counts only in play (FR-18). The player stays in the car until the scene is gone, or he would drop out of a moving train in the fade. | RailTests "rides ask for scenes only in play"; RailSmoke "loading a save / the way to the title during the pull-out" |
| 01-9 = 13-14 load on a bench | done | `BenchWait` and `TrainSeat` stand the player up on `GameState.Reset`; a save made while seated holds a standing player. | RailSmoke "a load on the bench" |
| 13-3 keys on the bench | done | E and move obey `InteractAllowed` / `MoveAllowed` and the consumed key; key names through `KeyLabel` (ask of G). | RailSmoke "E in the phone or the pockets ..." |
| 06-3 same scenery 24 times | done, **needs a batch** | 6 pictures x 128 m per near side, 3 x 204.8 m in the middle, one closed flashing crossing per 768 m; speed from the leg's km and time: 15.3 m/s (FR-11, FR-12). | RailTests "ride distance", 2 x "scenery"; RailSmoke "crossing passes 1-4 times" (computed: 3) |
| 06-5 seated at the arrival | done | Arrives standing, in the aisle (`RideController.Place`). | RailSmoke "arrives standing", "walks along the car" |
| 06-7 lost announcement | done | 5 s grace after a jump too (`PlatformTrain.AnnounceMissed`). | RailTests "approach announcement"; RailSmoke "announced after the wait" |
| 06-8 wrong direction | done | The seat decides the track, the prompt names the train (FR-10). | RailTests "bench seats wait ...", "東岩槻 bench"; RailSmoke "the prompt named it" |
| 06-10 refused scene change | done | Asked again for 5 s of play, then the platform. | RailTests "a refused scene change ..." |
| 06-14 station edge | done | `StationEdge` looks every frame where the player stands. | RailTests "station edge"; RailSmoke "standing in the edge from the start" |
| 06-16 smoke test | done | RailSmoke: about 60 checks with the player's own steps and keys. Night looks (06-2) stay with the captures. | - |
| 06-17 nobody knows of the skip | done | Verb "Sit and wait" (no scene overrides it). | RailTests "bench prompt ..." |
| 11-2 gate beeps | done | Gain table in code: -19.7 / -18.9 / -19.2 LUFS M max (FR-14). | RailTests "gate sounds 8-14 LU ..." |
| 11-6 cabin in one ear | done | Both loops 2D, levels corrected (FR-15). | RailTests "cabin roll and motor ..." |
| 11-7 hall without a room | done | `StationRoom`, added at run time, no scene change (FR-13). It sets the bed offset through `IwIndoorZone.BedOffsetAt`, the rule package E's layer uses, so both always set the same number. | RailTests "every station sound ...", "hall tone ..." |
| 11-11 motor clicks (platform trains) | done | Volume moves at 1.5 per second; the carriage motor too. | RailTests "motor fades in and out" |
| 13-2 time by the clock | done | Every rail, taxi and town load asks `RailTravel.TimeIn(minutes)` (FR-16). | RailTests "scene time by the clock"; RailSmoke 20:00 steps |
| 03-9 skips | done | Bench, taxi, train back: `GameState.SkipMinutes`, before the capture. | RailSmoke taxi and bench clock |
| 13-10 arrival line | my part done | The taxi line waits for the picture. | RailSmoke "the taxi line shows ..." |

Found on the way and fixed: the text of the "got off, next train back" card was never visible (IMGUI fade over the canvas), and the player could walk and
use the phone behind it (FR-17); the train was still heard behind it. Taxi amounts read "1,300 yen" everywhere (ask of B).

## What was run, what not

- Run: compile 12 x ok before every commit, `check_secrets.py` OK. Outside Unity (dotnet, the compiled `Game.dll`, the real timetable): 289 legs
  0.00 % off, seat tracks, directions for every minute of the day, prompts, announcement grace, mode table, gate levels, hall boxes, roll level: all PASS.
  All 32 pictures looked at, joins seamless.
- Throwaway merges: with B and with D all 12 assemblies compile (see step 0).
- Not run: RailTests and RailSmoke themselves, every capture, every audio render. Nobody has seen the new window view in the game or heard the levels.

## The integrator does, in this order

0. Merging B: `RailTests.cs` conflicts at two places. Keep both sides; between my region and B's block one `        }` is missing (git shares the last brace).
1. B's station batches after this merge (`SpawnFromTown` moved to x 1.2).
2. `Tools/unity/run_method.sh Game.EditorTools.CarriageBuilder.RebuildTilesBatch` (both carriage scenes, no bake). **Not optional**: the old pictures and
   materials are gone, without it the near and mid scenery is missing. Commit the two scenes and the new `Scn_*` meshes and materials.
   The full way with a bake is `Game.EditorTools.RailScenes.BuildTrainBatch`.
3. `Tools/unity/run_method.sh Game.EditorTools.RailTests.RunBatch`: 0 FAIL.
4. `Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev`, then `Tools/game/rail_smoke.sh` (up to 30 min). Two steps need B's work:
   the way up (06-11) and the half step in the gate (06-9).
5. `EdgeRideTests.RunPlayBatch` (the edge asks every frame now). Carriage captures evening and night, `look_check.py`, one LOOK_LOG row.

## Asks

- **D**: `TaxiDirector.EnterStation`: `RailTravel.Go(StationScene(clock), StationSpawn, null, StationMinutes)` instead of setting `clockMinutes` in the
  callback, so that phone and scooter hear the two minutes; the `townTime` line can go. It works as it is.
- **B / owner of SaveData**: `rail.townTime` and its line in `IcCard.Lift` have no reader any more (kept: save format).
- **E**: `StationRoom` writes `FtfAmbienceController.SetBedOffset` four times a second in station scenes. Only the same rule may write it there.
- **K**: CREDITS.md has no row for the scenery pictures: 36 PNGs, own drawings by `Tools/world/station/scenery.py`.

## What a tester should look at

- A whole ride at the window, each side, evening and night: does the town repeat? The crossing about three times, arms down, lamps flashing.
- Sit on both sides of a 東岩槻 bench: other train, other prompt. Take the phone out on the bench and press E.
- Sit in the train until it arrives: standing in the aisle, not stuck in the bench.
- Pause in the first seconds after the doors close, load a save; the same with "title".
- Ride on to 七里 or 豊春: black card with readable text, then the way back.
- Station at 19:18, train over 19:20: night on arrival. Waiting on a bench over 19:20 keeps the dusk until the next load (FR-2, wanted).

## Lines for the tracking files

- HANDOVER "Phase R": rides follow the game mode (FR-18); scenery = tiles in `scenery.json`, `RebuildTilesBatch` after `scenery.py` (`--only near_r` draws one layer);
  `StationRoom` = hall and platform tone; every load asks `RailTravel.TimeIn`; the smoke run needs up to 30 min.
- HUMAN_TODO H42: also judge the station hall (-14.9 dB), the platform hum (-16.3 dB), the cabin loops in 2D and the three gate beeps. H41: the window view.
- LOOK_LOG: one row for the carriage captures. AUDIO_LOG: one row after the first station and carriage render.
- LEDGER: all findings above closed in code; 06-3 after step 2. The toast length of 13-10 is package G's.
