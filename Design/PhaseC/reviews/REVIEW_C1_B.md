# REVIEW C1-B: café よたか珈琲店 (Reviewer B)

Reviewer B, 2026-12-11. Read-only review: no Unity process and no Blender build were run, and no file was edited other than this one.
Inputs I read:
- CAFE_DESIGN.md ("CD§"), RESEARCH_CAFE.md ("RC§") and reports/cafe.md ("REP§");
- `Tools/world/cafe/*.py`, `Tools/world/cafe/cafe_materials.py`, `Assets/Game/Content/cafe.json` and `GameAssembler.Cafe.cs` (skimmed);
- the 7 Blender previews `Captures/world/cafe_*.png`;
- the atlases Cafe_Signs, Cafe_Menu, Cafe_Paper and Cafe_Vinyl.

Coordinates are café-local (x 0 = NE end of the front, y 0 = front glass, z above FFL), as in `cafe_common.py`. The previews are
Cycles CPU renders, not Unity. Light levels and glass therefore still need checking in the Editor.

Severity:
- **blocker**: breaks play or a hard rule;
- **major**: clearly visible, or a real café would never look or work like this;
- **minor**: polish.

## Verdict

The café is a strong first pass:
- The plan follows CD§3 closely, and all 44 seats are there.
- The hybrid story reads at once: the light-oak and charcoal chain front, then the velvet, beams and stained glass of the kissaten back.
- The menus and signs are mostly natural Japanese, and the night dressing (chairs up, shutters, wet strips) is correct practice.
- The rules are respected (see E).

Five things hold it back from looking like a real shop:
1. One navigation blocker on the player's night route.
2. A cluster of clipping props on the staff-room wall, which is the save room.
3. The logo reads as a clock. On a shopping street that says 時計店 (watch shop).
4. The upper floor is a flat brown box instead of a 1979 tiled building.
5. Things every Japanese café has are missing: ceiling-cassette AC, a fire extinguisher on the floor, an ice machine, おしぼり,
   table-top items, a real food-sample window and CCTV. Together this makes the interior read as a set, not a shop someone works in.

## Top 10 changes (highest gain first)

| # | Change | Finding |
|---|---|---|
| 1 | Clear the back-door approach in the corridor: move the mop sink, the extinguisher and the bucket | D1 (blocker) |
| 2 | Redraw the nightjar mark so it cannot read as a clock face; make the projecting sign a vertical name sign | F1 |
| 3 | Real facade material for the upper floor (own tile texture, on every upper face) | F2 |
| 4 | Untangle the staff-room west wall (time clock, card rack, shift board, notice board, mirror and fire notice overlap); move the fake "upstairs" door | D2, A4 |
| 5 | Ceiling-cassette AC units, smoke detectors, speakers and dome CCTV cameras in the guest ceilings; a CCTV monitor in the staff room | B1, D6 |
| 6 | Rebuild the 食品サンプル window: tiered shelves at eye level, 12-15 samples, price cards. Replace the photo-menu placeholders | B2 |
| 7 | Life on the surfaces: table-top items on every table, a cup wall behind the siphon counter, water pitchers, おしぼり warmer | B3, B4 |
| 8 | A working 返却口 with a liquid bin and sorted trash at the bar end; an ice machine; a bar hand sink | A5, B5 |
| 9 | Fix the downlights (points at 2.95 m with range 3.0 barely reach the floor); add a corridor light / sensor light | D4, D5 |
| 10 | Handwritten-style font for the chalk A-board, the summer POPs and the staff notes; summer street dressing (のぼり, 氷 flag, 風鈴) | C1, B7 |

---

## A. Match with the design document

**A1 (minor): zones and seats match.** Where: `cafe_geo.joinery()`, `cafe_place` chairs.
- Seat count: banquette 6, main floor 12 (4 two-tops and a 4-top), window 6, siphon 4, booths 12, sofa corner 4 = **44**, as in CD§3.1.
- Every zone exists. The plan changes in REP§6.1 are reasonable.
- Counter heights match CD§3 and RC§2.5:
  - staff work top 0.92;
  - raised guest ledge 1.07 (the design says 1.05; fine);
  - back bar 0.86;
  - siphon counter 1.0.
- Other dimensions:
  - doors 2.03-2.05 m;
  - ceilings 3.3 m at the front and 2.5 m at the back, with beams to 2.32 m;
  - chair seat 0.46 under a 0.72 table;
  - WC seat 0.44; basin 0.82.
- No action.

