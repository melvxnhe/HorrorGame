# Café fixes for review C1, Reviewer B (Design/PhaseC/reviews/REVIEW_C1_B.md)

Date: 2026-12-11. Worker: café modeller.
- I ran no Unity process (a bake was running) and no git write command. I did not edit `docs/` or the layout JSON.
- Blender and Python work used the bpy venv.
- Offline compile: `TMPDIR=/tmp/cc_cafe bash Tools/game/compile_check.sh all` exits 0 with no errors (Game, Game.Editor). It was run after the last C# change.
- `python3 Tools/check_secrets.py` prints OK (6647 files).

Build, run last:
```
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures --preview   # textures were built earlier in this pass
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures             # final content after the sensor-trigger change
```
- The textures (`Tools/world/textures/cafe.py`, 97 cells, about 17 s) were rebuilt earlier in this pass. The texture script has not changed since.
- The build now runs the clearance check itself and logs `[clearance] OK (0 failing checks)`.

## 1. Blocker D1: the night route and the space in front of the doors

**New checker:** `Tools/world/cafe/cafe_clearance.py`.
- It is run by `cafe_build.py` after the content is written. You can also run it alone: `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_clearance.py --png`. It exits 1 on any FAIL.
- It writes `Captures/world/cafe_clearance.png`: green where a 0.9 m path is possible, red for obstacles, yellow for route points.

**What it does:**
- It rasterizes, at 2.5 cm cells, everything that stands in the player capsule's height band (0.30-1.80 m above the local floor):
  - chunk polygons (but not `Small_*` objects, which have no collider);
  - box colliders of the solid kits (hinged and sliding doors, drawers, the save bench, auto-door leaves, chairs, A-board, caution sign, shutters, のぼり);
  - the two layout olives;
  - the gate post.
- Clearance is a Euclidean distance transform. A "w m wide path" exists where clearance ≥ w/2. Rasterization is conservative, so a cell counts as blocked if any obstacle comes within 0.71 of a cell of its centre.

**Its three checks:**
1. **Night route** (the room doors open, cabinet doors shut): staff door → corridor → back door → yard → side passage → gate → street. It needs **0.90 m**, and **0.80 m** in a leg that passes through a door opening.
2. **Door fronts:** for every door and every side a player stands on, a zone 0.9 m deep × (opening − 2 × 5 cm) with the doors closed.
   - The 5 cm jamb strips are wall-face space (keypad, switch plate).
   - A door's own leaf is not counted as an obstacle in front of itself.
   - The auto doors are checked in the evening dressing, because at night they are behind the shutter.
3. **Wall-hung items:** boxes on the same wall face must not interpenetrate. This is the overlap test D2 asked for. A ≤ 4 mm plate on a backing is allowed.

Guest/staff routes in the evening dressing are reported as INFO only.

**Result now:** all checks pass.

| Night route leg | Widest | Need |
|---|---|---|
| staff door → corridor (switches) | 0.82 | 0.80 (door opening) |
| corridor → corridor at the back door | 0.92 | 0.90 |
| corridor → yard through the back door | 0.87 | 0.80 (door opening) |
| yard → yard mid | 1.02 | 0.90 |
| yard mid → side passage | 1.02 | 0.90 |
| side passage (3 legs) → street | 1.17 / 1.18 / 1.27 | 0.90 |

All 22 door-front zones are clear (staff, kitchen, staff-room, back, WC, accessible WC, toilet lobby doorway, pantry, inner and outer auto doors, side gate, upper door on the landing). The wall-hung check finds 39 items on 11 faces and 0 interpenetrations.

INFO only, from the evening walk-through:
- entrance → order point 0.87 m (the 1.0 m outer door opening);
- order → back half 1.65 m;
- floor → toilets 0.72 m (the 0.8 m lobby doorway);
- bar aisle → staff door 0.72 m.

**Changes that made it pass:**

**Corridor:**
- Nothing stands on the floor or hangs into the 1.10 m.
- The mop sink is now an outdoor sink with a bucket in the yard (x 2.9-3.5, under the stair).
- The corridor's extinguisher is on a bracket on the staff-room front wall, by the door (x 6.25), with its 消火器 sign.
- The floating back_door sign quad in the doorway is gone; the door kit carries the sign.
- The keypad is on the wall face.

