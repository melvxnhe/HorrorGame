# Round 0, sceptic "craft": why these buildings are not the best in the world

Claim attacked: "The buildings of this game are the best in the world for a first-person game set in a small real Japanese town."
Verdict: **the claim falls, in every one of the eleven families.**

## Basis
- 80 or so engine pictures at full size (newest sets, 2026-12-24; `Iwatsuki_Day/walk` is from 2026-12-09 and was not judged, `Day/walk2` does not exist), the building, café and station colour textures (the main ones at full size, the rest on sheets of 650 to 980 px each; normals and gloss measured, few looked at),
  the generator, 44 own renders without the filter (1280x720), and a log of every window, balcony and window picture the generator sets.
- Names: `Day/st_start` = `Captures/world/unity/Iwatsuki_Day/views/..st_start..`, boxes (x0-x1, y0-y1) in 960x540. `R:a2` = own render `/home/user/bq/out/sceptic2/v_a2.png`, boxes in 1280x720.
- Several weak points are half solved already and are named as such: stepped tile courses, ridge stacks, gutter brackets, modelled bars and air conditioners exist. What is attacked is what still falls short.
- Rivals, looked at in `/home/user/bq/ref/games/`: Silent Hill f 01, 04, 05 (small Japanese town: the direct rival), Lost Judgment 03, Ghostwire Tokyo 11, Forza Horizon 6 01, inKonbini 01, 07, 08 (convenience store), The Exit 8 00-03 (station passage), The Closing Shift 02, 06.
- N = how much a player notices it, 1 to 5.
- **Not faults, do not chase them:** the dark or grey rectangles round some windows in my renders are the light rims of lit windows (`window_rims.py`, additive in the engine) shown opaque by Blender; the rainbow glare in some lit windows is the lamp of the emission picture, which the engine replaces by a room.
- `Tools/world/blender/buildings_gallery.py` stops with `KeyError: 'b_pref2_dollshop'` (the layout has dollshop2 and 3): the gallery cannot be used until that is repaired.

## Measurements

**Variety**
| What | Value |
|---|---|
| Type A houses in the core | 71, all two storeys, all one rectangular box under one roof prism |
| Different fronts of these 71 by (windows below, windows above, balcony yes/no) | **9**; the four commonest cover **60** |
| Window sizes on the 71 fronts | **3**: 1.65x1.1 (156), 1.7x1.9 (54), 0.9x1.1 (13). Glass is 14 % of the front (8 to 20 %) |
| Window constructions in the whole town | **1** (two sliding panes, 35-45 mm frame, 90 mm deep), 2083 times; 786 of one single size |
| Window pictures | 16 dark drawings for 1289 windows (66 to 108 uses each), 16 lit ones for 794 (24 to 69 uses) |
| Wall marks | on 15 of 156 core buildings |
| Backdrop | 683 buildings from one 8x4 bay picture, 64 px/m wide, no normal map, about 94 triangles each with roof parts |

**Triangles** (core 864,130): 75 % (649,450) wear `IW_Bldg_Parts`, a 64x64 picture of flat colour cells: no texture, normal, dirt or wear on any frame, gutter, pipe, fascia, railing, hood, canopy or air conditioner casing. A house median 7,002; box house 2,671; the convenience store, 22 m wide, 1,518; **hall 454, museum 256, plaza canopy 304, station seen from the town 678, condo tower 690**; bell tower 1,356 + 880. Bevels 4 to 20 mm, facets, no weighted normals; wall corners 12 mm on render, a flat 70 x 10 mm strip with sharp edges on siding and panel.

**Materials**: 126, of them 35 with a normal map, **1 with a gloss map**, none with occlusion, detail or height. Smoothness is one number per material.

| Surface | px/m | Repeat m | Luma p5-p95 | Normal: mean angle / share under 2 deg | Share of the coarse contrast that is pure vertical stripes |
|---|---|---|---|---|---|
| Mortar (all render walls and the plinth) | 256 | 4 | 207-226 | 1.3 / 83 % | 68 % |
| Panel | 256 | 4 | 213-231 | 1.5 / 97 % | 74 % |
| Concrete | 256 | 4 | mean 152 | none | 85 % |
| Siding | 512 | 2 | 195-239 | 16.6 | 94 % |
| Siding brick / brick tile | 563 / 512 | 1.8 / 2 | 173-237 / 66-135 | 75 % / 86 % flat | - |
| Timber | 512 | 2 | 41-54 | 96 % flat | - |
| Mosaic tile | 1024 | **1** | - | 73 % flat | stripes repeat every metre |
| J-tile roof | 512 | 2 | 92-194, light painted in | **5.1**, p95 9.6 (a real roll: 30 and more) | - |
| Slate / metal seam roof | 512 / 256 | 2 | - | 3.4 to 4.8 / 88 % flat | - |
| Flat roof | **64** | 8 | - | none | - |
| Shop shutters / shop signs / station name | 205 / 140-180 / **64** | - | - | none | - |
| Baked light on walls | 2.5 texels/m up to 12 m from the route, then 1.25, then 0.6 (one texel = 0.4 to 1.7 m) | | | | |

---

## F1 House forms

