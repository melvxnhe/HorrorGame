# R1 code review (correctness): Phase R, the train ride

Reviewer: Helper 4. Date 2026-12-20. Scope: `Assets/Game/Runtime/Rail/*.cs`, `Core/GameScenes.cs`, the rail parts of
`SaveData.cs`, `SaveSystem.cs`, `GameState.cs`, `MenuController.cs`, and `Assets/Game/Editor/Rail/*.cs`. Read-only review.
The offline compile check (`/home/user/cc.sh`) is clean for Game and Game.Editor. I did not run Unity. The things already checked in
Unity (scene builds and bakes, RailTests 50/50, RailSmoke 48/48) are not argued again here. Line numbers count within each file.

Summary: 3 high, 6 medium, 7 low.

## Findings

1. **HIGH: the ride back can put the player inside a hidden car (the player object is disabled, then dropped onto the track).**
   `RideController.cs:260` (`pt.Car(r.rideCar) ?? pt.Car(2)`) with `PlatformTrain.cs:297`.
   `RideBack` (`RideController.cs:206-243`) picks the next train back, but that train can have a different consist from the
   train the player rode out on. The timetable has 5-car runs in both directions (20 eastbound, 17 westbound). Example: the
   player rides westbound from 岩槻 in car index 4 of a 6-car set and gets the 七里 card; the train back is a 5-car set. In that
   set `Spawn` hides car 4, but `Lock` still parents the player to it. The player then sits under an inactive parent: the walking
   rig and its camera are off and the screen goes black for up to `secs + 20` s. After that, `Unlock` leaves the player where the
   hidden car was, which is the coupler gap on the track bed, and the train leaves.
   Fix: in `PullIn`, map the car to the run's consist. If car 4 is inactive, use the car in the same slot (index 5 for a 5-car set,
   see `Spawn`). Otherwise use the nearest active car. Also never `Lock` to a car with `!activeInHierarchy`.

2. **HIGH: soft-lock at 東岩槻 after the last train west.** `BenchWait.cs:83-94`, `GameAssembler.Rail.cs:52`.
   The last westbound train leaves 東岩槻 at 00:25. Eastbound trains still arrive there until 00:52, from the 00:28-00:49 departures
   at 岩槻. The 東岩槻 exits lead nowhere (R6, no `StationEdge`). Riding on east only brings the player back (the `RideBack` branch
   with no train back sends them to 東岩槻 `north`). `SkipTarget` searches only the current service day, so after 00:52 the bench
   says "no more trains today" and never skips past 04:00. Since the clock runs at real time (`GameClock`), the player waits about
   4.5 real hours or reloads a save. The same applies to anyone still at 東岩槻 after 00:25.
   Fix: when no arrival is left today, `SkipTarget` should return the first arrival of the next service day: `First(...)` plus
   `RailTimetable.Day`, minus `now`, minus lead. Then the clock moves past 04:00 and wraps correctly in `Service()`. Optionally, also
   offer a fade back to the 岩槻 plaza at the 東岩槻 taxi rank after the last train (needs a DECISIONS row).

3. **HIGH: about 1.2 MB of GC garbage every 0.25 s from the departure boards.** `RailStation.cs:22`, `RailTimetable.cs:67`,
   `DepartureBoard.cs:46,85`.
   `RailStation.Timetable` calls `RailTimetable.From(timetableJson)` on every access. That reads `TextAsset.text`, which builds a new
   string from a new byte copy on every call (the JSON is 52 KB, so about 156 KB per call). It then compares the whole 52 KB string
   with the cached one. Each of the 8 岩槻 boards does this at least once per 0.25 s in `Collect`, and once more per row in
   `Compose`. All boards share the same `nextCheck` phase, so the garbage lands in one frame. This breaks the "0 GC per frame"
   item in the definition of done and will cause GC spikes on the platforms.
   Fix: parse once in `RailStation.Awake` (`tt = RailTimetable.From(timetableJson)`) and return the field. In `From`, key the cache
   on the `TextAsset` instance (or its instance ID), never on `.text`. Also, `RailTimetable.Upcoming` (`:126`) sorts with a lambda,
   and `List.Sort(Comparison)` allocates a comparer on Mono. Use a static `IComparer<Stop>` or an insertion sort, since there are
   at most 40 rows.

