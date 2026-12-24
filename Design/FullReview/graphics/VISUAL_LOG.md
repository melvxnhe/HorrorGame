# Visual log of the graphics loop (phase FR)

What was changed in the picture, why, what was left out, and what it costs. Rules of the loop: [GRAPHICS_LOOP.md](../GRAPHICS_LOOP.md). Details, all numbers and all places in the code: the result files in `r1/` to `r6/`. Decisions: DECISIONS.md, the numbers in brackets.

**How to read the costs.** "Views" are fixed cameras in the town, the same in every round. Triangles and draw calls are what the graphics card gets for one of them. Each count belongs to its own package; they do not add up to one number.
**What never changed:** the filter with its numbers, the brightness of the walks (evening 23.5, night 12.5 of 255), the map, what the player can do, no real brands, no story hints.

| Step | When | What |
|---|---|---|
| Start | 2026-12-21 | four critics look at the pictures of the town, the café and the stations. Their average scores of 10: evening light 3.3 to 4.5, night 2.6, materials 4.1, form 5.7, believability 4.2 (`r1/critic_*.json`, `R1_PLAN.md`) |
| Round 1 | 2026-12-22 | seven packages V1 to V7, put together as G1, repairs in FIX4 |
| Between | 2026-12-22 to 12-23 | LO: fewer draw calls, to pay for round 2. CN: the café is open at night |
| Round 2 | 2026-12-23 | ten packages P1 to P10, each critic and builder in one |
| Round 3 | 2026-12-23 | one critic lists twenty points (`R3_CRITIC.md`), eight packages Q1 to Q8 (`R3_PLAN.md`) work through them together with the findings of review round 4 |
| Picture check | 2026-12-23 | seven critics look at the merged town on a coarse trial bake, seven packages `c4*` repair what they found, three fresh checkers look at the repairs before the light is baked |
| Second picture check | 2026-12-24 | five critics look at the evening on its first full bake, three at night and day on a coarse one; eight packages `c5*` and `c6*` and the lead repair what they found |
| Third look | 2026-12-24 | two critics look at the last full bake of the evening: nothing that needs a new bake |
| Stations | 2026-12-24 | three critics look at both stations and the train on their first full bake (train 8, stations 6.5 of 10); three packages `c7*` repair what they found |
| Night | 2026-12-24 | three critics look at the final bake of the night: streets 9, views 9, closed café 9 of 10. Nothing that needs a new bake |
| Day | 2026-12-24 | one critic looks at the final bake of the day: 8.5 of 10 (4 before) |
| Judges | 2026-12-24 | evening, night and day: 96 pairs, blind, three judges for each. Against the game before this phase all 288 votes go to the new picture; against round 1 (evening and night) it is 223 of 237. See "Blind votes" |
| Round 8 | 2026-12-24 | the judges did not know of each other and still named the same faults in the pictures they liked better: five packages `c8*` repair them, together with what the critics of the stations found on their new light; then everything is baked once more |

**The pictures.** Pairs from the same camera, the game before this phase beside the finished one, both on full bakes: [final/](final/), one picture `before` and one `after` for each place. All final views: `Captures/world/unity/Iwatsuki_*/{spawns,views,walk,walk2}`, `Iwatsuki_Night/cafe_open` and `Captures/rail/`.

## Round 1

### V1: sky, sun, car paint, glass (FR-160..FR-167, FR-233)
- **Before:** the sky was a photograph with a greenhouse in it, glass and paint mirrored nothing, driving cars had a white box as light.
- **Now:** own painted dusk and night sky; the sun stands lower (6 degrees), so red light only reaches the upper walls; the moon stands where it gives the fronts form; window glass, car paint and see-through glass mirror the same sky with a dark row of houses; there are rooms behind lit windows; car lamps light the road.
- **Left out:** a cone of light in the air (this look has no fog); a mirror in the asphalt (came in round 2).
- **Cost:** no triangles; one small sky picture for the mirrors.

### V2: lamps (FR-170..FR-177)
- **Before:** street lamps lit nothing. Each road piece had one point of baked light. Shop windows did not reach the pavement.
- **Now:** every lamp makes a pool with an edge and a weak light for the wall behind it; whatever glows (windows, signs, machines, doors) lights the ground in front of it; five small security lamps in the lanes, one stretch dark on purpose; about 13,000 light probes, so plants and cars take the light of their place; soft dark spots under cars, trees and poles; signals tint the road.
- **Left out:** a painted pool on the ground: wall, plants and people beside it stayed black.
- **Cost:** no new lamp with a shadow while playing.

