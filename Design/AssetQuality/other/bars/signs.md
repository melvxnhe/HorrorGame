# Bar: `signs` (signals, traffic signs, mirrors, bus stops, boards, barriers, cones, bollards, banners)

Written 2026-12-25. Sizes in mm unless a unit stands behind the number.
**How sure a number is.** **[S1]..[S5]** = read in a source listed at the end of section 2. **[M]** = measured by me off a drawing in such a source (about +-5 %). **[C]** = measured in or calculated from our own files. **[K]** = trade knowledge, **no page opened**: the shared page budget ran out after five documents, later pages could only be found, not read. Check every [K] number once on a photo before you model a part from it.

Pictures: **D** = `Captures/world/unity/Iwatsuki_Day`, **E** = `.._Evening`, **N** = `.._Night`; numbers in brackets = crop box x0,y0-x1,y1 in the file.

## 1. What exists
245 placed pieces, about 84,000 triangles, about 860 renderer x material slots, 43 own picture sets (47 PNG) of about 26.7 MB [C]. **No normal map and no smoothness map in the whole family.** Only 3 kits have a LOD.
All pictures 1024 x 1024 (512 on import for A-board, clock, ped signal, address, store, barrier lamp), normal-quality compression: colour fringes on red and blue letters.
"Near" = distance to the walk routes, nearest / median; the player walks freely, so everything not behind a fence can be seen from 0.5 m. "Frames" = how many of the 244 capture frames have one within 30 m (screen time, my guess from it).

| Asset (`Assets/Iwatsuki/Art/Kit/`) | Tris | Materials | Placed | Near, m | Frames |
|---|---|---|---|---|---|
| `Prop_TrafficSignalArm` (+ `_375 _400 _425 _425M`) | 634 | 6 | 7 | 1.1 / 10.3 | 33 |
| `Prop_PedSignal` | 258 | 4 | 16 | 1.2 / 9.7 | 32 |
| `Prop_SignStop` | 306 / 50 | 4 | 9 | 2.0 / 8.0 | 49 |
| `Prop_SignRound` (ped + bike 2, 40 x2, 30 x2) | 232 | 3 | 6 | 2.0 / 9.7 | 45 |
| `Prop_SignDirection` (3 texts) | 168 | 3 | 3 | 10.5 / 15.9 | 0 |
| `Prop_SignVertical` (愛宕神社) | 168 | 3 | 1 | 2.0 | 21 |
| `Prop_CurveMirror` / `_2` | 468 / 816 | 2 | 8 / 7 | 4.2 / 27.8 | 37 |
| `Prop_AddressPlate` | 12 | 2 | 7 | 4.6 / 12.6 | 0 |
| `Prop_InfoBoard` (3 pictures for 5 boards) | 44 | 3 | 5 | 3.3 / 7.3 | 22 |
| `Prop_NoticeBoard` | 44 | 3 | 5 | 4.1 / 22.7 | 18 |
| `Prop_DetourBoard` | 60 | 4 | 1 | 47.5 | 0 |
| `Prop_RoadworksBarrier` | 542 / 150 | 5 | 25 | 14.0 / 25.8 | 2 |
| `Prop_RoadworksSign` | 82 | 6 | 3 | 14.3 / 24.9 | 2 |
| `Prop_Cone` | 438 | 3 | 29 | 8.6 / 23.0 | 5 |
| `Prop_StoneBollard` | 126 / 35 | 2 | 12 | **1.0 / 1.8** | 40 |
| `Prop_SteelBollard` | 312 | 3 | 24 | **2.4 / 2.7** | 21 |
| `Prop_OrangePost` / `Prop_ChainBarrier` / `Prop_RopeFence` | 108 / 184 / 720 | 3 / 2 / 2 | 4 / 1 / 9 | nearest 43.8; 19.5; 14.0 | 0 |
| `Prop_HydrantSign` | 224 | 4 | 9 | 7.6 / 14.7 | 16 |
| `Prop_ABoard` | 272 | 5 | 4 | 1.7 / 12.4 | 15 |
| `Prop_Nobori` / `_B` | 268 / 306 | 3 / 4 | 22 / 12 | **1.7** / 39.1; `_B` **1.6** / 9.9 | 39 / 17 |
| `Prop_PSign` / `Prop_ParkingSignWhite` | 168 / 44 | 3 / 3 | 4 / 1 | 14.1 / 50.3; 19.2 | 10 / 0 |
| `Prop_StorePoleSign` (8 m) | 50 | 3 | 1 | 38.3 | 0 |
| `Prop_PoleClock` | 706 | 5 | 2 | 7.7 / 8.6 | 21 |
| `Prop_SaleSign` | 148 | 5 | 4 | 6.9 / 24.2 | 9 |
| `Transit_BusStop_*` (one with bench) | 478 (842) | 8 (10) | 4 | **1.4** / 90 | 13 |

