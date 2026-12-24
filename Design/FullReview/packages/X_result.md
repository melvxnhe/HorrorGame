# Package X: result (the joins between the packages)

Branch `fr/x`, base 45840d1b. **No Unity test was run** (build brief): the batches below are the integrator's. Done here: compile check 12 x ok and key scan OK before every
commit; `check_credits.py` OK; `audio_levels.py` on a scratch copy with the real clips (all 58 levels, both crossing passes and the imports PASS, the stored scene gains
FAIL until the scenes are patched, see batch 2); `restore_cafe_ids.py --check` and the log guard of `rail_smoke.sh` tried on made-up cases.

New DECISIONS rows: FR-120 (phone sounds), FR-121 (one loop fade), FR-122 (EmojiOne rows gone).

## Asks

| Ask (from -> to) | State | How | Check |
|---|---|---|---|
| Stick sensitivity and invert in `LookDegrees` (F, G) | done | own values for the pad's stick, the mouse keeps its own | F's MenuTests rows, which failed without it |
| `IwDrawDistance.SetDistances` in `ApplyQuality` (F, H) | done | from `PropDistances[q]` | F's row |
| Version label, `d.buildId` = `BuildInfo.Label`; `SceneLoadLog.Begin()` before every load (H) | done | `MenuController`, `GameSession`, `SaveSystem`; `RailTravel` loads through `GameSession` | MenuTests "FR X the corner of the menu ..."; GameplayTests region FR X |
| Bike look through `GameInput.SmoothedLook` (C, G) | done | `BikeRider.LookStep`; the scooter uses the same | RideTests |
| `RideHold` in "Hold to skip" (G) | done | `CarRideDirector.TickSkip`; 0 at the end, when let go, on a load and when the ride breaks off | CarRideTests, 2 rows (02-15) |
| `BenchWait` key names, arrival notice after the fade, `SpawnFromTown` x 1.2 (G, B -> A) | was done | package A | - |
| Rail loads through `GameScenes.AtClock` (G -> A, "can") | not done | A's `RailTravel.TimeIn` gives the same answer | - |
| Amounts through `IcCard.YenEn` (B) | done | taxi stand, last-train line, bus and taxi lines, plates; `IcCard.Raise` runs for a bus fare | RailTests "amounts through YenEn" reads five more files |
| `EnterStation` through `RailTravel.Go(..., minutes)` (A, D) | done | phone, reservations and the scooter's meter now hear the two minutes; `rail.townTime` has no writer left and stays for the save format | RailSmoke, taxi step |
| Skip before the trip's capture (C, J) | was done | `RailTravel.Go` | - |
| `rail_smoke.sh` with the log guard (H) | done | exit code 3 = every check passed, but there is an exception; time limit 40 min instead of 30 | fake player: 0 and 3 |
| RailSmoke: gate through the `Interactor`, step back, way up, board text (B) | was done | package A (`Gate`, `WalkUp`, `Boards`) | - |
| RailSmoke: taxi to the station ends on the plaza (D) | done | `TaxiToStation`: call at the museum, ride, pay, get out, plaza, 2 minutes on the clock and heard | itself |
| Phone sounds, 11-14 option (a) (K) | done | `PhoneAudio`, made at run time: up, down, a tap on every button outside the messenger (the texting window stays silent, S§6.1) | PhoneTests, 3 rows |
| One loop fade instead of twins (C, D) | done | `TransitAudio.Run` for all five; `BikeAudio.Run` is gone. Corrected in fix round 2 (X-C1): a glide of 20 ms time constant, about 0.1 s to silence at every level | RideTests (play) |
| One speed formula, one "can one get on here" rule (J) | done | `MapLocation` uses `RailLayout.CruiseTop`; the plates use `IwBusTimetable.Boardable` | existing rows |
| Honcho 3-chome names only buses one can get on (D, J) | was done | package J | - |
| `restore_cafe_ids.py --check` in `verify_all.sh` (H) | done | exit code 2 = "not checked". Also fixed: a later scene without its bake file turned a lost link into "not checked" | tried on scratch scenes |
| EmojiOne rows (H, K) | done | CREDITS.md, credits.txt | `check_credits.py` |
| `extract_jp_font.py` licence cut (K) | done | it wrote an empty licence; now to the end mark, and it stops when there is none | same words as the committed `OFL.txt` |
| Café loops in `audio_levels.json` (E) | done | fridge R_E - 7.3, air R_E - 7.2; the phone rows read the gain from `PhoneAudio` | `audio_levels.py` |
| CREDITS rows: 40 station signs, share sign atlas, scenery (B, C, A) | done | the scenery row was there | `check_credits.py` |
| `UiStressTest`: clip by a `Mask` (J) | done | - | the run |
| `UiStressTest`: pages with a pad (G) | done | F had three menu pages; new: prompt, first hints, pockets, inspect, taxi list | the run |
| `UiStressTest`: map with the taxi card (D) | done | the old pages put a text on the button by hand; now the app draws line, width, green pin and route; new: the wait, and with the phone in hand | the run |
| `UiStressTest`: 8 pocket rows, two announcement lines (G, B) | was done | package F | - |
| Row for damaged saves on the load page (G -> F, optional) | done | "Slot 2, Cannot be read" (or "From a newer version"), can only be deleted, after the question; "Load" is in the main menu when there is one | MenuTests "FR X load page"; page `load_damaged` |
| Old rows that cannot fail (H) | done | removed in RideTests, GameplayTests (2), PhoneTests, IwTrafficTests; H's strict rows stay | - |
| Receipt dates through `IwCalendar` (G -> D) | was done | `TransitMath.DayText` | - |
| Riding captures bike and scooter (C -> H, 04-17) | **not done** | need play mode and pictures; nobody has built them. By hand: batch 6 | - |
| Cars pass a taxi that stands at the kerb (D -> E, 05-6 step 2) | **not done** | E declined: a change in the shared traffic sim, no join | - |
| Distance on the map card while the green taxi route shows (D -> J, optional) | **not done** | the card names the destination, and the distance is the destination's | - |