**F1-1 One box under one prism, 71 times. N 5.**
Where: Day/st_lane_corner (0-265, 0-260) and (270-410, 110-260); Day/gr_plaza_trees (365-700, 25-245); Evening/st_lane_dark, st_lane_tomare; R:p_r2_lane (640-1000, 0-420).
Wrong: every house is a rectangle with four flush walls; eaves, belt and balcony stand at the same height down the lane, so the row reads as one long terrace with cuts. No lower roof (geya), no L plan, no set-back upper floor, no bay, no add-on.
Best: Silent Hill f 01 and 04: each house has two to four volumes, lean-tos, upper floors that are narrower than the ground floor, roofs at different heights; the skyline of the lane is never a line.
Cause: `build_house` calls `walls(rect(W, D))` once and `add_roof` once. Technique: a shape grammar on the 0.91 m module: ground floor = main volume + 1 to 3 wings (genkan, kitchen, washroom), upper floor = subset set back 0.91 to 1.82 m, geya roofs on the rest, each volume with its own roof and eaves height; 12 to 16 checked house plans by era (1968, 1978, 1988, 2000, 2012), not random dice.

**F1-2 Nine fronts. N 5.**
Where: R:a1 (190-1090, 0-510), R:a2 (170-1110, 30-500), R:a3 (240-1040, 0-560), R:a4 (270-1010, 0-540) side by side; Day/st_lane_corner left row.
Wrong: door 1.1 m from one corner, windows on a 1.3/2.6 m pitch, one balcony. a3 and a4 are the same front twice: door left, one window, one balcony window above it.
Best: fronts are composed: stair window, tall fix window over the porch, wide living-room sash, small kitchen window, blind wall where the bath is.
Cause: `slots(W, 1.3, 2.6)` + `rng.random() < 0.75`. Technique: windows come from the rooms of the plan of F1-1; size, sill height and type belong to the room.

**F1-3 Dead upper walls and side walls. N 4.**
Where: Day/st_start (0-245, 20-350); Evening/gr_vending (240-485, 0-215); R:a1 (740-1060, 30-265); R:a1s (150-1100, 5-565: 8 m of wall with one window).
Wrong: large planes without joint, change of material, vent, wire, or shadow. Best: Ghostwire 11 and Lost Judgment 03: even blind walls carry conduits, patches, joints, brackets and old holes.
Cause: side windows are dice (density 0.55); the fittings that exist (unit, meter, hood, vents) stand alone and connect to nothing. Technique: a "service wall" generator that lays kitchen hood, gas, meter, condensate, aerial cable and drain as one connected system.

**F1-4 No difference between eras or makers. N 4.** A 1972 mortar house, a 1985 siding house and a 2015 box share base, floor heights, frame, balcony, shutter box and door families. Cause: roof type and wall are the only variables (48 of 156 core walls are the same beige). Technique: era kits: each with its own frame colour, sill, eaves detail, belt, balcony type, base height, door, colour range.

**F1-5 No sag, tilt or tolerance. N 3.** Every edge is dead straight and level: ridge, eaves, gutter, balcony (Evening/st_r122_long; R:st_start (320-500, 0-200)). Silent Hill f 01: ridge and eaves sag by centimetres and that alone makes the houses old. Technique: a low-frequency deformation of eaves, ridge, gutters and rails by age (5 to 30 mm over the length), before the bake.

**F1-6 One horizon. N 4.** Every one of the 71 houses has a base of 0.45 m and an upper floor at 3.20 m; the sills of the windows stand at 1.35 m (304 times) and 4.10 m (217 times) all over town, ridges between 7.5 and 8.5 m. Window bands, belts and balconies line up across lots as if it were one building (Day/st_lane_corner (270-410, 110-260), R:p_r2_lane (640-1000, 0-420)). The entrance floor is fixed, the rest is not. Technique: storey 2.55 to 2.9 m by era, sill height by room, slope 3/10 to 6/10, eaves of the lower roof between.

**F1-7 Houses do not meet the ground. N 4.** The plinth is a clean 0.45 m band that ends in a straight line on asphalt (Day/st_start (0-245, 320-350); R:st_start (0-315, 440-480); R:a4 (0-250, 550-650)). No gravel strip, drain, soil line or apron; the splash dirt of `IwTown` is a faint even tint without an edge. Silent Hill f 01 (1500-1900, 850-900): stone edge, dirt, tufts, shadow. Technique: a foot kit (concrete apron, gravel, gutter, broken edge) with a dirt mesh strip that blends into the ground picture.

## F2 Walls

**F2-1 "Barcode" weathering. N 5.**
Where: R:a1s, R:e1s, R:a4 whole walls; Day/li_pref2 (757-855, 35-240); Day/st_start (0-245, 110-260); textures Mortar, Panel, Siding, Concrete, Block, Mosaic, Shutter, Facade, signs.
Wrong: the wear is a one-dimensional noise of 96 columns over the full height of the tile, so walls look like wood grain or a printing fault. It starts at the tile seam every 2 or 4 m, not at a sill, coping, joint or bracket. The same function weathers 13 materials.
Best: Lost Judgment 03: runs start at a pipe collar, a sill end, a crack, a slab edge; between them the wall is clean.
Cause: `streaks()` in `Tools/world/textures/buildings_textures.py`; `IwTown` (`_Streak`) adds a second blind run-off noise. Technique: remove both from the albedo; bake a wear map per facade in the generator (second UV, 32 to 64 px/m, or vertex data): rain exposure from the eaves, runs traced downwards from every sill end, fixing, coping and joint, splash from below, soot at hoods; the shader blends clean, dirty and wet states with it.

