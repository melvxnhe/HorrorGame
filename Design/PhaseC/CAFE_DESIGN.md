# CAFE_DESIGN: よたか珈琲店 (Yotaka Coffee), the player's workplace

Design document for the café of Phase C. It is written before any modelling (Melvin, 2026-12-11) and is the contract for the
café modeller (`Tools/world/cafe/`), the level/lighting work and the later drink-making phase. Source research:
[RESEARCH_CAFE.md](RESEARCH_CAFE.md) ("RC§"); its evidence tags [V]/[S]/[K] carry over. Setting rules: WORLD.md (real public
names only, invented shop names, Japanese signs never translated, mid-August). Look rules: CLAUDE.md (Built-in, baked
lighting, no fog, no flashlight, §10.3 light values; the café is one more lit place in the same look).

## 1. Concept

**A 1979 kissaten that a small Saitama coffee chain took over in 2019.** The chain rebuilt the front half in its own
format (order-and-pay counter, espresso bar, window counter, bright menu boards) and kept the back half of the old shop
as it was (bottle-green velvet booths, dark beams, stained-glass lamps, the siphon counter where the old master brewed).
This one story explains the requested mix of a modern chain and a kissaten in every surface: light oak, black steel and
white light at the front; walnut, brass, velvet and amber light at the back. Staff call the back half 「奥」 ("the back").

- **Shop name (invented):** 「よたか珈琲店」 (the chain format), with the old name kept on a lit stand sign by the door:
  「喫茶 よたか」. よたか = the nightjar, a bird that calls at dusk (and the Miyazawa Kenji story よだかの星, a public-domain
  echo, nothing quoted). A web search on 2026-12-11 found no café of that name in Iwatsuki. It replaces the placeholder
  names 喫茶ひぐらし (visual-novel echo, RC§6.1) and goes into `Tools/world/layout/NAMES.md` as invented.
- **The chain:** 「よたか珈琲店」 has a handful of stores in Saitama prefecture (fiction; never named elsewhere). Its
  mark is a simple nightjar silhouette in a circle, our own drawing.
- **Hours:** 7:00-21:00, L.O. 20:30, モーニング 7:00-11:00 (RC§5.3). Staff 6:30-21:45. During お盆 (13-16 Aug) a notice
  of shortened hours 10:00-19:00 (fits mid-August; the story can use or ignore it).
- **Smoking:** none. 全席禁煙 (a shop re-opened after April 2020 may not allow smoking inside, RC§2.2 [S]); the space a
  smoking room would take goes to the sofa corner.

## 2. Site: the busiest corner of the map

Melvin: "It should be somewhere where the most action is in the map." The café takes the lot of `b_pref2_dollshop`
(人形の松葉屋) on the **north-east corner of P7**, the signalled T-junction where Route 122 ends at Prefectural Road 2:

- It faces Prefectural Road 2 (front bearing 145°, the museum road) and its south-west side looks onto the junction.
  Walking east along Route 122, the whole street ends at the café: it is the vanishing point of the main street.
- Neighbours: the sweets shop 菓子処 黄梅堂 (NE), the doll shops across the road, the museum forecourt P8 and the hall
  P9 about 90 m east, the pedestrian signals and the lantern lamps of the junction. Two doll shops remain on the junction,
  so the doll-town character of the corner is kept.
- **Footprint: 12.0 m frontage x 14.0 m depth = 168 m² gross**, two storeys. The front line stays where the doll shop's
  was; the building grows 1 m toward the junction (SW) and 3 m to the back (NW), into back land that is empty in layout v6
  (checked 2026-12-11: no building, prop, wall, pole or tree within 14 m behind the old front line). Real station-front
  chain stores are 40-55 坪 (132-182 m²) with 54-88 seats (RC§1.2 [V]); ours is 51 坪 gross, about 150 m² inside.
- A 1.5 m side passage on the SW side leads from the pavement to the back door and the bin area; a low block wall with
  a gate closes it at night.

