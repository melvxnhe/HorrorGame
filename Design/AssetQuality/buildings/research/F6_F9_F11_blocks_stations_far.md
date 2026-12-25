# F6 blocks, F9 far town and landmarks, F11 stations: what is really there, what the game shows, what to build

Research of 2026-12-25. Marks: **[S..]** source in section 9; **[P]** measured by me on the public 3D city model of the ward (LOD2.1, 2025, CC BY, for measuring only) [S1]; **[M]** measured or counted by me on a photograph;
**[G]** measured in the generator, the layout or a game picture; **[E]** estimate or guess, check before you rely on it. Lengths in mm where no unit stands, otherwise m. Photographs are in `/home/user/bq/ref/F6`, `F9`, `F11`
(names in `code`); they are for looking only. What survives the filter is in `F2_F3_walls_roofs.md` section 1; this file uses its numbers (935 px per metre at 1 m, 2 px for stable geometry). Windows, doors and fittings in general: `F4_F8_openings_fittings.md`.

## 0. The ten findings that decide the work
1. **The far town is too high, too flat and too dark.** Real roofs: 60 % pitched, 33 % flat, 7 % mixed; the second row across the railway is 87 % one and two storeys [P]. Ours: 39 % flat or shed, 11 one-storey buildings of 839, and `backdrop_kit.plan()` raises 60 of the 444
   houses of the second row to 4 to 6 storeys, so 14 % of the backdrop has four storeys or more (real: 4 %) [G]. From the camera of `Day/st_backdrop_row` the real skyline stands 9 to 16 degrees high; ours 10 to 23 [P, G].
2. **The bell tower is a different building.** Real: a tall skirt of weathered boards that flares out to the ground (袴腰), four posts, a square pyramid roof with a tile finial. Ours: an open frame with a platform, a railing and a hip roof with a ridge.
3. **岩槻 station is a different building, twice.** Real (2016): a 69 m long, stepped white storehouse with dark tile-form metal roofs. In the station scene we have one stair mouth with a gable and a big lit sign; in the town a glass bridge with white towers that never existed.
4. **The inside of 岩槻 is another decade.** Real: cream panels, dark grey dado, dark strip ceiling with small downlights, floor in two greys. Ours: green-glazed brick tiles, navy band, bright ceiling panels in rows.
5. **東岩槻 is white panels with a gold line and stepped little gables**; ours is a black hipped hood with a lit box sign over a stair between plain smooth walls (pink only from the dusk light).
6. **The museum is two offset tiled gables up to 14.2 m over board-marked concrete**; ours is a 45 x 45 m louvred box with a hip ring at 7 m.
7. **Our scaffold is a drawing of a scaffold.** No braces, transoms, planks, jacks, sole boards, wall ties, toe boards or stair; the net is a random patch per bay. Real nets close the whole face, tight, with a seam every 1.8 m.
8. **Real flats are horizontal.** On the front, each storey is about 45 % closed parapet, 45 % dark slot, 10 % slab edge [M `iw_08`]. This is exactly what the filter keeps. Windows are a minor matter: from the street you see their upper third.
9. **Every tiled block has a joint net**: level at each floor, upright every 3 to 4 m, 20 wide [S3, S5]. It is the one tile detail that is still seen at 15 to 25 m. Ours has none.
10. **Lit flats are irregular in colour and share, lit corridors are perfectly regular.** At 22:17 about 40 % of the living-room windows of a real block show some light, 22 % are bright, and each lit room paints a thin bright line on the slab above [M `night_apart`]. Ours has equal yellow stamps and no corridor lamps.

## 1. F6 Blocks of flats
### 1.1 Which kinds stand in the ward
Blocks of flats in the detailed part of the model: 58; two storeys 33, three 17; footprint p10/50/90 72 / 132 / 390 m2; half have flat roofs [P]. Within 400 m of the walk there are 1,262 buildings: 22 with four storeys, 7 with five, 3 with six, 5 higher [P].
So the normal block is small. Listings of flats in the ward (age and size printed there, photographs looked at) [S2]:

| Photo | Built about | What it is | What makes it recognisable |
|---|---|---|---|
| `iw_08` | 2009 | 5 st, 2 rooms + living, 57 m2 | two browns of small tile, end wall split by an upright plain strip with one window per floor, white fins every second flat, open stair tower at the end, tiled parapets with a smoked-glass gap per flat |
| `iw_04` | 2013 | 3 st, 59 m2 | taupe tile, thick flat roof slab that sticks out over the top balconies, plain bands above and below the tiled parapet |
| `iw_18` | 2016 | 4 st | two greys of tile with a straight upright change, joint net clearly visible, vent hoods, open corridor with round ceiling lamps **that are on by day** |
| `iw_06` | 2010 | 2 st, 57 m2 | brick-look tile on long parapets, one-pitch roof slab with a white edge |
| `iw_28` | 1996 | 3 st, 2 rooms, 46 m2 | grey siding with dark blue bands at floor level, low gable with a shaped top, tall narrow windows in the end wall, downpipe every 2 flats |
| `iw_11` | 2002 | 2 st, 63 m2 | mixed brick tile, round arches, green stair |
| `iw_26` | 1986 | 2 st prefab, 39 m2 | white panels, **screen walls that stand 0.9 m out between the flats**, blue roof edge, blue parapet plates, steel stair on the end wall |
| `iw_16` | 1990 | 2 st, 1 room, 27 m2 | cream render, red pantiles, brown timber-look rails on posts, two wings with an open stair between them |
| `iw_12` | 1997 | 2 st, 3 rooms, 53 m2 | dark grey siding, balcony hung on own posts with a clear plastic roof, washing on both floors, outdoor pipes |
| `iw_23` | 1993 | 2 st, 40 m2 | pale green siding below, white above, bays with small roofs, lattice on the balcony |
| `iw_25` | 1999 | 2 st, 1 room, 25 m2 | beige siding, hip roof with wide eaves, 2 AC units per flat stacked in white frames, stair in a boxed porch, name plate on the corner |
| `mutsumi` (Tokyo) | 1970s [E] | 2 st over a shop | dark brown tile face taken 1 m above the roof, stucco behind it, **rusty steel stair**, four rusty letter boxes, name board |

Colours [M], sRGB as photographed: tile brown ad9276 with parapet 9d8366, plain strip bbaa90, white fin dbd4c7 (`iw_08`); tile dark 5c5856 against light 696a6c in shade (`iw_18`); taupe 504848 (`iw_04`); siding grey 676974 (`iw_12`), beige bebeb4 (`iw_25`), white c7c7c7 with blue 20497b (`iw_26`),
cream f1ede1 with rails 8a7e78 (`iw_16`), pale green d5d7c8 (`iw_23`), old brown tile 685d4f with stucco 907d63 (`mutsumi`). **None of the 12 is plain brick red** (`iw_11` is a tan and red-brown mix). Browns, taupes, greys and creams are the rule.

