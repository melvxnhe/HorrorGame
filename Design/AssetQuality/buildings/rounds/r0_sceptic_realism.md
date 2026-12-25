# Round 0, sceptic 1: realism

Claim under test: "The buildings of this game are the best in the world for a first-person game set in a small real Japanese town."
Verdict: broken. 52 points, worst first (1 to 51 seen in the pictures, 52 read from the code only). A person who has walked through Iwatsuki sees the first ten within a minute.

## What was judged

- Newest pictures only (committed 2026-12-24), about 166 looked at, 60 and more of them at full size, faults checked in 2x to 8x crops: day spawns and views (20), evening spawns and views (32), evening walk and walk2 (40),
  night spawns, views, walk, walk2 (42), both stations (24), café walls and ceilings (8). `Iwatsuki_Day/walk` is of 2026-12-09 and was not judged. Twelve bike / scooter / transit pictures (2026-12-20) were only looked at for support.
- Not counted as faults: the coloured smear to the right of bright edges, the grain, the light levels (picture filter and light are fixed), plants, garden walls, poles, vehicles, props.
- Old reviews, logs and the ledger were not read. Where the generator builds a part that the picture does not show, the line says so: for a player it is missing.

**Short names.** `D/x` = `Captures/world/unity/Iwatsuki_Day/{views,spawns}/Iwatsuki_Day_day_WalkingLit_x_960x540.png`, `E/x` the same for `Iwatsuki_Evening_evening_WalkingLit`, `N/x` for `Iwatsuki_Night_night_WalkingDark`,
`IS/x` = `Captures/rail/Iwatsuki_Station_Evening/views/..._x_960x540.png`, `HS/x` = the same for `Higashi_Station_Evening` (`near/` or `views/`). Boxes are `(x0-x1, y0-y1)` in pixels of the 960 x 540 picture.
Ids come from the camera in the json beside the picture and the layout. `B:123` = line in `Tools/world/blender/buildings.py`, `T:123` = line in `Tools/world/textures/buildings_textures.py`.

**References** (all under `/home/user/bq/ref/`, looking only). Opened at full size:
`F1/A_97`, `A_7`, `A_67`, `A_4`, `A_42`, `A_45`, `C_45`, `C_71` (Wikimedia Commons, sources in `F1/SOURCES.txt`); `F5/iw_2`, `iw_3`, `iw_4` (18 street photographs from a travel report on Iwatsuki: doll shops, merchant houses, side streets);
`F11/city_iwatsuki_004`, `_005` (the real Iwatsuki station), `h_north2019`, `h_plat2025`, `h_gate2025` (the real Higashi-Iwatsuki station). As small pictures: the rest of `F1`, `F11`; `F2/fe_*`, `fj_*`, `fk_*`, `fl_*`, `F8/meter_*`, `F9/bell_*`, `F3/r*`.
They were collected by other agents of this thread; my own Commons queries were throttled (HTTP 429) and brought no better picture. Where a line says "known, no photo", there is no picture behind it.

Notice: 5 = every player, at once; 3 = whoever stands still; 1 = only an expert.

## The ranking

### 1. F1: every house is one shoe box. Notice 5
- **Where:** `D/gr_plaza_trees` (395-665, 20-245) `b_eastr_00`; `D/st_start` (0-245, 0-385) `b_r122s_00`; `D/st_lane_corner` (0-245, 30-300) `b_p6l_04`; `D/spawn_plaza` (720-840, 150-280) `b_p2nw_08`.
- **Wrong:** ground floor and upper floor have the same outline, wall flush from base to eave. No lower roof, no set-back upper floor, no bay. The small porch niche (`entrances.py`) and a painted belt board are the only breaks. The eye reads "box with a lid".
- **Real:** `A_97` left: the ground floor stands 2 to 3 m further out under its own roof, the upper floor sits back on it. `A_42`: in a whole row of cheap new houses each one has a lower roof over the front room.
  `A_7`: a lean-to with its own gutter along the whole side. The lower roof (下屋) is THE mark of a Japanese two-storey house.
- **Source:** `build_house` B:3224: one `rect(W, D)` from base to eave (about half of the houses change the material at a belt board, the outline stays). All 71 type A houses of the core.

### 2. F4: glass by day is a grey card. Notice 5
- **Where:** `D/st_start` (68-195, 25-113) and (110-162, 208-262); `D/gr_plaza_trees` (505-637, 60-113); `D/st_lane_corner` (605-635, 83-122); `D/spawn_origin` (180-305, 8-115).
- **Wrong:** the pane has about the brightness of the wall beside it and no gradient: no sky, no roof line, no dark room. Frame, pane and curtain read as one plane, although the sashes are modelled 25 mm deep behind the frame. On `b_eastr_00` the upper windows look like painted shutters.
- **Real:** `A_97` top left: blue sky and a wire mirrored in a near-black pane. `A_42`: one half black, the other half grey behind the insect screen, a bright frame round both. `C_71`: one sash frosted green, one dark with a curtain edge. Dark glass with a bright frame is the strongest contrast on such a wall.
- **Source:** `_win_cell` / `tex_windows` T:406, T:528 paint flat curtain stripes, blinds and even the sash frame into the picture; `IwWindow.shader` brightens that picture (`o.Albedo * lerp(0.8, 1.9, ...)`) and keeps the mirror low (`_MirrorFront` 0.12, `share` 0.55 to 1.15).