Local coordinates used below: **x = 0 at the NE end of the front, rising to 12.0 at the SW end (junction side); y = 0 at
the front glass, rising to 14.0 at the back wall.** The layout script converts them to the world grid
(`Tools/world/cafe/cafe_layout.py`).

## 3. Floor plan (ground floor, guest and staff)

```
 y=14.0 +--------------------------------------------------------------------------------+
        | KITCHEN 4.0x3.4      |STAFF| STAFF ROOM 2.8x3.4   | TOILET   | WC (accessible)  |
        |  pantry   2-door frg.| CORR| lockers x6, desk,    | LOBBY    | 2.4x2.1, sliding |
        |  sink x3, hand-wash  |1.1 m| time clock, safe,    | basin,   +--------+---------+
        |  range+hood, cold tbl| BACK| shift board, bench   | mirror   |  WC 1.5x1.8      |
        |  toaster, dish area  | DOOR| (SAVE POINT)         |          |                  |
 y=10.6 +------+--pass--+--door+-[staff only]-+-------------+--[toilets]---------------+--+
        |BACK  |SIPHON  |      | BOOTH 1 | BOOTH 2 | BOOTH 3 |             | SOFA CORNER  |
        |BAR   |COUNTER |  4   | 4 seats | 4 seats | 4 seats |  condiments | 2 armchairs  |
        |      |stools  |      |  (kissaten zone, lowered beam ceiling 2.5 m)| + 2-seat sofa|
 y=7.2  |      +--------+      +---------------------------------------------+              |
        | aisle| PICK-UP|            aisle 1.2 m                      | 4-top |              |
        |      | ice    |   2-top   2-top        2-top   2-top        |       |   WINDOW     |
        | batch| ESPRESSO                                                     |   COUNTER    |
        | brew | grind  |   queue lane                                        |   6 stools   |
        | cups | REGISTER                                                    |   (glass     |
        |      | PASTRY |  banquette + 3 two-tops along the front glass       |    side)     |
 y=1.0  +------+--------+--------------------------------+ sample +--------+ 風除室 1.8x1.8 |
 y=0    |=========== front glass (bearing 145, Pref. Road 2) ======|showcase|==DOOR==|=====|
        x=0  0.65   2.4                                         8.4      10.2      12.0
```

Bar strip x 0-2.4 (back bar 0-0.65 at 0.85 m high; staff aisle 0.65-1.6, 0.95 m wide; customer counter 1.6-2.4 at 1.05 m
high with a 0.30 m raised ledge). Dimensions from RC§2.5 [V] unless marked.

### 3.1 Zones

