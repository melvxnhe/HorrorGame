# REVIEW U2, round 1 (independent reviewer, 2026-12-09)

**Verdict: NEEDS ROUND 2.** The numbers pass, but the renders do not. `audit_empty.py` is met by a wide margin (empty 0.04 %,
p90 1.80 m, bare fronts 0 / 180, largest patch 5.5 m2). But part of that comes from the "remainder" pass (`fill_u2.py` pass 6). It
drops single weeds, shrubs, flower-bed segments, benches, barrels, tyres and pallets at whatever spot is farthest from dressing,
until no spot is more than 3.7 m from something. From eye height the back land still reads as **bare dark ground with things
standing on it**: workshops, sheds, a barrel, a pallet, a tuft of weeds. It does not read as plots packed together. About 24 % of the
open ground is still base ground that belongs to no lot (my metric below). 44 of the 58 back-land infill buildings are type J
workshops. The plaza middle has loose single flower beds and planters scattered across the paving. Shop fronts are almost undressed
(9 of 34 core shops have any shop item). `check_clearance` FAILs (40 hits on 26 props). The good parts are clearly better than
before: vegetable plots, the empty lot with its 管理地 sign, coin parkings with wheel stops and cars, the hall forecourt, house fronts
on the lanes, sudare and porch lamps, the J kit, and the new street kits.

| Owner | MUST | SHOULD | NICE |
|---|---|---|---|
| layout | 6 | 7 | 3 |
| streets | 0 | 2 | 3 |
| nature | 0 | 2 | 2 |
| buildings | 0 | 2 | 2 |
| lead (tools / budget) | 0 | 2 | 1 |

## How this was checked

- Read PLAN.md, CREATOR_RULES.md, RESEARCH_U2.md (sections 1-11), the four `*_U2.md` reports, WORLD.md, REVIEW_U1_2.md.
  Used the lead's results: `clearance_r1.txt`, walkable PASS, audit, z-fight 3 pairs, `map_topdown.png`, `empty_heatmap*.png`.
- **Renders** (mine): `preview.build()` from `Tools/world/blender/preview.py`, with `*_LOD1` objects removed (U1 L1 bug). Cycles,
  960x540, 10 samples, eye 1.6 m, FOV 60. Three lights: evening, night, and a "day" variant (white sun from SE at about 50 deg, lamps off,
  exposure 0) so that shapes can be judged. The helper is `/tmp/rv/rv.py` (not kept). It picks cameras automatically around a target:
  on the ground, not under a roof, nothing within 0.6 m, line of sight to the target. 35 renders are in
  `Captures/world/fill/review1_*.png` (named by place and light).
- **Geometry**: the preview build has 0 snap misses and 0 missing materials. Triangles: every kit FBX and chunk FBX was imported and
  counted, then instances x kit (LOD0) were summed. Layout statistics come from `iwatsuki_layout.json` v6.
- **Extra metric** (`/tmp/rv/metric.py`, same raster as audit_empty.py): open ground that is in no lot, not within 3.5 m of a road
  edge (pavement) and not within 1.5 m of a building = **5,952 m2 = 24.1 % of the open ground** (24,677 m2). That includes the mound
  (about 1,400 m2), so the back land alone is about 4,500 m2 (18 %). This ground renders as `IW_Ground_Base` (Streets_Dirt x 0.82 =
  sRGB mean 0.30), the darkest large surface in the back land. Largest pieces outside the mound: (61, 61) 439 m2, (162, -64) 382,
  (296, -13) 306, (-14, -49) 217, (135, -60) 216, (294, 28) 192, (265, 2) 189.

## Targets