### 3. F11: the Iwatsuki station front is a dark barn, the real one is a white house. Notice 5
- **Where:** `IS/plaza` (395-560, 165-330).
- **Wrong:** the first thing a traveller sees is a windowless charcoal slope of roof 5 m high with a name box hung on it: a gambrel barn. No wall, no window, no gable.
- **Real:** `city_iwatsuki_004`: white plaster walls, black dado, three stepped gables with grey standing-seam roofs, three tall dark window slots in the main gable, a row of small square windows, a flat canopy on posts. It copies the storehouses of the old town and everybody there knows it.
- **Source:** `StationBuilder.Deck.cs:711` `StreetStairShell`: the "roof" is a single sloped slab from the passage ceiling down to 3.4 m, facing the forecourt, so the white side walls are never seen from the front; `StationFront` :696 hangs the sign on it.

### 4. F7: box houses are blind black sheds with stamps for windows. Notice 5
- **Where:** `D/gr_lane_lot` (70-425, 58-325) `b_mound_boxhouse`; `D/spawn_west` (630-858, 20-345) `b_mlse_00`; `D/li_pref2` (757-960, 0-243) `b_u2_b_018`.
- **Wrong:** 60 to 80 m² of one ribbed sheet with four to six windows of 0.6 to 1.2 m that line up with nothing: not over each other, not with a floor, not with a stair. No living-room window, no balcony. The corner trims, the dark coping and the porch niche that the code does build have the tone of the wall and vanish in the picture.
- **Real:** a galvalume house of the 2010s (known, no photo): one large opening to the light side, narrow slits stacked over the stair, a recessed porch or balcony in a second material, trims at every corner and a 25 cm parapet cap; the side has meter, heater, three or four hoods and a gutter pipe.
- **Source:** `build_box_house` B:3315 (front: random high strips or slits; sides: its own dice, 45 % per 3 m slot, storey by storey).

### 5. F2: one render picture for the whole town, with rain stripes that begin nowhere. Notice 5
- **Where:** `D/st_start` (0-240, 40-330); `D/st_junction` (675-880, 50-262); `D/st_railroad` (0-125, 0-330); `D/gr_plaza_trees` (395-665, 60-240).
- **Wrong:** soft grey vertical stripes run from eave to base at even spacing, also under a 60 cm eave where no rain gets, and pass behind windows. Outside the 15 walls of the `WALL_MARKS` list there is no crack, no patch, no colour change below a sill, no splash zone. Beige house, grey shop, white office and the foundation carry the same picture.
- **Real:** `C_45`: stains hang from the edge that sheds the water (coping, balcony foot, sill ends), 20 to 60 cm long, black-green, uneven; hair cracks from window corners; the wall under the eave is clean. `fj_01`, `fj_02`: patches of another render, shadows of removed things.
- **Source:** `tex_mortar` T:114 (`streaks`, 1024 px for 4 m), used by MortarBeige, MortarGrey, PlasterWhite, ConcreteWhite and Base (B:51 ff.).

### 6. F9: the row across the railway is black cardboard by day. Notice 5
- **Where:** `D/st_backdrop_row` (0-245, 205-315) `b_bd_n_044`, `_045`; `D/spawn_crossing` (540-700, 200-300); `D/spawn_mound` (0-400, 195-300); balconies `D/st_backdrop_row` (870-960, 188-300) `b_bd_n_046`.
- **Wrong:** at 30 to 45 m there are two flat, almost black slabs without a visible window, door, eave or pipe. The balconies of the flats beside them are single light lines on the wall, laundry hangs on the plane of the brick.
- **Real:** `fk_00`, `fe_11`: at this distance one reads eaves, sash frames, a shutter box, aerials, a shed, blue sheeting, hedges; shade sides are grey-blue, never black.
- **Source:** `build_backdrop` B:4008: a box, one quad a side, `tex_backdrop_facade` T:741 with painted windows; balcony kit `backdrop_kit.py:214`. 683 of 839 buildings are made this way, the nearest stand beside the player's route.

### 7. F4 / F6: windows on side walls are thrown at random. Notice 4
- **Where:** `D/st_junction` (675-880, 50-262) `b_west_pharmacy3`: boxes (738-777, 83-112), (802-817, 88-106), (695-709, 157-173); `D/gr_lane_lot` (150-400, 118-280).
- **Wrong:** four openings, four sizes, four heads, two of them between two floors, one row with nothing under the other. On a 10 x 10 m wall of a three-storey house that is impossible.
- **Real:** windows repeat floor by floor, because wet rooms, stair and corridor stand over each other. `A_4`: heads of the ground-floor windows on one line, one small window over the stair. `A_67` left: upper row on one line, heads aligned.
- **Source:** `side_windows` B:3165: random density per 2.6 m slot, size chosen per window, no memory from floor to floor; `build_box_house` B:3315 does the same with its own loop.

### 8. F1 / F4: no house has a floor-to-ceiling window on the ground floor. Notice 4
- **Where:** `D/gr_plaza_trees` (418-637, 157-203); `D/st_lane_corner` (0-145, 155-255); `D/st_start` (110-162, 208-262).
- **Wrong:** all ground floors have the same 1.65 x 1.1 m sash at 0.9 m, like an office.
- **Real:** the living room opens with a 掃き出し窓, 1.8 to 2.6 m wide and 2 m high, down to the floor, with a shutter box or a cabinet beside it: `A_97` left edge, `C_45` ground floor, `A_38` (small picture). It is the largest thing on a real garden side.
- **Source:** `build_house` B:3224: `window(mb, F, a, fl[0] + 0.9, 1.65, 1.1)` is the only ground-floor window; tall sashes exist only behind balconies.