Not here: the crossing's lamps, barrier, crossbuck and its 踏切 plates are written up in `train.md`; station signs in `rail.md`.
Generators: `Tools/world/blender/streets_kit.py` (`traffic_signal_arm` 189, `ped_signal` 217, `curve_mirror` 233, `store_pole_sign` 326, `pole_sign` 341, `two_post_board` 357, `detour_board` 368, `address_plate` 389, `cone` 524, `orange_post` 543, `roadworks_sign` 753); `streets_small.py` (`stone_bollard` 50, `stop_sign` 65, `roadworks_barrier` 152); `streets_fill.py` (`hydrant_sign` 854, `steel_bollard` 920, `pole_clock` 1173, `nobori` 1194, `a_board` 1229, `sale_sign` 1323, `rope_fence` 1337); `transit/transit_build.py bus_stop` 52. Pictures: `textures/streets_textures.py` `tex_signs` 585, `tex_signals` 829; `streets_fill_textures.py` (`grime` 23, `sign_hydrant` 71, `clock_face` 143, `nobori` 161, `a_board` 192, `sale_signs` 205); `transit/transit_textures.py`.

**Must not change (code hangs on it):** prop ids and prefab names; the material slot names `IW_Signal_<Green|Amber|Red>_<On|Off>` and `IW_PedSignal_<Red|Green>_<On|Off>` (`IwSignalController`, `BuildSignalLenses` in `IwWorldBuilder.Traffic.cs`), each lens its own slot; road glow of the signals (`Iwatsuki/Road Glow`, FR-175) follows the heads; `Prop_RoadworksBarrier` / `_Sign` are also set up by `IwWorldBuilder.Trains.cs` (TL-23); the collider boxes in `streets_small.py COLLIDERS` and `iwatsuki_transit.json` (signal 0.4 x 2.2 x 0.4 m, stop pole 0.4 x 1.2 x 0.4, cone 0.38 x 0.70, barrier 1.8 x 1.19 x 0.55): new shapes must fit them or the box is changed in the same step.

## 2. How the real thing is built
### 2a. Traffic signals (vehicles)
- **Pole** [S3]: hot-dip galvanised steel tube, straight, not tapered: Ø216.3 x 5.8, Ø165.2 x 5.0 or Ø114.3 x 4.5; 7.5 m above ground (9.0 m, 1.5 m of it buried). Sleeve at the foot one size larger (Ø190.7 on Ø165.2), 400 long, 150 above the ground. Hatch 140 x 430, centre 600 above ground, 2 to 4 screws, name plate above it. Cap on top. Cable couplings (small bent pipe mouths) at 700, 1,800, 2,000, 2,900, 6,200, 6,700, 7,200. New ones: dark protective coat on the lowest 400 [S4]. Concrete utility-type poles are used as well [S3]. "No bills" sheet (dimpled film) from about 0.5 to 2 m [K, height].
- **Arm** [S3][M]: for the thick Ø300 head a straight twin pipe above, a **curved lower pipe** that meets it near the head, and a **wire stay** from high on the pole to the far end. For the thin Ø250 head two parallel thin pipes and a stay. Fixed with two-part clamp bands and bolts, never welded. Arm lengths 1.5 m [S3], 2.0 / 2.5 / 3.0 / 3.5 m [S4]. **Ours are 3.75 to 5.25 m [C]: longer than any in these lists.**
- **Head, old type**: aluminium, Ø300, three square modules of about 370, rounded ends, total about 1,230 x 405 [M]; depth 150 to 200 without hood [K]; door per lens with hinge and two latches; round hoods 200 to 300 deep, cut slanted, open below, 1.5 sheet [K].
- **Head, new type**: "LED thin multi-element, horizontal, Ø250" [S4], about 880 x 300 [M], 60 to 100 deep [K], one-piece front, no hood or a short one, tilted down about 20 deg [K]. Both types stand in the same town today: old ones are still being replaced [S4].
- Light grey or ivory; dark brown in historic quarters [K]. Lower edge at least 5,600 over the road (5,000 with arrows) [S3]. Order as the driver sees it: green, amber, red. **The head stands beyond the junction, for the driver who waits at the stop line** [K, one look at any photo proves it; rules: "信号機設置の指針" links below].
- Around it [S3]: junction box at 5,500, cable drip loop to the head, controller cabinet on the pole from 1,000 up (about 450 x 800 x 300 [K]), power box from 1,800 with meter, push-button box from 900 (yellow, about 130 x 220 x 90 [K]). Name plate by the head 1,000 x 250 / 1,000 x 400 / 900 x 200 / 700 x 300: **round gothic, blue line and blue letters on white, retroreflective, edge 15**. Zebra back plates only where low sun blinds.
- **Lens.** LED: 150 to 250 points behind a clear cover, dark grey when off, no coloured glass. At 5 m one sees single points, at 25 m an even disc with a slightly brighter middle. Bulb: coloured prism glass, even glow with a hot centre, visible colour when off. [K]

