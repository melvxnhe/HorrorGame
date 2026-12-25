# F1 house forms and F7 boxes and sheds: what stands on such streets, and what to build

Research of 2026-12-25 for the builders of `bldg/house.py`, `bldg/yard.py`, `bldg/boxes.py`, `bldg/sheds.py`. Form only. Window sections, doors, balcony parts, fittings: [F4_F8_openings_fittings.md](F4_F8_openings_fittings.md);
wall and roof surfaces, joints, ageing: [F2_F3_walls_roofs.md](F2_F3_walls_roofs.md); equipment, block and tile sizes: `Tools/world/upgrade/RESEARCH.md` part 2 (`[R]`). Not repeated here.
**How sure a number is.** `[S#]` = source list at the end (statistics, laws, drawings). `[P name]` = seen in a photograph, sizes from a known part as ruler (about 10 %). `[M]` = measured in our layout file or generator code.
`[C]` = calculated here from the others. `[G]` = guess, change it when a photograph says otherwise. "Left / right" = as seen from the street. sun (寸) = rise per 10 of run: 3 sun = 16.7°, 4 = 21.8°, 4.5 = 24.2°, 5 = 26.6°, 6 = 31°.

## 0. The seven findings that decide the work
1. **The upper floor is smaller than the ground floor, and a second, lower roof (下屋) fills the difference.** Ministry model house: 0.77 `[S4]`, real builder's drawing: 0.83 `[S5]`. All our type A houses: 1.00, one box, one lid `[M]`.
   Our footprints make it necessary: median 69.9 m² of ground `[M]` x 2 = 140 m² of floor; the mean owner-occupied dwelling of the prefecture has 105.9 m² `[S1]`, new houses in the ward 79-112 m² `[S2]`. Upper / ground should be 0.5-0.8 for most.
2. **The four sides are four different drawings.** Glass share of the wall: south 37 %, east 11 %, north 6 %, west 6 % `[S4]`; 22 / 12 / 5.5 / 5 % `[S5, C]`. Ours: about 15 % on the street and 8.5 % on each flank, whichever way the house looks `[C, the generator's rules run over our houses]`,
   in two sizes, evenly spaced, at one sill height, and **never a floor-length window on the ground-floor front** `[M]`.
3. **The compass decides the front.** Of our 71 walkable type A houses only 12 have a street front that looks south; 30 look north, 20 west, 9 east `[M]`. A north front shows toilet, bath, stairs, kitchen, meters and hardly ever a balcony
   `[S4, P A_42, D_42]`. Ours puts a balcony on the street front of 80 % of all houses `[M]`, so on about 24 of those 30.
4. **Parts of one date go together**: roof shape, pitch, eave depth, sash colour, shutter kind, wall, balcony, gate (table 1.2). Mixed dates are what makes a generated house "nowhere".
5. **No two neighbours agree** in roof shape, eave height, wall colour and balcony at once in the street photographs looked at `[P E_, C_]`. The exception is a row of builder houses, and there the colours differ `[P A_42]`.
6. **Narrow three-storey infill is Tokyo, not Iwatsuki.** About 30 new houses on offer in the ward: every one timber, two storeys, plot 76-201 m² (median about 125), floor 79-112 m² `[S2]`. Do not build it.
7. **A flat roof is rare on a new timber house.** Capital region 2023: gable 34, mono-pitch 30, hip 22, stepped 11 %, all others together 2 % `[S18, C]`. In our layout 68 of 130 type B houses are `flat` `[M]`: read it as "low or hidden roof" (part 2, B).

## 1. The real mix

### 1.1 How many of each age
Prefecture, detached houses standing in 2023 by year built `[S1]`: to 1970 6 %, 1971-80 14 %, 1981-90 16 %, 1991-2000 19.5 %, 2001-10 20 %, 2011-20 19.5 %, 2021-23 5 %. No table for the ward was found. The old town round the station is
older than that `[G]`; the readjusted area north of the line was laid out from 1991 on `[S3]`, so houses there are newer. Used houses sold near the station are mostly 8-16 years old, 78-106 m² on 100-145 m² `[S2]`.

**Proposal for the 93 walkable houses** (71 A + 22 B) `[G, fits the layout keys of the 71: hip_tile 19, hip 15, gable 37]`. The recipe follows the `roof` key, so the layout stays true:

| layout `roof` | recipes and numbers | built |
|---|---|---|
| hip_tile 19 | A1 x 7, A5 x 12 | 1965-75, 1980-88 |
| hip 15 | A3 x 3, A4 x 6, A8 x 3, A11 x 3 | 1972-80, 1978-85, 1996-2005, 2010-20 |
| gable 37 | A2 x 7, A6 x 6, A7 x 9, A9 x 7, A10 x 3, A12 x 2, A13 x 3 | 1970-78, 1986-92, 1992-2000, 2000-08, 2008-18, 1980-90, 1968-78 |
| B shed 8 / flat 14 | B1 x 8 / B2 x 5, B3 x 5, A10 with B's base x 4 | 2010-25 |

That gives 22 % to 1978, 28 % 1978-92, 20 % 1992-2008, 30 % after 2008, and a lower roof on 43 of the 71 `[C]`. For the ring behind (388 A, 108 B `[M]`) the same weights, far version. **Never the same recipe twice among the three nearest houses.**
The layout has three wall keys for A (render beige 225, metal 124, render grey 110 `[M]`); from 1990 on the wall is ceramic siding: 24 % of new houses in 1987, 54 % in 1993, 69 % in 2002, 80 % in 2020 `[S17]`. So the recipe, not the key, picks the wall.

### 1.2 How to recognise each period
| | 1965-78 | 1978-90 | 1990-2000 | 2000-10 | 2010-25 |
|---|---|---|---|---|---|
| Upper / ground floor | 0.5-0.7 `[P A_10, E_61, D_42; C]` | 0.6-0.8, prefab houses 1.0 `[P; G]` | 0.8-1.0 `[P; G]` | 0.85-1.0 `[S5; G]` | 0.8-1.0 `[S5, P A_42]` |
| Storey height, floor to floor | 2.70 / 2.50-2.60 `[G]` | 2.75-2.85 / 2.65 `[G]` | 2.85 / 2.75 `[G]` | 2.85-2.95 `[S5, S7]` | 2.85-2.95; range of 7 drawings 2.70-3.00 `[S7]` |
| Main roof | tile gable or hip-and-gable, 4-4.5 sun; metal 2-3 | hip, tile 4-4.5 or slate 3-4 | 1995: hip 50 %, gable 33 % `[S18]`, 4.5-6 | 2002: hip 44, gable 43, mono 7 `[S18]`, 4-5 | gable, mono, hip, stepped; 0.5-3 or steep 5-6 |
| Lowest pitch allowed for the material | tile 4 sun, slate 3, metal 1 `[S20]` | | | | |
| Eave / verge | 0.6-0.9, rafters seen `[P A_10, C_17]` | 0.6-0.75, boxed | 0.45-0.6, thick white boxed barge board `[P E_92]` | 0.35-0.55 | 81 % under 0.6; under 0.2 or none 33 % `[S18]` |
| Head of openings over floor | 1.76 `[S10]` to 1.80 | 1.80-1.90 | 2.00 `[S9]` | 2.00 `[S5, S9]` | 2.00-2.40 `[S6, S12]` |
| Sash | silver from 1960 `[S16]`, middle bar | bronze from about 1970 `[S16]` | white from 1980 `[S16]`, bronze | white, bronze, some grey | black, grey-bronze, white; slits |
| Shutters | sliding panels in a pocket (1968 on `[S15]`) | louvred or ribbed panels + pocket | roller box from about 1991, overtakes the pocket about 2000 `[S15]` | roller box 0.2 high `[S15]` | thin box or none; ground floor only |
| Bay window 出窓 | none (first unit 1969 `[S14]`) | from 1980 `[S14]` | the sign of the time: boom 1986-91 `[S14]` | few | none |
| Balcony | timber or steel, set on the lower roof or on posts | aluminium kit on posts or on the lower roof | half solid, half bars | solid box in the second colour | solid box over the full width or an inset |
| Wall | render, corrugated or ribbed metal, brown boards | sprayed render, panels, first tile patterns | siding in brick or tile pattern + render | siding, two patterns, belt board between | siding white + one accent field, some dark metal |
| Entrance | sliding pair under the lower roof | hinged or sliding, recess 0.9, tile round it | porch with own gable or round arch `[P E_92, E_59]` | recess 0.9-1.8, tiles | recess or flat metal lid, slim post outside |

