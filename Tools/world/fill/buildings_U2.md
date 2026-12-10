# Buildings U2 (fill pass U2, owner: buildings, 2026-12-09)

Brief: [PLAN.md](PLAN.md) "buildings"; rules [CREATOR_RULES.md](CREATOR_RULES.md) + U1 rules; numbers checked against
[RESEARCH_U2.md](RESEARCH_U2.md) (read at the end of round 1: lamps 90 % of doors / gate lamps 40-60 %, sudare 15-30 % on older
houses and 5-10 % on newer ones, light palette with whites capped at 0.8).

## Round 1

One command, as before: `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py` (textures + chunks + registry, ~45 s).
New self-check: `/home/user/bpyvenv/bin/python Tools/world/blender/buildings_gallery.py [--module-dir=<old copy>] [--view=back0 ...]`
builds one sample of every catalogue type (A hip_tile / gable / hip, B flat / shed, C garage / shutter / glass, D, E, F, J x2)
in a row on a flat ground with the real builders and renders backs, sides, fronts and close-ups (no export, ~1 min).

Deterministic: every U2 choice uses a third generator `CTX.vrng = Random(md5(id:variant:u2))` (`begin_fill()` / `end_fill()` per
core building), so the old `rng` and the U1 `urng` sequences and every earlier choice (lit windows, amado, roofs, yards) stay as
they were. Back-fill windows draw their lit state from `vrng`, so the window counts grow (below), the old ones do not change.

### What was made

