# The bar: `yard` (things at houses, yards and pavements)

Written 2026-12-25 on 963b7cb4. Nothing was built and nothing else was changed.

**How sure a number is.** [V] = from the repository's sourced research (`Tools/world/upgrade/RESEARCH.md` 2.6, `Tools/world/fill/RESEARCH_U2.md`). [O] = page opened for this file. [L] = link found by search,
page NOT opened. [K] = general knowledge, not checked: the builder checks it against a photograph or data sheet before modelling. The shared web-fetch budget ran out after one page, so most real-world numbers
below are [V] or [K] and most links are [L]. **[game]** = measured in the files, the layout or the pictures of this repository.

**The answer in short**
- **Hero quality (6):** AC outdoor unit, bicycle shelter, garbage point (cage + net + board), mailbox with its gate pillar, plaza bench + stone trough, laundry stand. New and also hero: a **tap corner** (tap post, basin, hose, bucket).
- **Shared set, good but not hero:** fire extinguisher box, crates, foam boxes, shop rack, sheds, bins, gas bottles, heat-pump heater, lock plate, wheel stop, gate light, carport, umbrella stand, racks, pallets, tyres, tarp.
- **Go or shrink:** 40 rain barrels -> 5; 53 identical mailboxes on posts -> 3 ways of mounting; pallets 6 -> 2; tyre stacks 3 -> 1; cat bottles 9 -> 5; `UtilityBox` and `BicycleRack_Plaza` stand nowhere: no work.
- **In their place:** what a Japanese house shows in August (section 5, item 8).

## 1. What exists

Screen time = sum of (width x height / distance²) at every metre of both walk routes ("walk") and every 3 m along both edges of all roads ("roads"), up to 40 m, houses and walls over 1.45 m hide [game]. Yards off the road are not in it.
"Near" = nearest distance from those paths; the player can leave them and stand at 0.5 m. LOD0 / LOD1 triangles counted in the FBX. "tex" = pictures of its own; all are 1024 x 1024, everything else is a plain colour plus the
noise of `Iwatsuki/Prop`. Generators: F = `streets_fill.py`, S = `streets_small.py`, K = `streets_kit.py`, B = `buildings.py` (thread A). Files: `Assets/Iwatsuki/Art/Kit/Prop_<name>.fbx`.

