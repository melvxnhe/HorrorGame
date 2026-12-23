# R3: what still looks like a game asset, dead, empty, wrong or boring

Pictures judged: `g1` (round 1, full bake), `r0` (before), `r2/P*` (round 2, quick bakes: shapes and surfaces only). Paths below are relative to `/home/user/fr_work/graphics/`; code paths to the repository.
Short names: `st_curve` = `g1/town/Iwatsuki_Evening_evening_WalkingLit_st_curve_960x540.png`, "night" = the `Night_night` one (café inside: `WalkingDark`); `r2/P8/seat_eye E` = `r2/P8/after/Train_Interior_Evening_seat_eye.jpg` (E evening, N night).

- "Dark share" = share of 12-pixel blocks with a mean under 12 of 255, measured on the finished picture.
- Costs are **my estimates** unless a file is named. Texture memory: the town registries stand at 287.9 of 290 MB (P5), so nearly everything here has to come out of cells that exist. Work: S = up to 2 h, M = half a day, L = a day or more, bake not included.
- Bake: "town" / "rail" = needs that bake; "none" = shader, texture or code only.
- **[R2]** = round 2 touched it; look at it again after the bake before spending work on it.
- Nothing here asks to change the filter, the grain, the smear, the targets, or to add fog, vignette, grading or depth of field.

---

## The twenty, ordered by what a player would gain

