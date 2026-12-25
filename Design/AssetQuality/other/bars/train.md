# Bar: `train` (trains from outside, level crossing, track, overhead line)

Researched 2026-12-25. Mark after a number: **[S]** = from a source linked in the same section, **[C]** = measured in or calculated from our own files, **[K]** = general trade knowledge, no source opened: the
builder checks it on a photograph before he relies on it. The shared budget for opening web pages ran out during this work, so section 2 has more [K] than it should; pages marked "not opened" were found but not read.

Picture names: **P1** `Iwatsuki_Evening/trains/..train_cross_south_passing`, **P2** `Iwatsuki_Day/trains/..train_arms`, **P3** `rail/Iwatsuki_Station_Evening/near/..n_front`, **P4** same folder `..n_train_side`,
**P5** `rail/Iwatsuki_Station_Evening/views/..p1_train`, **P6** `rail/Iwatsuki_Station_Night/near/..n_rear`, **P7** `Iwatsuki_Evening/trains/..train_works`, **P8** `Iwatsuki_Evening/views/..gr_rail_verge`. Boxes are x0-x1, y0-y1 in the 960x540 file.
There is no day picture of a train and none of a passing cab: the builder's shot file must have them.

## 1. What exists

There are **two different trains**: the town's (Blender, `Tools/world/trains/trains_build.py`) and the platform's (C#, `CarriageBuilder.*`). They differ in height, roof, windows, bands and front.

| Asset | File | Triangles [C] | Material slots | Picture | Placed | Player gets to | Screen time (guess) |
|---|---|---|---|---|---|---|---|
| Town car, cab (A / B) | `Art/Trains/Train_{A,B}_Cab.fbx` | body 518 / 687, glass 62, interior 2,863, bogie 172 x 2, wheelset 268 x 4 | 11 + 1 + 7 + 2 x 2 + 4 | none, flat colours | 2 per train | 2.2 m (crossing, works barriers), 3 m (rail road, over a 1.2 m fence) | a train every 4 min, 5 to 6 s each at 80 km/h |
| Town car, mid / with pantograph | `Train_*_Mid.fbx`, `_MidP.fbx` | body 486 / 604, interior 3,254 (of it 2,436 straps) | 23 / 24 in all | none | 4 (A), 3 (B) | same | same |
| Town LOD1 / LOD2 | in the same files | 330 to 531 / 34 | 7 to 12 / 4 | none | from 70 m / 250 m on | - | most of the time a train is seen |
| Platform car, outside | `CarriageBuilder.Mesh.cs`, `.Front.cs`, meshes `Station/Meshes/Car/Car_Body_*` | 1,362 / 1,434 / 1,970 (cab), leaf 66 x 16 | 1 atlas | `CarArt.png` 2048 x 1024: side 179 px/m, front 136 px/m, display 200 px/m | 5 or 6 per train, both stations | **0.2 m**, standing still | **the longest of the family**: boarding, waiting, 30 s and more per stop |
| Barrier (kit, baked arm; hidden) | `Art/Kit/Prop_CrossingBarrier(_M).fbx` | 50 | 3 | stripes 1024 / 0.5 m | 2 (+2 in the view from the train) | hidden in the town | 0 |
| Barrier that moves | `Art/Trains/Crossing_Barrier.fbx` | post 30, arm 30 | 3 | same | 2 | 1 m | spawn point `spawn_crossing`, every walk along the rail road |
| Crossing lights + arrows | `Prop_CrossingLights.fbx`, `Crossing_Arrows.fbx` | 190 + 48 | 7 + 5 | stripes, 踏切注意 1024 | 2 (+2) | 0.5 m | same; the red flash is seen from 100 m |
| Ballast | `Streets_Railway.fbx` `Streets_Railway_c*` | 14,166 in all, 13,800 of it in the 80 m round the crossing | 1 | `Streets_Ballast` 1024 per 2 m = 512 px/m | 680 m | 1.5 m | crossing gap and along the track |
| Sleepers, rails, masts, deck | `Streets_Railway_Track_c*` | about 24,000 (12 per sleeper) | 2 to 5 per chunk | Concrete, Rust 1024; head and mast none | 680 m, 2 tracks | 1.5 m | same |
| Wires | `Streets_Railway_Wires` | 2,340 | 1 | none | 680 m | 3.5 m | in most skies near the line |
| Track in the stations | `StationBuilder.Detail.cs TrackBed` (reads better than the town's) | one drawn picture + rail profile | 3 | `T_Track` 1024 | 800 m x 3 / 2 tracks | 2 m, from above | while waiting |

Draw calls of a town train in LOD0 [C]: 148 for 6 cars (27 per cab car), before shadow and lamp passes. Triangles: 30,800, of which 78 % are straps, poles and wheels.
Sight lines [C]: from the rail road the 1.2 m board fence hides everything below about 0.65 m over the near rail. The track is seen **through the 9 m gap of the crossing, obliquely 40 m both ways, and from the platforms**. Spend there.

**Contract of names (do not break).**
- Files: `Train_{A,B}_{Cab,Mid,MidP}.fbx`, `Crossing_Barrier.fbx`, `Crossing_Arrows.fbx`, `Trains.json`, `Prop_CrossingBarrier(_M).fbx`, `Prop_CrossingLights.fbx`, chunks `Streets_Railway*`, `*_Track*`, `*_Wires` (no collider / probe-lit by name).
- Objects in a car: `Body_LOD0`, `Glass_LOD0`, `Interior_LOD0`, `Body_LOD1`, `Body_LOD2`, `Bogie_LOD0` (one, origin at its centre, cloned to both `bogies`), `Wheelset_LOD0` (origin **on the axle**, spun about its x), empty `FrontMarker` at (0, -9.75, 1.0).
  Only these go into the LODGroup (heights 0.25 / 0.07 / 0.01, in `IwWorldBuilder.Trains.cs`): an object with another name would be drawn at every distance, a second bogie would not be placed.
- Materials: every slot starts with `IW_Train_` and has a row in `Trains.json` "materials" (colour, smoothness, metallic) -> `TR_*.mat`, **Standard without any picture**. By name: self-glow of `Wall, Ceiling, Floor, Seat, Strap, Pole, LED, WindowBand, Dest`;
  `Glass` = transparent 0.2; `HeadLamp` and `TailLamp` must stay own slots on a cab car: `IwTrainCar.LampSet` swaps them (1 = head, 2 = tail, 0 = dark).
- `Trains.json` per car: length 20, bodyLength 19.5, width 2.8, height (collider), cab, pantograph, bogies +-6.9, axleOffset 1.05, wheelRadius 0.43, lamps, doors. `IwTrainSystem`: car kinds 0 Cab, 1 Mid, 2 MidP; A = 0 2 1 2 1 0, B = 0 2 1 2 0; last car turned round;
  `CarLength` 20 and the +-6.9 m of the clatter are constants in code; rail head 0.30 m, tracks +-1.9 m; bed under the track between -0.1 and 0.32 m.
- Crossing: ids `pr_crossingbarrier_001/002`, `pr_crossinglights_001/002`, child `Model`; `Post_LOD0`, `Arm_LOD0` (origin = hinge), `Arm_Tip` at hinge height +-2 cm; arm direction as in the kit model (cos > 0.95); up angle 85; `ArrowBox_LOD0`, `Arrow{P,N}_F{0,1}` with
  `_Tip` and `_Tail` (material slot 0 = the lit face; 8 arrows, 4 east); lamps = slots `IW_Crossing_Lamp{L,R}_Off` <-> `_On`.
- Platform car: child names in `CarNames`, sizes in `RailLayout` (2.80 wide, door 1.30 x 1.85 at +-2.41 / +-7.23, floor 1.15, height 4.05), door leaves slide 0.65 between skins at 1.40 and 1.30, `LampY` 1.62, lamp beams and `Spill` of `PlatformLight.cs`. `RailTests` and `IwTrainTests` check them.

## 2. How the real thing is built

**The car.** 20 m commuter EMU of the 2010s: aluminium, double-skin extrusions joined by friction stir welding, so the sides are **smooth, no corrugation**; end cars 20,130 mm, middle cars 20,000; width 2,800; height 4,050; floor 1,125; 4 double doors a side; six cars Tc M M T M Tc, now being cut to five;
single-arm pantograph on two motor cars [S1]. Our 2,800 / 4,050 / 4 doors are right; the town car is 3,720 high and has no roof equipment: 330 mm are missing.
- **Skin**: bare metal, hairline finish lengthwise, no paint. Two to four long extrusion seams per side, 1 to 2 mm proud or a change of gloss [K]. Large panels are not flat: the horizon in them bends 2 to 5 mm over a metre [K]. Colours are **foil**: 0.1 mm edge, joints every 1 to 2 m, bubbles, lifted corners at doors [K].
  An older stainless neighbour type may be the B train: 1.2 to 1.5 mm sheet, spot-weld dimples every 40 to 60 mm along frames, pressed beads on roof and skirt [K].
- **Doors**: 2 leaves of 650 mm in a 1,300 x 1,850 opening [C from RailLayout], 25 to 35 mm behind the skin, black rubber 2 x 15 mm where they meet, window with radius 40 to 60, drip rail over the door, dirt line on the sill, warning triangle, door number, manual cock cover low beside one door [K].
- **Windows**: dark tinted single panes, black ceramic edge 40 mm, radius 60 to 100, flush or 3 mm back, one of two sashes opens [K]. **Side display** 700 x 200 behind glass, amber or full colour LED. **Door lamp** red Ø 60 on the eave line, lit while doors are open [K].
- **Front**: glass-fibre mask on the body, 3 panes (middle one the emergency door), 5 to 8 mm rubber or glued joint; 2 wipers with arms on hubs; head lamps as LED clusters behind clear covers, tail lamps as bars; display behind the windscreen's own glass; grab rails, steps, number, horn cover, radio aerial on the roof;
  steel skirt with cut-outs, 110 to 150 mm over the rail; tight-lock coupler with electric head under it, centre 880 mm over the rail; air hoses with red and white cocks [K].
- **Between cars** 500 mm: folded grey or black bellows with aluminium frames, coupler, jumper cables in arcs, dampers, **rubber fall guards** 1.3 to 1.9 m high at both edges [K].
- **Bogie**: bolsterless, axle distance 2,100 [C, agrees with K], wheel 860 new. The welded H-frame dips in the middle; air springs Ø 500 to 550 carry the body; axle boxes with link and rubber or coil springs; brake units, traction motor and gearbox on motor cars; yaw damper, cables, a yellow or white dot on every bolt [K]. Makers' pages not opened: [B1], [B2], photo of a sister bogie [B3].
- **Under the floor** nothing is one box: 8 to 12 boxes of 0.6 to 3 m with 50 to 300 mm of air between them, on hangers: inverter with cooling fins, converter, brake controls, compressor, 2 to 4 air tanks Ø 300, battery box, line breaker, pipes and cable trays; lids with latches, white stencils [K]. **One sees daylight through.**
- **Roof**: grey non-slip coating, long ribs, one air conditioner about 3.4 x 1.9 x 0.35 m with round fans and louvres, 2 to 4 low vents, aerial, on pantograph cars insulators (brown or white), arrester, fuse box, cable; pantograph head 1.6 to 1.8 m wide with bent horns, two carbon strips [K].
- **Ageing**: aluminium does not rust. 1 to 2 years: brown brake dust on everything below 1 m, thick behind the bogies, wedge-shaped upwards behind the wheels. 5 years: grey runs under window corners, vents and the drip rail; washing brushes leave long bright and dull bands and miss the hollow at doors, rails and the eave. 10 to 20 years: foil
  bleaches (blue goes pale, green goes yellow), edges peel; roof goes brown-black down the middle from carbon and copper. Hands: shiny grab rails and cab-door handle; dull patch round the door edge [K].

**The crossing.** Notice of 1987 [S2] (replaced since by the general standard [S10]; the numbers are still what one sees [K]): arm 0.8 m over the road when down (standard), at least 4.5 m clear when up; yellow and black stripes on arm and mast; at least two red lamps or reflectors on the arm; two red lamps that flash in turn, seen from 45 m; bell to arms down 15 s, arms down to train 20 s, bell to train 30 s.
- **Lamps** are separate units, one per lamp: two-sided LED lamp 360 x 269 x 160 mm, 3.0 kg [S3]; the large Ø 300 type 516 x 407 x 236, 6.5 kg [S4]; the round "seen from all sides" type 328 x 269 x 300 [S5]. Each hangs on its own arm with a black plate, hood and cable.
- **Direction indicator** 680 x 424 x 196 mm, 15 kg [S5: listed there as train indicator; that it is the box of a crossing is my reading, check]: a box with two arrows of LED dots under a hood. Ours is 620 x 200 x 160 with a flat 5-triangle arrow.
- **Crossbuck**: two boards about 1.2 x 0.2 m, yellow with **broad** black bands (150 to 250 mm), steel sheet with folded edge on a bracket. **Mast** Ø 140 to 165 steel tube on a flange with 4 anchor bolts and a concrete foot, bands 200 to 300 mm. **Sound**: horn loudspeakers on top, on old ones a gong bell in a round housing Ø 250 to 300 [K]; keep ours in line with the recorded bell.
- **Barrier machine**: cast or sheet-steel housing about 0.4 x 0.5 x 0.9 m on a concrete base, door with key lock, output shaft on **both** sides, crank with holder, counterweights on the short end, cable in steel tube, maker's plate (blank or invented). **Arm**: tube in telescoped lengths, tests used 5.94 m [S6]; a folding joint of 9 to 15 kg near the
  holder that locks at 40 or 60 degrees [S6]; sagging 1 to 3 %, black-yellow bands 300 to 500 mm, red reflectors, sometimes hanging cords [K]. About 3,000 arms a year are broken by cars in one company [S6]: one of ours has a new, cleaner end piece.
- **Round it**: relay cabinet (aluminium, about 0.6 x 0.6 x 1.4 to 1.8 m, on a plinth), emergency button box 110 x 300 x 117 [S5] with a big red button and a board 非常ボタン, obstacle detector posts, floodlight, number plate (invented, no company, no telephone number), yellow-black guide fence beside the deck, mirror [K].
- **Deck**: connected concrete blocks 340 mm thick or rubber panels, groove for the wheel flange **65, 70 or 75 mm** [S7]; panels with 10 to 20 mm joints, steel edges, lifting holes plugged; asphalt against them cracked and patched; mud, stones and cigarette ends in the groove; rail head bright, 2 to 5 mm over the asphalt, dark tyre arcs [K].

**The track.** Rail 50N: 153 high, head 65, foot 127, web 15; sold in 25 m [S8]. Sleepers type 3: 2,000 long, 240 wide, 174 high at the end [S9], sides tapered, middle lower than the rail seats [K]; about 0.6 m apart. Gauge 1,067 **between the inner faces** of the heads.
- Spring clips and bolts: 4 per sleeper, base plate, grey or green pad 5 mm; joint bars 560 mm with 4 bolts and copper bond, insulated joints with 6 to 10 mm plastic and blue or white paint at the signals; welded elsewhere [K].
- Ballast 20 to 60 mm crushed stone, sharp edges, rust-brown for 0.4 m on both sides of each rail, grey on the shoulders, black oil line in the middle where trains stop, fresh pale heaps where it was tamped; weeds only on the shoulder and at the fence [K].
- Cable trough: concrete lids 0.5 m long, some broken or lifted; cross drain 400 to 1,200 wide with grating [S7]; signal with 3 lamps, hood and backboard on a mast with ladder, ATS plates between the rails (**yellow or grey, scuffed**, not white), distance post, gradient post, speed board, sand and grease at the signals [K].

**The overhead line.** Simple catenary, 1,500 V: contact wire Ø 12 grooved copper, 5.0 to 5.4 m over the rail [K; paper [S10] not opened]; messenger 0.96 m above it at the mast; droppers every 5 m; zigzag +-200 mm from mast to mast; sag over 50 m about 0.54 m [C: 17 N/m, 9.8 kN]. Masts: concrete Ø 300 to 400 tapered or H-steel 250 to 300 on a
concrete block; beam = steel tube Ø 200 to 300 or lattice truss; **each wire hangs on porcelain or polymer insulators, with a steady arm**; feeder and return wires on crossarms, wire tensioners with weights, number plates, bird spikes, 高圧危険 plates [K].

Sources: [S1] <https://en.wikipedia.org/wiki/Tobu_60000_series>, [S2] <https://www.mlit.go.jp/notice/noticedata/sgml/1987/62048000/62048000.html>, [S3] <https://www.toho-elc.co.jp/wp-content/uploads/2022/11/SD43842-01_20221018.pdf>, [S4] <https://toho-elc.co.jp/data/202506/bin685a4cf4911ee.pdf>,
[S5] <https://toho-elc.co.jp/data/202605/bin6a0fb1a009e4b.pdf>, [S6] <https://www.jreast.co.jp/development/tech/pdf_17/Tech-17-49-53.pdf>, [S7] <https://nihonkido.co.jp/data/202512/bin693281a2b40f2.pdf>, [S8] <https://www.nipponsteel.com/product/construction/handbook/pdf/4-1.pdf>, [S9] <https://jpci.or.jp/eeee/v57/570584.pdf>.
Found, not opened: [S10] <https://www.mlit.go.jp/tetudo/content/20240315interpretation.pdf> (the part on wires was beyond the text I got), [B1] <https://www.nipponsteel.com/tech/report/nssmc/pdf/395-08.pdf>, [B2] <https://sei.co.jp/technology/tr/bn190/pdf/190-20.pdf>,
[B3] <https://www.wikipedia.org/wiki/File:Tobu_71701_TRS-17M_motor_bogie_Hanyu_Station_20170227.jpg>, photo of the real type <https://www.railpictures.net/photo/578146>, crossing at night <https://www.pakutaso.com/en/20210224057post-33573.html>, crossing parts explained <https://getnavi.jp/mobility/261212/?view-all=1>.

## 3. The strongest examples

Named from general knowledge and the titles found; the pages could **not** be opened (budget), so the builder and the disprovers look at the pictures first.
- **"Etchū-Daimon Station", UE5 portfolio scene of a small Japanese station** (<https://gamesartist.co.uk/etchu-daimon-station/>, <https://80.lv/articles/a-realistic-railway-station-made-with-camera-matching-ue5>). The thing to beat for track and platform: proportions taken by matching the camera to photographs, almost no pure repeats, broad and quiet
  roughness changes, light that explains every surface. A new viewer takes it for a video.
- **Train Sim World** (<https://live.dovetailgames.com/live/train-sim-world/articles/article/the-art-of-tsw-2>): complete underframe with pipes, bogies built from real parts, decals with sharp small print, grime that follows the air stream behind the wheels. Weak: clean plastic look of some paints. We must match the underframe at 2 m.
- **SimRail** (<https://store.steampowered.com/app/1422130/SimRail/>), Unity like ours: long view down the track with correct wires, droppers and masts. Proof that the engine is no excuse for the overhead line.
- **Marketplace trains** (<https://forums.unrealengine.com/t/jujuartz-japanese-train-3d-model-collection-6-trains-rigged/2841085>): what a buyer gets for a few dollars. If ours is not clearly better, a sceptic wins at once.
What makes them strong: (1) silhouette of roof gear, gap between cars and air under the floor; (2) every opening has depth; (3) metal that shows the horizon, not grey; (4) dirt by cause, not noise; (5) small print one can read.

## 4. Today against the bar, worst first

| # | Fault | Picture and place | What the sceptic says | Comes from |
|---|---|---|---|---|
| 1 | From 70 m on the windows are **solid glowing white rectangles**, right behind a car with a dim room | P1, 590-960 x 220-262 beside 0-520 x 180-245 | "Half the train is a string of light boxes; the change runs along the train while it passes" | `Body_LOD1` slot `WindowBand`, emission (0.85, 0.86, 0.8); no doors' windows in LOD1 (`side_wall`, `lod`) |
| 2 | Town car = flat boxes without a single picture: no door joint, frame, seam, number, display, dirt | P1, 0-520 x 170-330 | "A block-out. A shoe box with stripes" | `side_wall`: one quad per pier; `TrMake` has no textures |
| 3 | One sees **through** the car: leaves have no inside, door jambs and window jambs are missing, 20 mm open slit between the leaves | P1: lit house and sky behind the train at 167-213 x 208-222 and 230-275 x 213-240; **white slits of light down to the floor at the door joints** at 5-22, 353-370, 498-527 x 233-278 | "The far side of the train is not there" | `side_wall`: door quads single-sided, only `Z_DOOR1` closed; reveal loop makes sill and head only |
| 4 | Two trains that are not the same train: other height (3.72 / 4.05), other bands (blue high + green low / both double), other front, other roof | P1 against P5 | "I got off one train and saw another one leave" | `trains_build.py` against `CarriageBuilder` |
| 5 | Platform car: skin is one drawn picture at 179 px/m, mirrored every 4.82 m; no edge at window, door, drip rail; from 0.5 m nothing but blur | P4, 0-960 x 0-540; P5, 0-520 x 80-330 | "Grey cardboard. The rubber is a painted line" | `SideUV`, `station_art.py outside()` 432 px for 2.41 m |
| 6 | Front: windscreen, wipers, desk and seat are **painted on**, no glass, no depth, no reflection; lamps are two white discs without housing; no coupler to be seen, below it a black hole | P3, 450-625 x 205-310, 455-610 x 318-340, 455-620 x 360-410 | "A sticker of a cab" | `CabFront` patch 13 x 11 points with picture `cab_front` (136 px/m); town: lamps = discs of 10 and 12 sides |
| 7 | Barrier machine is a striped box 38 x 38 x 120 cm with a black lid, the arm a 9 cm square bar without joint, sag, holder or reflectors; it leaves **1.1 m of the 5 m road open** [C] | P2, 520-540 x 386-441 and 406-524 x 398-422 | "A placeholder. A pedestrian walks round it" | `crossing_parts`, `streets_kit.crossing_barrier(5.0)`; post at 3.6 m from the road's middle |
| 8 | Crossbuck and mast read as **plain ochre and black**: bands are 44 mm wide [C] and drown at 8 m | P2, 276-351 x 172-259 and mast 278-309 x 300-530; P7, the raised arm at 613-650 x 117-347 is a fine hatch | "The most famous sign of Japan has no stripes" | `Streets_StripeYB`: 4 bands in 0.5 m |
| 9 | Lamp set: one black plate with two flat 12-sided discs; no hood depth, no lens, no cables, box "bell" on top | P2, 278-343 x 266-293 | "Traffic light from 2004" | `crossing_lights()`, 190 triangles |
| 10 | Rail is a **solid bar** 70 mm wide from sleeper to head, brown all over: no web, no foot, no clip, no plate, no joint, no bright head | P2, 0-230 x 440-540 | "Lego track" | `build_railway`: two boxes; sleepers 12 triangles each |
| 11 | In the road the rails are four pencil lines, dark instead of bright; the flange groove is **17 mm** (real 65 to 75), the deck has no panels | P2, 60-445 x 417-471 (checked by projecting the four rails into the picture) | "No wheel fits in there" | deck strips start 50 mm from the rail **centre**; `IW_Rail_Head` metallic 0.9 without picture |
| 12 | Gauge 1,002 mm instead of 1,067 between the heads [C] (`StationBuilder` has it right) | plan view | measured | `rs = +-gauge/2` is the rail's centre |
| 13 | Ballast is a cell pattern (crazy paving): no gaps, no shadow, no rust, one tone for 680 m | P2, 0-230 x 470-540; texture `Streets_Ballast` | "Floor tiles" | drawn Voronoi picture |
| 14 | Overhead line: a bare 4 cm rod hangs from the steel beam down to the live wire (5 cm short of it), **no insulator anywhere**, no dropper, no zigzag, sag 0.9 m (should be 0.54), mast and beam plain boxes | P7, 640-790 x 27-330, rod at 717 x 100-185; P8, 255-465 x 14-235, rods at 307 and 393 | "It would blow up when switched on. Football goals" | `build_railway`, catenary part |
| 15 | Station trains draw power with the **pantograph folded down**, 0.8 m under the wire; the wire is at 5.10 there and 4.85 over the rail in the town | roof seen from stairs and island | "It runs on faith" | `BodyMesh` pantograph; `ContactWireY` 5.1 against 5.15 - 0.30 |
| 16 | Destination display in the town is a lit orange bar **without letters**; no side displays, no numbers | code; front never photographed | "What does it say?" | `Dest` slot, no picture |
| 17 | Under the floor: three dark blocks and a plate; no air, tank, pipe; bogie = 2 bars, wheels 18-sided (12 at the platform) | P1, 0-520 x 285-317 (black band); P3 below the front | "The train slides on a black shelf" | `underfloor`, `bogie`, `eq[,]` boxes |
| 18 | Roof bare in the town; one box and two lids at the platform; no gap detail between cars, no fall guards | P3, 460-640 x 178-200 | "From the stairs I see the top of a shoe box" | `roof`, `BodyMesh` |
| 19 | Nothing beside the track but masts: no cabinet, button, signal, trough, drain, board; in the stations beacons are clean white bricks | P2; P3, 205-255 x 425-445 and 435-485 x 485-520 | "Who switches these lamps?" | not built; `TrackSide` "SteelWhite" |
| 20 | Close to the original in the wrong way: number **61203** follows the operator's own scheme and the blue + bright green are its colours | `CarArt.png`, front | rule: invented livery | `station_art.py outside()`, `CellDefs` |

## 5. Build list, in order of gain

**From nothing**: the car's outside (town and platform), the pantograph, the bogie, barrier, lamp set, arrows, sleepers, rails, ballast picture, masts and wires. **Keep**: system, names, platform interior, `T_Track` as far-distance picture, station rail profile idea.

1. **One car outside for both worlds.** Modelled once in `trains_build.py`, sizes of `RailLayout` (2.80 wide, 4.05 high, eave 3.60, sheet lower edge 1.00, door 1.30 x 1.85, floor 1.15). The town FBX takes it as `Body_LOD0/1/2`; `CarriageBuilder` takes the same shell in place of `BodyMesh` and `CabFront` and keeps leaves, interior, lamps, colliders, beams.

| Part | LOD0 (to 25 m) | LOD1 (to 70 m) | LOD2 (to 250 m) | Geometry | Picture |
|---|---|---|---|---|---|
| Mid car, shell + roof + under-floor + gap | 12,000 | 3,500 | 700 | openings with 30 mm depth, window and door radii (8 segments), rubber 12 mm, drip rail, leaf joint, sill, handles, all boxes and tanks, AC with fans, vents, ribs, bellows (9 folds), fall guards, jumpers | seams, screws, dimples, foil edge, stencils, vents' slats |
| Cab front on top of it | +6,000 | +1,500 | +250 | curved mask, 3 panes in real joints with a **cab room behind real glass** (desk, seat, rear wall, blind), wipers, lamp pots with reflector and cover, grab rails, coupler, hoses, skirt 8 mm with cut-outs | instruments, number, lens pattern |
| Bogie / wheelset (each) | 2,500 / 700 | 600 / 160 | merged in body, 60 | frame with dip, air spring, axle box, springs, brake, motor side; wheel 32 sides with flange and dish | bolts, paint dots, dust |
| Pantograph, raised | 2,500 | 500 | 60 | lower and upper arm, rods, springs, head with 2 strips and horns, insulators with sheds | cable braid |
| Interior seen from the town | 1,800 (straps as strips: today 2,436 for straps alone) | room as one picture box, **same brightness as LOD0** within 10 % | window band with a picture of seats, straps, doors, not one colour | back side of leaves and jambs closed | |

   Edges: visible edges of the skin 3 to 5 mm radius, openings 40 to 100, equipment boxes 4 to 8, weighted normals; bodies' long faces cut at least every 1.2 m and bent by up to 2 mm so the reflected horizon is not a ruler line.
   Draw calls: 1 opaque + 1 glass + 1 lamps + 1 interior + bogies (instanced): **at most 6 per car after instancing**, 36 per train (today 148). Passing train at most 95,000 triangles (3 cars in LOD0, 3 in LOD1; today 30,800).
   Pictures: one set `Train_Ext` 4096 x 2048 colour (DXT1, 5.3 MB) + normal and smoothness/metal/AO at 2048 x 1024 (2 x 2.7 MB): side module of 4.82 m, front and doors at **512 px/m**, roof and under-floor 256; second UV with a **dirt strip for the whole car** (1024 x 256, 3 variants) so no streak comes back; hairline detail normal at 2,000 px/m.
   Smoothness: bare metal 0.45 to 0.65 with brush bands, foil 0.55 to 0.7, glass 0.95, dust 0.1 to 0.2, roof 0.15. Metallic at least 0.8 outdoors **if** the reflection probes carry the sky, else as the station does (0.35).
   Variants: 2 fronts (A flat with raked screen, B with a break line), 3 dirt states, 6 car numbers in an own scheme, 4 destination pictures (allowed places only), one car with a newer foil piece, one dented skirt.
2. **Crossing set.** Barrier: machine 2,500 / 600 / 80, arm 900 / 200 / 24, **6.2 m long** so that it closes the lane, hinge at 0.80 to 0.95 m, bands 400 mm, folding joint, 5 reflectors + 2 lamps, sag 40 mm at the tip (`Arm_Tip` stays at hinge height). Lamp mast: 6,000 / 1,400 / 160: 4 lamp units after [S3] with 32-sided lenses, hood 180 mm deep, LED dot
   normal, own cable loops; indicator 680 x 424 x 196 with arrows of dots; crossbuck boards 1,250 x 200 x 2 mm folded edge, bands 200 mm; speakers; flange, 4 bolts, foot. Bands on mast 250 mm. Extras (1,500 / 300 / 40 each): relay cabinet, button box with board, detector post pair, guide fence 6 m, floodlight. One 2048 x 1024 set, 512 px/m, printed text 1,000 px/m
   (at most 4 MB). Rust: at the flange, under brackets, on the machine's door edge; bleached yellow on the south side; stickers' remains, one bent corner of the crossbuck.
3. **Track within 45 m of the crossing and in both stations**, one kit: rail as a true 50N section (18 points, right gauge), sleeper 60 triangles with tapered sides and lower middle, 4 clips + 2 plates of 40 triangles each as instances **within 15 m** (in the picture beyond), joint bars and bond every 25 m on one track (welded on the other); beyond 45 m: rail section 8 points, sleeper 12. Deck:
   panels 1.2 x 0.6 m with 15 mm joints, **70 mm groove 60 mm deep**, steel edge, rail head bright 0.75 smooth, 25 to 35 mm wide running band, brown sides. Ballast: 2 x 2 m tile **rendered from about 4,000 heaped stones** (2048, 1,024 px/m, colour + normal + AO), 3 tones by vertex colour (rust at rails, grey shoulder, oil), 500 loose stones as geometry at
   deck edge and shoulder (LOD out at 15 m). Budget +45,000 triangles near, 5 MB. Bed heights stay inside -0.1 to 0.32.
4. **Overhead line, 680 m + stations.** 14 portals: tapered concrete masts (16 sides) or H-steel on blocks, pipe or lattice beam as geometry for the 6 nearest, 1,800 / 400 / 60 each; per track insulator (8 sheds), hanger, steady arm; contact wire 5.10 over the rail **everywhere** (change with the pantograph), zigzag 200 mm, messenger sag 0.54, dropper every 5 m; feeder on
   insulators. Wires never thinner than one pixel: width by distance with fading alpha, shared with family `poles`.
5. **Beside the track**: 2 block signals (3 lamps, hood, ladder; dark red / amber as emissive), trough with broken lids, cross drain with grating at the crossing, ATS plates (dirty yellow), distance and speed boards, cable drums' leftovers, sleeper stack behind the fence. 300 to 1,500 triangles each, on the crossing's texture set.
6. **Light that belongs to it**: a day and night look for lit windows (interior 25 to 45 % under the lamp's own white), red crossing flash visible on arm, mast and deck at night (emissive + the present one light), door lamps red in the station.

**The lead must decide.** (a) *Livery*: the real one is blue front and upper sides with bright green beside the doors [S1]; ours has the same two colours in bands. My advice: keep one blue (signs and columns of the stations use it), drop the green for a thin warm grey or cream line, an own number scheme instead of 61203.
(b) *Owner*: outside of the platform car and the track in the stations belong here, interior and furniture to `rail`: say so in PLAN.md, or two builders cut the same car. (c) *Code*: `IwWorldBuilder.Trains.cs`, `IwTrainCar` and `CarriageBuilder.*` have to change for textures, LOD steps and the shared shell. (d) *Arm length* 5.0 -> 6.2 m
(layout prop `length` and collider stay, only the moving arm grows). (e) Town car height 3.72 -> 4.05 (collider follows `Trains.json`).

New texture memory of the family: at most 20 MB (trains 11, track 5, crossing 4), minus the flat ones that go. Asks to the lead: code for textures in `TR_*.mat` and a fourth LOD step (0.70 / 0.25 / 0.07 / 0.01) in `IwWorldBuilder.Trains.cs`; LODGroup for platform cars; after the build render the 44 pictures of the view from the train again (they show crossing and masts).

## 6. Sceptic's checklist

Day, evening, night; each at 0.5 / 1.5 / 5 / 25 m where it applies. "No" to any = fault.
1. 0.5 m, platform: can you see depth at window, door joint and drip rail, with a highlight on each edge?
2. 0.5 m: can you read the door warning and the car number without a blurred letter?
3. 1.5 m: does the metal show a bent, streaky reflection of platform lamps or horizon, not one grey?
4. 1.5 m: are foil bands a separate layer (edge, joint, different gloss)?
5. 5 m: count streaks and stains on one car: is none of them repeated or mirrored?
6. 5 m, front: is there a room behind the windscreen that moves against the frame when you step aside?
7. 5 m, night: do head lamps look like lamps in a housing when lit and when dark?
8. 5 m: can you see daylight between the boxes under the floor, and an air spring in the bogie?
9. 5 m: do you see bellows, coupler, cables and fall guards between two cars?
10. 25 m: is the roof line broken by AC, vents, aerial and pantograph?
11. 25 to 100 m, evening: is there **no** place along the train where the brightness of the windows jumps?
12. Any distance: is every far window or door closed or glazed, nothing missing when you look through?
13. Is the train at the platform the same type, height, livery and front as the one in the street?
14. Does the pantograph touch the wire, in the town and in both stations?
15. Is the destination readable at 15 m, with a place that exists in this world?
16. 25 m, crossing: can you count the black bands on crossbuck, mast and arm?
17. 1.5 m, crossing: does the machine have a door, shaft, crank, weight, base; does the arm have holder, joint, reflectors?
18. Down: does the arm close the whole lane at 0.8 to 0.95 m? Up: is it clear of wires and lamp mast?
19. 1.5 m: does each lamp have a hood deeper than 150 mm, a lens with structure, and a cable?
20. Does the arrow consist of dots, and does it point the way the train really runs?
21. 1.5 m, deck: could a 30 mm flange run through the groove; are the heads the brightest line of the road by day?
22. 1.5 m, track: do you see web, foot, clip, plate on every sleeper within 15 m?
23. 1.5 m, ballast: single stones with shadows between them, rust beside the rails, no tile seen in 40 m?
24. Follow one live wire with the eye: is there an insulator between it and every steel part?
25. Do the wires zigzag, with droppers, and stay unbroken lines (no dotted steps) at 1080p in the raw picture?
26. Is there a cabinet, a button and a cable that explain how the crossing works?
27. Is every word invented or allowed: no operator, maker, telephone number, real car number?
28. Does dirt have a cause everywhere (brake dust low, runs under corners, carbon on the roof)?

Limits: width 2,800 +-10, height 4,050 +-30, floor 1,130 +-25; gauge 1,067 +-2 between heads; groove 65 to 75; contact wire equal in all scenes +-10 mm; texel density 512 px/m +-15 % on side, front and crossing, print 1,000; no visible edge under 2 mm radius within 2 m; at most 6 draw calls per car, 6 cars at most 95,000 triangles in LOD0/1 mix;
window brightness LOD0 against LOD1 within 10 %; family at most 20 MB; fixed views at most +2 % each; `IwTrainTests`, `RailTests`, `winding.py` pass; every name of section 1 present.
