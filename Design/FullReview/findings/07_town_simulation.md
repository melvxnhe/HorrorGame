# 07 Town simulation: review notes

16 findings: 0 blocker, 5 major, 9 minor, 2 ideas. Details: `07_town_simulation.json`. Nothing was run in Unity. The real `IwTrafficSim`, spawn / removal code, signal phases and `IwTrainPlan` ran offline with dotnet; harness and numbers are in `/tmp/review_07/`.

## Read completely
Traffic, train, beat, signal, crossing and clock scripts in `Assets/Iwatsuki/Scripts/` (not `Transit/`, `Traffic/Rides/`), `IwWorldBuilder.Beats.cs`, `GameClock.cs`, `GameState.cs`, `beats.json`, `town_sound.json`, `place_beats.py`, HANDOVER phases T, TL, TX, DECISIONS T- and TL-rows, `Design/TownLife/reviews/M5.md`.
Partly: `IwWalker.cs`, `IwDevConsole.cs`, `IwWorldBuilder.Traffic.cs`, `.Trains.cs`, `.Town.cs`, `.Runtime.cs`, `IwTrafficTests.cs`, `IwTrainTests.cs`, `IwBeatTests.cs`, `build_lanes.py`, `build_layout.py`, `streets_world.py`, `Design/TownAudio/REVIEW.md`, `PLAYTEST.md`.

## Answers to the questions
| Question | Answer |
|---|---|
| Do the streets feel alive? (18:40, Medium) | Route 122: yes, 3-7 moving vehicles seen per minute, nothing moving in view 6-44 % of the time. Rail road and lane_a: no, 77-79 % (07-14) |
| Standing more than 30 s | At P1 red, behind right-turners into lane_a (up to 116 s, 07-11) and without end at the closed crossing (07-2) |
| Appearing in view | 0 in all walks |
| Vanishing in view | 0 with buildings only; about 1 per minute on the rail road once poles count (07-3) |
| Crossing 18:40-19:40 | 16 trains, 16 closures of about 40 s, 18 % of the time closed. No two trains share one closure in that hour; longest closure of the day 47 s |
| Player between the barriers, car caught inside | Cannot happen: invisible wall 5.5 m before the line, no car uses the crossing (07-16) |
| First hour from 18:40 | Cicadas until about 19:20, 16 trains, about 14 beats, cars. No bell, no chime (07-15), no bus (last 18:18) |
| Clock past dusk, midnight, dawn | Light, sky and café stay as they were (07-5). The date stays too: reported as 01-7 and 14-5, not repeated |
| Beats while riding | About 30 per hour on the bike, twice as many as on foot; the loops start early enough (BK-15) |
| Cost | Perf log `tx_evening`: traffic 0.10-0.13 ms, trains 0.01-0.02 ms, beats under 0.01 ms per frame; no per-frame allocation found in the code. No finding |

## Good, leave alone
- Car following, red lights, stop signs, single-lane sections and the yield rules: no car jumps, no crash, only 10 small body overlaps per hour in tight turns.
- Signal heads face the right approach at P1 and P7; pedestrian red comes before the amber.
- Train clock smoothing, bell 35 s ahead, merged closures, midnight shift, snap after a load. All trains of the day run without two in the same direction overlapping.
- Cars stop for the player and never touch them. Bicycles pass a walker on the green strip.
- The double-precision game clock (TL-29).

## Not checked, and why
- How loud and how good anything sounds, body roll, rider animation: needs Unity or ears.
- Frame cost on Melvin's PC (H26): the container has no GPU.
- `check_lanes.py`, `traffic_config.json`, the other `Tools/town_life/` scripts and `STORY_HOOKS.md` were not read. The timetables were not compared with the source websites again.
- The vanish count (07-3) uses the layout's poles and signs as boxes; hedges and parked cars would add to it. Collider on the pole mesh confirmed in the evening scene.
- Beat numbers come from random walks on the walk graph, without crossing bell and train pauses.

## Missing tests
Listed in 07-13. The most useful single one: a soak with a moving camera that fails on more than 3 cars at a closure, on any removal with a bumper in view, and on a car type missing from one direction.