| # | Asset | Placed | LOD0 / LOD1 | Materials | tex | Near (m) / within 5 m of a road edge | walk / roads | Gen |
|---|---|---|---|---|---|---|---|---|
| - | **AC unit in the houses** (`acunit()`) | **248**, 136 on the ground | about 250 (estimated from the code) | shared atlas | 0 | not measured | not computed; by number surely the first | B |
| 1 | BicycleShelter (_B4 to _B7 with bikes) | 9 | 484; 2068-3376 / 562-919 | 3; 6 | 0 | 2.1 / 6 | 22.0 / 31.2 | S |
| 2 | RecycleCage (no family owns it) | 8 | 432 / - | 5 | mesh | 1.2 / 8 | 4.3 / 11.8 | F |
| 3 | Shed, Shed_B | 26 + 18 | 792, 856 / 220, 238 | 5 | 0 | 8.2, 3.1 / 0, 2 | 5.7 / 11.3 | F |
| 4 | Planter (trough only) | 24 | 926 with plants / - | 7 | concrete | 1.3 / 12 | 11.4 / 2.9 | K |
| 5 | ShopRack | 13 | 728 / 202 | 7 | produce | 1.7 / 3 | 7.8 / 5.0 | F |
| 6 | Bench, Bench_B | 11 + 5 | 892, 106 / - | 3 | wood | 2.3, 6.4 / 0 | 11.3 / 1.2 | F |
| 7 | Mailbox | **53** | 286 / - | 5 | 0 | 1.2 / 32 | 2.1 / 7.7 | F |
| 8 | LaundryPole, _B (washing) | 8 + 9 | 596 / -, 1276 / 356 | 4, **11** | 0 | 5.5, 2.7 / 0, 2 | 5.6 / 4.4 | F |
| 9 | GarbageNet + board | 5 | 1128 / - | 6 | board | 1.4 / 5 | 2.3 / 4.8 | K |
| 10 | BicycleRack (_Plaza: 0 placed) | 7 | 308 / - | 1 | 0 | 1.5 / 2 | 2.8 / 3.2 | K |
| 11 | BucketCorner | 5 | 570 / 158 | 7 | 0 | 1.8 / 4 | 3.0 / 2.9 | S |
| 12 | FireExtBox | 10 | 206 / - | 6 | front | **0.9** / 10 | 1.0 / 3.6 | F |
| 13 | Crates | 16 | 802 / 224 | 4 | lattice | 1.0 / 11 | 0.6 / 3.7 | F |
| 14 | HoseReel | 26 | 712 / 198 | 4 | 0 | 1.2 / 15 | 1.2 / 2.6 | F |
| 15 | BoxStack | 3 | 316 / 82 | 4 | 0 | 1.2 / 3 | 1.2 / 1.5 | S |
| 16 | TrashBin, _B (no family owns them) | 11 + 11 | 388 / -, 596 / 166 | 2, 4 | 0 | 1.6, 2.6 / 6 | 0.9 / 1.8 | F |
| 17 | EntranceLight | 22 | 312 / - | 3 | 0 | 2.1 / 12 | 0.3 / 1.4 | F |
| 18 | CatBottles, _B | 5 + 4 | 700, 414 / 160, 98 | 3 | 0 | 1.0 / 7 | 1.6 / 1.3 | S |
| 19 | UmbrellaStand | 3 | 726 / 202 | 4 | 0 | 2.9 / 0 | 1.2 / 0.5 | S |
| 20 | WaterBarrel | **40** | 940 / 262 | 6 | 0 | 2.4 / 1 | 0.2 / 1.2 | F |
| 21 | BlueSheet 2, GasCylinder 4, TireStack 3 | 9 | 1142/198, 1346/-, 1428/398 | 5, 6, 2 | 0 | 3.6, 3.2, 9.1 / 2 | 0.2 / 1.0 | F, K, F |
| 22 | WheelStop 64, LockPlate 17 | 81 | 132, **24** / - | 5, 3 | stripe | 12, 11; **2 to 3.5 m from the scooter seat** | 0.1 / 0.4 | F, K |
| 23 | ACUnit (kit) 6 (+3 in Higashi station), WaterHeater 4, Pallets 6, Carport 1, AddressPlate 7 | 24 | 916/256, 432/-, 1064/296, 608/-, 12/- | 4, 4, 3, 3, 2 | plate | 5.1, 11, 12.5, 20, 3.5 | 0.1 / 0.5 | S, K, K->F, F, K |
| - | UtilityBox, BicycleRack_Plaza | 0 | 466, 1172 / 323 | 6, 3 | plate | - | - | F |

Sum: 466 placed pieces (with cages and bins), about 278,000 triangles if all were LOD0, **about 2,200 material slots, 4.8 per piece** (a count of slots, not of draw calls); 393 pieces carry an `IW_Contact_Shadow` skirt of their own. No piece has an LOD2.

## 2. How the real thing is built

