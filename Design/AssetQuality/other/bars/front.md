# Bar: `front` - the café's guest room (よたか珈琲店)

Researcher's file, 2026-12-25. Owner of these assets: thread C, family `front`. Not in it: walls, floor, ceiling, windows, doors (thread A); bar, machines, siphons, kitchen (family `bar`); the leaves of the plants (thread B).
Marks: **[V]** = read on the linked page. **[P]** = seen or measured in our own pictures. **[C]** = read or counted in our own code. **[K]** = the researcher's trade knowledge without a page behind it: the web-fetch budget of the
session ran out after eleven pages, so the builder must look at photographs before he models a [K] number.
Pictures are named by view; path `Captures/world/unity/Iwatsuki_<scene>/views/..._<view>_960x540.png` ("open" = `Iwatsuki_Night/cafe_open`). Boxes are x0,y0-x1,y1 in 960 x 540.

The one sentence: **a 1979 kissaten that a chain took over in 2019, so every object must say at once which of the two it belongs to, and the old ones must show 46 years of guests.** Today nothing in the room has an age.

## 1. What exists

Triangles counted by running the generators in Blender's Python [C]. "Near" = distance from the eye to the thing when the player sits or bends. Screen time is a guess for the story phase, when he works here.

| Asset | Where made | Tris | Materials | Texture, density | Placed | Near | Time |
|---|---|---|---|---|---|---|---|
| Bentwood chair (`Cafe_Chair_Bentwood.fbx`) | `cafe_kits.chair_bentwood` | 412 | OakLight, tinted | 1024², 1024 px/m, no normal | 9 (+9 night) | 0.8 m | very high |
| Plywood chair (`Cafe_Chair_Plywood.fbx`) | `chair_plywood` | 162 | OakLight, SteelBlack | same | 6 (+6 night) | 0.8 m | high |
| Two-top 0.6 x 0.6, four-top 0.75 x 1.2 | `cafe_dress.two_top` | 96 | OakLight, SteelBlack | 1024 px/m, no normal | 7 + 1 | 0.5 m | very high |
| Booth table 0.6 x 1.3 | `booth_table` | 234 | Marble, Brass, SteelBlack | Marble 1024² = 2 m: **512 px/m** | 3 | 0.5 m | very high |
| Booth bench 1.84 m | `bench` | 226 | Velvet, WalnutPlain | 1024² = 0.6 m + normal | 6 | 0.5 m | very high |
| Booth end panel | `end_panel` | 74 | WalnutPlain, Brass, Small | 1024 px/m, no normal | 6 | 0.6 m | very high |
| Banquette 4.8 m | `bench(..., n=16)` | 556 | Velvet, WalnutPlain | as booths | 1 | 1 m | high |
| Sofa 1.4 m, armchair 0.72 m | `sofa` | 344 / 256 | Leather, WalnutPlain | 1024² = 1 m + normal | 1 + 2 | 0.5 m | high |
| Low table 0.4 x 1.0 | `cafe_geo.props` | 60 | WalnutPlain | no normal | 1 | 0.6 m | high |
| High stool (black / leather) | `stool` | 258 | 3 to 4 | none | 6 + 4 | 0.8 m | medium |
| Stained-glass pendant | `amber_shade` | 246 | LightAmber, Brass | 1024² + emission, wallpaper of 16 squares | 3 (1 dead) | 0.7 m | very high |
| Glass sconce, opal cone, linear lamp, floor lamp, cans | `cafe_geo.props` | 60-150 | Light*, Brass | none | 2, 3, 3, 1, 12 | 1 m | high |
| Opal globe over the siphon counter | `globe` | 630 + 316 rim | LightGlobe, Brass | vertex colours | 3 | 1 m | high |
| Cup + saucer / plate / fork | `cafe_shapes.cup`, `plate`, `fork` | 408 / 112 / 44 | Glaze (vertex colour) | none | 8 / 2 / 2 | 0.4 m | very high |
| Glass with water / iced / cream soda | `tumbler`, `iced` | 142 / 236 / 266 | GlassSmall, GlassRim, Water ... | none | 5 / 1 / 1 | 0.4 m | very high |
| Table set: napkins 24, card 16, stick pot 32, sugar pot 180-340, vase 64, menu 14, open menu 8 | `cafe_geo` | see left | Plain, Glaze, Glass, MenuFlat, Small | 2048² atlases | 8 tables, 3 booths, window counter | 0.4 m | very high |
| Newspaper (story item, "Read") / on the counter / in the pocket | `newspaper`, `quad_sheet` | 12 / 78 / 12 | Paper, Small | 880-1250 / 1900 px/m | 1 / 1 / 3 | 0.4 m | high |
| Television 0.79 x 0.47 | `cafe_geo.props` | 14 | Plain, TV | 680 px/m | 1 | 1.5 m | high |
| Telephone | `telephone` | 1200 | 5 | vertex colours | 1 | 0.6 m | medium |
| Pictures (5), wall clock | `framed`, `wall_clock` | 14 / 238 | WalnutPlain, Paper, Extra | 1100 px/m | 5 / 1 | 0.6 m | medium |
| Jacket, umbrella, paper bag, wet towel | `in_use` | 156 / 80 / 64 / 62 | Cloth, Plain | none | 1 each | 0.6 m | medium |
| Condiment station (water machine, glasses, warm-towel box, newspaper pocket) | `cafe_geo.props`, `oshibori` | about 330 | Stainless, StoneBlack, WalnutPlain, Plain ... | none | 1 | 0.6 m | medium |
| Umbrella stand, coir mat, pots, A-board | `props`, `aboard` | 40 / 12 / 40 / 24 | SteelBlack, Coir, Glaze, SignsFlat | 1024 px/m | 1 / 1 / 3 / 1 | 0.8 m | medium |
| Coat hooks, magazines, milk pots, spoons, table numbers | **do not exist** | - | - | - | 0 | - | - |

