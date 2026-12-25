# F5 shops, signs, store and F10 café shell: what the real ones have, and what ours lack

Research of 2026-12-25 for the builders of F5 and F10; no picture is in the repository. **How to read the numbers.** Every number carries one tag:
`[Mn]` = maker, law, study or official paper, number n in the source list (section 8). `[Pn]` = measured or read by me in photograph n of section 8; scaled with a known thing in the picture (door, person, bay), so ±15 %.
`[E]` = read in our own code or measured in our own pictures. `[C]` = calculated here. `[G]` = guess: trade knowledge without a checked source. A `[G]` may be changed freely, the others need a reason.
Real shops are anonymous examples of a type. Every name, crest and phone number we draw is invented; never draw a complete phone number (last digits lost, peeled or hidden).

## 0. What the filter leaves, so where the work goes

Vertical field of view 60°, 1080 rows, smear about 20 px to the right, 240 grain rows (4.5 px each), no anti-aliasing. [E][C]

| Distance | px per m | smear covers | one grain row | what this means for a shop |
|---|---|---|---|---|
| 2 m | 468 | 43 mm | 10 mm | everything counts: slats, screws, tape, dirt on the lower glass, joint of floor and wall |
| 8 m | 117 | 171 mm | 38 mm | horizontals stay sharp (slats 70 mm = 8 px), verticals below 100 mm melt into their right neighbour |
| 20 m | 47 | 430 mm | 96 mm | one letter of 0.4 m is as wide as the smear: a sign is read by **colour field, layout and outline**, not by its name |
| 30 m | 31 | 640 mm | 144 mm | only roof line, awning, sign box, lit or dark, one or two big colour fields |

Rules that follow:
1. **Horizontal relief beats vertical relief.** Awning edge, sign box underside, shutter box, bottom bar, sill, tile ends, cover slab over a window, wainscot cap: sharp at every distance. Spend geometry there first.
2. **Verticals need width or depth.** A bright 60 mm mullion against a dark room leaves a 170 mm trail at 8 m. Aluminium fronts should be few, wide (70 to 100 mm) and unequal, not many thin equal lines.
3. **Slats and lattice are textures with proper mips.** 70 mm slats are 2.2 px at 30 m and shimmer without anti-aliasing; geometry slats cannot fade, a normal map can. Let their contrast go to zero between 20 and 30 m. Same for lattice bars (pitch 50 to 60 mm: below the smear width from 3 m on).
4. **Light and dark carry the night.** Evening mean is 23 of 255: lit fascia, dark one, half-dead one are three different shops; blue, red and green boards are the same black.

## 1. The shop house (店舗併用住宅), 1955 to 1990

### 1.1 The type, measured on a Saitama row [P1]
One photograph shows ten attached two-storey shop houses of about 1965 to 1975 in the same prefecture, about 25 km from Iwatsuki. It is the best single reference of this file; the kit below is taken from it (scale: bay = 2 ken = 3.64 m, checked with a bicycle).

| Part | Size | Notes |
|---|---|---|
| Bay (one shop) | 3.6 m | wider shops are 5.5 m or 7.3 m: multiples of 0.91 or 1.82 m [G] |
| Height to the flat top | 6.4 m | flat parapet front, a low roof hides behind it |
| Tile frame round the front | 0.45 to 0.6 m wide at the sides, 0.4 m on top | glazed brick-size tile in black-blue, wine red, brown, sea green or cream, **a different colour per shop** |
| Field inside the frame | ivory plaster, 50 mm behind the tile [G] | painted yellow, lilac or white by some owners, raw grey with black mould streaks by others |
| Upper window | **one**, 1.6 x 1.25 m, sill 3.3 m, head 4.6 m | two silver sashes; curtains always visible, often a sheet or a reed blind |
| Cover slab over it (霧除け) | 1.95 m wide, 0.2 m above the head, about 0.25 m deep [G] | a thin horizontal shadow: the detail that makes the window real |
| Window rail | one bar at 0.45 m above the sill plus thin bars below | rusty on every second shop |
| Awning | back edge at 3.2 m, front face about 0.75 m high, lower edge at 2.2 to 2.4 m, 1.5 to 2 m out | see 1.3 |
| Shutters | two leaves of 1.65 to 1.75 m, one post of 0.10 m between them, height 2.1 to 2.4 m | post painted in another colour (teal, yellow) than the slats |
| Later additions | a yellow tarpaulin board 3.6 x 1.45 m over half the upper wall; a wood-look box 4 x 1.4 m; a light-blue duct up the wall, 0.55 m wide | one shop in three has one |

What sits on the facade besides: two or three cables stapled in curves across the plaster, a pipe with a swan neck, an AC unit on the window rail with a reed mat beside it, flower pots on the rail, an aerial, a meter. [P1][P2]

### 1.2 Construction and the hidden roof (看板建築)
- Timber or light steel frame, 2 or 3 storeys; the street wall is carried up as a flat board that hides the roof. From the side one sees the trick: the front is 0.1 to 0.3 m thick [G], behind it a low gable or lean-to of corrugated sheet begins 0.5 to 1.5 m lower. [P3][P4]
- **Variants seen in photographs:** (a) tile frame and plaster field [P1]; (b) box of ribbed steel sheet, 0.25 m ribs, standing 0.6 m over the ground floor, rust along the top edge and under the box [P3]; (c) screen of painted slats, 0.11 m board and 0.04 m gap, 2.3 m high, over the whole upper floor, red end fields, traces of letters that were taken off [P4]; (d) white spray plaster with brown metal louvres before the stair window and a round emblem sign, 1.2 m across and 0.2 m thick [P5]; (e) thin roof of blue glazed tiles as a crown on a flat front [P6]; (f) buff brick tile over the whole building, 1975 to 1990 [P7].
- Three-storey ones (type C with 3 floors) are reinforced or steel frame, small 45 x 45 mm or 45 x 95 mm tile, brown or black aluminium [G].

### 1.3 Awning (テント)
- Sizes from a maker's list: widths 2.045 to 22.09 m, slopes 15 to 45° in steps of 5°, projections 1.0 / 1.45 / 1.7 / 1.95 / 2.2 m. [M1] Lower edge of the valance 2.2 to 2.4 m [P1], valance 0.10 to 0.15 m [G], straight or scalloped [M1][P5]; box awnings of the 1970s and 80s have a vertical face of 0.5 to 0.8 m that carries the name [P1].
- Frame: 25 to 32 mm galvanised tube, ribs every 0.9 to 1.0 m [P3]; the ribs print through the cloth as light lines with a sag of 10 to 30 mm between them [P3]. Seams of the cloth run down the slope.
- Colours: blue, wine red, orange, dark green, pink and white stripes. Sun takes the top first: the slope is one or two steps paler than the face; the lower edge keeps a dark damp line, the folds hold black mould; cloth of 25 years has holes and hangs off at one corner. [P1][P5]
- Print: white or yellow, name 0.4 to 0.55 of the face height, business in small type to the left, phone to the right, 35 to 45 % of the face empty. Where letters came off the colour is fresher: **ghost letters**. [P1]
- Fixed ones have two thin posts at the pavement edge (white or green tube, 60 to 75 mm, with a rain pipe on one of them). [P1][P2]