**AC outdoor unit 室外機.** 6 to 8 mat room: **675 x 539 x 240 mm** [V, maker's data sheet]; large room about 800-900 x 630-700 x 300 [V as range]. Install drawings: [L] Mitsubishi, Hitachi, Fujitsu.
- Parts [K]: pressed base pan on two steel channel feet with slotted holes; front plate of galvanised sheet 0.6-0.8 mm with a bell-mouth 400-420 mm wide, edges folded R 3-5; top plate lapping 10-15 mm over the front, screws on the sides;
  guard of rings with 8 to 16 spokes, 3-4 mm wire or moulded; three-blade fan 30-60 mm behind it; coil fins (1.3-1.6 mm pitch) open at the back and the left end; right end closed by a service cover with a hand
  recess, two valves with brass hex caps, flare nuts, the grey cable; rating plate on the side.
- Outside it: two plastic or concrete blocks about 100 mm high; insulated pipes bound with ivory tape (bundle 50-60 mm) or a 60-80 mm duct [V] up to a wall cap; ribbed drain hose lying on the ground to a drain or a wet patch.
- Age: 5 years: dust and leaves on the lid, spider threads in the grille, green drip line under the hose. 20: chalky yellowed front on the sun side, rust from the base pan's drain holes and screw heads, bent and white fins at child
  height, tape unrolled and hanging, hose split. 40: replaced; the old pipe hole filled with putty, four lighter marks on the wall. August: a reed blind or a silver sun board over it, running, wet ground.

**Bicycle shelter サイクルポート.** 1.9-2.1 m deep, 2.0-2.4 m high, posts every 2-3 m [K; L: komeri, LIXIL]. New: aluminium 70-90 mm posts, arched arms, curved polycarbonate sheets clamped in rails. Old, right for these blocks: 48.6 mm
steel tube or square tube, corrugated polycarbonate (32 mm waves, 9 mm deep) hooked to the purlins with capped bolts on every fifth wave [K]. Post foot in a concrete plug or on a plate with 4 anchors; gutter with end caps and a
bent pipe. Light **comes through** the roof. Age: sheet yellow-brown, algae and leaves in the lower third, one sheet replaced and clearer, one cracked corner; rust ring at the foot (first 100 mm) and at welds; resident number stickers, a paper about abandoned bikes.

**Garbage point ゴミ集積所.** One for 5 or more households [V, Saitama City]; cage 1.2-1.8 x 0.6-0.9 x 0.8-1.2 m [V as range]. Folding cage [K]: 20-25 mm tube, 3-4 mm wire at 50 mm, two-part lid with gas strut or chain, folds
against the wall, drop bolts. Net [K]: 2 x 3 m or 3 x 4 m, holes under 5 mm, blue, green or yellow, lead rope in the hem, held down with bricks or bottles; at dusk folded over a pipe, a wall or a hook, never a neat roll. City board
with days, a hand-written page in a plastic sleeve. Age: cage rusts at the lower frame and hinge, one bent corner; dark stain and scrub marks on the ground; net grey with torn holes tied with string.

**Mailbox.** Box 300-350 x 120-200 x 350 [V as range]. In this order: slot unit in the gate wall or gate pillar 機能門柱 (200-250 x 150 x 1,200-1,400 with intercom, lamp, blank name plate [V]); box screwed to wall or fence; box on a post (few).
Parts [K]: slot flap 230-260 x 30-40 with a spring pin, lid with drip edge, cam lock with dial or key, magnet, stop strap, 2 mm gap round the door. Age: dull thumb zone and scratches on the flap, rust at the hinge pin, faded sticker
"no flyers" (own words), a flyer sticking out, tape over the old name.

**Bench and stone trough.** Bench 1.5-1.8 x 0.5-0.6 x 0.8, seat 400-430 mm [V, K]: two or three cast or welded frames on anchored plates, slats 90-120 x 30-40 mm of hardwood or recycled plastic, radius 4-6, gap 10-15, two countersunk stainless
screws per crossing, armrest in the middle against lying down. Age: silver-grey top faces, darker end grain, polished front edge, splits from the screws, bird droppings, gum. Trough: granite 花崗岩 with 2-5 mm grains, sawn or flame-finished faces, 5-10 mm arris,
20 mm joint, white lime streaks under the drain hole, moss in the lower 50 mm on the north side.

**Laundry stand 物干し台.** 2.4 x 0.5 x 1.7 m [V]. Two 15-20 kg concrete or water-filled feet, telescopic stainless posts with a clamp, arm with 2 to 4 hooks; 32 mm stainless poles 2.4-4 m [K]. On it: a **folding pinch hanger** 700 x 350 with
20 to 40 pegs, thick shirt hangers, big pole pegs, a bath towel 600 x 1,200. In August at 18:30 most washing is in: empty hangers and pegs, one forgotten towel. Cloth: 2-3 mm, hem, weight in folds, never flat.

**Gas and hot water.** 50 kg bottle about 370 x 1,300-1,450 [V as range], 20 kg about 310 x 880 [K]: grey, seam round the belly, foot ring, valve hood with openings, red letters LPガス and 燃, painted owner's mark (invented), test date, yellow-black
hoses to an automatic changeover regulator on a wall bracket, meter beside it, **one chain per bottle** at two thirds height, flat concrete slab. Wall heater 350 x 530 x 170 [V], pipe cover below it. Heat pump set: tank 600 x 1,810 x 680 and
outdoor part 799 x 672 x 299 [V]: always **two** boxes.

**Small ones.** Wheel stop: two concrete blocks of 600 x 120-150 x 100-120 per bay, or one bar of 1.6-1.8 m [V for "2 per bay or one bar", K sizes; L monotaro, cainz]; two anchor bolts, two small reflectors each, tyre rubber on the
front edge, one block cracked or turned. Lock plate: flat steel flap about 1.0 x 0.6 m [V] with a hinge along one side, a motor box, checker plate, yellow edge rubbed bare in two tyre tracks. Extinguisher box: 0.3 x 0.25 x 0.6 m on a post or pole [V]: door with
gasket, window, magnet, number sticker, sun-bleached to pink on the south side. Crate for 20 large bottles about 445 x 365 x 315 [K]: 3 mm walls, ribs, hand slots, stacking rim. Foam box: 20-25 mm walls, beads visible at broken corners. Pallet
1,100 x 1,100 x 144 [K]. Shed: 1.5 x 0.7 to 2.2 x 1.3 m, painted steel, two or three sliding doors, 4 to 6 levelling bolts on concrete blocks, tie-down anchors [K; L Yodoko, Inaba]. Red 18 l kerosene can: red in Kanto [K].

**Sources.** [V]: https://panasonic.jp/aircon/products/CS-222DJR/spec.html , https://panasonic.jp/ecocute/products/HE-Y37LQV/spec.html , https://www.sunrefre.jp/gas/brand/rinnai/list-kabe/set/RUX-A2406W-E_MC-145V(A)/ ,
https://www.city.saitama.lg.jp/001/006/010/003/p002021.html , https://www.city.atsugi.kanagawa.jp/material/files/group/4/gaitousyoukakiyoukou.pdf (as cited in the two research files, not opened again).
[L], open these first: https://dl.mitsubishielectric.co.jp/dl/ldg/wink/ssl/wink_doc/m_contents/wink/RAC_IM/dg79a0anh02.pdf , https://kadenfan.hitachi.co.jp/support/raj/item/docs/ras_xk2526s_a_sue.pdf , https://airpika.jp/contents/?p=106 (pipe tape and
how it ages), https://www.komeri.com/contents/reform/details/cycle_01.html , https://assets.lixil.com/content/dam/lixil-assets/manual/oldext/189912/TOS00352.pdf , https://www.seikatsu-do.com/exterior/barn/yodoko/ESF-1507A/ ,
https://www.monotaro.com/s/c-78534 (wheel stops), https://www.cainz.com/contents/pro/dustbin.html (garbage cages), https://www.pref.niigata.lg.jp/sec/shobo/1203872498765.html (gas bottles at houses), https://patents.google.com/patent/JPS5942330Y2/ja (bottle crate), https://jp.misumi-ec.com/vona2/detail/223000728666/ (extinguisher box).

