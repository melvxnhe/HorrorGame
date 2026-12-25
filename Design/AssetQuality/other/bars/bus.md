# Bar: bus (community minibus and taxi, outside and inside)
Written 2026-12-25. Files: `Assets/Iwatsuki/Art/Traffic/Veh_Bus.fbx`, `Veh_Taxi.fbx`. The player rides in both, so each is two assets: a vehicle in the street and a room to sit in.

**Where the numbers come from.** Every number has one of these marks, or stands in a table whose heading has it:
- **[S1]..[S6]** read in a source on 2026-12-25 (list at the end of section 2).
- **[R]** measured in or read from this repository on the same day (FBX counted in Blender, prefab, JSON, generator line).
- **[M]** from the researcher's memory. The team's shared page-fetch budget ran out half way, so these were NOT checked. The builder checks an [M] number before a claim rests on it (pages to open first: end of section 2).
- **[D]** our own design choice for an invented vehicle. It has no real counterpart to be compared with.

**Axes.** Blender: front = -Y, kerb side (left) = +X, z up, origin = centre of the footprint on the ground. JSON is in vehicle space: (x, y, z) -> (-x, z, -y). For the taxi `d` = metres from the front bumper, y = d - 2.20.

## 1. What exists
| Part [R] | Triangles | Materials | Remarks |
|---|---|---|---|
| Bus `Body_LOD0` (shell, glass, whole interior in one mesh) | 17,177 | 24 | half width 1.040 m at every height from 0.5 to 2.8 m |
| Bus `DoorFront` / `DoorMid` / `FareBox` / `ICReader` / 10 `StopButton_n` | 184 / 186 / 134 / 68 / 960 | 6 / 6 / 3 / 2 / 2 each | |
| Bus driver + 3 passengers (family `people`) | 32,474 | 9 | 59 % of all triangles of the bus |
| Bus wheels, per wheel LOD0 / LOD1 | 858 / 108 | 1 | placed four times |
| **Bus placed: LOD0 / LOD1 / LOD2** | **54,623 / 2,555 / 26** | **78 / 17 / 2 draws**, 51 of the 78 cast shadows | |
| Taxi `Body_LOD0` / `DoorRL` / `Cabin` | 10,092 / 720 / 5,244 | 7 / 6 / 12 | a rescaled `minivan` of the car generator |
| Taxi `RoofSign` / `DashSign` / 6 digits | 152 / 2 / 12 | 1 each | |
| Taxi driver (family `people`), wheel LOD0 / LOD1 | 8,080, 600 / 108 | 2, 1 | |
| **Taxi placed: LOD0 / LOD1 / LOD2** | **26,702 / 2,574 / 30** | **39 / 12 / 3 draws**, 33 of the 39 cast shadows | |

