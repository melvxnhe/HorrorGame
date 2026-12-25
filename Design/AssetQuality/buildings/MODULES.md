# Building generator: modules and contracts

For everybody who works on `Tools/world/blender/bldg/`. State: the split of 2026-12-25 (output identical to before) plus the material of the small parts (section 9). Paths below are relative to `Tools/world/blender/` unless they begin with `Tools/`, `Assets/` or `Design/`.

## 1. Commands

`P=/home/user/bpyvenv/bin/python`. A full run or a render goes through the queue of the work area (one Blender at a time).

| What for | Command | Time |
|---|---|---|
| Some buildings, nothing exported | `$P Tools/world/blender/buildings.py --only=b_r122n_14,J,Bldg_Pref2` (ids, types A to J / canopy / ..., `backdrop`, chunks) | seconds |
| The same, whole chunks of them as FBX | add `--export` (deletes nothing, adds new materials to the registry) | |
| From Python (picture lab) | `import buildings as B; obs = B.build_one(b)` (b = a layout entry or a dict like one), `B.build_objects(["b_r122n_14"])` | |
| What did I change? | `$P Tools/world/blender/bldg_hash.py --ref=HEAD --list` (every object: same / order / changed / new / gone) | 1 to 2 min |
| What does it cost? | `$P Tools/world/blender/bldg_budget.py --compare=Design/AssetQuality/buildings/baseline_budget.json` (`--only=...`, `--textures`, `--no-build`) | 15 s |
| Faces in one plane | `$P Tools/world/blender/buildings_zfight.py` | |
| Pictures of one module | `$P Tools/world/textures/buildings_textures.py --only=walls` (also function names: `--only=tex_doors`) | |
| Everything, as the integrator does | `$P Tools/world/blender/buildings.py`, then `streets_build.py`, `nature_build.py`, `streets_edges.py`, `check_houses.py`, `Tools/world/upgrade/check_clearance.py` | |

- **Every run of `buildings.py`, also with `--only`, writes `Bldg_Parts_*.png`; a full run and `--export` write `Tools/world/materials/buildings.json`.** These and all FBX and PNG files are the integrator's: do not commit them, `git checkout --` them before you merge.
- Before a merge: `bldg_hash --list` shows only objects you wanted to change. A module that only moved code shows nothing.
- `build_one` gives `<id>`, `<id>_detail`, `<id>_pane`, `<id>_shop_detail` exactly as the full run, and its own share of the chunk objects as `<id>_roofkit_detail`, `<id>_decal`, `<id>_glow_decal` (a far house: `<id>_Merged`). It does not empty the scene. Give each sample an own `id`.
- `buildings_preview.py` and `buildings_gallery.py` (Cycles) draw `<...>_glow_decal` as white cards round lit windows: the shader that adds this light exists in Unity only. Hide these objects in a picture, or add them as light.

## 2. Who holds what

Import runs one way, in this order; import from the left only, never back. What two later modules need goes to an earlier one.

| Module | Holds |
|---|---|
| `bldg/core.py` | `CTX`, `MATERIALS` / `M()` / `T()`, paint atlas, `MB`, `Fa`, vectors, basic solids (`fbox`, `frect`, `box`, `obox`, `tube`, `pipe4`, `fprofile`, `bevel_slab`, `strap`), random rows, poles and props near a front, counters `STATS` `YARD` `FILL` |
| `window_rims.py` | light of lit openings on the wall (`Rims`, `cell_light`, `rim_look`, `WHEN`, `RIM`) |
| `bldg/walls.py` | wall materials, `WALL_MAT`, pending walls and openings, free places on a wall, corner trims, siding of ground floors, base vents |
| `bldg/signs.py`, `bldg/windows.py`, `bldg/fittings.py` | sign boards / windows, grilles, sudare, `rim()` / air conditioners, meters, hoods, lamps, pots, laundry, dishes, tanks, aerials |
| `bldg/roofs.py` | `add_roof`, `gable_roof_on`, `roofs_on`, `pent_roof`, `roof_pitched`, `roof_flat`, solar heater, roof things of the core (`roof_kit`) |
| `bldg/roof_shape.py`, `roof_cover.py`, `roof_edge.py` | plan of the planes and the look by era; pantiles, flat tiles, slate, metal, ridges; soffits, barge boards, gutters, downpipes, flashing (all roof materials are here) |
| `entrances.py` | door leaves, `doorset`, `entrance` (porch), `door`, `back_door` |
| `bldg/balcony.py`, `bldg/marks.py`, `bldg/yard.py` | balconies and railings / marks on blank side walls (`WALL_MARKS` by id) / front yard, garden wall, piers, pad, carport |
| `bldg/house.py` | type A, and what other types borrow: `storey_plan`, `side_windows`, `back_fill`, `side_fill` |
| `shop_rooms.py`, `bldg/shops.py` | rooms behind glass / types C and D, shop fronts, shutters, `SHOP_ROOMS` by id |
| `bldg/boxes.py`, `bldg/sheds.py`, `bldg/blocks.py`, `bldg/scaffold.py` | type B / J / E and F / scaffold of `b_mound_apartment80s` |
| `bldg/landmarks.py` | type G, canopy, bell tower, station, tower |
| `backdrop_kit.py`, `bldg/backdrop.py` | far houses |
| `buildings.py` | layout, chunks, `build_mesh`, `build_one`, export, registry. Nobody but the integrator changes it; only a **new module** needs a line there |

Pictures: `Tools/world/textures/bldg_tex/` `walls` (also garden wall, ground decals, wall marks), `roofs`, `windows`, `signs` (also shutters, shop fronts, goods), `facade` (far town, landmarks), `fittings` (doors, air conditioner, railing, fence, net), `common` (`save`, noise, fonts); drawings behind them in `door_textures.py`, `shop_textures.py`, `store_textures.py`, `win_things.py`. A new picture: a function with its own fixed seed, added to `ALL` of its module.

So that eleven branches merge: change only your own modules; new material, new helper, new counter in your own file; a public name exists once in the whole package (`buildings` re-exports all of them, the last import would win), private helpers begin with `_`. You need a change in a foreign function: add a keyword argument whose default keeps today's result, one line, and say so in your report.

