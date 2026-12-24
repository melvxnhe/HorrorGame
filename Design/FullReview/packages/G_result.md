# Package G: result (player, prompts, doors, saves, first minutes)

Branch `fr/g`, base 8497e1b7. **No Unity test was run** (build brief): the batches below are the integrator's. Done here: compile check 12 x ok before every commit, key scan OK,
the pure logic run with dotnet 8 against the compiled `Game.dll` (21 checks, 0 fail: look filter, pad names, dates, scene keys, pockets, placeholder mark, DeviceChanged),
the wind-lobby geometry with Python, a dry-run merge with a, b, c, d, f, h, i, j, k (the only conflict is `DECISIONS.md`, where several packages append rows to the FR table: keep all rows).

Checks are in `Assets/Game/Editor/GameplayTests.cs`: edit-mode region `TestFr` (names start with "FR <finding>") and new steps in the play run ("play FR ...").

| Finding | State | How | Check |
|---|---|---|---|
| 01-2 / 11-4 (code) | done, silent until K is merged | `InteractionAudio` (new, added by GameRoot at run time): one clip per door / drawer / switch / take / put back / automatic door, 4 pooled 3D sources, Foley > Props; loads, menus and scripted sequences are silent | FR 01-2 (5 edit, 2 play); "the 12 interaction clips" fails until K is in |
| 01-3 | done | hinged doors, sliding doors and drawers wait at the player and go on when they step back; the next press reverses; "blocked" once per movement | FR 01-3 (4) |
| 01-6 | done | downward part covers the drop of a 45 degree slope at the current speed, so the controller stays on the ground | play FR 01-6 (29.5 degree ramp at a sprint) |
| 01-7, 14-5, 05-9 | done | date from `IwCalendar` and the clock: next day after midnight, September after 31 August (`SaveData.DateNow`, `ClockLabel`, `MenuTexts`) | FR 01-7 (3, also run offline) |
| 01-10 | done in my files | `KeyLabel` names the pad button when a pad is in hand; prompts, hints, inspect, pockets, taxi / bus menu rewrite on `DeviceChanged` | FR 01-10 (7) |
| 01-12 | done | damaged file: "Cannot be read"; newer game: "From a newer version of the game"; a manual slot with one asks before it is overwritten (an autosave of a newer game is kept aside, FR-136) | FR 01-12 (3) |
| 01-14 | done, not measured in Unity | autosave in steps: state, next frame picture with asynchronous read-back, PNG and files on a worker thread; readers and writers wait for it | FR 01-14 (2 edit, 3 play) |
| 01-15 | done | one failing object or listener no longer costs the save or the load; the save ritual and a load that cannot start always give picture and controls back | FR 01-15 (2); the failed scene start has no check (needs a scene missing from the build) |
| 02-6 / 13-11 | done | a ride prompt with a key shows only while the key works; plain statements always show | FR 02-6 / 13-11 |
| 02-15 | done, needs C and D | `GameInput.SmoothedLook` for walking and car seats; `Interactor.RideHold` fills the ring | FR 02-15 (7) |
| 04-14 | done | "Hold E  Rent"; no key for "Locked" or when `PromptHasKey` is false; "E  Unlock" keeps it | FR 04-14 (3) |
| 13-2 (load, New Game) | done | a save loads into the scene of its clock; the slot list shows that scene; New Game stays in the evening town at 17:58 | FR 13-2 (4) |
| 13-6 | done | six hints on the prompt line (`FirstHints`), "Rest and save" on the bench | FR 13-6 (8) |
| 13-10 | done | 1 s + 1 s per 15 characters (2.2 to 9 s). Found on the way: the staff window's fare sentence was also cut (646 of 420 units); notices now wrap to 3 lines | FR 13-10 (2) |
| 13-15 | done | autosave without a name gets the station, the train or the nearest place | FR 13-15 |
| 13-17 / 01-8 | done (option 1) | PASMO and taxi receipt take no place; 8 rows (scenes with 6 get 2 at run time); a paper kept in one town variant no longer hangs in the other | FR 13-17 (3), FR 01-8 |
| 14-4 | done | the "(placeholder ...)" mark is cut on display only | FR 14-4 (3) |

**FR-2, nobody locked in or out:** café closed around the player: the back door key is in the unlocked locker 3 of the staff room, the side gate is open. Wind lobby: the outer door lets the player out (FR-75).
Something standing on the saved place: `ClearSpot` moves the player up to 2.1 m, never through a wall. In a car, on a train: no saves there. Station saves load into the station of the hour. Checks: "FR-2: ..." (4).
**Open point for Melvin:** at night the café save point can only be reached with the back door key, so without it there is no manual save until the day town. Autosaves go on.

