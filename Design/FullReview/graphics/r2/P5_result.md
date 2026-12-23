# P5: vehicles and people (graphics loop, round 2)

Branch `fr/p5`. Pictures: `/home/user/fr_work/graphics/r2/P5/` (`before/`, `after/`). DECISIONS numbers FR-330 to FR-336.

## Changes

| Change | State | What and why |
|---|---|---|
| People (FR-330) | built | Seven figures in thirteen poses instead of capsule dolls: driver of every car, van and truck, taxi driver, bus driver, three bus passengers, cyclist, scooter rider, ride driver, the player's own arms and legs on the city bike and the rental scooter. Bodies, faces, hair and clothes from the CC0 data of MakeHuman; `Tools/world/people/people_prepare.py` shapes, dresses and poses them (hands closed round the wheel or the grip, feet on the pedals), lets the cloth fall into folds (`drape.py`, own solver), bakes the shadow of the body on itself and packs one atlas per figure. No figure is like a real person; no logo is left on the clothes. The rider's top still changes colour (tint mask, per vehicle). |
| Light in the bus (FR-331) | built | The ceiling lamps now light seats, floor, poles and passengers: baked per corner by `cabin_light.py` into vertex blue, shaders `Iwatsuki/Cabin` and `Iwatsuki/Person`. No Light component. The driver's part stays dark, as in a real bus at night. |
| Number plates (FR-332) | built | 14 invented plates (6 kei, 6 white, 2 green for taxi and bus) instead of one blank one: area name of the town itself, which no vehicle office uses, and kana that are never issued. |
| Lamps (FR-333) | built | A lit lamp shows its core, its bowl, the light line and the LED blocks of the brake lamp instead of a white or red slab. One map for all lamps, no extra draw. The rear plate is lit by its small lamp. |
| Car details (FR-334) | built | Rain visors over the door windows, roof mouldings, rear wiper, inner mirror with drive recorder and inspection sticker, a silver sun shade behind the windscreen of two kinds of parked cars; hubcaps with ten spokes and brake dust (they were the brightest part of a car in the dark). No new material. |
| Taxi cabin (FR-335) | built | The rear pay screen was a flat blue slab that burnt out at night: now a picture (ways to pay in generic words, a line on the belt) at a brightness that keeps it readable. The lace covers were two white cards with sharp corners: now one cloth over each headrest, rounded, with a net, flowers, a hem and scallops, in the tone of cotton in a dark car. The roof lamp keeps its lettering. |
| Instruments of the ride car (FR-335) | built | Two amber discs and an amber bar became dials with numbers and needles, an odometer and a radio display. They sit in the empty parts of the taxi's digit atlas: no new texture, no new material. |
| One light sample per vehicle (FR-336) | built | Every renderer of a vehicle reads the light probes at one point 1.1 m above its middle. Before, a wheel or a driver near a shop window could be lit while the car around it stayed dark. |
| Dark hair, kick stand | built | Black hair was darker than the night (2 to 5 % grey) and read as a hole in a lit picture: about twice as bright, still black hair. The stand of the driving bicycle dragged on the road: folded up. |
| The player's own hands (part of FR-330) | built | On the bicycle the fingers lay along the fore-aft grip and the thumb stood in the air: now the hand closes round it. Hand and forearm are one skin (fine dark slits at the wrists are gone), on the rental scooter, too. Pictures `blender_hands_before.jpg` / `_after.jpg`. |
| Rigged, walking or breathing figures | dropped | A skinned mesh on each of up to a dozen vehicles; only the riders' legs move, as before. |

Every figure the game shows was looked for: the café, the shops, the trains and the platforms have none; the only people are the ones in and on vehicles.

## Numbers

Triangles and draws (mesh and material pairs) of the nearest level of detail; the far levels are unchanged.

| Vehicle | Triangles before -> after | Draws before -> after |
|---|---|---|
| Hatch / KeiTall / KeiHeight | 12 158 -> 14 931 / 11 268 -> 14 160 / 10 962 -> 13 867 | 9 -> 9 each |
| KeiVan / KeiTruck / Minivan | 10 924 -> 13 877 / 7 538 -> 10 137 / 13 232 -> 16 144 | 9 / 8 / 9, unchanged |
| Taxi | 18 176 -> 25 502 | 42 -> 37 |
| Bus with driver and three passengers | 20 135 -> 52 920 | 89 -> 76 |
| Ride car (cabin, only while the player rides) | 17 806 -> 25 896 | 31 -> 27 |
| Bicycle / scooter with rider | 3 225 -> 6 873 / 2 890 -> 5 811 | 22 -> 17 / 15 -> 11 |
| Player's bike / rental scooter | 4 177 -> 7 569 / 5 442 -> 7 401 | 30 -> 28 / 41 -> 39 |
| Parked cars (8 kinds, in the fixed views) | + 226 to + 422 each (1.7 to 3.4 % of the car) | unchanged |