Metal-clad narrow houses, a tin-roofed shed and a one-storey tile house still stand between all of these on Saitama roads `[P D_21, D_22, D_42, C_143]`. The coat may be younger than the form: a 1975 house in new grey paint or new siding is normal `[P E_67, E_72, A_67]`.

### 1.3 The grid
Plan grid 910 mm, half grid 455 `[S4, S5, S6]`. Widths in use: 5.46, 5.915, 6.37, 6.825, 7.28, 7.735, 8.19, 8.645, 9.10. Lower roofs, recesses, balconies, bays and offsets are 0.455, 0.91, 1.365 or 1.82 deep; 0.3 or 0.6 looks wrong.
- A sash fills its post bay less about 0.16: bay 0.455 -> 0.30-0.36; 0.91 -> 0.60-0.75; 1.365 -> 1.19; 1.82 -> 1.65; 2.73 -> 2.56; 3.64 -> 3.47 `[S6, F4 1.1, C]`. So window centres sit on multiples of 0.2275 from the corner and an opening never stands closer than about 0.12 to a corner.
- Our footprints are free numbers (5.66-8.99 x 6.30-9.98 `[M]`): use n = round(W / 0.455), pitch p = W / n (0.44-0.47), and put every wall line, window centre, siding joint and post of that house on p. Same along the depth.
- Heights: foundation 0.35-0.40 `[S4, S5]`, floor 0.50-0.57 in 6 of 7 drawings `[S7]`, wall top 6.2-6.4 `[S5, S8]`, ridge 7.7 `[S8]` to 9.05 with a loft `[S5]`. Our A floor is 0.45 `[M]`: keep.

### 1.4 Four sides
| Side | What is behind | Openings |
|---|---|---|
| **South** (street or garden) | living room, tatami room, bedrooms | ground: one or two floor-length sashes 1.65 or 2.56 (old 3.47) x 1.8-2.0, sill 0; upper: 1.65 x 1.95 to the balcony, 1.65 x 1.05-1.35 beside it `[S4, S5]`. 20-37 % glass |
| **North** | entrance hall, toilet, washroom, bath, stairs, kitchen | 4-6 small: 0.60 x 0.60-0.90, 0.75 x 0.70-0.90, kitchen 1.40-1.65 x 0.70, one 0.60 x 0.90 half way up the stairs (sill about 2.2 over the ground floor), upper 1.65 x 0.90. Ground floor with grilles. 5-6 % `[S4, S5]` |
| **East** | kitchen, one room | 1.40 x 0.70 at sill 1.3, one 1.65 x 1.10-1.30, back door 0.70-0.90 x 1.80-2.00 `[S4]`. 11-12 % |
| **West** | bath, closets | two or three 0.60 x 0.90; often one storey without any opening. 5-6 % `[S4, S5]` |
| **Side at 0.5 m from the neighbour** | the law asks 0.50 to the boundary, bays count, eaves do not `[S21]` | gaps of 1.0; ours: median 1.02, one in ten under 0.60 `[M]`. No floor-length sash, frosted glass, meters, hoods, outdoor units on the ground, heater on the wall. Eave there not over half the gap less 0.10 |

- Toilet over toilet, stairs beside the hall, bath beside the kitchen: small windows stand in **one vertical zone of 2-4 m**, not spread over the side `[S4, S5; C]`. The rest of that side is blank wall of 3-5 m, with a siding joint, a vent, a downpipe.
- Heads of one storey lie on one line, sills do not: 0, 0.7, 0.9, 1.1, 1.3 (`[S4, S5, S9]`; heads of the smallest ones may be 1.6 or 2.2 `[S5]`).
- **West and east fronts** (29 of our 71): the garden side is the left or right side. Turn the programme: sweep windows and balcony on the south flank and round the corner, front half small, half large `[G]`.

### 1.5 Second roofs, porches, bays, balconies
- **Lower roof**: 1.82 deep in front of tatami room and hall, 0.91 on a side `[S4]`; 3 sun against 5 sun of the main roof `[S5]`, 4 with tiles. Its top at the upper wall = lower wall top + depth x pitch: 3.05 + 1.82 x 0.4 = 3.78 `[C]`; upper windows
  above it need sill >= that + 0.10. Finish: flashing strip 0.10 against the wall, own gutter, own downpipe that often runs over the lower roof `[P A_42, C_30, E_59]`.
- **Porch**: recess 1.82 x 0.91-1.0, floor 0.25 under the house floor `[S5]` (ours stays level with the floor, 0.45, as the door may not move); or own small roof on one or two posts. A porch that projects is made by setting the rest of the front back 0.455-0.91 (the footprint is the limit below 2.6 m).
- **Bay**: under 0.50 deep, at least 0.30 over the floor, half of it glass `[S13]`; own tiny roof 0.10-0.20 thick, soffit visible from the street, side lights 0.35-0.45. Below 2.6 m the wall beside it goes back 0.455.
- **Balcony**: 0.91 deep (only where 0.5 m to the boundary stays free, so rarely on a flank with a 1.0 gap), rail 1.10 `[S5]`, outside height of a solid box 1.25-1.40 incl. floor edge; under it a white soffit with one round vent or lamp. No concrete slab on a timber house (F4_F8, 3).
- **Roof depth**: at 20 m the eave is a line of three tones: gutter, fascia, dark soffit. An eave of 0.6 at noon in August (sun 68° high) shades 1.5 m of a south wall `[C]`: the height of an upper window. This shadow band is missing when eaves are drawn short on old houses.

## 2. Recipes
**How to read.** W x D of the footprint, street at the bottom of the sketch, 2 characters = 0.91 m, 1 row = 0.91 m. `U` two storeys, `l` ground floor under a lower roof, `t` ground floor with terrace, `b` balcony or inset upstairs, `c` open below, roof or room above,
`.` left free, `m` one storey. Bottom line: `D` door, `=` floor-length sash, `o` window. Openings: `W x H @ centre + sill`; centre in metres from the left corner on F (street) and B (back), from the front corner on L and R;
sill over the floor of that storey; 1 / 2 = storey. Positions on 0.455, door centre at our fixed 1.10 `[M]`. Every opening was checked by a script against wall, corner, neighbour opening and lower roof `[C]`. "Glass" = share of the wall F / L / R / B.
**Shown for a street in the south** (A11 for a street in the north). For a street in the north take front 2.0 and give B the F windows and the balcony; A11 and A12 stay as they are. Mirror half of the houses (door 1.10 from the other corner). Other footprints: **add or take bays of 0.455 at the
living room side or the widest blank, never scale windows**; the upper floor of A1, A2, A5, A13 grows by at most half of what the ground floor grows. Forms and numbers are own designs from the sources and photographs named, not copies of a house: skin, storey heights before 1995 and small positions are `[G]`.

