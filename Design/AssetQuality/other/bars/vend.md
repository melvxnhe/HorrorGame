# The bar: family `vend` (drinks machines, bins, phone box, post box, pay machine, smoking stand, cage)

Written 2026-12-25 before anything is built. Marks: **[S]** = read in the source linked at the end of the section; **[K]** = trade knowledge of the writer, no document opened: the builder checks it against at least two photographs before he models it. All sizes in mm unless said otherwise. "Night / evening / day" = game pictures through the filter. All brands and names below are proposals and go through the naming check (section 5, N).

## 1. What exists

Counted in the FBX files (Blender, 2026-12-25). Places: `Assets/Iwatsuki/Layout/iwatsuki_layout.json` for the town, `StationBuilder*.cs` for the two stations.

| Asset (`Assets/Iwatsuki/Art/Kit/`) | Tris LOD0 / LOD1 | Materials LOD0 | Pictures | Placed | Nearest the player gets | Screen time (guess) |
|---|---|---|---|---|---|---|
| `Prop_VendingMachine` (red), `_B` (blue), `_C` (white) | 1,496 / 320 (red), 1,488 / 316 (B, C) | 7 (LOD1: 6) | `Streets_Vend_Kit` 1024 colour + 1024 glow, shared | town 8 (3 red, 3 blue, 2 white: row of 3 on Route 122, pairs at the store and in the recess on Pref. Road 2, 1 at the hall); stations 14 | 0.5 m: free walking, he can put his nose on it | highest of the family: the brightest thing of the night street, seen from 60 m |
| `_B_BinsR`, `_C_BinsR` | 2,124 / 424 | 10 | as above + flat colours | 3 of the town's 8 | 0.5 m | high |
| `Prop_VendingMachine_BinsR`, `_BinsL` | 2,132 / 428 | 10 | as above | 0: never placed (`Prop_Instances.json`) | - | none, delete after asking |
| `Prop_TrashBin` (45 L) | 388 / none | 2 | none (flat colour) | 11 (2 of them as litter bins on the museum plaza) | 0.5 m; on route 2: 3.2 m | medium |
| `Prop_TrashBin_B` (70 L) | 596 / 166 | 4 | none | 11 | 0.5 m; route 1: 4.4 m | medium |
| `Prop_PhoneBooth` | 1,192 / none | 7 | `Streets_Fill_PhoneHeader` 1024 colour + glow | 1 town + 1 station square | 0.5 m (solid block, one looks in); route 2 passes at 5.7 m | medium; the second lit object of the plaza |
| `Prop_PostBox` | 426 / none | 6 | `Streets_Sign_PostBox` 1024 | 1 town + 1 station square | route 2 passes at **1.3 m** | medium |
| `Prop_PayMachine` | 528 / none | 8 | `Streets_Sign_PayMachine` 1024 | 4 coin parks | 0.5 m; routes 15 m and more | low to medium |
| `Prop_SmokingStand` | 442 / none | 6 | `Streets_Fill_Smoking` (512 on import) | 1 (museum forecourt) | 0.5 m; route 2: 14 m | low |
| `Prop_RecycleCage` | 432 / none | 5 | `Streets_Fill_WeldMesh` 1024 cut-out | 8 | routes 1 at 3.2 / 3.4 / 3.7 / 6.1 m | medium |

LOD0 of a machine holds to about 15 m, LOD1 to about 135 m (`KitLod0ScreenHeight` 0.11, `KitLodCullScreenHeight` 0.012). Print density today: goods 780 to 960 px/m, coin panel 850, advert 770, price strip 1,070 to 1,160, header 640 to 755.
At 0.5 m a 1080p screen shows 1,870 px/m (935 / distance, `IwImportRules.cs`), at 0.6 m 1,560: everything the player reads is drawn at about half of what he can see.
Things that code looks for and that must stay: materials starting with `IW_Vend_Front_` (street light, midges, moths and gecko on the pane: `LightSources.cs`, `SmallLife.cs`), `IW_Fill_BoothLight` and its height 1.945 m, `IW_Fill_BoothHeader` (moth), `IW_Fill_Booth*`, prop ids `pr_vendingmachine_*` and `pr_phonebooth_*`, kit names in `StationBuilder.Furniture.cs` and `.PlazaLife.cs`, colliders (`COLLIDER` in `streets_vending.py`), `night_emission` rules in `looks/night.json`.

## 2. How the real thing is built

### 2.1 Drinks machine: the hero, part by part
**Size.** The common 30-selection street machine is W 1030 x D 738 x H 1830; 20 selections W 1030 x D 660; 36: W 1185 x D 746; 42: W 1321 x D 837; height always 1830 [S1]. A 36-column export model: 1190 x 768 x 1830, 290 kg, LED light, 30 buttons [S2].
Our 1000 x 740 x 1830 is a 30-selection machine 30 mm too narrow. That stays, because rows stand 1050 (street) and 1040 (stations) apart. The reach zone for slot, buttons and outlet is 450 to 1250 above the ground [S3].

