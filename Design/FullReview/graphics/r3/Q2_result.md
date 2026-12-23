# Q2 glass, sky, goods, phone box: result of graphics round 3

Branch `fr/q2`, DECISIONS FR-440 to FR-444. Pictures: `/home/user/fr_work/graphics/r3/Q2/` (not in the repo). State: done; not proven in Unity: the cat rule and the store shelves (see "Proof").

| Critic's point | State |
|---|---|
| 3 telephone in the phone box | built (FR-440) |
| 8 night sky | built (FR-441) |
| 6 glass hall | built (FR-442) |
| 19 the same cat | built (FR-443) |
| 17 shelves of the store | built (FR-444) |

## What was wrong, what changed, what it costs

**3 phone box (FR-440).** Cause: a grey plate with a dark block on it, in a box of pale milky glass; one light probe lit the inside and the outside alike.
Change: `card_phone()` in `streets_fill.py` (sloping face, twelve keys, card slot, handset on hooks, steel cord), steel board, shelf, telephone books, how-to card, plates, dirty floor, dead insects
in the lamp cover. Everything comes from one atlas (`textures/phone_box.py`), which takes the place of the picture that held four letters. The lamp of the box is baked into the vertex colours
(`booth_light`). The inside also sends out a fifth to two fifths of its own colour at night (`GLOW`): in the first Unity
picture the telephone stood in the dark below a white ceiling. Glass (0.70, 0.75, 0.76) at 0.22 -> (0.05, 0.06, 0.06) at 0.12, frame 0.61 -> 0.47. No maker, operator or telephone number; the only numbers are 110 and 119. No function, no prompt.
Cost: 662 -> 1192 triangles (one box in the town), ten -> seven materials, 0 MB (same picture size).

**8 night sky (FR-441).** Cause: clouds from a photograph with all contrast pressed out. Change: `cloud_deck()` in `make_skies.py`, own noise in a plane 1.1 km up, lit from below by the towns, nearly
black holes, a warm rim towards the city. `hold_mean()` holds the brightness by bearing (0 to 32 degrees) and above to round 1's values. Measured on the painted sky with exposure 0.55 and gain 2.0,
8 to 30 degrees up, percentiles 5 / 25 / 50 / 75 / 95: 8.2 / 9.3 / 10.9 / 12.6 / 15.3 before, 4.1 / 6.7 / 9.8 / 13.3 / 18.9 now; spread of blocks above 8 degrees 1.82 -> 4.17.
Ambient light: the town uses a fixed ambient colour, the sky file is not part of it. Cost: file 1.8 -> 2.3 MB, 0 MB in the game (same cube size and format).

**6 glass hall (FR-442).** Cause: one door, one board and one lamp row every 6 m in an empty box, all lamps on at night, a second floor showing above 3.5 m. Change in `IW_HALL` of `IwWindow.shader`:
two planes of cut-outs (benches, plants and a yellow sign 1.9 m behind the glass; columns, a counter behind its closed screen, leaflets and glass cases with a doll at 3.5 m), doors, boards and exit
lights by a hash, room 4.3 m high, at night a little more than half of the lamps off. Night comes from the sky material (`_Night` -> `_IwSkyMirror.w`). No loops, no texture added; the other window
kinds do not run this code. Cost: 0 triangles, 0 MB; some instructions more on the hall glass only.

**19 cat (FR-443).** Cause: the thing on the sill was chosen by two slow waves, so neighbours got the same picture. Change: even choice along the wall, half of the pictures mirrored, one cat per field of
11 x 11 m on one of two floors. Counted on the 258 low lit windows of the models: 24 cats, nearest two 7.4 m apart -> 14 cats, nearest two 21.7 m apart. Cost: none.

**17 store (FR-444).** Cause: runs of 2 to 4 packs in random colours. The magazine rack was already right in P3's last pictures and stays. Change in `store_textures.py`: two or three blocks of 6 to 12
equal packs per board, related colours above each other, one pack taken and one place sold out per board, one white price strip, packets behind the register in fours. Drinks wall: mean luma of the cell
147 -> 180, blue over red 0.95 -> 1.11. Cost: 0 triangles, 0 MB; cells and picture size unchanged, so `shop_rooms.py` needs nothing.