**Staff door:**
- Widened to a 0.96 leaf in a 0.98 opening (x 3.62-4.60), `swingBothWays`.
- The open leaf leaves 0.95 m of corridor.

**Kitchen door:**
- Now a **sliding** door (`Cafe_Door_Slide`, DoorSliding) on a top track on the corridor face.
- It parks towards the back door, along the wall.

**Staff-room door:** swings into the staff room.

**Back door:**
- The opening is widened to **x 3.62-4.62** (0.96 leaf).
- It is hinged on the NE jamb and opens out into the yard, away from the route to the side passage.
- Was: 0.86 leaf in x 3.70-4.60, which left 0.72 m beside the open leaf.

**Yard:**
- The bin enclosure is replaced by a low garbage stocker against the block wall, 0.42 m deep (y 15.10-15.52). This leaves 1.07 m to the café wall.
- The external stair hangs above the route.
- Its landing is on knee braces from the wall, so it has no posts in the yard.

**Other door fronts** (these were real clashes the checker found):
- **WC lobby basin:** the counter is now 0.34 m deep (x ≤ 8.30). It used to reach into the WC door.
- **Accessible WC:** the grab rail now starts at y 12.85, past the door's 0.9 m.
- **Pantry:**
  - The pantry wall moved back to y 13.05; it is a reach-in 食品庫.
  - The spice shelves are 0.18 m deep.
  - This leaves 0.9 m between the pantry door and the side of the 2-door fridge.
- **Inner auto door:**
  - The window-counter stools now start at y 3.0, spaced 0.75 apart. The first stool used to stand in the door's front.
  - The plant by the door became a small pot on the counter end.
  - The umbrella-bag stand and the umbrella stand moved beside the door paths.
- **Side gate:** olive 2 moved to local (11.76, −0.58). This is in `cafe_common.OLIVE_2`, used by `cafe_layout.py`, **which I did not run** (see run order).
- **Upper-floor door:** the landing is 1.08 m deep (y to 15.12), so the door has 0.9 m in front and its outward swing clears the railing. It was 0.80 deep.

**Limits of the check:**
- It is 2D: one height band per floor (the landing gets its own raster at FLOOR2).
- The checker models the olives as r 0.30 (the pot and lower foliage). The layout canopy radius of 0.35 brushes the 5 cm jamb strips at 1.0-1.35 m height.
- The stair foot itself (x 0.3, under the treads) has about 0.7 m of headroom-free approach. It is not on the route.

## 2. Per finding