| Target | Result | Status |
|---|---|---|
| Empty <= 5 %, p90 <= 4 m, bare fronts <= 5 %, largest patch <= 80 m2 | 0.04 %, 1.80 m, 0 / 180, 5.5 m2 | met on paper |
| "No view reads unfinished; lived-in town, not props on a field" | back land: bare base ground between workshops (`bl_42_38_*`, `bl_m18_m57_*`, `bl_142_m66_*`, `p3park_42_m65_*`); plaza middle sprinkled (`plazaeast_361_16_*`, `spawn_plaza_evening`, `plazaP8_day`) | **not met** |
| check_clearance PASS | FAIL, 40 hits / 26 props | **not met** |
| check_walkable PASS | PASS (18 waived v5 narrow pavements) | met |
| Brightness: new albedo 0.35-0.6, light where real | kits fine; but the large bare base ground (0.30) and 12 dark-walled back-land buildings work against it | partly |
| Budgets: props <= 3 k (LOD1 over 1 k), chunk <= 300 k, world < 4.5 M | max chunk Bldg_BackLanes 261 k; world LOD0 **3.96 M** (chunks 1.68 M, props 1.58 M, vegetation 0.70 M); U2 added about 1.3 M | met, little headroom |
| Signs generic, no brands | 消火栓, 消火器, 管理地 / 売地, 公衆電話, 喫煙所, 本町二丁目 バス停, 月極駐車場, 精算機, nobori texts: all generic | met |
| Instances | 2,414 kit instances (867 props, 1,547 plants) + 28 chunks: fine for a normal PC if static batching works (lead L-S2) | met |

---------------------------------------------------------------------------------------------------------------------

## Layout (`Tools/world/layout/fill_u2.py`, `build_layout.py`)

### MUST

1. **check_clearance FAIL: 40 hits on 26 props** (`clearance_r1.txt`). All are props placed into the new plot dividers
   (`Streets_Walls`), plus two others:
   - Sheds: `pr_shed_009, 017, 026, 029`, `pr_shed_b_005, 006, 014, 023` (0.1-0.35 m into a wall), `pr_shed_b_021` into house
     `b_p1sl_01`.
   - Yard clutter: `pr_waterbarrel_015, 023, 025, 032`, `pr_tirestack_009, 010, 011, 012, 014`, `pr_pallets_003, 005, 007`,
     `pr_bluesheet_004, 009`.
   - `pr_laundrypole_001` (0.35 m), `pr_carport_001` (post line 0.15 m into a wall).
   - `pr_curvemirror_004` (a v5 prop) now stands inside the new `b_u2_j_038`. That J workshop was put into the Route 122 frontage
     gap next to `b_builder_office`, over an existing curve mirror.

   Fix rule:
   - (a) Place the plot dividers **before** the yard props.
   - (b) Test every prop with its kit box (`kit_sizes.kit_size()`, the `Prop_Colliders.json` box first) expanded by 0.05 m.
     Test against every wall segment, buffered by half its thickness + 0.05 m, and against every building footprint, including
     `b_u2_*`. Use 0.5 m from a house wall for sheds (RESEARCH 10). For the carport and laundry pole, test the whole stand / post
     line.
   - (c) On a hit, nudge along the wall normal by up to 0.6 m and keep the facing. If it still hits, drop the prop. Do not rely on
     `u2_skip.json` after the fact.
   - (d) New buildings keep >= 0.6 m from existing poles, mirrors, signs and lamps. Move or shrink `b_u2_j_038`.
   - (e) After the lead's ordered rebuild, `check_clearance.py` must print PASS.
2. **Back land is still open base ground with objects on it, not plots** (`bl_42_38_day`, `bl_m18_m57_day`, `bl_142_m66_day`,
   `p3park_42_m65_day`, `pref2n_b_day`, `vegplot_u2_057_evening`). About 4,500 m2 of back land is in no lot. It renders as dark
   base dirt between dividers. RESEARCH 4 says: plots of 100-200 m2, buildings over 50-60 % of each plot, the rest yards, gardens,
   pads, car parks and plots. Real back land never shows open ground.
   Fix:
   - Tile the back land into plots. Every free cell belongs to a lot: `yard` (gravel or concrete), `garden`, `parking_pad`,
     `vegetable_plot`, 月極 `car_park`, or a 1.0-1.5 m side gap that gets gravel and services.
   - Put a divider on every plot edge.
   - Add the metric above to `audit_empty.py` (open ground in no lot, outside the pavement band and the 1.5 m building apron).
     Target: <= 5 % of open ground, mound excluded.