| Part | Build it so (mm) | Geometry or picture | How it ages |
|---|---|---|---|
| Cabinet | Insulated steel box, sheet 0.6 to 0.8 with a coloured coat, W 1000 x D 616, height 95 to 1830; vertical edges r 4, folded top with a 12 lip and an 8 fall to the back; side sheets have **no louvres** [K]: machines stand 50 apart, air goes in low through the front door and a fan pulls it to the rear [S4] | Geometry, bevels with 2 segments; side sheet with a 1 mm oil-can wave in the normal map | 5 y: dust on the roof, water runs at the four top corners. 20 y: rust where the sheet meets the foot (up to 60 high), at the roof lip, round the fixings. 40 y: coat chalks, gloss gone |
| Outer door | Slab 118 deep, r 28 vertical front corners (6 segments), r 6 top and bottom; carries sample window, buttons, coin slot, note slot, amount display, change cup, product outlet and a vent low in the middle [S4]; hinge pins top and bottom at the left edge, 14 dia x 10 [K] | Geometry | Edge of the lock side worn to primer at hand height, scratches of keys round the lock |
| Door gap | 6 wide, 25 deep all round, black soft gasket 8 set back 6; at the hinge side 9 [K] | Geometry; it must cast its own shadow | Fluff and dead leaves in the lower gap |
| Header band | One piece 940 x 78, back-lit, behind a 2 clear cover with a 4 frame; reads as a light box, brighter in the middle, two soft lamp spots | Quad + glow picture; frame geometry | Dead midges along the lower inner edge; one band 5 % yellower |
| Sample window | Opening 870 x 800 (z 925 to 1725). Clear sheet 3 thick with polished edge, 9 behind the door face, black print border 14 wide with r 18 corners | Frame, sheet edge and border = geometry; sheet = one glass quad | See "Glass" below |
| Case behind it | 95 deep. White back sheet, bright side cheeks, three shelves (pitch 262) with a 22 high front rail; white LED bar 12 x 860 under the front of every shelf and behind the upper frame, visible as a bright line only from below (eye under 1.2 m) | Shelves, rails, cheeks, LED bars = geometry | Tray: midges, 2 moths, one lost screw; a strip of dust at the back edge |
| Goods | Samples are hollow half shells, not real bottles: a printed skin over a clear half form, clipped on a pin [K]. 10 per row, pitch 86, each turned by up to 4 degrees and off by up to 2; one leans; one place holds a faded sample | Geometry, table below | Red and yellow inks go first: the samples nearest the top light are paler than the lower ones; 1 of 30 replaced last month = saturated |
| Price rail | Sloped 28 degrees, 48 high. Per place: a slot-in card 78 x 26 (blue つめた～い, price, 税込), 1 clear lip above and below. **The card belongs to its drink** | Rail + lips = geometry; card = picture | Cards not quite level, two in an older layout, one hand-written |
| Buttons | 30 pieces 44 x 15 x 5 proud, r 3, clear cap over a blue-white lamp, 1.5 gap to the dark bezel. Sold out: red 売切 in the button, the drink stays | Geometry with a 2-step bevel + glow | Favourite button scuffed matt, its print half gone |
| Hand light | Under the lower edge of the window (z 905) a 6 high light slot over the full width: lights coin panel, note slot and hands. This is what makes 0.5 m at night believable | Glow strip + baked into vertex colour of the lower door | - |
| Coin panel | 300 x 235, 6 proud, r 10, brushed steel or dark grey ABS. Parts: amount display 110 x 34 (4 digits, 7 segments, red, tilted back 12 degrees in a hood); coin slot: vertical slit 30 x 4.5 in a chromed oval boss 58 x 74 x 9 with a guide lip and an orange or steel ring; note slot: 82 wide, 5 high mouth in a hooded bezel 112 x 58 x 24 with two green arrow lamps; return lever: chrome, 46 x 16 x 22, pivots at the top; lamps おつり切れ, 準備中 | All geometry except lettering | Bright wear crescent below the coin slot, skin grease on lever, coin scratches in a fan of 60 |
| Card reader | Box 112 x 134 x 26, r 8, black gloss, matt touch field 70 x 70 with a blue ring of light, screen 60 x 22 (タッチしてください), 4 screws. Invented signs only, no real payment marks | Geometry + glow | Fingerprints, a peeled half of a sticker |
| Change cup | 120 x 62 opening, 55 deep, clear or black flap hinged at the top, half open 8 degrees | Geometry with a real inside | Flap scratched milky |
| Product outlet | Opening 560 x 190, z 215 to 405, 140 deep, floor falls to the back; flap of smoked sheet 4 thick, hinged at the top, with a 14 lip; pocket behind it with a second plate; "取出口" plate; 押す arrow | Geometry; flap = second glass or 85 % dark opaque | Flap whitish at the lower middle where hands push; sticky run of cola dried in the pocket; a leaf |
| Advert | Card 480 x 270 behind a clear sheet in a snap frame 14 wide, 7 proud, corner clips | Frame geometry, card picture | Sun-bleached to cyan at the top, one corner slipped 6, water stain low |
| Lock | Lock lever in a recess 118 x 48 x 16 at the right edge, z 1000 to 1120, steel lever flush, key cylinder 22 dia below it with a weather lid [S4 for lever + key, K for sizes]; a riveted steel guard plate 60 x 160 on one of three machines | Geometry | Pry marks at the door gap beside it |
| Air intake | Low in the middle of the door [S4]: 420 x 70 grille of 6 slats, slat 3, gap 7, z 118 to 188, dust mat behind it | Geometry (slats) + dark, dusty picture behind | Grey felt of dust, 2 slats bent, a straw wrapper |
| Feet and base | 4 levelling feet: plate 70 dia x 8, M16 thread visible 25 to 60, nut 24; black skirt set back 45, open at the back. Machine stands on a poured slab 1060 x 800 x 60 or on two steel channels; angle irons 50 x 50 x 5 with one M12 anchor each at the two front feet, hot-dip zinc. Public tenders ask for fixing by the JIS "installation standard for vending machines" and the makers' manual [S5] | Geometry | Rust ring on the slab under every foot and anchor, green film in the corner, cigarette end, bottle cap, weeds only in the slab joint |
| Cable | 10 dia black cord out of the back low on one side, slack bow on the ground, grey rain-proof socket box 90 x 130 x 60 with hood on a post or on the wall, green earth wire 4 dia to a rod; only at the open end of a row | Geometry (tube, 8 sides) | Cord grey with dust, tie-wrap |
| Stickers | 9 to 12 per machine, real sizes 60 to 110 wide: place plate (この自動販売機の住所), out-of-order contact without a number, 転倒防止 plate, no-alcohol / camera notice, 新500円硬貨は使えません (mid-2025: still true for many machines [K]), 新紙幣 notice, serial plate in riveted aluminium 80 x 45 on the side, inspection stickers in three layers | Picture, on 0.4 raised quads with a 1 px paper edge; the serial plate geometry | One torn, one with a lifted corner (geometry 3), glue square of a removed one, one bubble |