## 3. How one building is made (`buildings.build_mesh`)

`BUILDERS[type](mb, b, rng)` -> `side_wall_marks` -> `roof_kit` -> `flush_walls`. Far houses: `build_backdrop(mb, b, rng)`.

- **Frame of the building**: metres, centre of the footprint at the origin, z = 0 the ground, **front = -y**, right = +x (seen from the street: `Fs[0]` runs left to right). `W, D = b["size"]`. `buildings.py` turns and moves it into the world afterwards (`place`): never do it yourself.
- **Frame of a facade `Fa(o, r, n, L)`**: `F.P(a, z, d)`: `a` along the wall from its left end as seen from outside (0 to `F.L`), `z` up, `d` out of the wall along `n` (negative = into the house). `rect_facades(x0, x1, y0, y1)` returns front, right, back, left.
- `b`: the layout entry: `id type size height storeys roof roof_color wall frontage yard_depth front{wall, gate, parking_pad} shutter_width scaffolding facing center zone variant`, sometimes more (`upper_wall`, `curved_corner`, `u2`, `ground`). Read only.
- `mb` = the house: gets a collider, a lightmap, casts shadow, may hide what is behind it.

### Random numbers

`rng` (choices of the first version), `U()` = `CTX.urng`, `V()` = `CTX.vrng` are **rows**: one call more or less, or in another order, changes every later window, balcony and lamp of the house. Keep every existing call, also when its result is not used any more (`rng.random()` with a comment). **A new choice takes its own row: `r = own_rng("what", round(a, 2))`** (seed = building id + your words): it moves nothing else.

### `CTX`, the building in work (set and emptied by `build_mesh`)

| Field | Meaning |
|---|---|
| `det` | detail mesh. Write to it through `dmb(mb)` only: without one (far houses) it returns `mb` |
| `dec` | decals of the building (`MB`), None for far houses |
| `kit` | thin roof parts (`MB`), for all houses |
| `walls`, `rims` | openings not cut yet; lights noted by `rim()`. Do not touch: `wallq`, `cut`, `rim` |
| `rooms`, `panes`, `shop_floor` | shop rooms `[(F, a0, Room)]`, glass `[MB]`, floor of the shop front in work |
| `bid`, `home`, `xf` | id, centre in the world, (turn, x, y) |
| `fill` | dict of the summer fill, None = none (`fill_on()`); `sudare_p`, `back_lit`, `shop_lit`, `night_extra` |
| `roof_style`, `roof_overhang`, `antenna` | set by `add_roof` / `tv_antenna`: "jtile", "slate", "metal"; metres; (x, y) |
| `poles`, `cars`, `props`, `lanes` | things of the layout in the world: ask with `poles_on`, `props_on`, `yard_cars`, `road_cuts` |
| `notes` | empty dict per building for what your module must remember between two of its functions: `CTX.notes["yard_gate"] = a` |

Counters: `FILL["my_thing"] = FILL.get("my_thing", 0) + 1`; they are printed at the end of a full run.

## 4. Functions other modules rely on

Name, order of arguments, return value and the "stays" column are the contract. What it looks like inside is yours.

