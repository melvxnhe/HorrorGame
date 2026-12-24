# Fix round 3: result (game flow and texts, findings of R2_player and R2_game)

Branch `fr/fix3`, base 12c29e69, 9 commits. **Nothing was run in Unity**: "row" below means a new or changed row in an existing suite that compiles and waits for the
integrator. That the new rows fail on the old behaviour is read from the code, not run. Done here: compile check 12 x ok and key scan OK before every commit; line widths
measured with the real font (Inter); feed ages calculated from the data; `make_inputactions.py` run (its diff is only the new action).

New DECISIONS rows: FR-240 to FR-249, all used. R2P-4 was left alone (the owner decides).

## Findings

| Finding | Cause | Change | Proof |
|---|---|---|---|
| R2P-1 phone in the hand | `Interactor`, the taxi, bus and car directors, the bike and the bench all went silent as soon as the phone was up | the prompt stays: "E  Get in   (puts the phone away)"; E lowers the phone and uses the target with one press. Pad: A belongs to the phone, so "Y  Put the phone away   (Get in)". Phone close up: as before. A prompt without a key ("Locked") is not shown (FR-240) | rows in GameplayTests, TransitGameTests, CarRideTests, RideTests; TownSmoke step `hand`; longest item line 316.2 of 320 units, taxi stand 317.0 |
| R2P-2 timed autosave | the clock stood still in both phone states | only the phone close up stops it (FR-241) | GameplayTests row |
| R2P-3 save on leaving | leaving never saved; train and station taxi neither | "Return to title" and "Quit game" save in the same frame when possible, and the box says so; in a ride it says why not and what is lost; a failed write asks again. Autosave after a train trip and after the taxi from a station (town taxi and bus had one). Within 60 s of play an autosave replaces the last one instead of pushing out the previous (FR-242). The pause page already had "Last saved: ..." | rows in GameplayTests, MenuTests; TownSmoke step `leave`; RailSmoke checks the saves after the trip and the taxi |
| R2P-5 riding keys | no line named them; the pad's left stick did nothing | first bike and first scooter ride: keys on the prompt line for 6 s, once per save, from `KeyLabel`. Left stick up pedals, down brakes (from half way on), beside the triggers (FR-245) | RideTests (maths, bindings, hint, play phases with a virtual pad), ShareTests; checks in the TownSmoke steps `bike` and `scooter`; longest line 313.6 of 320 |
| R2P-6 slip at 20:12 | placed in evening and night | night scene only, in `cafe.json` and its generator (FR-249) | GameplayTests content row |
| R2P-7 feed ages | fixed text "40m" in the data | every clip has a posted day and time, the age follows the game clock (FR-246) | PhoneTests rows; at 17:58 they read 12m to 2d, and every night picture was posted in the evening or at night |
| R2P-8 map button | "Destination" in the hand answered neither mouse nor A | not shown in the hand; the card says "Hold RMB to choose" with the player's own key (FR-247) | PhoneTests row |
| R2P-9 first card | the option it names could only be reached after the title picture | "Reduce screen effects" is a row on that card and works at once (FR-248). Found on the way: "Continue" could be there from the first frame, because the 5 s ran from the start of the program; fixed | MenuTests row, TownSmoke first-card check |
| R2P-10 Noriba | "¥200" and three patterns of port names | "200 yen"; "Coin park, Route 122 west / east", "Coin park, Pref. Road 2" (FR-244) | ShareTests, PhoneTests rows |
| R2P-11, R2P-13 save texts | brackets inside brackets; a bare "0:42" | plain sentence with a comma; "42 min played" | MenuTests rows |
| R2P-12 playtest paper | start 18:40, night light "at once" | 17:58; the light changes at the next load, and how to cause one | text only |
| R2G-1 load in place | objects without a key in the save were skipped | they go back to the state the scene started with (FR-243) | GameplayTests row |
| R2G-2 empty rental | `CanReturnNow` is also true for a stranded scooter, every text read it as "in a slot" | own lines on getting off, in the app, for the photo and on the receipt: the ride can end there, the meter runs until then (FR-244). The rule did not change | rows in ShareTests, PhoneTests |