Whole chunk `Cafe_Props_Floor`: 20,300 triangles in four objects with 23 + 4 + 10 + 14 = **51 materials**, plus 15 chairs with 21 materials: about 72 draw calls for one room; joinery (benches) 5,076 triangles.
Light: the four chunk objects are in the light map (table tops 24, small things 20, the rest 14 texels per metre); the chairs take light probes. Names that code looks for: `Cafe_Chair_*`, `Small_*`, `Small_Open`, `Int_Lamps`, `IW_Cafe_TV`,
`cafe_newspaper`, `cafe_menu`; lamp places and radii also stand in `cafe_place.lamp_images()`; the seat height 0.46 also in `cafe_place.props()` (night). Keep outlines and colliders: `cafe_clearance.py` must stay green.

**What is already good (keep):** plan, zones and light islands; the opal globes; the telephone; the menu boards; the words on papers; the number and mix of seats; the idea "people were just here".

## 2. How the real thing is built

**Bentwood chair, 1859 pattern.** W 43, D 52, H 84, seat 46 cm, 2.7 kg [V [maker](https://www.thonet.de/en/all-products/detail/214)]; a used Akita chair W 40, D 43, H 85, seat 44.5 cm [V
[auction](https://auctions.yahoo.co.jp/jp/auction/w1237784247)]. Six bent parts, ten screws, two nuts; later eight parts, with braces between seat and back [V [Wikipedia](https://en.wikipedia.org/wiki/No._14_chair), [brochure](https://www.thonet.de/fileadmin/media/09-service/Brochures/Thonet_Produktbroschuere_214.pdf)].
Seat cane, moulded plywood or upholstered [V maker]. Back hoop and hind legs are ONE rod: about 30-33 mm thick at the seat, 22-24 at the top of the hoop and at the foot [K]. Inner hoop 18-20 mm, let into the seat ring from above. Seat ring
35-40 mm high, 25 wide, edges r 5-8, with a groove and a 4 mm cane cord round the woven field; cane in the six-way octagon weave, holes 8-10 mm, seen through [K]. Leg ring 18-20 mm, **touches all four legs, a round-head screw in each**; its ends overlap in a 10 cm
splice. Hind legs: countersunk bolts from inside, brass washer. Black or brown nail glides under the feet. Finish: brown stain, nitro lacquer.
- 5 years: scuffs at the feet up to 8 cm. 20: lacquer gone on the top of the hoop, where every hand takes the chair, and on the front edge of the seat; cane darker and sagging 5-10 mm in the middle. 40+: one cane seat replaced by perforated plywood, one brace added, wax and dirt black in every joint, legs wiggled loose, repaired with a
  bright new screw. No two chairs of a set have the same colour any more.

**Moulded plywood chair (chain, 2019).** Shell of 9-11 mm: 7 to 9 veneers, **the layers show as stripes on every edge**, all edges r 3-4. Seat hollow 12-15 mm deep, front edge rolled down with r 40-50 over 6 cm; back panel curved in plan (r about 450-600 mm), leaning 8-12 degrees; four domed rivets or caps in the
back, screws from below in the seat [K]. Frame round tube 16-19 mm, powder coat, bends r 40-60, two side frames with cross tubes under the seat, black plastic glides. Ageing after 6 years: only coat scratches where chairs are stacked and shiny seat middle.

**Tables of the chain.** Work top 24 mm board, low-pressure melamine, PVC edge, powder-coated steel legs with adjusters, height 700 mm, 9.5 kg for 100 x 60 cm [V [maker's shop](https://item.rakuten.co.jp/meicho/exp-6926-701/)]. So: a printed wood, the grain runs along the table, **the edge is a separate 1-2 mm strip with its own flat grain and a thin
dark joint line**; corners r 10-20 in plan. Leg frame: square tube 25-30 mm, r 3 at the edges, welded top plate, 4 plastic feet of 25 mm. After 6 years: rings, a dull wiped middle, chipped corner, chewing marks of a phone charger.

**Tables of the old shop.** Marble-pattern melamine or cast stone, 25-30 mm, on a cast-iron foot; brass band of 20-30 mm with a rounded profile, nailed or in a groove, joint at the back; corners r 20-40 [K]. White-grey ground, **two scales of veins** (grey-gold bands 10-40 mm wide, hair lines 0.5-2 mm, all leaning one way). Wear: matt
half-moons in front of every seat, brown stain along the brass, burns, one chip that shows the paper core. Foot: ribbed or stepped cast bell, black paint gone to brown where shoes rest.

**Booths.** A trade box bench: W 1200, D 620, H 865, seat 450 mm, plain-weave cloth, base of decorative board, seat lifts off, 36 kg [V [trade shop](https://www.monotaro.com/g/05220509/)]. Ours stay 500 deep and 1150 high (plan). Old velvet benches: moquette, cut pile 1.5-2.5 mm [K]; **vertical channels 80-140 mm wide**, sewn, 25-35 mm deep
at the seam, closing in a roll at the top with small gathers; buttons of 22-25 mm in a diamond or one row, each with 4-6 star folds; the seat is a separate cushion per person (0.9 m) or has a seam in the middle, piping of 8-10 mm at front and sides, front edge r 40-60; brass or wood kick board 60-100 mm. End panels: 30-45 mm walnut veneer with
**a solid rounded lip (r 8-15) of another grain**, sometimes a turned or fretted top and a brass grab rail; coat hook on the aisle side.
- Ageing of moquette: the pile lies down where people slide in, those places are shiny and lighter at a flat angle and darker from above; along the front edge the backing shows; one patch or strip of tape in a green that does not quite match; a sunk seat (15-25 mm) under the lamp; the roll is greasy where heads lean.

**Leather sofa corner.** Imitation leather of 1979 on foam: cushions with crown (30-50 mm higher in the middle than at the seam), box construction with piping on both edges, zip at the back, fan of 5-9 wrinkles from every corner, longer creases across the seat; arms padded with r 40-70, front board with nails or piping; feet turned or a wood plinth. Ages: seat centre and arm
fronts shine, cracks 0.3-1 mm across the front roll, one split with light cloth behind, seam dirt.

**Stained-glass pendants.** Not a pattern printed on a cone: **8, 12 or 16 flat or bent panels**, each cut from its own sheet (streaks, bubbles, ripples run differently in every piece), 3 mm thick, joined by copper foil and a raised round solder bead of 4-6 mm with black or copper patina; a skirt of small tiles under a girdle; brass vase cap Ø 90-110 with a knob, three slots; chain or
rod, cloth-covered or brown flex woven through the chain, ceiling rose; an opal bulb that one sees from below, a hot spot low in the glass, darker at the crown [K]. Dust on top, greasy film, one cracked piece.

**Tableware.** Coffee cup Ø 82 x 75, saucer Ø 150 x 22 mm, 180 ml, porcelain [V [catalogue](https://www.askul.co.jp/p/554312/)]: wall 3-4 mm, lip r 1.5, foot ring Ø 45 with a dry unglazed edge, handle an oval of 9 x 6 mm that thickens at both roots, saucer with a well of Ø 50 that holds the foot. Trade tumblers: Ø 64 x 117 mm = 245 ml for water, Ø 69 x
132 = 305 ml for iced drinks [V [catalogue](https://www.endoshoji.co.jp/catalog_v212/pdf/P2288.pdf)]: wall 1.5-2 mm at the lip, **8-10 mm solid base** that glows, fine rib or ball under the lip. Cream soda: footed glass of 170-190 mm, clear emerald drink, ice to two thirds with bubbles on it, ball of vanilla ice Ø 50 with a rough skin and a melting foam ring, red cherry with stem, long
spoon, straw in paper.
**Table set of a kissaten** [K]: stainless or glass sugar pot with a spoon notch, small milk pitcher, stainless napkin stand (folded thin napkins, fan-shaped, 90 x 95 mm), salt and pepper, Tabasco-like sauce and cheese powder (own labels), table number, handwritten menu in a clear stand with bent corners, bell; **every table a little different, one with things missing.** Of the chain: walnut
tray with napkins, sticks, sugar sachets, a QR card; pushed to the wall side.
**Paper.** A broadsheet page is 406 x 546 mm, folded twice it lies as 273 x 203, with a soft fold, open edges of 8-12 sheets, columns of vertical text, a headline of 20-30 mm letters [K]. **Television.** 32 inch set = 716 x 420 mm on a tilting bracket, 55-80 mm off the wall, two cables in a duct, LED, remote control in a holder; high-school baseball
is seen from the camera behind the pitcher, with score, inning, count and names.

## 3. The strongest examples, and why they are strong

- **Hong Kong café interior** (closest subject) - [80.lv breakdown](https://80.lv/articles/recreating-the-interior-of-a-cafe-in-hong-kong-using-ue5-zbrush) [V]: every surface is built in layers: base, colour variation, curvature that darkens the edges, a gradient that darkens the foot, dirt last; marks of removed stickers with
  a little height; lamps with their own spot under them; a 180 cm figure in the scene for scale. **To beat: the layers and the scale check.**
- **Tokyo izakaya alley** - [80.lv breakdown](https://80.lv/articles/breakdown-turning-real-life-tokyo-izakaya-alley-into-3d-environment) [V]: two variants of a thing are enough if place, angle and wear differ; wear tells use (daily friction here, rust there); a chipped, grimy chair; lanterns brighter towards their centre. **To beat: every worn place has a cause.**
- **Half-Life: Alyx**, glasses and bottles - [liquid update](https://www.roadtovr.com/half-life-alyx-update-1-4-liquid-simulation-subtitles-mod-scripting-lua/), [shader article](https://uploadvr.com/alyx-liquid-shaders/) (pages found, not read; known from play [K]): thick base, dark refracting edge, coloured body, bright meniscus. The measure for a glass at 0.4 m.
- **The Last of Us Part I** interiors - [material portfolio](https://jonathan_benainous.artstation.com/projects/8wGW1w) (found, not read [K]): varnished wood with real roughness breakup, upholstery with folds in the mesh and weave in the detail map.
- **Persona 5** (Leblanc) and **Yakuza / Like a Dragon** (café Alps) [K]: silhouettes one can draw from memory, dense and personal table sets, warm pools of lamp light. Players of Japanese games will compare with these. **The Closing Shift** (Chilla's Art) [K]: the direct neighbour in genre (a café worker, horror, a similar
  filter): the comparison every player will make first.

None of them has a kissaten and a chain in one room. That contrast is our chance to be the best at something.

## 4. Today against the bar (worst first)

Limits used below: at 1080 lines and 60 degrees one metre is 1,870 px at 0.5 m, 624 px at 1.5 m, 187 px at 5 m.

| # | Fault | Picture, place | What a sceptic says | Cause |
|---|---|---|---|---|
| 1 | **The marble is not marble** | `in_boothtable` 380,215-605,410 | "A sheet of chipboard. I sit at it for minutes and there is not one vein." Texture: std 12.7, 1st to 99th percentile 183-233 of 255; under the 2,400 K lamp 205/131/73, all one orange | `textures/cafe.py stones()` "Marble": clouds, veins at 0.6 x 0.45; 512 px/m; no wear |
| 2 | **White china is dark and looks see-through** | `in_siphon` 473,458-545,515 and 205,415-245,452; `in_boothtable` 492,268 | "A glass with a brown stain in it on a white saucer." Cup outside 39, saucer 84, rim 86; sugar pot 45, its lid 138 | light map 20 texels/m: the side of a cup is 1.3 texels high, one value; no highlight on the glaze (the material is right, the light is not) |
| 3 | **Drinks are opaque plugs** | `in_siphon` 568,433-602,480; `in_boothtable` 500,248-518,285 and 413,290-437,333 | "A cement cylinder in a ring. The green cream soda, the drink on all the banners, is a black cork." | `tumbler`: core `IW_Cafe_Water` / `FoodGreen`, opaque, 20 texels/m; glass 0.13 with two rings; no base, no ice |
| 4 | **Velvet is painted board** | `in_booths` 105,305-435,490; `in_boothtable` both sides | "Five planks per bench, 37 cm each. No seam, no fold, no button, no nap." | `bench(n=5)`; buttons r 14 mm vanish; shader sheen is multiplied with the dark albedo (0.1-0.29), so it is almost nothing |
| 5 | **The nearest thing in three views is a blank panel** | `in_booths` 340,305-440,540 and 860,230-960,540; `in_tables` 15,308-130,420 | "Grey-brown cardboard, round at the top. Is that wood?" | `end_panel`: one flat polygon, `WalnutPlain` without normal; in the picture 30/17/8 with a spread of 6.5 of 255, less than the grain of the filter; no lip |
| 6 | **Sofa and chairs are crates** | `in_sofa` 245,275-600,540 and 590,262-770,460 | "Boxes with 45-degree corners, covered with felt. No seam, no crease, nobody ever sat here." | `sofa`: `rbox` with 35-50 mm chamfers; leather = noise of 17 px, std 2.7 |
| 7 | **Stained glass is wallpaper on a cone** | `in_booths` 0,150-135,245 and 295,195-358,237 | "The diamonds are cut by the edges, the lead is a drawn line, no bulb, the sconces are burnt blocks." 4.78 squares go round: a cut one at the seam | `amber_shade`: 12 facets, metric UV on `stained_glass()`; even emission 1.2 |
| 8 | **Bentwood chair: parts that do not touch** | `in_front` 230,370-295,525 and 465,450-580,540; day `in_tables` 380,325-440,465 | "The foot ring floats." The gap is 7 cm to the hind legs, 7 mm to the front legs. "I can count the corners of the seat": 12 corners, 7 mm, 4.5 px at 1.5 m. Cane is a flat yellow disc | `chair_bentwood`: ring r 0.155, hind legs at r 0.25; ring has 3 sides, legs 5; no screw, no weave |
| 9 | **Closed café: chairs stand inside each other** | night `in_tables` 545,320-690,470 and 310,305-415,410 | "Two chairs grown together on every table." Centres 22 cm apart, seats 42 cm wide, same height | `cafe_place.props()`: the sideways shift gets the same sign for both (`px*sx`) |
| 10 | **Plywood chair: cardboard and a bar that holds nothing** | day `in_tables` 280,385-345,540 (bar at 285,520); night `in_tables` 0,340-280,540 | "Flat plates on wires. What is the black stick hanging under the seat?" | `chair_plywood`: seat and back are flat; the stretcher lies at y 0, the legs at +-0.17; the back has no side faces and is hollow |
| 11 | **Things float** | `in_boothtable`, `in_siphon`, `in_sofa` (cup) | "Nothing presses on the table." | table light map 24 texels/m = 4 cm per texel; no contact shadow |
| 12 | **Every table is the same table** | `in_tables`, `in_front`: the two-tops | "Black block, white block, brown pot, same place, same turn": four times, and three window tables with two of the three things | loops in `props()`; napkin holder = 2 boxes |
| 13 | **Flower = red ball on a stick** | `in_boothtable` 0,205-30,220; `in_sofa` 493,458-507,520 | "A lollipop." Four times | `bud_vase`: sphere 6 x 3 |
| 14 | **The newspaper one can read has no letters** | `in_sofa` 500,425-640,510; `in_siphon` 320,440-460,505 | "Dashes." and "Grey squares." It is 41 cm wide on a 40 cm table | atlas cells `newspaper` (paper) and `newspaper` (small) |
| 15 | **Three pictures, one picture** | `in_sofa` 490,80-555,172; `in_booths` far wall | "The same triangles with a moon in three colours", flat box frame, no mount, no glass | `print_1..3` differ in colour and in the place of 4 triangles; `framed` 14 triangles |
| 16 | **TV shows a tactics board** | `in_sofa` 598,10-745,108 | "No camera ever sees that. Flat green (142/180/86), the loudest colour of the corner." Hangs without bracket or cable | cell `tv` |
| 17 | **Oak tables: a plank on four sticks** | `in_tables` 0,412-285,540; `in_front` 325,415-505,540 | "No edge strip, no feet, and neighbours have the same grain, line for line" (x 4.9 and 6.9: exactly 2 repeats of the texture [C]) | `two_top`; UV = plan metres, texture 1 m |
| 18 | **The open menu shows the same page twice** | `in_boothtable` 440,238-510,262 | "Left and right are identical", almost blank at 1.2 m | `menu_open`: one cell on both leaves |
| 19 | **Low table, stools, stand** | `in_sofa` 410,400-670,540; open `in_front` 540,290-730,365; the stand and the A-board from the code | "40 x 100 cm shelf on sticks"; stool with a triangular foot ring and 14 corners; umbrella stand is a closed drum without an opening; A-board is two sheets without edges | `props()`, `stool`, `cyl` caps, `aboard` |
| 20 | **No age anywhere; hooks, magazines, milk pots, spoons, table numbers are missing** | all | "Which half is old?" Brass, velvet, walnut of 1979 are as clean as the chain's oak | nothing in the generators |

## 5. Build list (order = gain)

General numbers. **Roundness:** a visible outline may miss the true curve by at most 0.5 px at the nearest view: 28 sides for a cup, 32 for lips and glass, 46 for a chair seat, 42 for lamp and stool, 12 for rods over 15 mm, 8 under. **Bevels:** wood 2-4 mm, steel tube r 3, china lip 1.5, plastic 1; two segments where the player sits, weighted normals.
**Density:** table tops and what lies on them 1,600-2,000 px/m, chairs and upholstery 1,000-1,400 px/m plus weave as a detail normal, the rest 700+. **Smoothness in the alpha of the colour** of every set (glaze 0.90, glass 0.95, melamine 0.78, lacquer 0.62, worn lacquer 0.40, leather 0.45 with 0.68 on polished places, moquette 0.12).

| # | What | How | LOD0 / 1 / 2 tris | Variants |
|---|---|---|---|---|
| 1 | **Light for small things** (faults 2, 3, 11) | Take cups, glasses, pots, papers out of the light map: light probes set at table height (0.80 m) under every lamp, occlusion in the vertex colour (inside, under the handle, foot), and a soft contact shadow per thing (one shared alpha material, 128² picture, 1-2 mm above the top). Test on ONE cup first: outside at least 0.6 of the saucer, one sharp highlight per lamp. Needs a line in `GameAssembler.Cafe` (ask) | 2 per shadow | - |
| 2 | **Booth**: bench, end panel, table = one hero set. **From nothing** | Channels of 115 mm (16 per bench) with gathers at the roll, 8 real buttons Ø 24 with star folds, two seat cushions with piping, crown and one sunk 20 mm; sculpted high version baked to the low one. Pile direction, hand strokes and bald edge in the colour and smoothness. End panel 40 mm with solid lip r 12, veneer with a cathedral figure, brass coat hook, scuffs at 5-25 cm | bench 3,500 / 900 / 220; panel 600 / 150 / 40 | 2 benches (mended / worn), mirrored; 3 vertex-colour ages |
| 3 | **Marble top** | 2048 x 1024 picture of one whole top (1.3 x 0.65 m = 1,575 px/m): two scales of veins in one direction, percentiles 1 to 99 at least 90 of 255 apart, brass band 24 mm with rounded profile and a joint, two matt half-moons, rings, one chip; cast foot with steps, worn to brown | 1,400 / 400 / 120 | turn by 180 degrees + 2 stain decals: 3 tables, none alike |
| 4 | **Bentwood chair. From nothing** | 43 x 52 x 84 (hoop stays inside today's collider), rods that taper 32 to 23 mm, seat ring with groove, cane as cutout with real holes 8-10 mm in the near version and picture afar, sag 8 mm, leg ring that touches with 4 screws and a splice, glides. One material | 3,500 / 900 / 250 | cane / perforated ply / with braces; 5 tones by vertex colour |
| 5 | **Glassware and drinks. From nothing** | Outer wall, inner wall, solid base 9 mm, rim r 1; liquid = tinted transparent body with bright meniscus and a dark edge by viewing angle, not an opaque plug; ice cubes with bevels; straw visible through the glass; drops of condensation in the normal picture. Cream soda as described in section 2: it must be recognised at 5 m | glass 450 / 120; soda 1,600 / 400 / 80 | water full, half, empty; iced coffee; soda in 3 colours |
| 6 | **China and table sets** | Cup with foot ring, wall, oval handle, dregs line; saucer with a well; spoon on it. Two table sets (kissaten, chain), each thing separate, placed by a table of offsets and turns: none of the 11 tables alike, two with something missing | cup + saucer + spoon 1,000 / 250 / 60; set 2,500 / 600 / 100 | 4 glazes, 2 shapes; 11 arrangements |
| 7 | **Sofa and armchair. From nothing** | Cushions with crown, piping, wrinkle fans, creases baked from a high version; arms r 55; polished and cracked places; jacket and newspaper reuse the folds | 5,000 / 1,200 / 300; 3,000 / 800 / 200 | 2 armchair ages |
| 8 | **Stained-glass lamp, sconce, floor lamp** | 12 panels, each its own cut-out of glass, UV per panel; solder beads as geometry (r 2.5, 5 sides) at the edges; brass cap, chain, flex, ceiling rose; opal bulb visible from below; emission as a picture: brightest low, 35 % at the crown, no channel above 1.0 x 1/1.3 except the hot spot. Sconces the same family; floor lamp pleated or cloth shade with seam, pull chain, cord to a socket. The dead one: grey, dust | 1,800 / 500 / 120; 700; 1,200 | 3 rotations; dead one has one cracked panel |
| 9 | **Plywood chair, oak tables, stools. From nothing** | Curved 10 mm shells with layered edges, tube frame with bends, rivets, cross tubes that reach the legs; table with 1.5 mm edge strip, joint line, corner r 15, tube legs r 3, feet; **grain offset per table**; stool with welt, footplate worn bright | 2,400 / 600 / 160; 700 / 200 / 60; 1,400 / 400 / 100 | 8 table UV offsets, 2 wear pictures |
| 10 | **Papers and pictures** | Newspaper with real words (own text: heat, お盆, 国道122号, no story), folded 273 x 203 with sheets, one opened copy; magazines (4 invented covers) in the pocket; menu with two different pages, readable at 0.5 m; five different pictures (view of a castle park, a doll head still life, a coffee branch engraving, the 1979 photo, the map) with mount and dull glass | 300 / 60; frame 120 | - |
| 11 | **TV, small furniture, hooks, stand, A-board, vase** | TV with bezel, bracket, cable duct, a frame seen from behind the pitcher (own drawing, muted green), brightness at most the lampshade's; low table in its outline of 40 x 100 with lip, rounded corners and a shelf below; coat hooks at booths and door; open umbrella stand with rings, tray and two umbrellas; A-board with frame, hinges, chain, chalk dust; vase with one real flower (thread B) or an artificial one with leaves and dust | 800 total each group | - |
| 12 | **Chairs of the closed café** | Repair the sign of the shift, or one chair per table edge, seat centres at least 45 cm apart (the shift of 20 cm to different sides gives 46); things on the table pushed together or on the condiment station | - | - |

**What is geometry:** outline, channels, piping, buttons, folds deeper than 6 mm, solder, screws bigger than 6 mm, layered edges, cup lips, glass walls. **What is picture:** weave, pile, cane afar, cracks, veins, scratches, rings, chalk, stitches.
**Rebuild from nothing:** bench, end panel, both chairs, sofa and armchair, stained-glass lamps, glasses, napkin holder, vase, newspaper, TV, open menu, prints. **Improve:** cup, tables, stools, clock. **Leave:** telephone (add wear and a wall socket), globes, signs.

**Textures (sizes with mips, DXT):** table tops 2048² without normal (marble, oak, edge strips, low table) 5.3 MB; moquette and leather 1024² tiling, colour + normal each, 5.3; furniture wood and metal 2048 x 1024 + normal 1024² 4.0; small things 2048 x 1024 (cane, china prints, labels, papers, napkins, covers, pictures) 2.7; lamp glass 1024² + emission 1.4.
Sum 18.7, minus `Marble`, `Velvet`, `Leather`, `StainedGlass` (6.1) = **+12.6 MB, limit +13**.
**Draw calls:** today about 72 for the furniture; target at most 45: one opaque material for all wood and metal furniture, one for table tops, two for upholstery, one for small things, one glass, one liquid, one glow, one shadow. **Triangles:** at most +45,000 in `in_tables` and `in_front`, at most +3,000 from the street (`in_street`, `li_junction`); LOD1 from 3 m, LOD2 from 8 m, small things end where they end today (`CafeSmallDraw`).

## 6. Sceptic's checklist

At 0.5 m (seated at a table: day, evening, night open)
1. Can I see at least three veins in the part of the marble top in front of me, in two widths, all leaning one way?
2. Is the place in front of each seat duller than the rest when a lamp stands in the table?
3. Is the outside of the white cup clearly white china (at least 0.6 of its saucer's brightness), with one highlight that moves?
4. Can I look through the water to the far lip of the glass and does the thick base catch light?
5. Would a stranger call the green drink a cream soda without help (ice cream, cherry, ice, green)?
6. Does every cup, pot, plate and paper have a dark line or shadow where it touches the table?
7. Can I read a sentence on the menu and on the newspaper, and are the two menu pages different?
8. Do I see pile, a seam, piping and at least one mended or bald place on the velvet?
9. Does the outline of cup, glass, plate and pot stay round (no corner over 0.5 px)?

At 1.5 m (standing)
10. Does the foot ring of the bentwood chair touch all four legs, with screws? Do all bars of all chairs end in something?
11. Can I see through the cane? Is the seat round? Does the rod get thinner upwards?
12. Do the plywood edges show their layers? Is the back curved when seen from above?
13. Are the bench channels between 80 and 140 mm wide, and do they gather at the roll?
14. Does the end panel read as wood at once in the evening, with a lip that catches the lamp?
15. Has every panel of the stained-glass shade its own glass, no pattern cut by a seam, solder that stands out, a bulb from below?
16. Would I sit on the sofa: crown, creases, polished arms, and no straight 45-degree corner?
17. Are the hanging chairs of the closed café free of each other, of the table and of what stands on it?
18. Does every lamp, the TV and the telephone have a cable or a chain that goes somewhere?

At 5 m (the views `in_tables`, `in_front`, `in_booths`, `in_sofa`)
19. Can I say of every piece "1979" or "2019"?
20. Are no two of the eight oak tables alike in grain, and no two of the eleven table sets alike in arrangement?
21. Do the fifteen chairs differ in tone, and are at least three not parallel to their table?
22. Does velvet show lighter and darker areas that change when I walk past?
23. Is no lamp, sconce or TV a flat burnt shape; is the TV quieter in colour and light than the lampshade beside it?
24. Do the five pictures show five different things?

At 25 m (from the pavement through the glass) and always
25. Do the amber lamps, the green and the chair backs still read, without flicker (rods at least 1.5 px wide in LOD2, or alpha-faded)?
26. Is there no pop when LODs change on the way to the counter?
27. Does the same room look right in day (cool light from the windows on wood and velvet), evening and night?

**Measurable limits.** Chair 43 x 43-52 x 84-88, seat 44-46 cm. Cup Ø 80-84 x 70-76, saucer Ø 145-152 mm. Marble percentiles 1 to 99: at least 90 of 255 apart; oak at least 45 (today 32); moquette at least 40 (today 17); leather at least 35 (today 12). Smoothness range inside one table top at least 0.25. Texel density: section 5, +-15 %. No pair of
furniture meshes intersects by more than 2 mm except where joined (test with the places of `cafe.json`, all four states); no part of a chair farther than 0.5 mm from the part that carries it. No open edges on chairs, frames, A-board (`winding.py`, `cafe_faces.py`). `cafe_clearance.py` green with today's outlines. At most 45 draw calls and
+45,000 triangles as above; textures at most +13 MB.

## For the lead to decide

1. **Rank 13 is too low** once the story starts: this is the player's place of work and the only room where he sits still at 0.5 m. Suggested: directly after `road` and `cars`, at least step 1, 2, 3 and 5.
2. **Shared shader `IW/Interior`:** the sheen of velvet is multiplied with the albedo and cannot be seen; a tinted liquid and a detail normal are missing; `noinstancing` stops 15 chairs and 20 cups from being drawn together. Families `bar` and `rail` profit too. Who changes it?
3. **Small things out of the light map** changes `GameAssembler.Cafe` and the café's probes. Agree it with `bar` (cups on the shelves have the same fault).
4. **LODs of the fixed furniture:** the room is one static chunk; LODs need booths, sofa corner and tables as own placed pieces (like the chairs). Otherwise the triangles of section 5 are always drawn when the café is in view.
5. **Memory:** +13 MB is a fifth of thread C's +60 MB. If that is too much, drop the normal of the leather and halve the small things: +10.
6. **Plants in pots:** leaves belong to thread B by `WORKFLOW.md`; this family only makes pots, soil edge and saucers. `cafe_dress.plant` (204 flat blades) goes to B.
