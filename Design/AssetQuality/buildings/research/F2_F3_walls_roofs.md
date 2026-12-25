# F2 walls, F3 roofs, ageing: what is real, what the game shows today, what to build

Research for thread A, 2026-12-25. Lengths in mm unless a unit is given. sRGB 0-255. "Luma step" = one of 255.
Tags: **[Sn]** read in source n (list at the end). **[M]** measured by me on a photograph, a maker's drawing or with the filter emulator. **[R]** taken from `Tools/world/upgrade/RESEARCH.md`.
**[I]** trade knowledge, not confirmed in a source. **[G]** guess or design value. Photo names (`fk_12`) are files in `/home/user/bq/ref/F2` and `F3` (looking only, never a texture).

## 0. The ten findings that decide the work
1. **Rain streaks are the exception.** A street survey in Chiba found clear streaks on 234 of 8,776 buildings = **2.7 %** [S5]. The game puts them on every wall. Remove them from the tiling textures; place them by cause.
2. A real streak has a start and an end: mean width **28 mm on render, 35 on siding, 60 on tile; mean length 0.92 / 1.03 / 0.97 m** [S5]. Ours are about 42 mm wide, run the full wall and pass behind windows.
3. Causes: around windows 62 %, vents and other fittings 19 %, parapets 17 %, joints 2 %. Side: **north 37 %, east 26 %, west 22 %, south 15 %** [S5].
4. Under an eave of 0.6 m the top **0.8-1.0 m of the wall stays dry**; under 0.9 m the top 1.0-1.3 m; with 0.15 m of eave the wettest band sits directly under the eave. The north wall gets about 5 times the hours of driving rain of the others (Tokyo) [S7].
5. Our render has **no relief**: normal map tilt 1.45 degrees rms [M]. CC0 render textures have 5 to 16 degrees [M]. That is why walls read as paper or cloth.
6. The upper roof of a two-storey house is **hidden from the street until about 9-10 m** away, and then its courses are only 0.7-2.4 px high at any distance [M]. Course steps there cannot be seen, they only shimmer. The eave edge, ridge, verge, gutter and tone patches are what the player sees.
7. On pent roofs and one-storey roofs (eave 2.8 m) courses are 4-7 px at 4-15 m [M]: there real wave geometry pays.
8. The filter **erases vertical ribs with a period of 4 to 8 px** (9 to 31 % of the contrast is left) and keeps them from 12 px up; courses with a period of 2 px vanish completely, from 4 px up 69 % and more stay [M].
9. Ceramic siding has one **10 mm sealant joint about every 3 m**, a corner piece with a joint on both sides, and a 10-15 mm dark gap above the drip strip [S4]. We have none of the three. They are the cheapest "this is Japan" signs.
10. Two hard errors: dirt on metal roofs runs across the slope (`tex_roofseam`, `streaks().T`), and the ridge caps and verge rolls are one smooth pipe each, without the joint every 265 or 235.

## 1. What survives the picture (read this before choosing geometry, normal map or texture)
Camera: vertical FOV 60, 1080 rows: **935 px per metre at 1 m**. The brief says "no anti-aliasing"; in fact the game cameras run **2x MSAA** (`QualitySettings antiAliasing: 2`, `m_AllowMSAA: 1`, LIGHTING.md line 22). Geometry edges get two samples, textures get mipmaps and forced anisotropy.

| Distance | px per m | 1 px is | stable geometry (2 px) | texture only below (1 px) |
|---|---|---|---|---|
| 2 m | 468 | 2.1 mm | 4 mm | 2 mm |
| 8 m | 117 | 8.6 mm | 17 mm | 9 mm |
| 30 m | 31 | 32 mm | 64 mm | 32 mm |

Share of a dark line's contrast that is left after `WalkingLit` [M, `Tools/ftf_reference.py`; line = 0.55 of the wall]:

| Line width px | 0.3 | 0.5 | 1 | 1.5 | 2 | 3 | 4 | 6 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| horizontal | .16 | .25 | .50 | .75 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| vertical | .12 | .19 | .39 | .43 | .48 | .74 | .83 | 1.0 | 1.17 |

Share of a pattern's contrast left, by period [M]:

| Period px | 2 | 3 | 4 | 6 | 8 | 12 | 16 | 24 |
|---|---|---|---|---|---|---|---|---|
| vertical ribs, tile columns | alias | .14 | .09 | .19 | .31 | .69 | 1.0 | 1.0 |
| horizontal courses, siding laps | 0 | .49 | .69 | .84 | .90 | .94 | .96 | .96 |

- **Colour is smeared 5 times more than light.** A green or rust strip keeps 24 % of its colour at 4 px, 45 % at 8 px, 70 % at 16 px, 93 % at 32 px, and the colour sits 12-37 px to the right of its cause [M]. So thin rust and algae marks must work by **lightness**; colour only counts from about 16 px up (35 mm at 2 m, 140 mm at 8 m, 0.5 m at 30 m).
- **Light level.** The filter's grain is 1.2-1.7 steps per frame. A mottling of 10 % (sd) gives 17 steps on a sunlit wall (184), 7.6 on a shaded wall (84), 3.6 on a dusk wall (41), 1.8 on a dark one (21) [M]. Away from lamps in the evening only marks of 15 % and more, joints, shadows under trims and silhouettes exist.
- A geometry line of 0.4 px flickers between 0 and 0.5 px while walking, 0.6 px between 0.5 and 1 [M]. Rule: **a step or trim that is under 1 px at the nearest walking distance belongs in the texture or normal map; far versions must drop every step under 1 px**.
- The numbers are for 1080p. In the 960x540 captures everything is half as big: judge fine detail only on 1920x1080 pictures.

Two sizes that follow: the 77 mm corrugated wall shows ribs only up to about 6-9 m, then must become an even tone (its average, not stripes); a 10 mm vertical sealant joint keeps 90 % at 2 m, 40 % at 8 m, 12 % at 30 m, which matches how it fades in photographs.