**2.0 North front, for any A or B width** `[S4, S5, P A_42; positions G]`: F1: door as given; 0.60 x 0.90 @ door + 1.6 + 1.1 (toilet, frosted); 0.75 x 0.70 @ door + 3.0 + 1.3 (bath, frosted, grille); 1.40 x 0.70 @ W - 1.36 + 1.3 (kitchen, grille, hood 0.6 beside it). Under W = 7.3 without the bath.
Stairs 0.60 x 0.90 @ door + 1.6, sill 2.35 over floor 1. F2: 1.19 x 0.90 @ W - 1.82 + 1.1; 0.60 x 0.60 @ door + 0.3 + 1.4. No balcony. Heater, gas and electricity meter, hoods on this side. About 9 % glass at W = 8.19 `[C]`. Houses before 1990: all heads 0.2 lower.

```
A1 8.19x8.19         A2 6.37x9.1          A3 8.19x8.19         A4 8.19x7.28         A5 8.19x8.19         A6 8.19x8.645        A7 6.825x9.1
                     llllllllllllll                                                                      UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   llllllllllllll       UUUUUUUUUUUUUUUUUU                        llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   UUUUUUUUUUUUll       UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   UUUUUUUUUUUUll       UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   UUUUUUUUUUUUll       UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   UUUUUUUUUUUUll       UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   UUUUUUUUUUUUll       UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllUUUUUUUUUUUU   UUUUUUUUUUUUll       UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   llllUUUUUUUUUUUUUU   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllllllllllllll   UUUUUUUUUUUUll       tttttttttttttttttt   UUUUUUUUUUUUUUUUUU   llllllllllbbbbbbbb   UUUUUUUUUUUUUUUUUU   UUUUUUUUUUUUUUU
llllllllllllllllll   UUUUUUUUUUUUll       cccctttttttttttttt   ccccUUUUUUUUUUUUUU   ccccllllllbbbbbbbb   llll......UUUUUUUU   UUUUUUUUUUUUUUU
-DDD--======---oo-   -DDD---====---       -DD---oo-========-   -DDD-----========-   -DDD---======--oo-   -DDD--oo---oooooo-   -DDD---======--
```
**A1 Old tile house, 1965-75.** Storeys 2.70 / 2.50, upper 0.52 of ground, wall top 5.65, ridge 7.1. Hip-and-gable roof (irimoya), ridge along the street, tile 4.5 sun, eave 0.75, verge 0.45; lower tile roof 4 sun on front and left.
**F1** door 1.6x1.9 @1.1, 2.56x1.8 @4.09+0, 0.6x0.6 @7.28+1.2 · **F2** 2.56x1.05 @5+0.75 · **B1** door 0.7x1.8 @1.36, 0.75x0.6 @3.19+1.2, 1.65x1.1 @5.92+0.7 · **B2** 1.65x1.05 @5+0.75
**L1** 0.6x0.6 @1.36+1.2, 1.65x0.7 @3.64+1.1, 0.75x0.6 @6.83+1.2 · **L2** 0.75x0.6 @5+1.1 · **R1** 1.65x1.1 @2.27+0.7 · **R2** 0.75x0.7 @5.46+1.1. Glass 21% / 6% / 6% / 11%, floor area 102 m².
Beige or white render with 0.91 joints and brown boards below; silver sashes with middle bar, wooden or tin shutter pocket 0.9 wide right of each large sash; round vents at the wall foot; stones and a tap under the eave. *From 20 m: small high hat on a broad skirt.* `[P D_42, E_72, E_67, E_74]`

**A2 Metal-clad gable front, 1970-78.** 2.75 / 2.60, upper 0.69, wall top 5.80, ridge 7.0. Low gable 4 sun to the street (tile or coloured metal), eave 0.35; lean-to 0.91 on the right and 1.82 at the back, metal 2 sun.
**F1** door 1.6x1.9 @1.1, 1.65x1.8 @4.09+0 · **F2** 2.56x1.1 @2.73+0.7 · **B1** door 0.7x1.8 @1.36, 0.75x0.7 @3.64+1.1 · **B2** 1.65x1.1 @2.73+0.7
**L1** 1.65x1.1 @2.73+0.7, 0.75x0.7 @5.46+1.1, 0.6x0.6 @8.19+1.2 · **L2** 1.65x1.1 @2.27+0.7, 0.75x0.7 @5.92+1.1 · **R1** 0.6x0.6 @1.82+1.2, 1.65x0.7 @4.55+1.1 · **R2** 1.19x0.9 @3.87+0.9. Glass 18% / 11% / 6% / 7%, floor area 98 m².
Vertical ribbed or corrugated metal, front and side in two different colours (cream front, olive side); tin hood over the upper window, shutter pocket at its left, a rail of bars in front of it; meters and post slot beside the door. *Narrow gable, crooked skirt on one side.* `[P A_4, E_92 right, D_21, A_97 right]`

**A3 Terrace house, 1972-80.** 2.80 / 2.60, upper 0.78 behind a terrace of 1.82, wall top 5.85, ridge 6.75: the lowest house of the street. Hip 2.5 sun in metal (tile not allowed under 4), eave 0.90 all round, thin edge.
**F1** door 0.9x2 @1.1, 0.6x0.9 @3.19+0.9, 3.47x1.8 @5.92+0 · **F2** 1.65x1.8 @2.73+0.1, 2.56x1.8 @5.92+0.1 · **B1** door 0.7x1.8 @1.82, 0.75x0.7 @3.19+1.1, 0.75x0.7 @6.37+1.1 · **B2** 0.6x0.6 @2.27+1.2, 1.65x0.9 @5.92+0.9
**L1** 0.6x0.6 @3.19+1.2, 1.65x0.7 @5.92+1.1 · **L2** 0.75x0.9 @5+0.9 · **R1** 1.65x1.1 @2.73+0.7 · **R2** 1.65x1.1 @5+0.7. Glass 32% / 6% / 9% / 7%, floor area 119 m².
White or cream sprayed render; ground floor runs forward with a flat roof 0.25 thick, its edge a dark line; two-bar steel rail (0.55 and 0.95 over the terrace) over the full width; door in a recess 2.0 x 0.91 under it with two thin steel posts in the front line; stone cladding round the door. *A flat brim in the middle, a flat hat on top.* `[P C_17]`

**A4 Panel prefab, 1978-85.** 2.75 / 2.65, upper 1.00, wall top 5.85, ridge 7.0. Hip 3 sun, slate or metal, eave 0.60. (The earliest unit houses had flat roofs, pitched ones sold from 1983 on `[S22, S23]`.)
**F1** door 1.19x2 @1.1, 3.47x1.8 @5.92+0 · **F2** 1.65x1.1 @1.36+0.7, 2.56x1.8 @4.09+0.05, 1.65x1.1 @6.83+0.7 · **B1** door 0.7x1.8 @1.36, 0.75x0.7 @3.19+1.1, 0.6x0.6 @5+1.2 · **B2** 0.6x0.9 @2.27+0.9, 1.65x0.9 @6.37+0.9
**L1** 0.6x0.9 @2.27+0.9, 1.65x0.7 @5+1.1 · **L2** 0.75x0.9 @3.64+0.9 · **R1** 1.65x1.1 @1.82+0.7 · **R2** 1.65x1.1 @1.82+0.7. Glass 33% / 6% / 9% / 7%, floor area 119 m².
Panels with a joint every 0.91 from base to eave, sand or grey-beige; **window band**: a continuous shutter box 0.25 high over all upper windows, ribbed panels between them; bronze sashes; steel balcony 0.91 x 3.64 on brackets, no posts, in front of the middle sash; door in a recess 2.0 x 0.91 under the upper floor. *Calm box, long horizontal lines.* `[P E_108 right, E_111]`