The fixed views hold no driving vehicles, so only the parked cars count there: a view with ten of them gains about 3 500 triangles and no draw. The largest single price is a full bus close by: + 33 000 triangles, 13 draws less.

Texture memory: + 5.7 MB (seven figures + 6.5, lamp map + 0.2, car detail normal map at half size - 1.0; pay screen and instruments 0). The sum of the registries in this branch is 287.9 MB (`IwMaterialBuilder`, limit 290): if the packages together go over it, take the figures to 512 first (- 3.0 MB; `size=512` in `CHARS`, needs the data packs).

Checked against the start of the branch by a comparison of all 13 vehicle models: no object is gone or new, every pivot, wheel, door, socket, seat, lamp and sign is where it was. Only the figures themselves have another origin and size (`Driver_LOD0`, `Rider_*`, `Forearm*`, the leg lengths of the riders in the JSON files, which the code reads).

## Pictures

`/home/user/fr_work/graphics/r2/P5/before/` and `after/` (960x540, with the filter). Pairs from the same camera: `bus_driver_out_night`, `taxi_out_night`, `bicycle_night`, `minivan_rear_night`. `bus_seat_night` was taken one seat further forward before, and `hatch_front_evening` from another place. New views without a counterpart: `taxi_seat_*`, `taxi_driver_evening`, `ride_seat_*`, `ride_bike_*_evening` (from the saddle in the running game, bar straight and at both locks). The views `scooter_*`, `keitall_side_*`, `hatch_side_*`, `truck_front_*`, `van_front_*`, `parked_kei_*`, `bus_stop_*`, `*_day` and `minivan_rear_night`, `hatch_front_night` are from 06:30, before the shared light sample, the brighter hair and the slightly darker rear plate. Not taken: the rental scooter from the saddle in the game (`blender_hands_after.jpg` shows it, lower row); `Tools/game/ride_shots.sh` makes the whole set.

## Tests

2026-12-23, on this branch, one after the other in one Unity start with a script reload between them (not through `test_all.sh`):