## 2. Walls
### 2.1 Order from the ground up (all house types)
| Part | Size | Look |
|---|---|---|
| Foundation 基礎 | 300-450 above ground [R]; brush-coated grey mortar, plane 15-30 behind the wall face [I] | cooler and darker than the wall; own fine horizontal brush texture; hairline at corners of vents |
| Vents | older houses: 150 x 300-400 openings at most every 5 m [I]; from about 1995 none, a 20 mm black slit runs all round on top of the foundation [I] | the slit is a line of shadow, not a part |
| Drip strip 水切り | sheet metal, nose 20-30 proud [R], face 20-40 high [I], white, black, brown or steel grey | a bright edge with a **black line above it** |
| Gap over the strip | **10-15** open [S4] | always in shadow: 1.9-4.7 px of black at 3-5 m. Do not close it |
| Belt board 幕板 / middle drip 中間水切り | board 150-180 x 18-20 [I]; middle drip with about 10 mm gap where vertical boards meet between storeys [S4] | `fk_06`: two thin parallel lines, one light, one dark |
| Window surround | 10 mm sealant ring; 10 mm gap over the window head [S4] | thin line in the wall colour, darker after 10 years |
| Pipe or vent through siding | 10 mm sealant ring [S4] | round dark line, 1 streak below |
| Top edge | trim (見切り縁) or frieze under the soffit | 10-20 mm shadow line, no bare meeting of wall and soffit |

### 2.2 Render 塗り壁 (most houses before about 1990)
| Finish | Thickness [S1] | Grain | Relief and gloss | 1 m / 5 m / 20 m |
|---|---|---|---|---|
| リシン (sprayed sand) | up to 3 | 1-3 mm sand, some pin holes [I]; `pm_07` shows a coarse one (no scale in the picture, about 3-8 mm [G]) | normal tilt 8-12 deg rms at 1 mm per px [G]; smoothness 0.03-0.06 | every grain has light and shadow / fine even noise, no pattern / flat colour, only stains, cracks and repairs |
| 吹付タイル (blobs, glossy top coat) | 3-5 | round blobs 5-15 mm, often pressed flat (ヘッド押え) [I] | blob edges 25-45 deg, tops flat; smoothness 0.25-0.35 new, 0.12 chalked [G] | orange-peel with small highlights / soft dimples in side light / flat |
| スタッコ (thick spray) | 4-10 | lumps 10-30 mm [I] | tilt 15 deg rms (CC0 `white_stucco_02` measures 15.6 [M]); smoothness 0.05 | craggy, dirt in the shadow side / clearly rough / slightly darker than smooth walls |
| ゆず肌, さざ波 (roller) | 0.5-3 | waves 3-10 mm | tilt 4-6 deg; smoothness 0.2-0.3 | repainted old walls: soft ripple that closes the old grain |
| Trowelled しっくい plaster | 2-5 [I] | none | tilt under 2 deg, large trowel waves 0.3-0.5 m; smoothness 0.15 | white with soft clouds / plain / plain. The only wall that may look like paper |

- Render houses mostly have **no joints at all**. What divides the wall: storey belt, window trims, drip, corner bead. Edges are rounded 3-5 mm, never knife sharp [I].
- Behind Japanese render is lath mesh, black felt and boards, **never brick**.
- Cracks: under 0.3 wide harmless and invisible past 1 m; from 1 mm visible from the street [S2]. They start at **window corners at about 45 degrees** and run 0.3-1.2 m, or run level at the storey line [I].
- Repairs beat cracks as a picture: `fj_01` shows cracks rubbed with sealant in **smears 20-50 wide, 0.3-1.5 m long, 15-25 % darker and smoother than the wall**, and square patches with a different grain [M]. Good at 8 m, at night near a lamp still visible.

### 2.3 Ceramic siding 窯業系サイディング (most houses after about 1990)
- Board 455 x 3,030, 14 thick (nailed) to 15-16 and more (clipped) [S4, R]. Lies level; ship lap every 455 = a horizontal shadow line of 3-5 mm. Nailed boards: 3 nails across the 455, 20-35 from the end [S4], heads touched up with paint.
- **Vertical joint: 10 wide, at least 5 deep** [S4], sealant matt, recessed 1-2 [I]. Position: every 3,030 at most, normally in line with window edges, through one storey or both (`fk_12`: one line on each balcony front, one next to the upstairs window running down past the storey line). Where a notched board would leave 100 or less beside an opening it is cut through and gets one more joint [S4]: so many windows have a joint running up or down from their edge.
- **Corner piece** (出隅, same pattern): legs 50-90 [M `fk_12`], with a sealed joint on both sides [S4]: at every outer corner there are two thin vertical lines, 50-90 from the edge. Inner corner: one joint.
- Sealant colour: board colour when new; after about 10 years it shrinks, then cracks or peels along one edge, first on west walls and walls with small eaves [S2]. Paint: joint 25-50 % darker than the wall (measured 51-58 % darker line in `fk_12` in sun [M]) with a 1-2 mm black crack along one side.
- Patterns worth having (one brick pattern on all houses is not enough):

| Pattern | Period | Relief | Era [I] |
|---|---|---|---|
| Ledge stone / border (`pk_05`, `fk_12` left) | strips 6 to 12 times as long as high [M], about 20-25 high, lengths mixed 120-300 [I] | 3-6 | 2005 on, the most seen on new estates |
| Small tile (`fe_00` right house) | about 45-60 x 95-230 [I] | 3-4, joint 5-8 | 1995-2010 |
| Plain render look with 455 laps (`fk_12`, second house) | 455 | 1-2 | all, often upper floor |
| Level grooves (`fk_06`: about 200 apart, 5-8 wide) | 150-230 | 5-8 | 1980-2000 |
| Brick, big stone | 60-70 rows; 150-300 stones | 5-8 | 1990-2000 |

- Two-colour print: in `pk_05` soft sandy patches lie on part of some strips of a grey board; luma sd of the whole board 9 % [M]. The mix is per stone, never a gradient over the wall.
- Smoothness 0.2-0.3, mostly satin clear coat; chalked after 10 years to 0.1 [S2 for the time, G for the values].
- 1 m: stone edges, nail heads, sealant skin / 5 m: laps, joints, corner pieces, window sealant / 20 m: tone, joints as faint lines, belt boards.

### 2.4 Metal walls (maker's drawings [S8])
| Kind | Pitch and shape | Depth | Sheet width |
|---|---|---|---|
| 角波 (wide rib, sheds, workshops, side walls) | 130: flat 95, sloped valley 35 at the top, 20 at the bottom; or 125: 95 / 30 / 20 | 14-15 | 780 / 750 |
| Box rib | 49 (23+26) or 37 (17.5+19.5), square | 16 / 12.5 | 148 |
| Trapezoid | 42.5, top 7, bottom 14 | 17.6 | 253 |
| Small round 小波 | 32 | 11-12.5 | 303 |
| Large round 大波 (what our `Siding` means) | 76 | 18 [I] | 610-760 [I] |
| Flat with groove (spandrel, also `fe_11` front gable) | 229 / 278 / 380 / 455 | groove 18-19 deep, about 10 wide | same |