**F2-2 Walls answer light with one value. N 5.**
Where: Day/gr_lane_lot (70-420, 60-325): wall luma p5-p95 21 to 34, structure 3.3; Evening/spawn_origin (650-805, 165-300); Evening/in_street (235-850, 0-150).
Wrong: render, panel, concrete, paint and tile all have one smoothness and almost no normal (83 to 97 % of the texels under 2 degrees), so a lamp makes the same flat gradient on all of them. The materials differ by colour only.
Best: in Exit 8 and Closing Shift 02 the tile is recognised by its highlights alone, in Silent Hill f 05 tin, stone and boards differ even in the dark.
Cause: normal maps from weak heights, 1 gloss map in 126 materials. Technique: rebuild each wall material from a real height field (spray render lumps 1 to 4 mm, trowel waves 0.3 to 1 m, tile faces each tilted 0.3 to 1 degree), with gloss, occlusion and a detail normal at 2 to 4 px/mm; packed in one mask.

**F2-3 The panel grid does not close. N 4.**
Where: `Bldg_Panel`; R:cl_wall (528-642, 0-720); R:boxs (607-640, 0-560); R:j2 (603-640, 235-590).
Wrong: 0.91 m boards in a 4.0 m tile: after four boards comes a **0.36 m sliver**, every 4 m, on 25 core buildings. `Bldg_WhiteMetal` has the same fault (1.2 m panels, 0.4 m rest). A builder sees it at once. Technique: joints from the generator, not from the picture: boards laid from the corner per wall, cut at openings, with sealant lines, backing and end caps as geometry or a strip texture.

**F2-4 Joints ignore openings. N 4.** The window sits across a joint that dies in the middle of the glass (R:cl_wall (530-748, 165-385)), joints run behind frames at any height (R:boxs (585-695, 90-150)), siding ribs run into the frame without an edge trim (only a sill strip and the shutter rails exist). Best: every opening is trimmed and set on the grid. Cause: world-aligned UVs. Technique as F2-3 plus a J-trim and drip kit round every opening.

**F2-5 Corners are strips of the wall itself. N 3.** The trim on siding and panel is a flat 70 x 10 mm strip with razor edges that wears the same ribs or joints as the wall (R:cl_win, R:box3 (362-392, 85-560)); brick siding and render meet in a line. A bright rounded edge is what makes a corner read in low sun. Technique: folded corner caps with a 5 to 15 mm radius and own colour, corner bricks, weighted normals on every outer edge.

**F2-6 Repairs look like stickers. N 4.** Day/st_lane_corner (637-680, 142-180): a round hole of bare plaster **in a steel panel wall**; the edge is one hard outline, no depth, no crack leaving it. In the same place Day/st_junction (726-788, 190-230) the letting sign floats on the wall. Cause: `WALL_MARKS` assigns marks by house id without asking for the wall (`b_u2_c_034` is `white_panel`). Technique: mark sets per material (dents, rust through the coating, replaced board, sealant smears for panel; map cracks, hollow patches, repainted rectangles for render) with height and gloss.

**F2-7 Mosaic tile is lost. N 3.** At 6 m the 25 mm tiles are gone and only the stripes stay, repeating every metre: R:f3 (275-1005, 50-180), R:f2 (640-1030, 265-540). Technique: per-tile tilt and gloss in a mip-aware map (roughness from normal variance), 4 m variation, damaged and replaced tiles.

**F2-8 Dark boards are brown noise. N 3.** Timber albedo 41 to 54, 96 % flat; the side wall of the doll shop in Day/li_pref2 (0-160, 165-265) is one brown plane. Silent Hill f 01 (1510-1920, 60-890): battens, lapped boards, nails, bleached and stained parts. Technique: real boards and battens in geometry near the route, 8 to 12 board variants, wear by rain exposure.

**F2-9 One render for all. N 3.** Beige, grey, white, pink and the plinth are one picture with a tint; the wave pattern repeats every 4 m and lies at the same spot on neighbours. Technique: at least four renders (lysine spray, comb-trowelled, stucco lumps, smooth repaint) with a random offset per house.

## F3 Roofs

**F3-1 Tiles are painted, not formed. N 4.**
Where: `Bldg_RoofTile` (rolls lit from the left in the albedo, luma 92 to 194); Day/st_lane_corner (778-960, 55-95), Day/li_pref2 (0-270, 110-165): regular grey stripes; R:d1 (270-1090, 120-190).
Wrong: the courses are stepped and the eave row has lips, but between eave and ridge every roll is only a picture: its highlight stays on the same side at any time of day, and a normal of 5 degrees cannot answer a low sun. Best: Silent Hill f 01, 04: eaves with real tile ends against the sky.
Technique: neutral albedo; normal from the true profile (up to 45 degrees); within 15 m of the route the first four rows, ridge and verge as geometry, the rest parallax or normal; tone variation per tile.

**F3-2 Rain runs across the metal roof. N 2.** In `Bldg_RoofSeam` the streaks are transposed (`streaks(n, rng).T`): they lie at right angles to the seams, along the eaves. Water does not do that. Technique: runs along the seam, rust at the lower edge and at clips, seams as geometry on near eaves.

**F3-3 Straight prisms. N 3.** Hips and gables are exact planes with ruler-straight ridge, hip and eave; the ridge stack and its end plaques exist but are a flat outline (`oni`: a plaque) and read as two knobs (R:d1 (630-655, 115-128), Day/li_pref2 (100-125, 100-115)); the bell tower roof is a plain pyramid (R:p_bell (515-728, 253-375)). Technique: curve of 20 to 60 mm at eaves and hips on tile roofs, sculpted end tiles in three designs, verge tiles with a hanging edge, mortar in the ridge that has aged.

