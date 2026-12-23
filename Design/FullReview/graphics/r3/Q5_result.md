# Q5: view from the train window, station signs (graphics round 3)

Status: finished; the C# side waits as a patch for Q6. Pictures: `/home/user/fr_work/graphics/r3/Q5/`.

## 1. Evening scenery of the train ride (critic 2)

**Cause.** The strips were drawn: round trees, grey blobs, a lavender band. A drawing of 4096 px for 128 m cannot hold a back yard, and its sky was not the sky of the platforms.

**Change.** No drawn shapes any more. The strips are rendered in Blender Cycles from the town's own models: houses with yards, block walls, laundry, sheds, cars, rented flats, two works halls, rice, gardens, greenhouses,
sleeper fences, one level crossing, one block signal, poles with wires, a pylon line and blocks of flats at the horizon. The camera is a slit: straight along the track (so the picture can slide), true perspective up and down
for an eye 2.40 m above the rail. Light: the town's own dusk and night sky, turned as the railway lies (47 degrees); so the right side has the last sun on its walls and the left side stands dark against the glow.
The sky itself is left open (alpha): the skybox of the platforms shows through, torn red clouds and all.

| Layer | Pictures | Metres each | Loop | Height, y0 | Distance L / R | Speed |
|---|---|---|---|---|---|---|
| near_l, near_r | 8 + 8 (+1 for the flashing lamp) x 4096 x 384 | 96 | 768 m | 9.0, -0.5 | 9.0 / 6.5 | 1 |
| mid | 4 x 4096 x 384 | 153.6 | 614.4 m | 14.4, -1.0 | **28 / 26** | 1 |
| far | 1 x 4096 x 256 | 204.8 | 1229 m of land | 12.8, -1.0 | 42 / 40 | **1/6** |

Loops of 768 and 614.4 m: the same pair of near and mid pictures meets again after 3072 m; the ride is 2.4 km.

Files: `Tools/world/station/scenery.py` (layers, grading, ground, scenery.json), `scenery_world.py` (the models and the three lines), `scenery_view.py` (what a passenger sees, without Unity; `--check`),
`Assets/Iwatsuki/Shaders/IwScenery.shader`.

**Proof.** Unity (this tree with `Q5_cruise.patch`, the carriage of round 2, the look filter from `Tools/ftf_reference.py`): `unity_train_before`, `unity_train_evening_after`, `unity_train_night_after`, six places of the ride each.
The shader compiles without error; at night the carriage still stands mirrored in the pane, now with small sharp lights behind it. Without Unity (`scenery_view.py`: layers at their real distances and speeds, pane, filter):
`evening_left_*`, `evening_right_*`, `night_*`, `strip_near_r_evening` (one whole loop). `scenery_view.py --check` (joints, cut tops, brightness): the old pictures fail six lines, the new ones pass all 26.

**Cost.** Texture memory as before: 21 pictures of 1.6 Mpx and one of 1.0 per time of day (before 16 + 1 of 2.1 Mpx). Draws: 5 quads more in the loops, at most 2 or 3 per layer in view. Blending instead of cut-out: three
layers of overdraw in the window area only. No light, no bake: nothing here is lightmapped.

**Making them again** takes about 5 minutes on a free machine, an hour on a loaded one: `scenery.py --missing` renders only what is not there, `scenery.py --json` writes only the json and the ground.
The evening strips were rendered at 50 to 100 % of their size and enlarged, the night strips at 50 % (`--render`, machine load); after the merge `scenery.py --render 1` gives sharper roofs, if somebody has the hour.

## 2. Printed timetables (R4R-3)

**Cause.** `station_art.py boards()` drew random minutes. **Change.** One sheet per station from `iwatsuki_trains.json`, with the rounding of the boards (`RailTimetable.At`, `Hhmm`): `timetable` (Iwatsuki: 147 trains to
Omiya, 05:16 to 00:28; 146 to Kasukabe and Kashiwa, 05:36 to 00:49), `h_timetable` (Higashi: 145 and 144, without the expresses). Red = section express, green = ends before Kashiwa. The printed times stand in `art.json` ("printed").
**Check.** `station_art.py --check`: 4 FAIL on the old state, 4 PASS now; it fails again when the trains change and the sheet does not.

## 3. Displays on the train (R4R-4)

`dest_led` says 大宮 ↔ 柏 (both ends of the line) and no type of train: true for locals, section expresses and both directions.

## 4. Name boards over the entrances (critic 13)

Iwatsuki 4.2 x 1.31 m (was 6.4 x 2.0), Higashi 3.2 x 1.0 m (was 5.12 x 1.6). Three pairs of tubes, one pair at 68 % and yellower, dim ends between them, dust and rain lines from the upper edge, insects on the bottom of the box, moths,
droppings. `StationFront` takes the size from `signs.json`, frame, struts and light follow: no C# change needed.