| Item | What | Where |
|---|---|---|
| Backs (A, B, C, D, F) | `back_fill()`: 勝手口 back door 0.78 x 1.85 in a cut opening with a 0.45 m steel / fascia canopy (霧除け), 1-2 block steps, bracket lamp; bath window 0.6 x 0.55 frosted (half with grille) + vent hood; kitchen window 1.2 x 0.7 at sill +1.1 + range-hood vent + 50 mm grey drain into the ground; toilet window 0.35 x 0.5; one window per upper floor where that floor band was blank; on the ground an AC unit (65 %, offices a bank of 2-3) or a slim heat-pump water heater (エコキュート 薄型 0.65 x 0.45 x 1.85, 35 % of A / B); flat roofs get a back downpipe. Every part is placed clear of openings, of each other (`spot()`), 0.5 m off the corners and only on real wall (`wall_covers()`: nothing on the open pilotis or across two wall pieces) | `back_fill`, `back_door`, `water_heater_tank`, `drain_pipe`, `flat_rainpipe` |
| Sides | C shops and F offices: a side wall whose ground floor was blank gets a small window (75 %) | `side_fill` |
| Front on a narrow passage | A houses with `yard_depth` < 0.95 turn the porch steps along the wall (landing 0.25-0.35 m) instead of 0.9 m into the passage; front walls / gates / pads "none" were already handled (front_yard() skips yards < 1 m; balconies keep `yard_depth` + 0.3) | `build_house` |
| Window variety | Window atlases WinDark / WinLit (+ Emission) are now 4 x 4 cells at 2048 px (512 px cells as before). Rows keep the U1 meaning (plain / lace / blinds / small frosted) and are still picked by `rng`; the column (4 variants each) by `vrng`: room with shelf, sky sheen, half-drawn curtains, lace with drapes, pale green / blue curtains, roll screen half down, shoji, vertical blinds, frosted with bath bottles, wired glass, patterned glass; lit: TV glow, lamp glow left / right, green / patterned curtain lit, lit blinds. Material names unchanged (`IW_Window_*`, `_Night`) | `tex_windows`, `wuv`, `glass_for` |
| Sudare | Bamboo blind hung outside a window (in front of the shutter box when there is one), 55-95 % drop, battens, cords, hooks. Per window: A 16 %, C 12 %, D 30 %, E 10 %, B 4 %, F / J 0 %. 125 in the world | `sudare`, `window_sudare`; texture `Bldg_Sudare` |
| Balconies | Pots (terracotta / white, bush or tall leaf plant) along the railing, laundry on the existing poles (40 % of units: towels over the pole, shirts on hangers, square pinch hangers; light colours), an AC unit where none stood (45 %), a BS dish (0.45 m, aimed SW 225 deg / 38 deg up, only on SW-facing balconies, 22 %). Apartments: per unit | `balcony_fill`, `pot_plant`, `hang_laundry`, `bs_dish` |
| Roofs | 太陽熱温水器 solar water heater (collector 2.0 x 1.4 m on legs + horizontal tank d 0.40 on saddles) on the most south-facing long slope of J-tile roofs: 40 % of hip_tile, 15 % of other J-tile A roofs, kept on the other half of the roof from the TV antenna. BS dish on a short mast at the back parapet of 15 % of flat B roofs (if a face looks SW) | `solar_heater` |
| Lamps | 門灯 / porch lamp beside every A / B front door and the C garage-house door (wall bracket lamp 0.12 x 0.18, clear of windows, else a downlight under the canopy); back-door and workshop lamps. Lit only at night: `IW_Bldg_PorchLamp` (`night_only_emission`, emission 0.95 / 0.72 / 0.42) on 70 % of front lamps, 30 % back doors, 40 % workshops; the others use the unlit `IW_Bldg_LampFrost`. The U1 gate-pier lamps are lit at night at 70 %. No Light components | `lamp_box`, `porch_lamp`, `gate_pier` |
| Type J (new) | `build_workshop`: one-storey back-land workshop / storage / garage. Concrete base 0.08, galvalume or siding walls with corner trims, roof `shed` (front low, zero-eave galvalume with standing seams and fascia, front downpipe), `gable` (low gable, rise 0.45-0.95 m, metal, 50 % gutters) or `flat`; 65 % a roll-up shutter (2.6-3.6 m wide or W - 1.0 on narrow ones), else a steel sliding door (two leaves, rail box, handles); a side door + lamp when 1.15 m is left; one small window (sometimes wired glass / grille) on a side or the back; a vent hood; 1-3 clutter pieces along a side or the back (200 l drum, crate stack, leaning pallets, aluminium ladder, LPG bottles), max 0.6 m off the wall. ~0.7-1.0 k tris each | `build_workshop`, `slide_door`, `clutter`; `BUILDERS["J"]` |
| Chunk budget | A core chunk over 270 k tris is now split west -> east into `<chunk>`, `<chunk>_2`, ... (Unity loads every FBX of Art/World); split parts no longer written are deleted with their .meta | `main()`, `CHUNK_SPLIT` |

### For the layout owner (type J and back land)

- Type J: `"type": "J", "zone": "core", "storeys": 1, "height": 3.2-4.8, "size": [4-8, 5-10]` (front width first),
  `"roof": "shed" | "gable" | "flat"`, `"roof_color": "grey"` (galvalume) or `"dark_grey"` (dark metal), `"wall": "galvalume_dark" |
  "siding_metal"` (any wall key works), `"ground": "garage_shutter"` (65 % shutter / 35 % sliding door by seed; any other value: sliding
  door), `"front": {"wall": "none", "gate": "none", "parking_pad": false}`, `variant` any int. The front (-y local, the `facing` side)
  needs ~1 m clear for the shutter; clutter goes on one side or the back, max 0.6 m out.
- A, B, C, E, F in the back land with the front on a narrow passage: `front` all "none" and `yard_depth` 0.3-1.0 is fine (no yard
  is built under 1 m, A porch steps run along the wall under 0.95 m, balconies are kept to `yard_depth` + 0.3). Keep core zone
  (backdrop buildings get the cheap atlas box).
- Back-land buildings without `frontage` land in `Bldg_BackLanes` (250 k now; it splits by itself over 270 k).
- Backs now carry doors with 0.3-0.64 m steps, AC units / water heaters up to 0.6 m deep: keep >= 0.8 m between a back wall and a
  plot divider if `check_walkable` needs a path there.