### 1.2 Front (balcony) side, concrete block of three to five storeys
| Part | Size | Source |
|---|---|---|
| Storey height | 2,850 public housing drawing; ours 2.87 to 3.0 is right | [S3 AE-106] |
| Width of one flat | family flat 6.4 to 6.7 m (drawing bay 6.7 m); 2 rooms 5.0 to 5.5 m; one room 2.9 to 3.3 m | [S3 AE-102, scaled]; rest from floor area / 8.5 m depth [E] |
| Parapet | wall 120 + 15 + 15 = **150 thick, top 1,200 above the floor** (never under 1,100), with a 10 to 15 slope inwards on top; seen from outside 1,390 with the slab edge of 190 | [S3 AE-401, AE-501] |
| Parapet with rail | wall 1,080 + metal top rail to 1,200 on short posts, 100 to 120 of air between | [S3 AE-501] |
| Bar railing | bars with at most 110 clear, posts 1,000 to 1,200 apart [E] | [S3] |
| Glass or panel gap | one opening per flat, 0.6 to 0.9 wide, full parapet height, dark frame, smoked or milk glass | [M `iw_08`, `iw_04`] |
| Slab edge | 190 high, drip groove 20 wide x 10 deep, 50 back from the edge | [S3] |
| Partition between flats | aluminium frame 1,800 high, up to 1,100 wide, two boards of 750, 5 thick, white or cream, on an 80 x 80 concrete kerb; so **100 to 250 open below, about 750 above** [E for the split]; a notice 400 x 150 on the lower board | [S3 AE-502] |
| Escape hatch | 600 x 600 in the slab, folding ladder under it, stainless rim; seen from below as a square | [S3 AE-512] |
| Drying pole arms | on the parapet or hanging 530 to 1,000 from the slab, arm 300 to 500 out; at the block's end they stand up at an angle (`iw_08`: dark arms on every floor) | [S3 AE-503], [M] |
| Downpipe | 75 to 100 round, passes through the slabs at the partition, **looks like a thin column from the street** | [S3 AE-611], [M `iw_08`] |
| Outdoor unit | about 950 x 600 in the drawing; on the slab it is hidden by a closed parapet and seen whole behind bars; from the street one sees it hung from the slab, on wall brackets (`iw_16`) or stacked in a frame on the ground (`iw_25`) | [S3 AE-403], [M] |
| Fin or frame | white pier 0.4 to 0.6 wide in front of every second party wall, full height | [M `iw_08`] |
| Window band behind | 1.8 x 1.8 to 2.0 sliding door + one 1.2 to 1.6 window per flat; from 15 m at eye height **only the top 0.5 to 0.8 m shows above the parapet** on the first floor up | geometry |

**Proportion rule for the builder** [M `iw_08`, `iw_04`]: of one storey 0.42 to 0.47 is parapet, 0.08 to 0.12 plain band or slab, 0.42 to 0.48 dark slot. The slot must be really 1.2 m deep, with the underside of the slab lit from the ground (day: warm grey, lighter than the wall in the slot).

### 1.3 Back (corridor) side
| Part | Size | Source |
|---|---|---|
| Corridor | clear 1.2 m at least (one-sided); drawing 1.35 m | code [E, from memory]; [S3 AE-102, scaled] |
| Corridor parapet | as the balcony: 150 thick, 1,200 high, gap of 110 with a downpipe recess of 600 x 450 at every second column | [S3 AE-401] |
| Entrance door | 0.83 to 0.85 x 2.0 steel, lever, peephole, slot or none, number plate; colour one per block: brown, beige, dark green, navy | [S3, scaled]; colour [E] |
| Meter closet | **double steel door 1.66 x 1.96** beside the entrance in family flats, gas meter and water heater inside; small flats: one door 0.6 x 1.9 | [S3 AE-102, scaled]; small [E] |
| Window to the corridor | 1.56 x 1.03 behind an aluminium grille; small flats 0.6 to 0.9 x 0.9 with a grille | [S3, scaled]; [E] |
| AC niche | under that window, unit 0.95 x 0.6, own floor drain across the corridor | [S3 AE-102, AE-403] |
| Corridor lamp | round or square ceiling lamp 0.25 to 0.35, **one per flat or per 3 to 4 m, all alike, on from dusk to dawn** (`iw_18`: on by day) | [M] |
| Floor | grey vinyl sheet, gutter 100 to 150 wide along the parapet | [S3] |

Order along one family flat of 6.7 m, seen from outside: closet door 1.66, window 1.56, door 0.83, window 1.56, wall 1.1. For a one-room flat of 3.1 m: door 0.85, closet door 0.6, window 0.7, wall 0.95. Doors of neighbours are often mirrored, so two doors stand together and two windows stand together: this rhythm of pairs is missing in ours.

### 1.4 Stairs
- **Concrete stair** at the end or in the middle, open to the air: 17 risers of 167.6 per 2.85 m storey, tread 250 to 260, two flights with a half landing, parapet 120 thick following the flight 850 above the nosing and 1,200 at the landing [S3 AE-106]. From the street: a zigzag of thick bands with dark triangles. Half landings lie half a storey off
  the corridor slabs: that offset is what makes the eye say "stair" (`iw_08` left).
- **Steel stair of a wooden block** (`mutsumi`, `iw_25`, `iw_26`): one straight flight, 13 to 15 treads for 2.6 to 2.8 m [M `mutsumi`: 14]; riser at most 220, tread at least 210, width at least 750, an outside main stair 900 [S6]. Stringer: channel or plate 200 to 250 high, 6 to 9 thick [E]; treads chequer plate or
  thin concrete in a pan, **open at the back**; rail tubes 32 to 38, bars 13 to 16 at 110 [E]. Paint blue-grey, brown or cream; rust at the stringer's foot, at every tread bracket (a row of dots) and under the hand rail. Often with a corrugated plastic roof.
- Ours: one 0.15 m sloping slab as "flight", 2.6 m wide, no treads [G]. It is visible at 8 to 15 m in the core. Tool: **geometry**, 14 to 17 steps x 10 triangles, about 400 triangles a flight with bars; under 25 mm bars go to a cut-out strip beyond 15 m.

### 1.5 Entrance, bicycle shed, roof
- **Entrance** of a block from 1985 to 2000: opening 1.8 to 2.4 m under a thin concrete hood or in a recess of 1 to 2 m [E]; tile floor (100 or 150 square, brown or grey [E]), one ceiling lamp; **letter box bank** on the side wall, top edge 1,400 to 1,500 above the floor [S3 AE-811], stainless, doors about 0.3 x 0.12 or 0.12 x 0.3 [E],
  one per flat in 2 or 3 rows; notice board 0.9 x 0.6 to 1.2 x 0.9 with glass, cork or green felt, 3 to 6 sheets; name of the house in metal letters 150 to 250 high beside the opening; a fire hose or extinguisher box (red, 0.3 x 0.6); a plate with the managing company (no name: grey lines).
- **Wooden block**: 4 to 8 old steel letter boxes at the foot of the stair, 0.3 x 0.25 each, rust runs from the hinges, name board 0.2 x 0.9 upright (`mutsumi`).
- **Bicycle shed**: posts 60 to 75, one-sided roof 1.8 to 2.1 m deep, 2.0 to 2.3 high, trapezoid plastic or steel sheet, bays of 2 to 3 m, wheel rails or white lines [E]. Refuse cage beside it: grey steel mesh box 1.8 x 0.9 x 1.2 or a green net over the kerb [E].
- **Roof**: parapet 0.3 to 0.6 with an aluminium cap 150 to 250 wide; insulating concrete with a 3 x 3 m joint net, first joint 0.6 from the edge [S5]; stair head 2.4 x 3 x 2.5; water tank only on blocks of 4 storeys and more: panel tank (1 m panels, cream or grey) on a steel frame 1.5 to 3 m high with a caged ladder (`scaf_condo`). A mast of 5 to 8 m with
  a comb aerial and a dish [E]. **Edge from below**: a roof slab that overhangs the top balcony by 0.9 to 1.2 m and is 0.25 to 0.45 thick (`iw_04`, `iw_08`): one strong shadow line, cheap, missing in ours.