3. **Too many workshops: 44 of 58 back-land buildings are J** (32 are the same shed-roof-plus-shutter). There are 8 A, 3 B, 2 C, 1 E.
   RESEARCH 4 says 40-55 % of the back land is second-row houses and 5-10 % sheds / workshops. The view `bl_42_38_*` is a yard of
   two workshops facing each other.
   Fix:
   - At least 60 % of back-land buildings are houses (A / B; E only where a car park fits), at most 25 % are J.
   - Use flag lots: a 2.0-3.0 m concrete or gravel "pole" from the lane, used as the parking pad (RESEARCH 4). That is where the
     second-row houses get access when no 1.8 m passage exists. Shared-yard access for houses is fine in old blocks.
   - Swap the surplus J for A houses with a yard, and keep J for builder's yards next to the 工務店 / shops.
4. **The remainder pass sprinkles single items** (pass 6, 99 items; `fill_u2.py` 1466-1550). It puts:
   - single 1 m flower-bed segments, planters and block benches across the open plaza paving, at random angles
     (`plazaeast_361_16_day` / `_evening`, `spawn_plaza_evening`);
   - a weed tuft in the middle of coin-parking bays (`v_weeds_614` at (157.3, -38.8), `coinpark_r122s11_evening`,
     `coinpark_p2nw05_day`);
   - random barrels, tyres and pallets in yards (`pref2n_b_day`, `bl_42_38_day`).

   Fix: delete pass 6. Close the remaining gaps with plots (MUST 2) and edge features. In plaza and parking lots, place nothing
   outside an edge band or a designed island.
5. **Plaza P8 / P9 reads as a paved field with confetti** (`spawn_plaza_evening`, `plazaeast_361_16_day`, `plazaP8_day`). The open
   middle is real (RESEARCH 6). The problem is the scattered pieces.
   Fix:
   - Flower beds as continuous runs along the low walls and the canopy edge, or 2-3 `Prop_Planter` groups with a bench beside each.
   - Close the ring round the willow: a continuous bed or a low kerb, no loose 1 m pieces.
   - Benches face the open space, under trees or the canopy, and stand in line.
   - One eye-catcher by the pavement (the plan asks for a monument). Bicycle racks at the edges nearest the entrances.
   - Keep the 3 m axis and the canopy path clear.
6. **Shop fronts are almost undressed.** Of 34 core shops (13 open glass fronts), only 9 have any shop item within 9 m. In the whole
   world there are 7 nobori, 1 A-board, 2 crate stacks and 0 `Prop_ShopRack`. RESEARCH 2 says 5-10 items per 10 m on an open shop.
   The dollshop's single 氷 flag stands against the shop glass, not at the kerb (`shop_dollshop_evening`). Wide pavements in front
   of open shops stay bare.
   Fix:
   - On open (glass) shops: 2-4 nobori at the kerb side of the shop's own frontage, 1-1.5 m apart, 1.2 m path kept; an A-board at
     the door edge; racks / crates under the awning beside the door; pots either side of the door; 1-3 bicycles at the shop face.
   - Shuttered shops keep 0-2 items (`shop_r122n05_evening` is fine as it is).
   - The rule "only the facade ends are free" is too strict. Items may stand in front of a glass display window; only the door
     (0.9 m each side) and a shutter must stay clear.

### SHOULD

1. **Junk is over-used.** There are 76 water barrels (26 at house fronts, 26 in yards, 24 in plots), 27 tyre stacks, 20 pallet
   stacks and 13 blue tarps. RESEARCH 7: 1-3 barrels per vegetable plot. RESEARCH 4: tyres and pallets at workshops and empty lots,
   one forgotten object per lot. Cap them at 1 per yard (0 at most house fronts). That also saves about 50 k tris.
2. **12 back-land buildings have near-black walls** (9 J and 3 B use `galvalume_dark`; `bl_142_m66_day`). The evening and night
   walks are already dark. Use at most 10 % dark walls in the back land, preferring siding_metal / mortar / white_panel.
3. **The house-front mix is thinner than RESEARCH 1 / 10:**
   - 41 pot clusters for 82 core A / B houses (asks 70-85 %), plus 219 single pots;
   - 27 new mailboxes;
   - 5 scooters (asks 10-15 % of houses plus 1-3 per apartment);
   - 5 green curtains (asks 5-10 %);
   - 9 gate lights.

   Fronts on the lanes read right (`lane_a_day`, `r122house_s06_evening`). The Route 122 houses show a wall and a pier only
   (`r122house_n07_evening`). Add a pot cluster by the gate and a bicycle at about every second house.