### 1.4 Aluminium shop front
- Frame depth 70 or 100 mm, face of posts 40 to 70 mm, corner post 70 to 100 mm, transom rail at 2.0 to 2.1 m, fixed or tilting lights above to 2.4 to 2.7 m, all [G] (makers' tables were not readable). Silver until about 1975, then bronze, black from about 1980 [G]. Old silver is chalky, light grey and dull, not shiny. [P8]
- **The division is never even.** Typical 3.6 m front: a pair of framed sliding doors of 0.85 m each, one window of 1.7 m on a base. [P1][P7] Double swing doors with 90 mm frames, a closer in the head and push plates belong to offices and larger shops. [P29]
- Base under the window: 0.3 to 0.6 m, 50 x 100 mm or 45 x 45 mm tile in brown and cream mixes [P3][P7], terrazzo (人研ぎ) up to about 1970 [G], a sill of 30 to 40 mm that stands out 20 mm [G]. Our plinth of 0.25 m dark steel is the store type, not the shop type. [E]
- Counter shops (tofu, tobacco, croquettes) have a sliding window over a counter at 0.9 to 1.0 m, price slips in a row above it. [P8][P10]
- On the glass, at eye and hand height: opening hours, a card-payment sheet, an association sticker, a festival poster, a sun-bleached product poster, tape corners of posters that are gone. From outside by day the glass shows **the opposite side of the street** more than the room. [P8][P11][P12]

### 1.5 Shutter
- Curtain of light shutters is steel up to 1.0 mm; the standard shop product is 0.5 mm colour steel with guide rails, bottom sill and a round case, inside or outside the wall. [M2][M3] So it dents easily.
- Slat pitch measured in four photographs 63 to 78 mm, middle about 71 mm. [P1][P3][P5] **Our 75 mm is right; do not change it.** [E]
- Leaf 1.6 to 3.0 m wide, 2.1 to 2.7 m high; wider openings get a removable post of 0.07 to 0.11 m. [P1][P3][P4] The leaves are not level with each other: one stands 5 to 30 cm open on something, one is a newer colour. [P2][P5]
- Things on it: two small recessed pulls per leaf at 0.7 to 0.8 m [P3], a lock cylinder with worn paint round it at 0.6 to 0.9 m [G], a letter flap, bottom bar 60 to 80 mm with a rubber lip [G], a wicket door 0.6 x 1.5 m in every tenth old wide shutter [G].
- **Rust follows the slats, not the wall.** Brown lines on the lower lip of each slat, longer near the posts and guide rails, patches of bare flaked paint that are 1 to 3 slats high and 0.1 to 0.5 m long, a brown fan under each fixing. Heaviest in the upper third under a leaking awning and in the lowest 0.3 m. [P3] No round blobs, no even grey streaks across the slats.
- Dents: 0.2 to 0.6 m wide, 5 to 20 mm deep, at bumper height 0.4 to 0.7 m and near the middle post [G]; one sees them because the slat lines bend.
- Painted shutter: name 0.25 to 0.4 m high, a picture over all slats, the phone; the paint is lost in horizontal lines. The maker's or shop's old picture stays readable for thirty years. [P4]
- Case 0.35 to 0.45 m, mostly behind the sign or the awning; where it is outside it rusts through at the lower edge and hangs. [P3][M3]

### 1.6 State of closed shops, in the order they age
1. **Closed this week (Obon):** shutter down, clean; one A4 sheet at 1.4 to 1.6 m, a bicycle, a watering can, light behind the upper curtain. [G]
2. **Closed two to ten years:** sign still up, one tube dead when it is lit at all; awning wound in or green with mould; letters off; ghost of a poster; plants from the shop on crates; owners live above, so window, laundry and AC are alive. [P2][P5]
3. **Closed twenty years:** board flaked to primer with the letters half gone, ribs of the box rusty, weeds 0.3 to 1 m along the base line, concrete blocks, a chain, show window empty with curtains drawn and the opposite house in the glass. [P3]
4. **Taken over:** the old sign box painted white and empty, a new tarpaulin in front of the old lettering, one new sash in an old front. [P1][P9]
Things in front of closed shops are few and heavy: 2 to 6 concrete blocks, a rubber mat, stacked crates, a covered machine, a bench. [P5]

### 1.7 Side alley and side wall
0.4 to 0.9 m between two shops [G]; side wall in corrugated or ribbed steel, or black-brown boards, windowless near the street; gas meter, one AC unit on two iron brackets, bundle of three pipes under a beige cover, exhaust hood with a black run, a gate of 0.8 m. [P2][P3][P4] The tile of the front turns the corner by one tile only (45 to 100 mm) and stops: the clearest sign of a front that is only a mask. [G]

### 1.8 Which businesses, and what stands in the window (without a source number = [G])

| Business | In the window or at the door | Recognised at 20 m without reading by |
|---|---|---|
| Butcher | pink-lit glass counter of 1.8 to 3 m, yellow price cards, red edge [P13] | pink light low in a white room; red and white board |
| Tofu | hip-high steel tank, sliding counter window, bare tube, price slips [P8] | wet floor, white and blue, a lit hole of 1.7 m in a dark front |
| Sweets (和菓子) | dark case, noren, three seasonal cards | brown or white noren the width of the door; a round emblem [P5] |
| Rice dealer | paper sacks on pallets, polishing machine, hand-written prices | open garage-like front, yellow-brown sacks stacked to 1.2 m |
| Tatami maker | workbench, edged mats leaning in a row, cloth samples | mats: green-beige planes 0.9 x 1.8 m leaning at 80° |
| Barber | turning pole, towels on a rack, bleached hair photos, lace half curtain | the pole: 0.89 to 1.11 m high, 0.15 to 0.22 m wide, 0.2 to 0.32 m out [M4], centre at 1.8 to 2.2 m [G]; a floor pole of 1.4 m [P12] |
| Cleaner's | hanging clothes in film behind a counter, hourly slogans | blue and white or yellow and red over the full front; row of white film |
| Tobacco corner | curved counter window at the corner, low tiled base, packets in rows [P10] | white lit box with three red signs, tiled round corner |
| Liquor | crates, fridge light, tall blade with a round 酒 sign, stacked empties [P14] | coloured crates to 1.2 m, cold light at the back |
| Pharmacy | paper goods stacked outside, mascot covers, sale cards | green or orange, many white cards; roof sign |
| Estate agent | the glass is covered with A4 and A3 floor plans in a grid | 5 x 8 white sheets with red prices, lit from behind |
| Electrical | faded maker board with end fields, washing machines, dead neon clock | one saturated yellow or red band with two emblems [P4] |
| Noodles | noren, red lantern or flags, sample case, sliding wooden doors, extractor hood | noren 0.45 m high over 1.7 m, warm slit below it, steam pipe |
| Small bar (スナック) | no window, padded or carved door, one lit blade | closed front with one purple or pink box |
| Kimono, cloth, haberdashery | a display box standing out 0.3 m, bamboo blind, one good cloth [P11] | pale window with one vertical colour |

## 2. Doll shops, merchant houses and showrooms of Iwatsuki

Looked at: 53 photographs of a prefecture survey of the old highway through Iwatsuki [M5], a 2022 walk through the doll shops [P14], and four storehouse shops [P15][P16][P17].

### 2.1 The house (町家 and storehouse shop)
- **Gable roof with the ridge along the street**, the long side is the front. I saw no hip roof on the merchant houses of the survey; ours all have one. [M5][E]
- Two storeys, but the upper one is low and **set back behind a tiled lean-to over the full width** (下屋庇). The town rule for the neighbour Kawagoe says the same: gable, long side to the street, pan tiles, slope at least 6 in 10 (31°), box ridge with end ornaments, two rows of round tiles at each verge, deep eave carried by bracket arms and an outer beam. [M6]
- Sizes from the Iwatsuki sweets shops [P15][P16]: front 6.4 m; lower eave edge 2.4 m above ground; wall visible above the lean-to 1.5 m; upper eave 4.4 m; ridge 6 to 6.5 m; ridge stack 0.35 to 0.45 m high; bracket ends every 0.8 m.
- Tiles: 8 sun wide (242 mm), 5 sun exposed (152 mm); storehouse shops 3 layers with 4 sun exposed (121 mm). [M6] Colour: smoke-black with uneven shine, not silver. [M6]
- Walls: white plaster above; black polished plaster on a few; ground floor dark boards. Iron hooks 0.15 m long in rows, copper or tin gutters with a cast hopper and a swan neck, green or black. Base of the corner piers in black square tile, 0.3 m, white joints, to 1.2 m. [P15][P17]
- Upper windows: one group in the middle, sunk 0.15 to 0.25 m with two or three stepped plaster frames, vertical bars; or a row of wooden shutter boards the full width. [P17][M5]
- Ground floor of 6.4 m between two plaster piers of 0.5 m: left half lattice, right half four sliding glass doors with a 0.45 m board panel at the foot, over all a dark beam of 0.2 to 0.25 m and a band of fine lattice of 0.35 m up to the eave. [P17] So **three horizontals: panel 0.45, beam 1.9 to 2.1, lattice band to 2.4 m**.
- Lattice, measured on eight Kyoto houses [M7]: main bars 26 to 84 mm wide, 15 to 45 mm deep; thin bars 14 to 35 mm wide, 15 to 27 mm deep; gaps 20 to 30 mm (up to 45); cross rails 25 to 75 mm wide, 5 to 25 mm deep. Colour nearly black, value 1.5 to 4 of 10, almost no chroma: weathered brown-black, never red-brown.
- Posts 120 mm, main post 180 mm; sill beam 105 x 120 on granite 0.15 to 0.3 m [G].

### 2.2 What makes it a shop
Wooden board standing **on** the lower tiles with two props, cut in an odd outline, letters carved and painted [P15]; small spot lamps between the bracket ends [P15]; noren under the whole eave or a **slanted sun cloth** from the eave to a bamboo pole at the ground, 1.6 x 2.2 m, one huge word in white on red, blue or green, held out 0.6 m [P15][P18]; purple or green flags 0.6 x 1.8 m; posters on the door glass; a drink machine at the side wall [P16]; a bench.
At night the sun cloth lit by one warm lamp behind it is the strongest thing on the street, everything else is black. [P18]

### 2.3 Doll shops, five fronts to choose from (all seen in Iwatsuki [M5][P14])
1. Dark-brown boarded merchant house, wide glass sliding doors, one long noren strip under the eave.
2. 1970s to 80s block with orange brick tile and brown curtain wall, a small white gabled porch, flags.
3. Grey tiled pent roof with a round window, white plaster, two trees in a small car park.
4. Long low showroom on the main road: tiled roof over 20 m or more, glass from 0.4 to 2.6 m, big free letters.
5. A flat black screen before an old house, one red noren with one word.
Marks they share: a vertical board of about 1 x 6 m on the building corner, white brush letters on faded red or black; many flags; the words for dolls, armour and helmets large, the house name small. [M5]

### 2.4 The show window
Stepped stand in red cloth, gold folding screen, two paper lamps, black lacquer steps, a wooden name plate, price cards with red numbers, glass cases in rows, reflection of the street over all of it. [P14] Lamps: spots at the front edge, tubes behind.
Mid-August: no source found for the exact month a shop changes its window. Plausible [G]: low season; one princess set and one helmet as a sample instead of full rows, dolls in glass cases that sell all year, a card "orders for next spring", cloth over a few stands, half the lamps off. The dolls are the town's identity: keep one full window (today's best) and make the other three different.

