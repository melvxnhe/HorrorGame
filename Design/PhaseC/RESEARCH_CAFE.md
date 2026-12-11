# Café research: a station-front chain café / kissaten hybrid in Iwatsuki (Phase C)

Research report for the 3D modeller and the level designer. Written 2026-12-11.
Setting: ground floor of a 2-3 storey mixed-use building near 岩槻駅, mid-August. The main character works here.
Style brief: a mix of a modern Japanese chain café (order at the register, espresso bar, pastry showcase, tray return)
and a 純喫茶 / kissaten (dark wood, siphon coffee, velvet booths, stained-glass lamps, food-sample window, newspapers,
cream soda, Napolitan, pudding). The player makes drinks in a later phase, so the bar is laid out like a real one.

Naming rule (WORLD.md "Naming in the world", W§5a): no real shop, chain, café or maker names or logos in the build. Real
chains are named in this report only as research references. All equipment in the build is generic and unbranded. Shop
names used in the sample text are invented (see 6.1).

## How to read the evidence tags

| Tag | Meaning |
|---|---|
| **[V]** | Verified: I read the cited page in this session and it says this. |
| **[S]** | Search hit only: the search result title or snippet supports the claim, but I could not open the page. |
| **[K]** | Unverified: designer knowledge or industry convention, with no source checked in this session. Treat it as a good default and confirm it before it constrains gameplay. |

**Limitation:** the shared web-fetch budget (100 pages an hour across all agents) ran out partway through. Smoking law
details, lighting numbers, kissaten prices and some equipment sizes are therefore [S] or [K]. Every [K] in the "Design
brief" is a sensible default, not a measured fact.