**F3-4 Eaves from below are blank. N 4.** The soffit is one flat colour without a picture, with one dark strip as a vent (R:a4 (185-285, 20-120), R:p_u1_eaves (1040-1280, 0-190)); a walker looks at eaves all day. Best: board joints, punched vents, rafters on old houses, stains behind the gutter. Technique: soffit kit by era; rafters and boards for the tiled ones.

**F3-5 Gutters and pipes are clean flat tubes. N 3.** Five- and six-sided, one flat colour; brackets and swan necks are there, but no joint sleeve, stain, dent or sag (R:a2 (1060-1110, 0-500)). Technique: kit with sleeves, elbows with radius, sagging length, stain and lichen, 10 to 12 sides with smooth normals.

**F3-6 Flat roofs and roofs seen from the overpass. N 2.** 64 px/m, no normal, no membrane joints, no drains or puddle rings; 49 of 156 core roofs. Technique: sheet joints every metre, upstands with flashing, puddle gloss map.

## F4 Windows

**F4-1 By day a window is a grey card. N 5.**
Where: Day/st_start (68-195, 30-112) and (110-162, 208-262); Day/st_junction (three windows in (675-890, 50-262)); Day/li_pref2 (890-915, 45-145).
Wrong: vertical pinstripes inside a line. No sky in the glass, no dark room behind, no thickness; glass and wall have the same brightness. Glass is what makes a real street sparkle by day.
Best: Ghostwire 11: every pane mirrors sky and opposite wall and shows a dark room with a lit spot; Forza 6 01: glass is the strongest contrast of the front.
Cause: dark windows are 16 drawings with a weak sky mirror; frame and glare are painted into the picture. Technique: pane = separate layer with box-projected street reflection (one small cube per street section), slight waviness and tilt per pane so that neighbours reflect differently, behind it an interior-mapped room with curtain at its real depth of 60 to 100 mm.

**F4-2 One window for 2083. N 5.** No insect screens (almost every Japanese window has a half-pane screen), no casement, louvre (jalousie), outward-tilting, corner, bay or kitchen window, no wired glass; the doll shops get the same aluminium construction painted dark. Where: any lane picture; R:p_r2_lane. Technique: eight constructions as parts (sliding with screen, jalousie, tilting, casement, fix + vent, bay, old steel, timber) with 25/70/100 mm frames in four finishes.

**F4-3 The teddy bear in the office. N 4.** R:f2 (320-400, 180-262) **and again** (795-845, 180-262) in the same row of five; R:f1 (495-545, 235-262) in the parking office; R:c1 (455-495, 205-225); R:a2 (645-700, 390-450). The same rabbit and bear stand in homes, a building firm and an office. Cause: the picture is chosen by row, not by use; 16 columns for the whole town. Technique: contents by room type and building type, no picture twice within 40 m, 60 or more variants from parts (curtain, blind, objects, lamp).

**F4-4 Night windows are icons. N 4.** Night/li_home (150-490, 45-260): black rectangles; Evening/st_curve and walk 010, 013: orange stamps. The interior room has one ceiling lamp and furniture as colour patches. Best: Closing Shift 06 and Ghostwire: warm and cold rooms, half-drawn curtains, lamp out of view, falloff on walls. Technique: 12 to 16 real rooms rendered once into cube or layered pictures (own scenes), 3 light states.

**F4-5 Shutters are all shut boxes of one kind. N 3.** 132 closed ones wear one 0.5 m ribbed picture; boxes are grey bars wider than the window and read as eyebrows (R:c2 (345-935, 80-205), R:a1 (285-470, 30-65)). Technique: old amado pockets, slat shutters half down, perforated blinds, box depth and colour by era, slats as geometry within 6 m.

**F4-6 Frames have no material. N 3.** Flat colour, no anodised sheen, dirt line, seal or corner joint (R:cl_win (385-910, 125-475)). Technique: trim sheet with aluminium profiles (normal, gloss, corner cuts, rubber).

**F4-7 No reveal or sill. N 3.** The frame stands 20 mm proud on every wall, also on brick and render; no reveal shadow, no head flashing. Technique: by wall type: 60 to 90 mm reveal in tile and concrete, flush with drip on siding.

**F4-8 Hanging blinds hide nothing that works. N 2.** Sudare are stiff flat boards 1 to 2 cm before the wall, all the same length (R:a3 (680-885, 295-435)), one hangs in front of shutters. Technique: sag, folds, ropes, half-rolled states, translucency at dusk.

## F5 Shops

**F5-1 Goods are vector icons on cards. N 5.**
Where: Night/li_store (whole front; magazine strip (712-800), (805-890), (900-960) x (250-305) is one picture three times); `Bldg_StoreGoods` (1024 px for the whole store), `Bldg_ShopGoods`; Evening/li_shopfront (280-960).
Best: inKonbini 01, 07, 08: every can, box and magazine is an object with label, price tag, gaps and rows in depth; even the stylised rival wins clearly.
Technique: product kit of 60 to 80 low models (20 to 120 triangles) with own label sheet of 2048, set by shelf rules with gaps and leaning items, instanced; impostor beyond 8 m.

**F5-2 The upper half of a shop front is nothing. N 4.** Evening/st_shop_doll, li_shopfront (0-960, 0-60): black void; R:c1 (350-960, 0-300), R:p_u1_shop (250-920, 0-170): plain wall, two or three equal windows. Best: Forza 6 01, Silent Hill f 01: sign boxes, brackets, awning gear, cables, side signs at three depths. Technique: a facade kit "over the shutter": kanban with frame and fixings, projecting sign with arm, lamp arms, awning cassette, conduit, old sign shadow.