| # | Zone | Size / area | Contents |
|---|---|---|---|
| 1 | 風除室 entrance lobby | x 10.2-12.0, y 0-1.8 (3.2 m²) | outer and inner automatic sliding doors (1.6 m clear, 0.8 m per leaf), coir mat, umbrella stand, umbrella bags, hours plaque, 「営業中 / 準備中」 sign on the inner door, the chain's QR / payment stickers (generic) |
| 2 | Sample showcase | x 8.4-10.2, y 0-0.6, built into the facade | 食品サンプル: Napolitan, pudding à la mode, cream soda x3 colours, pizza toast, morning set; cool-white tube; price cards |
| 3 | Front banquette | x 2.6-8.4, y 0.2-1.4 | long bench against the glass (seat 0.45 m, depth 0.5), 3 two-tops (0.6 x 0.6), 3 bentwood chairs: 6 seats |
| 4 | Queue lane, order point | x 2.4-4.0, y 1.4-6.5 | floor arrows, menu boards above the bar, a stand with the photo menu, tray stack |
| 5 | Bar (chain front) | x 0-2.4, y 1.0-7.2 | pastry case, register + card terminal, 2 on-demand grinders, 2-group espresso machine, milk fridge under, knock box, ice bin and blender, pick-up point with its hand-off lamp, number stands |
| 6 | Siphon counter (kissaten) | x 0-2.4, y 7.2-10.6 | 3-cup siphon set x3 on halogen heaters, nel-drip station with kettles, bean jars, 4 stools on the guest side (x 2.4-3.0), 3 small glass pendants |
| 7 | Main floor (chain) | x 4.0-10.6, y 1.4-7.2 | 4 two-tops, 1 four-top: 12 seats; light oak tops, black steel bases, bentwood and plywood chairs |
| 8 | Window counter | x 11.4-12.0, y 2.0-7.0 | light-oak counter 0.45 m deep at 1.0 m, 6 black high stools (0.65 m), glass side wall onto the junction |
| 9 | Booths (kissaten) | x 3.6-9.0, y 8.4-10.6 | 3 booths of 4 (benches 0.55 deep, table 0.75 x 0.7), bottle-green velvet, buttoned backs, walnut frames, one stained-glass pendant each; aisle y 7.2-8.4 |
| 10 | Condiment station, tray return | x 9.0-10.6, y 9.8-10.6 | water dispenser, glasses, sugar, milk pots, straws, wet towels, newspaper rack (newspapers, weeklies), tray-return shelf with a 「返却口」 sign |
| 11 | Sofa corner | x 10.6-12.0, y 7.2-10.6 | brown leather-look 2-seat sofa + 2 armchairs + low table: 4 seats; brass floor lamp, framed prints |
| 12 | Kitchen | x 0-4.0, y 10.6-14.0 (13.6 m²) | see 3.2 |
| 13 | Staff corridor + back door | x 4.0-5.1, y 10.6-14.0 | door from the floor 「関係者以外立入禁止」, kitchen side door, staff-room door, back door (steel, keypad + key), fire extinguisher, exit sign, mop sink, bucket, wet-floor cone |
| 14 | Staff room + office | x 5.1-7.9, y 10.6-14.0 (9.5 m²) | see 3.3; **the café save point** |
| 15 | Toilets | x 7.9-12.0, y 10.6-14.0 | lobby with hand-wash counter and mirror; 多目的トイレ (accessible, 2.4 x 2.1, sliding door, grab rails, baby bench) and a standard WC (1.5 x 1.8); 3,000 K light |

**Seats: 6 (banquette) + 12 (main floor) + 6 (window) + 4 (siphon counter) + 12 (booths) + 4 (sofa) = 44.** With staff
over 30 people, so a 防火管理者 notice hangs by the register (RC§1.1 [V]).

### 3.2 Kitchen (保健所 rules, RC§2.1 [V])

Separated from the floor by a wall and a door; a pass window (0.9 x 0.5 m, sill 1.05 m) opens onto the siphon counter's
staff side. Grey anti-slip tile floor with a drain, white panel walls to 1.0 m and above. Contents: dedicated hand-wash
basin with soap and paper towel by the door; 3-bowl stainless sink (each 0.45 x 0.36 x 0.18 m) with drain board; 2-door
upright fridge with a thermometer; 1.5 m cold table (work top fridge); 2-burner gas range with a hood; toaster oven;
microwave; rice-free menu so no rice cooker; door-type dishwasher with soiled/clean tables; wall shelves; pantry closet
(x 0-1.6, y 12.6-14.0) with beans, paper goods, syrups, milk cartons; trash with lid; a clock; the hygiene posters.
Lighting 5,000 K ceiling panels.

### 3.3 Staff room (RC§7.5)

Six grey steel lockers (two with name strips), a time clock with a card rack, the monthly shift board (シフト表), a
notice board (hygiene, sales target, 「閉店作業チェックリスト」, a lost-property list), a small desk with the shop PC,
receipt printer and a ledger, a floor safe under the desk, a two-seat bench, a small fridge for staff drinks, a wall
mirror, a coat rack, a cardboard box of spare aprons, an umbrella left behind by a customer. The **bench by the lockers is
the save point** (prompt "Rest").

## 4. Facade and upper floor

- **Ground floor front:** full-height clear glass in black steel frames (mullions every 1.2 m), the entrance at the SW
  corner, the showcase beside it. White vinyl shop name on the glass (small), opening hours lettered on the door.
  Above the glass: a dark charcoal fascia band (0.7 m) with **「よたか珈琲店」** in cut white letters and the nightjar
  mark, lit from behind; a deep-brown canvas awning over the banquette window; a projecting lit sign (突き出し看板) with
  the mark, mounted at the SW corner so it is seen from Route 122.