Unit: 1 坪 (tsubo) ≈ 3.3 m² [V] ([moneyforward 3169](https://biz.moneyforward.com/restaurant/basic/3169/)).

---

## 1. Size, seats, frontage

### 1.1 Rules of thumb

| Item | Value | Tag / source |
|---|---|---|
| Seats per tsubo, café / bar / izakaya | 1 to 1.5 seats per 坪 (a 10-坪 shop has 10-15 seats) | [V] [moneyforward 3181](https://biz.moneyforward.com/restaurant/basic/3181/) |
| Seats per tsubo, general restaurant | 2.0; mass-market 2.5-2.7; spacious or upscale 1.5-1.8 | [V] [inshokuten media 431](https://www.inshokuten.com/bukken/media/431) |
| Kitchen share of the floor | baseline about 30 %; cafés and bars can go down to about 20 %; complex menus up to 40 % | [V] [inshokuten 431](https://www.inshokuten.com/bukken/media/431) |
| Kitchen in a 10-坪 shop | 2-3 坪 kitchen, the rest seating and circulation | [V] [moneyforward 3181](https://biz.moneyforward.com/restaurant/basic/3181/) |
| Tiny kissaten | 7-8 坪 is counter-centred; at 10-12 坪 tables become possible | [V] [moneyforward 3169](https://biz.moneyforward.com/restaurant/basic/3169/) |
| Solo-operated 10 坪 | 20 seats is too many for one person; keep to about 12 | [V] [moneyforward 2188](https://biz.moneyforward.com/restaurant/basic/2188/) |
| Fit-out cost | about ¥500,000 per 坪 (skeleton), over ¥1M per 坪 for high-end | [V] [sogyotecho cafe](https://sogyotecho.jp/open/cafe/) |
| Fire-prevention manager (防火管理者) | required when the capacity (staff + guests) is 30 or more; the 乙種 course is enough below 300 m² | [V] [atsoho](https://atsoho.com/blog/coffee-shop-business-permit) |

### 1.2 Real data points (chain and kissaten-style chains, 2024-2025)

| Store (reference only; not in the build) | Area | Seats | Hours | Location | Tag / source |
|---|---|---|---|---|---|
| Doutor park café, Kashiwanoha | 40 坪 (132 m²) | 54 (42 + 12 dog area), all non-smoking | 7:00-19:00 | park | [V] [Impress 1611261](https://gourmet.watch.impress.co.jp/docs/news/1611261.html) |
| さかい珈琲 Matsuyama (kissaten-style chain) | 55 坪 (182 m²) | 80 | 9:00-20:30 | shopping arcade | [V] [zaikei 2417445](https://zaikei.co.jp/releases/2417445/) |
| 珈琲館 Yokohama Motomachi | n/a | 60 | 8:00-21:00 | 1F of a building, 1 min from a station exit | [V] [C-United PDF](https://c-united.co.jp/coffeekan/pdf/20250821.pdf) |
| 珈琲館 Fujisawa north exit | n/a | 75 | 8:00-21:00 (Sun 20:00) | 2F, 3 min from the station | [V] [C-United PDF](https://c-united.co.jp/upload/news/20251022_01.pdf) |
| 珈琲館 Kobe Kyūkyoryūchi | n/a | 88; seating non-smoking, **smoking booth** | 8:00-20:00 | city centre | [V] [C-United PDF](https://c-united.co.jp/upload/news/20250204.pdf) |

What this means for us: a station-front chain unit runs 40-60 坪 with 50-90 seats, and a kissaten runs 10-25 坪 with
12-35 seats. A small-town hybrid on 岩槻's main street is realistic at **about 30 坪 (100 m²) and 35-40 seats**, which
gives 1.2-1.3 seats per 坪 (inside the café range above). A capacity of 30 or more makes a fire-prevention manager
required, which is a useful in-world sign (防火管理者 plate).

### 1.3 Frontage and building

- A ground-floor tenant unit in a 2-3 storey mixed-use building on a Japanese station street is typically **5.4-9 m wide
  (3-5 bays of 1.82 m / one 間) and 12-18 m deep**. The upper floors hold offices or flats reached by a separate stair
  door beside the shop. [K]
- Clear ceiling height in a 1F unit is about 2.6-3.0 m with an exposed or boxed duct run; the slab-to-slab height is about
  3.3-3.6 m. [K]
- The front is usually full-height glass in aluminium frames, with a roll-up steel shutter (シャッター) in a box above the
  glass. Kissaten fronts often have a smaller window, a wooden door with a brass push bar, and a sample showcase built
  into the facade. [K]
- A 風除室 (draught lobby, two doors) is common in chain cafés at windy stations and in cold regions. Many small shops
  have a single automatic sliding door instead. [K] The food-hygiene rules require screens or self-closing doors against
  pests at openings, which a 風除室 or an automatic door satisfies. [V] [Osaka facility standards](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf)

---

## 2. Zoning and the rules that shape it

### 2.1 Food-hygiene rules (保健所, 飲食店営業許可) that dictate layout

Since June 2021 the separate 喫茶店営業 permit no longer exists. Every café, drinks-only or not, needs the
**飲食店営業** permit and one 食品衛生責任者 (food hygiene supervisor) per shop. [V] [atsoho](https://atsoho.com/blog/coffee-shop-business-permit), [S] [Tama-Fuchū health centre 2021](https://www.hokeniryo.metro.tokyo.lg.jp/tamafuchu/kouhou/mini_jou/mini_2021_vol-1.html)

| Requirement | Detail | Tag / source |
|---|---|---|
| Staff hand-wash basin in the kitchen | dedicated, never shared with the dish sink; soap and disinfectant; faucet that does not re-contaminate (lever, foot or sensor). Tokyo example size **≥ 360 × 280 mm** (inner); large enough to wash to the elbow without splashing | [V] [inshokuten kitchen 277](https://www.inshokuten.com/kitchen/magazine/277), [V] [Okinawa checklist](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf), [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Washing sink | usually **2 bowls or more**, each **≥ 450 W × 360 D × 180 deep** (mm, inner); some health centres count a dishwasher as one bowl | [V] [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277) |
| Hot water | generally required; some health centres ask for about 60 °C | [V] [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277) |
| Kitchen separated from the seating | walls, doors or partitions between kitchen and seating, kitchen and toilet, kitchen and living space. An open bar is allowed if guests cannot walk in; the counter acts as the barrier | [V] [atsoho](https://atsoho.com/blog/coffee-shop-business-permit) |
| Floors and walls | easy to clean; impermeable where wet; walls impermeable up to about **1 m**; floor drains where water is used | [V] [Okinawa checklist](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf), [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Refrigeration | every fridge, freezer and heating device has a **thermometer**, usually on the outside of the door | [V] [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277), [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Storage | food shelves with doors; detergents and disinfectants stored apart from food | [V] [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277), [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Toilets | must not open directly into the work area; their own hand-wash basin with soap, disinfectant and paper towels | [V] [Okinawa](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf), [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Changing area | a staff changing place **outside the work area**, close to it | [V] [Okinawa](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf), [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Waste bins | impermeable, lidded, no leaking of liquid or odour | [V] [Osaka](https://www.city.osaka.lg.jp/kenko/cmsfiles/contents/0000537/537192/setubirei3.pdf) |
| Cleaning | dedicated cleaning tools for the work area; a posted cleaning schedule (→ prop: 清掃チェック表 on the kitchen wall) | [V] [Okinawa](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf) |
| HACCP | HACCP-based hygiene management is required for all food businesses (→ props: temperature log sheets, health check sheet) | [V] [Okinawa](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf) |
| Grease trap (グリストラップ) | required for restaurant kitchens by local sewer rules; small cafés use an under-sink or in-floor unit with a removable lid and basket | [S] [moneyforward 646](https://biz.moneyforward.com/restaurant/basic/646/); size [K] |

Saitama City's own café standards could not be checked (its 保健所 site returned unrelated documents). The national
rules above apply everywhere, and the local health centre fixes the exact sizes. [K]

### 2.2 Smoking (改正健康増進法, in force since 1 April 2020)

- Indoor smoking in restaurants and cafés is banned in principle. A shop may build a separate room of one of these types: [S] [MHLW 受動喫煙 portal](https://jyudokitsuen.mhlw.go.jp/point/), [S] [MHLW smoking room page](https://jyudokitsuen.mhlw.go.jp/smoking_room), [S] [Saitama City page](https://www.city.saitama.lg.jp/002/001/014/001/p065689.html); details [K]:
  - **喫煙専用室**: cigarettes and heated tobacco allowed; **no eating or drinking** inside.
  - **加熱式たばこ専用喫煙室**: **heated tobacco only**, and **eating and drinking allowed** inside.
  - **喫煙可能室 / 喫煙可能店**: the whole shop may allow smoking only if it is an *existing* small business (open before
    1 April 2020, capital ≤ ¥50M, guest area ≤ 100 m²). A café opened later cannot use this.
  - All smoking rooms: walls and ceiling enclose the room; inflow at the door **≥ 0.2 m/s**; smoke exhausted outdoors.
  - The prescribed sign (標識) on the shop entrance and on the room door. **Under-20s may not enter** smoking rooms; this
    includes staff.
- Chains near stations often have a small glass **smoking booth** with its own extraction unit (one real example: the
  Kobe 珈琲館 above, [V]).
- **For our café:** a glass **加熱式たばこ専用喫煙室** of about 1.6 × 1.5 m at the back of the seating, or none at all.
  Either is realistic. A glass booth with a humming extraction fan and a dim light is a good horror prop.

### 2.3 Accessibility and toilets

- Saitama Prefecture's 福祉のまちづくり条例 covers restaurants and has a toilet standard sheet. I could not check the
  floor-area thresholds. [S] [Saitama facilities list](https://www.pref.saitama.lg.jp/a0601/fukumachi/seikatsukanrenshisetsu.html), [S] [toilet standard PDF](https://www.pref.saitama.lg.jp/documents/196300/04_benjo202510.pdf)
- The national Barrier-Free Act makes accessible toilets mandatory only for large buildings (about 2,000 m² and up).
  A 100 m² tenant is not obliged, but modern chains often fit one wheelchair-usable unisex toilet anyway. [K]
- No national rule ties the toilet count to the seat count for small shops; the hygiene rule only requires enough
  toilets for the staff. [V] [Okinawa checklist](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf)
  For 35-40 seats the norm is **2 toilets** (one wheelchair-usable unisex toilet of about 2.0 × 2.0 m plus one standard
  toilet of about 0.9 × 1.6 m), or 1 in a small kissaten. [K]

### 2.4 The zones of a real station café (front to back)

1. **Entrance / 風除室**: door mat, umbrella stand (August: summer showers), a sign stand on the pavement (A-board).
   Kissaten touch: a **food-sample showcase** (食品サンプル) facing the street. Wax and plastic replicas have been part of
   Japanese restaurant windows since the early 20th century. [S] [Food model (Wikipedia)](https://en.wikipedia.org/wiki/Fake_food)
2. **Queue + menu boards**: a hanging or wall menu board above the counter, a printed menu on the counter, a
   "seasonal" poster stand. In the chain format, guests **order and pay first** at the register (ご注文はレジにて).
   (Not checked in this session; commonly observed.) [K]
3. **Order counter + register**: POS tablet, card/IC terminal, cash drawer, receipt printer, tip-free (no tip jar in
   Japan); a **pastry/food showcase** at the counter front (refrigerated cake case + ambient bread rack). [K]
   A design article suggests an L-shaped counter with the **register near the entrance and the coffee machine further
   in**. [V] [moneyforward 3169](https://biz.moneyforward.com/restaurant/basic/3169/)
4. **Espresso bar** (staff side): the workflow starts at the register; separate espresso, milk and finishing stations;
   puck prep next to or under the grinder; pitcher rinser at the machine; batch brew and cold drinks **apart** from the
   espresso line so staff do not cross; a clear hand-off point. [V] [Espresso Parts workflow](https://www.espressoparts.com/blogs/news/how-to-design-an-espresso-workflow-that-actually-keeps-up)
5. **Pick-up point (お受け取り口)**: end of the bar, with a lamp or sign; then a **condiment station** (sugar, milk, straws,
   napkins, water) and, near the exit, a **tray return (返却口)** with a slot for trash sorting (燃えるゴミ / プラ / 缶・びん).
   Return and sorting are chain habits. [K]
6. **Siphon / pour-over corner** (kissaten touch): a raised counter with 4-6 counter seats where the master brews siphon
   and nel-drip coffee in front of guests; a shelf of mismatched fine cups behind. [K] Siphon coffee is a hallmark of
   kissaten. [S] [Kissaten (Wikipedia)](https://en.wikipedia.org/wiki/Kissaten), [S] [japan.travel kissaten](https://www.japan.travel/en/blog/kissaten-japans-old-school-coffee-shops/)
7. **Seating**: window counter (single guests, laptops, power outlets), 2-tops (joinable), a few 4-tops, **booths with
   velvet or leather benches** (kissaten), a sofa corner. A newspaper / magazine rack: kissaten customers read the day's
   newspapers and weekly magazines free. [V] [Canon 純喫茶 article](https://personal.canon.jp/articles/life-style/itoshino/list/junkissa)
   Kissaten service: water and oshibori (wet towel) brought to the seat and orders taken at the table. [V] same source
8. **Back kitchen** (light food: toast, sandwiches, Napolitan, pudding): see 3.2.
9. **Dry storage**: beans, cups, syrups, paper goods, milk cartons in the walk-past fridge.
10. **Staff room / office**: lockers, changing curtain, time recorder, shift chart, small safe, PC for orders, first-aid box.
11. **Toilets** off a short corridor, never opening into the kitchen. [V] (2.1)
12. **Back door + garbage**: steel door to the rear lane or the building's shared bin area; sorted bins, cardboard
    stack, the milk delivery crate. [K]

### 2.5 Dimensions for furniture and circulation

| Item | Value | Tag / source |
|---|---|---|
| Aisle, one person | about 600 mm | [V] [inshokuten 431](https://www.inshokuten.com/bukken/media/431) |
| Aisle, two people passing comfortably | about 900-1,200 mm (ideal 1,000) | [V] [inshokuten 431](https://www.inshokuten.com/bukken/media/431), [V] [moneyforward 3181](https://biz.moneyforward.com/restaurant/basic/3181/) |
| Kitchen / bar staff aisle | **min 800 mm, ideally 1,000 mm** | [V] [moneyforward 2188](https://biz.moneyforward.com/restaurant/basic/2188/) |
| Dining table height | 700 mm in Japan (US 29-30 in = 737-762 mm) | [V] [event21](https://event21.co.jp/tab_051.htm), [V] [Grand Rapids Chair](https://grandrapidschair.com/inspiration/blog/things-designers-know-restaurant-chair-height-table-and-chair-distance-more/) |
| Chair seat height | 420-450 mm (US 17-18 in = 432-457) | [V] [AllAbout 差尺](https://allabout.co.jp/gm/gc/439809/), [V] [Grand Rapids Chair](https://grandrapidschair.com/inspiration/blog/things-designers-know-restaurant-chair-height-table-and-chair-distance-more/) |
| 差尺 (seat to table top) | 290-300 mm (US 10-12 in = 254-305) | [V] [AllAbout](https://allabout.co.jp/gm/gc/439809/), [V] [Grand Rapids Chair](https://grandrapidschair.com/inspiration/blog/things-designers-know-restaurant-chair-height-table-and-chair-distance-more/) |
| High counter (guest) | 1,000 mm with stools of 575-675 mm seat height | [V] [event21](https://event21.co.jp/tab_051.htm) |
| Counter-height table / stool | 36 in (914 mm) with 24 in (610 mm) stools; bar 42 in (1,067) with 30 in (762) stools | [V] [Grand Rapids Chair](https://grandrapidschair.com/inspiration/blog/things-designers-know-restaurant-chair-height-table-and-chair-distance-more/) |
| Width per diner | 24 in (610 mm) for casual places; 30 in (762) for fine dining | [V] [Grand Rapids Chair](https://grandrapidschair.com/inspiration/blog/things-designers-know-restaurant-chair-height-table-and-chair-distance-more/) |
| 4-person table | 1,200-1,350 × 750-800 mm; square or round 800-1,000 | [V] [商店建築 PDF](https://test.shotenkenchiku.com/upload/save_image/055.pdf) |
| 2-person table | 600 × 600 mm (US 24 × 24 in seats two) | [V] [Grand Rapids Chair](https://grandrapidschair.com/inspiration/blog/things-designers-know-restaurant-chair-height-table-and-chair-distance-more/) |
| Bench (booth) seat depth | 500-550 mm; booth table 1,350-1,600 wide (along the bench) | [V] [商店建築 PDF](https://test.shotenkenchiku.com/upload/save_image/055.pdf) |
| Booth bench module | seat height 450, overall height 865, 620 deep (corner module 620 × 620) | [V] [MonotaRO box bench](https://www.monotaro.com/g/05220524/) |
| Staff work counter / back bar | 850 mm high (Japanese commercial standard 800 or 850), 600-750 deep | [K] |
| Customer side of the order counter | 1,000-1,100 mm (a step-up ledge in front of the 850-900 work top hides the mess) | [K] |
| Espresso machine counter | 850-900 mm, so the group heads are at about 1.2 m and the cup tray at about 1.35-1.4 m | [K] (machine height [V] 3.1) |
| Clearance behind a seated chair to a wall | 450-600 mm (a sitting guest plus someone squeezing past: 750+) | [K] |
| Door to toilet | 800 mm clear; wheelchair toilet 850-900 sliding door | [K] |

---

## 3. Equipment (generic, no brands in the build)

### 3.1 Bar

| Item | Real-world size (W × D × H, mm) | Notes | Tag / source |
|---|---|---|---|
| 2-group espresso machine | **816 × 500 × 504**, 42.5 kg | 2 brew boilers, 5.25 L steam boiler at 2 bar, **2 steam wands + hot-water tap**, 4.2 kW; cup-warmer tray on top [K] | [V] [Adexa spec](https://adexa.co.uk/Beverage-Equipment-32/Espresso-Coffee-Machine-265/commercial-espresso-coffee-machine-816-500-504mm-8-10-bar-adexa-lafranco106) |
| On-demand espresso grinder (×2: house + decaf/seasonal) | about 200 × 350 × 600 with hopper; hopper 1-1.5 kg | a portafilter fork; grinds by timer | [K] (typical spec range; [S] [Webstaurant grinder brochure](https://www.webstaurantstore.com/documents/pdf/brochure/on-demand_espresso_grinders.pdf)) |
| Bulk / filter grinder (for batch, siphon, drip) | about 250 × 400 × 650 | | [K] |
| Knock box (drawer type under the grinder, or a box) | box 180 × 180 × 150; drawer 300 wide | | [K] |
| Tamping mat + tamper + distributor | mat 200 × 150 | | [K] |
| Pitcher rinser in the counter | Ø 120-150 grate | | [V] concept [Espresso Parts](https://www.espressoparts.com/blogs/news/how-to-design-an-espresso-workflow-that-actually-keeps-up), size [K] |
| Milk pitchers 350 / 600 / 1,000 ml | Ø 75-95, 100-140 high | | [K] |
| Under-counter (table-type) fridge for milk | **1,200 × 450 × 800**, 165 L, −3 to 12 °C | its top is the bar work surface | [V] [table fridge spec](https://www.seikatsu-do.com/products/RT-120MTCG.html) |
| Under-counter ice machine | **500 × 450 × 800**, 36 kg ice a day, bin 10.5-18 kg | ice scoop in a holder, never left in the bin [K] | [V] [ice machine spec](https://www.seikatsu-do.com/products/IM-35M-2.html) |
| Batch brewer (twin) + 2 pump airpots 2.2 L | about 450 × 500 × 850 brewer; airpot Ø 160 × 420 | for the blend and the iced coffee (brewed double strength over ice) [K] | [K] ([S] [twin brewer spec](https://www.wasserstrom.com/wcsstore/WasserstromCatalogAssetStore/Attachment/BUNNSpec23400Twin.pdf)) |
| Iced-coffee dispenser / glass jug in the fridge | jug 1 L | | [K] |
| Blender (2 L jar, sound enclosure optional) | 200 × 220 × 450 | frozen drinks | [K] |
| Hot-water dispenser / tower | 250 × 400 × 500 | tea and Americano | [K] |
| Syrup rack + pump bottles | bottle Ø 75 × 330; rack 6 bottles 480 × 100 | vanilla, caramel, hazelnut, gum syrup (ガムシロップ portions also at the condiment station) | [K] |
| Cream-soda kit | melon / strawberry / blue syrup bottles, soda-water bottle or a CO₂ gun, cherry jar, ice-cream freezer (chest 600 × 550 × 850) | kissaten classic | [K] |
| Cup stacks | hot paper cups S/M/L Ø 80-90; ceramic cups 200 ml; glass tumblers 300-400 ml; saucer stacks | ceramics on the shelf above the machine and in the warmer | [K] |
| Dishwasher (under-counter) | **600 × 600 × 800 (820)**, rack 500 × 500, 90 s cycle | at the end of the bar / kitchen pass | [V] [dishwasher spec](https://www.seikatsu-do.com/products/JWE-400TUC3.html) |
| Bar sink | 1 bowl 450 × 360 × 180 inner (the main 2-bowl sink is in the kitchen) | | [V] size rule [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277) |
| Bar hand-wash basin | ≥ 360 × 280 inner, sensor tap | | [V] [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277) |
| POS: tablet on a stand + receipt printer + cash drawer | tablet 250 × 180; printer 145 × 195 × 150; drawer 410 × 415 × 100 | | [K] |
| Card / IC / QR terminal | 80 × 170 × 60 | QR code payment stand (PayPay-type stand in the build: generic, no logo) | [K] |
| Order pager stand / number stands | pager 80 × 80 × 20; number stand 60 × 60 × 150 | | [K] |
| Refrigerated cake showcase | 900 × 650 × 1,250 (2 shelves, curved glass) | | [K] |
| Ambient pastry / bread rack | 600 × 400 × 450 with acrylic lids | | [K] |

### 3.2 Kissaten corner

| Item | Size (mm) | Notes | Tag / source |
|---|---|---|---|
| Glass siphon, 3-cup | **160 × 95 × 350**, 360 ml | upper bowl, lower flask, stand, cloth filter, bamboo paddle | [V] [siphon spec](https://www.skroutz.gr/s/10024257/Hario-Technica-Syphon-Gyalino-Diafano-160x95x350mm-TCA-3.html) |
| Halogen beam heater under each siphon | about 150 × 200 × 120 | glows orange-red through the flask, a strong visual and lighting cue | [S] [beam heater page](https://maxicoffee.com/en-eu/hario-beam-heater-vacuum-coffee-maker-p-121691.html); size [K] |
| Alcohol lamp (old-style) | Ø 90 × 100 | alternative to the halogen heater; blue flame | [K] |
| Siphon row | 3-5 siphons on a 1,200 × 450 counter | | [K] |
| Nel (flannel) drip stand + drip kettle (細口ポット) | kettle 300 × 120 × 200, 1 L | used cloth filters kept in water in the fridge overnight | [K] |
| Pour-over cone, server, scale | cone Ø 115; scale 150 × 120 × 30 | | [K] |
| Coffee-cup display shelf | 1,800 × 250 × 900, 30-40 fine cups | the master picks a cup for each guest | [K] |
| Brass counter rail, bean canisters | canister Ø 120 × 180 | | [K] |

### 3.3 Back kitchen

| Item | Size (mm) | Notes | Tag / source |
|---|---|---|---|
| Upright 2-door fridge (or fridge-freezer) | 750 × 650 × 1,900 (2-door); 1,200 × 650 × 1,900 (4-door) | thermometer on the door | [S] [4-door fridge listing](https://tp291399.students.acg.edu/item/774623867); 2-door size [K] |
| Cold table (prep fridge) | 1,200 × 600 × 800 | sandwiches, salad | [V] table-type sizes [table fridge spec](https://www.seikatsu-do.com/products/RT-120MTCG.html) (450 D variant); 600 D [K] |
| 2-bowl sink | 1,200 × 600 × 800, bowls ≥ 450 × 360 × 180 | with backsplash 150 | [V] bowl rule [inshokuten 277](https://www.inshokuten.com/kitchen/magazine/277), frame [K] |
| Hand-wash basin (kitchen) | 450 × 350, sensor or lever tap, soap + alcohol, paper towel box | | [V] rule, size [K] |
| Gas range, 2 burners (Napolitan, boiling eggs) or IH | 600 × 600 × 800 | hood above | [K] |
| Toaster oven (commercial, 2-tier) | 500 × 400 × 350 | morning toast | [K] |
| Microwave | 500 × 400 × 300 | | [K] |
| Steamer / pudding oven | 600 × 500 × 600 | homemade pudding | [K] |
| Work table with under-shelf | 900-1,200 × 600 × 800 (stainless) | | [K] |
| Dish rack / wall shelf | 900 × 350 × 400 | | [K] |
| Electric water heater | 400 × 300 × 600 on the wall | | [K] |
| Grease trap | under the sink, 400 × 300 × 300 | | [S] [moneyforward 646](https://biz.moneyforward.com/restaurant/basic/646/), size [K] |
| Exhaust hood | 900 × 600, at about 1,800 above the floor | must clear the cook's head | [V] concept [商店建築](https://test.shotenkenchiku.com/upload/save_image/055.pdf), height [K] |
| Floor drain + grating | 150 wide channel | | [V] concept [Okinawa](https://www.pref.okinawa.jp/_res/projects/default_project/_page_/001/037/607/kijun_check.pdf) |

---

## 4. Materials, finishes, colours

The modern-chain and kissaten columns are [K] syntheses. The kissaten character ("a living Shōwa museum", lavish
interiors that cannot be made today, comfortable chairs, quiet BGM, newspapers) is from
[V] [Canon 純喫茶](https://personal.canon.jp/articles/life-style/itoshino/list/junkissa); further reading:
[S] [Metropolis kissaten history](https://metropolisjapan.com/japanese-kissaten/), [S] [Tokyo Weekender kissaten revival](https://www.tokyoweekender.com/food-and-drink/kissaten-revival/).

| Surface | Modern Japanese chain | Kissaten | **Our hybrid** |
|---|---|---|---|
| Floor | grey porcelain tile 600 × 600, or wood-look vinyl sheet | dark parquet, terracotta tile, red or brown carpet in the booths | **dark oak-look vinyl plank** in the guest area, a **black-and-cream checker tile** strip at the entrance and siphon counter, grey anti-slip tile in the bar and kitchen (impermeable, 2.1) |
| Walls | white or warm-grey paint, one feature wall of light wood slats, framed coffee photos | dark-stained wood wainscot (腰壁) to 1.0-1.2 m, cream plaster above, brick tile, mirrors | **walnut-stained wainscot to 1.1 m + cream plaster**, one exposed brick-tile wall behind the siphon counter, a few framed prints (generic, invented) |
| Ceiling | open black-painted ceiling with ducts, or white board | low, dark wood beams, cream plaster, sometimes coffered | **dark-painted open ceiling** over the bar (chain) and a **lowered wood-beam ceiling** (2.4 m) over the booths (kissaten) |
| Order / bar counter | light oak or white solid surface front, stainless work top, black quartz-look customer ledge | thick dark wood (欅 / walnut-look) with a brass foot rail | **dark wood counter front with vertical slats, brass foot rail, dark green or black stone-look top**; stainless staff work top behind |
| Tables | light oak veneer tops, black steel bases | dark wood, marble or formica tops, chrome or cast-iron pedestal bases | **dark wood or marble-look tops on black cast pedestal bases**; window counter in light oak (the chain side) |
| Chairs | moulded plywood or upholstered café chairs, grey or green fabric | bentwood chairs, deep red / bottle-green / mustard **velvet** or **brown leather** armchairs and booths, buttoned backs | **bottle-green velvet booths** with button tufting (signature), **brown leather-look** sofa corner, bentwood chairs at 2-tops, black high stools at the window |
| Glass | full-height clear glass front, vinyl logo cut on the glass | small panes, **stained glass** in the door or transom, frosted glass partitions | clear front glass with **white vinyl shop name** + a **stained-glass transom** over the door; ribbed glass partition by the smoking booth |
| Metal | black steel, stainless | brass, copper, chrome | **brass** (rails, lamp fittings, menu frames) + black steel |
| Accent colours | the brand colour (green, brown, red, blue) | deep red, bottle green, amber, cream | **bottle green + cream + walnut + brass**, with orange-amber light |

---

## 5. Lighting, hours and the night look

### 5.1 Colour temperatures and fixtures

| Zone | Fixture | Colour temperature | Level | Tag |
|---|---|---|---|---|
| Guest area | recessed LED downlights (Ø 100, every 1.8-2.4 m) dimmed | **2,700 K** (電球色) | 150-300 lx at the table | [K]; guidance: [S] [Panasonic shop lighting plan](https://www2.panasonic.biz/jp/lighting/plam/manual/plan/shop/), [S] [Iris Ohyama restaurant lighting](https://www.irisohyama.co.jp/b2b/itrends/articles/2666/), [S] [J-Net21 lighting](https://j-net21.smrj.go.jp/startup/manual/list9/9-1-8.html) |
| Booths | one **stained-glass pendant** per booth table (shade Ø 300-400, bottom at 1.5-1.6 m above the floor, 70 cm above the table) + small brass wall sconce | 2,400-2,700 K | warm pools, dark between | [K] |
| Siphon counter | 3 small glass pendants + the halogen heaters' red glow | 2,700 K | | [K] |
| Order counter / pick-up | track spots on the menu board and pastry case | 3,000 K, high CRI | brighter, 500 lx on the counter | [K] |
| Window counter | linear pendant or downlights | 2,700 K | | [K] |
| Bar work area (staff side) | LED strip under the upper shelves | 3,000-3,500 K | 500 lx on the work top | [K] |
| Kitchen, staff room, toilets | ceiling panel LED | **5,000 K** (昼白色); toilets 3,000 K | 300-500 lx | [K] |
| Exit sign | green 誘導灯 over the doors (front and back) | | always on | [K] fire code |
| Signage | internally lit protruding sign (突き出し看板) and a lit A-board | | on until closing | [K] |

### 5.2 The look over a day (from the street)

- **Day (7:00-17:00):** the glass front reflects the street; the inside reads darker than outside, with the warm pendants
  and the lit menu board visible. The sample showcase is lit by its own fluorescent/LED tube (cool white). [K]
- **Dusk (18:00-19:00 in mid-August, sunset ≈ 18:30 in Saitama [K]):** the café becomes the warmest light on the street:
  amber pools in the booths, the stained-glass shades glowing coloured, the protruding sign lit.
- **Night, open (19:00-21:00):** a full warm interior seen through the glass; guests at the window counter are lit from
  above and silhouetted.
- **Closing (21:00-22:00):** see 5.4.

### 5.3 Hours

Real references: 7:00-19:00 (park café), 8:00-21:00 (station-adjacent 1F kissaten chain), 9:00-20:30, 8:00-20:00. [V] (1.2 table)
**Recommended for our café:** 営業時間 **7:00-21:00**, L.O. 20:30, モーニング 7:00-11:00. Staff are in from 6:30 and
leave about 21:45. Mid-August = お盆: a realistic notice of changed hours (see 6.2). [K]

### 5.4 Closed at night (horror use)

What a real café looks like after closing [K]; cleaning steps are from typical checklists: [S] [Toast coffee-shop closing checklist](https://pos.toasttab.com/uk/blog/on-the-line/coffee-shop-opening-and-closing-checklist), [S] [SafetyCulture café closing procedure](https://safetyculture.com/library/hospitality/cafe-closing-procedure).

- **Chairs up**: bentwood chairs turned upside down on the tables so the floor can be mopped. Booths and sofas stay. The
  floor is wet in strips, with a yellow 「足元注意」 cone.
- **Shutter down**, or half down while the last staff leave (people duck under at about 1.2 m). The "準備中" plaque turns
  on the door; the A-board is inside behind the door.
- **Lights**: the guest area off; **only the bar under-shelf strip, the exit signs, the showcase compressor's small
  lights and the kitchen/staff-room light** stay on until the last person leaves. Afterwards only the green exit signs,
  a fridge's LED, the security panel's red LED and the street light through the glass.
- **Equipment at night**: the espresso machine is often **left on** in chains (heating at night, a faint click and
  hiss now and then) or turned off in small shops. The ice machine and fridges keep humming and dropping ice. [K]
- Cloth siphon filters in a water container in the fridge; portafilters upside down on the drip tray; blender jar
  drying; the till empty and open (a common habit to show thieves there is no money). [K]
- The night safe and the day's report in the staff room; the security system armed with a keypad by the back door. [K]

---

## 6. Signage and printed matter (Japanese, untranslated in the game)

### 6.1 Shop name (invented)

`Tools/world/layout/NAMES.md` already lists two invented coffee shops in the layout: **喫茶ひぐらし** ("small café on the
ground floor") and **喫茶 松風**. The sample text below uses **ひぐらし珈琲店** as a placeholder, which fits mid-August
(the higurashi cicada's evening call). **Flag for the lead:** "Higurashi" is also strongly associated with the horror
visual novel *Higurashi no Naku Koro ni*. If that echo is unwanted, use a name like **珈琲 松風** (already in NAMES.md)
or a new invented one. This is a naming choice for the lead, not a legal issue. The final name must be added to
NAMES.md by the layout script.

### 6.2 Example sign texts

Entrance and facade:
```
ひぐらし珈琲店
珈琲・軽食・甘味
COFFEE & KISSA

営業時間　7:00〜21:00（L.O. 20:30）
モーニング　7:00〜11:00
定休日　なし（年末年始を除く）

営業中　／　準備中        (two-sided wooden plaque on the door)
本日は終了いたしました
お盆期間中の営業時間のお知らせ　8月13日（木）〜16日（日）　8:00〜19:00
臨時休業のお知らせ
店内全席禁煙　加熱式たばこ専用喫煙室あり
加熱式たばこ専用喫煙室　20歳未満の方の立ち入りはできません      [S] sign rules, wording [K]
Free Wi-Fi
各種キャッシュレス決済ご利用いただけます
ベビーカーでのご入店もどうぞ
```
(In August 2026, 13 August is a Thursday. [K] Check against the game's calendar.)

Counter and seating:
```
ご注文・お会計はこちらでどうぞ
お受け取り口
返却口　ありがとうございました
燃えるゴミ　／　プラスチック　／　缶・びん　／　氷・飲み残し
お水・おしぼりはセルフサービスです       (chain side)
お冷やはお席までお持ちします             (kissaten side; choose one per zone)
コンセントはカウンター席でご利用いただけます
Wi-Fi　SSID: HIGURASHI_FREE　パスワードはレシートに記載しております
混雑時は90分制とさせていただきます
お席の確保は商品をお受け取りの後にお願いいたします
本日のおすすめ
期間限定　夏のクリームソーダ
新聞・雑誌はご自由にお読みください。お読みになった後は元の場所へお戻しください。
```

Staff and hygiene:
```
関係者以外立入禁止
STAFF ONLY
従業員専用
手洗い・消毒の徹底
正しい手洗いの手順（1〜6）
食品衛生責任者　〇〇〇〇
防火管理者　〇〇〇〇
飲食店営業許可証（さいたま市保健所長）      (framed; invented permit number)
冷蔵庫温度記録表
清掃チェック表
従業員健康チェック表（下痢・発熱・嘔吐・手指の傷）
火の元確認
裏口施錠確認
ゴミ収集日　燃えるゴミ：月・木　資源：水　びん・缶：金   (invented schedule)
非常口
消火器
```

Toilet:
```
お手洗い
トイレットペーパー以外のものは流さないでください
いつもきれいにご利用いただきありがとうございます
多目的トイレ / バリアフリートイレ
```

### 6.3 Menu with realistic mid-2020s prices

Anchors: a large chain's blend coffee went from **¥280 to ¥300** [S] ([Impress Watch image title](https://www.watch.impress.co.jp/img/ipw/docs/2121/792/html/doutor_01_o.jpg.html));
at its 2024 park café: blend from ¥300, berry-lemonade soda ¥500, sandwich ¥490, pasta ¥960 [V] ([Impress 1611261](https://gourmet.watch.impress.co.jp/docs/news/1611261.html)).
Kissaten and full-service chains charge more (blend ¥500-650, cream soda ¥650-800, Napolitan ¥950-1,200). [K]
The rising price of coffee beans has hit kissaten hard (many unprofitable, record closures in fiscal 2024).
[S] [zaikei 2834671](https://www.zaikei.co.jp/releases/2834671/)
Our hybrid sits between the two (all prices tax included) [K]:

```
珈琲
  ブレンドコーヒー（S/M/L）          380 / 430 / 480
  サイフォン珈琲　〜マスターの一杯〜      580
  ネルドリップ　深煎り                  620
  アイスコーヒー（S/M/L）            400 / 450 / 500
  カフェ・ラテ（ホット/アイス）           450
  カフェ・モカ                          500
  ウインナーコーヒー                     550
  カフェ・オ・レ                         450
紅茶・その他
  紅茶（レモン/ミルク）                   420
  ロイヤルミルクティー                    520
  ミックスジュース                       550
  コーヒーフロート                       620
  クリームソーダ（メロン/いちご/ブルー）    650
  レモンスカッシュ                       500
軽食
  ナポリタン（サラダ付き）                980
  ピザトースト                          680
  ミックスサンド                         650
  たまごサンド                          620
  厚切りバタートースト                    380
  小倉トースト                          450
甘味
  自家製プリン（固め）                    450
  プリン・ア・ラ・モード                  850
  ベイクドチーズケーキ                    480
  ホットケーキ（2枚）                    600
  チョコレートパフェ                     780
モーニング（7:00〜11:00）
  Aセット　ドリンク代のみ ＋ トースト・ゆで卵
  Bセット　ドリンク代 ＋150円　トースト・ゆで卵・サラダ
  Cセット　ドリンク代 ＋250円　たまごサンド・サラダ
ケーキセット　お好きなケーキ＋ドリンク　ドリンク代 ＋350円
テイクアウトは税率が異なります（8%）       (takeout is taxed at 8 %, eat-in at 10 %) [K]
```
The "drink price only" morning set (トースト + ゆで卵) is the Nagoya kissaten custom that the big kissaten chains spread
nationwide. [S] [Tabelog Nagoya morning](https://tabelog.com/matome/21051/), details [K]

---

## 7. Staff-side life

### 7.1 Shifts (a 7:00-21:00 café with 37 seats) [K]

| Code | Hours | Who | Main duties |
|---|---|---|---|
| 早 (open) | 6:30-15:00 | 1 shift leader + 1 | 開店作業, morning rush 7:30-9:00 |
| 中 (mid) | 10:00-19:00 | 1-2 | lunch 11:30-13:30, kitchen |
| 遅 (close) | 14:00-21:45 | 1 leader + 1 (student) | evening, 閉店作業 |
| 休 | | | |

Typical staffing: 2-3 on the floor at peaks, 2 at night. The protagonist as a part-timer on 遅 means **closing alone or in
pairs at night**, which is a realistic horror hook. [K]

### 7.2 開店作業 (opening) checklist [K; structure after [S] [Toast checklist](https://pos.toasttab.com/uk/blog/on-the-line/coffee-shop-opening-and-closing-checklist)]

1. Disarm security, unlock the back door, time card (タイムカード打刻)
2. Change into uniform, hand wash, fill in the health check sheet (HACCP [V] 2.1)
3. Lights and air conditioning on (August: AC to 25-26 °C)
4. Espresso machine on (heat-up 20-30 min), grinders: dial in, test shots, discard
5. Batch brew the first blend; brew double-strength iced coffee
6. Count the till float (釣銭準備), log in to the POS
7. Fridge and freezer temperatures into the log; milk delivery checked and dated
8. Showcase: put out cakes and bread with price cards
9. Morning prep: boil eggs, slice bread
10. Newspapers into the rack; magazines replaced
11. Outside: sweep, wipe the glass, put out the A-board, turn the plaque to 「営業中」, raise the shutter

### 7.3 閉店作業 (closing) checklist [K; [S] [SafetyCulture](https://safetyculture.com/library/hospitality/cafe-closing-procedure)]

1. L.O. 20:30; bring in the A-board; plaque to 「準備中」 at 21:00
2. Food waste weighed and logged; showcase emptied into the fridge
3. Espresso machine: backflush with detergent, soak portafilters and baskets, purge and wipe the steam wands, drip tray
4. Grinders: empty the doser chute, brush; hopper covered
5. Siphons: wash the flasks, filters into water in the fridge
6. Dishwasher: last load, drain, clean the filters
7. Wipe tables, **chairs up**, sweep and mop
8. Toilets: check and refill paper
9. Garbage sorted and out to the back (燃えるゴミ / プラ / 缶・びん / 段ボール)
10. Till count (レジ締め), daily report (日報), cash into the safe
11. Gas valve, ice machine left on, fridges closed, back door locked
12. Lights off, security on, **shutter down**, leave by the back door or the side door

### 7.4 Uniform [K]

Chain side: black or brown long **apron** (胸当て or waist apron) with the shop name embroidered, white or black shirt,
black trousers, a cap or bandana for the kitchen, name badge (名札) with a first name in katakana or kanji.
Kissaten side: the master in a white shirt, black vest and bow tie. Our hybrid: **dark-green full apron over a white
shirt**, black trousers, black shoes (non-slip), a name badge.

### 7.5 Staff room contents (5-6 m²) [K]

Steel lockers (6 units, 900 × 515 × 1,790), changing curtain, a small table and 2 folding chairs, a mini fridge for staff
drinks, a mirror (身だしなみチェック), a **time recorder** with a card rack, a **shift chart** (シフト表 8月) on a cork
board, notices (連絡ノート, a sales target, the health-check sheet, the garbage schedule, a "new seasonal drink" recipe
card), a desk with a PC and an order binder, a **small safe** under the desk, a first-aid box, a fire extinguisher, an
umbrella hook, the security keypad by the back door, cardboard boxes of paper cups stacked to the ceiling, a spare apron
rack. Gameplay hooks: the 連絡ノート (handwritten notes between staff), the time card, the shift chart with one name
crossed out, the safe, the security keypad.

---

## 8. Sound sources (for the later audio pass)

All [K] (no audio measurements were done here; levels follow the S§ audio spec when built).

| Source | Character | When |
|---|---|---|
| Espresso grinder | 1-3 s high whine, crunchy | every espresso drink |
| Portafilter knock | two dull wooden knocks on the knock box | after every shot |
| Group head | pump buzz (vibratory) or hum (rotary), water rush, drip | 25-30 s per shot |
| Steam wand | hiss then the "paper tearing" sound of milk texturing, rising pitch as it heats, final screech if overheated | milk drinks |
| Steam purge | short loud hiss | before and after steaming |
| Machine boiler | occasional click of the heating element relay, low hiss from the pressure valve | always (even at night if left on) |
| Ice machine | low compressor hum, periodic **crash of ice dropping** into the bin, water fill trickle | always |
| Fridges and showcase | compressor hum cycling on and off, a buzzing fluorescent tube in the sample showcase | always |
| Dishwasher | water spray, drain gurgle, door clunk, steam | busy times and closing |
| Blender | very loud whirr with ice crunch | frozen drinks |
| Siphon | heater clicks on, bubbling, the "gulp" of coffee drawing down | kissaten orders |
| Drip kettle | thin pouring stream | pour-over |
| POS / register | touch-screen beeps, receipt printer chatter, cash drawer slam and bell | every order |
| Pager | buzzing vibration on the table | food ready |
| Door | automatic-door motor and chime (入店チャイム), or a brass door bell | guests |
| Air conditioning | ceiling cassette hum and airflow; August = always on | always |
| Extraction fan | smoking booth fan hum, kitchen hood roar | always / cooking |
| BGM | quiet jazz or bossa nova piano (copyright-free) from ceiling speakers, kept low so it does not disturb conversation | open hours ([V] the quiet-BGM point: [Canon 純喫茶](https://personal.canon.jp/articles/life-style/itoshino/list/junkissa)) |
| Ceramic and cutlery | cups on saucers, spoons, plates in the dish rack | always |
| Outside | cicadas (higurashi at dusk, abura-zemi by day), the railway crossing bells, Route 122 traffic, rain on the awning | windows |
| Shutter | electric roll-up motor and rattle, or a manual shutter pulled down with a hook | open / close |

---

## 9. Design brief for our café

### 9.1 Recommendation

- **Unit:** ground floor of a 3-storey mixed-use building, **7.2 m frontage × 14.0 m depth = 100.8 m² (≈ 30.5 坪)**.
  Clear ceiling 2.8 m (open, dark) over the bar and window; lowered to 2.4 m with wood beams over the booths. Upper
  floors: offices/flats with a separate stair door at the left of the facade. [K]
- **Capacity:** **37 seats** (1.21 per 坪, inside the café range [V] 1.1), plus about 4 staff = 41, so a 防火管理者 is required (sign) [V].
- **Format:** order and pay at the register (chain), drinks handed over at the pick-up point, food brought to the table
  with a number stand; water self-service at the condiment station; the kissaten counter has full service. [K]
- **Hours:** 7:00-21:00, L.O. 20:30, morning set 7:00-11:00. Staff in 6:30-21:45.

### 9.2 Zone list (m²)

| # | Zone | Area m² | Notes |
|---|---|---|---|
| 1 | 風除室 (entrance lobby) | 2.7 | 1.8 × 1.5, two automatic sliding doors; umbrella stand, mat |
| 2 | Window counter strip incl. food-sample showcase | 7.0 | 6 high seats facing the street; showcase 0.9 m built into the facade beside the door |
| 3 | Queue, menu wall, order counter front, pick-up, condiment station, tray return | 6.0 | customer side of the bar, 1.2 m aisle |
| 4 | Bar (front counter + 1.0 m staff aisle + back bar) | 13.5 | 2.25 m deep × 6.0 m long along the right wall; register at the front, espresso in the middle, pick-up at the back end |
| 5 | Siphon counter (staff side) | 4.5 | continuation of the bar, 5 counter seats on the guest side |
| 6 | Guest seating + aisles | 35.0 | 3 velvet booths (12), 5 two-tops (10), sofa corner (4), siphon counter seats (5) |
| 7 | 加熱式たばこ専用喫煙室 | 2.4 | glass, 1.6 × 1.5, exhaust fan; standing only, a ledge for cups |
| 8 | Kitchen | 10.0 | 2.8 × 3.6 behind the bar; pass-through window to the bar |
| 9 | Dry storage | 2.5 | shelving, beans, paper goods |
| 10 | Staff room + office/safe | 6.0 | lockers, time card, desk, safe |
| 11 | Toilets | 6.2 | wheelchair-usable unisex 2.0 × 2.0 + standard 0.9 × 1.6 + small hand-wash area |
| 12 | Back corridor + back door | 3.5 | 1.0 m wide; security keypad, fire extinguisher, exit sign |
| — | **Total inside** | **99.3** | the rest is walls |
| 13 | Outdoor bin area (shared, rear lane) | 2.0 | outside the unit |

Seat count: 6 (window) + 12 (booths) + 10 (two-tops) + 4 (sofa) + 5 (siphon counter) = **37**.

### 9.3 Suggested plan (not to scale; street at the bottom, x 0 = left wall)

```
z=14.0  +---------------------------------------------------+
        | WC acc. | WC | stor. | staff room |  KITCHEN       |
        | 2.0x2.0 |    | 2.5m2 | lockers,   |  2-bowl sink,  |
        |         |    |       | safe, desk |  2-door fridge,|
        +----+----+----+-------+------------+  cold table,   |
        | back corridor -> BACK DOOR (left) |  range, hood,  |
z=10.4  +-----------------------------------+--pass window---+
        | [booth]        sofa corner        | SIPHON COUNTER |
        | [booth]      [smoking booth]      |  5 stools      |
        | [booth]     2-top 2-top 2-top     |----------------|
        |              2-top 2-top          | pick-up        |
        |                                   | espresso bar   |
        |       main aisle 1.2 m  ->        | grinders       |
        |   newspaper rack   condiments     | register, POS  |
        |   tray return                     | pastry case    |
z=1.8   +--------+--------------------------+----------------+
        | 風除室  | sample | window counter, 6 high stools      |
z=0     +==DOOR==+showcase+====== glass front, shutter box ====+
        x=0     1.8      2.8                                  7.2
```
Bar strip: x 4.95-7.2 (customer counter 0.6 deep at 1.05 m high, staff aisle 1.0, back bar 0.65 deep at 0.85 m high).
Espresso line from front to back: pastry case → register → grinders → machine (milk fridge under) → ice bin/blender
→ pick-up → dishwasher at the kitchen pass. Batch brewer and hot water on the back bar opposite the register (so filter
coffee never crosses the espresso line, [V] 2.4 item 4).

### 9.4 Props (about 90), approximate sizes in metres (W × D × H) [K unless marked]

**Facade and entrance**
1. Roll-up steel shutter with box: 7.2 × 0.35 × 0.45 box; slats 7.2 × 3.0
2. Aluminium glass front with door frames: 7.2 × 0.1 × 2.7
3. Automatic sliding door (pair): 1.6 × 0.1 × 2.1 each leaf 0.8
4. Stained-glass transom panel: 1.6 × 0.05 × 0.4
5. Protruding lit sign (突き出し看板): 0.5 × 0.15 × 1.2
6. Facade name band sign: 5.0 × 0.1 × 0.6
7. A-board menu stand: 0.6 × 0.5 × 1.1
8. Food-sample showcase (4 shelves, lit): 0.9 × 0.45 × 1.6
9. Food-sample replicas (Napolitan plate, cream soda glass, pudding, toast, parfait): 0.1-0.25 each
10. 営業中 / 準備中 hanging plaque: 0.3 × 0.01 × 0.12
11. Umbrella stand (12 slots): 0.5 × 0.25 × 0.55
12. Door mat: 1.5 × 0.9 × 0.01
13. Hours and notices sticker set on the glass: 0.4 × 0.6

**Customer counter and bar**
14. Order counter (dark wood slatted front, brass rail): 6.0 × 0.6 × 1.05
15. Back bar cabinet with shelves above: 6.0 × 0.65 × 0.85 (+ shelves to 2.2)
16. Hanging menu board (lit, 3 panels): 2.4 × 0.05 × 0.8
17. Refrigerated cake showcase: 0.9 × 0.65 × 1.25
18. Ambient bread rack with acrylic lids: 0.6 × 0.4 × 0.45
19. POS tablet on stand: 0.25 × 0.2 × 0.3
20. Receipt printer: 0.15 × 0.2 × 0.15
21. Cash drawer: 0.41 × 0.42 × 0.1
22. Card / QR terminal: 0.08 × 0.17 × 0.06
23. Pager stack / number stands: 0.08 × 0.08 × 0.15
24. Printed counter menu (A3 laminated): 0.42 × 0.3
25. 2-group espresso machine: 0.82 × 0.5 × 0.5 [V]
26. On-demand espresso grinder (×2): 0.2 × 0.35 × 0.6
27. Bulk grinder: 0.25 × 0.4 × 0.65
28. Knock box: 0.18 × 0.18 × 0.15
29. Tamping station + tamper: 0.2 × 0.15 × 0.1
30. Portafilters (×4): 0.3 × 0.1 × 0.1
31. Pitcher rinser (counter inset): Ø 0.15
32. Milk pitchers (×6): Ø 0.08-0.1 × 0.1-0.14
33. Under-counter milk fridge: 1.2 × 0.45 × 0.8 [V]
34. Under-counter ice machine: 0.5 × 0.45 × 0.8 [V]
35. Ice scoop and holder: 0.25 × 0.1 × 0.1
36. Twin batch brewer: 0.45 × 0.5 × 0.85
37. Pump airpots (×3): Ø 0.16 × 0.42
38. Hot-water tower: 0.25 × 0.4 × 0.5
39. Blender: 0.2 × 0.22 × 0.45
40. Syrup rack with 6 pump bottles: 0.48 × 0.1 × 0.33
41. Cream-soda syrup bottles (3 colours) + soda bottles: Ø 0.07 × 0.3
42. Ice-cream chest freezer (for floats): 0.6 × 0.55 × 0.85
43. Paper cup dispensers (3 sizes): Ø 0.1 × 0.6
44. Ceramic cup and saucer stacks: Ø 0.15 × 0.3
45. Glass tumbler rack: 0.5 × 0.5 × 0.1
46. Bar sink (1 bowl): 0.6 × 0.6 × 0.85
47. Hand-wash basin with sensor tap + soap/alcohol + towel box: 0.45 × 0.35 × 0.85
48. Under-counter dishwasher: 0.6 × 0.6 × 0.82 [V]
49. Dish racks (500 × 500): 0.5 × 0.5 × 0.1 [V]
50. Pick-up lamp / お受け取り口 sign: 0.3 × 0.1 × 0.15
51. Condiment station (sugar, milk, straws, napkins, water server): 0.9 × 0.45 × 1.0
52. Water dispenser / pitcher: 0.3 × 0.4 × 0.5
53. Tray return shelf with trash-sorting slots: 1.2 × 0.5 × 1.0
54. Trays stack: 0.45 × 0.32 × 0.15

**Kissaten corner**
55. Siphon counter (dark wood, brass rail): 3.0 × 0.6 × 1.0 (guest side), 0.85 staff side
56. Glass siphons (×4): 0.16 × 0.1 × 0.35 [V]
57. Halogen beam heaters (×4): 0.15 × 0.2 × 0.12
58. Alcohol lamp (spare): Ø 0.09 × 0.1
59. Drip kettle (細口ポット): 0.3 × 0.12 × 0.2
60. Nel-drip stand + server: 0.15 × 0.15 × 0.3
61. Cup display shelf with 30-40 fine cups: 1.8 × 0.25 × 0.9
62. Bean canisters (×6): Ø 0.12 × 0.18
63. Counter stools (bentwood/brass, ×5): Ø 0.38 × 0.7 seat height

**Seating**
64. Velvet booth benches (×6, bottle green, button tufted): 1.3 × 0.6 × 1.1 (seat height 0.45)
65. Booth tables (×3, marble-look, pedestal base): 1.2 × 0.7 × 0.7
66. Two-top tables (×5): 0.6 × 0.6 × 0.7
67. Bentwood chairs (×10): 0.42 × 0.5 × 0.82 (seat 0.43)
68. Leather-look 2-seat sofas (×2): 1.3 × 0.75 × 0.75 (seat 0.42)
69. Low sofa table: 0.9 × 0.6 × 0.5
70. Window counter (light oak, power outlets): 4.1 × 0.45 × 1.0
71. High stools (×6): Ø 0.36 × 0.68 seat height
72. Stained-glass pendants (×5): Ø 0.35 × 0.3 shade, 1.0 cord
73. Brass wall sconces (×6): 0.15 × 0.2 × 0.3
74. Downlights (×16): Ø 0.1
75. Newspaper and magazine rack with paper holders: 0.6 × 0.3 × 1.2
76. Table items: sugar pot, napkin holder, number stand, ashtray-free 禁煙 card: 0.05-0.12
77. Oshibori and tray, water glasses: Ø 0.07 × 0.1
78. Framed prints / mirror (×4): 0.5 × 0.03 × 0.7
79. Smoking booth (glass, frame, extraction unit, ledge): 1.6 × 1.5 × 2.3
80. Ceiling AC cassette (×2): 0.84 × 0.84 × 0.25
81. Ceiling speakers (×4): Ø 0.2
82. Exit signs (誘導灯, ×2): 0.4 × 0.05 × 0.15
83. Potted plant (fake, lobby): 0.4 × 0.4 × 1.2

**Kitchen**
84. 2-door upright fridge with door thermometer: 0.75 × 0.65 × 1.9
85. Cold table (prep fridge): 1.2 × 0.6 × 0.8
86. 2-bowl stainless sink with backsplash: 1.2 × 0.6 × 0.8 (+0.15)
87. Kitchen hand-wash basin: 0.45 × 0.35 × 0.85
88. 2-burner gas range + exhaust hood: 0.6 × 0.6 × 0.8; hood 0.9 × 0.6 × 0.5 at 1.8
89. Commercial toaster oven: 0.5 × 0.4 × 0.35
90. Microwave: 0.5 × 0.4 × 0.3
91. Stainless work table with under-shelf: 1.2 × 0.6 × 0.8
92. Wall shelves and dish rack: 0.9 × 0.35 × 0.4
93. Electric water heater (wall): 0.4 × 0.3 × 0.6
94. Grease trap lid in the floor: 0.4 × 0.3
95. Floor drain grating: 1.0 × 0.15
96. Lidded pedal bins (×3, sorted): 0.4 × 0.35 × 0.6
97. Temperature log and cleaning checklist clipboards: 0.23 × 0.32

**Back of house**
98. Storage shelving (steel, 4 tiers): 0.9 × 0.45 × 1.8
99. Cardboard boxes (cups, beans 10 kg bags): 0.4 × 0.3 × 0.3
100. Steel lockers (6 units): 0.9 × 0.52 × 1.8
101. Time recorder + card rack: 0.2 × 0.15 × 0.3; rack 0.3 × 0.05 × 0.5
102. Cork board with shift chart and notices: 0.9 × 0.02 × 0.6
103. Desk + PC + chair: 1.0 × 0.6 × 0.7
104. Small safe: 0.4 × 0.4 × 0.45
105. Mirror (身だしなみ): 0.4 × 0.02 × 0.9
106. Staff mini fridge: 0.45 × 0.5 × 0.85
107. Mop sink + mop bucket + yellow 足元注意 cone: 0.5 × 0.5 × 0.6; cone 0.3 × 0.3 × 0.65
108. Back door (steel) with security keypad: 0.9 × 0.05 × 2.0; keypad 0.12 × 0.03 × 0.15
109. Fire extinguisher: Ø 0.15 × 0.5
110. Outdoor sorted bins + cardboard stack + milk crate: bin 0.6 × 0.6 × 0.9

**Toilets**
111. Western toilet with washlet: 0.4 × 0.7 × 0.8
112. Wall-hung washbasin with mirror: 0.5 × 0.4 × 0.8
113. Grab bars (wheelchair toilet): 0.6-0.8 long
114. Baby-changing table (fold-down): 0.85 × 0.55 × 0.15

The list has more than 100 entries; the core 60 for a first pass are 1-3, 5, 7-8, 10, 14-17, 19, 21, 25-26, 28, 32-34,
36-37, 39-40, 43-44, 47-48, 51, 53, 55-57, 59, 61, 63-75, 79-80, 84-88, 91, 96, 98, 100-104, 107-108, 111-112.

### 9.5 Open items for the lead

- Shop name: placeholder ひぐらし珈琲店 (6.1 note on the visual-novel echo); add the final name to NAMES.md.
- Smoking booth: 加熱式たばこ専用喫煙室 (drinks allowed) or none (2.2).
- Is the café one of the existing lots in `Assets/Iwatsuki/Layout/iwatsuki_layout.json`? As of 2026-12-11 the layout has
  `b_mound_apartment80s` (喫茶ひぐらし, footprint 16.0 × 10.0 m, 3 storeys, `shop_glass`, 1980s white block in scaffolding)
  and `b_r122n_11` (喫茶 松風, 8.25 × 9.84 m, 2 storeys, `shop_shutter`). Both are wider and shallower than the
  7.2 × 14.0 m default. Two ways to fit:
  (a) 喫茶 松風 lot: about 8.0 × 9.6 m ≈ 77 m² inside. Drop to about 28 seats (two booths, four two-tops, five window
  seats, five siphon-counter seats, a two-seat sofa), with kitchen 8 m², one wheelchair-usable toilet only, staff room
  4.5 m². The bar runs across the back third and the kitchen sits behind it.
  (b) 喫茶ひぐらし block: take about 10 m of the 16 m frontage (10 × 9.6 ≈ 96 m²) and keep the 9.2 zone list, with the
  bar along the back wall instead of the side wall. The stair door to the flats goes in the remaining width.
- Things to confirm before building on them: Saitama City 保健所 sink and hand-wash sizes, the smoking-room details, and the
  [K] prices (one fetch each when the budget allows).