## 3. The strongest examples

- **Tokyo izakaya alley, 80.lv breakdown** [O] https://80.lv/articles/breakdown-turning-real-life-tokyo-izakaya-alley-into-3d-environment : almost every thing near the ground is weathered; the shutter has two states (daily friction, long closed with rust); crates in two
  colours scattered by chance; leak and grime decals on walls and pipes; the AC fans turn; clutter tells who works there. The article gives no triangle or texel numbers.
- **Released games** [K, from memory, no picture opened for this file]: *Ghostwire: Tokyo* (outdoor units, meters, pipes, cages as one connected system on the wall), *The Last of Us Part II* and *Half-Life: Alyx* (soft bevels that catch a line of light, clear steps in roughness between paint, bare metal, rubber and dust),
  *Silent Hill f* (Japanese small-town yards, damp, layers of use), *Like a Dragon* (density and right Japanese print). Disprovers must open real pictures before they cite these.
- **Portfolios and packs to compare with, never to copy** [L]: https://blendermarket.com/products/japanese-air-conditioner---cux637 , https://forums.unrealengine.com/t/synthora-japanese-street-props/2876761 , https://superhivemarket.com/products/japanese-back-alley-props-pack .
- What the best share: silhouette with sag and play; every edge 2-4 mm round with weighted normals; three or more roughness levels in one object; dirt that follows water and hands; **connections** (pipe, bracket, screw, cable, wet patch) so that nothing merely stands there.

