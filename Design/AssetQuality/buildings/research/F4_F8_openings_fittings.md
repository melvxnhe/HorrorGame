# F4 windows, F8 doors, balconies, fittings: what they really are, and what ours get wrong

Research of 2026-12-25, for the builders of `bldg/windows.py`, `bldg/balcony.py`, `bldg/fittings.py`, `entrances.py`, `window_rims.py`, the window and door textures and `IwWindow.shader`.
All sizes in mm unless a unit is given. "Left / right" is always **as seen from the street** (= `F.r` in the generator).

**How sure a number is.** `[D1]` = read off a maker's or association's drawing, rule or survey, number = source list at the end. `[P name]` = seen, or measured with a known size as ruler (error about 10 %), in a photograph
of `/home/user/bq/ref/F4` or `F8`. `[C]` = calculated here. `[K]` = general knowledge, not looked up. `[G]` = guess; change it freely when a photograph says otherwise. Nothing here may put a maker's name or a text into the game.

**The filter first** `[C]`, FOV 60, 1080 rows, colour bleed to the RIGHT only, no AA:

| distance | 1 pixel | bleed of 20 px | one grain row (of 240) | what of an opening is left |
|---|---|---|---|---|
| 2 m | 2.1 | 43 | 10 | everything; sash stiles, screen net as a tone, screws not |
| 8 m | 8.6 | 171 | 38 | frame outline, meeting stile as a line of 4 px, reveal shadow, curtain or not, which half is dull; grille only as a tone |
| 30 m | 32 | 642 | 144 | brightness of each half, box / canopy / sill as horizontal lines, colour of the frame against the wall |

So **horizontal** edges (canopy, shutter box, sill, balcony edge, head shadow) stay sharp and carry the read at every distance; **vertical** parts below about 40 mm are gone from 8 m on, and what counts there is their mean tone.
The captures are 960 x 540 and the bleed is not scaled with resolution, so in them the smear is about twice as wide relative to the picture as in the game at 1080p: judge verticals at 1080p.

---
## 1. Windows

### 1.1 Standard sizes `[D1]`
Code = inner width (last digit dropped) + inner height: **16511** = inner 1650 x 1100. Outer size of the usual semi-external frame: W = w + 40; H = h + 70 for windows, h + 30 for floor-length ones.

| Use | Codes (Kanto) | Outer W x H |
|---|---|---|
| living room, tatami room, to the garden or balcony | 16520, 16518 (older), 25620 (4 leaves), 34720 | 1690 x 2030 / 1830, 2600 x 2030, 3510 x 2030 |
| bedroom, waist-high | 16511, 16513, 11911, 25611 | 1690 x 1170, 1690 x 1370, 1235 x 1170 |
| kitchen over the sink | 16507, 11907, 07407 | 1690 x 770, 1235 x 770, 780 x 770 |
| bath, washroom | 07407, 07409, 06005 | 780 x 770, 780 x 970, 640 x 570 |
| toilet, stairs | 06003, 06005, 06009 | 640 x 370, 640 x 570, 640 x 970 |
| widths that exist | w 600, 690, 740, 1145, 1195, 1500, 1600, 1650, 2510, 2560, 3470 | |

- Heads line up at 2000 over the floor in every room; the sill moves (900 for h 1100, 700 for h 1300) `[D1]`. **One head line per storey** is the strongest rule of a real facade; ours have it, keep it.
- Before 2003-04 sizes were counted in shaku (floor windows 1800 high); aluminium house sashes are on the market since 1955-64 `[D1]`. Tatami rooms of old houses: external frames w 810, 1265, 1720, 2630, 3540; h ... 1350, 1550, 1800 `[D1]`.
- New houses since about 2010 `[P f1_C_31, f1_A_42]`: few sliding windows, many **single narrow ones** (outer about 300-440 wide x 770-1170 high, in groups of 2-3, equal gaps). Survey of houses built 2024-25: "decor windows"
  (all that do not slide) 67 %, sliding 32 % `[D2]`. Flats: sliding 60 % `[D2]`.

### 1.2 The section, from outside inwards
**Which half is where** `[D3, D4, D5]`, the same in all sections read: the **outer sash is the RIGHT half**, the inner sash the LEFT half. The insect screen runs on a rail of its own **outside both**; drawn in front of the left half.

| Part | 1980-2000 aluminium, semi-external (window) | floor-length |
|---|---|---|
| frame before the wall finish | 16 (with 30 of cladding); screen rail 6 more `[D3]` | same |
| from the side: sealant, frame fin, gap, sash stile | 18, 15, 6, **50** = glass starts **71** in from the frame edge `[D3]` | stile **70** `[D3]` |
| meeting stile | **37** `[D3]` | 50-60 `[D3]` |
| head: frame + top rail | 35.5 + 41.5 = glass starts **77** under the frame top `[D3]` | same |
| foot: bottom rail + frame | **102** (84 + 3.5 + 14.5) `[D3]` | bottom rail 112 `[D3]` |
| outer glass / inner glass behind the frame face | about **15 / 57** `[D3]` | same |
| four-leaf window, middle | 37 + 13 + 37 `[D3]` | 55 + 13 + 55 |

- **External type** (1965-90 plaster houses, tatami rooms) `[D4]`: a box **58** before the wall, jamb edge only 12, a sloped top you see from below as a second line, sill 31 + rail 84; panes 18 and 55 behind the face. Photographs:
  `[P q16_02, f1_A_10]`: it stands on the plaster like a picture frame and throws a shadow line of about 60 at noon at its foot.
- **Today's resin or mixed frame**: the outside view hides the sash stiles; visible frame about 60-70 all round, slim meeting stile 25-35 `[P f1_A_42]` `[G]`. Two panes with a grey spacer edge of 11-16 `[K]`.
- **Sill**: a thin drip lip, 20-30 out, water marks below its **two ends** on plaster `[P f1_A_10, q16_02]`.
- **Mullion bar**: floor-length silver sashes of 1970-85 have a middle rail (waist rail) at about 40 % height, glass above clear and below frosted `[P f1_A_97, f1_A_38, q13_07]`. One rail makes the period at once.

### 1.3 Colour by period
| Built | Frame colour | sRGB start value `[G]` from the photographs | Glass |
|---|---|---|---|
| 1965-80 | bare silver, dull and chalky today | 0.62 0.65 0.61 `[P f1_A_97]`; dirty 0.43 0.40 0.33 `[P q16_02]` | single 3 |
| 1978-95 | **bronze** (dark olive brown) and black | bronze 0.27 0.23 0.18; black 0.10 0.10 0.10 | single 3-5 |
| 1990-2012 | white or stainless-grey (new "light grey") | white 0.86 0.86 0.84; grey 0.60 0.58 0.55 | double from about 2000 |
| 2012-25 | black strongest, then light grey, white | brown-grey frame in photo 0.44 0.41 0.42 `[P f1_A_42]` | double, coated: greener, mirror stronger |

