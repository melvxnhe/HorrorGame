# REVIEW U2, round 2 (independent reviewer, 2026-12-10)

**Verdict: PASS WITH NOTES.** Round 2 fixes what round 1 failed on, and it shows in the renders. The back land now reads as plots packed
together: second-row houses, gardens with lawn, gravel bands and stepping stones, vegetable plots, gravel yards, sheds and block /
aluminium / bamboo dividers (`review2_bl_142_m66_*`, `review2_bl_m18_m57_*`, `review2_p3park_42_m65_*`, `review2_pref2n_b_day`,
`review2_vegplot_u2_057_evening`, `review2_x_aerial_bl_north_day`). It no longer looks like props on a dark field. The scattered
pieces are gone. The plaza has a closed willow ring, tree rows with benches in line, a clock, bicycle racks and edge beds
(`review2_plazaP8_day`, `review2_plazaeast_361_16_day`). Coin parkings paint their bays where the stops and cars are, and the
weed tuft in the bay is gone. Open shops have nobori, A-boards and bicycles. Every check passes, and every PLAN number is met except
the 93 m2 plaza patch, which falls under the PLAN's open-middle exception. Nothing left would visibly break the result for the
player, so there is no MUST. The notes below are believability and polish items. They can go into a round 3 or into the lead's
integration without another review.

| Owner | MUST | SHOULD | NICE |
|---|---|---|---|
| layout | 0 | 4 | 3 |
| streets | 0 | 0 | 1 |
| nature | 0 | 0 | 3 |
| buildings | 0 | 0 | 2 |
| lead (tools / budget) | 0 | 2 | 1 |

## How this was checked

- Read REVIEW_U2_1.md, PLAN.md (targets incl. "ground in no lot" <= 5 %), RESEARCH_U2.md (sections 1, 4, 10, the rule tables) and
  the "Round 2" sections of the four `*_U2.md` reports. Used the lead's results on the rebuilt world: check_clearance PASS
  (0 car / 0 prop hits), check_walkable PASS, validate_layout PASS, audit 1.5 % / p90 2.24 m / bare fronts 1 of 161 / unlotted
  4.9 % / largest patch 93 m2, z-fight 3 pairs. Also used `empty_heatmap.png` and `map_topdown.png`.
- **Renders**: the same helper as round 1 (`/tmp/rv/rv.py`, copied to `rv2.py`, output name `review2_`): `preview.build()`,
  `*_LOD1` removed (180 objects now), Cycles 960x540, 10 samples, 3 threads, eye 1.6 m, FOV 60, evening / night / day light.
  Round 1 picked some cameras automatically. I pinned those to the round-1 eye points, so all 33 round-1 views are 1:1
  (`review2_<same name>.png`). One exception: `plazaeast_361_16_evening` re-picked its camera (361, 28). Eight new views are named
  `review2_x_*_day.png` (back-land auto camera, side gap, J workshop, Pref Rd 2 shop, a parking pad, the plaza spawn by day, two
  aerial views 12 m up). Disregard `x_aerial_bl_south`: its eye ended up inside `b_r122s_09`, so the white "frames" in it are that
  building's own windows seen from inside. A raycast confirmed this; it is not a defect.
- Two round-1 cameras (`bl_42_38_*`, `p3park_42_m65_*`) now stand inside a walled plot and look at block walls 1 m away. That is
  expected now that the ground is tiled into plots. `review2_x_bl_42_38_auto_day` is the free view of the same place.
- **Geometry checks (mine)**: (a) u2 dividers that cross other walls, cross building footprints or run through parking / plaza
  lots: 0 / 0 / 0. (b) Flood fill at 0.25 m with walls buffered 0.4 m: every core and u2 building and every lot > 8 m2 can be
  reached on foot. (c) Car access, needing a 1-2 m wide path from a road: 3 of 16 car lots fail (layout SHOULD 1). (d) Lot overlaps:
  47 m2 in total, mostly same-use yard / yard (Nature_Ground uses world UVs, so these render the same). 3 pairs of different use,
  0.3-0.4 m2 each (nature NICE 3). (e) Triangles: every kit FBX and every world chunk FBX imported and counted, then instances x LOD0
  summed (lead below).

