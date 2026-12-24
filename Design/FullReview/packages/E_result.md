# Package E: result (traffic, crossing, place beats, town sound)

Branch `fr/e`, decision rows FR-50 to FR-59. No scene is committed: the batches below write them.

## Findings

| Finding | State | How | Check |
|---|---|---|---|
| 07-2 cars stuck at the closed crossing | done | Turn-round `c129` before the barrier; kei cars, scooters and bicycles drive back. While vehicles stand there, others take another road (FR-50). Route 122 west stays closed | IwTrafficSoak "closed crossing": 0 stand (old code 11), 4 with the player in their way (without the rule 14); `test_build_lanes.py` |
| 07-3 cars vanish in view | done | Both bumpers and the roof hidden for 0.5 s; poles and boundary boxes hide nothing (FR-53) | IwTrafficSoak "closed crossing: nothing appears or disappears in view" (old code: 16 vanished in 5 min), "out of sight" |
| 07-4 Route 122 eastbound | done | All car types again; what cannot drive out ends in a lot or parks at the kerb, the others pass (FR-52) | IwTrafficSoak "Route 122", "east end", "parked car" |
| 07-7 beats behind houses | done | `place_beats.py` uses the walk graph; six beats moved (FR-56) | IwBeatTests: every beat within 12 m of a walkable edge |
| 07-8 empty street after New Game / load | done | The street refills in 3 s after the game held it for 5 s or more. No cars in the menu picture (as the verify entry says) | IwTrafficSoak "new game" (at least 12 vehicles after 2 s: 21 now, 11 on the old code) |
| 07-9 = 11-13 lost beats | done | One try per visit, held back instead of lost; a category may repeat after 120 s (FR-55) | IwBeatTests |
| 07-11 long waits | done | Another way after 10-20 s; a back lane lets the main road go; queues flow off at green (FR-54) | IwTrafficSoak "queues" (old code 75 s and 64 s, now 18 s and 27 s), "nobody first in line" (66 s, now 10 s) |
| 07-12 heading jumps | done | Smooth hand-over between lane and bend; speed by curve radius (FR-51) | IwTrafficSoak "headings": 0 jumps in 20 min (old code 404) |
| 07-13 no long test | done | New `IwTrafficSoak.cs`, runs inside IwTrafficTests (2 s outside Unity, perhaps half a minute in the Editor); alone: `IwTrafficTests.SoakBatch` | itself |
| 11-3 train and bell too loud | done | Roll 0.6, motor 0.35, clatter 0.5, bell 0.6 (FR-57) | IwTrainTests "levels in the scene"; K's `audio_levels.py` |
| 11-5 café as loud as the street | done | Street, trains, bell and beats 12 dB down inside, 0.75 s ramp; fridge and air conditioner loops (FR-58) | IwBeatTests "indoors", town_audio tests, generator check for missing clips |
| 11-11 (trains) motor jumps | done | Levels change by at most 1.5 per second | IwTrainTests "slew" |
| 11-16 night crickets | done | Steady bed 19:30-04:30, R_N + 3 (FR-59) | `Tools/town_audio/check.py`, `simulate.py` |

## Traffic: 30 game minutes each, outside Unity