Shares on new houses: 2022: black 37.6 %, light grey 34.1 % `[D6]`; 2025: order black, light grey, white, 59 % aluminium + resin, 39 % resin `[D2]`. The years of silver and bronze are `[K]` + photographs, no table found.
**One house, one colour, one maker's section.** Mixed colours only where a wing or a single window was renewed (`f1_A_67`: brown shutters beside white windows), and then the new window sits in an added cover frame 60-90 wide `[G]`.

### 1.4 Insect screens (the largest thing missing in our streets)
- Every sliding window has one, except bay windows, shop glass, stair glass that does not open. Half the width + 20, frame in the sash colour, stiles about **25-60** (60 on floor-length ones `[D7]`), a **middle rail** on those above 1.2 m `[P f2_fh_03, f1_A_97]`.
- Net: 18 mesh = 1.15 holes, 24 mesh = 0.84 `[D8]`; grey or black (black in newer houses) `[D8, D9]`. 18 mesh lets 66 % through `[C]`.
- **By day it makes that half dull and flat.** Light mirrored by the glass passes the net twice: x 0.44 in light, **x 0.69 in our gamma values** `[C]`. Photographs, screened half against the free half: 0.44 (`f1_A_42`), 0.54 (`f1_A_97`), 0.73 (`f1_A_10`). Use 0.65.
- **By night a lit room behind it** loses only x 0.83 in gamma values `[C]`; the lit half with screen is a touch darker and softer, and the bright edge of a lamp blooms in it.
- Side: default left. But it is a slider: in four photographs (`f1_A_97`, `f1_A_10` side window, `q16_02`, `f2_fh_03`) the dull half is the right one. Use left 60 %, right 40 % `[G]`, the same on one house front for 3 of 4 windows.
- Casement and louvre windows have it **inside** `[D9]`: nothing to build.

### 1.5 Special glass
- **Frosted (型板)** for bath, toilet, entrance, stairs, and the lower half of old floor windows: 4 mm and 6 mm, today's pattern "kasumi" is fine and even `[D10]`; before about 1985 big figures (leaves, stars, wood grain of 20-60 mm) `[P q19_07 door, dish_00]` `[K]`.
  By day it reads as a **mid grey-green sheet without mirror picture**, with blurred bottles as coloured spots within the lowest 25 cm `[P q16_02]`. Lit at night it glows evenly, brighter round the lamp, no room picture, shadows of bottles only at the foot.
- **Wire glass** 6.8 mm, crossed or diamond net `[D11]`: in fire zones on openings nearer than **3 m (ground floor) / 5 m (upper floors)** to the boundary line or the middle of the street `[D12]`. In Iwatsuki: shops and flats of the commercial streets yes, detached houses in the lanes
  mostly no `[G]` (the zone map was not looked at). Wire net 50 mm mesh `[K]`: visible at 2 m only. Rust stains and one crack from the edge on old ones `[K]`.
- **Louvre windows (ジャロジー)** for kitchen, bath, toilet, 1970-2000 and still sold `[D13]`: glass slats about 100 high with 8-10 overlap `[G, from the drawing D13]`, slats of frosted glass, side brackets every slat, no sash. Always read as **horizontal stripes**, each catching the sky at a slightly
  different angle `[P f1_C_31 right end: 7 slats over about 0.8 m]`; nearly always a grille or a lattice before it, often open a hand's breadth in August.
- **Bay windows (出窓)**, 1985-2005 fashion, projection **< 500**, foot **>= 300** over the floor so that they do not count as floor area `[D14]`; common 250-450 `[G]`. Kinds: box with flat metal roof and side glass `[P f1_C_31, f1_C_41]`, bow of 4-5 panes `[P f1_C_31]`, a wall box with a small
  window in it `[P f1_A_67]`. On the sill behind the glass: flowers, dolls, the back of a curtain. Roof slope 5-10 deg, dark soffit 20-60 over the wall below: a strong horizontal shadow.
- Upper floor-length or low windows carry a **window rail (手すり)**: 2-3 horizontal or 10-14 vertical bars, 0.4-0.8 high, on the frame `[P f1_A_67, f2_fh_03, q19_07, dish_00]`.

### 1.6 Roof over the window (霧除け) and shutters
- **Canopy** `[P f1_A_10, f1_A_50, f1_A_97, f1_C_45, q12_00, dish_00]`: on nearly every plaster or metal-clad house of 1960-90 without a shutter box. Width = window + about 300 each side `[P f1_A_10]`, projection 300-450 `[G]`, front edge 40-60 high in sheet metal, brown, grey-green or rusty; soffit board or mortar.
  Reads as one dark line with a shadow half the window high at noon in August (sun 68 deg high `[C]`: shadow = 2.4 x projection on a south wall).
- **Sliding shutters (雨戸) with pocket (戸袋)**, 1960-2000, `[D5, D15]`:
  - pocket beside the window, on the outer side; front panel w 595, 910, 945-1000; height = window (778 for h 700, 1178 for h 1100, 1878 for h 1800); face stands about **145-155 before the wall** for the semi-external type (187 before the structure), about **200** for the external type;
  - front panel: ribbed metal, ribs horizontal `[P f1_A_97: about 45 fine ribs of 25]` or 9-10 broad ones `[D5]`, or the **same cladding as the wall** in a metal frame `[P f2_fh_03, f1_A_120]`; on old ones plain sheet, painted, rusty at the foot `[P q19_07, dish_00]`;
  - narrow end board 89 deep toward the window with a cut-out for the hand 250 high; leaf 24-30 thick, runs **outermost**; rail of the window stands 90 before the structure.
  - Closed: 2-4 leaves, one vertical joint per leaf, ribs like the pocket.
- **Roller shutter** `[D16]`: box **237 high, about 134 before the wall** (176 before the structure); profile = slope of 50 at the top front, 128 upright, 55 drawn in below; guide rails **65 wide**, about 100 before the wall; so the glass lies about 100 behind the rail face: **a dark deep reveal, the best thing about it**.
  Floor-length types also with bigger boxes (298 / 350 deep). Curtain slats about 45-60 high `[G]`, light grey, white or brown; bottom bar 60 with a lock.
  53 % of new detached houses have shutters, more in Kanto `[D2]`; 98-99 % of these are rollers `[D6]`. Position: `[P f2_fk_12]`: of ground floor shutters in full sun at noon half are **down or a third down** (heat).
- **Security grilles (面格子)**, almost only on the ground floor to lane and side `[P]`: (a) vertical bars, about **95 pitch, bars 15-20**, 8 on a 780 window `[P f1_A_42]`; (b) lattice (diamond) of flat bars, mesh about 60-80 `[P f1_C_45, f2_fk_12, dish_00]`; (c) square lattice 井桁, (d) horizontal bars, `[D17]`;
  (e) wrought scrolls or a bulging X pattern of the 1970s in white or silver `[D18] [P q13_07]`; (f) wooden bars on old houses `[P am3_08, meter_11]`. Frame 20 x 34, stands 42-72 off the wall, **outer face 76-106**, overlaps the frame by about 75 above and below `[D17]`.