**A5 Render house with wrapping lower roof, 1980-88.** 2.85 / 2.70, upper 0.60 at the back right, wall top 6.00, ridge 7.55. Hip 4.5 sun, tile (blue glazed, brown or grey), eave 0.75; lower tile roof 4 sun over the left flank and the left half of the front, one hip line at the corner; right half of the front: balcony 3.64 x 1.82 on the ground floor's flat roof.
**F1** door 1.19x2 @1.1, 2.56x1.8 @4.55+0, 0.6x0.9 @7.28+0.9 · **F2** 1.65x1.1 @3.19+0.7, 1.65x1.8 @6.37+0.05 · **B1** door 0.7x1.8 @1.36, 1.19x0.9 @3.41+0.9 · **B2** 0.6x0.6 @3.19+1.2, 1.65x0.9 @6.37+0.9
**L1** 0.6x0.9 @2.27+0.9, 1.65x0.7 @5+1.1, 0.75x0.7 @7.28+1.1 · **L2** 0.75x0.9 @4.55+0.9 · **R1** 1.65x1.1 @2.27+0.7 · **R2** 1.65x1.1 @4.09+0.7. Glass 25% / 7% / 9% / 7%, floor area 108 m².
Beige sprayed render, brown fascia; louvred brown shutter panels; balcony with solid wall 0.6 and bars above, smoked plastic roof on thin posts, the lower roof dies against its side wall; porch recess 2.0 x 0.91, tiled. *Two hips one behind the other, stepping back.* `[P E_61, E_52, E_74]`

**A6 Stepped gables, 1986-92.** 2.85 / 2.75, upper 0.89, wall top 6.05, ridge 8.2. Gable 5 sun to the street over 8.19, second gable over the right wing (3.64 wide, 0.91 forward), third over the porch (1.82 wide, ridge 3.5); eave 0.60 / 0.45 / 0.30, white boxed barge boards 0.24 high, dark roof edge.
**F1** door 1.19x2 @1.1, 0.6x1.4 @3.19+0.6, bay 2.4x1.3 @6.37+0.7 · **F2** 1.65x1.1 @2.27+0.9, 1.65x1.4 @6.37+0.6 · **B1** door 0.7x1.8 @1.36, 0.75x0.9 @3.19+1.1, 1.65x1.1 @5.92+0.9 · **B2** 0.6x0.6 @2.27+1.4, 1.65x1.1 @5.92+0.9
**L1** 0.6x0.9 @3.19+1.1, 1.65x0.9 @5.92+1.1 · **L2** 0.6x0.9 @3.19+1.1, 1.19x1.1 @6.6+0.9 · **R1** bay 0.6x1.3 @1.2+0.7, 1.65x1.1 @5+0.9 · **R2** 1.65x1.1 @5+0.9. Glass 18% / 8% / 10% / 10%, floor area 134 m².
Cream render, brick or stone pattern up to 0.9 on the wing; corner bay 2.40 x 1.30 with lattice; split-face block wall 1.0 with lattice gate; three tiled steps. *Three gables in three sizes at three depths.* `[P E_92 left, E_63]`

**A7 Tile-pattern gable with overhang, 1992-2000.** 2.85 / 2.80, upper floor 0.455 over the front from z = 3.0 on (soffit there), wall top 6.10, ridge 7.9. Gable 5 sun to the street, slate, eave 0.45, verge 0.45.
**F1** door 1.19x2.3 @1.1, 2.56x2 @4.55+0 · **F2** 0.6x1.1 @1.36+0.9, bay 1.8x1.3 @3.41+0.7 · **B1** door 0.7x1.8 @1.36, 1.65x1.1 @4.55+0.9 · **B2** 1.65x1.1 @3.19+0.9
**L1** 0.6x0.9 @2.73+1.1, 0.6x0.6 @5+1.4, 0.75x0.9 @7.74+1.1 · **L2** 0.6x0.9 @3.19+1.1, 1.19x1.1 @7.51+0.9 · **R1** 1.65x1.1 @2.27+0.9, 1.65x0.7 @6.37+1.3 · **R2** 1.65x1.95 @2.73+0.05, 1.65x1.1 @7.28+0.9. Glass 21% / 6% / 15% / 9%, floor area 127 m².
Siding in brick or tile pattern below, light above, belt board at the soffit; bay 1.80 with own lid and lattice, downlight in the soffit over the door; balcony on the **right flank** (0.91 x 2.73, half solid, half bars) with sash 1.65 x 1.95, only at a gap >= 1.5 or a road corner, else on the back. *A gable with a dark slit under its chest.* `[P E_25, C_29, A_67]`

```
A8 8.645x9.1         A9 7.28x8.19         A10 6.37x8.19        A11 7.28x8.19        A12 5.915x9.1        A13 7.28x7.735
UUUUUUUUUUUUUUUUUUU                                                                 UUUUUUUUUUUUU
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUUUUUUUUU        llllllllllllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUUUUUUUUU        llllllllllllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUUUUUUUUU        UUUUUUUUUUllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUUUUUUUUU        UUUUUUUUUUllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUcccccccc        UUUUUUUUUUllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUcccccccc        UUUUUUUUUUllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       UUUUUUUUUUUUUUUU     UUUUUcccccccc        UUUUUUUUUUllllll
UUUUUUUUUUUUUUUUUUU  UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       llllllllll......     lllllcccccccc        UUUUUUUUUUllllll
bbbbbbbbbbbUUUUUUUU  UUUUUUUUUbbbbbbb     UUUUUUUUUUUUUU       llllllllll......     lllllcccccccc        UUUUUUUUUUcccccc
-DDD--====---====--  -DDD----======--     -DDD--======--       -DD-oo-oo---oo--     -DD----------        --======----DDD-
```
**A8 Hip with one gable wing, 1996-2005.** 2.90 / 2.80, wall top 6.15, ridge 8.1. Main hip 4.5 sun, slate, eave 0.55; wing 3.64 wide flush with the street under a gable 5.5 sun; between them a solid balcony over the ground floor (upper wall 0.91 back).
**F1** door 1.19x2.3 @1.1, 1.65x2 @3.64+0, 1.65x2 @6.83+0 · **F2** 1.65x1.95 @1.82+0.05, 0.6x1.1 @4.09+0.9, 1.65x1.3 @6.83+0.7 · **B1** door 0.7x2 @1.36, 0.75x0.9 @3.19+1.1, 1.4x0.7 @6.37+1.3 · **B2** 0.6x0.9 @2.73+1.1, 1.65x1.1 @6.37+0.9
**L1** 0.6x1.1 @2.27+0.9, 0.6x0.9 @5+1.1, 0.75x0.9 @7.74+1.1 · **L2** 0.6x0.9 @4.55+1.1, 1.19x1.1 @7.51+0.9 · **R1** 1.19x1.1 @2.05+0.9, 1.65x1.1 @5.92+0.9 · **R2** 0.6x1.1 @1.82+0.9, 1.65x1.1 @6.83+0.9. Glass 26% / 7% / 11% / 8%, floor area 157 m².
Ochre or cream siding, the wing and one corner strip in brown stone pattern up to the eave; balcony wall with three square holes 0.20 and an aluminium top rail; dark downpipes. Large (157 m²): only on footprints over 75 m². *Hip left, gable right, a shelf between.* `[P A_16, C_48 left, C_53]`

