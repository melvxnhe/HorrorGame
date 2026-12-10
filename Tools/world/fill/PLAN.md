# Fill pass U2 (2026-12-09): no empty spaces

Asked by the human (Melvin, 2026-12-09, after U1): "One thing missing though is filling every space that's sort of empty".
Same way of working as U1 (`Tools/world/upgrade/PLAN.md`): research, plan, create, review in a loop until the reviewer passes it.

## Baseline (audit_empty.py on layout v5, before U2)

`/home/user/bpyvenv/bin/python Tools/world/fill/audit_empty.py --tag _before` -> `Captures/world/fill/empty_heatmap_before.png`,
`Tools/world/fill/empty_report_before.json`.

- Open ground the player can see (inside the core, not road, not building, within 30 m of a road or walk route): 26,505 m2.
- **Empty** (more than 4 m from any prop, plant, wall, pole, lamp or building edge): **6,372 m2 = 24.0 %**. Mean distance to dressing 2.82 m, p90 7.07 m.
- **Bare building fronts** (10 m of street front with no prop or plant within 3 m): **26 of 130 = 20 %**.
- Largest empty patches (centre x, z; m2): 1 back land between R122 north houses and the mound lane (42, 38; 1438) - 2 back land between
  lane_a and lane_b south of R122 (142, -66; 1050) - 3 hall forecourt + plaza P8/P9 (317, -7; 993) - 4 back land south-west, west of the
  P3 car park (-18, -57; 804) - 5 around the P3 car park and store (42, -65; 511) - 6 back yards north of pref2 (262, 10; 374) -
  7 plaza east of P8 (361, 16; 299). Lots: plaza P8 40 % empty, hall forecourt 75 %, P3 car park 15 %, vegetable plots up to 24 %.
- In the game (day spawns at 1080p): the plaza is a bare paved field; long stretches of pavement and kerb with nothing on them; house
  fronts with a wall and nothing else; open ground behind houses.

## Targets (the reviewer checks these; numbers from audit_empty.py on the new layout)

| Metric | Before | Target |
|---|---|---|
| Empty open ground (> 4 m from dressing) | 24.0 % | <= 5 % |
| p90 distance to dressing | 7.07 m | <= 4.0 m |
| Bare building fronts | 20 % | <= 5 % |
| Largest single empty patch | 1438 m2 | <= 80 m2 (a parking aisle or the middle of the plaza may stay open, dressed at its edges) |
| Ground in no lot (added after review 1; not pavement, not within 2 m of a building, not the mound) | 39.1 % | <= 5 % |

Audit change after review 1 (lead SHOULD 1): flat items (weeds, grass patches, flower beds, wheel stops, lock plates) no longer count
as dressing for the 4 m rule; with that, the baseline empty share is 27.5 % (was 24.0 %), round 1 reached 0.5 %. "Ground in no lot":
round 1 reached 21.1 % (5,197 m2), the ochre areas of `Captures/world/fill/empty_heatmap_r1.png`.

Plus, judged on renders: from every spawn and along both walk routes no view reads as "unfinished"; it reads like a lived-in Japanese
town in mid-August (RESEARCH_U2.md). Real Iwatsuki back land is not open ground: it is houses, sheds, carports, gardens, vegetable
patches and small car parks packed together. Fill it that way, not with scattered props on a bare field.

Things that must keep working:
- **The player must still walk freely**: walk routes and every pavement keep a clear path at least 1.2 m wide; no prop on a road
  carriageway except parked cars where U1 put them; entrances and junction corners stay clear. `check_clearance.py` must PASS
  (props clear of walls, buildings, plants, kerbs) and a new `check_walkable.py` (layout owner) must PASS.
- **Brightness**: the walk means are tuned (evening 23.5 +- 0.5, night 12.5 +- 0.5) and two walks are already a little dark after U1
  (evening walk 22.51, night walk2 11.80). Clutter must not make it darker: give new props mid-to-light albedo (sRGB mean 0.35-0.6,
  never near-black), and use the fill to add light where it is real: entrance lamps (門灯) and porch lights with `night_only_emission`,
  lit shop fronts, lit vending machines, lit windows on new infill houses. No new realtime or Mixed lights (max 4 overlapping, §10.3).
- **Budgets**: new small props <= 3 k tris at LOD0 with a LOD1 (<= 30 %) when over 1 k; vegetation cards as in U1; world chunk
  FBX <= 300 k; whole world under ~4.5 M tris (U1-1). Count instances: the player PC is a normal Windows PC.
- Story-neutral, signs Japanese, no real brands/logos/plates/house numbers/表札 (WORLD.md W§5a). Mid-August: summer things
  (sudare bamboo blinds, green curtains of morning glory/goya, sunflowers, fans of shop flags), no snow, no autumn leaves.
- Every layout id that exists keeps working. Every kit or kind used by the layout has an FBX (or kind_to_kit entry) the Unity
  builder finds by name.

## Owners and what each makes (round 1)