## 3. Signs

### 3.1 Kinds and sizes

| Kind | Size | Fixing and frame | Source |
|---|---|---|---|
| Band over the front (欄間看板) | 0.6 to 1.0 m high, as wide as the shop, box 0.15 to 0.30 m deep; often tilted forward 5 to 10° | aluminium or painted angle frame 25 to 40 mm, face in sheets of 1.2 to 1.8 m, cover strip at each joint, two or three rusty hangers above | [P4][G] |
| Small blade (袖看板) | rounded box, 2 faces, one or two tubes inside; bracket box 0.15 to 0.2 m, **steadying rod to the wall above it** | aluminium ring frame with ribs, cap at the lower side for the tube | [M8] |
| Tall blade | 0.6 to 1.0 x 3 to 6 m, 0.25 to 0.35 m thick | two iron arms 0.2 to 0.3 m, plates on the wall, rust run below | [P9][P25] |
| Limits of the city | stands out at most 1.2 m from the wall (1.0 m in protected areas), never over the road; roof sign up to 2/3 of the building height; free-standing at most 10 m² and 10 m high (5 m² and 4 m protected) | | [M9] |
| Painted board | 0.45 to 0.9 x 1.8 m sheets, tin on a wood frame, nails at 0.3 m | leans, one corner bent | [P3][G] |
| Free letters | 0.25 to 0.5 m high, 20 to 60 mm thick, 10 to 30 mm off the wall | shadow on the wall, rust tears | [P7][P20] |
| Stand sign, lit | 0.5 x 1.35 m, up to 0.5 m deep, castors, cable to the wall | rounded steel top and base | [M10] |
| Tarpaulin | any size, 3.6 x 1.45 m seen | eyelets every 0.3 m, folds from the corners | [P1] |
| Flag (のぼり) | 0.6 x 1.8 m, pole to 2.4 to 3 m, white water base | | [M9][P1] |

