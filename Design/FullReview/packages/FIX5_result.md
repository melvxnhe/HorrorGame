# Fix round 5: result (game code: R3F-1..8 of the flow review, CL-1..4 of the café check)

Branch `fr/f1`, base 0b6b8fdc. DECISIONS: FR-400..FR-409. No scene, prefab, material or setting changed. **No world build and no bake, but one `AssembleAllBatch`**: files
of the menu, the phone and the scooter app are part of the assembly stamp.
"Old" in the proof column = the same test rows run with the runtime files of the base commit.

## Findings

| Finding | Cause | Change | Proof (rows; all new) |
|---|---|---|---|
| R3F-1 Keep with a side button, E while turning | the view asked "is the device a mouse?", and an action that is held down by one key does not report a second one | `GameInput.PressedBeside(Interact, Drag)` asks the keys: every key of Interact but the one that turns the item. Also in the small lists (`GameUiList`) | `GameplayTests` 6 rows with real key presses (E; left button alone; E while turning; side button; side button while turning; row of a list): PASS, old 4 FAIL (the other two guard what worked) |
| R3F-2 change of the output device | Unity stops every source; loops started once stayed off, scheduled starts were lost, the mixer fell back | new `FtfAudioDevice` (Keep / Due / Changed), clocked by `FtfAudioRoot`: snapshot and volumes again, DSP times moved, scheduled starts again, everything that played goes on where it was. Beds, room hum, night drone, menu drone, passing cars, cue pool, voices, RailSounds pool and loops, traffic voices, crossing bell, place beats, chime, 時の鐘, loops placed in a scene (café air conditioner) | `GameplayTests.RunPlayBatch` 3 rows: after `AudioSettings.Reset` bed, hum, menu drone and a station loop go on at the same place, a sound due in 3.5 s waits and comes: PASS. Control in the same row: a source nobody keeps is off afterwards |
| R3F-3 mute lost at a load behind another window | each scene's applier began with "focused"; `OnApplicationFocus` comes on a change only | asks for the focus in `OnEnable` | `MenuTests` 1 row: PASS, old FAIL |
| R3F-4 W held runs to Quit | the page read the held direction as a new press | the menu reads the direction in every frame, also in play; one that is held when a page or list opens neither moves nor repeats until let go (stick: below 0.25) | `MenuTests` 2 rows (W, stick): PASS, old FAIL. List: `GameplayTests` 1 row, same result |
| R3F-5 no trains after 04:00 | only the difference was wrapped, the smoothed clock stayed on the old day | `PlatformTrain.Step` moves the clock, the delay and the forced delay by the same day | `RailTests` "over 04:00": 05:04 arrives, 05:05 leaves; old: nothing after 04:01 |
| R3F-6 "1,2 km" | one number without `InvariantCulture` | `ShareApp.AppendMetres`. Whole runtime searched twice: source, and IL of the built assemblies. Left: developer overlays, smoke and measuring code, log lines | `ShareTests` 2 rows (German culture; scan of the sources): PASS, old FAIL |
| R3F-7 settings not saved | the exception went into the log only | `GameSettings.SaveFailed`; the options pages say in the hint line "Settings are not saved: disk full or folder write-protected." It goes away with the next save that works | `MenuTests` 1 row: PASS, old FAIL |
| R3F-8 Alt+Tab, Alt+Enter | nothing looked at Alt | `GameInput.WindowsKey`: Tab, Enter and Space do nothing while Alt is held (phone, phone on the bike, menus, lists) | `MenuTests` 1 row: PASS, old FAIL. List and phone: `GameplayTests` 2 rows, same result |
| CL-1 café dark in view during a taxi's fade | the flag of the trip is set before the picture is black | `FtfScreenFade.AnyFull` (a fade that covers everything now), asked in every frame of it | `GameplayTests` 2 rows (a real fade; one black frame): PASS, old FAIL (closed at alpha 0) |
| CL-2 invisible boxes hide the café | the café had its own simple ray | the traffic's sight test, moved unchanged to `IwSight.Blocked`, is used by both | `GameplayTests`: behind an invisible box it stays open: PASS, old FAIL; behind a wall it closes: PASS. `IwTrafficTests` unchanged, 171 PASS |
| CL-3 save of the evening town | the save did not say that the café was open there | a save of the evening or day town notes `night:cafe_hours = open` | `GameplayTests` 2 rows (evening, day; in the café open, in the street closed): PASS, old FAIL |
| CL-4 save in the door | play and load used two different "inside" | one: `Inside()`, up to 0.6 m outside the walls | `GameplayTests` 1 row: PASS, old FAIL |