- **August**: sudare (reed blind) hangs from the canopy or eave, about 1.0-1.8 wide, 1.5-1.8 long, 100-400 before the glass, **the lower end free, tied with a string or a pole**; stalks 2-4 thick with 6-8 thread lines `[P meter_10, q12_00]`; two hung side by side overlap or leave a gap. The dark window shows through at 20-30 %. Rolled up it is a
  dark cylinder of 80-120 under the canopy `[P f1_A_10]`. Yoshizu (standing reed screen) 1.8-2.4 m leans against the eave. Green nets with bitter gourd or morning glory: net to the eave, **leaf wall 2-2.5 m high, planters at the foot** `[P f1_A_10]`. Shade cloth, silver or beige, two eyelets at the top, two ropes to blocks `[K]`.

### 1.7 How glass really reads
**By day.** Measured in the photographs (gamma values as in our pictures, 0-1; the wall in the same light is the ruler):

| Pane | luma | of the wall |
|---|---|---|
| curtain or lace close behind the glass, free half (`f1_A_97`, `f1_A_10`, `q19_07`, `q13_04`) | 0.65, 0.56, 0.73, 0.71 | **0.81, 0.88, 1.1, 1.0** |
| lace high up, sky mirrored in it (`f1_A_67`, `f1_A_97`) | 0.62, 0.57 | 0.7-0.95 |
| dark room, clean glass, sky mirrored (`f1_A_67` white house, `f1_A_42`) | 0.37, 0.32 | 0.40, 1.2 (dark wall) |
| the same pane at its foot, houses mirrored (`f1_A_42`) | 0.13 | 0.5 |
| screened half (`f1_A_97`, `f1_A_10`, `f1_A_42`) | 0.35, 0.35, 0.14 | 0.44, 0.55, 0.54 |
| in the shade under a deep canopy (`q16_02`) | 0.12 | 0.20 |

1. **Two of three dwelling windows show cloth right behind the glass, and that cloth is light** (white lace, cream, pale green, rose). At 8-30 m a house front is mostly bright panes beside dull panes, not dark holes.
2. The mirror picture runs over cloth and room alike: sky above, houses opposite below, border at the roof line opposite, about level with the middle of upper windows; each sash hangs a little differently, so the border **jumps at the meeting stile**. It is never a diagonal white streak.
3. The two halves are never equal: free / screened, curtain drawn / open, front / back sash.
4. Lace: flat, 60-80 mm folds, hangs to 10-20 over the sill, blue-white by day. Drapes: gathered at the sides, a strip 100-300 wide, or drawn fully (nobody home, bedroom, August heat). Blinds and rollers in newer houses. Shoji stand 60-100 behind the sash: warm white, grid 200-300, one torn square is a cliche `[K]`.
5. On the sill or against the glass: bottles (kitchen, bath), the back of a cupboard, toys, a row of dolls, cleaning things. One thing in one of three windows `[G]`, always **cut by the sill**, dark against the lighter room.

**How strong the mirror must be** `[C]`. A single pane throws back 8 % of the light head-on, 16 % at 60 deg, 39 % at 75 deg; double glazing 15 / 24 / 53 %. This project works in **gamma space**, where 8 % of the light is **x 0.32** of the value and 15 % is x 0.42.
Factor on the picture of the visible sky, over a black room (single / double): head-on 0.32 / 0.42, 45 deg 0.35 / 0.44, 60 deg 0.43 / 0.52, 70 deg 0.56 / 0.65, 75 deg 0.65 / 0.75. What we have, read from the code and `IW_Window_Dark.mat` (`_MirrorFront` 0.13, `_MirrorEdge` 0.65), not measured in Unity:
- dusk: 0.13 x `ReflDusk` 2.05 / sky exposure 0.65 = **0.41**, night 0.47: right, leave it;
- day: 0.13 x `ReflDay` 0.5 / 0.8 = 0.08, plus the engine's own 0.22 x reflection intensity 0.5 = 0.11, together **about 0.19: roughly half of what it should be**. Raise `ReflDay` to about 1.3-1.6 (0.32-0.37 head-on), look at car paint too, it uses the same number.
The sum should be of light, not of gamma values: `out = pow(pow(room, 2.2) + pow(sky * f, 2.2), 1/2.2)`; over a bright curtain the mirror then adds little, over a dark room much, as in the photographs; the plain sum (`c * (1 - share / 2) + m * share`) greys the curtains when the share grows. Try both in one render first.
**The cloth is the bigger half of the fault**: cells of `Bldg_WinDark_Color` have a mean of 0.09-0.29 (rooms), 0.24-0.34 (curtains, lace), 0.24-0.38 (blinds, shoji), 0.39-0.47 (frosted). The shader lifts cloth (x 0.8 at 0.16 to x 1.9 at 0.42, cap 0.7): a cell of 0.34 comes out near 0.55, one of 0.24 stays 0.25. Real white lace behind glass needs 0.55-0.70 in the end:
paint it at 0.50-0.65 and take the lift out, or keep the lift and paint 0.40-0.45.

**At dusk** (sunset 18:30 on 15 August at Iwatsuki, end of civil twilight 18:57 `[C]`; the evening scene is about 10 minutes after sunset): the sky is the brightest thing, so **unlit upper windows are brighter than their wall**, above all to the west and seen along the street. A lit room without closed curtain now shows its ceiling, lamp and upper wall;
seen from the street one looks **up** into a room and sees ceiling, curtain rail, top of a cupboard, never the floor.

**At night** `[P na_00, na_11, n1_00]`: unlit windows are the darkest areas, with one hard small mirror point of the street lamp, and the lamp-lit part of the wall is much brighter than the glass. Lit: closed drape = the colour of the cloth, brightest where the lamp hangs, a **bright slit at top and in the middle**; lace only = a room in soft contrast.
A roller shutter two thirds down with light under it is the most usual lit ground floor window.

**Light colours** `[D19, D20]`: living rooms 68 % LED, 32 % still fluorescent, 7 % bulbs (2023) `[D19]`; a maker advises bulb colour for living and bedrooms, neutral white for kitchen, dining and washroom, cold white for study `[D20]`. No survey gives shares per room; use `[G]`: 45 % neutral white (5000 K), 15 % cold white (6500 K, older houses,
offices), 40 % warm. Against the street picture neutral white looks **slightly blue-green at dusk**, warm looks orange. The curtain colours it: green curtain, green light. Television: a dim flicker of blue-grey on the ceiling, not a blue window.

**Which are lit** (Saitama, weekday means of 2016: home from work 19:07, evening meal 19:16, to bed 23:19 `[D21]`). Nothing measured for windows; `[G]`, per house, not per window:

| | 18:40 | 22:00 |
|---|---|---|
| houses with any window lit | 55-60 % (kitchen, living room; many are not home yet) | 75-80 % |
| windows lit of all | 15-20 % | 15-20 % |
| which | ground floor: kitchen at the side or back, living room. Entrance lamp by sensor or 1 in 3 | bath and washroom (frosted), upstairs bedrooms, stairs; living room behind drape or shutter |
| ground floor shutters closed | 15 % | 50-60 %, a third of them with light at the edges |
| pattern | 1-2 lit windows side by side, the rest dark | 2-3, spread over both floors |