Real scripts on a scratch merge with D, H, I and J (I's new layout, lanes made from it by `build_lanes.py`). The camera turns all the time at the place.

| Time | Place | Cars/min within 30 m | Longest wait with a free way | Longest stand (red light) | Largest queue |
|---|---|---|---|---|---|
| 17:58 | home / café / crossing | 9.0 / 13.0 / 2.2 | 20 / 2 / 10 s | 40 / 48 / 41 s | 8 / 10 / 6 |
| 18:40 | home / café / crossing | 7.5 / 13.3 / 2.2 | 20 / 1 / 10 s | 41 / 47 / 41 s | 9 / 12 / 6 |
| 22:30 | home / café / crossing | 4.6 / 7.4 / 1.9 | 20 / 1 / 13 s | 39 / 42 / 39 s | 3 / 4 / 5 |
| 10:00 | home / café / crossing | 6.1 / 10.4 / 2.3 | 41 / 3 / 10 s | 60 / 45 / 39 s | 6 / 7 / 6 |

Appeared or removed in view: **0** in all runs. At the new start on Route 122: 12.5 / 12.4 / 7.5 / 9.8 cars a minute. Waits are the longest anywhere in town, not
only at the place.

Wider sample, 1500 random places for 5 minutes each: nothing appeared or vanished in view (old code, 900 places: 350 vanished). In 25 of them one car waited more than
30 s with a free way, the longest 71 s. **Left as it is:** a car that followed too closely stands with its front axle over the line and has to finish its turn.

## Tested here, and what was not

- Outside Unity with stand-ins for the engine: IwTrafficTests 153 PASS (156 with H's three), also with ten other random seeds, IwBeatTests 26, IwTrainTests 37 (made-up scene), town_audio 67 / 67; 0 FAIL.
  Same result on the scratch merge with D, H, I, J. For 07-2, 07-3, 07-4, 07-8, 07-11 and 07-12 the soak ran on the old traffic code: at least one check of each fails there.
- `check_lanes.py` PASS and `test_build_lanes.py` 15 OK; `check_lanes.py` also PASS on lanes from I's layout. `place_beats.py` on I's layout and J's walk graph writes the same file.
- Crossing mix (K's functions, my gains): -1.8 dBTP and R_E + 15.3 at most over both train speeds.
- **Not run (needs Unity):** the three suites in the Editor, IwTransitTests, CarRideTests, TransitGameTests, every batch below, the scenes themselves, frame cost.
- **Not heard by anybody:** all levels are computed. The café numbers are estimates (front about R_E - 5, back room R_E - 11 to - 12).

## The integrator runs, in this order (merge K first: the café and cricket clips are checked)

1. Data stage of H's `rebuild_all.sh`, or by hand after I and J: `/home/user/bpyvenv/bin/python Tools/world/traffic/build_lanes.py` (about 7 min, longer under load),
   `check_lanes.py`, `test_build_lanes.py`, `python3 Tools/town_life/place_beats.py`. The committed lane file is from the old layout; the new one differs by 0.1 m.
2. `Iwatsuki.EditorTools.IwWorldBuilder.PatchTrafficBatch`, `PatchTrainsBatch` (the scenes store the old gains), `PatchBeatsBatch`, `PatchTownBatch`. Not needed after a full `BuildAllBatch`.
3. `Game.EditorTools.GameAssembler.PatchCafeIndoorZoneBatch`, or `AssembleAllBatch`, which D needs anyway.
4. `IwTrafficTests`, `IwTrainTests`, `IwBeatTests`, `IwTransitTests` (`.RunBatch`), D's suites, `Tools/unity/tests/town_audio/run.sh`, K's `Tools/audio_levels.py`.

Merge: against every other branch only the end of `DECISIONS.md` conflicts (keep both sides).

## Asks

- **D:** `d77a55aa` in `RequestRide` fits, keep it. The wish from 05-6 step 2 (cars pass a pinned car at a kerb stop) is **not done**: they wait behind it as before.
- **H:** I touched your `Tools/unity/tests/town_audio/` (region `FR E` in Program.cs, one stand-in class, `TOWN_JSON` in run.sh). Your stop-line checks pass on my lanes.
- **K:** the café loops are set in `CafeIndoorZone` (-15 and -16 dB); add them to `audio_levels.json` if they should be watched.
- **Lead / Melvin:** the crickets change how the night sounds. Off again: delete the species `crickets` in `town_sound.json`, then `PatchTownBatch`.

## What a tester should look at

- New game at 17:58: cars on Route 122 from the first seconds, both ways, also minivans. Turn round quickly: no car appears or is gone.
- Railway road at the closed crossing, 5 minutes, from the pavement: about four vehicles a minute come, turn and drive back. No line of cars. Is that too many? Dial:
  `TurnRoundWeight` in `IwTrafficSim.cs`. Then stand in their turning circle: a horn every 10 s, the line stays at a few
  cars and is gone about 20 s after you leave.
- East end of Prefectural Road 2: a minivan pulls over and parks, the others drive round it.
- Railway road light: the whole queue gets away at green.
- Level crossing with a train: bell and train clear but not painful, no jump in the motor when the train stops speeding up.
- Café: through the door the street gets quieter within a second, fridge at the counter, air conditioner (not at night).
- Walk the back lanes: every sound (voices, kitchen, shutter, bicycle bell, wind chime, scooter) comes from a house or road beside you.
- From 19:30: crickets, steady, no single loud insect, none by day.

## Lines for the tracking files

- **HANDOVER, Phase TL:** "Traffic (FR-50 to FR-54): the lane file has a turn-round before the closed crossing. `IwTrafficTests` includes the soak (`IwTrafficSoak.cs`): long runs at the
  closure, Route 122, back lane, east end and New Game. Beats are placed on the phone map's walk graph: run `place_beats.py` after `walkgraph.json` or the layout changes."
- **HANDOVER, Phase T:** "Indoors: `IwIndoorZone.bedOffsetDb` lowers the bed, `IwTownSoundscape.OutsideGain` everything else outside. A new source in the street must multiply by it. Crickets
  19:30-04:30 come from `town_sound.json`; after a change run `PatchTownBatch`."
- **HUMAN_TODO H28:** the listening points move: neighbours_wall (wall of the Juniper house), kitchen_window (`b_p6l_05`), shutter_down (`b_p2nw_06`), furin_eave (`b_p2se2_00`), scooter_start
  (`b_u2_a_026`), bike_bell (`b_rrd_02`). New to judge by ear: crossing with train, café with the door closed, night crickets.
- **AUDIO_LOG:** "FR E, computed, no render: crossing 22.2 m/s -2.6 dBTP, R_E + 15.3; 17 m/s -1.8 dBTP, R_E + 14.9; crickets alone at 22:00 and 02:00 -36.6 LUFS = R_N + 3."
- **CLAUDE.md, README, LOOK_LOG:** nothing.