### 3.2 Light in a sign box, measured
A university study of sign boxes [M11] (three lamps 0.20 m apart, white acrylic face): mean 580 to 1,900 cd/m²; **darkest part against the mean: 0.44 to 0.54 with a box 6.5 cm deep, 0.49 to 0.59 at 10 cm, 0.62 to 0.69 at 20 cm, 0.70 to 0.78 at 37 cm**. Its lamps were LED rows set to match 20 W tubes. (One graph legend swaps 10 and 20 cm; I follow the text and the other graphs.)
- In our Gamma picture (power 1/2.2) that is a trough of **0.69 to 0.79** of the mean for a thin box and 0.80 to 0.85 for a 20 cm box [C]. So tube bands are clearly visible in every band sign of the 1970s to 90s: 3 rows for 0.7 m height, soft, the faces between two sheets and the last 0.1 m at the ends darker.
- 40 W tubes are 1.2 m long [G]: rows are chains of 1.2 m pieces with 30 to 60 mm dark gaps. A dead tube is a dark field of 1.2 x 0.23 m with soft edges, an old one is pink-brown at the ends over 0.1 m. One dead piece in three signs.
- Limits for light at night (ministry guide): sign face 400 cd/m² in quiet areas, 800 in housing with street lamps, 1,000 in centres. [M12] The lit store window is about 110 cd/m² on average at 900 lx [C; assumes goods that reflect 0.45 and glass that passes 0.85]: a lit sign is several times brighter than the room under it, but small.
- What it lights: the wall 0.3 to 0.5 m round the box, the top of the awning under it, the underside of cables, dust and dirt inside the lower edge (insects as a dark line 20 to 40 mm high). Coloured letters stay dark in a white box; white letters in a blue box glow, the blue is 1/5 as bright. [P19][G]
- Neon, gooseneck lamps (three per 2.5 m, 0.6 m arm) and lanterns are night-only marks of food shops. [P19]

### 3.3 Look by decade (own drawing; type names are what a sign painter would call them) [G, checked against P1 to P5, P9, P19]

| Decade | Base | Letters | Layout |
|---|---|---|---|
| before 1960 | wood, black lacquer | carved brush letters, gold gone brown, right to left on the oldest | name only, crest left |
| 1960s | painted tin or mortar | hand-painted fat gothic with rounded ends, red shadow line; free tin letters | business line small on top, name wide, phone right as 2 + 4 digits |
| 1970s | white plastic box, tubes; brown-orange-cream | heavy rounded gothic, slab katakana, English script for cafés | maker's end field 0.5 to 0.8 m with an emblem, name in the middle [P4] |
| 1980s | flat acrylic, bronze frames, stripes | thin round or geometric letters, latin line below | diagonal stripes, small logo |
| 1990s to 2000s | tarpaulin face, printed photos | standard bold gothic, outline and gradient | everything filled: menu, map, phone, opening hours |
| 2010s on | matt black or timber look, LED behind free letters | thin mincho or handwriting | small name, a lot of empty field |

Proportions read from [P1][P4]: name 0.5 to 0.64 of the board height, side text 0.22 to 0.35; name takes 35 to 50 % of the width; 30 to 45 % of the board is empty.
**A name stands once on a front.** A second time only on the blade or the awning, in another arrangement.
Free fonts to look at (open licence, check and credit each before use) [G]: Dela Gothic One, RocknRoll One, Potta One, Yusei Magic, M PLUS Rounded 1c, Yuji Boku, Shippori Mincho, Hachi Maru Pop. The two faces used today are the main reason why all shops look like one printer.

### 3.4 Ageing of a sign
Vinyl letters shrink, crack across and curl from the corners; parts fall, the ground under them is fresher. [P1][P3] Red fades to pink-orange in ten years, blue holds, yellow turns to cream, white acrylic to ivory. [G] Painted tin flakes from the lower edge up; four rust tears per board from the nails. [P3] Dirt runs start at frame screws and stop at the lower frame, 10 to 40 mm wide, irregular, never at an even distance. A blank box with the old outline of a name faintly in it is as common as a full one. [P9]

## 4. The convenience store from the road (no real chain)

| Part | Real | Source | Ours [E] |
|---|---|---|---|
| Sales room | 15.6 x 9.8 x 2.7 m in a maker's example; about 100 m² in a Saitama store | [M13][M14] | footprint 22 x 13 m stays |
| Fascia | underside 2.9 m, top 4.4 m; the colour stripes with the logo fill 0.8 to 0.9 m of it, the rest is white panel | [P21] | 3.0 m to roof, 0.3 m deep |
| Logo | one, over or beside the door, on a panel of its own, 1.2 to 2 m wide, in relief; a second on the short side | [P21][P22] | name once, over the door bay, letters 0.5 m, no panel, no relief; none on the short side |
| Glass | bays 2.1 to 2.4 m, unequal at door and ends, a rail at 2.1 m, first bay often white film or brick tile pier of 0.6 to 0.9 m | [P21][P22] | all bays equal, mullions near-black |
| Mullions | silver or white 50 to 70 mm | [P21] | dark, 80 mm |
| On the glass | three or four posters (A1) in frames at 0.9 to 1.8 m, a row of campaign strips under the rail, ATM / tobacco / parcel stickers at the door, stripe line at 1.0 m against walking into it | [P21][G] | five posters and a door sticker (`shop_rooms.py` l. 1011); only two or three read, no frames, strips or stripe line |
| Before the glass | wheel stops, hatched walkway to the door, 3 to 4 flags, bicycles, bins, ashtray, coiled cable box | [P22] | wheel stops, bins, drink machines |
| Roof | condensers in a row, visible over the fascia | [P22] | none visible |
| Road sign | pole 5 to 6 m at the car park corner, logo box 2 x 2 m, a second flat box 酒・たばこ below, crash drums at its foot | [P22] | not in the picture |
| Light inside | 800 to 1,000 lx, even; many stores more than 1,000 | [M13][M15] | reads right |
| Lamps | unbroken lines of light at right angles to the glass, 1.2 to 1.5 m apart, white 4,000 to 5,000 K | [P23][G] | three rows parallel to the glass, pieces of 1.24 m |
| Shelves | 1.35 m gondolas at right angles to the glass, magazine rack 1.2 m along it, coolers on the far wall as the brightest strip | [P23][G] | right in principle |

Light on the car park [C]: glass of 2.4 m height and 110 cd/m² gives about 100 lx at 1 m, 60 at 2 m, 17 at 5 m, 5 at 10 m. Ratio 1 m to 5 m: 6 to 1. In `Night/li_store` the ground has 59 of 255 at the glass and 24.5 at 5 m, which is 7 to 1 in linear light. **The light pool is right as it is; do not brighten it.**
What is wrong there is the front itself: fascia 146 of 255 with hardly any change along about 8 m (deviation 12), no joints, no relief, no tube bands, and almost nothing to read on the glass.

## 5. Café front and café rooms

### 5.1 Fronts of real old coffee houses

