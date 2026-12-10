# Streets owner: fill pass U2 (2026-12-09)

# Round 1

Scope: PLAN.md "streets" table (all 34 FBX of the table: 30 kit names + the `_B` variants), the two new wall kinds and the new lot
use `parking_pad`. RESEARCH_U2.md arrived during the round; its colour / state rules that were cheap to follow are in (section
"Research applied").

## Files

| File | What |
|---|---|
| `Tools/world/blender/streets_fill.py` (new) | the builders, materials (`IW_Fill_*`, `IW_Fence_AluBars*`, `IW_Fence_Bamboo*`, `IW_Lot_PadConcrete`), `FillKit` (LOD hook), `plan_instance()` (colour / text swaps), `merge_registry()`, albedo report, contact sheets |
| `Tools/world/textures/streets_fill_textures.py` (new) | 22 procedural textures `Assets/Iwatsuki/Art/Textures/Streets_Fill_*` (signs with Noto CJK, wood, weld mesh, crate lattice, produce, pad concrete + normal, bamboo + normal, aluminium bars) |
| `Tools/world/blender/streets_kit.py` | `kit_defs()` includes `streets_fill.kit_defs()` (like `streets_cars`); `plan_instances()` calls `streets_fill.plan_instance()` for the fill kits |
| `Tools/world/blender/streets_world.py` | `build_wall`: kinds `aluminium_fence`, `bamboo_fence`; `build_lots`: use `parking_pad`; imports `streets_fill` so the materials are registered |
| `Tools/world/blender/streets_build.py` | runs `streets_fill_textures.main()` after the car textures |