### 1. Houses are black slabs with pasted-on lit windows
**Pictures**: `st_origin_fronts`, `spawn_origin` (a start view: the left 45 % is one black garage wall), `st_curve`, `gr_junipers`, `st_railroad` (right half); night `li_home`, `spawn_origin`; `r2/P3/after/near_door02_evening`, `near_slide10_evening`, `near_win6_evening`, `apt_mlse07_evening`; still so after P1: `r2/P1/st_curve_evening`, `st_curve_night_after`, `st_backdrop_row_night_after`.
**Wrong**: the window is 31 to 62 of 255, the wall one hand beside it 2 to 5. A lamp that lights a room but not its own window frame reads as a sticker. Dark share: `st_origin_fronts` 55 %, `st_curve` 55 %, `gr_junipers` 67 %; P1's `st_curve_night_after` 93 % (mean 6.2).
**Real place**: a lit window lights its reveal, sill, balcony rail, the drainpipe next to it and about a metre of wall. Every third house has a porch lamp or a sensor lamp over the garage. The wall is dim, but you can tell tiles from plaster.
**Smallest change**: (a) a soft light rim round lit windows within about 25 m of the two walks: 8 to 16 triangles each, vertex colour, one shared additive material, on the same switch as the window. P1 dropped window light because it gave at most 3 of 255 **on the ground**; the wall is the part that is missing. (b) six to eight more porch or garage lamps exactly at the views above.
**Cost**: 5 to 10k triangles in the whole town, 0 MB, one draw per facade batch; M; (a) none, (b) town. The walk mean has room (P1's quick bakes: 22.9 against 23.5).
**Owner**: (a) `Tools/world/blender/buildings.py`; round 1's `IwLightPool.shader` already does this for signals (a copy of the surface that brightens what is there, black stays black) and can be the pattern. (b) `Tools/world/layout/lights_r2.py`, `EveningDoors`.

### 2. The evening train window is a flat paper stage **[R2, not solved]**
**Pictures**: `g1` and `r2/P8` `seat_eye E`, `window_seat E`, `n_seat E`, `bench E`, `door_lcd E`.
**Wrong**: four round trees with stair-step edges and a pale rim fill the pane; behind them a flat lavender band with grey blobs, below a green stripe. No house, no lamp, no wire. The sky is lilac while the platform outside stands under a torn red one (`r2/P8/north_shops E`). The player sits and looks at this for the whole ride: nothing else in the game is looked at for so long.
**Real place**: ten metres from the track there are back yards: laundry poles, sheet-metal walls, lit kitchen windows, a car park with one lamp, a crossing flying past; over them the same dusk sky; poles that cut the picture in a rhythm.
**Smallest change**: repaint the evening set of the layers: sky band taken from the town's dusk panorama; near layer almost black against it; at most one tree per 30 m; houses with 1 in 5 windows lit, street lamps with a small pool, a level crossing; alpha edge filtered at double size. The night set shows it works: at night the glass mirrors the carriage and it is one of the best pictures.
**Cost**: 0 triangles, 0 MB (same sizes), M to L; none.
**Owner**: `Tools/world/station/scenery.py` (`sky` 689, `build_far` 750, `build_mid` 832, `build_near` 896, `tree` 405).

### 3. The lit phone box has no telephone worth looking at
**Pictures**: `r2/P10/after_booth_night`, `after_booth_evening`.
**Wrong**: a lone lit phone box at night is the best single motif this genre has, and inside hangs a pale green block with a bar on it: no keys, no display, no slot, no cradle. Everybody walks up to it.
**Real place**: a vivid green card telephone: grey handset on its hook at the left, armoured cord, 12 keys, a small grey display, card slot with a red lamp, stickers with emergency numbers; a shelf with a thick directory, notices on the glass, scratches, dead insects in the lamp cover, a dirty floor.
**Smallest change**: model the phone (400 to 600 triangles), shelf and directory (60), keypad / display / sticker cells of 256 px in a free cell of the streets atlas; frame inside darker than the light panel. Invented numbers and names only.
**Cost**: under 1k triangles, 0 MB, S to M; none (the light stays) or with the next town bake.
**Owner**: `Tools/world/blender/streets_fill.py` `phone_booth()` (about line 960; the phone is one bevelled box), placed by `Tools/world/layout/fill_u2.py:909`.

### 4. The closed café is a blank wall, and its upper floor is always one
**Pictures**: `r2/P7/in_street_night_closed_open` (left), `in_street` evening; `r2/P9/after/title_before_after` (the blank upper wall is now the largest light surface of the title picture).
**Wrong**: this is the place the game belongs to. At night the front is one pale plane 11.6 x 2.98 m: the slats are in the texture but cannot be seen from the pavement (row means differ by 0.7 at a level of 26). Above the sign: bare plaster with two windows, day and night.
**Real place**: nobody has an 11.6 m shutter: two or three curtains with posts between them, slats that catch the street lamp as thin lines, a dented bottom bar, a lock plate, a paper with the opening hours, a lit slit under the bar when somebody is inside. Upstairs: a gutter and a downpipe, an air-conditioner on a bracket with its hose, a cable bracket, rain stains under the sills, a curtain that is not the neighbour's.
**Smallest change**: shutter in three curtains with two posts, slats as geometry in the lower 2.2 m (about 28 rows x 2 faces x 3) or a much stronger normal map, notice and stain decals; upstairs downpipe, air-conditioner, bracket, two stains from kits that exist.
**Cost**: about 1.5k triangles, 0 MB, M; town for the facade, the shutter is a prop.
**Owner**: `Tools/world/cafe/cafe_kits.py` `shutter()` (492, used 601), `cafe_place.py:261`, `cafe_geo.py` (facade).

### 5. The railway road: 66 m of wall and an even longer fence with nothing on them
**Pictures**: `li_gap`, `li_lamp`, `st_mound_wall`, `spawn_mound` (a start view), `gr_rail_verge`; evening, all but the last also at night.
**Wrong**: five views show the same picture: grey wall, grey fence, empty road. Round 1 gave the wall dark streaks and grass at its foot, both good; but there is no object on the wall to walk towards. This is the longest quiet walk of the game and so the best place for unease; now it is only long.
**Real place**: panel joints every few metres, weep pipes with a white and rusty tongue under each, one patched section in another grey, ivy hanging over the coping, a number plate, a faded bill, a drain with a cover, a bent fence panel with a gap, a lost glove on a fence post.
**Smallest change**: joints and 12 to 16 weep pipes with streak decals, two ivy curtains from the leaf cards of the kit, one patch, one bill, one plate; on the fence one leaning panel and one with wire over the hole. Uneven spacing: things in three groups, bare wall between.
**Cost**: 2 to 3k triangles, 0 MB (nature and streets atlases), M; town.
**Owner**: `Tools/world/blender/nature_mound.py` `build_wall` (about 150 to 215), fence in the streets generator.

### 6. The big glass hall is lit and completely empty
**Pictures**: `gr_parked_cars` evening and night, `li_plaza`, `r2/P1/p1_canopy_evening_after`, `p1_plazawide_evening_after`, `p1_hall_night_after`.
**Wrong**: the brightest and largest thing at the plaza is a fake room without content: a flat back wall, the same brown door every 6 m, the same grey board every 6 m, a grid of lamps. It stands still behind the parked cars like a stage light.
**Real place**: rows of benches, a reception counter with a closed screen, round columns, two plants, a rack of leaflets, a glass case with a doll, a wet-floor sign; at night half the lamps off and the green exit light on.
**Smallest change**: in the shader's `IW_HALL` branch a middle layer at 1.5 to 2.5 m depth like the one `IW_SHOP` already has (`g = org + d * (1.5 / d.z)`): columns, benches, counter as dark cut-outs; door and board positions from a hash; a lamp mask for the night.
**Cost**: 0 triangles, a few instructions on one material, 0 to 1 MB, S to M; none (P1's spill light on the ground stays right).
**Owner**: `Assets/Iwatsuki/Shaders/IwWindow.shader` (`IW_HALL`, from line 175), material `CivicGlassLit`.

### 7. The station plaza is a dark, clean, empty floor **[R2: edges lit]**
**Pictures**: `spawn_plaza` (a start view), `gr_plaza_trees`, `gr_willow`, `li_plaza`; `r2/P2/gr_plaza_trees_evening_after`, `r2/P1/p1_plazawide_evening_after`.
**Wrong**: P1 lit the bicycle stands and the edges and says itself that the middle stays empty. The front half of `gr_plaza_trees` is one flat field of slabs without a leaf, a stain or an object. The willow is a black column with bars for branches (dark share 53 %).
**Real place**: gum spots and rain marks along the slab joints, leaves blown against the bench feet, a puddle by the drain, a forgotten umbrella, a low lamp in the willow's bed that lights it from below: the one tree people remember.
**Smallest change**: one low ground lamp under the willow; leaves and gum decals in three clusters (P2's border pieces); one group of bench, bin and planter off the axis in the empty middle.
**Cost**: under 1k triangles, 0 MB, S to M; town.
**Owner**: `Tools/world/layout/lights_r2.py`, `Tools/world/layout/fill_u2.py`, `Tools/world/blender/streets_edges.py`; willow strands: `Tools/world/blender/nature_lib.py:573` `tree_willow`.

### 8. The night sky is an even grey card
**Pictures**: every night view with sky: `spawn_plaza`, `spawn_mound`, `st_start`, `li_junction`; `r2/P1/li_axis_night_after`, `st_backdrop_row_night_after`.
**Wrong**: contrast inside the sky (spread of 20-pixel blocks) is 0.6 to 1.2 at a level of 10 to 13; the dusk sky has 10.1. It fills half of these pictures and gives nothing: no cloud edge, no glow, no moon where the player walks.
**Real place**: over a Japanese suburb the undersides of low clouds are lit dirty orange-grey by the town; between them holes of true black; towards the big city a brighter rim behind the roofs; roofs, wires and tanks stand as cut-outs in front of it.
**Smallest change**: three to four times more contrast between cloud and hole **at the same mean**, a stronger glow in the lowest 12 degrees towards the city, the moon (azimuth 120, elevation 25) moved or doubled in brightness so that one start view has it between the wires.
**Cost**: 0 triangles, 0 MB, S; none, but the ambient light must keep its value (sky mean unchanged).
**Owner**: `Tools/world/sky/make_skies.py` `night()` (193).

### 9. Hard salmon sun patches in all evening rail scenes
**Pictures**: Train evening `aisle`, `end_wall`, `seat_eye` (lower left, still in r2), `window_seat`; `passage_enter E` (red blob on the glass, still in `r2/P8`); `g1` `north_stairs E` (a pink bar across the wall and the steps).
**Wrong**: sharp-edged pink fields on grey panels read as a wrong material. The clock boards say 18:50 and the sky is nearly gone: there is no such sun any more. In the moving carriage the patches never flicker, although trees and poles pass between.
**Real place**: after sunset the light comes from the whole western sky: a soft warm side on things, no edges.
**Smallest change**: do what P1 did for the town (sun baked and wide, FR-290), or set the realtime sun of the rail scenes to about a third with the softest shadow; in the carriage without shadows from the frame, or off.
**Cost**: 0 triangles, 0 MB, S; rail bakes if baked.
**Owner**: `Assets/Game/Editor/Rail/RailScenes.cs` `AddSun` (about 177), `CarriageBuilder.Cruise.cs` (about 504).

### 10. The drinks machines in the stations are still flat lit pictures
**Pictures**: `r2/P8` `plaza_vending E`, `n_vending N`, `north_plaza E`, `south_forecourt`, `island_train E`.
**Wrong**: the street now has P4's machines with 30 real bottles behind a window 9 cm deep (`r2/P4/ba_vend_front_evening`: excellent). Five steps on, in the station, the old box with a photograph on it. Next to each other the old one looks like a bug.
**Smallest change**: place the kit (`VendingMachine`, `_B`, `_C`, 1,488 triangles) from `StationBuilder.VendingMachine`; the atlas is loaded in the town anyway.
**Cost**: about 1.4k triangles per machine, 0 MB in the build, one more texture in the rail scenes; S to M; rail.
**Owner**: `StationBuilder.Furniture.cs:88` (calls in lines 233 to 315, `StationBuilder.Plaza.cs:171`, `StationBuilder.Higashi.Plaza.cs:69`).

### 11. The café's siphons, its emblem, are flat discs with corners
**Pictures**: `in_siphon`, `r2/P7/n_siphon_evening_after`, `n_table_evening_after`, `x_siphontop_evening_after`.
**Wrong**: the glowing globe is an even pale yellow without a rim, so it looks cut out of paper, and it has 18 corners; cups and saucers in front of the player have ten.
**Real place**: a glass bulb is bright in the middle where the flame stands behind it, dark brown at the rim, with one sharp window reflection and the line of the coffee level.
**Smallest change**: globe 32 x 16, vertex colours from bright core to dark rim, one small highlight quad, a coffee level; cups and saucers with 20 sides where the player sits or works, 12 elsewhere.
**Cost**: 3 to 5k triangles in the café, 0 MB, S; none (emission in the vertex colour) or town for the rest.
**Owner**: `Tools/world/cafe/cafe_dress.py:387` `globe`, `cafe_shapes.py:258` `cup`.

### 12. Higashi's north plaza is still a block model
**Pictures**: `r2/P8` `north_shops E` and `N`, `south_forecourt`, `taxi_rank`.
**Wrong**: two lit shop fronts are the same goods picture five times; the houses are plain boxes with an awning; the trees are green blocks; the bicycles are two flat **square** plates and a bar (`HBikePark`), the cars boxes. P8 says so itself. The player gets out here: it is the reward of the train ride, under the best sky of the whole set.
**Real place**: one shop open with a deep room, one with its shutter down and a poster, one dark with a chair behind the glass; ten different bicycles, one fallen.
**Smallest change**: `IW_SHOP` glass or two of P3's shop rooms for kind 0, P5's bicycle (far version) and two cars, two trees from the town kit.
**Cost**: 8 to 15k triangles in one scene that has room, 2 to 4 MB in that scene, M to L; rail.
**Owner**: `StationBuilder.Higashi.Plaza.cs` `HShop` (94), `HBikePark`, list at 253.

### 13. The station name boards are too big and too clean **[R2, new at Higashi]**
**Pictures**: `r2/P8/north_stairs E`, `north_plaza E`; `east_stairs E` and `N`.
**Wrong**: 5.12 x 1.6 m and 6.4 x 2.0 m of even white over a stair: the letters are as high as a person. It is the first thing one sees and it looks like a caption, not like a thing.
**Real place**: about 3 m wide at a small station; the light behind it is stronger where the tubes are, one tube is weaker or flickers, rain lines run down from the upper edge, a bird's nest and droppings, a cable to the wall, moths.
**Smallest change**: board of 3.2 x 1.0 m (Higashi) and 4.2 x 1.3 m (Iwatsuki); in the emission picture three tube bands with one 30 % weaker, dirt from the upper edge.
**Cost**: 0 triangles, 0 MB, S; rail (the board lights the steps).
**Owner**: `Tools/world/station/signs.py` (`front_iwatsuki`, `front_higashi`), `StationFront` in `StationBuilder`.

### 14. Weeds on the gutter lids look like black teeth **[R2, new]**
**Pictures**: `r2/P6/after/p6_gutter_evening`, `p6_lane_a_evening`, `p6_tree_mound_evening`; `r2/P2/n_lane_gutter_evening_after`; `r2/P10/after_home_lamp_evening`.
**Wrong**: on the brightest strip of the road stand small black spots at even distances. P6 reports it: a third of the lid's brightness from five metres on.
**Real place**: weeds grow out of the joint between lid and kerb and in the lifting holes, pale green to straw-coloured under a lamp, in one long patch, then none for ten metres.
**Smallest change**: no tufts **on** lids, only in the joint line; half as many, twice as long patches; take their light from the ground's lightmap colour (vertex colour at build time) instead of the probe.
**Cost**: fewer triangles than now, S; town.
**Owner**: `Tools/world/blender/nature_border.py` `tufts` (77).

### 15. Cars are clean, even plates of paint **[R2, better, not there]**
**Pictures**: `r2/P5/after/keitall_side_day`, `hatch_side_evening`, `parked_kei_evening`, `hatch_front_evening` (white blotches on the windscreen too); `gr_parked_cars`.
**Wrong**: shapes, wheels, seats and lamps are good now. The skin is not: one even colour from sill to window, in the evening one even dark grey. No dust, and no street lamp drawn as a line along the shoulder, which is the thing that makes a car a car at night.
**Real place**: grey-brown splash up to a hand above the sill and behind the wheels, a bright broken line of lamplight along the shoulder and the roof edge, water marks on the glass, an inspection sticker.
**Smallest change**: the dirt ramp is already in the shader but squared away: at 30 cm height only 16 % is left of a setting of 0.75. Make it linear, break its upper edge with noise, vary the strength per car. Add the nearest lamp as one highlight along the vertex normals of the shoulder (the sky mirror holds a few warm points already, `make_skies.py:246`; on the paint nothing of them can be seen in these pictures).
**Cost**: 0 triangles, 0 MB, S to M; none.
**Owner**: `Assets/Iwatsuki/Shaders/IwPaint.shader:51`, `IwSkyMirror.cginc`; values in the vehicle materials' builder.

### 16. The wood of the mound is a wall of dark green noise
**Pictures**: `gr_mound_foot` (dark share 76 %, half the frame), `li_lamp`, `gr_lane_lot`; beside the steps in `r2/P1/gr_shrine_steps_night`.
**Wrong**: the wood is where a player looks for something. There is no depth to look into: no trunk, no gap, no branch in front of a lighter hole.
**Real place**: at the edge of a wood a street lamp catches four or five trunks and the underside of the first branches, behind them it is black; bamboo or a fallen branch leans over the fence.
**Smallest change**: six to ten trunks with low branches at the edge near the lamps, three gaps in the foliage where the sky or the far lamp shows through; the lamp's light on the first 3 m.
**Cost**: 2 to 4k triangles, 0 MB, M; town.
**Owner**: `Tools/world/blender/nature_trees.py`, `nature_mound.py`.

### 17. The convenience store's shelves are stripes of colour **[R2]**
**Pictures**: `r2/P3/after/store_evening`, `after_p1light/store_night`, `storedoor_evening`, `li_store`.
**Wrong**: the room is a real step forward, but from the pavement the shelves are confetti and the magazine rack shows the same five or six covers twice. P3 changed covers and headers **after** these pictures.
**Real place**: goods stand in blocks: ten of the same green bottle, a gap, twelve red bags; white price strips; the drinks wall at the back glows colder than the rest.
**Smallest change**: if still so after the bake: shelf cells with blocks of 6 to 12 equal packs and two gaps per shelf; the second rack with another order; back wall fridge 20 % brighter and bluer.
**Cost**: 0 triangles, 0 MB (repaint), S to M; none.
**Owner**: `Tools/world/blender/shop_rooms.py` `store` (958) and its atlas.

### 18. A grey slab covers a quarter of the view from the bus seat **[R2, new]**
**Pictures**: `r2/P5/after/bus_seat_evening`, `bus_seat_night`.
**Wrong**: the window post is a plain grey board next to the face, for the whole ride. The rest of the bus (seats, passengers, straps) is good.
**Real place**: rubber seal at the glass, a seam with two screws, a stop button in its yellow housing, a small framed notice, grease where heads lean.
**Smallest change**: move the seat eye 20 cm forward, so that the post stands behind the shoulder; if that breaks the seat contract, seam, seal, button and a notice on the post.
**Cost**: under 300 triangles, 0 MB, S; none.
**Owner**: `Tools/world/transit/bus_build.py` `PILLARS` (70), seat anchor.

### 19. The same cat sits in neighbouring windows **[R2, new]**
**Pictures**: `r2/P3/after/near_win6_evening`, `near_win_blue_evening`.
**Wrong**: cat, row of books and bottle come again two windows further. A cat in a window is a small event, twice it is a stamp.
**Smallest change**: mix the house number into the hash that picks the thing on the sill, and let the cat only through for one window in about 20, never two in one house.
**Cost**: 0, S; none.
**Owner**: `Assets/Iwatsuki/Shaders/IwWindow.shader:146` (`pk` out of `h1`, `h3`, `cell.x`), `Tools/world/textures/win_things.py`.

### 20. Small things that give it away, one hour each
- **Ticket machines** (`ticket_machines E`, `r2/P8/n_machine N`): three equal screens with a large empty blue field. Different states: one start screen, one "out of service" with a paper on it, one asleep.
- **Paper cups on the back bar** (`in_behindbar`, `r2/P7/n_backbar_evening`): one row with equal gaps. Two stacks close together, one far off, one single cup. `Tools/world/cafe/cafe_dress.py:235` (five stacks, 0.28 m apart).
- **The pavement pattern before the café swims** (`in_street`): red-grey pavers flicker into a moire under the grain from 8 m on. Lower the contrast between the two reds in the smaller mip levels.
- **Laundry** (`r2/P10/motion_laundry8_close_evening`): moves well, but nobody sees it: 5 of 255 against a black house. Move one line to a balcony under a lamp.

---

## Round 2 repairs it; look again after the full bake

| What | Pictures to take | Look for |
|---|---|---|
| Shrine steps and gate (g1: dark share 97 %) | `gr_shrine_steps`, `gr_shrine_gate`, `p6_midsteps`, `p6_front`, both times | lantern light on the steps, black left and right; the house wall beside the steps may be too bright (`r2/P1/gr_shrine_steps_night`: a plain orange wall is now a third of the picture) |
| Junction | `li_junction`, `st_junction`, both times | the skid-mark shadows of the poles are gone; but the mean fell from 40 to 25 in P1's quick bake and the bank's wall went black. The light middle and red sky made this picture strong: do not lose it |
| Night after P1 | `st_curve`, `st_backdrop_row`, `st_origin_fronts`, `st_pref2_long` | 66 to 93 % of the picture under 12: check against point 1; one lamp in each |
| Sun edges on wall and houses | `st_mound_wall`, `st_lane_corner`, `ba_stop` evening | the jagged salmon patches (like a map on the wall in `r2/P4/ba_stop_evening`) are gone |
| Drinks machines burnt white | `gr_vending`, `li_vending`, `vend_row` | bottles readable; in P10's motion strip the row is still burnt out (old state or not?) |
| Doll shops at night | `st_shop_doll`, `p1_dollfar` night | 97 % dark in g1 |
| Store | `li_store`, `store`, `storedoor` | point 17; black wedges on the ground in front, dark rectangle behind the letters |
| Poles | `ba_st_start`, `ba_li_gap`, `ba_pole_xfmr` | shafts were black in P4's picture without a bake |
| Asphalt and paint | `st_junction`, `n_pref2`, `st_start` | the cloth-like ripple is gone; flaked paint good |
| Café back rooms, toaster, yard | `in_kitchen`, `in_staff`, `in_yard` | no Unity picture of the yard exists yet |
| Taxi, truck, café front | `taxi_seat`, `truck_front`, `in_front` evening | red blob and stripe of the old sun are gone |
| Bicycle from the saddle | `ride_bike_bar_evening` | handlebar nearly black |
| Scaffold sheets | `scaffold`, `lab_scaffold` | moire of the mesh under the lamp |
| **Whole evening walk** | `walk_000..`, `walk2_000..` | round 1 has **no walk frames and no day pictures** (r0 only): the walk mean and the day are unproven since the sky, the lamps and the ground changed |

Already gone, do not chase it: the ghost building in the evening sky of `r0` (a photograph's glasshouse, replaced by the own sky, FR-160).

---

## The five strongest pictures: do not spoil them

1. **`in_tables` evening** (café). Warm lamps in four depths, black ceiling, green booths against copper light, one cold window. It has a foreground, a middle and an end. *Danger*: more lamps or a brighter floor.
2. **`li_shopwalk` / `st_shop_doll` evening** (doll shops). One warm window on dark wet-looking brick; the dolls look out. Dark share only 12 %, yet it feels dark. *Danger*: porch lamps on the other side, lighter upper floors.
3. **`spawn_start` / `li_axis` evening**. Torn red sky, wires as cuts, one cold lamp, a pool of light far down the road that pulls the player on. *Danger*: any new lamp near the camera, a brighter left house.
4. **`r2/P6/after/p6_midsteps` / `p6_front` evening** (shrine). Two paper lanterns and a lattice glow in pure black: the strongest new horror picture of round 2. *Danger*: P1's fittings plus the full bake may light the wood; it must stay black.
5. **`in_corridor` night** (café, closed). Green exit light, one red dot, nothing else. *Danger*: every wish to "show the room".

Close behind: train `n_window N` (the carriage mirrored in the pane), `in_tables` night (chairs on tables, street light on the floor), `st_lane_corner` night (porch lamp on old plaster), `gr_lane_lot` evening (garden lamp in goldenrod), `r2/P4/ba_vend_front_evening`, `r2/P5/bus_stop_evening`.

What they have in common: **one or two light sources, a black that is allowed to stay black, and something small and exact inside the light.** Points 1, 3, 5, 6 and 16 only ask for the third.

---

## For the owner, not a fault

No people on the pavement (`Design/TownLife/BUILD_PROMPT.md:17`), an empty open café (`Design/PhaseC/CAFE_DESIGN.md:179`) and an empty train (R-14, H43) are recorded decisions. The train was empty because no seated model existed; P5 now has three seated bus passengers. Two of them, asleep, at the far end of the carriage would change the ride more than any texture. A question, not a proposal of mine to build.

## Unsure, and what would decide it

- **Pin board in `in_staff` night is pure black** in g1. Either right (light off) or a missing lightmap. Decide: the FR-358 state after the bake; if the wall beside it is brighter than 10 and the board under 2, look at its UV2.
- **Skewed white blotches on the hatchback's windscreen** (`hatch_front_evening`): reflection picture or a highlight of the old sun. Decide: same view after the bake.
- **Cost of the light rims in point 1**: the number of lit windows within 25 m of the walks was not counted. Decide: count in `buildings.py`'s output before building.
- **Shutter slats** (point 4): judged on a quick bake under a flat blue light. Decide: `in_street` night, closed, after the bake; if the lamp draws lines on the slats, only the posts and the papers are missing.
- **Board sizes** in point 13 are by eye and from experience, not from a measured photograph.

## Not looked at

`r2/P9` HUD on a real background, `r2/P5/work`, `r2/P4/work`, the offline pictures of P2, sound, movement at full frame rate (only strips of stills). No picture was rendered for this review and nothing in the repository was changed.