Kit names are fixed here so the layout owner can place them while the kit owners build them. Size = footprint w x d x h in metres;
origin at the footprint centre on the ground, front facing Blender -Y (WORLD.md). Variants = separate FBX with a suffix (`_B`, `_C`)
or one FBX that the layout scales (say which in the report).

### streets (props; `Tools/world/blender/streets_kit.py` + a new `streets_fill.py` if cleaner; writes `Assets/Iwatsuki/Art/Kit/Prop_*`)

| Kit | What | Size |
|---|---|---|
| Prop_Shed, Prop_Shed_B | steel garden storage shed (sliding doors, ribbed panels), beige / grey-green | 1.6x0.9x1.9 ; 2.2x1.3x2.1 |
| Prop_Carport | aluminium carport, 2 posts one side, polycarbonate roof (transparent, light tint) | 2.7x5.0x2.3 |
| Prop_LaundryPole | monohoshi stand: two bases + two poles; variant _B with a few towels/shirts hanging | 2.4x0.5x1.7 |
| Prop_TrashBin, Prop_TrashBin_B | household lidded bins 45 L / 70 L (blue, green, grey) | 0.45x0.4x0.65 ; 0.55x0.5x0.85 |
| Prop_RecycleCage | folding steel-mesh garbage station box with lid (green) | 1.5x0.8x1.0 |
| Prop_Scooter | 50 cc scooter on its side stand (white / red / black-grey) | 0.65x1.7x1.1 |
| Prop_Mailbox | stand or wall mailbox on a post, no name | 0.35x0.2x1.2 |
| Prop_HoseReel | garden hose reel, green/yellow | 0.5x0.3x0.5 |
| Prop_Crates | stack of plastic bottle crates (yellow/red), 2-4 high | 0.45x0.35x1.0 |
| Prop_TireStack | 4-5 old tyres stacked | 0.65x0.65x0.8 |
| Prop_Pallets | wooden pallet stack | 1.1x1.1x0.6 |
| Prop_BlueSheet | heap covered with a blue tarp, tied | 1.8x1.2x0.8 |
| Prop_UtilityBox | grey-green pad-mounted ground transformer / telecom box on the pavement | 1.0x0.5x1.3 |
| Prop_HydrantSign | red 消火栓 sign on a pole (generic text) | 0.4x0.1x2.6 |
| Prop_FireExtBox | red box with 消火器 text on a stand | 0.3x0.25x1.0 |
| Prop_Bench, Prop_Bench_B | plaza bench: timber slats on steel legs; _B concrete block bench | 1.8x0.6x0.8 ; 1.8x0.5x0.45 |
| Prop_SteelBollard | steel plaza bollard, grey | 0.12x0.12x0.85 |
| Prop_BusStop | pole sign with timetable box + roof-less bench; sign text 本町二丁目 / バス停 (no operator name) | 2.0x0.6x2.4 |
| Prop_PhoneBooth | grey-glass public phone booth, text 公衆電話 only | 0.9x0.9x2.2 |
| Prop_SmokingStand | ash-tray stand + small 喫煙所 sign | 0.4x0.4x1.0 |
| Prop_PoleClock | plaza clock on a pole | 0.6x0.3x3.5 |
| Prop_Nobori, Prop_Nobori_B | shop flag on a pole with base; generic text (営業中 / 氷 / 冷やし中華 / 大売出し) | 0.45x0.4x2.6 |
| Prop_ABoard | shop A-frame stand sign, generic Japanese text | 0.5x0.4x0.9 |
| Prop_ShopRack | outside goods rack (boxes of produce / plants / goods) | 1.2x0.5x1.1 |
| Prop_WheelStop | concrete wheel stop for parking bays | 1.6x0.15x0.12 |
| Prop_SaleSign | 売地 / 管理地 board on two posts (no phone number) | 1.2x0.1x1.6 |
| Prop_RopeFence | rope fence: short posts + yellow-black rope, 3 m section | 3.0x0.1x0.7 |
| Prop_EntranceLight | 門灯 gate light on a short post / gate pillar; warm emissive, `night_only_emission` | 0.2x0.2x1.3 |
| Prop_WaterBarrel | rain / water barrel (blue or green) | 0.6x0.6x0.9 |

