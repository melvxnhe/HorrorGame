# Bar: `bar` (café bar, kitchen, staff room, yard)

Written 2026-12-25 from the generators, the pictures of 2026-12-24 and close views drawn from the generator meshes with a small rasteriser (0.35 to 0.8 m; no picture in `Captures/` is nearer than about 1 m).
Evidence of real sizes: **[V]** page read today, **[P]** read on a page earlier (`Design/PhaseC/RESEARCH_CAFE.md` §3 has the link), **[K]** knowledge of the trade without a page (also where RESEARCH_CAFE gives a size as [K]); the builder checks every [K] on a data sheet before modelling. Untagged details of build and ageing are [K].
The web-fetch budget (100 an hour, shared by all agents) was empty most of the time: links marked *(not read)* came from searches and are the pages to open first.
Café frame: x 0 = wall behind the bar, y 0 = street, **left-handed in the world**. Model every machine in the kit frame (right-handed) and mirror on export, or dials, locks, threads and prints come out mirrored.

## 1. What exists

Triangles counted by running the generators. "Mat." = materials of the whole object after `CM.shared()`. All are placed once. "Near" = eye to surface, standing player. Screen time: guess today / when drinks are made here.

| Asset (function) | File, object | Tris | Texture | Near | Time |
|---|---|---|---|---|---|
| Espresso machine, 2 groups (`cafe_dress.espresso`) | Cafe_Props_Bar, `Int_BarProps` + `Small_Bar` | 708 + 8 cups 560 | WorkSteel 1024 (1,024 px/m), rest none | 0.45 m | high / highest |
| Two grinders (`grinder`) | same | 358 each | none | 0.4 m | high / highest |
| Three siphons with heaters (`siphon`) | same + `Small_Rims` | 1,446 to 1,468 each | none | 0.4 m | high / high |
| Siphon corner: jars, cup wall, kettles, nel stand, scale, telephone (`siphon_corner`, `telephone`) | same | 9,192 with siphons, 1,200 | labels only | 0.4 m | high |
| Till, tablet, customer display, slip printer (`register`), things round it (`cafe_work.till`) | same | 214 + 1,012 | Extra 2048, Small 1024 | 0.4 m | high |
| Change machine (`change_machine`), card terminal, blender, ice lid (boxes in `cafe_geo.props`) | same | 546, 12, about 65, 10 | none | 0.4 m | high |
| Pastry case with food (`pastry_case`) | same | 823 | tags only | 0.4 m | high |
| Back bar: brewer, water tower, syrups, cups; shelves (`back_bar`, `shelf_goods`) | same | 2,187 + 2,560 | Small 1024 | 0.4 m | middle / high |
| Menu boards x4 | same | 14 each | Menu 2048 | 1.3 m | high |
| Counter, back bar, basins, ice machine front, milk fridge, return station (`cafe_geo.joinery`) | Cafe_Shell, `Int_Joinery` | ice machine 96, milk fridge 68, basin 24 | Slats, WorkSteel | 0.4 m | high |
| Doors and drawers (`cafe_kits`): till drawer, bar drawers x3, milk door, fridge doors x2, locker doors x6 | Kit/Cafe_*.fbx | 264, 112, 36, 38 / 36, 132 | none | 0.4 m | middle |
| Kitchen: cold table, range + hood, sink, dishwasher (`kitchen_furniture`) | `Int_Joinery` | 296, 632, 158, 158 | WorkSteel | 0.4 m | middle |
| Toaster, microwave, water heater, 2-door fridge carcass, hand basin | Cafe_Props_Back / Joinery | 408, 228, 426, 62, 28 | Small 1024 | 0.4 m | middle |
| Kitchen things (`cafe_work.kitchen`, `cafe_dress.kitchen`) | `Small_Back` | about 6,800 | Small 1024 | 0.4 m | middle |
| Staff room: lockers, desk, safe, board, bench, fan, fridge things | Joinery, `Small_Staff`, kits | 242, 36, 10, 14, 44; 3,000 | Paper, Extra | 0.4 m | middle (save point) |
| Yard: stocker, crates x5, mop sink, hose, meters, pots, bundle | Cafe_Outside, `Small_Yard` | about 50, 210, 26; 2,884 | none | 0.5 m | low |

