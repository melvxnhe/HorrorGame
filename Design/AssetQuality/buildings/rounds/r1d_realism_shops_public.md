# r1d: realism of shops, blocks, far town, café, stations (sceptic, 2026-12-25)

Angle: beside photographs of the real thing. Pictures: `/home/user/bq/out/r1d/` (`_f` = with the filter). Photographs: `/home/user/bq/ref/`. Work in progress until the last line says "finished".

## F5 shops (draft, in the order found)

- **Mirror writing on a door.** `b_origin_cream3` (snack bar house, 20 m from the start), day, 3 m from the door: the red notice 関係者以外立入禁止 is written backwards. `shops/b_origin_cream3_walk_day.png`, enlarged beside its mirror image: `z_mirror.png`. high (every reader of Japanese sees it at once; it proves "computer").
- **"Mortar" is architect's concrete.** `b_r122s_02`, `b_r122s_01`, `b_r122n_06` (layout: `mortar_grey`): formwork joints and rows of tie-cone holes, i.e. fair-faced concrete, on a tatami maker's and an electrician's shop. `shops/b_r122s_02_walk_day.png`.
- Mirror writing also on `b_p2se_07` (painter, main road of the doll shops): `z_mirror2.png`. Cause: `Tools/world/textures/door_textures.py` `_steel()` paints the notice into the picture of the door, `entrances.py` line 441 flips every second door.
- **Roof goes through the shop's sign.** `b_p2se_03` 青柳表具店: the verge of the roof cuts through the blade sign, first two characters of the name hidden, a loose rod in front of the third. `shops/b_p2se_03_walk_day.png`, `z_blade.png`.
- **Panes of closed shops are strips of five different windows on top of each other.** `b_r122n_11` 喫茶 松風, `b_r122n_08`, `b_lal_02`, `b_r122s_14`: in one pane curtain hem, wired glass, pebbled glass, then a row of upright grey bars and beige blocks. `z_cafewin.png`. Not the lab's fault: `bldg/shopkit.py` 230-237 (`_win_cell`), `bldg/machiya.py` 147 and `bldg/shophouses.py` 95, 107 still give `IW_Window_Dark` the places of the old 4 x 4 picture (0.012 to 0.238), but the new window shader reads whole numbers of 1/32 as "which room, which curtain" (`windows.py` `pane_uv`): one pane therefore runs through 7 different curtains and rooms. high
- **Ramen shop with the menu of a soba restaurant.** `b_p2nw_02` 麺処 かねこ: outside 中華そば つけめん 餃子, inside slips もりそば かけそば たぬき きつね 天ざる かつ丼 親子丼 冷奴, and the same list twice. `z_menu.png`.
- Mirror writing, third shop: `b_pref2_motoshop` (野辺モータース), `shops/b_pref2_motoshop_walk_day.png`.
- **Goods with the kind of thing written on them instead of a brand.** Pharmacy `b_west_pharmacy3`: 200 boxes printed のど / 栄養 / 消毒 / かぜ / 胃腸 in letters a third of the box high; doll shops: 五月 / 親王 on every carton. `shops/b_west_pharmacy3_walk_day.png`.
- Good: pent roof, tiles, brackets of the merchant houses; painted band signs with joints; awnings; shutters half open; convenience store front.
- **Sky through the wall of the old merchant houses.** At the end wall of the tiled lean-to the plaster stops short of the roof, a triangle of blue sky shines through: `b_p2nw_11`, `b_pref2_dollshop3`, `b_p2se_08` (3 of 4). `z_gap.png`.
- `b_p2nw_02` ramen: list of dishes three times side by side; no noren although open. `/home/user/bq/out/r1f/s1/ramen_a_day.png`

## F11 stations (draft)
- 岩槻 front: right half of the building is missing (real: 3-window wing + low wing with 4 windows + entrance in its end); ours has a grey concrete bicycle deck there. The way in is a wide orange stair under the main gable; real: dark opening in the end of the low wing, stair runs along the wall behind a slanted window. `station/iwa_eve_plaza.png` beside `ref/F11/i_2022.jpg`, `i_east2020.jpg`.
- 岩槻駅 in big glowing white letters on the gable; the real one has small grey metal letters 岩槻駅 東口 by the entrance and nothing on the gable. `station/iwa_eve_front_8m.png` / `ref/F11/i_2022.jpg`
- 岩槻 hall too low: floor 7.5, ceiling 10.7 = 3.2 m (`shell_iwatsuki.py` line 10). Photograph `ref/F11/i_gate2025.jpg`: gate opening (2.7 m) : ceiling = 300 : 490 px, so about 4.4 m. Ours 333 : 400 px. Looks like an underpass.
- 岩槻 hall walls neutral grey instead of warm cream: 72/75/73 against 179/159/140 (red to blue 0.99 against 1.28); no light scallops of the downlights on the wall. `station/iwa_eve_passage_gates.png`, `iwa_eve_hall_mid.png`.
- Good: ceiling strips, round lamps, two-tone floor, dado, upright panels, tall black windows are the real hall.
- 岩槻 platforms: rusty beams and pale concrete floor; real (`ref/F11/i_plat2017.jpg`): clean cream steel, floor of nearly black asphalt, stair cheeks in stainless steel. `station/iwa_eve_island_empty.png`. middle
- 岩槻 paid side: 15 x 19 m bare hall with one wall of posters; real one full of light lines, advertising, shop. `station/iwa_eve_paid_concourse.png` low