**F5-3 Signs are one template. N 4.** `Bldg_SignBand`: about 41 boards, 2 fonts, 7 colours, one layout, about 19 % of the sheet empty; name repeated side by side on one front (R:f3 (275-1005, 275-315)); **the motor shop's balcony covers half of its own name** (R:c3 (462-820, 150-285)). Best: hand-painted, cut-out letters, light boxes with tubes, faded tin, stickers. Technique: 20 designed boards by trade and decade, real letters 10 to 30 mm deep on some, and a rule that nothing stands before a sign.

**F5-4 Shutters are one drawing in five colours. N 4.** Day/spawn_origin (25-325, 195-395); R:c2 (285-890, 320-575), R:c3 (110-1070, 320-575): perfect ribs, the same barcode, painted notices at 205 px/m that do not lie on the slats. Technique: slats as geometry near, bottom bar, handle, lock, side rails, dents, rust at the foot, painted-over names, graffiti only as own marks.

**F5-5 Doll shops share one room. N 4.** Evening/st_shop_doll: neighbour (0-165) and shop (280-960) have the same shelf wall, tiers and plinths; R:d1 (0-185, 315-515) against (310-970, 320-515). These are the town's identity. Technique: three layouts, five display sets with depth and glass cases, dolls as models in the first row, textile sheen.

**F5-6 Glass fronts without a front. N 3.** Posts and rails are plain square bars; no door closer, stickers at hand height, dirt on the lower glass, floor track, or reflection that moves (R:p_u1_shop (240-930, 265-630), R:f1 (380-640, 345-540)). Technique: shop front kit as F4-6 with stickers, hand prints, base plate.

**F5-7 Convenience store is a shoebox. N 4.** 22 m, 1,518 triangles, a fascia that is empty but for one word (Night/li_store (130-550, 110-165), R:p_store (182-460, 310-360)), no soffit lights, flat counter. Technique: fascia as a light box with visible tubes and bends, 3D letters, soffit lights, entrance mat, service counter kit.

**F5-8 Machiya are boxes with a board. N 4.** The four doll shops stand on a rectangle with 5 flat glass bays; posts are plain bars without beam, sill or joint, the lattice is a picture on a card 8 cm before the wall, side wall blank (Day/li_pref2 (0-160, 165-265)). Best: Silent Hill f 01. Technique: timber frame first, then infill: posts 120 mm, sill, lintel, deep lattice of bars, plaster with soot line, copper gutter.

## F6 Blocks

**F6-1 Fronts are a stamp. N 4.** R:f2 (285-995, 180-265): five equal windows; R:f3 two rows of five; R:e1 three equal bays, R:e2 three equal doors; Evening/st_r122_long (630-830, 75-270). Best: Ghostwire 11: pilasters, slab edges, recessed bays, varied sashes, canopies. Technique: structure first (columns, beams, slab edges as relief of 50 to 150 mm), then bays with their own fill; ground floor as its own order.

**F6-2 Half of the office ground floor is blank. N 4.** R:f1 (640-930, 320-540), R:f2 (640-1030, 265-540). No letter boxes, no side door, no shop, no vents. Technique: ground floor program (entrance, shutter bay, bin room, meters, sign board).

**F6-3 Vertical rain stripes on ceilings. N 4.** Undersides of galleries, balconies and pilotis carry the wall's streaks and fan out in perspective: R:e2 (30-1240, 120-165), R:j2 (410-880, 60-105), R:f3 (310-970, 322-362), R:a4 (330-870, 250-282). Cause: one material on all faces of a slab. Technique: soffit material (board-marked paint, lime stalactites at joints, drip groove, peeling).

**F6-4 Outer stairs are a ramp. N 3.** R:e2 (140-245, 430-535): a sloped slab, rails as a card. Technique: steel stair kit with treads, stringers, bolts, landings, rust at the welds.

**F6-5 Pilotis are empty. N 3.** Evening/st_r122_long (190-400, 330-480), Day/st_railroad (130-360, 0-300): bare columns, back wall, no pipes, lamps, bumpers, beams; bay numbers 25 and 26 are part of the floor picture. Technique: beam grid, drain pipes, tube lights, wheel stops, wall scuffs at bumper height.

**F6-6 The scaffold is a wire drawing. N 3.** Day/st_railroad (545-960, 0-320), Day/st_scaffold_cafe: four-sided pipes, no couplers, bases, ties, plank hooks; the net is a soft wave picture. Forza 6 01 has it right at the same distance. Technique: frame-scaffold kit with couplers, jacks, clamp boards, net with eyelets, sag and light through it.

## F7 Boxes and sheds

**F7-1 Dark slab with four holes. N 5.** Day/gr_lane_lot (70-420, 60-325): the largest thing in the picture and no information at all; R:gr_lane_lot (85-555, 78-440), R:boxs (255-1025, 0-570: four windows of four sizes, none aligned). Best modern box houses are composed: aligned slits, a recessed porch in timber, a shadow joint at parapet and base. Technique: front patterns drawn on the module, 40 mm shadow gaps, parapet cap with returns, second material turning the corner, real ribs with light.

**F7-2 Two-tone fronts stop at the edge. N 3.** The panel field ends in a line with no trim on the ribbed field (R:box3 (636-644, 85-560); Day/li_pref2 (850-856, 20-240)). It looks like a texture border. Technique: change of plane of 60 to 120 mm with a corner profile.