### 1.6 Tile
- Sizes: 45二丁 = 95 x 45 on a grid of 100 x 50; 小口 = 108 x 60 on 115 x 67; 二丁掛 = 227 x 60 on 235 x 70 [S7, joints from `F2_F3`]. Blocks of flats after 1985: mostly 45二丁. The clinic beside the old bank in the ward's main street has **white 小口 or 45二丁 with dark joints** and a dark window band (`office_tai`, right edge).
- Bond: half bond is common in brown mixes (`iw_18`, `iw_08`), stack bond in white and grey plain walls. Mixes of 2 to 4 tones, spread evenly, not in clusters; tone steps of 8 to 15 % in lightness inside one mix [M `iw_18`].
- **Joint net** [S3 AE-202, AE-203; S5 table 11.1.1]: level at every floor (at the pour joint, which is 50 to 200 below the floor level); upright at both sides of a column and every 3 to 4 m, on parapets, curved faces and corridor walls **every 2 m**; joint at every change of material. 20 wide, sealed, 5 to 10 deep, tone: a little darker or
  lighter than the tile joints, dirt at its lower edge.
- Corner pieces: the tile goes round the corner, no visible cut edge. Openings: head and sill rows whole or half tiles, a plain metal sill of 30 to 50.
- **By distance** (1080p): grid 100 x 50 at 5 m = 19 x 9 px, at 10 m = 9 x 5, at 15 m = 6 x 3, at 25 m = 3.7 x 1.9. Upright joints die at 8 px, courses at 3 px (`F2_F3` section 1). So: real tile to 10 m, courses only to 15 m, from there an even tone with 2 to 4 % cloud. The 20 mm net: 3.7 px at 5 m, 1.9 at 10 m, 0.7 at 25 m. Build it as a dark strip in the
  mesh or a second UV layer that is **30 mm wide** (a small lie, holds to 20 m).

### 1.7 Dirt on flats (causes, not noise)
Runs of 20 to 60 wide, 0.4 to 1.2 m long under each end of a parapet cap and at every open joint of the cap; a grey belt of 100 to 200 under the slab drip; white lime threads from joints in the slab underside, 5 to 15 wide with a short drop; rust below bar feet; green on the lowest 0.3 m on the north side; darker tile round vent hoods with a 0.3 to 0.6 m tail
[E, cause list agrees with the survey list of parts in S8: undersides, drips, parapet tops, stair rails, pipe brackets]. Colour of runs: 10 to 25 % darker than the wall. Under 6 px wide they must work by lightness, not by colour.

### 1.8 Light
- Dusk (about 18:40; sunset 18:30 on 15 August, civil dusk 18:57 [computed]): corridor, stair and entrance lamps are **all on**, cool or neutral white, equal spacing; a third to a half of the living rooms; balconies dark. One switched-off or flickering corridor lamp per block at most.
- Night 22:00 to 23:00: corridors unchanged. Living-room windows counted on `night_apart` (22:17, a Wednesday in June, 13 floors x about 10 flats): about 50 of 124 with any light (40 %), about 27 bright (22 %); in a close crop 24 of 50 [M]. Tones of the lit ones: yellow to orange about 45 %, white 30 %, red or pink 15 %, green or blue 10 % [M, by eye].
- **How a lit flat looks** [M]: light through curtains with 6 to 10 upright folds; the gap between the curtains is 2 to 3 times brighter; a bright thin line on the underside of the slab above and a faint pool on the partition; the parapet cuts off the lower half. Only the top 0.6 m is needed from the street, but the line on the slab is needed.
- `block227` shows the other pattern: a stair and corridor side at night, every opening the same cold white, in a strict grid. Both patterns side by side say "block of flats" at 100 m without any detail.

## 2. F6 Offices, clinic, pilotis
Photographs: `office_tai` (white tiled clinic of 2 to 3 storeys in the ward), `mutsumi`, `iw_01`; the rest from general knowledge, so mostly [E].
- **Frame**: columns 0.5 to 0.7 square every 5 to 7 m, beams 0.6 to 0.8 deep. A pilotis ground floor is 2.8 to 3.3 m clear; column feet have a yellow and black corner guard or a tiled base to 1.2 m, scrapes at 0.4 to 0.6 m; ceiling in grey board with joints at 0.9 x 1.8 or bare slab, 1 or 2 round lamps, a downpipe on every second column, white bay lines 2.5 x 5.0 m, wheel stops.
- **Ribbon window**: band 1.2 to 1.6 high, units of 1.6 to 1.8 between posts of 60 to 100, spandrel 1.2 to 1.5 of tile or panel; every third unit opens; blinds at three to four different heights, some slats turned; red triangles on fire access windows (one per 10 m, apex down, 200 a side).
- **Clinic** in the ward (`office_tai`): white small tile, 3 dark windows in one band per floor, sill planter with a white rail on the first floor, **black cut letters 0.7 to 0.9 m high on an upright-slat white screen on the roof edge**, a blue blade sign on the street corner, round dish, air units on the roof. No red cross: that sign is protected by law in Japan and clinics do not use it (from memory [E]);
  green cross = pharmacy. Ours has a red cross box on the roof edge [G]: replace by the invented name in cut letters and a green or blue blade sign.
- **Rounded corner**: at 3.2 m radius 8 segments show corners of 11 degrees; take 24 segments (chord 0.21 m, 3.7 px sagitta gone at 8 m) and bend the window with it, or 5 flat panes of 0.9.
- **Night**: office dark except stair light, green exit sign and one screen glow; clinic: entrance lamp and blade sign until about 19:30, dark after [E].

## 3. F6 Scaffold (くさび緊結式足場) on the 1980s block
### 3.1 Dimensions
| Part | Size | Source |
|---|---|---|
| Standards (支柱) | tube **48.6** x 2.0 to 2.5, galvanised, pocket ring every **475**, lengths 1,900 / 2,850 / 3,800, joints staggered | [S9] |
| Lift | **1,900** (old systems 1,700 to 1,800) | [S9] |
| Bays along the wall | **1,829** (1,800 in metric sets); closing bays 1,524 / 1,219 / 914 / 610; never over 1,850 | [S9, S10] |
| Width | 610 (one plank) or 914 (plank 490 + 240); 1,219 for heavy work | [S9] |
| Ledgers, rails, transoms | tube 42.7, wedge heads 60 to 80 long at both ends | [S9], head [M] |
| Rails on both long sides | top rail at 950 to 1,010, middle rail at 475 | [S9]; law: at least 850, middle 350 to 500 [S11] |
| Planks | steel, 490 and 240 wide, 1,829 long, 50 thick, hooks over the transom, rows of raised holes; gaps under 30; plank to standard under 120; platform at least 400 wide | [S9, S11] |
| Toe board (幅木) | 150 to 200 high, galvanised or aluminium, on the outer side of every deck; public housing asks for both sides | [S9, S12] |
| Diagonal | tube 42.7 across one bay and one lift on the outer face, a zigzag running up; one per 4 to 6 bays and at each end | need [S10]; density [E] |
| Wall ties | at most **5.0 m up and 5.5 m along**: every second lift, every third bay; 27 tube with a plate on the wall | [S10], tube [E] |
| Foot | jack base with a plate of about 140 x 140 [E], 45 to 345 of thread; **sole boards** 240 x 40 of yellow-brown timber under two or more feet; foot ledger 200 to 300 above the ground | [S9], need of boards [S10], their size [E] |
| Distance | inner standard 200 to 300 from the wall (under 300) | [E] |
| Top | last deck 0.3 to 0.9 above or below the roof edge; standards stand 1.0 to 1.9 above it with rails, open at the top (`scaf_condo`, `scaf_handrail`) | [M] |
| Stair | aluminium, 450 wide, 7 to 8 steps per 1,900 lift, over one 1,829 bay, same direction every lift or zigzag, opening in the deck with a rail; in an end bay | [S13] |
| Paint marks | coloured rings by length: 1,900 blue, 2,850 orange, 1,425 yellow, 950 pink, 475 yellow-green | [S9] |