**A2 (major): the booth tables are too short for their benches.** Where: `joinery()` booths, `props()` `table2(... y=9.7, d=0.75)`.
- The benches run 1.84 m (y 8.70-10.54). The table covers only y 9.33-10.08.
- So the two seats at the aisle end have no table in front of them. The "4 seats" of CD§3.1 do not work.
- In the top-down plan (`cafe_plan.png`) each booth is a long bench with a small table pushed against the back wall.
- Fix, either of these:
  - Make the booth table `w=0.6, d=1.3`, centred at y 9.62, with 2 pedestals (`table2` with two `cyl` stems at y ± 0.4).
  - Or shorten the benches to y 9.24-10.54 (1.3 m, the right length for 2 people) and give the freed 0.5 m to the aisle.

  Keep the 1.2 m backs: they are good kissaten and good horror (cover).

**A3 (minor): items listed in CD§3, CD§8 and RC§ but not built.**
- the ice machine (CD§6 night audio needs it: "the ice machine dropping ice");
- the batch-brewer cups and lids area;
- the bar hand sink;
- the dishwasher soiled and clean tables;
- the floor drain and grease-trap lid in the kitchen (CD§3.2 "floor with a drain");
- umbrella bags;
- the shop's QR / payment stickers on the inner door (only `cashless` on the outer glass);
- the second wall clock in the back half (one is in the back half; the front one sits at 3.05 m, nearly at the soffit);
- framed prints: there are 6, but only 3 different images (`print_1`-`print_3` each used twice);
- the first-aid box (RC§7.5);
- paper-cup boxes stacked in the staff room (RC§7.5);
- floor lamp: present. Shift board: present.

Fix: add them in the B and D items below. Atlas cells that are generated but never placed (`ice`, `wifi`, `hours_short`, `wet_floor`,
`pickup_lamp`, `card_5`, `card_6`) already exist, so most of these are a `sign_quad` call each.

**A4 (major): the "upstairs" door leads into the staff room.**
- Where: `cafe_place.py` `cafe_door_upstairs` at x 4.678, y 12.72-13.55, on the corridor face of the X_CORR_E wall.
- The other face of that 0.12 m wall is the staff room, and it carries the notice board, the mirror and the staff fridge.
  There is no room for a stair. Any player who walks from the corridor into the staff room sees that the door cannot lead anywhere.
- The outside sign 「よたか珈琲店 事務所」 (`cafe_geo` at x 12.01, y 12.2) hangs on a blank wall. Behind that wall is the accessible WC.
- Fix: the usual Japanese answer for a 2-storey shop is an **external steel stair** (外階段) on the back wall into the yard:
  1. Add a steel stair to an upper landing door at x 8-9.5 on the back wall (y 14). Build it in `outside()` from `box` stringers
     and treads, about 15 treads at 0.2 m.
  2. Move the 事務所 sign to the foot of the stair.
  3. Give the corridor door a different sign, `倉庫` (storage). Keep it locked, or make it a 0.5 m-deep cupboard with a real hole
     in the wall. Then move the staff-room notice board off that span (see D2).

**A5 (major): the tray return is far from any washing point.**
- Where: `props()`, condiment station x 9.0-10.6, y 6.6-7.2 (moved there by REP§6.1).
- The 返却口 sits 7 m from the bar dishwasher (back bar, y 8.0-8.6) and needs a trip across the guest floor to reach the kitchen.
- In Japanese self-service chains the return is at the end of the bar, so staff can clear it from behind the counter.
- It also lacks the liquid bin and the trash sorting that every return station has.
- Fix:
  1. Move the tray-return shelf to the siphon end of the bar front (x 2.4-2.5, y 7.0-7.2, or a hatch at y 9.6-9.7 beside the bar
     flap), facing the floor.
  2. Under it, add a liquid / ice bucket (`ice` cell 「氷・飲み残しはこちら」) and three slots: 燃えるゴミ / プラ / 紙コップ.
  3. Keep the water, glasses and おしぼり where they are, as a self-service station.

**A6 (minor): the switch panel and the closing checklist face the guest floor.**
- Where: `cafe_switch_1..3` at y 10.528 and `cafe_closing_list` at (2.8, 10.54), both on the guest face of the y = 10.6 partition.
- In a real shop both are on the staff side.
- Fix: put the 3-switch plate inside the corridor just past the staff door (x 3.62 face, y 10.8-11.0, z 1.2). Staff arriving at night
  through the back door reach it there, and the player's night route becomes back door → corridor → switches, which is a nicer beat.
  Hang the clipboard in the bar aisle on the back-bar end panel, or in the corridor.