- Sheets overlap by 1-1.5 ribs every 0.6-0.8 m: one doubled rib and a hairline shadow. Level laps every 1.8-2.4 m only on old walls. Screw rows about every 0.9 m (`fl_07` [M]).
- Metal siding boards: 400 wide x 3,030 x 16 [R], groove at each 400.
- Trims: 40-70 wide L corner, 30-50 top and bottom trims, in the wall colour or white.
- Colours: old `fl_07` blue-grey 158,165,171, luma sd 12 % [M]; new white 220,221,217; dark 134,129,121 [S6]. Galvalume is satin (0.4-0.55) and mirrors the sky dimly, not chrome.

### 2.5 ALC and cement panels, tiles, concrete, timber
- **ALC**: panels **600 wide** (300 minimum), 100 thick, up to 4,100 long [S9], upright or level, painted with 吹付タイル. Joint about 10 with bevelled edges, painted over [I]: a soft dark line every 600, plus one level joint per storey. Extruded cement panels: corner joints 15 wide, sealant 15 x 10 [S3]. `fh_03` (steel-frame house) has lines every 0.9 m or so [M].
- **Tiles** (flats, clinics): 45二丁 = 95 x 45 on a 100 x 50 grid, 45 square on 50, joint 5, 5-7 thick [I]; 二丁掛 = 227 x 60 [S10] on about 235 x 70 [I]. Small tiles are stacked in line or half-bond, sheet by sheet (300 x 300 sheets, faint tone steps of 2-4 % between them [I]). Glazed white 212,208,200 [S6]; smoothness 0.5-0.7, joints matt.
- Tile and concrete walls need **movement joints**: upright every 3-4 m and at columns or window edges, level at every floor [S3]; at least 10 x 10, at pour joints 20 wide x 10 deep [S3]. The white tiled block in the distance of `fk_06` shows this grid clearly.
- Western stretcher-bond brick is rare on Japanese walls; brick-coloured 二丁掛 tile in stack or half bond is the normal case [I].
- **Concrete**: form boards 900 x 1,800, cone holes 25-30 wide at 450-600 [I], joints 20 x 10 per storey [S3]. Clean cement board 189,187,177 [S6]. A garden or parapet wall in `fj_10`: lower part 122,123,115, upper part 111,108,95, coping 81,88,52 (dark green) [M]: dirt grows upwards to the wet top.
- **Boards** 下見板: lap about 20 [S4]; 180-210 high; upright battens over them about every 450 (`ff_08` [M]). Weathered grey-brown 71,67,68 to 85,82,85, protected parts browner, 61,44,36 in shade [M]. Burnt cedar is a western Japan habit; in Saitama only as a rare modern panel [I].
- **White plaster** on a storehouse front: 247,245,241 [S6]; black mould dots 5-15 mm, dense in the top corners and just under the eave (`rc_00`), foot greyer.

### 2.6 Colours to start from
Instrument values of new material samples (L*a*b* in [S6], converted by me): lysin white **242,243,241**; elastic lysin 241,240,235; plaster 247,245,241; siding light **214,211,196**; siding mid 193,185,169; white tile 212,208,200; white steel 220,221,217; grey steel 134,129,121; cement board 189,187,177; pine 227,199,158.
Ungraded photographs under grey sky (exposure not calibrated, use the ratios): old render `fj_01` 181,178,169, cleanest spots 200,197,188, dirty lines 146,143,135, wet foot 162,160,148 with 99,96,88 in the runs; cream render `fj_02` 197,189,169; old white house `fk_00` 178,178,164, with grey mould film in the corners, under the eave and round the shed roof.
Albedo to use [G, from the above]: new wall = instrument value x 0.95; 10-15 years x 0.88 and 2-4 units less blue; 30 years, never painted x 0.78. Real light walls are **grey-cream (r-b 8-20)**; our MortarBeige tint 0.90,0.82,0.68 is r-b = 56: too yellow for more than a few houses.

## 3. Roofs
### 3.1 J-shape pantile 和瓦 (JIS 53A), from a maker's sheet [S11]
- Tile 305 x 305, **working width 265, working length 235** (both plus or minus 4), 2.6 kg, 53 per tsubo. Also 228, 250 and 281 wide to fill a row.
- Pitch 2.5/10 to 6/10 (14 to 31 degrees); normal houses 4 to 5/10 (22 to 27 degrees).
- **Profile of the front edge**, digitised from the maker's section [M]; x across the slope, z below the crest, tile face 12-13 thick everywhere:

| x | 0 | 15 | 30 | 45 | 60 | 75 | 90 | 105 | 120 | 135 | 150 | 165 | 180 | 195 | 210 | 225 | 240 | 255 | 265 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| z | 12 | 7 | 1.5 | **0** | 5 | 15 | 24 | 32 | 37 | 39 | **40** | 40 | 38 | 36 | 32 | 28 | 23 | 18 | 14 |

  It is **not a sine**: a narrow crest (about 90 wide), a wide flat trough, steepest side about 28-34 degrees left, 15-22 right. With 5 points (x 0, 45, 90, 155, 265) the error stays under 6 mm: good enough for geometry.