## Batches for the integrator, in this order

1. Merge K first (clips), then G. After F **and** G are in, one edit in `GameInput.LookDegrees` (finding 02-19; the two fields exist only on F's branch, so it does not compile on mine; F's `MenuTests` check needs it):
   ```csharp
   bool pad = Look.activeControl != null && Look.activeControl.device is Gamepad;
   float k = pad ? 180f * Time.unscaledDeltaTime * s.stickSensitivity : FtfLookMath.DegreesPerCount * s.mouseSensitivity;
   return new Vector2(d.x * k * (s.invertX ? -1f : 1f), d.y * k * ((pad ? s.stickInvertY : s.invertY) ? -1f : 1f));
   ```
2. `bash Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunBatch`
3. `bash Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunPlayBatch`
4. The other suites that use saves, prompts and pockets: MenuTests, PhoneTests, RideTests, ShareTests, CarTests, TransitGameTests, RailTests, UiStressTest.

No scene has to be built again for package G. The next assembly run builds 8 pocket rows and the 3-line notice into the scenes; until then the run-time code does the same.

## Asks

- **C:** `BikeRider` look through `GameInput.SmoothedLook(ref pending, dt)` (02-15). `PromptHasKey` is already there, thanks.
- **D:** `CarRideDirector` sets `Interactor.RideHold` (0..1) every frame of "Hold to skip" and back to 0 at the end, on a load and when the ride breaks off (02-15). Receipt dates through `IwCalendar.Date(GameState.Data.DayNow)`.
- **A:** `BenchWait` writes "E" and "Move" by hand: use `GameInput.KeyLabel` (01-10). `RailSpawn`: start the arrival notice after the fade (second half of 13-10). Rail loads can use `GameScenes.AtClock`.
- **F:** optional: a row for damaged saves on the load page (`SaveSystem.Info(...).unreadable`, today they are left out there). `UiStressTest`: a page with 6 found things and both papers (8 rows), and pages with a pad in hand (`GameInput.SetPadForTests(true)`).
- **K:** clip names match. Playback gain is 0 dB, minimum distance 1 m: the level is the clip's.

## What a tester should look at

- Load page and pause menu after an autosave: the picture is the right way up and not older than the save (asynchronous read-back, Direct3D 11 only; cannot be seen here).
- Autosave hitch on Windows: development build, evening town, `autosaveMinutes` 1, Profiler. What is left on the main thread: `SaveSystem.Capture` in one frame, one extra camera render in the next. Offline stand-ins for
  what moved to the worker: PNG 320 x 180 about 35 ms, files about 12 ms (Python zlib and this container's disk, under load; not Unity's encoder).
- First two minutes of a new game, once with keyboard and once with a pad: walk hint, phone hint after the first message, "Hold ... Use the phone", map, pockets, "Rest and save" in the café. Each once.
- Change the device while a prompt, the pockets or a paper is open: the key names change at once.
- Stand in the arc of the café's back door, open it, step back: it goes on by itself.
- Save in the café at 19:30, load: night café, free place, the key in locker 3 opens the back door, the side gate leads to the street. Save in the wind lobby at 19:30, load: the outer door opens.
- Sprint down the stairs at both stations: even steps, no stutter.
- Door sounds by ear, against steps and the town bed (K's levels).

## Lines for the tracking files

- HANDOVER.md: "Interaction sounds and first hints are components that GameRoot adds at run time (`InteractionAudio`, `FirstHints`); nothing in the scenes. A play-mode capture that must show no hints sets `FirstHints.Suppressed`; `SaveSystem.SuppressWrites` also turns them off."
- HANDOVER.md: "Autosaves in play run over several frames (`SaveSystem.AutosaveRunning`); code that touches save files calls `SaveSystem.CompleteAutosave()` first. In edit mode they stay in one call."
- HANDOVER.md: "`SaveData.scene` is where a save was made; the scene it loads into is `GameScenes.AtClock(scene, clock)`. `SaveSlotInfo.header.scene` already holds the second."
- HUMAN_TODO.md: the Windows items of the tester list (thumbnail, autosave hitch, pad names) and the question about manual saves at night.
- AUDIO_LOG.md: no render by G. DECISIONS rows FR-70 to FR-78 are in the FR table.