| Finding | Status | What changed (files) |
|---|---|---|
| **A1** (no action) | n/a | Seat count is still 44. The window stools were respaced (6 stools, y 3.0-6.75). |
| **A2** booth tables | **fixed** | 0.6 × 1.3 tables centred at `BOOTH_Y` 9.62 with 2 pedestals; table-top items and booth pendants follow (`cafe_common` BOOTH_*, `cafe_geo` floor section). |
| **A3** missing items | **partly** | **Added:**<br>- ice machine; cups and lids area (lids and sleeves y 5.42-5.84); bar hand basin;<br>- kitchen floor drain and grease-trap lid;<br>- umbrella-bag stand; QR / payment sticker on the inner door (`cafe_kits` `IW_Cafe_Extra 'qr'`);<br>- front clock lowered to z 2.6; 5 different framed pictures;<br>- first-aid box; paper-cup boxes.<br>**Not added:** separate dishwasher soiled and clean tables. The 3-bowl sink beside the dishwasher is the soiled side; there is no room for a clean table between the pantry and the dishwasher.<br>Files: `cafe_geo`, `cafe_kits`. |
| **A4** fake upstairs door | **fixed** (deviation) | **The stair:**<br>- An external steel stair runs along the back wall into the yard: 18 risers of 0.224 m, 17 treads plus riser plates, stringers, handrail.<br>- It reaches a landing at FLOOR2, **above the back door** (x 4.40-5.70), not at x 8-9.5 as suggested. That place keeps the stocker and the route clear, and the stair foot sits at the NE end.<br>**The upper door:**<br>- Locked `Cafe_Door_Upper` (`cafe_door_upstairs`) in a steel frame.<br>- 事務所 signs beside it and on the NE block wall at the stair foot.<br>- A bulkhead lamp box.<br>**Removed:** the corridor door and its upstairs sign, and the office sign on the SW wall.<br>The hood duct became a rooftop cowl.<br>Files: `cafe_geo.outside()/stair()`, `cafe_place`, `cafe_kits.door_back`. |
| **A5** tray return | **fixed** | **The return station** at the bar end (cabinet x 2.48-2.98, y 6.5-7.15):<br>- liquid / ice bin;<br>- 3 sorted slots with signs (`ice`, `trash_sort`);<br>- back panel to 1.27.<br>The condiment station keeps water, glasses, おしぼり and newspapers (`cafe_geo`). |
| **A6** switches / checklist | **fixed** | **Switches:** the 3 switches and their backplate are in the corridor, on the x 4.70 face (y 10.80-11.10, z 1.19). They are off at night.<br>**Closing list:** the clipboard hangs in the corridor at (4.70, 11.33).<br>Files: `cafe_geo` joinery, `cafe_place`. |
| **A7** floating plaque | **fixed** | Plaques hang on a chain from the door head at (11.0, 0.24, 2.29), outside the leaf path (`cafe_place`). |
| **B1** ceiling services | **fixed** | **Cassette AC:** 2 cassettes hung in the front soffit, (4.6, 2.65) and (8.7, 2.65); 1 flush in the back, (7.2, 8.9).<br>**Split units:** above the kitchen fridge and above the staff-room desk.<br>**Detectors:** 8 guest/kitchen/staff detectors with a red LED.<br>**Also:** 4 speakers, emergency lights in the guest ceiling and the corridor, rooftop cowl.<br>Files: `cafe_geo` helpers `cassette`, `split_ac`, `detector`, `speaker`, `emergency_light`. |
| **B2** sample window | **fixed** | **`samples()` rewritten:**<br>- riser deck to 0.8;<br>- glass tiers at 1.1 and 1.38 on brass brackets;<br>- 15 replicas (parfait, sandwich, hot cake, float, morning set, …) with price cards `card_1..16`.<br>The photo-menu cells are redrawn as food illustrations, and their labels fit (`textures/cafe.py`). |
| **B3** empty surfaces | **fixed** | **Tables:**<br>- every chain table has a 卓上POP (`pop_soda`, both faces), a napkin holder and sugar;<br>- booths and siphon seats have a sugar pot, a menu stand and a bud vase (no ashtrays).<br>**Bar:**<br>- cups on the cup warmer, a tamper mat, lids and sleeves;<br>- auto change machine, card terminal, receipt printer;<br>- allergen stand at the register.<br>Files: `cafe_geo` helpers `table_pop`, `napkin_holder`, `sugar_pot`, `bud_vase`. |
| **B4** cup wall, water | **fixed** | **Cup wall:** 28 cups in 5 ceramic materials (`IW_Cafe_CeramicCream/Cobalt/Green/Brown` + white) on the siphon shelves, plus a shelf at 2.15.<br>**Water service:**<br>- 2 stainless pitchers at y 8.95 / 9.12;<br>- おしぼり warmer on the back bar (x 0.25-0.58, y 7.32-7.66), and おしぼり at the condiment station.<br>Files: `cafe_geo`, `cafe_materials`. |
| **B5** ice machine, hand sink | **partly** | **Done:**<br>- Under-counter ice machine front (x 1.57-1.6, y 5.1-5.6) with a louvre and a green LED.<br>- Bar hand basin (x 0.3-0.6, y 6.45-6.75) with tap, soap and towel box.<br>**Not done:** the ice scoop holder.<br>File: `cafe_geo`. |
| **B6** fire equipment | **fixed** | **3 extinguishers, each with a 消火器 sign (`fire_ext` cell):**<br>- guest, on a stand at (10.0, 1.3);<br>- kitchen, by the range (3.36, 10.79);<br>- the corridor's, on a bracket on the staff-room front wall by the door (x 6.25).<br>The loose one on the corridor floor is gone.<br>The exit pictogram is redrawn as the JIS-type figure with the doorway, green ground (`textures/cafe.py`). Files: `cafe_geo` `extinguisher()`. |
| **B7** summer / street dressing | **fixed** | **Street:**<br>- 2 のぼり (`Cafe_Nobori_Morning`, `Cafe_Nobori_Soda`, open scenes, box colliders);<br>- 氷 flag (`Cafe_KoriFlag`);<br>- 風鈴 at the 風除室 (`Cafe_Furin`);<br>- printed awning valance 「珈琲・軽食・モーニング」.<br>**Inside:**<br>- TV in the sofa corner (`IW_Cafe_TV`, night_off; a generic baseball frame, no logos);<br>- pink rotary phone on the siphon counter (`IW_Cafe_PhonePink`).<br>Files: `cafe_kits`, `cafe_geo`, `cafe_place`, `GameAssembler.Cafe.cs`. |
| **B8** staff paperwork | **partly** | **Done:**<br>- 食品衛生責任者 plate (`hygiene_mgr`) by the permit;<br>- allergen chart at the register;<br>- 身だしなみ uniform poster in the staff room;<br>- 連絡ノート on the desk.<br>**Not done:** the delivery/order binder. |
| **B9** plates behind cups | **fixed** | 営業許可証, 食品衛生責任者 and 防火管理者 are on the 風除室 SW wall (x 11.792, y 0.55 / 1.2). The knee-height 禁煙 plate is dropped (the door vinyl says it). |
| **C1** all typeset | **fixed** | **Font:** Klee One (SIL OFL), with `Tools/world/textures/fonts/KleeOne-OFL.txt`. Used only to bake textures.<br>**Hand-chalked / hand-filled with it:**<br>- the A-board (white, yellow and pink chalk, a drawn cream-soda glass);<br>- the summer POPs;<br>- shift-board entries (grid printed);<br>- 忘れ物リスト; fridge-log values;<br>- the shift board's note line.<br>File: `textures/cafe.py`. |
| **C2.1** KISSA | **fixed** | 「COFFEE HOUSE since 1979」. |
| **C2.2** 見本 | **fixed** | **Permit:** the real certificate fields with invented values, no 見本 stamp. The address is the district and chōme only (WORLD.md).<br>**Newspaper:** the masthead has no 「見本・架空」. |
| **C2.3** trash schedule | **fixed** | 「回収業者 月・水・金 朝8時までに裏のストッカーへ／段ボールは木曜」. |
| **C2.4** shift board vs お盆 | **fixed** | **Normal hours** are 7:00-21:00 (L.O. 20:30); 早 6:30-15:00, 中 10:00-19:00, 遅 14:00-21:45.<br>**お盆** (13-16) is 10:00-19:00 with short shifts **A 9:30-15:00 / B 13:00-19:45**. No 遅 on those days.<br>The transcript in `cafe_place` matches. |
| **C2.5** closing order | **fixed** | 13 steps ending 「… シャッター → 消灯 → 警備セット → 裏口施錠」 (texture and transcript). |
| **C2.6** マスター | **fixed** | 「〜昔ながらの一杯〜」. |
| **C2.7** 甘味 | **fixed** | 「デザート」. |
| **C2.8** °C | **fixed** | ℃ everywhere (fridge sign, fridge log). |
| **C2.9** 多目的トイレ | **not changed** (optional) | Kept 「多目的トイレ」, as the review rates it fine. |
| **C2.10** order slip | **fixed** | It is now the chain-counter receipt 「お呼び出し番号 5」. |
| **D1** back-door route | **fixed** | See section 1. Files: `cafe_clearance.py` (new), `cafe_build.py`, `cafe_common`, `cafe_geo`, `cafe_kits`, `cafe_place`, `cafe_layout.py` (olive constant only). |
| **D2** staff-room wall | **fixed** | **West wall**, left to right, with gaps:<br>- time clock (y 10.76-10.96) and card rack (y 11.04-11.44);<br>- the door (y 11.55-12.40);<br>- shift board (y 12.55-13.17);<br>- uniform poster (13.4).<br>**Elsewhere:** the notice board is on the toilet-side wall (x 7.84) above the save bench; the mirror is on the front wall on a backing plate. The fire notice duplicate is removed.<br>The wall-overlap test is part of the checker: 0 clashes. |
| **D3** small intersections | **fixed** | - gas_check sign moved to x 2.25;<br>- toaster at x 1.9-2.35, microwave on a wall shelf (x 1.95-2.5, z 1.6), so the pass window is clear;<br>- kitchen bin at (3.2, 12.92);<br>- the umbrella leans on the coat rack (`rod`).<br>The fridge left door is still static (the review's note stands). |
| **D4** downlights | **fixed** | `down_01..12` are **Spot** lights: 80°, range 4.5, intensity 0.8, at z 2.93, pointing down, Baked.<br>`window_1..3` are Spot 110°, range 3.2, intensity 0.5.<br>Tune against the walk mean after the bake (see section 5). |
| **D5** corridor / 風除室 light | **fixed** | **Corridor:**<br>- motion-sensor light `cafe_corr_sensor`: Realtime Spot, 110°, range 3.2, intensity 0.7, hard shadows;<br>- fixture kit `Cafe_Fixture_Sensor` (`fix_corr_sensor`, its lens is `IW_Cafe_LightSensor`, night_off);<br>- trigger box over the whole corridor (`SensorZone_cafe_corr_sensor`, delay 1.2 s);<br>- off at night until game logic switches it (request R1).<br>**風除室:** a `vestibule` Baked Spot (90°, 0.4) with a downlight disc.<br>Files: `cafe_place.lights()`, `GameAssembler.Cafe.cs`. |
| **D6** CCTV | **fixed** | **Domes:** 3 dome cameras with LEDs, at the register (2.9, 2.6), the entrance (11.0, 2.2) and the back half (6.0, 8.0).<br>**Monitor:** a staff-room monitor with a 4-split frame (`IW_Cafe_Monitor`, always emissive, `extra/cctv` cell). |
| **D7** sightlines | **n/a** (noted) | The newspaper rack that closed the SW aisle is gone (a pocket on the condiment end panel). The dark corners stay as intended. |
| **D8** door → order route | **fixed** | The two-tops moved back to y 3.4 / 5.6 (`cafe_common.TWO_TOPS`). The first window stool is out of the inner door's front. |
| **D9** stools | **fixed** | Seat 0.68-0.72, foot ring 0.29-0.31. A window-counter foot rail at x 11.42, z 0.25, with posts. |
| **E1** names | **pass**; lead action | The mark has no stars (bird and crescent only). The nationwide Tabelog check for 「よたか珈琲」「喫茶よたか」 is for the native check (R3). |
| **E2** | pass | The new font is credited (section 4). |
| **E3** | pass | No translations were added. |
| **F1** clock-face mark | **fixed** | **The mark:**<br>- a filled nightjar silhouette, off-centre (lower left);<br>- one wingtip breaks the ring;<br>- a large crescent behind it;<br>- nothing at 12, 3, 6 or 9.<br>It is used in every cell (fascia, stand, vinyl, menu, blade).<br>**Projecting sign:** a **vertical** 突き出し看板 (box x 11.83-11.99, y −0.64..−0.17, z 3.95-5.32, two brackets). Both faces read よたか珈琲店 vertically, with the small mark at the top.<br>Files: `textures/cafe.py`, `cafe_geo.shell()`. |
| **F2** brown upper floor | **fixed** | **Texture:** a new `Cafe_Mosaic` exterior tile (ivory, per-tile jitter, grey grout, normal map). `IW_Cafe_ExtMosaic` uses it with smoothness 0.45, tiling 1/0.6.<br>**Walls:** the NE, SW and back walls are split at FASCIA1 (plaster below, mosaic above). An aluminium drip band at FLOOR2 runs on all 4 faces.<br>Files: `textures/cafe.py`, `cafe_materials`, `cafe_geo.shell()`. |
| **G1** awning | **fixed** | Valance print 「珈琲・軽食・モーニング」 (2 quads, `IW_Cafe_Extra 'valance'`). |
| **G2** repeated art | **fixed** | 5 different pictures: print_1..3, a 1979 sepia photo and a coffee-origin map. A festival poster on the banquette glass faces out. A paper calendar on the 8月 page is in the staff room. |
| **G3** glass | **not mine** | Transparent glass (`CafeTransparentGlass`) is a lead / look decision (R2). |
| **G4** | keep | The order flow is unchanged. The pick-up moved to y 5.8-6.4 (lamp, number stands). |

## 3. Counts (build of 2026-12-11)

**Triangles:**
- World chunks: 23 948 tris in total.
  - Cafe_Shell 6182
  - Cafe_Props_Bar 6742
  - Cafe_Props_Floor 8368
  - Cafe_Props_Back 1412
  - Cafe_Outside 1244
- Kit pieces: 44 pieces, 4434 tris.

**Lights: 40.**

| Mode | Count | Which |
|---|---|---|
| Baked | 36 | **20 Spot:** down ×12, window ×3, booth ×3, vestibule, showcase.<br>**16 Point:** track ×4, siphon ×3, sconce ×2, floor lamp, toilet ×4, exit ×2. |
| Mixed | 3 | the 3 switch channels (`mixed_1..3`) |
| Realtime | 1 | `cafe_corr_sensor` |

Mixed in the café stays at 3.

**Interactables: 36.**

| Type | Count |
|---|---|
| DoorHinged | 14 |
| Inspectable | 6 |
| Drawer | 4 |
| PickupItem | 4 |
| LightSwitch | 3 |
| DoorSliding | 2 |
| AutoDoor | 2 |
| SavePoint | 1 |

**Props: 50 kit placements.**
- 30 chairs, 5 fixtures, 4 wet strips, 2 plaques, 2 のぼり, 2 shutters, A-board, 氷 flag, 風鈴, caution sign, fridge.

**Probes:** 219 light probes, 2 reflection probes.

**Material registry:** 102 entries.

## 4. Text for the lead's files

**CREDITS.md row:**

| Klee One (Regular) | https://github.com/google/fonts/tree/main/ofl/kleeone (upstream https://github.com/fontworks-fonts/Klee) | Fontworks Inc. (The Klee Project Authors) | SIL Open Font License 1.1 (`Tools/world/textures/fonts/KleeOne-OFL.txt`, "Copyright 2020 The Klee Project Authors", read 2026-12-11) | 2026-12-11 | Not shipped as a font: handwriting baked into the café sign/paper atlas textures (`Tools/world/textures/cafe.py` -> `Assets/Iwatsuki/Art/Textures/Cafe_*`: chalk A-board, summer POPs, shift board, 忘れ物リスト, fridge log; review C1-B C1) |

**DECISIONS.md rows** (IDs for the lead to assign, continuing after C-4):

| ID | Date | Decision | Reason / section |
|---|---|---|---|
| C-5 | 2026-12-11 | Café corridor light is a motion-sensor light: one **Realtime** Spot (110°, range 3.2, 0.7, hard shadows) with a trigger box `SensorZone_cafe_corr_sensor` (1.2 s delay), not a fourth Mixed light and not a reused switch channel. On in the open scenes, disabled at night until game logic turns it on. | The café is capped at 3 Mixed lights (all three are the switch channels). A reused channel would tie the corridor to a switch and keep its baked indirect light. A Baked light cannot toggle. Realtime, small range and hard shadows keep the cost to the corridor and stop light bleeding through the thin partitions (review C1-B D5). |
| C-6 | 2026-12-11 | The upper floor is reached by an external steel stair along the back wall, with its landing (x 4.40-5.70, 1.08 m deep) above the back door. The fake corridor door is removed. The kitchen hood duct is a rooftop cowl. | The corridor door could lead nowhere (review C1-B A4). Above the back door keeps the yard route and the stocker clear. The landing is 1.08 m deep so the locked upper door keeps 0.9 m in front (D1). |
| C-7 | 2026-12-11 | Café doors on the night route:<br>- staff door: 0.96 swing door (`swingBothWays`);<br>- kitchen door: sliding (`DoorSliding` on a corridor-face track);<br>- staff-room door: opens into the staff room;<br>- back door: 0.96 in a 1.0 m opening, hinged on the NE jamb, opening into the yard. | Keeps the 1.10 m corridor and the doorways ≥ 0.8 m clear with every door open (review C1-B D1; `Tools/world/cafe/cafe_clearance.py`). |
| C-8 | 2026-12-11 | Café walk-path clearance is checked by `Tools/world/cafe/cafe_clearance.py` on every `cafe_build.py` run.<br>- Night route ≥ 0.90 m (0.80 in a door opening).<br>- 0.9 m × (opening − 10 cm) clear on both sides of every door.<br>- No interpenetrating wall-hung boxes. | Review C1-B D1 and D2. Capsule r 0.3 / h 1.8. |
| C-9 | 2026-12-11 | At night all café switches start off. The three Mixed switch lights get bounce intensity 0 in the night scene, so the night bake writes no indirect light from them. Night light is only the exit signs (Baked 0.15). | Brief: night = closed and dark. Unity keeps a switched-off Mixed light's baked indirect light. |
| C-10 | 2026-12-11 | Upper floor in a new procedural ivory 1970s mosaic tile (`Cafe_Mosaic`) on all four faces above FASCIA1, with an aluminium drip band at FLOOR2. | Review C1-B F2: the floor-texture stand-in read as flat brown at dusk. CD§4 asks for a tiled 1979 building. |
| C-11 | 2026-12-11 | Garbage stocker (0.42 m deep, against the yard's block wall) in place of the bin enclosure. The mop sink is now an outdoor sink under the stair. | The enclosure closed the yard. The stocker leaves 1.07 m (review C1-B D1). |
| C-12 | 2026-12-11 | Café olive 2 moved to café-local (11.76, −0.58), was (12.35, …). | Keeps the outer auto door's and the side gate's 0.9 m fronts clear (review C1-B D1). Applied by `cafe_layout.py`. The footprint is unchanged. |
| C-13 | 2026-12-11 | Handwritten café text (chalk A-board, POPs, staff notes) uses Klee One (SIL OFL), baked into textures only. | Review C1-B C1. One free OFL font. |
| C-14 | 2026-12-11 | Café downlights are Baked Spot lights (80°, range 4.5, 0.8, pointing down) instead of Points. Window-counter lights are Spot 110°. | Review C1-B D4: Points at 2.95 m with range 3.0 barely reached the floor. Values to be tuned against the 23-24/255 walk mean after the bake. |

## 5. Run order for the lead (Unity, one process at a time)

```
python3 Tools/world/cafe/cafe_layout.py                              # re-applies the café patch: olive 2 moves (writes the layout JSON + NAMES.md, validates)
/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py       # only if the layout run changed anything it reads (it skips type "cafe")
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py         # optional: everything is already built; a rerun logs clearance OK
$PY Tools/world/layout/draw_map.py                                   # redraw map_topdown.png (I did not)
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch      # new materials: IW_Cafe_Extra/ExtraLit/TV/Monitor/LightSensor/Ceramic*/FoodBlue/PhonePink, Cafe_Mosaic
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch      # new FBX chunks + olive
Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch        # sensor zone, Realtime light, sliding doors, nobori colliders
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch   # then BakeNightBatch
# then the evening and night captures and Tools/walk_mean.py on the café walk (target low-to-mid 20s after the x1.3 gain)
```

**Expected FTF-CHECK lines:** as before, plus:
- `cafe: corridor sensor light (Realtime, id cafe_corr_sensor)`;
- night: `cafe: night starts dark (switches off)`.

The log line counts Realtime lights (1) and sensor zones (1).

If the café is too dark or too bright in the walk mean:
- scale `down_*` (0.8) and `track_*` (0.9) first;
- then `booth_*` (0.8);
- all of them in `cafe_place.lights()`.

## 6. Requests and open points

- **R1 (gameplay): a `MotionLight` component.** It should enable `cafe_corr_sensor` (a Light, disabled at night) about 1.2 s after the player enters `SensorZone_cafe_corr_sensor`, and switch it off about 20 s after they leave. The fields are in `cafe.json` `lights[].trigger`. The assembler already builds the trigger collider (layer 2, GamePersistentId).
- **R2 (look): transparent glass (G3).** If the storefront glass stays opaque, the lit interior is lost from the street. Please treat `CafeTransparentGlass` as needed for H19.
- **R3 (native check):**
  - a nationwide Tabelog search for 「よたか珈琲」「喫茶よたか」 (E1);
  - the new text: 営業許可証 fields, 回収業者 line, shift notes, the 13 closing steps.
- **R4:** add 埼玉地域新報 (the invented newspaper) to NAMES.md if it is not there. It is generated from the layout tool, which I do not own.
- **R5 (story):** the night must not fall on お盆 13-16 August, because the shift board shows short hours then. Or keep it as a deliberate hook.
- **Unity not run by me:**
  - The hinge and slide directions of the new doors (back door NE jamb, sliding kitchen door, the 0.96 staff door) are computed in the world's FBX convention. They are worth one look in the Editor.
  - The previews (`Captures/world/cafe_exterior_dusk/interior_front/interior_back/bar/staffroom/corridor/yard/plan.png`) show no clipping or floating props that I could find.
