# V5 fronts and roofs: result of graphics round 1

Branch `fr/v5` (from the common base, with `fr/v1` merged for its glass). Merges into `fr/g1` without a conflict (tried with `git merge-tree`).
Pictures: `/home/user/fr_work/graphics/r1/V5/<view>_<time>_before|after.jpg` (960 x 540, game camera and filter).
Most evening "after" pictures have a QUICK bake (1 texel per metre, one bounce). NO bake (flat ambient, other wall brightness than in the game) have all night and day ones and, in the evening,
`*_10`, `obai_4`, `hiiragi_4`, `arai_4`, `clinic_4`, `chihagi_4`, `close0`, `li_shopwalk`, `st_shop_doll`, `st_pref2_long`. None has V2's
lamps in front of the shops: judge fronts, windows, signs and outline in them, not the light on the pavement. "Before" is the state of the critics' round (`r0`); close-ups of single shops
have no "before".

## Built

| Change | What | Where |
|---|---|---|
| ST-9 | 11 fronts have a real room behind the glass: four doll shops (seven-step red stands with hina dolls, glass cases, boxes, folding screens, paper lamps, armour helmet), sweet shop, pharmacy, estate agent, soba shop, tatami shop, a café in the mound flats, the clinic's waiting room. Rooms are 2.4-2.8 m deep, their light is baked by the generator into vertex colours (tubes, spots, shadow rays), so they cost no lamp and no lightmap. Sliding doors stand in the door bay, noren hang behind the glass line or in the door | `Tools/world/blender/shop_rooms.py`, `textures/shop_textures.py`, shaders `IwShopRoom`, `IwShopPane` |
| ST-9 night | The same panes become shutters (painted shop name, rust, dents, all different), blinds or a curtain. One doll shop, 久寿堂 (`b_p2se_08`), keeps its glass and one small paper lamp at the back | `*_Night` materials |
| ST-9 | Convenience store: glass door down to the floor in the middle bay, frames, fascia. Lit and closed fronts without a room got new pictures | `buildings.py`, `Bldg_ShopFront`, `Bldg_StoreFront` |
| ST-10 | Facade atlas of 8 x 4 bays (it was 4 x 4), 7 lit bays of 32 in the evening and 3 at night, all different; each side starts at its own bay. 59 houses of the second row are now 4-6 storey blocks (never next to each other, none near the tower), 275 balconies on the side that looks at the railway or the route, 113 poles with washing, eaves 0.60 m | `buildings.py` `build_backdrop`, `backdrop_kit.py` |
| ST-11 | 269 aerials (all point to the same transmitter), 126 tanks, 89 lift huts, 76 roof railings, 294 wall air conditioners, 234 on roofs, 115 tile ridges with end tiles, one 12 m phone mast; also on the flat roofs of the core | `backdrop_kit.py` |
| ST-12 | Sign bands with tube lobes in their own emission picture, coloured grounds, larger letters. Closed old shops: about one third still has its sign lit in the evening. The wooden boards of the doll shops are lit by two small lamps (`IW_Bldg_SignSpot`). At night the lit bands run at 0.65 of the evening (`_Night` materials), so white grounds do not clip (band of the convenience store at night: 21 % of its pixels at white before, 0 % now) | `buildings_textures.py`, `buildings.py` |
| ST-13 | The 14 side walls that a walker sees best (chosen by free sight from the routes): one large mark on 9 of them (painted 日用品, 味噌 醤油, 月極駐車場, 貸店舗 ...), and down pipes, meters, vents, small windows, an air conditioner. Nothing is deeper than 0.15 m below 2.2 m | `WALL_MARKS`, `Bldg_WallMarks` |
| LI-13 | 16 different lit windows (curtains, blinds, shoji, kitchen, stairwell, television blue, dim and bright), brightness in the emission picture with a roll-off that keeps the hue. Share of lit windows 29 % in the evening as before; at night 14 % (it was 21 %), with the extra ones of the back yards 18 %. Ground floors take the dim ones | `Bldg_WinLit`, `buildings.py` |

All names, texts and prices are invented; no phone numbers, no real brands, no people in windows.

## Dropped, with the reason

- Side walls `b_r122wl_01`, `b_p2nw_08` (the neighbour stands 0.7 m away: nobody can see them) and the yard wall of the café (V6 owns it).
- Outside steel stair on a block: it needs a collider or it looks walkable.
- Ridge ends of 0.25 m (ST-11): from the gable side they looked like chimneys; built with 0.12 m.
- Rooms with 1,200-2,500 triangles for the doll shops: the stands need 3,900-6,600.

## Numbers

Whole buildings: 820,740 -> 912,850 triangles, 107 -> 123 materials, 3 new textures (2048), facade atlas 2048 x 1024 instead of 1024 x 1024.
Triangles and draws in the frustum, no occlusion culling; shadow = casters within 40 m. "Before" is the same count with the old building meshes, WITHOUT V4's savings
(V4: triangles -3 to -11 %, shadow -6 to -16 % in his views). The kit and the rooms cast no shadow.