- **Materials:** 30 in `transit_bus.json`, 17 in `transit_taxi.json`. **None of the 47 has a normal map or a smoothness map.** 20 of the 30 bus materials and 7 of the 17 taxi materials are one flat colour. [R]
- **Textures:** 4 for the bus, 7 for the taxi (3 of them with an emission twin), 1024 px, five taxi ones imported at 512. About 8 MB in memory (estimate: DXT1 / DXT5 with mips). [R]
- **Density:** paint 340 px/m (bus) and 277 px/m (taxi) of a shared grime picture. The start-fare sticker has 6,800 px/m for 15 cm of paper. [R]
- **Detail steps** (`IwWorldBuilder.Traffic.cs` 626-628: 0.22 / 0.06 / 0.012 of the picture's height): bus to 30 / 110 / 549 m, taxi to 17 / 64 / 318 m. [R]

**How often, how near, how long** (screen time is a guess)

| Asset | Placed by | Nearest eye | Screen time per game |
|---|---|---|---|
| Taxi outside | 6 % of free car spawns by day, 4 % from 22:00, pool 4; called taxis. **None stands at the station's taxi rank**: a private minivan stands there (`Iwatsuki_Station_Evening_taxi_rank`) | 0.5 m at the door | 5 to 15 min |
| Taxi inside | every taxi ride, seat `rear_left`, eye (-0.37, 1.34, -1.12) | window sticker 0.6 m, pay screen 0.95 m, fare card 1.10 m, meter 2.0 m | 1 to 3 min a ride |
| Bus outside | timetable, weekdays only, 4 poles, pool 2. A new game starts at 17:58 and the last bus leaves the museum at 18:17, so it is mostly seen in evening light | 0.5 m at the door, 1.5 m at the pole | 1 to 4 min |
| Bus inside | first free seat of `bus_4`, `bus_5`, `bus_6` (`BusDirector.PickSeat`) | wall and window 0.25 m, stop button 8 at 0.39 m, seat back in front 0.7 m, reader and fare box 1.7 to 1.8 m | 1 to 3 min a ride |

**No valid picture exists.** The only pictures are the contact sheets `Captures/world/transit/bus_sheet.png` and `taxi_sheet.png` of 2026-12-20. Both FBX changed on 2026-12-23 and 12-24 (new figures, thin window posts, green plates, sleeve covers on the headrests). No committed engine picture shows either vehicle, outside or inside. The builder's first job is a set of studio pictures of the present model.

## 2. How the real thing is built
### 2.1 Small community bus, 7 m class
| Data | Hino Poncho long [S1] | BYD J6 2.0 [S2] | EVMJ F8 series 4 [S3] | Ours now [R] |
|---|---|---|---|---|
| Length x width x height | 6,990 x 2,080 x 3,100 | 6,990 x 2,080 x 3,060 | 6,990 x 2,105 x 3,100 | 6,990 x 2,080 x 3,050 |
| Wheelbase | **4,825** | **4,760** | **4,800** | **4,100** |
| Front / rear overhang | **775** / 1,360 | **800** / 1,430 | not given | **1,550** / 1,340 |
| Track front / rear | 1,720 / 1,575 | 1,752 / 1,598 | not given | 1,740 / 1,740 |
| Tyres | 205/80R17.5, six | 215/70R17.5 | not given | 205/80 R17.5, single |

The two with a given overhang put the front wheel right under the front corner, and the third has the same wheelbase. With 0.8 m in front of the axle there is no room for a door, so the **front door must be behind the front wheel** (follows from the numbers; the builder confirms it on a photo). A door ahead of the wheel belongs to buses 2.3 m wide and more [M].

**Rules for a standard low-floor bus** [S4]
- Doorway 900 mm clear or more, 800 mm for small buses. Boarding step 270 mm or less. Steps inside 200 mm or less.
- Aisle and wheelchair path 800 mm or more. One wheelchair place 1,300 x 750 mm within 3 m of the door.
- Grab poles about 30 mm thick, one per seat row on both sides of the aisle in the low part. Door handles about 25 mm, not slippery. Horizontal rail about 800 mm above the floor at the wheel housings. Stop buttons on poles about 1,400 mm above the floor, on walls beside seats 1,200 mm.
- Priority seats, poles and buttons are vermilion or yellow-red. Floor, walls and ceiling differ clearly from them in brightness. Step edges clearly visible, footwell light, non-slip floor. Seat height 400 to 430 mm.

**The real route here** (stop names as in our sign picture [R]): fare [S5] 180 to 270 yen cash, 178 to 263 yen IC. A fare that grows with distance needs a **ticket machine (整理券) at the entrance door** and a **fare board (運賃表示器) at the front**. We have neither. The real operator's name is banned by our tests.

**Parts and sizes the builder needs** [M]

| Part | Build |
|---|---|
| Shell | steel frame, bonded glass-fibre front and rear caps, aluminium or steel side panels. Joints 4-6 mm, 8-10 mm deep, edges R 2-3. Skirt in lids 600-900 mm long with two quarter-turn locks each |
| Lids outside | washer / radiator lid, fuel flap about 180 x 180, battery lid 600 x 300, engine lid at the rear about 1,300 x 650 with two hinges, emergency door on the right rear ([S1] confirms door and roof hatch) with a red handle and 非常口 |
| Glass | one-piece windscreen 6-7 mm, black printed edge 60-90 mm with dots fading over 25 mm. Side windows 5 mm in black aluminium frames: fixed below, two sliding panes above. Rubber 8-12 mm, corner R 60-80 |
| Doors | front leaf in black rubber, 40 mm thick, two panes, hand rail inside, step lamp, 40 mm rubber finger edge. Middle door slides outside on a visible lower arm, with a ramp lid in the floor |
| Mirrors | left: flat 350 x 190 plus round convex D 200 plus under-mirror on a tube of 20 mm. Right: short arm. Rear: under-view mirror or camera |
| Fare box | about 350 wide x 420 deep x 1,000 high: clear coin funnel, belt under acrylic, note slot with lamp, change tray, reader on top at 30 deg, key locks |
| Seats | plastic or steel shell with thin foam (50-70 mm), wall-hung with one leg, grab bar D 25 on the back, piping at the seams |
| Floor | non-slip vinyl 2.5-3 mm with coloured flakes, turned 60 mm up the walls, welded seams, ribbed aluminium edge at the doors |
| Ceiling | white laminate, aluminium strips, lamps in units of about 1.2 m with end caps, round air nozzles D 75, return grille, speakers D 120, camera domes D 90, roof hatch with red lever |

**Ageing.** A community bus works 12 to 18 years [M]; there is no 40-year one.
- **5 years:** stone chips on the nose, fine brush swirls in the paint, brake dust in the front wheels, dark rubber marks at the door edges, polished yellow-red paint on poles between 0.9 and 1.5 m above the floor.
- **15 years:** cream turned chalky on the roof edge, orange film cracked at panel joints, grey runs under window corners and under the air conditioner, soot around the tail pipe, rust pinholes at the arch lips and lid hinges, seat cloth thin on the aisle side, vinyl worn smooth and darker in a 500 mm path. **August:** insects on the front glass and lamps, clean fans where the wipers go, dust on the lower 600 mm, dried drops.
- **People:** old sticker glue, a repaired sticker on top of another, hand grease round the button, shoe strokes on kick panels and seat shells.

### 2.2 Taxi, tall class
Dimensions [S6]: 4,400 x 1,695 x 1,750 mm, wheelbase 2,750, track 1,485 / 1,470, ground clearance 145, interior 2,160 x 1,395 x 1,370, tyres 185/65R15. Front lamps halogen or LED with clearance lamps, LED high brake lamp. Steel wheels with full plastic caps on the plain grade. Rear bench split 6 : 4 and tip-up, easy-clean synthetic leather, cloth on the driver's seat. Colours deep blue, black, white.

Signs of a Japanese taxi [M]:
- **Outside:** mirrors on the front wings; roof light on a rubber foot; company name on both doors; car number on wings and rear; 自動ドア at the rear left handle; 禁煙車; start fare on the rear left glass; wheelchair mark; green plate; LED word sign (スーパーサイン) on the dash. Left rear door slides, right rear door is hinged. Opening about 720 x 1,300 mm, floor about 320 mm above the road.
- **Inside:** meter with red or green digits and a row of buttons, receipt printer, dispatch tablet, card terminal, licence card (乗務員証) facing the guests, fare card, white covers on the seat backs, acrylic screen with rounded corners, coin tray with rubber studs, big coloured grips at the door post, belt label, camera, tissues, umbrella hook.

**Ageing.** 5 to 8 years, up to 500,000 km [M]. The paint is polished every day and looks better than private cars. Wear is inside: shiny driver's seat edge, scratched sill, a grey hand zone round the grip, a hazy screen with fine circular scratches, yellowed lace edges, a dark heel mark in the mat. Outside: stone chips on bonnet and lower doors, a dull rail slot full of dust, a scuffed left front bumper corner.

**Sources read.** [S1] [Hino Poncho data sheet](https://www.hino.com.au/uploads/pdf/specification/HSBUSPONCHO-0617_WEB.pdf). [S2] [BYD J6 2.0 catalogue](https://www.city.tokai.aichi.jp/_res/projects/default_project/_page_/001/008/909/06evkatarogu.pdf). [S3] [EVMJ mini bus](https://evm-j.com/wp-content/uploads/2024/04/fa35023ff5cd56933c5996149ba9a086.pdf). [S4] [rules for the standard low-floor bus](https://www.mlit.go.jp/jidosha/content/001594205.pdf). [S5] [route paper of the city](https://www.city.saitama.lg.jp/006/008/002/012/004/013/p131946_d/fil/08_BUS5_iwatukiCB.pdf). [S6] [taxi data sheet](https://toyota.jp/pages/contents/jpntaxi/001_b_001/pdf/jpntaxi_spec_202605.pdf).
**Found by search, not opened; the builder opens these first:** [what must stand on a taxi in Saitama](https://wwwtb.mlit.go.jp/kanto/s_saitama/date/taxi_hyouji_saitama.pdf), [taxi launch text with door sizes](https://global.toyota/jp/newsroom/toyota/26435286.html), [Poncho barrier-free page](https://www.hino.co.jp/poncho/universal/index.html), [Poncho sizes explained](https://loveandtruckbus.com/poncho2/), [stop buttons](https://bestcarweb.jp/?p=470675), [LED signs](https://bestcarweb.jp/feature/column/638621), [fare boxes](https://bestcarweb.jp/feature/column/422589), [taxi roof lights](https://trafficnews.jp/post/83374/3).

## 3. The strongest examples and what makes them strong
Named from memory [M], not looked at again for this file. A sceptic who uses one brings a picture.
- **The Bus (TML-Studios), Bus Simulator 21:** the bus as a room. Every pole has clamps, every panel a joint; printed matter hangs in frames; the cash desk is built of parts. Strong through completeness.
- **BeamNG.drive city bus:** doors with arms and rubber, working signs, kneeling, a cabin that holds at 30 cm. The makers' own [vehicle texturing](https://documentation.beamng.com/modding/vehicle/vehicle-art/texturing/texture-setup/) and [modelling](https://documentation.beamng.com/modding/vehicle/vehicle-art/modeling/) guides are public.
- **Gran Turismo 7:** reflections run over the shell without a kink. Even gaps, lamps with depth (lens, chamber, bulb), glass with a printed edge. **Forza Horizon 5:** stitching, screens and plastics told apart by gloss alone.
- **Taxi Life, the Like a Dragon taxis:** the street picture of a taxi comes from roof light, word sign, stickers and white covers, not from the body.
- **Half-Life: Alyx, Alien: Isolation:** wear only where hands and shoes go; rough beside smooth; print that rewards a look at 30 cm.
- **Artists' breakdowns** (found by search, not opened): [vehicle production for games](https://80.lv/articles/vehicle-production-for-games/), [game-ready Peugeot 403](https://80.lv/articles/creating-a-game-ready-peugeot-403-using-unreal-engine-substance-3d), [metro train interior](https://www.artstation.com/a/8210640).

**Bar in one sentence:** a flowing shell with true gaps, a lamp with depth, a cabin where nothing is a bare box, print one can read, and wear that tells where people sit, hold and step.

## 4. Today against the bar, worst first
Pictures: sheet tiles by name. They are older than the model, so each row was also checked in the present generator or FBX.

| # | Picture, place | What a sceptic says | From |
|---|---|---|---|
| 1 | bus "3/4 front-left", whole body | "A shipping box with wheels." Half width 1.040 m from 0.5 to 2.8 m, windscreen 1.7 deg from upright, corner R 200, nose flat across | `bus_build.py` 55, 65, 205 `perimeter`, 310 `shell` |
| 2 | bus "interior" tiles, everything | "Plasticine." 20 of 30 materials are one colour; no normal or smoothness map anywhere; steel, vinyl, laminate and foam look the same | `bus_build.py` 95-121 |
| 3 | taxi "rear-left eye" | "A black hole with a blue card." Seat, dash, trim and floor are four flat greys between 0.05 and 0.18, no seams, no texture. Unlike the bus the cabin gets no baked lamp light | `taxi_build.py` 98-104, 524 `cabin` |
| 4 | bus "left side" | "I know no such bus." Wheelbase 4.10 m and a door ahead of the wheel on a 2.08 m body; the three real ones of section 2.1 have 4.76 to 4.83 m, which leaves no room for that door | `bus_build.py` 56, 66 |
| 5 | taxi "3/4 front-left", "front" | "A 1990s van in one colour." Side leans only 60 mm between belt and roof, face is a rectangle with three bars, no taxi character | `taxi_build.py` 108-128 (from `minivan`) |
| 6 | bus "3/4 rear-right" | No panel joint, lid, fuel flap, emergency door, hinge, tail pipe or camera. A whole side of cream and teal without one joint | `bus_build.py` 429 `exterior` |
| 7 | bus "3/4 front-left", low corner | Lamps are flat stickers in a black rectangle; the bumper is a grey beam in front of the body, with a gap | 436-450 `exterior` |
| 8 | bus "middle seat, forward" | Poles are bare 8-sided sticks from floor to ceiling: no clamps, no flange screws. Nine poles, not one per seat row on both sides | 596 `POLES`, 663 `interior` |
| 9 | same tile | The walls are empty: no route map, fare board, adverts, rules, camera, speaker, extinguisher, hammer, ticket machine. No bus in Japan looks like this | 663 `interior`, 731 stickers |
| 10 | same tile, windows | Panes without frame, rubber or sliding part; pillars are black paint on the same plane | 276 `cell`, 310 `shell` |
| 11 | bus "looking back" | Seats are two rounded blocks with a dotted grid (7 mm dots 25 mm apart, seen as a halftone) that ignores the shape; no piping, no crease, no worn edge | 611 `seat`, 752 `bench`; `bus_textures.py` `moquette` |
| 12 | same tile, floor | One grey plane without flakes, seam, dirt or path; it meets the wall in a knife edge | 106, 635 |
| 13 | bus "driver, fare box" | A post with a picture of a display; the coin tray is a black strip. The dash is three boxes, the instrument dials float as rings | 663, 809; `bus_textures.py` `interior` |
| 14 | taxi "rear-left eye", covers | In the sheet the lace covers are blank white boards. They are sleeves now, still without folds, hem thickness or ties | `taxi_build.py` 461, 483 |
| 15 | taxi "rear-left eye", screen | The partition is a sheet in a round-cornered frame with no scratch, no fixing and no reason to stay up; the meter stands on a stick in the middle of the car | 610-670 `cabin` |
| 16 | taxi, all outside tiles | No rain visors, roof mouldings, rear wiper, inspection sticker or drive recorder: the common car dressing skips this car | `car_dress.py` 124 |
| 17 | taxi "front", roof light | Burnt-out white box with thin letters; no moulded shape, no foot, no seam | `taxi_build.py` 88, 202; `taxi_textures.py` `roof` |
| 18 | bus "3/4 front-left", arches | Wheel arch is a sharp cut-out without a lip; front and rear wheels are the same part, although real rear wheels are twin and dished | 399, 908 |
| 19 | bus, all buttons | Wall buttons stand 0.80 to 0.97 m and pole buttons 0.93 to 0.97 m above the floor under them; the rule says 1.20 and 1.40 m [S4]. Strap handles end 1.45 m above the floor, too low for a standing man (1.60 to 1.65 m [M]) | 599 `BUTTONS`, 743 `strap` |
| 20 | "LOD1 / LOD2" tiles | At 17 m the taxi and at 30 m the bus lose driver, seats and light at once: clear glass becomes black | `cell` lod 1, `body_lod2` |

## 5. Build list
**Both vehicles are rebuilt from nothing**, outside and inside. Kept: the names, the JSON layout, the LED and digit atlas rows, `cabin_light.py`, the figures.

### 5.0 The contract the code needs [R]
**Objects, exact names.** Missing or renamed = a failed check in `IwTransitTests.Vehicles.cs`.
- Both: `Body_LOD0/1/2`, `WheelL_LOD0/1`, `WheelR_LOD0/1` (origin on the axle; the builder copies them to four pivots), `Driver_LOD0`.
- Bus: `DoorFront_LOD0` (origin = hinge at its front edge, swings 88 deg about +y), `DoorMid_LOD0` (origin = leaf centre; out 65 mm, then 1.12 m forward), `SignFront_LOD0`, `SignSide_LOD0`, `SignRear_LOD0`, `NextStop_LOD0`, `StopButton_0..9`, `FareBox_LOD0`, `ICReader_LOD0`, `Passenger_0..2`.
- Taxi: `DoorRL_LOD0` (origin = front bottom corner; out 50 mm, then 0.75 m back), `Cabin_LOD0`, `RoofSign_LOD0`, `DashSign_LOD0`, `Meter_Digit0..5` (0 = ones, rightmost for the guest).

**Materials, exact names.** `IW_Car_Headlamp` and `IW_Car_TailLamp` (on / brake states are swapped by name), `IW_Car_Detail` (its plate cell is lit at night), `IW_Bus_StopButton` and `IW_Bus_StopButton_Lit` (every button needs the unlit one as one of its slots), `IW_Bus_DestSign`, `IW_Bus_NextStop` (its name tells the display from the signs), `IW_Taxi_Body` (never `IW_Car_Body`: it would be repainted), `IW_Taxi_DashSign`, `IW_Taxi_MeterDigits`, `IW_Taxi_RoofSign`. `looks/vehicles.json` gives shaders by name: new names need new rules there (shared file, ask). `IW_Bus_Livery` must not get `Iwatsuki/Paint`: that shader has no cut-out and shows black boxes.

**Pictures the code moves.** `Transit_BusDest`: 8 rows, pitch 0.125, order 府内一丁目 / 慈恩寺観音 / 回送 / four つぎは rows / とまります; signs authored on row 0, next stop on row 3; every sign is 8 : 1. `Transit_TaxiDashSign`: 4 rows 空車, 賃走, 割増, 迎車. `Transit_TaxiDigits`: 13 cells `0123456789,¥ `; digits authored on '0'; the same picture holds the `ride_*` cells of the private ride car (`IW_Car_DashLight`), which must stay. The code moves `_MainTex_ST`, so these stay separate renderers with a shader that has it. `bus_atlas.json` and `taxi_atlas.json` stay.

**JSON.** `Bus.json` and `Vehicles.json` "Veh_Taxi" keep every key.

| Key | Must hold |
|---|---|
| `length`, `width`, `height` | 6.99 / 2.08 / 3.05 and 4.40 / 1.695 / 1.75: collider, traffic gaps and the stop point depend on them |
| `wheels`, `lamps`, `indicators` | from the new model; the front left wheel within 50 mm of its JSON place |
| bus `seats` | exactly `bus_0`..`bus_13` in this order; `eye` = cushion + 0.78 up |
| bus `doors`, `boardPoint`, `exitPoint`, `boardStand`, `exitStand` | from the model; the board hotspot stays outside x = -1.03 |
| bus `stopButtons`, `icReader`, `fareBox`, `signs`, `passengers`, `driver`, `floor`, `kneelDrop` | 10 buttons, 3 destination signs, 3 passengers, kneel exactly 0.07 (all tested) |
| taxi `seats` | `rear_left`, `rear_right`, `front_left`; exit fixed in code at (-1.35, 0, -1.1) |
| taxi `doorRL`, `payScreen`, `seatCard`, `meter`, `meterDigits`, `dashSign`, `roofSign`, `partition` | from the model; the pay hotspot is a 0.26 x 0.18 x 0.10 box on `payScreen` |

No `Light` component. The boxes where the cabin sound counts are fixed in code: taxi 1.5 x 1.25 x 2.4 m, bus 2.0 x 2.1 x 6.9 m. No real operator name (東武, 国際興業, 朝日自動車 are searched for). Checks to run again: `winding_check` in both generators, `Tools/world/people/check_figures.py` (no elbow through the wall), `vehicles_build.py` (it rebuilds the taxi).

### 5.1 Taxi outside (first: 1 car in 17, all evening)
Invented face [D]: upright, friendly, one body line from lamp to tail. Compare with real cars, never copy one.

**Side profile on the centre line** [D], d / z in m: bumper 0.00 / 0.50, nose 0.05 / 0.86, bonnet edge 0.10 / 0.92, bonnet 0.45 / 1.00, cowl 0.88 / 1.06, glass top 1.48 / 1.66 (45 deg from upright, bulge 35 mm), roof 1.85 / 1.725, 2.35 / 1.750, 2.90 / 1.745, 3.55 / 1.715, 3.95 / 1.66, tailgate glass 3.98 / 1.64 to 4.26 / 1.10 (27 deg), tailgate 4.36 / 0.60, rear bumper 4.40 / 0.50. Underbody 0.145, sill 0.21.

**Half width at the centre post** (d 2.10) [D]

| z | 0.21 | 0.30 | 0.50 | 0.66 | 0.86 | 0.98 belt | 1.20 | 1.40 | 1.55 | 1.64 | 1.70 | 1.74 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| half width | 0.780 | 0.822 | 0.842 | 0.8475 | 0.838 | 0.822 | 0.780 | 0.741 | 0.711 | 0.665 | 0.530 | 0.250 |

- **Plan:** half width 0.70 at d 0.10, 0.80 at 0.30, 0.840 at 0.80, 0.8475 from 1.3 to 3.2, 0.80 at 4.20, 0.74 at 4.35. Nose curve R 1.9 m, corners R 0.28. Side glass leans 11 deg.
- **Body line:** a crease from the lamp's upper corner (d 0.30, z 0.86) to the tail lamp (d 4.30, z 0.92), R 6 above, 25 mm soft hollow below, fading out over the first and last 300 mm.
- **Gaps:** 4 mm wide, 12 mm deep, edges R 2: bonnet, front doors, sliding door left, hinged rear door right, tailgate, fuel flap D 150, bumper joints 3 mm. Gaps are geometry in LOD0 (three edge loops), a dark line in the picture in LOD1.
- **Sliding door left:** true slot 12 mm wide, 28 mm high, 25 mm deep from d 3.08 to 4.00 at z 0.93, with an end cap; lower track in the sill; opening 0.72 x 1.30 m clear [M].
- **Wheel arches:** R 0.345 round the wheel centre, lip turned in 10 mm, edge R 3, liner behind. Tyre 185/65R15 with 5 grooves, wall ribs, size marking; plastic cap with 8 openings, valve, four clips; 14 mm of shadow between cap and rim.
- **Lamps:** clear lens 3 mm with R 160 curve over a chamber 60 mm deep: reflector D 95, clearance strip, amber chamber. Tail lamp upright 90 x 420 mm with ribs and a brighter ring.
- **Glass:** black printed edge 45-70 mm with fading dots, rubber 6 mm, visors 90 mm deep, two wipers with arms and rubber blades, one rear wiper.
- **Taxi parts:** mirrors on the wings (170 x 110 x 70 mm on a 90 mm foot); roof light 420 x 140 x 170 mm with 3 deg draft, edges R 25, foot of black rubber 15 mm, cable; aerial; LED word sign behind the glass.
- **Print outside:** ゆうづつ交通 with its star (name already in use), 岩槻区, car number 12, 自動ドア with a hand and arrow, 禁煙車, wheelchair mark, 初乗 500円, 後部座席シートベルト着用.
- **Dirt:** thin. Dust film on the lower 250 mm, clean wiper fans, rail slot filled, chips on the first 300 mm of the bonnet, water marks under mirrors. Clear coat bump 0.3-0.5 mm wide only in the smoothness map, never as visible noise.

### 5.2 Taxi inside
Seen from `rear_left`, in this order of nearness.
1. **Door card left and post:** two shells with a 3 mm joint, armrest R 25, pull pocket, window switch, speaker grille, sill plate with scratches, yellow-red grip 300 mm long, D 28, at the post.
2. **Front seat back:** synthetic leather, main panel plus side bolsters, double seam 6 mm apart with 4 mm stitches, piping, pocket with leaflets (two sheets that stick out), tilt lever. A dent where knees touch.
3. **White covers:** cotton half cover on both front backs and the rear bench, lace edge. Cloth 2 mm thick, hem 12 mm, folds from a cloth simulation, two tie bands visible at the side. Lace flowers 22 mm, repeat 90 mm, holes really cut out. Colour (205, 200, 188), never brighter.
4. **Screen in the back:** 10-inch tablet 245 x 165 x 12 mm in a bracket with four screws, glass with finger marks, invented page: fare, map stub without a real place, ways to pay. Below it a card terminal 80 x 170 mm with keys. `payScreen` points at the tablet.
5. **Fare card and licence card** in clear sleeves with bent corners: tariff as now; 乗務員証 with a grey photo field, name blank.
6. **Acrylic screen:** 4 mm, corners R 40, green edge, bolted through rubber feet to the head rest rods and two straps to the grab rail; fine circular scratches and a wiped smear in the smoothness map; trapezoid 0.70 m half width below, 0.58 m above; tray with rubber studs under a slot.
7. **Front row:** dash as a loft with a soft top, joint, 4 round nozzles D 75, glove box lid. Meter 170 x 60 x 110 mm **on the dash**, not on a stick, digits 22 mm (larger than real [D]: read from 2.0 m), printed words above, five keys 空車 賃走 割増 支払 迎車 below, printer with a paper end. Dispatch tablet, card terminal, radio, hazard switch, driver's wheel with airbag seam, two rear mirrors, sun visors with clips.
8. **Ceiling and floor:** woven headliner (0.6 mm grain), joints at the pillars, dome lamp with lens and switch, two grips with screws. Floor mat with 4 mm ribs, 8 mm thick, heel mark, sand in the corners.

**Light:** the cabin gets baked vertex light as the bus has: tablet, meter, word sign as weak sources (at most 0.35 of the bus's ceiling lamp value), dome lamp off while driving. At night the seat back in front must stand out from the floor.

### 5.3 Bus outside
**Layout A, true to the class (recommended; the lead decides, see 5.7).** Length, width, height, middle door and seats `bus_4..13` stay. Layout B keeps wheels and doors; all other numbers here hold for both.

| | Blender | JSON |
|---|---|---|
| Wheels | y -2.695 and +2.085, wheelbase 4.78, overhangs 0.80 / 1.41 | z 2.695 / -2.085 |
| Front door | y -2.10 to -1.30, 0.80 clear | pivot (-1.04, 0.335, 2.095), `exitPoint` (-1.79, 0, 1.70), `exitStand` (-0.45, 0.33, 1.70) |
| Middle door | y 0.35 to 1.45, as now | unchanged |
| Driver, wheel, seat, belt | as one block to hip (-0.50, -2.45, 1.05) beside the wheel housing | `driver.hip` (0.50, 1.05, 2.45) |
| Fare box / reader | base (-0.02, -2.22) / 0.16 m behind it | from the model |
| `bus_0` | right side, low floor, y -1.76, cushion 0.77 | eye (0.74, 1.55, 1.72) |
| `bus_1..3` | tip-up side seats at y -0.98, -0.50, -0.02 = wheelchair place 1.30 x 0.75 | eye z 0.98, 0.50, 0.02 |

**Cross section** (constant from y -2.4 to +2.6) [D]

| z | 0.24 | 0.30 | 0.60-1.05 | 1.12 | 1.60 | 2.00 | 2.30 | 2.45 | 2.62 | 2.74 | 2.82 | 2.868 | 2.885 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| half width | 1.020 | 1.030 | 1.040 | 1.038 | 1.022 | 1.004 | 0.985 | 0.972 | 0.930 | 0.840 | 0.660 | 0.400 | 0 |

**Front on the centre line** [D], z / y: 0.24 / -3.43, 0.36 / -3.485, 0.50 / -3.495, 0.72 / -3.490, glass edge 0.86 / -3.470, 1.20 / -3.425, 1.65 / -3.343, 2.00 / -3.265, 2.30 / -3.180, 2.44 / -3.130, 2.62 / -3.05, 2.76 / -2.93, 2.84 / -2.78, 2.88 / -2.50. The glass leans 12 deg with a bulge of 43 mm. Across: R 2.6 m (111 mm back at x 0.75), corners R 0.38, sides narrow to 0.985 at y -3.10.
**Rear** [D], z / y: 0.30 / 3.44, 0.60 / 3.49, 1.40 / 3.495, 2.25 / 3.47, 2.60 / 3.42, 2.78 / 3.30, 2.86 / 3.05. Across R 6 m, corners R 0.28.
**Inside wall** = skin minus 50 mm: 0.988 at z 1.05, 0.935 at 2.30.

- **Windscreen** in one piece up to z 2.72. The destination sign stands **behind** it in a black box, 0.10 m behind the middle, 1.36 x 0.17 m (8 : 1). Printed edge 80 mm, two wipers 700 mm with arm, joint and spring, three stickers low on the left.
- **Lamps** [D]: a lying pill 360 x 150 mm, R 75, 45 mm deep in the body: lens, round reflector D 120, amber chamber, white clearance ring. Rear: three round units D 95 in a black plate 130 x 430. High brake lamp 300 x 30 set into the roof edge.
- **Gaps** 5 mm wide, 10 mm deep, R 2.5: front lid 1,150 x 330, side skirts at y -1.10, -0.35, 1.55 left and every 0.80 m right, fuel flap right 180 x 180 R 20, emergency door right rear y 2.62 to 3.10, z 0.62 to 2.24, engine lid 1,300 x 620, battery lid 600 x 300 left.
- **Side windows:** frame 28 mm black, set in 6 mm, rubber 10 mm, corner R 70, cross bar at z 1.90, two sliding panes above with a 25 mm overlap and a catch. Pillars 60 to 90 mm, 4 mm behind the glass.
- **Doors:** black rubber finger edge, two hinge arms (front), lower slide rail and arm (middle), aluminium sill with grooves, step lamp, red valve box with 非常コック, sticker ドアに注意.
- **Wheel arches:** opening R 0.47 (kneeling needs 85 mm above the tyre), black lip 45 mm wide, 18 mm proud, R 8. Front wheels bulge outward, rear wheels are dished twin wheels. Eight nuts, hub, valve, red torque marks.
- **Below:** bumper is part of the skin with a 5 mm joint and a black lower lip; tow hook lid; underbody with axle, silencer, tail pipe D 60 left rear, mud flaps, 4 sensors D 20. **Roof:** air conditioner 1.50 x 2.70 m with R 60 edges, 2 fan grilles D 420, drain hoses; hatch; aerial. Dust and leaf dirt in the corners.
- **Print outside:** as now, 岩槻区コミュニティバス and さいたま市, plus a bigger drawn motif in teal and orange that runs over the panel joints [D: ribbons or paulownia leaves, made of repeated cells], ノンステップバス, 乗降中, fleet number, tyre pressure, 禁煙, wheelchair and pram marks.

### 5.4 Bus inside
- **Seats:** 440 wide, cushion 420 deep and 70 thick with front edge R 40, back 480 high and 55 thick, leaning 12 deg, on a visible 4 mm shell. Piping 6 mm, seam 45 mm from the edge, two crease lines. One leg 40 x 40 with a foot plate and two bolts, wall rail. Grab bar D 25 with R 40 bends. Bench of four with three seams, not one plank.
- **Cloth** [D]: dark blue ground (36, 54, 94), broken strokes 4 x 22 mm in (94, 127, 176) and (185, 198, 210), five-dot blossoms 14 mm, 2 % orange points; repeat 256 x 256 mm with at least 30 different motifs. Priority seats: same drawing on yellow-red (206, 92, 48), white head cover with four signs and 優先席. Pile runs down; worn 250 mm wide on the front edge and on the aisle corner.
- **Poles:** D 30, 16 sides, yellow-red (214, 96, 34). Floor flange D 80 with three screws, ceiling flange, T-clamps 60 x 45 with two screws at each crossing. At least 12 poles: one per seat row on both sides of the low part, plus the doors. Rail 0.80 m above the floor at housings and wheelchair place. **Straps:** rail D 28, band 30 x 3 mm with a sewn loop, print sleeve 60 mm, triangle 130 x 110, 12 mm round. Lower edge 1.62 m above the low floor, each turned by up to 8 deg and hanging at its own angle, 5 % swung.
- **Stop buttons:** body 62 x 100 x 32, R 12, yellow-red, two screws, lens 44 x 26. Unlit: dark violet lens with faint とまります. Lit: the letters glow red-orange. Print around it お降りの方は押してください. Pole buttons 1.40 m, wall buttons 1.20 m above the floor under them.
- **Front:** next-stop LED in its box at the same place in the cabin as now but behind the new glass (about y -2.95, z 2.30); beside it a fare board 520 x 300 mm with numbers 1 to 12 and 180 to 270 yen, softly lit; clock.
- **Fare box** 350 x 420 x 1,000: clear funnel with coins inside, belt, note slot with a green lamp, change tray with 8 coins of wear, display 運賃 180円, keys, reader on top at 30 deg, stickers 両替 and つり銭は出ません. **Ticket machine** 200 x 160 x 300 at 1.10 m beside the middle door, orange, paper tongue out, sticker 整理券をお取りください, second card reader (model only).
- **Driver's place:** partition 1.35 m high with acrylic above in an aluminium frame, seat with belt and beaded cover, dash as a loft with hood, two dials with needles as parts, 14 switches with pictures, door levers, microphone on a bent stalk, timetable card in a holder, fan D 180, hat hook, two inner mirrors 300 x 150, roller blind, towel. Extinguisher D 130 x 400 with its red sign behind the seat.
- **Ceiling:** 8 lamp units 120 x 1,180 with 20 mm between them and end caps, one 10 % weaker; 8 nozzles D 75 at different angles, return grille 600 x 400 with grey dust, 4 speakers, 2 camera domes, hatch with red lever, aluminium strips.
- **Walls:** laminate panels with a 20 mm cover strip and screw caps at every pillar, window ledge, dark kick panel up to 250 mm, emergency door lever box on the right rear.
- **Floor:** vinyl grey-beige (118, 114, 106) with 2 % flakes in two colours, 60 mm cove, seams every 1.2 m, yellow ribbed nosing 45 mm, ramp lid 900 x 600 with a sunk handle at the middle door, hatch 450 x 450. Path 500 mm wide smoother (+0.15) and darker (-8 %), sand and dried puddle rims at both doors.
- **Print inside** (all own drawings, invented or generic): route map 600 x 300, fare table 500 x 360, 8 adverts 364 x 257 in metal frames over the windows (heat stroke, road safety, doll museum, fire drill, lost property, three invented shops of `NAMES.md`), バスが止まるまで席をお立ちにならないでください, 携帯電話はマナーモードに, 運転中は運転者に話しかけないでください, 防犯カメラ作動中, 車いすスペース, 非常口, 足元にご注意ください. Two old ones faded, one lifted at a corner. **Traces:** hand grease at the clamps, shoe strokes on shells, a forgotten umbrella on a rail, dust in the return grille. No rubbish piles, no story object.

### 5.5 Numbers
| Piece | LOD0 | LOD1 | LOD2 | Draws LOD0 / LOD1 / LOD2 | Now (triangles; draws) |
|---|---|---|---|---|---|
| Taxi body, door, roof light | 20,000 | 3,000 | 300 | 12 / 6 / 2 | 10,964 / 2,142 / 30; 14 |
| Taxi cabin, word sign, 6 digits | 20,000 | 500: dark shape of seats and driver | none | 12 / 1 / 0 | 5,258 / 0 / 0; 19 |
| Bus shell, doors, signs | 26,000 | 4,000 | 400 | 14 / 9 / 2 | both bus rows together |
| Bus interior, buttons, fare box | 38,000 | 900: the same idea | none | 18 / 1 / 0 | 18,717 / 2,123 / 26; 65 |
| One wheel (four per vehicle) | 1,600 | 200 | in the body | 1 / 1 / 0 | 858 or 600 / 108; 1 |
| **Whole taxi** (driver 8,080, 2 draws) | **55,000** | **4,300** | **300** | **30 / 11 / 2** | 26,702 / 2,574 / 30; 39 / 12 / 3 |
| **Whole bus** (figures 32,474, 9 draws) | **103,000** | **5,700** | **400** | **45 / 14 / 2** | 54,623 / 2,555 / 26; 78 / 17 / 2 |

- **Draws are bound by the contract:** 10 buttons, 4 LED faces, 4 wheels and 9 figure materials are 27 draws of the bus before the body has one; 6 digits, 2 signs, 4 wheels and the driver are 14 of the taxi. So each button and digit gets exactly one material, and the bus body with its interior at most 12.
- **Edges:** hard plastic and sheet metal R 2-3 mm, two segments; soft trim R 6-10, three segments; cloth R 15-40, four to six. Weighted normals. No edge over 50 deg without a bevel where the player can see it. Body curves: chord error under 0.5 mm in LOD0.
- **Shadows:** at most 28 casting draws per bus and 24 per taxi with today's rule (every renderer with `LOD0` in its name casts). If the prefab builder also skips signs, glass and cabin (shared file, ask), about 18 and 16.
- **Density:** within 0.5 m of a seated eye 2,000 px/m for print and cloth, 1,024 for surfaces; farther off print 1,000 (else map, table and 8 adverts alone fill the sheet), surfaces 768; outside 260 px/m unique plus a repeating fine layer at 1,024 and print at 1,000 or more.
- **Readable print:** character height at least 11 mm per metre of distance (10 pixels at 1080 rows). So 12 mm on the fare card (1.10 m), 5 mm beside the stop button (0.39 m), 22 mm on the meter's digits (2.0 m); smaller print there is only a picture.

| Texture set (shared by both vehicles where it says so) | Size | Maps | MB (estimate) |
|---|---|---|---|
| Cabin parts, shared | 2048 colour, 1024 normal, 1024 mask | gloss, AO, wear | 5.3 |
| Print, shared: all stickers, posters, cards, livery, box faces | 2048 | colour + cut-out | 5.3 |
| Bus skin / taxi skin | 1024 each | normal, mask | 5.3 |
| Bus cloth, taxi lace | 512 each | colour, normal / cut-out | 0.8 |
| LED rows, word sign, digits, roof light | 1024, 512, 512, 512 | colour, emission | 1.7 |
| **Sum** | | | **18.4 (now about 8)** |

**Geometry:** shell, gaps, lids, lamps with chamber, window frames, clamps, flanges, screws over 8 mm, seams with piping, buttons, coins in the funnel, paper that hangs free. **Picture:** screws under 8 mm, stitches, cloth, flakes, scratches, print, instrument scales, grille depth beyond 1.5 m, LOD1 gaps.

### 5.6 Order of gain
1. Studio pictures of the present state, both vehicles, seat eyes included.
2. Print sheet and cabin sheet with gloss (they lift both cabins at once), taxi inside, then taxi outside with LODs (longest on screen).
3. Bus inside: walls, windows, seats, poles, floor, front, driver's place. Then bus outside: shell loft, windows, doors, lamps, gaps, wheels, underbody.
4. Dirt, dents, ageing. Then LOD1 with the dark interior shape, so nothing switches off at 17 and 30 m.
5. Variants: taxi with a second car number, second cover (plain cotton) and advert page; bus with a second set of adverts per direction. Same mesh, other picture cell.

### 5.7 To be decided by the lead
- **Layout A or B.** A changes only data (`Bus.json`), the default spec in `IwTrafficSim.cs` 93 and the text of `RUNTIME_CONTRACT.md`. The middle of the bus then cuts about 9 cm deeper into an 8 m curve, the nose swings out less: lane check and traffic tests must run again.
- **Shaders (shared file).** `Iwatsuki/Cabin`, `Iwatsuki/Paint` and `Iwatsuki/Clear Glass` have no gloss / dirt map input. Without it fault 2 cannot be repaired. Ask: one mask map (AO, gloss, dirt, emission share) in Cabin and Paint, one dirt map in Clear Glass, or the new `Iwatsuki/Asset` with the vertex-blue cabin light in it.
- **Prefab builder (shared).** `Cabin_LOD1` for the taxi and `Interior_LOD1` for the bus in the second detail step. Better still a fourth step at 0.55 of the picture's height, so the 38,000 triangles of the bus interior are drawn only within about 12 m or while seated.
- **An invented operator name on the bus** (the taxi has one). A real bus must carry one [M]; until now the project left it out on purpose.
- **A taxi and a bus at the station's ranks:** one standing taxi would show the best side of this work for free. The rank belongs to the station builder.
- **Memory and ticket reader.** About 10 MB more texture out of the 60 MB of all other assets. Passengers tap at the front reader today; a second reader at the middle door is only a model unless its hotspot moves.

## 6. Sceptic's checklist
Views: D = day, E = evening, N = night. Answer from the studio pictures, later from the engine. A "no" is a fault.
#### 0.5 m
1. Does every sheet-metal and plastic edge show a thin highlight, with no knife edge? (D)
2. Are the panel gaps real grooves, even in width, with a dark bottom? Has the lamp depth: lens, chamber, reflector, also when lit? (D, N)
3. Do rubber, glass, steel, vinyl, cloth and laminate differ in gloss with the colour taken away? (D)
4. Is every print sharp, straight, correct Japanese, free of real names, and is each sticker a sheet lying on a surface, not hovering? (D)
5. Do the window units have frame, rubber, sliding pane and black printed edge? (D)
6. Do the cloth's motifs follow cushion and back, with piping and nothing stretched or cut? Has the lace holes, a hem, folds and ties? (D)
7. Is the stop button a part one could unscrew, and can one read とまります on it lit and unlit? (D, N)
#### 1.5 m
8. From `bus_4`: are there at least 12 different things on walls, ceiling and front that a real bus has? (D)
9. From `rear_left`: can one name meter, printer, tablet, terminal, licence card, fare card, tray? (D, E)
10. Do all poles end in flanges and meet rails in clamps? Does the floor show a walked path, sand at the doors, a cove at the wall? (D)
11. Is wear only where hands, shoes, water or sun reach? Is any stain repeated within one view? (D)
12. Do door, rail, arm and seal explain how the door moves, closed, half open and open? (D)
13. Are the straps at different angles, and is a standing man's hand at their height? (D)
14. With doors open: is every part free of another, and has every floor and roof edge a thickness? Is there an underbody from a crouch? (D)
#### 5 m
15. Does the reflection of horizon and lamps run along the side without a kink or a dent? (D, E)
16. Is the outline curved in side, front and plan view, with no straight edge longer than 1.5 m except sill and belt? (D)
17. Do wheels sit in the arches with 30 to 90 mm of dark gap, lip and liner, front and rear wheels different on the bus? (D)
18. Would a Japanese viewer say "community bus" and "taxi" with all lettering covered? (D)
19. Is the destination readable, behind glass, with single dots? Can one read タクシー on the lit roof light? (E, N)
20. At night: does one see seats and people in the lit bus, and a faint tablet and driver in the taxi? (N)
#### 25 m
21. Is there no visible jump at 17 m (taxi) and 30 m (bus): glass, driver, lamps, colour stay? (D, E, N)
22. Does the bus still show windows, doors, band and wheels, the taxi roof light and white covers, both with a contact shadow? (D, E)
#### Measured
| Limit | Value |
|---|---|
| Triangles, draws, texture memory | table 5.5, plus 10 % at most |
| Side lean of the glass | bus 2 to 3.5 deg, taxi 10 to 13 deg; windscreen bus 11 to 13, taxi 43 to 47 deg |
| Size against JSON | within 5 mm; front left wheel within 50 mm |
| Print density | 2,000 px/m or more within 0.5 m of a seated eye, 1,000 elsewhere |
| Same surface, different places | density varies by less than a factor of 1.5; no stretching over 10 % |
| Stop buttons / strap edge | 1.40 and 1.20 m / 1.62 m above the floor, each within 30 mm |
| Faces the wrong way | 0 by `winding_check`, outside and from every seat eye (now 0.2 % inside the bus) |
| Figures | `check_figures.py` without FAIL |
| Names, seats, buttons, signs | every line of 5.0, `IwTransitTests` green |
| Lit covers, paper, walls at night | none brighter than the ceiling lamp or the tablet |