For our block (16 x 10, height 9.4): front 9 bays of 1,829 (16.46: stands 0.25 past each corner), 5 lifts, decks at 1.9 to 9.5, tops at 11.4; decks over the whole length on at least 4 lifts; ties at lifts 2 and 4.
### 3.2 The net
- Mesh sheets 1.8 x 3.6 or 1.8 x 5.4 (also 3.6 wide), eyelets every 450 (24 or 32 per sheet), 1 mm mesh, about 1.15 kg [S14]. Grey, green, blue, **white** (`scaf_condo` [M]), black. One colour per site.
- Hung upright, edge to edge, tied to the **outer** standards at every eyelet: an upright seam every 1.8 m, a level seam every 3.6 or 5.4 m, the seams slightly darker because two edges overlap; the skin is flat, not baggy (`scaf_condo`), with shallow pulls of 20 to 40 mm between ties and one opened edge that moves.
- **It covers the whole face from the first lift to the top rail and wraps the corners.** Shops that stay open keep the ground lift free. Per bay either sheet or no sheet: a random 45 % patchwork (ours) does not occur. A part-built or part-stripped site is legible as such: net on the left two thirds, bare frame on the right, in one straight edge.
- Look: from outside by day a pale even veil, 50 to 65 % closed, the building as a ghost behind, floor slabs and planks as darker level lines; against a lit room at night the building shows through and the net disappears; from the side it closes. Shader: cut-out with distance fade to alpha-blend or a dithered mean; at 8 m a 1 mm mesh is far below a pixel, so use **one
  soft tone**, never a visible grid (moire).
### 3.3 Things that make it true
Site boards at eye height on the frame or fence, white, each at least 350 x 250 [S15]: 4 to 6 in a row on one backing board 1.8 x 0.9; load board ("400 kg" style) on a standard; yellow-black sleeves or foam to 2 m on standards beside a path; a lamp chain or 2 red flashers at the feet by night; a locked panel door at the stair; bundled planks and a coil of rope
at the foot; 1 or 2 buckets; a blue tarp on one deck. At night: only the café, the street lamp and the flashers light it; tubes catch a thin upright line from the lamp.
### 3.4 Cost and tool
Tubes with 6 sides below 8 m distance of the route, 4 sides above (48.6 mm at 10 m = 4.5 px, at 25 m = 1.8 px: under the 2 px rule from 23 m on, so use the 40 mm minimum and drop rails and diagonals beyond 40 m). Front of 9 bays x 5 lifts: 20 standards, 45 x 6 ledgers and rails, 50 transoms, 45 x 2 planks, 12 diagonals: about 6 k triangles at 6 sides, 10 k with wedge heads and pockets near the path,
4 k at 4 sides. Level members read far better than upright ones: **planks with toe board (a 200 mm light band) are the main thing you see from 15 m** (`scaf_handrail`), then diagonals, then standards.

## 4. F11 Stations
### 4.1 岩槻, outside (bridge station of 2016), all heights above the forecourt
Axis along the track 43.5 degrees from east. Two "storehouse" fronts, one per side, each 8.2 m deep, 60 m apart, flat roofs at 12.0 and 13.5 between them [P]. City sheet: steel, two storeys, height about 17 m, free passage 9 x 45 m [S16].

| East front, from the main gable outwards | Length along the track | Eave | Ridge | Pitch |
|---|---|---|---|---|
| Main gable, gable end to the plaza | **14.6 m** | **13.5** | **17.3** | 27 |
| Tall wing, ridge along the track | 19.5 m | 11.1 | 13.0 | 26 |
| Low wing beyond it | 12 m | about 7.3 [E] | 9.1 | 26 to 30 |
| Other side: flat strip, then low wing | 13.5 m | 7.4 | 9.8 | 31 |
| Pent-roof band over the ground floor, whole front | 69 m | about 4.0 to 4.3 at the gutter [E] | 5.3 at the wall | about 20 [E] |

West front: gable 10.7 m wide, 13.5 / 16.6; wing 11 m, 10.6 / 13.0; low wing 18.4 m, 6.6 / 8.6 [P].
Parts, from `i_east2020`, `i_koban`, `city_iwatsuki_003`, `i_2016` [M]:
- **Walls**: smooth white metal panels, upright, seams about 0.6 to 0.9 m apart (scaled on a door taken as 2.1 m [E]), a level seam under each roof band. dcdcde in the sun. In the shade of an eave the panels show **wavy reflections** (oil canning): give the normal map long waves of 0.4 to 1.5 m with 1 to 2 mm depth, no grain.
- **Base**: dark grey-brown tiles, 1.2 m high, about 0.3 x 0.6 in half bond, 43403c, on a thin pale kerb.
- **Roofs**: dark grey metal in tile form (long level ribs), 4b4a48, snow guards every 0.8 to 0.9 m in one row above the gutter, deep dark gutters 30302d, 150 to 200 high [E], as one heavy level line; white soffit; round white downpipes that jog over the lower roof band.
- **Three level bands** (ground-floor pent roof, wing roof, gable roof) step up to the gable. This is the picture, not the sign.
- **Windows**: black frames 1b1c1c. Gable: three tall windows, wide / narrow / wide, 6 to 7 m high, 3 rows x 3 to 4 panes, a small 0.9 m square one above; tall wing: 6 windows about 1.3 x 2.6 in even spacing; low wing: about 1.8 x 1.8; ground floor: 1.0 x 0.8 with grilles. One long **slanted window** follows the stair inside.
- **Ground floor**: police box in the building itself, red cut letters 0.35 to 0.45 high, small gold star, two red cubes (lamps), black sliding door 2.1 m; a wide entrance to stair and escalator; metal letters with the station's name beside it (no operator sign needed; public name is allowed).
- **Forecourt**: dark brown shelters with a barrel roof of clear sheet, 191917; green posts 2c635d with one or two globe lamps on scrolls; paving in light and mid grey 300 squares; stainless hoops.
- **Age 9 years**: clean. Only faint runs below the gutter ends, dust line above the base, green at the kerb.
### 4.2 岩槻, inside (`i_conc2025` at 20:30, `i_gate2025`, `city_iwatsuki_005`)
- **Ceiling**: dark grey aluminium strips about 100 to 150 wide along the passage, 58595d by day; **small round downlights in 4 rows, 1.8 to 2.5 m apart**, nothing else that glows. Height about 4 to 4.5 m [E].
- **Walls**: cream panels about 1.8 x 0.9 to 1.2, thin joints, aaaaa7 by day, f0e2d8 under lamps; dado dark grey 5d5f63, about 1.0 m, stainless skirting 150 and corner guards; window reveals deep and black, windows 0.8 x 3 m in a row on one side.
- **Floor**: two tones that run along the passage: a charcoal strip 767a87 of about a third on the window side, light grey 949494 for the rest; tiles about 0.3 x 0.6 with fine joints; dark expansion joints every 3 to 4 m across [S5 asks for at most 4 m].
- **Gate zone**: a lower opening (about 2.7 m) cut into the cream wall under a wide cream bulkhead; the lit line sign is long and flat on its upper edge; gate cabinets silver with **pink and green ends**; two LED boards with a clock between; behind it the paid side with a dark ceiling and light lines; the machines sit in a slanted cream wall with a light blue band and a blue
  counter front, the fare map lit above. Night light: warm-neutral downlight pools, scallops on the cream wall, glossy floor with soft streaks, black windows.