Empty houses (all shut, weeds, no lamp) stay dark on both evenings. A house must never have each lit window in another colour: one or two colours per house.
**Open in August**: 56 % keep the cooler on all night, 19 % do not use it for sleeping `[D22]`. By day and dusk of a 34 deg day: living rooms and bedrooms shut, drapes half drawn, cooler running. Open `[G]`: bath, toilet and stair windows by 50-150 behind their grille (4 of 10 houses), one screened window in older houses without cooler (1 of 5), louvres tilted.
Open = the sash stands **behind or before the other**, one half is screen only (dark, no mirror at all, curtain blown 50-100 out against the net), a doubled stile at one side.

---
## 2. Doors and entrances

| Kind, period | Sizes `[D1]` (inner; outer = + 40 / + 30) | Look |
|---|---|---|
| **Sliding pair** 1960-95 (and today) | w 1600, 1650, 2560 (4 leaves), 3470; h 1900, 2200, with transom 2300 | bronze or silver, 10-14 vertical bars before frosted glass per leaf `[P q19_07, meter_07]`, or two glass fields with a metal kick panel of 600-700 `[P meter_10]`; pull handles 200-300, lock at the meeting stile 0.9-1.0 m high; sill rail 20-30 up |
| **Hinged, one leaf** | w 740, 840; h 2000, transom type 2300 | 1980-95 brown or bronze aluminium with cast pattern and side light; 1995-2010 smooth wood print; now flat with one slit of glass, long bar handle 0.9-1.2 m, two locks |
| hinged + side light or small leaf | w 1095, 1195 (one 840 leaf + 250-350), double 1550, 1650 | side light with frosted glass, lit from inside in the evening |
| **Flat, steel** 1965-90 | leaf about 800 x 1950-2000, frame 40-50 `[P q14_05]` | one flat colour (red-brown, blue, green, cream), **letter slot** 250 x 40 at 0.9-1.0 m, eye at 1.5 m, round knob, transom of frosted wire glass above, gas and electricity meter beside the head, kitchen window with bars on the corridor side |
| back door (勝手口) | w 600, 690, 740; h 1800, 2000 | aluminium, frosted or tilting glass in the upper half; a step of concrete or a beer-crate; bin, sandals, tap |

- 8 of 10 new hinged doors have a **wood print**, black 9 % `[D2, D6]`. Leaf face 40-60 behind the frame face, frame 30-40 before the wall `[D1 for W, H; G]`.
- **Ground**: floor of a timber house stands 500-600 over the garden; entrance floor 150-200 lower than that; so outside 2-3 steps of 150-180 x 300 and a porch of 1.2-1.8 x 0.9-1.5 m `[K/G]`. Tiles 100 (old: brick-red, brown, with a nosing row) or 300 (new: beige, grey stone look), joint 5-8; the front edge of old ones chipped, moss in the joint at the wall `[P f1_C_45]`.
  In row houses and old lanes: no porch, one 100-150 sill on the street `[P q13_04, meter_10]`.
- **Beside the door, handle side**: intercom plate about 100 x 130-150 with lens, centre about 1.3-1.45 m `[G]`; blank name plate 200 x 80 or 180 x 180 stone; wall post 360 x 250-330 x 120 or slot in the gate pillar; red or silver tin post on old houses `[P q08_03, meter_07]`; wall lamp 1.8-2.1 m high beside or centred above the head `[P f1_C_31: round lamp beside the canopy]`; small blue or
  green metal number plate = leave out or blank.
- **Lamp**: old: round milk-glass bowl on the soffit or a square lantern, yellowed, insects in it; new: LED bracket or downlight in the canopy, sensor head as a 60 mm ball. Colour warm (2700-3000 K) in 8 of 10 `[G]`. It lights the **leaf and the step**, falls off within 1.5 m.
- **What stands there** `[P meter_10, meter_11, q13_04, q19_07, q14_05, dish_00]`: 3-9 pots in a row on the wall foot (terracotta boxes 650 x 250, blue and white plastic, a crate as a bench), umbrella over a grille bar or in a stand, broom and dustpan hung on the wall, PET-bottles or watering can, a mama bicycle parallel to the wall, a child's bicycle,
  a covered scooter, delivery box of cool-food service (blank), garden hose. Shoes: garden clogs or sandals only, never a row of indoor shoes outside `[K]`.
- **Ageing**: bronze aluminium goes chalky grey from the foot and on the sun side; white powder at the sill rail; hand-polished patch round the handle; kick panel dented; wood print bleached to orange-grey on the lower third; steel doors of flats: rust only at the foot and around the slot, as **small blisters and a brown edge of 10-30**, not flames.

---
## 3. Balconies

| Type | Where | Section |
|---|---|---|
| **A: aluminium kit on posts** or set on the porch roof | 1975-2010 houses, added in front of the south rooms | `[D23, D24]`: depth (centres) **885** or **1185** (585-1785), lengths 1820, 2730, 3640; floor height + **1130-1142** to the rail top; front beam **155-180** high x 70; posts **70 x 70** at both ends (middle post on coupled kits); top rail 66-75 wide x 45-80 high, some with a second round rail 109 above; bars **24 x 20 with 109 clear = 133 pitch**, or **40 x 28**; deck of hollow boards 30 thick across, falls 1/100 to the front beam, one pipe d **45** down a post. Colours black, bronze, stainless, white, one with the sashes |
| **B: waist wall in the house cladding** | 1990-today, over the ground floor or cantilevered 0.9 m | wall 1000-1150 high `[P f2_fk_12, n1_00]`, 130-160 thick, **metal coping 150-190 wide, 20-30 lip**, soffit in white board with a dark gap line at the wall, often a second cladding colour, a low rail (200) above it, 2-3 slots 100 x 300; a gutter head and pipe **outside on the front or side face** running back to the wall `[P f2_fk_12]` |
| **C: recessed (loggia)** | 1985-2010 houses, flats | flush with the wall, dark inside, roof above; bright only at the laundry |
| **D: concrete gallery of flats** | 1965-today | slab edge 180-250, concrete end pieces, bars or panels between; vertical drain pipe d 75-100 with one **elbow per floor** `[P q18_03]`; soffit stains round the elbow; hoods and hooks under the slab above |
| **E: iron, rusting** | 1955-80 | painted angle and round bars (blue, green, red-brown), wooden or corrugated floor, corrugated plastic roof on thin iron posts `[P balcony_00, q14_05, q19_07]` |

- **A concrete slab on a timber house does not exist.** Rail rule: 1100 or more over the floor on flat buildings (building code article 126), which kits follow; clear gap 110 or less `[K]`.
- Many A and B have a **clear or smoked polycarbonate roof** on curved or flat aluminium rafters, 0.9-1.2 deep, 2.2-2.5 over the floor `[P f2_fk_12, f1_A_67, f1_C_31, balcony_00]`: laundry hangs under it; it is what one sees first from the street.
- **Flats**: partition boards between units: gap about 150 or less over the floor, break-out field at least 600 x 800 `[D25]`, whole board about 900 x 1800 white or cream in a metal frame, sign field = blank sheet; escape hatch steel lid about 700 x 700, opening for a circle of 0.5 m `[D26]`, at least 600 off the partition `[D25]`, hatches of two floors
  0.6 m apart sideways `[D27]`; from below one sees the lid as a grey square in the soffit.