### 9. F2: a wound of plaster and lath on a wall of steel panels. Notice 4
- **Where:** `D/st_lane_corner` (632-677, 142-185), `b_u2_c_034`; also in the evening picture.
- **Wrong:** a brown blotch as after a shot, on white factory panels. A panel cannot lose its plaster. It sits in the middle of the brightest wall of the lane and is the first thing one looks at.
- **Real:** panels dent, chalk, rust at a cut edge or get a sheet screwed over. Plaster falls from render on lath, at the base and at corners (`fj_02`).
- **Source:** `WALL_MARKS` B:4201 (`patch_pale` for this id), `side_wall_marks` B:4243 does not ask for the wall material.

### 10. F11: the shops in front of Higashi station have no name and no door. Notice 4
- **Where:** `HS/near/north_shops` (300-960, 130-300), `HS/near/shop_windows` (0-960, 0-400).
- **Wrong:** cubes with a flat parapet, a black slab for an awning, glass from wall to wall without a way in, no sign, no name, no lettering, no phone number; above them the same window with a cross bar every 2.6 m.
- **Real:** `h_north2019`: a café with its name twice, two awnings, a poster on the gable, bicycles, a glazed upper room. A shop without a name does not exist at a station.
- **Source:** `StationBuilder.Higashi.Plaza.cs:62` `HShop`: kinds 0 and 4 draw panes only, a door exists for kinds 2 and 3, no kind draws a sign.

### 11. F2: the same conduit rectangle on every bare wall. Notice 4
- **Where:** `D/st_lane_corner` (578-750, 43-192); `D/gr_lane_lot` (237-413, 95-242); `D/spawn_west` (640-855, 217-230); `D/spawn_origin` (653-795, 225-235); `D/st_railroad` (0-110, 5-110).
- **Wrong:** a line drops from the parapet along one edge, turns, crosses the entire wall at about 2.7 m, turns again. The same drawing on five buildings in the first five minutes.
- **Real:** the service comes from the pole to a bracket under the eave, runs 1 to 2 m to the meter at the nearest corner, in grey PF tube with saddles: `A_42` (two clamps under the eave), `A_4` (bracket, then the corner), `meter_01`, `meter_11`.
- **Source:** `side_wall_marks` B:4243, recipe "cable", on 9 of the 15 listed walls.

### 12. F5: the doll shops of a doll town have a shed for a side wall. Notice 4
- **Where:** `D/li_pref2` (0-157, 193-267) `b_pref2_dollshop3`.
- **Wrong:** 10 m of one brown sheet with grey vertical streaks. No post, no batten, no plinth, no boards, no corner; above it a white band without any frame.
- **Real:** `iw_3` top right (Iwatsuki): board wainscot 2.5 m high with battens every 45 cm, a drip board on top, white plaster above, a small iron-shuttered window, units and meter at the foot. `iw_4` bottom right: posts and beams visible in the gable, plaster fields between.
- **Source:** `build_machiya` B:3467: `walls(... "IW_Bldg_TimberDark")`, sides get only `side_windows` and a gas meter; `tex_timber` T:225.

### 13. F5 / F1: the merchant houses have the wrong roof and the wrong body. Notice 4
- **Where:** `D/li_pref2` (0-277, 105-183); `E/st_shop_doll`, `E/li_shopfront` (upper part).
- **Wrong:** a low hip roof on a cube, a thin lean-to at the front only that ends in the air at both corners, a ridge that is only a thin dark line with two small blocks.
- **Real:** `iw_3`, five of six houses: gable roof with the ridge along the street, a high ridge of stacked tiles with an end tile (鬼瓦), purlin ends under the verge, a tiled lower roof the full width with its own ridge against the wall, upper floor with a row of sliding shutters. `iw_2` top left: the lower roof turns the corner.
- **Source:** `build_machiya` B:3467: `roof_pitched(..., "hip")`, `extrude_down` for the hisashi; all four type D houses are `hip_tile`.

### 14. F8: one set of services for everybody, and hardly any gas cylinder. Notice 4
- **Where:** `D/st_lane_corner` (560-760, 180-300); `D/gr_plaza_trees` (395-960, 60-240); `E/st_lane_tomare` (0-300, 60-330) `b_rrd_03`; `D/spawn_west` (630-858, 200-345).
- **Wrong:** on the walls one can see from the road each house has one air-conditioner on the ground, one heater with a meter, one electric meter, one hood, always the same sizes and heights (half of the balconies hide a second unit, the rest sits on the back wall). Fronts and gables are bare. In the whole layout four pairs of LP gas cylinders stand for 156 core buildings.
- **Real:** `A_42`: two grey 50 kg cylinders with regulator and hoses at each house of the row. `A_97`: an outdoor unit on a wall bracket, four hoods in two sizes, two capped risers. `C_45`: heater, unit on the balcony, two dishes. `meter_10`: unit, pipe tape, fan hood, water meter. A family house carries three to five units and five to eight round or hooded vents.
- **Source:** `build_house` B:3224 (`acunit(mb, Fside, L * 0.35, 0.1)`, one `gas_meter`, one `elec_meter`, one `vent_hood`); `acunit` B:1292 knows one model; cylinders are only a street prop (`Prop_GasCylinder`, 4 in the layout), no house places one at its kitchen wall.

