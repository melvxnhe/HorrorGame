# Package A: Rail ride and waiting (runtime)

Findings: 01-1, 01-9 (= 13-14), 13-3, 06-3, 06-5, 06-7, 06-8, 06-10, 06-14, 06-16 (smoke part), 06-17, 11-2, 11-6, 11-7, 11-11 (PlatformTrain part), 13-2 (use the clock),
03-9 (skip calls), 13-10 (RailSpawn part).

**Owns:** `Assets/Game/Runtime/Rail/`: RideController, RailTravel, BenchWait, TrainSeat, PlatformTrain, SceneryStrip, RailSounds, StationRoom, StationEdge, TaxiStand, RailSpawn, RailLayout, RailSmoke;
`Assets/Game/Editor/Rail/CarriageBuilder*.cs`; `Tools/world/station/scenery.py`; `Tools/game/rail_smoke.sh`. Everything else in the Rail folders is package B.

**Seams and notes**

- `GameScenes.TimeForClock(clock)` (already there, FR-2) replaces "keep the time the player came with" wherever a rail scene or the town is loaded. Check
  what `rail.townTime` is still needed for, and that a ride that crosses 19:20 or 04:50 loads the right town and station (station scenes: evening / night only, day -> evening).
- Time skips go through `GameState.SkipMinutes(minutes)` (already there), so phone and scooter hear them.
- 11-7: `FtfAmbienceController.SetBedOffset(db)` exists now; package E calls it for indoor zones through `IwIndoorZone.bedOffsetDb`. In the station scenes there may be no
  `IwTownSoundscape`: use the call from StationRoom there, and make sure the two never fight.
- 01-1: the guard must also cover the menu's "return to title" and a second load request.
- 06-3 needs new art from scenery.py (Python only, no Blender): write the generator and its parameters; generate the textures into your worktree with real files
  (`git lfs` handles new PNGs on commit) and look at them.

DECISIONS numbers: see the FR table head for block A.
