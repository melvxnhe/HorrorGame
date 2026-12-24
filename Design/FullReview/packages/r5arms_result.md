# r5arms: the player's arms on the bike and the share scooter (R5V-1)

Branch `fr/r5arms`, base 194a6c4e. DECISIONS FR-520 to FR-523. Pictures, before and after from the same eye: `/home/user/fr_work/graphics/r3/R5V/` (`arms_bike_1/2.jpg`, `arms_scooter_1/2.jpg`).
**No Unity here**: the new rows in RideTests and ShareTests are compiled, not run. The maths they test was run offline (below).

## Finding and cause
The finding is right. `people.py arm()` made one object from hand to shoulder, and both assemblers hung it under the steer pivot: at 35 degrees of lock the shoulder went half a metre with the bar, and its rounded sleeve end lay in the open from 10 (bike) and 15 (scooter) degrees below the horizon.

## Change
- **Models** (`people.py`, `body_cut.py`, `bike_build.py`, `share_build.py`): `HandL/R`, `ForearmL/R`, `UpperarmL/R` instead of `ForearmL/R`. Cut at the wrist and at the elbow, every joint a half ellipsoid against a flat lid. The JSON files have the joints (`arms`). All old objects keep name, pivot and material. 10,245 -> 10,563 triangles (bike, 3.1 %), 9,032 -> 9,408 (scooter, 4.2 %). No new material or texture.
- **Run time** (`RideArms.cs`, new; `BikeViewmodel`, `ShareScooter`): the hand is a child of the bar. Forearm and upper arm are set after the bar, in the vehicle's own space, so lean and slope play no part. No allocation.
- **The shoulder** is exactly still with the bar straight and on the inner side. On the outer side the arm is up to 20 cm too short: there it comes forward along the arm by what is missing, 0.21 m (bike) and 0.11 m (scooter) at 35 degrees, always behind the eye (6 and 2 cm).
- **States**: brake, bell and stand only move their own levers, the hand stays on the grip. Arms and legs are hidden from the first moment of getting off and on a parked vehicle, as before; the scooter's `Park` puts the arms back with the bar, the bike does it in the first frame of the next ride.
- **Assembler**: `BuildArms` for both vehicles; six arm renderers, one light sample for all (no step of light at a joint); they stay out of the merged parked scooter. +4 draws while riding, 0 when parked.
- **Checks**: `check_figures.py` has the sleeve test, `rebuild_all.sh` runs it (models), `verify_all.sh` too (5 s; exit code 2 = LFS pointers, "not checked"). RideTests 4 rows, ShareTests 2 rows; the assembler counts the arm parts of the bike and of every scooter. The wrong sentence in `Q4_result.md` is corrected.

## Proof
Smallest look down at which the sleeve end covers 0.7 % of the picture, over all looks to 110 degrees to the side / straight ahead (`check_figures.py`):

| Bar | bike before | bike now | scooter before | scooter now |
|---|---|---|---|---|
| straight | 35 / never | 35 / never | 40 / 60 | 40 / 60 |
| 20 degrees | 20 / 55 | 35 / 65 | 25 / 45 | 40 / 55 |
| 35 degrees | 10 / 55 | 35 / 50 | 15 / 30 | 40 / 50 |

- `check_figures.py --fbx` on the models of the finding: 8 FAIL; on the new ones ALL PASS.
- C# `RideArms.Reach` run offline against the Python copy, 284 poses: 0.0007 mm apart at most. Bone lengths exact, inner shoulder 0.0000 mm, elbow 105 to 173 degrees (bike) and 86 to 170 (scooter), at most 7.5 mm of elbow per degree of bar: these are the limits of the test rows.
- Inside of a sleeve in sight: 1.2 cm2 (4.8 before). Nearest own part 0.44 / 0.45 m.
- `wcompile.sh`: 12 x ok. Key scan OK. `rebuild_all.sh --check` and `--selftest`: 0 FAIL.

## Left (FR-522)
- The camera does not lean with the bike. In a fast bend the sleeve end shows from 25 to 35 degrees down when one looks 70 to 100 degrees into the bend; at 20 degrees of bar that is 10 to 20 degrees earlier than before.
- At full lock with the knee up the hand on the bar reaches 5 cm into the thigh (7 to 8 before), 2.4 cm at 20 degrees.
- The wrist folds 50 to 68 degrees at full lock. It looks like a wrist, but it is a hard fold.

## For the integrator
1. The main tree has uncommitted FBX files of 16:11. Put `PlayerBike.fbx` and `ShareScooter.fbx` back to HEAD before the merge and take the ones of this branch (4709d625..., c510362b...); the `.meta` files are not touched here. The other `Veh_*.fbx` of 16:11 have to be committed: those at HEAD are older than Q4, and `check_figures.py` (now in `verify_all.sh`) has 4 FAIL on that bus (tried).
2. Import, then `Game.EditorTools.GameAssembler.AssembleAllBatch` and the occlusion step (stage `finish`). No bake. Without the assembly the scenes have forearms without hands.
3. Unity writes: the scenes, the merged parked scooter, the `.meta` files of the two FBX if the importer wants to.
4. `RideTests.RunBatch`, `ShareTests.RunBatch`, `GameSceneChecks.RunBatch`, then `python Tools/world/people/check_figures.py`.
