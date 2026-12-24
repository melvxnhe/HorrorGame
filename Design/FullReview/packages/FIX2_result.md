# Fix round 2: result (findings of the checks of X, J, I, K)

Branch `fr/fix2`, base b955cc7e, 9 commits. **No Unity test was run**: every row marked "row" below compiles and waits for the integrator. Done here: compile check 12 x ok
after every step, key scan OK before every commit, the game's own compiled code run outside Unity where a finding is arithmetic or a timer ("harness"), all Python checks.

New DECISIONS rows: FR-145 (messages wait while a trip is black), FR-146 (arrow up on the bike), FR-147 (level scale). FR-121 corrected. FR-148 and FR-149 are free.

## Findings

| Finding | Cause | Change | Proof |
|---|---|---|---|
| X-C1 loop fade | the step was absolute (14 per second); the loops play at 0.09 to 0.5, so one frame reached silence. The test used a level of 0.5 and 10 ms | `TransitAudio.Fade`: a share of the way, time constant 20 ms, 0 below -54 dB. Same length at every level; used by bike, scooter, car, taxi | harness at 60 fps: chain and tyre 5 frames (83 ms), motor 6, squeal 7; before: 1. Rows in TransitGameTests (all 20 real levels at 10 / 30 / 60 / 144 fps) and RideTests (play, tyre level) |
| X-C2 skip a car ride | `CarRideDirector` counted the held key itself and did not know the option | with "Single press" one press skips, the prompt says "Skip the ride"; with "Hold the key" nothing changed | CarRideTests row (press, no press, both options); on the old code prompt and press both fail |
| J-C1 message twice | the scene that fades out runs on while the next one loads from the save made before | `GameRoot.TripBlack` (scene change, fade of taxi / bus / car, bench wait, card after a train ride): the message timers stand still, the visit rules go on | harness with the real messenger through a trip: 0 twice, 0 under the black; old code 5 and 5. PhoneTests row |
| J-C2 arrow up | arrow up is a pedal key and the phone's scroll key | on the bike and scooter with the phone in the hand it is no pedal; W and the trigger still put the phone away. The pad's right shoulder (next app) no longer rings the bell either: same fault, found on the way | RideTests play rows with a virtual keyboard and pad; a step in TownSmoke |
| J-C3 96 B per frame | `GameScenes.StationOf` cut the station out of the scene key each time | the two built stations come back as constants | harness: 0 B per call (was 112 in .NET), same answers for 200,000 random keys. Rows in RailTests, PhoneTests |
| I-C1 stale prop list | `cafe_layout.py` adds two bicycles after the streets run; the file was not written again | file written by its generator: 3 entries differ (`pr_bicycle_059` gone, `pr_cafe_bike_1` frame 1, `_2` frame 4). `streets_kit.py --instances` writes it alone, `--check` fails when it is stale (new step in `verify_all.sh`). For built scenes `IwWorldBuilder.PatchPropsBatch`; `IwWorldValidate` has a row for it | `--check`: FAIL before, PASS after, two runs byte-identical. In the scenes of the running rebuild exactly these two of 285 props lack their colour, in all three times of day |
| I-C2 note | - | row 12-1 of `I_result.md` corrected (45,792 triangles gone, 45,766 new: paint wear rolled again, not visible in play) | numbers of the check report |
| I-C3 start | the test read the layout, not the Player | `IwWorldValidate.CheckStart` measures the Player object of the three town scenes against the lane graph; GameplayTests uses the same measure and has a row that `origin` is refused | harness with the real lane graph: 3.07 m = PASS for the place in all three built scenes, 0.16 m = FAIL for `origin` |
| K-C1 levels | 58 of 188 clips had no row, the script did not say so | brakes 0.6 -> 0.4, approach chime and melody 0.8 -> 0.6: R_E + 12.2, + 12.4, + 12.1 (were + 15.7, + 14.9, + 14.6), next to the chime in the train at + 12.1. 61 rows; a clip without a row fails. Two folders stand under "elsewhere" with their number of clips (`FtfAudio`: `audio_check_set.sh`; town: `simulate.py`) | run with the real clips and scenes: 124 lines PASS, with the old gains 3 FAIL. Selftest 7 of 7 (4 new) |
| K-C2 credits | any word of any row counted as a clip name; one row held `Textures/*` | a clip needs its name in backticks in a row (or section) that names its folder; a folder covers its files, not its subfolders. CREDITS.md: clip lists in backticks, `*` on the 12 model folders, no row lost | 944 files covered; selftest 13 of 13. The old checker lets 5 of the 6 invented files pass |

