# P3 buildings: result of graphics round 2

Branch `fr/p3` (base a5e7d960). Decisions FR-310..FR-318. Pictures: `/home/user/fr_work/graphics/r2/P3/`: `before/` = round 1; `after/` = this branch in
the round 1 light (evening and day, quick bake of three small lab areas); `after_p1light/` = this branch with P1's light files copied in for a trial (evening and night, same small areas; those files are P1's and are not
in this branch); `preview/` = Blender pictures with the real textures of the parts that had no game picture (flat grey daylight, no filter).

## Built

| Change | What | Where |
|---|---|---|
| Doors and porches (FR-310) | Eight drawn kinds of door (modern, carved, sliding, flat, back door, steel, shop, timber) with frame, handle, letter flap, closer and side light; house entrances lie 0.80-0.95 m deep in the wall with tiled floor and step, soffit, lamp, bell, mat, umbrella stand, plants. 87 of the 309 doors have the hall light on behind the glass in the evening, 12 of them also at night. Steps make room for a bicycle, a hose or a letter box of the layout | `entrances.py` (new), `door_textures.py` (new), `buildings.py` `door`, `shop_door` |
| Siding and foundations (FR-315) | 31 houses wear brick-pattern siding on the ground floor with a belt board above; foundations are smooth grey mortar with vents: the speckled dark band is gone | `siding_below`, `base_vents`, `tex_siding_brick`, `looks/walls.json` |
| Convenience store (FR-314) | A real room behind a clear pane: drinks wall, shelves, magazines, register, coffee, copier, posters; twelve different magazine covers in the window racks and a card on every shelf that says what is in it (お菓子, カップ麺, 日用品). Same light on the pavement as before | `shop_rooms.py` `store`, `store_textures.py` (new), `buildings.py` `store_room` |
| Dolls (FR-312) | Hina pairs, court ladies and standing dolls modelled again: robe layers, sleeves, fan, hair, painted faces. They hold at 1 m. Every glass case has its own small lamp | `shop_rooms.py`, `shop_textures.py` |
| Windows with things on the sill (FR-313) | 16 outlines (bottles, pots, clock, towels ...) 6 cm behind the glass, right parallax; both sashes look into one room | `win_things.py` (new), `IwWindow.shader` |
| Closed shutters (FR-318) | Lock, grips, letter slot, 30 notices | `shutter_things`, `Bldg_WallMarks` |
| Painted wall signs (FR-317) | Two lines, larger, letters nearly whole: readable from across the street | `_paint_sign` |
| One material for painted parts (FR-316) | 31 plain paints (frames, pipes, pots, cloth ...) became one material with a 64 px picture: 4558 -> 2739 material slots in the 9 near building files | `MB.share_parts`, `write_parts` |
| Estate agent (FR-311) | つきしろ不動産: sign, shutter, layout, `build_layout.py`, name list. Web search with only that name: no company found | |

All names, texts and prices are invented; no phone numbers, no brands, no people in windows, nothing of the story.

## Numbers