| Front | What to take from it |
|---|---|
| Half-timbered corner house [P20] | brick tile base 0.75 m, three windows with bars 4 x 3, dark frames 0.15 m, cream plaster fields, a strip of dark roof over the sign field, free black letters on cream, globe wall lamps at 2.1 m, one low lit stand sign, menu easel, double wooden door with a curved brass handle; a small blade "coffee" at the upper floor |
| Ground floor of a 1970s office block [P9] | black tile wall with **hand-painted** white and red letters, green board with script, two large sign boxes left blank, loose cables, stone arch with a deep door, slatted ramp, cones, pots |
| Granite corner [P24] | barrel awning in faded pink over 2.5 steps, planter wall, grey electric cabinet right beside the door, artificial grass, mats, lettering on the inner glass |
| Arcade front 1974 [P7] | brown polished granite piers 0.6 m, cream fascia in panels of about 2.7 m with free italic letters, awning strip only 0.35 m high under it, glass set back 1.2 m, dark tile floor with a step, red mat, photo banner with sandbags |
| Ivy house [P25] | striped awning **per window**, food sample case 0.9 x 1.2 m on legs beside the door, blade 1 x 4 m, brick piers, lace half curtains |

Common: the glass is **set back or framed by piers**, the door is a thing of its own, the window has a base of 0.4 to 0.8 m, and there are 5 to 9 small things within 2 m of the door.

### 5.2 Rooms: what the shell of a real one has

| Element | Real | Source |
|---|---|---|
| Skirting, chain side and back rooms | vinyl strip 60 mm high, 1.7 mm thick, lengths of 0.91 m, dark grey or brown; scuffed top edge, corner pieces lifting | [M16]; wear [G] |
| Skirting, old side | wood 70 to 100 mm, 9 to 12 mm thick, same stain as the wainscot, shoe marks to 0.15 m | [P26][G] |
| Floor joint | brass or aluminium strip 20 to 30 mm wide, 2 to 3 mm high where tile, plank and carpet meet; tile edge darker | [G] |
| Floor build-up | the old floor is 20 to 40 mm lower or higher than the new one: a short ramp or a step edge with an anti-slip strip | [G] |
| Wear lanes | dull, darker path 0.7 to 0.9 m wide door to till to tables; pale half-moons where chairs move; polish left along walls | [G] |
| Wainscot | panel 0.9 to 1.1 m, cap 30 to 40 mm; **socket plate in it at 0.25 to 0.4 m**, ivory, one per table group | [P26] |
| Plaster | trowelled in arcs, relief 1 to 3 mm; ivory gone to amber above 1.8 m and round lamps; four clean rectangles where pictures hung | [P26][G] |
| Ceiling, old side | rough sprayed plaster between dark beams of 0.12 to 0.18 m; black square lamp cans; a grille of 0.6 x 0.4 m; brown halo at the grille | [P26][P27] |
| Ceiling, chain side | dark, with ducts; cassette unit 0.95 m; each lamp, speaker and detector in its own ring | ours has them [E] |
| Beam or bulkhead along the window wall | 0.3 to 0.5 m deep box that hides curtain rail and shutter case, dropped 0.2 to 0.4 m | [P27] |
| Kitchen walls | water-resistant and washable to at least 1.0 m; floor water-resistant; ceiling without gaps, light in colour | [M17] |
| Kitchen floor edge | coved base 50 to 100 mm, dark sealant line, drain channel with a grate | [G] |
| Detectors | fire alarm is needed from 300 m² of a mixed building; ours is 12 x 14 m on two floors = 336 m², so detectors belong there, sprinklers do not | [M18][G] |
| Exit sign | plate height 0.1 to 0.2 m (class C) in small rooms, 0.2 to 0.4 m (class B) in larger ones | [M19] |
| Door closer | arm type on the inside of every swing door in the head, 0.2 to 0.25 m body, oil stain | [G] |
| Doors | steel frame 35 to 50 mm round every door with a 10 mm stop, worn lower edge, kick plate | [G] |
| Window from inside | posters seen from behind with the light through them, tape, black sealant, dust line on the rail at 2.4 m, a frosted strip 0.2 m high at 1.0 m | [G] |
| Reused parts | brick arch, lattice partition of 1.1 m with cross-bars, brick piers of 1.0 m with tile top between seats | [P26][P27] |

### 5.3 The coffee shop behind the scaffold (`b_mound_apartment80s`, 喫茶ひぐらし)
A 16 m front of a 1980s block is not one shop. Real order [G, from P7 and P9]: stair hall of the flats 2.5 to 3 m with letter boxes, coffee shop 7 to 9 m, a second small unit with its shutter down. The shop: tiled base 0.4 to 0.6 m, window bays 1.8 to 2.4 m, recessed door 0.8 m deep, sign boxes that end with the shop.
Scaffold frame: tubes 48.6 mm, bays 1.8 m, lifts 1.7 to 1.9 m, steel planks 0.5 m, base jacks on boards, cross braces, a hatch ladder, mesh sheets laced to the tubes with folds; **yellow-black or blue-white tube covers to 2 m and a clear passage at the shop door, and a temporary banner "open during the works" with the shop's name on the net**. [G; blue-white covers at a site: P28]

## 6. What ours get wrong, ranked

Pictures: `Captures/world/unity/Iwatsuki_<scene>/views/`; places are pixel boxes in 960 x 540. Code: `Tools/world/blender/buildings.py` (B), `Tools/world/textures/` (T), `Tools/world/cafe/` (K). Tools: **G** geometry, **T** texture, **S** shader, **L** light or emission.

### 6.1 Shops, signs, store

