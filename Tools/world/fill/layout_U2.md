# Layout, fill pass U2 (owner: layout)

## Round 1 (2026-12-09)

Layout `meta.version` 5 -> **6** ("U2 fill pass"). Code: `Tools/world/layout/fill_u2.py` (new), called from `build_layout.py`
`main()` after `fix_prop_clearance()`. It only **appends** items (ids continue each kit / kind counter: `pr_shed_001`, `v_crop_row_001`,
`b_u2_a_001`, `w_u2_001`, `lot_u2_001`, ...; every new item carries `u2: true`), so every v5 id exists and every v5 item is
byte-for-byte the same, except three props moved because they blocked a pavement or a spawn (field `u2_nudge` / `u2_moved_from`):
`pr_garbagenet_003` (on the 1.5 m Route 122 pavement beside a pole -> 0.3 m behind the pavement), `pr_infoboard_002` (2.0 m from the
plaza spawn -> 1.2 m along), `pr_bicycleshelter_002` (U1 r3 put it across the rail-road pavement -> beside its block, 2.7 m off the
scaffolded wall). Checked by a JSON diff of all lists against v5: 0 ids missing, 3 v5 items changed.

Rebuild: `/home/user/bpyvenv/bin/python Tools/world/layout/build_layout.py` (about 35 s; writes the JSON, NAMES.md, validates,
draws `Captures/world/map_topdown.png` / `map_world.png`). Rules from `RESEARCH_U2.md` sections 1-10 (read at the end of round 1;
the shares / spacings below follow it).

### What was placed (counts of new items)

| Pass | What |
|---|---|
| lots | coin parkings: a `Prop_WheelStop` behind every lock plate, cars in about 60 % of the free bays (40-70 % occupancy); civic car park: 38 wheel stops in the two bay rows of the v5 cars, about 12 % of free bays filled (v5 had 10 cars, now 8-15 in total as RESEARCH 6 asks); store car park: 9 wheel stops, a few cars; empty lots: 売地 / 管理地 `Prop_SaleSign`, `Prop_RopeFence` along the street side (not the walled lot_p1_ne_empty), a tarp / tyre / pallet heap, tall weeds; vegetable plots: `crop_row` rows (3 m segments, 1.6 m apart), sunflower clumps at the front corners, a shed and 1-2 water barrels at the back; the reserved player-house plot (W§9) only gets tall weeds along its back edge |
| plaza | P8: 12 perimeter `street_tree` with grates, benches beside some, flower beds along the low walls and around the willow, steel bollards across the canopy mouth and the west corner, pole clock, phone booth (公衆電話), one smoking stand in the far corner, a second info board (まち歩きマップ), two bicycle racks with bicycles, planters, bus stop (本町二丁目) at the kerb of the plaza pavement (3.2 m kept). Hall forecourt: 4 trees with benches, a flower-bed strip in front of the hall, steel bollards along the pavement edge, pole clock, info board, 3 bicycle racks with bicycles, planters. Kept clear: the canopy (+1 m), walk route 2 (+-1.5 m), the hall entrance axis (8 m), the strip along the hall front, the spawn (2.3 m) |
| back land | 58 buildings: 44 type J (one-storey workshop / storage), 8 A, 3 B, 2 C (garage), 1 E; zone core, `u2: "backland"`, `yard_depth` 1.6-4.4; 28 reach a road over a private passage (`access: "passage"`, lots of use `yard`, `paving: concrete`, 1.8 m wide, found by a path search through free back land, may join an earlier passage), the rest share a neighbour's yard. 55 more plots: 33 gardens (garden mix, a pine / shrub, flower beds, pot cluster), 10 vegetable plots, 10 concrete parking pads (car, carport, shed, scooter), 2 monthly car parks (月極, wheel stops, 55 % full), gravel yards (shed, tarp / pallets, barrel, weeds). Plot dividers by RESEARCH shares: 327 wall runs (block 118, aluminium_fence 119, chainlink 42, block_fence 48) + 28 `hedge` plants |
| fronts | 356 items on 180 core front segments: houses get pot clusters, garden mix, flower beds, green curtains, bins, mailboxes, hose reels, entrance lights (walled yards), bicycles / scooters, water barrels; shops nobori, A-boards, crates, pots at the facade ends; apartments recycle cage, mailbox, scooters, pots (1 m off the corridor side). Door candidates (both ends of A / J houses), the parking pad (car side when a car stands there, else both ends), garage shutters and the middle of shop / lobby / pilotis fronts stay clear |
| roadside | `Prop_HydrantSign` about every 120 m of road (13), `Prop_FireExtBox` about every 110 m (10), `Prop_RecycleCage` garbage stations about every 55 m of residential lane (8), `Prop_UtilityBox` only on Pref Rd 2 (0 placed: no 4 m pavement stretch was free of trees, planters, lanterns); kerb side of wide pavements, just behind narrow ones, lane edge off the carriageway, never in front of a walled yard; 567 `weeds` at wall bases, 45 `vine_wall` on block / board walls |
| remainder | 99 items at the farthest open ground (tall weeds, shrubs, garden mix, pots, plaza beds / planters / benches) until nothing is more than about 3.7 m from dressing |

