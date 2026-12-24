# Fix round 6: result (sound, findings R3A-1 to R3A-9)

Branch `fr/f2`, base 0b6b8fdc. Own synthesis only: no download, no ElevenLabs. DECISIONS FR-410..FR-418 (FR-419 free). Anchors: evening bed R_E = -31.1 LUFS,
night bed R_N = -39.6. All levels are **computed** (clip loudness and gain) or mixed offline by the project's simulators; nobody has heard them yet.

## Findings

| Finding | Change | Levels (computed) | Proof |
|---|---|---|---|
| R3A-1 bus cabin silent | `TransitAudio.BeginBus`: five 2D loops (idle, engine, road, rattle, ventilation) follow speed, gear (`TransitMath.BusRev`, 5 gears) and stops; the 3D engine of the player's own bus is off while he sits in it. 4 new clips `Bus_Cabin_*` | standing about R_E +2, driving about +6; engine +2.9, road +2.5, idle +1.3, rattle -1.9, vent -4.3 | `TransitGameTests`: bus standing, driving, left; gearbox; `audio_levels` 5 rows |
| R3A-2 street in closed cabins | `IwCabin.closedDb` -10 dB on the zone that was there with 0 dB: bed, traffic, trains, crossing bell, beats; insects -14 dB as before. Off with a window or door open by 1/4 (bus and taxi doors too) | -10 dB | `IwTransitTests` `CabinStreet`: taxi and bus, door shut / open / out |
| R3A-3 no insects 17:58-19:30 | new evening keys in `town_sound.json`: steps to -24 dB, then off, kinds overlap | -38.5 (19:16) to -32.0 LUFS (17:58), at most 1.3 dB in 2 minutes; 3 kinds at 17:58 | `simulate.py` line "never silent" (old file: NO); `town_audio` test; `IwBeatTests` on the built asset |
| R3A-4 silent machines | `IwTownHums`: 2 voices for the 2 loudest places near the listener, places from the layout, kept in the sound profile. 3 new clips (drinks machine with a compressor that runs 38 of 60 s, air conditioner, transformer) | drinks machine R_N +4 at 2 m, -10 at 10 m; air conditioner +1.6 / -13; transformer -1.3 under its pole (it hangs 10.5 m up), -8 ten metres along the street | `town_audio` test 8 rows; `simulate.py` 3 lines; `IwBeatTests` |
| R3A-5 street on black, hard cuts | `WorldSound`: ambience, foley, voice and stings follow the picture's fade, are at -80 dB on the black and behind the card, back in 1.5 s | -40 to 0 dB, linear in dB | `MenuTests` R3A-5, 4 rows (mixer values on the way out of the pause menu) |
| R3A-6 stations without insects | `StationRoom` makes the town's insect layer at run time, without bell, chime, machines | plaza as in the town, platform -8 dB, hall -14 dB | `RailTests` station insects, 4 rows; `town_audio` test 2 rows |
| R3A-7 one rail joint | `RailJoints`: 4 clips, pitch 0.96-1.04, +-1.5 dB, never the same clip twice running, 1 in 12 worn, 1 in 15 left out; seeded | R_E +4.7 (worn +5.5), as before | `RailTests` rail joints, 2 rows; `audio_levels` 3 new rows |
| R3A-8 night drone at every load | `SceneAmbience` + `SaveData.droneNight`: first arrival in a night scene per game night, not in the carriage | unchanged | `RailTests` night drone, 3 rows |
| R3A-9 crickets that stop | `IwTownHush`, **off** (`"hush": {"enabled": false}`): 3 dark places, 1 in 4 visits, 8 to 20 s, 8 minutes of rest, not with a car near | crickets to silence, nothing added | `town_audio` test: off = never; on = as described |

**Different from the review.** R3A-5 (a), "keep the listener paused until the new scene is active", is not built: at -80 dB nothing is heard, and a forgotten pause cannot
silence the next scene. R3A-6 is done at run time, not in `RailScenes`: no rebuild and no bake. Fades inside a ride (getting in, skipping) keep their sound: doors and
belts are heard on that black on purpose.