- **SW side:** glass for the window counter (y 2.0-7.0), the rest a cream-plaster wall with the old shop's brick-tile
  base; AC outdoor units on brackets; the side passage gate; the gas meter; the bin enclosure at the back.
- **Entrance details:** the old **「喫茶 よたか」 stand sign** (a lit box sign on legs, cream with brown letters) by the
  door, a chalk A-board 「本日のおすすめ」, a stained-glass transom over the inner door (amber and green geometric glass,
  our pattern), two potted olive trees, a bicycle rack for 4 bikes on the pavement edge (generic stands).
- **Upper floor:** the shop's office and storage (no interior stairs modelled in this phase: a locked door in the staff
  corridor leads up). White mosaic-tile wall, two aluminium sash windows with blinds, one lit in the evening, a small sign
  「よたか珈琲店 事務所」 on the side door. Flat roof with a parapet, two AC outdoor units, an exhaust duct from the
  kitchen hood running up the back wall.
- **Shutters:** roll shutters in boxes above the front glass and the side glass, down at night (6.2).

## 5. Materials (RC§4, our hybrid)

| Surface | Front half (chain) | Back half (kissaten) |
|---|---|---|
| Floor | light grey 600 x 600 porcelain tile; black-and-cream checker strip in the 風除室 | dark oak-look plank; carpet under the booths (deep red, worn) |
| Bar / work floor | grey anti-slip tile (impermeable) | same |
| Walls | warm white paint, one light-oak slat feature wall behind the register | walnut-stained wainscot to 1.1 m, cream plaster above, brick-tile wall behind the siphon counter |
| Ceiling | open, painted charcoal, exposed ducts, cable trays, 3.0 m | lowered to 2.5 m, dark-stained beams every 0.9 m, cream plaster between |
| Bar counter | light oak slats on the front, black stone-look ledge, stainless work tops | dark walnut counter with brass foot rail, green stone-look top |
| Tables | light oak tops on black steel bases | marble-look tops on black cast pedestals |
| Seating | bentwood chairs (natural), black plywood chairs, black steel high stools | bottle-green velvet booths with button tufting, brown leather-look sofa and armchairs |
| Metal | black steel, stainless | brass |
| Glass | clear, black frames, white vinyl letters | stained glass (transom, pendants), ribbed glass in the staff door |
| Accent | the chain's charcoal + cream + one amber line | bottle green + walnut + brass + cream |

Textures: own procedural PNGs (`Tools/world/textures/cafe.py`) plus the ambientCG CC0 sets already in CREDITS.md
(wood, tile, plaster, metal) where they fit. Every new external texture gets a CREDITS.md row.

## 6. Lighting

Light colours as sRGB values in the Gamma project. Every light obeys the §10.3 rules of the world: baked first; **Mixed
lights at most 4 overlapping anywhere** (CLAUDE.md); switchable lights are planned here, not added later.

| Zone | Fixtures | Colour | Evening / Day scene (open) | Night scene (closed) |
|---|---|---|---|---|
| Main floor, banquette | recessed downlights every 2.0 m | 2,700 K (1.0, 0.78, 0.55) | Baked area/point, on | off |
| Bar front, menu boards, pastry case | track spots + case strip | 3,000 K | Baked, on | off |
| Bar work (staff side) | LED strip under the back-bar shelf | 3,500 K | Baked, on | **on (Mixed, switch 1)** |
| Siphon counter | 3 small glass pendants | 2,700 K | Baked, on | off |
| Booths | 3 stained-glass pendants + 2 brass sconces | 2,400 K (1.0, 0.66, 0.40) | Baked, on | off |
| Sofa corner | brass floor lamp | 2,400 K | Baked, on | off |
| Window counter | 3 linear pendants | 2,700 K | Baked, on | off |
| Kitchen | 2 ceiling panels | 5,000 K | Baked, on | **on (Mixed, switch 2)** |
| Staff room | 1 ceiling panel | 5,000 K | Baked, on | **on (Mixed, switch 3)** |
| Toilets | downlights | 3,000 K | Baked, on | off |
| Exit signs (front, back) | green box, emissive + tiny Baked point | green | on | on |
| Showcase, fridges, espresso standby | emissive only (bloom) | cool / red | on | on (fridges, standby LED) |
| Fascia sign, projecting sign, stand sign | emissive only | white / cream | on | off |