## Proof

Unity pictures come from this worktree: **round 1's baked scenes** with this package's phone box, window shader, glass and sky. Pairs `<view>_before.jpg` / `<view>_after.jpg`, same camera.

| Point | Seen | Not proven |
|---|---|---|
| 3 | `booth_night`, `booth_evening`, `booth_near_*_after`: green telephone, keys, display, how-to card, red sign, books and cord can be told apart | brightness under the new bake (the scenes here may lack the lamp source of P10's box) |
| 8 | `spawn_plaza_night`, `st_start_night`, `li_plaza_night`: cloud edges and holes are visible, warm rim over the roofs | night walk mean: not measured. Mean luma of the four whole pictures 12.6 -> 11.9, 17.9 -> 17.2, 11.9 -> 11.8, 30.6 -> 25.3 (the last one looks into the hall); part of it is the old scene, which lacks things |
| 6 | `gr_parked_cars_night`, `hall_near_night_after`, `hall_front_night_after`, `hall_near_evening_after`: a furnished room, half of the lamps off at night | |
| 19 | count on the models only | no Unity picture (my camera faced a wall) |
| 17 | `store_shelves_blender_before_after.jpg` (the room of `shop_rooms.py` with its own light, Blender) | no Unity picture |

- Shader compile in Unity (`Iwatsuki/Window` without keyword, `IW_ROOM`, `IW_SHOP`, `IW_HALL`; `Iwatsuki/Sky`; `Iwatsuki/Prop`) for D3D11, OpenGL core and Vulkan: all PASS. One warning in the untouched function
  `Room` ("potentially uninitialized", line 82, an early return). The bytes of the D3D11 forward pass are 18 278 (`IW_ROOM`) and 21 894 (`IW_HALL`); I did not measure the old ones, so the cost per pixel is judged from the code only.
- `wcompile.sh`, `check_secrets.py`, `check_credits.py`, `make_skies.py --check` (5 lines), `check_lanes.py`: pass. `check_clearance.py` and `check_walkable.py` did **not** finish (stopped after 280 s each on the busy
  machine); no layout entry, collider or footprint changed here (box still 0.92 x 0.92 m).
- Triangles and draws of whole views were not counted: +530 triangles and three materials fewer on the one box, nothing else.

## What the integrator runs

1. `streets_fill.py --only Prop_PhoneBooth` (or the full kit build); no rebuild of buildings for point 17, only the picture changed.
2. `IwMaterialBuilder.BuildBatch`, then the world build (sky material with `_Night`, booth materials). Without the world build the hall keeps all lamps on at night.
3. Skies and textures are committed; `make_skies.py --only night`, `phone_box.py` and `store_textures.tex_store_goods()` only if something is to be drawn again.

## What to look at after the bake

- `booth` in the evening and at night: white areas on the papers or the board would mean the probe is now too strong; lower `GLOW` / `GLOW_PAINT` in `phone_box.py`.
- Night walk mean (target 12.5): if it fell, raise the lamp share of the hall first (0.58 in `HallLamp`, 0.42 in `amb`), then `NIGHT_HIGH` in `make_skies.py`.
- Cats: one lit row of houses in the evening. Store: `li_store`, `store`, `storedoor`.
- A far block in `st_start_night_after` and `li_plaza_night_after` has every window lit. Probably not from this package: round 2's models have a new slot (`IW_Bldg_Parts`) that round 1's scenes do not know, so the
  materials behind it move up by one. It must be gone after the world build; if not, look at the window materials.

## Not done, asks

- The moon stays at 120 / 25 degrees: the moonlight is baked from there.
- `IW_Fill_Phone.mat` is unused now and can be deleted with the generated files.
- Base Library of the worktrees: seven scripts of `Assets/FtfLook/Runtime` had lost their class, so every capture said "walking rig missing". Cure: import those `.cs` files again with ForceUpdate, then start Unity again.