| Function | Does, returns | Stays |
|---|---|---|
| `walls(mb, pts, z0, z1, mat, bevel=0.0)` | wall ring round `pts` (2D, counter-clockwise from above); chamfered corners with `bevel` | walls are **pending** until `flush_walls()`. One call per material zone; an opening must lie wholly in one zone |
| `wallq(mb, a, b, z0, z1, mat)` | one pending wall from a to b, outside on the right | |
| `cut(mb, F, a0, a1, z0, z1)` | opening in a pending wall. **True**, or **False** when no single wall holds it (under 2 cm to its end, zone border) or it meets an opening: then the caller builds its part in front of the wall | openings are cut **before** `flush_walls`; the caller closes the hole (frame, pane, back) |
| `holes_on(mb, F)`, `free_spot(mb, F, cands, w, z0, z1)`, `spot(mb, F, occ, cands, w, z0, z1, margin=0.5, gap=0.08)`, `wall_covers(mb, F, a0, a1, z)` | openings `[(a0, a1, z0, z1)]`; first middle `a` of `cands` that is free, or None; `occ` = your own list of the same boxes, add to it what you hang up | |
| `corner_finish(mb, W, D, z0, z1, wm, trim_only=False)` | corner trims for `TRIM_WALLS` | |
| `window(mb, F, a, z, w, h, rng, small, office, amado, grille, frame, cheap, glass, closed_p)` | window with the clear opening `w` x `h`, **middle at `a`, lower edge at `z`**. Cuts the wall (5 cm wider all round), frame, two sashes, sill, shutter box (`amado` = material of the closed shutter or None), `grille` bars, maybe a sudare, light on the wall. `glass=(material, (u0, v0, u1, v1))` fixes the pane. Returns the pane's material | calls to `rng`; panes are quads in `mb` with an `IW_Window_*` material, 45 and 75 mm behind the frame's face, u to the right and v up as seen from outside; `rim()` is called once per window |
| `glass_for(rng, small, office)` | (material, uv cell) of a pane: lit or dark, 4 x 4 cells | shares of lit windows (evening 29 %, night 23 %) |
| `rim(mb, F, (a0, a1, z0, z1), material, uv cell, picture="WinLit", frame=None)` | notes the light of a lit opening; call it after `cut` | the numbers in `window_rims.py` are light, not form |
| `door(mb, F, a, w, h, kind, z=0.0, canopy, steps, frame, side_steps, landing)` | door with canopy and steps, middle at `a`, floor at `z`; `kind` = a cell of `DOOR_CELLS` or a tuple to draw from | **place of the door, floor height, landing**: the player's ways, lamps and props stand there |
| `doorset(mb, F, a, w, h, z, kind, r, ...)` | leaf (or sliding `pair`) in its frame, 100 mm deep. Returns the leaf's material | |
| `entrance(mb, F, a, base, style, wm, lim, ...)` | recessed porch with door; **False** = no room, the caller sets `door()` | |
| `back_door(mb, F, a, base, occ)` | kitchen door, adds its box to `occ` | |
| `balcony(mb, F, a0, a1, zf, rng, depth=0.9, solid, wall_mat, laundry, ac, units, unit_ac, kind=None)` | balcony with its floor at `zf`, railing 1.1 m, poles, fill; **returns the facade its window belongs on**: section 9 | nothing under 2.6 m stands out more than before, except the posts of a kit in the yard: section 9 |
| `railing(mb, F, a0, a1, z0, z1, d, mat, posts, pitch)` | bar railing at depth `d`; use it for every railing near a walk route (cut-out cards only far away) | |
| `add_roof(mb, b, W, D, z_eave, wall_mat, rng, overhang, caps, t, gutter, shed_mat)` | the roof the layout names (`hip hip_tile gable shed flat`), top at `b["height"]`; sets `CTX.roof_style` | height; gable triangles are its part, the wall ring ends at `z_eave` |
| `roof_pitched(mb, W, D, z_eave, z_ridge, kind, mat, wall_mat, ...)` | hip or gable roof over a box round the origin, ridge along the longer side, with gutters and downpipes (for another place: own `MB`, then `mb.append(roof, off=(x, y, 0))`). Returns the height of the eave's edge | |
| `gable_roof_on(mb, x0, x1, y0, y1, z_eave, pitch, axis, mat, wall_mat, kind="gable", ends=None, eave=None, verge=None, high=1, setback=0.91, high_eave=None, meets=(), walls=(), valleys=True, gutter=True, pipes=None, z_foot=0.0, steps=None, tri=True, era=None, **look)` | pitched roof over any rectangle of the plan, with eaves, soffit, barge boards, ridge, gutters and downpipes. `z_eave` = top of the wall (the plane crosses the outer wall face there). Returns (height of the ridge, height of the eave edge). Details below | the wall ring ends at `z_eave`; the gable triangles are the roof's part (`tri=False`: the caller's) |
| `roofs_on(mb, specs, wall_mat, mat=None, walls=())` | several roofs that meet: L and T plans, cross gables, porch gables. `specs` = dicts with the arguments of `gable_roof_on`; each roof is cut by the others, each valley made once. Returns a list of (ridge, eave edge) | |
| `pent_roof(mb, F, a0, a1, z_wall, depth, pitch, mat, ends=(True, True), corner=None, gutter=True, wall_d=0.0, wall_mat=None, verge=None, pipes=None, z_foot=0.0, steps=None, arms=None, era=None, **look)` | lean-to roof (下屋) or canopy (庇) on facade `F`: top edge on the wall at `z_wall`, falls `depth` outwards. Returns (height of the plane over the lower wall, height of the eave edge). Details below | the lower wall ends at `z_wall - wall_d * slope` (= the first value returned) |
| `roof_flat(mb, pts, z_top, parapet, coping, inset)` | roof surface, parapet inside, coping. The outside of the parapet is wall: `walls(..., z_top, ...)` | |
| `rainpipe`, `flat_rainpipe`, `acunit(mb, F, a, z, d0, bracket)`, `gas_meter(mb, F, a)`, `elec_meter(mb, F, a, z)`, `vent_hood(mb, F, a, z)`, `lamp_box`, `porch_lamp`, `drain_pipe`, `tv_antenna(mb, x, y, z0, rng)` | one thing on facade `F` at `a`; nothing looks for free room by itself: ask `free_spot` / `spot` first | `lamp_box`: its lit face carries `IW_Bldg_PorchLamp` |
| `storey_plan(b, base, ground_h=None, parapet=0.5)` | (floor heights, storey height, height of the eave) | |
| `side_windows`, `back_fill(mb, b, F, base, fl, kind, ...)`, `side_fill` | windows and services of sides and backs, used by A to F | |
| `front_yard(mb, b, rng, W, D, a_door, cars)`, `yard_cars`, `porch_steps_side` | front yard from `b["front"]`: wall line at y = -D/2 - yard_depth + 0.25 | that line, its openings and the pad: `nature_lib.front_wall_lines` and the layout's cars use them |
| `shopfront(mb, F, a0, a1, h, lit, rng, store, frame, door_at, floor, opened, office)` | glass front with bays up to 2 m: a real room when `SHOP_ROOMS` has the id, else a picture | glass plane 30 mm before the wall, plinth 0.25 m |
| `shutter(mb, F, a0, a1, h, paint)`, `sign_band(mb, F, a0, a1, z0, z1, key, lit, ...)`, `sign_blade`, `text_board(mb, F, a0, a1, z0, z1, d, key, mat, aspect=4.0)` | `key` = text cell in `SIGNS["band"]` / `["vert"]` (`Bldg_Signs_index.json`, from the names in the layout); missing key = no sign | the face of a sign is **one plane** (`check_houses.py`: signs) |
| `mark(F, name, a, z0, w, h, d=0.010, flip)` | decal of `Bldg_WallMarks` into `CTX.dec` | |
| `pole_pieces(F, a0, a1, z, d)`, `poles_on`, `props_on` | cut a part back round a pole of the layout: everything that stands out more than 5 cm and is longer than 1 m asks | |