## Runs in Unity

| Suite | Now | Old runtime files |
|---|---|---|
| GameplayTests | 228 PASS, 0 FAIL | 14 FAIL: the 13 new rows and "FR 01-10 keyboard label" (below) |
| GameplayTests.RunPlayBatch | 0 FAIL | not run |
| MenuTests | 0 FAIL | 5 FAIL = the new rows |
| RailTests | 136 PASS, 0 FAIL | the new row FAILs |
| ShareTests | 127 PASS, 0 FAIL | 2 FAIL = the new rows |
| RideTests / TransitGameTests / CarRideTests / PhoneTests | 118 / 156 / 50 / 135 PASS, 0 FAIL | |
| IwTrafficTests / IwTrainTests / IwBeatTests | 171 / 37 / 27 PASS, 0 FAIL | |
| GameplayTests.RunLoadBatch | **4 FAIL, only because of this tree**: its night scene has no light bake for the open café ("light closed"; `openLight` is empty). Shutters, chairs, lamps, doors, hours and the saves are right in all four rows | |

- Run each suite in an Editor of its own. Several after one another in one Editor without a script reload give false FAILs (Ride, Transit and Car rides hear a destroyed bike of
  the suite before).
- "Keyboard label" failed once, in the Editor whose scripts had just been reloaded: Linux then gave Tab's name as a tab character. In a fresh Editor it passes. Seen with the old
  runtime files, so not from this package; on Windows not checked.

Editor-free: compile check 12 x ok, `check_secrets.py` OK, `Tools/unity/tests`: town_audio 67, audio_math 101, camera_feel 42, looklab 35, mic 64, step_event 30, ui_timing 51 PASS.
`Tools/verify_all.sh` and the audio renders did not run here.

## What the integrator runs

1. `Game.EditorTools.GameAssembler.AssembleAllBatch` (stamp only: nothing it builds has changed). The world stamps stay valid.
2. `Game.EditorTools.GameplayTests.RunBatch`, `.RunPlayBatch`, `.RunLoadBatch`; `MenuTests`, `RailTests`, `ShareTests`, `PhoneTests`, `RideTests`, `TransitGameTests`,
   `CarRideTests`, `Iwatsuki.EditorTools.IwTrafficTests` (each `.RunBatch`).
3. One audio render and `Tools/audio_check_set.sh` (`Assets/FtfAudio` changed: no level, no clip and no timing on purpose; the set must be as before). Row in AUDIO_LOG.
4. `Tools/verify_all.sh`.

Merge: conflicts are likely only in `DECISIONS.md` and `GameplayTests.cs` (rows added at the end of `TestCafeHours`, new `TestKeys`, play phases 20-23).

## Not touched

- CL-2, second half: the gap of about 3 m between the road-works box in the south-west (205.8, -48.3) and the garden fence (203.0, -50.3). It lets the player behind the edge of
  the town. It belongs to the layout; the café is now right from there.
- R3F-8, side remark: after Alt+Enter the row "Window mode" in the options shows the old mode (from the finding; not tried).
- Alt+F4 and the Windows key were not looked at.

## For the tracking files

- HUMAN_TODO (Windows, about 5 minutes): (a) in the evening town, in the main menu and in the station hall: pull the headphones out and plug them in; street, hum, drone and
  station sound must go on. (b) "Mute when unfocused" on, load a save, switch to another window at once: silent until the window is back. (c) Alt+Tab with the phone down, Alt+Enter on a
  menu row: no phone, no row chosen.
- HANDOVER: "A source that has to survive a change of the output device is made known once with `FtfAudioDevice.Keep(source)`; sources whose owner tests `isPlaying` every frame need
  nothing. Test rows press real keys in edit mode with `TestInput` (`Assets/Game/Editor/TestInput.cs`)."
- AUDIO_LOG: one row for the render of step 3.