**A7 (minor): the 営業中 / 準備中 plaque floats.**
- Where: `cafe_place` `plaque_open` / `plaque_closed` at (9.95, 0.15, 1.98).
- That is 9 cm behind the fixed glass, hanging on nothing, and only 1-3 cm behind the outer leaf's path (leaf at y 0.08-0.12).
- CD§3.1 puts the plaque on the inner door.
- Fix: hang it on the inner leaf (a child of `Cafe_Door_Inner`, on the street face, z 1.5), or on a small chain from the door head
  `box(ext, 10.5, 11.5, 0.0, 0.2, 2.30, 2.38)`, outside the leaf's path (y ≥ 0.22).

## B. Realism: what a real chain / kissaten hybrid would have

**B1 (major): no air conditioning or ceiling services inside.**
- Where: `shell()` Int_Ceiling.
- In August a Japanese shop runs ceiling-cassette AC units (天井カセット形, a white 0.95 m square with 4 louvres) all day. RC§8 even lists
  their hum. There are outdoor units outside (2 on the wall, 2 on the roof), but none inside.
- Missing indoor equipment:
  - smoke and heat detectors;
  - ceiling speakers (background music);
  - emergency lights.
- Fix, as new `box`/`cyl` calls in Int_Ceiling (about 300 triangles):
  - Cassettes: 2 in the front soffit (z 3.0, below the charcoal, e.g. at (4.5, 4.3) and (8.6, 4.3)); 1 flush in the back plaster
    between beams (x 7.2, y 8.9); 1 wall-mounted split unit (0.8 × 0.25 × 0.3) high in the staff room and one in the kitchen.
    Material `IW_Cafe_PlasticWhite` with a dark louvre slot.
  - About 6 detectors, Ø 0.1 white discs. A tiny red LED (`IW_Cafe_LEDRed`) on each is a great night detail.
  - 4 speaker discs.

**B2 (major): the 食品サンプル window, the kissaten's signature on the street, is thin.**
- Where: `samples()`.
- Six primitives stand on one shelf at **z 0.6 (knee height)** in a 1.5 m box, and price cards exist for only 4 of them.
  Real windows show 12-20 replicas on 2-3 tiers, from about 0.8 to 1.5 m, at eye level, with a cool tube light. RC§9.4 #8 says
  "4 shelves, 0.9 × 0.45 × 1.6".
- The photo-menu cells (`photo_1/2`) are placeholder white ovals on coloured squares, and two labels are cut off at the right edge
  (「クリームソーダ（メロン/」, 「ナポリタン（サラダ付き）」).
- Fix:
  - Add glass shelves at z 0.85 and 1.2, and a stepped riser.
  - Place 14 samples. Reuse `samples()` shapes plus: parfait (tall glass, stacked spheres), mixed sandwich (3 wedges), hot cake
    (2 discs with a butter cube), coffee float, curry-free toast set, morning set (toast, egg in a cup, small salad).
  - Use all 6 price cards plus new ones.
  - In `textures/cafe.py`, draw simple top-down food illustrations (plate, spaghetti swirl, pudding silhouette, glass with green soda)
    in place of the white ovals. Shrink the label font so it fits the cell (measure the text width and scale down).

**B3 (major): empty surfaces. Nothing says people work and eat here.**
- Where: `props()`.
- In `cafe_interior_front.png` and `cafe_interior_back.png` every table is bare, the back bar carries only a few cylinders, and the
  register is three black boxes.
- Fix (all `Small_*`, so no colliders and cheap):
  - Every chain table: a 卓上POP (a 0.08 × 0.1 card in a stand, new menu cell 「夏のクリームソーダ」), a napkin holder, a sugar stick cup.
  - Every booth and siphon seat: a sugar pot, a menu stand, a glass ashtray **replaced** by a small bud vase (non-smoking since 2020).
  - Espresso machine: cups on the cup-warmer top, a milk pitcher in the rinser, a tamper mat.
  - Lids and sleeves beside the paper-cup stacks.
  - The register: model a small customer-facing auto change machine (自動釣銭機, a box with a coin tray and note slot, very common in
    chains since 2020) and a receipt printer.

**B4 (major): the kissaten cup wall and water service are missing.**
- Where: siphon corner, `props()`.
- Kissaten show a wall of mismatched cups and saucers on shelves behind the siphon counter, and staff bring water in a glass with ice
  from a stainless pitcher plus a おしぼり.