### 15. F6: red-brown brick everywhere. Notice 4
- **Where:** `D/st_backdrop_row` (690-960, 155-320) `b_bd_n_046`; `D/spawn_plaza` (520-715) `b_pref2_brick4`; `D/spawn_west` (0-240, 0-300) `b_west_brown4`; `D/st_junction` (340-420) `b_r122wl_01`; `E/in_street` (180-220).
- **Wrong:** seven of nine blocks of flats in the core are brick from pavement to parapet with light joints and single black bricks: a British mill, and often two or three of them in one view.
- **Real:** `fl_00`: grey-white block, slab lines, tile rows. `h_north2019` far left, `C_49` right: beige 45 x 95 mm tiles in panels between white slab bands. `A_45` shows that dark brown tile exists, on a narrow house, with near-black joints.
- **Source:** `tex_brick` T:157 (250 x 67 mm, light grout, random black bricks); layout walls: E brick_tile 7 of 9, F 3 of 8.

### 16. F2 / F1: the palette of the town is beige, grey and black. Notice 4
- **Where:** any day view, best `D/spawn_origin`, `D/st_junction`, `D/spawn_crossing`.
- **Wrong:** 40 of 71 houses are the same beige render, 17 grey, 14 dark siding. The brick-pattern siding on about half of the ground floors comes in brown, cream and grey, so it adds no hue and is not noticed. No coloured sheet, no blue, green or olive wall, no house painted two years ago.
- **Real:** `A_42`: eight houses in a row, four sidings (brown, cream, grey, slate blue), lower floor often another colour. `A_4`: olive sheet with cream front. `A_7`: blue tin. `A_67`: stone-pattern siding, white render, white panel side by side.
- **Source:** layout `wall` of type A (three values), `siding_below` B:3196, `WALL_MAT` B:269.

### 17. F1: identical twins stand side by side. Notice 4
- **Where:** `D/spawn_crossing` (700-960, 160-300) `b_p6r_01`, `b_p6r_00`.
- **Wrong:** same roof, same beige, same windows and door in the same order: two houses with different ids and seeds read as one long building or as a copy.
- **Real:** `A_42` is the extreme case, one builder and one plan, and still wall colour, roof direction and porch side change from house to house. In an old quarter no two neighbours are of one decade.
- **Source:** `build_house` B:3224: the seed moves windows by centimetres and changes no form, no colour, no era.

### 18. F4: lit windows are clip art. Notice 4
- **Where:** `E/gr_junipers` (147-218, 13-103) `b_origin_juniper_house` (hard diagonal); `E/gr_plaza_trees` (578-637, 165-203), (582-640, 73-111); `E/in_street` (670-765, 35-97).
- **Wrong:** a lamp blob in the same place, a bottle silhouette on the sill, a cupboard as a flat rectangle, blinds that stop at half height with a ruler edge, a television that faces the street.
- **Real (known, no photo):** in the evening one sees a drawn curtain that glows unevenly, brighter at the lamp and at the slit in the middle, or lace with the ceiling lamp behind; frosted glass with one blurred bottle in the bathroom. A view into a furnished room is the exception.
- **Source:** `_win_cell` T:406, `_things` T:395, `win_things.py`, function `Room` in `IwWindow.shader`; 16 cells for the whole town.

### 19. F6: the office stands on a black hole. Notice 4
- **Where:** `D/st_railroad` (130-350, 160-300) `b_rrw_00`, corner window (128-192, 106-157).
- **Wrong:** under the first floor there is a black hole with thin posts; the blue sign box hangs over nothing. The corner window begins at the arris of the building, where the column must be.
- **Real (known, no photo):** a parking storey has a soffit of boards or spray, a tube lamp in it, wheel stops, white lines, a glazed stair hall with letter boxes, columns of 60 to 70 cm with yellow-black corner guards; `C_71` and `fe_21` show such openings in small houses: light soffit, a lamp, a letter box.
- **Source:** `build_office` B:3680 (`pil` branch: 50 cm columns, empty rear wall), windows from `slots(r_end, 0.9, 2.2)`.

### 20. F11: the concourse is a different station. Notice 4
- **Where:** `IS/passage_enter` (0-960, 0-330), `IS/passage_gates`; `HS/gates_free_side`, `HS/paid_concourse`.
- **Wrong:** half-bond tiles with a navy stripe to 1.2 m, large office lamp panels, a ceiling that reads as one dark slab. Both stations have the same hall, so the ride ends where it began.
- **Real:** `city_iwatsuki_005`: dark metal slats across the whole ceiling with small downlights, cream panels over a plain grey panel dado, tall black window slots with grey reveals, a glazed end wall. `h_gate2025` (Higashi): glass-block wall behind the gates, sand-coloured floor tiles, white walls full of posters, an orange hanging sign.
- **Source:** `Tools/world/station/station_surfaces.py:133` `hall_wall`, `:126` `hall_ceiling`; `StationBuilder.Deck.cs:155`, `StationBuilder.Higashi.Deck.cs:80`.

### 21. F11: the Higashi entrances are carports. Notice 4
- **Where:** `HS/north_plaza` (95-665, 45-345); `HS/south_forecourt` (340-790, 30-335).
- **Wrong:** a black lid with a name box on two bare cheeks. From the plaza no station building stands over it; in the south view the real volume, a glass passage on columns, passes behind at the left edge without a visible link.
- **Real:** `h_north2019`, `h_south2019`: a three-storey white panel building in steps, every eave with a yellow line, windows, the name in blue letters on the wall, a low white gable over the way in, a black dado.
- **Source:** `StationBuilder.Higashi.Deck.cs:520` `HStreetStairs` with the shared `StationFront`.

