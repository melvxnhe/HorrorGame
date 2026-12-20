# R1 answers: what the lead did with every review finding

2026-12-20. Reviews: [R1_code.md](R1_code.md) (correctness, 16 findings) and [R1_flow.md](R1_flow.md) (playthrough and realism,
24 findings). "Fixed" items are checked by RailTests and the scripted ride `Tools/game/rail_smoke.sh` (results in the R2 section of
HANDOVER "Phase R" and in AUDIO_LOG / LOOK_LOG). DECISIONS rows R-17..R-23 carry the choices.

## Correctness review (R1_code.md)

| # | Sev | Answer |
|---|---|---|
| 1 | high | **Fixed.** `PullIn` picks the nearest active car (`ActiveCar`); `Lock` refuses an inactive car; any failure goes to `Recover` (platform spawn). |
| 2 | high | **Fixed.** Bench skips to the first train of the next service day; 東岩槻 taxi stand (R-19). |
| 3 | high | **Fixed.** `RailStation` caches its timetable; `RailTimetable.From` is keyed on the TextAsset instance, never on `.text`; `Upcoming` sorts with a static comparer. |
| 4 | medium | **Fixed.** `SaveSystem.RideInProgress` blocks autosaves (R-18). |
| 5 | medium | **Fixed.** `RideController` listens to `SaveSystem.Restored`: a load during a ride stops the coroutines, unlocks and clears `busy` (ignored in the first second of a scene, which is the travel save itself). |
| 6 | medium | **Fixed.** Staff window cancels for free only without a ride; after a ride it names the fare and sends the player to the gate. `CancelEntry` resets `rideKm`; the free-side clear uses `SettleWithoutGate`. |
| 7 | medium | **Fixed.** Track by `TrackOfRun`, `ArriveWithPlayer` returns bool, the run index is range-checked, failures recover to the platform. |
| 8 | medium | **Fixed.** Bench and ride-back hold black through the rig switcher's fade in `LateUpdate` (the SaveSystem ritual pattern). |
| 9 | medium | **Fixed** at runtime, no scene rebuild: after a travel load the ambience profile copy has no drone and starts the bed at once; carriage bed -10 dB (R-21). |
| 10 | low | **Fixed.** The carriage load starts while the player is still locked; unlock only if the load is refused. |
| 11 | low | **Fixed.** Pull-out counts game time; bench and ride-back waits stop while the game is paused. |
| 12 | low | **Fixed.** No train back: the card is settled for the km ridden and a taxi takes the player to the town (R-19). |
| 13 | low | **Fixed.** Smoothing uses the wrapped difference. |
| 14 | low | **Fixed.** Travel captures are marked `__travel` and keep the "last saved" line (R-18). |
| 15 | low | **Declined** (R-22): the card takes a pocket slot; no save can hold 6 items yet. |
| 16 | low | **Fixed.** Second bogie clack is a countdown, no coroutine. |

## Flow and realism review (R1_flow.md)

| # | Sev | Answer |
|---|---|---|
| 1 | high | **Fixed** (R-19): taxi stand at the 東岩槻 north plaza, bench skip to the first train, taxi after a passed last stop. |
| 2 | high | **Fixed.** A platform board whose track no run uses stays dark (岩槻 track 2). |
| 3 | high | **Fixed** (R-18). |
| 4 | medium | **Fixed** (R-13): the bench only counts its platform's tracks and names the train after the fade. |
| 5 | medium | **Fixed.** A successful touch shows "Card balance ... yen." / "Fare ... yen. Card balance ... yen." |
| 6 | medium | **Fixed** (R-20): expresses pass 東岩槻; boarding one eastbound leads to 春日部 (passed-stop card). Daytime 急行 typed local in the shared data: noted in R-20. |
| 7 | medium | **Fixed.** Announcements say 各駅停車 (`RailNames.TypeAnnounceJa`); the yellow-line wording stays (no source for Tobu's exact phrase). |
| 8 | medium | **Fixed.** `h_track_1` reads 岩槻・大宮方面 / "for Iwatsuki, Omiya" (signs.py, PNG regenerated). |
| 9 | medium | **Declined** (R-23): rows already name the destination; the concourse board keeps its 4 rows. |
| 10 | medium | **Fixed** (see code #12). |
| 11 | medium | **Fixed.** items.json entry "IC card"; balance shown on every touch (flow #5). |
| 12 | medium | **Fixed.** `RailStation` puts a player found on the track bed beside a platform back on the nearest platform (not while riding). |
| 13 | low | **Fixed.** The player's side of the gate line decides entry or exit, not the pad. |
| 14 | low | **Fixed** (code #7). |
| 15 | low | **Deferred** to Melvin (HUMAN_TODO H43): rail subtitles follow the subtitle setting. |
| 16 | low | **Fixed** (code #6). |
| 17 | low | **Declined** (R-23): 岩槻 arrival - 3 min is the measured run time. |
| 18 | low | **Fixed.** Japanese LCD page adds 右側 / 左側のドアが開きます. |
| 19 | low | **Deferred** (R-23): needs a station rebuild and re-bake. |
| 20 | low | **Fixed.** The last train of the day carries 終電 / "Last" on the boards. |
| 21 | low | **Declined** (R-23): cannot happen with the placeholder money. |
| 22 | low | **Declined** (R-23): same rule as the town. |
| 23 | low | **Fixed.** SOUNDS.md rows updated. |
| 24 | low | **Fixed.** RailCapture poses the boards at the shot's clock; two board shots added (`board_free`). |