| # | Where | Wrong | Repair | Tool at 2 / 8 / 30 m |
|---|---|---|---|---|
| 1 | `Day/li_pref2` (0-277, 105-267); all four type D | hip roof on a full two-storey box, no set-back, no gutter | gable along the street, slope 31° or more, ridge stack 0.4 m with end pieces, upper wall 0.9 m behind the lean-to, only 1.5 m of it visible, gutter with hopper; `build_machiya` B:3467 and roof rules. Footprint and door stay | T / G / **G** (outline) |
| 2 | every type C front; `Evening/spawn_origin`, `st_r122_long` | no awning on any shop (only the café has one; `build_shop_house` has none), no parapet front, no change of material between front and side | front kit with 5 masks (1.2 a to f): tile frame, ribbed box, slat screen, plaster with louvre, tile crown; awning kit with 4 cloth forms, 3 states (sound, faded with ghost letters, torn); each shop draws one mask and one awning state by seed, no neighbours alike | T / **G** / **G** |
| 3 | `Bldg_SignBand`, `Evening/st_curve`, `st_scaffold_cafe` | every sign is the name in one of two fonts, filling the cell; name repeated side by side; same layout for butcher and motor shop | redraw the atlas by decade (3.3): business line, crest or emblem, phone with lost digits, 35 % empty; cells of 512, 768 and 1024 px width packed to use the empty sixth of the sheet; no second print on shop bands (`twice` in `sign_band`, B:1214; the store is single already) | **T** / **T** / T (colour field) |
| 4 | `Evening/st_shop_doll`, `li_shopfront` (0-960, 0-60) | above the glass there is nothing: black | underside of the eave with rafters every 0.45 m, two small warm lamps shining **up** on the board, bracket ends, tile edge as real round ends; gutter line | G / **G+L** / L |
| 5 | same, whole front | five equal bays, black 80 mm bars from floor to eave, black 0.25 m plinth, no beam, no door as a thing of its own | timber front after 2.1: piers, granite sill 0.15 m, panel 0.45 m, beam 0.22 m at 2.0 m, fine lattice band above, four sliding doors with overlap 40 mm, floor track; `shopfront` / `shop_room` B:1097-1212: pass a list of unequal bays | **G** / **G** / T |
| 6 | all closed shutters; `Night/st_shop_doll`, `Day/spawn_origin` (25-325, 195-395) | flat quad, blurred round rust, stencil name, always fully shut | rust per slat (1.5), paint lost in lines, pulls and lock, notice as its own sheet 2 mm off with tape; curtain mesh 6 x 8 cells with 5 to 20 mm dents; two shops half open at 0.3 m or 1.2 m with a dark room; second colour for posts | **T+G** / T / T with mips |
| 7 | all fronts by day | no reflection of the street: the pane reads as a hole | shop pane shader: one blurred strip of the opposite side (sky, roof line, light road) at 15 to 30 % by day, 3 to 5 % at night, rising at grazing angles; dirt on the lowest 0.3 m; hand marks at the door | **S** / **S** / S |
| 8 | `Night/li_store` (130-960, 104-180) | fascia one white field, name and stripes flat on it | logo panel over the door in relief 40 mm, panel joints every 1.8 to 2.4 m, tube bands 0.80 to 0.85, one weak panel, side return with a second logo | G / **T+L** / L |
| 9 | same (165-960, 205-325) | posters too few and too weak to read, bays equal, bars dark blue-black | silver bars, one pier in white tile, five posters seen from behind, strips under the rail, stickers and stripe line, condensers on the roof, pole sign (ask lead for the place) | T / **T+G** / G |
| 10 | `Day/walk_005`, `_010` (old set), `Day/st_scaffold_cafe` | lit boards glow in full sun: `IW_Bldg_SignBandLit`, `SignVertLit`, `ShopGlassLit` are missing from `DayNoEmissionPrefixes` (`IwWorldConfig.cs:228`) | one line for the lead: add them, or a day factor of 0.15 | **L** |
| 11 | `Night/walk_005` (640 x 360 picture: 0-160, 55-115; 375-395, 45-105; 410-640, 60-145) | bands and blade of closed shops burn all night at one strength; two of three closed shops are off already (l. 3389), but every blade is lit (`True`, l. 3427) and so is the closed coffee shop | at night at most one shop in four on, one of those with a dead piece; blades by the same draw as the band; closed coffee shop off | **L** |
| 12 | `Day/st_scaffold_cafe` (95-960, 120-260) | sign band runs 16 m over everything, no door visible, base black | 5.3: three units, piers, tiled base, recessed door, two sign boxes; scaffold with jacks, boards, braces, covers, banner | G / **G** / G |
| 13 | side walls: `Day/li_pref2` (0-157, 193-267), `st_junction` | blank planes | 1.7 and 2.1: boards with battens every 0.45 m, drip board, meter, AC on brackets, hood with a run; front tile returns 60 mm | T / **G+T** / T |
| 14 | upper floors of type C | 1.65 x 1.1 m windows at even distance, like a school | one group per shop, 1.6 x 1.25 m, cover slab, rail, cabinet; the rest is wall for signs, pipe and cables | T / **G** / G |
| 15 | `sign_band`, `sign_blade` | box glued to the wall: no frame return, no hangers, blade without steadying rod | frame 30 mm, two hangers, 5° tilt on one in three, rod from blade to wall, cable to the wall | **G** / G / - |
| 16 | doll shops against each other | same shelf wall, tiers and plinth | five fronts (2.3) and four windows (2.4) | T / **G+T** / L |
| 17 | goods in shops and store | pictures of goods as flat icons | rows as 3 to 4 depth steps, colour blocks per shelf, price strip as the sharp horizontal; belongs to the rooms | **T+G** / T / - |

### 6.2 Café shell

| # | Where | Wrong | Repair | Tool at 2 / 8 m |
|---|---|---|---|---|
| 1 | every room; `Night/cafe_open/in_corridor`, `Evening/in_kitchen`, `in_front` | **no skirting anywhere** (no such part in K, only a kick strip under the bar): walls end in the floor as in a dolls' house | strip kit along all walls with door gaps: vinyl 60 x 4 mm (thicker than real so that it casts), wood 90 x 12 mm in the old half, cove 80 mm in kitchen and toilets; dark line 5 mm below | **G** / **G** |
| 2 | floors, `cafe_geo.shell()` | five floor materials butt without a joint, no wear | brass or aluminium strips at x/y joints (y 7.2, carpet edge, door lines); second UV wear mask: lanes door - till - bar - tables, chair moons, dark grout at the till | **G+T** / **T** |
| 3 | `Evening/in_front` (150-960, 0-150), `in_behindbar` | front ceiling is a black field; where dark ceiling meets dark wall there is no line | lighter charcoal (about +20 % albedo), a 30 mm angle at the wall, rods and cable runs that catch the lamps, a pale ring round each lamp can; no new lights | **T+G** / T |
| 4 | back half, `in_siphon`, `in_booths`, `in_sofa` | ceiling and wall plaster smooth and even | rough spray on the ceiling, trowel relief on the wall, amber halo over lamps and at the AC grille, clean rectangles, a hairline crack from the door corner | **T** / T |
| 5 | wainscot | no sockets, no switch plates, no scuffs | ivory socket plates at 0.3 m (6 pieces), scratch band at chair-back height 0.75 to 0.85 m, dull cap where hands go | **G+T** / T |
| 6 | swing doors | closer only on the back door, frames thin | closer on staff and toilet doors, frame 40 mm with a stop, kick plates, rubbed edge round the lever | **G** / - |
| 7 | window from inside, `Day/in_window` | clean pane without anything seen from behind; only one poster (festival) | backs of the vinyl letters and stickers, tape, frosted strip, dust on the transom rail, sealant line | **T** / T |
| 8 | `Evening/in_street` fascia (212-860, 152-195) | plain charcoal box, no joints, caps or fixings | joints every 1.8 to 2.4 m, cap profile 25 mm that overhangs 15 mm, end plates, one service hatch, runs from the cap | **G** / **G** |
| 9 | same, awning (440-870, 205-222) | print unreadable, cloth like a plank | ribs, sag 15 mm, paler slope, larger simple print on the valance | G / **G+T** |
| 10 | same, front as a whole | glass from pier to pier, flat | sill of 0.12 m gets a tiled or stone riser with drip; piers at both ends in the brick tile of the back room (0.4 m) if the plan allows; electric box and meter by the side gate | **G** / G |
| 11 | upper wall | good, but the two windows have no cover slab | slab 0.25 m deep with a drip shadow and rain marks below | G / **G** |
| 12 | kitchen | walls and floor meet dry | drain channel is there; add cove, sealant, grease shade on the wall over the range and under the hood edge | **T+G** / - |