| Item | Round 1 | Round 2 P3 |
|---|---|---|
| Triangles, the 9 near building files | 849k | 918k (with the 4 backdrop files 981k; no file over 300k) |
| Material slots, the 9 near building files | 4558 | 2739 (2623 when the draws below were counted: the laundry got its own materials back afterwards, +116) |
| 33 fixed views, evening, no occlusion data (`IwDrawCount`, against the final counts of LO) | | triangles +1.5 % mean, **+3.1 % `li_shopfront`, +2.4 % `st_shop_doll`**; draws -15.6 % mean (every view -8 to -21 %); shadow triangles +1.5 %, shadow draws -13.0 % |
| Worst view with occlusion data | `li_shopfront` 145k, `st_shop_doll` 155k | 153k, 162k |
| Textures of the registries (Unity's sum) | limit 290 MB | 282.7 MB |

Two doll views are over the +2 % triangle budget: the dolls themselves are in the picture there. Their draws fell by more than a tenth.

## The integrator must run

1. Merge `fr/p3`. Textures, their `.meta` files and the registry are committed; FBX, materials and scenes are not.
2. `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex` (30-60 s, 1.5 GB): the 13 `Bldg_*.fbx`, `buildings.json` and `Bldg_Parts_*.png`.
3. `IwMaterialBuilder.BuildBatch`, then `IwWorldBuilder.BuildAllBatch` (new objects: `b_p3_store_pane`, `b_p3_store_shop_detail`), `PatchPerfBatch`, `OcclusionBatch`, `IwWorldValidate`.
   New materials: `IW_Window_LitDoor`, `IW_Window_LitDoorAll`, `IW_Bldg_Parts`, `PorchTile`, `PorchTileGrey`, `SidingBrickCream / Grey / Brown`, `StoreRoom` (and `_Night`). 23 old `IW_Bldg_*.mat` are in no registry, mesh or C# file any more and can be deleted: AluFrame,
   BlockMortar, Bronze, Crate, DishWhite, DrumBlue, Fascia, FasciaBrown, LampFrost, Mailbox, Nameplate, Pallet, PipeBrown, PipeIvory, PlantLeaf, PlantLeafDark, Plywood, PotTerracotta, PotWhite, Soffit, SolarCollector,
   SteelBrown, SteelGrey. The five `Cloth*` materials stay (laundry of the small life code).
4. **All three full bakes** (evening with shadowmask, night, day): every near building mesh changed, `Bldg_BackLanes`, `_BackLanes_2`, `_MoundLane`, `_Pref2`, `_R122_North`, `_R122_South`, `_RailRoad` (core and `_detail`), and in the
   backdrop only the material slots.
5. After all branches are merged: `git grep ひいらぎ -- Tools Assets` must print nothing. Every other branch still carries the old name in `shop_textures.py`, `build_layout.py` and `iwatsuki_layout.json` from the common base; a conflict in the
   layout file that is settled with another branch's side brings it back.

## Checks

| Check | Result |
|---|---|
| `check_clearance.py` `--props-only` on the last state | PASS, 687 props + 44 lamps, 0 hits (first run: 4 props stood in the new steps, now the steps make room) |
| `check_walkable.py`, `check_lanes.py`, `validate_layout.py` | PASS on the last state (0 failing stations; 45 paths, 3667 samples; layout ok) |
| `check_credits.py` | OK (1015 files, 7 CC BY works, 9 fonts); no external file was added |
| `buildings_zfight.py --fbx` on the last state | 4 pairs (round 1: 3); the new one is 2.7 cm2 inside one house's eaves (`b_mlnw_01_detail`); all four are paint on paint |
| Unity: compile, materials, scene renew of the 13 files, evening | 12 assemblies ok; materials PASS; 0 FAIL, 1 WARN; no missing material, no shader error |
| Unity: materials, scene renew of the 13 files, night (06:58, on the last meshes; after it only cells of `Bldg_StoreGoods` and the uvs that read them changed) | materials PASS (615 names); 13 files, 0 FAIL, 1 WARN (footstep surfaces of `b_bell_tower`), no missing material |
| Quick bakes of the cut-down lab scene: "no black light probes" (limit 1 %) | evening, light of round 1: **FAIL**, 24 of 1052; evening with P1's light files: PASS, 5 of 957; night with P1's light files: **FAIL**, 17 of 1037 (most beside `b_p2se_08` / `_09`, the second doll shop and the houses of the mound lane). The whole town had 5 of 8536 in round 1: **look at this line at the full bakes** |
| Same scene: "Mixed lamps kept Mixed with a shadowmask channel" | **FAIL** at night for six street lamps. The lab scene switches off every lamp outside its three areas, which is the likely reason (not proven): look at this line at the full bake too |
| Game pictures of the last step (header cards, magazine covers), the estate agent, wall signs, notices, noodle shop | **not taken**: the run waited 45 minutes for a Unity slot and was withdrawn. Seen in Blender with the real textures and vertex light only (`preview/`): right way round, nothing cut off |
| `check_secrets.py` | OK before every commit |

Not run here: full bakes, walk means, `IwWorldValidate`, the built player.

## Numbers for P1 (light)

- Foundation band: mean albedo 0.37 -> 0.53 (0.3-0.4 m high strip under every house). Brown siding is about 37 % darker than the mortar it replaces (12 ground floors); cream and grey are equal to it.
- `IW_Bldg_StoreGlass` keeps the emission colour (0.77, 0.76, 0.71) = the mean of the old picture, now a constant without a picture: the store's light sources should come out the same.
- Porch lamps (`IW_Bldg_PorchLamp`) hang on the back wall of the porch now, 0.8-0.95 m behind the old place, or in its soffit. A lit door glows only (its emission is baked, `BakedEmissive`): the porch round it stays dark unless its lamp is chosen by `EveningDoors`.

## Not done / not happy with

- No picture of this package exists under a full bake: porches, dolls and store were judged under quick bakes of three small lab areas (evening and night) and in day pictures.
- The lettering of the store sign stands on a slightly darker rectangle in the `after*` pictures. The colours of the texture are the same inside and outside, and the full bake of round 1 does not show it, so the coarse light map of
  the quick bake is the likely cause (not proven). **Look at the sign once under the full bake.**
- Doors without a lamp or a lit window near them (`near_door02`, `near_door6`, `near_win6`) are black at night: only 12 doors have light behind the glass then.
- Houses without a lit door or window near them stay very dark in the evening. The parts are there, the light is not; that is P1's side (sky glow, spill of windows).
- The far house rows (weak point in the plan) got no new shapes, only fewer material slots. The café's yard wall is done by P7 (FR-354).
- The triangle budget (+2 %) is broken in the two views that look at dolls from 1-2 m (see Numbers).
- `li_shopfront` shops other than the doll shops, the sweets shop and the store keep their round 1 rooms.

## Lines for the tracking files

- CREDITS.md: "Bldg_Door, Bldg_PorchTile, Bldg_SidingBrick, Bldg_StoreGoods, Bldg_Parts, and the new parts of Bldg_ShopGoods, Bldg_WallMarks, Bldg_WinLit, Bldg_WinDark: own drawings (`Tools/world/textures/door_textures.py`,
  `store_textures.py`, `win_things.py`, `buildings_textures.py`, `shop_textures.py`; `buildings.py` `write_parts`); lettering in the fonts that are already credited." Remove `Bldg_StoreFront`. No external file was used.
- LIGHTING.md: "`IW_Window_LitDoor` / `LitDoorAll`: glow behind door glass; dark by day (name begins with `IW_Window_Lit`), `LitDoor` dark at night too, `LitDoorAll` dimmed at night. The convenience store is a room like the other shops (`IW_Bldg_StoreRoom`, vertex light); its pane `IW_Bldg_StoreGlass` only gives colour and
  strength of the light sources."
- LEDGER: ST-9 (store and doors), ST-13 (signs readable), foundation band: done in r2 P3.

## Asks

- **P1**: lit doors follow the prefix `IW_Window_Lit`; porch lamps moved (see "Numbers for P1"); please look at the light probes under the porches at the first full bake.
- **P2**: `looks/walls.json` (new, mine) puts the three siding materials on `IW/Town`; a change of that shader's inputs must keep them.
- **LO / integrator**: the store's new inside is called `b_p3_store_shop_detail`, so the far version code should take it like the other shop rooms; check it once in the far-version count.