### V3: roads, ground, walls (FR-180..FR-186)
- **Before:** red, olive and violet stripes in the lanes, flat grey roads, yards that floated 10 cm over the ground.
- **Now:** flat ground has its light laid out as one plan of the town, so the stripes are gone; a painted map gives wheel tracks, repairs, dirt, moss and dust by place, without a pattern that repeats; soil, moss and leaves lie over the borders; the plaza has granite setts.
- **Left out:** chipped kerbs (smaller than the grain); a mix of two ground materials by height (the map does it).
- **Cost:** ground +3.7 % polygons, 26 MB textures (most of it the painted map).

### V4: plants (FR-190..FR-199)
- **Before:** trees were lumps; grass did not let light through.
- **Now:** trees grown from limbs and leaf pads with gaps to the sky; own leaf shader with light from behind and a slow wind; a wild belt along the railway; roots, stones, ferns and bamboo grass on the mound.
- **Left out:** gaps in the fence and the shoulder of the ballast.
- **Cost:** triangles fall by up to 11 % in the views, shadows by 6 to 16 %.

### V5: fronts and roofs (FR-200..FR-208)
- **Before:** the same shop picture behind every window; bare roofs; second row of houses as boxes.
- **Now:** eleven shops with a real room (doll shops with their red steps, sweets, pharmacy, estate agent ...), shutters, blinds or curtains at night; aerials, tanks, lift huts and washing on the roofs and balconies; painted signs on the side walls one really sees; 16 kinds of lit windows.
- **Left out:** an outside staircase (one would try to climb it); two side walls nobody can see; ridge ends (looked like chimneys).
- **Cost:** triangles +6.1 % on average, `li_shopwalk` +6 %, `st_shop_doll` +10 % (counted without the savings of V4).

### V6: café (FR-210..FR-218)
- **Before:** everything seemed to float, 42 lamps, dark boxes instead of machines, identical empty tables.
- **Now:** its own layout of baked light; 87 lamps with islands of light on tables, queue and counter; brass, steel, stone and varnish differ; siphons, espresso machine, pastry case, velvet booths; used tables in the evening, all cleared at night; seven pocket items as models.
- **Left out:** hand marks at the switches.
- **Cost:** +6 to +12 % triangles inside. **Not reached:** the shop window from the street has 47 of the wanted 60.

### V7: stations and train (FR-220..FR-229)
- **Before:** halls near black, white blots in the ceilings, a dim car.
- **Now:** visible ceiling panels that light the halls; windows of the train that mirror the car, weakly at dusk and strongly at night; seats, stickers, adverts, gate arrows, ticket machines, kiosk, clocks; lit plazas and shelters.
- **Left out:** a second drawn mirror image of the car (the first is sharp enough).
- **Cost:** lit windows beyond 110 m and hidden parts of the car were taken out to stay inside +5 %.

### Put together: G1 and FIX4 (FR-230..FR-236, FR-250..FR-257)
- **Repaired:** black strips before shops, a green cycle lane that glowed, a purple far sky, black weeds, burnt-out machine fronts at night; then the black boxes in the lettering of the bus, wrong calendars and prices, a television that hung in the street, cracks that looked painted.
- **Cost of the round:** all views together triangles -7 %, draw calls +1 %, shadows -8 to -9 % (G1, plants included, before V5 to V7 came in); textures 314.8 MB, brought down to 282.4 MB; the round's own limit of +5 % is met with +4.9 % (FR-254).
- **Walks:** evening 23.46 (full bake), night 12.71 (quick bake).

Votes: not one by one per package. This round as a whole was the second thing the final pictures were compared with: "Blind votes" below.

## Between the rounds

- **LO, fewer draw calls (FR-270..FR-274).** Houses with panes or fences now hide what is behind them, low things end earlier, the wood on the mound and the roof parts have simple far versions, a house throws its shadow with one or two pieces instead of dozens. Measured in the player over 60 views: draw calls -54 %, triangles -21 %. A third of the gain was the budget of round 2. The first version made the build 100 MB larger; FIX7 took that back (development build 1041 -> 904 MB; FR-420 on).
- **CN, the café at night (FR-260..FR-266).** Open and lit until 22:00, then dark; both states have their own baked light in one scene. Cost: a second night bake (about 35 minutes), about 17 MB in the build.

## Round 2

### P1: light (FR-290..FR-294)
- **Before:** hard moon shadows and red knife edges on the walls, pools like discs, shrine and doll shops black.
- **Now:** soft light of the sky from two sides; lamp pools run out softly; 18 small lamps whose source one can see: paper lanterns at the shrine, round lamps under the canopy of the plaza, a bulb at two doll shops, a lamp on a railway cabinet.
- **Left out:** light from house windows on the ground: at most 3 of 255, nobody would see it.
- **Cost:** 3,742 triangles in all; at most +0.6 % triangles and +1.4 % draw calls in a view; two lights less that are computed while playing.