**Roofs, the exact words** (`bldg/roofs.py`; covers in `roof_cover.py`, eaves and gutters in `roof_edge.py`, plans in `roof_shape.py`):
- `pitch`: rise in 寸 per 10 of run (`4.5`) or as a slope (`0.45`); from 0.9 up it is read as 寸. Two values = (side with the lower y or x, other side): the ridge stands off centre. `axis` = direction of the ridge (`"x"` = eaves to the street, `"y"` = gable to the street).
- `mat`: `IW_Roof_TileGrey TileDark` (smoked) `TileBlue TileBrown TileGreen` (glazed) pantiles, `IW_Roof_STileOrange STileBrown` (S-shaped, 1975 to 1990 villas), `IW_Roof_FTileDark FTileBrown` (flat tiles), `IW_Roof_SlateGrey SlateDark SlateBrown SlateGreen`, `IW_Roof_MetalDark Galvalume MetalRed MetalBlue`. `sheet="seam" "bar" "fold" "wave"` = standing seam, 瓦棒, 折板, corrugated (default by era).
- `kind`: `"gable" "hip" "half_hip" "irimoya" "shed"` (shed: `high=1` the side with the larger y or x is the high one, `-1` the other, `high_eave` its overhang). `ends` = (end at the lower x or y, other end) out of the same words, `"wall"` (dies against a higher wall) and `"open"` (hidden in another roof). `eave`, `verge` = overhangs; two values = (side with the lower y or x, other side), like `pitch`. None = by era (`ERA_EAVE`), then cut back per side so that it stays clear of the next house (`eave_room(x0, x1, y0, y1, z, want, side)` tells the room there; 63 of the 86 pitched houses stand closer than 1.4 m to a neighbour). A value you give is used as it is. Hip and irimoya roofs have one depth all round (the default takes the smallest room, a pair you give its larger value).
- `walls=[(x0, x1, y0, y1, z_top)]`: higher volumes of the house; the roof is cut there and flashed. `meets=[roof_plan(...)]`: other roofs (prefer `roofs_on`).
- `pipes`: None = where they usually are, False = none, or `[(x, y)]` / `[(x, y, z_foot)]` on the wall line (`pent_roof`: `[(a, z_foot)]`). A downpipe of an upper roof that ends on a lower one: its `z_foot` = the height there.
- `pent_roof`: `ends` = per side as seen from outside True (finished edge), `"wall"` (dies against a wall that stands out from `F`), False (plain). `corner` = per side `"hip"` (goes round an outer corner), `"valley"` (inner corner), a number (the neighbour is that deep; + hip, - valley) or None. Call it for both facades with the same `z_wall` and `pitch`; the call whose RIGHT end is the corner lays the hip or valley line.
  `wall_d` = how far the ground floor under it stands out of `F` (0 = canopy; gets brackets by era, `arms=`), `wall_mat` closes the triangles at finished ends.
- `**look`: `age` (0 new .. 1 old), `eave_kind` (`"box" "open" "slope"`), `fascia barge soffit timber pipe bracket mat_cap` (materials), `fascia_h barge_h`, `band` (`"holes" "boards" "wood" "narrow"`), `gutter_kind` (`"round" "square"`), `cap` (`"scroll" "arch" "step"`), `layers` (のし瓦). All parts of one building share one look (kept in `CTX.notes`), so give a word at the first roof.
- Which cover: `cover_of(b)` (material, sheet) draws for the whole town at once by type and era, so that no two houses within 24 m are alike; `roof_mat_of(b)` gives its material alone. Take it for every pitched part of a house that is not fixed by the design.
- Flat roofs: `roof_flat` picks grey, green or silver waterproofing; `roof_kit` (tank, lift hut, outdoor units, aerial) does nothing when `CTX.notes["own_roof"]` is set.

```python
gable_roof_on(mb, -4, 4, -3, 3, z_top, 4.5, "x", roof_mat_of(b), wall_mat)                                        # the plain house
roofs_on(mb, [dict(x0=-4, x1=4, y0=-3, y1=3, z_eave=z, pitch=4.5, axis="x"), dict(x0=0, x1=4, y0=-5, y1=0, z_eave=z, pitch=4.5, axis="y")], wall_mat, mat)      # L plan: let the wing run into the main roof
z1, _ = pent_roof(mb, front, 0, front.L, 3.3, 1.8 + 0.5, 4, mat, wall_d=1.8, wall_mat=wall_mat, corner=(None, "hip"))      # ground floor 1.8 m deeper, wraps round the right corner; its wall ends at z1
pent_roof(mb, front, a - 1.0, a + 1.0, 2.6, 0.9, 1.5, "IW_Roof_MetalDark")                                        # canopy
```

Solids: `fbox(mb, F, a0, a1, z0, z1, d0, d1, mat, skip_back=True, extra_skip=())` leaves out the face to the wall; `extra_skip` = outward directions of more faces nobody sees. `bevel_slab` for edges that catch light, `tube(..., sides=6)`, `fprofile(mb, F, a0, a1, [(d, z), ...], mat)` for mouldings. `mb.poly(pts, mat, uv, basis)`: **corners counter-clockwise seen from outside** (Unity draws one side only); `mb.poly_n(pts, n, mat, uv)` turns them so that they look along `n`. Two planes closer than 3 mm flicker (`buildings_zfight.py`).

## 5. Meshes, UVs, colours, paints

- **Flat shading** for everything with a picture: every polygon has its own corners, normals come from the faces. **Plain paints shade round by themselves** (section 9): faces of one paint that meet flatter than 72 degrees are one round surface, so a pipe of 6 sides looks round. `M(..., soft=True)` gives a material with a picture the same.
- **UV** when none is given: metres (along the wall, height), or (x, y) on faces that lie flat; `basis=(e, s)` lays them along a slope. The material's `tiling` turns metres into repeats: a picture of 2 m has `tiling=(0.5, 0.5)`. Atlas cells need explicit UVs.
- **Vertex colours** `Col` and a third UV layer: small parts (section 9), written by `to_object`; nobody else writes them. Also `_shop_detail` (light of the room, shader x 2) and `_glow_decal` carry `Col`. A mesh with a new layer needs a shader that reads it.
- **Paints**: a material that is only a colour (no picture, light, cut-out, transparency, shader) becomes one number of `IW_Bldg_Parts` and draws together with all others in one material; its name is in no mesh. So a plain paint is free: `M("IW_Bldg_MyPaint", (r, g, b), None, None, smooth, metal, finish="...")` at the top of your module, nothing else (room for 255). Section 9 says what a finish does. Not a paint: `IW_Bldg_Cloth*` (the laundry that swings).
- `M()` belongs at the top of a module, not inside a function (`rim_look` is the one exception): the atlas is laid out once. A name is registered once, else an assertion stops you.
- `M(name, colour, T("Siding"), T("Siding", "Normal"), smooth, metal, emission=, emissionTex=, tiling=, cutout=, transparent=, night=, extra={"shader": ..., "props": {...}, "keywords": [...]})`. A state `<name>_Night` is a second entry of that name: the night scene swaps it in.
- Every picture a material adds is one more draw per house that uses it. A new wall: prefer a tint of an existing picture. Two wall materials with the same picture must have the same `tiling` (`rim_look` stops you otherwise).
- **Looks**: `Tools/world/materials/looks/{town,walls,glass}.json` lay shader and values over materials **by name**: all large wall materials, `ConcretePad`, `PilotisFloor`, `BlockWall`, `WallCap`, `Facade*` get `IW/Town`; the unlit and lit house windows and `ShopGlass`, `CivicGlass*` get `Iwatsuki/Window`. A new or renamed wall or pane needs its name there too, or it stays plain `Standard`.
- `Iwatsuki/Window` counts on the atlas: 4 x 4 windows of two panes in `Bldg_WinDark` / `Bldg_WinLit`, same cells in both (by day the lit ones become `IW_Window_Dark` on the same UVs), upper two rows = rooms in 3D, lower two = the picture itself. New cells: change picture, `wuv` and `_Panes` together.

