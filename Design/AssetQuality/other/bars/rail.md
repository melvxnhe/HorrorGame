# Bar: `rail` (station furniture and signs of 岩槻 and 東岩槻, inside of the train)

Written 2026-12-25 from the code, the mesh and texture files and 15 pictures of `Captures/rail/`. Nothing was built. Walls, roofs, windows and doors of the station buildings belong to the buildings thread; the drinks
machines are kits of family `vend` that stand here, the train from outside is family `train`.
Marks: **[n]** = source in the list at the end of section 2. **k** = general knowledge, not looked up: check it on a photograph or data sheet before modelling. **est.** = my estimate.
Limit of this research: the shared WebFetch budget ran out, so the pages of section 3 were found but not read; what makes those works strong is written from general knowledge (k). The builder must look at them.

## 1. What exists

Everything except the drinks machines is made in C# (`MB` boxes in `StationBuilder*.cs`, `MeshKit` in `CarriageBuilder.Mesh.cs`). Triangles were counted from the mesh files. No kit FBX of our own, no LODs, no baked AO map.
Screen time is a guess of the share of a rail visit in which the thing is large in the picture. "Near" = the closest the eye gets.

| Asset | Made in | Triangles | Materials / picture | Placed (岩槻 / 東岩槻) | Near | Time |
|---|---|---|---|---|---|---|
| Ticket gate cabinet 0.32 x 1.0 x 1.8 m | `Detail.cs` GateCabinet, `Deck.cs` BuildGates | ~145 | 6 flat colours, 2 art quads (600 px/m) | 8 / 6 | 0.3 m | 6 % |
| Gate doors (4 paddles a lane) | `Deck.cs` | 12 | 1 flat pink | 28 / 20 | 0.3 m | 3 % |
| Ticket machine, fare adjustment | `Deck.cs` MachineBody, `Detail.cs` MachineFront | ~276 | 4, page 600 px/m, money panel 252 px/m | 3+1 / 2+1 | 0.5 m | 6 % |
| Platform bench (4 seats) | `Detail.cs` BenchHalf | ~250 | 2 flat colours | 9 halves / 8 halves | 0.4 m, sat on | 6 % |
| Name board, track signs, exit signs | `Track.cs` NameBoard, HangingSign | 30-60 | PNG 768x256, 512x160 | 8 + ~10 / 4 + ~8 | 1 m / 1.5 m | 6 % |
| Departure boards (case) | `Track.cs` BoardHousing | ~40 | flat + TMP text | 6 / 6 | 2 m | 4 % |
| Posters, maps, timetables, cases | `Furniture.cs` Frame, StandingCase | ~20 each | StationArt 2048², 320-400 px/m | ~16 / ~6 | 0.4 m | 5 % |
| Kiosk (closed) | `Furniture.cs` Kiosk | 30-40 | one picture, **171 px/m** | 2 / 0 | 0.5 m | 2 % |
| Bins, extinguisher, leaflet rack, umbrella stand | `Furniture.cs` | 10 / 10 / ~20 / ~60 | box + picture 213-320 px/m | 3, 3, 1, 1 / 2, 1, 1, 0 | 0.4 m | 2 % |
| Clock | `Furniture.cs` HangingClock | ~100 | dial 427 px/m, hands are live | 3 / 1 | 2 m | 2 % |
| Stairs, handrails | `Deck.cs` Flight, StairSet | 386-862 a stair | steel, floor stone | 4 stairs / 4 stairs | 0.3 m | 6 % |
| Escalators (stand still) | `Deck.cs` BuildStairs, `Higashi.Deck.cs` HBuildStairs, HStreetStairs | under 100 each | 3 flat | 1 / 3 | 0.5 m | 3 % |
| Lift doors | `Higashi.Deck.cs` | **16** in all | 4 flat boxes, front faces only | 0 / 1 + 2 towers + 2F box | 0.5 m | 1 % |
| Platform edge, tactile strips and pads | `Detail.cs` EdgeStrips, `Deck.cs` TactilePad | 2 a strip | T_Edge 512 (has normal), tactile 128² per 0.3 m, **no normal** | all platforms, hall, stairs | 1.5 m | 8 % |
| Emergency stop post, booth window, bell | `Higashi.Platform.cs`, `Deck.cs` | ~20 | flat | 0 / 3; 1 / 1 | 0.5 m | 1 % |
| **Car inside, ride** (Interior_C0) | `CarriageBuilder.Mesh.cs` InteriorMesh | 5,714 | atlas 2048x1024, 160-256 px/m, **no normal map** | 1 car | 0.3 m, minutes | 25 % |
| Straps, ride | StrapMesh | 180 each, 9,720 | flat cells of the atlas | 54 | 0.3 m | 8 % |
| Door leaves inside | LeafMesh | 66 | leaf 256 px/m | 16 | 0.3 m | 4 % |
| LCD over the doors | LcdMesh | 2 | 826 px/m, live text | 8 | 1 m | 2 % |
| Cars at the platform, inside | `Interior_*_Moving` | 3,070-3,436 | same atlas | up to 12 | 1.5 m through windows | 3 % |