- The siphon side has 2 walnut shelves with 8 bean jars and nothing else. The front sign promises 「お水・おしぼりはセルフサービス」,
  but there is no おしぼり warmer or box.
- Fix:
  - Fill the shelves at z 1.4 and 1.85 (y 7.4-10.3) with about 30 cup-and-saucer pairs. Add 4 colour variants of `IW_Cafe_Ceramic`
    (cream, cobalt band, green, brown) so they read as a collection.
  - Put 2 stainless pitchers on the back bar at y 9.0.
  - Put a おしぼりウォーマー (0.35 × 0.3 × 0.3, white, with a small LED) on the condiment station and one on the back bar.

**B5 (major): ice machine and bar hand sink.**
- Where: bar strip.
- An ice machine is in RC§3.1 and CD§6 ("dropping ice now and then"), but there is only an ice-bin lid line (`IW_Cafe_Duct`, y 5.1-5.55).
- A separate drink-prep area normally also has its own small flowing-water hand basin. 保健所 practice is a hand basin in each
  prep area; a native or permit check can confirm this.
- Fix:
  - Under-counter ice machine (0.5 × 0.45 × 0.8) under the work top at y 5.1-5.6. Stainless front with a louvre and a small green
    LED. Also the sound source for the audio pass.
  - Ice scoop holder.
  - A 0.3 × 0.25 hand basin on the back bar at y 6.6 with a soap bottle and a paper-towel box.

**B6 (major): fire equipment is minimal.**
- Where: `props()` back.
- There is one extinguisher, a red cylinder standing loose on the corridor floor (4.55, 13.55), and it blocks the back door (D1).
- Japanese restaurants that use fire equipment must have extinguishers (rule since 2019). Each one sits in a stand or on a bracket
  with the red 「消火器」 sign above it.
- Fix:
  - 3 extinguishers on low stands: by the bar end at y 10.4 (guest side), in the kitchen by the door, in the corridor by the staff
    door (not at the back door).
  - Add a `fire_ext` cell (red, 「消火器」) to the signs atlas.
  - 誘導灯: the exit pictogram should include the doorway (the JIS pictogram, a public standard), green ground with a white figure.
    The current cell is a green figure on white plus a green panel, which mixes the two sign types.

**B7 (minor): summer and street dressing.**
- Where: `outside()`, `cafe_place`.
- Mid-August street-front details that are cheap and very Japanese:
  - a 「氷」 flag (white cloth, red 氷, blue waves; a generic design) on the A-board or a pole;
  - 2 のぼり (「モーニング」, 「クリームソーダ」, tall cloth on a pole with a water-filled base);
  - a 風鈴 at the 風除室;
  - a printed valance on the awning (「珈琲・軽食・モーニング」).
- Inside the kissaten half: a TV in the sofa corner, which in mid-August would show high-school baseball (no channel logos; a static
  emissive frame is enough). Optional: a generic pink rotary phone on the siphon counter, without any logo. Both are strong horror
  props (a TV left on, a phone that rings after closing).

**B8 (minor): staff-side paperwork.**
- Typical but absent items:
  - a 食品衛生責任者 plate (every 営業許可 needs a named holder; usually a small plate by the permit);
  - an allergen chart (アレルギー表 A4 by the register);
  - a uniform rule poster (身だしなみチェック) in the staff room;
  - a delivery/order binder;
  - a whiteboard for messages (連絡ノート on the desk).
- Fix: 3-4 new paper / sign cells and quads.

**B9 (minor): the 防火管理者 and 営業許可証 plates sit behind the back-bar cup stacks.**
- Where: `props()` `fire_manager` at (0.24, 3.2, 1.2) and `permit` at (0.24, 5.0, 1.25).
- In `cafe_bar.png` the paper cups stand in front of the fire-manager plate. Shops post these where customers can see them: by the
  register or at the entrance.
- Fix: move both onto the slat wall above the shelf at z 1.9-2.1 near y 2.6 (behind the register), or onto the 風除室 wall.
  The 店内全席禁煙 plate at (2.43, 5.0, 0.6) is at knee height under the ledge; move it to z 1.4 on the bar end panel, or drop it
  (the door vinyl already says so).

## C. Japanese text (a native check is planned anyway)

Overall the text is natural and idiomatic:
- the menu prices, the tax note 「表示価格は税込です（店内10%・お持ち帰り8%）」 and 「Aセット トースト・ゆで卵 ドリンク代のみ」;
- the closing checklist (「サイフォンのろ布を水に浸け冷蔵」 is correct practice);
- the hygiene notes and the shift board.