- Step from course to course = tile face 12-13 plus a dark gap [M]; our step is 28.
- **Eave tile** (万十軒): a straight face about 50-70 high hangs under the wave, one tile = 265, a hairline between tiles (`rc_07`). Under it black, then the gutter.
- **Ridge**: flat のし瓦 206 wide x 265 long, 2-5 layers (3 on the main ridge of a normal house [I]), each layer 10-20 narrower or equal; their mortar stands **30 behind the face** [S4], so every layer has a black line under it. Cap: round 152, 182 or 220 wide, **265 long, with a raised collar at every joint** [S11]. Copper or steel tie wires over old ridges (`rd_03`). End piece: 5, 6 or 7 sun (150-210) small plaque with side scrolls or a plain arch (カエズ) [S11]. New houses: one low cap without のし (F1: 230 wide, 302 long [S11]). White plaster half moons (面戸) under the ridge, grey and cracked when old.
- **Verge** (袖瓦): a stair of single tiles, one per 235 course, each with its own side flap about 100-130 high [M `rc_07`]; flap tones differ by up to 30 steps. Never a smooth roll.
- **Snow guards** exist near Tokyo too: a ring or lip tile on every second column, two courses staggered, first at the 2nd and 3rd course, repeated about 15 courses higher (`rc_18` [M], `rc_00`); `rc_14` has one full row. About a third of the houses [G].
- Colours: smoked silver ibushi median 127,125,126, crests with sky 206, front faces 64 [M `rc_07`, `rc_14`]: the front face is **0.3-0.5 of the top face**. Glazed: black, dark brown, blue, green, red-brown (`fe_11`), dark green-black (`rc_18`). Smoothness: ibushi 0.35-0.45, glazed 0.7-0.8, old unglazed 0.15 [G].
- **Tile to tile**: tone sd **13 %** on an old roof (`rc_16`, p5 94, p95 141), under 5 % on a new one; ours is about 3 % (`0.06 * (var - 0.5)`). Old roofs show single dark tiles, groups, and one replaced area in another colour (`pk_02`).
- After 30 years: small individual twist, slips, plaster loss at the ridge; frost flakes on tiles older than about 40 years [S2]. Values: twist up to 1 degree, height 2-4, side 3-5, ridge sag 10-25 over 8 m [G]. No open holes: a hole is covered with a blue sheet at once (`pk_02`).
### 3.2 Flat tile 平板瓦 (F-shape) [S12, S13]
Working width 306, working length 280 (270-285), total 344 x 352; pitch from 2/10, usual 3 to 6/10. Face is flat with one low ridge or two; joints are staggered by half a tile; front edge 25-35 thick with a shadow gap [I]. Ridge: angled cap 230 x 302. Snow guard tiles and vent ridges exist [S12]. S-shape (Spanish, `fe_20` orange): one big round roll per tile, about 260-300 pitch, 50-60 high [I].
### 3.3 Slate 化粧スレート (コロニアル)
- 910 x 414 x **5.2**, exposure **182** [R]. Many types have cut-outs in the lower edge, so the course line jumps by 10-20 mm in blocks of 100-250, with upright slits between them [I]; in `fk_09` the lines are slightly wavy, never ruled [M].
- Our step of 12 is twice the real one and under 2 px at every street distance: put it into texture and normal map, zero triangles.
- Ridge and hip: folded sheet metal, 100-120 per side, flat, **30-40 high box edge**, joint every 1.8 m, nails on the sides about every 450 [I]. Often a **contrasting colour** (`fk_09`: blue-grey on brown). Verge: metal trim 30-50 high. Eave: metal drip, no thick edge.
- Snow guards: small L or fan pieces 30-50 high, one or two rows, 0.45-0.9 m apart [M `fh_03`, `fk_09`].
- Colours [M, soft overcast film scan]: brown 95,90,82; grey 109,111,109; blue-grey 107,112,110; green 111,110,95. New smoothness 0.25, old 0.08 [G].
- Life: visibly faded after about 10 years, then bare fibre soaks water, warps, breaks, grows moss; metal parts rust from about 15; replaced after 15-25 years [S2]. A 30-year-old slate roof in good order was repainted: even colour, slits half filled.
### 3.4 Metal
- **瓦棒** (sheds, lean-tos, extensions, 1960-85): pitch **418**, batten 45-50 wide x **37-40 high**, pan 368 [S8]; core at least 45 x 40 [S4]. Batten ends show at the eave as small caps.
- **立平** standing seam (new flat-pitch roofs): 350-360 (390) wide [S14], seam 25 high x 10-15 [I]. Pitch from 0.5/10 [I].
- **折板** on workshops: folds 88 high at 200 [I], open zigzag ends at the eave (`ra_05`, best sign of a shed roof), bolt caps on each crest, verge trim fixed every 1.2 m at most [S3].
- Bands of colour differ by sheet; oil-canning shows as soft waves in the reflection.
### 3.5 Eaves, soffit, gutters
| Part | Size | Notes |
|---|---|---|
| Overhang | 600-900 old and normal [R]; 300-450 on new estate houses, 100-250 on box types [I] | decides the dry band (part 4) |
| Fascia 鼻隠し | 150-210 x 20-30 [R], joint every 3,030 [I] | half hidden by the gutter |
| Barge board 破風板 | 180-240 x 20-30 [R], joint at the ridge | paint peels first here: sun and rain |
| Soffit 軒天 | boards 910 wide with 2-4 mm joints or batten strips [I]; `fh_03` shows seams every 0.9 m in the wall's cream | matt, 10-20 % darker than a white wall; vent: slot near the wall, or a board with rows of 5 mm holes [I] |
| Soffit, old houses | boarded, dark brown, rafters visible every 303-455 [I] | black at dusk |
| Gutter half-round | 105 or 120 [R]; brackets at most **600** apart [S4], about 490 in `rc_00` [M] | front lip 1/2 to 2/3 of its width in front of the roof edge; fall 1/1000 or 5/1000 [S15]; joint sleeves every 3.6-4 m [I], end caps, outlet box |
| Gutter box | 100-130 wide, 80-110 high, straight front, hidden brackets [I] | houses after 2000 |
| Downpipe | 60 round, or about 60 x 40 rectangular [I]; brackets at most **900** apart for PVC [S4] | slanted link 呼び樋 from the outlet to the wall, then down the corner; sleeves with collars; ends in a pipe or a shoe over a concrete gutter |
| Colours | ivory, brown, black, white, grey | the pipe is white or brown where the wall is not (`fk_12`, `fk_06`) |

A fall of 1/1000 is invisible; a gutter **out of true by 10-30 mm on one house in five** [G], with grass or pine needles in it (`rc_18`), says more.

### 3.6 Flat roofs
Parapet 150-600 [I]; metal coping 200-300 wide, front fold 40-60, **joint every 3-4 m with a dark line and a streak below** [I]; or mortar coping with green top. The side to which the coping slopes gets the streaks, the other stays clean [S1 plate p. 65].

## 4. Ageing in Saitama: where, why, how strong
### 4.1 The two maps every wall needs
**Rain map** [S7, read off the figure]: hours per year with more than 3 mm/h on the wall, Tokyo 2004.

| Eave | Dry top band | Wettest place | Hours |
|---|---|---|---|
| 0.9 m | 1.0-1.3 m | outer corners, 1.5-4 m below the eave | north 30-40 (only north was drawn) |
| 0.6 m | 0.8-1.0 m | outer corners, 1.2-2.8 m below; west and south walls nearly even below the dry band | north 30-40; east, south, west 6-8 |
| 0.15 m | none | the band 0.3-1.0 m under the edge | north 50-55 |