**Behaviour that changes.** The opening drone can now also start at the first night arrival by train (R-21 had removed it for every trip).

## Voices (32 real)

Loops at once in the worst street: bed 1, insects 4 + 2, machines 2, traffic 3 + 1, trains 3, crossing bell 1, waiting bus 1 = **18**; the player in the bus: + 5, less the
bus's own = 22. One-shots on top: steps 2 to 3, horn, bus, bell or chime, beat, interaction, interface = up to about 9. So 31 at the very worst, normally under 20. The
machines have priority 200 and give way first. Stations: 13 to 15 loops. Counted from the code, not measured in play.

**Pause.** No new source ignores the listener pause; the machines and the insects do not move while it is on (tested).

## What the integrator runs, in this order

1. `Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BuildTownProfileBatch` only if `town_sound.json` or the layout's emitters change in the merge;
   the committed asset is built from the committed JSON. `IwBeatTests` and `IwWorldValidate` say so when the asset is old.
2. `Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch` (**needed**: evening, night, day and the six rail scenes; no bake). It wires the five bus cabin clips in the three towns and, in the
   station scenes, the rail joints, the insects' profile and preset. Without it: bus silent inside as before, one joint clip, no insects at the stations; no error.
3. Suites `IwBeatTests`, `IwTransitTests`, `TransitGameTests`, `MenuTests`, `RailTests`, `GameplayTests`; `bash Tools/verify_all.sh`; `bash Tools/unity/tests/town_audio/run.sh`.

## Suites run on this branch (Unity 6000.3.29f1, batch)

`IwBeatTests` 31/0, `IwTransitTests` 128/0, `TransitGameTests` 159/0, `RailTests` 144/0, `GameplayTests` 213/0, `CarRideTests` 50/0, `MenuTests` 122/0,
`IwTrafficTests` 171/0. Run each suite in its own session: run after others in one session, `IwTrafficTests` showed 14 failures of its soak and `RailTests` 4 of its
stairs; alone (traffic) or first (rail) they pass. Without Unity: compile check 12 of 12, `town_audio` test 84/84, `audio_levels` 132 lines PASS, `audio_check.py assets` on the
station, town and transit clips 197 PASS, credits and secrets OK. **Not run:** `IwWorldValidate` (its new row is only compiled), the scene assembly, any audio render.

## What a person must hear

- Bus: does it sound like sitting in a diesel bus, do the shifts and the stop feel right, does the rattle annoy? Is 10 dB of damping enough in car, taxi and bus?
- Street at 18:00, 18:40, 19:15, 19:30: do the insects hand over without a gap, is one kind too loud?
- Machines at night: audible at arm's length, gone after about ten steps. Two machines side by side.
- Station plaza at dusk against the street; platform; hall. Train: do the joints still sound like one line?
- Load, "Return to title", a train trip: the fade out and the 1.5 s back.
- **Owner's decision, R3A-9:** console command `hush` at night plays it once. To switch it on: `"enabled": true` in `town_sound.json`, then batch 1.

## Lines for the tracking files

- **HANDOVER.md**, Phase T: "Town sounds since FIX6: evening keys changed (FR-412), machines hum (`IwTownHums`, places from the layout), crickets' hush built and off
  (`hush` in `town_sound.json`). After a change of the JSON: `BuildTownProfileBatch`." Phase R: "Stations have the town's insects (`StationRoom`); rail joints:
  `RailJoints`; night drone: `SceneAmbience`." Phase TX: "Bus cabin: `TransitAudio.BeginBus`; `IwCabin.closedDb` damps the street in every closed cabin."
  Menus: "`WorldSound`: the world's level at loads."
- **CLAUDE.md**, audio section: town layer "at most 7 voices" is now 7 + 2 for the machines.
- **HUMAN_TODO.md**: one listening row with the list above, and the decision on R3A-9.
- **AUDIO_LOG.md**: "FIX6: no render; 10 new own clips; `audio_levels` 132 lines PASS, `town_audio` test 84 of 84, `simulate.py` all targets met."
