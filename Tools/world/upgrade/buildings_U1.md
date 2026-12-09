# Buildings U1 (asset upgrade round 1, owner: buildings, 2026-12-09)

Brief: [PLAN.md](PLAN.md) priorities 2, 5, 7, 8, 9, 12, 14, 15; real sizes from [RESEARCH.md](RESEARCH.md) section 2 (R§2.x).
One command rebuilds everything: `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py` (textures + 12 chunks + registry, ~45 s).
Deterministic: the old per-building `rng` sequence is untouched (every U1 choice uses a second generator `CTX.urng`
= `Random(md5(id:variant:u1))`), so layout choices, lit windows and closed amado are identical to before
(windows 1508, lit 238, evening-only 193, night-only 117, amado closed 115: same as before U1).

## What changed (core buildings, 121 + landmarks)

| Item (PLAN #) | Before | U1 | Ref |
|---|---|---|---|
| Eave box (2) | 0.14 m slab edge, 12 cm square pipe as gutter | fascia board 0.19 m (white / brown / grey per house), horizontal soffit from fascia to wall with a dark vent strip, J-tile drip edge 50 mm past the fascia | R§2.2 |
| Eave overhang (2) | 0.6 m everywhere | A houses 0.60-0.90 (hip-tile 0.65-0.80), C shop houses 0.45-0.60, B box houses zero eave (0.06) with a 0.22 m fascia | R§2.2 [V] |
| Gutters (2) | square 12 cm bar | half-round 120 mm, open (inside faces), bead on the outer lip, end caps on gables, bracket straps every 0.55 m; grey / brown / ivory | R§2.2 |
| Downpipes (2) | 8 cm square box at the front corners | 60 mm round, outlet drop + swan-neck under the soffit to 65 mm off the wall, wall brackets every 1.0 m, shoe at the foot; one per front and back gutter run (gable with ridge to the street: on both sides near the street end); flat roofs: scupper box + round pipe + brackets | R§2.2 |
| J-tile roofs (2, 14) | flat textured slab, box ridge (hip_tile only) | stepped courses (0.222 m, 28 mm risers facing down-slope, aligned with the RoofTile texture rows), round eave lips (noki-gawara) on every roll so the eave reads scalloped against the sky, verge rolls + barge boards on gables, noshi ridge stack (5 layers on hip_tile, 2-3 on others) with a round kanmuri cap, oni plaques at ridge ends (and small ones at hip feet on hip_tile), hip ridges on every tiled hip | R§2.2 |
| Slate roofs (14) | none | about half of the grey plain hip / gable houses and shops become 1980s-2010s colonial slate: 0.182 m courses, 12 mm steps, folded steel ridge / hip caps, thin edge | R§2.2 |
| Galvalume shed (14) | 12 cm slab with 0.35 m eave | 軒ゼロ zero-eave sheet, 25 mm standing seams every 0.455 m as geometry, deep 0.22 m fascia all round, front-corner downpipe | R§2.2 |
| Flat-roof parapets (9) | flat coping polygon | coping cap 30 mm over both faces with a 40 mm outer drip lip (shadow line at every parapet top) | R§0, R§2.3 |
| Windows (5) | frame 5 cm proud of the wall, one glass plane 12 mm proud | opening cut into the wall (walls are now emitted after the building, with holes); frame face 20 mm proud, frame 110 mm deep with reveals; two sliding panes 45 / 75 mm behind the frame face (left outer, right inner) with a meeting-stile pair and sash rails; sill flashing 25 mm beyond the frame with a bevelled edge. Side windows of houses, shops, offices, box houses and apartments now get the full build too | R§2.1 |
| Shutter boxes (5) | 0.20 x 0.18 box | roll-shutter box 0.23 x 0.22 with bevelled edges, dark slot under it, guide rails 45 x 75 mm on both jambs | R§2.1 |
| Grilles (5) | alpha-cut quad 10 cm off the wall | real bars 16 mm at 105 mm pitch in a 30 mm frame, 85 mm off the wall on four brackets (wet-room and corridor windows) | R§2.1 |
| AC outdoor units (7) | 0.80 x 0.60 x 0.28 box with a texture | 0.675 x 0.539 x 0.240, round fan opening as a 45 mm deep dark cavity with grille bars, louvre slots, valve cover on the right, ivory pipe duct from the unit to a wall cap at ~2.15 m (placed clear of window openings), drain hose, plastic feet or wall brackets | R§2.6 [V] |
| Gas water heater + meters (7) | 0.32 x 0.42 grey box + strip | wall-hung heater 0.35 x 0.53 x 0.17 at 0.62-1.15 m with exhaust slot, pipe cover and four pipes into the ground; gas meter 0.22 x 0.25 x 0.15 at 0.62 m with pipes; smart electricity meter 0.22 x 0.30 x 0.12 at 1.55 m with conduit, placed clear of window openings | R§2.6 |
| Vent hood (7) | none | 0.18 hooded box at ~2.1 m on the other side wall of A houses (only where clear of openings) | R§2.6 |
| Balconies (8) | 0.16 slab, alpha-cut rail at 1.0 m | 0.20 slab with bevelled edges (18 mm) and a drip groove, FRP upstand, real bar railing at 1.10 m (posts ~1.6 m, bars 18 mm at 0.11 m, top rail 50 x 40), side returns to the wall, silver or brown alu; laundry poles 32 mm on wall brackets at 1.55 m (two poles on deep balconies) | R§2.4 |
| Entrances (12) | 0.10 steel box canopy, one block step | door leaf set back in an opening with a 30 mm proud frame and reveals, threshold and a dark 12 mm gap under the leaf; canopy 0.85 deep slab with bevel, drip lip and two diagonal brackets at door head + 0.22 m; porch steps split into risers of 0.15 m, treads 0.30 | R§2.5 |
| Foundation (9) | flush band | steel drip strip (mizukiri) 22 mm proud on top of the foundation, all round (A houses) | R§2.3 |
| Shop shutters (15) | box 0.42 x 0.36, curtain plane from the ground | box 0.40 x 0.40 bevelled, dark bottom rail, 15 mm gap under the curtain with a dark backing so the gap reads black | R§2.7 |
| Backdrop (668, cheap win) | roof plane with a soffit ring at the eave line | 0.18 m fascia under every eave edge (roof edges read thick against the sky), soffit moved to its foot | R§2.2 |

Detail meshes: every core building is now two objects in its chunk, `<id>` (walls, floors, roofs, fascia, soffit, glass, doors,
steps, slabs: MeshCollider as before) and `<id>_detail` (frames, stiles, sills, shutter boxes and rails, grilles, railings, laundry
poles, gutters, brackets, downpipes, AC units, heaters, meters, hoods, J-tile eave lips and verge rolls: no collider through
`IwWorldConfig.NoColliderTokens` "detail"). Glass and doors stay in the collider mesh, so the wall openings stay closed for physics.

## Triangles (budget: 300 k per chunk, whole world ~4.5 M)

| Chunk | Objects before | Tris before | Objects U1 | Tris U1 |
|---|---|---|---|---|
| Bldg_BackLanes | 27 | 14,486 | 53 | 120,606 |
| Bldg_Backdrop_East | 1 | 3,356 | 1 | 4,292 |
| Bldg_Backdrop_North | 1 | 3,562 | 1 | 4,586 |
| Bldg_Backdrop_South | 1 | 2,834 | 1 | 3,562 |
| Bldg_Backdrop_West | 1 | 2,088 | 1 | 2,608 |
| Bldg_Civic | 3 | 918 | 3 | 990 |
| Bldg_Landmarks | 3 | 1,844 | 4 | 3,636 |
| Bldg_MoundLane | 15 | 6,926 | 30 | 60,092 |
| Bldg_Pref2 | 22 | 10,980 | 44 | 98,558 |
| Bldg_R122_North | 23 | 10,638 | 46 | 86,526 |
| Bldg_R122_South | 18 | 9,906 | 36 | 84,822 |
| Bldg_RailRoad | 14 | 8,078 | 28 | 60,388 |
| **Total** | 129 | **75,616** | 248 | **530,666** |

Largest chunk 121 k (BackLanes, 27 buildings, about 4.5 k tris per core building, of which roughly half is detail). The
assert in `buildings.py` is now 300 k per chunk.

## Albedo means (PLAN.md: walls and roofs within ±8 %)

No existing `Bldg_*_Color.png` changed (the texture script is deterministic; `git status` shows only the new
`Bldg_RoofSlate/`). Means of the wall / roof textures, before = after: Mortar 0.8524, Siding 0.8540, Panel 0.8766,
BrickTile 0.3670, Mosaic 0.7835, Timber 0.1732, Louvre 0.1475, Block 0.5825, Concrete 0.5971, RoofTile 0.5744,
RoofSeam 0.7753, FlatRoof 0.5341, Facade 0.7090 (all ±0.0 %).
New `Bldg_RoofSlate_Color.png` is normalised to the RoofTile mean (0.5744 vs 0.5744), and `IW_Roof_SlateGrey` /
`IW_Roof_SlateDark` carry the same tints as `IW_Roof_TileGrey` / `IW_Roof_TileDark` (0.66 / 0.40), so a roof that turns from
tile to slate keeps its mean albedo (0 %). New small-part materials are plain colours (fascia 0.86 / brown 0.36, soffit 0.78).
Area effect to watch in the walk means: the soffit (0.78 grey, facing down) replaces the dark slab underside under every eave,
and the fascia boards add a light line under each roof edge; both are small and mostly in shadow, but the lead should confirm
with `walk_mean.py` after the Unity rebuild.

## Materials

New in `Tools/world/materials/buildings.json` (79 used): `IW_Roof_SlateGrey`, `IW_Roof_SlateDark` (texture + normal
`Bldg_RoofSlate`, 2 m tile, tiling 0.5), `IW_Bldg_Fascia`, `IW_Bldg_FasciaBrown`, `IW_Bldg_Soffit`, `IW_Bldg_PipeIvory`,
`IW_Bldg_PipeBrown`. No longer used, so dropped from the registry: `IW_Bldg_ACFront` (the AC front is geometry now;
`Assets/Iwatsuki/Materials/IW_Bldg_ACFront.mat` is a leftover for the unity owner to delete or ignore). `IW_Bldg_Grille` and
`IW_Bldg_Rail` stay (cheap windows of the machiya side walls / clinic, stair rails). Lit-window names (`IW_Window_*`, their
`_Night` states, `IW_Bldg_Facade*_Night`, shop / store / civic glass) are unchanged and still on the collider mesh.

## Downloads

None. Everything is procedural (RESEARCH section 4 recommendation: gutters, windows, AC units stay procedural). The slate
texture is own numpy work (no ambientCG RoofingTiles013A needed: the 182 mm course is geometry now). No CREDITS change.

## Renders (Cycles CPU, 960 x 540, 24 samples, sun + sky, `--no-others`, eye 1.6 m; views in `buildings_preview.py`)

`Captures/world/upgrade/buildings_<view>_before.png` / `_after.png`, views `u1_facade` (A hip-tile house b_r122s_00 from 5 m),
`u1_eaves` (Route 122 north houses, roof edges against the sky), `u1_apartment` (E block b_r122s_03 across the road), `u1_shop`
(C shop fronts b_r122s_02 / 01 from 5.5 m), `u1_street` (Route 122 looking east), `u1_roofedge` (eave corner of b_r122s_00,
looking up 36 deg).

## Gaps (round 1)

- 戸袋 shutter pockets beside windows are not built (only roll-shutter boxes): the window slot spacing leaves no room on most
  facades; a later round could switch some 1970s houses to pockets with narrower spacing.
- Windows on walls that are not plain rectangles (the clinic's rounded upper floor, the machiya side walls, backdrop) keep the
  old proud build; backdrop windows stay texture only.
- Roof field: the J-tile rolls are texture + normal map on stepped courses; only the eave row and verges have real roll geometry.
- Gate posts with intercom / mailbox, parking pads with joints and carports (R§2.5) are not done; the front yard code is unchanged.
- Apartment stairs are still sloped slabs with alpha-cut rails.
- Bevels are on slabs, sills, canopies, shutter boxes, copings and steps; wall corners stay sharp.

## Notes for the Unity side

- New object names `<id>_detail` in every core chunk: no MeshCollider by the existing "detail" token; nothing else to change.
- Window and door openings are real holes in the wall mesh, closed by the glass / door quads (collider mesh). Lightmap UV
  generation sees more, smaller wall pieces around openings; small parts (gutters, stiles, bars) are in the detail objects and
  will get little lightmap resolution at 1.5 texels/m: their shading comes from the geometry (overhangs, cavities), as planned.
- Gutters are open half-rounds with inside faces (two-sided by geometry, no shader change needed).
- `IW_Bldg_ACFront.mat` in `Assets/Iwatsuki/Materials/` is no longer referenced.
- Before / after: the walk means should be re-measured (soffits and fascias are new light surfaces under the eaves).

## Round 2 (review U1-1 Buildings 1-5, 2026-12-09)

Same one command: `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py` (textures + 12 chunks + registry, ~40 s).
Still deterministic, and the old `rng` sequence is untouched: windows 1508, lit 238, evening-only 193, night-only 117, amado
closed 115 (same as round 1). Round-2 random choices use `CTX.urng` after all round-1 draws of the building. The pads now read
the layout `props` (cars) and `poles`, so the front yards follow the layout owner's car nudges on every rebuild.

| Review item | Round 2 | Ref |
|---|---|---|
| B1 front-yard block walls (469 m of runs on 52 core houses + their side returns) | `block_run()`: the streets owner's numbers and look (streets_world.block_wall): concrete footing 50 mm proud each side with chamfered top; 390 x 190 blocks on the 400 x 200 module, courses from 0.06 m, **recessed bed joints as geometry** (10 mm, 4 mm deep, dark mortar), vertical joints by the Block texture, whose rows are now aligned to the geometry (v = z - 0.065); **capping 25 mm wider each side**, 60 mm, 0.6 m pieces with 6 mm joints over a dark bed, chamfered top; **pierced decorative row** (60 % of the 1.26 m walls, 132 m) as a two-sided cutout card with real webs every 0.4 m and bed faces seen through the round openings (own texture, square pixels, so the circles stay round); **buttresses** 0.19 x 0.4 m every 3.4 m on the yard side of the walls over 1.2 m where the yard is >= 1.8 m deep (34); **contact shadow** at the foot on both sides (sloped decal, own `Bldg_ContactShadow`). Thickness 0.15 m over 1.0 m, 0.12 m below (R§2.3). block_fence walls get the steel fence on the capping with rails and posts every 2 m. Walls stop 5 cm short of a layout pole in the wall line | R§2.3 |
| B2 pads that fit the car | The pad is on the side of the layout car standing in the yard (it was a coin toss before, so half of the cars stood on lawn and through gate piers), as wide as the car + 0.35 m each side (pushed to the lot side when within 0.6 m) and as deep as the yard (lot front to house front, 3.9-4.9 m; a kei 3.4 m fits everywhere). No pier and no wall across the drive side. 41 of the 52 pads carry a car. When the car stands in front of the porch (15 houses), the porch steps turn along the wall (0.25-0.35 m landing, risers stepping away from the car) | R§2.5 |
| B3 garage shutter box vs pole at the origin spawn | `poles_on()` / `pole_pieces()`: every shutter box (window roll shutters and shop / garage shutters) is split around a layout pole standing in front of the wall and made shallow enough to clear it by 3 cm; guide rails next to a pole are left out; door canopies are cut back to 5 cm short of a pole. Check (vertices of every core mesh inside any pole cylinder): 0 hits (was: `b_origin_garage` box, rails and canopy into `pole_r122_L01`) | review |
| B4 entrance items | Gate piers 0.36 m square with a chamfered 0.42 m cap (tile, block, white plaster or beige mortar per house; 82 piers), on both sides of the walkway opening, or one at the inner edge of the pad. The pier by the walkway carries intercom (0.10 x 0.15, centre 1.375 m, camera lens, call button, speaker slots), a **blank nameplate** (no 表札, no text) and a mailbox 0.30 x 0.35 x 0.12 with slot and flap; 40 % a small gate lamp on the cap (unlit). Box houses without a wall get an aluminium 機能門柱 (0.22 x 0.10 x 1.30) beside the pad with the same kit (19). Closed sliding gate leaf with frame and floor rail in the walkway opening, or a folded accordion gate at the pad edge. Pads: 30 mm slabs with 15 mm cut joints every ~2.2 m (and along the middle of a double pad) and an oil stain decal under each car. Aluminium carports on 4 pads whose door is not on the pad (2 posts, beams, rafters, bronze polycarbonate at 2.30-2.42 m, 0.3 m off the house wall so window shutter boxes stay clear) | R§2.5 |
| B5 wall corners | Siding / galvalume / white-panel walls (A, B and C houses): 70 mm L-trims 10 mm proud on both legs of every corner, in the wall material (detail mesh). Mortar houses (A, C): every corner cut by a 12 mm chamfer in the wall ring (`walls(bevel=0.012)`), so the low sun draws the corner line; openings still cut correctly | R§2.3 |

### Triangles (budget 300 k per chunk)

| Chunk | Round 1 | Round 2 |
|---|---|---|
| Bldg_BackLanes | 120,606 | 138,516 |
| Bldg_MoundLane | 60,092 | 67,136 |
| Bldg_Pref2 | 98,558 | 102,688 |
| Bldg_R122_North | 86,526 | 92,344 |
| Bldg_R122_South | 84,822 | 91,314 |
| Bldg_RailRoad | 60,388 | 67,098 |
| Backdrop (4), Civic, Landmarks | 19,674 | 19,674 (unchanged) |
| **Total** | **530,666** | **578,770** (+48 k) |

Each core chunk has one new object `<chunk>_decal` (contact shadows and oil stains, transparent; no collider through the
"decal" token, like `Streets_Walls_decal`). Gate items, fences, carport frames and corner trims are in `<id>_detail`; walls,
capping, piers, pads and carport posts keep colliders.

### Albedo (walls / roofs within ±8 %)

No existing `Bldg_*_Color.png` changed (git status: only the three new folders). Block wall face: Bldg_Block mean 0.5825
unchanged; with the 5 % of dark recessed joints (0.34) the visible face mean is 0.570 (-2.1 %). New: capping / footing
`IW_Bldg_WallCap` 0.84 x Concrete 0.5971 = 0.502 (thin strips), `Bldg_BlockPierced` 0.579 on the opaque pixels (= Block).

### New materials and textures (own procedural work, no downloads, no CREDITS change)

`IW_Bldg_BlockMortar`, `IW_Bldg_WallCap`, `IW_Bldg_BlockPierced` (cutout), `IW_Bldg_ContactShadow` and `IW_Bldg_OilStain`
(`"transparent": 1.0`, black with alpha), `IW_Bldg_Polycarbonate` (`"transparent": 0.45`), `IW_Bldg_Mailbox`,
`IW_Bldg_Nameplate`, `IW_Bldg_LampFrost`. Textures `Bldg_BlockPierced` (1024 x 128), `Bldg_ContactShadow`, `Bldg_OilStain`
(256), written by `tex_yard()` in `buildings_textures.py`. `buildings_preview.py` now shows the registry `transparent` field.

### Renders (Cycles CPU, 960 x 540, 24 samples, eye 1.6 m)

Round-1 cameras, `--no-others`: `Captures/world/upgrade/buildings_u1_{facade,eaves,apartment,shop,street,roofedge}_r2.png`
(views within 45 m of the lane cameras also show the layout cars). New: `buildings_r2_lane_r2.png` (lane "lar" along the
walls of b_lar_02..05, cars placed), `buildings_r2_gate_r2.png` (b_lar_03 pier with intercom / mailbox / blank plate, kei on
its pad with cut joint), `buildings_r2_mlse_r2.png` (mound-lane houses, pierced row, side return, pad), `buildings_r2_pole_r2.png`
(origin garage with the streets chunks: shutter box, window box and canopy clear of `pole_r122_L01`).

### Checks and open points

- Box test of every layout car (body 0.3-1.2 m) against all `b_*` meshes with the current layout: 0 clashes. With the
  layout of earlier today, three 4.7 m minivans (`pr_minivan_011` on b_p1sl_03, `012` on b_lar_05, `013` on b_southl_03) ran
  0.4-0.6 m into their house walls: a 4.7 m minivan does not fit a 3.9-4.0 m yard; the layout / vehicles owners nudged or
  swapped them. `b_mound_boxhouse` has `pr_keicar_004` and `pr_minivan_006` 0.6 m apart in x (they overlap): layout owner.
- The contact-shadow and oil-stain decals should not cast shadows and need no lightmap (same as `Streets_Walls_decal`, review
  integration 5).
- Not done: 戸袋 pockets, apartment stairs still alpha rails, E apartment block fronts (`front.wall` "block" on 6 core E
  buildings is still not built by any builder), carport roofs are not lit at night.

## Round 3 (review U1-2 Buildings 1-3, 2026-12-09)

Same one command: `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py` (textures + 12 chunks + registry, ~40 s).
The rng sequences are untouched: windows 1508, lit 238, evening-only 193, night-only 117, amado closed 115 (as rounds 1-2).
No texture and no registry change (`git diff` on `Bldg_*` textures and `buildings.json`: empty), so no albedo change.

### Coplanar faces (Buildings 1, SHOULD)

New tool `Tools/world/blender/buildings_zfight.py` (builds in memory, or `--fbx` reads the exported chunks; `--module-dir=<dir>`
builds with an older `buildings.py` for before / after). A pair = two polygons (same or different object) whose planes coincide
(normals within 0.6 deg, same facing, corners of the smaller face < 1 mm from the larger face's plane) and whose overlap
(exact convex clipping, summed per polygon pair) is > 1 cm². "Visible" = a camera on the normal sees a sample point of the overlap
(Unity-like: faces turned away from the camera are culled; a face turned towards it within 0.5 m, or anywhere on the same
building, hides the point; under the terrain = hidden). Visible pairs whose two faces have the same material and the same UV at the
overlap are counted apart ("same-UV": same albedo, but different lightmap charts in Unity). Backdrop chunks left out.

| 8 core + landmark chunks (251 objects, 564 k tris) | Round 2 | Round 3 |
|---|---|---|
| coplanar polygon pairs > 1 cm² (hidden or not) | 29,193 | 8,943 (all hidden but 12) |
| **visible, different material or UV (flicker)** | **9,267** (96 m²) | **3** (0.005 m²) |
| visible, same material and UV | 4,043 | 9 (each <= 9 cm²) |
| same, reviewer tolerance 1.5 mm (flicker) | 9,997 | 7 |
| exported FBX re-read (`--fbx`) | | 3 / 9 (same) |

Fixed at the source in `buildings.py` (all marked `r3`):

| Where (round-2 visible pairs) | Cause | Fix |
|---|---|---|
| J-tile eave lips, every tiled eave incl. `b_origin_juniper_house` at the origin spawn, `b_p1sl_01` (4,606) | lip roll's end cap in the plane of the first course riser | lips 4 mm proud of the riser (`eave_lips`) |
| gutter brackets (2,042) | bracket top / bottom 1 mm from the bead's | brackets 3 mm lower |
| hip-corner gutters (120) | crossing runs at one height | every second run 3 mm lower |
| window sills / guide rails (760) | rail bottom = sill bottom | rails 6 mm below the sill |
| shutter-box slot ends (240) | slot end caps in the box end caps | slot 3 mm shorter each end |
| meters, water heater, vent hood (~700) | panels 1-2 mm off the box face | 3-4 mm |
| balcony drip groove (107, 5.4 m²) | strip 1 mm under the slab | 3 mm |
| balcony railings on upstands, corner rails (~330) | end posts in the upstand end faces; front and return rails crossing at one height | posts 5 mm inside; returns 3 mm lower |
| gable barge boards / fascia on tile and slate verges (307, up to 0.25 m² each) | board face in the slab's verge face, board end in the eave face, gutter end caps in the board face | board 4 mm proud of the verge and 5 mm past the eave line |
| fascia bottom strips at hip corners | overlapping squares | mitred |
| gate piers: footing / capping ends, fence end posts and rails (~120) | runs ended in the pier face | runs stop 4 cm inside the pier; fence rails 3 mm inside the end posts |
| block walls: side-return footing / front footing; pierced-row webs at run ends; pad cut joints | shared top planes / end planes | side-return footing +3 mm, front footing 5 mm past it, webs 2 mm inside the run ends, lengthwise joint 2 mm higher |
| corner L-trims, foundation drip strip (~600) | leg end in the other leg's face | legs 10 / 12 mm proud; strips end 2 mm off the neighbour's face |
| porch steps, sliding gate, carport, shopfront mullions, sash rails | stacked end caps / shared faces | 2-5 mm offsets |
| `b_origin_white_office`, `b_builder_office` base (3-4 m² each) | base band in the wall plane | plinth 10 mm proud |
| pilotis floors (`b_p2_clinic`, `b_r122n_12`) | floor edge in the column faces | 5 mm inset; clinic back column moved 5 cm |
| apartment stair posts (`b_lbr_00`, `b_mlse_07`) | post faces in the slab / parapet ends | posts 5 mm fatter |
| condo tower fins (182, 38 m²) | fin front = parapet front | fins 4 mm proud |
| station deck / towers / columns, bell tower step / beams / posts, scaffold ledgers, overlapping box-house windows | shared planes, duplicated corner posts | offsets, one corner post, ledgers 4 mm thinner, narrower windows where slots are closer than 1.2 m |

Left (3 + 9): gutter / soffit faces of two neighbouring houses that overlap (`b_lbl_00` / `b_lbl_01`, `b_southr_00` / `b_southr_01`:
the layout puts their eaves into each other), and nine same-material sash / trim bits of 1-9 cm².

Triangles: 578,770 -> 578,566 (largest chunk Bldg_BackLanes 138,440; budget 300 k). Check `check_clearance.py` (layout owner's,
run on the new FBX): 0 car hits; its 130 prop / lamp hits are the layout MUST (bicycles etc.), not changed by this round.

### Renders (Cycles CPU, 960 x 540, 24 samples, eye 1.6 m, `--no-others`)

`Captures/world/upgrade/buildings_{eave_origin,eave_p1sl,gable,balcony,pier,condo}_r3.png`: top row round 2 | round 3, bottom row
a 2x crop of the yellow box. Views `r3_*` in `buildings_preview.py`. The ray tracer shows a coplanar pair as a seam or a dropout, not
as Unity's flicker; clearest in `buildings_pier_r3.png` (dark seam of the fence end post in the pier face, gone) and
`buildings_condo_r3.png` (fins vanishing where they cross the parapets, now continuous).

### NITs

- `Assets/Iwatsuki/Materials/IW_Bldg_ACFront.mat` (+ .meta) is still on disk; it is not in the buildings registry since round 1.
  Not the buildings owner's file (the material builder / lead deletes it or clears orphans).
- Not done (stated): 戸袋 pockets, apartment stair alpha rails, E-block fronts, carport roofs unlit at night.