4. **MEDIUM: the game can autosave while the player is locked to a moving train or in the carriage.**
   `SaveSystem.cs:400-407` (`CanAutosaveNow`), `RideController.cs:75-85`.
   `Lock` does not change `GameMode`, so the timed autosave or a story `RequestAutosave` can write a save during the 14 s pull-out
   or the pull-in. Such a save has `rideStage == ""` and the player's world position on the moving car, which is outside the
   platform edge walls. Loading it leaves the player on the track bed. Saves in the carriage are also allowed. That goes against
   the build prompt §5 ("No saving on a train; quitting mid-ride resumes on the departure platform"), and nothing implements the
   resume on the departure platform.
   Fix: make `CanAutosaveNow` return false when `RideController.Riding` is set or `GameScenes.IsTrain(sceneKey)` is true, and keep
   the pending request until the ride ends. Alternatively, have a `SaveSystem.Capturing` handler rewrite a ride-in-progress capture
   to the departure station with `arriveAt = "p1"` or `"island"`.

5. **MEDIUM: a load in the same scene during a ride is not handled.** `RideController.cs:111-138, 247-269`.
   The pause menu works while `Riding`. Loading a save of the same scene key goes through `SaveSystem.ApplyInPlace`, and
   `RestoreFrom` then teleports the player while they are still parented to the moving car. The player keeps riding, and 14 s
   later `PullOut` takes them into the carriage with the old ride state. `PullIn` keeps a stale `r` reference after
   `GameState.Adopt`, so its `r.rideStage = ""` writes to the discarded data.
   Fix: subscribe to `SaveSystem.Instance.Restored` (or `GameState.Reset`). In the handler call `StopAllCoroutines()`, unparent
   (`Unlock`), and set `busy = false`. Read `IcCard.Rail` again after every yield.

6. **MEDIUM: the staff window cancels a ridden entry for free (fare evasion; contradicts R-5).** `StaffWindow.cs:21`.
   The paid-side branch cancels any entry made at this station, including one with `rideKm > 0`. Example: 岩槻 → 七里 card →
   back to 岩槻, where the gate wants 178 yen and the window lets the player out for nothing. R-5 says the window cancels only an
   entry that "did not ride". The free-side branch (`:39`) also clears any entry, which turns the "no trains back" exit (item 12)
   into a free ride.
   Fix: require `IcCard.Rail.rideKm <= 0.01f` for the free cancel. Otherwise send the player to the fare adjustment machine (HUD
   line) or charge `FareTo` from the card. In `CancelEntry`, also reset `rideKm`.

7. **MEDIUM: the pull-in has no recovery path when the train cannot be shown.** `RideController.cs:252-261`,
   `PlatformTrain.cs:163`.
   `PullIn` finds the track with `RailTimetable.TrackOf(station, dir)`, but `PlatformTrain` collects its stops with
   `RailStation.TrackOfRun(entry)`. These agree today, but the build prompt plans track 2 for trains that wait. When they differ,
   `ArriveWithPlayer` only logs a warning and returns. `PullIn` still calls `Lock` on a car of whatever train is shown (it may be
   inactive, as in item 1), waits up to `secs + 20` s and then unlocks there. If `pt == null`, the player is left at the
   carriage-space position from the save. `TT.At(r.rideRun, ...)` throws when `rideRun` is out of range, for example in a save from
   a build with a regenerated timetable. Then `rideStage` stays `"pullin"` and the load fails the same way every time.
   Fix: use `st.TrackOfRun(TT.Runs[r.rideRun])`. Have `ArriveWithPlayer` return bool. Check the range of `rideRun`. On any failure,
   clear the ride state and teleport to the platform `RailSpawn` (`p1` / `island`) instead of locking.

8. **MEDIUM: the bench and ride-back fades may not hold black.** `BenchWait.cs:111,117`, `RideController.cs:222-234`.
   `FindFirstObjectByType<FtfScreenFade>()` returns either the `GameSession` fade (DontDestroyOnLoad, present after the first rail
   travel) or the scene's `RigSwitcher` fade, and which one is not defined. `FtfRigSwitcher.Update` writes `fade.Alpha = seq.Alpha`
   (0) every frame. During `BenchWait`'s `hold` loop and `RideBack`'s two `WaitForSecondsRealtime(3f)` waits, no code sets the
   alpha again. So the screen pops back to clear: the trains visibly respawn after the bench skip, and the R-10 "card" shows over
   the moving carriage. After that, `GameSession` fades out again from 0, so there is a visible flash.
   Fix: drive `GameRoot.I.switcher.fade` and set the alpha every frame of the hold, or use `Max` in `LateUpdate` the way
   `SaveSystem`'s save-point ritual does. Do not use `FindFirstObjectByType`.