**A9 Plain box with inset corner, 2000-08.** 2.90 / 2.80, wall top 6.15, ridge 7.9. Gable 4 sun, ridge along the street, slate, eave 0.35, verge 0.25; upper right corner cut out 3.18 x 1.365 under the same roof: balcony with solid box wall.
**F1** door 1.19x2.3 @1.1, 2.56x2 @5+0 · **F2** 0.4x0.9 @0.68+1.1, 1.65x1.1 @2.27+0.9, 1.65x1.95 @5.92+0.05 · **B1** door 0.7x2 @1.36, 0.6x0.9 @3.19+1.1, 0.6x0.9 @5.46+1.1 · **B2** 0.6x0.7 @1.82+1.3, 1.65x0.9 @5.46+1.1
**L1** 0.4x0.9 @2.5+1.1, 0.6x0.9 @4.55+1.1, 0.6x0.9 @6.83+1.1 · **L2** 0.6x0.9 @3.64+1.1, 1.19x1.1 @6.6+0.9 · **R1** 1.65x1.1 @2.27+0.9, 1.4x0.7 @6.37+1.3 · **R2** 0.6x1.1 @5+0.9. Glass 25% / 7% / 7% / 7%, floor area 119 m².
Two siding patterns with belt board at floor 2 (brown brick below, cream above); roller boxes over the large sashes; the inset is the only dark hole of the front, laundry pole in it; meters beside the door. *Long even roof, one missing corner.* `[P E_22, E_25 left]`

**A10 White builder house, 2008-18.** 2.90 / 2.80, wall top 6.15, ridge 7.6. Gable with the ridge off centre: 2.73 deep front slope 5 sun, 5.46 back slope 2.5 sun; metal or slate, eave 0.25.
**F1** door 1.19x2.3 @1.1, 2.56x2 @4.09+0 · **F2** 1.65x1.95 @1.36+0.05, 1.65x1.95 @4.55+0.05 · **B1** door 0.7x2 @0.91, 0.6x0.7 @2.73+1.3, 0.6x0.5 @5+1.5 · **B2** 0.6x0.7 @1.82+1.3, 1.19x0.9 @4.78+1.1
**L1** 0.36x1.17 @2.05+0.83, 0.6x0.7 @4.09+1.3, 0.6x0.7 @6.37+1.3 · **L2** 0.36x1.17 @3.41+0.83, 0.36x1.17 @3.87+0.83 · **R1** 1.19x1.1 @2.5+0.9, 1.4x0.7 @6.37+1.3 · **R2** 0.36x1.17 @2.05+0.83, 0.36x1.17 @6.6+0.83. Glass 32% / 5% / 7% / 6%, floor area 104 m².
White siding, one vertical field (the door axis, 1.8 wide, base to eave) in taupe, black or wood look; solid balcony box over the full width, 0.91 deep, bottom at 2.95, top 4.45, 0.25 aluminium rail; small slits over the stairs; slim entrance post, mesh fence on two courses. *White block with a deep shelf across.* `[P C_55, E_59 right, A_42]`

**A11 Hip with one-storey front, 2010-20.** 2.90 / 2.80, upper 0.85 of the built ground floor, wall top 6.15, ridge 7.7. Hip 4.5 sun, black slate, eave 0.35, **white** gutters and pipes; block 4.55 x 1.82 in front with own low hip 4 sun; free corner beside it.
**F1** door 0.94x2.3 @1.1, 0.74x0.9 @2.27+1.1, 0.74x1.1 @3.64+0.9, 0.74x0.9 @5.92+1.1 · **F2** 1.65x0.9 @1.82+1.1, 0.74x1.1 @5.46+0.9 · **B1** 1.65x2 @1.82+0, 2.56x2 @5+0 · **B2** 1.65x1.95 @1.82+0.05, 1.65x1.95 @5+0.05
**L1** 0.6x0.7 @2.73+1.3, 0.6x0.9 @5.46+1.1 · **L2** 0.4x0.9 @4.32+1.1, 1.19x1.1 @7.05+0.9 · **R1** 1.4x0.7 @2.73+1.3, 1.65x1.1 @6.83+0.9 · **R2** 0.6x0.9 @5+1.1. Glass 11% / 6% / 8% / 36%, floor area 106 m².
For a street in the north, 30 of our 71. This is the road front of the builder rows: frosted windows with vertical grilles, meter and gas heater between them, three tiled steps 0.3 deep with a steel rail, two gas cylinders or a tank, post box on a slim black post 1.3-1.5 high, mesh fence 0.6-0.8 on two courses of block. Living room at the back. *Tall hip with a small one at its feet.* `[P A_42 (eight or nine of them in a row), C_51]`

**A12 Narrow house with the car underneath, 1980-90.** 2.85 / 2.70, wall top 6.00, ridge 7.5. Gable 4.5 sun, brown tile, over the upper floor (1.82 back); in front two low gables side by side: door block 2.275 wide (wall top 2.75), car port 3.64 wide (wall top 3.05).
**F1** door 0.9x2 @1.1 · **F2** 1.19x0.9 @1.59+0.9, 1.65x1.1 @4.09+0.7 · **B1** door 0.7x1.8 @1.36, 1.65x1.1 @3.64+0.7 · **B2** 2.56x1.8 @3.19+0.05
**L1** 0.6x0.9 @2.73+0.9, 0.75x0.7 @5.92+1.1 · **L2** 0.75x0.9 @3.19+0.9, 1.65x1.1 @6.83+0.7 · **R1** 1.65x0.7 @7.28+1.1 · **R2** 0.75x0.7 @3.19+1.1, 1.19x0.9 @6.6+0.9. Glass 9% / 8% / 6% / 20%, floor area 97 m².
Car opening 3.10 x 2.25 high, 4.5 deep, bare render inside, one lamp, tools and a ladder on the wall. Cream render, brown steel hoods, thick dark downpipes with offsets round every step. For W <= 6.8 (4 of our 71 `[M]`) without a pad of their own. *Three gables stacked like boxes, one with a black mouth.* `[P C_30, E_108 left]`

**A13 Small estate house, 1968-78.** Sketch mirrored: door in the right wing. 2.70 / 2.55, upper 0.51 (4.55 x 6.37), wall top 5.70, ridge 6.8. Gable 4 sun to the street, grey tile, purlin ends seen under the verge; low wing with own gable 4 sun; tin roof band 0.6 deep over the lower front.
**F1** door 1.6x1.9 @6.18, 2.56x1.8 @2.27+0 · **F2** 1.65x1.1 @1.82+0.7 · **B1** door 0.7x1.8 @1.36, 0.75x0.7 @3.64+1.1, 0.75x0.6 @5.92+1.2 · **B2** 1.65x1.1 @2.27+0.7
**L1** 1.65x1.1 @2.73+0.7, 0.75x0.7 @5.46+1.1 · **L2** 0.75x0.7 @2.73+1.1 · **R1** 0.6x0.6 @1.82+1.2, 1.65x1.1 @4.55+0.7 · **R2** 1.19x1.1 @1.59+0.7, 1.19x1.1 @4.32+0.7. Glass 21% / 8% / 13% / 9%, floor area 85 m².
Grey-beige sprayed render with **patched cracks** from the window corners, black brick tiles on one wall of the porch, tin or concrete hood 0.45 deep over every upper window, outdoor units on brackets on the low roof; pots and a net of morning glory before the big sash. *A tower with a hut.* `[P A_10, C_45 left]`