The middle of the wall near the ground gets the least driven rain but the most splash.
Design formula [G, fitted to the table]: `wet = smoothstep(1.2 k, 1.8 k + 0.3, z_below_eave) * (0.6 + 0.4 * edge) * side`, k = eave depth in m, edge = 1 at the outer corner falling to 0 after 2.5 m, side = north 1, others 0.3.
**Sun map**: south and west fade and chalk; under the eave the old colour stays. `pm_03`: the top quarter of old blue shutters is still deep blue, the rest bleached nearly white.

### 4.2 Marks, with cause and size
Sizes, contrasts and shares without a tag are design values [G], chosen from the photographs by eye; the cause and the place are from the source named.
| Mark | Where and why | Size | Contrast | Share of houses |
|---|---|---|---|---|
| Streak under a sill | from **both ends of the sill** and where the drip nose ends; dust collects on the sill, first rain carries it down [S5] | 24-56 wide, 0.7-1.3 m long, soft end, slight wander on coarse render [S5] | official grade 3 of 5 "clearly visible": **15-20 % darker**; grade 2: 6-11 %; grade 4: 28-34 %; grade 5: 40-52 % [M on S1] | 3 % strong [S5], 15-20 % faint (grade 2) [G] |
| Under a round vent up to 100 | one streak from the middle of the lower edge; at 150 three, at 200 four [S16] | as above, 20-30 wide | grade 2-3; darker the more it sticks out | with the vents |
| Under a square box, sign, meter | two streaks from the **lower corners** [S16] | same | same | with the boxes |
| Coping, parapet | many thin parallel lines, 20-60 apart, starting at the edge, following the grain of the render [M on S1 plate p. 65] | 5-15 wide, 0.3-1.5 m | grade 2-4 | flat roofs with outward slope |
| Clean shadow | below a lamp, box or hood the wall is **lighter** in a stripe as wide as the thing [S1 p. 67] | width of the thing, 0.5-2 m | 5-8 % lighter | wherever the wall is old |
| Mould on old gable render | hangs from the verge in broken tongues: dashes 0.1-0.6 m long, staggered (`fe_11`) [M] | 20-60 wide | median 0.57, darkest 0.39 of the clean wall | 1 in 20 old houses, north or shaded |
| Green algae | north wall, foot, behind plants and air conditioners, below wet copings; within 5 years on siding [S2] | patches 0.2-1.5 m, soft; tongues below edges 0.2-0.5 m | colour 89,96,44 on a wall of 136,137,125 [M]; as a film 5-12 % darker and 4-8 units greener | 1 in 4 north walls [G] |
| Dark film under the eave | shaded side, still damp air just below the soffit; found **without** rain [S17] | top 0.3-0.6 m | 5-10 % darker | few, north side only |
| Splash zone | rain bouncing off hard ground; mud over soil | strong to 0.25-0.3 m, gone at 0.5-0.6 m [G]; most of it lies on the foundation | 10-20 %, warm grey-brown | all, weaker over gravel |
| Black line over the drip strip | water stands on the edge of the render [S2 plate] | 50-100 high, ragged | 15-30 % | 1 in 5 render houses |
| Runs on the foundation | from the ends and corners of the drip strip [S2 plate] | 10-30 wide, full height | 10-25 %, brown if steel | 1 in 5 |
| Gutter end or joint leak | one dark run on the wall or a fan on the fascia [S2 plate] | 80-200 wide, 1-3 m | 20-35 % | 1 in 10 |
| Rust | **lower edge and cut edges of steel sheets first**, then screw rows and laps; runs down from there (`pm_03`, `fl_07`, `ra_05`). In `pm_03` the bottom eighth of the sheet is dark rust, the top clean | run 5-30 wide, 0.1-2 m | faint run 0.86 of the wall [M]; spots 65,32,19; open rust 150-200, 90-105, 60 | old steel walls, hoods, brackets |
| Chalking, fading | about 10 years [S2]; south and west; colour loses saturation, gets lighter | whole area with the shape of the eave shadow | 5-15 % | houses 10 years after paint |
| Sealant | about 10 years: shrinks, cracks, peels at the edge; grey dirt beside it [S2, S1] | 1-2 crack; dirt 5-15 each side | joint 25-50 % darker | siding 10 years and older |
| Efflorescence | white, from cracks and joints of concrete, block walls, tiles with hollow backs | runs 5-20 wide, 0.1-0.5 m | 10-25 % lighter | rare on houses, common on retaining walls |
| Patches, repainting | half a wall, one storey, around a new window or an old air conditioner hole | straight edges | 3-10 % tone step | 1 in 6 [G] |
| Soot | above bath boiler and kitchen hoods | 0.2-0.5 m fan | 15-30 % | few |

### 4.3 Roof ageing
- **Moss and lichen sit in the lap lines and slits, lower third and shaded edges, mostly on north slopes** [S2 plate]: moss median 84,107,55; lichen dots 20-80 mm 161,152,122 on slate 110,105,87 [M]. South slopes only fade.
- Under a chimney, aerial mast or steel bracket: one rust run **down the slope**. Under copper: a clean strip. Below a valley: darker, leaves.
- Slate: whole tiles lighter or darker, some chipped corners. Tiles: tone patchwork. Metal: rust at seams, nail rows, eave drip edge.
- Metal ridge caps age separately: they go matt and lift a little (10-20 mm) at a joint on old roofs [I].
- The gutter's outside has dark vertical drips under every joint sleeve.

### 4.4 What never happens (do not paint it)
1. A streak that begins in the middle of a blank wall, runs the full height, or goes on below a window it passes behind. 2. Streaks at even distances. 3. The same grime on all four sides or on every house: the mean life of a demolished house is about 30 years and coatings are renewed about every 10 to 15 [S2, I], so **half of the walls are simply clean**.
4. Bricks behind broken render. 5. Rust on aluminium sashes, PVC gutters, ceramic siding without steel above it, or in the open field of galvalume. 6. Edge wear to bare metal along every corner. 7. Peeling curls over a whole wall (only the lowest 0.8 m of a wet back lane, `fj_02`, and wood).
8. Moss cushions on sunny walls. 9. White salt runs on painted render or siding. 10. Dirt that gets lighter towards the ground. 11. Dark noise clouds 1-2 m wide without a reason (our `cloud` term). 12. Open holes in an inhabited roof. 13. Dirt across the slope of a roof.

