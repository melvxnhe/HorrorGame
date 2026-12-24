# Package S: result

Branch `fr/s`, base 128bff52. **Nothing of this has run in Unity yet**: no smoke run, no test row, no picture. Done here: compile check 12 x ok, key scan OK, both
scripts tried with stand-in programs (exit codes, missing result, exception in the log). Expect to fix some of the smoke run's own waits and places on its first run.

| Finding | State | How | Check |
|---|---|---|---|
| 15-2 | built, not run | `Game.TownSmoke` + `Tools/game/town_smoke.sh`, 15 steps by a virtual keyboard | itself |
| 13-18 | built, not run | keys under phone, pockets, pause: smoke run (foot, bike, scooter, taxi, bus) and RailSmoke (bench); load, due autosave, midnight in a ride: rows "seam: ..." in RideTests and ShareTests, "13-18" in TransitGameTests | those |
| 13-1 (data) | row added | trains of the first hour from New Game (the bus is in PhoneTests already) | RailTests "New Game: ..." |
| 04-17 | built, not run | `RideCapture` + `Tools/game/ride_shots.sh`, 24 pictures | log lines `ok` / `BAD`, look_check, then a person |

Not covered: the train seat (phone, pockets, load on a moving train; RailSmoke rides without them), a load on the moving bus (TransitGameTests has it at the pole), a reserved scooter.

## The smoke run, step by step

| Step | Plays | Checks (besides the prompts and pages on the way) |
|---|---|---|
| menu | cards of the first launch, title, New Game | no Continue / Load without saves, loading card, control handed over |
| start | mouse look, W, Shift, C | 17:58, money, card, place, first autosave, speeds, eye height |
| phone | Tab, app keys, Enter, arrows, V | message answered, clip liked, café as destination with a route, walking with the phone |
| bus | 18:17 at the museum (the wait is skipped to 3 minutes before) | within 2 minutes of the timetable, card tapped, stop button, 178 yen off the card, stands at the last pole |
| bike | hold E, W / A / D 20 m, F, S, E | pace, one ring, Tab brakes first, pockets stay shut, parked beside him and locked |
| taxi | called on the map, E, list, ride to the museum | meter, fare, receipt, rides + 1, wallet and PASMO unchanged, autosave "Taxi" |
| cafe | walks in through both automatic doors; staff doors, locker | doors open and shut, notice read and kept, apron, pockets list |
| save | the staff-room bench, slot 1 | the file holds clock, place, pockets, money |
| pause | Esc, Options, subtitle size, Resume | clock and sounds stand still, setting stored, Esc twice at once |
| scooter | quiz, rent, 40 m, back into a slot, photo | at most 20 km/h, battery and metres, one block on the receipt, docked again |
| skip | `SkipMinutes` past 19:20, slot 2 | clock moved once, the light stays, slot 2 is a night save |
| load | slot 2, then slot 1, from the pause menu | night town, then evening town; clock, place, pockets, money, phone, bike |
| station | over the edge and back | right scene for the clock, right arrival spot, money unchanged |
| chime | clock set to 17:00 | the chime plays on (left out without a sound output; the log says so) |
| midnight | clock set to 23:59 | 00:00, day + 1, phone clock |

After every step: free play, no fade, not paused, key maps on, ride loops silent, clock moved by its own rule only, no exception, the player can walk. A step that fails or
runs over its limit is dropped; the run goes on from the state after the last step. There is no home building: the game starts on the street, so "start" walks from there.

Read the log like this: `FTF-SMOKE STEP n/15 <step>: <state>`, then `PASS|FAIL <step>: <what> [numbers]`. A FAIL ends with `<<` and the whole state (what it was doing, clock,
mode, place, prompt, menu page, taxi / bus phase, money). At the end all failures again, then `FTF-SMOKE total`.

    Tools/game/town_smoke.sh                      # everything
    Tools/game/town_smoke.sh bus,taxi             # some steps; without "menu" it enters play by a tool call
    TOWN_GFX=1 Tools/game/town_smoke.sh cafe      # with a picture (Xvfb, 480x270), slow

Time (estimated, not measured): 10 to 15 minutes at speed 3; all step limits together 28 minutes, the script stops after 30. Exit codes: 0, 1 (a FAIL), 2 (never got into the
game), 3 (passed, exception in the log), 4 (no result: a build without `-ftfDev`, or the time ran out).

## Batches for the integrator, in this order

1. Merge `fr/s`. Conflicts possible: `DECISIONS.md` (keep all rows), `TransitGameTests.cs` if fix1 edits it (mine: two call lines marked `// FR S` and the region at the end).
2. No new assembly needed for this package: none of its files counts for `AssemblyStamp`, no scene or asset changes.
3. `Tools/test_all.sh --only ride,share,transitgame,rail` (see `--list` for the names).
4. `Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev`, then `Tools/game/town_smoke.sh`. After fix1 is in, or its findings show up here.
5. Once, to prove that it can fail (15-2): `Tools/game/town_smoke.sh start,save` on a build where `GamePlayer.walkSpeed` is halved, or any other broken step. Expect FAIL, exit code 1, and `save` still played.
6. `Tools/game/ride_shots.sh` (time not known, limit 50 minutes; `ride_shots.sh night` is a third of it). Commit `Captures/ride/` (PNG go to LFS).

## Where the first smoke run may stumble (its own fault, not the game's)

- Phone buttons by arrow keys: needs a layout pass of the canvases without a graphics device. The line "the arrow keys reach ..." prints the way it took; the step goes on by selecting the button.
- Café: standing places are searched around each thing. "the view finds ..." names what was in view instead.
- Scooter photo: `ShareApp` renders a camera; without a graphics device it may log an error. Then run `scooter` with `TOWN_GFX=1`.
- Taxi: the pick-up depends on the traffic of that evening; limit 300 s of real time for call, ride and getting out.
- Rows in edit mode: a new row that fails on `not set up` or `a ride to try the seams of the seat in` is a bench problem, every other text is the game.

## Asks

- fix1: none. No hook was needed in traffic, bus, taxi or save code. If a prompt text, `TaxiPhase`, `BusPhase` or the names in `TaxiDirector.P...` / `BusDirector.P...` change, the smoke run follows the constants, not copies.
- Whoever changes the menu page ids (`pause`, `options`, `load`, `confirm`), `cafe_*` save ids or the place `museum`: update `TownSmoke.Foot.cs` / `.Ride.cs`.

## What a person should look at

- `Captures/ride/`: hands on the grips in `bar`, `lock_right`, `lock_left`; no arm or cable cut by the bar; the road readable in the `night` and `evening` pictures `ahead` (`roadLuma` in the log
  compares two runs; there is no target for it yet).

## Lines for the tracking files

- HANDOVER.md, checks: "`Tools/game/town_smoke.sh`: a scripted evening in the town in the Linux dev player (menu, phone, bus, bike, taxi, café, save, pause, scooter, loads, station edge); log lines `FTF-SMOKE`, part of `test_all.sh --all`." and "`Tools/game/ride_shots.sh`: pictures while riding, `Captures/ride/`."
- LOOK_LOG.md: one row after batch 6 (24 pictures, look_check result, night `roadLuma` for bike and scooter).
- LEDGER: 15-2, 13-18, 04-17 "built, waits for its first run" until batches 3, 4 and 6 are through.