Optional if time: Prop_Tricycle (kids' toy), Prop_UmbrellaStand, Prop_DrinkFountain, Prop_BicycleRack_Plaza (many-bay rack).
Walls: add wall kinds the layout can use for plot dividers if missing: `aluminium_fence` (vertical bar, 1.2 m), `hedge_fence` is nature's,
`bamboo_fence` (takegaki, 1.5 m).

### nature (`Tools/world/blender/nature*.py`; writes `Tree_*`, `nature_baked_ids.json` kind_to_kit)

| Kind | Kit | What |
|---|---|---|
| flower_bed | Tree_FlowerBed | low summer flowers (marigold, petunia, salvia) in a bed or along a fence, 1 m segment |
| green_curtain | Tree_GreenCurtain | morning glory / goya on a net in front of a window or veranda, 1.8 m wide x 2.2 m |
| crop_row | Tree_CropRow | vegetable rows: eggplant, tomato and cucumber on bamboo poles, 3 m row; variant with taro leaves |
| sunflower | Tree_Sunflower | a clump of 3-5 sunflowers, 1.6-2.0 m |
| tall_weeds | Tree_TallWeeds | summer weeds of empty lots, 0.6-1.1 m, patch about 2 m |
| street_tree | Tree_StreetTree | plaza / pavement tree (zelkova or dogwood) with a tree grate at its base |
| vine_wall | Tree_VineWall | ivy / creeper on a wall or fence, 2 m wide card patch |
| garden_mix | Tree_GardenMix | small front-garden mix: shrub + flowers + stones, 1.5 m |
| potted_cluster | Tree_PottedCluster | 4-8 pots and styrofoam planter boxes together (very common at house fronts) |

Also: ground variety where the fill makes yards: gravel and concrete-pad patches (ground decals, `_decal`), and the vegetable-plot soil.

### buildings (`Tools/world/blender/buildings*.py`)

- Infill: the layout adds `buildings` items in the back land (catalogue types A-H, plus anything small the catalogue lacks:
  `shed_house` / small warehouse / one-storey workshop). Make sure every catalogue type looks finished from all sides (backs and
  sides are now visible: windows, AC units, pipes, meters on the back wall).
- Facade fill, baked into the building chunks: sudare bamboo blinds and curtains/blinds behind glass (variety per window), potted plants
  and laundry poles on balconies (a few with laundry), AC outdoor units on balconies, satellite dishes on some roofs, house entrance
  lamps with `night_only_emission` (warm, small), solar water heaters on some old roofs.

### layout (`Tools/world/layout/`; version 6)

- Back land: fill the empty patches with plots like the real town: infill houses / apartments / sheds / carports, block or aluminium
  plot dividers, small car parks, vegetable patches and gardens. Keep the existing buildings and ids.
- Every house front: 2-5 dressing items per 10 m by type (house: potted cluster, bicycle or scooter, bin, mailbox, hose reel, entrance
  light, garden mix, green curtain; shop: nobori, A-board, shop rack, crates, vending machine where fitting; apartment: bike shelter,
  recycle cage, mailbox bank, scooter). Seeded variety; nothing in front of doors or shutters.
- Plaza P8 / hall forecourt / plaza east: benches, street trees, flower beds, bollards, pole clock, bus stop, phone booth, smoking stand,
  planters, many-bay bicycle parking, info board; keep a clear walking area through the middle and the canopy path.
- Pavements and roadside: utility boxes, hydrant signs, fire extinguisher boxes, garbage stations at the real spacing (RESEARCH_U2),
  extra weeds at wall bases.
- Lots: coin parkings get wheel stops and a few more cars; vegetable plots get crop rows, a shed, water barrels; empty lots get tall weeds,
  a sale sign and rope fence, a tarp pile.
- New `Tools/world/layout/check_walkable.py`: walk routes and pavements keep a 1.2 m clear path; spawns clear. Must PASS.
- `Tools/world/upgrade/check_clearance.py` must still PASS (extend its kit size table for the new kits).
- Re-run `audit_empty.py` and iterate until the targets above are met.

### research (`Tools/world/fill/RESEARCH_U2.md`)

What fills real Japanese residential streets, back land, small plazas and station forecourts in a town like Iwatsuki in August:
item lists with real sizes and colours, typical counts per 10 m of house front, spacing of garbage stations, hydrant signs, utility
boxes, how back plots are divided (walls, fences, passages), what a vegetable plot or coin parking holds, and what the real plaza area
near the doll museum / P8 looks like (from public descriptions). Short and practical: a table the layout owner can turn into rules.

### review (`Tools/world/fill/REVIEW_U2_<round>.md`)

Independent reviewer: runs the audit and the checks, renders the fill hot spots (Blender preview cameras at eye height, 960x540) before
and after, and judges against the targets and RESEARCH_U2. Lists MUST / SHOULD / NICE items per owner.

## Loop

Round 1: research + all four creators in parallel. Then review 1. Round 2: fixes (and research gaps). Review 2. Round 3 if MUSTs remain.
Then the lead: rebuild order (layout -> buildings -> streets -> nature -> check_clearance + check_walkable + audit), Unity material
build, scene build, bakes, validator, look checks and walk means, captures, Windows build. DECISIONS rows U2-*.

## Status (2026-12-10, end of U2)

Done in three creation rounds and two reviews (round 1 FAIL, round 2 PASS WITH NOTES, round 3 fixed every SHOULD).
Audit (`audit_empty.py`, layout v6 against v5): empty ground 27.5 % -> 1.2 %, p90 distance to dressing 7.43 -> 2.12 m,
bare house fronts 20 % -> 1 of 161, ground in no lot 39.1 % -> 4.9 %, largest empty patch 57.5 m².
Checks: clearance PASS, walkable PASS, z-fight 3 pairs, Unity validator 0 FAIL 0 WARN on all three scenes.
Walk means after the U2-5 trims: evening 23.29 / 23.77, night 12.61 / 12.46 (all PASS); look_check 100 % on every set.
Open: the human's look sign-off (H19); the U1 preview.py LOD0+LOD1 overlap bug (preview only, not in the game).
