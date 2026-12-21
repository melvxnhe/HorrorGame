# Streets (owner: streets) - roads, paint, kerbs, gutters, poles, wires, lamps, railway, fences, street furniture, cars

Brief: `Tools/world/brief/iwatsuki-world-design-prompt.md` (W§2.2, W§3, W§5, W§5a, W§8). Contract: `WORLD.md`.
Everything is built from `Assets/Iwatsuki/Layout/iwatsuki_layout.json`; nothing is placed by hand.

## Rebuild (one command)

```
/home/user/bpyvenv/bin/python Tools/world/blender/streets_build.py           # textures + kit + chunks + registry, ~45 s
/home/user/bpyvenv/bin/python Tools/world/blender/streets_build.py --notex   # skip the textures, ~5 s
```

Self-check previews (Workbench, 960 x 540, one view at a time; the bpy module has no EGL, so the script starts its own
Xvfb display when `DISPLAY` is unset):

```
/home/user/bpyvenv/bin/python Tools/world/blender/streets_preview.py kit                        # 4 contact sheets, every Prop_
/home/user/bpyvenv/bin/python Tools/world/blender/streets_preview.py origin west mound crossing  # spawn views (+ Bldg_/Nature_)
   other views: plaza p1 rail p7 lane pref2 store car hoarding deadend top_p1 top_p7 top_p6 top_origin; --noothers
```

Output goes to `/tmp/streets_preview/`; the kept ones are `Captures/world/streets_origin.png` (P0 heading 49),
`streets_west.png` (P0 heading 300, the P1 crossroads), `streets_mound.png` (railway road at P4).

| Script | Writes |
|---|---|
| `Tools/world/textures/streets_textures.py` | `Assets/Iwatsuki/Art/Textures/Streets_*/` (57 folders, 1024² `_Color`, some `_Normal` / `_Emission`; `Streets_PolePlates_cells.json` = plate atlas map) |
| `Tools/world/blender/streets_kit.py` | `Assets/Iwatsuki/Art/Kit/Prop_*.fbx` (45 files) + `Prop_Instances.json` |
| `Tools/world/blender/streets_world.py` | `Assets/Iwatsuki/Art/World/Streets_*.fbx` (12 chunks; reads `Bldg_*.fbx` for the wire routing) |
| `Tools/world/blender/streets_lib.py` | material registry (source of `Tools/world/materials/streets.json`, 157 materials), mesh builder (box, cyl, tube, disc, panel, lathe, sweep), polyline maths (PathS arc-length frames) |
| `Tools/world/blender/streets_build.py` | runs the three above and writes `Tools/world/materials/streets.json` |
| `Tools/world/blender/streets_preview.py` | previews only |

## For the Unity builder: `Assets/Iwatsuki/Art/Kit/Prop_Instances.json`

`{"instances": {"<layout prop id>": {"kit": ..., "fbx": "Assets/Iwatsuki/Art/Kit/<file>.fbx", "materials": {"<slot>": "<replacement>"}}}}`.
A prop not listed uses `<kit>.fbx` with its own materials (so the file is optional; without it every prop still has a
correct default model). 137 of 264 props are listed:

- geometry variants (separate FBX): `Prop_KeiCar_B` (odd variants: lower roof, sloped hatch), `Prop_CurveMirror_2` (two
  mirrors), `Prop_TrafficSignalArm_<arm cm>[M]` (layout `arm_length`; `M` = arm towards kit -X, chosen so the head hangs
  over the nearest road), `Prop_CrossingBarrier_M` (arm towards -X, same rule), `Prop_BicycleShelter_B<n>` (layout `bikes`).
- material swaps: car body colour `IW_Car_Body` -> `IW_Car_Body_<Colour>` (layout `color`), bicycle frame
  `IW_Bike_Frame` -> `IW_Bike_Frame_<0-5>` (variant), vending machine `IW_Vend_Front_Red` / `IW_Vend_Body_Red` ->
  `_BlueWhite` / `_White`, garbage net green -> blue, round sign ped/bike -> `IW_Sign_Round40` / `30`, direction sign
  `IW_Sign_Dir0` -> `Dir1` / `Dir2`, info board `IW_Sign_Info0` -> `Info1` / `Info2`, address plate 2 -> 3 / 6 chōme.

