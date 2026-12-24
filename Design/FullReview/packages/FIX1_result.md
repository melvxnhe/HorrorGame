# Fix round 1: result (findings of the checkers A, B, D, E, G, H)

Branch `fr/fix1`, base 128bff52. **No Unity test was run** (build brief). Done here: compile check 12 x ok and key scan OK before every commit. The real traffic,
bus and taxi scripts ran outside Unity (copy of the checkers' harness) on the old and on the new code: soak all PASS, IwTrafficTests 171 PASS, 0 FAIL.
"Old: FAIL" below means the row was run against the old scripts and failed there; "Unity" means the row is only compiled so far.

New DECISIONS rows: FR-130 to FR-136. No layout, lane or bake data changed; no patch batch is needed for the traffic part.

## Findings

| Finding | State | Cause | Change | Proof |
|---|---|---|---|---|
| E-C1 car at a red light gone after a glance | done | "out of the picture" counted at once, and "stuck" meant old and standing | out of the picture for 3 s without a break (`AwayHold`); stuck = 120 s without moving (`StuckStand`, the longest red is 43 s). Same rule for the bus and for a taxi left at a dead end (FR-130) | soak "glances", "the bus stays through a glance". Old: 7 cars gone in 180 looks, FAIL. New: 0 |
| E-C2 fences and the café window hide cars | done | one ray, every collider counted as a wall | the ray goes on through cutout and transparent sub-meshes and through colliders without a renderer (FR-131); the soak sees through the same fences | soak "fences". Old: 38 appeared and 5 vanished in plain view, FAIL. New: 0 |
| E-C3 bus as loud inside the café | done | only the traffic voices knew the indoor gain | idle loop and door sounds x `IwTownSoundscape.OutsideGain` | soak "idle and door sound follow the building". Old: FAIL |
| D-C1 queue behind the early last bus | done, see below | nobody could pass a bus at its pole | cars and two-wheelers drive round a ride standing at the kerb of a two-lane road (FR-132) | soak "standing bus", museum and Honcho 3-chome. Old: FAIL |
| D-C2 taxi blocks a bus stop for ever | done | stops were no no-stop zones; the taxi's patience stood still for good with the player by the door | the 4 poles are no-stop zones, 24 m behind to 5 m ahead, bus side only; a taxi waits 5 minutes at most (FR-133). A bus also reaches its pole with a taxi 5 m ahead of it | `TestBusStopKerbs` (old zones: 211 places too near, FAIL), taxi manners "for 300 s, not for good" (Unity); soak "a taxi ahead of the pole" (old: bus stuck, doors never open) |
| D-C3 taxi cannot be called off | done | the bus-stop test came before the state of the call | the test counts only while no taxi is on its way; the button moves under the bus strip | PhoneTests "a bus stop as the destination leaves the button ..." (Unity) |
| H-C1 stale-scene guard | done | `SourceHash` listed only the assembler's own files | assembly hash + `CarriageBuilder*`, `RailLayout`, layout and stop data; a second stamp for the world under it (`IwWorldStamp`, FR-134), checked per scene kind | GameplayTests "FR 02-2" (3 rows, Unity). Run offline: a change in CarriageBuilder, StationBuilder, RailScenes or IwWorldBuilder makes exactly the right scenes stale; old code: none |
| A-C1 black card without text | done | the card is a subtitle, and "off" sets its alpha to 0 | `RailSubtitle.ShowMessage`: drawn with subtitles off too, with the taxi fare on it; announcements stay off (FR-135) | RailTests "card of a ride" (2 rows, Unity). Run offline: old alpha 0, FAIL; new 1 |
| B-C1 CREDITS counts 36 signs | was done | - | package X had fixed it (47f19b89): 40 PNGs, "station fronts"; counted again: 40 | - |
| G-C1 load across scenes, weak rows | done | - | new `GameplayTests.RunLoadBatch` (`gameplayload` in `test_all.sh`): real evening town, save at 19:30, Continue, night town, place, view, clock, pockets. The three rows: New Game is now one row with the 19:30 save; the two rotation rows write on a worker thread, as play does | Unity. On the old code the save opened the evening town, and there was no worker step |
| G-C2 newer autosave overwritten | done | nobody is asked before an autosave | copied to `auto_N.newer.json` + picture first; no copy, no autosave (FR-136). Sentence in G_result corrected | GameplayTests "kept aside" (Unity). Run offline: old "gone; gone", FAIL; new both kept |

## D-C1: what was measured and why this way

48 runs each, the last bus early at the stop, waiting for its minute; the walk = 54 walks to the stop.

| | museum: queue average / longest | one car waits up to | Honcho 3-chome (Route 122) | walks where the bus appears in view |
|---|---|---|---|---|
| old, lead 150 s | 5.0 / 10 | 130 s | 9.5 / 17, 125 s | 0 of 54 |
| lead 90 / 60 / 45 s | 3-5 / 2-3 / 1-2 cars | about the lead | - | 11 / 20 / 25 of 54 |
| **new: lead 150 s, the others pass** | **0.9 / 2** | **27 s** | **2.2 / 5, 23 s** | **0 of 54** |

A shorter lead only trades the queue for a bus that pops up in view. The lanes have no lay-by where it could wait, and one would need new lane data and bakes.
So the bus stays early, stays catchable (51 of 54 walks as before, 0 late), and the others drive round it as in a real street: only when the other side is free, with room
ahead, not in a turn, one after the other; the bus pulls away when nobody is beside it. 0 vehicles touched in these runs.

## Batches for the integrator, in this order

1. Merge `fr/fix1`. Expect conflicts only in `DECISIONS.md`.
2. When the running builds and bakes are through: `Game.EditorTools.GameAssembler.AssembleAllBatch` (no re-bake). The no-stop zones of the taxis are written here, and
   the assembly hash has changed for every scene.
3. **Once:** `Game.EditorTools.GameSceneChecks.ConfirmWorldBatch`. The scenes of the running rebuild carry no world stamp yet; without this every scene fails `GameSceneChecks` and
   `GameBuild` stops. Only right when the worlds were built from the merged `IwWorldBuilder*`, `RailScenes`, `StationBuilder*`, `CarriageBuilder*` (this branch
   changed only the stamp lines there); if another branch changed one of them after the build, build and bake that scene instead.
4. `Tools/test_all.sh`: new or changed rows in `scenes`, `traffic` (with the soak), `transitgame`, `phone`, `rail`, `gameplay`, `gameplayplay`; new suite `gameplayload` (real scenes in
   play mode, gives up after 10 minutes).
5. New Linux build, `Tools/game/rail_smoke.sh`.

## What a tester should look at

- Museum stop, evening, before the last bus: it stands early, cars go round it one by one, none touches it, it pulls away with nobody beside it. The same at Honcho 3-chome.
- Look away from a car at a red light for a second and back: it is still there. Watch the street through the chain-link fences and from inside the café: nothing comes or goes in view.
- Café by ear: the bus at the stop is clearly quieter inside than on the pavement (no render was made).
- Call a taxi next to a bus stop: it stops outside the stop. Set a bus stop as the destination while it comes: strip and button both there, "Cancel" works.
- Subtitles off, ride westbound past the last built stop: the card can be read; after the last train it names the taxi fare.

## Seen, not changed

- `IwTrafficSim.PlaceFree` does not see vehicles that are still on a connector into the lane: very rarely (1 of 96 runs, out of view) a car starts inside a bus at the start of `e21_r122_bc`.
- A bus already alongside a scooter just before its own stop can brush it. Older than this round.
- At its last pole the bus keeps its doors open as long as the player stays in the seat (designed); the others now drive round it.
- The game does not list the `auto_N.newer.json` copies; renaming one back is by hand.
- The soak row "let go, it pulls away within 15 s" also passes on the old code; it guards the new waiting for passers.
- The world stamp does not cover models, textures and `Tools/world` scripts: they are linked assets, a rebuild of theirs shows without a new scene, but may need a bake.

## Lines for the tracking files

- **HANDOVER.md**, traps: "A scene has two stamps: `AssemblyStamp` (GameRuntime, FR-81) and `IwWorldStamp` (streets, stations, trains, FR-134). After an edit of `IwWorldBuilder*`,
  `IwWorldConfig`, `IwMaterialBuilder`, `IwLayout`, the layout / lane / stop json, `RailScenes`, `StationBuilder*` or `CarriageBuilder*`, `GameSceneChecks` refuses the scene until it is built and
  baked again, or, when nothing in the scene changed or its patch batch has run, `GameSceneChecks.ConfirmWorldBatch` says so."
- **HANDOVER.md**, tests: `GameplayTests.RunLoadBatch` (suite `gameplayload`) loads an evening save into the night town in play mode.
- **HANDOVER.md**, traffic: "Vehicles pass a ride that stands at the kerb (FR-132); taxis keep off the bus stops (FR-133); a vehicle goes only after 3 s out of the picture (FR-130)."
- **LEDGER.md**: the findings above as in the table; 05-6 step 2 (cars pass a waiting taxi, open in X_result) is done with FR-132.
- **HUMAN_TODO.md**: ear check of the bus inside the café, with the open café sounds.