## Targets

| Target | Result | Status |
|---|---|---|
| Empty <= 5 %, p90 <= 4 m, bare fronts <= 5 % | 1.5 %, 2.24 m, 1 / 161 (`b_origin_garage`) | met |
| Largest empty patch <= 80 m2 (plaza middle / parking aisle may stay open, dressed at its edges) | 93 m2 = middle of P8 east of the canopy, on the walk-route-2 axis | met under the exception; it reads right from inside the plaza (`plazaP8_day`, `plazaeast_361_16_day`). From the plaza spawn the foreground is plain paving (layout SHOULD 2) |
| Ground in no lot <= 5 % | 4.9 % (1,228 m2) | met (barely) |
| check_clearance / check_walkable / validate | PASS / PASS / OK | met |
| "No view reads unfinished; lived-in town, not props on a field" | back land, plaza, coin parkings, empty lot, shop fronts all read right; Route 122 house fronts still thin | met, with notes |
| Brightness: new albedo 0.35-0.6, light where real | Ground_Base 0.30 -> 0.35, galvalume 0.27 -> 0.29 with metallic 0.15, dark J walls 4 of 35, back-land lamps / windows up | met on the assets; the Unity walk means are the lead's (lead SHOULD 1) |
| Budgets: world < 4.5 M LOD0, chunk <= 300 k | **4.19 M** by my count (chunks 1.80 M, props 1.60 M, vegetation 0.78 M without the 70 baked mound trees); largest chunk Nature_MoundTrees 159 k / Bldg_BackLanes_2 156 k | met, headroom 0.31 M |
| Signs generic, no brands | nobori / A-board / 管理地 / 消火器 texts generic; the back-land office sign 佐野設備 is an invented name | met |

## Round-1 items