Animated lights: lens materials are separate per colour and state, swap by name `_Off` <-> `_On`:
`IW_Signal_Green|Amber|Red_On|Off` (vehicle heads; FBX default green on), `IW_PedSignal_Red|Green_On|Off` (default red on),
`IW_Crossing_LampL|LampR_On|Off` (level-crossing lamps flash alternately L/R; default both off). The crossing barrier
reflector uses `IW_Signal_Red_Off`.

## Asset upgrade U1 (2026-12-09): see `Tools/world/upgrade/streets_U1.md`

Poles (taper 1/75, L-angle arms with pin insulators, LV rack, transformers with bushings / fins / cut-outs, telecom bundles with
closures and slack coils, step bolts, guy wires with yellow guards; `Streets_Poles_detail` has no collider), kerb blocks with joints and
rounded edges + dished L-gutter apron + catch-basin gratings, U-gutter lids with slots and gratings, manholes in frames with repair
patches, trench strips, sealed patches, a second asphalt (`IW_Road_Asphalt2`), coursed block walls with capping / buttresses / footing /
contact-shadow decals, vending machines with a recessed lit display and recycle-bin variants, bevel pass on signals, mirrors, pole signs.
New preview options: `--cycles`, `--suffix`, views `u_pole u_kerb u_wall u_wall2 u_vend u_street`.
Objects without collider by name: `Streets_Poles_detail`, `Streets_Roads_*_detail` (grating bars), `Streets_Walls_decal`.

### U1 round 2 (review U1-1 Streets 1-3, lamps, kit): see `streets_U1.md` "Round 2"

- Wire routing against the building meshes (`streets_world.Obstacles` / `route_plan`): reads `Assets/Iwatsuki/Art/World/Bldg_*.fbx`
  read-only (layout footprints if absent), so **run `streets_build.py` after `buildings.py`**. Offset crossarms, road-side comms
  brackets / 0.9 m comms arms, raised comms, tighter sag, dropped categories, a re-route span for an orphaned pole, service drops on a
  wall hook (3.0-5.0 m, `Streets_Wires_detail`, no collider) or from a nearer pole. The log line `[world] routing ...` lists every change.
  Check: `streets_preview.py wirecheck` (wire / pole faces inside building meshes).
- Road paint: raised 3 mm side faces with a ragged, chipped outline (`paint_run` / `paint_rect`), greyscale wear texture
  `Streets_PaintWear` under the line colours, worn cut-out road text with a `IW_Mark_<x>_Side` layer 2.5 mm below.
- Lamps: LED arm-lamp heads (housing, recessed lens + bezel, ribs, slip fitter, pole clamps), hexagonal lanterns with frame, roof,
  finial on a stepped post. Light positions and emissive names unchanged.
- Kit: post box, pay machine, garbage net, gas cylinders, water heater, planter, cone, bicycle rebuilt (bevels, thickness, details).
- Preview: views `u_paint u_tomare u_lamp u_lantern u_wire u_wire2`, `kit:Prop_A,Prop_B` sheets, `--kitdir DIR` (before sheets).

### U1 round 3 (review U1-2 Streets 1-4, NIT 6): see `streets_U1.md` "Round 3"

- Road layers: every pair of overlapping road surfaces is >= 4 mm apart (`DECAL_STEP`; safe at 40 m with a 24-bit depth buffer and
  near 0.05 m, at 60 m with near 0.1 m) or merged into one layer without overlap: layer 1 `Z_L1` +4 mm (patches + their seals, trench +
  seals, crack seals as one mitred strip, seal seams, manhole patch rings, text side layer), layer 2 `Z_PAINT` +8 mm (paint, text,
  manhole frames, collars). Footprint registries (`World.foot_*`, class `Foot`) keep layer-1 decals off each other, off aprons, gutters,
  manholes and road text, and keep every decal out of the carriageway of a road that lies as high or higher (`World.upper`).
- Manholes: patch is a ring round the frame, lid +4 to +14 mm, always visible (`streets_preview.py manholes`).
- Gutters: `plan_gutters` gives every square metre one owner (priority, then length); `unfold` removes the samples next to bends so no
  offset strip (gutter, kerb, paint, trench) folds over itself on the inner side; units never span a bend.
- Paint lines are cut at stop lines, zebra stripes and manholes; text / bicycle arrows are placed in `plan_markings` (arrows 0.2 m inside
  the edge line, off zebras); stop lines end at the apron; the crossing stop line slides upstream.
