# Q4: vehicles and people (graphics round 3, repairs of review round 4)

Branch `fr/q4`. Pictures (before and after from the same camera): `/home/user/fr_work/graphics/r3/Q4/`. DECISIONS FR-460 to FR-466. No new texture, no new material, no new draw.

## Points

### R4V-1: the player's own arms, bike and scooter (FR-460)
- **Cause**: the arms were cut out of the figure by bone weight, triangle by triangle, so every rim was torn and open; the shoulders of the pose stood in front of the eye, so the open ends were inside the picture.
- **Change**: `Tools/world/people/body_cut.py` (new) cuts a body with a plane and closes the cut with a half ellipsoid of the same cloth. `people.py arm()` cuts forearm, upper arm and sleeve this way; both sides of the elbow are balls, because the forearm turns with the bar and the upper arm does not. New poses `fp_bike` and `fp_share`: shoulders 27 / 13 cm behind the eye, half a metre below. Names, pivots, eye and hands on the grips are unchanged.
- **Proof**: `bike_saddle_before/after.jpg`, `scooter_saddle_before/after.jpg`: 18 looks each, yaw to 110, pitch to 70, bar -35 to 35, pedals round. `check_figures.py` (new): largest look into a hollow part 4.8 cm2 (bike, inside of the sleeve hem at a lock) and 0.1 cm2 (scooter); 259.6 and 127.2 on the old models. Nearest own part 0.44 / 0.47 m (0.34 / 0.37).
- **Left**: there is no torso. Who looks right round and straight down at full lock sees a closed sleeve that ends in the air. *Corrected in review round 5 (R5V-1): the whole arm turned with the bar, the upper arm too, so the loose sleeve end was in the picture at ordinary looks (10 to 25 degrees down) from about 20 degrees of lock. Repaired in FR-520 to FR-523, `Design/FullReview/packages/r5arms_result.md`.*

### R4V-2: knees and trousers (FR-461)
- **Cause**: thigh and shin were open tubes with torn edges, and bent by some degrees against the bone, so they gaped at every pedal angle but one.
- **Change**: `vehicles_build.py rider_body()` and `rider_legs()`: thigh and shin straightened onto the bone, ball ends of one radius around hip and knee. Used by the traffic cyclist and by the player's legs on the bike.
- **Proof**: `cyclist_before/after.jpg` (nine views, nine pedal angles); checker 0.5 cm2 for the cyclist, 186.6 before.

### R4V-3: elbow through the bus wall (FR-462)
- `people_prepare.py`: the phone arm's elbow in front of the body; `bus_build.py`: seat point 2 cm further in. Widest point 0.980 m, inner wall 0.990, before 1.104.

### R4V-4: shins in the platform (FR-463)
- `bus_build.py`: `Passenger_2` sits on `bus_7` on the low floor, pose mirrored. All soles stand on the floor. `bus_4` to `bus_6` stay free (`BusDirector.PickSeat` gives the player `bus_4`).

### R4V-5: bats in the roofs (FR-466)
- `iwatsuki_smalllife.json`: heights 12.5 and 12.8 m. By the finding's own formula (path of `IwBirds.shader`) 0 % of the way lies inside a building; before 13.7 % (lane) and 2.6 % (moat).

### Critic 18: post beside the bus seat (FR-464)
- **Cause**: `bus_build.py cell()` asked for the first corner of an outline segment. The right side and the rear run backwards, so the post was drawn one segment late and as wide as a window.
- **Change**: it asks for the middle of the segment. Posts 6 cm on both sides; the stop buttons stand on posts now, they had been standing on glass. Seat eye and anchors are unchanged, so no data and no test moves.
- **Proof**: `bus_seats_before.jpg`, `bus_seats_after.jpg` (seats 4 and 6, ahead, 40 to 45 and 80 degrees to the right, near plane of the game); `bus_before/after.jpg` for the outside and the woman on her seat (its black slabs come from a preview near plane of 0.3 m).

