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