- Junction pads lie under all roads of the junction; `lane_mound` and `p1_south` are 4 mm lower (`TIER_NUDGE`, same-priority overlaps).
- Checks: `streets_preview.py coplanar [--world DIR] [--sites]` (coplanar-overlap finder: parallel faces < 1 mm and 1-4 mm apart, overlap
  > 1 cm2; `CP_SITE=x,y,r` lists the pairs at a spot), `streets_preview.py manholes`. Views `u_manhole u_gutter u_arrow`; `--world DIR`
  renders the Streets FBX of DIR (before renders).

## Review fixes 2026-12-09

- `Assets/Iwatsuki/Art/Kit/Prop_Colliders.json` (new, written by `streets_kit.py`): per kit FBX the one BoxCollider of its Unity prefab,
  in the kit-root frame (Unity axes), = the mesh bounds clipped to 2.2 m (edges crossing 2.2 m add their intersection), `null` = none.
  Overhead parts (signal arms, mirror heads, sign heads, a raised barrier arm) never block the lanes.
- New kits: `Prop_SignStop` (red inverted triangle 止まれ, side 0.8 m, apex 1.99 m, real triangle geometry, `IW_Sign_Stop` cutout),
  `Prop_RoadworksBarrier` (1.8 m, two yellow-black boards, amber flasher `IW_Roadworks_Lamp`, emissive in both scenes, static),
  `Prop_RoadworksSign` (通行止め stand with flasher). The layout places a stop sign at every painted 止まれ and road works (barriers,
  sign, cone tapers, a white works van) at the three main-road ends; boundaries with `works: true` get no red-white bar here.
- 止まれ marking 1.5 x 5.0 m (layout `width` / `length`), upstream of its stop line with 1 m clear paint; glyphs elongated 1.6x along
  the lane (1.0 m wide, 1.55 m long each; first character farthest from the driver, unchanged). 県道2号 likewise (1.5 x 6 m).
- Vertical text (`text_fit(vertical=True)`): ー and dashes are turned 90 degrees.

## Kit (origin = footprint centre on the ground, front -Y, metres)

| Piece | Tris | Piece | Tris | Piece | Tris |
|---|---|---|---|---|---|
| Prop_KeiCar (3.4 x 1.475 x 1.72) | 442 | Prop_KeiCar_B | 442 | Prop_Minivan (4.7 x 1.7 x 1.85) | 442 |
| Prop_Bicycle (mamachari, basket) | 348 | Prop_BicycleRack (6 slots) | 308 | Prop_BicycleShelter (empty) | 102 |
| Prop_BicycleShelter_B4 / B5 / B6 / B7 | 934 / 1142 / 1350 / 1584 | Prop_VendingMachine (+ _BinsR / _BinsL) | 298 (418) | Prop_StorePoleSign (8 m, lit) | 50 |
| Prop_TrafficSignalArm (5.25 m arm) + _375 / _400 / _425 / _425M | 634 each | Prop_PedSignal | 258 | Prop_CurveMirror / _2 | 468 / 816 |
| Prop_CrossingBarrier / _M (5 m arm, down) | 50 | Prop_CrossingLights (crossbuck, 2 x 2 lamps) | 190 | Prop_PostBox | 32 |
| Prop_PSign | 168 | Prop_ParkingSignWhite | 44 | Prop_PayMachine | 32 |
| Prop_LockPlate | 24 | Prop_SignRound | 232 | Prop_SignDirection | 168 |
| Prop_SignVertical | 168 | Prop_AddressPlate (wall plate, origin = plate bottom) | 12 | Prop_InfoBoard | 44 |
| Prop_NoticeBoard | 44 | Prop_GarbageNet (folded net + schedule board) | 48 | Prop_SlidingGate (3 m) | 286 |
| Prop_GatePost | 22 | Prop_ChainBarrier (6 m) | 184 | Prop_Cone | 64 |
| Prop_OrangePost | 108 | Prop_StoneBollard | 12 | Prop_Planter | 122 |
| Prop_ACUnit | 66 | Prop_GasCylinder (2) | 162 | Prop_WaterHeater | 46 |

All 34 kit names of `layout.props` exist; the build stops if the layout gains a kit name without a builder.

## World chunks (true world position, wrapper yaw 180 per WORLD.md)

