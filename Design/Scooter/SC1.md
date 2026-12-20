# Stage SC1: rental core

Dec 20, 2026 · scooter build session (BUILD_PROMPT section 6). Commit 21340224 on `claude/project-thread-opnbcm`; fixes from review R1 in 32e0ba69, Unity fixes in ffffc0cd and 250725a2.

## What was built

- `Assets/Game/Runtime/Ride/RideVehicle.cs`: the shared base of `PlayerBike` and `ShareScooter` (profile, seat, yaw, ridden state, park, follow, rider parts, condition, `SpeedCap`, `CanDrive`, `ToggleMode`, `SnapParking`, `HasBell`, `Hidden`). `BikeRider` rides any `RideVehicle`; pushing stays bike-only. `PlayerBike` behaviour unchanged (all RideTests still pass).
- `RideProfile.kerbSpeed`; `RideZone.motorOnly` + `NoRideZone.Motor` (SC-6); Ride map action `Mode` (M, d-pad down; SC-3); `Player/App4` (key 4).
- `Assets/Game/Content/share.json` + `ShareContent`: operator のりば, profile `escooter` (SC-2), ports A / B / C (+ station, list only), fleet of 8, battery / fare / reserve numbers, quiz, prompts.
- `ShareModel` (plain C#), `ShareSystem`, `ShareScooter`, `SharePort`; `SaveData.share` (`ShareSave`, no version bump).
- `GameAssembler.Share.cs` (step "Share" after "Bike"; `AssembleAllBatch` patches the three Iwatsuki scenes, SC-12 for the port primitives).
- `Assets/Game/Editor/ShareTests.cs`.

Deviation from the prompt: no separate `PatchShareBatch`; `AssembleAllBatch` already replaces only GameRuntime and runs the share step (one patch batch for bike and scooter).

## Gate SC1

| Check | Result |
|---|---|
| Offline compile (`Tools/game/compile_check.sh all`) | 0 errors, runtime and editor |
| `Game.EditorTools.ShareTests.RunBatch` | 69 PASS, 0 FAIL (incl. the dev-console checks added in SC4) |
| `RideTests.RunBatch` (edit) | 82 PASS, 0 FAIL (8 profile rows, scooter mode row added) |
| `RideTests.RunPlayBatch` (play: 0 steps while riding, 0 B per rider tick, cruise, kerb 0.15 climbs / step 0.30 stops, zone stop, phone) | 12 PASS, 0 FAIL |
| `step_event` golden | 30 / 30 PASS, bob samples bit-identical |
| `AssembleAllBatch` (evening, night, day) | 0 FAIL; share step checks: profile, 3 ports, 8 scooters, slots grounded, outside zones, free of world colliders, stock docked. 1 pre-existing menu-pose WARN |

Allocation: the play batch measures 0 B per rider tick; a scooter-specific 0-GC frame test was not added (open item from R1).

Fixes the Unity run needed: own road-glow material folder (`Assets/Game/Art/Share/Materials`), push speed measured by displacement (CharacterController.velocity is 0 in edit mode), a front-wheel probe and a bike home-spot ground probe. The last two were dropped when the bike branch head (1beab72) was merged: that branch fixed both its own way (`FrontBlocked` box sweep with a 16 deg ramp check; `GroundAt` from y 2), and its versions are kept.