## 5. What the game gets wrong today, worst first
Pictures: `Captures/world/unity/Iwatsuki_Day|Evening|Night/{views,spawns,bike,scooter}` of 2026-12-24. Not judged: `Iwatsuki_Day/walk` (2026-12-09, old).

| # | Fault, picture and place | Cause in code | Repair | Tool at 2 / 8 / 30 m |
|---|---|---|---|---|
| 1 | Even grey bars over all light walls, through full height, passing behind blinds and windows: `bike_saddle_ahead` white house; `st_start`, `spawn_start` beige house left; `st_lane_corner` left house; `sc_port_b` white panel | `streaks()` baked into Mortar, Siding, Panel, Brick, SidingBrick, Mosaic, Concrete (also Block, Shutter, StationPanel, BackdropFacade: other families; 96 cells per 4 m = 42 mm, restarts every 4 m); plus `_Streak` 0.12-0.32 in `IwTown` on nearly all walls | delete `streaks()` from every wall texture; `_Streak` to 0-0.04; place streaks as marks from sills, vents, copings, gutter ends with the sizes of 4.2 on 1 house in 5, strong on 1 in 30 | marks (decal strips, atlas) / same / same, drop those under 1 px |
| 2 | Render like paper or cloth: `bike_saddle_ahead` (soft 40 mm blotches), `sc_port_a` white wall right at 1-2 m, `gr_plaza_trees` house | one `Mortar` map at 3.9 mm per px for beige, grey, plaster, concrete and foundation; normal tilt 1.45 deg | 4 own finishes (リシン, 吹付タイル pressed, スタッコ, plaster) with a tile of 1.0-1.5 m at 1-1.5 mm per px, tilt as in 2.2; finish chosen per house by era; plain albedo with less than 2 % sd | normal map / normal fades by mipmap, small roughness rise / colour only |
| 3 | Siding without sealant joints and corner pieces, one brick pattern on all: ground floors along the lane in `st_lane_corner`, `st_junction` | `walls()` has no joints; `corner_finish()` skips SidingBrick; only 3 hand-marked side walls have joint strips | layout rule: joints of 10 mm at 3.03 m or less and at window edges, corner lines at 60-80, sealant ring at windows; 4 patterns | flat strip 1 mm proud or texture line / same / line may stay (12 % left) |
| 4 | Two hard level tone steps across a whole wall: `bike_saddle_ahead`, at rows 288 and 439, 8 and 13 luma steps [M]; faint ones on the gable in `sc_port_a` | not found; probably separate lightmap charts or wall quads of the storeys [G] | first find it in the lab with a flat material; then one wall = one chart, or hide the edge behind a belt board | geometry or bake |
| 5 | Roof fields are flat planes with ruled lines: `li_pref2` left tile roof, `st_lane_corner` right, `sc_port_a` row of roofs | wave painted into albedo (0.38-0.80, does not follow the light), wave normal too weak (8.6 deg rms; the real profile has 18 rms, 34 at the steepest), `var` 3 % | new RoofTile from the profile in 3.1: true normals, albedo flat with only a dark lap line and trough, tile tone sd 6-13 % from a second, much larger tone map | wave geometry on pent and one-storey roofs / normal map / tone patches and columns |
| 6 | Course steps on upper roofs shimmer and cost triangles for nothing | `roof_plane()` steps every course (jtile 28, slate 12) | two-storey main roofs: flat plane plus texture; keep steps on roofs with an eave under 3.5 m; slate never | geometry / texture / texture |
| 7 | Foot of the wall is a plain band: no black line, same texture: all houses in `st_lane_corner`, `spawn_start` | base uses `Bldg_Mortar`, strip sits on the base without a gap | base plane 20 back, 12 mm black gap over the strip, own brushed texture, mould band and runs on some | geometry (strip + gap) / same / dark line in the texture |
| 8 | Same dirt on all sides, no dry band under eaves | shader knows only height and a value per plot | rain map 4.1 per wall from eave depth and compass side, written by the generator as marks or, better, vertex colour (IwTown reads none today: ask thread C) | vertex colour or decal |
| 9 | Ridge caps and verges are smooth pipes; the noshi layers have no joints and no recess | `roll()`, `ridge_stack()` build one piece per run | collars every 265, noshi layers with 30 deep black gaps, verge as a stair of flaps every 235; plaques on plain gables too | geometry for silhouette / geometry / far: simple bar with notched outline |
| 10 | Dirt on metal roofs runs parallel to the eave | `tex_roofseam`: `streaks(n, rng).T[::-1]` | remove the transpose; runs start at ridge, nails, joints; seam pitch 418 with 45 x 40 battens as geometry, 355 with 25 seams as texture | geometry for 瓦棒 / texture / texture |
| 11 | Soffit, fascia, gutter: single flat colours, no joints | plain colours, `_Mottle` none | soffit texture with seams every 910 and hole strip; fascia joints; gutter sleeve every 3.6 m and end caps; faint drips | texture + small geometry / texture / silhouette |
| 12 | All houses the same age and the same yellow | tint 0.90,0.82,0.68; one plot value | age class per house: new or repainted 50 %, middle 35 %, old 12 %, neglected 3 % [G]; colour table 2.6; fewer beige, more grey-white, greige, two-tone | colour |
| 13 | Tile module wrong | `TILE_PITCH` 285.7, `COURSE` 222 | 265 and 235; texture tile 2.12 x 2.115 m = 8 x 9 tiles | texture |
| 14 | Brick block in `st_junction` looks American | `tex_brick` stretcher bond 227 x 60 | stack or half bond, 235 x 70 grid, movement joints each 3-4 m and at floors | texture + joint strips |
| 15 | Metal walls: ribs too shallow, dirt bars across laps, `spawn_origin`, `spawn_west` | tilt 18 deg rms, real 76 x 18 wave reaches 36 | right normals; add 130 mm 角波 for box houses; rust only from lower edges and screws | geometry only at wall ends / normal / even tone |
| 16 | Roof materials never weather | Standard shader | tone map and moss in lap lines baked into the texture, north and south version of slate | texture |
| 17 | No snow guards, no verge or ridge joints on slate | missing | L pieces 40 high, 0.6 m apart, on a third of slate and tile roofs; ridge joint lines | small geometry / drops out at 20 m |