## Batches for the integrator, in this order

1. Merge `fr/x`. Expect conflicts only in `DECISIONS.md` (keep all rows).
2. If `PatchTransitBatch` and `PatchTrainsBatch` have not run since the merge of D and E: run them. The committed town scenes still store the old gains (21 lines in `audio_levels.py`).
3. `Game.EditorTools.GameAssembler.AssembleAllBatch` **again**: this package edits menu, phone and assembler files, so every scene counts as stale (`AssemblyStamp`).
4. `Tools/test_all.sh`. New or changed rows: menu, gameplay, phone, ride, car, rail, transitgame, traffic, rideplay.
5. `Tools/game/ui_stress.sh <round>`; look at the 11 new pages (`load_damaged`, `hud_prompt_pad`, `hud_hint`, `hud_hint_pad`, `hud_hint_map_pad`, `pockets_8_pad`, `inspect_keep`,
   `inspect_pad`, `transit_menu_pad`, `phone_map_taxi_wait`, `phone_inhand_map_taxi`) and at `phone_map_taxi_call`, `_coming`, `_here`.
6. `Game.EditorTools.GameBuild.BuildLinux -ftfDev`, then `Tools/game/rail_smoke.sh` (up to 40 min).

## What a tester should look at

- Pad: stick sensitivity and "invert Y" in Options change the stick only, on foot, on the bike and in the car.
- Phone by ear: cloth when it comes up and goes away, a quiet tap in map, feed, share app and dock; nothing in the messenger, and nothing when a menu opens over it.
- Car lift: hold the key at "Hold to skip"; the ring fills and is gone after the skip.
- Bike and scooter: sounds start and stop without a click; with mouse smoothing on, the look feels as on foot.
- Bottom left of the menu: version and commit on one line.

## Lines for the tracking files

- **HANDOVER.md** (checks): "`verify_all.sh` also checks the bake links; 'NOT CHECKED' means that the LFS files are missing. `rail_smoke.sh` returns 3 when every check passed but the log has an exception."
- **HANDOVER.md** (Phase C): "The phone's sounds are `PhoneAudio`, added by `PhoneController` at run time. A new button taps by itself; other presses call `phone.Tap()`; nothing in the messenger."
- **HANDOVER.md** (audio): "Loops of a ride fade through `TransitAudio.Run`, the one helper for bike, scooter, car, taxi and bus."
- **HUMAN_TODO.md** (question, 11-14): "Do you like the phone's handling sounds (up, down, tap)? To take them out: empty `PhoneController.Sound`." Listening: the phone, and the bike's loops as they start and stop.
- **AUDIO_LOG.md**: "FR X, computed, no render: cafe_fridge -38.4 LUFS = R_E - 7.3, cafe_air -38.3 = R_E - 7.2; phone R_E + 2.0 to + 2.8. Loops of all rides: glide of 20 ms time constant (`TransitAudio.Fade`, FR-121)."
- **LEDGER**: 11-14 done as option (a); the joins that 11-11, 02-15, 02-19 and 15-12 waited for are in; 04-17 captures and 05-6 step 2 open.
- **CLAUDE.md, README, LOOK_LOG**: nothing.