| View (evening) | Triangles | Draws | Shadow casters | Triangles + shadow |
|---|---|---|---|---|
| li_shopwalk | 676k -> 718k (+6 %) | 3362 -> 3393 (+1 %) | 353k -> 360k (+2 %) | +5 % |
| st_shop_doll | 301k -> 330k (+10 %) | 1204 -> 1235 (+3 %) | 343k -> 350k (+2 %) | +6 % |
| suika_4 | 130k -> 160k (+23 %) | 450 -> 480 (+7 %) | 344k -> 351k (+2 %) | +8 % |
| obai_4 | 1095k -> 1155k (+5 %) | 3808 -> 3881 (+2 %) | 340k -> 355k (+4 %) | +5 % |
| higurashi_4 | 2325k -> 2401k (+3 %) | 9894 -> 9962 (+1 %) | 436k -> 451k (+3 %) | +3 % |
| kaneko_4 | 1873k -> 1934k (+3 %) | 7500 -> 7571 (+1 %) | 338k -> 345k (+2 %) | +3 % |
| st_pref2_long | 562k -> 589k (+5 %) | 2679 -> 2707 (+1 %) | 341k -> 348k (+2 %) | +4 % |
| st_junction | 273k -> 315k (+16 %) | 735 -> 783 (+7 %) | 459k -> 474k (+3 %) | +8 % |
| st_backdrop_row | 56k -> 88k (+58 %) | 190 -> 216 (+14 %) | 370k -> 378k (+2 %) | +9 % |
| rail_out2 | 92k -> 125k (+35 %) | 152 -> 178 (+17 %) | 402k -> 415k (+3 %) | +9 % |
| st_origin_fronts | 1459k -> 1513k (+4 %) | 5789 -> 5846 (+1 %) | 452k -> 460k (+2 %) | +3 % |
| st_r122_long | 1998k -> 2051k (+3 %) | 8954 -> 9015 (+1 %) | 468k -> 470k (+0 %) | +2 % |
| wall_west_pharmacy3 | 197k -> 239k (+21 %) | 461 -> 508 (+10 %) | 448k -> 463k (+3 %) | +9 % |
| walk_002 | 578k -> 618k (+7 %) | 1527 -> 1571 (+3 %) | 413k -> 428k (+4 %) | +6 % |
| walk_004 | 723k -> 760k (+5 %) | 2500 -> 2527 (+1 %) | 414k -> 427k (+3 %) | +4 % |
| walk_006 | 323k -> 355k (+10 %) | 1159 -> 1183 (+2 %) | 402k -> 410k (+2 %) | +6 % |
| walk2_002 | 489k -> 511k (+5 %) | 2126 -> 2143 (+1 %) | 362k -> 369k (+2 %) | +4 % |
| walk2_008 | 126k -> 142k (+13 %) | 347 -> 361 (+4 %) | 308k -> 313k (+2 %) | +5 % |
| spawn_mound | 521k -> 556k (+7 %) | 1700 -> 1726 (+2 %) | 429k -> 436k (+2 %) | +5 % |
| spawn_crossing | 769k -> 815k (+6 %) | 2269 -> 2322 (+2 %) | 293k -> 301k (+3 %) | +5 % |

Mean of 36 views: triangles +6.1 %, draws +1.6 %, shadow casters +2.3 %, triangles and shadow together +4.7 %. The large percentages belong to small views (under 330k triangles)
that look at the backdrop or stand in front of a doll shop; the heaviest views (1.5 to 2.4 million) grow by 3 to 5 %. Backdrop: 15,000 -> 64,000 triangles in four chunks.

The integrator must run `render_census.sh` on the merged state: only that shows whether every view stays inside +5 %.

## The integrator must run

1. Merge `fr/v5`. The textures are committed; `buildings_textures.py` and `shop_textures.py` only if somebody changes them.
2. `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex` (30 s, 1.5 GB): writes the `Bldg_*.fbx` and the registry. The FBX are not committed.
3. `IwMaterialBuilder.BuildBatch` (writes 18 new `IW_Bldg_*.mat`: commit them with the `.meta` files Unity makes), then `IwWorldBuilder.BuildAllBatch` and the three bakes, V2's light source step as usual (it finds the new panes by name),
   `PatchPerfBatch`, `OcclusionBatch`, `IwWorldValidate`. New objects per chunk: `<building>_pane`, `<building>_shop_detail`, `<chunk>_roofkit_detail`, `<chunk>_decal`.
4. Walk means, evening and night, after the bake: fewer lit windows and signs make both darker, the shop rooms make the shop walk brighter. Not measured here (see "Not done").

## Checks

- Compile check (`wcompile.sh`) 12 x ok; `check_secrets.py` OK; `check_clearance.py` PASS (0 hits); `check_walkable.py` PASS; `check_lanes.py` PASS; `validate_layout.py` OK.
- `buildings_zfight.py`: 3 visible pairs, all three old ones in `Bldg_BackLanes` (pipes between neighbours); 0 in the new parts.
- World build in this branch: evening, night and day each 0 FAIL. Evening and night were built again with the last state of the generator.
- `check_credits.py`: 1 FAIL, the skies of V1 (see Asks); nothing of this package.
- Sight of the café, junctions and signals: nothing new stands outside the old wall planes below 2.2 m except wall things up to 0.15 m; roof parts are above the eaves.