| Round-1 item | Status | Evidence |
|---|---|---|
| L MUST 1 clearance | **fixed** | check_clearance PASS (671 props + 36 lamps, 91 cars, 0 hits); `b_u2_j_038` and the mirror conflict are gone; my wall / footprint crossing test is clean |
| L MUST 2 back land in no lot | **fixed** | unlotted 21.1 % -> 4.9 %; `bl_142_m66_day`, `bl_m18_m57_evening`, `pref2n_b_day`, `x_aerial_bl_north_day`: gardens, yards, plots, dividers. No bare base ground left in the views |
| L MUST 3 too many J | **fixed** | 35 back-land buildings: 27 houses (77 %), 8 J (23 %); `bl_142_m66_*` now shows houses and gardens where two near-black workshops stood |
| L MUST 4 remainder sprinkle | **fixed** | pass deleted; no tuft in the coin bays (`coinpark_r122s11_evening`), no loose barrels or pallets (`pref2n_b_day`) |
| L MUST 5 plaza confetti | **fixed** | closed willow ring, edge beds in runs, benches in line, clock, racks with bikes, info boards (`plazaP8_day`, `plazaeast_361_16_day`, `spawn_plaza_*`) |
| L MUST 6 shop fronts | **fixed** | nobori 7 -> 34, A-boards 4, crates 17, racks 13; `x_pref2_nobori_day` (ひなた堂: A-board, nobori, bicycles, bench), `shop_dollshop_evening` (bicycles, flag row at the next shop), `r122house_n07_*` (nobori at the estate agent) |
| L SHOULD 1 junk | fixed | barrels 76 -> 37, tyres 27 -> 3, pallets 20 -> 6, tarps 13 -> 2 |
| L SHOULD 2 dark walls | fixed | dark J walls 4 of 35 (11 %, target 10 %); with the lighter galvalume it no longer reads black |
| L SHOULD 3 house fronts | **partly** | pot clusters 41 -> 103, mailboxes 54, gate lights 21; but scooters 5 -> 1, and the Route 122 houses are unchanged (`r122house_n07_*`: wall and pier only) -> layout SHOULD 3 |
| L SHOULD 4 coin occupancy | fixed | every coin lot 2 of 4 or more (`coinpark_p2nw05_day` 2 cars, `coinpark_r122s11_evening` 3) |
| L SHOULD 5 / S SHOULD 1 bay lines | fixed | lines now hold the plates and wheel stops (`coinpark_r122s11_evening`, `coinpark_p2nw05_day`, `x_carpark_074_day`) |
| L SHOULD 6 backdrop | fixed | board / bamboo screen at the back of `coinpark_p2nw05_day`; the bare plain is gone |
| L SHOULD 7 rope fence | fixed | `veg_empty_r122n_*`: two rope sections on the street side, sign inside |
| L NICE 1 origin spawn | not done | `spawn_origin_evening`: only a 消火器 box and a hydrant sign are new; `b_origin_garage` is the one bare front |
| L NICE 2 bench angles | fixed | block benches on the plaza grid |
| L NICE 3 bamboo fence | fixed | 18 runs (`bl_142_m66_*`) |
| S SHOULD 2 Ground_Base | fixed | own texture, albedo 0.30 -> 0.35; little of it is visible now anyway |
| S NICE 1 bench saturation | fixed | `forecourt_316_m7_evening` |
| S NICE 2 / 3 (rack built; scooter cover, colours, garbage bag) | partly | rack placed (`plazaP8_day`); the rest is open (streets NICE 1) |
| N SHOULD 1 street-tree crowns | **fixed** (crape myrtle built but not placed) | `plazaeast_361_16_day`, `forecourt_wide_day`: fresh green crowns instead of black; `Tree_StreetTree_C` / kind `crape_myrtle` has 0 instances (layout SHOULD 4) |
| N SHOULD 2 empty-lot weeds | fixed (mostly) | `veg_empty_r122n_*`: denser mats; some ground still shows at the back right, acceptable |
| N NICE 1 / 2 | not done | taro fans, end-capped bed (no single bed stands alone any more, so NICE 2 matters less) |
| B SHOULD 1 J variety | fixed | open-front 作業場 with alcove, rack and pots (`x_j023_day`); four forms, nine samples in `buildings_jrow_*_r2` |
| B SHOULD 2 back-land light | fixed | back-door / workshop lamps 60-65 %, +65 night-lit back windows; `bl_42_38_night` has lit windows where round 1 was black |
| B NICE 1 / 2 | not done | yoshizu, futons, E corridor fill |
| Lead SHOULD 1 audit can be gamed | fixed | flat items no longer count; the unlotted metric is in audit_empty.py and in PLAN |
| Lead SHOULD 2 budget / batches | partly | budget kept (4.19 M); batches / SetPass with static batching are not reported yet (lead SHOULD 2) |
| Lead NICE 1 preview LOD bug | not done | 180 `*_LOD1` objects still have to be removed by hand for review renders |

---------------------------------------------------------------------------------------------------------------------

## Layout (`Tools/world/layout/fill_u2.py`)

### SHOULD