### Triangles (budget 300 k per chunk, whole world < 4.5 M)

Same current layout (844 buildings, 176 core incl. the layout owner's 72 infill, 40-41 of them J), built in memory with the
buildings.py of U1 round 3 (J falling back to an A house) vs U2 round 1:

| Chunk | U1 code | U2 r1 |
|---|---|---|
| Bldg_BackLanes | 272,148 | 250,368 |
| Bldg_MoundLane | 67,108 | 77,544 |
| Bldg_Pref2 | 102,668 | 121,216 |
| Bldg_R122_North | 92,318 | 113,082 |
| Bldg_R122_South | 91,308 | 105,628 |
| Bldg_RailRoad | 67,082 | 78,414 |
| Backdrop (4), Civic, Landmarks | 19,642 | 19,642 |
| **Total** | **712,274** | **765,894** |

(U1 report on the old layout: 578,566.) A core house gets about +0.9 k tris (gallery: 11 samples 51.9 k -> 61.9 k); a J
workshop is 0.7-1.0 k instead of the ~4-6 k of the A house it fell back to. Largest chunk 250 k (BackLanes), no split needed yet.

### Coplanar faces (`buildings_zfight.py --fbx`, exported chunks)

`10814 coplanar pairs > 1 cm²; visible 10 (same-uv 7); VISIBLE FLICKER PAIRS 3` = the U1 round-3 level (the same three: gutter /
soffit of the neighbouring houses b_lbl_00/01 and b_southr_00/01 whose eaves the layout overlaps). The first export had 150 flicker
pairs (drain pipe with a collinear point: overlapping segment caps) and 740 same-UV pairs (overlapping shirt triangles, J corner-trim
tops, back-fill windows over the machiya's cheap side windows); all fixed before the second export (corner trims: second leg 3 mm
lower, which also helps the U1 box houses).

### Albedo (big surfaces unchanged; new materials)

No wall / roof / pavement texture changed. Window atlases: each row family keeps the U1 cell mean, frames included (WinDark
0.252 / 0.359 / 0.356 / 0.489; WinLit 0.600 / 0.381 / 0.385 / 0.710, U1 0.616 / ...; Emission 0.468 / 0.256 / 0.260 / 0.569, U1
0.479 / ...): the whole-atlas means 0.3641 -> 0.3640 (dark), 0.5228 -> 0.5191 (lit), 0.3912 -> 0.3883 (emission).
New materials, sRGB colour mean: Sudare texture 0.543 (x 1.0), PotTerracotta 0.46, PotWhite 0.78, PlantLeaf 0.41, PlantLeafDark
0.33, ClothWhite 0.81, ClothBlue 0.73, ClothPink 0.76, ClothYellow 0.79, ClothGrey 0.67, DishWhite 0.79, SolarCollector 0.35
(small roof part), DrumBlue 0.49, Crate 0.57, Pallet 0.55, PorchLamp 0.89 (emissive glass, 0.16 m). Whites capped at 0.8 as
RESEARCH_U2 asks; all small parts, all in `*_detail` objects (no collider).

### Counts (`/tmp/buildings_report.json` "fill")

back doors 88, back windows 210, side windows 47, vent hoods 128, AC units 58, heat-pump water heaters 7, drains 47, porch lamps
204 (100 lit at night) + 11 gate lamps lit, sudare 125, pots 105, laundry items 261, BS dishes 9, solar water heaters 9, workshops
40, clutter 75, back downpipes 34. Windows 1958 (lit 306, evening-only 252, night-only 140, amado closed 129; the U1 code on the
same layout: 1800 / 273 / 240 / 138 / 153, its extra amado were on the J buildings built as A houses).

### Renders (Cycles CPU, 960 x 540, eye 1.6 m) in `Captures/world/fill/`

- Gallery (`buildings_gallery.py`, samples facing south, seen from the north): `buildings_gallery_back{0,3,6,9}_before_r1.png` /
  `_r1.png` (backs of A hip_tile / gable / hip; B flat / shed, C garage; C shutter / glass, D; E, F, J), `buildings_gallery_backdoor_r1.png`
  (A back: door, canopy, steps, lamp, bath window with grille, vent, sudare upstairs), `buildings_gallery_balcony_house_r1.png`
  (laundry, pots, BS dish, sudare, porch lamp), `buildings_gallery_balcony_apartment_r1.png`, `buildings_gallery_typeJ_r1.png`
  (J shed with shutter, J gable with sliding door).
- World (`buildings.py --preview`, views `u2_*` in `buildings_preview.py`, with the streets / nature chunks):
  `buildings_back_shop_before_r1.png` / `_r1.png` (the blank back of b_r122n_08 now has door, windows, vents, lamp, drain),
  `buildings_street_before_r1.png` / `_r1.png` (Route 122: porch lamps, dish, J in the second row), `buildings_back_lar_r1.png`,
  `buildings_backland_r1.png` (J workshops), `buildings_apt_back_r1.png`, `buildings_balcony_r1.png` (b_mlse_05: laundry, pots).
  The before renders were made with the U1 code on the current layout but already with the new window atlas on disk, so their
  windows show four cells each (old 2 x 2 UVs on the 4 x 4 texture); compare the walls, not the glass. The before views
  `backland`, `back_lar`, `apt_back` looked into J buildings built as A houses and are left out.

### Notes for the Unity side (lead)

- New registry entries (buildings.json, 104 materials): `IW_Bldg_PorchLamp` (`night_only_emission`: its `_Night` state is the lit
  one, as for `IW_Window_LitNight`), `IW_Bldg_Sudare` (texture `Bldg_Sudare`), pots, plants, cloths, dish, solar collector, drum,
  crate, pallet. No new registry field, no new kind. If the day scene should keep porch lamps dark like windows, add
  `IW_Bldg_PorchLamp` to `IwWorldConfig.DayNoEmissionPrefixes` (night-only already gives it no emission outside the night scene).
- `Bldg_WinDark_Color.png`, `Bldg_WinLit_Color.png`, `Bldg_WinLit_Emission.png` are now 2048 (the import rule keeps 2048 for 2048
  files).
- If a core chunk ever passes 270 k tris, `Bldg_<chunk>_2.fbx` appears next to it; nothing to change in the builder.

### Known gaps (round 2 candidates)

- Yoshizu reed screens leaned against walls, green curtains (goya / morning glory) on window nets: not built (the layout dresses
  green curtains as props).
- Apartment (E) ends and corridor sides get no back fill (they are already busy: doors, meters, stair); offices' AC banks are on
  the ground only, no roof-top units.
- Side gaps of 1-1.5 m: services sit on the back and one side; nothing checks the neighbour or plot divider in front of them
  (layout `check_clearance` / `check_walkable` will show it).
- Laundry is static (no wind), pots are low-poly blobs; no futons on rails (dusk).
- The 3 U1 flicker pairs come from overlapping eaves in the layout (b_lbl_00/01, b_southr_00/01).

## Round 2 (2026-12-09, review REVIEW_U2_1 "Buildings")

Rebuilt with `buildings.py` (44 s) on the layout current at that moment: the layout owner is cutting the J share in parallel, so this
build had only 7 J (3 open, 2 store, 2 prefab); the gallery row below shows the forms on nine samples.

| Item | Status | What |
|---|---|---|
| SHOULD 1 J variety | done | `build_workshop` rewritten; every choice from the U2 generator `V()` (seed id:variant:u2), the layout is not read for form / colour (only size, height). Four forms (`J_FORMS`): **store** 30 % (shed roof, shutter or sliding steel door, 25 % keep the layout's roof), **open** 28 % (open-front 作業場: the front cut to 2.6 m over 55-85 % of the width, inside a closed plywood alcove 2.2-3.4 m deep with ceiling and concrete floor, a timber rack with planks on the back wall, a workbench with a vice block, a drum / crates / pallets / ladder, a ceiling tube lamp, a lean-to canopy 0.9-1.3 m on steel brackets over the opening; gable or shed), **prefab** 20 % (プレハブ: flat roof with a low parapet, white panel or cream siding, aluminium door + lamp, 1-2 aluminium sash windows on the front, a bigger side window), **garage** 22 % (low gable, wide shutter). Walls (`J_WALLS`): siding grey 26 %, cream 16 %, pale blue 11 %, pale green 9 %, mortar beige / grey 10 % each, white panel 10 %, the layout's wall 8 % (galvalume_dark there turns into siding half the time: dark J walls about 1 %). Roofs (`J_ROOFS`): galvalume 50 %, rust red 20 %, blue 15 %, dark 15 %. Door side left / right, store / garage get a canopy 40 %, a side door or a front window beside the opening, 0-2 side / back windows at varied positions (prefab: big sash), exterior clutter on one side or the back plus 40 % beside the front opening. 0.6-1.2 k tris each |
| SHOULD 2 back-land light at night | done | `is_backland(b)` = core and (no frontage, or `u2: backland`, or type J). On those: back-door lamps lit 60 % (was 30 %), workshop lamps (side door, over the opening, under the canopy, prefab door) 65 % (was 40 %), open-workshop ceiling tubes 65 %; and a dark window draws again from `V()`: +30 % become `IW_Window_LitNight` (lit at night only; the evening look and every non-back-land building keep their rng sequence). This build: night-lit windows 208 (65 of them the new back-land ones; round 1 140), porch / back / workshop lamps lit 113 of 205. All emission (`night_only_emission` / the `_Night` window state), no Light components |
| SHOULD 2 galvalume_dark | done | `IW_Bldg_Galvalume` tint (0.30, 0.31, 0.33) -> (0.33, 0.34, 0.36), **albedo 0.268 -> 0.293 (+9 %)**, metallic 0.4 -> 0.15 (the Standard shader took 40 % off its diffuse, the main cause of the near-black look). Used by 84 B (mostly backdrop-side boxes) and few J now. New J materials (albedo): SidingCream 0.66, SidingBlue 0.59, SidingGreen 0.56, Plywood 0.54 (inside only), Roof_MetalRed 0.27, Roof_MetalBlue 0.34 (Roof_Galvalume 0.32) |
| NICE 1 yoshizu, futons | not done | time |
| NICE 2 E corridor fill | not done | time |

Checks: chunks: BackLanes passed 270 k (306 k) and split itself into `Bldg_BackLanes` 150,822 + `Bldg_BackLanes_2` 155,246
(largest chunk now BackLanes_2, 155 k); total 821,594 tris in 13 chunks (round 1 765,894: the layout added houses).
`buildings_zfight.py --fbx`: 11,446 coplanar pairs, visible 10 (same-uv 7), **VISIBLE FLICKER PAIRS 3** (the same U1 eave pairs
b_lbl_00/01, b_southr_00/01). New canopy faces stop 2 mm short of the slabs they touch.

Renders: `buildings_jrow_front{0,3,6}_r2.png`, `buildings_jrow_side1_r2.png` (`buildings_gallery.py --jrow`: nine J samples, variants
10-18, with the layout's usual fields) vs round 1 `buildings_gallery_typeJ_r1.png` and the review's `review1_bl_42_38_day.png`.
No night world render (the gallery has one light); the lamp / window counts above are from `/tmp/buildings_report.json`.

For the lead: `Bldg_BackLanes_2.fbx` is new (the split; Unity loads every FBX of Art/World). New materials in buildings.json:
IW_Bldg_SidingCream / SidingBlue / SidingGreen / Plywood, IW_Roof_MetalRed / MetalBlue. No new registry field.