## Not done / not happy with

- NOT done: walk means, full bakes, `IwWorldValidate`, render census, a run in the player, and any picture together with V2's lamps, V3's ground and V4's plants.
- The painted wall signs (味噌 醤油 and others) are hard to read in the evening away from a lamp; that is their old paint, but one lamp more (V2) at `b_p2nw_06` would show it.
- The rooms are drawn in full from every distance; there is no simpler version for far views.
- Dolls are plain goods with simple faces; at 1 m one sees that they are low-poly.
- A pure black board (about 1.2 x 0.7 m, 1.7-2.4 m high) hangs in front of the window of 喫茶ひぐらし beside `pr_noticeboard_001`. It was there before (`st_scaffold_cafe` in `r0`) and
  belongs to no building mesh and no prop of the layout; I did not find its owner.

## Disturbance of other runs

12:54:07 my quick evening bake started, 12:54:51 the integrator's run in `wt/v2` (`G1SeqBatch`) ended with rc 137 (killed, no memory). Probably my bake was the cause. At 13:15 my own
night bake was killed the same way; I did not repeat it.

## Lines for the tracking files

- LIGHTING.md: "Shop rooms: `IW_Bldg_ShopRoom` draws vertex colour x `_Light` (2.0 evening, 0 night with `_LampLeft` for the one lamp that stays on). They take no lightmap, no probes and cast no
  shadow (`IwWorldBuilder.Fronts.cs`). The pavement in front is lit by V2's lamps, found by the pane materials `IW_Bldg_ShopGlassLit_<Cool|Doll|Keep|Sweet|Cafe>`: their emission colour is
  not drawn, it only gives colour and strength of that lamp and of the baked glow."
- LIGHTING.md: "Lit windows: 29 % evening, 14 % night (18 % with the back yards). Emission of `Bldg_WinLit` row means 0.39 / 0.27 / 0.27 / 0.41; sash bars are black in it."
- CREDITS.md: "Bldg_ShopGoods, Bldg_ShopShutters, Bldg_WallMarks, new Bldg_Facade, Bldg_WinLit, Bldg_SignBand, Bldg_SignVert, Bldg_ShopFront, Bldg_StoreFront: own drawings,
  `Tools/world/textures/shop_textures.py` and `buildings_textures.py`; lettering in the fonts that are already credited." No external file was used.
- DECISIONS:
  - FR-200: Shop rooms carry their light in vertex colours made by the generator, not in lamps or lightmaps: no overlap with the limit of 4 Mixed lamps, same picture at every bake quality.
  - FR-201: At night all shops are shut (shutters, blinds, curtain); only 久寿堂 keeps one paper lamp on.
  - FR-202: Backdrop: 59 houses of the second row become 4-6 storey blocks. Footprints, colliders and front rows are unchanged.
  - FR-203: Share of lit windows 29 % evening / 14 % night (was 29 / 21), 16 different pictures; ground floors only take the two dim columns.
  - FR-204: Two thirds of the closed old shops keep their sign dark in the evening; the signs of the 11 open shops are always on.
  - FR-205: Roof parts beyond 40 m from a route or the track are simplified (4-triangle strips, tanks without frame) and end at 105 m.
  - FR-206: All aerials point to bearing 163 degrees with 7 degrees of scatter.
  - FR-207: Ridge ends 0.12 m instead of the critic's 0.25 m.
  - FR-208: Doll shop rooms may have up to 6,600 triangles (critic: 2,500).

## Asks

- V1 (`Tools/world/materials/looks/glass.json`): remove the two rules `IW_Bldg_ShopGlassLit` and `IW_Bldg_ShopGlassLit_Night`; no wall uses these two materials any more (WARN "look without a
  material"). The names with a suffix need no rule, they have their own shader.
- V1 / integrator: `check_credits.py` FAILs on `Assets/Iwatsuki/Art/Skies/` (5 files without a CREDITS row): V1's line is in V1_result.md.
- V3 (`SetLightmapScale`): it counts texels for `_shop_detail` and `_roofkit_detail`, which end up without a lightmap. Harmless, but they can be skipped with `IwWorldBuilder.IsFrontPart(name)`.
- V6: the yard wall of the café is still blank.
- V2: at night the sign bands give 0.65 of the evening emission (new `IW_Bldg_SignBandLit_Night`, `IW_Bldg_SignVertLit_Night`). `EmissionOf` reads that, so their lamps get weaker by the
  same factor. If the night walk mean falls under 12.0, raise the lamp factor, not the band.
- Lead / layout: the banners 冷やし中華 (cold noodles) and 氷 (shaved ice) stand in front of the doll shops, the estate agent and the sweet shop; they belong before the soba shop and the café.
- Lead: who hung the black board in front of 喫茶ひぐらし (see above)?