```
B1 7.28x8.645        B2 7.28x8.19         B3 6.37x9.1          J1 5.915x6.37        J2 4.55x5.46         J3 5.46x5.005
UUUUUUUUUUUUUUUU                          UUUUUUUUUUUUUU
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       mmmmmmmmmmlll
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       mmmmmmmmmmlll        mmmmmmmmmm           mmmmcccccccc
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       mmmmmmmmmmlll        mmmmmmmmmm           mmmmcccccccc
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       mmmmmmmmmmlll        mmmmmmmmmm           mmmmcccccccc
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       mmmmmmmmmmlll        mmmmmmmmmm           mmmmcccccccc
UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUUUU     UUUUUUUUUUUUUU       mmmmmmmmmmlll        mmmmmmmmmm           mmmmcccccccc
UUUUUUUUUUUUUUUU     ccccUUUUbbbbbbbb     UUUUUUUUUUUUUU       mmmmmmmmmmlll        mmmmmmmmmm           mmmmcccccccc
-DD--o---======-     -DD------======-     -DD-----====--       --DDDDDD-----        -DDDDDD-DD           ------------
```
**Type B.** Rooms at 0.50, foundation strip 0.35-0.40 high all round; our door foot stays at 0.15 `[M]`: the strip is simply cut at the door, as on real houses, with a porch slab 0.12 and one step. Colours: white or light grey 6 of 10, greige 2, dark 2 `[G]`, the accent field never more
than a third of the front. One large sash on the ground floor and one upstairs on every B. Never a front with slits only, never two slits exactly one above the other as the only openings.

**B1 Mono-pitch, high side to the street.** 2.85 / 2.45, wall top front 7.1, back 5.80, metal roof 1.5 sun falling to the back, eave 0.45 at the high side with wood-look soffit, 0.15 elsewhere.
**F1** door 0.94x2.3 @1.1, 0.36x1.17 @2.5+0.83, 2.56x2 @5.46+0 · **F2** 1.19x1.1 @1.59+0.9, 2.56x1.95 @5.46+0.05 · **B1** door 0.7x2 @1.36, 0.6x0.7 @3.19+1.3, 0.74x0.5 @5.46+1.5 · **B2** 0.6x0.7 @2.27+1.3, 1.19x0.9 @5.23+1.1
**L1** 0.36x1.17 @2.5+0.83, 0.6x0.7 @5+1.3, 0.6x0.7 @7.28+1.3 · **L2** 0.36x1.17 @4.32+0.83, 1.19x0.9 @7.05+1.1 · **R1** 1.19x1.1 @2.5+0.9, 1.4x0.7 @6.37+1.3 · **R2** 0.6x0.9 @4.55+1.1. Glass 31% / 6% / 6% / 6%, floor area 126 m².
Balcony box 3.64 x 0.91, bottom 3.05; on the two flanks the slope is the silhouette: windows go down with it. Gutter and pipe at the back only. *Wedge.* `[P A_42 far, E_59 right; S6]`

**B2 Cube with inset.** 2.85 / 2.75, parapet top 6.55, roof 0.5-1 sun behind it, low side at the back **without** parapet: gutter seen there. Loggia 3.64 x 1.365 upstairs, porch recess 2.0 x 0.91 below left, both lined in wood look.
**F1** door 0.94x2.3 @1.1, 2.56x2 @5.46+0 · **F2** 0.36x1.37 @1.59+0.63, 0.36x1.37 @2.05+0.63, 2.56x2 @5.46+0.05 · **B1** door 0.7x2 @1.36, 0.6x0.7 @3.19+1.3, 0.74x0.5 @5.46+1.5 · **B2** 0.6x0.7 @1.82+1.3, 1.19x0.9 @5.23+1.1
**L1** 0.36x1.17 @2.96+0.83, 0.6x0.7 @5.92+1.3 · **L2** 1.19x1.1 @5.69+0.9 · **R1** 1.65x0.5 @3.19+1.5, 1.4x0.7 @6.37+1.3 · **R2** 0.6x0.9 @5.46+1.1. Glass 28% / 5% / 5% / 6%, floor area 119 m².
Parapet cap 0.03-0.05 thick, 0.02 out: a thin dark line, no cornice. One vertical metal field from base to parapet over the door. *Cube with two deep shadows on a diagonal.* `[G, form after C_55 and the stepped type of S18]`

**B3 Sharp gable without eaves.** 2.80 / 2.35, wall top 5.65, ridge 7.3, gable 5 sun to the street, overhang 0.08, box gutter 0.12 on the flanks.
**F1** door 0.94x2.3 @1.1, 1.65x2 @4.55+0 · **F2** 0.36x1.17 @1.59+0.83, 0.36x1.17 @2.05+0.83, 1.65x1.1 @4.55+0.9 · **B1** door 0.7x2 @1.36, 0.74x0.7 @4.09+1.3 · **B2** 0.6x0.7 @1.82+1.3, 1.19x0.9 @4.32+1.1
**L1** 0.36x1.17 @2.96+0.83, 0.6x0.7 @5.92+1.3, 0.6x0.7 @8.19+1.3 · **L2** 1.19x0.9 @6.6+1.1 · **R1** 1.65x1.1 @2.27+0.9, 1.4x0.7 @6.83+1.3 · **R2** 1.65x1.95 @2.27+0.05, 0.6x0.9 @6.83+1.1. Glass 18% / 5% / 14% / 6%, floor area 116 m².
Same metal on roof and flanks, front in white; flat steel lid 2.3 x 0.9 x 0.08 over the door at 2.62, entrance post, two tiled steps, one round lamp. *Child's drawing of a house, knife-edged.* `[P E_51; S18: 9 % of new houses in the region without eaves, 24 % under 0.2]`

**Type J, one storey** (our 8: W 4.50-6.87, D 5.00-6.96, H 3.62-4.46 `[M]`). Sizes `[G, P named]`; base only 0.10-0.15 of rough concrete; nothing symmetrical, at least one later patch per building.
**J1 Gable workshop with lean-to**, 5.915 x 6.37. Main part 4.55 wide, wall top 3.05, gable 3 sun, ridge 3.85; lean-to 1.365 wide on the right from 2.95 down to 2.68 (2 sun), other colour. Corrugated metal upright, pitch 76 mm `[R]`, rust from the foot; hanging door pair 2.73 x 2.50 on a rail
under a tin hood; R: one steel sash 1.65 x 0.90 at 1.3 with wired glass, one pane replaced by board; vent turret or flue on the roof; roof 4 cm bent out of true. `[P E_111 blue, D_21, C_143, A_97]`
**J2 Garage with false front**, 4.55 x 5.46. Front panel straight up to 3.95 and 0.15 wider than the shed; behind it a roof falling 1 sun to the back (3.55 to 3.00), seen from the side. Shutter 2.73 x 2.40 with box, door 0.80 x 1.95 right of it, outdoor unit above; blank sign panel, screw holes of an old sign. Flanks in a
cheaper sheet than the front, one window 1.65 x 0.60 at 1.6. `[P D_21, D_22]`
**J3 Car shed, open**, 5.46 x 5.005. Posts 0.09 square at 1.82, beams 0.12 x 0.18, single pitch 1.5 sun: 3.65 at the front, 2.90 at the back; corrugated sheet and three clear plastic sheets, now yellow; left bay closed with upright sheet and a plank door 0.85 x 1.80; back wall sheet with a gap of 0.15 at the foot.
Inside: shelves, ladder, tyres, bundled poles: dark, but with things in it. `[P E_63, C_116, E_94 right]`

## 3. Yard and boundary
Plots: 76-201 m², median about 125 for new houses `[S2]`; our yards are 1.5-4.7 deep, 42 of 71 A with a parking pad, all 71 with a block wall or block + fence, all B open `[M]`.