### 22. F5: sign boards are empty blue bands. Notice 4
- **Where:** `D/st_railroad` and `E/st_railroad` (223-353, 168-215) `b_rrw_00`; `D/spawn_west` (left edge); `E/li_vending` (620-766, 92-174) `b_r122n_04`.
- **Wrong:** 12 m of plain blue with the name printed twice, 30 cm high, unreadable at 15 m.
- **Real:** `iw_2`, `iw_4`: the name fills the board, or hangs as a banner over two floors (宝玉人形), trade first, telephone last, two or three typefaces, red and yellow flags on the pavement. `C_49`: window foil with the company name.
- **Source:** `sign_band` B:1214, `text_board(..., twice=True)` B:542, `_draw_band` T:944.

### 23. F8: a back door behind a fence without a gate. Notice 4
- **Where:** `D/st_lane_corner`, door (603-638, 218-293), fence (560-770, 250-300), `b_u2_c_034`.
- **Wrong:** the door opens against a closed railing about half a metre away. No path, no step, no gate.
- **Real:** a back door has a concrete step, a bin, a bottle crate, a shoe-wide path to the lane: `meter_11`, `meter_07`.
- **Source:** `back_fill` B:2711 (`door_p` 0.85) does not know the fence of the lot.

### 24. F8 / F2: two white boxes over the door on every second house. Notice 3
- **Where:** `D/st_lane_corner` (603-630, 197-207); `D/gr_lane_lot` (280-310, 236-243).
- **Wrong:** a pair of white cubes at the same height, once over a door, once over nothing.
- **Real:** `C_71`: round steel caps, 10 cm, in a pair near the ceiling line of the room they serve; `A_97`: hoods of two sizes at three heights.
- **Source:** recipe "vents" in `side_wall_marks` B:4243 (0.22 and 0.30 of the wall, 2.35 m), `vent_hood` B:1391 (18 cm cube).

### 25. F2: panel joints are cut through windows. Notice 3
- **Where:** `D/st_lane_corner` (562-770, at y 97 and 139), window (605-635, 83-122); `D/li_pref2` (757-857, 85-125).
- **Wrong:** joints lie at fixed world heights, dark and 2 cm wide, one runs through the middle of a window.
- **Real:** `C_71`: laps every 45 cm, the shadow is 3 to 5 mm; around a window the board is notched, the caulked vertical joint sits over the window corner. `A_42`: vertical joints about every 3 m, colour of the wall.
- **Source:** `tex_panel` T:142 (4 m tile, joints at 1 m) with world-height mapping in `walls`.

### 26. F2: a row of black tongues under the coping. Notice 3
- **Where:** `D/st_lane_corner` (647-720, 15-77).
- **Wrong:** four tongues of one shape, 1.1 m apart, begin at one line.
- **Real:** `C_45`: one broad stain where the coping joint leaks, nothing on the next 3 m.
- **Source:** recipe "streaks" in `side_wall_marks` B:4243.

### 27. F3: clay tiles read as clapboard. Notice 3
- **Where:** `D/li_pref2` (0-277, 105-183); `D/st_junction` (95-245, 95-120); `D/st_lane_corner` (778-960, 56-97).
- **Wrong:** only the horizontal steps are there, from 8 m on the rolls vanish, the slope looks like siding.
- **Real:** `rc_01`, `rc_16`, `iw_3` bottom middle, `iw_4` top middle: the vertical rolls are what one sees, a corduroy up the slope, with a wavy eave line against the sky.
- **Source:** `tex_rooftile` T:288 (rolls only in colour and normal map), `roof_pitched` B:1608 (only the courses are geometry).

### 28. F3: eaves without anything under them. Notice 3
- **Where:** `D/gr_plaza_trees` (362-705, 60-78); `D/spawn_origin` (345-570, 95-165) `b_origin_juniper_house`; `D/st_backdrop_row` (240-420, 180-240).
- **Wrong:** a smooth thin sheet. The code builds a soffit strip, a fascia, a half-round gutter and barge boards, but all in one tone and so thin that nothing of it can be read from the road. Missing altogether: rafters under the clay roofs, purlin ends at the gable, a gutter that stands out from the fascia.
- **Real:** `A_7`: tile verge, heavy barge board, purlin ends. `A_4`: the purlin ends under a white barge board, hanging gutter with hooks. `A_42`: white fascia and gutter, soffit in another colour.
- **Source:** `roof_pitched` B:1608 (soffit one quad, fascia 0.19 m, slab 0.14 m); `add_roof` B:3106.

### 29. F3: roofs are too low and always one plain shape. Notice 3
- **Where:** `D/gr_plaza_trees` (362-705, 25-70); `D/spawn_origin` (345-570, 95-165).
- **Wrong:** a flat lid with the ridge a few pixels over the eave; no second ridge, no cross gable, no valley.
- **Real:** `A_97` right, `A_10`, `iw_3`: 4.5 to 5 : 10 pitch, the roof takes a third of the front; `C_30`, `fe_22` have two or three roofs on one house.
- **Source:** `storey_plan` B:3081 (rise clamped to 1.1 to 3.0 m and 0.6 of the half span).

### 30. F1: gable fronts are blank faces. Notice 3
- **Where:** `D/spawn_plaza` (720-840, 160-275) `b_p2nw_08`.
- **Wrong:** a tall beige pentagon with a small balcony and a small window near the middle; nothing in the gable, nothing over the ground floor.
- **Real:** `A_97` right: one window almost as wide as the front, shutter cabinet beside it, small roof over it, a second material below. `A_67` middle: two shuttered windows, a projecting toilet bay, a brown band round the gable.
- **Source:** `build_house` B:3224 with `slots(W, 1.3, 2.6)`.