## 4. Today against the bar (worst first)

Pictures in `Captures/world/unity/`; boxes in pixels of the original picture. `seat` = `Iwatsuki_Day/scooter/..sc_seat_view_1920x1080`, `saddle` = `Iwatsuki_Day/bike/..bike_saddle_view_1920x1080`, `plaza` = `Iwatsuki_Day/views/..gr_plaza_trees`. Sheets = `Captures/world/fill/streets_kit_r1_{0,1}.png` (early previews; the shapes in the code are still these).

1. **The most frequent thing in the family is not in the family.** 248 AC units are drawn by `buildings.py: acunit()`: a sharp box, a black hole 45 mm deep, 7 bars, no fan, no fins, no feet channel, no drip. `saddle` 85-225 / 135-225. Sceptic: "a washing machine drawn by a
   child". The better kit unit (`streets_small.ac_unit`, 916 triangles) stands 6 times.
2. **No material anywhere.** 18 of the 37 kit pieces have no surface picture at all, 5 more only on their concrete feet, and timber, granite, lattice and print have no normal map; paint, plastic and steel differ only by colour and one smoothness number. Bin `seat` 1345-1525 / 78-265 and barrel 1283-1368 / 22-145 look like the same clay. From `reg()` in F and S and `streets_lib.REG`.
3. **The folded garbage net is a stack of green slabs**, opaque, stepped, one even green. `Iwatsuki_Day/walk/..walk_006` 680-773 / 327-353. `garbage_net()`: 12-sided rolls, `IW_Prop_NetGreen` without a picture.
4. **Light frames round wheel stops in shade.** The skirt that should darken the ground is lighter than the asphalt in the car's shadow and hides its grain. `seat` 735-810 / 385-415 and 1028-1052 / 385-415. From `contact_shadow()`; `IW_Contact_Shadow.mat` is the Standard shader in Fade mode, queue 3000.
   Likely cause, not proven: it gets no sun shadow and still returns the sun's highlight. The same skirt sits under 393 pieces; `Iwatsuki/ContactShadow` (multiply, merged) exists and can only darken.