The night scene is **the café after closing** (RC§5.4): chairs up on the 2-tops, the floor wet in strips with a 「足元注意」
cone, shutters down, the 準備中 plaque out, the till drawer open and empty, portafilters upside down, siphon cloth filters
in a water tub, the ice machine dropping ice now and then (later audio pass), only the bar strip, the kitchen and staff-room
panels, the exit signs and the fridge LEDs on. The three Mixed lights are the switches the player can use at night
(switch panel by the staff-corridor door). The day and evening scenes show the café open and empty of people (NPCs are a
later phase): chairs down, cups on the pick-up, the A-board out, lights on.

## 7. Interactables (built as separate kit pieces with game components)

| Id | What | Type | Notes |
|---|---|---|---|
| cafe_door_outer, cafe_door_inner | automatic sliding doors | auto door (opens on approach) | locked at night (sign 準備中) |
| cafe_door_staff | staff-only door from the floor | hinged door | ribbed glass panel |
| cafe_door_kitchen | kitchen door (corridor side) | hinged, swing | |
| cafe_door_back | back door to the side passage | hinged, locked; keypad | night: the player's way in and out |
| cafe_door_staffroom | staff room | hinged | |
| cafe_door_wc_acc, cafe_door_wc | toilets | sliding / hinged | 使用中 indicator |
| cafe_locker_1..6 | lockers | hinged small doors | locker 3 is the player's (name strip blank) |
| cafe_drawer_register | till drawer | drawer | night: open, empty |
| cafe_drawer_bar_1..3 | cutlery, napkins, filters | drawers | |
| cafe_fridge_milk, cafe_fridge_kitchen | fridge doors | hinged | interior light on when open (emissive) |
| cafe_switch_panel | 3 switches by the staff door | switches (Mixed lights 1-3) | |
| cafe_save_bench | staff-room bench | save point "Rest" | |
| cafe_shift_board, cafe_notice_board, cafe_closing_list | readables | inspect + R (crisp transcript) | Japanese text, English transcript in R |
| cafe_apron, cafe_keyring, cafe_order_slip | pickables | pocket items | the back-door key lives in locker 3 |
| cafe_newspaper, cafe_menu | inspectables | inspect only | |

Drink-making (later phase) will reuse the bar: grinder, portafilter, machine group heads, steam wand, milk jug, cups,
siphon set, ice bin, blender. Their positions are fixed now so the later phase only adds behaviour.

## 8. Props (first pass; sizes W x D x H in metres, RC§9.4)