- **Platforms** (`i_plat2017`): cream steel, roof of folded plate seen from below, light tubes in one line per side, cable ladder; box columns 300 to 350: cream, yellow-green ring 5d7e09 of about 150, blue foot 03206a of 0.9 m, on a concrete block; asphalt 3b3a39; edge: pale slotted plates 0.6 to 0.7 wide, then the yellow strip. Canopy top 4.3 to 5.0 above the platform [P];
  pitch 5 to 15 degrees; pieces 70 + 32 + 55 m [P].
### 4.3 東岩槻 (2006; `h_south2012`, `h_south2019`, `h_north2019`, `h_gate2025`, `h_plat2025`, `h_plat2019`)
- **Walls**: white metal panels in **level** format about 1.8 x 0.6 [E, M], joint net visible in the sun, e2dfd4; base black tile 1d1f1e, 1.0 m; big parapet (fascia) 0.8 to 1.0 high all round with **one gold-orange line bc9542, 80 to 120 wide, in its upper third**, and a thin grey cap.
- **Shape**: long flat-roofed bridge house; above the exits the fascia folds up into a low gable (about 15 degrees); **down the stairs three or four of these gables step down one behind the other**, each with a dark roof 2d2e2e and a trapezoid window in its gable; at the foot an open porch 4 x 4 m with the same fascia and white truss bars.
- South side: a glazed gallery on white square columns over the bicycle park, black sash frames with a grid, bay about 3.6 m; blue cut letters with the station name and a grey strip below on the plain wall. No lit box sign on the roof edge.
- **Gate room**: white walls c7c5c1 and white ceiling, one line of tubes, **a curved wall of glass blocks (about 200 squares) behind the gates**, square floor tiles 300, beige-brown 948576, dark grey field under the gates; orange hanging sign with black text; 5 lanes with silver cabinets, pink and green ends.
- **Platform**: the opposite of new: cream steel with **rust runs at every joint, bolt and gutter**, 20 to 40 % of the beam faces stained; underside of the roof grey-brown; columns white, light blue ring 6599a5, blue foot 5c87b0 rubbed and faded; red-white striped emergency plates; asphalt 434750 with pale spills; blue seats back to back.
### 4.4 Light at the stations
Concourse 岩槻 at night: walls 150 to 240 of 255 in a hand-held photo, so the brightest place of the town; ceiling 40 % darker than the walls. Our two rows of bright ceiling panels turn this round (bright ceiling, dark walls). Platforms: one line of tubes 1.2 m with gaps of 2.5 to 4 m [E], edge of the platform darker than the middle, columns throw soft shadows outwards.

## 5. F9 The far town
### 5.1 Numbers from the real town [P]
853 buildings with a detailed roof, footprint over 30 m2, in the area of our map.

| | All | Core streets | Across the railway (what `st_backdrop_row` looks at) | Around the bell |
|---|---|---|---|---|
| Flat / mixed / pitched | 33 / 7 / 60 % | 47 / 6 / 47 | 31 / 7 / 62 | 23 / 6 / 71 |
| 1 / 2 / 3 storeys | 16 / 61 / 19 % | 17 / 49 / 26 | 8 / 79 / 11 | - / 69 / - |
| 4 storeys and more | 4 % | about 8 | 1 of 207 within 150 m | few |

- Heights p10 / 50 / 90: one storey 2.8 / 4.6 / 7.1; two 6.2 / 7.6 / 9.0; three 8.8 / 10.1 / 14.0; four 12.3 / 14.8 / 17.4. Footprint of two storeys 54 / 89 / 191 m2.
- Flat roof by storeys: two 18 %, three 74 %, four 90 %. Pitch p10 / 50 / 90: 16.5 / 24.8 / 31.2 degrees. **Roof planes per pitched roof: 2 in 79 cases, 3 in 89, 4 in 112, 5 in 80, 6 in 67, more in 78**: a plain two-plane gable is one roof in six.
- Gap to the next building p10 / 25 / 50 / 75 / 90: 0.4 / 0.7 / **1.3** / 2.5 / 4.7 m.
- Use: houses 45 %, shop with dwelling 22 %, flats 7 %, shops 6 %, the rest sheds, offices, temples.
- **Tower blocks are single events**: 17 storeys, 60.7 m, at (-365, -104); 12 storeys over shops, 55 m, at (-116, -136); a 15-storey group of 41 m at (-490, 78) to (-386, 159); three 12-storey slabs of 35.5 m at (-602, 154); 11 storeys, 34.5 m, 22 x 23 m, at (-9, -146); 10 storeys, 31 m, at (-318, -59); 8 storeys, 24.3 m, only 102 m2, at (-8, -7).
### 5.2 What a walker sees at once
Rendered from 44 views along the walk with the real model (960 x 540, FOV 60) [P]: buildings larger than 150 px: 5 / **13** / 20 (p10/50/90); buildings that touch the skyline 5 / **11** / 18; their distance 25 / **64** / 152 m. So half of the "far town" is nearer than 64 m, where 100 mm is 1.5 px and a window frame is still seen.
### 5.3 How much variety is needed
If n buildings are picked from K equal looks, the chance that a view shows the same look twice is: n = 10: K 40 71 %, 80 44 %, 160 25 %, 320 13 %; n = 20: K 80 93 %, 160 71 %, 320 45 %. So chance alone never does it: 13 to 20 visible houses need **more than 300 looks, or a rule**. Do both: looks = roof form (7) x wall (10) x window set (12) x eave or parapet part (4) = 3,360, and a rule that no
two buildings within 60 m share window set + wall, nor three of the four. An atlas of 8 x 4 bays with a random offset gives 8 looks for the eye, because the row of windows stays the same (`Day/st_backdrop_row`, `Day/spawn_crossing`).
### 5.4 Colours
- **Roofs from above** (aerial photo sampled on 670 roofs, brightest 70 % of each) [M, S17]: pitched: mid grey 39 % (8e969b), light grey 28 % (aab0b3), blue-grey 17 % (77838e), very light 9 %, bright blue 4 % (7fa1b6), red or brown 2 %; flat: very light 58 % (d6dee0), light grey 28 %, mid grey 8 %. So flat roofs are **pale**, not dark, and pitched ones mid grey. Ours: 380 of 679 are "dark grey" [G].
- **Walls** (17 listing photographs and the backgrounds of the station and tower pictures, so a small sample [M/E]): cream, off-white and pale grey about 60 %, beige to tan 20 %, mid grey and brown 15 %, dark (navy, black) 5 % and only on houses from after about 2005. In the sun the common walls are 150 to 240 of 255, the darkest siding 105 (`iw_12`); a **white** wall in shade is 84 (`i_koban`).
  Ours in `Day/st_backdrop_row`: 29, 44, 40, 51, 43 and 74 on six faces [G]. Most of them stand in shade there, but even so they are the values of dark brown walls; pale ones are missing.
- **Air**: on clear summer days contrast at 1 km is still about 80 to 90 % [E]; the 2013 picture shows full contrast at 300 m and pale blue only for the line of trees beyond 2 km. No fog is needed or allowed.
### 5.5 Form, by distance (1080p)
| Distance | 1 px | What must be geometry | What may be texture |
|---|---|---|---|
| 25 to 60 m (first and second row: half of all) | 27 to 64 mm | body in two volumes or a lower roof on one side; eave overhang 0.45 to 0.6 with a white soffit; gutter line 100; **window reveal 60 to 80**, sill; balcony with a real slot; porch or carport; downpipe 75; gable board | frame, curtain, siding, vents, meter |
| 60 to 120 m | 64 to 130 mm | roof with its 3 to 6 planes, eave shadow, balcony slab, parapet cap, stair head, tank, aerial if 40 mm and light against dark | windows with a painted reveal (dark top and left edge 100 mm) |
| over 120 m | over 130 mm | outline only: ridge, hips, stair heads, tanks, trees between | everything else, contrast of windows 60 % of the near one |