| Part | 1965-90 | 1990-2010 | 2010-25 | Source |
|---|---|---|---|---|
| Street wall | grey block 5-7 courses of 0.20 = 1.0-1.4 on a base 0.1-0.2, one pierced row (2nd from top) or a pierced block every 3-4 blocks; coping 0.05-0.08 | split-face or tiled block 0.6-1.0, or 3 courses + bar fence 0.6-0.8 | none, or 2 courses + mesh fence 0.6-0.8 on side boundaries only | `[R; P E_51, E_59, C_29, A_42]` |
| | over 1.2 m: buttress every 3.4 m on the inside, max 2.2 `[R]` | render-faced wall with stone foot `[P E_93]` | | |
| Side wall between plots | block 1.0-1.2, runs to the back, seen through the gap | same + fence | 2-5 courses + mesh, **both** neighbours share one line | `[P A_42, A_120]` |
| Gate posts | 0.36-0.45 square, 0.15 higher than the leaf | brick or tile pillar 0.4 x 0.9 x 1.4 with post slot | slim post 0.20-0.30 wide, 1.3-1.5 high, or none | leaf top 0.15 under post top `[S25]`; `[P E_108, A_42]` |
| Leaf | pair 0.7 x 1.0-1.2, bars, iron painted green or brown | cast lattice pair 0.7 x 1.2 | none | `[S25]` |
| Car | sliding gate on a rail 2.7-3.6 x 1.2 across the pad, half open | folding gate or none | 2 cars side by side, concrete in fields with joints of gravel or grass | `[P E_94; S2]` |
| Car port | home-made: pipes + corrugated plastic, or steel posts | one curved aluminium roof on two posts | flat roof, slim posts | 1 car 2.4-3.0 x 5.0-5.7, clear 1.8-2.0 (long posts 2.3-2.5), 2 cars 3.6-6.0 `[S24]` |
| Path | stepping stones or concrete, 0.6-1.0 wide | tiles 0.1 or 0.3 | concrete + one row of tiles | passage >= 0.6 `[S25]` |
| Steps to 0.45 | 3 rises of 0.15, tread 0.30, stone or red-brown tile | same, porch 1.5 x 1.2 | 2-3 steps, beige 0.3 tiles, steel rail | rise <= 0.20, tread >= 0.30, landing outside >= 0.6, inside >= 1.2 `[S25]` |
| Shed 物置 | rusty sheet steel 1.8 x 0.9 x 1.9 with green edge `[P E_59]` | cream steel, 3 doors | grey or white with dark doors | 0.80-2.10 W x 0.51-0.91 D x 1.10-1.91 H `[S26]`; big ones to 1.32 x 1.92 x 2.11 `[S26]` |

- **At the wall foot, street side** (depth 0.3-0.6 between house and drive): gravel strip, 3-9 pots, tap post 0.9 high with hose reel, bicycle, gas cylinders in pairs, outdoor unit 0.10 off the wall on two blocks, inspection lids of 0.15-0.30 in a row with the downpipes, grate, broom. `[P E_59, A_42, A_10]`
- **Between houses** (gap 1.0): gravel or bare soil, block wall in the middle or none, outdoor units back to back, heater, pipe bundle, a blue sheet, a plank; black by day too. `[P A_10, C_45]`
- **Back**: 1-2 m strip, clothes posts pair 1.6-1.8 high, 2.5-3 m apart, back door with one concrete step 0.3 x 0.6 x 0.2, shed, water butt. `[P E_61, A_10; G]`
- **On the edge to the road**: L-shaped kerb and gutter 0.45 wide, iron or rubber ramp plates 0.6 x 0.3 in front of pads, a pole with yellow-black sleeve in the corner of the plot, two reflector posts at corners. `[P C_30, E_93, A_42]` (thread C owns the road; the yard must leave the line clean).
- **Wall and gate belong together.** If a wall is cut for a pad, its end gets a finished end block and coping, and the gate post stands **in** the wall line or goes away with it. Free-standing pairs of concrete piers do not exist.
- **Age of yard and house differ less than one step**: no grey block wall with pierced row in front of A10, A11, B; no slim black post in front of A1-A5 (a repaired wall is allowed).

## 4. What ours get wrong, ranked by how fast it is seen
Pictures: `Captures/world/unity/Iwatsuki_Day/` unless said; `fill/` = `Captures/world/fill/`.

| # | Fault, where | Measure |
|---|---|---|
| 1 | **One box, one lid.** `spawn_origin`, house behind the junipers: upper floor exactly over the ground floor, one tiled hip. Same: `walk_030` right, `fill/buildings_street_r1` right (yellow gable), all rows of `st_lane_corner` | Recipes with upper / ground 0.5-0.85 and a lower roof for at least 60 % of A `[G]`; a second eave line at 2.8-3.1 |
| 2 | **Cloned row.** `st_lane_corner`, left: the whole row down the lane with one eave height, one open bar balcony, one beige, one wall; 28 % of A have a nearest neighbour within 0.15 m of the same height, B 42 % `[M]` | Neighbour rule: of (recipe, roof shape, roof colour, wall colour, balcony kind) at least four differ from both neighbours; eave heights +-0.10-0.25 by recipe |
| 3 | **No garden face, no service face.** Fronts and flanks draw from the same two sizes. `walk_030` right: three equal windows at equal spacing; `fill/review1_r122_south_houses_day` left: eight equal windows with equal hoods | Programme per compass side (1.4); every south or garden side one sash of >= 1.65 x 1.80 at sill 0; at least 4 sizes and 3 sill heights per house |
| 4 | **Black or white cube with slits** (type B). `gr_lane_lot` left: two tiny windows per storey exactly over each other, 9 m of blank side; `walk_028` right: two 0.4 x 1.8 slits stacked, black front; `fill/buildings_street_r1` right edge | B1-B3: balcony or inset, one 2.56 x 2.00 below, one large above; dark on at most 2 of 10; visible pitch on 3 of 4 |
| 5 | **Balcony where nobody dries laundry.** Open bars on a thick slab, 80 % of A on the street side, about 24 of the 30 north fronts `[M, C]`. `st_lane_corner` left and right, `walk_031` right | Balcony on the S, else E or W side; kind by period (1.2); on a lower roof, on posts, as box or as inset; no concrete slab |
| 6 | **Lone gate piers.** `walk_031` right: two concrete piers without wall or gate, a step block behind | Rule in part 3; a pad front keeps one finished wall end, or nothing |
| 7 | **Entrance without a place.** `walk_031` right: leaf in a flat wall under a thin slab; `st_start` right; `st_lane_corner` right, box | Recess >= 0.9 or porch roof with post, one side wall in tile or stone, lamp, landing 1.2-1.8 wide; the front line steps at the door |
| 8 | **Windows hang on no grid.** Slots of 2.6 m from the middle of the wall `[M]`; centres have no relation to siding joints or corners | p = W / round(W / 0.455); centres on p / 2; sash = bay - 0.16 |
| 9 | **Eaves without family.** Pitched A roofs 4.2-6.0 sun, median 5.2, all with 0.6-0.9 of eave `[M]`, new houses as deep as old ones | Pitch and eave from table 1.2; new houses 0.15-0.45, A3 0.90 |
| 10 | **B stands in the mud.** Base 0.15 `[M]`; `fill/buildings_street_r1` right edge: siding almost touches the paving | Foundation 0.35-0.40 round the house, cut at the door |
| 11 | **Sheds as toy houses.** `fill/buildings_jrow_front0_r2`: clean symmetrical gables, one colour, no lean-to | J1-J3; two sheet kinds, one lean-to, one patch, ridge bent 0.02-0.04 |
| 12 | **One yard for all ages.** All 71 A have block walls whatever their age `[M]` | Yard column = age of the house; A10, A11 without street wall |
| 13 | **Overlong blank flanks beside roads.** `st_start` left, `gr_lane_lot` left: up to 9 m with hardly an opening and nothing on it | On road corners the flank is a front: programme by compass, meters, pipes, one bay or slit; blank stretch <= 5 m |
| 14 | **Roof edges meet nothing.** `st_lane_corner` left: hoods, balcony, eave all end at different free points | Lower roof, balcony bottom, belt board and shutter boxes share two lines: 2.9-3.1 and 4.45-4.6 |