- **Laundry gear**: pairs of arms 550 long, plate 44 x 160, on the waist wall or on the window wall, dark bronze, white or steel `[D28]`, 1.5-1.7 m or (now) below the rail; under slabs: pairs of **ceiling hangers, a V of thin rods** `[P q18_03]`; poles d 25-32, 2.6-4 m, steel with blue or stainless skin `[K]`. Garden: two posts with cross arms or concrete feet, two poles `[P q16_00, f2_fh_03]`.
- **What hangs, 10-16 h in August**: per household 8-20 pieces `[P lau_13, f2_fh_03, q18_03]`: T-shirts on hangers (bodies 450-550 wide, hems never level, sleeves hang forward), two or three towels folded over the pole, one or two **pinch hangers** (frame 650 x 350, 20-40 clips) with socks and underwear, trousers upside down, sheets as large white planes; colours mostly white, navy, black, grey;
  one red or yellow thing. Futons over the rail 10-14 h on fine days with 2-3 big clips; **in mid-August rarer than in spring** `[G]`. 47-60 % of people dry outside, 29-39 % inside `[D29, D30]`.
- **At 18:40**: 8 of 10 taken in `[G]`; the empty hangers and the folded pinch frame stay on the pole. At 22:00: hangers only, one forgotten towel in 10 `[G]`.
- Outdoor units stand on the floor at the window side, or hang under the slab above. Also: slippers, a green pail, a broom, planters, dish on the rail (south-west), reed blind tied to the rail as a screen `[P q18_03, balcony_00]`.

---
## 4. Fittings on the wall

### 4.1 Sizes
| Thing | W x H x D | Height, place | Colour and look |
|---|---|---|---|
| **Outdoor unit**, small room (2.2 kW) | 675 x 539 x 240 `[RESEARCH.md 2.6]` | ground: feet on two plastic blocks 60-100 high, 50-100 off the wall; upper floor: on the canopy or porch roof, on a wall bracket, on the balcony | ivory 0.80 0.78 0.72, old ones yellowish; **round fan opening on the left two thirds**, d 400-460, guard = **concentric rings + 8-12 rays** or a square field of fine rods `[P meter_10, ac_00, na_00]`; right third blank with a valve cover on the side; back and left side fins, dark |
| living room (4.0 kW) | 799 x 630 x 299 `[D31]` | | two sizes in one street make it real |
| pipe cover (化粧カバー) | **76 wide x 63 deep** (small), 99 x 70 (large) `[D32]`; wall cap 83 x 205 `[D33]` | from the wall cap at 2.1-2.4 m down **to 300-500 over the ground**, then open pipes to the valve | ivory, brown, grey, black, white; joints as 3 mm lines, elbows, a strap piece at the foot |
| the same without cover | bundle d 60-80 wrapped in cream tape, spiral 50 wide, sagging between 2-3 clips | in half of the houses built before 1995 `[G]` `[P f1_A_10, dish_00]` | tape grey, peeling at the bends |
| drain hose | d 16-20 outside `[K]` | leaves the bundle at the foot, ends open 50-200 over the ground or in a drain | ivory, ribbed, brittle; a damp dark patch below in August (each running unit) |
| **Gas meter** N4 / N6 (house) | **195 x 262 x 156**, connections **130 apart**, on top `[D34]`; small N1-2.5 174 x 212-232 x 133-138 | 0.5-2.0 m: at the foot, or beside the door head in row houses `[P meter_10, q00_04, q14_05]` | **off-white** die-cast, upper part with the counter window, lower part a shield shape with screws round the edge; two pipes **up into 180-deg bends**, cock with a lever at the inlet `[P meter_05, q00_04]` |
| gas pipes | d 27-34 `[K]` | up the wall from the ground, clips each 1-1.5 m | cream or grey paint, rust at the threads |
| propane pair (no town gas) | two cylinders 50 kg: d 370 x 1300 `[K]` | on a slab at the side wall, chain at 1 m, regulator and meter above `[P f1_A_42]` | grey, foot rusty |
| **Electricity meter**, smart | 60 A: **152 x 214 x 99**, 120 A: 179 x 234 x 100 `[D35]`; with terminal cover below about 330 high in all `[P q00_04]` | 1.8-2.2 m `[K]`, `[P f1_A_42: centre about 2.05]` | **black or dark grey** body on a cream back board 220 x 350, or in a **box 290 x 410 x 150** with a window (white, grey, black) `[P f1_A_42, f1_C_31, f2_fk_12]`; old round glass type with hood on empty houses only |
| **service entry** | cable d 10-15, black | from the pole to an insulator or eave hook at 3-5 m, a **drip loop of 200-300**, then down in a cream pipe d 22-28 to the TOP of the meter `[P q00_04, meter_10, f1_C_31]` | beside it telephone / fibre box 120 x 180 x 40 and its thin cable |
| **Gas heater**, hot water only | 350 x **600** x 240 (older 520 x 350 x 215) `[D36]` | hung: top at 1.6-1.9 m `[P meter_11]`; standing type on the ground `[P q16_02]` | ivory or silver; exhaust slot top centre, small louvre below; **pipe cover** of 450-650 under it `[D36]` or 4-5 bare pipes in grey foam |
| gas heater with bath function | **470** x 600 x 240 `[D36]` | bath side of the house | the usual one of 1995-2025 |
| heat pump boiler (エコキュート) | tank 600 x 1810 x 680 + **pump unit 799 x 672 x 299 beside it** `[RESEARCH.md 2.6]` | concrete slab 100-150 high | tank: beige steel box on 3 legs, seam lines; two lagged pipes between them |
| **hood, 100 pipe** | about 215 wide x 200-217 high x **80-105 out** `[D37, D38]` | 2.1-2.4 m per floor (bath, toilet), under the eave upstairs | stainless, silver, white, brown, black to the wall; round back plate, **quarter-dome open below**; grey streak of 100-300 under it on pale walls |
| hood, 150 pipe (kitchen) | about 265-270 x 266 x 102-130 `[D37, D38]` | 2.1-2.4 m | grease-brown streak |
| kitchen fan box (before 1995) | 350-450 square, 250-400 deep, sheet metal, sloped front open below `[P meter_10 (cylinder type), q14_01]` | over or beside the kitchen window | galvanised, rust, grease |
| small round inlet (24-h ventilation, since 2003) | d 130-160, flat, 30-50 out | 1 per room at 1.8-2.2 m in new houses | wall colour |
| dish 45 cm | 450 x 500, on arm 300-400 | balcony rail or wall to the **south-west, 38 deg up** (Tokyo) `[K]` | white-grey; cable with one loop |
| UHF aerial | boom 1.0-1.8 m, 14-20 elements; mast 1.8-3.6 m, 4 guy wires `[P f1_A_10, f1_C_45, q14_06]` | roof ridge; new houses: flat panel 230 x 590 x 100 at the gable `[K]` | thin dark lines |
| tap | post 70 x 70 x 900 with basin 400 `[K]`, or wall tap at 300-600 | near the door, garden corner | hose in green or blue, coil on a hanger |
| sensor lamp | two heads d 80-110 on a base, 2.3-2.8 m `[P f2_fk_12]` | carport, back door | black or white |