Already good, leave alone: rooms behind the glass and their light, the gold letters on the doll shops, slat pitch 75 mm, the store's light on the ground, cassettes, detectors, speakers and emergency lights of the café, soot and rust on its upper wall, half curtains and globe lamps.

### 6.3 Order by gain for the work
Shops: 2 awnings and masks, 3 signs, 1 roofs of the four doll shops, 5 and 4 the doll front, 6 shutters, 8 and 9 the store, 10 and 11 light rules, then the rest. Café: 1 skirting, 2 floor joints and wear, 8 fascia, 4 ceiling, 5 and 6 details.
Triangle guess per piece [G]: awning 200 to 400, tile-frame mask 60 to 150, sign box with frame and hangers 80 to 160, dented shutter leaf 100, timber doll front 1,500 to 2,500, café skirting 600 in all. **Budget warning:** the full kit on all 96 type C houses (41 shutter shops, 27 glass fronts, 28 garages) x about 600 = 58 k triangles, and +8 % of the core (864 k) is only about 69 k for all families together [E][C]. So: full kit on the 28 houses with a shop entry in the layout and on fronts beside the walk, mask and cover slab only on the rest, nothing on garages, and cut back and roof parts nobody sees at the same time.
Texture: one sheet of 2048 x 2048 for signs is enough when it is repacked; one 1024 sheet for awning cloth and tarpaulins; tile frames can share one 512 tiling tile set tinted by vertex colour.

### 6.4 Requests outside these families
Lead / lighting: `DayNoEmissionPrefixes` (6.1 no. 10), night share of lit signs. Layout: pole sign of the store. Props thread: stand signs, flags, mats, crates, concrete blocks, barber pole. Plants thread: weeds along the base of closed shops, pots on window rails.

## 7. Sceptic's checklists

### 7.1 Shops (yes = pass; look at 2, 8 and 30 m in the filtered picture)
1. Can you name the trade of 8 of 10 shops at 20 m with the lettering blurred?
2. Do ten shops in a row show at least 4 different front masks and 5 different front colours?
3. Has at least every second small shop an awning or the frame of one, lower edge at 2.2 to 2.4 m, 1.0 to 2.0 m out?
4. Is the slope of each awning paler than its face, with ribs every 0.9 to 1.0 m?
5. Does the front end as a mask at the corner (tile return under 0.1 m, other material on the side)?
6. Has each narrow shop one window group above, with a cover slab, not evenly spread windows?
7. Are the bays of every shop front unequal, with the door as its own part?
8. Is there a base of 0.3 to 0.6 m in tile or terrazzo with a sill under shop windows?
9. Do the panes show the opposite side of the street by day (15 to 30 %) and the room at night?
10. Are there at least 3 things on the glass or door of each open shop, all of them below 1.8 m?
11. Is the slat pitch 65 to 80 mm, and does it not shimmer beyond 20 m?
12. Does rust follow single slats and gather at posts, guides and the lowest 0.3 m?
13. Are at least 2 leaves in town not fully shut, and at least 3 visibly dented (slat lines bend)?
14. Does no shop name stand twice in the same form on one front?
15. Do 10 signs side by side show 6 or more lettering styles, and is 30 to 45 % of each board empty?
16. Are tube bands visible in lit boxes, trough 0.70 to 0.85 of the mean in the picture?
17. Is one lit sign in three partly dead, and at night at most one shop in four lit?
18. Are lit boards dull in the day scene?
19. Has every box a frame, a visible fixing and a dirt run that starts at a screw or corner?
20. Do all four doll shops have a gable along the street, a set-back upper floor and a full-width tiled lean-to?
21. Is lattice nearly black, bars 14 to 35 mm with gaps of 20 to 30 mm, main bars 26 to 84 mm?
22. Are the four doll windows clearly different, and does one stay the richest?
23. Store: logo once per side in relief, silver bars, 4 or more posters, condensers on the roof, underside of the fascia at about 2.9 m?
24. No complete phone number, no real name, no real logo, no house number with a street?
25. Is every shop door still where the layout has it, and is nothing below 2.6 m in the way of the walk?

### 7.2 Café shell
1. Is there a skirting on every wall, 60 to 100 mm high, mitred at corners and cut at doors?
2. Is there a visible strip where two floor materials meet?
3. Can you see where people walk (lane 0.7 to 0.9 m) and where chairs scrape?
4. Is the line between ceiling and wall readable in all rooms in the evening picture?
5. Has the old ceiling a rough grain between the beams, and is it more amber round lamps?
6. Has the plaster trowel relief that shows at 2 m and is gone at 8 m?
7. Are there socket plates at 0.25 to 0.4 m, at least one for each table group?
8. Has each swing door a closer, a frame of 35 to 50 mm, a stop and a worn edge?
9. Is there a detector in each room and no sprinkler?
10. Is the exit sign 0.1 to 0.4 m high and lit in all scenes?
11. Are the kitchen walls washable to at least 1.0 m, with a cove at the floor?
12. Do the backs of posters and letters show on the inside of the glass?
13. Has the glass a dust or finger zone in the lowest 0.3 m and at the handles?
14. Does the fascia show panel joints every 1.8 to 2.4 m, a cap and end plates?
15. Does the awning have ribs, a sag of 10 to 30 mm, a paler slope and readable print at 8 m?
16. Has the front a base or riser with its own material under the glass?
17. Are there 5 to 9 small things within 2 m of the door (some from the props thread)?
18. Do old half and chain half differ in at least 5 shell parts (skirting, floor, ceiling, wall, doors)?
19. Is no large plain surface over 2 m² left without a joint, fitting or mark?
20. Coffee shop behind the scaffold: does its sign end with the shop, is the door visible, do posts stand on jacks and boards?
21. Do all doors, counters and the walkable widths still have their old positions?
22. Is the mean brightness of the seven inside views unchanged within ±2 of 255?

## 8. Sources