### 2b. Pedestrian signals
Head about 400 x 720 [M], lower edge at least 2,500, on a side arm of at most 0.5 m [S3], usually **on the same pole as the vehicle signal**. Two fields of about 250 to 300 square. LED type: **only the figure lights up (red standing man, green walking man), the field is black**, a column of waiting-time bars left and right on some. Bulb type: white figure on a red or blue-green field. [K] The figures are smooth pictograms, never blocks. Speaker for the bird sound: a grey horn or box Ø150 on top. Under it a push-button box with おしてください / おまちください.

### 2c. Sign plates [S1][S2]
| Sign | Size and picture |
|---|---|
| Round, all | Ø600; red ring 80; thin white edge; diagonal 45 deg, 70 wide |
| Speed 30 / 40 | digits **240 high, narrow, blue** on white |
| Bicycles + pedestrians only | blue; adult + child 260 high **upper left**, bicycle 280 x 180 **lower right**, white |
| 止まれ | triangle side 800, corners R about 40 [M], red edge about 10, white line about 10, red field [M]; white letters 130 high; signs since July 2017 also carry **STOP** below (date: press titles) |
| Warning | yellow diamond 450, corners rounded, black line set in |
| Auxiliary plate | 400 to 600 x at least 100, white, black letters, thin black line, rounded corners |
| Place sign (114) | **white plate, blue double line, blue letters**; vertical form exists; pill form with arrow |
- Heights: lower edge standard 1,800; 2,500 on narrow pavements; at least 1,000; overhead at least 4,700, standard 5,000. Edge of plate and post at least 250 from the kerb line. Guide and warning signs stand 80 to 90 deg to the traffic, regulatory ones 45 to 90.
- **The whole face is retroreflective** except black parts. Close up the film shows a honeycomb of about 3 mm cells (older type) or fine prisms; the join lines of the letters are visible film edges 0.1 to 0.2 high. [K]
- Plate: aluminium 2.0, edge folded or bare, **two horizontal top-hat rails on the back, spot-welded, with slotted band clamps and M10 bolts** round the post. Post Ø60.5, galvanised, white or dark brown powder coat, domed cap, sheathed foot. [K] Ours is Ø70 [C].
- Letters on official plates: a round gothic. We have none installed: **M PLUS Rounded 1c** (open licence) as a stand-in, or draw them. Colours, calculated from the standard's colour codes ([K] codes): red `#BA2120`, blue `#005898`, green `#007459`, yellow `#FCBF00`, mirror orange `#E4752E`, dark brown `#373029`, light grey `#A0A0A0`. Ours are blue (30,80,170) and red (200,30,30): blue too violet, red too bright.

### 2d. Curve mirror [S5]
Stainless face Ø600 with radius of curvature 2,200, **Ø800 with 3,000 (bulge 27 mm)**, Ø1,000 with 3,600. Lower edge 2,500. Post galvanised + orange powder coat Ø76.3 x 3.2 x 3,600 (one Ø600), 4,000 (one Ø800 or two Ø600), Ø89.1 x 4,400 (two Ø800); also a cranked post with 600 offset. Parts: mirror; back plate with a pressed cross rib and four rings; half-round hood over the upper half, about 80 deep; ring (outside about 865 for Ø800); two-part bracket with 4 bolts; cap; **white plate 注意 with an arrow, about 180 x 600, lower edge about 1.8 m, on two bands**; owner's sticker 80 x 240 with date and number. Acrylic faces yellow and craze, steel faces get dull rings [K].

### 2e. Bus stop of a community bus
A plate Ø400 to 500 or a square with a round top, on a Ø48 to 60 post in a round concrete or plastic foot (80 to 100 kg). **The plate sits in a clamp in front of the post or in a ring frame on top; the post never crosses the face.** Stop name large, next stop and bus name small, timetable in a case of about 300 x 450 with a clear cover, four screws, a hinge and a rubber edge, eye height 1.4 to 1.6 m. Sun-yellowed cover, water stain at its lower edge, a taped notice of a changed timetable. [K]