Run on its own (what I did; does not touch the world chunks or other owners' files):
`/home/user/bpyvenv/bin/python Tools/world/blender/streets_fill.py [--tex] [--sheet] [--only Prop_A,Prop_B]`
= `streets_kit.build(only=<fill kits>)` (writes the FBX, merges `Prop_Colliders.json`, rewrites `Prop_Instances.json` from the current
layout) + merge of the fill materials into `Tools/world/materials/streets.json` (other entries untouched; now 247 materials).
The full `streets_build.py` builds them too (kit_defs hook) and writes the same registry entries.

## Kit pieces (origin = footprint centre at ground, front -Y, metres; LOD0 / LOD1 triangles)

All bevelled (5-30 mm chamfers on boxes via `bev_box` / `obox` / `beam`), round parts smooth, flat panels flat (rounded boxes use
per-edge smooth flags: only the corner arcs are smooth). Contact-shadow strips (`IW_Contact_Shadow`, as U1) under grounded pieces.

| Kit | Size w x d x h | LOD0 | LOD1 | What |
|---|---|---|---|---|
| Prop_Shed | 1.6 x 0.9 x 1.9 | 792 | - | steel 物置: channel base, ribbed sides / back, two sliding doors on rails (rear one 18 mm behind), pressed ribs, handle plates with recess + key, roof sloping back with drip lips, beige |
| Prop_Shed_B | 2.2 x 1.3 x 2.1 | 856 | - | same, grey-green |
| Prop_Carport | 2.7 x 5.0 x 2.38 | 608 | - | posts on +X with base covers and knee braces, beam, front and end frames, 6 rafters, polycarbonate roof (`IW_Fill_Polycarb`, `transparent` 0.35), U gutter + downpipe; all roof parts above 2.2 m |
| Prop_LaundryPole | 2.4 x 0.5 x 1.7 | 596 | - | two concrete bases, telescopic stainless uprights with collars, T heads with hooks, two poles with caps |
| Prop_LaundryPole_B | same | 1 276 | 356 | + 4 towels folded over the front pole, 2 shirts on hangers on the back pole |
| Prop_TrashBin | 0.45 x 0.4 x 0.65 | 388 | - | 45 L: tapered rounded body, rim, domed lid with overhang + grip, side handles, hinge; blue |
| Prop_TrashBin_B | 0.55 x 0.5 x 0.85 | 596 | - | 70 L, + wheels and axle; green |
| Prop_RecycleCage | 1.5 x 0.8 x 1.0 | 432 | - | square-tube frame, welded mesh panels (cut-out `Streets_Fill_WeldMesh`, 50 mm cells), framed mesh lid with handle and hinges; empty (dusk) |
| Prop_Scooter | 0.65 x 1.7 x 1.1 | 1 580 | 441 | 50 cc: 10-inch tyres + rims, fork, fender, leg shield, floorboard + mat, rear cowl, seat, handlebar cover, headlamp, grips, mirrors, engine unit, muffler, carrier, tail lamp, side stand; leans 6 deg onto the stand; white |
| Prop_Mailbox | 0.35 x 0.2 x 1.2 | 286 | - | base plate, square post, box with rounded lid, slot + flap, door seams, key; no name; silver |
| Prop_HoseReel | 0.5 x 0.3 x 0.5 | 712 | - | A side frames, carry bar, drum with wound hose (bumpy lathe), crank, loose hose with nozzle |
| Prop_Crates | 0.45 x 0.35 x 0.9 | 802 | - | three bottle crates (yellow / red / yellow, cut-out lattice sides, solid rim, 4 x 5 dividers), 7 empty bottles in the top one |
| Prop_TireStack | 0.65 x 0.65 x 0.8 | 1 428 | 398 | five tyres (lathe cross-section with bead, sidewall, tread), slightly off-centre |
| Prop_Pallets | 1.1 x 1.1 x 0.58 | 1 064 | 296 | four block pallets (deck boards, stringers, 9 blocks, bottom boards), lower two grey-weathered, slightly turned |
| Prop_BlueSheet | 1.8 x 1.2 x 0.8 | 1 142 | 198 | lumpy heap under a blue tarp with a hem to the ground, three ropes, an old tyre and a concrete block as weights |
| Prop_UtilityBox | 1.0 x 0.5 x 1.3 | 466 | - | 地上機器: plinth, cabinet, two doors 3 mm proud over dark seams, handles, louvres, hipped lid, yellow 危険 / 高電圧 plate |
| Prop_HydrantSign | 0.4 x 0.1 x 2.6 | 224 | - | 消火栓 (red, vertical text) over 駐車禁止 / 火の用心 on a grey pole with cap, clamp bands, steel back |
| Prop_FireExtBox | 0.3 x 0.25 x 1.0 | 206 | - | red box with hood on a square post, door face 消火器, handle |
| Prop_Bench | 1.8 x 0.6 x 0.8 | 892 | - | three steel frames (middle one with an armrest), 5 seat slats + 3 back slats, wood texture |
| Prop_Bench_B | 1.8 x 0.5 x 0.45 | 106 | - | chamfered granite-finish block on a recessed plinth |
| Prop_SteelBollard | 0.12 (0.2 flange) x 0.85 | 312 | - | stainless 114 mm, flange, dome cap, white reflective band |
| Prop_BusStop | 2.0 x 0.6 x 2.4 | 808 | - | weighted round base, white pole, round plate 本町二丁目 / バス停 (both faces, facing along the road), timetable box 時刻表 under glass; 1.2 m bench on +X; no operator |
| Prop_PhoneBooth | 0.9 x 0.9 x 2.2 | 662 | - | plinth, corner posts, glass on 4 sides (`transparent` 0.22), kick panels, door stiles + handle, 公衆電話 header on 4 faces (`night_only_emission`), ceiling light (night only), shelf, phone, directory shelf |
| Prop_SmokingStand | 0.4 x 0.4 x 1.0 | 442 | - | weighted base, stainless column, dished top with ash pan, 喫煙所 plate (both faces) on a stalk |
| Prop_PoleClock | 0.6 x 0.3 x 3.5 | 706 | - | granite plinth, tapered pole with collars, double-faced clock (hands at 6:40, the evening scene time), bezels, finial |
| Prop_Nobori | 0.45 x 0.4 x 2.6 | 268 | - | water-tank base, pole, top arm, waving 0.44 x 1.8 m flag (front + back), pole rings; 営業中 |
| Prop_Nobori_B | same | 306 | - | steel cross foot instead of the tank; 氷 |
| Prop_ABoard | 0.5 x 0.4 x 0.9 | 272 | - | two framed boards hinged at the top, face いらっしゃいませ / 営業中 / 本日のおすすめ / 冷たい飲み物 both sides, stay chain |
| Prop_ShopRack | 1.2 x 0.5 x 1.1 | 512 | - | steel rack, three stepped sloping shelves, 8 cardboard boxes of produce (tomato, cucumber, eggplant, peach atlas), price cards, a potted plant |
| Prop_WheelStop | 1.6 x 0.15 x 0.12 | 132 | - | concrete trapezoid with chamfered ends, two anchor pins, two yellow reflective strips |
| Prop_SaleSign | 1.2 x 0.1 x 1.6 | 148 | - | two galvanised posts with caps and brackets, 1.2 x 0.9 board 売地 / 現地, steel back; no phone number |
| Prop_RopeFence | 3.0 x 0.26 x 0.7 | 720 | - | three striped posts on rubber bases (ends at +-1.5 m: sections join post on post), yellow-black rope sagging |
| Prop_EntranceLight | 0.2 x 0.2 x 1.3 | 312 | - | 門灯: bronze base plate and post, lantern with warm frosted glass (`IW_Fill_LampGlass`, `night_only_emission`), corner bars, hipped cap, finial |
| Prop_WaterBarrel | 0.6 x 0.6 x 0.9 | 940 | - | barrel with two ribs on three concrete blocks, lid with handle, inlet socket, tap; blue |

Range: LOD0 106-1 580 tris (all <= 3 k); the five over 1 k have a `<name>_LOD1` in the same FBX at 17-28 % (builder at LOD 1 =
fewer sides / boards / cloth rows, then a decimate to 28 % when still over 30 %). Pieces under 1 k export one object named like the
kit (as the U1 pieces).

Variants by material swap (`Prop_Instances.json`, from layout `color` / `text`, else `variant` cycles the options):

| Kit | Field | Options (default first) |
|---|---|---|
| Prop_Shed / _B | color | beige / green / grey (default _B green) |
| Prop_TrashBin / _B | color | blue / green / grey (default _B green) |
| Prop_Scooter | color | white / red / grey (= black, silver) / blue |
| Prop_Mailbox | color | silver / ivory / grey / brown (never red, RESEARCH_U2) |
| Prop_Carport | color | silver / bronze |
| Prop_UtilityBox | color | green / beige |
| Prop_WaterBarrel | color | blue / green |
| Prop_Nobori / _B | text | 営業中 / 氷 / 冷やし中華 / 大売出し (default _B 氷) |
| Prop_SaleSign | text | 売地 / 管理地 (管理地 / 立入禁止) |

Colliders (`Prop_Colliders.json`, U1 `footprint_collider`, mesh bounds clipped to 2.2 m): carport = the post line only (0.3 x 5.0, the
roof is above 2.2 m), laundry pole = the whole 2.48 x 0.4 stand, nobori = pole + flag 0.65 x 0.34, hydrant sign = 0.4 x 0.14 (panel
bottom 1.78 m), rope fence = 3.25 x 0.26 (a barrier, as meant).

## Walls and lots (streets_world.py; not run by me on the world, tested on a test scene)

- `aluminium_fence` (縦格子, default 1.2 m): concrete footing 0.12 x 0.1, bottom and top rails 35 x 40 mm, cut-out bar infill
  `IW_Fence_AluBars` (25 mm bars at 100 mm, 1.2 m tile), 60 mm posts every 2 m over the rail joints. `color: "bronze"` on the wall gives
  `IW_Fill_AluBronze` + `IW_Fence_AluBarsBronze`. About 30 tris per 2 m.
- `bamboo_fence` (竹垣, default 1.5 m): 30 mm screen of split culms (`IW_Fence_Bamboo`, 29 mm culms with nodes, normal map), three rows of
  battens on both faces, split-bamboo top rail, round posts every 1.8 m. About 120 tris per 1.8 m.
- lot use `parking_pad`: one face at lot level + 5 mm (like plaza), `IW_Lot_PadConcrete` (broom finish, oil stains, dark 18 mm
  contraction joints every 3.6 m, normal map), UVs in metres along the first outline edge so the joints run with the pad.
- Existing kinds and uses are unchanged. Test render: `Captures/world/fill/streets_walls_r1_{a,b,c}.png` (pad, both fences, carport,
  shed, scooter, A-board, bin, wheel stop on a test scene; `/tmp/filltest/test_walls.py`, not in the repo).

## Albedo means (sRGB, texture mean x tint; cut-outs alpha-weighted)

Big / common surfaces: ShedBeige 0.62, ShedGreen 0.56, ShedGrey 0.59, Alu 0.61, AluBronze 0.41, Stainless 0.61, Mailbox 0.60 (ivory
0.75, grey 0.37, brown 0.38), BinBlue 0.50, BinGreen 0.44, BinGrey 0.57, FrameGreen / MeshGreen 0.41, UtilityBox 0.59 (beige 0.65),
WoodPallet 0.53, WoodGrey 0.48, Tarp 0.48, BenchWood 0.46, BenchFrame 0.46, BusBase 0.49, BoothFrame 0.61, RackGrey 0.60, Cardboard
0.57, Produce 0.39, CrateYellow 0.58, CrateRed 0.38, BarrelBlue 0.48, BarrelGreen 0.41, HoseGreen 0.43, FireRed 0.34, ScooterRed 0.35,
ScooterGrey 0.45, AluBars 0.59, AluBarsBronze 0.36, Bamboo 0.58, BambooPole 0.47, PadConcrete 0.58 (IW_Lot_Concrete is 0.59).

Small, lighter than 0.6 on purpose (real white / pale things, a few % of a view): sign faces (Hydrant 0.61, BusSign 0.71, Timetable
0.85, SaleSign 0.76, ABoard 0.72, Smoking 0.73, Clock 0.85, Nobori 0.51-0.88), towels / shirt 0.68-0.81, ScooterWhite 0.79 (research
caps white at 0.8), ScooterBlue 0.71, MailboxIvory 0.75, Rope 0.79, NoboriBase 0.65, BoardWhite 0.87, Polycarb / BoothGlass
(transparent). Small and dark on purpose: TyreOld 0.14, ScooterSeat 0.14, Ash 0.24, Bottle 0.27, ShedDark 0.30 (base channel and
rails). Emissive at night only: BoothHeader, BoothLight, LampGlass (warm 1.0 / 0.76 / 0.46).

## Renders

`Captures/world/fill/streets_kit_r1_0.png`, `_1.png`, `_2.png` (Cycles, 240 x 180 tiles, every piece), `streets_kit_r1_0_lod1.png`
(the five LOD1 meshes), `streets_walls_r1_a/b/c.png` (960 x 540 test scene). Checked: Workbench sheets with back-face culling (no
holes) and a closed-component signed-volume test over every exported mesh (0 inverted; the carport gutter was inverted and is fixed).

## Research applied (RESEARCH_U2.md)

Garbage cage empty at dusk (section 7), mailbox colours without red, carport silver / bronze, utility box grey-green / beige, scooter
blue, aluminium fence bronze option, sheds beige / grey-green, nobori summer texts, 売地 / 管理地 without phone, bus stop with weighted
base and timetable, wheel stop 1.6 m bar.

## For the lead (Unity)

- New registry fields used: `transparent` (IW_Fill_Polycarb 0.35, IW_Fill_BoothGlass 0.22), `night_only_emission` (IW_Fill_LampGlass,
  IW_Fill_BoothHeader with emissionTex, IW_Fill_BoothLight), `cutout` (IW_Fill_MeshGreen, IW_Fill_CrateYellow / Red, IW_Fence_AluBars*).
  Nothing new in the builder is needed beyond what U1 supports.
- Five FBX carry `_LOD0` / `_LOD1` objects (BlueSheet, LaundryPole_B, Pallets, Scooter, TireStack): the existing LOD import path (cars).
- No Light components anywhere; the gate lights and booth glow are emission only.
- Run `streets_build.py` (after buildings) for the final world so the new wall kinds / parking_pad lots of layout v6 get built.

## Known gaps / next round

- No "covered" scooter variant (research: grey cover); hose reel has one colour; no cream shed.
- Hydrant sign is the rectangular board type (red over white); the round-plate type is not made.
- Optional kits (Tricycle, UmbrellaStand, DrinkFountain, BicycleRack_Plaza) not made.
- The walls / pad were tested only on a test scene, not on the layout (other owners were editing; I did not run `streets_world.py`).
- `IW_Fill_GarbageBag` is registered but unused since the cage is empty (kept for a morning / bag variant).

# Round 2 (2026-12-09, review REVIEW_U2_1 "Streets")

Rebuilt with `streets_build.py` (all streets outputs, 2 min 6 s) on the layout current at that moment (the layout owner is editing in
parallel; the lead's ordered rebuild repeats it). 12 world chunks 602,915 tris; largest Streets_Poles 102,916 (budget 300 k).

| Item | Status | What |
|---|---|---|
| SHOULD 1 bay lines from the layout | done | `streets_world.bay_rows_from_layout()`: every `Prop_WheelStop` inside a `coin_parking` / `car_park` lot is the back of one bay; without stops the `Prop_LockPlate`s (stop = plate - 1.85 m along its facing, as `fill_u2.pass_lots`) or the cars (stop = car - 0.25 m - half the car) stand in. Stops are grouped into rows by axis (facing mod 180, 10 deg) and depth (1.2 m); the bay side is where the row's cars stand (else toward the lot centre). Side lines half a bay (median stop spacing, else 2.5 m) either side of every stop, merged between neighbours, from 0.7 m behind the stop to 4.3 m in front (5.0 m bay), clipped to the outline (an end line on the outline is pulled in up to 0.5 m). A lot with none of the three keeps the old first-edge rows (fallback). Deterministic (sorted, no random). On the current layout: origin coin park 5 lines, p3 car park 10, civic 2 x 20, r122s_11 6, r122s_13 5, p2nw_05 5, u2_024 6, u2_055 4: every stop has a line on both sides. Renders: `streets_bays_{coinpark_r122s11,coinpark_p2nw05,civic}_r2.png` (top-down, stops yellow, plates red, cars translucent blue) |
| SHOULD 2 IW_Ground_Base brighter | done | Own texture `Streets_Fill_GroundBase` (`streets_fill_textures.ground_base()`, 1024, normal map): large patches of compacted earth, grey gravel with dense stones, dry-grass / moss tinted earth, sparse stones and fine grain everywhere, tile 5 m (was 4). Re-registered in `streets_fill.py` over the streets_lib entry (same name, tint 0.88). **Mean albedo 0.303 -> 0.354 (+17 %)** (old: Streets_Dirt 0.370 x 0.82; new: 0.402 x 0.88), lead decision 15-20 %. `IW_Lot_Dirt` (Streets_Dirt) unchanged. Footstep surface still Grass |
| NICE 1 bench wood saturation | done | `IW_Fill_BenchWood` tint (0.84, 0.66, 0.46) -> (0.78, 0.66, 0.53): less orange, mean 0.46 -> 0.46 |
| NICE 2 plaza bicycle rack | done | `Prop_BicycleRack_Plaza` (streets_fill `bicycle_rack_plaza`): 8-bay galvanised front-wheel rack, 0.48 m pitch, staggered high / low guides (60 mm wheel slot), two ground rails on end feet, rear top rail on end posts, yellow bay tags; 4.0 x 0.66 x 0.53 m. LOD0 1,172 / LOD1 328 (28 %). Empty (bicycles are layout props). Note for the layout: `kit_sizes.py` reserves 5.0 x 0.7 for it; the real piece is 4.0 x 0.66 (the collider box in `Prop_Colliders.json` is the mesh). Sheet `streets_kit_r2_*.png` |
| NICE 2 rest (covered scooter, 2nd hose colour, cream shed, round hydrant plate) | not done | time |
| NICE 3 garbage bag | not done | `IW_Fill_GarbageBag` stays registered, unused |

Files: `streets_world.py` (bays), `streets_fill.py` (IW_Ground_Base, bench tint, rack, `--tag` for sheets),
`textures/streets_fill_textures.py` (ground_base), `materials/streets.json` (247 materials, written by the build).