| Suite | Result | State |
|---|---|---|
| ride | 118 PASS, 0 FAIL | final |
| car | 50 PASS, 0 FAIL | final |
| share | 125 PASS, 0 FAIL | final |
| traffic | 171 PASS, 0 FAIL | before the last edits (cache in `FigureMaterial`, colour of the taxi roof lamp, the player's hands) |
| transit | 126 PASS, 0 FAIL | the same |
| transitgame | 156 PASS, 0 FAIL | the same |

Not run: the play-mode suites, the soak and the full `test_all.sh`; the integrator's run after the merge has to cover them.

`GameAssembler` on the evening scene in a fresh Editor: 0 FAIL, 1 WARN (menu pose, as before).

Found by the share suite and repaired: in a freshly started Editor the assembler (`GameAssembler.AssembleAllBatch`) and `ShareTests` stopped with an exception, because the figures' materials were looked up in a cache that only a world build filled (repaired in `IwWorldBuilder.FigureMaterial`; both run now).

## What the integrator must run

The committed inputs are enough; no download is needed.

1. Blender (each a few seconds, `/home/user/bpyvenv/bin/python`), in this order: `Tools/world/textures/streets_cars_textures.py`, `Tools/world/transit/taxi_textures.py` (writes `taxi_atlas.json`, which the ride body reads), `Tools/world/blender/streets_kit.py` (parked cars), `Tools/world/traffic/vehicles_build.py` (runs the taxi, too), `Tools/world/transit/bus_build.py --notex`, `Tools/world/car/ride_body_build.py`, `Tools/world/bike/bike_build.py`, `Tools/world/share/share_build.py`.
2. Unity: `IwMaterialBuilder.BuildBatch`, then the usual world build or, alone, `IwVehicleShots.CaptureBatch -vehBuild prefabs` (vehicle prefabs, no scene opened), then `GameAssembler.AssembleAllBatch` (player's bike and rental scooter).
3. Light bakes: none for the vehicles (light probes only). The parked cars get a few small parts (visors, wiper): the next bake of the streets takes them along, none is needed for them alone.

## Not good yet

- Between two lamps the cabins of the taxi and the ride car, and the player's own bicycle, are nearly black at night (`taxi_seat_night`, `ride_driver_night`): the driver is only a shape. Right for the hour, but a little more light from the instruments would help; `gain` of `instrument_light` in `people.py`.
- The sides of the kei cars are still large plain sheets of paint, and the wide window pillar beside bus seat 6 is a plain grey slab at half a metre.
- The figures do not move (no breathing, no look to the side). In a stop of half a minute on the bus one notices it.
- The registries stand at 287.9 of 290 MB with this package alone.

## Asks

- P1: `ride_bike_bar_evening` shows how dark the lane at the mound is between its lamps, seen from the bicycle.
- P4: `streets_kit.py` was not edited here, but it builds the parked cars from `streets_cars.py` and has to run again after both packages are merged.

## Register lines

CREDITS (all CC0, so nothing for `credits.txt`):

| Name | Source URL | Author | License | Retrieved | Used in |
|---|---|---|---|---|---|
| MakeHuman base mesh (hm08), morph targets, skeleton weights | https://extensions.blender.org/add-ons/mpfb/ (MPFB 2.0.18; only its CC0 data files, not its GPL code) | Data Collection AB, Joel Palmius, Jonas Hauquier (MakeHuman) | CC0 1.0 (statement in `base.obj` and in the data's licence file) | 2026-12-23 | `Tools/world/people/src/*.npz`, `Assets/Iwatsuki/Art/People/` via `Tools/world/people/people_prepare.py` (reshaped, posed, cloth re-simulated, reduced, repainted) |
| MakeHuman system assets (skins, hair, eyebrows, eyes, suits, shoes) | https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip | MakeHuman team and contributors | CC0 1.0 | 2026-12-23 | the same; the logos on the shirts and shoes are painted out |
| Polo shirt `namuhekam_male_polo_shirt`, trousers `toigo_wool_pants` | https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip, https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip | namuhekam, toigo (MakeHuman community) | CC0 1.0 | 2026-12-23 | the same |

DECISIONS:

| No. | Date | Decision | Reason |
|---|---|---|---|
| FR-330 | 2026-12-23 | People in vehicles are made from the CC0 MakeHuman data by own code (`Tools/world/people/`): static poses, one mesh, one atlas and one material (`Iwatsuki/Person`) per figure. The prepared meshes are in the repo (`src/*.npz`), so the vehicle generators need no download. The colour of a rider's top is a property block (`_TopColor`), not a material. | Capsules with ball heads read as dolls at 2 m. A rig would cost skinning on every car; nobody but the riders' legs moves. Property block: two riders with different tops stay one material. |
| FR-331 | 2026-12-23 | Light of a vehicle's own lamps (bus ceiling, instruments on the driver) is baked into vertex blue and added as emission by `Iwatsuki/Cabin` and `Iwatsuki/Person` (`_CabinLight`). | No Light component on vehicles (§10.3 step 13, budget of four lamps). The bus was black inside although its lamps shone. |
| FR-332 | 2026-12-23 | Number plates carry the town's own name, class numbers and never-issued kana. Changes RESEARCH 1.5 (blank top line). | The blank plate read as a missing texture at 2 m. The combination cannot exist: no vehicle office has that name and the kana are not issued. |
| FR-333 | 2026-12-23 | Lit lamps read a map of light amounts (R running, G brake) through the keyword `IW_LAMP` of `Iwatsuki/Paint`; the rear plate lies at u + 1 and is lit by the same keyword. | The glowing albedo saturated to a flat slab. No extra renderer, no extra draw. |
| FR-334 | 2026-12-23 | Parked and driving cars get `car_dress.py` (visors, roof mouldings, rear wiper, mirror, sticker, recorder, sun shade), full-detail mesh only, 1.7 to 3.3 % more triangles per car, no new material. | Plain glass and roofs gave the cars away at 2 m. |
| FR-335 | 2026-12-23 | Pay screen, instruments and radio share the atlas `Transit_TaxiDigits` (cells `pay`, `ride_*` in `taxi_atlas.json`). Needles stand at 40 km/h and 1500 rpm and do not move. | Flat glowing slabs were the brightest thing in both cabins. A share of an existing texture costs nothing. Moving needles would need new objects in the ride contract. |
| FR-336 | 2026-12-23 | Vehicle prefabs get a child `ProbeAnchor` (0, 1.1, 0), used by every renderer that reads light probes. | One vehicle, one light. |

HANDOVER (section "Phase W" or the graphics round):

- Figures: `Tools/world/people/people_prepare.py --mh <folder with the three unpacked CC0 packs>` rebuilds poses and atlases (minutes per figure); the vehicle generators only read `src/<pose>.npz` through `people.py`. A new wheel or seat position: change the pose constants (`TAXI_WHEEL`, `POSE_WHEEL`) and rebuild that pose; the script prints how far each hand misses its grip (must be 0.000 to 0.005).
- `IwVehicleShots.CaptureBatch -vehPoses <json>` takes pictures of posed vehicles in the baked town, `-vehBuild mats,prefabs` rebuilds materials and vehicle prefabs without opening a scene.