## 6. Objects and what their names cause in Unity

| Object | Made of | Collider | Shadow | Lightmap | Notes |
|---|---|---|---|---|---|
| `<id>` | `mb` | yes | yes | yes | hides what is behind it through its opaque parts (`OccluderPrefixes`, `SolidPrefixes` "Bldg_") |
| `<id>_detail` | `dmb(mb)` | **no** (token `detail`) | yes, one caster together with `<id>` (`IwShadowMerge.House`) | yes | everything small. What a player can walk into below 2 m belongs to `mb` |
| `<id>_detail_fine` | `dmb(mb)`, by `bldg/far.py` | **no** | yes, a caster of its own | yes | its pieces under 30 mm thick or 150 mm long; ends 40 m from its nearest corner (section 12) |
| `<id>_pane` | `CTX.panes` | yes | yes | yes | clear glass before a room |
| `<id>_shop_detail` | `CTX.rooms` | no | no | no | own light in the vertex colours; from 45 m on a version without small parts |
| `<chunk>_roofkit_detail` | `CTX.kit` | no | no | no | ambient light and sun only; cells of 60 m, gone from 130 m on |
| `<chunk>_c14_12_decal` | `CTX.dec` | no | no | yes | contact shadows, stains, wall marks |
| `<chunk>_c14_12_glow_decal` | `window_rims` | no | no | no | light of lit windows; UV layers `UVMap` and `Wall`, colours `Col` |
| `<chunk>_c14_12_Merged` | far houses, cells of 80 m | yes | yes | yes, 0.4 texels per metre | |

- **No collider** for any object or chunk whose name contains `wire cable leaves leaf foliage canopy decal marking weed trees detail` (`IwWorldConfig.NoColliderTokens`). No shadow: `_decal`, `_shop_detail`, `_roofkit_detail`. So no building id and no new object name may contain these words by chance (`b_plaza_canopy` does: one walks through its posts, as before).
- `IwLightmapUv` makes the lightmap UVs of all `Bldg_*` files at import: pieces under 0.18 m wide or 0.08 m2 read the light of the sheet next to them. Large flat faces are cheap, thousands of 0.2 m tiles cost light-page room. Density: 2.5 / 1.25 / 0.6 texels per metre near a route / within 30 m / beyond.
- `IwMeshTrim` drops tangents where no material of the renderer has a normal map or a shader outside its list (`Iwatsuki/Window`): one such slot costs them for the whole mesh. The houses need them anyway; keep `_detail` free of both. Meshes over 64,000 corners are not batched.
- Material names, found **by prefix**: do not rename, and do not begin another name with them.

| Name | What it causes |
|---|---|
| `IW_Bldg_ShopGlassLit*`, `StoreGlass*`, `CivicGlassLit*`, `SignBandLit*` | a real area light before every such face over 0.12 m2 in the core (`IwWorldBuilder.LightSources.cs`): a second pane = a second light |
| `IW_Bldg_PorchLamp*` | a lamp at every connected piece; `PinnedDoors` looks for the lamps of `b_p6l_04` and `b_p2se_10` within 1 m of their place |
| `IW_Window_Lit*` | light off by day; `LitWarm LitWarmEve LitCool LitCoolEve LitNight` become `IW_Window_Dark` |
| `IW_Window_Dark`, `IW_Bldg_ShopGlass`, `IW_Bldg_CivicGlass` | checked for too much sky in the glass; televisions stand behind six `IW_Window_Dark` panes found by place (0.6 m, `iwatsuki_smalllife.json`) |
| `IW_Bldg_Facade*` | light off by day; the stations use the same picture |
| `IW_Bldg_Cloth*`, `IW_Bldg_ScaffoldNet` | taken out of the mesh near a walk route and set swinging: single pieces, free on all sides |
| `IW_Bldg_SteelDark`, `PipeGrey`, `ACBody` | asked for by name (`core.KEEP`) |
| `IW_Bldg_WallMarks` | shader `Iwatsuki/WallMark`, drawn after the walls; the stations use it too |
| names with `Window Glass Sign Door Amado Shutter StoreGoods` | service cables hook nothing there (`streets_world.SOFT`): a new opening or sign has one of these words in its material |
| words like `Grass Wood Timber Tile Stone Concrete Steel` | sound of steps on it (`IwWorldConfig.SurfaceKeywords`; the surface with the most triangles counts for the whole object) |

- Pictures: at most 1024 px in Unity unless the file is 2048 or more (`IwImportRules`); `Bldg_RoofTile` 512 (far roofs; near ones use `Bldg_RoofJ`, `Bldg_Slate`, `Bldg_RoofFTile`, `Bldg_RoofSheet`), `Bldg_Grille` 256: a sharper roof picture needs its row there changed. `*_Normal` = normal map, 1 byte per pixel; without alpha half a byte.

## 7. Things outside that count on today's houses

- **Ids and chunks by name**: `Tools/world/station/scenery_world.py` (`CHUNKS`, `FAMILY`, `BOXES`, `FLATS`: a chunk that is split anew, e.g. `Bldg_RailRoad_2`, must be added there), `b_station_p12` (trains), `SHOP_ROOMS`, `WALL_MARKS`, `roof_kit` exceptions.
- **Places on a wall**: `Tools/world/layout/lights_r2.py` (`WALLS`, `EAVE`, `HALL`: small lamps on twelve houses), televisions and the noodle shop's curtain (`iwatsuki_smalllife.json`), one kitchen window of `b_west_brown4` (`Tools/town_life/place_beats.py`), cable hooks and poles (`streets_build.py` measures the finished FBX: runs after `buildings.py`). Moved a wall lamp's place, a gallery, a pent roof or those windows: say so in the report.
- **Footprint** on the ground, door place and floor height, height of the house: layout, walk routes, props and cars. `check_clearance.py` finds props in walls, `check_ways_back.py` places one cannot leave.