Bar: 2-group espresso machine 0.82 x 0.50 x 0.50 · grinder x2 0.20 x 0.35 x 0.60 · knock box 0.16 x 0.16 x 0.12 · milk
under-counter fridge 1.2 x 0.45 x 0.80 · ice bin 0.40 x 0.45 (in counter) · blender 0.20 x 0.22 x 0.45 · batch brewer
0.40 x 0.50 x 0.60 · hot-water tower 0.25 x 0.40 x 0.50 · register + card terminal 0.40 x 0.40 x 0.35 · pastry case
1.0 x 0.6 x 0.55 · cup stacks (S/M/L, paper and ceramic) · syrup rack 0.40 x 0.15 x 0.30 · milk jugs · portafilters ·
tamper · bean hoppers · number stands 0.06 x 0.06 x 0.12 · menu boards 1.2 x 0.05 x 0.6 (x3, lit) · pick-up lamp ·
dishwasher (under-counter) 0.60 x 0.60 x 0.80 · trash with lid · paper towel holder.
Siphon corner: 3-cup siphon x3 0.16 x 0.10 x 0.35 · halogen heater x3 0.15 x 0.25 x 0.10 · nel-drip stand · drip kettles
x2 · bean jars x8 · sugar pots · old brass scale.
Floor: bentwood chair x9 · plywood chair x6 · high stool x10 · 2-top table x7 · 4-top x1 · booth bench x6 · booth table x3
· sofa 2-seat · armchair x2 · low table · floor lamp · banquette 5.8 m · window counter 5.0 m · condiment station
1.6 x 0.6 x 0.95 · water dispenser · newspaper rack · tray-return shelf · umbrella stand · coir mat · potted plants x4 ·
framed prints x6 (our own generic images) · wall clock x2 · menu stand · trays stack · cushions.
Kitchen: 3-bowl sink 1.5 x 0.6 x 0.85 · hand-wash basin 0.4 x 0.3 · 2-door fridge 1.2 x 0.8 x 1.9 · cold table 1.5 x 0.6 x
0.85 · 2-burner range 0.6 x 0.6 x 0.85 + hood 0.9 x 0.6 x 0.5 · toaster oven 0.45 x 0.35 x 0.3 · microwave · dishwasher
(door type) 0.6 x 0.6 x 1.4 · wall shelves x3 · pantry shelving · trash x2.
Staff: locker bank 6 doors 1.8 x 0.5 x 1.8 · time clock 0.2 x 0.12 x 0.25 + card rack · desk 1.0 x 0.6 x 0.72 + chair ·
PC + monitor · safe 0.45 x 0.45 x 0.5 · bench 1.2 x 0.35 x 0.42 · small fridge 0.5 x 0.5 x 0.85 · notice boards x2 ·
mirror · coat rack · box of aprons.
Toilets: WC pan x2 with washlet panel · basin + mirror x2 · grab rails · baby bench · paper holders · 使用中 signs.
Outside: A-board · stand sign 「喫茶 よたか」 · projecting sign · olive pots x2 · bike rack + 2 bicycles · bins x3 in the
enclosure · AC units x4 · gas meter · hood duct · shutter boxes.

## 9. Signs and printed matter (Japanese, untranslated in the world; RC§6.2-6.3)

- Fascia: 「よたか珈琲店」 · stand sign: 「喫茶 よたか」 · door: 「営業時間 7:00〜21:00（L.O. 20:30）」, 「営業中 / 準備中」
  plaque, 「全席禁煙」, 「Wi-Fi・電源 ご自由にどうぞ」 · お盆 notice: 「8月13日〜16日は 10:00〜19:00 の短縮営業となります」.
- Menu boards and the photo menu: the RC§6.3 menu with its prices (our hybrid prices), モーニング and ケーキセット.
- Floor: 「ご注文はこちら」 at the register, 「受け取り口」 at the pick-up, 「返却口」, 「お手洗い」, 「足元注意」 cone.
- Staff: 「関係者以外立入禁止」, 「手洗い励行」, 「冷蔵庫 10℃以下」, the shift board (staff names invented, the player's
  slot marked), 「閉店作業チェックリスト」 (RC§7.3 steps, our wording), 「防火管理者」 notice, 「非常口」 signs.
- All text is drawn into textures with Noto Sans/Serif CJK JP (already credited). The shift board and the checklists are
  readables: R shows an English transcript on the overlay (UI text, not a world sign).

## 10. Budgets and performance

The game is already slow (a separate optimisation thread follows), so the café must stay cheap:

- Shell + fixed furniture as **one static chunk per material group** (`Cafe_Shell.fbx`, about 60-90 k triangles), small
  props batched into a few `Cafe_Props_*` chunks; only the interactables are separate objects (about 40).
- Textures 1024² (2048² only for the floor and walls), shared atlases for signs and printed matter.
- Lightmap density for the interior about 10 texels/m (CLAUDE.md lighting table); the café gets its own lightmap group.
- At most 3 Mixed lights inside (the switches), never more than 4 overlapping with the street's Mixed lamps.
- One reflection probe for the front half, one for the back half; one occlusion-friendly back wall.