### 8.1 Papers and pages
| Id | What | Address |
|---|---|---|
| M1 | awning maker, sizes | https://vinypro.com/wp-content/themes/vinypro/awning-tent/pdf/elle-banne-melody/catalog.pdf |
| M2 | JIS A 4704:2020 light shutters, preview (scope: up to 1.0 mm) | https://webdesk.jsa.or.jp/preview/pre_jis_a_04704_000_000_2020_j_ed10_ch.pdf |
| M3 | light shutter as sold for shops (0.5 mm, cases, middle post) | https://www.komeri.com/contents/reform/details/shutter_list.html |
| M4 | barber poles, two products | https://www.beautygarage.jp/p/254770 , https://mono.ipros.com/product/detail/2000645747 |
| M5 | prefecture survey of the old highway in Iwatsuki, 53 photographs | https://www.pref.saitama.lg.jp/documents/5546/460677.pdf |
| M6 | Kawagoe guideline for the merchant house quarter (tiles p. 16, metal p. 18, house type p. 24) | https://www.city.kawagoe.saitama.jp/_res/projects/default_project/_page_/001/004/111/gaidorain-ikkatu.pdf |
| M7 | lattice of eight town houses measured (figures 6 to 12) | https://dwcla.repo.nii.ac.jp/record/595/files/AA11325308-20110220-71.pdf |
| M8 | fixing manual of a projecting lit sign (drawings) | https://www.trade-sign.com/main/01-assets/pdf/AD-ADR-1508,2508-Y,T_sekou.pdf |
| M9 | sign rules of Saitama City | https://www.city.saitama.lg.jp/001/010/004/p030742_d/fil/beppyou.pdf |
| M10 | lit stand sign | https://event21.co.jp/ikb_035.htm |
| M11 | brightness of lit sign faces by box depth, Nihon University 2010 and 2011 | https://www.cit.nihon-u.ac.jp/kouendata/No.44/pdf/2-13.pdf , https://www.cit.nihon-u.ac.jp/kouendata/No.43/2_denki/2-025.pdf |
| M12 | light at night, limits (table 10.2, after the ministry's guide of 2021) | https://www.iwasaki.co.jp/documents/jp/lighting/support/tech-data/plan/obstacle.pdf |
| M13 | store lighting example | https://www2.panasonic.biz/jp/lighting/plam/knowledge/feu/store-2-3-2.html |
| M14 | energy use of one store in Saitama | https://www.pref.saitama.lg.jp/documents/27960/14734.pdf |
| M15 | LED light in stores, light levels | https://www.idec.com/api/asset/ja/4Rb3My2IXNP3MzXzDCbPct/RP200905.pdf |
| M16 | vinyl skirting | https://www.cainz.com/g/4992219015653.html |
| M17 | common standard for food rooms (one prefecture's paper; same wording elsewhere) | https://www.pref.ishikawa.lg.jp/okunotohc/syokuhin/documents/1syokuhinnkyoutuukijyunn.pdf |
| M18 | fire equipment in mixed buildings (300 m² line) | https://www.city.amagasaki.hyogo.jp/_res/projects/default_project/_page_/001/040/058/3_7.pdf |
| M19 | classes of exit signs | https://www2.panasonic.biz/jp/lighting/plam/manual/facilities/exit-sign/class/ |

### 8.2 Photographs looked at (saved in `/home/user/bq/ref/F5/`, `/home/user/bq/ref/F10/`)
About 50 at readable size, among them the survey sheets `F5/iw_1.png` to `iw_4.png` (M5). Pages of the san-tatsu, 4travel and allabout sites and Wikimedia Commons (file names there).
| Id | File | Shows | Page |
|---|---|---|---|
| P1 | `F5/web/K01full.jpg` | row of shop houses, Saitama | https://san-tatsu.jp/articles/269143/ |
| P2 | `F5/web/K00full.jpg`, `k14.jpg` | the same street; side views | same |
| P3 | `F5/姉ストア_…jpg` | store closed for decades, ribbed box, rust | Commons |
| P4 | `F5/Sakuragawa_Electronics_Store_2022-11-13.jpg` | slat screen, band sign, painted shutter | Commons |
| P5, P6 | `F5/web/k14.jpg`, `k13.jpg` | closed sweets shop, torn awning, half-open shutter; blue shop house with tile crown at a street gate | as P1 |
| P7 | `F10/web/e11.jpg` | coffee house front of 1974 | https://allabout.co.jp/gm/gc/488424/ |
| P8 | `F5/web/k15.jpg` | tofu counter, silver front | as P1 |
| P9 | `F10/web/e04.jpg` | coffee house in an office block, blank boxes | as P7 |
| P10 | `F5/昭和中期…タバコ屋…jpg` | tobacco corner (rebuilt) | Commons |
| P12 | `F5/Endoji-hommachi-dori.jpg` | covered street, floor barber pole, stand signs | Commons |
| P11, P13 | `F5/web/k10.jpg`, `k17.jpg` | kimono shop, display box, reflections; butcher's counter | as P1 |
| P14 | `F5/tr/src_*.jpg` | Iwatsuki walk, doll shops, liquor shop, February 2022 | https://4travel.jp/travelogue/11739705 |
| P15, P16 | `F5/Fujimiya_Seika_(Iwatsuki).jpg`, `Tanakaya_Honten_(Iwatsuki).jpg` | storehouse sweets shops | Commons |
| P17 | `F5/Hasegawa-ke_Jyutaku_…jpg` | storehouse shop, lattice and glass doors | Commons |
| P18 | `F5/Iwatsukiningyo.jpg` | red sun cloth at night | Commons |
| P19 | `F5/web/y1_03.jpg`, `y1_08.jpg` | food shop and big sign at night | https://nippon.com/en/images/i00060 |
| P20 | `F10/web/a01.jpg` | half-timbered coffee house | https://san-tatsu.jp/articles/58044/ |
| P21 | `F5/web/n3_2.jpg` | country store, opening day | https://soranews24.com/2022/09/02/when-a-japanese-convenience-store-opens-in-the-countryside/amp/ |
| P22 | `F5/web/n6.jpg` | store with car park and pole sign | https://www.mentalfloss.com/culture/business/lawson-japan-opens-parking-lot-to-campers |
| P23 | `F5/pdf/cv-1.png` | store inside | https://www2.panasonic.biz/ls/solution/report/archi/vol12/adr12_13_14.pdf |
| P24 | `F10/web/e05.jpg` | corner coffee house with barrel awning | as P7 |
| P25 | `F10/web/b02.jpg` | ivy house, striped awnings, sample case | https://www.timeout.jp/osaka/ja/restaurants/6-junkissa-in-osaka |
| P26 | `F10/web/a03.jpg`, `a05.jpg` | rooms with beams, sprayed ceiling, wainscot | as P20 |
| P27 | `F10/web/e01.jpg` | brick piers, box beam, exit signs | as P7 |
| P28 | `F5/Closed_tobacco_stand_(9116078506).jpg` | tobacco booth inside a site, tube covers, cones | Commons |
| P29 | `F5/web/y2_02.jpg` | office door with push plates, brown shutter, small lit blades at night | https://spoon-tamago.com/haunting-photographs-of-japanese-vending-machines-at-night/ |

### 8.3 What stays open
No photograph of a convenience store at night came through (the picture servers refused); the light numbers of section 4 are calculated. Aluminium profile faces, skirting other than vinyl, closers, scaffold parts and the August state of doll windows are guesses. The scale of P1 rests on 2-ken bays; a tape in the street would settle it.