At **dusk and night** (view sheets of 2026-12-24) walls away from lamps and roof fields are nearly black. There the order changes: 9, 7, 11 (outline of ridge, eave, gutter against the sky; shadow gaps) first, then 2 near lamps, where light grazes the wall and a missing relief shows most.

**Wasted or harmful through this filter:** grain finer than 2 mm in albedo (use normal only); nail heads past 2 m; sealant cracks past 1.5 m; course steps on high roofs; slate steps; 32 mm corrugation past 3 m; colour of thin rust runs past 3 m (make them dark instead); parallel vertical lines with a spacing of 4-10 px at the usual viewing distance (they turn into mud or crawl); high-contrast noise in albedo (reads as film grain).
**Worth more than expected:** horizontal shadow lines (drip gap, laps, belt boards, eave edge, sill noses): they pass the smear untouched and stay visible at 30 m from 30 mm up; black gaps; single tiles of another tone; repaired areas; outline.

**Budget hints** [G]: 1024 px BC7 or DXT5 with mipmaps = 1.33 MB. Four render normals, four siding sets (albedo + normal), J tile, flat tile, slate, 瓦棒, soffit, base = about 22 maps = 25-29 MB. Taking `streaks` and shared `Mortar` out frees nothing, so watch the +45 MB. A wave tile in geometry with 5 points and a front face costs 16 triangles: a pent roof of 8 x 1.2 m = 150 tiles = 2,400; a full main roof 10 x 5 m = 800 tiles = 13,000. So waves on pent roofs, first two courses of main roofs, and nowhere else.

## 6. Checklists for the sceptic (answer yes or no; every "no" is a fault)
Use 1920x1080 pictures through the filter, plus one without. "House" = every house within 30 m of the view.
### Walls
1. Does every streak begin at a sill end, vent, box corner, coping, gutter joint or crack? 2. Is every streak shorter than 1.5 m (coping up to 3 m), and 20-60 mm wide? 3. Are strong streaks (15 % or darker) on at most 1 house in 20 per view, and no streak at all on at least half of them?
4. Does no mark continue past a window, pipe or belt board? 5. Is the spacing of marks uneven (no two gaps equal within 10 % three times in a row)? 6. Is the wall lighter or cleaner in the top 0.8 m under an eave of 0.6 m or more? 7. Do north walls carry at least twice the marks and green of south walls?
8. In side light at 2 m: do you see relief on render, and can you name the finish (sand, blobs, thick lumps)? 9. Is there no repeat visible in 8 m of wall? 10. Has each siding house joints 10 mm wide, never more than 3.03 m apart, in line with openings where possible? 11. Two thin lines 50-90 mm from every siding corner?
12. Do level laps run round the corner at the same height, 455 apart? 13. At least 4 siding patterns in the lane, and never the same pattern and colour on neighbours? 14. A black gap 10-15 high over the drip strip, visible at 5 m? 15. Is the foundation another material than the wall, 300-450 high, set back or level but never proud?
16. Does the splash dirt end below 0.6 m, stronger over hard ground? 17. No level tone step over 3 luma across a plain wall? 18. Tiles in stack or half bond with movement joints every 3-4 m and at each floor? 19. Ribs of metal walls upright, sheets 0.6-0.8 m wide, no crawling stripes while walking from 15 to 5 m?
20. Rust only on or below steel, strongest at lower edges? 21. Wall colours: at least 8 different, most with r-b between 5 and 25, no more than 1 in 6 clearly yellow? 22. Is about half of the houses clean or freshly painted? 23. At dusk under a street lamp: does the wall show grain, joints and shadow lines instead of an even gradient? 24. Do storeys differ (belt board, middle drip or other finish) on at least 1 house in 3? 25. Is there nothing from list 4.4?
### Roofs
1. Tile columns 265 and courses 235 (count 10: 2.65 m and 2.35 m)? 2. Is the wave asymmetric, narrow crest and wide trough, 40 deep? 3. Is the eave of tile roofs a scalloped edge along its whole length with a black line and then the gutter below? 4. Do single tiles differ in tone (sd 6-13 % old, 2-5 % new), with no repeat inside one roof?
5. Is the front face of a tile 0.3-0.5 as bright as its top? 6. Ridge: caps with collars every 265, 2-5 layers with black gaps, an end piece at both ends? 7. Verge a stair of single tiles, not a pipe? 8. Slate lines slightly uneven, exposure 182, thin edge, no thick steps? 9. Slate ridge in flat folded metal with joints every 1.8 m?
10. Dirt, rust and moss run down the slope or sit in the laps, never along the eave? 11. Moss only on north or shaded slopes and near trees? 12. No line pattern that crawls when walking from 40 to 10 m? 13. Roof pitch between 14 and 31 degrees for tiles [S11], 17-27 for slate, under 10 for 折板 and standing seam sheds [I]? 14. At least 4 roof kinds in a view of 10 houses, old houses tile, 1980-2005 slate and flat tile, sheds metal?
15. Overhang fits the era: 600-900 old, 300-450 new, 100-250 boxes? 16. Soffit with seams and a vent, not a plain sheet? 17. Fascia 150-210, barge board 180-240, both with an end and a joint? 18. Gutter lip in front of the roof edge by half its width, brackets every 0.45-0.6 m, sleeves, end caps, an outlet with a slanted link to the pipe?
19. Downpipe brackets at most 0.9 m apart, pipe ends in something at the ground? 20. Snow guards on some roofs, in rows, near the eave? 21. Outline against the evening sky: ridge with end pieces, verge steps, aerial or tank, gutter edge; can you tell a tile roof from a slate roof by outline alone? 22. Is any old ridge or gutter slightly out of true, and no new one? 23. 瓦棒 battens at 418 with caps at the eave? 24. Flat roofs: coping with joints every 3-4 m and streaks only on the outward side?

## 7. CC0 textures (checked 2026-12-25 in the site catalogues; licence CC0 1.0 for all of both sites)
Own textures are better for everything with a Japanese module: siding, J tile, flat tile, slate, 瓦棒, tiles, ALC, soffit. Use scans only for grain. All links are the asset pages.