The whole ride car inside is about 16.6 k triangles; a view of the station with two trains is 76-167 k triangles and 310-695 draws (`Design/FullReview/graphics/r2/P8_result.md`). A town view has 1.85 M. **There is a lot of
room for triangles here and none for draws.** The rail scenes exist only for evening and night (R-6): there is no day picture from the engine; day is judged in the studio.

## 2. How the real thing is built

### 2.1 Ticket gate [1][2][3][4]
- One body is **1,600-1,700 long, 175-180 wide**, 1,000 mm to the top of the sensor bar, 870 to the working top. Lane 550-600, wide lane 900. One drawing shows two bodies side by side (180 + 180) between two lanes. The
  game's cabinet is one block of 320, so it must read as **two bodies with a seam**, never as one brick.
- Parts: recessed dark plinth 50 high; brushed stainless shell (#4 grain along the length); moulded blue-grey ends that narrow downward (funnel throat) with a large quarter-round (R 150-200 in side view); raised one-sided sensor bar
  with smoked cover; working top with IC pad (sloped about 15-25 degrees k, ring lit), ticket slot with a coloured throat, small colour display; LED arrow / no-entry panel on the end face; doors at both ends of the lane, about 280 x 260,
  soft-edged, on a **vertical hinge inside the body**, they swing out of a slot; service doors with flush locks and 1.5 mm gaps; number plate, speaker holes, floor cover plate for cables, four bolts at the plinth k.
- Ages: 5 years: fine scratches along bag height (300-700) and a dull halo round the pad; 20 years: dents at the entry corner, dark dirt line at the plinth, polish scratches of the cleaner in circles, sticker glue; 40 years: it would
  have been replaced. Stickers: IC-only, "touch here", lane number, tape over the slot of an IC-only lane.

### 2.2 Ticket machine and fare adjustment machine [5][6]
- Small types are 500 wide x 1,600-1,750 high x 375-400 deep; the wide touch type about 700-950 k. The front is **flush in the wall**, the wall trim runs round it with a 5-10 mm shadow gap k; behind it is a staff room.
- Front from the top: header sign box (lit, separate), fare chart above, call button and speaker, sloped touch screen about 15-17 inch k set 15-25 mm deep behind a bezel, coin slot with a funnel and return lever, note slot with
  lit throat and moulded lips, IC card tray, ticket / change tray as a **bowl 60-90 mm deep** with a clear flap, braille labels, number keys for blind users, key lock, hinge line of the whole front, kick plate 100-150, stick rest.
- Ages: white powder coat yellows; the coin area is polished to bare metal; greasy touch oval on the screen; scuffs of shoes and prams to 300 mm; many layered paper notices with yellowed tape: that is the station's voice.

### 2.3 Benches [7]
- Four FRP or PP shells in a row: 1,765 x 515 x 740, seat height 405, 9 mm steel plate legs, powder coated [7]. Shell 4-6 thick k, rolled lip R 8-12, drain hole Ø 10-15 in the seat, 4 bolts with washers under it, a square or round beam,
  foot plates with M10-M12 anchors and rust rings. New ones have arm rests between seats k. Ages: blue bleaches to chalky pale on the back edge and shoulders, stays dark in the bowl; matt with polished seat; cigarette burns; gum below.

### 2.4 Signs, boards, clock
- Name board: lit case 60-120 deep k, aluminium frame with mitred corners and 4-6 screws, acrylic face with a slightly brighter centre and darker rim, posts Ø 60-76 round or 50 x 100 with base plates, visible conduit. Hanging signs hang on **two pipes
  Ø 21-34 with a ceiling flange**, a safety wire and a cable k. Dead insects in the lower edge of a lit case, water streaks below the screws, one tube weaker than the other.
- LED departure board: steel case with a hood, louvres at the side, front of smoked polycarbonate 3-5 mm in a gasket, LED dots pitch 4-6 mm k visible at 1.5 m. Clock: Ø 400-600, dished case 60-90 deep, domed or flat glass, printed minute track.

### 2.5 Kiosk, bins, extinguisher, small things (k)
- Rolling shutter: slats of 60-75 mm pitch and 10-12 mm relief, bottom bar with two locks and a handle slot, guide rails 40-60 wide, box above. Closed kiosk: striped awning edge or fascia, taped notices, a stacked crate, an empty magazine rack turned to the wall.
- Bins: 3 round or slotted openings with worn lips, one body of 1.0-1.2 mm steel, clear windows since the security rules, door with a triangular key, adjustable feet, drip stains under the can opening.
- Extinguisher type 10: Ø about 130, 480-550 high, black hose and horn, yellow pin, white label, in a red box with a window or on a stand with a floor plate and a red "消火器" sign at 1.5-1.8 m.

### 2.6 Handrails, stairs, escalator, lift
- Handrail (barrier-free guideline, k): **two rails**, about 850 and 650 above the nosing, Ø 32-40, 40-50 free from the wall, brackets every 900-1,200, ends bent to the wall or down, braille plate at the start, horizontal run of 300-450 at the top and bottom.
- Steps 300-350 x 150-160; nosing = separate ribbed strip 40-50 wide, contrast colour, proud 1-3 mm; side gutter with dirt; polished middle, dusty edge.
- Escalator (k): 30 degrees; steps 400 deep x 200 high, 604 or 1,004 wide; cleats every 8-9 mm, 10-12 deep; yellow comb plate with teeth; yellow lines on three step edges; skirt with a brush row; glass or steel balustrade with a decking of brushed steel; handrail 70-80 wide, D-shaped,
  with newel end R about 300-350 and an inlet box with a brush; at each end a floor plate with a cleat pattern, emergency button under a cover, and signs on the newel.
- Lift (k): opening 900-1,000 x 2,100; two leaves with a 5-6 gap, stainless with a hairline or embossed pattern, window in the leaf or tower of glass on platforms; jamb 40-60 deep, sill with two 8-10 grooves; hall lantern; call panel at 1,000-1,100 plus a low one, lit buttons Ø 30-35 with braille.

### 2.7 Platform edge and tactile paving [8][9]
- JIS T 9251 block 300 x 300. Dots: **25** (5 x 5), top Ø 12, base Ø 22, pitch 55-60, **height 5** (+1/0). Bars: 4, top 17 wide, base 27, pitch 75, height 5, length at least 270. Joint between blocks at most 30 [8].
- Warning strip 800-1,000 from the edge with an inner line on the platform side; it is not led round pillars [9]. Edge: precast coping 300-450 with a rough strip, white line, joints every 1-2 m, moss and iron dust on the track side.
- Ages: yellow wears off the dots first (concrete or grey resin shows as **rings**), dirt in the grid between the dots, single tiles replaced in a fresher yellow, cracked corners, edges lifted 1-2 mm.

### 2.8 Inside of the car [10][11][12][13][14]
- Class of 2013 (invented livery in the game): seat pitch 460, floor 1,125 above the rail, body 2,800 wide, LED light that dims, LCD over the doors, glass gangway doors with a printed flower [11]. Newer: 17.5 inch double LCD, two-stage door handrail, patterned end walls [12].
- Straps: lower edge 1,600-1,650, low ones 1,550-1,600 [10]. Belt of PVC-coated fabric or nylon; ring types are sold as 115 and 140 (round), triangle and pentagon; **sheath** oval or square 80-122 long over the belt; mounting base with a clamp round the bar; colours white, grey, orange [13][14].
  A ring is a solid moulded tube Ø 18-22 thick in the hand part k with a fine mould seam.
- Poles about Ø 30, Ø 25 beside doors [10]; stainless, or yellow / orange coat at priority seats; **flange with cover ring** at floor and ceiling, cast T-joint at the strap bar. Rack: 1,680-1,730 high [10], bent pipes or honeycomb mesh, brackets with 2 screws, glass front edge on newer cars.
- Long seat: cushion and back are two bodies with a 10-20 gap; cushion front R 40-60, back leans 8-12 degrees, top edge R 25-35; seam piping between places or scooped seats; moquette with a pile (rim light), darker front edge, lighter worn centre; pressed steel or slotted heater cover below with a warm glow in winter only.
- Partition: tempered glass or a moulded panel 30-40 thick with R 60-100 corners, pipe through it. Door leaf: stainless hairline or decorated panel, glass with R 40-60 corners in a black gasket, **recessed grip**, yellow vertical band, finger warning sticker, bottom threshold plate with dots, guide rail.
- Ceiling: panels with 3-5 joints, a **line-flow outlet** 30-40 wide along the car, cross-flow fan slots, LED covers with end caps, return-air grille, roof hatches, ad holders of sprung wire. Walls: melamine panels with aluminium cover strips each 600-1,300, screws with caps. Floor: PVC sheet with flecks, welded seams, cove at the wall, step-edge band 50 [10].
- Also: emergency call box (hinged cover, handset or button, lit ring), extinguisher under a flap, car number plate, wheelchair bay (1,300 x 750, rails 800-850) [10], roller blinds in side guides, window latch, cab wall with a dark window and door handle.
- Ages: 5 years: polished floor lane in the middle, scuffs at the doors. 12 years: scratched stainless around the grips, dull rack pipes, yellowed blinds, hair and dust at the heater, rubbed-off yellow on the grip zone of poles, a ring of cleaned grease on the glass at head height behind the seats.

Sources: [1] gate drawing 1,600 x 175 https://www.signal.co.jp/wordpress/wp-content/themes/signal_2021/images/products/afc/pdf/10_Gx-7.pdf · [2] gate drawing 1,700 x 180, pairs https://compe.japandesign.ne.jp/metro2014/images/7.pdf · [3] https://www.signal.co.jp/products/afc/afc01/ ·
[4] https://ja.wikipedia.org/wiki/自動改札機 · [5] https://www.tacy.co.jp/products/kotsu/vender/ulcv/ulcv5000/ · [6] https://www.tacy.co.jp/products/kotsu/vender/ulcv/ulcv7100/ · [7] https://pr.mono.ipros.com/webshiro/product/detail/2001617568/ · [8] https://www.city.kobe.lg.jp/documents/13647/06_01_03.pdf ·
[9] https://www.mlit.go.jp/common/001197541.pdf · [10] https://www.mlit.go.jp/sogoseisaku/barrierfree/content/001734107.pdf · [11] https://en.wikipedia.org/wiki/Tobu_60000_series · [12] https://www.tetsudo.com/report/487/ · [13] https://ja.wikid.org/つり革 · [14] https://mikami-kakouzai.co.jp/products/product_tsurite.php

## 3. The strongest examples

1. **Etchū-Daimon station, Lorenzo Drago (UE5, 2022)**, the work people mistook for video: https://www.unrealengine.com/en-US/tech-blog/environment-artist-explains-how-he-created-near-photo-realistic-train-station-using-ue5 , https://80.lv/articles/photorealistic-japanese-train-station-set-up-in-unreal-engine-5 .
   Strong (k): exact proportions of ordinary things, every surface with its own smoothness, wear only where people walk and touch, nothing decorative. That is the level to beat for handrails, floor, tactile paving and signs.
2. **The Exit 8 / Platform 8 (Kotake Create)** https://en.wikipedia.org/wiki/The_Exit_8 : one corridor, one car. Strong (k): tiles, posters, tactile strip and door frames survive a player who *searches* them for faults at 0.5 m; poster prints look like real print; the car has fittings everywhere a real one has.
   Our player does the same in a horror game, so this is the minimum, not the ceiling.
3. **Metro car interior course, UE5** https://www.artstation.com/a/8095246 and **Yoyogi platform by Sonagraf** https://digitalproduction.com/2026/08/07/workshop-building-real-time-location/ : the usual professional way (k): trims with baked bevels, screws and seams on every panel, gloss broken up by touch.
4. From knowledge: *Alan Wake 2* subway (steel with streaks that only the light shows), *Metro Exodus* (cars where each handle is worn in the right place), *Ghostwire: Tokyo* and *Stray* (sign density, layered notices).

What they share and we lack: true silhouettes, a bevel or gasket at every joint, **smoothness as the main carrier of detail**, small fittings (flange, screw, clamp, cable), prints with real layout density, and one trace of a person per square metre at most.

## 4. Today against the bar (worst first)

Paths under `Captures/rail/`; `E/` = `Iwatsuki_Station_Evening/views/Iwatsuki_Station_Evening_*`, `N/` = `Iwatsuki_Station_Night/near/Iwatsuki_Station_Night_*`, `T/` = `Train_Interior_*/*`, `H/` = `Higashi_Station_Evening/views/*`.

1. **Gates are bricks.** `N/n_gate`, `E/passage_gates`, `H/gates_free_side`. "A grey bar with a black lid; the display lies on it like a phone somebody forgot; the arrow is printed on a blank wall; pink planks slide sideways out of solid steel." No ends, throat, slot, seam, lock plate, sensor bar.
   From `Detail.cs` GateCabinet (RBox 28 mm, one strip), `Deck.cs` BuildGates (loose housings, 12 mm pads), `TicketGate.ApplyFlaps` (translates the paddles).
2. **The car has no normal map and one gloss everywhere.** `T/aisle`, `T/bench`, `T/end_wall`. "Dollhouse: blank slabs in one dull grey." Partition, walls and ceiling have no joint, screw, strip or slot; the cab wall is 192 px over 2.6 m (74 px/m). From `CarriageBuilder.Mesh.cs` InteriorMesh, `station_art.py` CarArt
   (160-256 px/m, mask at half size), materials `Car_Interior_*`.
3. **Escalator without steps, lift as four flat rectangles.** 岩槻 east exit, 東岩槻 island and both exits (`BuildStairs`, `HBuildStairs`, `HStreetStairs`: one tilted box, 2 panes, 2 square beams; `Hi_Elevator` = 16 triangles; judged from code and mesh, no picture opened). "A steel slide with a glass wall." Nothing can hide this at 0.5 m.
4. **Machine fronts are pictures of machine fronts.** `N/n_machine`, `E/ticket_machines`. Coin slot, note slot, tray and keys are painted, so nothing moves against each other when one leans to the side; three equal boxes stand *before* the wall. `Deck.cs` MachineBody, `Detail.cs` MachineFront.
5. **Seats: folded cardboard with cloth wallpaper.** `T/n_seat`. 8 x 3 facets a place, a back that ends as a knife edge, no gap between cushion and back, no piping, no pile; heater a dark band. `SeatMould`, art "seat".
6. **Poles, bars and straps have no fittings.** `T/n_seat`, `T/door_lcd`, `T/aisle`. The pole goes into the floor like a stick into butter; the ring is a visible 14-gon of 6 sides; no sheath, no clamp; belt a flat strap. In a moving car **no strap sways** although each is its own renderer. `k.Cyl` with 8 sides, StrapMesh.
7. **Tactile paving is paint.** `E/passage_gates`, `N/n_edge`, `H/gates_free_side`. At a flat angle the dots do not break the light. 128 px per tile, no normal map, one strip = 2 triangles, no tile ever replaced. `TactilePad`, `EdgeStrips`, `Signs/tactile*.png`.
8. **Kiosk, bins, leaflet rack, extinguisher: a box with a photo-like drawing.** `N/n_kiosk` (171 px/m, blurred at 1.5 m), `E/passage_gates` (extinguisher is a flat red tile). `Furniture.cs` Kiosk, Bins, LeafletRack, Extinguisher.
9. **Handrails are square beams.** `E/paid_concourse` and all stairs: 40 x 40 mm bar at one height, the wall rails float without a bracket, the centre rail stands on 40 mm square posts, ends cut off. `Deck.cs` StairSet.
10. **Benches.** `N/n_bench`: blue sheets with visible facets on two box legs 50 x 70; no shell thickness, lip, bolt, foot plate, bleaching. `BenchHalf`.
11. **Name boards and hanging signs are glowing cards.** `E/island_train`: white slab on two black square posts, light even to the rim, no frame corner, screw, pipe flange, cable. `NameBoard`, `HNameBoard`, `HangingSign`.
12. **Prints look like icons, not like print.** Adverts and posters in `T/aisle`, `T/bench`, `E/passage_gates`: three shapes, one type family, no small print, no photo-like picture, no paper edge, all the same age. `station_art.py`.
13. **Door leaves inside: a flat steel sheet.** `T/door_lcd`, `T/bench`: no recessed grip, square window corners, no gasket depth, no threshold plate. LeafMesh.
14. **Header over the doors and LCD.** `T/door_lcd`: a plain white box with a lit picture; no hatch line, lock, bezel, speaker, line map strip. Interior header boxes.
15. **SOS box, priority notices, grilles, LED strips, rack mesh are printed.** `T/bench`: no depth on things one stands 0.4 m from. Adverts hang as sheets without thickness or curl.
16. **Windows of the car** have no frame profile, blind, guide or latch (`T/bench`); `Pane` in a hole with a dark rim.
17. **Steps**: nosing is a 5 cm dark quad 2.5 mm up, treads evenly clean, no gutter dirt (`Deck.cs` Flight).
18. **Everything is of the same age and clean.** All pictures: no halo at grips, no lane on the floor, no glue, no dents. The one good note (the taped "故障中" of `N/n_machine`) shows how much a trace of people does.

Good, keep: the hall floor and its gloss, platform coping (`T_Edge`), the live boards and clocks, the closed-machine story, the numbers of the layout, sign texts, light.

## 5. Build list (in order of gain)

Rules for all: texture density at the eye's nearest point: hand zone (gate top, machine front, strap, grip, tray) **1,024 px/m**, bodies **512**, above 2.2 m or under 0.3 m 256, prints that are read 800-1,000. Maps: colour, tangent normal (baked from high-poly), one mask (metal, AO, smoothness), emission only where lit. BC-compressed.
Bevels are real geometry with weighted normals where the edge is nearer than 1 m, baked below 3 mm. **Rebuild from nothing: 1-10, 12, 13.** Only surfaces: 11, 14.

| # | Piece (kit id) | LOD0 / 1 / 2 triangles | Bevel | Variants | Geometry | Picture |
|---|---|---|---|---|---|---|
| 1 | `Rail_Gate_Body` (two half bodies with seam; end body single) + `Rail_Gate_Door` | 6,500 / 1,800 / 350; door 400 / 80 / 12 | shell R 8, ends R 150, doors R 40 | middle, end left, end right, wide lane, IC-only (slot taped) | throat, sensor bar, slot, pad ring, display well, LED window, locks, plinth, door slot | grain, scratches, stickers, LED dots, number |
| 2 | Car set: `Rail_Car_Seat` 7 / 4 / 3 places, `_Partition`, `_Heater` | place 420, frame 500; partition 900 (moving car: 60 a place) | cushion R 45, top R 30, panel corner R 80 | plain, priority, end with newspaper dent | gap, piping, scoop, slots of the heater | moquette 1,024² tile + detail normal, wear mask |
| 3 | `Rail_Car_Strap` | 850 / 260 / 78 | ring 28 x 10 sides, tube Ø 20 | grey-white, priority; 3 wear tints | ring, sheath, belt with stitch step, clamp | seam, grease |
| 4 | `Rail_Car_Ceiling` bay (LED cover, line-flow slot, grille, hatch, ad rail), `_Header` with LCD bezel, `_Wall` strips | bay 1,600; header 900; wall bay 700 | R 3-10 | bay, end bay | slots 12 mm deep, end caps, cover strips, screws within 1.8 m of the eye | flecks, dust at slots |
| 5 | `Rail_Car_Door` leaf inside, threshold, window frame + blind, rack, poles with flange and T-joint, end wall + gangway door, SOS box, extinguisher flap | leaf 900, window 600, rack bay 900, pole 260, end wall 2,500, SOS 350 | gasket R 45 corner, flange R 4 | blind up / half / down | recessed grip, gasket step, rack pipes (16-sided front pipe), handle | stickers, hairline, wear |
| 6 | `Rail_Machine_A` (touch), `Rail_FareAdjust` | 7,000 / 1,800 / 250 | R 6-12 | working, asleep, out of order (notices) | bezel depth 20, coin funnel, note lips, tray bowl 70 deep, keys, IC tray, lock, wall trim | screen page stays the present quad, labels, braille normal |
| 7 | `Rail_Escalator` (end pieces + repeatable middle) | 22,000 for one / 5,000 / 700 | rail R 35, newel R 320 | 1,004 and 604 wide; stands still, chain and notice at the foot | steps, cleats (geometry on the first 6 steps, normal map above), comb, brush, decking, buttons | steel grain, yellow lines, signs |
| 8 | `Rail_Lift_Front` + call panel | 3,000 / 700 / 80 | jamb R 3, button R 2 | island, street tower, 2F | jamb, sill grooves, leaf gap, window, buttons, lantern | pattern, braille, wheelchair sign |
| 9 | `Rail_Bench` (one half = 4 places) | 4,800 / 1,200 / 200 | lip R 10, shell 5 thick | blue bleached, blue newer, one cracked seat | shell, drain hole, bolts, beam, 9 mm legs, foot plates | bleaching, burns, rust rings |
| 10 | Handrail set: rail Ø 34, bracket, wall end, floor post, braille plate | 12-sided rail; bracket 220; end 300 | bends R 60 | wall, middle, glass balustrade | all | worn polish on top |
| 11 | Tactile tile | within 4 m of spawn points and stairs: 25 domes x 24 triangles in a merged strip; else flat | dome per JIS | 4 tiles + "newer" + "worn" + cracked | domes, 5 high | 512² tile with normal + height, 1,700 px/m |
| 12 | `Rail_NameBoard`, `Rail_SignCase` (hanging), `Rail_LedCase` | 1,400 / 300 / 40; 700; 900 | frame R 3, posts Ø 70 | single / double sided, 3 lengths | frame, mitres, screws, pipes with flange, cable, hood | present faces redrawn at 800 px/m with glow falloff and insects |
| 13 | `Rail_Kiosk`, `Rail_Bin3`, `Rail_Extinguisher`, `Rail_LeafletRack`, `Rail_UmbrellaStand`, `Rail_Clock`, `Rail_EStop`, `Rail_PosterFrame` | 4,500; 1,800; 900; 1,200; 700; 1,200; 700; 250 | R 2-8 | kiosk 2 dressings; bin 2 | slats, openings, hose, single leaflets with curl, dished clock case | notices, labels |
| 14 | Prints: 12 adverts, 12 posters, 6 notices, 1 map each | - | - | 3 ages | paper edge 1 mm, curl at one corner, tape | redrawn: real print density, three type families, halftone pictures of our own |

**Budgets.** Ride car inside at most 140 k triangles (seats 28 k, straps 46 k, instanced: the car materials already allow it; doors, ceiling, partitions, racks, windows, poles, ends 66 k); platform cars stay under 9 k each. A station view at most 350 k. Draws not above today: one opaque set for the station (`IW_Rail_Station`, 2048² x 3 maps, about 14 MB est.), one for the car
(`IW_Rail_Car`, 2048² x 3, about 14 MB), moquette 1024² and tactile 512² (about 4 MB), prints in the present sheets. The new sets replace the flat colour materials, so the gate row falls from 6 materials to 1 + glass + light, **but only if the row is merged**: today all cabinets of a station are one mesh (6 draws), eight separate kits would be 24.

### 5.1 Kit piece or C#, and the hooks

| Asset | Decision | Hook in C# |
|---|---|---|
| Gate body, doors | kit | BuildGates places `RailKit("Rail_Gate_Body", ...)` per cabinet; readers, displays and lamps stay C# nodes, moved to anchor constants of the new body (`GateArt.PadPos, DisplayPos, LampPos`); doors as children of the present paddle nodes |
| Machines, fare adjustment | kit | MachineBody keeps `Screen`, `Use`, collider; the kit gives body and bowl; the page quad sits 20 mm deep |
| Benches, bins, kiosk, racks, clock case, extinguisher, name board, LED case, lift front, escalator | kit | replace the body of the function of the same name, keep every `ColMM(...)` and `Anchor(...)` in it |
| Handrails | donor mesh | rail stays C# (new round `MB.Tube` along the slope; `MB` has only Box, Beam, Prism, Cyl, Disc), brackets and ends appended from the kit |
| Car (seats, partitions, ceiling, doors, rack, wall) | **donor meshes** | `MeshKit.Append(donor, matrix)` from a Read/Write FBX, so the car stays one mesh with its lightmap UVs and draw calls; a second low set for `_Moving` |
| Straps | kit mesh, instanced | StrapMesh returns the donor; pivot at the bar stays |
| Tactile, steps, platform edge, floor | C# geometry | new tile material with normal map; optional dome strip |
| Posters, maps, timetables, sign faces, screens | C# quads | only the pictures change; frame = kit |

New code that is needed: (a) `RailKit()` = `TownKit()` (`StationBuilder.TownKit.cs`) with materials `IW_Rail_*` and `_Night` twins (emission x 0.65), its own parent `Geometry/RailKits`; `TownKit` lights by probes: large flat pieces (kiosk, escalator) need lightmap UVs instead. (b) `MB.Append(Mesh, Matrix4x4, key)` (`MeshKit.Append` takes another `MeshKit`: read the donor into one first), `MB.Tube`, a donor loader and its import rule (Read/Write on).
**Rows are merged at build time** (gates, machines, benches, handrails, signs: one renderer per LOD for the row, LODGroup on the row), or the draws go up.
(c) `TicketGate`: `ApplyFlaps` rotates the door about its hinge (`swing` degrees) instead of sliding by `paddleTravel` (set in `RailWiring.cs` line 166). (d) `StrapSway`: one small script for the ride that turns the straps by the car's acceleration, at most 6 degrees, no allocation. (e) normal map and full-size mask in the `Car_Interior_*` materials.
**For the lead to decide:** runtime changes (c) and (d); whether rail textures count against thread C's +60 MB (they load only in the rail scenes); who owns canopy lamps and hall ceiling panels (buildings or rail); whether `OwnMaps` and `SolidThings` may be extended; a day light for the studio only.

### 5.2 Names and tests that must stay
- `StationNames`: `Gates/Lane{i}/{FlapIn,FlapOut}/{PaddleL,PaddleR}`, `ReaderIn/Out`, `DisplayIn/Out`, `LampIn/Out` (own material instance, `_EmissionColor`), `Blocker`; `TicketMachines/Machine{i}/{Screen,Use}` (`Screen` only on the working one), `FareAdjust/{Screen,Use}`, `StaffWindow/{Use,UsePaid}`, `Boards/{Free,Paid,P1_k,Island_k}/{Screen,Screen2,Screen3}`,
  `Benches/{P1_k,Island_k}/{Seat,Seat2,Use}` (seat anchor 0.47 above the platform), `Clocks`, `Speakers`, `PlatformEdges/Track{n}`, `Spawns`, `Colliders`, `Geometry/TownKits`.
- `CarNames`: `Body`, `Body/Glass`, `Interior`, `Doors/{L|R}{0..3}{a|b}` (pivot = leaf centre, slides 0.65), `Lcd/{L|R}{i}` (0.62 x 0.24), `Seats/S{n}`, `Straps/{L|R}{00}`, `Straps/All`, `Speakers`, `Colliders`, `Inside`, `Lamps`, `Spill`.
- `RailTests.cs`: **OwnMaps** reads the UVs of meshes named `*Furniture_*`: maps and timetables must stay C# quads of StationArt there. **SolidThings** looks only at meshes under `Assets/Iwatsuki/Station/Meshes/`: a kit is *not* seen by it, so keep each collider by hand and extend the test to the kits. **ClosedMachines** (3 / 2 machines, one in use), **TownKits** (`Vending_*` = lamps `Glow_Vending_*`, no missing material),
  **StationMaterials** and **TimeTwins** (`_EMISSION`, `_Night` twin x 0.65), **Tubes**, **PlatesAndLamps** (meshes `*Sign_*track_*`, distance to canopy lamps), **StreetStairs** (`Stair_East/West`, `Hi_Stair_North/South`, `*_Rail_*` colliders, submesh `Station_Ceiling`), **Entrance** (`Sign_front_iwatsuki`), **Boards / Facing / BoardColumns**, **GateLane**, **TrainLight**, **SceneryBlend**, **ProbesFree**, **FencesClosed**.
- Sizes: lanes 0.55 / 0.90 and gate line stay; collider core 10 cm (`Cfg.CabinetColliderWidth`); seat height 0.43 in the car; door opening 1.30 x 1.85; strap bar 1.98 above the floor (ring's lower edge today 1.58; guideline 1.60-1.65).

## 6. Sceptic's checklist

Pictures: 0.5 m, 1.5 m, 5 m, 25 m. Day only in the studio, evening and night also from the engine. A single "no" is a fault.

1. 0.5 m: does the gate show two bodies, a seam, a recessed plinth and rounded ends, and a slot from which the door comes?
2. 0.5 m: do the display and pad of the gate sit *in* the body (gasket or step), not on it?
3. Open lane: have the doors turned into the body, not slid through steel?
4. 1.5 m from the side (60 degrees): does the coin tray, note slot and screen of the machine show depth and overlap?
5. Is the ticket machine flush in the wall with a trim or shadow gap on all sides?
6. 0.5 m: can you find at least 5 kinds of fasteners or joints on the machine (lock, hinge line, screw, gasket, label edge)?
7. Bench: is the shell's thickness visible, no facet in its silhouette at 1 m, and bolts at the feet?
8. Escalator: steps with cleats, comb teeth, brush, newel curve: all four visible at 1.5 m?
9. Lift: gap between leaves, sill grooves, jamb depth, a call panel with at least 2 buttons?
10. Every handrail: round, two heights, bracket at most 1.2 m apart, ends returned?
11. Tactile at 1.5 m and at a flat angle: do dots catch light on one side and shade on the other; 25 dots a tile; 5 mm high?
12. In any 5 m of tactile strip: at least one tile that differs in age, and no visible repeat?
13. Name board: is the light weaker towards the frame, are frame corners, screws and post plates visible at 1 m?
14. Hanging signs: do pipes end in flanges at the ceiling, not in the air or inside a slab?
15. Kiosk: do the slats give a zigzag shadow at 1 m; is every notice readable at 1 m?
16. Car, seated eye: does no pole, bar or strap end without a flange, joint or clamp?
17. Strap at 0.4 m: no corner in the ring's outline, sheath and clamp present; do straps sway in the moving car and not all in step?
18. Seat at 0.4 m: gap between cushion and back, soft top edge, cloth with pile (brighter at a flat angle), a worn centre?
19. Ceiling: long slot, joints, LED cover with end caps, grille with holes in depth?
20. Walls and partitions: no empty surface larger than 0.4 m² without a joint, strip, screw, sign or gloss change?
21. Door leaf: recessed grip, rounded window corners with gasket, threshold plate?
22. Any three metals next to each other (rail, partition frame, door): three different smoothness values?
23. Adverts and posters at 0.7 m: small print readable or believable, at least three layouts and type families, not all the same age; no real brand, name or operator?
24. Wear only where people touch, step or water runs: does each mark have a reason you can name?
25. 25 m along the platform and 20 m along the car: no shimmer, no LOD pop while walking, silhouettes right?
26. Night (gain 2.0): does no steel or white panel clip, does no lit case look like a flat white card?
27. The same view before and after, blind: is the new one chosen by three of three?

Measured limits: gate body 1,650-1,750 long, 990-1,010 high, two halves of 155-158 with a 4-8 seam (the layout's 320 stays; the real half is 175-180); dots 5.0-6.0 mm high at pitch 55-60; ring outside diameter 125-160, at least 28 segments; no silhouette edge longer than 12 mm on curves of R under 100 seen from 0.5 m;
density at least 1,024 px/m in the hand zone and 512 on bodies, neighbours differ at most by factor 2; no texture below 256 px/m within 3 m of the player's way; ride car at most 140 k triangles, station view at most 350 k; draws of the 20 fixed rail views not above the values printed by `RailCapture` today;
one opaque material a kit (+ glass, + light); new rail textures at most 36 MB; `RailTests` all pass.