**Goods.** Three price rows. Mid-August: all places cold, blue つめた～い only, no red あったか～い. Prices of August 2025: 500 ml class 160 to 180, water 130 to 140, 185 g coffee 130 to 140, 250 / 350 ml can 140 to 150; the 200 yen bottle came in October 2025 [S6].

| Form | Size | What makes it read | Place |
|---|---|---|---|
| Tea PET round, 600 class | 68 dia x 222 | square shoulder at 70 %, 5 deep ribs above the label, neck ring, 28 cap with 90 ribs | top row |
| Tea PET square | 62 x 62 r 14 x 208 | flat front, panels pressed in 2, label sleeve to the shoulder | top row |
| Fizzy PET | 65 dia x 224 | waist, five-foot base, smooth dome shoulder | top row |
| Water PET | 65 dia x 215 | thin wall, spiral dents, short clear label, blue tint in the thick foot | top row |
| Small PET 280 | 62 dia x 150 | stubby, wide shoulder | middle row |
| Can 500 / can 350 | 66 dia x 168 / x 122 | necked top, 54 lid with rim, tab, bead; concave foot | middle row |
| Slim can 250 | 53 dia x 133 | as above, slimmer | middle / bottom |
| Coffee can 185 | 53 dia x 104 | straight steel can, welded seam, no neck; sometimes pressed waves | bottom row |
| Bottle can | 66 dia x 133 to 165 | aluminium, screw cap 38 dia, cone shoulder | bottom row |

Sizes [K], common sizes of the trade. **Label print**: each has 5 layers at least: ground (gradient, foil or paper), main sign (drawn lettering, not a plain font), picture, claim, small print (内容量, 名称, 栄養成分, recycling mark, barcode at the edge); different type for every brand; caps in 6 colours.
**Glass.** Clear sheet: 4 % mirror head on, 40 % and more at the edge, so from 25 degrees it shows the dark street and the player should lose the goods. Dirt has low density: dried rain runs under the top frame, wiped arcs at hand height (never wiped in the corners), nose and finger prints at 1.0 to 1.4 m, one long scratch. Dirt shows as slightly milky only where the lamp is behind it.
**Sun-bleached sides.** Red goes to salmon, blue to grey-blue, white to cream. Bleach grows upward from 600 and is strongest on the side that looks south or west; under a removed sticker and behind a wall edge the old colour is left. So: two side states per colour, not one.
**Insects.** Live ones exist already (`SmallLife`). Dead ones: 40 to 80 midges 2 to 3 long, a few moths 12 to 20, in the lower corners of window and header, drifted together, not spread evenly.
**Brands of the machine.** Three invented bottlers, one per colour, each with its own header, type, side print, buttons and 60 % own goods. A red, a blue and a white machine that sell the same 20 drinks cannot exist.

### 2.2 How its light falls (hero light)
- **On the goods**: from the LED bars above and slightly in front. Every row brighter at the caps (1.0) than at the feet (0.65), then the bright rail again. Vertical highlights 2 to 4 wide on the bottles, at the same angle on all bottles of a row, moving when the player moves. Soft shadow of each sample on the back sheet, 8 to 12 to the side; PET glows from behind (liquid lighter at the edges), cans do not. The two inner cheeks are equally bright.
- **On the glass and frame**: thin bright line on the inner edges of the frame; the black border stays black.
- **On the machine itself**: the lower door gets no direct light from the window (same plane), only the hand light from above and what the ground throws back: brightest at the outlet, dark at coin height without the hand light.
- **On the ground**: a lying oval, not a circle and not touching the machine. Computed for a matt window 860 x 800 at z 930 to 1730, share of the brightest point by distance from the door:

| From the door (m) | 0.1 | 0.2 | 0.4 | 0.75 | 1.2 | 1.5 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|---|---|---|
| one machine | 0.25 | 0.48 | 0.83 | **1.00** | 0.81 | 0.64 | 0.41 | 0.18 | 0.09 | 0.05 |
| row of three | 0.23 | 0.44 | 0.77 | **1.00** | 0.89 | 0.74 | 0.51 | 0.24 | 0.12 | 0.07 |

  Sideways at 0.75 m, one machine: 0.83 at 0.5 m, 0.50 at 1 m, 0.14 at 2 m; row of three: 0.82 at 1 m, 0.35 at 2 m, 0.10 at 3 m. The kerb throws a shadow away from the machine, stones and leaves have long shadows, a neighbour's side gets a thin stripe of light, the wall behind stays dark (nothing shines backwards).
- **Colour**: 5,500 to 6,500 K, slightly blue against the orange street lamp; the red header paints the first 300 of the roof edge and nothing else.

### 2.3 Bins
- **New recycle box** (from autumn 2022, about 65,000 by October 2023): orange, 398 x 530 x 943, about 90 L, round mouth 80 dia that looks **down** under a hood, large notice ゴミ箱ではありません、リサイクルボックスです [S7, S8, S9]. The place for the store pair (001) and the hall (008).
- **Old box**, still most common in a small town [K]: blue, grey or white polyethylene body 360 x 400 x 900, r 40 corners, draft 2 degrees, ribs, separate white or grey hood with one or two 110 to 130 holes that look forward, label sheet, hasp with padlock, clear bag whose edge hangs out 40 under the hood, cans visible in the hole. Ageing: bleached hood, sticky black ring round the hole, stains down the front, foot kicked in, box chained to the machine.
- **Household pails** (`Prop_TrashBin*`): the sign of a Japanese yard is the round blue pail, 45 L about 430 dia x 560, ribs, rim roll 12, separate lid with two snap handles, and the square 45 / 70 L wheeled bin [K]. Material: one-piece polypropylene, wall edge 3, gate mark in the middle of the lid, raised capacity mark (45), scuffed matt at the foot, lid paler than the body, a stone or a rope on the lid (crows, wind), house number never. Colours strong and dark (blue about 40/90/170, green about 45/95/70 of 255), not the pastel of today.

### 2.4 Telephone box with green card telephone
Real history: a red-roofed one from 1954, the all-glass "A" box from 1964, the roomier "C" box from 1991 in three colours with measures against heat and earthquakes [S10]; card telephones since 1982 [S11]. Build: base casting 900 x 900 x 60 on a concrete pad; four aluminium posts 50 x 50 r 6, satin, with a glazing groove; clear toughened panes 6 thick in black gaskets, 1.5 m high, with a 30 band of dots at eye height, a second pane below or a steel kick panel; roof 150 high with a drip edge, vent slit all round 20 high under the roof; lamp behind a prism cover; hinged or folding door with a floor pivot, closer, full-height pull bar, rubber edge, 25 gap at the floor through which leaves blow in [K]. Telephone [K]: body about 300 x 420 x 220, two-tone green, sloping face, steel key plate with 12 raised steel keys, card slot with green / red lamp, coin slot, red emergency button under a cover, handset with a real grip (190 long, hollow between the ends), armoured cord 9 dia with 60 ringlets, hook that moves. Glass ages first: fingerprints at 1.0 to 1.5 m, gum, tape corners of old notices, scratched initials without a name, fog at the foot, spider webs in the roof corners.
### 2.5 Post box
Types that stand in a town of 2025 [S12] (height x width x depth, foot): No. 10 (1996): 830 x 450 x 560 on a pillar 550 high, 170 wide, one mouth; No. 13: 830 x 810 x 560, two mouths; No. 14: 520 x 350 x 400 on 810. **Red body, silver front top, black pillar.** No. 1 square (1970): 800 x 370 x 510 on a 590 x 170 pillar, all vermilion.
Build **No. 10**: 450 wide fits our box and its collider (520 x 475 x 1320; depth + 85 and height + 60 are needed); one mouth, not our two. Sheet 2.3 with r 25 folded edges, roof falling to the front, silver cast mouth frame 380 x 130 with a hinged flap, raised 〒 60 high, collection door on the left side with lock, hinge and a riveted times plate (white enamel, a readable table 平日 / 土曜 / 日曜・休日, three lines), number plate, black pillar with four M16 nuts on a base plate 300 x 300. Ageing: vermilion chalks to orange-pink on the roof and the south side, drip lines from the mouth, scratches round the lock, rust at the foot weld, bird lime. No postal company name or logo. (Details below the type sizes: [K].)
### 2.6 Coin-park pay machine
Real ones: 540 x 532 x 1506, 90 kg, steel sheet 2.0, silver body, blue door, baked acrylic [S13]; or about 500 x 470 x 1400, 108 kg, 12.1 inch screen, thermal printer 58 [S14]. Slots in [S13]: note in at 775, note out at 850, coins at 1051, card at 1151. Build: concrete plinth 700 x 700 x 150 with a yellow-black guard hoop, body with full-height door (gap 4, two locks), polycarbonate canopy or a steel hood with an LED tube, illuminated head "精算機", numbered keys 0 to 9 in 3 x 4 + 確認 / 取消, LED digits, fee board 400 x 600 (ひばり駐車場, 30分 200円, 最大料金 ..., 領収書), intercom grille with lamp, receipt mouth, change cup with flap, camera dome. Our 500 x 400 x 1400 body stays (collider), the hood may grow by 80.
### 2.7 Smoking stand, 2.8 Cage
**Stand**: stainless box or drum 250 to 300 wide, 650 to 750 high, sheet 0.8 with a visible seam, lift-out tray with a 12 hole grid and wet sand or water below, stub plate polished by use, brown nicotine runs under the edge, burnt spots, 20 to 30 cigarette ends, rubber foot, chain to a post; plate 喫煙所 on its own post.
**Cage**: folding garbage station about 1500 x 800 x 1000: frame tube 25 x 25 with rounded corners, welded wire 3.2 at 50 x 50 **bent over the frame**, panels hinged so that it folds flat, two lids with gas strut or chain, latch, 4 adjustable feet, two concrete blocks as weights, blue or green net folded on it, a sheet in a clear pocket (ゴミ収集所, 可燃 月・木, 資源 第1・3水, 収集日の朝8時までに, the 自治会 without a name), dried juice on the ground, one split bag corner [K]. Ageing: zinc or green coat gone where the lid rubs, rust at the welds, bottom frame bent by a car.