Sums: Props_Bar 22,818; Props_Back 13,386; Outside 5,450; whole café 72,578. Material slots: Int_BarProps 21, Small_Bar 17, Small_Rims 4, Joinery 21, Back 20 + 11 + 9: **about 100 draws for four rooms**. No LODs.
Surface **without any colour texture**: Int_BarProps 60 %, Small_Bar 79 %, Int_BackProps 85 %, Small_Back 81 %, Small_Yard 92 %. Without a normal map: 79 to 99 %.
**Moves already (own objects):** till drawer, 3 bar drawers, milk fridge door, right kitchen fridge door, 6 locker doors, 3 switches, all doors, gate. **Everything else is baked into one static mesh**: no portafilter, wand, lever, lid, knob, jug or cup can be touched.
**Pictures that do not exist:** all of these seen by day (only `in_tables` shows the bar from 8 m), `in_siphon` at night, `in_corridor` and `in_yard` in the evening, anything at 0.5 m.

## 2. How the real thing is built

Two ages tell the story: the **front bar is from 2019** (6 years: clean lines, scratches at the edges, coffee film), the **siphon corner, staff room and yard from 1979** (46 years: brass polished by hands, varnish gone at the edge,
yellow plastic), the kitchen is a mix (range and sink old, dishwasher and fridge new).

