# Q5: view from the train window, station signs (graphics round 3)

Status: in progress. Pictures: `/home/user/fr_work/graphics/r3/Q5/`.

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

## Asks (Q6, C#)

1. `CarriageBuilder.Cruise.cs`: `MidZL = 28f, MidZR = 26f`; `FarParallax = 1f / 6f`. NearZL 9.0, NearZR 6.5, FarZL 42, FarZR 40 stay.
2. `SceneryMaterial`: for `alpha` use the new shader instead of the cut-out Standard material:
   ```csharp
   if (alpha && tex != null)
   {
       mm.shader = Shader.Find("Iwatsuki/Scenery");
       mm.SetTexture("_MainTex", tex); mm.SetTexture("_EmissionMap", tex);
       mm.SetColor("_EmissionColor", night ? SceneryEmissionNight : SceneryEmissionEvening);
       mm.renderQueue = id.StartsWith("far", StringComparison.Ordinal) ? 2900 : id.StartsWith("mid", StringComparison.Ordinal) ? 2910 : 2920;
       return;
   }
   ```
   The pictures also work with the cut-out material (roof edges and wires then show steps).
3. `LoadSceneryConfig` defaults in step with scenery.json: far 204.8 m, 12.8 m, y0 -1, alpha true (4096 x 256); mid 153.6 m, 14.4 m, -1, 4 tiles; near 96 m, 9 m, -0.5, 8 tiles (4096 x 384); ground bands far_l and far_r z1 = 44.
   Comments that name "6 x 128 m and 3 x 204.8 m": now 8 x 96 m and 4 x 153.6 m (also in `SceneryStrip.cs`).
4. `RailTests.cs` "scenery: every tile has its own picture": `tiles == 15` becomes `tiles == 20`. New check: every `Scn_` strip material with alpha uses `Iwatsuki/Scenery` and the queues far < mid < near < 3000.
5. `StationBuilder.Deck.cs MachineBody`: Iwatsuki machine 0 as it is, machine 1 `tm_broken`, machine 2 `tm_sleep`; Higashi machine 0 as it is, machine 1 `tm_sleep`; both with `tm_money_off`, without the `Screen` quad, without glow,
   and their `Use` collider without `FareMachine` (`RailWiring.Machines`: skip a machine without `Screen`). `RailWiring.Machine`: write the idle text at build time, so that the editor's pictures show it.
6. `StationBuilder.Furniture.cs` Higashi `Case_Island` and hall `Timetable` (:301, :312): `"h_timetable"` instead of `"timetable"`.