## 5. Sceptic's checklist (a "no" is a fault, one picture is enough; measure with door leaf 2.0 or a block course 0.20 as ruler)
1. Does the outline of the upper floor differ from the ground floor by >= 0.45 m on at least one visible side, on at least 6 of 10 houses built before 2000?
2. Are there >= 2 roof levels on at least 6 of 10 type A houses?
3. Counting eave heights along any five houses in a row: are there >= 3 different ones (0.1 m)?
4. In the same five: >= 3 roof shapes (gable to the street, gable along it, hip, hip-and-gable, mono, hidden)?
5. Do no two adjacent houses share recipe, or balcony kind together with wall colour?
6. Does every house have >= 4 opening sizes and >= 3 sill heights over all sides?
7. Has the south or garden side a floor-length sash >= 1.65 wide whose foot is 0-0.10 over the floor?
8. Is the glass share of north sides <= 12 % and of south sides >= 18 % (A12 excepted)?
9. Do all heads of one storey (except openings under 0.7 wide) lie within 0.05 of one line, at 1.76-2.05 over the floor (new houses to 2.40)?
10. Are upper windows **not** all centred over lower windows (at least one offset >= 0.45)?
11. Is no wall wider than 5.0 m left without window, vent, pipe or joint?
12. Does the eave depth fit the age: 0.6-0.9 before 1990, 0.35-0.6 to 2010, 0-0.45 after?
13. Is the pitch allowed for the material: tile >= 4 sun, slate >= 3, metal >= 1?
14. Does each lower roof end 0.10 or more under the upper sills, with flashing, gutter and own downpipe?
15. Does the entrance have depth: recess or roof >= 0.6, a landing >= 1.2 x 0.9, 1-3 steps of 0.15-0.18?
16. Is the foundation visible at 0.30-0.45 on every house, B included?
17. Is a balcony 0.85-1.0 deep, its rail 1.05-1.20 over its floor, with a sash that opens to it? Does nothing in concrete hang on a timber house?
18. Is every balcony on the S, E or W side?
19. Is a bay <= 0.50 deep, >= 0.30 over the floor, with its own lid? None on houses before 1980 or after 2010?
20. Do sash colour, shutter kind and wall belong to one column of table 1.2 (new coat allowed, new sashes in one house of six `[G]`)?
21. Does every gate post touch a wall, fence or leaf? Is its top 0.10-0.20 over the leaf?
22. Do wall kind and gate fit the house's age (no pierced block wall before a white builder house)?
23. Is there a gap of >= 0.4 between houses with something in it (unit, pipe, wall), dark at the back?
24. In a grey silhouette at 20 m (fill each house with black): can you name the recipe of 8 of 10 houses?
25. Next to photograph E_59, C_30 or A_42 in the same filter: does our front have as many separate depth planes? (Count: those have 5-7 within 3 m: post, car port, porch, wall, lower eave, upper wall, balcony, eave; ours has 2-3, counted by eye.)

## 6. Not found, open
No age table for the ward; no measured façade shares older than the drawings of S4-S6 (periods 1965-90 rest on photographs, mostly from Hachioji and other places of the same age, only D_ pictures are Saitama); the roof and eave survey S18 covers houses financed by its own loan, not all; colours are by eye.
For the integrator: ridges of the recipes are 6.75-8.2, the layout's `height` is 7.5-8.5 (A), 6.4-7.4 (B) `[M]`: check what reads `height` (aerials, wires, light fittings) before letting the recipe set it. Ground floors that step back leave up to 1.8 m of collision box in the open yard (A6, A11).

## 7. Sources
S1 Prefecture, housing survey 2023: pref.saitama.lg.jp/documents/240159/jyutyo_saitamakenbun.pdf . S2 homes.co.jp lists for the ward (new, and used near the station), read 2026-12-25: homes.co.jp/kodate/saitama/saitama_iwatsuki-city/list/ . S3 City, land readjustment: city.saitama.lg.jp/001/010/015/011/p005079.html
S4 Ministry of Land, standard house 120.08 m² (pp. 88-91): mlit.go.jp/jutakukentiku/shoenehou_assets/img/library/r2text_standard.pdf . S5 A builder's drawing set: papamaru.jp/wp/wp-content/uploads/2022/01/b22a4e7f859bba8dfdf3ef7139d24f88.pdf . S6 Sample drawing set: archi.fukuicompu.co.jp/products/architrendzero/pdf/drawing_preview.pdf
S7 journal.persc.jp/ceiling-floor-heights/ . S8 journal.persc.jp/section-drawing-heights/ . S9 kurashinosunpo.com/mado-kagu-takasa/ . S10 komagura.jp/blog/20190615.html . S12 journal.persc.jp/door-window-sizes/ . S13 Setagaya ward, floor area rule for bays: city.setagaya.lg.jp/documents/3826/4-92-1a.pdf
S14 History of the bay window: madoken.jp/series/1093/ . S15 History of rain shutters: madoken.jp/series/937/ . S16 Sash colours: coco-paint.jp/blog/36961/ . S17 Siding makers' association, share of walls (labels read from charts): nyg.gr.jp/gizyutusiryou/pdf/hyojyun/hyojyun_cap1.pdf
S18 Housing finance agency, survey of new houses 2023 with series since 1995 (capital region n = about 650; roof shape and eaves; series before 2023 national): jhf.go.jp/files/a/public/jhf/400346801.pdf . S20 Lowest pitch: yaneyasan14.net/yanekoubai . S21 Civil Code 234: smtrc.jp/useful/qa/kyokaihikai/qa-kyokaihikai_06.html
S22 First unit house 1971: tatazumai.c.ooco.jp/house/40/m1.html . S23 book.gakugei-pub.co.jp/series-my-dream-home-09/ . S24 Car port sizes: ex-shop.net . S25 Gate planning: lixil.co.jp/lineup/gate_fence/hint/gate/ . S26 Shed sizes: shop.marueikogyo.co.jp/pages/sizeguide-yodo , ex-shop.net/ex-blog/?p=41005
**Photographs** (more than 40 read at full size, only looked at, kept outside the repository). Wikimedia Commons file names: A_4 `Aichi_Tsushima_c20251220_1243`; A_10 `House_in_japan_sep09`; A_16 `Japanese_model_house_ag10`; A_42 `建売住宅_(4355308311)`; A_67 `Kirei_コキアが綺麗_(55611645055)`; A_97 `すっかり色付いたコキア_(53333629120)`;
A_120 `4_Chome_Kamikitazawa,_..._panoramio_(15)`; C_17 `コトコト横邸_-_Flickr_-_m-louis`; C_29 `2_Chome_Kogasaka,_..._(1)`; C_30 `4_Chome_Koyasumachi,_..._(59)`; C_45 `Hatsuzawamachi,_..._(11)`; C_116 `建設中住宅地_-_panoramio_(6)`; C_143 `House_in_Kisarazu`; D_21, D_22 `Saitamakendo_no324_in_iwatuki_word(_1)`;
D_42 `Saitama-kendo_214_Katayanagi`; all others `Higashiasakawamachi,_Hachioji,_..._panoramio_(n)` with n = C_48 169, C_51 34, C_53 62, C_55 85, E_22 118, E_25 120, E_51 144, E_52 145, E_59 151, E_61 153, E_63 155, E_67 159, E_72 163, E_74 165, E_92 181, E_93 182, E_94 183, E_108 196, E_111 199.