9. **MEDIUM: the night opening drone plays again on every rail scene switch.** `RailScenes.cs:298-301`
   (`FtfAmbienceController` with the night profile and a `droneAnchor`).
   S§4.2 says the night drone plays once, at t = 0. A night ride loads three scenes (station, carriage, station), and each load
   plays the drone again and restarts the bed after a 5.5 s gap. The outdoor town bed also plays inside the closed carriage.
   Fix: on rail scenes, set `droneAnchor = null` and use a profile without the drone, or skip the drone when the scene was reached
   by `RailTravel` (the `rail.arriveAt` path or a flag). Make the carriage profile match the carriage, or log the choice in
   DECISIONS.

10. **LOW: `Unlock` runs before the fade, so the player drops out of the moving car.** `RideController.cs:132-133`.
    After 14 s the car is doing about 8.6 m/s. Once `Unlock` turns the CharacterController back on, the car slides away under the
    player during the 0.6 s fade-out, in view. If `RailTravel.Go` returns false (a load already running), the player stays on the
    track bed and `busy` stays true, so no further ride is possible in that scene.
    Fix: call `Go` while the player is still locked, since the scene is replaced anyway. Unlock and reset `busy` only when `Go`
    returns false. Do the same for the `Go` calls in `Cruise` and `RideBack`.

11. **LOW: the unscaled-time coroutines keep running under the pause menu.** `RideController.cs:223-238`, `BenchWait.cs:112-119`.
    These coroutines run on unscaled time. If the player pauses (timeScale 0) during them, `RideBack` still loads the next scene
    while paused. The mode is `Paused`, so `RailTravel.Go` does not switch to Scripted, and the pause menu may be left open over
    the new scene. `BenchWait` still moves the clock.
    Fix: wait while `GameRoot.I.Mode == GameMode.Paused` inside these loops.

12. **LOW: when no train runs back, the card stays inside the paid area while the player stands on the free side.**
    `RideController.cs:225-231`.
    The player is spawned at `fromtown` / `north` with `inStation` still set. They skipped the exit gate, and the next entry
    shows "AlreadyInside".
    Fix: charge the fare on the card here (`IcCard.Exit` with the ridden km), or spawn on the platform (`p1` / `island`).

13. **LOW: smoothing error at the 04:00 service-day wrap.** `PlatformTrain.cs:183`.
    `diff` is wrapped by ±Day, but the smoothing line uses the raw `now - tLocal`. At the wrap that is about -86 400, so `tLocal`
    jumps by about -2 900 s for one frame before the jump branch resets it. No train runs at 04:00, so nothing is visible today.
    Fix: use `tLocal += dt + diff * (1 - exp(-dt/0.5))`, with `diff` being the wrapped value.

14. **LOW: every scene switch is shown as a save.** `SaveSystem.cs:552` with `RailTravel.Go`.
    `ApplyInPlace` sets `RunSave` to the transit capture (kind Auto, `savedUtc` = now), which is never written to disk. After every
    station or carriage switch, the pause menu says the game was autosaved just now. A player who quits on that basis loses
    progress.
    Fix: have `RailTravel` mark its capture (for example `placeName = "__travel"`), and in `ApplyInPlace` keep the previous
    `RunSave` for such captures.

15. **LOW: the PASMO takes one of the 6 pocket slots, and `Lift` can push old saves past the limit.** `IcCard.cs:47`.
    Every existing playthrough loses a pocket slot. A save with full pockets ends up with 7 items, more than `PocketLimit`.
    Fix: either leave the card out of the limit (keep it out of `pockets`, or skip it in `PocketsFull`), or log a DECISIONS row
    and check that `PocketsView` handles 7 items.

16. **LOW: small allocations during the cruise.** `RideController.cs:307`.
    `StartCoroutine(SecondClack(...))` allocates a coroutine and a `WaitForSeconds` for every rail joint (about one per second at
    speed).
    Fix: use a float countdown checked in the cruise loop.

## Rule checks (CLAUDE.md), all pass
- One AudioListener per scene: `RailRuntimeBuilder` removes the rig's listener and adds the single `FtfListenerFollower` (rule 3).
- Footsteps come only from `FtfHeadBob`. While locked, the controller is off and `cc.velocity` is 0, so no steps fire while riding.
- Fog is set false in `RailScenes.Build`. The only spot lights are fixed plaza lamps; there is no flashlight.
- Scenes are generator output only. `RailCapture` opens scenes but never saves them.
- No story text, no Tobu logo, no business names found in the runtime strings.
- The Game runtime does not reference `UnityEditor` or `Game.EditorTools`. `RailSmoke` ships in the runtime but only runs with
  `-railSmoke`.