### 31. F9: the hall is an empty showroom with cardboard plants. Notice 3
- **Where:** `D/gr_parked_cars`, `E/gr_parked_cars`, plants (640-670, 190-250) and (890-925, 190-255), `b_hall_p9`.
- **Wrong:** a bench and a plant every few metres on the same line, seen as flat cut-outs when one walks past; 40 m of glass without a door, a handle, a safety strip or a poster.
- **Real:** `F9/mus_15545` (the doll museum): deep dark eave, louvre bands, few glazed bays, a long covered way. A public hall has automatic doors with a mat, dots on the glass at 0.9 and 1.5 m, notices, an umbrella rack.
- **Source:** `build_civic` B:3785 (no door), `HallNear` / `HallFar` in `IwWindow.shader`.

### 32. F5: the convenience store says its name and nothing else. Notice 3
- **Where:** `N/li_store` (130-960, 104-180), `b_p3_store`.
- **Wrong:** 22 m of fascia with ともしびマート once in the middle and blank to the corner; no 酒 / たばこ / ATM / 24, no logo at the corner, no poster on a pane, the same magazine picture in three bays, a fascia that is grey beside its own white room.
- **Real:** `A_4` left: name, green and blue bands that run round the corner, banner flags, posters on the glass, three units behind a screen.
- **Source:** `build_shop_house` B:3370 (`store` branch), `store_textures.py`.

### 33. F6: scaffolding that no inspector would pass. Notice 3
- **Where:** `D/st_scaffold_cafe` (whole), `D/st_railroad` (550-920, 0-330), `b_mound_apartment80s`.
- **Wrong:** thin tubes and planks, mesh only as single sheets at the top, one hand rail, no diagonal, no toe board, no second rail, no base plate, no company sheet. One looks through it into the open corridors.
- **Real:** `A_113` (small picture): the house vanishes behind mesh from ground to roof. Wedge-lock scaffold (known): posts every 1.8 m on jacks, two rails, toe boards, braces, firm name on the mesh, a stair with a door.
- **Source:** `scaffolding` B:3635.

### 34. F6: the open corridor of the flats says nothing. Notice 3
- **Where:** `D/spawn_west` (0-240, 0-300) `b_west_brown4`, black parallelogram (30-110, 18-67).
- **Wrong:** bare soffits, closed brick parapets, no lamp, no door, no meter, no drain pipe can be read; a frameless black hole near the top.
- **Real:** `fe_04`: at night the row of soffit lamps draws the building, doors and meter boxes repeat between them; `fe_03`: white parapets with drain pipes at each second flat.
- **Source:** `build_apartment` B:3513.

### 35. F4: frames are heavy and black on every house. Notice 3
- **Where:** `D/st_lane_corner` (0-45, 155-250), (73-145, 170-255); `D/gr_lane_lot` (163-190, 120-145).
- **Wrong:** frame, guide rails and the square box of the roller shutter run together into one thick, near-black surround, on an 80s render house as on a new one. Either all windows of a house have the box or none.
- **Real:** render houses of 1970 to 1995 have bare silver aluminium, 3 cm, with a wooden or tin shutter cabinet beside the window (`A_97` right, `C_45`, `A_7`); brown or black frames came with siding (`C_71`, `A_42`).
- **Source:** `window` B:866; the `amado` flag is per house, no cabinet exists.

### 36. F4: windows sit under the soffit and on the corner. Notice 3
- **Where:** `D/st_start` (68-195, 25-113) touches the eave; `D/gr_plaza_trees` (578-642, 62-113) `b_eastr_00`; `D/st_railroad` (128-192, 106-157).
- **Wrong:** no lintel, no wall left over the head, 20 cm to the corner.
- **Real:** in a timber frame the head lies at 2.0 m over the floor, 40 to 60 cm of wall remain below the eave (`A_42`, `A_97`), and a corner keeps a wall of 0.9 m against earthquakes.
- **Source:** `storey_plan` B:3081 together with `zf + 0.9 + 1.1`; the `slots` margin of 1.3 m to the centre leaves 0.47 m, for offices with 0.9 m nothing.

### 37. F4: which windows are lit is thrown window by window. Notice 3
- **Where:** `E/st_railroad` (225-350, 25-205); `E/li_vending` (487-522, 10-73); `HS/near/north_shops`.
- **Wrong:** single lit panes scattered over a dark wall, a lit room beside a dark pane of the same room; an office with home curtains.
- **Real (known, no photo):** one household lights kitchen and living room, both panes of one room together, the stair now and then; an office is lit as a whole floor or not at all.
- **Source:** `glass_for` B:559 (9 % always, 20 % evening, 5 % night, per window); the office uses the home atlas.

### 38. F5: all shops are one glass module. Notice 3
- **Where:** `E/li_shopfront`, `E/li_shopwalk`, `E/li_vending`.
- **Wrong:** the same 2 m bays, black 25 cm plinth and black head from corner to corner, 3 m high, for a doll shop, a rice shop and a pharmacy.
- **Real:** `iw_3`: wooden doors with a plinth panel, a red cloth over the entry, shop windows only on one side; `iw_4` top left: shop with a porch gable. `C_49`: aluminium double door between 1 m of wall on each side.
- **Source:** `shopfront` B:1152.

### 39. F5: closed shops are one dark plane. Notice 3
- **Where:** `E/li_vending` (623-766, 155-330) and `N/gr_vending` (480-900, 75-320), `b_r122n_04` 米穀 丸三.
- **Wrong:** 6 m of flat black below an unreadable sign. No shutter ribs, no box, no post slot, no notice, no letter.
- **Real:** `C_27`: slats, a box with a torn awning, rust at the foot, a lamp over it; `iw_3` bottom middle: two shutters with a post, yellow bollards. Painted names and a paper with the opening hours are normal.
- **Source:** `shutter` B:1002, `shutter_things` B:1030, `tex_shop_shutters` T:1166.