## X-C2: every action that is held

| Action | "Long actions: Single press" |
|---|---|
| Interactor with a hold of 0.6 s: locked bike, rental scooter, café things | covered before |
| Skip a car ride (1.5 s) | **covered now** |
| Phone close to the eye (V, right mouse, pad LT) | not this option, but "Phone key: Always focus" does it with one press of Tab. No change |
| Sprint, crouch; pedal hard on the bike (follows sprint) | own options "Toggle" |
| Walk, pedal, throttle, brake, steer | steady movement, no long action |
| Look at a thing: drag to turn it; map and feed drag; slider drag | a drag. The stick, wheel, arrows and d-pad do the same without holding; R shows the text of a thing |
| Taxi "Stop here", bus button, bench, saving, menus | single presses before |

So the ride skip was the only gap.

## Batches for the integrator, in this order

1. Merge `fr/fix2`. Expect conflicts only in `DECISIONS.md`.
2. When the running bakes are through: `Iwatsuki.EditorTools.IwWorldBuilder.PatchPropsBatch` (three town scenes, no re-bake, the world stamp stays). It must say "changed 2:
   pr_cafe_bike_1, pr_cafe_bike_2" per scene. Not needed if the world is built again after this merge.
3. `Game.EditorTools.GameAssembler.AssembleAllBatch` (no re-bake): nothing in GameRuntime changed, but `PhoneController.cs` is part of the assembly hash, so without it
   `GameSceneChecks` refuses every scene. No `ConfirmWorldBatch` for this branch.
4. `Tools/test_all.sh`: new or changed rows in `offline`, `validate`, `gameplay`, `phone`, `ride`, `car`, `transitgame`, `rail`, `rideplay`. `offline` needs the LFS files.
5. New Linux build, `Tools/game/town_smoke.sh` (new step on the bike) and `Tools/game/rail_smoke.sh`.

| Finding | Needs in Unity |
|---|---|
| X-C1, X-C2, J-C1, J-C2, J-C3, K-C1 | code only: batch 3 for the stamp, then a new build |
| I-C1 | batch 2 |
| I-C3 | suite `validate` |
| I-C2, K-C2 | nothing |

## What a tester should look at

- By ear: stop pedalling, let go of the brake, stop the scooter, get out of the car: no click, no loop that hangs on. On the platform: brakes, approach chime and melody
  beside the gates and doors. Nobody has listened to either.
- Bike with the phone in the hand: arrows scroll, W rides on, right shoulder changes the app without the bell. The same on the scooter.
- Options, "Long actions: Single press": a ride finished before is skipped with one press, the prompt has no "Hold".
- Take a taxi with a message due: it sounds once, after the picture is back.
- The two bicycles at the café have different colours.

## Seen, not changed

- `IwWorldStamp` does not cover `Prop_Instances.json` and `Prop_Colliders.json`, though a change of them needs a world build. Adding them changes the hash of every town
  scene now, so I left it; the new row in `IwWorldValidate` finds the materials.
- The car horn at 3 m lies at R_E + 17.0, exactly on the limit for warnings: any raise fails the check. `Car_Reverse_Beep` is loaded but nothing plays it.
- The checks see a new file, not a wrong claim: a foreign model saved directly in `Art/Kit/`, or a texture folder named `Streets_...`, still counts as our own work.
- `verify_all.sh` was not run as a whole: this worktree has no `docs/` and only LFS pointers. Its changed steps were run one by one.

## Lines for the tracking files

- **HANDOVER.md**, checks: "`streets_kit.py --instances` after every change of the layout's props (`cafe_layout.py` too); `--check` runs in `verify_all.sh`. A new clip needs a row in
  `Tools/audio_levels.json` and its name in backticks in CREDITS.md."
- **HANDOVER.md**, traps: "`GameRoot.Blackout` for a new black trip without a get-in fade, set after `SetMode(Scripted)`; the phone's messages wait on it."
- **AUDIO_LOG.md**: "2026-12-22, fix round 2: `audio_levels.py` on the real clips 124 lines PASS; station brakes R_E + 12.2, approach chime + 12.4, departure melody + 12.1; ride loops
  fade in about 0.1 s. Arithmetic and offline runs, no player render."
- **HUMAN_TODO.md**: listening: station brakes, chime and melody; start and stop of the bike and scooter loops.
- **LEDGER.md**: X-C1, X-C2, J-C1 to J-C3, I-C1 to I-C3, K-C1, K-C2 fixed in round 2, as in the table; Unity runs open.