| Chunk | Tris | Content |
|---|---|---|
| Streets_Roads_R122 | 52 232 | Route 122, its west leg and the P1 south leg: carriageways, kerb blocks, L-gutter apron with catch basins (+ `_detail` grating bars), pavements, U-gutter lids, circular junction pads |
| Streets_Roads_Pref2 | 42 188 | Pref Rd 2 (IW_Road_Asphalt2) with 4 m red-grey block pavements, kerbs and aprons both sides |
| Streets_Roads_Lanes | 65 760 | railway road (flush pavement), mound lane, P6 cross road (ramped over the crossing), back lanes A/B; covered U-gutters with lids and gratings along kerb-less edges |
| Streets_Markings | 10 238 | lines, strips, zebras, stop lines, road text, bicycle arrows, sealed patches, trench strips, crack seal, manholes with frames and repair patches; coin-park bay lines are in Lots |
| Streets_Ground_Lots | 184 | coin parks and car parks (asphalt + bay lines), plaza stone, concrete drive / recess, railway land |
| Streets_Walls | 6 031 | coursed block walls (footing, recessed joints, capping, buttresses, pierced row; `Streets_Walls_decal` contact shadows), chain-link, railway board fences, mound guardrail, plaza low stone walls with 岩槻人形博物館 plates, steel fences, hoarding (boundary), road-closed barriers (boundaries) |
| Streets_Railway | 26 498 | 680 m double track: ballast bed, concrete sleepers every 0.6 m, rust-brown rails with bright heads, level-crossing panels, catenary portals every 50 m, contact / messenger / feeder wires |
| Streets_Poles | 102 888 | 53 concrete poles 12-14 m (taper 1/75): `Streets_Poles` shafts + sleeves; `Streets_Poles_detail` arms, insulators, LV racks, transformers, cut-outs, comms brackets, slack coils, step bolts, plates, guy wires |
| Streets_Wires | 44 994 | 646 cables (173 spans): HV on the insulators, LV from the racks, telecom bundles (6-sided) with closures, 2-cable service drops to every core house |
| Streets_Lamps | 5 422 | 22 curved-arm LED heads (cool, emissive) on their poles, 14 dark-green lantern posts with 3 warm lanterns |
| Streets_Backdrop | 1 962 | the five backdrop roads (asphalt, pavements, lines) |
| Streets_GroundBase | 572 | flat base ground (y -0.08) over `bounds.world`, 40 m tiles |
| **Total** | **358 969** | (kit pieces are instanced on top) |

Since FR-91 every mesh of at least 5,000 triangles that is wider than 120 m is cut into 60 m cells at export (`wlib.split_wide`), named
`<name>_cXX_ZZ` on one grid for the whole town, so that the camera and the lamps' shadow maps can skip what is far away. Faces, UVs and
normals stay as they were: `python Tools/world/blender/fbx_diff.py <old World dir> <new World dir>` reports such a file as `split`.

Objects per chunk are split by footstep surface for the unity builder (one collider = one surface): `Streets_Ground_Lots`
(hard lots) + `_1` (railway land, dirt), `Streets_Walls` + `_1` (board fences, Wood), `Streets_Railway` (ballast) +
`Streets_Railway_Track` + `Streets_Railway_Wires` (no collider by name). Registry `surface` fields: `IW_Ground_Base`,
`IW_Lot_Dirt`, `IW_Rail_Ballast` Grass, `IW_Fence_Board` Wood; everything else falls to the keyword rule (Paving).

Surface heights: roads in 1 cm tiers so overlapping junctions never z-fight (Pref Rd 2 0.00, Route 122 -0.01, west leg -0.02,
railway road -0.03, P1 south -0.034, lanes -0.04, lane_mound -0.044, backdrop -0.05), junction pads 5 mm under the lowest road of the
junction (4 mm steps where pads overlap), lots -0.06, base -0.08, paint +8 mm, decals +4 mm (round 3: one layer, no overlaps),
L-gutter apron +7-14 mm, pavements at `kerb_height`. UVs in metres; tiling per material in streets.json.

## Invented names on streets props

ともしびマート (store pole sign, purple / yellow on white since 2026-12-09) and ひばり駐車場 (P sign, parking sign; renamed
2026-12-09: no パーク / リパーク / タイムズ); both from NAMES.md. Other text
is generic: 月極・時間貸 駐車場, 24時間 営業, 精算機, つめた～い (vending), OPEN 24, ごみ集積所 schedule, notice-board headings
(回覧板, お知らせ, 夏祭り, 防災訓練, ごみの出し方, 町内会), 工事中 / ご迷惑をおかけします, 通行止め, 踏切注意, 〒 POST /
取集時刻, 現在地. Real public names: 岩槻駅, 国道122号, 県道2号, 本町, 時の鐘, 愛宕神社, 岩槻人形博物館, さいたま市岩槻区本町
2/3/6丁目 (no house numbers). Pole number plates use the layout's 本町幹NN. No logos, no badges, blank number plates.