## 8. Limits

| | Now | Limit |
|---|---|---|
| Triangles, whole set | 989,536 | +8 % on average over the fixed views (PLAN.md) |
| One chunk file | | over 270,000 it is split, at 300,000 `buildings.py` stops |
| Textures of the buildings | 58.3 MB | +45 MB |
| Textures of the town (`IwMaterialBuilder`) | 281.4 MB | 290 MB until thread C raises it |

Per building and type: `baseline_budget.json`.

## 9. Small parts (P0)

Everything on a house that is only a colour goes through **one material**, `IW_Bldg_Parts`, shader `Iwatsuki/House Part`. You keep calling `M(..., finish=)` and `fbox`, `tube`, `poly` ... as always; relief, gloss, wear, bright edges, dirt in corners and round shading come by themselves.
Owner's files: section "mesh builder" of `core.py`, `bldg/shade.py`, `bldg_tex/finish.py`, `IwHousePart.shader` with its lab port `housepart.glsl`.

### Choose a finish: what the thing is made of, not what it looks like

| `finish=` | For | How it ages |
|---|---|---|
| `alu` | silver anodised aluminium: sashes, balcony kits, rails, letter boxes | draw lines, clouded oxide, small pits; never rusts |
| `alu_bronze` | brown, bronze and black anodised sashes and rails | bleaches at edges and on top |
| `alu_paint` | painted aluminium: white or cream sashes, panels, coated carports | chalks; never rusts. `steel_paint` with "Sash" or "Alu" in the name becomes this |
| `stainless` | pipes, counters, mail slots, nameplates of polished steel | brushed, almost clean |
| `galvanised` | hot-dip zinc: brackets, scaffold, poles, gratings, duct sheet | crystal pattern, white dullness, a little brown in old places |
| `steel_paint` | painted steel: gates, stairs, doors, shutters boxes, railings, sheet metal flashings | chips at free edges, at the foot and where it touches, rust in them, brown runs below |
| `rust` | steel without paint left | |
| `plastic` | PVC gutters and downpipes, cable ducts, crates, lamp shades | light colours turn ivory, dark ones chalky |
| `rubber` | sealant joints, gaskets, hoses, cables, doormats | greys, dust stays |
| `wood` | stained or oiled wood: lattices, posts, boards | grain along the longest side; greys on top and where water stands |
| `wood_grey` | wood that is grey already (give the grey as colour) | strong grain and cracks |
| `wood_paint` | painted boards: fascias, soffit battens, old doors | flakes off along the grain |
| `concrete` | cast concrete, mortar, kerbs, cement goods | pores, dark and green clouds in the wet |
| `render` | plaster, calcium silicate boards, soffits | fine grain |
| `ceramic` | glazed ware, tiles, enamel, glass that needs no room; unglazed pots with a low `smooth` | |
| `cloth`, `paper`, `earth`, `leaf` | awnings, ropes; shoji, posters; soil in pots; dense low foliage | |

- **Colour** = the thing when new. Wear, dirt and rust are added; do not darken for age. Old wood and rust have their own finishes. **`smooth`** counts within the limits of the finish (`FINISH_LOOK[...]["gloss"]`); `metal` of `M()` is not used by a finish that brings its own.
- **No finish given** = by the first word in the name that `FINISH_OF` knows (`Pipe` plastic, `Steel` steel_paint, `Alu` alu ...), else by metal and gloss. Name it: it is one word.
- A new finish: `FINISH_LOOK` needs a row; the 16 pictures are all taken, so let it borrow one (`FINISHES_MORE`). Tell P0.
- How old a piece looks comes from `CTX.era`, the building's id, the piece's own number, whether there is a roof above it (within 2.6 m) and how near the ground it is. Nothing to set.

### What a mesh function must give

1. **Four-cornered faces for straight pieces.** Bright edges, chips, contact dirt and drip lines sit on the four sides of a face; a face with 3 or 5 and more corners gets relief, gloss and corner shade, but no edges. Do not cut a plain face into strips "for detail".
2. **Pieces that belong together share their corners** (within 0.5 mm): then their common edge is known as free edge, inner corner or round turn. `fbox`, `obox`, `tube`, `fprofile`, `bevel_slab` do.
3. **A side touches something** when another face lies within 19 mm beyond it (rays, `shade.house`), or when it is the inner corner to a face of the same mesh. So a contact is marked by *building* it: let the box stand on the wall or go into it. A gap of more than 2 cm is a free edge; a gap of 3 to 19 mm reads as a dirty joint.
4. **Round things**: neighbouring facets less than 72 degrees apart, so 6 sides and more; 8 to 10 where one stands beside it. An octagonal post that shall look like an octagon needs its facets 1 mm apart at the corners.
5. The **longest side is the direction of the grain**, the draw lines and the brush. A board whose grain runs across must be cut into boards.
6. No UVs are needed; those given to a paint are not used.
7. Corner shade is measured at 4 places near every corner, 0.45 m far. A very large face (over about 2 m) with things in its middle does not show them: there the baked light does it.
8. Two painted pieces of one mesh that **cross in one plane** (stile over rail) are fine: `to_object` puts the smaller face 1.5 mm deeper, so that their relief cannot flicker. Pieces of two meshes (`mb` and `dmb(mb)`) in one plane are still your mistake.
9. Everything must be in `mb`, `dmb(mb)` or `CTX.kit` **before `build_mesh` ends**; pieces made later, and the far town, are simply open and of medium age.

### In the mesh (per corner)

| | |
|---|---|
| colour R G B A | open (1 = nothing near), number of the piece, wear, **number of the paint / 255** |
| UV 0, UV 2 | metres from the left, lower / right, upper side: `d` = free edge, `-(d + 0.002)` = touches, `d + 1` = neither; fourth number 900 = facet of something round. UV 1 is the lightmap's |