Totals of new items: 539 props, 1363 plants, 327 walls, 143 lots, 58 buildings. By kit: WheelStop 72, WaterBarrel 76, Planter 37,
Shed 30 + Shed_B 24, Mailbox 27, Bicycle 27, TireStack 27, TrashBin 24 + _B 8, Pallets 20, KeiCar 20, HoseReel 17, SteelBollard 16,
BlueSheet 13, HydrantSign 13, FireExtBox 10, EntranceLight 9, RecycleCage 8, Nobori 3 + _B 4, Bench 4 + _B 7, LaundryPole 6 + _B 2,
Minivan 5, Scooter 5, BicycleRack 5, SaleSign 4, RopeFence 4, PoleClock 2, InfoBoard 2, ParkingSignWhite 2, Crates 2, ABoard 1,
Carport 1, PhoneBooth 1, SmokingStand 1. Plants: weeds 567, potted 219, flower_bed 142, crop_row 108, tall_weeds 90, vine_wall 45,
garden_mix 44, potted_cluster 41, hedge 28, sunflower 21, street_tree 17, shrub 16, broadleaf 11, pine_niwaki 9, green_curtain 5.

### Audit (`Tools/world/fill/audit_empty.py`; `Captures/world/fill/empty_heatmap.png`, `Tools/world/fill/empty_report.json`)

| Metric | Before (v5) | After (v6) | Target |
|---|---|---|---|
| Empty open ground (> 4 m from dressing) | 6,372 m2 = 24.0 % | **10 m2 = 0.04 %** | <= 5 % |
| p90 distance to dressing | 7.07 m | **1.80 m** (mean 0.76) | <= 4.0 m |
| Bare building fronts | 26 / 130 = 20 % | **0 / 180 = 0 %** | <= 5 % |
| Largest empty patch | 1,438 m2 | **5.5 m2** (hall forecourt, the kept entrance axis) | <= 80 m2 |

Open ground fell from 26,505 to 24,677 m2 (new buildings). The audit counts lots as open ground: car parks, plazas and plots count
as dressed only through their props / plants / walls.

### Checks

```
validate_layout.py                                   VALIDATION OK
Tools/world/layout/check_walkable.py                 PASS  (0 failing stations; 18 WAIVE stations, all v5: narrow 1.0-1.5 m
                                                     pavements pinched by utility poles / signal posts / the mound guardrail)
Tools/world/upgrade/check_clearance.py               0 car hits; 0 hits against v5 buildings / walls / poles; 18 hits remain,
                                                     all against b_u2_* buildings in a Bldg_* FBX the buildings owner built
                                                     from an EARLIER v6 iteration (those buildings have moved since): every
                                                     one of those props is > 0.3 m clear of the current b_u2_* footprint.
                                                     Re-run after the lead's ordered rebuild (layout -> buildings -> ...).
```