- Triangles: first row 800 to 1,500 a house, second 200 to 400, third 60 to 120 (the old bodies had 18 on average by `buildings_README.md`; the roof kit came on top).
- **Trees** fill every third gap in the real second row (aerial photo, 2013 picture): dark round crowns 5 to 9 m high between the houses (F9 gives the gaps, thread B the trees).
- **Rhythm of windows on a two-storey house of 8 to 9 m**: south side: 2 balcony doors 1.65 to 2.55 wide and 1 or 2 windows; street side of the north or gable: **2 to 4 small windows of different size at different height**, one of them a stair window between the floors, one bath window high up with grille. Equal dark squares in rows are found only on blocks of flats and offices.
### 5.6 Light
- Evening 18:40: outside lamps all on. Homes with a lamp on in the living room: the national energy method's weekday timetable has 1.0 for a family of four and for a couple between 18 and 19 h, 0 for a person living alone (home after 20:30); children's rooms start at 19 h; porch lamp 0.25 [S18]. With a third of single homes [E] about 60 to 65 % of the homes show **one** window,
  20 to 30 % of all visible windows; the present 28 % is right as a number [G], wrong as a pattern.
- 22:00: living room 1.0 in all three timetables, children's rooms 0.5 to 1.0, corridor and stairs 0.25 to 1.0 [S18]. Real count on a block: 40 % of the living-room windows with some light, 22 % bright. The present 11 % in the backdrop [G] is half of the real one. This is a decision about the look (W12, "sparse light"); keep the mean, change the pattern: **fewer dark houses with four lit bays, more houses with
  exactly one or two lit windows, mostly on the first floor, bath window on for 10 %**.
- Range of brightness 1 : 6 between windows; colours: warm 60 %, neutral 25 %, cool 10 %, coloured curtain 5 % (houses); television as a weak blue in 1 of 15.

## 6. F9 Landmarks
### 6.1 Bell tower 時の鐘
City page [S19]: two levels in **skirted form (袴腰造)**, **pyramid roof (宝形造), tiled, with a tile finial (露盤, 宝珠)**; 4 posts of 25 cm on 4 footing stones; no ceiling, rafters open; upper floor with an opening under the bell, rail and boards at hip height; the striker is on the west side; earth platform 13.1 m square at the foot, 7.4 m on top, 2.1 m high; whole height 10.5 m;
all tiles renewed 1992. From `bellc_1` to `_3`, `bellc_01`, `bell_007`, `bell_014` [M, scaled on the post spacing and the total height, so +-10 %]:

| Part | Size and form |
|---|---|
| Skirt | 6.6 m square at the foot, 3.6 m at the top, 3.2 m high, **straight or slightly hollow sides**, so about 25 degrees from upright; level lapped boards about 180 to 220 high; upright battens over them 0.55 to 0.6 m apart (9 to 11 per face at the foot, 8 at the top); heavier corner boards; dark sill strip, low stone course |
| Rail on top of the skirt | one beam 150, posts rise through it; no balcony, no balustrade |
| Posts | 250 square, 1.9 to 2.1 m free height, one pair of tie beams under the roof |
| Roof | eaves 7.2 m square, slopes hollow (steeper to the top), corners turned up by 150 to 250; **no ridge**, four hip ridges of stacked tiles with a round end tile pair; round-and-flat tile rows about 270 apart; end tiles as a row of discs along the eave; rafters 14 a side, 70 to 90 square, ends with pale metal caps at the corners |
| Finial | square box 0.7 m, above it the onion-shaped jewel; together about 1.0 to 1.1 m |
| Bell | about 0.7 m across, 1.2 m high, dark green bronze, hangs in the middle; striker: a horizontal log 1.6 m with a red cloth or red paint on the end |
| Ground | two courses of rough dark stones (0.9 m), planted slope, granite-edged steps, 10 to 12; low posts with a chain on top; old ginkgo beside it; one lamp with a tube on a pole; an electric cable |

Colours: boards brown-grey 6b6258 to 857c70, darker and browner under the eave; tiles 5a5d60; all weathered, no red lacquer [M/E]. Budget: 5 to 7 k triangles (seen at 8 m), far version 800.
### 6.2 岩槻人形博物館 (2019)
Two offset tiled gables, pitch 16 to 17 degrees. Large gable: span 43 m, eave 8.0 to 8.3, **ridge 14.2**, 33 m long plus an extension with ridge 11.0; north gable: span 16 to 20 m, ridge 10.6 to 11, 25 m long; round it a low pent roof with the eave at **3.6 m**, rising to 6.5 m at the wall; in all 43 x 71 m, 2,439 m2 [P]. Contractors' sheet [S20]: reinforced concrete, walls of concrete cast
in **tongue-and-groove cedar boards**, large tiled roofs cut into gables to suit the houses around, deep eaves and a continuous canopy, stone floors, wooden louvre ceilings. Pictures (`museum2019`, `mus_15545`, `mus_nik-1`): gable triangle in near-black upright metal panels; below it grey board-marked concrete (boards 90 to 120 wide, slightly different depth) with a few narrow slots; the black pent roof;
under it a front of full-height pale green, partly frosted glass, set back 3 to 4 m behind thin black posts; soffit in light wood; roof edge a thin pale metal line; solar panels in the middle of the big slope [M]. Forecourt grey block paving with white lines, low white wall with the name board at the road. At night: the glass front glows softly to closing time, afterwards 3 or 4 soffit lamps [E].
### 6.3 Community hall and canopies
- **Hall**: one long gable 16 x 45 m, ridge 9.0, eave 6.3, pitch 20, **gable to Prefectural Road 2**, skylight strip 2.4 x 18 m on the ridge, low pent roof 2.8 to 3.3 m all round, 669 m2, real centre at (325.4, -26.2) [P]. Ours: 40 x 18, hip roof, ridge 8.5.
- **Canopies**: one 3.4 x 38.8 m, top 3.9, edge 3.3; a second 31.6 x 3.2, top 3.6, edge 3.1; beside them a small hipped house 13 x 6 m, ridge 5.8 [P]. So the roof is **sloped 0.5 to 0.6 m over 1.7 m**, not a flat slab; slim posts 100 to 120, dark, in pairs or one-sided [E]; wood-coloured soffit; gutter 100 with a chain or slim pipe; lamps flush in the soffit every second bay.
### 6.4 The tower
The real one near the station (`view_north_2013`): 17 storeys, 60.7 m, footprint 1,664 m2, **wide face of about 11 bays with a balcony band per floor, upright dark strips with thin red accents every 3 to 4 bays, a big white windowless end panel of 2/3 of the height, top storey dark, lift house with mast** [M]. Ours: 14 storeys, 43 m, all fronts from one atlas [G]. Seen at 150 to 400 m: 1 px = 0.16 to
0.43 m, so: 17 balcony slabs as geometry (0.2 + 1.1 closed = 1.3 m, 3 to 8 px), partitions as geometry on the near side only, the white panel, the dark strips, roof frame, mast 40 mm or more, red obstruction lamps (needed from 60 m on; two steady red ones [E, from memory]). Lit windows as in 1.8.