Position, normal, colour and three UVs are 52 bytes per corner in the editor and 40 in a player (normals, UV 0 and UV 2 in 16 bits, the lightmap's UV in full: `VertexChannelCompressionMask`), against 40 / 32 before. Values stay under 16 m (900 is exact), where half floats are 4 mm fine at the far end and exact at the side itself. No tangents.
Textures: two arrays of 16 squares of 512 px in BC7 = 11.2 MB, the paints 0.4 MB.

### Commands

| | |
|---|---|
| pictures of the finishes | `buildings_textures.py --only=finish` (3 s; runs with all others) |
| paints and what they are | written by every run of `buildings.py` (`Bldg_Parts_Color.png`, `Bldg_Parts_Table.png`; `Bldg_Parts_Metal.png` is no longer used) |
| forms only, no rays | `buildings.py --fast`, or `BLDG_SHADE=0` |
| after a change of `surf()` | change `housepart.glsl` in the same way: the lab draws the port |

## 10. Walls (P2)

Files: `bldg/walls.py` (which house wears what, pending walls, openings), `wall_looks.py` (finishes, tones, stain cells: plain data), `wall_build.py` (mesh of a wall, weather, joints), `wall_stains.py` (stains with a cause), `bldg_tex/wall_relief.py`
(pictures), shader `Iwatsuki/House Wall` with its port `lab/shaders/housewall.glsl`. The interface of section 4 (`walls`, `wallq`, `cut`, `holes_on`, `free_spot`, `spot`, `wall_covers`, `corner_finish`) is unchanged.

**A look is a finish and a tone**: `IW_Bldg_W<Finish>_<Tone>`, e.g. `IW_Bldg_WLysin_Ivory`, `IW_Bldg_WLedge_Umber` (all pairs: `wall_looks.TONES`). You give that name as the material of a wall or of any small part. When a mesh goes to Blender, all looks of one
finish become **one material `IW_Bldg_W<Finish>`** and the tone goes into the vertex colour: another colour costs no draw call, another finish costs one per house. So give jambs, parapets, waist walls and piers the look of the wall they belong to.

| I want | I do |
|---|---|
| the look of this house | `wall_mat_of(b)` (layout wall, period, no twin within 32 m, brightness near the level of the layout wall: `walls._LEVEL`, because the light of the town was set with it); second look of the ground floor: `siding_below(b, wm)` or None |
| a wall with openings | `walls(...)` / `wallq(...)`, then `cut(...)`. The wall becomes one welded piece with holes (one lightmap chart, no bands), joints and weather are made in `flush_walls` |
| a small part that belongs to a wall | its look as material, UV not given or in **metres**; weather and tone are added by themselves, and a face in the plane of a wall goes on with that wall's picture |
| the old names (`IW_Bldg_MortarBeige`, `TimberDark`, `Concrete`, `Base` ...) | still work. For a whole wall they mean "one of a few looks, the same for the whole house"; on a small part one fixed look (`wall_looks.OLD`) |
| a new colour | a row `_t(...)` in `wall_looks.py`, then the picture again (`buildings_textures.py --only=tex_tones`), because the numbers of the tones move (at most 125, 81 used) |
| a stain | `CTX.notes.setdefault("stains", []).append((F, a, z, width, what))`: `a` middle of the cause, `z` its lower edge, `width` in metres. `what`: `water` `hood` `soot` `grease` `bracket` `rust` `overflow` `lime` `drain` (`drain` = damp foot at the ground). Length, strength and age are chosen here; where no rain comes, water and rust leave nothing. Before `flush_walls` |

- **Weather in the vertex colour** `Col` of every wall face: R rain, G damp, B age, A number of the tone (+125 = its flat strip: sealant, bent corner sheet). A = 255, also what a mesh without colours has, means "no data": the material's own colour, a middling wear. So a wall look may also be used by
  other packages on meshes without colours (the scenery of the trains does).
- `CTX.notes["wall_age"]` (0 new or repainted ... 1 neglected, `wall_build.house_age()`): use it for the age of your own parts, so that a neglected house is neglected as a whole.
- Rain is kept off by whatever stands out over the wall **in the mesh** (eaves, balconies, pent roofs): build these before `flush_walls`, as today.
- Corners: `corner_finish` puts the pieces of metal and ceramic siding into the wall's own mesh. `TRIM_WALLS` get `bevel=0`.
- UVs of walls are metres near 0 (a player keeps 16 bits); `v` begins at the first board. Pictures `*_Relief.png` hold normal x, normal y, joints, tone; `IwImportRules` imports them linear, BC7.
- Gone: pictures Mortar, Siding, Panel, SidingBrick, Timber and `looks/walls.json`. `looks/x_buildings.json` is for rows of all building packages that must lie over `town.json`.
- After `git checkout -- <FBX or PNG>` in a worktree run `git lfs checkout <the same paths>`: else pointers of 130 bytes lie there.

## 11. Doors, balconies, fittings (P8)

### `balcony(...)`: which facade the window belongs on

`F2 = balcony(mb, F, a0, a1, zf, rng, depth, solid, wall_mat, laundry, ac, units, unit_ac, kind)`. `F2` is `F` itself for every kind except `inset`, where it is the back wall of the recess (same `a`, same `z`).

- For `inset` call `balcony()` **first**, then `window(mb, F2, ...)`: the recess is an opening in the pending wall of `F`, so a window that is cut before stands in its way. For the other kinds the order does not matter.
- `inset` without room (`cut` says no) becomes `box` and returns `F`. `CTX.notes["balcony"]` holds the kind that was built.

| `kind` | What | Chosen when `kind=None` |
|---|---|---|
| `alu` | kit of aluminium sections: beam 165 x 70, joists, boards, bars / frosted / smoked panels / slats, maybe a polycarbonate roof. Posts 70 x 70 to the ground where the front yard has room for them, else brackets | by period |
| `steel` | angle iron, brackets, rust, bars or crosses, corrugated roof | by period, before 1980 |
| `box` | wall to the waist in the cladding of the house, coping, soffit, drain head and pipe | `solid=True`, or by period |
| `inset` | recess in the wall with a parapet; only when asked for | never |
| `slab` | flats: concrete slab with drip groove, rails or pierced wall, downpipe through the floors, hatch | `units > 1` |

- **The posts of `alu` stand in the yard** (in `mb`, so with a collider). They are the only part under 2.6 m; run `check_clearance.py` and `check_ways_back.py` after a change.
- `units` = flats side by side: laundry, pots and poles per flat. The boards between them are the caller's: `partition(mb, F, a, zf, z1, depth, era=None)`, `z1` = underside of the slab above. `unit_ac=True` = the caller sets the coolers himself.
- `railing(mb, F, a0, a1, z0, z1, d, mat, posts, pitch)` as before. In the plane of a frame: `rail_alu`, `rail_iron`.

### `services(mb, F, base, fl=None, occ=None, want=None, dens=1.0)`: what the rooms behind a wall need

Call it **once per side or back wall, after** the windows and doors of that wall and after the single calls (`gas_meter`, `elec_meter`, `acunit`). It reads the openings (bath, toilet, kitchen, room) and hangs hoods, stacks, waste pipes, coolers with their lines, tap and gas between them. A second call for the same wall does nothing.

- `fl` = floor heights; `occ` = your list of boxes `(a0, a1, z0, z1)`: respected, and added to; `want` = set of `"hood" "stack" "waste" "cooler" "tap" "gas"`, None = all; `dens` scales the optional ones. Returns the new boxes.
- The single calls keep their arguments and bring their own lines (to the eave, the hook, the ground). Coolers, water heaters and meters get their form from thread C later: their positions are what counts here.
- `hung(F)` = boxes of everything that already hangs on `F`, canopies and porch roofs too. What you hang up yourself goes in there; `is_free(mb, F, a0, a1, z0, z1, more=occ)` asks openings and `hung` together.

### `CTX.notes["stains"]`: where water, grease and rust run down

List of `(F, a, z, width, what)`, `what` = `hood` `grease` `drain` `bracket` `overflow`; `z` = where the run begins (0 = a wet place on the ground). Written with `stain(F, a, z, width, what)`; the marks (P2) read it, nobody draws it here.

### Doors

`door`, `entrance`, `back_door`, `doorset` keep their arguments and return values; the leaf follows `CTX.era` and `kind`. None of these doors opens in the game. The lamps beside them keep `IW_Bldg_PorchLamp*` and their places (134 before, 134 after, none moved).

### Washing

| Material | Hangs |
|---|---|
| `IW_Bldg_Cloth*` | at any hour (about one household in five) |
| `IW_Bldg_ClothDay*` | by day only: `ChunkCloth` in `IwWorldBuilder.SmallLife.cs` hides it in the evening and at night. **The house lab does not**, there it hangs at every hour |

A piece of washing is one connected body, so that `ChunkCloth` finds and moves it; pegs and hangers are painted parts and stay. No other material may begin with `IW_Bldg_Cloth`.

## 12. Cost (P12)

Budget, numbers per view and what is still to be had: [COST.md](COST.md). `bldg/far.py` works on the finished meshes of every house, so nobody has to call it:

- **Faces nobody sees go** (`unseen`): backs towards the wall, undersides near the ground, tops above the eye, insides. Tested with rays to eyes at 1.6 and 1.0 m on all sides (and from the mound and the outside stairs of `b_mlse_03`). So you need not think
  of `skip_back` for small parts any more; but a part that is half in the open costs its hidden faces only when something within 1.2 m really covers them. Large faces of the house itself (over 0.3 m2 and 0.25 m) always stay.
- **Thin and tiny pieces end early** (`fine`): a connected piece under 30 mm thick or under 150 mm long goes to `<id>_detail_fine`. Pieces that share corners are one piece: a clip welded to a long rail stays with the rail. Materials with
  `Cloth Lamp Light Sign Glass Window Lit` in the name always stay in `<id>_detail`.
- Round things: 8 sides stand up to 2 m, 4 to 6 are enough under 25 mm (`lay_pipe` chooses). A step of less than 6 mm on a pipe or gutter needs no end face.
- What does my change cost? `$P Tools/world/blender/bldg_views_cost.py --b=<worktree> --rules=far` (2 to 3 minutes): triangles and draws in 133 views against main, the whole picture against the limit, per family; `--functions=40` = where to cut, `--types` = the budget.

## 13. House forms, type A (P1)

`house.build_house` = `form_choice.of(b)` (who the house is: recipe, variant, period) -> `Form` (`forms.py`) -> a recipe (`form_recipes.py`, thirteen of them, `_a1` to `_a13`) -> walls, roofs, services, yard.

- **Plan coordinates** of a `Form`: `u` along the street from the flank with the door, `v` away from the street; sides `F B L R` in that sense, turned round when the door is on the right (`plan_side` / `real_side`). Everything on the 0.91 m module (`mu`, `mv`).
- A recipe calls `ground(...)`, `upper(...)`, roof bodies (`gable`, `hip`, `irimoya`, `body`; `low=True` = lower roof), `deck`, `canopy`, `porch_gable`, and returns a function that places the openings by room and compass (`ground_front`, `ground_rest`, `rooms`, `upper_rest`).
- **Heights and pitches** come from the recipe (`f.zl`, `f.plate`), not from `storey_plan`; that one serves the other types only.
- `Run.occ` = taken places of a wall (a0, a1, z0, z1). `lay()` enters what the layout has standing at a wall (coolers, boilers, gas bottles, bicycles, address plates), so no window, door or pipe lands behind it.
- **Roofs**: `form_roofs.skin(bodies, blocks)` cuts the bodies against each other and against the upper floor, `plan()` hands the faces and lines to `roofs.build_plan`. `past_walls` ends a lower roof at the corner of the upper floor.
- `roofs.build_plan(pipes=...)`: a named place may carry the outward normal of its wall as a fourth value; then only the eave on that side drains there.
- **Kept places**: `yard.KEPT_PAD`, `yard.KEPT_LAMP` hold the pad side and the gate lamp of every house as the town was furnished. Do not derive them from the random stream again.
- `yard.house_edge(f, b)`: strip of concrete or gravel along the foundation, bench or deck. `CTX.notes["pad"]`, `CTX.notes["returns"]` come from `front_yard`; it narrows or leaves a gap where a prop stands.
- After `buildings.py --export` also run `streets_build.py --notex`: the cable hooks look for a free piece of wall again, or `check_houses.py` reports hooks on windows.