5. **Bicycle shelter**: the largest family piece on both walks is a dark flat slab on thin posts; no light through the sheet, no bolts, no fall of leaves, bikes are bare outlines. `Iwatsuki_Evening/views/..st_lane_dark` 0-295 / 163-213 and 0-268 / 323-500. `bicycle_shelter()`: zigzag of 8 to 36 quads, opaque `IW_Prop_Roof`; bikes `lite=True`.
6. **"Granite" reads as old timber.** Upright stripes like planks on one side, a lying grain on the other. `Iwatsuki_Evening/views/..st_shop_doll` 118-289 / 346-525, `plaza` 269-353 / 246-267. `IW_Prop_Granite` = `Streets_Concrete_Color` tinted, no normal map, run-off stripes of `Iwatsuki/Prop` on top.
7. **53 mailboxes, one shape**, always on a thin post, one directly in front of an apartment house's own name sign. `saddle` 1850-1915 / 55-110 (`pr_mailbox_020`). Layout `fill_u2.py` + `mailbox()`.
8. **40 blue or green barrels**, one shape, no downpipe. `seat` 1283-1368 / 22-145. Fits any game in any country; the code itself says that the hose to the downpipe is not modelled.
9. **26 hose reels and no tap at any house** (searched the generators in `Tools/world`: only the barrels' own small tap and those of the café). The hose is a smooth yellow cushion with 7 waves. Sheet 0, `HoseReel`. `hose_reel()`.
10. **Lock plate = a yellow brick on a grey board**, 24 triangles, 2 m from the seat at the rental scooters' port A. `seat` 1355-1545 / 640-760. `lock_plate()`.
11. **Bench**: even orange slats without end grain, screws, splits or grey; all 11 the same; at night a black cut-out. `plaza` 574-726 / 260-327; `Iwatsuki_Night/views/..li_plaza` 530-675 / 285-360. `bench()`, `Fill_Wood` 1024 without normal map.
12. **Washing**: four rectangles in four pure pastels, shirts are flat 12-point outlines 4 mm apart; no pinch hanger, the most Japanese part. Sheet 1, `LaundryPole_B`; 11 materials for one piece. `laundry_pole()`.
13. **Everything is new and complete.** No sticker, number, tape, dent, missing screw, or thing put down by a person on any piece except the bucket corner. Sheets 0 and 1, all rows.
14. **Extinguisher box**: one red from top to foot, no door gap, no window. `Iwatsuki_Day/views/..st_lane_corner` 588-633 / 288-387. `fire_ext_box()`, 206 triangles, 0.9 m from the road edge.
15. **Cat bottles** are opaque grey plastic: a pale smudge at 6 m. Same picture 115-150 / 335-358. `IW_Small_Pet` is not transparent.
16. **Crates**: lattice as a cut-out on a sheet without thickness; at a flat angle the wall vanishes. Sheet 0, `Crates`. `crate()` + `Fill_CrateSide`.
17. **Foam boxes and cartons behind the kitchen** are black lumps in the evening. `st_lane_dark` 795-958 / 368-423. White foam must be the brightest thing in a dark lane; check what covers or darkens it (corner darkening of `streets_ao.py`, probe).
18. **No detail step beyond LOD1**: 19 kinds have one model for all distances; thin parts (wires 3 to 9 mm, louvres) flicker under the 240-row grain from about 8 m.
19. **Gas bottles** without any lettering, seam or meter; the chain is a smooth 4-sided tube round both bottles. `gas_cylinders()`.

## 5. Build list (in order of gain)

**One rule for all.** One opaque material per piece, plus at most one cut-out or clear one. Sets: **YardA** 2048² (painted steel, aluminium, plastic: AC, mailbox, box, bins, cage frame, meters, plates; all print and stickers), **YardB** 1024² (timber, granite, concrete, foam, cloth, rope, rubber),
**YardC** 1024² with alpha (weld mesh, net, lattice, wire guard for LOD1+). Maps: colour, normal, mask (smoothness, metal, occlusion, wear). About 15 MB with mips if colour and mask are BC1, normal BC5, alpha BC7 (2048² at 2.7 + 5.3 + 2.7, 1024² set 2.7, alpha 1.3), and the `Fill_` pictures CrateSide, FireExt, WeldMesh, Warn, Produce and Wood (where nobody else uses them) go.
**Density:** 1,024 px/m on hero fronts and print, 512 px/m elsewhere, 256 px/m on backs and undersides. **Bevels:** sheet steel 1.5-3 mm (folded edge R 3-5), plastic 3-6, timber 4-6, stone 5-10; two segments at LOD0, weighted normals; no sharp edge on any part over 20 mm.
**LODs:** LOD1 about 35 % from 6-8 m, LOD2 about 10 % from 18-22 m; wires under 5 mm become picture at LOD1 and tone at LOD2. **No skirt of their own:** delete `contact_shadow()` / `ring_shadow()` from all pieces and let the merged builder shadows do it (saves 393 slots, repairs fault 4).
**Variation:** three wear states (5, 20, 40 years) as UV shifts in the set, tint per place; never two of one kind and state within 25 m.

| # | What | Triangles LOD0 / 1 / 2 | Variants | Geometry | Picture |
|---|---|---|---|---|---|
| 1 | **AC unit, from nothing** (one model for A, C and the station) | 3,200 / 900 / 180 | small 675 and large 800; feet blocks, wall bracket, balcony; blind or sun board on 1 in 5 | case with laps, bell-mouth, guard rings, turnable fan, service cover, valves, feet, blocks, taped pipe or duct, drain hose | fins, screws, rating plate (invented), rust at feet, chalking, wet patch as decal |
| 2 | **Bicycle shelter, from nothing**, without bikes (these come from `cycles`) | 4,500 / 1,300 / 300 | old tube + corrugated, newer aluminium + curved sheet; 3.6 / 4.2 / 4.8 m | real waves (32 x 9 mm, 4 points per wave) near, bolts with caps, gutter, pipe, foot plugs | sheet lets light through (own clear material, both sides), algae, leaves, one newer sheet, number stickers |
| 3 | **Garbage point, from nothing** | cage 2,600 / 700 / 150; net 1,800 / 500 / 120; board 300 / 80 / 20 | cage open, folded, full height; net on wall, over a pipe, heaped; blue, green, yellow | frame, hinges, lid chain, drop bolts, wires near; net as sagging layers with a rope hem, brick and two bottles on it | wire mesh and net holes with alpha, stains, city board with invented wording |
| 4 | **Mailbox: three ways of mounting, from nothing** | pillar 1,500 / 420 / 90; wall box 900 / 260 / 60; post 1,000 / 280 / 60 | 5 boxes x 3 states; flyer in 1 of 4 | slot, flap, door gap 2 mm x 6 mm deep, lock, drip edge, intercom, lamp | brushed or painted steel, worn flap, tape, stickers; name plate blank or two invented family names if the lead agrees |
| 5 | **Bench and trough, from nothing** | bench 2,400 / 700 / 150; trough 900 / 250 / 60 (plants: thread B); block bench 700 / 200 / 40 | grey hardwood, brown recycled plastic; 3 states | slats with rounded ends, screws sunk, cast frame, anchor bolts, one slat replaced; chipped arris on the stone | grain with cracks and end grain, granite with 2-5 mm crystals, lime, moss, gum |
| 6 | **Tap corner, new** (replaces BucketCorner, stands with every hose reel) | 2,200 / 600 / 130 | concrete post, brown post, tap on the wall | post, two taps, basin with grating, real hose loops (tube 15 mm, sagging coils), bucket with ladle, brush, bamboo broom | wet ring, lime, moss at the foot |
| 7 | **Laundry stand, rebuilt** | 2,800 / 800 / 180 | empty with pegs; one towel; towels + pinch hanger; futon | hooks, clamp collars, pinch hanger with pegs, cloth 3 mm with hems and gravity folds (simulate in Blender, keep the mesh) | weave, faded stripes, printed towel (own pattern); material names must still start `IW_Fill_Towel` / `IW_Fill_Shirt` (`kit_cloth` in `iwatsuki_smalllife.json`) |
| 8 | **August at a house, new**, instead of 35 barrels, 4 pallets, 2 tyre stacks | 300-1,200 each, LOD1 30 % | school morning-glory pot (blue plastic, rings; plant from B); red kerosene cans under the eaves; stacked delivery foam boxes (invented name); half-dried paddling pool over a fence; insect net and cage; tricycle; cool box; fireworks bucket with burnt sticks | full shapes | print, sun-bleached plastic |
| 9 | Lock plate and wheel stop, from nothing | 700 / 200 / 40; 260 / 90 / 24 | plate up, plate down; block pair, bar, one cracked | flap, hinge, motor box, checker plate edge; blocks with bolts | tyre tracks to bare steel, rubber, faded reflectors |
| 10 | Extinguisher box, crates, foam boxes, shop rack | 900 / 260 / 60; crate 900 / 250 / 40; box 250 / 80 / 24; rack 2,200 / 600 / 140 | box on post, wall, pole; crates 3 colours, full, empty, upside down as a seat | door gap, window, hood; crate walls 3 mm with ribs near; lids with a lip; fruit and vegetables as round shapes | number sticker, print of invented breweries and markets, broken foam beads |
| 11 | Sheds, bins, gas set, heat-pump set, gate light, carport, umbrella stand, rack, barrel, bottles, pallets, tyres, tarp | 400-1,800 / 30 % / 8 % | shed: 3 sizes, 3 states; gas 2 x 50 and 2 x 20 kg; bottles clear with water line | shed doors with handles, levelling bolts on blocks; meter and regulator; tank **and** outdoor part | labels, rust at the lowest 80 mm, dents |

**Cost.** Slots about 2,200 -> at most 700. Triangles at LOD0 rise to two to three times; the target with three levels is at most +20,000 on an average view (a target, not a measurement: the lead measures it). Colliders stay as in `Prop_Colliders.json`; new pieces without a collider only outside walking width; `check_clearance.py`, `check_walkable.py` run again.
**Keep:** the kit names (lists in `check_clearance.py`, `nature_ground.py`, `IwWorldBuilder.LightPools.cs`, `StationBuilder.Higashi.Wear.cs` use them), `IW_Fill_LampGlass` (the baked porch light looks for it), `IW_Fill_Tarp`, `scenery_world.py` uses sheds, barrel, pallets, tarp, laundry and wheel stops for the train windows.

## 6. Sceptic's checklist

At 0.5 m (day): 1. Can you name the material of every part without knowing the object? 2. Does every edge over 20 mm carry a thin line of light? 3. Do doors, lids and flaps have a real gap with depth? 4. Is every screw, hinge, valve and strap where the
part would fall off without it? 5. Is all print sharp, right Japanese, invented? 6. Is there a trace of a hand (worn flap, bare edge, tape, sticker)? 7. Does cloth, net and hose have thickness and weight?
At 1.5 m (day and evening): 8. Does the AC unit show fan, guard, fins, pipe, drain and feet? 9. Does each piece connect to its house (pipe, bracket, chain, tap, downpipe)? 10. Does granite look like granite, timber like timber? 11. Is there rust only where water stays and
paint is broken? 12. Are smooth, dull and dusty zones visible on one object? 13. Is the contact with the ground dark in sun **and** in shade, without a frame? 14. Is there a tap within 2 m of each hose reel? 15. Is the net full of holes, and can you see through the cage?
At 5 m: 16. Does the shelter roof let light through by day and glow under a lamp? 17. Are two neighbours of one kind clearly different? 18. Does the washing hang? 19. Does nothing look like a stock prop of an American yard (drum, pallet, tyre)? 20. Would a photograph of a Saitama lane in August have it there?
At 25 m: 21. Is the outline still right, without flicker of wires? 22. Is no change of LOD visible while walking? Evening: 23. Is white foam, towel or ivory paint still lighter than the wall behind it? Night: 24. Do clear, chromed or wet parts pick up the nearest lamp, and nothing else shine? 25. Is no hero piece a pure black cut-out beside a lamp?
**Measured:** 26. texel density 1,024 (fronts, print) / 512 px/m within 15 %? 27. At most 2 materials (3 with light or clear part)? 28. LOD0 / 1 / 2 exist, within 10 % of the table? 29. No doubled, loose or inside-out faces, no parts deeper than 5 mm in each other? 30. New textures at most 15 MB, no `IW_Contact_Shadow` slot left, same collider boxes, same seeds give the same files?

## For the lead to decide

1. **AC unit, wall heater, meters, heat pump:** thread A draws them (248 units). Best: `yard` builds one kit model, thread A calls it from `buildings.py` instead of `acunit()`. Needs a message to A before either starts; instancing or merging has to be measured (248 x LOD0 = 0.8 M triangles if everything were near).
2. **Owners:** `RecycleCage`, `TrashBin`, `TrashBin_B` belong to no family; they should come here. `AddressPlate` should go to `signs`.
3. **Layout:** fewer barrels, pallets, tyres and mailbox posts, new August things. That changes `fill_u2.py` / `fill_small.py` and the layout file, which the lead owns.
4. **Skirts:** remove `IW_Contact_Shadow` from the kits and take `Prop_WheelStop` out of `NoContactKits` (`IwWorldBuilder.LightPools.cs`). Needs one check in the engine.
5. **Obon things** (cucumber horse, aubergine cow, white lanterns, 13 to 16 August) would say "August" more strongly than anything else, but they are about the dead: that is close to story, so Melvin decides. Not in the build list.