## 5. Ticket machines (critic 20)

The blue field is not empty in the game (`FareMachine.Idle` writes into it); it is empty in the editor's pictures. What was right: three equal machines. New in the atlas: `tm_broken` (page off, a sheet of paper taped over it),
`tm_sleep` (closed), `tm_money_off` (panel without lights, one red lamp). Placing: ask 5.

## What the integrator runs

1. Asks 1 to 6 first (Q6), then the rail scenes: `Game.EditorTools.RailScenes.BuildAllBatch`. The scenery needs no new bake; the smaller name boards do (their light falls on the steps).
2. `Tools/rebuild_all.sh:76`: `scenery.py` becomes `scenery.py --missing` (44 Cycles renders otherwise).
3. Delete the two orphans `Assets/Iwatsuki/Station/Materials/Car/Scn_near_r_2b_{Evening,Night}.mat` (their pictures are now called 3b).
4. `Tools/verify_all.sh`: two more lines, both without the Editor (numpy, scipy, Pillow): `step printed_timetables "$PY" Tools/world/station/station_art.py --check` and `step train_scenery "$PY" Tools/world/station/scenery_view.py --check`.
5. `HANDOVER.md` (view from the train): add "the strips are Blender renders of the town's models; `scenery_view.py --out x.jpg --side l --ride 0,100` shows them without Unity".

## What the integrator looks at

- `RailCapture` Train_Interior evening `seat_eye`, `window_seat`, `n_seat`, `bench`: does the sky in the pane fit the sky on the platforms? Are roofs and wires smooth?
- Night `n_window`, `seat_eye`: the carriage must still stand mirrored in the pane; if the lamps outside compete with it, lower `SceneryEmissionNight` (white now) in `CarriageBuilder.Cruise.cs`.
- The moving picture: `RailScenes` ride at top speed, 20 seconds, both sides: jumps at the tile joints (none in the numbers), poles against the catenary masts of `Masts()`.
- `east_stairs`, `north_stairs`, `north_plaza`: name boards; `ticket_machines`: three different machines.

## Not done, not sure

- The sky in the Unity pictures here is not yet turned as on the platforms: that comes with `RailScenes.AddSky` in the carriage (Q6, FR-482). Then the glow stands on the left side, as in `evening_left_after`.
- No moving picture was looked at in the engine, only still places of the ride.
- `unity_*`, `board_*_after_composite`: put together outside the game's own capture (the scenes of this tree have no look camera); the final word has `RailCapture`.
- The right side (away from the sunset) is dark: walls of 30 to 50 of 255 under a violet sky. True to the platforms' sky, but quieter than the left side. If it is too dark: raise `SceneryEmissionEvening` (0.85) towards 1.

## Asks (Q6, C#)

1. to 4. are ready as `Design/FullReview/graphics/r3/Q5_cruise.patch` (`git apply` on the tree of Q6 works, compiled here): `CarriageBuilder.Cruise.cs`, `RailTests.cs`, the comment of `SceneryStrip.cs`:
   - `MidZL = 28f, MidZR = 26f`; `FarParallax = 1f / 6f`. NearZL 9.0, NearZR 6.5, FarZL 42, FarZR 40 stay.
   - `SceneryMaterial`: strips with alpha use the shader `Iwatsuki/Scenery`, queues far 2900, mid 2910, near 2920 (the panes are 3000). With the old cut-out material the pictures also work, roof edges and wires then show steps.
   - `LoadSceneryConfig` defaults: far 204.8 m, 12.8 m, y0 -1, 4096 x 256; mid 4 x 153.6 m, 14.4 m, -1; near 8 x 96 m, 9 m, -0.5 (4096 x 384); ground bands far_l and far_r end at 44 m.
   - `RebuildTilesBatch` also makes the far strips again.
   - `RailTests`: 20 tiles instead of 15; new check: strips blended, far ones first, all before the panes.
5. `StationBuilder.Deck.cs MachineBody`: Iwatsuki machine 0 as it is, machine 1 `tm_broken`, machine 2 `tm_sleep`; Higashi machine 0 as it is, machine 1 `tm_sleep`; both with `tm_money_off`, without the `Screen` quad, without glow,
   and their `Use` collider without `FareMachine` (`RailWiring.Machines`: skip a machine without `Screen`). `RailWiring.Machine`: write the idle text at build time, so that the editor's pictures show it.
6. `StationBuilder.Furniture.cs` Higashi `Case_Island` and hall `Timetable` (:301, :312): `"h_timetable"` instead of `"timetable"`.
7. `Tools/world/station/shots.json`: a view to the other side, the one with the sunset (there is none): `{"scene": "Train_Interior_Evening", "set": "views", "name": "left", "pos": [0, 2.3, -1.02], "yaw": 0, "pitch": -2}`, the same for the night.