### 2.1 Coffee machines
- **Espresso machine, 2 groups.** 816 x 500 x 504 mm, 42.5 kg [P]; a larger class 711 x 592 x 533 mm, 81 kg, 3.4 l coffee boiler, 7 l steam boiler [V: product sheet, [La Marzocco USA](https://lamarzoccousa.com/wp-content/uploads/2025/07/ProductSheet_LineaPB_.pdf)].
  Parts: frame; back and side panels of 1.0 to 1.5 mm stainless with folded edges (outer radius 2 to 3 mm, not 30) and 1 to 2 mm gaps, M4 to M5 button heads; cup tray with rail (8 mm rod, posts, a drip slot in front); front panel; per group 5 touch or rocker keys;
  double pressure gauge Ø 50 to 60 (0 to 3 and 0 to 16 bar, green field); power switch with lamp; hot-water spout in the middle; 2 steam wands. Group: bell Ø about 95, collar, black rubber gasket 8 mm, shower screen Ø 58, 5 to 6 mm of shadow above the portafilter [K].
- **Portafilter** [K]: chromed brass ring Ø about 70 with two locking ears, basket 58 mm with a rolled rim, bowl 30 mm deep, double spout (two mouths 25 to 30 mm apart), neck, handle 120 to 130 mm of black plastic with a swell and an end cap. Total about 230 mm. Locks by turning about 45° to
  the right until it points straight at the barista. Spout mouth to grid 85 to 140 mm.
- **Steam wand** [K]: polished tube Ø 10 to 12, ball joint Ø 22 to 25 with a nut, two bends, rubber sleeve 45 mm, tip Ø 11 with 4 holes; knob or lever above it. Drip tray: stainless pan, grid of bars or slots 5 mm wide, lifts out; hose to the drain.
- **On-demand grinder.** 195 W x 283 D x 620 H mm, hopper 1.2 kg, 65 mm burrs, display 88 mm wide, recognises the portafilter [V: [product sheet](https://www.lamarzoccousa.com/documents/mahlkonig-e65s-grind-by-time-product-sheet/)]. Parts: die-cast body (radii 6 to 15 mm), adjustment ring with a scale and a lock,
  hopper of smoked acrylic with a sliding gate and a lid, chute, fork with a stop, grounds tray, cable. Beans are 8 to 10 mm long: at 0.4 m each one is seen, and oil makes a brown film inside the hopper.
- **Knock box** 180 x 180 x 150 [K], rubber bar Ø 25, a rim of old pucks. **Tamper** Ø 58, steel base, wooden or black handle, about 90 mm high. Milk jugs 350 / 600 / 1,000 ml, Ø 75 to 95, 100 to 140 high [K], **open at the top**, wall 0.8 mm, spout pressed out.
- **Batch brewer** (twin) with glass pots or pump airpots Ø 160 x 420 [K]: hot plates, funnel baskets that pull out like drawers, switches per plate. **Ice bin**: a sunk steel well with a sliding lid, drain grid, scoop in its own holder outside the ice [K]. **Blender**: motor foot 200 x 220, square 2 l jar with a grip, gum lid with
  a plug, blade star, measuring marks.

### 2.2 Siphon
3-cup set 160 x 95 x 350 mm, 360 ml [P]. Parts: round flask with a rolled rim; **upper bowl whose glass stem reaches down to a few mm above the flask's floor**; ivory or black rubber stopper; cloth filter disc Ø 50 with a spring and a **ball chain that hangs out of the stem** with a hook; stand: enamelled or
chromed foot plate that carries the set alone, upright, neck clamp with a screw, black or wooden grip; lid that is also the stand of the hot upper bowl; bamboo paddle.
Halogen heater: 350 W lamp that shines up through **tinted silica glass**, one power dial on the front, a second outlet so that heaters stand in a chain, a platform for the siphon; the flask hangs about one inch (25 mm) above the light [V: [Prima Coffee](https://prima-coffee.com/learn/video/overviews/video-overview-hario-beam-heaters/33041)];
body about 150 x 200 x 120 mm [K]. The look: a rod-shaped filament seen through dark glass, bright core, brown-red rim, never an even orange disc; the light climbs through the flask and the coffee.
Ageing: brown bloom inside the stem and at the stopper, lime ring at the water line, coffee drops burnt on the heater, cloth filters in a jar of water overnight.

### 2.3 Till
Tablet about 250 x 180 on a stand with a turning joint [K]; card / IC terminal 80 x 170 x 60 with keys, slot, contactless field and paper lid [K]; cash drawer 410 x 415 x 100 [K]; receipt and kitchen printers: a cube of about 127 mm or 145 x 195 x 150 [K, [Epson TM-m30III](https://www.epson.eu/en_EU/products/retail/pos-printers/mpos-%26-tablet-pos-printers/tm-m30iii-standard-model/p/34490) *(not read)*] with a
lid seam, tear edge, feed key, 2 to 3 lamps, two cables at the back. Change machine: **two low units side by side**, a coin unit with a lit inlet and a lit outlet in the middle, and a note unit with a flat slot and a cassette [V: [NEC](https://jpn.nec.com/nsi/ss/retail/products/store-solution/auto-change/index.html)];
sizes in the [RT-300 manual](https://support.demo.busicom.co.jp/bcpos_manual/1setting/img/RT300.pdf) *(not read)*; [K] about 130 to 200 mm high and 540 to 600 mm deep, not a cube of 330 mm.
What people stick on it: allergen note, 「現金のみ」 slips, price of a bag, staff memo in biro, a coin tray with blue rubber pins.

### 2.4 Kitchen
- **Upright fridge** 1,200 wide = **four doors** (2 over 2), 1,900 high, 650 to 800 deep [K, from a search listing]; doors 60 to 80 mm thick with a folded edge, magnetic gasket (8 to 10 mm black shadow line all round), recessed or bar grip, cam hinges with caps, machine cover on top with louvres, digital thermometer, legs 100 to 150 mm.
  Pages: [HR-120B3](https://www.seikatsu-do.com/products/HR-120B3.html) *(not read)*.
- **Cold table** 1,200 x 450 x 800 [P], 600 deep [K]; **ice machine** 500 x 450 x 800, bin door that swings up, filter grille below that pulls out, legs [P]; **dishwasher** 600 x 600 x 800 under a counter, rack 500 x 500 [P]; door type about 600 x 600 x 1,400 with a **hood that lifts as one piece** on a yoke handle.
- **Three-bowl sink**: 1.0 to 1.2 mm steel, front edge rolled 40 mm, **backguard 150** [K], bowls at least 450 x 360 x 180 [P] with corner radii 30 to 60, overflow pipe, strainer Ø 115 to 180, **open legs Ø 38 with adjusters, a slatted shelf and visible drain pipes**, two or three wall taps with swivel spouts.
- **Hand basin**: inner at least 360 x 280 [P], lever or sensor tap, trap, soap and alcohol bottle, towel box.
- **Range** 600 x 600 x 800 [K]: cast-iron grates (five or six fingers, rough), burner caps with ports, drip pan, brass cock levers or knobs with 止 / 開, pilot window, oven door on a spring hinge, backguard. Hood: 1.0 mm steel, baffle filters 500 x 500 x 25 with a drip lip, light behind glass, a fire damper label.
- Ageing: steel turns straw and blue round the burners; polymerised fat makes brown runs from filter corners and rivets; lime under taps; grey scouring swirls on work tops; silicone goes black at the wall; stickers leave a square of glue; rust only at cut edges, screws and leg feet.

### 2.5 Staff room and yard
Lockers in banks of three, 900 x 515 x 1,790, sheet 0.6 to 0.8 mm [K, [Askul](https://www.askul.co.jp/p/1627398/) *(not read)*]: doors set into the frame with 2 to 3 mm gaps, louvres **pressed out of the sheet**, a grip with a lock cylinder, a card holder, dents at knee height, paint gone round the grip.
Office desk 1,000 to 1,200 x 600 to 700 x 700: steel, a drawer unit with a lock, keyboard, mouse, computer or laptop. Safe: door with 5 mm gap, dial or keypad, T-grip, hinges. Bottle crate 20 x 633 ml about 445 x 365 x 315 [K]: open ribs, hand holes, cell walls, 2 to 3 mm wall. Bottles Ø 75, brown glass, crowned.
Mop sink on the ground: stainless or terrazzo basin, 横水栓 with a cross handle and a spout with hose thread, trap, splash marks. Gas meter: grey die-cast case, counter window, red reset key, two iron pipes.

## 3. The strongest examples

Only the first page could be read. The judgements about the games are the writer's own knowledge of them, not taken from the links; look at the pictures behind the links before quoting any of it.

- **[Chilla's Art] The Closing Shift | 閉店事件** ([Steam](https://store.steampowered.com/app/1843090/The_Closing_Shift) [V]): the direct rival. The store page calls it a walking simulator with puzzles and a VHS look (phosphor trails, tape noise, interlacing). One works a shift in a Japanese café and makes the drinks [K].
  Strong: every station has a readable job and parts that react. Weak: plain models; here we can win.
- **The Last of Us Part II** (hospital, kitchens; [ArtStation Art Blast](https://magazine.artstation.com/2020/06/naughty-dog-the-last-of-us-part-ii-art-blast/) *(not read)*): machines read by three smoothness levels (wiped, dull, greasy), dirt only where hands and water go, printed labels sharp at arm's length.
- **Alan Wake 2** (diner, coffee as a motif; [Art Blast](https://magazine.artstation.com/2023/12/remedy-entertainment-alan-wake-2-art-blast/), [Substance use](https://80.lv/articles/remedy-s-use-of-substance-3d-in-environment-art-of-alan-wake-2/) *(not read)*): layered materials, clutter in groups with a reason, chrome that shows its neighbours.
- **Half-Life: Alyx**: the measure for "parts that move": doors, lids and drawers have thickness, an inside, a hinge and a stop.
- **Portfolio level** *(titles only, not read)*: a [hero espresso machine with a 12-hour tutorial](https://superhivemarket.com/products/steampunk-espresso-machine--aaa-game-ready-3d-asset--12h-full-tutorial/docs), a [restaurant kitchen kit of 373 props, "clean to abandoned"](https://superhivemarket.com/products/restaurant-kitchen-props-kit),
  a [real izakaya alley rebuilt](https://80.lv/articles/breakdown-turning-real-life-tokyo-izakaya-alley-into-3d-environment). Comparison only; nothing is taken.
- What wins in all of them: holes are holes, sheet metal has a fold and a gap, two metals side by side differ in smoothness, the thing is **in the middle of being used**.

## 4. Today against the bar

Worst first. Pictures: E = Iwatsuki_Evening/views, NO = Iwatsuki_Night/cafe_open, N = Iwatsuki_Night/views, D = Iwatsuki_Day/views; boxes x0-x1, y0-y1 at 960 x 540. "Close view" = drawn from the mesh.

1. **Espresso machine is a rounded box with two sticks.** E in_behindbar 365-520, 255-400. No gauge scale, keys (four 14 mm squares), basket, gasket, hot-water tap, screws or panel joint; the spout is two bare rods; the upper body has a 30 mm radius like a toy; a plain white disc where the gauge belongs. 708 triangles, while the shelf goods behind it have 2,560. `cafe_dress.espresso`.
2. **Nothing can be used.** Portafilters, wands, jugs, tamper, hopper, siphon bowls, brewer pots, lids, oven and microwave doors, hood, taps are fused into `Int_BarProps` / `Small_Bar` / `Int_Joinery`. For a room where drinks will be made this means building it twice. `cafe_geo.props`, `joinery`.
3. **Siphons cannot work.** E in_siphon 355-400, 280-395; 510-550, 285-420; 710-765, 295-450. The upper bowl has no glass stem in the flask, no filter, no chain, no stopper; the heater is a round black puck (Ø 124) with an even orange disc: no glass plate, dial, cable. The foot of the stand is 45 x 60 mm and would fall over. `siphon`.
4. **Grinders are black boxes with a brown lampshade.** E in_behindbar 290-400, 255-470. Beans are one flat brown surface (`BeanJar`, no texture), hopper with 12 sides, fork holds air, no ring, no display, no switch, no cable, two identical ones 20 cm apart. `grinder`.
5. **Holes are painted.** Kitchen hand basin = a closed white block, no bowl, no tap (`cafe_geo.joinery`, box 3.16-3.48 x 11.29-11.52, 28 tris). Bar basin, ice bin and the sink of the return station = dark rectangles on a flat top; the milk jugs have a dark lid at 80 % of their height. A sceptic needs one look down.
6. **One flat plastic for everything.** 60 to 92 % of the surface has no colour texture and one smoothness (`PlasticBlack`, `SteelBlack`, `SteelGrey`, `Rubber`, `Plain`, all ceramics, all food). The only steel (`WorkSteel`) runs in one direction through all panels, knobs and jugs, so its scratches cross every joint. `cafe_materials`.
7. **The biggest thing on the counter is a grey cube.** E in_behindbar 78-265, 295-450; E in_queue 530-680, 290-430. The change machine (33 x 30 x 33 cm) hides the workplace from both sides and is not the shape of a real one (two low units). `change_machine`.
8. **Under the counter there is nothing.** Ice machine = a 3 cm plate with a line for a door; milk fridge = one door 1.14 m wide hung 2 cm in front of its frame with a dark red gap behind (E in_behindbar 470-525, 365-540; real: two doors); dishwasher = a blank plate. `joinery`, `fridge_door`.
9. **Five metres of back bar are empty.** E in_behindbar 640-960, 320-540: eight white cups far apart on a bare sheet, no scale, dripper, tins, cloth over the edge, no cable, no socket. Nobody works here. `back_bar`.
10. **Till is a set of slabs.** E in_queue 600-840, 310-520: card terminal = a tile without keys or slot; tablet and display on bare rods; printer = a white box (one slot); not one cable. `register`, `cafe_geo.props`.
11. **Kitchen fridge is two sheets of steel.** E in_kitchen 400-645, 120-510: 38 triangles a door, no folded edge, no gasket shadow, no hinges, no louvre, no legs, two full-height doors where a 1.2 m unit has four; the same scratch picture on both. `fridge_door`.
12. **Shop's own label is cut off.** The bean bags print 「よたかブレンド」, 「夜のブレンド」, 「カフェインレス」 wider than their label and beyond the bag; 「スタート」 on the microwave runs out of its button. Bags have 48 px for 85 mm. `textures/cafe.py small_atlas`.
13. **Things in a row like a table of figures.** E in_siphon 340-790, 95-255: 24 cups each alone every 23 cm, 8 equal jars every 32 cm with the same label, 6 to 8 sides, no saucers. A cup wall is crowded, stacked and mixed. `siphon_corner`.
14. **Corners in round things.** Cups 6 to 12 sides, jars 8, hoppers and pots 12, bottles in the crates **4 (wooden wedges)**, card sleeves 8. At 0.4 m the outline of all of them breaks. Same functions, parameter `n`.
15. **Pastry case holds building blocks.** D in_tables 780-890, 275-310; close view: cakes are three-sided prisms in two flat colours, puddings have 10 sides, equal pieces stand at equal distance; the back of the case is simply open, the glass has no thickness, no thermometer, no crumbs. `pastry_case`, `cake`.
16. **Toaster always toasts with its door open**; the door is a steel strip without glass, no crumb tray, knobs without scale, E in_kitchen 710-955, 310-485. The pan beside it is a clean grey disc (885-960, 200-330). `toaster`, `cafe_dress.kitchen`.
17. **Sink block.** Apron down to the floor instead of legs and pipes, no backguard, one tap for three bowls, bowls 400 x 380 (own design: 450 x 360), knife-sharp inner corners. `kitchen_furniture`.
18. **Lockers and desk.** E in_staff 820-960, 140-540: louvres are black bars glued on, no gap round the doors, no lock. 145-400, 320-540: PC without keyboard, mouse or computer; the "ledger" a bright-green slab of 35 x 25 x 3 cm; printer a box; safe a cube without a door; desk = board on two plates.
19. **Yard.** N in_yard 350-430, 390-505: mop sink = an open box of 26 triangles with a bare upright pipe as tap; stocker = a 2 m box with three dark lines; gas meter without a face (its picture `meter_gas` exists and is not used). `mop_sink`, `cafe_geo.outside`, `cafe_dress.crate`.
20. **Closed is not closed.** `Small_Bar` and `Small_Back` have one state: croissants, toast, eggs, a full sauce pot and locked-in portafilters stay all night, against CAFE_DESIGN §6 and the shop's own closing list. Only `Small_Open` is switched.

What is good and stays: layout and clearances, the telephone, water heater, toaster idea, cloths, hose, slips on the spike, cup rack, labelled tins, type on the menu boards, colours of the two halves.

## 5. Build list, in order of gain

**Rules for all.** One shared set **`Cafe_Machines` 2048²** (albedo, normal, mask with smoothness / metal / occlusion): a trim sheet at 2,048 px/m for small parts (folded edge, gasket, screw heads, louvres, grid, knurl, key caps, cable, polished and brushed steel, black powder coat, chrome, black plastic, wood) plus unique cells for gauge, keys, heater, hands-on parts.
Large plain panels use the tiling steel (1,024 px/m) in two directions, with occlusion and dirt in vertex colours. One label set **2048² albedo** replaces `Cafe_Small`: at least 2,000 px/m for anything read at 0.4 m, bags at least 170 px wide.
Kitchen and lockers: **1024² trim** `Cafe_Kitchen`. Memory (DXT1 / DXT5, with mips): 11.2 + 2.8 + 2.8 MB, minus 0.7 = **about +16 MB**; the lead may cut the machine normal map to 1024 (-4.2 MB).
Bevels: machined and sheet edges 1.5 to 3 mm, plastic 2 to 6 mm, 2 segments and weighted normals on LOD0. Round parts at 0.4 m: 32 sides from Ø 60 mm, 24 from Ø 30, 12 below Ø 12; LOD1 half, LOD2 a quarter. LOD0 to 2.5 m, LOD1 to 7 m, LOD2 beyond.
**LOD0 = a prefab of separate parts, LOD1 and LOD2 = one merged mesh for each station.** So moving parts cost draws only when one stands at them: at most 8 renderers a station, at most 45 draws for the whole room (today about 63 with the joinery).

| # | Asset | Tris LOD0 / 1 / 2 | What to build | Rebuild? |
|---|---|---|---|---|
| 1 | Espresso machine | 16,000 / 5,000 / 1,200 | All of 2.1. Depth 460 (tray lip at x 1.64), handles stand 90 mm over the edge. Own badge: the bird, enamel on steel. Geometry: groups, portafilters with spouts and basket, wands, keys, gauge ring, grid bars, rail, feet, panel gaps. Picture: screws, gauge face, key symbols, perforation. Wear: coffee film round the groups, milk crust on one wand, dull front of the tray | nothing kept |
| 2 | Siphon + heater x3 | 5,000 + 1,200 / 1,800 / 400 | All of 2.2. Three states: waiting (clean water below), brewing (coffee above, foam, dregs, paddle), done (coffee below, dome of grounds). Glass with a thick bright rim, second surface, meniscus; heater glow as a filament picture behind dark glass. Real cables to a socket strip | nothing kept |
| 3 | Grinders x2 | 5,000 / 1,600 / 400 | One 2019 model, the second **another type** (decaf: smaller, 170 mm wide) or at least other hopper level and label. Bean layer: 250 modelled beans on top (LOD0), below it a normal-mapped bean picture against the wall; ring with scale, display, fork, tray with grounds, cable | nothing kept |
| 4 | Real holes and under-counter machines | basin 1,500, ice bin 1,200, ice machine 2,000, milk fridge 2,000 (+ shelf, cartons 900) | Bar basin, kitchen hand basin (tap, trap, soap), ice well with ice and scoop, return sink; ice machine with a bin door and louvre; milk fridge with **two doors**, gaskets, inside, light | nothing kept |
| 5 | Till: tablet stand, terminal, two printers, change machine, display | 7,000 / 2,200 / 600 | All of 2.3; change machine as two low units (max. 200 high), cables gathered into a grommet, coin tray, paper out of the printer curls | nothing kept |
| 6 | Work traces on 11 m of worktop | 9,000 / 3,000 / 500 | Back bar full in groups with a reason: scale + dripper + kettle, tea tins, tray with clean cups under a cloth, order pads, sockets with plugs, spray bottle, bin hole. Jugs open and hollow, one half full. Rings, grounds, water film as decals (`WorkSteel` stays under them) | new, `shelf_goods` re-laid |
| 7 | Movable parts, pivots | in 1 to 5, 9 to 11 | List below, each with pivot, axis, limits in `cafe_parts.json` | new |
| 8 | Cups, glasses, jars, bags, cup wall | cup 700 / 200 / 40 (24 sides, foot ring, 2 mm rim), jar 500, bag 300 | 5 cup services with patterns, on saucers, stacked in twos and threes, gaps where one is missing; labels drawn anew and inside their frames | from nothing |
| 9 | Kitchen: fridge, cold table, range + hood, sink, dishwasher | 4,000, 3,000, 6,000, 5,000, 4,000; LOD1 30 % | All of 2.4: four fridge doors, sink on legs with backguard, 2 taps and pipes, dishwasher with a separate hood and its rack inside, cast-iron grates, oven door | fridge, sink, dishwasher from nothing; range and cold table upgraded |
| 10 | Pastry case and food | 9,000 / 2,500 / 500 | Case with glass edges, two sliding doors at the back, lamp, thermometer, grid. Food is what a guest looks at: croissant with layers, sliced cake with crumb structure and cream, each with an own 256² picture cell, no two alike, one tray half sold | nothing kept |
| 11 | Toaster, microwave, brewer, tower, blender, water heater | 3,000, 1,500, 3,500, 1,200, 2,500, 1,500 | Doors with glass that close, knobs with scales, funnel baskets that slide, blender jar with grip and blades. Toaster off by default | brewer, tower, blender from nothing |
| 12 | Staff room | lockers 6,000, desk set 5,000, safe 1,000, bench 800 | 2.5; pressed louvres, card holders, locks, one sticker, one dent; steel desk with drawers; keyboard, mouse, small computer; safe with a door; ledger in dark cloth | nothing kept but boards, fan, kettle |
| 13 | Yard | crate 1,500 / 400 / 60, sink 1,200, stocker 1,500, meter 600 | Crates with ribs and 12-sided bottles; stocker with two lids, bent sheet, rust at the feet, dents; tap with a hose spout; the empty meter picture used. Outdoor AC units: take the ones of family `yard` | nothing kept |
| 14 | Menu boards | 300 each | Frame with LED edge, clips, wire, transformer; one corner lamp weaker | upgraded |
| 15 | States open / closed | - | `Small_Closed`: portafilters upside down on a cloth, filters in a water jar, empty case with a sheet over it, tidy kitchen; `Small_Open` takes food, toast, pot | new |

**Must become separate objects** (pivot): portafilter x2 (group axis, 45° turn, 25 mm drop; also taken away whole), steam wand x2 (ball joint, ±35°), steam knob or lever x2, group keys (one plate, 5 cells for light), hot-water lever, drip grid, cup-tray cups (top row single), hopper lid and gate, grinder fork switch, tamper, jugs x3, knock bar,
siphon upper bowl, flask with stand, filter, lid, paddle, heater dial, heater glow (own material state), drip kettles x2, nel frame, jar lids, ice-machine door, ice-well lid, scoop, blender jar and lid, brewer basket and pot x2, tower lever, tap levers x4, milk doors x2, case doors x2, tray of each food, printer lid and slip,
card terminal, tablet joint, syrup pumps, toaster door and rack, microwave door, oven door, range knobs x4, pots, dishwasher hood and rack, cold-table doors x3, fridge doors x4, safe door, bin lid, stocker lids x2, yard tap handle, cup of each service, glass, paper cup and its lid.
**Already separate and to be kept by name:** `Cafe_Drawer_Till`, `Cafe_Drawer_Bar`, `Cafe_Fridge_Door_Milk`, `Cafe_Fridge_Door_Tall` / `_Tall_L`, `Cafe_Locker_Door` / `_Blank`, `Cafe_Switch` with `Toggle`, `Cafe_Bench_Staff`, boards, clipboard, apron, key ring, slips.

**The lead must decide:** (a) light: a kit part takes light from probes, the machine from the lightmap, so a portafilter would not match its group (the back door had this, FR-585). Proposed: all of 1, 2, 3, 5, 10, 11 complete on probes with occlusion in their textures, a stand-in throws their shadow into the bake, and a probe row at the bar at z 1.15 m;
(b) `Iwatsuki/Asset` must also draw the room's lamps and the mirrored room (`IW/Interior`: `_LAMPS`, `_Mirror`), or chrome will look dead indoors; (c) fridge with four doors and milk fridge with two change two interactables; (d) about +16 MB, and about 160,000 triangles if all of it stood in LOD0 at once (today about 47,000 with the joinery; LOD1 and LOD2 keep a real view far below that); (e) new views at 0.5 m and by day.

## 6. Sceptic's checklist

At 0.5 m (also 0.35 m from above):
1. Can you name every part of the espresso machine, and is there a gauge with a readable scale, keys, gasket, spouts, basket rim?
2. Could the portafilter be taken out without cutting anything: ears, gap, own shadow?
3. Does the siphon's stem reach into the coffee, with filter and chain visible through the glass?
4. Do the heaters show a filament behind dark glass, a dial and a cable that ends in a plug?
5. Are single beans visible in both hoppers, and do the two grinders differ?
6. Does every basin, bin, jug, cup, crate and machine mouth have a real inside?
7. Is there any round thing with countable corners?
8. Does every door have a gap of 2 to 10 mm, a gasket or shadow line, a hinge and a grip a hand fits into?
9. Do scratches and brushing stop and turn at every joint?
10. Do two metals side by side (chrome, brushed steel, brass, painted sheet) differ in the same light?
11. Is every printed text sharp, complete, inside its frame, correct Japanese, not mirrored, invented?
12. Does each electric machine have a cable, and does it go somewhere?
13. Is there food one would believe in, no two pieces alike?
14. Is dirt only where it belongs (groups, tray lip, grips, filter corners, under taps), and none evenly spread?

At 1.5 m:
15. Would a barista know where to stand and what to take next?
16. Is no stretch of worktop longer than 0.8 m empty, and no row of equal things at equal distance?
17. Is the machine, not the change machine, the first thing the eye finds?
18. Do the 2019 half and the 1979 half look their age?
19. Is something half done: a cloth, a slip, a jug, a rinsed cup?
20. Do things touch what they stand on, with a contact shadow, none floating or sunk in?

At 5 m, and 25 m through the front glass in the evening:
21. Is the outline of machine, hoppers, siphons and boards recognisable against the wall?
22. Do chrome and glass still give two or three sharp glints, without flicker while walking?
23. Does the change between LODs stay unseen when walking from 8 m to 0.5 m?

Day, evening, night open, night closed:
24. Does the steel read as steel in all four, not as grey card by day or as a black hole at night?
25. Is glow only at things that are on, and is nothing burnt out to white except filament and lamps?
26. Closed: food gone, portafilters out, case covered, heaters dark, standby lamps on?

Measurable:
27. Triangles inside the table ±15 %; at most 45 draws for the bar, 25 for kitchen, 15 for staff room; texture memory at most +16 MB; no visible polygon edge longer than 6 px at 0.5 m on a circle.
28. Texel density at least 1,000 px/m on all surfaces nearer than 0.6 m, 2,000 px/m on print; less than 5 % of the area without a texture; smoothness spread inside one machine at least 0.35.
29. Every object of the "separate" list exists with its own pivot and turns or slides through its full range without cutting its neighbour (tested by script at 10 steps).
30. `cafe_clearance.py`, `cafe_faces.py` and the interactable ids of `cafe.json` pass unchanged.