### 4.2 How the lines run (one drawing for the builder)
1. **Everything serves a room.** Kitchen: hood 150 or fan box, window 1690 x 770, gas pipe, waste pipe d 60-75 into the ground. Bath: frosted window, hood 100, heater within 1-2 m. Toilet: small frosted window, hood 100, vent pipe d 40-60 up to the eave (houses before 1985: a tall pipe d 100 with a cap `[P q16_02: three of them]`).
2. **Gas**: comes out of the ground (d 27-34) -> cock -> up over a bend into the meter's top left -> top right over a bend -> down and along the wall at 300-400 (clips each metre) -> heater from below, and into the wall at the kitchen. **Never ends in the air.**
3. **Water**: two pipes (cold, hot) + two bath pipes in grey or white foam d 30-40 from the heater's foot down into the ground or into the wall at 200-400. Condensate pipe on new heaters.
4. **Electricity**: pole -> eave hook with loop -> cream pipe -> meter -> pipe out of the box's foot or back **into the wall**. The meter stands at the front corner nearest to the pole, readable from the lane.
5. **Cooler**: hole through the wall behind the indoor unit at 2.1-2.4 m -> cap -> cover straight down (upper floor: right down over the ground floor wall, 4-5 m) -> unit. One bend at most; it dodges windows, never crosses them.
6. Downpipes are at the corners and before all the others; cables are clipped along the eave, along corners and beside downpipes, not across free wall, on tidy houses; on old ones they cross freely with 20-50 sag `[P q00_04, meter_10, f1_C_30]`.
7. **All of it is on the side and back**, 2-4 things to the street at most: meter, one unit, hood. Density on the utility side: 8-15 things on 6-8 m of wall `[P q16_02, meter_11, na_00]`.

---
## 5. What ours get wrong, ranked

Looked at: `Captures/world/unity/Iwatsuki_{Day,Evening,Night}/{spawns,views}` (state of 2026-12-24; the Day `walk/` set is older and not used), offline renders in `Captures/world/fill/` (older rounds: for form only), the code and the PNGs. Tool: G geometry, T texture, S shader.

Measured in our day pictures (luma, pane / wall): `spawn_start` upper left window 0.17 / 0.29 = 0.59 and its small window 0.55; `st_lane_corner` left house 0.31 and 0.24 / 0.71 = **0.44, 0.34**; its grey building 0.22 / 0.52 = 0.42. `spawn_origin` upper left 0.26 and 0.23 / 0.52 = 0.50, 0.44. **None of these seven panes reaches 0.6 of its wall; in the photographs the free halves with cloth behind them reach 0.7-1.1** (table 1.7; chosen patches, not a random sample).

| # | Fault, picture and place | Repair | Tool at 2 / 8 / 30 m |
|---|---|---|---|
| 1 | **Windows are grey holes by day.** `st_lane_corner` left house, `st_junction` rows of dark squares, `spawn_start` upper left (reads as a ribbed grey panel, not as glass). Lace cells in `Bldg_WinDark` are 0.24-0.34 grey; real 0.55-0.75 | light lace, cream and pale curtains in 60 % of dwelling panes at 0.8-1.0 of the wall; per half, not per window; day mirror from about 0.19 to 0.32-0.42 head-on (1.7) | T+S / **S** / **S+T** (only the tone per half counts) |
| 2 | **No insect screen anywhere**, both halves equal; the outer sash is on the wrong side (left) | quad 25 before the outer glass in one half, frame 25-30 with middle rail; net as tone x 0.65, no mirror of its own; outer sash to the RIGHT. Free: 2 triangles for the net, 8-12 for the frame | G+S / S / S |
| 3 | **One window for all houses**: pale grey frame, 35 mm face, 1690 x 1170, black on box houses. `r122_south_houses_day`, `gallery_back0_r1`: 1970s and 2010s houses have the same windows. The sash painted in the picture is pale even in brown and black frames | era kit per house: silver external box, bronze and black semi-external, white, new slim black; sizes and window kinds of table 1.1; sash as geometry, **remove it from the picture** (atlas = cloth and room only) | G+T / G / tone |
| 4 | **Nothing round the opening**: no canopy, no pocket, no bay window, no louvre window, no window rail. All day views; houses are flat plates at 30 m | canopy on 60 % of pre-1990 houses, pockets on 40 % of them, bay window 1 on 1 of 5 houses of 1985-2005, louvres on 1 of 3 kitchens or baths, rails on low upper windows `[G]` | G / **G** / **G** (horizontals survive the filter) |
| 5 | **Shutter box a plain bar**: 230 x 220 deep, sharp, brown, same on every window (`st_lane_corner`, `st_origin_fronts`); rails 45, glass hardly behind; closed shutter without bottom bar | box 237 x 134 with sloped top and drawn-in foot; rails 65 standing 100 out; glass 100 behind = dark reveal; curtain positions 0, 1/3, 2/3, all; slat relief 45-60 | G / G / G + T |
| 6 | **Sash proportions**: 35 frame + painted stile, top rail 30, bottom 30: too slim, glass too large. Real: 77 above, 102 below, 71 beside the glass, meeting stile 37 | the numbers of 1.2 | G / G / - |
| 7 | **Balcony = concrete slab on a wood house**, bars 18 at 110, floating laundry pole, no drain, no roof, no posts (`gallery_balcony_house_r1`, `st_lane_corner` left and right, `st_start`) | types A-E by period: kit with 180 beam, 70 posts, 133 pitch; waist wall in cladding with coping and outside pipe; polycarbonate roof on 1 of 3; concrete only for flats | G / G / **G** |
| 8 | **Lit rooms look like lamp shades**: orange-red curtains (`gallery_balcony_apartment_r1`, `r122house_n07_evening`), yellow-green and salmon panes, equal brightness, square "lamp" and blue "TV" in `Bldg_WinLit`; in the filter `st_start` right: a yellow label on the wall | cloth lit from behind: pale, brighter toward the lamp, slit in the middle; 1-2 light colours per house, 60 % neutral or cold white; look up into the room: ceiling, rail, cupboard top | S+T / S+T / tone + colour |
| 9 | **Sudare is a yellow board**: `spawn_west`, `spawn_start` right, `st_start`: opaque, straight, tight on the corrugated wall, light only in the strip below (`li_home`) | hang from canopy or eave, 100-400 before the wall, cut-out or 25 % see-through, 6-8 thread lines, lower edge crooked by 10-30 and swung out, 1 of 4 rolled up; two half-width ones; fewer on corrugated backs | G+T / T alpha / tone |
| 10 | **Meters and heater wrong and not joined**: heater 350 x 530 x 170 with foot at 0.62 m; meter a plain grey box 220 x 250 with **pipes from below**; electricity box at 1.55-1.85 m with a 0.45 m pipe that ends on the wall; nothing reaches the pole | sizes and heights of 4.1; gas over two bends on top, off-white shield shape; meter at 1.8-2.2 m with pipe to the eave and drop wire with loop; heater 600 high, top at 1.7-1.9 or standing, pipes to wall and ground | G / G / - |
| 11 | **Outdoor unit**: 7 straight horizontal bars; always one size; always a neat duct; heat pump boiler without its pump unit | rings and rays as one alpha-tested or normal-mapped disc over a dark cavity; sizes 675 / 799; tape bundle on old houses; pump unit | T+G / T / tone |
| 12 | **Hoods are cubes** (180 box with lid) | quarter-dome on a round plate, 215 x 210 x 95 and 268 x 266 x 115; streak below | G / G / - |
| 13 | **Grille**: one kind, 105 pitch, before one window type; in `st_start` upper left of ground floor reads as a vent | five kinds of 1.6, outer face 76-106 off the wall, black on new, silver or bronze on old; lattice as geometry near, alpha beyond 12 m | G / tone / tone |
| 14 | **Frosted glass is blocky noise** and shows a mirror picture like clear glass | even grain below 3 mm, no sharp mirror (rough sky tone only), bottle shadows at the foot | T+S / S / tone |
| 15 | **The day and night picture of one window do not match**: evening shoji becomes a blind at night (`WinLit` and `WinDark` rows 2 differ) | one table "what hangs in this window" for both textures | T |
| 16 | **To check, not proven**: `st_start` evening, unlit upper left pane 0.12, wall 0.11, sky 0.23-0.36: it does not catch the sky. The mirror strength at dusk is right by number (1.7), so either this pane mirrors the dark side of the sky or the roofs (x 0.4), or the baked light (`ReflFullAtDusk` 0.06) cuts it | render the pane with the mirror alone; if it is the occlusion, let sky-facing directions pass | S |
| 17 | Doors: rust like flames on the green steel leaf, wood print orange, canopy the same on all, one lamp type; door on the plain side wall of a warehouse without step, tap or light | table 2; small blisters; lamp types; step and clutter per period | T+G / G / tone |
| 18 | Laundry: flat, equal shirts in a row, pastel, still out at dusk (`gallery_balcony_apartment_r1`) | 6-8 shapes with folds and a tilt of 5-15 deg, hems uneven, white / navy / black; by 18:40 80 % taken in, hangers stay | G+T / G / tone |
| 19 | Nothing is open in August | states of 1.7: screen-only half, 100 mm gap at bath and toilet, blown lace | G+S / S / - |
| 20 | No traces: below sill ends, hoods, unit feet, pipe clips | belongs to F2 decals; give it the places (list of anchor points per house) | T |