4. **Coin-parking occupancy**: `lot_p2nw_05` has 1 car in 4 bays (`coinpark_p2nw05_day`); RESEARCH 8 asks 40-70 %. Check every
   coin lot for at least 2 in 4.
5. **Bay lines and lock plates disagree.** With streets (S1): the plates, wheel stops and cars stand 8-10 m from the frontage,
   but the painted bays end 5 m in (`coinpark_r122s11_evening`, `coinpark_p2nw05_day`). Tell streets which edge the bay row is on
   (a lot field `bay_edge`), or move the plates to the painted row.
6. **The outside is visible past the core boundary.** North of Pref Rd 2 the backdrop behind the invisible boundary is a bare plain
   with houses 10-20 m apart. It can be seen from the back yards and the coin parking (`pref2n_b_day` left, `coinpark_p2nw05_day`
   background). Close the view along the boundary: backdrop walls / fences, cheap backdrop houses packed 1.5 m apart, or a row of
   sheds and trees.
7. **No rope fence on `lot_r122n_01`** (`veg_empty_r122n_day`). The report says empty lots get a rope on the street side, but the
   R122 lot has the sign only. Add it, or a mesh fence.

### NICE

1. The origin spawn looks the same as before U2 (`spawn_origin_evening` vs `preview_origin_evening`). One pot cluster and a
   bicycle at the juniper-house gate would show the pass from the first frame.
2. The `Prop_Bench_B` granite blocks stand at random angles. Align them to the plaza grid or edge.
3. `bamboo_fence` drew 0 of the 3 % share. Force 1-2 on old garden plots.

---------------------------------------------------------------------------------------------------------------------

## Streets (`streets_fill.py`, `streets_world.py`)

The kits are good. They are at real scale, read correctly at eye height (sheds, barrels, pallets, pay machine, P sign, bus stop,
clock, 管理地 board, wheel stops), have mid albedo, LOD0 at most 1,580 tris, and a LOD1 where required. No brand text.

### SHOULD

1. **Coin / car-park bay lines are always painted from the first outline edge** (`streets_world.py` 1428-1447: inward 0.4-5.0 m),
   but the layout puts the lock plates and cars at the back of the deeper lots (see layout SHOULD 5). The lines should hold the
   plates: paint the row along the edge given by the layout (`bay_edge`), or along the edge nearest the lock plates. The bay line
   length should run to the wheel stop + 0.7 m.
2. **`IW_Ground_Base` is dark** (Streets_Dirt mean 0.37 x tint 0.82, about 0.30). It is the surface of every leftover gap in the
   core (about 4,500 m2) and of the visible backdrop. Until layout MUST 2 removes most of it, raise the tint to about 1.0 and use a
   lighter, grassier dirt (RESEARCH 9: gravel and earth 0.45-0.6). That helps the evening walk means.

### NICE

1. The `Prop_Bench` wood reads saturated orange in the dusk render (`forecourt_316_m7_evening`). Lower the saturation a little.
2. Still missing from round 1: the covered scooter, a second hose-reel colour, a cream shed, the round hydrant plate, and a
   many-bay plaza bicycle rack. Make the rack if layout MUST 5 needs it.
3. Lift `IW_Fill_GarbageBag` into a morning variant, or drop it from the registry.

---------------------------------------------------------------------------------------------------------------------

## Nature (`nature_fill.py`, `nature_kit.py`)

The pieces are good. The vegetable plot with tomato / cucumber nets and taro reads as August (`veg_empty_r122n_day`,
`pref2n_b_day`). The potted clusters, garden mixes and sunflowers sit right. The budgets are kept (street tree 5.9 k with a 15 %
LOD1).

### SHOULD

1. **Plaza street-tree crowns are near-black.** They use the U1 LeafAtlas, luma 0.20 (`plazaeast_361_16_day`, `spawn_plaza_evening`,
   `forecourt_wide_day`). There are 17 of them at the brightest civic place, next to the darkest walk. Give `street_tree` its own
   lighter leaf cell (luma 0.30-0.35, like the garden atlas). Make one variant a crape myrtle in pink bloom (RESEARCH 6).