Nothing reads as machine translation. Points for the native check:

**C1 (major): everything is set in Noto Sans / Serif.**
- The chalk A-board (`aboard` cell) is a crisp typeset black panel. Real A-boards and summer POPs are hand-chalked in colour, and staff
  notes (shift board, 忘れ物リスト, 連絡) are handwritten or hand-filled. All-typeset print is what makes the set look digital.
- Fix:
  1. Add one OFL handwriting font (e.g. Klee One, Yomogi or Zen Kurenaido; Google Fonts, SIL OFL) and add a CREDITS.md row.
  2. In `textures/cafe.py` render these with it: the A-board in white, yellow and pink chalk with a small drawn cream-soda glass;
     the shift-board entries (keep the grid printed and the names and 早/中/遅 handwritten); 忘れ物リスト; the fridge-log values.

**C2 (minor): wording.**
1. `vinyl/glass_name`: "COFFEE & KISSA since 1979". "KISSA" is not usual romanisation. Use "COFFEE HOUSE since 1979" or
   "Kissaten since 1979".
2. `signs/permit`:
   - 営業許可証 shows 「（見本）」 twice and 「店舗 岩槻区本町」.
   - A real certificate reads: 「営業所所在地 さいたま市岩槻区本町○丁目○番○号」, 「営業者 株式会社よたか」, 「営業の種類 飲食店営業」,
     「許可番号 第○○○○号」, 「許可の期間 令和○年○月○日から令和○年○月○日まで」, and is signed 「さいたま市保健所長」.
   - Use invented numbers rather than 見本; the newspaper masthead's 「（見本・架空の紙面）」 has the same problem.
   - In-world disclaimers break immersion. NAMES.md already records that everything is fictional.
3. `paper/notice_board` 「ゴミ収集日 燃えるゴミ 月・木 / 資源 水 / びん・缶 金」 is a household schedule. A shop's waste goes to a
   contracted collector (事業系ごみ). Write 「回収業者 月・水・金 朝8時までに裏へ／段ボールは木曜」.
4. `paper/shift_board`: お盆 13-16 closes at 19:00, but 東 and (新人) still have 遅 (14:00-21:45) on the 13th, 14th and 16th.
   Either change those to 中 or 遅(短), or note it as intended (a story hook).
5. `paper/closing_list`: the order should end 「…シャッター → 消灯 → 警備セット → 裏口施錠」. Locking the back door comes last, after
   the alarm is set; step 11 locks the back door before step 12.
6. `signs/aboard` 「サイフォン珈琲 〜マスターの一杯〜」: if the old master left when the chain took over in 2019, who is マスター?
   Either the story keeps him (good hook) or use 「〜昔ながらの一杯〜」. Flag for the story writer.
7. `menu`: heading 甘味 suggests Japanese sweets (甘味処). A kissaten would write 「デザート」 or 「スイーツ」.
8. `signs/fridge_temp` 「冷蔵庫 10°C以下」: use the single glyph ℃, as Japanese signage does (the paper atlas mixes both).
9. 「多目的トイレ」 is fine. Newer installations (since 2021) often say 「バリアフリートイレ」 or 「多機能トイレ」. Optional.
10. `paper/order_slip` 「伝票 5番 2名様」 fits table service in the back half. For the chain counter it would be a receipt with
    「お呼び出し番号 5」. Decide which half the slip belongs to.

## D. Horror readability and level design

**D1 (blocker): the back door, the player's night route, is blocked.**
- Where: `props()` back:
  - mop sink `box(bk, 3.65, 4.15, 13.3, 13.78, 0, 0.45)`;
  - extinguisher `cyl(bk, 4.55, 13.55, r=0.08)`;
  - bucket `cyl(bk, 4.0, 12.9, r=0.15)`.
- Corridor clear width is x 3.60-4.70. In the band y 13.3-13.8 in front of the back door (opening x 3.7-4.6), the free gap is
  x 4.15-4.47 = **0.32 m**.
- At y 12.75-13.05 the bucket leaves x 4.15-4.70 = **0.55 m**.
- The player capsule is 0.6 m wide (`GamePlayer.radius = 0.3`), and Int_BackProps keep their MeshColliders. The mop sink is
  0.45 m high, above the 0.3 m step offset.