New `Tools/world/layout/check_walkable.py` (raster 0.1 m, ~2 s): walk_route / walk_route_2 need a free run >= 1.2 m within 0.8 m of
the route line every 0.25 m; every core pavement needs a free run >= 1.2 m (its full width when narrower) every 0.5 m; narrow
pavements (< 2 m) may be pinched by kerb-line street furniture (poles, signal / sign posts, mirrors, guardrails, lamp posts) to
0.6 m (0.3 m within 11 m of a signalled junction) = WAIVE; stations within 10 m of a closed-road boundary are skipped; nothing
blocking within 2 m of a spawn (a wall / guardrail running past a pavement spawn to 0.75 m). Obstacles: buildings (canopy by its
posts), walls, kit props (not lock plates, wheel stops, address plates), plants that block walking (`kit_sizes.VEG_BLOCK`; not
weeds, grass, tall weeds, vines, nor the mound's trees above the retaining wall), utility poles, pole-less lamp posts.

Shared size table: new `Tools/world/layout/kit_sizes.py` (`KIT_SIZE` from the PLAN kit table + existing kits; `kit_size()` prefers
the exported `Prop_Colliders.json` box; `VEG_BLOCK` / `VEG_STRIP` plant footprints). `check_clearance.py` (edited): a kit without an
exported collider gets a box from `KIT_SIZE` (so new kits are box-checked before their FBX exists); `Prop_WheelStop` skipped like
lock plates; tall weeds / vines skipped like weeds; **bug fix**: `CAR_KITS` was `("Prop_KeiCar", "Prop_Minivan", "Prop_Car")`,
which made `Prop_Carport` a car and crashed the body measurement; now `"Prop_Car_"`.

Clearance skip list: `Tools/world/layout/u2_skip.json` (17 entries, kit + position) lists u2 props that check_clearance found in a
v5 building / wall / pole or straddling a kerb (cars in new lots over existing ground edges); `fill_u2.py` does not place them.
Refresh after a rebuild: `check_clearance.py --json X.json` then `python fill_u2.py --skip-from X.json` (hits on b_u2_* are not
added: rebuild the buildings first), then `build_layout.py` again.

### Kinds / kits used outside the PLAN list

None new. Used existing kinds / kits: `hedge` (plot dividers, 10 % share), wall kind `chainlink` (mesh fence dividers, 12 %),
`Prop_BicycleRack`, `Prop_Planter`, `Prop_InfoBoard`, `Prop_ParkingSignWhite` (月極駐車場 text), `Prop_KeiCar` / `Prop_Minivan`,
`potted`, `shrub`, `broadleaf`, `pine_niwaki`, `weeds`. New lot uses `yard` / `parking_pad` (PLAN) with a `paving` field
(`concrete` / `gravel`); lots of use `yard` with `access_for` are the private passages. Building type `J` (PLAN). Wall kind
`bamboo_fence` is in the mix at 3 % but drew none this round.

### Notes for the other owners and the lead

- Buildings: 58 back-land buildings (`u2: "backland"`, `zone: core`, `yard_depth` set, no `frontage`); their backs and sides are now
  seen. Type J needs the new builder. A few back houses have `front.parking_pad: true` with no car (the pad is just concrete).
- Streets: new lot uses `yard` (gravel / concrete per `paving`) and `parking_pad` need ground; `aluminium_fence`, `chainlink`,
  `block`, `block_fence` dividers (`plot_divider: true`, 0.8-1.6 m). Texts on props: `text` fields 消火栓, 消火器, 売地 / 管理地,
  公衆電話, 喫煙所, 本町二丁目 バス停, 月極駐車場.
- Nature: `crop_row` carries `length` (3 m) and `crop`; `street_tree` carries `species` and `grate`; `vine_wall` carries `on_wall`
  and stands 0.12 m off the wall face, facing out; `hedge` divider plants every 1.2 m.
- Budget: about 1,900 new instances (539 props, 1,363 plants, most small); weeds 567 are cards. The lead should count instance tris
  with the final kit FBX.
- Known gaps (round 2): the back land is J-heavy (44 J vs 14 houses; RESEARCH asks 40-55 % houses): A / B houses need a passage
  and most second-row spaces have no 1.8 m way through the tightly packed frontage rows; only 2 monthly car parks and 1 carport;
  shop fronts are thin (7 nobori, 1 A-board, 2 crates) because only the facade ends are free of doors / shutters; no utility box
  fitted; the clearance check against the new b_u2_* buildings waits for the buildings rebuild.

## Round 2 (2026-12-09, after REVIEW_U2_1.md)

Code: `Tools/world/layout/fill_u2.py` only (build_layout.py unchanged; layout `meta.version` stays 6). Every v5 id is kept; the
round-1 u2 items are regenerated (their ids differ). Rebuild: `/home/user/bpyvenv/bin/python Tools/world/layout/build_layout.py`.
`u2_skip.json` is no longer read (the file is left in place, unused).

### Per review item

| Item | What changed |
|---|---|
| MUST 1 clearance | New exact test `Ctx.exact_ok()` for **every** prop except wheel stops / lock plates: kit box (collider box, shifted by its centre offset like `check_clearance.ColBox`, e.g. the carport post line) + 0.05 m against every wall centre line (0.2 m; v5 block walls >= 1.2 m 0.45 m; new block dividers >= 1.2 m 0.8 m: their buttress piers / footing reach ~0.75 m), every building footprint (+0.8 m: back doors, steps, AC units, water heaters, buildings_U2.md; front items +0.45 m, bicycles / scooters / bins at fronts +0.6 m), the walls of walled front yards (built into the building chunks), and every pole, lamp, tree trunk and thin post (mirrors, signs, signals). Sheds / barrels / laundry stands / carports get 0.35-0.7 m more against walls (roof lips, taps). On a hit the prop is nudged up to 0.6 m (8 directions, 0.1 m steps, facing kept), else dropped. Plot dividers are placed **before** the yard props (`place_house`, `place_lot`, tile plots); divider runs keep 0.25 m (block >= 1.2 m: 0.75 m) from existing props and 0.35 m from poles / lamps / trunks / posts. New buildings keep 0.6 m from every prop box, pole, lamp and trunk (`Ctx.bldg_clear`; the mirror inside `b_u2_j_038` is gone). The v5 bicycle shelter moved in round 1 is re-marked at its new place. |
| MUST 2 ground in no lot | New pass 6 `pass_tile` (replaces the remainder pass): the audit's "unlotted" mask on the 0.5 m raster is split into grid-aligned rectangles (largest first, 3 passes, last ones reach 0.15 m over the slivers), each shrunk off buildings / roads / pavements / other lots and made a lot: strips < 2.2 m = `yard` side gap (gravel, `side_gap: true`), else garden 30 %, vegetable plot (>= 30 m2) 27 %, 月極 car park (>= 70 m2) 18 %, gravel yard; dividers on the back and one side of each plot (none on side gaps). Every second-row house gets its front yard as a lot (garden or gravel yard). |
| MUST 3 too many J | `MIX_U2` holds houses only (A 58, B 24, C 8, E 5, F 5); a J is tried only next to a shop / office / workshop and while J <= 22 %. Houses may use shared-yard access (`access: "shared_yard"`, 23) when no flag-lot passage (12) is found. **35 back-land buildings: 19 A, 3 B, 4 C, 1 F = 27 houses (77 %), 8 J (23 %)** (round 1: 58 = 14 houses, 44 J). J roofs gable 5 / shed 3 (flat in the mix), walls mostly siding / panel / mortar; galvalume_dark capped (buildings SHOULD 2): **4 of 35 (11 %)**, was 12. |
| MUST 4 sprinkle | Pass 6 "remainder" deleted: no loose beds, planters, benches, barrels or weeds at the farthest spots; nothing inside coin parkings outside the bay logic. |
| MUST 5 plaza P8 | Rewritten: trees with grates in three edge rows (west, north, east), one bench between each tree pair, in line, facing the open middle; continuous flower-bed runs (1 m pitch) along both road-side low walls; a closed ring of 20 bed segments round the willow (`ring: "willow"`); steel bollard line on the west (hall) edge, the canopy mouth keeps the v5 stone bollards (round-1 steel ones there removed); the pole clock at the canopy mouth by the pavement is the eye-catcher (no monument kit exists); phone booth and smoking stand in the corners; info board beside the canopy; two bicycle racks (2-4 bikes) behind the west road-side bed nearest the pavement; three planter pairs at the NW / NE corners and the east row; bus stop at the kerb. Round-1 loose planters in the middle removed. A designed island (tree + two benches east of the canopy) is coded but blocked by the walk-route-2 corridor, so that middle stays open (the 93 m2 patch below). |
| MUST 6 shop fronts | New `shop_front()`. Open shops (glass fronts, D shop houses): 2-4 nobori 1.2-1.5 m apart at the kerb (Pref Rd 2's 4 m pavement: 0.32 m from the kerb, 3 m+ path kept; no pavement: at the road edge), an A-board beside the row (70 %), at both facade ends a rack or crates, a pot cluster and a bicycle (in the strip, or at the back edge of a 4 m pavement). The glass door's bay is drawn by buildings.py's rng, so the middle of a glass front stays free. Shuttered shops and offices: 1-2 items at the ends (pots, crates, a flag). World: nobori 7 -> 34, A-boards 1 -> 4, crates 2 -> 17, racks 0 -> 13. |
| SHOULD 1 junk | Barrels 76 -> 37, tyres 27 -> 3, pallets 20 -> 6, tarps 13 -> 2: at most one heap per yard (30 %), half the workshops, one per empty lot; barrels in vegetable plots (1-2), 3 % at house fronts. |
| SHOULD 3 house fronts | Structured per house (RESEARCH 10 shares) instead of a uniform pick: green curtain 14 % (tried first), pot cluster 80 %, mailbox 70 %, bicycle 50 %, gate light 55 % on walled fronts, scooter 24 %, hose reel 30 %, garden mix, flower bed, bin 20 % (0 on Route 122), barrel 3 %; J fronts get a pot beside the shutter. World: pot clusters 41 -> 103, mailboxes 27 -> 54, gate lights 9 -> 21, hose reels 17 -> 26, green curtains 5 -> 6. The 0.45-0.6 m building margins (MUST 1) cost front items: scooters 5 -> 1, bicycles 66 -> 69 only. |
| SHOULD 4 coin occupancy | Every coin parking 40-70 % and at least 2 cars: origin 2/4, r122s_11 3/5, r122s_13 2/4, p2nw_05 2/4. 月極 lots 70-90 %. |
| SHOULD 5 bay lines | Layout side: coin-parking outlines now start at the back edge (the one the lock plates are 2.6 m from; `u2_outline_rotated: 2`), so `streets_world.build_lots` paints the row where plates, wheel stops and cars are; new fields `bay_edge: 0`, `bay_pitch: 2.6`, `bay_centres` (m along edge 0). Back-land 月極 lots also start at the wheel-stop edge. **For streets**: paint one bay at each `bay_centres` +- pitch / 2 instead of spreading `bays` evenly (the even spread is up to 0.25 m off the plates), lines from 0.4 m to the wheel stop + 0.7 m. |
| SHOULD 6 backdrop | A 1.8 m board fence (`backdrop_screen: true`, 7 runs) along the core boundary north of Pref Rd 2 wherever nothing else stands. Packing backdrop houses tighter would be the buildings owner's / lead's. |
| SHOULD 7 rope fence | Empty lots: the rope runs along the street side (lot_r122n_01: 2 sections + sign 0.7 m inside; a third section did not clear), one forgotten object per lot. |

### Audit (`Tools/world/fill/audit_empty.py --tag _r2`; `Captures/world/fill/empty_heatmap_r2.png`, `empty_report_r2.json`)

| Metric | Round 1 (lead's new audit) | Round 2 | Target |
|---|---|---|---|
| Empty open ground (> 4 m from dressing >= 0.4 m) | 0.5 % | **1.5 %** (371 of 25,020 m2) | <= 5 % |
| p90 distance to dressing | | **2.24 m** (mean 0.89) | <= 4 m |
| Bare building fronts | 0 / 180 | **1 / 161** (b_origin_garage) | <= 5 % |
| Largest empty patch | | **93 m2** = open middle of plaza P8 east of the canopy (walk route 2 axis; PLAN allows an open plaza middle); next 57.5 m2 | <= 80 m2 |
| Ground in no lot | 21.1 % (5,197 m2) | **4.9 %** (1,228 m2) | <= 5 % |

### Checks (on this layout, after the ordered rebuild buildings.py -> streets_build.py -> nature_build.py)

```
validate_layout.py           VALIDATION OK
check_walkable.py            PASS (0 failing; the same 18 WAIVE v5 narrow-pavement stations)
check_clearance.py           PASS: 91 cars 0 hits; 671 props + 36 lamps 0 hits
draw_map.py                  Captures/world/map_topdown.png, map_world.png (by build_layout.py)
```

### Counts and budget (round 1 -> round 2)

Props 867 -> 860, plants 1,617 -> 1,776, u2 walls 327 -> 381 (block 153, aluminium 107, chainlink 52, block_fence 44, bamboo 18,
board 7), u2 lots 143 -> 1,060 (928 yard of which 821 narrow side gaps, 99 garden, 19 vegetable plots, 12 parking pads, 2 月極).
Removed: barrels -39, tyres -24, pallets -14, tarps -11, planters -29, loose pots -105, sheds -11, bins -12, J -36.
Added: houses +13, mailboxes +27, gate lights +12, pot clusters +62, flower beds +82, garden mixes +27, nobori +27, crates +15,
racks +13, crop rows +17, sunflowers +17, cars +6 (kei -1, minivan +7).

Triangle change at LOD0 (kit tris x instance change; bicycle assumed 2 k, car 15 k, A house 6 k, J 0.85 k): props **+28 k** (cars
+90 k; without cars -62 k: the junk / planter cuts pay for the fronts and shops), plants +48 k, buildings +40 k (+13 houses,
-36 J): **about +0.12 M, world about 4.08 M** (limit 4.5 M). Ground: the 821 side-gap lots are thin 4-vertex strips in
Nature_Ground (a few tris each). If the budget must stay flat, the lever is the 月極 / pad car share.

### Notes for the other owners

- Nature: lots with `side_gap: true` (821 narrow gravel strips < 2.2 m) should get the yard ground only, no stepping stones and no
  concrete pad (`nature_ground.build_ground`, use `yard`). The willow ring is 20 `flower_bed` segments (`ring: "willow"`), 3 m radius,
  facing outwards.
- Streets: bay lines (SHOULD 5 above). Lot use `yard` falls back to `IW_Lot_Dirt` in `build_lots` under nature's yard ground.
  Board fence 1.8 m with `backdrop_screen: true`.
- Buildings: 35 back-land buildings (`u2: "backland"`), `access` `passage` or `shared_yard`.
- Known gaps: scooters (1) and gate lights (21) fell with the larger building margins; plaza island blocked by walk route 2;
  hydrant signs 13 -> 7 (now 0.35 m off the kerb line).

## Round 3 (2026-12-10, polish after REVIEW_U2_2.md)

Code: `Tools/world/layout/fill_u2.py` (new pass 7 `pass_r3`, run last), `check_walkable.py` (new `drive` check),
`kit_sizes.py` (`crape_myrtle` blocks walking with its 0.6 m grate, like `street_tree`). build_layout.py unchanged, layout
`meta.version` stays 6. **Append-only:** passes 1-6 and their rng draws are untouched, so every round-2 id keeps its item and its
position (0 moved). New items continue the counters (111 new ids). The only ids that go are the 29 items of the 9 car lots that
had no way in (cars, carports, wheel stops, 月極 signs; list below): the fix asks for them to go.

### Per review item

| Item | What changed |
|---|---|
| SHOULD 1 car lots with no drive | New check `check_walkable.py` `drive`: every lot holding a parked car must reach a road carriageway with a strip >= 2.5 m (RESEARCH_U2 4): a 1.25 m distance transform of buildings, walls, poles, lamp posts, blocking plants and props (not cars, carports, wheel stops, lock plates, nor props inside the lot itself), connected from inside the lot to a carriageway; pavements / kerbs are crossable. Round 2 had **9** failing lots, not 3: `lot_u2_002` (4 cars), `lot_u2_035` (4 cars) 月極; pads `lot_u2_054`, `067`, `092`, `112`, `116`, `157`, `159`. `pass_r3` runs the same check on the layout in memory and changes the use: the two 月極 lots (>= 30 m2) become vegetable plots (crop rows, sunflowers, shed, barrels), the 7 pads become back gardens (garden mix, shrub, flower beds, pot cluster; their shed / scooter stay). Cars -15 (kei -7, minivan -8), carports -2, wheel stops -10, 月極 signs -2. Cutting drives through the neighbours' plots was not done: every one of the 9 is walled in by buildings and other plots. Lot field `r3_was` keeps the old use. **check_walkable: 35 car lots, all PASS.** |
| SHOULD 2 plaza spawn | The island moved inside the walk-route-2 loop, between the canopy keep (u <= 132.8) and the route, at F2(136.6, 21.8): 3.7 m off the route segment (137, 27.3)-(142, 21), 4.4 m off (142, 21)-(134, 14), so the 3 m corridor stays clear. It lies dead ahead of spawn `plaza` (9.7 m, on the 292 heading). Content: a crape myrtle with grate (`island: true`), two benches back to back (1.3 m off the trunk), a planter at each end. Largest plaza patch 93 -> **26 m2** (P8 empty 6.3 %); the largest patch in the world is now 57.5 m2 at (345, 1.3), the round-2 runner-up. |
| SHOULD 3 house fronts | **Partly done (hydrant signs and scooters yes, Route 122 bicycles no).** New `r3_fronts` with slim-item clearances (RESEARCH_U2 10). Finding 1: on Route 122 the pad and the two door candidates take the whole front of most houses, so the parallel-to-wall spots are blocked by the door / pad zones, not by the margins. Finding 2: the realistic spot, on the pad beside the car (0.3 m from its envelope, nose to the wall), was tried (+22 bicycles, +8 scooters) and failed `check_clearance` on 25 fronts: buildings.py's front-yard / pad mesh (edging, piers; "box bldg" 0.14-0.29 m) stands beside the car. A skip list by front did not converge (the next fronts hit too), so the pad spots are **not used**; parallel-to-wall items keep a 0.7 m building margin. What stays: a pot cluster at a gate (+1), **scooters 1 -> 5** (+4) (1-2 at the end of each apartment bicycle shelter, RESEARCH_U2 7, default 0.8 m margins), **hydrant signs 7 -> 9** (`r3_hydrants`: 1 per 100-150 m, none within 70 m of another sign, 12 m of a junction or 3 m of a spawn; pole 0.5 m behind the kerb line, or 0.3 m in from the back of the pavement; rail_road and lane_b had none; 9 on about 1.23 km of core street is 1 per 137 m, RESEARCH_U2 5). `u2_r3_skip.json` (front ids `r3_fronts` skips) is in place and empty; `r3_fronts` draws from one rng per building, so listing a front never reshuffles the others. **Open (buildings + layout):** where does the pad mesh reach beside the car? With a free 0.8 m strip beside the pad, re-enable the pad spots (the code is in this round's history: `beside_car`, removed) and Route 122 gets its bicycles. |
| SHOULD 4 crape myrtle | 6 `crape_myrtle` (piece `Tree_StreetTree_C`): the plaza island tree, the middle tree of the P8 east row (kind changed in place, id `v_street_tree_*` kept, `r3_note`), and 4 in deep walled front gardens of A houses without a pad car (0.9 m inside the wall, height 3.8-4.4). |
| NICE 1 origin garage | Not done: the garage front is 0.3 m from the carriageway (no pavement on that side of Route 122), nothing fits. It stays the one bare front (1 / 161). |
| NICE 2 stepping stones in work yards | `stones: false` on 13 gravel yards (not side gaps, not passages) within 1.5 m of a J workshop or a parking pad. **For nature:** read `lot.stones` in `nature_ground.build_ground` (concrete pad only when false). |
| NICE 3 lot overlaps | Not done (time). |

### Audit (`audit_empty.py --tag _r3`; `Captures/world/fill/empty_heatmap_r3.png`, `empty_report_r3.json`)

| Metric | Round 2 | Round 3 | Target |
|---|---|---|---|
| Empty open ground | 1.5 % | **1.2 %** (297 of 25,020 m2) | <= 5 % |
| p90 distance to dressing | 2.24 m | **2.12 m** (mean 0.87) | <= 4 m |
| Bare building fronts | 1 / 161 | **1 / 161** (b_origin_garage) | <= 5 % |
| Largest empty patch | 93 m2 (plaza middle) | **57.5 m2** (345, 1.3); plaza middle 26 m2 | <= 80 m2 |
| Ground in no lot | 4.9 % | **4.9 %** (1,228 m2, unchanged) | <= 5 % |

### Counts and budget (round 2 -> round 3)

Props 860 -> 847, plants 1,776 -> 1,843, lots 1,082 (uses: garden +7, vegetable plot +2, car_park -2, parking_pad -7).
Ids: 29 gone (the converted lots' cars, carports, wheel stops, 月極 signs), new ids appended, 0 moved.
Props: scooters +4, hydrant signs +2, benches +2, planters +2, sheds / barrels / laundry stand +6 (new plot
contents); cars -15, carports -2, wheel stops -10, 月極 signs -2. Plants: crape myrtle +6 (one a swap), crop rows +30,
sunflowers +3, garden mix +7, flower beds +14, pot clusters (gardens / gate) +8, shrub +1.
LOD0 tris: cars -225 k; scooters ~+8 k, crape myrtles +28 k (5.5 k each, 5 new), crops / beds / pots ~+15 k,
small props ~+10 k: **about -165 k, world about 4.03 M** (limit 4.5 M). Room for cars elsewhere if a lot gets a real drive.

### Checks (final layout, after the ordered rebuild buildings.py -> streets_build.py -> nature_build.py)

```
validate_layout.py           VALIDATION OK
check_walkable.py            PASS (0 failing; the same 18 WAIVE v5 narrow-pavement stations; drive: 35 car lots, all reachable)
check_clearance.py           PASS: 76 cars 0 hits; 683 props + 36 lamps 0 hits
buildings_zfight.py          3 visible flicker pairs (Bldg_BackLanes, unchanged from round 2; limit 3)
draw_map.py                  Captures/world/map_topdown.png, map_world.png (by build_layout.py)
audit_empty.py --tag _r3     Captures/world/fill/empty_heatmap_r3.png, Tools/world/fill/empty_report_r3.json
```

### Notes for the other owners

- Nature: `crape_myrtle` items (6); lot field `stones: false` (13 yards); new crop rows / gardens in the converted lots.
- Streets: 2 fewer 月極 lots (no bay lines there now), 7 fewer carport pads; new scooters carry `at: "bicycle_shelter"`.
- Buildings: where does the front-yard pad mesh (edging, piers) reach beside the car? A free 0.8 m strip beside a pad would let a
  bicycle / scooter stand there (RESEARCH_U2 10), the main lever for the Route 122 fronts.
- Lead: `check_walkable.py` now also fails a car lot with no 2.5 m drive (`--drive`).
