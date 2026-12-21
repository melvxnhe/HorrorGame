# Package C result: bike and scooter

Branch `fr/c`, base `fr/seam`. Compile 12 x ok at every commit, `check_secrets.py` OK. **No Unity test, assembly or capture has been run** (not allowed here);
what was run for real is in "Checked without Unity". Decisions: FR-30 to FR-38.

## Findings

| Finding | State | How | Check (suite: name) |
|---|---|---|---|
| 01-5 | done | Use on a bike or scooter stands a crouching player up first; if that is impossible the line is "No room to get on" / "Put the phone away first", not the line for getting off | RideTests "crouched ..."; ShareTests "mount lines", "rent: crouched in the open" |
| 02-15 (rider lines) | done | mouse smoothing (`LookStep`), sprint toggle (`HardLatch`), head bob setting scales the kerb jolt | RideTests "pedal hard as a toggle", "jolt: follows the head bob setting". Smoothing itself has no check here (package G's helper) |
| 03-1 | done | port C in the coin park `lot_p2nw_05`; assembler checks every port: <= 25 m to the walk graph, no boundary in between | ShareTests "content: port C ...", "every core port is within 25 m"; assembler "can be reached on foot" |
| 03-6 | done (C part) | the station row routes to the map's place `station` | PhoneTests region FR C "Route on the station row" |
| 04-1 | done | getting off only onto ground at the bike's own height, never onto the next scooter; last resort is the rider's own spot | RideTests "off: ..."; ShareTests "slot: getting off between two docked scooters" |
| 04-2 | done | prompt names the key for backing out; scooter walks back at 1.0 m/s | RideTests "wall ahead: the prompt ..."; ShareTests "slot: ..." |
| 04-3 | done | parking spots more than 0.45 m above the start are refused | RideTests "parking: the flat top of a planter" |
| 04-4 | done | own sign and plate pictures (generator + atlas) on lit quads, both faces, post ends under the plate, no TextMesh | ShareTests "signs: ...", "number plate: ..." |
| 04-5 | done | the view keeps its world direction while the bike turns into its spot; a refused try no longer turns it | ShareTests snap block (30 deg off the slot) |
| 04-6 | done | front probe from the first millimetre, new rear probe | RideTests "wall ahead: 10 s < 1 cm", "wall behind" |
| 04-7 | done | mouse steering is a held share, the same at any frame rate | RideTests "mouse steering: ..." |
| 04-8 | done | `RideKerb`: kerbs from height over distance, up and down | RideTests "kerbs: ...", play part "the kerb jolts once ..." at 60 and 144 fps |
| 04-9 | done | loading no longer charges docked scooters by the saved play time | ShareTests model block |
| 04-10 | done | the steering column turns by the real angle | ShareTests "steering column" |
| 04-11 | done, option 1 | full steer limited to 3.3 m/s², bar 60 deg/s from 3 m/s on. Back to the old steering: `sideAccel` 0 and `steerRateFast` 120 in `bike.json` (2 profiles) and `share.json` | RideTests "math: ..." |
| 04-12 | done | a pushed bike let go beside a fence stays on the player's side; getting into a car, taxi or bus lets go of it | RideTests "push: let go beside a fence". The car case has no check |
| 04-13 | done | lines: in a slot, meter keeps running, battery low / empty (once each); a second line waits for the first | ShareTests "stop: ...", "battery: ...", RideTests "a second line waits" |
| 04-14 | done (C part) | `PromptHasKey` on ShareScooter and PlayerBike | ShareTests / RideTests "prompt: ..." |
| 04-15 | done, option 1 | skipped minutes move meter, reservation and charging (`GameState.Skipped`), also in scenes without the rental service | ShareTests Skip block |
| 04-16 | done | bell at most once per 0.6 s, a footstep when the foot goes down | RideTests "bell: ..."; the footstep has no check (needs an audio device) |
| 04-17 | shot files only | new port views; riding views need play mode, see Asks | - |
| 04-V1 | done | `port_shots.json`: port C moved, step-back views with sign and scooters for A / B / C, plate close-up, sign from behind | captures by the integrator |
| 11-11, 11-15 (C part) | done | `BikeAudio.Run` (20 ms glide, stop when silent), loops on Ambience > Positional, one-shots on Props | RideTests "audio: ..." and the play part; ShareTests loop groups |
| 12-9 | done | parked scooter beyond 6.5 m = one merged mesh, one palette material; parts within 6 m and for the own rental | ShareTests "parked: ..." |

## Checked without Unity

- The real `RideMath` and `RideKerb` in a dotnet simulation, 30 / 60 / 120 / 144 / 240 fps, 1-5.8 m/s, 25 phases: a 0.15 m kerb counts once up and once down (exception:
  the way down at 30 fps and 1 m/s is mostly missed), ramps of 5 / 16 / 22 deg and 3 cm lips never; 8 cm kerbs above 4.5 m/s are partly missed below 120 fps.
- Side force at full steer never above 3.30 m/s²; limits 35 / 35 / 32 / 21.6 / 10 / 6 deg at 1 / 1.5 / 2 / 3 / 4.5 / 5.8 m/s. Mouse steering equal over 10 to 144 frames.
- Ports against the layout data: 9.9 / 10.0 / 12.3 m to the walk graph, no boundary crossed (old port C: 39.4 m, behind `bnd_core`). Signs clear of the parked cars next to them.
- The sign atlas was looked at. The merged mesh was only compiled: look at it once (below).

## Batches for the integrator, in this order

1. `Game.EditorTools.RideTests.RunBatch`, `RideTests.RunPlayBatch`, `ShareTests.RunBatch`, `PhoneTests.RunBatch`. The textures under `Assets/Game/Art/Share/Signs/` import on the first start.
   ShareTests creates `Assets/Game/Art/Share/Generated/` (mesh, two palette strips) and materials `SH_Sign_*`, `SH_Plate_*`, `SH_Parked`: commit them with their `.meta`.
2. `Game.EditorTools.GameAssembler.AssembleAllBatch` (only with the 15-1 guard in): signs, plates, port C and the parked meshes come into the three town scenes. No re-bake.
   New FTF-CHECK lines: "can be reached on foot", "has its sign"; a WARN if a sign touches something.
3. Captures: `IW_EXTRA_SHOTS=Tools/world/share/port_shots.json`, `Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch -iwOnly sc_ -iwNoWalk` in the three scenes, then `look_check.py`.
4. Optional for 12-9: draw calls at port A from 10 m, before and after.

## Asks to other packages

- **G**: draw the prompt without a key when `Interactable.PromptHasKey` is false (04-14). When `GameInput.SmoothedLook` exists, the body of `BikeRider.LookStep` becomes
  `return lookOk ? GameInput.SmoothedLook(ref lookPending, dt) : (lookPending = Vector2.zero);`.
- **J**: `MapApp.SetDestinationPoint` still routes to a point any distance off the walk graph (03-6: limit 25 m); the place `station` is `routable: false` in `places.json`, so
  the station row shows "No walking route" until your 03-4 link is in.
- **D**: use `BikeAudio.Run` (public) and `BikeAudio.LoopGroup` instead of the own copies.
- **H**: a play-mode capture of riding (04-17): `Mount(instant)`, pedal 2 s on a street with lamps, then ahead, down at the bar and at full lock, bike and scooter, three times of day.
- **H / lead**: `GameState.SkipMinutes` before a scene change must run before `SaveSystem` captures the state for the trip (or after the arrival), else the meter does not see the skip.
- **K**: `CREDITS.md`: the sign atlas uses the BIZ UDPGothic Bold already listed; own layout.

## What a tester should look at

- Steering at cruising speed: calm, but is a street corner still easy at 4.5 m/s? (Turning radius 6 m there; slow down for tighter corners.)
- A scooter in a slot: rent it, push forward (line with the key), back out, return it, get off with scooters on both sides.
- Signs at ports A / B / C from the street, from behind, and at night: readable, not glowing, not visible through walls. Number plates from behind.
- Walk up to a port: is a change visible at about 6 m? Wheels, colours and position must stay the same.
- Kerbs up and down: one small dip each; none with the head bob setting off.
- Any loop click when starting, braking or changing from asphalt to grass.

## Lines for the tracking files

- `HANDOVER.md` Phase SC: "Port C is in the coin park on Prefectural Road 2 (FR-30). Signs and number plates come from `Tools/world/share/share_signs.py` (run it after changing ports, fleet,
  name or colour in `share.json`; `--font` with a real copy of the font if yours is an LFS pointer). `GameAssembler.Share` also makes the merged parked scooter in `Assets/Game/Art/Share/Generated/`."
- `HANDOVER.md` Phase BK: "Steering has a sideways force limit (FR-31); ride loops are on Positional (FR-34); kerbs are found by `RideKerb`."
- `CLAUDE.md` Phase SC / BK lines: add "FR-30..FR-38".
- `HUMAN_TODO.md` H32 / H38: add "steering at speed is calmer now (FR-31): too calm, right or still nervous?"; H38: port C is the coin park on Prefectural Road 2.
- `LOOK_LOG.md`: a row for the captures of batch 3. `AUDIO_LOG.md`: loops moved to Positional with a 20 ms glide, foot-down step at -18 dB, no render done.