**F7-3 Sheds have living-room windows. N 3.** R:j2 (435-610, 375-490) twice the 1.65x1.1 window in a garden shed; open workshop R:j1 (325-885, 335-590): empty rack, two cubes, a flat block as bench. Technique: tool and timber kit, corrugated sheet with overlapping edges, frame seen from inside, bare bulb.

**F7-4 Porch slab and pad are clean plates. N 2.** R:box3 (75-630, 570-720): barcode lying on the ground as concrete; the canopy is a flat plate. Technique: broom finish, joints, tyre marks, rust drips.

## F8 Things on houses

**F8-1 Everything small is plastic. N 5.** All fittings wear flat colour (see 75 %). R:a4 (315-870, 110-230), R:a2 (165-605, 110-280), R:p_r2_lane (740-845, 190-270). Small parts are what a walker sees at 2 m, and nothing tells steel from PVC from aluminium. Technique: one 2048 trim and kit sheet (albedo, normal, gloss/metal/occlusion) for all fittings: screws, seams, rust, chalking, dirt in corners; UVs per part by the generator. This is the cheapest single step with the largest gain.

**F8-2 Balcony = concrete shelf with bars. N 4.** On 54 of 71 fronts, 3.6 to 4.8 m wide, up to 0.9 m deep: a 20 cm **concrete slab stuck on a timber house**, without brackets, posts or drain, under the same 18 mm bars (Day/st_lane_corner (80-245, 80-185); R:a4 (315-870, 110-282)). Technique: five types by era (steel cage, FRP panels, aluminium with frosted infill, recessed loggia, timber drying deck), brackets and rain drain.

**F8-3 One air conditioner. N 3.** One model for the whole town: a 16-sided black hole with seven thin bars, no fan, no side louvres, no label; the hose is one straight box up the wall (R:boxs (320-392, 512-575), (400-412, 368-555)); on the far houses it is a black ellipse in the picture. Best: Lost Judgment 03 (0-155, 545-705): fan, frost, dirt, rack. Technique: three makes with fan and ring grille, tape-wrapped pipe with bends, drain hose, wall rack, stain below.

**F8-4 Front doors have no relief. N 3.** Eight leaves with painted bevels, no normal map; the dirt at the foot is drawn as a row of spikes and looks like grass (R:e2 (305-365, 512-528), three times). Technique: modelled leaf, frame, handle, lock, letter slot; four families by era.

**F8-5 The wire stops at the hook. N 3.** 115 service drops reach a wall hook and end there: no drip loop, no cable down the wall, no phone box; the meter has its own 0.45 m of conduit that leads to nothing (`elec_meter`; Day/st_junction (675-890, 50-262)). Lost Judgment 03 and Ghostwire 11 live from exactly these runs. Technique: route solver from the hook down the corner to the meter and to phone and aerial boxes, clips every 0.4 m, loose loops, old dead cables.

**F8-6 Laundry, plants and lamps by dice. N 2.** Cut-out cards of equal height (R:gr_plaza_trees (980-1280, 95-140)). Technique: cloth from a simulated set of 12, pegs, hangers, poles, wind.

**F8-7 Hoods, boxes, meters float. N 3.** Cubes placed on the wall without shadow gap, screws or run (Day/st_lane_corner (600-650, 195-215), R:st_lane_corner (795-835, 262-285)). Technique: back plate, sealant, stain below, conduit.

## F9 Far town and landmarks

**F9-1 The town ends after one row. N 5.** Day/st_backdrop_row (0-250, 215-310), (530-665, 95-215), (690-960, 155-315); R:st_backdrop_row, R:li_pref2 (580-1280, 120-400): boxes in four flat colours with printed windows, seen from the main street at 30 to 60 m. Best: far rows keep silhouette (balconies, stairs, tanks, signs) and value structure. Cause: 683 houses, one 8x4 picture, 52 triangles + roof parts. Technique: 40 to 60 far houses made by reducing the real generator houses (own silhouettes, normal and gloss from the near version in an atlas), chosen by street.

**F9-2 Landmarks have less geometry than one window row. N 5.** Hall (40 x 18 m) 454, museum (45 x 45 m) 256, station (45 x 12 m) 678, canopy (68 m) 304 triangles. Day/gr_parked_cars (0-960, 0-110); R:p_hall (0-1280, 100-485): a plain band on bare posts, grey glass; R:p_station (425-1045, 200-475): glass box on stilts, 64 px/m name. These are the places that make the town Iwatsuki. Technique: hero models by hand-written builders from the photographs: louvre as real slats, glazing with depth, roof edge, gutters, entrance, signage; 8,000 to 20,000 triangles each with far versions.

**F9-3 The bell tower is a table with a hat. N 4.** R:p_bell (515-728, 253-470): four posts, two rails, a pyramid; the bell has 10 flat sides. For the one listed monument of the town that is the weakest model of all. Technique: true joinery (nuki beams, wedges, bracket arms), curved tile roof, bell with nipples and relief, stone base with fitted blocks.

**F9-4 Condo tower wears the house picture. N 3.** 690 triangles, facade at 64 px/m behind slabs (R:p_r3_condo): brown wall with house windows and roller doors behind grand balconies. Technique: own bay set with door-high sashes, partition panels, slab edges, glass balustrades.

**F9-5 The lit far windows are stamps. N 3.** Evening/st_curve, li_gap, walk 010, 013: equal small orange rectangles on black flats. Technique: varied width, brightness and colour, stairwell strips, balconies in front, glow falloff in the far atlas.