- The player cannot reach the back door. REP§6.7 makes it the night way in and out.
- Fix:
  1. Move the mop sink into the kitchen corner (x 0.25-0.75, y 12.2-12.7, beside the pantry), or to the yard as an outdoor
     washing sink.
  2. Hang the extinguisher on a bracket at x 3.62 face, y 11.0, z 0.6 near the staff door.
  3. Put the bucket in the mop-sink corner.
  4. Keep 0.9 m clear in front of every door. Ideally add an automatic check to `cafe_build.py`: a 2D capsule sweep from
     each door to the next.

**D2 (major): clipping on the staff-room west wall (the save room).**
- Where: `props()` back and `cafe_place`. Everything sits on the plane x = 4.82:
  - time clock y 12.10-12.30, z 1.20-1.45, 0.14 deep;
  - card rack y 12.35-12.75, z 1.0-1.6;
  - shift board (kit) y 11.94-12.56, z 1.25-1.71;
  - notice board y 12.64-13.26, z 1.25-1.71;
  - mirror y 12.80-13.20, z 1.1-1.8;
  - 防火管理者 sign y 11.84-12.16, z 1.67-2.03.
- The clock pierces the shift board. The card rack and the mirror sit inside the boards' footprints, and the fire sign is half
  under the board. This is the room the player rests in and reads from.
- Fix: lay the wall out left to right with a 0.1 m gap between items:
  1. the time clock and card rack at y 11.95-12.45;
  2. the shift board at y 12.55-13.17;
  3. the notice board on the back wall above the bench, or on the toilet-side wall (x 7.84) above the save bench;
  4. the mirror by the lockers (back wall, x 5.5) or on the corridor side;
  5. the fire notice above the door.

  This also frees the span for A4. Add a simple overlap test in `cafe_build.py` over all wall-hung boxes on the same plane.

**D3 (minor): smaller intersections and blocks.**
- `gas_check` sign `(3.0, 10.67, 2.3)` sits inside the hood duct `box(j, 2.8, 3.0, k0, k0+0.3, 2.2, 2.5)`. Move it to x 2.2.
- The toaster oven (z up to 1.18) stands right behind the pass window (sill 1.05, x 0.9-1.8) and blocks it. Shift the toaster and
  microwave to x 1.9-2.5, or lower the cold-table appliances to the shelf below.
- The kitchen trash at (0.5, 12.5), r 0.2, stands in front of the pantry door (y 12.8). Move it to (3.2, 12.6) or under the sink end.
- Kitchen fridge left door: the hinge at y 10.82 swings into the cold table. Harmless while it is a static prop. If it ever becomes
  interactable, mirror the fridge (doors facing +x, hinges outward) or swap it with the cold table.
- The forgotten umbrella stands upright on its tip, free (`cyl(bk, 5.15, 12.6, ...)`, visible in `cafe_staffroom.png` as a green
  cone). Lean it about 15° against the wall, or hang it on the coat rack.

**D4 (major): the downlights probably do not light the floor.**
- Where: `cafe.json` `down_01..12`: Point, range 3.0, mounted at z 2.95 (3.13 world).
- In Unity a point light's falloff reaches 0 at its range, so the floor under each can gets almost nothing directly. Half of each
  light's output goes into the charcoal ceiling.
- The same pattern holds for `window_1..3` (2.2 m, range 2.8): fine for the counter, weak on the floor.
- Fix: make the downlights **Spot** lights (angle about 70°, range 5.0, pointing down), or Baked area lights 0.15 × 0.15 per §10.3.
  Then tune against the 23-24/255 walk mean in the first bake. This matters before the bake that is running now is judged.

**D5 (major): there is no light at all in the staff corridor or the 風除室.**
- The corridor (x 3.6-4.7, y 10.66-13.8) has only `exit_back` (intensity 0.15). It is the route between the back door, the kitchen,
  the staff room and the floor, and the night entrance. At night it will be near black, except for the exit sign.
- That can be good horror, but it must be a choice. A real corridor has a ceiling light, often a motion-sensor bulkhead (人感センサー).
- Fix: add a fixture in the corridor ceiling (y 12.2) on switch 3, or a separate sensor light. A 1-2 s delay before it clicks on is
  a strong, cheap scare, built from existing LightSwitch logic plus a trigger.
- Add one small baked light in the 風除室 (2,700 K downlight) for the evening scene.

**D6 (major): CCTV.**
- Every Japanese chain store has dome cameras over the register and the entrance, and a monitor in the office.
- For a horror game this is a gift: a 4-split monitor in the staff room (an emissive quad on the PC screen, a static image now,
  live later), and the red LED of the dome cameras visible at night.