## 7. What today's versions get wrong, worst first
Pictures: `Captures/world/unity/Iwatsuki_<Day|Evening|Night>/views`, stations `Captures/rail/...`. Tool: **g** geometry, **t** texture, **s** shader or material, **d** data (layout, plan, atlas choice).

| # | Fault | Where to see it (distance) | Repair | Tool |
|---|---|---|---|---|
| 1 | Second row is a wall of 4 to 6 storey boxes | `Day/st_backdrop_row` (30 to 60 m), `Day/spawn_crossing`, all evening silhouettes | In `plan()`: raise about 10 instead of 60, none across the railway in view of the crossing; 10 to 15 % of the houses to one storey (3.5 to 4.6 m); flat roofs 33 %, for two storeys 18 %. The real skyline: 9 to 16 degrees from the crossing. Check that no view opens on the end of the world; close gaps with trees and a third row, not with height | d |
| 2 | Bell tower wrong in kind | bell pictures, 8 to 20 m | New model after 6.1 | g |
| 3 | 岩槻 front: one gable over a stair mouth, lit box sign, no wings | `rail/.../plaza`, `east_stairs`, `n_front` (10 to 40 m) | Build the 69 m stepped front of 4.1 round the present stair (the walk stays): low wings left and right, pent-roof band as the stair's porch, main gable 14.6 wide, eave 13.5, ridge 17.3 behind it; name in cut letters; police box inside the front | g + s |
| 4 | Town version of the station: glass bridge | far views to the south-west (175 m +; if it is seen at all, check first) | Same front as a shell of 1.5 to 3 k triangles: three stepped white bodies, dark roofs, black windows, 17.3 high | g |
| 5 | Interior of 岩槻: green tiles, navy band, bright panels | `passage_enter`, `passage_gates`, `n_hall_wall`, `ticket_machines` (1 to 8 m) | Cream panels + dark dado, strip ceiling with downlights, two-tone floor; bake light from downlight spots so walls are brighter than the ceiling; keep the measured mean | t + s + light |
| 6 | 東岩槻: black hipped hood, plain walls without panels, box sign | `Higashi/north_plaza`, `south_forecourt`, `north_stairs` (5 to 30 m) | White level panels, gold line, 3 or 4 stepped gables down the stair, porch, blue letters; glass-block wall in the gate room | g + t |
| 7 | Far facades: same 8 x 4 atlas, windows without frame or reveal | `st_backdrop_row`, `st_railroad` far row, `spawn_crossing` (25 to 120 m) | First row as real low houses from the F1 kit; second row with reveals and 12 or more window sets; the 60 m rule of 5.3 | g + t + d |
| 8 | Scaffold without its parts, net as patchwork | `Day/st_railroad`, `Day/st_scaffold_cafe` (3 to 25 m) | Section 3 | g + s |
| 9 | Far walls too dark and all of one grey-brown | `Day/st_backdrop_row` | Wall mix of 5.4, reflectance of common walls 0.45 to 0.7; flat roofs pale | s + d |
| 10 | Museum: wrong roof, height, wall | plaza views, `busstop_museum_1` (10 to 60 m) | 6.2 inside the present footprint: large gable over the back two thirds, small one offset, pent roof 3.6; map unchanged | g + t |
| 11 | Flats without rhythm: one module of 4.3 m, single doors and windows evenly spaced | `Day/spawn_plaza`, `Day/spawn_west`, `st_junction` (10 to 40 m) | Two flat types (3.1 and 6.5 m), mirrored pairs, closet doors, fins, glass gaps; front proportion of 1.2 | g |
| 12 | Tile without joint net; brick-red as the main colour | the same | Net at floors and every 3 to 4 m, 30 wide; colours of 1.1 | t (or strips g) |
| 13 | Stair of the blocks: a sloping slab | b_west_brown4, b_mlse_* (8 to 20 m) | Steps, landings half a storey off, zigzag parapet; steel version with open treads | g |
| 14 | No corridor, stair or entrance lamps; all lit windows alike | `Evening` and `Night/st_backdrop_row`, `st_curve`, `spawn_plaza` | Lamp per flat in every open corridor as an emissive disc 0.3 + light on the ceiling baked into the atlas; window pattern of 1.8 | s + d |
| 15 | Hall: hip instead of a long gable; canopy: flat dark slab on thick posts | `Day/spawn_plaza` (5 to 30 m) | 6.3 | g |
| 16 | Tower: 14 equal floors | station side, 150 m + | 6.4; height is free: 17 storeys | g + t |
| 17 | Clinic: red cross box, corner in 8 steps, no ceiling in the pilotis | b_p2_clinic (8 to 25 m) | Section 2 | g + s |
| 18 | Blank walls 8 m high at the offices | `Day/st_railroad` left (6 m) | Stair windows, vents, downpipe, joint net, blade sign | g + t |
| 19 | 東岩槻 platform as clean as new | `island_empty`, `platform_mid` | Rust runs at joints and gutters, rubbed blue feet, spills on the asphalt | t |
| 20 | No entrance: letter boxes, board, name | flats in the core (3 to 10 m) | 1.5, one kit for all blocks | g |

What stands up already: the storey heights, the corridor depth of 1.3 m, the lit share in the evening (28 %), the platform columns with coloured feet, the LED boards.
**Order by gain per hour** [E]: 1, 9, 14 (data and atlas, no new model), 2, 8, 12 and 11, 3 with 5, 7, 6, 10, 15, 13, 20, 4, 16, 17 to 19.