**F9-6 The plaza canopy is a plate on sticks. N 3.** 304 triangles for a roof of 3.6 x 68 m that is walked under. Technique: beams, joints, skylights, lamps, drain pipes, bolts, underside panels.

## F10 Café shell

**F10-1 The ceiling is a black hole. N 4.** Day/in_tables (0-960, 0-180); Evening/in_booths, in_queue: one charcoal colour, no beams, boards, track, duct relief. Best: Closing Shift 01. Technique: exposed joists or slats with depth, painted ducts, light spill that shows them.

**F10-2 The upper floor of the hero building is bare render. N 4.** Evening/in_street (235-850, 0-150): two identical windows (360-452, 33-97) and (672-765, 35-97) with **the same stain under both sills**. Technique: as F1/F5: old sign fixings, conduits, awning, different windows, own stains.

**F10-3 Walls are paint fills. N 3.** `Cafe_WallPaint`: 232 to 247, three meandering "cracks" that look like coastlines; the dado's wear is horizontal motion blur (`Cafe_Dado`, whole width between 0.6 and 0.85 of the height) and repeats every tile; panel mouldings of `Cafe_Walnut` are painted lines. Technique: real mouldings, skirting, chair rail; wear painted per wall where chairs and bags touch.

**F10-4 Floors are flat grids. N 3.** `Cafe_TileGrey` 97 %, `PlankDark` 97 %, `Walnut` 98 % flat; no per-tile tilt, worn path, dull and shiny zones. Technique: gloss from a walk map (door, counter, tables), tile tilt, chips.

**F10-5 The front board is one long band. N 4.** Day/st_scaffold_cafe (95-960, 120-260): the full 12 m front in orange-brown without joint, fixing, edge or sun bleaching. Technique: boards with butt joints, fixings, cap flashing, weather gradient. The back yard wall, Night/in_yard (490-960, 0-540), is one featureless plane and needs the service wall of F1-3.

## F11 Stations

**F11-1 Stair and gable walls are paper planes. N 4.** Iwatsuki east_stairs: pink planes, and the name board (120-550, 97-210) stands on a beam with nothing behind it; Higashi south_forecourt: side walls (370-430) and (595-745) x (135-330) without thickness, joint or cladding. Technique: folded cladding with joints, copings, columns and bracing, glazed stair sides.

**F11-2 Roof of 東岩槻 is a black prism. N 4.** South_forecourt (342-785, 43-135). No seams, edge, gutter, vents. Technique: standing seams, fascia and soffit with light, gutter and downpipes, columns.

**F11-3 Passage without grid or grime. N 4.** passage_gates, paid_concourse, gates_free_side (0-960, 0-150): the ceiling reads as one grey plane, walls as repeated clean panels. The Exit 8 wins with tiles, gloss and grid alone. Cause: `T_HallCeil` has no normal and no gloss map, and its painted grid is lost in the picture. Technique: T-bar as geometry, tiles sagging by millimetres, stained and replaced ones, recessed lamps with rims, diffusers, tile walls with gloss variation.

**F11-4 Plaza buildings are placeholders. N 4.** Iwatsuki plaza: car park (655-945, 195-330) with empty floors, plain block (208-325, 210-330), black mansard (400-560, 170-330); Higashi north_shops (610-960, 160-305) two grey blocks with one window pattern; night: black plane (640-960, 45-240). Technique: use the town generator's best houses here; car park with ramps, cars, lamps, fence.

**F11-5 Shop windows of the stations are blank. N 3.** passage_enter (580-960, 70-350): equal dark panes; shop_windows (0-485, 0-115), (530-960, 0-130) plain wall, awning a flat wedge (0-465, 113-150). Technique: F5 kits.

**F11-6 Station signs at 64 px/m on a stained strip. N 3.** R:p_station (640-742, 203-228): the name of the town's station is a small board with a barcode; real one: large cut letters on the parapet. Technique: letters as geometry with standoffs and light.

---

## Ranking over all families, worst first

Order = notice x screen time x distance from the best.