- Fix:
  - 3 dome cameras: register y 2.6, entrance (11.0, 2.2), back half (6.0, 8.0). Each is a hemisphere `sphere(... zcut)` in
    `IW_Cafe_PlasticBlack` with a LED.
  - Give the desk monitor a `Cafe_Monitor` emissive material with a split-screen texture cell.

**D7 (minor): sightlines.**
- Good:
  - From the front door the eye goes across the bright chain front to the dark beams and amber pendants at the back. This is the
    right gradient.
  - The 1.2 m booth backs and the condiment station's 1.6 m back panel give cover and occlusion.
  - The staff door with its ribbed-glass panel is a good silhouette window.
- Dark corners to plan on purpose: the sofa corner (only the floor lamp, off at night), the toilet lobby entrance at x 9.7-10.5
  facing the sofa corner, and the pantry (no light).
- Pinch point: the way from the main floor to the sofa corner along the SW side is closed by the newspaper rack (x 10.65-11.05,
  y 6.78-7.15), which leaves 0.28 m to the window counter. Players must go around via x < 9. Either is fine; just know it.

**D8 (minor): the route from the door to the order point crosses the banquette chairs.**
- Customers enter at the SW corner and walk NE along the front to the queue start at the bar (x 3, y 2).
- The band between the banquette chairs (back edge y ≈ 1.85) and the first row of 2-top chairs (front edge y ≈ 2.25) is about
  0.4 m. There is no clear 1.2 m route (RC§2.5).
- Fix: move the 4 two-tops back by 0.4 m (y 3.4 / 5.6; the chairs at 5.6 + 0.52 still clear the condiment zone at x ≤ 7.4), or
  push the banquette tables 0.15 m closer to the bench.

**D9 (minor): stool heights.**
- The window and siphon counters are 1.0 m and the stools are 0.66 m: a 0.34 m gap. The comfortable rule is counter − 0.28.
- Raise the seats to 0.72 (`cyl(fl, x, y, 0.68, 0.72, ...)`) and the foot ring to 0.30.
- The window counter has no foot rail. Add a 0.25 m black steel bar under it.

## E. Rule checks

**E1 (pass, minor note): real business names and logos.**
- Every name is invented and NAMES.md is updated. 岩槻区本町 is a real public place name, which is allowed.
- The newspaper 埼玉地域新報 does not match the real 埼玉新聞.
- The mark has no resemblance to the big café brands (Starbucks' round siren, Doutor's D, Komeda's figure, Tully's, 星乃珈琲店).
- Two notes:
  - 「○○珈琲店」 is a generic naming pattern. 星乃珈琲店 is itself a kissaten-style chain, and よたか points to よだかの星
    (a "star"), so keep stars out of the mark and the sign art. The crescent is fine.
  - The CD§1 web check covered Iwatsuki only, and 「よだか」/「よたか」 is a popular literary name for independent cafés. My quick
    nationwide search was inconclusive. Ask the native check to search Tabelog nationwide for 「よたか珈琲」「喫茶よたか」 before sign-off.

**E2 (pass): nothing from Fears to Fathom.**
- Every texture is procedural (`textures/cafe.py`) or an already credited ambientCG CC0 set.
- Lettering is Noto (OFL).
- The prints and the mark are the modeller's own drawings.
- No CREDITS change is needed now, except when C1 adds a font.

**E3 (pass): signs untranslated.**
- No world sign carries an English translation of its Japanese.
- The English on signs is the kind real Japanese shops print themselves: OPEN / CLOSED, STAFF ONLY, AUTOMATIC DOOR, MENU, "since 1979".
- Transcripts are UI (R key), per CD§9.

## F. The two known worries

**F1 (major, confirmed): the nightjar mark reads as a clock face.**
- Where: `textures/cafe.py` mark drawing; cells `fascia`, `blade`, `stand`, `vinyl/glass_name`, `menu/booklet`.
- In `cafe_exterior_dusk.png` the projecting sign at the SW corner, the one element seen from Route 122, is a white disc with a ring
  and two dark strokes meeting near the centre. It is exactly a clock. In the vinyl cell the crescent sits at the "12" position like
  an hour mark.
- On a Japanese shopping street a round sign with hands means 時計店, and the shop already has two real clocks on its walls.
- Causes:
  1. A thin ring centred on the mark.
  2. A bird drawn as two thin wing strokes whose meeting point is near the ring centre: they read as an hour and a minute hand.
  3. A small crescent near 1 o'clock, which reads as an index.