**Order by gain per hour** `[G]`: 1 (one texture, one number, all distances, every day picture), 2, 8, 4, 5, 7, 3, 9, 10, then the rest. Numbers 1, 2, 8, 14, 15 need no new silhouette and almost no triangles.
**Budget hints** `[G]`, rough count from the code: semi-external window with real stiles, rails, screen frame and net about 180-220 triangles against about 130 now (hidden faces already left out); canopy 12-20; pocket 20-30 (ribs in the texture); shutter box 14; kit balcony of 2730 x 885 with 20 bars about 300. The room is there if grille and rail bars lose hidden faces and turn into alpha strips beyond the first row of houses.
**What not to spend on**: crescent locks, screws, wire in glass, mesh of the net, slat joints under 5 mm, frost pattern figures beyond the front row: below one pixel at 2-3 m or eaten by the grain.
**Do not undo**: the traced room (IW_ROOM), light on the wall round lit windows, the small tilt per pane, heads on one line, frames in cut openings: these are already better than in most games.

---
## 6. The sceptic's checklist
Use a photograph beside the picture. A "no" is a fault to write down with picture, place and number.

### Windows
1. By day, do at least 40 % `[G]` of dwelling panes reach **0.8** of the luma of their own wall in the same light, and none of the clean ones fall under 0.35 of it unless they lie in shade?
2. Do the two halves of at least 8 of 10 sliding windows differ in luma by **15 %** or more?
3. Has every sliding window that can open one screen half, at x **0.55-0.75** of the free half by day?
4. Is the outer sash the **right** half (seen from outside), and does its meeting stile hide the other one?
5. Glass starts **70-80** below the frame top, **95-110** above its lower edge, **65-75** in from the sides (aluminium, before 2010)?
6. Is the meeting stile 35-40 wide, on floor-length windows 50-60?
7. Do frames of external type stand 50-60 before the wall and semi-external ones 10-25?
8. Are all windows of a house in **one** frame colour (or is the odd one visibly a renewal)?
9. Do at least **four** frame colours occur in one street view, and does each fit the age of its house?
10. Do all heads of a storey lie within 20 mm of one line, except stairs and toilet?
11. Are outer widths taken from the table (640, 730, 780, 1185, 1235, 1540, 1690, 2550, 2600, 3510), +- 10?
12. Is there no diagonal white streak and no frame painted inside a frame?
13. Do roofs mirrored in upper panes jump by 10-60 mm at the meeting stile?
14. At dusk, are unlit upper windows that mirror the western sky **brighter** than their wall?
15. Do roller boxes stand 120-145 out (not 220) with a sloped top, and lies the glass 90-110 behind the rail face?
16. In a street of 1960-1990 houses, does every second window have a canopy, pocket or box that makes a horizontal shadow of 100 mm or more?
17. Is the light of one house in at most two colours, and are 50-70 % of all lit windows in a view neutral or cold white?
18. Can one see a lamp shape as a rectangle, or a saturated blue or orange-red pane (saturation above 0.6)? (must be **no**)
19. At 22:00, are half of the ground-floor shutters down, a third of those with light at an edge?
20. Do bath and toilet windows glow evenly, without a room picture, and do 4 of 10 houses show one of them open by 50-150?
21. Do sudare hang free by 100 or more, show the window through them, and differ in height by 20 or more between neighbours?
22. Does the same picture (cloth + things) never appear twice in a view, nor change its kind between evening and night?
23. At 30 m through the filter, can one still tell a 1975 house from a 2015 one by its openings alone?

### Doors, balconies, fittings
1. Does every pipe and cable end in the ground, in the wall, in a device or at the eave (none in the air)?
2. Gas meter 195 x 262 x 156 (or 174 x 232 x 138), off-white, **both pipes from above**, 130 apart?
3. Electricity meter centre at 1.8-2.2 m, with a line up to the eave and on to the pole with a loop of 200 or more?
4. Heater 600 high (350 or 470 wide), with 3-5 pipes or a cover down to 200-400 over the ground?
5. Do outdoor units occur in two sizes (675 and 799 wide), on ground, bracket, roof and balcony, and is there one for each 1-2 inhabited rooms?
6. Is the fan guard round (rings, rays), with a dark cavity behind it?
7. Is the pipe cover 76 wide x 63 deep, straight, starting at a cap at 2.1-2.4 m, and do a third to a half of the old houses have taped pipes instead?
8. Are hoods open **below** only, 200-270 high, at 2.1-2.4 m, one for each bath, toilet and kitchen?
9. Is there no concrete slab balcony on a timber house?
10. Kit balcony: depth 885 or 1185, rail top 1100-1142 over the floor, front beam 155-180, posts 70, bar pitch 130-155?
11. Has each waist-wall balcony a metal coping of 150-190, a drain pipe that joins a downpipe, and a soffit in another material?
12. Flats: partition board per unit, blank sign sheet, vertical drain with an elbow per floor, hanger pairs?
13. Laundry at noon: 8-20 pieces in at least 5 shapes, white and dark leading, no two equal neighbours; at 18:40 on at most 2 of 10 balconies?
14. Door leaf sizes from the table (740-840 x 2000; sliding 1600-1650 x 1900-2200), handle at 0.9-1.1 m?
15. Porch: risers 150-180, treads about 300, top at or under the threshold, and does the lamp light the leaf and the step?
16. Three or more things of everyday life within 1.5 m of 7 of 10 doors, none in the way of the leaf?
17. Rust only at foots, cuts and fixings, brown edge 10-30 wide?
18. Utility side: 8-15 things on 6-8 m of wall, each beside the room it serves; street side at most 4?
19. Is no maker's name, no text, no house number to be read on any device, post, plate or partition?
20. Do all fittings together keep 10 mm or more from each other and from openings (no pipe through a window, meter behind a downpipe)?