| # | Point | N | One line |
|---|---|---|---|
| 1 | F1-1 | 5 | 71 houses, one box under one prism: no wings, no lower roofs, no set-back |
| 2 | F8-1 | 5 | 75 % of the triangles are flat plastic colour: no texture on any frame, pipe, rail, gutter |
| 3 | F2-1 | 5 | Barcode weathering on 13 materials, tied to the tile seam and not to sills, joints or copings |
| 4 | F4-1 | 5 | By day windows are grey pinstriped cards: no reflection, no depth |
| 5 | F1-2 | 5 | 9 fronts for 71 houses, 3 window sizes |
| 6 | F2-2 | 5 | Walls have no material: 1 gloss map in 126, normals flat; everything answers light the same way |
| 7 | F9-2 | 5 | Hall 454, museum 256, station 678 triangles: the landmarks are blockouts |
| 8 | F9-1 | 5 | The far town is printed boxes, visible from the main street at 30 to 60 m |
| 9 | F4-2 | 5 | One window construction 2083 times, no insect screens |
| 10 | F5-1 | 5 | Goods are vector icons on cards; the magazine rack is one strip in every bay |
| 11 | F7-1 | 5 | The dark box house: a black slab with four random holes |
| 12 | F1-4 | 4 | No eras, no makers |
| 13 | F1-7 | 4 | Houses stand on the ground like boxes on a table |
| 14 | F1-6 | 4 | One horizon: all sills at 1.35 and 4.10 m, all upper floors at 3.20 m |
| 15 | F2-3 | 4 | Panel grid with a 0.36 m sliver every 4 m |
| 16 | F5-2 | 4 | Nothing above the shop window |
| 17 | F1-3 | 4 | Dead side and upper walls |
| 18 | F5-3 | 4 | Signs from one template, one hidden by its own balcony |
| 19 | F9-3 | 4 | The bell tower, the town's emblem, is the simplest model |
| 20 | F6-1 | 4 | Offices and flats are stamped bays without structure |
| 21 | F3-1 | 4 | Roof tiles between eave and ridge are painted, with a fixed light and normals of 5 degrees |
| 22 | F5-8 | 4 | Machiya without a timber frame |
| 23 | F4-3 | 4 | The same teddy bear in homes and offices, twice in one row |
| 24 | F6-3 | 4 | Rain stripes on ceilings |
| 25 | F2-6 | 4 | Plaster hole in a steel wall, hard outline |
| 26 | F11-1 | 4 | Paper-thin station walls, name board in the air |
| 27 | F11-3 | 4 | Station passage without grid, gloss or age |
| 28 | F3-4 | 4 | Blank soffits |
| 29 | F5-4 | 4 | One shutter drawing in five colours |
| 30 | F8-2 | 4 | One balcony on 54 of 71 fronts: a concrete slab on a timber house |
| 31 | F4-4 | 4 | Night windows as orange or black stamps |
| 32 | F5-5 | 4 | Doll shops share one room |
| 33 | F10-2 | 4 | Café upper floor: two equal windows with the same stain |
| 34 | F11-4 | 4 | Placeholder blocks round both station squares |
| 35 | F5-7 | 4 | Convenience store with 1,518 triangles and an empty fascia |
| 36 | F2-4 | 4 | Joints ignore openings, no trims |
| 37 | F10-1 | 4 | Café ceiling is a black hole |
| 38 | F11-2 | 4 | 東岩槻 roof is a black prism |
| 39 | F6-2 | 4 | Blank half of the office ground floor |
| 40 | F10-5 | 4 | 12 m café board without a joint; blank back wall |
| 41 | F3-3 | 3 | Straight roof prisms, end tiles as flat plaques |
| 42 | F1-5 | 3 | No sag, tilt or tolerance |
| 43 | F2-7 | 3 | Mosaic tile vanishes at 6 m |
| 44 | F2-5 | 3 | Corner trims with razor edges in the wall's own picture |
| 45 | F8-3 | 3 | One air conditioner without a fan |
| 46 | F4-5 | 3 | One shutter picture, boxes like eyebrows |
| 47 | F6-6 | 3 | Scaffold without couplers, bases or planks that rest on anything |
| 48 | F7-2 | 3 | Two-tone fronts end in a line without a change of plane |
| 49 | F4-7 | 3 | No reveals |
| 50 | F8-4 | 3 | Doors without relief, dirt that looks like grass |
| 51 | F9-4 | 3 | Condo tower wears house windows |
| 52 | F2-8 | 3 | Timber as brown noise |
| 53 | F6-5 | 3 | Empty pilotis |
| 54 | F4-6 | 3 | Frames without aluminium |
| 55 | F8-5 | 3 | The service wire stops at the hook, the meter hangs on nothing |
| 56 | F8-7 | 3 | Boxes and hoods float on the wall |
| 57 | F10-3 | 3 | Café wall wear: coastline cracks, motion-blur scuffs |
| 58 | F9-5 | 3 | Far lit windows are equal stamps |
| 59 | F10-4 | 3 | Café floors without tilt, gloss change or walking paths |
| 60 | F6-4 | 3 | Stairs are a ramp |
| 61 | F11-5 | 3 | Blank shop windows in the stations |
| 62 | F9-6 | 3 | Plaza canopy is a plate on sticks |
| 63 | F2-9 | 3 | One render for all houses, same offset |
| 64 | F3-5 | 3 | Gutters and pipes as clean six-sided tubes |
| 65 | F5-6 | 3 | Shop glass without threshold, gear or dirt |
| 66 | F7-3 | 3 | Sheds with living-room windows |
| 67 | F11-6 | 3 | Station name at 64 px/m |
| 68 | F3-2 | 2 | Rain runs across the metal roof |
| 69 | F3-6 | 2 | Flat roofs at 64 px/m |
| 70 | F4-8 | 2 | Stiff blinds |
| 71 | F7-4 | 2 | Pad with barcode |
| 72 | F8-6 | 2 | Laundry cards |

## Five causes behind most of it
1. **Massing:** one rectangle, one roof (1, 5, 11, 12, 14, 41). Without a plan-based house generator no texture work makes this street the best.
2. **Flat colour for parts:** one trim and kit sheet with normal, gloss and occlusion lifts 2, 30, 44, 45, 54, 56, 64 at once and costs about 20 MB of the 45.
3. **Wear that does not know the building:** a generated wear map per facade replaces `streaks()` and lifts 3, 6, 24, 25, 33.
4. **Glass:** reflection, tilt, real rooms, eight constructions lift 4, 9, 23, 31, 49, 61.
5. **Hero places built like filler:** hall, museum, station, bell tower, doll shops, store need their own builders (7, 10, 19, 22, 26, 32, 35, 38).

Judged and measured on the pictures and files named above. Not judged: movement, frame rate, Direct3D 11 output, and pictures of the bell tower in the engine (only my own render was available).