## 8. The sceptic's checklists (yes or no; every "no" is a fault; 1920 x 1080, day, evening and night)
### 8.1 Blocks (F6)
1. Is the closed parapet 42 to 47 % of each storey on balcony fronts? 2. Is the slot behind it at least 1.0 m deep, with a slab underside you can see? 3. Do flats of one block have one width, and do two blocks in one view have different widths (3.1 against 6.5)? 4. Are doors on the corridor in mirrored pairs, each with a closet door 0.6 to 1.7 wide?
5. Are partitions 1.8 high with air above and 80 to 250 below? 6. Has every tiled wall a level joint at each floor and an upright one at most 4 m apart (2 m on parapets)? 7. Does tile pass the corners and end in whole or half tiles at openings? 8. Is there no moire and no visible grid beyond 15 m? 9. Has a stair 14 to 17 steps a storey and its landing half a storey off?
10. Does the steel stair let light through between the treads? 11. Does each block have letter boxes (one per flat), a notice board and a name? 12. Are not more than 1 in 5 tiled blocks brick red? 13. Do all corridor lamps of a block have the same colour and spacing at dusk and at night? 14. Are 35 to 45 % of the living rooms lit at 22:00, in at least 4 colours, with a line of light on the slab above?
15. Does the roof edge throw a shadow line of 0.9 m or more on at least half of the blocks? 16. Scaffold: are bays 1.8, lifts 1.9, tubes round at 3 m? 17. Is there a plank with toe board on every used lift, a diagonal at each end, a tie at most 5.0 up and 5.5 along? 18. Do all feet stand on a plate and a board? 19. Does the net hang edge to edge with a seam every 1.8 m, and does it end in one straight line? 20. Can you name the way up (a stair)?
### 8.2 Stations (F11)
1. Is the 岩槻 front at least 60 m long with at least 3 different roof heights? 2. Is the main gable 13 to 16 m wide, eave 13 to 14, ridge 17 to 18? 3. Is the wall white, the base dark and 1.1 to 1.3 high, the roof dark with a level gutter line? 4. Are there three tall windows in the gable, wide / narrow / wide? 5. Does the pent roof run along the whole ground floor? 6. Is the name in cut letters, no box sign, no operator logo?
7. Inside: is the ceiling darker than the walls at any time of day? 8. Do only small round lamps glow in the passage (each under 0.2 m)? 9. Does the floor have two tones along the way and a joint at most every 4 m across? 10. Is there no green tile and no navy band? 11. Do the gate cabinets have coloured ends and stand in a lower opening? 12. 東岩槻: is there one gold line, 80 to 120 high, on every fascia?
13. Do at least three small gables step down with the stair? 14. Are its panels level (wider than high), those of 岩槻 upright? 15. Is there a glass-block wall behind its gates? 16. Do its platform beams carry rust at joints (20 % of the faces or more), while 岩槻 is nearly clean? 17. Would a person who knows both stations tell them apart in one second without the sign?
18. Is the station seen from the town the same building as the one in its own scene?
### 8.3 Far town and landmarks (F9)
1. Is a pitched roof on 55 to 65 % of the buildings in the view? 2. Are at most 5 % higher than three storeys, and 10 % or more only one storey? 3. From the crossing: does the skyline stay under 16 degrees except for one or two single blocks? 4. Do at least half of the pitched roofs have three or more planes? 5. Are flat roofs pale and pitched ones mid grey? 6. Is the median sunlit wall in the second row above 120 of 255, and the shaded one above 60?
7. In five views: is no window set + wall colour seen twice within 60 m? 8. Has every wall nearer than 60 m a window reveal, an eave shadow or a balcony slot? 9. Are windows on street and gable sides of houses unequal in size and height? 10. Is there a gap of 0.4 to 2.5 m between most neighbours, and does one see trees in every third? 11. Do no rods flicker while walking (none under 40 mm beyond 40 m)?
12. At night: do most lit houses show one or two windows, not four? 13. Is the brightest far window at least 4 times the weakest lit one? 14. Bell tower: skirt wider at the foot (6.0 to 7.0) than at the top (3.4 to 3.8), roof without a ridge, finial about 1 m? 15. Are its eave corners turned up and the rafters visible from below? 16. Museum: two offset gables, higher one 13.5 to 14.5 m, low pent roof at 3.6, concrete with board marks?
17. Hall: gable to the road, ridge along the long side? 18. Canopy: sloped roof with a light soffit, posts under 125 mm? 19. Tower: 17 slabs countable, one white end panel, mast? 20. Laid beside a photograph from the station bridge (`view_north_2013`) at the same size: can a stranger not say within 3 seconds, by the outline alone, which is the game?

## 9. Sources
[S1] 3D city model Saitama 2025, building LOD2.1, ministry of land (PLATEAU), CC BY 4.0: https://api.plateauview.mlit.go.jp/datacatalog/plateau-datasets (11110_bldg_lod2). Measured with own scripts; heights are of the survey, +-0.3 m. Nothing of it may go into the game without a decision and a credit.
[S2] Public rental listing of the ward, one page, read 2026-12-25: https://www.homes.co.jp/chintai/saitama/saitama_iwatsuki-city/list/ (`iw_*`; look only; ages and floor areas as printed).
[S3] Public housing agency, standard detail drawings, 261 sheets (sheet numbers in the text): https://www.UR-net.go.jp/rd_portal/information/lrmhph000000jx3y-att/hyoujunsyousaisekkeizusyuu2_4.pdf . "Scaled" = I measured the drawing at its scale of 1:60, +-3 %. It describes public housing of 1986 to 2019; private blocks are often a little smaller.
[S5] Standard specification for public building works, 2019: table 11.1.1 movement joints, 5 to 9 roof joints: https://www.mlit.go.jp/common/001472794.pdf
[S6] Stair table from the building code, Sendai: https://www.city.sendai.jp/yobo-shido/documents/04kenkihou2.pdf
[S7] Tile sizes: https://www.nomu.com/mansion/library/trend/special/kato05.html
[S8] National institute, survey of coated outer walls, lists of parts and kinds of decay: https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn1182pdf/ks1182_05.pdf
[S9] Maker's catalogue of a wedge scaffold (1,900 lift; one system, others differ by up to 100): https://www.takamiya.co/hubfs/pdf/catalog/IQr_catalog.pdf
[S10] Labour office checklist, safety rule 570 and 571: ties 5 m / 5.5 m, bays 1.85 / 1.5, first ledger under 2 m, bracing, base plates and boards: https://jsite.mhlw.go.jp/toyama-roudoukyoku/content/contents/001239545.pdf
[S11] Rails, planks, gaps: https://jsite.mhlw.go.jp/kumamoto-roudoukyoku/content/contents/001486582.pdf and https://www.qsr.mlit.go.jp/n-park/construction/pdf/20220201roudousaigaibousi02.pdf
[S12] Public housing agency, rules for wedge scaffolds: https://www.ur-net.go.jp/rd_portal/information/v8klms00000038jv-att/y_04_09.docx
[S13] Scaffold stairs: https://jp.misumi-ec.com/vona2/detail/223304852841/ [S14] Mesh sheets: https://jp.misumi-ec.com/vona2/detail/223000726114/
[S15] Size of site boards (each 25 x 35 cm or more): https://www.city.sabae.fukui.jp/about_city/bid/oshirase/Zaimu0120220414220.files/kannban_seiri.pdf
[S16] City on the station building: https://www.city.saitama.lg.jp/001/010/015/011/p019608.html (`city_iwatsuki_003` to `005`)
[S17] Aerial photograph of the national survey, tiles "seamlessphoto", zoom 18: https://maps.gsi.go.jp/development/ichiran.html . Colours of an aerial photo are cooler and paler than on the ground.
[S18] Building research institute, energy method for houses, chapter 6 lighting, appendix B (share of each hour a lamp is on, by room and household): https://www.kenken.go.jp/becc/documents/house/6_210401_v10.pdf . A model timetable, not a count.
[S19] City on the bell tower: https://www.city.saitama.lg.jp/004/005/006/013/002/tokinokanetosonoshuuhen.html (`bell_001` to `_019`)
[S20] Contractors' association sheet on the museum: https://nikkenren.com/kenchiku/sb/pdf/504/16-043.pdf (look only)
Photographs on Wikimedia Commons (author and licence on each page; look only), title = file name there: Iwatsuki-STA.East, Iwatsuki.jpg, Iwatsuki Station IMG 3713, Iwatsuki-Sta-W, Iwatsuki Ekimae Koban1, Iwatsuki-Sta-Platform-201706, Iwatsuki-Sta-Gate-201706, Iwatsuki-STA Gate Concourse, Iwatsuki-STA Gate Ticket; Higashi-Iwatsuki-STA Gate, Higashi-Iwatsuki-STA Platform1-2,
Higashi-Iwatsuki Station South Entrance 20120807, HigashiIwatsukuEki2007, Tobu-railway-TD07 (3 pictures of 2019-07-20); Iwatsuki Toki-no-Kane 01, Toki no Kane Iwatsuki 2026-01 ac (1) to (3), (hoju); Saitama Iwatsuki Ningyo Museum 201902; View of the north direction from Iwatsuki Station; Togyoku Taishokan (white clinic at its right edge); Mutsumi-so 2019-07-18;
Condominium in maintenance; Handrail preceding method (a frame scaffold, not a wedge one: use it for the look only); Colors of Midnight Apartment (2615836279); Tokyo Apartment Block (227773659); Apartment building in unidentified location in Japan 022; Outline (5367938874).
About 60 photographs looked at (F11 20, F9 15, F6 26). **Not found**: a photograph of a wedge scaffold with net on a small block in the ward, an entrance hall with letter boxes, an office with pilotis in the ward, a night photograph of the ward's back streets; the parts that rest on them are marked [E].