### Critic 15: car paint (FR-465)
- **Change**, `IwPaint.shader`: dirt linear up to 0.8 m, full at the sill, upper edge broken along the car by three sines (no texture), other pattern and other strength per colour; dirt takes metal and mirror away. `IwSkyMirror.cginc` (only inside `IW_LAMP_LINE`, which only IwPaint defines; IwProp and IwPaintGlass share the file and stay as they were): `_LampLine` draws the street lamps along shoulder and roof edge. Values: `Tools/world/materials/looks/vehicles.json`.
- **Cost**: five sines and two exponentials per pixel plus simple arithmetic (estimated, not measured), 0 texture reads, no keyword.
- **Proof so far**: `paint_numpy_before_after.jpg`, a numpy copy of the shader on the hatchback (evening, night, day; white, silver, blue). It is **not** a picture of the game.
- **Not proven in Unity**: no game picture exists with the new paint. One Unity run (14:22) built 620 materials and all vehicle prefabs, 0 FAIL, 0 warnings, but took no picture (see Notes). The same log showed that commit 5cac8e96 broke `Iwatsuki/Prop` and `Iwatsuki/Clear Glass` (undeclared `_LampLine`; I had thought only IwPaint sets `IW_LAMP_STREAK`). Repaired in 8fd90c42 by a define of its own; the repaired text has **not** been compiled by Unity yet. Reason to expect that it does: IwPaint compiled without an error with the same lines, and for the other two only the new block is gone. Take the head of the branch, never 5cac8e96 alone.
- **Not done** of the critic's list: water marks on the glass and the inspection sticker (both need a texture).

## Cost
Triangles, nearest step: PlayerBike 7569 -> 10245, ShareScooter 7401 -> 9032, Veh_Bicycle 6873 -> 8571, Veh_Bus 52920 -> 52907. Textures 0 MB, draws 0.

## What the integrator runs
1. `/home/user/bpyvenv/bin/python`: `Tools/world/traffic/vehicles_build.py`, `Tools/world/transit/bus_build.py --notex`, `Tools/world/bike/bike_build.py`, `Tools/world/share/share_build.py`; then `Tools/world/people/check_figures.py` (1 min, must end without FAIL). `people_prepare.py` is **not** needed, its results are in `Tools/world/people/src/`.
2. Unity: `IwMaterialBuilder.BuildBatch`, vehicle prefabs and small life (both part of the world build), `GameAssembler.AssembleAllBatch`. No bake for any of this.
3. Suites, **none of them was run here**: ride, car, share, transitgame, traffic, and small life (`IwSmallLifeTests`, the bats). Two runs were queued and withdrawn after 20 minutes each, other builders' Editors were running all the time. Ready to use: `/home/user/fr_work/graphics/r3/Q4/ZzQ4.cs.txt` (copy to `Assets/Game/Editor/ZzQ4.cs`, do not commit) does shader check, the six suites and the vehicle pictures in one Editor start: `Game.EditorTools.ZzQ4.Batch -vehPoses /home/user/fr_work/graphics/r3/Q4/poses.json -iwRes 960x540 -iwNoWalk -mipLimit 1 -iwOnly pv_ -iwOut <folder>`. The poses are those of `r2/P5/after`, so before and after can be laid side by side. `-mipLimit` changes `ProjectSettings/QualitySettings.asset`: take that file back afterwards.
4. First thing to check in the log: no `Shader error`.

## What to look at
- Bus seat 4 straight on and to the left, seat 6: open windows, thin posts.
- Parked and moving cars under a lamp and between lamps, evening, night, and by day: is the line on the shoulder there, is it too much on white and silver? One number turns it: `_LampLine` in `looks/vehicles.json`.
- From the saddle of bike and scooter: straight down, 70 degrees to each side, full lock.
- Bats above the lane at the mound in the evening.

## Notes
- **Unity in the builders' trees loses the walking rig** (`no FtfLookCamera (walking rig missing)`, captures and play suites fail; seen by Q2, Q6 and here). Cause: `FtfLook.dll` of these trees was compiled with absolute paths in its table of script types (`\home\user\...\FtfLookCamera.cs` instead of `\Assets\...`), so Unity finds no class for seven scripts of `Assets/FtfLook/Runtime`. It hits the first assemblies that are compiled in a run. Remedy: delete `Library/ScriptAssemblies/FtfLook.dll` and `Library/Bee/artifacts/2400b0aE.dag/FtfLook.dll` and start again (not tried here; in Q6's tree the second compile of that file brought all seven back). Look for it with `strings -a Library/ScriptAssemblies/FtfLook.dll | grep home` if a tree of the integrator shows the same line.
- `Design/HANDOVER_HISTORY.md`, `Design/Bike/*.md` and DECISIONS BK-8 speak of a near plane of 0.3 m; `FtfLookCamera.prefab` has 0.1. The comment in `BikeViewmodel.cs` is right now, the old texts were left.
- `check_walkable.py` 0 failing stations, `check_lanes.py` PASS, `check_credits.py` OK, `check_secrets.py` OK, compile check ok for all assemblies.
- `check_clearance.py`: 0 cars, 2 hits on one umbrella stand (`pr_p4_020`, 6 cm from `b_rrd_02`); not from this package, no prop was moved here.
