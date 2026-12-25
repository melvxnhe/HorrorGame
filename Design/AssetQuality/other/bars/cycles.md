# The bar: `cycles` (bikes, rental e-scooter with ports, moped)

Written 2026-12-25. Axes: "B" = Blender generator space (front -Y, the vehicle's right -X, z up); "V" = vehicle space of the JSON (x right, y up, z forward). Both in metres, sizes in mm.
**How sure a number is.** [R] = measured today in the repository (FBX, JSON, code). [P] = from a page that was read for `Design/Bike/PLAN.md` / `Design/Scooter/PLAN.md`. [K] = trade knowledge of the writer, **no page
opened**: the page budget of the session was used up before my first page, only search worked. The pages to check each [K] number against stand at the end of section 2. Check a [K] number once before you model a part from it.

## 1. What exists

| Asset | File, generator | Triangles, materials [R] | Placed | How near, screen time (guess) |
|---|---|---|---|---|
| Player's bike | `Assets/Game/Art/Bike/PlayerBike.fbx`, `Tools/world/bike/bike_build.py` | 10,563, but 7,018 are arms and legs: **the bike is 3,545** (steering part 1,082, frame 1,024, wheels 2 x 500). 11 flat colours, no picture, no baked corners, no LOD. Unity Standard shader | 1 | grips 0.62 m, bell 0.69, bar 0.74, basket rim 0.82 from the eye, for minutes. Looking straight ahead, **the basket is the only part in the picture, all the time** |
| Parked bike | `Kit/Prop_Bicycle.fbx`, `streets_kit.py bicycle()` | 1,966, 5 materials, no LOD | 69 (23 in racks), 6 colours, one shape | 0.6 m on pavements, 2 to 6 m usual, on most walks |
| Bikes in shelters | `Kit/Prop_BicycleShelter_B4..B7`, `bicycle(lite=True)` | about 390 per bike | 48 bikes in 9 shelters | 2 to 10 m |
| Cyclist | `Traffic/Veh_Bicycle.fbx`, `vehicles_build.py bicycle()` | 8,571, bike 2,211, LOD0 only | pool of 7 | passes at 1 to 3 m |
| Rental scooter | `Assets/Game/Art/Share/ShareScooter.fbx`, `Tools/world/share/share_build.py` | 9,408, machine 4,696, 15 flat colours; parked far: one mesh with a colour palette | 8 (2 not in service) | display 0.7 m for minutes; at a port 1 m |
| Ports | Unity cubes and a cylinder, `GameAssembler.Share.cs BuildPort`; picture `share_signs.py` 1024 x 1024 | 12 triangles a part | 3 ports, 10 slots | 0.5 to 2 m while renting and returning |
| Parked moped | `Kit/Prop_Scooter.fbx`, `streets_fill.py scooter()` | 1,580 / 441, 11 materials | 5 (3 of them red) | 1 to 5 m |
| Moped rider | `Traffic/Veh_Scooter.fbx`, `vehicles_build.py scooter()` | 5,811, machine 1,966 | pool of 3 | passes at 1 to 3 m |

Also fed by this family: `Tools/world/station/bike_card.py` photographs `Prop_Bicycle.fbx` for the bike parks at 東岩槻 (owner: `rail`); `StationBuilder.Higashi.Plaza.cs` places `Prop_Bicycle` itself.

## 2. How the real thing is built

### 2a. City bike (ママチャリ, 軽快車)
Overall [P]: a current 27-inch city bike is 1,840 long, 550 wide, 20.2 kg, single speed, front caliper brake, rear roller brake, automatic front lamp, ring lock with spare key. Ours is 1,830 to 1,870 x 600.
- **Geometry [K].** Head angle 68 to 69 deg, fork offset 55 to 65 **ahead** of the steering axis, trail about 70. Fork blades run straight along the axis, then curve forward over the last 150 to 200.
- **Frame [K].** Steel, TIG-welded, 1.2 to 1.6 wall. Head tube Ø32 to 34 x 110 to 150. Main tube either one Ø38 to 42 tube in a low U bend (radius 200 to 300) or two parallel Ø25 to 28 tubes. Seat tube Ø28.6, seat post
  Ø25.4, slotted clamp with a quick lever. Chain stays Ø19 to 22, flattened at the ends; seat stays Ø14 to 16; 5 mm plate drop-outs with slot, axle nut (15 mm hex), washer, chain tensioner. Bottom bracket shell Ø40 x 68.
  Weld beads 4 to 6 wide, two bridge tubes, cable guides every 200 to 250. A cheap mamachari has **no lugs**; a classic one has: sleeves 1.5 thick, 25 to 35 long, points towards the tube. Player's bike: welded.
- **Bar [K].** Tube Ø22.2, thickened to Ø25.4 at the clamp over 60, bends of radius 50 to 60, width 540 to 580, grips 120 to 130 long, pointing back and 15 to 30 deg outward. Quill stem Ø22.2 rising 80 to 120, forged clamp
  with one M6 bolt below, M8 expander bolt on top (rubber cap). Headset: lock nut 32 across flats, 6 high, washer, knurled cone.
- **Grips and levers [K].** Grip Ø30 to 34, ribs or finger waves 2 deep, inner flange Ø45, end cap with a small hole. Lever bracket on a 6 to 8 wide clamp band; lever flat, 12 to 14 wide, 4 to 6 thick, 110 to 125 long, two
  bends, ball end Ø9; pivot screw M5. Japan: **right lever = front brake.** Twist or trigger shifter only on geared bikes.
- **Cables [K].** Brake housing Ø5 black or grey, gear Ø4, inner wire Ø1.5, end caps Ø6, barrel adjuster, loops of radius 80 to 120 in front of the head tube, clips on the down tube. Lamp wire Ø2.5 wound down the left blade.
- **Bell [K].** Dome Ø45 to 55, 0.8 sheet, height 22 to 28, rolled edge, centre screw or cap, plastic base with a clamp round the bar, thumb lever.
- **Basket [K].** Trapezoid: top 370 to 400 x 280 to 300, bottom 300 to 330 x 210 to 230, 230 to 260 high. Corners rounded (radius 40 to 60). Rim wire Ø5 to 6 doubled, mesh wire Ø2.4 to 3, welded, 25 to 35 pitch; each upright
  runs down, across the floor and up again. **The floor is mesh, not a plate.** Back plate 80 x 60 with four bolts to a bracket on the head tube; two stays Ø5 or flat 15 x 2.5 to the front axle. Stainless, or steel with
  a white, silver or brown plastic coat. Often: a net cover, a folded umbrella hook, a plastic bag.
- **Lamp [K].** LED lamp Ø55 to 70, 70 to 90 deep, silver plastic shell, reflector bowl, ribbed lens 2 thick, on a bracket at the fork crown or the left blade, **beside or ahead of the mudguard**. Hub dynamo: shell Ø65 to 80 with two
  flanges, connector on the right. Older bikes: bottle dynamo on the left blade, roller on the tyre.
- **Wheels [K].** 27 x 1 3/8 = 37-609: Ø683 (ours 686, right); 26 = 37-590: Ø664. Tyre section round, 37 wide, 1.5 deep file tread, side ribs, label moulded in the side, skin or black side. Rim 25 wide, 14 high, box or Westwood
  profile. 36 spokes Ø2.0, **crossed three times**, nine per side and direction, nipples Ø4 x 12 in the rim. Valve (Dunlop type) with cap, 30 high, one per wheel. Rear brake drum Ø90 to 105 on the left with an arm
  clamped to the chain stay; front side-pull caliper with 2 rubber blocks.
- **Mudguards [K].** Stainless sheet 0.4 to 0.5, C section 46 to 50 wide, 15 deep, edges rolled in; gap to the tyre 10 to 15; two double wire stays Ø3.2 to the axle; black rubber flap at the front lower end; reflector Ø55 or
  lamp with its own housing bolted to the rear one.
- **Drive [K].** Full chain case: teardrop, 170 to 180 high at the crank, 100 to 110 at the hub, 40 to 48 thick, corner radius 12, seam in the middle, separate rear cap, 4 screws. Half guard on cheaper bikes: then chain (12.7 pitch), 32-tooth
  ring (Ø134) and 14-tooth cog are seen. Steel crank 165, pedal 95 x 65 x 25 with two amber reflectors front and back.
- **Saddle [K].** 250 to 270 long, 200 to 230 wide at the back, nose 50 to 60; foam and vinyl with a welt seam 4 thick, pressed centre valley; steel pan, two coil springs Ø28 to 32, wire Ø4 to 5, 4 to 5 turns, 50 high.
- **Carrier, stand, lock [K].** Carrier of Ø8 to 10 rod, 140 x 350, four cross rods, load plate 「許容積載質量 18kg」. Double stand: legs Ø14 to 16 or pressed channel, feet 300 to 330 apart, spring, lock lever. Ring lock: horseshoe
  body 110 x 100 x 22 clamped on the seat stays **at the rim**, bolt Ø7 to 8.5 through the spokes just inside the rim, key with a plastic head on the right.
- **Stickers.** 防犯登録 label on the seat tube (about 45 x 22 [K]; colour of Saitama not confirmed), school or flat-house parking sticker on the rear guard, frame number stamped under the bottom bracket. The real BAA, SG and TS marks are
  marks of real bodies: leave them out, use plain round labels.

### 2b. How it ages (bikes stand outdoors; [K], cases in the NITE and BE-PAL pages)
| Age | What one sees |
|---|---|
| 5 years | chrome dull at the bar's underside; rust freckles at basket welds, spoke ends, stand feet, bolt heads, brake arm; chain brown; grips shiny on top; clear coat scuffed on the seat tube and chain stay; dust on guards and rim |
| 20 years (seen rarely: sheds, wrecks) | basket floor and lowest wires brown, plastic coat peels off in tubes; rust runs down from the bar clamp and the carrier's legs; red paint pink on top, tyres cracked and flat, saddle split at the seam with foam showing (a shop bag over it), lens yellow, lock seized |
| 40 years | does not exist in use; one wreck in weeds: rust everywhere but the stainless guards |
Stainless guards, spokes and bar never rust evenly: tea-brown points only. Hands polish grips, lever ends, bell lever, saddle edge and basket rim; shoes scrape the chain case, crank and stand lever.

### 2c. Seated rental e-scooter (特定小型原付)
- Rules [P]: at most 1,900 x 600, 0.6 kW, 20 km/h fixed, 6 km/h mode with the green speed lamp blinking, plate and insurance. [K]: green lamp readable **from the front and from behind**, head lamp, tail and brake lamp, red
  reflector, four indicators, horn, two separate brakes, 100 x 100 plate. Ours has the green lamp on the stem only.
- Built like [K]: aluminium column Ø60 to 70 with a cast head and a folding or fixed joint; forged or welded fork; cast wheels with 5 to 6 spokes and air or solid tyres 60 to 70 wide; drum or disc brake with cable; deck
  300 or wider (both feet side by side) with a moulded rubber mat of 2 mm studs; battery box with a lid, lock and hinge line; saddle on a clamped Ø28 to 32 post with a height scale; hub motor Ø130 to 160 with bolts
  round its rim and a thick cable; shell of injection plastic: 2 to 3 mm panel gaps, radius 4 to 10 edges, sunk screws.
- What makes it a **rental**: QR label on bar and rear, number twice, phone cradle, 4 to 6 instruction pictograms on the column (one person, no drinking, 20 km/h), scratched bar ends, scuffed deck edge, rubbed QR, sun-yellowed white
  plastic, city dust in the panel gaps, one tape repair. A fleet is 1 to 3 years old: scuffs, not rust.
- Port [K]: painted bay on rough asphalt (paint 1 to 2 thick, worn where tyres roll), steel hoop or rail Ø48 to 60 on base plates 150 x 150 x 9 with 4 anchor nuts; sign board 3 mm aluminium composite with radius 15 corners, two
  U-clamps, capped Ø60 post; rule board with QR and steps 1-2-3.

### 2d. Moped (50 cc 原付)
- Common new commuter model [K]: 1,675 x 670 x 1,035 (height without mirrors), wheelbase 1,180, seat 705 to 720, 78 to 79 kg, tyres 80/100-10 (Ø414, 80 wide). Ours: tyre Ø450 x 110 parked, Ø470 x 90 in traffic; mirrors up to 1,401.
- Parts a sceptic counts [K]: leg shield as a curved shell with an inner pocket and bag hook; separate front guard; steel fork legs with the front drum brake and its cable; bar cover split front and back, round speedometer, two levers,
  four switches; key switch; floor board with ribs; fan cover and gear case with kick lever on the left; silencer with heat shield on the right; centre stand and side stand; carrier with grab ends; tail lamp and indicators in
  one unit; city number plate 200 x 100 white, 4 holes, insurance sticker top left; rear guard with rubber flap; panel gaps 1.5 to 2.5.
- Ageing: white plastic yellows, black plastic goes grey, red goes pink and chalky; seat cracks along the seam (tape); silencer rusts at the weld first; scratches on the left side where it fell; mirror glass spots.
  One in four or five stands under a grey cover with an elastic hem (`RESEARCH_U2.md` asks for the covered variant; it was never built).

**Pages.** Read for the project before: [27-inch city bike](https://www.biccamera.com/bc/item/15213017/), [band brakes](https://www.sheldonbrown.com/band-brakes.html), sources in `Design/Scooter/PLAN.md`. Found today, **not opened**,
to check [K] against: [JIS D 9301 bicycles](https://webdesk.jsa.or.jp/preview/pre_jis_d_09301_000_000_2026_j_ed10_ch.pdf), [JIS D 9111](https://webdesk.jsa.or.jp/preview/pre_jis_d_09111_000_000_2016_j_ed10_ch.pdf), [tube and thread sizes](https://www.sheldonbrown.com/cribsheet-metric.html),
[hub dynamo 36 holes](https://bike.shimano.com/en-US/product/component/shimano/DH-2N40-J.html), [steering geometry](https://en.wikipedia.org/wiki/Bicycle_and_motorcycle_geometry), [26-inch bike, 2026](https://www.cainz.com/g/4977323238396.html), [baskets](https://www.monotaro.com/s/c-88575/), [saddles](https://www.monotaro.com/s/c-91702),
[rust by part](https://www.bepal.net/archives/268344), [bicycle accidents and corrosion](https://www.nite.go.jp/data/000157599.pdf), [Saitama bicycles](https://www.pref.saitama.lg.jp/documents/213294/r5jitensyatou.pdf), [rules for the scooter class](https://www.mlit.go.jp/report/press/content/001867183.pdf),
[Saitama police leaflet](https://www.police.pref.saitama.lg.jp/documents/24785/tokuteigentukitirasi.pdf), seated rental scooter [1](https://trafficnews.jp/post/607566) [2](https://kuruma-news.jp/post/1048836) [3](https://www.watch.impress.co.jp/docs/news/1602914.html), [50 cc data sheet](https://www.honda.co.jp/factbook/motor/TACT/201501/P10.pdf).

## 3. The strongest examples
No page could be opened today, so this is memory plus links to look at; the builder looks at them before round 1.
- **The Last of Us Part II, vehicles** ([base vehicles](https://trevelyan.artstation.com/projects/PoeOkL)): paint, primer, bare metal and rust are four layers with a reason for each edge; smoothness changes more than colour.
- **RIDE 6 / Days Gone** ([how the bikes are made](https://news.xbox.com/en-us/2025/12/09/building-ride-6-bike-roster/)): from the saddle every cable, clamp, bolt and switch is a real part that goes somewhere. That is the measure for our bar view.
- **Single bicycles** ([Blender and Painter breakdown](https://80.lv/articles/recreating-a-takhion-bicycle-in-blender-substance-3d-painter-marmoset)): round tubes with clean joints, crossed spokes, tread, soft bevel highlights along each edge.
- **Ghostwire: Tokyo, the Like a Dragon series**: rows of ordinary parked bikes that differ in type, basket, saddle bag, lean and turned bars. Strong by variety and by use, not by triangles.
- Wear with a story: [abandoned car](https://80.lv/articles/making-an-abandoned-car-in-zbrush-3ds-max-substance-3d-painter).
What decides in our filter (soft, 240-row grain, smear to the right): silhouette, light lines on round metal, bright against dark material, things in the basket. Not: micro scratches.

## 4. Today against the bar (worst first)
Pictures: `BAR` = `Captures/ride/Iwatsuki_Day/..ride_bike_bar`, `AHEAD` = `..ride_bike_ahead`, `SC` = `Captures/ride/Iwatsuki_Evening/..ride_scooter_bar` (all 2026-12-24); `SIDE`, `LEFT`, `SADDLE` = `Captures/world/unity/Iwatsuki_Day/bike/..` (2026-12-20,
same model). [R] = also proven in the FBX.
1. **Chain guard is a plank.** SIDE, centre: a flat rectangle 560 x 170 x 14 with square corners, covers half the rear wheel. `frame()`: `rbox` limits the 50 mm radius to 45 % of the thinnest side = 6 mm.
2. **Parts go through each other or hang in the air [R].** The lamp body stands inside the front tyre (SIDE, LEFT); the ring lock lies across the spokes 0.22 m from the axle, so they cut through it as the wheel turns; the rear reflector
   floats 11 mm behind the guard and the guard touches nothing; saddle springs are loose discs. `frame()`, `steer()`.
3. **The bar is bent sticks.** BAR, SADDLE: tube with 6 sides and 7 points, kinks instead of bends, stem an octagon with an open black hole on top. `steer()`: `m.tube(bar, 0.011, 6)`.
4. **No cable anywhere, no brake anywhere** on bike, parked bike, cyclist, scooter and moped: levers pull nothing. SADDLE, SIDE. Not in any generator.
5. **The basket, the most seen part of the game's rides, is a wire box.** AHEAD, BAR: straight sides, square corners, 6 mm wires with 3 sides, solid sheet as floor, rim ends in points, always empty. `steer()` basket block.
6. **Chrome is grey or black plastic.** SADDLE: the bell is a black ball, brackets black beads. `BikeMat()` uses Unity Standard, metallic 0.8 to 0.9, without reflections; parked bikes already have `Iwatsuki/Paint` with the mirrored sky.
7. **Not one mark on the surface:** no weld, seam, screw, label, scratch, rust, dust, no dark corner. All pictures. The materials are colours in a table; `PlayerBike` has no baked shade either.
8. **Wheels:** 20 corners in the outline (error 4 mm, SIDE top of the tyre), spokes radial like a cartwheel and 5 mm thick, no hub flanges, valve, tread or rim edge. `vehicles_build.py spoke_wheel()`.
9. **Mudguards are pipes:** SIDE: 54 mm tube with 6 sides around the wheel, no stays, no edge, no flap.
10. **Fork the wrong way round [R]:** head angle 76 deg, axle 31 mm **behind** the steering axis, trail 117. A cyclist sees that "the front end is broken". `HEAD_BOT`, `HEAD_TOP`, `Y_F`.
11. **Saddle is a brick** 210 x 270 x 70 (SIDE, LEFT), and its top is 65 mm above the point the rider sits on (0.935 against 0.87), so he sits in it. `frame()`, `rider_legs()`.
12. **The upper frame tube touches the head tube with one edge only**, its cut end stands free (SIDE, right of the middle); all joints are bare cuts without weld or sleeve.
13. **Scooter: wheel and guard stand 53 mm deep in the deck [R]**, cut further in when the bar turns; the column is a 12-sided pipe with violet rings; the seat is a brick. SC lower middle; `deck()`, `wheel()`.
14. **Scooter display is four white blocks on black.** SC: no speed, no mode, no icon, no label; green lamp a glowing ball; mirror a black box; levers, throttle and buttons unmarked boxes. `steer()`, `battery_bars()`.
15. **Port made of cubes.** `..scooter/..sc_port_a`: 50 mm square rail without feet, bolts or radius, LED cubes, paint as a 10 mm thick clean strip, sign a 20 mm slab without clamps. `BuildPort()`.
16. **All 69 parked bikes are one bike:** same shape, upright, bar straight, stand the same, basket empty. `Iwatsuki_Evening/views/..gr_bikes`: a row of copies in six colours. `plan_instances()` swaps only the paint.
17. **Moped is a toy:** fat wheels, body from four lofted rings, no gaps, no plate, no gear case, no levers, no speedometer; the stand's foot is 34 mm under the ground [R]. `streets_fill.py scooter()`. No good picture of it exists.
18. **Moped in traffic is six rounded boxes** that the front wheel runs through; indicators, headlamp and silencer float 5 to 38 mm off the body [R]. `vehicles_build.py scooter()`.
19. **Cyclist's fork, saddle, stand and tail lamp float** 8 to 47 mm off the frame, the frame tube cuts the front wheel [R]. `vehicles_build.py bicycle()`.
20. **Shelter bikes (`lite`)** have 3-sided tubes and a solid grey box as basket, 2 m from the pavement. The black many-cornered wheels in `Iwatsuki_Day/walk/..012` are older than the present model.

## 5. Build list
**Rebuild from nothing:** player's bike, parked bike, moped, scooter machine, ports. Keep: arms, legs and riders (family `people`), wheel sizes of bike and scooter (not of the moped), sign layout. One part library for all bikes, e.g. `Tools/world/bike/cycle_parts.py`: tube with real bends, welds,
crossed wheel, guard, basket, saddle, lamp, lock, cables, each with a level of detail. `PlayerBike`, `Prop_Bicycle*`, `Veh_Bicycle` and the shelter bikes are put together from it; the same for scooter and moped.

| # | What | LOD0 / LOD1 / LOD2 triangles | Notes |
|---|---|---|---|
| 1 | Player's steering part: basket, bar, stem, headset, grips, levers, bell, lamp, caliper, cables, fork, front guard | 15,000 (basket at most 3,500) | bar and grips 16 sides, bell 32, bends at least 6 rings per 45 deg |
| 2 | Player's bike, rest: frame with welds, case, saddle with springs, carrier, lock, stand, rear guard, 2 wheels of 3,000 | whole machine at most 32,000 / 9,000 / 2,500 | tyre 56 to 64 segments, 36 crossed spokes Ø2, 4 sides, nipples |
| 3 | Shader and picture set for the player's bike (chrome, paint, rubber, rust, dust) | none | alone the largest gain per hour: faults 6 and 7 |
| 4 | Parked bikes, 6 types | 9,000 / 2,400 / 600 | change at about 4 m and 12 m, end about 45 m; today 1,966 at every distance |
| 5 | Rental scooter with readable display | 24,000 / 7,000 / 1,800 | LOD1 = the merged `Parked` mesh |
| 6 | Port kit: rail, post, foot, sign, rule board, paint | 6,000 / 1,500 / 300 for a port of 4 | FBX in place of cubes; paint without thickness |
| 7 | Moped, 3 bodies + 1 under a cover | 14,000 / 3,500 / 800 | the same body for `Veh_Scooter` |
| 8 | Cyclist's bike | 7,000 / 1,800 | parked type A + moving parts |
| 9 | Shelter bikes | 2,400 / 600 | LOD1 of the types, mixed, instead of `lite` |

**Variants of the parked bike:** A silver or white 26-inch with one bent tube and full case; B twin-tube commuter with half guard and visible chain; C e-assist with child seat behind (cover net), battery at the seat tube; D small-wheel or folding; E child's or
school bike without basket; F the neglected one (flat tyres, brown basket, split saddle). Each type with 2 or 3 states: bar turned 0, 18 left, 30 right; lean 0 to 5 deg; basket empty, net cover, umbrella, bag, can. No two neighbours alike. Names begin with
`Prop_Bicycle` / `Prop_Scooter` (contact shadow code asks for that); `Prop_Bicycle.fbx` and material `IW_Bike_Frame` stay.
**Bevels:** no sharp edge within 1 m of the eye. Sheet edges 0.5 to 1 mm (rolled), forged parts 1 to 2, plastic shells 4 to 10, tubes smooth-shaded without facets. Weld bead 5 wide, 2 high.
**Texel density:** steering parts and scooter bar 2,048 px per metre (the eye sees 1,100 to 1,450 there in a 1080 picture); frame, wheels, saddle, case, moped and scooter body 1,024; parked LOD1 512; labels and display 4,096.
**Maps:** one picture set for all bikes 2048 x 1024, one for scooter + moped + ports 1024 x 1024, each colour (alpha = paint tint mask), normal, mask (metal, smoothness, shade, wear); about 9 MB together. Signs stay in `share_signs.png`. One opaque material per
moving part: player's bike 22 draws become 9, each parked bike 5 become 1.
**Geometry:** all tubes, basket wires (LOD0 and LOD1), spokes, cables, levers, bolts of 6 mm and more within 1 m, springs, valve, reflectors, stays, chain on open types, panel gaps wider than 2 mm. **Picture:** welds beyond LOD0, tread, chain side beyond LOD0, screws
under 6 mm, vinyl grain and seam, labels, rust, scratches, dust, dull chrome. Wires and spokes at LOD2: cut-out picture with coverage kept in the small levels, or they flicker.
**Ageing of the player's bike:** 4 to 6 years, used daily: rust only at basket welds, stand feet and bolt heads; chrome dull below; grips shiny; one scrape on the left grip end, lever ball and pedal (it fell once); 防犯登録 label with bleached red; key in the lock. No story objects.
**Marks:** only invented names (WORLD.md "Naming in the world"). Labels: 防犯登録 + digits, 許容積載質量 18kg, のりば numbers. Moped plate: dots like the cars' plates.

### 5a. Contract with the code: what must stay
- **Files:** `PlayerBike.fbx` + `.json`, `ShareScooter.fbx` + `.json`, `Veh_Bicycle.fbx`, `Veh_Scooter.fbx` + `Vehicles.json`, `Kit/Prop_*.fbx`. Generators write the JSON; every position there is V. New positions are read from the JSON, so they may move; names may not.
- **`PlayerBike` objects** (origin on the pivot, no rotation): `Frame`, `Steer`, `LampLens`, `LeverL/R`, `BellLever`, `WheelF/R`, `Crank`, `Stand`, `HandL/R`, `ForearmL/R`, `UpperarmL/R`, `Rider_ThighL/R`, `Rider_ShinL/R`, all + `_LOD0`. Turning with the bar: steer, front wheel, lens, levers, bell lever, hands. The
  code finds lens and hands by name; the lens stays one object with one material (it is swapped Off / On).
- **JSON keys:** length, width, wheelRadius 0.343, wheelbase 1.08, wheels[], steer {pos, axis}, lens {pos, onEmission}, levers {L, R, pullDeg 14, axis}, bellLever, crank {pos, length 0.17}, stand {pos, upDeg 100}, forearms, arms {wrist, elbow, shoulder}, legs {hip, pedalX}, thigh, shin, eye, nearestFirstPerson, materials.
- **Fixed by profile and tests** (`bike.json`, `share.json`, `RideTests`, `ShareTests`): bike eye (V) 0, 1.52, -0.15, wheelbase 1.08, axles at z +-0.54; scooter eye 0, 1.45, -0.18, wheelbase 0.95, wheel 0.178, axles +-0.475, bar turns +-35. Colliders: bike box 0.60 x 1.0 x 1.86, scooter 0.55 x 1.0 x 1.35, parked bike 0.596 x 1.11 x 1.87.
  Wheels touch y = 0; the stand is modelled down. The front-wheel probe is a box in code, not the mesh.
- **Hand points (B).** `fp_bike`: grip axis runs front to back, centre (+-0.2925, -0.095, 1.028), Ø34. `fp_share`: grip across, centre (+-0.222, -0.211, 1.002), Ø34. Cyclist (seat 0, 0.28, 0.86): (+-0.285, -0.12, 1.03). Moped (seat 0, 0.20, 0.81): (+-0.275, -0.435, 1.03). A grip that moves, tilts or gets thicker needs the pose made again in
  `people_prepare.py` (at most 5 mm off). Give the splay of the real bar to the tube ahead of the grip, not to the grip.
- **Seat points (B):** bike (0, 0.28, 0.87): the finished saddle's top belongs **there**, not 65 mm higher; scooter 0.725; feet on pedals at x +-0.14, chain case and crank stay inside x +-0.095.
- **0.35 m rule:** no vertex that the rider sees (steer, levers, bell, lens, hands, arms, legs, lamps, bars) nearer than 0.35 m to the eye with the bar at 0, +35 and -35; the generator stops with an error. Today 0.442 bike, 0.452 scooter. New cables, mirror stalk and phone cradle join the check.
- **Cable from bar to frame:** end the turning half in a stop at most 25 mm from the steering axis, let the frame's half begin inside it: at 35 deg the joint moves under 15 mm and stays covered.
- **`ShareScooter`:** `WheelF/R`, `Steer`, `LampLens`, `SpeedLamp`, `Bar0..Bar3` (rider's left to right), `LockLed`, `Plate` (origin = centre of the outer face, 100 x 100, faces back), hands and arms, `Frame`, `Deck`, `Body`, `Seat`, `Stand`. `Bar*`, lamp, LED and lens each one object, one material.
- **Traffic:** `Frame`, `Crank`, `WheelF/R`, `Rider_Body`, `Rider_Thigh/Shin` + materials `IW_Veh_BikeFrame`, `IW_Veh_ScooterBody` (paint swap), `IW_Car_Headlamp`, `IW_Car_TailLamp` (lamp states); lamp and indicator positions in `Vehicles.json`.
- **C# that must change with it (ask the lead):** `BikeMat()` and `ShareMats.FromTable()` know colours only: they need shader and pictures from the table. `MergeParked()` overwrites the UVs with a palette: it must keep them, or a textured scooter turns wrong at the switch distance. `BuildPort()` places cubes. `IwWorldBuilder.Traffic.cs` gives two-wheelers one LOD only.

## 6. Sceptic's checklist
At 0.5 to 0.8 m from the saddle (bar straight, 35 left, 35 right; day, evening, night):
1. Do bar, stem and grips show no corner in outline or highlight?
2. Can each cable be followed from lever to brake without an end in the air, at every angle of the bar?
3. Are the basket's corners round, its sides tapered, its floor mesh, each wire round and joined to the rim?
4. Does the bell show a sky part, a dark part and a sharp light, not one grey?
5. Is there a visible bolt, clamp or bracket wherever two parts meet?
6. Do hand and grip meet without a gap or fingers inside the rubber, at both locks?
7. Do front guard, tyre and stays look like sheet, rubber and wire: three different lights?
8. Are at least three traces of use visible in the bar view without zooming in, each with a cause?
9. Scooter: can speed unit, mode and battery be read, and is the mirror neither black nor flat grey?
At 1.5 m (side, front, back):
10. Is the chain case a teardrop with a seam, clear of wheel and crank?
11. Do spokes cross, sit in a flange and end in the rim? One valve per wheel?
12. Is the lamp free of the tyre, the lock at the rim, the reflector bolted on?
13. Does the fork curve forward and does the front wheel sit ahead of the head tube's line?
14. Has the saddle a nose, a wide back, a seam and coil springs, and does the rider sit on it?
15. Is every joint welded, sleeved or bolted, nowhere a bare tube end?
16. Does rust sit only at welds, bolts, feet and lower wires, and does it run downwards?
17. Is every label sharp, right in Japanese and free of real names or marks?
18. Moped: panel gaps, key switch, both levers, speedometer, gear case with kick lever left, silencer right, plate, stand on the ground?
19. Port: base plates and anchors, worn paint without thickness, sign with clamps, plate number readable?
At 5 m:
20. Do two neighbouring parked bikes always differ in at least two of: type, bar angle, basket content, lean, colour?
21. Are the wheels round and the spokes thin, without moire or flicker while walking?
22. Does chrome catch the evening lamp, or is it a dark hole?
23. Is the change of LOD invisible while walking towards the bike (4 m, 12 m) and the scooter (parts to merged mesh)?
At 25 m:
24. Does the outline say "mamachari" (low tube, high bar, basket, carrier) or "moped" against the lit street?
25. Do spokes and basket stay a light veil instead of vanishing or turning into a black disc?
Measurable: (a) `near_check` >= 0.35 m; (b) no part of 20 mm or more farther than 0.5 mm from its neighbour; (c) wheel turned in steps of 10 deg and bar at 0, +-35: no triangle of wheel and frame, guard, deck, lamp or lock crosses; (d) outline error at most 0.4 mm on bar, stem and grips, 0.75 mm on tyres;
(e) head angle 67 to 70 deg, offset +50 to +70 mm, trail 60 to 85; (f) grip points within 5 mm of the pose; (g) one opaque material per moving part, one per parked LOD; (h) picture memory at most 9 MB; (i) lowest point 0 to +2 mm; (j) `RideTests`, `ShareTests`, traffic tests without FAIL.
