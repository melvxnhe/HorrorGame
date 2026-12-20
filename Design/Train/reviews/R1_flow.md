# R1: playthrough flow and realism review (second reviewer)

2026-12-20. Read-only review of the Phase R train ride: BUILD_PROMPT, CONTRACT, the four research notes, `Assets/Game/Runtime/Rail/*`,
`signs.json` / `Tools/world/station/signs.py`, `sounds.json`, `SOUNDS.md`, DECISIONS R-1..R-16, and captures under `Captures/rail/*/views/`.
I walked the journey in my head: town edge -> plaza -> gates -> boards -> charge -> touch in -> platform -> bench -> board -> pull-out ->
cruise -> pull-in -> touch out -> missed stop / low balance / last train -> back to town.
Checked and correct, so not listed: track use (岩槻 1 = Omiya side platform, 3 = Kashiwa island; 東岩槻 1 south = Omiya, 2 north = Kashiwa),
left-hand running, the door side (right at 東岩槻 both ways, left at 岩槻 track 1, matching LCD and "お出口は…"), the 駅名標 neighbour arrows,
fares 157 / 178 / 209, the minimum-fare rule at entry, the gate beeps, the 30 s dwell and door rhythm, and the board minutes at 岩槻.
Line numbers are per file.

## High

1. **High - Dead end at 東岩槻 after the last train back.** `GameAssembler.Rail.cs:53` (edges only for 岩槻), `BenchWait.cs:94`,
   `RideController.cs:225-231`. The last westbound leaves 東岩槻 at 00:24 (岩槻 00:28 minus 3.5 min). The eastbound trains that leave 岩槻 at
   00:22, 00:35 and 00:49 still run, and they put the player at 東岩槻 with no train back and no exit. The bench says "There are no more trains
   today", and in real time the first train is hours away. A missed stop on the last train sends the player through the "no more trains back"
   card into the north plaza of 東岩槻, which is the same trap. Fix: wire `StationEdge` on the 東岩槻 north and south plaza edges (target
   `town`, spawn `fromstation`) and show a short card ("You took a taxi back to Iwatsuki."). At least do this once `Timetable.Next(higashi, 1)`
   is invalid. Another option is to let the bench at 東岩槻 skip to `First(...)` after the service ends.
2. **High - The track-2 side of the 岩槻 island board always says 「本日の運転は終了しました」 / "Service has ended for today."**
   `DepartureBoard.cs:48-53, 67-72` with `RailWiring.FacingTrack`. No run in `iwatsuki_trains.json` uses track 2, so the screen that faces track 2
   never has a row and shows the end-of-service text in red all evening. That is on the very platform the player needs for 東岩槻. Fix: when no
   run of the timetable uses the board's track, leave the screen dark (or blank). Keep the end-of-service text for tracks that have runs.
3. **High - The timed autosave can fire on a train.** `SaveSystem.cs:400-406` (`CanAutosaveNow`), `TickAutosaveTimer`. The brief says "No
   saving on a train". The 10-minute timer still runs in the `train_*` scene and during the 14 s pull-out and the 18 s pull-in, because the mode
   stays `Playing`. A save taken during pull-out or pull-in records the player inside a moving car without the parenting. On load the train
   moves on by the clock and the player drops onto the track bed between the 1.2 m edge walls, with no way up. Fix: make `CanAutosaveNow` (and
   the timer) return false while `RideController.Riding`, while `GameScenes.IsTrain(sceneKey)`, or while `IcCard.Rail.rideStage != ""`.

## Medium