- Fix (in the mark function, used everywhere):
  1. Draw the nightjar as a **filled silhouette** with mass: a flat head, a short body, long narrow pointed wings with a slight
     crook, and a long fanned tail. The nightjar's shape in flight is close to a small falcon or cuckoo. Use a polygon of about
     20 points, not strokes.
  2. Put the centre of mass off the circle centre (lower left), and let one wingtip **break out of the circle**. A broken ring kills
     the clock reading.
  3. Make the crescent large, about 35 % of the circle diameter, and behind the bird ("bird across the moon"). Or drop the ring and
     use a filled cream disc as the moon with the bird in charcoal across it.
  4. No marks at 12, 3, 6 or 9.
- Projecting sign (`cafe_geo` blade box at x 11.83-11.99, y -0.85..-0.1, z 4.12-4.9): make it a **vertical** 突き出し看板,
  0.45 × 1.4 m, z 3.9-5.3, with 「よたか珈琲店」 set vertically and the mark small at the top. That is how Japanese projecting signs
  name a shop. It is legible from 50 m and cannot be a clock.

**F2 (major, confirmed): the upper floor reads as plain brown.**
- Where: `cafe_materials.py` and `shell()`.
- Two causes:
  1. Only the **front** upper wall uses `IW_Cafe_ExtMosaic`. The SW, NE and back walls are one full-height `wall_with_holes` in
     `IW_Cafe_ExtPlaster` from z 0 to the parapet. So the most visible face from the junction (SW) is cream plaster up to the roof.
  2. `IW_Cafe_ExtMosaic` borrows the **anti-slip floor texture** as albedo. Its mean is 119/255 = 0.47, × 0.92, so it gives a
     mid-grey of about 0.43 sRGB at a 0.5 m repeat. The grid is invisible at street distance.
  
  At dusk both the beige plaster (0.66, 0.62, 0.54 sRGB after the PaintedPlaster017 mean of 0.745) and the grey "mosaic" go brown
  and flat. There is no tile read and no white, which CD§4 asked for.
- Fix:
  1. In `textures/cafe.py` add `Cafe_Mosaic`, a real 1970s exterior tile: 45 × 95 mm 二丁掛 or 25 mm mosaic, off-white / ivory with
     ±4 % per-tile value jitter, 3-4 mm grey grout, a normal map, and smoothness about 0.45 (glazed).
     - Albedo mean ≥ 0.75 sRGB.
     - Metric UVs with tiling about 1/0.6.
     - Optional: a faint rust-streak overlay under the window sills and a darker band at the parapet. These sell the 1979 age.
  2. In `shell()`, split the SW, NE and back walls at z = FASCIA1 (3.75). Below: ExtPlaster with the brick base (as now). Above:
     ExtMosaic. Keep the fascia return on the SW side covering the joint. Add a 5 cm aluminium or concrete band at FLOOR2 as a drip line.
  3. Re-render `cafe_exterior_dusk.png` and check that the upper floor is lighter than the neighbouring houses' plaster at dusk.

## G. Smaller notes

**G1 (minor): an awning without a message.**
- Kissaten awnings usually carry print on the valance. Add a `Cafe_Vinyl`-style cream text strip on the 0.22 m valance
  (`box(ext, 0.3, 7.8, -1.01, -0.99, 2.40, 2.62)`) with 「珈琲・軽食・モーニング」 or 「COFFEE · 喫茶 よたか」.

**G2 (minor): repeated art.**
- `print_1`-`print_3` each appear twice, and all are "mountain + sun" abstractions.
- Kissaten walls carry:
  - an old sepia photo of the shop front in 1979 (procedural: the stand sign plus a 1970s facade, sepia);
  - a coffee-origin map;
  - a local festival poster with invented details;
  - a paper calendar on the 8月 page (a horror hook if its date never changes).
- Add 3-4 cells.

**G3 (minor): glass.**
- REP§8 already flags it. If `CafeTransparentGlass` stays off, the whole storefront turns into an opaque wall and the "vanishing
  point of the street" loses its lit interior. Treat transparent glass as required for H19 look sign-off, not optional.

**G4 (minor): the order flow is right; keep it.**
- The flow reads correctly: entrance → pastry case (impulse buy) → register → pick-up 4 m on with a hand-off lamp → seating.
  The self-service water sits in the front half and the table-service feel in the back.
- Later drink-making can build on this layout unchanged.
