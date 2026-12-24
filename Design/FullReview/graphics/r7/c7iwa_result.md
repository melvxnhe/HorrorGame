# c7iwa: Iwatsuki station and the ground of both plazas (critics' round 7)

Branch `fr/c7iwa`. Nothing here was run in Unity: C# compiles (`wcompile.sh`), geometry and light are proven by numbers outside the engine.

| Finding | Cause | Change | Proof | Cost |
|---|---|---|---|---|
| C7D-1 dark band on the platforms | track signs at x -30, 7 cm under the canopy lamp at x -30 | signs at -32.5 (`StationBuilder.Track.cs`) (FR-670) | direct light on the floor at x -30, relative: evening 14 -> 132, night 0 -> 231 | none |
| C7D-5 platform 1 without a lamp for 10 m | lamps beside departure boards were left out | they stand 2.1 m along (x -17.9 and 42.1) (FR-670) | x -23: 0 -> 14, x -20: 23 -> 85, x -18: 69 -> 154 | 2 baked lights |
| C7E-2 hard edge across Higashi's plaza | `MakeLight` never set the range of a rectangle: 10 m | 20 m hall panels, 30 m lit pictures (FR-671) | see the critic's 10.6 m edge | some bake time (rectangles reach more texels) |
| C7D-2 ground of a test scene | paving at double size, asphalt picture without wear | town shader, town pictures, one wear map per plaza (FR-672) | mean asphalt 0.31 -> 0.34, paving 0.50 -> 0.49, spread x 3.8 and x 2.1 | 2 maps (1024 x 768, 1024 x 1024), 4 materials more per station |
| C7D-7 tangle on the ticket machines | two sizes, no line gap | one sentence, full size (FR-675) | read | none |
| C7D-3 station name a grey smudge | uneven tubes and rain across the letters in the picture | `sign_front` brighter and even (`signs.py`; FR-673), also Higashi's name | ground behind the letters 187 / 193 / 131 -> 207 / 209 / 178 | 2 pictures |
| C7D-4 plaza without life, rotary closed all round | the builder made slabs, two shelters and nothing else | ways to the road, gutters, tactile path (FR-674); bicycles, trees, 2 parked cars, telephone box, post box, map, guard pipes, power poles, weeds (FR-676) | walking routes, colliders, coplanar faces, lightmap coordinates: below | `n_vending` +4.3 % triangles, all others less (FR-677) |
| C7D-6 bike park black behind the front | one row of lamps at the front | second row 4 m further in, intensity 0.6 (FR-678) | preview render | 11 baked lamps more in the evening, 8 at night |
| C7D-8 door leaf behind the window pane | two leaves seen through glass | none: the critic asks for none | - | - |

## Triangles (whole view, new against the measured totals)

| View | Change |
|---|---|
| taxi_rank | +1.6 % |
| plaza_vending | +2.5 % |
| n_vending | +4.3 % |
| n_edge, n_bench, n_kiosk, n_front, p1_empty | -2 to -5 % |
| passage, ticket machines, gates, hall | -9 to -30 % |

## Checked outside Unity

- The real plaza code ran with a small stand-in for Unity; its meshes were measured.
- 14 walking routes over the plaza are clear by 0.41 m or more (arrival to stairs 1.00 m, bus stops 0.55 m, the two ways 3.6 m).
- A copy of `RailTests.SolidThings` in Python: 17,422 places, none where one gets into a thing; all 10 kits have a collider that fits.
- No overlapping faces in one plane. No new overlaps between colliders.
- Lightmap coordinates from the project's own `IwLightmapUv.Layout`: 0 to 1, at most 0.004 beyond (as in the old meshes), no NaN.
- Evening and night write different content to one mesh file only for `PlazaProps`, and that one asks for the time (own `_Night` file).
- Five preview pictures (Blender, not the game's shader) looked at: arrival, taxi rank, vending machines, back to the road, west corner.

**Not checked:** anything in the engine: material look, the bake, brightness of the views, `RailTests`, RailSmoke.

## Files of others that I touched

`StationBuilder.cs` (Cfg: ranges, wear rectangles), `StationBuilder.Art.cs` (import of the wear maps), `StationBuilder.Furniture.cs` (ranges of the lit pictures), `StationBuilder.TownKit.cs` (`KitCar` has an optional last value `gone`), `RailTests.cs` (test `PlatesAndLamps`), `FareMachine.cs` (idle text). For Higashi (c7hig): the picture `front_higashi.png`, the ground materials `Hi_Paving`, `Hi_Kerb`, `Hi_Asphalt`, `Hi_RoadLine` and `PlazaWear_Higashi.png`. `Kit.cs` also gives `Hi_BikeCard`, `Hi_BikeDark` and `Hi_BikeBasket`, which `BikeCard` uses in both stations.

## For the integrator, in this order

1. Merge. If c7hig moved its plaza (kerbs, stops, planters), change `higashi()` in `Tools/world/station/plaza_wear.py` to match and run it: `/home/user/bpyvenv/bin/python -I Tools/world/station/plaza_wear.py`.
2. The town's materials and kits must be there first (`Assets/Iwatsuki/Materials`, `Generated/Kit`): the stations load them by name and only warn when one is missing.
3. `Tools/unity/run_method.sh Game.EditorTools.RailScenes.BuildAllBatch` (or the three single ones), full bake. Search the log for `StationBuilder: WARN`: a missing picture, kit or material key shows only there.
4. `RailTests`, then RailSmoke, then the pictures.

## Look at this after the bake

- Platforms at x -30: no dark band; signs at x -32.5 hang between two lamps.
- Mean brightness of `plaza_vending`, `taxi_rank`, `n_vending` within +-10 %. If `taxi_rank` is too bright: lower the second row in the bike park (0.6, `StationBuilder.Lights.cs`). If the plaza is too dark: colour of `Paving` and `Asphalt` in `Kit.cs`.
- Higashi's plaza 10.6 m from the hall: no edge in the light.
- Ground of both plazas: wear lies where the kerbs and stops are, not beside them.
- Station name from the arrival point: three characters readable.
- Telephone box in the evening: lit, not dark. Bicycles and weeds: no black or white cards.
- Wires against the sky: thin, no flicker.