4. **Medium - The bench skip lands on a train at the other platform.** `BenchWait.cs:88-93`. `SkipTarget` takes the next arrival on any track.
   On the 岩槻 island (tracks 2/3) it often jumps to 60 s before an Omiya train on track 1. Pressing again then gives "The next train is due
   soon", so the player waits in real time for the train they wanted. Fix: give `BenchWait` the tracks of its platform (`P1_*` -> 1,
   `Island_*` -> 2, 3; 東岩槻 island -> 1, 2), filter by `st.TrackOfRun`, and name the train in a toast after the fade ("18:47 Local for
   Kashiwa, track 3").
5. **Medium - A successful touch gives no readable feedback.** `TicketGate.cs:83-88`. The fare and balance appear only on a 0.16 x 0.06 m
   display, which cannot be read at 960x540 behind the bleed. Every failure case gets an English HUD line; the OK case gets none. Fix: on OK,
   toast "Balance 1,240 yen." at entry and "Fare 157 yen. Balance 1,083 yen." at exit.
6. **Medium - Express trains stop at 東岩槻.** `RailTimetable.cs:95-100`. `At(i, Higashi)` returns `valid` for every run. The weekday 区間急行
   eastbound at 16:22 and 16:52 then stop at 東岩槻 on the board, on the platform and in a ride ("次は、東岩槻です"). In reality they pass
   (higashi_iwatsuki.md §5). The daytime 急行 (10:15-16:54) are typed `local` in the data, so they stop too. Fix: set `valid = false` at 東岩槻
   when `type != "local"`, and have `RideController.PullOut` take the next stop of the train's type: from 岩槻 eastbound a 区間急行 goes to
   Kasukabe, an unbuilt stop, so the R-10 card applies. Mark the daytime 急行 in `timetable.py`, or log their absence as a DECISIONS row.
7. **Medium - Announcements say 普通; Tobu says 各駅停車.** `PlatformTrain.cs:372`, `RideController.cs:125`. The research (station_and_line.md
   §1, W-NODA) says locals are called 「各駅停車」 in station and on-board announcements; the boards keep 普通. Fix: add
   `RailNames.TypeAnnounceJa` (local -> 各駅停車) for the two subtitle lines. Optionally use Tobu's 「黄色い点字ブロックまでお下がりください」
   instead of 「黄色い線の内側まで」; mark it "(est.)" if no source can be found.
8. **Medium - The 東岩槻 track-1 sign does not name 岩槻.** `signs.py:526` (`h_track_1`, also on the island stairs,
   `StationBuilder.Higashi.Deck.cs:407-415`). On the way back the player looks for 岩槻; the real board (higashi_iwatsuki.md §3, 2008 photo)
   reads 「岩槻・大宮方面」. Fix: change it to `sign_track(out, "h_track_1", 1, "岩槻・大宮", "Iwatsuki, Omiya")` and regenerate.
9. **Medium - The 岩槻 concourse board does not tell the player where 東岩槻 is.** `DepartureBoard.cs:54-61`. One mixed list of 4 rows with no
   direction labels; when one direction has ended, its rows simply disappear. 東岩槻 appears on no board or sign at 岩槻 except the 駅名標 on the
   platform and the fare chart. The real gate boards (station_and_line.md §1) are split by direction and add a stop line 「…まで各駅にとまります」.
   Fix: put a direction tag in front of each pair (上り 大宮方面 / 下り 春日部・柏方面, EN "for Omiya" / "for Kasukabe, Kashiwa"), show
   「本日の運転は終了しました」 per direction, and on the English page add a short stop line for the first eastbound row
   ("Stops: Higashi-Iwatsuki, Toyoharu, ...").
10. **Medium - The "no more trains back" branch leaves the card inside and moves the player without explanation.** `RideController.cs:225-231`.
    The player is put on the plaza outside the gates with `rail.inStation` still set and the fare not charged. The next touch-in gets
    AlreadyInside ("Ask at the staff window"), and the free-side window clears it for free. Fix: in that branch, charge `FareTo(back)` and clear
    `inStation` (as an exit would), and change the card text to say how the player got back (taxi / walk).
11. **Medium - The PASMO has no item definition.** `Assets/Game/Content/items.json` has no `pasmo` entry, so the pockets list shows the raw id
    "pasmo" with no description. The player also cannot check the balance anywhere except at a gate or by spending 1,000 yen at a machine. Fix:
    add `{id: "pasmo", name: "PASMO card", nameJa: "PASMO", description: "IC card. Touch it on the gate reader."}`. In addition, show the
    balance when the player looks at the ticket machine: put it in the idle screen line, or make the HUD prompt read "Charge 1,000 yen
    (card 1,240 yen)".
12. **Medium - No way back from the track bed.** `PlatformTrain.cs:209, 318-329`. The edge wall goes back up when the doors close. A player who
    reaches the track bed is stuck there for good: a load from finding 3, standing in the door threshold on the second close, or a CC push by a
    closing door block. Fix: add one safety net in `PlatformTrain.Step` (or `RailStation`): if not `RideController.Riding` and the player's feet
    are below `PlatformTopY - 0.4` on the track side of an edge, teleport them to the nearest `Spawns/*` platform anchor. On the second door
    close, push a player who stands in the doorway band but outside `Inside` 0.6 m onto the platform.

## Low

13. **Low - The wrong reader gives a misleading message.** `GateReader.cs:11`. Both pads of a lane can be used from either side. Touching the
    `ReaderOut` pad from the free side returns NotEntered: "This card has no entry record. Ask at the staff window." Fix: decide `entry` from the
    player's side of `RailStation.GateLineX` (with `EnterSign`), not from which pad was hit; or set `CanInteract` false on the far pad.
14. **Low - The pull-in looks the track up by direction, not by run.** `RideController.cs:252`. It uses `RailTimetable.TrackOf` instead of
    `st.TrackOfRun(TT.Runs[r.rideRun])`. Today no run uses track 2, but the brief plans "2 for trains that wait". Such a run would make
    `ArriveWithPlayer` fail and lock the player to an inactive car. Fix: use `TrackOfRun`.
15. **Low - With subtitles off, all announcements vanish.** `RailSubtitle.cs:40` copies the English alpha, which is 0 when subtitles are off.
    These lines stand in for voices that do not exist yet, so the door side and "doors closing" then exist only on the LCD. Fix: give the rail
    lines a minimum alpha, or ignore "off" until voices exist. Put the choice in HUMAN_TODO.
16. **Low - The staff window cancels for free even after a ride.** `StaffWindow.cs:21`. It cancels whenever `inStation == st`, even with
    `rideKm > 0` (out to 東岩槻 and back without exiting). That contradicts R-5 ("costs the fare for the kilometres actually ridden"). Fix: cancel
    free only when `rideKm <= 0.01`; otherwise toast "Pay the fare at the fare adjustment machine."
17. **Low - The 東岩槻 westbound board times are probably 1 min early.** `RailTimetable.cs:99`. `dep = iwArr + prevDep` uses the 岩槻 arrival
    (listed time minus 30 s). A train that leaves 岩槻 at 00:28 shows 00:24 at 東岩槻; listed minus 3 min would be 00:25. Fix: base it on
    `iwDep` (`iwDep + prevDep*60`), or record the choice in a DECISIONS row.
18. **Low - The LCD gives the door side only in English.** `RideController.cs:284-286`. The 60000-series LCD gives it in Japanese too. Fix: on
    the Japanese page show 「次は 東岩槻」 / 「まもなく 東岩槻」 with a second line 「右側のドアが開きます」 / 「左側のドアが開きます」.
19. **Low - No sign at the 岩槻 plaza.** `StationBuilder.Plaza.cs`. Nothing at street level says 岩槻駅 / 東口 / 改札口, and the east-stairs
    capture shows a bare stair hall. At dusk the stairs are the only cue. Fix: hang `gates` (改札口 ↑) or a `exit_east` variant over the foot
    of the east stairs, facing the plaza.
20. **Low - No last-train marking.** `DepartureBoard.cs`. Real boards mark the last train. Without a mark, the last trains to 東岩槻 (finding 1)
    give the player no warning. Fix: append 「終電」 / "Last" to a row when its stop equals `Timetable.Last(station, dir)`.
21. **Low - Money dead end at 東岩槻.** `StaffWindow.cs:43`, `FareMachine.cs:53`. With a short balance and no cash, the paid area of 東岩槻
    has no way out (the window says "Use the gate to leave."). With the R-2 money this cannot happen yet. Fix: let the paid-side window settle
    the shortfall from the card's negative balance or let the player out, toast "The staff note the fare owed" (no dialogue).
22. **Low - The station sky can stop matching the clock.** `RailTravel.cs:34` (`CurrentTime` = scene key). Bench skips and rides move the clock
    while the station stays in its evening bake. After a few skips, boards at 22:xx sit under a dusk sky. Fix: when `clockMinutes` crosses the
    town's night threshold, `RailTravel.Go` should pick the night station scene. At least verify how the town handles it.
23. **Low - Stale doc rows.** `Design/Train/SOUNDS.md` signs table: `h_track_1` / `h_track_2` are still "provisional", with the destinations
    swapped (1 = 春日部・柏). `signs.py` (1 = 大宮) and the research agree with each other. Fix: update the two rows (and finding 8).
24. **Low (verify) - Departure boards are blank in the gate captures.** `Higashi_Station_Evening_gates_free_side` and
    `Iwatsuki_Station_Evening_passage_gates` show a dark box. This is likely because the capture does not tick `DepartureBoard.Update`, but
    board legibility has not been checked in any capture. Fix: take one Play-mode capture of a board (free side, 岩槻 evening) through
    `look_check.py`.