### P2: ground (FR-300..FR-305)
- **Before:** the road read as cloth under the lamps, hard flakes in the stop lines, flat borders.
- **Now:** asphalt with stones that shine one by one under a lamp, paint that wears off over the high stones first, lids and gutters in several casts, low heaps of gravel and leaves with tufts of grass at the borders, broken stone in the track bed, uneven granite setts on the plaza.
- **Left out:** deeper relief by a second texture (too costly); oil spots as extra pieces (the wear map has them).
- **Cost:** triangles of the ground -19 %; shader a little cheaper than before.

### P3: buildings (FR-310..FR-318)
- **Before:** shop doors and house doors were black holes, dolls had few corners, the store was a picture.
- **Now:** eight kinds of doors in porches up to 0.95 m deep, a hall light behind 87 of 309; a convenience store one can look into; dolls that hold at one metre; things on window sills; brick-pattern siding on 31 houses; notices and locks on shutters. The estate agent has a new name, because the old one was a real company.
- **Left out:** nothing planned; four tests of the coarse bake have to be looked at again on the full one.
- **Cost:** triangles +1.5 % on average, +3.1 % and +2.4 % in the two views that look at dolls (over the limit of 2 %, accepted); draw calls -15.6 %, because 31 plain paints are one material now.

### P4: street things (FR-320..FR-324)
- **Before:** drinks machines were burnt white, poles were sticks.
- **Now:** machines with thirty real bottles behind the pane; poles with transformers, switch boxes, thick phone cables and adverts; dirt and chipped edges on everything that stands still; water bottles against cats, buckets, boxes and umbrella stands at walls; one bent bay in the railing by the mound.
- **Left out:** nothing planned.
- **Cost:** triangles -1.3 % and draw calls -2.3 % on average, worst view +2.1 %.

### P5: vehicles and people (FR-330..FR-336)
- **Before:** drivers were capsule dolls, the bus was black inside although its lamps shone.
- **Now:** seven people in thirteen poses with faces, hands on the wheel and folds in their clothes; bus lamps that light seats and passengers; invented number plates; lamps with a core; rain visors, wipers, stickers; readable dials and pay screen; the player's own hands close round the bars.
- **Left out:** people that walk or breathe (too costly on a dozen vehicles).
- **Cost:** a car about +3,000 triangles and no draw call, the taxi 18,176 -> 25,502, the bus 20,135 -> 52,920; +5.7 MB textures.