1. **Three car lots have no drive-in.** The cars could not have got there.
   - `lot_u2_002` is a 月極 car park with 4 cars, centre (143.6, -63.1). It is walled on the SW and NE sides; NW and SE are only
     ~1 m side gaps with sheds between buildings `b_u2_c_014`, `b_u2_a_011`, `b_u2_a_012` and `b_u2_a_010`. It cannot be reached
     from any road with a path even 1 m wide.
   - `lot_u2_092` is a carport pad with a car, centre (95.4, -50.9). It has walls on the W and N edges and `b_lbr_00` 1.4 m off its
     E side, with no opening to lane_b.
   - `lot_u2_054` (295.4, -39.1) has only a ~1.5 m opening.

   The player sees the cars over the dividers (`bl_142_m66_*` shows `lot_u2_002`'s minivan behind the mesh fence). They can walk
   round and find no way in.

   Fix: a car lot or pad is valid only if a strip at least 2.5 m wide (RESEARCH 4 flag-lot pole: 2-3 m) connects it to a
   carriageway. Cut that strip out of the dividers and side gaps as a concrete / gravel drive lot. Otherwise make the lot a garden or
   vegetable plot, and drop the cars and the carport.
2. **The plaza spawn opens on bare paving.** `spawn_plaza_*` and `x_spawn_plaza_day` (heading 292) show the 93 m2 open middle as the
   whole lower half of the first frame. The edges are dressed, so this is within the PLAN's exception. But it is the player's first
   view of the town's main square, and it is the only target number above its limit.
   Fix: build the coded island (tree with grate + two benches) 3-4 m off the walk-route-2 axis, on the side away from the canopy
   path, so that the 3 m corridor stays clear. Or put two planter-and-bench groups at the island's edge. Either brings the patch
   under 80 m2 and gives the spawn a near object. Do not go back to loose pieces.
3. **Route 122 house fronts are still thin, and scooters / hydrant signs fell.**
   - `r122house_n07_*` is unchanged from round 1: a block wall and a pier with the gate light, nothing else.
   - World totals: scooters 5 -> 1, bicycles 69, hydrant signs 13 -> 7. The cause is the 0.45-0.6 m building margins added for
     MUST 1.

   Fix: keep the large margins for sheds, barrels and laundry stands. For flat or slim front items use the real clearance:
   - pot clusters, mailboxes and hose reels 0.1-0.15 m off the wall (RESEARCH 10);
   - bicycles and scooters parallel to the front wall 0.3 m off;
   - hydrant signs 0.3 m behind the kerb line, or on the wall side of the pavement.

   On Route 122 put a pot cluster at the gate and a bicycle at about every second house (bins stay at 0 there).
4. **Place the crape myrtle.** Nature built `Tree_StreetTree_C` (kind `crape_myrtle`, pink bloom) for 1-3 plaza accents. It has 0
   instances. Swap 1-2 of the P8 edge-row street trees for it (the NE and E rows are the most visible from the spawn). It is a free
   summer cue.

### NICE

1. Origin spawn (round-1 NICE 1, still open). `b_origin_garage` is the one bare front left. Put a pot cluster and a bicycle at the
   juniper-house gate (`spawn_origin_evening`).
2. Stepping stones show up in plain gravel work yards (`x_j023_day`, the large yard on the right of `x_aerial_bl_north_day`). A
   `yard` beside a J workshop or a parking pad should get the concrete pad only. Keep stones for house yards and gardens (a field
   such as `stones: false` on those lots, read by nature).
3. Three tiny overlaps between lots of different use (`lot_u2_155` / `401`, `155` / `710`, `104` / `732` near (-59, 42) to
   (-45, 53); 0.3-0.4 m2 each). These are coplanar ground faces of two materials at the core edge. Clip each new tile to the lots
   already placed.

---------------------------------------------------------------------------------------------------------------------

## Streets

No open SHOULD. The bay rows (`bay_rows_from_layout`) work in every coin and car lot I rendered, and the new ground base is lighter.

### NICE

1. Round-1 NICE 2 / 3 rest: covered scooter, second hose-reel colour, cream shed, round hydrant plate; drop or use
   `IW_Fill_GarbageBag`.

---------------------------------------------------------------------------------------------------------------------

## Nature

No open SHOULD. The street-tree crowns now read as fresh summer green (`plazaeast_361_16_day` vs round 1). The willow ring and edge
beds read as designed planting. The wide weed mats fill the empty lot.

### NICE

1. **`side_gap` is not read.** `nature_ground.build_ground` puts a concrete pad and stepping stones into every `yard`. 202 of the 821
   side-gap strips are wide enough (> 1.0 m) to get a stone path (`p3park_42_m65_day` lower left). A stone path in a side passage is
   plausible, so this is cosmetic. But the layout asked for plain gravel there (layout_U2.md "Notes for the other owners"). Skip pad
   and stones when `lot.get("side_gap")`, and honour a `stones: false` field (layout NICE 2).
2. U1-atlas garden broadleaf trees in the new back-land gardens still read as black blobs at dusk (`bl_142_m66_evening`,
   `vegplot_u2_057_evening`). There are only a few (7 broadleaf, 8 pine in u2). Let U2-placed garden broadleafs use the new street
   leaf atlas cell (luma 0.31-0.32).
3. Taro / eggplant fans and the end-capped bed (round-1 NICE 1 / 2), still open.

---------------------------------------------------------------------------------------------------------------------

## Buildings

No open SHOULD. The J forms, lighter galvalume and back-land night lights all show in the renders. The 13-chunk split is within
budget (max 156 k).

### NICE

1. **`b_u2_f_001` (佐野設備, type F)** stands in the second row and turns a lit retail glass front with goods shelves onto a ~1.5 m
   passage and a sunflower plot (`x_bl_42_38_auto_day`). A contractor's office in the back land is real, but a lit shop display
   facing nowhere is not. For `u2: backland` F / D use the office front (frosted glass, no shelves, smaller sign). The layout could
   also keep F out of the back-land mix.
2. Yoshizu screens, futons, E corridor fill (round-1 NICE, still open).

---------------------------------------------------------------------------------------------------------------------

## Lead (tools, budget, integration)

### SHOULD

1. **Measure the walk means in Unity before sign-off.** The back land is now enclosed by 1.2-1.6 m block walls, and the views from
   the routes are shorter and more shaded. The streets are lit more by the new back-land windows and lamps (emission only) and less
   by the brighter ground. The net effect on the evening (23.5 ± 0.5; was 22.51) and night (12.5 ± 0.5; was 11.80) walk means
   cannot be judged in Blender.
2. **Budget and instances.** My count is 4.19 M LOD0, the layout's estimate 4.08 M, so headroom is about 0.3 M. Cars are
   1.17 M of that (`Prop_KeiCar` 0.77 M, `Prop_Minivan` 0.40 M, 28 % of the world). Any round-3 additions should be paid by the car
   LOD1 distance or a lighter car LOD0, not by cutting fill. Static scene instances are now 860 props + 1,706 plants + 29 chunks. The
   batches / SetPass report with static batching (round-1 SHOULD 2) is still owed for the normal Windows PC.

### NICE

1. `preview.py` still renders LOD0 and LOD1 together (U1 L1). Fix it so that review renders do not need the manual removal.

## Renders (all `Captures/world/fill/`, 960x540; compare with the `review1_` file of the same name)

Round-1 set, same cameras: `review2_bl_42_38_{evening,day,night}`, `review2_bl_142_m66_{evening,day}`,
`review2_bl_m18_m57_{evening,day}`, `review2_p3park_42_m65_{evening,day}`, `review2_pref2n_b_day`, `review2_forecourt_316_m7_evening`,
`review2_forecourt_wide_day`, `review2_plazaP8_day`, `review2_plazaeast_361_16_{evening,day}` (evening camera differs),
`review2_spawn_plaza_{evening,night}`, `review2_spawn_origin_evening`, `review2_r122house_s06_evening`,
`review2_r122house_n07_{evening,night}`, `review2_r122_south_houses_day`, `review2_lane_a_{day,night}`, `review2_lane_b_day`,
`review2_mound_lane_day`, `review2_shop_dollshop_evening`, `review2_shop_r122n05_evening`, `review2_vegplot_u2_057_evening`,
`review2_veg_empty_r122n_{evening,day}`, `review2_coinpark_r122s11_evening`, `review2_coinpark_p2nw05_day`.

New: `review2_x_bl_42_38_auto_day`, `review2_x_sidegap_176_day`, `review2_x_j023_day`, `review2_x_pref2_nobori_day`,
`review2_x_carpark_074_day`, `review2_x_spawn_plaza_day`, `review2_x_aerial_bl_north_day`, `review2_x_aerial_bl_south_day` (eye
inside a building, see above).