### 40. F11: the police box is a brown brick block. Notice 3
- **Where:** `IS/plaza_vending` (100-370, 0-330), `IS/plaza` (208-330, 205-330).
- **Wrong:** a two-storey cube of the town's brown brick with frameless black holes and a blank side towards the square.
- **Real (known, no photo):** a one- or two-storey box in light panel or tile with a fully glazed duty room, 交番 / KOBAN over the door, red lamp, notice board of the police, a parked white bicycle.
- **Source:** `StationBuilder.Plaza.cs:122`, material `KobanWall` = `Bldg_BrickTile` (`StationBuilder.Kit.cs:492`).

### 41. F9: the covered way to the hall is a black plank on sticks. Notice 3
- **Where:** `D/spawn_plaza` (0-500, 160-330), `D/day_sun`, `b_plaza_canopy`.
- **Wrong:** 68 m of slab without joint, gutter, down pipe, lamp, base plate or purlin; 11 cm posts.
- **Real:** `F9/mus_15545`: a low timber-lined roof with a light edge on paired posts. `h_plat2025` shows how much steel a roof of this length needs.
- **Source:** `build_canopy` B:3843.

### 42. F9: every block carries the same cube, tank and aerial. Notice 3
- **Where:** skyline of `D/spawn_mound`, `D/spawn_crossing` (500-960, 60-160), `D/st_backdrop_row` (0-80, 173-215), (300-385, 160-190).
- **Wrong:** the same white cube with one black window, the same round tank, the same aerial, several times in one view.
- **Real:** `fe_11`: stair house with a steel stair and rail round the whole roof, lines for washing, one tank. Small blocks after 1995 have no tank at all.
- **Source:** `backdrop_kit.py:121` `water_tank`, `:144` `lift_hut`, `backdrop_parts`.

### 43. F11: the Higashi platform is too clean and too smooth. Notice 3
- **Where:** `HS/island_train` (0-960, 0-300), blank dark wall (640-960, 90-400).
- **Wrong:** one solid navy post, a smooth tray ceiling, a concrete floor, and a windowless dark wall along the whole second track.
- **Real:** `h_plat2025`: cream H posts with a light-blue foot band and rust at the joints, exposed beams, purlins and corrugated sheet, a white drain pipe across the space, asphalt floor with a pale yellow tactile line, a green fence and houses in daylight behind it.
- **Source:** `StationBuilder.Higashi.Platform.cs`, `station_surfaces.py:118` `canopy`.

### 44. F8: balconies ignore the sun and are all one model. Notice 3
- **Where:** `D/st_lane_corner` (82-243, 83-185), (800-951, 137-184); `D/spawn_plaza` (720-840, 160-275).
- **Wrong:** always on the street side, at most 0.9 m deep, always the same open bars.
- **Real:** the balcony is on the south side, whatever the street does. `C_71`, `fk_12`: a closed parapet in another colour with an aluminium cap; `C_45`: steel frames for poles around it; `A_67` right: a polycarbonate roof over it.
- **Source:** `build_house` B:3224 (`Fs[0]`), `balcony` B:1241.

### 45. F1: no small houses, no narrow houses. Notice 3
- **Where:** all day views; count in the layout: 71 of 71 type A houses have two storeys and 7.5 to 8.5 m.
- **Wrong:** one roof line along every street.
- **Real:** `C_143`: one-storey tin and tile house beside new blocks; `fe_11`: two single-storey houses before a four-storey one; `C_71`, `C_31`: three storeys on 40 m². This mix of heights is the look of a small town in Saitama.
- **Source:** layout (`storeys` 2 everywhere), `storey_plan` B:3081.

### 46. F2 / F8: the foundation is a ruled band. Notice 3
- **Where:** `D/st_start` (0-245, 333-363); `D/gr_plaza_trees` (395-660, 225-243).
- **Wrong:** the same grey strip of 45 cm on every house, in the picture of the wall, sharp against the asphalt. The vents and the drip strip that the generator adds cannot be made out; no damp edge, no pipe, no drain cover at the foot.
- **Real:** `C_71`: fair-faced concrete with a drip flashing on top, green-black in the lower 10 cm; `A_42`: vents or a packer joint under the wall, drain covers and pipes at the foot. Old houses have 25 to 30 cm with iron grilles.
- **Source:** `build_house` B:3224 (`base` 0.45), `base_vents` B:3209, material Base = Mortar B:87.

### 47. F8: one canopy for all side and back doors. Notice 3
- **Where:** `D/st_lane_corner` (600-652, 210-218); `D/spawn_west` (652-695, 245-252).
- **Wrong:** the same thin slab, the same size over each side and back door, fixed to nothing one can see.
- **Real:** `A_4`: tin roof with a timber edge over the shutter; `C_49`: brown metal canopy with a gutter over the whole front; plastic hoods on two brackets, a strip of corrugated sheet, or nothing.
- **Source:** `door` B:961 (`canopy=True`), `entrances.py:146` `porch_roof`.

### 48. F10: the upper floor of the café is a blank billboard. Notice 3
- **Where:** `E/in_street` (220-840, 0-150) `b_cafe_yotaka`; `D/li_pref2`.
- **Wrong:** 12 m of bare render with two small windows 6 m apart, one unit and one pipe; the runs of dirt are two identical pairs under the sills. The front below is rich, the wall over it is from another building. A black band of 60 cm hides the joint.
- **Real:** `iw_2` bottom left, `iw_4` top left: the upper floor of a shop has its own order: a row of windows, a second sign, a small roof. `C_49`: string course, balcony, meter boxes.
- **Source:** `cafe_facade.py:186` `upper_floor`, openings in `cafe_geo.shell()`.