**Sources.** S1 [suntory standard machines](https://www.suntory.co.jp/softdrink/jihanki/vending-machine/standard/index.html), S2 [Fuji Electric 36](https://www.th.fujielectric.com/en/products/box/pdf/VendingMachine_36.pdf), S3 [Hamamatsu universal design](https://www.city.hamamatsu.shizuoka.jp/kokyoken/universal/sisin/ud027.html), S4 [JP2022117744A, build of a machine](https://patents.google.com/patent/JP2022117744A/en), S5 [Takatsuki tender](https://www.city.takatsuki.osaka.jp/uploaded/attachment/67472.pdf), S6 [nippon.com, 200 yen bottles](https://www.nippon.com/ja/japan-data/h02556/) (the other prices are [K]), S7 [Impress Watch, new box](https://www.watch.impress.co.jp/docs/news/1443501.html), S8 [release of the drinks makers](https://kyodonewsprwire.jp/release/202209287343), S9 [Ministry of the Environment](https://www.env.go.jp/content/000184273.pdf), S10 [NTT history panel](https://hct.rd.ntt/panel/pdf/2_F_3_1_1.pdf), S11 [NTT West data book](https://www.ntt-west.co.jp/info/databook/pdf/068-074_koshudenwa.pdf), S12 [post box types](https://ja.wikid.org/%E9%83%B5%E4%BE%BF%E3%83%9D%E3%82%B9%E3%83%88), S13 [PS-006 pay machine](https://www.parking-s.co.jp/img/catalog/pdf/PS-006.pdf), S14 [Sharp parking catalogue](https://smj.jp.sharp/bs/parking/download/parking_catalog.pdf).

## 3. The strongest examples
| Example | What makes it strong, and what we take |
|---|---|
| J. Hemmens, 80s vending machine, realistic prop ([breakdown](https://gamesartist.co.uk/80s-vending-machine-realistic-prop-creation-jonjo-hemmens/), read) | About 190 separate print stamps for the goods alone (brands, nutrition, claims, barcodes); goods sorted by colour was the biggest single jump; glass with strong contrast in smoothness and duller, less clear edges so that it does not vanish; dirt at the edges, middle clean; 70 % quiet surface, 30 % detail |
| Yakuza / Like a Dragon street machines [K] | Goods are the subject: real label design, every place readable, buttons and rail as separate parts, the machine lights the faces of people in front of it. Bar for print |
| Ghostwire: Tokyo, Shibuya at night [K] | Machine light as the anchor of a dark street: correct pool on wet ground, reflections in the pane, clutter (bins, cans, stickers) that belongs to the place. Bar for light |
| Shenmue I / II [K] | One stops, looks closely, takes a can: the machine is built for 0.3 m. Bar for the hand zone |
| [Izakaya alley breakdown](https://80.lv/articles/breakdown-turning-real-life-tokyo-izakaya-alley-into-3d-environment) (80.lv, read) | The same prop in two states of wear (a shutter with daily rubbing, one heavily rusted); leaks and grime as separate marks over the base surface, on walls and pipes; grime at the feet, chips at the edges; glow masked by direction so that it seems to come from inside, not from the skin |

## 4. Today against the bar (worst first)
Pictures: **A** `Captures/rail/Iwatsuki_Station_Night/near/..._n_vending`, **B** `Captures/rail/Higashi_Station_Evening/near/..._vending`, **C** `Iwatsuki_Night/views/..li_vending`, **D** `Iwatsuki_Evening/views/..gr_vending`, **E** `Captures/rail/Iwatsuki_Station_Evening/views/..plaza_vending`. V = `streets_vending.py`, T = `street_things_textures.py`.

1. **The goods are placeholders.** A (240-465, 180-380). One bottle form for all 12 bottled drinks, one can form for the other 8, coffee in a can as large as a 350 ml beer (66 x 122, really about 53 x 104); label = one flat band, one word, one shape. "Clip art on cylinders." V `bottle` (line 82: profile of 5 points, 4 faces round), T `one_good` (line 69), `GOODS` (line 44).
2. **The same drink has two prices in one machine**: red 5 drinks (コーラ 140 and 150, みかん 150 and 200), blue 7 (炭酸水 140 and 160), white 4. Prices belong to the strip, not to the goods: V `STRIP` / `SHELVES` (34), T `strip` (123). And 200 yen is a price of October, not of August.
3. **Three machines of three companies sell the same 20 drinks** with the same labels, side by side: A, C, D. V `SHELVES`.
4. **Coin panel is a flat picture.** A (393-458, 415-490), B (405-456, 368-422). Slot, note mouth, lever, digits are drawn; geometry is one lip, one boss of 10 sides, one disc. At 0.5 m there is no depth, no hood, no light. T `coin` (156), V `machine` (from 158).
5. **Black hand zone.** A: rail 144 of 255, goods 90, advert 32, coin panel 21, door 12. The hero is dead below 0.85 m: the part the player's hand would touch is the darkest. No hand light, no lit slot, no lit button. V, `looks/night.json`.
6. **The lit case has no lamp.** A: left cheek 51, back sheet over the short cans 36, although both should be the brightest things; B: left cheek 180, back 109. No LED bar, no shadow of the goods, no fall-off, all goods equally flat. V `case` (103).
7. **Rail burns out in the evening.** B (320-440, 262-267): mean 247, 93 % of the pixels above 250; prices cannot be read from any distance. Glow colour of `IW_Vend_Kit` / T glow 0.8 x gain 1.3.
8. **Pay machine front is a sketch**: ten blank grey squares as keys, two black lines as slots, "0000", one grey box; the picture `Streets_Sign_PayMachine`. No keys with numbers, no fee, no company, no lamp at night. `streets_textures.py` (before line 616), `streets_kit.py` `pay_machine` (395).
9. **Post box**: a black bar printed across the front under the two modelled mouths, times plate = three grey bars instead of text, red pillar and red top although the real ones since 1996 have a silver mouth and a black pillar, two mouths on a one-mouth width; passed at 1.3 m. E (340-380, 268-338). `streets_textures.py` (before 826), `streets_kit.py` `post_box` (451).
10. **Household pails look like toys**: day view gr_plaza_trees (768-822, 272-328): mint green block: rim and grip vanish, no ribs, no capacity mark, no dirt, no second colour; also a kitchen pail used as a litter bin beside a bench of a museum plaza. `streets_fill.py` `trash_bin` (483), colours `IW_Fill_Bin*`.
11. **Side walls**: one flat colour, a floating picture 冷たい飲みもの in the middle, louvres on both sides that a real machine does not have and that blow into the neighbour 5 cm away. C (332-385, 215-440). V, "sides".
12. **Wrong place on the plate**: the sticker says 岩槻区本町 on all 22 machines, also on the 7 at Higashi-Iwatsuki station. T cell `addr`; `StationBuilder.Furniture.cs` places the town's kit.
13. **Outlet and flap**: pocket and lid are modelled, but all in one black, so it reads as a black rectangle: no hinge, no edge light, no lettering, no wear. B (335-438, 440-480). V, "flap".
14. **Bins**: holes are black discs in a 12 mm collar on a slope, no bag, no cans inside; only the old kind, though the orange one is three years old; three more materials for two boxes. D (590-640, 293-360). V `recycle_bin` (272).
15. **Foot**: a clean grey slab, the feet vanish in black, no bolts, no cable, no socket, no rust, no litter: "set down by an editor". C (335-560, 400-460), B (300-650, 485-505). V `slab` (145).
16. **No sun, no age**: three machines of the same day of birth, no bleaching, no torn sticker; the same four stickers on all (two change sides on the blue one). A, B. V `sticker` calls.
17. **Glass does nothing**: no print, no dust, no scratch, no edge; in all five pictures one could not say whether there is a pane. `IW_Vend_Glass`.
18. **Phone box**: telephone with plain boxes for keys and flat lips at the slot, handset of 10 sides without a grip, header text on a bare light band, panes without frame gasket, dots or prints, no roof vent, door = one bar. Good base (atlas, light, dirt). E (25-78, 235-305). `streets_fill.py` `card_phone`, `phone_booth` (1045).
19. **Cage**: mesh is a flat picture that ends at the frame, hinges are two bare rods, no sign, net, weights; no day view shows it well, so the builder must make one. `streets_fill.py` `recycle_cage` (522).
20. **Too many draws for what one sees**: 7 materials a machine, 10 with bins, 8 for the pay machine, 6 for a post box, a 1024 picture each for the flat fronts of pay machine and post box.

## 5. Build list, in order of gain
**Rebuild from nothing**: goods and labels, door, coin panel, bins, pay machine, post box, household pails, cage. **Rework**: cabinet, phone box (keep room, atlas idea and light; new telephone, frames, door). **Small**: smoking stand (last).
Shared set for the whole family, so that three machines, bins, post box, pay machine and stand draw with the same few materials:

| Set | Content | Size | Texel density |
|---|---|---|---|
| `Vend_Print` colour + glow | 40 labels, 90 price cards, 3 headers, 3 coin panels, 4 adverts, 14 stickers, fee board, times plate, keys | colour 2048, glow 1024 | goods 1,200 px/m, price cards, coin panel, stickers 1,500, adverts 800, header 1,000 |
| `Vend_Body` colour + normal + mask (smoothness, wear, corner shade) | sheet steel, ABS, polyethylene, stainless, dust, 6 side prints, slats | 1024 each (colour 2048 if it fits) | 512 px/m, 1,000 where the hand is |
| `Vend_Glass` | dirt, prints, runs of pane, flap and phone box panes (alpha + smoothness) | 512 | 500 px/m |

About 7 MB with DXT1 / DXT5, 10 MB if the print needs BC7; freed 3 MB (`Streets_Vend_Kit`, `Streets_Sign_PayMachine`, `Streets_Sign_PostBox`, `Streets_Fill_Smoking`). Net at most **+7 MB** of the +60 MB of thread C. A lit price is read through the glow picture, so glow at half size would blur it: `Iwatsuki/Asset` should take glow = colour x a small mask; if it cannot, the glow is 2048 too (+2 MB).
Materials (contact shadow counted, as in section 1): machine = body + print + `IW_Vend_Front_*` + glass + shadow = **5 instead of 7**, with bins **5 instead of 10**; pay machine and post box 3 instead of 8 and 6; pail 2; phone box 5 instead of 7; stand 3; cage 3. Machine colour by UV, not by material. `IW_Vend_Front_*` stays **only** the flat back sheet and the header (2 quads): `CollectGlow` makes the street light's size and strength out of its triangles; goods, rails, LED bars and buttons glow in the print material (add it to `looks/night.json`).

| # | Build | LOD0 / LOD1 / LOD2 tris | Edges | Variants | Geometry (rest is picture) |
|---|---|---|---|---|---|
| 1 | Goods: 9 forms, 40 labels, 3 bottlers, price per drink from one table (`GOODS` with price; test: one drink = one price) | 60 to 110 each, 30 = 2,700 / 480 (4-side forms) / 0 (row picture) | front half with 8 sides in the top row, 6 below | 90 places, no two machines share more than 40 % of the goods | half shells, caps, can rims, tabs |
| 2 | Door: window with border and sheet edge, rails, 30 buttons, hand light, coin panel, reader, cup, outlet with flap, vent, lock, advert frame | 6,000 / 1,300 / 260 | r 28 corner 6 seg, 2 to 3 mm bevels with 2 seg, weighted normals | 3 doors (other coin panel side print, reader yes / no, guard plate) | everything deeper than 3 mm |
| 3 | Light: glow map from a render of the case (LED bars, shadows, fall-off), hand light in the glow and in the vertex colours; rail not above 210 in the evening | 0 | - | evening / night by `night_emission` | - |
| 4 | Cabinet, feet, anchors, slab with rust, cable and socket, roof; sides without louvres, serial plate | 1,400 / 300 / 60 | r 4, 2 seg | 2 side states x 3 colours; end-of-row version with cable | feet, anchors, socket, lifted sticker corner |
| | **Machine together** | **max 11,000 / 2,200 / 400** | | 3 machines + bins | |
| 5 | Bins: old blue box, new orange box; bag edge, cans in the mouth, lock, one bottle on top | 1,100 / 260 / 60 each | r 40, 4 seg; mouth 16 sides | 3 (blue two-hole, grey one-hole, orange) | mouth, hood, bag, cans |
| 6 | Post box No. 10 | 2,600 / 600 / 120 | r 25, 3 seg | 1 | mouth with flap, raised 〒, door, lock, bolts, times plate |
| 7 | Pay machine with fee board, hood lamp (`night_only_emission`), guard hoop | 3,800 / 800 / 150 | 3 mm, 2 seg | 1, fee text per place by UV if cheap | keys, slots, cup, canopy, hoop |
| 8 | Phone box: telephone 3,000, frames, gaskets, door, vent, header as light box | 6,500 / 1,400 / 260 | 2 to 4 mm | 1 | keys, handset, cord, hook, door pull, books |
| 9 | Pails: round 45 L, square 45 L, wheeled 70 L | 900 / 220 / 60 | rim roll 6 sides | 3 forms x 3 colours x lid with stone / rope / plain | ribs, snap handles, wheels |
| 10 | Cage: tube frame, mesh with bent edges (cut-out stays), hinges, latch, sign pocket, net, blocks | 1,900 / 450 / 90 | tubes 8 sides | 2 (lid shut, one lid open with net) | frame, edge wires of the mesh as 6-side rods |
| 11 | Stand | 1,000 / 250 / 60 | drum 24 sides | 1 | grid tray, ends, seam |

LOD: three levels; with the present switch heights LOD0 ends at 15 m, LOD1 at 24 m, LOD2 at 135 m. At 15 m the window is 50 px high at 1080p: beyond, LOD1 may take a row picture rendered from LOD0. Heaviest view (row of three + bins, all LOD0): about +30,000 triangles = 1.6 % of the mean view, 9 draws fewer.
**N. Names.** Bottlers and drinks invented by the builder (first ideas: ミナモ飲料, つゆくさ茶房, ほたる珈琲; one search found no company of that name, but one search is not a check), each searched on the web, then written into `Tools/world/layout/NAMES.md`. No look-alike of a known label: colour + form + word together must not call a real drink to mind (a red can with white wave lettering is out).
Left out on purpose: hot drinks (August), voice, moving digits, a flickering lamp (story), real payment marks.

## 6. Sceptic's checklist
Answer from pictures at 0.5 / 1.5 / 5 / 25 m, day, evening, night, filter off and on. Any "no" is a fault.
1. (0.5) Can you name at least six different bottle or can forms without reading a label?
2. (0.5) Does each label look drawn by a designer, with small print that is real text and not a bar or noise?
3. (0.5) Does every drink have one price in one machine, and is it a price of August 2025? Are all strips cold (blue)?
4. (0.5) Do you see depth in coin slot, note mouth, card reader, change cup and outlet from 45 degrees?
5. (0.5) Is the flap a thing with a hinge, thickness and an inside?
6. (0.5) Has the pane a visible edge, prints, runs and a reflection that comes and goes with the angle?
7. (0.5, night) Can you read slot, lever, display and reader (there is no flashlight)?
8. (0.5) Are at least two stickers damaged, crooked or layered, and do they differ between machines?
9. (0.5) Is there a gap round the door with its own shadow, a hinge at one side, a lock at the other?
10. (1.5) Do neighbouring machines belong to different companies: header, type, side print, goods?
11. (1.5) Do goods move against each other and against the back when you step 0.3 m sideways?
12. (1.5) Do caps shine more than feet, with one highlight direction in a row, and does each sample throw a soft shadow?
13. (1.5) Are left and right inner cheek equally bright, and is the back sheet at least as bright as the cheeks?
14. (1.5, day) Is the sun side paler than the other side, and is the dirt where water and hands put it?
15. (1.5) Does the machine stand: feet, anchors, rust ring, cable at the end of the row?
16. (1.5) Mouths of the bins: a hole with a bag and something in it? Is one box the new orange kind?
17. (1.5) Post box: one silver mouth, black pillar, readable times, no printed slot?
18. (0.5) Pay machine: numbered keys, a fee, a receipt mouth, a lit head at night?
19. (0.5) Telephone: a handset one could hold, keys with sides, a cord with rings, prints on the pane?
20. (1.5, day) Pails: would a Japanese person say "that is my grandmother's bin"?
21. (1.5) Cage: do wires bend round the frame, is there a sign with days, is there any trace of use?
22. (5, night) Is the ground light brightest at about 0.75 m, not at the machine's foot, and under a tenth at 5 m?
23. (5) Is the kerb's shadow turned away from the machine, and does the wall behind stay dark?
24. (25, night) Are rows of goods, header and rail still three separate things, not one white box?
25. (25) Does the change to LOD1 / LOD2 pass unseen (picture pair at 14 and 16 m)?
26. (any) Free of real brands, payment marks, companies and telephone numbers, and no plate names a wrong place? Every edge nearer than 1 m with a highlight on its bevel, no round part with visible corners?

**Limits that are measured** (8-bit, through the filter, camera at 1.5 m, eye 1.6 m, `WalkingDark` / `WalkingLit`):
| What | Night | Evening | Today |
|---|---|---|---|
| Rail, mean luma; share above 250 | 110 to 170; under 1 % | 170 to 210; under 5 % | 144 / 247, 93 % |
| Goods, mean luma | 75 to 110 | 120 to 165 | 90 / 167 |
| Back sheet between goods against goods | 1.1 to 1.5 times | same | 0.4 / 0.65 |
| Left against right cheek (camera in the middle) | within 15 % | same | not comparable: one view shows only the left |
| Coin panel, mean luma | 40 to 70 | 60 to 110 | 21 / - |
| Ground at 0.75 m against 3 m in front, linear values without other lamps | 4 to 7 times | same | not measured |
| Print density, goods / hand zone | 1,200 / 1,500 px/m or more | same | 780 to 960 / 850 |
| Same drink with two prices | 0 | 0 | 16 |
| Materials, machine / with bins | 5 / 5 | | 7 / 10 |
| Mean luma of the walk sets (CLAUDE.md §10.12) | 12.5 ± 0.5 | 23.5 ± 0.5 | the machine must not move them |