---
## 7. Sources
Drawings, rules, surveys:
- [D1] [Sash association, standard sizes for wooden houses, 2021](https://www.jsma.or.jp/Portals/0/images/useful/houreikijun/kikakusunpo(20210426).pdf)
- [D2] [Sash association, building material survey, March 2026](https://www.jsma.or.jp/Portals/0/images/statistics/pdf/chousagaiyou2603.pdf); [D6] [the same, March 2023](https://www.jsma.or.jp/Portals/0/images/statistics/pdf/chousagaiyou2303.pdf)
- [D3] [Semi-external window, 1997](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/1997/MDD_879676.pdf); [D7] [the same range, more sections](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/6/MDD_879666.pdf); [D4] [External window](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/8/MDD_879678.pdf)
- [D5] Shutter windows with pocket, installation sheets MDD_879680 (external, 2003) and MDD_876364 (semi-external), same server, local copies in `/home/user/bq/ref/F4/pdf/`; [D15] [pocket panels, sizes](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/2003/MDD_875992.pdf), [for entrances](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/2013/MDD_874254.pdf)
- [D16] [Roller shutter window](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/7/MDD_877227.pdf); [D17] [grilles, lattice and square](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/2016/MDD_876426.pdf), [frame-mounted grilles](https://assets.lixil.com/content/dam/lixil-assets/manual/oldmpi/2016/MDD_879145.pdf); [D18] [cast grille](https://assets.lixil.com/content/dam/lixil-assets/manual/201906/MAJ-800E.pdf); [D13] [louvre window](https://assets.lixil.com/content/dam/lixil-assets/manual/201910/MAN-58.pdf)
- [D8] [Insect screen nets, mesh and colour](https://curama.jp/magazine/1963/); [D9] [screens by window kind](https://allabout.co.jp/gm/gc/456025/)
- [D10] [Figured glass](https://glass-wonderland.jp/cms/wp-content/uploads/2019/05/2024_s09-116_suri-kataita-glass.pdf); [D11] [wire glass](https://glass-wonderland.jp/cms/wp-content/uploads/2019/05/2024_s09-117_wire-glass.pdf); [D12] [fire rules for glass](https://glass-wonderland.jp/cms/wp-content/uploads/2020/10/2024_g08_104-.pdf); [D14] [bay windows and building area](https://www.city.setagaya.lg.jp/documents/3826/4-92-1a.pdf)
- [D19] [Household energy survey, lighting, 2023](https://www.env.go.jp/earth/ondanka/kateico2tokei/energy/detail/08/); [D20] [light colours, survey 2025](https://panasonic.jp/topics/2025/03/000001024.html); [D21] [Saitama, use of time, 2016, page 23](https://www.pref.saitama.lg.jp/documents/2646/syakaiseikatukihontyosaseikatujikan.pdf); [D22] [cooler at night, 2025](https://www.cross-m.co.jp/hubfs/Report/release_files/news_release_20250724.pdf)
- [D23] [Balcony kit, 2006, page 9](https://assets.lixil.com/content/dam/lixil-assets/manual/oldext/200605/TOS00406.pdf); [D24] [balcony kit, 2016, page 8](https://assets.lixil.com/content/dam/lixil-assets/manual/oldext/201607/MAG-918D.pdf); [D25] [partition boards and hatches, Kashiwa](https://www.city.kashiwa.lg.jp/documents/229/dai3syoudai3setu.pdf); [D26] [hatch standard](https://www.fdma.go.jp/laws/tutatsu/assets/040415yo85.pdf); [D27] [hatches, Utsunomiya](https://www.city.utsunomiya.lg.jp/_res/projects/default_project/_page_/001/033/809/hinan.kigu.pdf)
- [D28] [Laundry arm 550](https://www.cainz.com/g/4971771040761.html); [D29] [drying outside 59.7 %](https://www.cross-m.co.jp/report/life/20220601laundry/); [D30] [47 %](https://news.allabout.co.jp/articles/o/77998/)
- [D31] [Outdoor unit 4.0 kW](https://panasonic.jp/aircon/products/CS-EX405D2/spec.html); [D32] [pipe cover](https://jp.misumi-ec.com/vona2/detail/221005506528/); [D33] [wall cap](https://www.monotaro.com/g/00178239/) (the page gives letters; which is width and which depth is my reading); [D34] [gas meters, page 3](https://ak.azbil.com/asset/document/product/gas/gas_all_catalog.pdf); [D35] [smart meters](https://www.mitsubishielectric.co.jp/fa/products/pmng/pmd/pmerit/whm_smart/index.html)
- [D36] [Gas heaters](https://paloma.co.jp/vc-files/paloma/product/catalog_241_30.pdf); [D37] [hood, deep](https://www.monotaro.com/g/00532617/), [D38] [hood, flat](https://jp.misumi-ec.com/vona2/detail/221006350874/) (letters, my reading as in D33); [form and fixing](https://dl.mitsubishielectric.co.jp/dl/ldg/wink/ssl/wink_doc/m_contents/wink/FAN_IB/876hb2104.pdf)

Photographs: `/home/user/bq/ref/F4/` and `F8/`, one line per file in `SOURCES.tsv` (Flickr and Wikimedia Commons, for looking only). Read closely: `f1_A_10, 16, 38, 42, 50, 67, 97, 113, 120, f1_C_30, 31, 41, 45, f2_fh_03, f2_fk_12, q00_04, q12_00, q13_04, q13_07, q14_01, 04, 05, 06, q16_00, 02, q18_01, 03, q19_07, am3_08, n1_00, n6_02, n8_03, na_00, na_11` and
`F8: meter_05, 07, 10, 11, balcony_00, ac_00, lau_13, dish_00`. Many show Osaka, Kobe or Tokyo, few show Saitama for certain: forms and devices are the same all over the country, rendering colours may lean west.

**Not found, so open**: a survey of lit or open windows by the hour; the years in which frame colours changed; the fire zone map of Iwatsuki; the utility's own sheet for meter heights (page refused); pictures of ordinary Saitama lanes after dark with lit rooms (the night half of 1.7 rests on six night photographs, reasoning and guesses).