### P6: plants and shrine (FR-340..FR-344)
- **Before:** the shrine was a few boxes, its steps hung in the air; green ended where the light began.
- **Now:** a small old shrine with worn steps, torii, straw rope, curved copper roof, lanterns and stones; its outline stands against the dusk; tufts, climbers and shrubs where the lamps are; five garden trees beside lamps, two in bloom.
- **Left out:** a hall one can look into; gravel as geometry; more trees on the plaza (P1's lamps do more).
- **Cost:** plants 322,043 -> 334,103 triangles; views +0.4 % on average, `st_junction` +3.4 % (over the limit, accepted); textures +0.

### P7: café (FR-350..FR-358)
- **Before:** no crisp lamp in any polished thing, a bare kitchen and yard, a street lamp that painted the wall.
- **Now:** lamps mirror in lacquer, brass, steel and in the window panes; kitchen, staff room and yard look used; shelves with cups and beans; half a curtain in the shop window; the closed café has three narrow stripes of street light.
- **Left out:** damp stains on the yard wall: they came out as black slabs, the cause was not found.
- **Cost:** +1.0 to +13.6 % triangles inside (over the limit in the small back rooms, far below the street views), draw calls -7.0 to +0.2 %, +1.2 MB. The shop window reached 57 of 60 in the lab.

### P8: stations and train (FR-360..FR-367)
- **Before:** flat platforms, benches as boards, plain taxi ranks, a violet and green patch at the gates of Higashi-Iwatsuki.
- **Now:** a drawn track bed with sleepers, rust and oil; a proper platform edge; folded roofs with tubes in groups, half of them off at night; moulded seats; tiled walls; lit name boards; round train fronts; plazas with houses, trees and a bike park.
- **Left out:** single sleepers along the whole line, 800 window panes, brighter tubes at night (the platforms were twice as bright), moulded seats in trains one only sees, shops one could look into at Higashi.
- **Cost:** triangles 196,900 -> 152,500 (-23 %), +4.2 MB textures. The stations are 9 to 35 % brighter than in round 1.

### P9: screen (FR-370..FR-378)
- **Before:** the title picture had fallen back to a street without the café; menus and phone looked like a prototype.
- **Now:** the title shows the café from the pavement opposite; menus with clear focus and quieter values; save pictures on the load page; the phone has metal, glass and app icons; eleven new pictures in the feed; a cleaner map; papers with folds and worn print.
- **Left out:** a live mirror in the phone's glass (two drawn lights instead).
- **Cost:** about +7 MB textures, nothing in the world. **Weak:** a signal mast and a pole still stand in the title picture.

### P10: small life (FR-380..FR-389)
- **Before:** nothing in the town moved but leaves and cars.
- **Now:** banners and washing in the wind; midges and moths at lamps and machines; a gecko that walks a few centimetres; an old tube that stutters now and then; dripping hoses; curtain, fan and steam at the noodle shop; television light behind three curtains; five bats at dusk. It stands still in pause and in the menu; the tube is steady with "Reduce screen effects".
- **Left out:** crows (too small to see at 80 m), wind chimes and an insect lamp (nothing without a sound), cobwebs, a breathing curtain (reads as a person).
- **Cost:** +0.28 % triangles, +0.6 % draw calls, no lamp.

### Put together
- Everything together was counted once, at the end: see "The finished town" below. What had to be repaired between the packages: FR-508, FR-509 and `FIX1` to `FIX7` in `../packages/`.

Votes: the packages of this round were not voted on one by one. The judges saw the finished pictures, everything together: "Blind votes" below.

## Round 3

(Q1 to Q8 are packages here, not the questions of HUMAN_TODO.md.) The critic's sentence for this round: a lamp that lights a room but not its own window frame reads as a sticker. Most of the work went into what stands beside a light, and into places where one stops and looks.

### Q1: houses and layout (FR-430..FR-439)
- **Before:** black walls with lit windows that looked pasted on. One could climb over the flat roofs into closed yards and not get out again.
- **Now:** 211 lit windows near the two walks light the wall round them; six more lamps on dark house walls; parapets and rails close the way over the roofs, and a new check (`check_ways_back.py`) looks for such traps; shop lettering keeps its shape; a shoe cupboard behind the glass of house doors; the car at the bend of the lane is gone.
- **Left out:** at night the light round the windows does nothing for `li_home`: the wall there is true black, and black stays black.
- **Cost:** houses +0.4 % triangles, at most 13 draw calls in the whole town, 0 MB. The light round the windows needs no bake, the six lamps do.

### Q2: glass, sky, goods, phone box (FR-440..FR-444)
- **Before:** a pale block hung in the lit phone box; the night sky was an even grey; the glass hall on the plaza was empty; the same cat sat in many windows.
- **Now:** a green card telephone with keys, slot and handset, shelf and books (to look at only, it has no function); broken cloud lit from below by the towns, at the same mean brightness; a furnished glass hall with half of its lamps off at night; 14 cats instead of 24, at least 21 m apart; the shelves of the convenience store hold blocks of equal packs.
- **Left out:** the moon stays as it was.
- **Cost:** 530 triangles in the phone box, else none; 0 MB; a few more steps in the shader of the hall's glass.

### Q3: mound, plants, railway wall, plaza (FR-450..FR-457)
- **Before:** the track bed and the rails were not visible at all: their faces looked down since the first build of the town, and Blender does not show that. The same was true for 89 timbers of the shrine and 122 stones. A 66 m wall by the railway was bare, shrubs grew through gates.
- **Now:** all of it is turned the right way round and the generators check it; the wall has pipes, ivy, a torn bill, a plate and a drain in three groups; the fence is damaged in three places; leaves, chewing gum and a group of benches on the plaza; the lamp under the willow; no shrub in a gate, no grass on a gutter lid.
- **Left out:** a third dark hollow at the edge of the wood; the two that were opened gain little.
- **Cost:** mound 5,319 -> 6,015 triangles, trees 152,453 -> 154,698, walls and edges together +855, weeds 2,380 fewer; 0 MB; at most 7 draw calls.

### Q4: vehicles and people (FR-460..FR-466)
- **Before:** from the saddle one saw into the open ends of one's own arms and legs; the elbow of one bus passenger went through the wall and the shins of another through the floor; a post as wide as a window stood beside the seat in the bus; car paint was even and clean.
- **Now:** arms and legs are closed at both ends; since package `r5arms` (FR-520 to FR-523) each arm has three parts: the hand turns with the bar, forearm and upper arm follow it, the shoulder stays behind the eye at every bar angle. All bus passengers sit inside; posts of 6 cm in the right place; dirt on the paint and a line of street lamps along the shoulder of a car; the bats fly above the roofs.
- **Left out:** a body for the player; water marks on the glass; an inspection sticker.
- **Cost:** own bike 7,569 -> 10,563 triangles, scooter 7,401 -> 9,408, other bicycles 6,873 -> 8,571, bus unchanged; 0 MB; 4 draw calls more while riding, none when parked.
- **How the arms went:** Q4 closed the ends but left the arm in one piece, so with the bar turned the outer sleeve lay loose in the picture (found in review round 5, R5V-1). `../packages/r5arms_result.md` has the repair with numbers. Left as it is (FR-522): in a fast bend, looking far into the bend, the sleeve end shows from 25 degrees below the horizon; at full lock the hand touches the raised knee.

### Q5: the view from the train, signs (FR-470..FR-475)
- **Before:** four round trees and a flat band passed by for the whole ride. The printed timetables did not match the trains.
- **Now:** 44 pictures, rendered from the town's own houses, lamps and trees, in three depths that move at their own speed; a picture comes back only after 3 km. Timetables show the real trains. Smaller, worn name boards. Own screens for the ticket machines that are out of order or asleep.
- **Left out / weak:** the right side is darker than the left. Nobody has watched it move yet, it was judged on still pictures.
- **Cost:** the same texture memory, five more flat pictures beside the train, more see-through layers in the window.

### Q6: stations (FR-480..FR-488)
- **Before:** a strip of sky under the fences, patches of sun in places without sun, drinks machines and plazas that looked poorer than the town.
- **Now:** the gap is closed; own shapes for evening and night; the light of the sky is baked; machines, cars, trees and bicycles are those of the town; shops at Higashi-Iwatsuki have a room behind the glass; the platforms are back at the brightness of round 1; one ticket machine works in each station.
- **Left out:** nothing planned. All pictures come from quick bakes.
- **Cost:** triangles a little lower, draw calls higher (see "Accepted over the limit"), one more texture of 1024 x 512.

### Q7: café (FR-490..FR-497)
- **Before:** the closed front was one flat grey plate, the upper floor a bare box, the yard at night black.
- **Now:** three roller curtains between posts; upper floor with pipes, an air conditioner, cables, curtains and stains; the lamp over the back door burns on after closing; rounder glass globes and cups; a quieter pavement; in the closed café at night the lamps by the switches burn at two thirds of their evening strength.
- **Left out:** light under the edge of the bar; single slats as geometry.
- **Cost:** front 68 -> 1,000 triangles, upper floor 1,350, new things in the room 6,750; 0 MB; 3 draw calls.

### Q8: code (FR-500..FR-507)
- **Seen by the player:** far kerbs and gutters keep their texture in the built game (computed for one gutter: 17.7 % of the pixels were wrong, 0.8 % now); window panes keep the glint of the sun; cars no longer drive through each other beside a standing bus; the feed on the phone has a shade at its top edge.
- **Not seen:** every scene says what kind of bake it has, and the checks refuse a trial bake.
- **Cost:** none in the picture.

### Put together
- **Brightness (FR-508).** With everything merged, quick bakes gave 24.55 of 255 as the mean of the two evening walks (target 23.5) and 12.56 at night (target 12.5). The evening sky went from 0.76 to 0.69 (0.65 since the first full bake, FR-611), the street lanterns from 1.9 to 1.7, the light round lit windows from 24 to 14 in the evening, with a tint that takes the red of the dusk out of it (built anew since then: FR-562, FR-619). The night stays.
- **The willow (FR-509).** Its lamp burnt out the ring of flowers and left the tree black. It is a spot from below now.
- The walks and the count of the finished town: "The finished town" below.

Votes: the packages of this round were not voted on one by one. The judges saw the finished pictures, everything together: "Blind votes" below.

### Repairs of review round 5 that one can see
東岩槻 has its own area map and route map instead of those of 岩槻 (FR-526); the display on the train says 柏方面 (FR-528); the plate in the telephone box names the museum (FR-533); the furniture in the glass hall no longer frays when seen from close by (FR-534); lamps that are turned on in the closed café glow as strongly as in the open one (FR-532); 22 props no longer stand in each other, among them the bicycles in the racks of the plaza (FR-540, FR-541).

## Picture check before the final light

Seven critics looked at the merged town, evening, night and day, on a coarse trial bake: 55 points, 20 of severity 2, 28 of 3 and 7 of 4 (`../checks/C4_*.json`; letter A = evening walk, B = night walk, C = plants and ground in the evening, D = streets in the evening, E = café, F = night, G = day). What the critics named most often: black scraps of weeds on lit ground, shrubs in neon green, light that burns out a gable or the foot of the willow, block paving that lost its joints, a sky without a sun by day.

| Package (`r4/<name>_result.md`) | Works on | What changed |
|---|---|---|
| `c4probe` | light of the weeds, shrubs and machine backs (probes) | Weeds in a lamp pool are lit: black ones among the brightest places 22 % -> 0 % (computed). One light volume per cell of plants, with a layer near the soil, so a shrub is no longer lit as one piece. Three of eight machines at a wall keep their glowing backs. All pictures before this had been taken without filled light volumes (FR-550 to FR-554) |
| `c4plants` | colour and places of shrubs, ivy, tufts and leaves | 49 clumps of weeds stood on the bar of the guard rail: gone. Garden shrubs 61 -> 32, lower, none before a front door or lit window; greens less loud; no leaves across the shrine steps; no tree before the pedestrian signal; leaves along the drain of the plaza (FR-555 to FR-561) |
| `c4houses` | light round windows, sign backs, poles, wires, doors | Light round windows is added to the wall, no longer multiplied (`walk_005` strip 168/137/81 -> 78/62/44), smaller round small windows. Stop sign, folding boards and timetables are no longer black. Poles are one shaft. No cable on glass or signs (FR-562 to FR-567) |
| `c4ground` | paving, lids, borders, front of the plaza | Block paving has its joints back, calm in the distance; 1043 m² of bare base plate at the foot of houses closed; readable hydrant lids; second bench group and worn setts on the plaza (FR-570 to FR-575) |
| `c4lamps` | willow, gable, single lamps | The willow stands in the light instead of its bark burning (171 -> 73 of 255); the gable lamp no longer beats the street lamp; new small lamps at the town map, the foot of the mound and under the canopy of the store; two lost door lamps are back for good; less dirt on the vans (FR-576 to FR-582) |
| `c4cafe` | windows of the upper floor, fridge, stand sign, mirrors, back door | No dim rectangles on the walls; fridge the right way round; stand sign can be read; back door green inside, neutral outside; lamp mirrors thin, and gone by day; telephone, sugar pots and cup stacks modelled again (FR-583 to FR-589) |
| `c4sky` | sky and shade by day, horizon at the edge of the world | By day the sun stands where the light comes from; brighter summer sky; shade lit by the road's bounce; no evening windows at noon. Low edge of the town along the horizon and 15 houses behind the plaza at all times (FR-591 to FR-597) |

## Second picture check, on the light itself (2026-12-24)

After the first full bake of the evening five critics looked at 50 views and both evening walks (`../checks/C5_*.json`); three more at night and day on a coarse bake (`../checks/C6_*.json`). 39 points, none of severity 1. Their marks out of 10, before the whole work and now: evening walk 4 -> 7.5, evening streets 4 -> 7.5, plants 2.5 -> 7.5, café 3.5 -> 8.5, night walks 4 -> 8.5, night views 3 -> 8.5, day 4 -> 8. A mark is the opinion of one judge who saw both sets, not a measurement.

| Package (`r5/`, `r6/<name>_result.md`) | Works on | What changed |
|---|---|---|
| `c5glass` | dark and lit windows, the mound wall | A dark window was a blank sheet of sky; now the curtain or room behind it shows, one pane in seven catches the sky. The light of a lit window hangs under it instead of framing it. The mound wall is board-formed concrete without a 4 m repeat (FR-618 to FR-621) |
| `c5lamps` | dark corners | The shrine lantern no longer cuts a round arch out of the house wall; lamps over a painted sign at the first crossing, between two plaza benches and in an open hall (FR-623 to FR-628) |
| `c5fence` | railway fence, light leaks, cracks in the ground | Silver-grey boards instead of near black; light no longer leaks between pieces of the light page (about 196 m² of wall); soil closes cracks (FR-612 to FR-616) |
| `c5cafe` | clocks, menu boards, back rooms | Four round wall clocks show the time of the game; menu boards readable from the queue; kitchen and staff room at their planned level (FR-629 to FR-635) |
| `c5plants` | tufts, ivy, shrine steps | Grass at the kerb takes the light of its ground; ferns hide a black stone; ivy in the green of the other plants (FR-636 to FR-640) |
| `c6cafe` | the closed café | The black staff-room door is lit from its own side; hands behind the bar are lit from the bar; the exit sign can be read (FR-641 to FR-645) |
| `c6street`, `c6houses` | light on poles, ground strips, signs, window frames | Finer light on poles; signs in one plane without a dark box; no frame lit twice (FR-647 to FR-656) |
| lead | day, brightness | No glare of the sun disc in the shade, leaves brighter in the sun, café by day lit from its windows (FR-657 to FR-660); evening sky 0.69 -> 0.65 (FR-611) |

**Third look, on the last full bake of the evening** (`../checks/C7_*.json`): of the repaired points one had got worse, the back of the drinks machine at the plaza, and it is repaired without a bake (FR-661). Eight small new points, one of them repaired, seven accepted. Both evening walks together 23.48 of 255 (22.42 and 24.55; target 23.5 ± 0.5).

**Night, on its last full bake** (`../checks/C7_nightwalk.json`, `C7_nightviews.json`, `C7_cafenight.json`): streets 9, views from outside 9, closed café 9 out of 10 (3 to 4 before the work). All small points are accepted, with reasons in the ledger; the grass tuft has a finer picture (FR-697). Both night walks together 12.72 of 255 (12.19 and 13.24; target 12.5 ± 0.5).

**Day, on its full bake** (`../checks/C7_day.json`): 8.5 out of 10 (4 before the work). Sunlit paving of the plaza 239 -> 220 of 255, pure white there 15.6 % -> 0.3 %.

**The open café at night** (`../checks/C8_cafeopen.json`): 8.0. Its ceilings were twice as bright as in the evening, because Unity counts the bounce factor of a lamp to the power 2.2: repaired (FR-750).

## Stations and train, on the light itself (2026-12-24)

Three critics (`../checks/C7_iwatsuki.json`, `C7_higashi.json`, `C7_train.json`) on the first full bake of the four station scenes and the two train scenes: train 8, both stations 6.5 out of 10.

| Package (`r7/<name>_result.md`) | Works on | What changed |
|---|---|---|
| `c7iwa` | Iwatsuki station, ground of both plazas | No dark band under a track sign and no 10 m without a lamp on the platforms; the hall's light ends softly on the plaza instead of in a straight edge; asphalt and paving with wear, gutters, tactile path; bicycles, trees, two parked cars, telephone box, post box; the bike park is lit to its back row; the station's name reads as white letters on an even sign (FR-670 to FR-678) |
| `c7hig` | Higashi-Iwatsuki | Houses, streets and fences around the station are dark at night as they should be; tiles, blinds, goods and windows repaired (FR-680 to FR-689) |
| `c7train` | the train, the ride | A car takes the light of the place it stands at, along its whole length, and no longer one brightness per car; lit cars throw light on the platform through doors and windows; round grip rings; the screens over the doors are free; no pale houses in the night scenery (FR-690 to FR-696) |

On their new light (`../checks/C8_iwatsuki.json`, `C8_higashi.json`, `C8_train.json`): both stations 8.0, train 8.5.

## Blind votes

Each judge got the pairs in an own order, old and new left or right by chance, without a word that one is newer. Views: every fixed camera of evening and night that both sets have (79). All votes with their reasons: [blind_votes.json](blind_votes.json).

| Comparison | Votes for the final picture | For the other | No difference | Views won by at least two of three |
|---|---|---|---|---|
| the game before this phase | 237 of 237 | 0 | 0 | 79 of 79 |
| the same, by day (17 views, three more judges) | 51 of 51 | 0 | 0 | 17 of 17 |
| after graphics round 1 | 223 of 237 | 9 | 5 | 76 of 79 |
| the game before this phase, both stations and the train (28 views, three more judges) | 84 of 84 | 0 | 0 | 28 of 28 |

- What decided most often, in the judges' words: light that comes from a visible lamp and falls off into real dark, worn surfaces, real things behind the windows; against flat even light, blank glowing windows and a see-through giant building in the sky.
- The three views that did not win against round 1: the sofa corner (three times no difference) and a booth table (one vote each way, one no difference) of the café, and `st_pref2_long` at night, where a tree now has full leaves and hides the lit entrance behind it. The last one is a loss in this one view; it is accepted, because the fuller trees won most of the other views they stand in.
- What the judges criticise in the new pictures: at night some foregrounds sink to plain black, and some light pools on the road have no lamp in view.
- They are models, not players, and several views show the same place. The owner's eye decides (HUMAN_TODO part 1).

## Round 8: what the judges named (2026-12-24)

A fault that three judges name without knowing of each other is a fault. The list with the number of judges: `../checks/J8_judges.json`; what became of each: `../LEDGER.md` (J8-1 to J8-33).

| Package (`r8/<name>_result.md`) | Works on | What changed |
|---|---|---|
| `c8light` | light outside | The willow is lit from the ground up, no hard wedge; the lamp at the mound foot hangs where one sees it; soft rims for the pools near the player and on the retaining wall; barrier and sign of the level crossing can be read; a lamp by the bench on the plaza at night; parked cars no longer take the colour of a door lamp (FR-700 to FR-709) |
| `c8street` | things and walls outside | No blue wheel stops; stones of the shrine at their true size; pipe, cable, streaks and ivy on the big house wall at the shrine; the net of the scaffold is a net; names on long sign bands; a slab under the drinks machines (FR-710 to FR-718) |
| `c8cafe` | café | No petals on the floor under the ceiling spots; the green and the purple stain are gone; the coin changer has details; one lamp by the staff door is dead (FR-720 to FR-728) |
| `c8day` | day, marks on walls | Marks on walls lie in the shade like the wall; broken render with depth; clouds with shape instead of white; heaps of leaves; weeds less yellow (FR-730 to FR-736) |
| `c8rail` | stations, trains, bark | No light probe inside solid things (a black drinks machine stood in the hall); the standing train is as bright inside as during the ride; bark with ridges for every tree, in the town too (FR-740 to FR-749) |
| lead | café, walls | Bounce of the open café (FR-750, FR-751), wall mark without a straight side (FR-752) |

**The bake after round 8** (2026-12-24, all nine scenes, walks evening 23.24, night 12.42). Eight fresh critics, each with the full pictures of one place, all accept it: evening 8.7, night 8.6, day 8.0, café in the evening and by day 8.5, café at night 8.8, Iwatsuki station 8.5, Higashi-Iwatsuki 8.5, train 9.0 of 10 (`../checks/C9_*.json`). What the day critic found was repaired after its pictures: the wall marks have a shader of their own (FR-755), the leaf drift is looser (FR-753, FR-756).

Three blind judges saw the 52 views in which round 8 changed something, beside the bake before it:

| Views | Votes for round 8 | For the bake before | No difference | Won by at least two of three | Lost |
|---|---|---|---|---|---|
| town and café, stations without a train (42) | 75 of 126 | 16 | 35 | 26 | 5 |
| stations with a train (10) | 4 of 30 | 26 | 0 | 0 | 10 |

- **The train was a mistake of this round, and it is repaired.** FR-747 took more than half of the glow out of the standing car, to match the car of the ride. From the platform it then looked switched off with its doors open. Walls, doors and seats are nearly back, the ceiling stays below its tubes (FR-757).
- Two views of the retaining wall by the railway (`spawn_mound` in the evening and at night, `li_lamp` at night) lost: the lamp there no longer lights the ivy and the leaves above it. That was on purpose, after earlier judges had named glowing leaves; it stays.
- `gr_plaza_trees` by day lost because of the brown mat of leaves: repaired after these pictures (FR-756). `in_kitchen` lost over the shine of one pan.
- What won most clearly: light only where a lamp explains it (no coloured patches on floors, no glowing car or shop strip), machines that stand on a base, wear and pipes on the bare house walls, clouds that are not burnt out.

## The finished town (2026-12-24)

- Walks on the last full bakes: evening 21.89 and 24.58, mean 23.24 (23.5 +- 0.5); night 11.62 and 13.21, mean 12.42 (12.5 +- 0.5).
- Textures of the town 281.7 MB (limit 290).
- **What it costs to draw** (`Tools/game/render_census.sh`, Linux player, evening, 8 places with 8 directions each): mean 4,472 draw calls, 1.85 M triangles, 265 shadow casters. Against the count after round 1 (63 views counted both times): draw calls 14,976 -> 4,525 (-70 %), triangles 4.53 M -> 1.87 M (-59 %), shadow casters 8,001 -> 268 (-97 %), and no view is heavier than then. The heaviest view is still the station plaza looking west (`plaza_270`: 43,516 -> 21,841 draw calls, 11.6 M -> 8.4 M triangles). Counts, not frame rate: this machine has no graphics card, so `render_census.bat` and `perf_walk.bat` on Windows have to show it

## Accepted over the limit

Every package had +2 % triangles per view. Over it, with the reason in its result file: P3 (two doll views), P6 (`st_junction` with occlusion data), P7 (small back rooms of the café), P8 (views without track, seats of the car one rides in), P10 (`scaffold_near` +2.3 %).

Round 3: Q6, the station of Higashi-Iwatsuki in the evening. Draw calls: `north_plaza` 432 -> 478 (+11 %), `paid_concourse` 310 -> 338 (+9 %), `island_train` 695 -> 723 (+4 %); triangles are lower than before. Accepted, nothing is cut: the plaza has shops, trees and bicycles for it, and a street view costs more than twice as much (`noodle`: 1,608 draw calls in round 2).

## Proposals that need the owner

From the critics of round 1 (`r1/critic_light.json`, `r1/critic_ground.json`); none of these is built, because each breaks a rule or a decision.

- **A damp road after a shower:** long reflections of lamps and signs. The strongest single change that is still possible, but it changes the weather of the story.
- **Less even base light outdoors:** deeper dark between the lamps. It leaves the report's value (0.158, 0.162, 0.165).
- **Real mirror images of the lanterns on the plaza floor:** needs a reflection probe outdoors, which FR-86 rules out in the evening and at night.

The fourth proposal, a small lamp at the shrine, was built in round 2 (FR-292).