## Batches for the integrator, in this order

1. Merge `fr/fix3`. Likely conflicts: `DECISIONS.md`, perhaps the test files. No world build, no bake, no `ConfirmWorldBatch`: no file of a world stamp changed.
2. `Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch` (town and rail scenes). It is needed for two things: the new row on the first card (R2P-9)
   and the slip that leaves the evening scene (R2P-6). The changed menu, phone and content files also change the assembly hash, so `GameSceneChecks` refuses the old scenes.
   Until then the card keeps its old text (the code looks whether the row exists).
3. `Tools/test_all.sh`: new or changed rows in `gameplay`, `gameplayplay`, `menu`, `phone`, `ride`, `rideplay`, `share`, `transitgame`, `car`. No row of `rail` changed, its code did.
4. `Tools/game/ui_stress.sh`. New pages: `hud_prompt_hand`, `hud_prompt_hand_pad`, `hud_hint_ride`, `hud_hint_ride_pad`, `hud_hint_scooter_pad`, `phone_inhand_map_none`,
   `phone_share_stranded`, `phone_share_stranded_photo`. Changed: `fl_notice`, the map in the hand, Noriba, the leave box.
5. New dev build: `Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev`, then `Tools/game/town_smoke.sh` (new steps `hand` and `leave`) and
   `Tools/game/rail_smoke.sh` (it now writes its saves to its own folder).

| Finding | Needs in Unity |
|---|---|
| R2P-6, R2P-9 | batch 2, then the build |
| R2P-12 | nothing |
| all others | code and data read at run time: batch 2 for the stamp, then the build |

## What a tester should look at

- Call a taxi from the map and keep the phone in the hand: the line at the door, one press of E, no second press. The same at a door, an item, the bike, the bus. With a
  pad: Y first, then A.
- Pause, "Return to title", then Continue: the same place. Once on foot, once in a taxi (the box must say why not).
- Get out of a taxi and quit within a minute: "Previous autosave" must still be the one from before the ride.
- First bike ride with the pad: push the left stick, it rides; steering with the stick held slightly up or down must neither pedal nor brake. Half way as the threshold is
  a guess and not tried by hand.
- First launch with empty settings: the switch on the first card works before the title picture comes, "Continue" appears after 5 s.
- Ride a scooter until the battery is empty, away from a port: read the line, end the ride in the app, read the receipt.
- Save, open doors and switch lights, load that save without leaving the scene: doors and lights as saved.

## Seen, not changed

- Closing the window or Alt+F4 does not save; only the two menu entries do.
- The save list calls the places after a ride "Bus" and "Taxi".
- The autosave after a train trip can be written while the player still stands on the platform edge; the rescue from the track bed covers such a load.
- A key rebound to one with a very long name can still end a prompt in "...".
- An evening that runs past 20:12 without a load has no slip. The slip's time and the note "we close at 19:00" are the story's.

## Lines for the tracking files

- **HANDOVER.md**, traps: "A new prompt outside `Interactor` asks `TransitCommon.PromptAllowed` and `Interactor.UsePressed`, so that it works with the phone in the hand
  (FR-240). An object state added to a scene needs nothing for loads in place: `SaveSystem.NoteStartStates` takes it at the start (FR-243)."
- **HANDOVER.md**, content: "`feed.json`: `posted` is a day and time of the town's calendar; a picture taken in the dark needs an evening or a night."
- **HUMAN_TODO.md**: pad in the hand: left stick on the bike and scooter (threshold), and whether "Y  Put the phone away   (Get in)" is understood. R2P-4 is still open.
- **LEDGER.md**: R2P-1 to R2P-3, R2P-5 to R2P-13, R2G-1, R2G-2 fixed in round 3, Unity runs open.

## Not run

All Unity suites, the UI stress pages, the scene assembly, the build, both smoke runs. `verify_all.sh` as a whole (no `docs/`, only LFS pointers in this worktree).