### 2f. Boards
Notice board of a neighbourhood association: aluminium frame 60 to 80 with mitred corners, two sliding glass or acrylic panes with a lock, green or cream felt / steel sheet, roof lip, fluorescent tube inside on newer ones, name on a header strip. Papers A4 and A3, curled, faded, held by magnets or coloured pins, some behind others, a rubbish calendar, a fire drill, a lost cat. Town information board: enamel or printed film on steel in a stone or steel frame, map with **north arrow, 現在地 in red**, legend, coordinates, a photo with a caption. [K] Address plate: a tall narrow plate, about 120 x 500 to 600, on wall corners at 1.8 to 2.2 m, green or blue enamel or film, white letters. [K; the city's own form is not checked, link below.]

### 2g. Roadworks and car parks [K]
- A-frame barricade 1,200 x 800, yellow and black tilted stripes of reflective film, on 25 mm tube legs; or two scaffold tubes Ø48.6 clamped on plastic stands. Orange or yellow **net fence panels 1,800 x 1,800**. Standing signs 550 x 1,400 in a steel angle frame with a fold-out leg: 工事中, 通行止, ご迷惑をおかけします with a bowing-man figure, name and time fields filled in by hand. Sand bags or water bags on every foot. Solar flashers Ø100, red, on the tubes; a tube light chain at night.
- Cone: 700 high, base 380 x 380 with corner feet, PVC 2 to 3 thick, R 6 at the top opening, two white reflective bands, weight ring (black rubber) over it, cone bar Ø34 yellow and black with rings. Two of ten are bent, scuffed grey at the edge of the base, faded to salmon.
- Post cone (orange post): Ø80 x 650 or 800, base Ø250, two white bands, tyre marks. Chain posts: Ø48 to 60, chain of 6 mm plastic or steel links, sag 1/8 of the span.
- Steel bollard: Ø114 or Ø76, 850 high, stainless brushed with weld bead under the cap, or lift-out type with a lock and a ground plate Ø200; one reflective band. Stone bollard: granite, top bevel R 15 to 25, bush-hammered sides, polished top or date plate, chipped corners.
- Hydrant sign: **round, red, Ø about 575 to 600, white rim, white 消火栓**, on a red post Ø60; below it a rectangular plate (advertisement or location), lower edge at least 1.8 m.

### 2h. Shop things [K]
Nobori: cloth 600 x 1,800 of thin polyester (light shines through, back shows the text mirrored), 5 to 6 loops on one side and 3 on top, cross rod 850, two-part white plastic pole Ø22 / 19 to 3 m, round 20 l water foot. Lower corner frayed, red gone pink in one or two summers, wrapped round the pole in the wind. A-board: steel frame Ø19 or 20 x 20, two faces 450 to 600 x 900, chain or strap, rubber feet, bent leg, tape. Sale sign on a house: aluminium composite 3, held by cable ties or screws with washers.

### 2i. Age
| Part | 5 years | 20 years | 40 years |
|---|---|---|---|
| Galvanised post, arm | matt grey, zinc flowers still visible | white-grey, dirt runs below every band | rust at the foot, in the hatch edge, below bolts; patched with silver paint |
| Powder coat (orange, white) | dull on the south side | chalky, rubs off; bubbles at the foot and under bands | flakes, brown rust ring at ground level, thin rust tears under the bands |
| Red film | clean | fades to orange-pink, **blue and black stay** | crazed, silver at the edges, letters peel |
| Signal housing | clean | yellowed, black dust on top and under the hoods | paint gone on top, cobwebs in the hoods, old clamp marks |
| Plates' edges | sharp | one bent corner (lorry mirror at 1.8 to 2.5 m), scratches | several dents, bolts renewed (bright) |
| What people leave | date sticker on the back | torn band stickers, tape rests, a cable tie from an old poster | layers of tape, moss on the north side of stone and foot |
Hands touch: push button, notice board lock, bollard tops, sleeve of the stop sign at bends. Dogs and strimmers: the lowest 300.

### 2j. At night
An LED head is the brightest coloured thing in the street: green looks **blue-green** (sRGB about 0, 220, 170), amber deep yellow, red orange-red [K]. The face stays one flat strong colour with single points up close, a halo of the lens on the hood's inside, colour on the arm and on wet or smooth asphalt, colour on the leaves beside it. Signs have no light of their own: black shapes under the sky until headlights hit them, then they jump out at almost full white. Post clock and shop sign: even lit box, tubes a little visible, insects in the lower edge. Bus case: dark.

**Sources read.** [S1] sign ordinance with all figures: <https://www.city.otaru.lg.jp/docs/2020120800500/file_contents/hyousiki_kukaku-meirei.pdf> · [S2] ministry rule for placing signs: <https://www.mlit.go.jp/road/sign/kijyun/pdf/20150416hyoushikisetti.pdf> · [S3] prefectural police, standard for signal works with drawings: <https://www.pref.gifu.lg.jp/uploaded/attachment/357093.pdf> · [S4] signal works 2026: <https://www.pref.hiroshima.lg.jp/uploaded/attachment/692085.pdf> · [S5] city works, mirrors with drawings: <https://city.nogata.fukuoka.jp/library/keiyaku/Syuuzenkouji/kanikyousounyuusatu/R7.7.25koukai/koutuuanzensisetu2.pdf>
**Found, not read (check here first).** Where heads stand: <https://www.pref.ibaraki.jp/kenkei/a02_traffic/road_guidance/shishin.html>, <https://www.police.pref.miyagi.jp/kisei/pdf/singou_sisin.pdf> · STOP: <https://trafficnews.jp/post/68295>, <https://japantimes.co.jp/news/2017/04/13/national/bilingual-traffic-signs-debut-july> · hydrant sign: <https://www.city.nagoya.jp/shobo/cmsfiles/contents/0000143/143099/6-7.pdf>, <https://jp.misumi-ec.com/vona2/detail/223006511640/> · address plates: <https://www.city.saitama.lg.jp/001/001/010/p016501.html> · nobori: <https://www.monotaro.com/g/05121892/> · barricades: <https://www.monotaro.com/g/04645301/>

## 3. The strongest examples
None was opened here (page budget); what makes them strong is from memory [K]. The builder should look at each for ten minutes. Compare only, copy nothing.
1. **Ghostwire: Tokyo**: the reference for Japanese streets in a game. Signals with real clamp bands, cables, stickers, hatch covers; wet ground carries the signal colour. <https://gameinformer.com/feature/2022/12/30/exploring-shibuya-with-tango-gameworks>, its signs: <https://www.gamespark.jp/article/2022/03/29/117288.html>
2. **Forza Horizon 6** (Japan): correct plates, post heights, mirrors and backs at driving distance. <https://news.xbox.com/en-us/2026/01/22/forza-horizon-6-developer-direct-breakdown-interview/>
3. **Izakaya alley breakdown, 80.lv**: layers: base metal, paint, dirt, tape, paper; each sign has a cable and a fixing. <https://80.lv/articles/breakdown-turning-real-life-tokyo-izakaya-alley-into-3d-environment>
4. **Japanese Street Props Kit** (ArtStation `EYNJ5N`) and **Japanese crossing traffic light** (`N6MOX`): one trim sheet for all hardware, round bevels that catch light, honest proportions.
Common to all four: right proportions first, back sides built, one roughness step between plate, post, rubber and glass, dirt only where water runs, no two alike. **Where we can beat them:** exact plates by the ordinance, a town map that is true to our own town, mirrors that show the street they hang in, papers one can read.

## 4. Today against the bar (worst first)
| # | Fault | Picture, place | What a sceptic says | Where it comes from |
|---|---|---|---|---|
| 1 | **All 7 vehicle heads stand on the near side** of the junction, about 10 m before it; one walks towards their backs. All 16 ped heads stand right [C] | N, E `walk/..walk_002` (100,40-440,240) | "A crossroads with traffic lights and not one light on at night?" | facing of `pr_trafficsignalarm_*` in the layout + arm side in `plan_instances` |
| 2 | Signal is a western stick: one bare tapered pipe, box head, flat sheets for hoods; no twin arm, stay, clamps, cable, cabinet, name plate, button | D `walk/..walk_003` (320,10-620,235) | "Ten-dollar asset. No wire reaches the lamp" | `traffic_signal_arm`, `visor` |
| 3 | Lens = 16-sided disc of flat colour, burns out to white | same crop | "A sticker. No LED points, no glass" | lens entries in the material registry, no picture |
| 4 | **The bus stop's pole runs through the plate**: faces at +-20 mm, pole radius 30 mm [C]; 60 of 460 mm in the middle of the stop name are covered | E `transit/..busstop_museum_1` (930,360-995,420) | "The first thing you read at the bus stop is a pole" | `transit_build.py bus_stop` |
| 5 | **Mirrors are flat and black** in full daylight | D `walk/..walk_031` (600,40-860,300) | "A mirror that shows nothing, 15 times" | `curve_mirror` (`m.disc`), sky-only reflection (FR-86, FR-162) |
| 6 | Mirror lacks 注意 plate, sticker, bolts, ribbed back, ring | same | "Lollipop" | same |
| 7 | Ped figures are block men; the same picture dimmed serves as "off"; all 7 signal poles have a bare ped pole 1.5 m beside them [C] | D `walk/..walk_007` (560,0-960,300) | "Minecraft" | `tex_signals`, `ped_signal`, layout |
| 8 | Info boards and notice boards: **grey bars instead of text**, random boxes as a map, the same six sheets, no frame, glass, felt, pins | E `walk2/..walk2_012` (420,130-620,280); D `views/..st_scaffold_cafe` (230,220-530,480) | "Placeholder. In a horror game I read everything" | `tex_signs`, `two_post_board` |
| 9 | Backs of signs are bare: grey triangle on a stick, no rails, clamps, bolts, sticker | E `walk/..walk_016` (440,0-640,200) at 3.4 m; D `views/..st_start` (140,140-480,340) | "Half the signs in a town are seen from behind" | `stop_sign`, `pole_sign` |
| 10 | Plates are wrong by the ordinance: 止まれ letters touch the edge, sharp corners, 36 mm white border; speed ring 59 instead of 80, digits in the wrong type; bike and people swapped and too large | E `views/..li_lamp` (740,0-960,240) at 3.2 m; textures | "Any Japanese player sees it at once" | `tex_signs` 585-826 |
| 11 | Nothing reflects light back: signs, cones, barriers, bands stay dark in headlights | E `walk2/..walk2_016` (180,100-420,230) | "The barrier is there to be seen and it is the darkest thing" | shader has no such term |
| 12 | Hydrant sign is a square board with 駐車禁止 | texture sheet | "That sign does not exist" | `sign_hydrant`, `hydrant_sign` |
| 13 | Roadworks is a western two-board fence; signs without frame, no weights, no net, flat yellow lamps | E `walk2/..walk2_016` | "American roadworks in Saitama" | `roadworks_barrier`, `roadworks_sign` |
| 14 | One cloudy noise on every white plate; no fading, run-off, rust at bands, dents, stickers; new and 30-year-old look alike | whole texture sheet | "Same dirt brush everywhere" | `grime()` |
| 15 | Nobori 450 mm wide, stiff 3 x 8 grid, loops painted on, opaque, black at dusk | E `walk2/..walk2_004`; E `transit/..busstop_museum_1` left | "Hanging planks" | `nobori` (both files) |
| 16 | Stone bollard: tinted concrete, sharp corners, though the player stands 1 m from it; steel bollards: 24 identical plain pins | D `views/..li_pref2` (180,200-460,440); E `walk2/..walk2_005` (440,80-640,300) | "24 clones in one line" | `stone_bollard`, `steel_bollard` |
| 17 | Pole clock: dial dark at dusk, hands painted on it | E `walk2/..walk2_005` | "Always the same time" | `pole_clock`, `clock_face` |
| 18 | Direction boards: Noto Bold in two huge rows on blue; no frame, no rails, not the form for places | texture sheet | "PowerPoint" | `tex_signs`, `pole_sign` |
| 19 | Address plate: 12-triangle box 10 mm off the wall, lying form with Latin letters | texture sheet | "Name tag" | `address_plate` |
| 20 | 3 to 10 materials per small thing, no LOD: up to 726 slots of this family inside one view, walls ignored [C] | registry | "You pay more for this than for good assets" | `Tools/world/materials/streets.json`, `transit.json` |

## 5. Build list (in order of gain)
**Rebuild from nothing:** signals with poles and arms, ped signal, curve mirrors, bus stop, all sign plates and their hardware, hydrant sign, info and notice boards, roadworks set, nobori, address plate, store pole sign, **every picture of the family**.
**Keep the idea, build again finer:** stone and steel bollard, pole clock, cone, A-board, sale sign, orange post, chain and rope fence.

**One system for everything** (three print sheets + one hardware trim, on the thread's `Iwatsuki/Asset` shader and `assetlib.py`; text variants by UV, not by material):
| Sheet | Size, format | MB | Holds |
|---|---|---|---|
| `IW_Signs_Plates` | 4096 x 2048 BC7 | 11.2 | all plates, name plates, stickers, clock dial, bus discs (about 7.2 of 8.4 Mpx) |
| `IW_Signs_Paper` | 4096 x 2048 BC1 | 5.6 | 14 papers, 1 true town map, 2 history / event panels, 4 timetables (about 6.9 Mpx) |
| `IW_Signs_Cloth` | 2048 x 2048 BC7 | 5.6 | 6 flags, 3 A-board faces, 4 sale signs |
| `IW_Signs_Hardware` | 2048 x 1024 colour + normal + mask | 7.0 | galvanised, orange, white, brown coat, black rubber, clamps, bolts, honeycomb film, granite; drop it if the thread's shared metal set has these |
| Lens points and glass | 512 x 512 | 0.35 | LED mask, prism glass |
| Mirror pictures, per scene | 10 faces at 512, 12 at 256, BC1 | 2.3 | see 2 |
Sum about 32 MB instead of 26.7. Slots about 470 instead of 860. In a view: mean 3,200 triangles (highest 17,100) instead of 16,300 (65,400), counted over the cameras of 271 existing captures, walls ignored, with LOD0 to 6 m, LOD1 to 20 m, LOD2 to 90 m (twice as far for signals); so LOD0 may grow by half if a part needs it.
Edge rule: no visible edge under R 1.5 on sheet (rolled look from the normal map), R 3 to 6 on housings, R 15 to 25 on stone; posts 20-sided within 6 m, discs 48-sided.

| Order | Asset | LOD0 / 1 / 2 | px per m | Geometry | Picture | Variants |
|---|---|---|---|---|---|---|
| 1 | **Vehicle signal** (pole Ø165, twin arm + curved lower pipe + stay, clamps, box, cable loop, cabinet, hatch) | 5,500 / 1,600 / 300 | 512 | head modules, doors, hoods 1.5 thick with inner face, clamps with bolts, cable Ø12, stay Ø8, cabinet with hinges and lock, name plate | dirt, stickers, meter window, LED points | old Ø300 with hoods, new thin Ø250; pole steel and concrete; 3 arm lengths up to 3.5 m; 3 ages |
| 2 | **Curve mirror** single / double | 2,200 / 550 / 120, 3,800 / 950 / 200 | 1,024 plate, 512 rest | **bulged face (R 3,000, 5 rings)**, ring, hood, ribbed back, bracket, 4 bolts, 注意 plate, foot collar | one baked fisheye view per face (22) of the real street from that spot, haze and drops in the mask | Ø600 / Ø800, crank post, acrylic yellowed / steel, 3 ages |
| 3 | **Post signs** (stop, round, P, vertical, 114 place signs) | 900 / 250 / 60 | 1,024 (P 768, direction 384) | rounded 2 mm plate, two rails, band clamps, M10 bolts, cap, foot collar, bent corner on 3 of 9 stop signs | ordinance-exact faces, film join, honeycomb normal, fade, back stickers | stop: 6 old without STOP, 3 new with; each sign its own age and tilt of 0 to 2 deg |
| 4 | **Bus stop** | 2,800 (4,200 with bench) / 800 / 150 | 1,024 disc, 1,536 timetable | **plate in a ring frame in front of the pole**, clamp, case with frame, hinge, screws, clear cover, foot with handle holes | disc, true timetable, taped notice, yellowed cover | 2 stops x 2 directions, one leaning 1.5 deg |
| 5 | **Ped signal + button box** | 2,600 / 700 / 140 | 512, figures 1,024 | head, hoods, side arm, speaker, button box with cable, clamps on the **signal's pole** (7 of the 16 have one 1.5 m away: the bare second pole goes, if the lead agrees to the layout change) | smooth figures, LED points; **off = black field** | LED (12), bulb (4) |
| 6 | **Info and notice boards** | 1,800 / 450 / 90, 2,200 / 500 / 90 | 1,024, papers 1,536 | frame with mitres, sliding panes, lock, roof lip, **papers as own bent sheets with pins** | map drawn from our own layout data with 現在地 per board, north arrow, legend; readable papers with invented names | 5 different arrangements each |
| 7 | **Roadworks set**: A-frame barricade, tube barrier on stands, net panel, framed signs, flasher, sand bag, cone bar | 1,600 / 350 / 60; signs 900 / 220 / 50 | 640 | tubes, clamps, feet, bags, sign frame and leg, net as cut-out sheet | striped film, hand-written fields, mud | 3 barrier states, 3 signs, 2 bag shapes |
| 8 | **Bollards**: stone / steel | 1,400 / 300 / 60, 700 / 180 / 40 | 1,024 | R 20 edges, 2 to 4 real chips, ground ring; cap weld, lock, base ring | granite grain and bush-hammer normal, moss foot, hand-polished top; brushed steel, scuffs at bumper height | 4 stone, 4 steel (one leaning, one missing band) |
| 9 | **Nobori** | 1,400 / 350 / 70 | 512 | cloth 12 x 36 with folds, **real loops**, cross rod, two-part pole, water foot with cap | light through cloth, mirrored back, fade, frayed corner | 6 texts, 4 fold shapes, 600 wide (450 slim as minority) |
| 10 | **Hydrant sign** (disc + lower plate) | 1,300 / 320 / 70 | 1,024 | as post signs | red Ø600 with white rim, lower plate with a location arrow | 3 ages |
| 11 | **Cone, orange post, chain, rope** | 700 / 200 / 50; 500 / 120 / 30; 1,500 / 300 / 40 | 512 | hollow top, base feet, weight ring, chain links to 6 m then strip | bands, scuffs, fade | cone: 4 (new, faded, bent, dirty) |
| 12 | **Pole clock, A-board, sale sign, address plate, store sign** | 3,000 / 800 / 150; 900 / 220 / 50; 600 / 150 / 40; 180 / 40 / 12; 1,800 / 500 / 120 | 768, 768, 640, 1,024, 256 | hands as geometry over the dial, glass, frames, hinges, screws, wall anchors | dial lit at dusk and night, chalk or print | clocks show the time of the scene if the time is fixed there, else both the same |

Faces to draw from [S1] at 10 px per cm or more as vector shapes, then age them; never by a font alone. New type: M PLUS Rounded 1c for official plates, hand-written (Klee One) for fields filled in, gothic for shop things. Every new name goes into `NAMES.md`. Ageing is **per place, not per picture**: age 5 / 20 / 40 as vertex colour or an instance value (fade, rust at bands and foot, run-off below bolts, dust on top), chosen by the generator from the prop id. Not random clouds.
Lamps: evening emission near 0.5 for the disc and up to 0.8 in the points, own night value about 0.4, because the picture gain is 1.3 and 2.0 and everything above 0.5 blooms (CLAUDE.md, post stack); test: the middle of a lit lens keeps its colour (question 17).

**Asks to the lead**
1. **Turn the seven vehicle signals to the far side** (swap which head serves which road; poles and colliders may stay). Touches the layout, the road glow (FR-175) and `BuildSignalLenses`. Without it the best signal model is seen from behind.
2. **Mirrors**: baked view per face (my advice, no draw calls, shows no cars or player) or a small live camera for the nearest one within 12 m (costs a second view of the street; a strong horror tool later). The baked way can take the live one later on the same mesh.
3. **Light sent back by film** as a term in the shared `Iwatsuki/Asset` shader, fed with the position of the headlight of the ridden bike / scooter / car and of the nearest traffic car. Also useful to `cars` and `cycles` (reflectors, number plates).
4. Text not on the allowed list: a sticker 公安委員会 without a prefecture on sign backs; a junction plate such as 本町三丁目; owner stickers as "道路管理者". My advice: allow these three, no real prefecture or city seal.
5. Download of M PLUS Rounded 1c (open font licence, new `CREDITS.md` row).
6. The crossing's lamps and barrier stay with `train`; the bicycle and sign materials there should use my hardware trim.

## 6. Sceptic's checklist
Ask for pictures front and back, day, evening, night. A "no" is a fault.
**0.5 m**
1. Is every printed letter sharp, without colour fringe or stairs?
2. Does the film of a plate show fine cells or a film edge at a flat light angle?
3. Do bolts have a head, a washer and a shadow, and is there dirt or rust **below** them only?
4. Can every paper on the notice board be read, and does each say something that makes sense in this town in mid-August?
5. Is there glass or acrylic before notice board and timetable, with a frame, lock or screws?
6. Does the granite show grain and at least one real chip?
**1.5 m**
7. Is the back of every plate built (rails, clamps, bolts, sticker)?
8. Does 止まれ have rounded corners, a thin red edge, a white line, letters clear of the line?
9. Are the speed digits narrow, blue, 24 cm high in a ring 8 cm wide?
10. Are the people upper left and the bicycle lower right?
11. Is the stop name of all four bus stops free of the pole, from both sides?
12. Does the timetable show the times the game's bus really keeps?
13. Is 現在地 on each map at the true place, north right?
14. Has the signal pole a hatch, a cabinet, a cable and a foot sleeve?
15. Do two neighbours of the same kind differ in more than colour?
**5 m**
16. Does a mirror show the street it hangs in, bent, brighter than its hood by day?
17. Is a lit signal lens coloured in its middle (not white), with points or a glass pattern?
18. Does an unlit LED ped field look black, and is the lit figure a smooth man?
19. Do hoods have thickness and a coloured inner glow at night?
20. Does the cloth of a nobori hang in folds, on loops, with light coming through?
21. Does a post meet the ground with a collar, a crack, dirt or grass, not a clean cut?
22. Is faded red pinker than new red while blue stayed?
23. Would a Japanese road worker accept the barrier, its feet and its signs?
**25 m**
24. Walking towards P1 and P7 from every side: is at least one lit vehicle head visible, day and night?
25. Is the head's outline right (long flat box on a twin arm with a stay), not a T-bar?
26. Do green, amber and red read as three different colours through the filter?
27. Does a sign flash up in headlights and go dark after?
28. Do mirrors, signs and posts change shape visibly when the LOD switches? (must be no)
29. Any real brand, real person, house number, prefecture seal, real phone number, or "text" made of bars or nonsense characters? (must be no)

**Limits to measure.** Round plates 600 +-5, stop side 800 +-10, ring 80 +-3, digits 240 +-5; lower edge of post signs 1,800 to 2,500, of vehicle heads at least 5,000 (today 4,910), of ped heads at least 2,500 (today 2,440), of mirrors at least 2,500 (today 2,420); arm at most 3.5 m (longer only if the lead keeps poles that far from the lane); mirror bulge 27 +-3 for Ø800. Colour of clean new plates within 12 per channel of section 2c. Lit lens in the finished picture: no channel pair both at 255 over more than 15 % of the disc. Mirror face by day: mean brightness at least 60 of 255 before the filter. Texel density 1,024 +-15 % on post signs. At most 3 slots per piece (vehicle signal 5, bus stop 4). Family at most 34 MB, 480 slots, 400,000 triangles if all stood at LOD0. No gap or overlap above 2 mm between plate, clamp and post; no two faces closer than 1.5 mm (flicker). Colliders unchanged or changed together with the shape.