### 49. F11: flats without balconies behind the taxi rank. Notice 3
- **Where:** `IS/taxi_rank` (560-830, 110-290); `HS/north_plaza` (610-960, 45-330).
- **Wrong:** a slab with six window holes, no balcony, no stair, no slab line, no railing; in the forecourt of Higashi a pink-brown wall with equal holes stands 10 m behind the stairs.
- **Real:** `city_iwatsuki_003` (small picture), `h_north2019` left edge: flats at a station are nothing but balconies.
- **Source:** `StationBuilder.Plaza.cs:277` `BuildSurroundings`, `StationBuilder.Higashi.Plaza.cs:478` `HBuildSurroundings`.

### 50. F10: staff room and kitchen are painted boxes under good furniture. Notice 2
- **Where:** `E/in_staff` ceiling line (312-875, 0-37), unit (115-315, 0-97); `E/in_kitchen` (190-600, 10-45), unit (425-566, 41-103); `N/in_corridor`.
- **Wrong:** wall and ceiling meet in a knife line without a trim; the plaster over the kitchen tiles has no trace of steam or grease; the indoor units hang on the wall without a pipe trunk; door frames have no gap and no stop. The rooms are well furnished, the shell is not built.
- **Real (known, no photo):** a white trim at the ceiling, wall paper joints every 92 cm that lift at the ends, an ivory trunk from the unit to the outer wall, stainless sheet behind the stove, a yellow grease line above the tiles, ceiling boards with a hole pattern.
- **Source:** `Tools/world/cafe/cafe_geo.py`, `cafe_materials.py`.

### 51. F8 / F4: at night one lamp paints the whole wall orange. Notice 2
- **Where:** `N/st_lane_corner` (565-770, 190-300) `b_u2_c_034`; `N/li_home` (160-480, 200-400) `b_mound_blueroof`.
- **Wrong:** the lamp is a white square without a body, the wash is even over 4 m and has no cone and no shadow of the canopy or the hood below it.
- **Real:** `fe_02`, `fe_16`: a hard bright spot below the fitting, dark after 1.5 m, every pipe throws a long shadow.
- **Source:** `porch_lamp` in `buildings.py` and the baked lamps of `IwWorldBakeLights.cs`. The light level itself is not our matter, the fitting and its shadow casters are.

### 52. F9: the bell tower is not the bell tower of this town. Notice unknown, in no picture
- **Where:** read from the code only, `b_bell_tower` at (539, 42); no capture shows it.
- **Wrong:** an open frame on four posts with a floor and a railing halfway up.
- **Real:** `F9/bell_014`, `bell_007` (時の鐘): the lower half is a closed skirt of vertical boards that widens to the ground (袴腰), a low open belfry above it, a wide tiled roof with upturned corners and a finial. It is the town's emblem.
- **Source:** `build_bell_tower` B:3858.

## Per family: the one thing to fix first

| Family | Point | In one line |
|---|---|---|
| F1 | 1, 8, 45 | one box, two storeys, no lower roof, no tall ground-floor window |
| F2 | 5, 9, 11 | one render picture; marks that do not belong to the wall they are on |
| F3 | 27, 28 | rolls of the tiles and everything under the eave are missing |
| F4 | 2, 7, 18 | glass is a card by day, a picture by night, placed by dice |
| F5 | 12, 13, 22 | side walls, roofs and boards of the merchant houses |
| F6 | 15, 19 | brick mill and black pilotis |
| F7 | 4 | blind black shed |
| F8 | 14 | the services that make a Japanese wall are missing |
| F9 | 6 | black cardboard at 30 to 45 m |
| F10 | 48 | bare wall over a rich shop front |
| F11 | 3, 10, 20, 21 | neither station looks like itself; shops without names |

## The ten that look worst

1. `b_mound_boxhouse` (B, galvalume, `D/gr_lane_lot`): the largest blind wall next to a path the player takes.
2. `b_u2_c_034` (C, white panel, back side, `D/st_lane_corner`): lath patch, conduit, tongues, fenced door, all on one wall.
3. The Iwatsuki station front (`IS/plaza`).
4. `b_mlse_00` (B, galvalume, `D/spawn_west`).
5. `b_west_pharmacy3` (C, side wall, `D/st_junction`).
6. `b_bd_n_044` with `b_bd_n_045` (`D/st_backdrop_row`).
7. `b_rrw_00` (F, mosaic, pilotis, `D/st_railroad`).
8. The Higashi north shops (`HS/near/north_shops`).
9. `b_p6r_01` with `b_p6r_00` (A, twins, `D/spawn_crossing`).
10. `b_r122s_00` (A, first house on the left at the start, `D/st_start`); `b_u2_b_018` and `b_eastr_00` are close behind.

## The five that hold up best (each still has faults above)

1. `b_pref2_dollshop2` (D, `E/st_shop_doll`, `E/li_shopfront`): below the eave only. The modelled room with stepped dolls, folding screen and lamps stands comparison; side and roof do not.
2. `b_cafe_yotaka` (`E/in_street`): ground floor only; the upper wall is point 48.
3. `b_p6l_04` (A, `D/st_lane_corner` left): balcony, shutter boxes and tile roof give the only house that is right at first sight; the body is still a box.
4. `b_origin_garage` (C, `D/spawn_origin` 0-340): shutter, side door and siding belong together.
5. `b_p3_store` (C, `N/li_store`): room and light are right, the outside is silent (point 32).
