# Package S: a scripted end-to-end run of the town, seam checks, pictures from the saddle

Findings: 15-2 (nothing plays the town from the menu to a save), 13-18 (no test puts the player into one system and presses keys for another), 04-17 (no picture taken while riding).

**Owns:** `Assets/Game/Runtime/Perf/TownSmoke*.cs`, `Tools/game/town_smoke.sh`, `Assets/Game/Editor/RideCapture.cs`, `Tools/game/ride_shots.sh`, `Captures/ride/`;
the regions `// ---- FR S` in RideTests, ShareTests, TransitGameTests and RailTests; the `townsmoke` line in `Tools/test_all.sh`.

- `Game.TownSmoke`: switch `-townSmoke`, only in a build with the dev tools, never part of a scene, own folder for saves and settings. Real input for every use; teleports between places.
- Seams of 13-18: what the smoke runs do not play, as rows in the existing suites. No new suite.
- Riding pictures: play-mode batch in the Editor, bike and scooter, day / evening / night.

Not touched: traffic, bus, taxi and save code (package fix1 works there), scenes, generated assets. DECISIONS rows FR-140 to FR-142.