## Simplifications

- Covered U-gutters only (lids, every 12th a steel grating over a dark trough); no open trough sections. Backdrop roads keep the old strip.
- Junction corners are a circular asphalt pad, not kerb radii; pavements end square where another road enters.
- Wires: 4-sided tubes (11 mm power, 18 mm telecom, 9 mm drops), parabolic sag; cable `i` of a span uses attachment slot
  `i` at both poles (crossarm insulators first, then telecom slots 4.8 m below the top).
- Railway: no droppers, no platforms; flat 0.6 m sleeper spacing over the whole 680 m line.
- Cars: two kei bodies + one minivan shape, side glass as flat panels, wheels as discs on the body side with dark arches.
- Pay machine, post box: detail in the texture on simple boxes (vending machines are modelled since U1).

## Deviations / decisions (one line each, for DECISIONS W rows)

1. Pole lamps cool-white LED, lantern posts warm (W§8 recommendation; report §7 warm practicals). Lamp heads (`IW_Lamp_LED_Cool`, `IW_Lamp_Lantern_Warm`) glow in both scenes (`night_only_emission: false`, integration 2026-12-08: the unity builder has the lamps on at dusk 18:40); vending fronts, store sign and signals glow in both scenes too.
2. Road text reads like vertical writing from the driver's seat: first character farthest (止まれ, 県道2号); route number 122 written across the lane. [I]
3. Paint stops inside signalised / 3+-road junctions (radius to the outer zebra edge) and across every zebra; the main road's centre line runs on across unsignalised T-junctions. [I]
4. Level crossing: the P6 cross road ramps up to rail-head height 0.30 m over the 7.2 m track bed with 3 m ramps; layout markings that fell on the track bed (the 止まれ / stop line at (33.9, 136.5) / (34.9, 135.4)) are slid along their facing until clear. Layout owner may want to move them.
5. Soft lots (garden, empty_lot, vegetable_plot) are not built here: Nature_Ground already covers them (nature owner). Streets builds coin parks, car parks, plaza, building lots (concrete) and railway land.
6. `Streets_GroundBase`: a flat ground plane under the whole world at y -0.08 (no owner was named for generic ground). Drop it if the unity or nature owner provides one.
7. Asphalt patches and crack-seal lines are decals (seeded per road), not texture features, so they do not repeat every tile.
8. Kit variants: geometry variants as separate FBX, colour / text variants as material swaps, both mapped per prop id in `Prop_Instances.json`. The unity builder (IwWorldBuilder.Kit.cs `BuildKit`) and `preview.py` apply it; a missing entry or file falls back to `<kit>.fbx` with its own materials.
9. Traffic-signal arm and crossing-barrier arm direction chosen from the layout geometry (head / arm over the nearest road), since the layout gives only `facing`.
10. Default FBX lamp states: vehicle green on, pedestrian red on, crossing lamps off (barriers down per `bnd_crossing`).
11. Plaza canopy not built here: it is a layout building (`b_plaza_canopy`, buildings owner). Mound retaining wall: nature owner.
12. Railway: ballast crest at y 0.05, rail head 0.30 (low bed so the road crossing ramp stays short). [I]
13. Integration fix 2026-12-08: flat chunks (`Streets_Roads_*`, `Streets_Markings`, `Streets_Ground_Lots`, base, backdrop) turn every downward face up before export (`MB.faces_up`): the clockwise plaza outline, one car park with its bay lines, a lane crank and 70+ markings faced down and were culled by Unity's Standard shader.

## Gaps

- No collision meshes, no LODs; Unity generates lightmap UVs (import rule).
- FBX files are geometrically deterministic but not byte-identical between runs (FBX header time stamps).
- Signal heads are one-sided (the layout places one prop per approach).
- Lamp kinds `urakoji_lantern`, `wall`, `plain_pole` fall back to a single-lantern post (none are in the layout yet).
- Car interiors, wipers, number-plate text: none (plates blank on purpose).