2. **Empty-lot weeds are too sparse.** Ground shows between the tufts (`veg_empty_r122n_day`); RESEARCH 4 asks for 70-90 % cover,
   0.5-1.2 m, taller at the edges. Add a denser `Tree_TallWeeds_B` (radius 1.5 m, about 2x the cards, a foxtail / mugwort mix). The
   layout then spaces the items 1.2-1.5 m apart.

### NICE

1. The taro and eggplant rows still read as columns of cards at 5 m (`veg_empty_r122n_day`). Use wider leaf fans at the bottom.
2. `Tree_FlowerBed` has open ends, so a single segment on paving looks dropped (`plazaP8_day`). An end-capped or round bed variant
   would help wherever a bed must stand alone.

---------------------------------------------------------------------------------------------------------------------

## Buildings (`buildings.py`)

The back fill, porch lamps, sudare, balconies and solar heaters read right (`r122house_s06_evening`, `lane_a_day`,
`lane_a_night`). The J kit is clean: shutter, side door, lamp, vent (`bl_42_38_day`). Chunks are within budget (max 261 k). Z-fight
is at the U1 level (3 pairs).

### SHOULD

1. **J variety.** 32 of the 44 J use the same shed roof and shutter, so two of them facing each other look copy-pasted (`bl_42_38_*`).
   Add two or three J forms:
   - an open-front 作業場 with a lean-to and a timber rack;
   - a prefab プレハブ store with aluminium windows;
   - a two-storey warehouse with an outside steel stair.

   Pick the form by `variant`, so the layout does not change.
2. **Back-land yards get no light at night.** The J workshop lamp is lit in 40 % of cases, back doors in 30 %
   (`bl_42_38_night` is fully dark). Raise the back-door and workshop lamp share to about 60 % on buildings that face a passage or
   yard the player can enter. This is emission only.

### NICE

1. Yoshizu screens leaned against walls, and futons on balcony rails (stated gaps).
2. E-block corridor-side fill.

---------------------------------------------------------------------------------------------------------------------

## Lead (tools, budget, integration)

### SHOULD

1. **The audit can be gamed.** "Distance to the nearest dressing" is satisfied by one weed every 7 m. Add the "open ground in no
   lot" metric (layout MUST 2) to `audit_empty.py` and to the PLAN targets. Also count only items that stand at least 0.4 m tall
   (weeds and flat beds excluded) as dressing for the 4 m rule.
2. **Budget headroom.** The world is 3.96 M tris at LOD0 against 4.5 M. U2 added about 1.3 M (props 0.67 M, of which the 25 new
   cars are most; plants 0.60 M, of which weeds are 0.22 M). `Prop_KeiCar` alone is 0.76 M. Round 2 adds houses and front items, so
   round 2 must pay for them: drop the remainder items and the surplus barrels / tyres. In the Unity capture, report batches and
   SetPass with static batching on, as an instance-count check for a normal Windows PC.

### NICE

1. The `preview.py` LOD0 + LOD1 bug from U1 (L1) is still there. My renders hide `*_LOD1`.

## Renders (all `Captures/world/fill/`, 960x540)

`review1_bl_42_38_{evening,day,night}`, `review1_bl_142_m66_{evening,day}`, `review1_bl_m18_m57_{evening,day}`,
`review1_p3park_42_m65_{evening,day}`, `review1_pref2n_b_day`, `review1_forecourt_316_m7_evening`, `review1_forecourt_wide_day`,
`review1_plazaP8_day`, `review1_plazaeast_361_16_{evening,day}`, `review1_spawn_plaza_{evening,night}`, `review1_spawn_origin_evening`,
`review1_r122house_s06_evening`, `review1_r122house_n07_{evening,night}`, `review1_r122_south_houses_day`, `review1_lane_a_{day,night}`,
`review1_lane_b_day`, `review1_mound_lane_day`, `review1_shop_dollshop_evening`, `review1_shop_r122n05_evening`,
`review1_vegplot_u2_057_evening`, `review1_veg_empty_r122n_{evening,day}`, `review1_coinpark_r122s11_evening`,
`review1_coinpark_p2nw05_day`. Compare the spawns with `Captures/world/preview_{origin,plaza}_evening.png`.