| Asset | Size | Use | Verdict |
|---|---|---|---|
| Poly Haven `white_stucco_02` https://polyhaven.com/a/white_stucco_02 | 1.8 m, tilt 15.6 rms, albedo 174,173,170 [M] | スタッコ and rough 吹付 normal | **yes, best match** |
| Poly Haven `white_stucco` https://polyhaven.com/a/white_stucco | 2.0 m, tilt 5.3, 215,211,208 | リシン / ゆず肌: scale to 1.0-1.2 m, normal x 1.8 | yes, or own noise |
| Poly Haven `weathered_plank_siding` https://polyhaven.com/a/weathered_plank_siding | 1.57 m, 76,61,50, rounded log-like boards | grain and grey for 下見板, not its shape | grain only |
| Poly Haven `corrugated_iron`, `worn_corrugated_iron`, `rusty_corrugated_iron` https://polyhaven.com/a/corrugated_iron | 1.12-2.0 m | rust and zinc grain; ribs by own profile | detail only |
| Poly Haven `worn_mossy_plasterwall` https://polyhaven.com/a/worn_mossy_plasterwall | 1.8 m | reference for algae edges | mask at most |
| ambientCG `Concrete046`, `Concrete034` https://ambientcg.com/a/Concrete046 | 2.4 / 1.1 m | exposed concrete, foundation | yes |
| ambientCG `Leaking012A` to `019C` https://ambientcg.com/a/Leaking012A | procedural leak masks | shape source for streak marks | useful, but thin black runs: soften to 20-60 mm |
| ambientCG `CorrugatedSteel007A`, `009` [R] https://ambientcg.com/a/CorrugatedSteel009 | no size given | painted steel with rust | detail only |
| ambientCG `RoofingTiles013A` [R] https://ambientcg.com/a/RoofingTiles013A | 2.9 m, procedural | slate | no (against [R]): also procedural, and its courses do not fit 182 without rescaling [G]; own is easy |
| Poly Haven `grey_roof_01`, `roof_slates_03`, `clay_roof_tiles*` | | European slates and clay | no: wrong shape |

## 8. Sources
[S1] NILIM Technical Note 1182 (2021), ageing of sprayed finishes, table 3.2.1, grey scale fig. 4.1 (p. 40), plates pp. 65-67 of the PDF: https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn1182pdf/ks1182.pdf
[S2] NILIM, maintenance guideline for timber house envelopes, chapter 3 (147 of about 700 houses surveyed mainly round Tokyo, 2007-2015; ages, plates): http://www.nilim.go.jp/lab/hcg/buildingdepartmentwebsite/chap3honbun.pdf
[S3] MLIT public building standard specification 2016, 9.7.3 joint sizes, 11.1.3 movement joints, 8.5 cement panels: https://www.mlit.go.jp/common/001472791.pdf
[S4] MLIT public **timber** building standard specification 2016, chapter 19.3 siding, 13.3 metal roofs, 13.5 tiles, table 13.8.2 gutters: https://www.mlit.go.jp/gobuild/content/001472631.pdf
[S5] Ohnishi, Matsui, Yuasa, field survey of rain streaks, Nihon University 2010 (8,776 buildings in three areas of a Chiba suburb, about 1 km square each; "streak" = noticed by eye from the street): https://www.cit.nihon-u.ac.jp/kouendata/No.43/4_kenchiku/4-004.pdf
[S6] Ochibe, Matsui and others, streak tests on 23 wall materials with L*a*b* of each, 2007: https://www.cit.nihon-u.ac.jp/kouendata/No.40/4_kenchiku/4-002.pdf (first streaks after 3 days, 15 of 23 materials after 3 months, facing north)
[S7] NILIM Technical Note 975, chapter V, figs 3.4.1 and 3.4.2 (driving rain by eave and side, method Ishikawa): https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn0975pdf/ks097517.pdf
[S8] Metal sheet maker, drawings of wall and roof sections: https://jfe-hnk.co.jp/product/data/2023gaiheki.pdf , https://jfe-hnk.co.jp/product/data/2023kaishuu.pdf
[S9] ALC panel maker's sheet: https://www.kenzai-navi.com/uploads/makers/clion/catalogs/clion_260130_C.pdf
[S10] Tile shop, 二丁掛 size: https://www.rakuten.co.jp/ceracore/contents/outerwalltile/
[S11] J tile maker's sheet with sizes and section drawing: https://try110.com/archives/020/202408/c5890021f08835916a640a47f5c3ab028bfa57e06cf539e1ac152b8514b322af.pdf
[S12] Flat tile installation manual: https://www.try110.com/archives/010/sekouyouryou13_26.pdf ; [S13] flat tile sheet: https://www.try110.com/archives/017/f66eefae4a930b69a3ad6bf2c00f726c.pdf
[S14] Standing seam manual: https://www.niscs.nipponsteel.com/products/pdf/e-tatehira1-2-man_202403.pdf
[S15] Gutter manual (read through the fetch tool, not as a drawing): https://www2.panasonic.biz/jp/sumai/outside/amatoi/sekou/pdf/basis_construct01/02_noki_sekou.pdf
[S16] Okabe, Matsui, Nagai, streaks below fittings, 24 weeks outdoors, 2013: https://www.cit.nihon-u.ac.jp/laboratorydata/kenkyu/kouennkai/reference/No.46/pdf/4-50.pdf
[S17] Nakajima, Hokoi, Ogura, algae on walls under eaves (calculation): https://repository.kulib.kyoto-u.ac.jp/server/api/core/bitstreams/4aa8ce85-3bdd-4b1c-aa7c-58c74d7cd906/content

**Photographs looked at in full size (36):** F2 `pk_02 pk_05 pm_03 pm_07 pm_15 fe_00 fe_05 fe_11 fe_17 fe_18 fe_20 fe_21 fe_24 ff_08 fh_03 fh_14 fj_01 fj_02 fj_10 fk_00 fk_06 fk_09 fk_11 fk_12 fl_01 fl_07`; F3 `ra_05 ra_08 rc_00 rc_04 rc_07 rc_14 rc_16 rc_18 rd_03 re_03`; plus 10 plates from S1 and S2. Addresses in `SOURCES.tsv` beside them. The best six for a builder: `fk_12` (new estate, joints, corners, pipes), `fj_01` (old render, repairs), `fe_11` (mould, metal front, roofs), `rc_07` (tile eave and verge), `fk_09` (slate from above), `pm_03` (steel, fading; colours are graded).
**Not found, so marked as a guess:** measured height of the splash zone, share of roofs with snow guards near Saitama, age mix of Iwatsuki's houses, sizes of ridge metal and S tiles. **Limits:** photo colours are not calibrated (use ratios), S5 was counted in Chiba in 2010, S7 is one year of Tokyo weather, filter numbers are for `WalkingLit` at 1080p with a numpy copy of the filter, not the engine.
