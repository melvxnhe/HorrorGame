# The bar: `road` (everything the player walks and drives on)

Written 2026-12-25 on 963b7cb4. Nothing was built, nothing else was changed.

**How sure a statement is.** [M] = measured in this repository (Blender triangle count, layout JSON, texture or picture values). [S1]...[S21] = page or drawing opened for this file, S1 to S15 listed at the end of section 2, S16 to S21 in section 3.
[K] = general knowledge, not checked: check against a photograph before modelling. [G] = my guess.

**The answer in short**
- The town's ground is well *laid out* (tiers, joints, wear map, no z-fighting) but it is **drawn, not built**: about 11,900 m² of asphalt share one noise tile that has contrast at 2 to 30 mm and nothing at 0.1 to 1 m.
- Repairs are flat rectangles. Junctions have no kerb radius, no dropped kerb and no tactile paving. The gutter lid is a product that does not exist. The 止まれ is a stretched font.
- **Rebuild from nothing:** asphalt set, repairs and cracks, junction corners with dropped kerbs, gutter strip, cast covers, 止まれ and the other road letters. New: tactile paving. **Improve:** kerb blocks, L-gutter, plaza, pavement blocks, coin parks.
- Edges to other families: `train` owns ballast, rails and crossing deck; `yard` owns wheel stop and lock plate as models. `road` owns the asphalt, lines, numbers, drains and stains around them, and the ramp up to the crossing.

## 1. What exists

Models: `Assets/Iwatsuki/Art/World/Streets_*.fbx`, built by `Tools/world/blender/streets_world.py`; the numbers after a function are its lines. Pictures: `Tools/world/textures/town_road.py` (tiles), `town_wear.py` (wear map),
assignment `Tools/world/materials/looks/town.json`, shader `Assets/Iwatsuki/Shaders/IwTown.shader`. Whole family about 253,000 triangles, no levels of detail [M]. "Near" = the player can stand on it (eye 1.6 m) unless noted.

| Asset | File / material | Triangles [M] | Texture | Placed [M] | Near | Screen time [G] |
|---|---|---|---|---|---|---|
| Asphalt, main road | `Roads_R122`, `_Pref2`: `Asphalt`, `Asphalt2` | 400 | 1024 on 2 m = 512 px/m | 6,220 m² | on it | 25 % of every street picture |
| Asphalt, lanes | `Roads_Lanes`: `AsphaltLane`, `Asphalt` | 446 | same tile, other tint | 3,330 m² | on it | 25 % in lanes |
| Lots (car parks, coin parks, pads) | `Ground_Lots`: one flat quad per lot | 12 for 2,399 m² | same tile | 2 car parks 1,764 m², 4 coin parks 635 m², 5 pads | on it | 5 % |
| Patches, trenches | `Markings`: `Road_Patch`, `Road_Trench` | 1,894 | `AsphaltNew` 1024 (normal = old asphalt) | 185 m² + 153 m² | on it | 6 % |
| Cracks and seals | `CrackSeal` | 4,004 | 512 on 1 m | every 6 to 18 m | on it | 2 % |
| Paint, white | `Mark_White` | 11,222 | 1024 on 2 m | 406 m², 8 zebras | on it | 6 % |
| Paint, orange / green / ochre | `Mark_Orange`, `_Green`, `_Ochre` | 5,676 | same tile, tinted | 100 / 258 / 71 m² | on it | 3 % |
| Road letters, arrows | `Tomare` 9, `Pref2` 3, `122` 2, `BikeArrow` 28 | 84 | one picture each | 42 | on it | 2 % |
| Kerb blocks | `Kerb_Concrete`, `Kerb_Joint` | 75,200 + about 24,000 | 1024 on 2 m | 180 wide, 600 long, two-step rounded edge | 0.3 m | 5 % |
| L-gutter | `Gutter_Apron` | about 15,900 | concrete tile | 400 wide, R122 and Pref 2 | on it | 4 % |
| Gutter lids | `Gutter_Lid` | 3,900 | `Lids` atlas, 4 casts | both sides of the lanes, 243 m² | on it | 4 % |
| Gratings, pits | `Grate_Steel`, `Pit_Dark` | 40,700 | none | every 12th lid, every catch basin | on it | 1 % |
| Covers (sewer, valve, stop, hydrant, meter) | `Road_Manhole` | 1,404 | `Lids` atlas 1024 | about 50 sewer, 30 small (from their area) | on it | 2 % |
| Pavement slabs, red-grey and red-brown blocks | `Pave_Concrete`, `_RedGrey`, `_RedBrown` | 500 | 1024 on 2 to 2.4 m | 720 / 1,974 / 37 m² | on it | 6 % |
| Plaza setts and dark band | `Ground_Lots`: plaza | 400 | 1024 on 3.6 m = 284 px/m | 2,000 m² | on it | 3 % |
| Border heaps, tufts | `Edges` | 54,970 | kit | 45,304 of it heaps | on it | 2 % |
| Railway ground | `Lot_Dirt` | 20 | gravel 1.5 m | 7,212 m² | 1.5 m | 1 % |
| Tactile paving | **none in the town**; only a flat picture in the stations | - | - | - | - | - |

**The shader today** [M]: base picture (alpha = wear height for paint), normal map, `Town_WearMap` (4096 x 2048 over the town, 125 mm per texel: tone, drift, moss, gloss), `Town_Noise` twice, sky mirror per vertex, lightmap
highlight. No height, no roughness picture, no second layer, no cavity. 178 to 184 instructions, 9 to 10 of 16 samplers: room for 3 to 4 more.
**The filter** (grain on 240 rows, 2 px colour bleed with a 43 px tail) eats detail under about 1.25 : 1 contrast. What survives: **shape, construction, tone at 0.1 to 3 m, gloss against dull**. Spend there.
**Screen need:** 584 px/m straight down at eye height (1080p, FOV 60), 1,870 px/m at 0.5 m. Today 512. Bar 1,024.

## 2. How the real thing is built

**Asphalt.** 50 mm dense mix, largest stone 13 mm [S5]. Young (under 2 years): near black, even, stones hidden under bitumen, slight gloss. 5 years: bitumen worn off the stones, grey, salt-and-pepper only from 1 m.
20 years: pale grey, matrix lost between the stones (3 mm small damage, 4 to 6 medium, 7 and more large [S10]), long hairlines; at junctions the loss is worst because wheels turn on the spot [S10]. 40 years (old lanes): alligator fields of
50 to 200 mm cells in the wheel tracks, patch over patch, moss at the walls. Asphalt gets lighter with age, concrete darker; they meet after 10 to 15 years [S11].
- **Joints:** one paving joint along the middle of the road or lane, open 3 to 10 mm, often sealed; a cross joint where a job ended; a cut line 5 mm wide round every repair [K].
- **Repairs:** a trench 400 to 900 mm wide runs *along* the gutter for 30 to 100 m with short side trenches to every house (water, gas, sewer) [K]. Three to five ages lie side by side. Edges cut straight, corners at right angles or cut off;
  surface 3 to 10 mm sunk (old) or proud (new), a bitumen band 40 to 80 mm wide over the cut, roller edge, coarser or finer stone. Pothole filling: hand-shaped, black, round, 200 to 600 mm [K].
- **Signs of use:** wheel tracks polished and a little darker, oil strip between them, black rubber crescents where cars turn into lots, scratches from lorry legs, spray marks of the utilities (white, blue, yellow arrows and short codes), chewing gum near
  shops, rust runs below steel lids, white lime below AC drains [K].

**Paint.** Hot thermoplastic, 1.5 to 2 mm thick, glass beads on top [K]. Zebra: at least 4 m wide (3 m minimum), stripes 450, gaps 450 to 900, gaps may shift up to 100 mm so that wheels run between the stripes [S1].
Stop line 300 to 450 thick [K] (ours 450), **1 to 5 m before the zebra** [S1]. Diamonds (crossing ahead) at about 30 m and again 10 to 20 m on, only where no signal stands [S1]; their size is not verified (about 5.0 x 1.5 m [K]). Lines 150 wide.
- **止まれ** [S2]: each letter **2,400 long x 800 wide**, straight bars and arcs, strokes **150 (along the road) and 300 (across)**, 1,000 between letters, first letter 1.0 to 3.0 m before the stop line, 9.2 m in all, may be reduced.
- Yellow is Munsell 5.5YR 6.5/12 [S3]. Bicycle feathers 750 wide, every 10 m, every 2 m at junctions, blue [S12].
- Ageing: 1 year: grey tyre veil. 5 years: two wheel paths worn to the stone tops, edges still sharp between them. 10 years: broken into plates 20 to 80 mm along cracks, only fragments in the wheel path; new paint laid 20 to 50 mm beside the old, whose ghost shows [K].

**Kerbs and corners.** Blocks 600 long: A 150/190 x 200, B 180/230 x 250, C 180/240 x 300; low barrier-free kerb 210 x 70; tapered pieces 180 x 230 to 70 x 600 [S6]. Joints 8 to 10 mm mortar. L-gutter 500 wide, 90/155 thick, 600 long [S6].
- **Entrances** [S4]: opening 4.2 or 8.0 m plus one 600 mm tapered block at each side; step left 20 mm (flat type) or 50 mm (semi-flat); **a reflector stud on the kerb at both sides of every entrance**; the pavement ramps down at 8 % at most [S5].
- **Corners:** the kerb runs round a radius of 3 to 6 m (lanes 1 to 3 m or a straight cut) in short blocks; at a zebra it drops to 20 mm over the width of the zebra [K].
- Ageing: upper edge chipped 10 to 40 mm, black tyre scrape 30 to 120 mm high at corners, moss line in the joint, one block in twenty tilted or replaced in white concrete [K].

**Tactile paving** (JIS T 9251) [S7][S8]: 300 x 300, dots 5 x 5, top 12, base 22, pitch 55 to 60, height 5; or 4 bars, 17 top, 27 base, pitch 75, at least 270 long. Yellow, twice as bright as the paving. Laid 600 deep across the walking
direction at every zebra, lines 300 wide along main pavements [S9]. Ageing: dots polished to grey-white tops, one tile cracked or replaced in brighter yellow, dirt in the ring round each dot [K].

**Gutters in lanes.** U-gutter with top lid, type 240 (JIS A 5372) [S13]: outside 330, wall 45, **lid 330 x 600 x 45 with one half-round notch 90 mm wide in the middle of each short end**, so that two lids form one finger hole on the joint.
Type 300: lid 400 x 600 x 60, notch 100. Prefecture lid 390 x 600 x 100 [S6]. The 240 type fits our 360 mm strip. Lids rock, sit 3 to 8 mm uneven, have broken corners; asphalt or mortar smeared against them; silt, leaves and a green edge inside [K].
Grating: bearing bars 30 mm apart, fine type 12.5 to 15 mm on walkways, serrated top, frame of 5 mm angle steel, hinge or bolt [S14].

**Covers.** Sewer lid 600 nominal, cast iron, pattern 6 mm high with 8 to 12 mm lands, sharp but worn round, two key holes, frame ring 20 to 30 mm, collar of fresh asphalt or concrete 100 to 250 mm wide [K]. City design lids are real works and
**must not be copied** [S15]. Tops polished steel-grey, valleys brown-black. Hydrant lid 500 to 600 round or square, yellow ring or box painted around it, worn to 40 % [K]. Water valve 250, stop valve 170, meter box 400 x 250 blue-grey plastic or iron [K].

**Paving.** Interlocking blocks 200 x 100 x 60 or 300 x 300 x 60 slabs, chamfer 3 to 5 mm, joints 2 to 3 mm with sand; edge row laid across; cut pieces of at least a third of a block at posts and lids. After 20 years: dips of 10 to 20 mm at trenches,
patched with asphalt, roots lift the field round a tree, joints with moss, stains of gum and drinks at machines and bus stops [K].

**Coin parks.** Bay 2,500 x 5,000, line 100 to 150 as a double loop (U) or single; bay number 400 to 600 high at the head; asphalt with a fresh cut round every lock unit; cable cut from unit to unit to the pay machine; drain channel or a square pit; oil under
the engine, tyre black at the wheel stops, weeds along the fence, one bay painted out for the machine [K].

**Sources opened:** S1 https://www.pref.shizuoka.jp/police/_res/projects/project_police/_page_/002/005/384/kijyun08.pdf · S2 https://www.pref.gifu.lg.jp/uploaded/attachment/20574.pdf (p. 9) · S3 https://www.police.pref.saitama.lg.jp/documents/32955/kijun3.pdf
· S4 https://www.pref.saitama.lg.jp/documents/30961/dourokouji_explanation.pdf · S5 https://www.city.fujimino.saitama.jp/material/files/group/31/kirisagehyouzyun.pdf · S6 https://www.city.kawaguchi.lg.jp/material/files/group/109/kouzouzu2.pdf
· S7 https://www.city.kobe.lg.jp/documents/13647/06_01_03.pdf · S8 https://www.pref.tottori.lg.jp/secure/1397632/22_yuudoubur.pdf · S9 https://www.mlit.go.jp/notice/noticedata/sgml/069/79000102/79000102.html
· S10 https://www.kensetsu.metro.tokyo.lg.jp/content/000010047.pdf · S11 https://www.eng.auburn.edu/research/centers/ncat/newsroom/2016-fall/pavement-albedo.html · S12 https://www.kkr.mlit.go.jp/osaka/anzen/jitensya/pdf/jitensya3.pdf
· S13 https://www.pref.tottori.lg.jp/secure/1016668/2-02_pu.pdf · S14 https://www.chubu-net.co.jp/kenzai/pdf/23-steelgrating.pdf · S15 https://www.pref.saitama.lg.jp/c1501/manhole/saitama.html

## 3. The strongest examples, and why they are strong

- **Etchū-Daimon Station** (Lorenzo Drago, UE5) [S16] https://gamesartist.co.uk/etchu-daimon-station/: the closest rival, a small Japanese place seen through a camera look. Strong through proportions matched to photographs, decals of stains, cracks
  and *concrete repairs*, height on tactile paving, puddles from vertex colour x noise x height, and gloss tuned separately for the night. Lesson: under a camera filter, gloss and repairs carry the ground, not stone detail.
- **Ankara street** (Nore Pollentier) [S17] https://80.lv/articles/breakdown-creating-a-realistic-3d-environment-of-an-ankara-street: two ground materials blended by height, so that the edge follows the stones; many decals; broken kerbs as shapes.
- **The Yard** [S18] https://80.lv/articles/the-yard-3d-environment-breakdown: three-way blend, damage decals with depth. Every break has a rim and a floor; ours is a dark line.
- **Japanese street, UE5** [S19] https://80.lv/articles/how-to-create-a-japanese-street-view-using-unreal-engine-5-zbrush: painted channel that dirties the line where road meets gutter. The *meeting* of two materials is modelled.
- **Remember Me / Lagarde** [S20] https://www.fxguide.com/?p=43362 and **Gears Tactics** [S21] https://80.lv/articles/how-splash-damage-built-efficient-material-systems-for-gears-tactics: wet = darker by porosity *and* smoother, water fills the lowest height first.
- **Gran Turismo 7** scans its tracks (the page could not be opened, known by title only): real roads win by long-wave change of tone and seams, seen at grazing angles.
- **Common to all:** (1) three scales: stone, 0.1 to 1 m events, 5 to 30 m drift; (2) edges that are built; (3) one reason for every mark; (4) gloss differs more than colour; (5) no visible repeat.

**CC0 scans to build on** (all with real size and height; each needs a row for `CREDITS.md`). Poly Haven: `asphalt_04` 4.04 m (weathered, light, hairlines: old state), `asphalt_02` 3.0 m (long open cracks: lanes), `worn_asphalt` 2.0 m (lost matrix),
`clean_asphalt` 2.1 m (young), `road_damaged` 2.2 m (holes), `aerial_asphalt_01` 30 m (stains and tyre marks at large scale), `concrete_pavement_02` 1.8 m. ambientCG: `Road012` to `Road015` A/B/C (**the same surface clean, cracked, heavily cracked**: ideal for
height blending), `Road008C` (patches), `Asphalt026C` (alligator), `Asphalt010`, `Asphalt012` (crack decals with alpha). A tile hides nothing by itself: judge it after our filter, and bring its mean to the value of today (section 5).

## 4. Today against the bar

Pictures: `Captures/world/unity/Iwatsuki_<Day|Evening|Night>/spawns|views/*_<name>_960x540.png`, state 2026-12-24. **busstop_\*, bike and scooter pictures (12-20) and the day walk (12-09) are older than today's road materials** and were not
used as proof; `st_r122_long` and `st_lane_tomare` exist only in the evening.

| # | Fault | Picture, place | What a sceptic says | Where it comes from |
|---|---|---|---|---|
| 1 | **Asphalt is even noise.** Contrast 0.34 at 2 mm, 0.07 at 32 mm, **0.02 at 128 mm, 0.01 at 256 mm** [M]: the middle scale is missing | `spawn_origin`, `spawn_crossing` day, lower half; `gr_parked_cars` | "Grey felt with film grain. Is that a road or a placeholder?" | `town_road.py` asphalt: three stone sizes, no fines, no events; wear map 125 mm per texel cannot fill it |
| 2 | **Repairs are flat grey rectangles**: patch 110 against road 152 all over [M], no lip, no sealed cut, no stone change, tracks stop at them | `spawn_crossing` (three), `spawn_west` (behind the centre line and the long trench) day | "Somebody pasted paper on the street" | `saw_cut_edges` 517, `build_road` 834: 55 % axis-parallel rectangles, one material, +4 mm layer |
| 3 | **Junction corners are not built**: pavement ends as a full-height block with a square end, no radius, no drop at the zebra, no tactile paving | `st_junction` day, left front; `spawn_west` right | "A wheelchair cannot cross. No Japanese junction looks like this" | `end_cap` in `build_road`, `junction_pads` 1214 |
| 4 | **Gutter lids are not a real product**: lid 280 wide between two walls, two black slots *inside* every lid | `gr_lane_lot` day, `st_lane_tomare` evening | "Four dominoes. Where is the finger hole?" | `lid_run` 621, `Lids` atlas (cells gutter0 to 3) |
| 5 | **Paint wear is camouflage**: even flakes over whole stripes, no wheel paths, no old ghost, no thickness | `st_junction` zebra, `spawn_west` lines | "Noise times white" | paint alpha in `town_road.py`, `_Fade` 0.77, `plan_markings` 1233 |
| 6 | **止まれ is a font stretched to 1.5 x 5.0 m**, strokes of random width, edges chewed; real 3 letters over 9.2 m of bars and arcs | `st_lane_tomare` evening, centre | "Every Japanese player sees this at once" | `road_text_quads` 1373 and its picture |
| 7 | **Stop lines stand 0.77 m from the zebra, one 0.31 m** (Pref 2 at 218, -48) [M]; law 1 to 5 m. No diamonds before the crossing without signal | `st_junction` | "The car would stop on the crossing" | layout of the markings, `plan_markings` |
| 8 | **Cracks are short worms** without branches, rim or relation to joints and wheel tracks; no alligator field, no middle joint anywhere | `spawn_origin` | "Hairs on the lens" | `crack_seal` 759; `Town_Noise` alpha |
| 9 | **Road without gloss structure at night**: next to the player only grain; no path of light from lamp, signal or machine | `spawn_west` night, `st_r122_long` evening (road 19 ± 3) [M] | "The road is a black hole" | gloss only from the 125 mm wear map; paint, tar, polished track and lids nearly equal |
| 10 | **Covers are flat pictures**, letters unreadable, relief airbrushed, hydrant lid = floating yellow tile, valve lids 7 mm above the road without a side | `st_r122_long` evening right; atlas | "Sticker" | `manhole` 674, `small_lid` 740, `Lids` 1024 for all |
| 11 | **Road meets wall in one clean line**; coloured strips (green, ochre) start as if cut with a knife and carry no wear of their own | `spawn_origin` left, `gr_lane_lot` | "Plastic mat" | strips are ribbons with 0 to 8 mm wander (`paint_run` 1171); drift too weak at walls |
| 12 | **Car park is one empty plane**: 1,764 m² in a few quads, thin single lines, no joint, drain, oil, number | `gr_parked_cars` day | "Unfinished level" | `build_lots` 1432 |
| 13 | **Gratings and pits**: flat bars over a pure black hole, no frame, no dirt | `gr_lane_lot` | "Missing texture" | `grating` 543, `pit` 584 |
| 14 | **Plaza**: all joints the same, no settled field, drain = black stripe, dark band reads as a shadow, 284 px/m | `spawn_plaza` day | "Printed floor" | `plaza_floor` 1501, tile 3.6 m |
| 15 | **Posts, kerbs, houses stand on the paving without a cut**: no collar, no cut stone, no mortar | `st_junction` signal post | "Dropped in the editor" | no step for it in any generator |
| 16 | **Lane corners**: no radius, square patch like a doormat, white line ends blunt | `st_lane_corner` day | "Tile set" | lane ribbons meet at mitres; `build_road` patches |
| 17 | Pavement blocks all level, all the same age, no replaced block, no trench across | `st_junction`, Pref 2 | "Wallpaper" | tile `Blocks`, 214 triangles for 1,974 m² |
| 18 | Kerbs clean and evenly dark, no chips, no tyre black, no moss | `st_junction` | "Fresh from the factory" | `kerb_run` 426: good profile, one tile |

**Good, keep:** tier system without z-fighting, kerb profile with real 8 mm joints, dished L-gutter, wear-map story (tracks, oil, braking, dirty edge), albedo levels, the rule that lids and patches avoid each other (`foot_*`).

## 5. Build list, in order of gain

Limits for every step: mean colour per surface within ± 3 % of today (asphalt 0.315 sRGB, young 0.88 of it, concrete 0.602, slabs 0.522, blocks 0.489, plaza 0.443, paint 0.904 [M]), so that the brightness targets hold; bake density and tiers as today;
walkable heights unchanged except step 3. Triangles: the family may grow from 253,000 to **330,000 at most**, with levels of detail added per chunk (LOD1 from 25 m, LOD2 from 60 m; at LOD2 kerb = one box per 6 m, no lids, no joints),
so that a view costs *fewer* than today. Paint, repairs, cracks, letters and covers share **3 materials** instead of 19 [M]: that also saves draw calls.

**1. Asphalt set, from nothing** (in the shader and `town_road.py`; gains in every picture)
- Two full states, 2048 on 2 m = 1,024 px/m: **sound-old** and **lost-matrix with hairlines**; the young state = the first with its own tint, half normal and more gloss. Colour + height in alpha; second map: normal in 2 channels, gloss, cavity.
- Blend by height, not by fade: edge follows the stones over 5 to 15 mm. Mask = wear map + a new middle tile (512 on 8 m: stains 50 to 600 mm, bleeding, scuffs, dust) read at two sizes that do not divide each other.
- Goal: contrast **at least 0.05 at 128 mm and 0.04 at 256 mm**, stone contrast at 2 mm *down* to 0.22 to 0.28. No repeat visible over 30 m from 6 m height.
- Gloss: polished wheel track 0.35 to 0.45, bitumen bleeding and seals 0.5 to 0.6, dry old 0.12 to 0.2, dust at the edge 0.05. Budget: at most 215 instructions, at most 13 samplers.
- **Not** parallax for stones: 2 to 3 mm of height at 1.6 m is under one pixel after the filter.

**2. Repairs, cracks, seams as built decals** (from nothing; one atlas 2048: colour + alpha, normal + height + gloss)
- Trench system: runs of 30 to 100 m along the gutter, 400 to 900 wide, with a side trench to every second house; 3 ages; 12 patch shapes (cut corners, L-shape, patch in patch, hand-filled holes); every edge with cut line 5 mm, sealing band 40 to 80 mm of uneven
  width, lip of 3 to 8 mm (real edge in geometry, 2 rows), stone size different from the road.
- Cracks: middle joint on every road; cross cracks every 8 to 15 m; 8 alligator fields 0.6 to 2.5 m only in wheel tracks on lanes; 10 branching cracks 1 to 4 m; poured seals with bulges.
- Use: 6 tyre crescents (at lot entrances and corners), 4 oil groups, 6 spray marks (own invented codes), gum near machines and stops, rust and lime runs. Wheel tracks and paint **run over** old repairs; young repairs cut the paint.
- 9,000 triangles in all, 2 per simple decal, 60 to 150 for a trench house. Density 512 to 1,024 px/m. At least 25 variants.

**3. Junction kit, from nothing** (geometry; needs the lead, see end)
- Kerb round a radius of 3 m (lanes 1.0 to 1.5 m) in blocks of 300 to 600; drop to 20 mm over the width of each zebra; entrances with tapered blocks, 50 mm step, reflector studs; end pieces where a pavement stops (sloped nose 600 long). Pavement ramp 8 % at most.
- **Tactile paving**: 600 deep at all 8 zebras, 300 line along Pref 2 on one side (about 270 m). Dot = 5 mm high in the normal map, 512 per 300 mm tile (2 tiles, 1,700 px/m); real dots (24 triangles each) only for the two rows at the four zebras that are
  nearest to the spawns (LOD0 up to 4 m). 4 states: new, worn, cracked, replaced.
- Kerb blocks: keep the profile (bevel 10 to 20), add 5 damaged variants (chip 10 to 40 mm), 1 in 20 tilted by 1 to 2 degrees or replaced, vertex colour for tyre black and moss. 28 to 40 triangles per block, damaged 80; LOD1 12; LOD2 merged.

**4. Gutter strip, from nothing**
- Lid 330 x 600 x 45, edge radius 5, half-round notch 90 x 45 at both short ends, seen as a hole with 45 mm thick walls: 60 to 80 triangles, LOD1 12, LOD2 strip. 6 casts plus cracked, corner lost, one missing with a board over it, one white new one.
  Height differs by ± 3 to 6 mm, turned by up to 0.5 degrees, joints 3 to 12 mm. Bed of mortar or asphalt against the house side, 20 to 60 mm uneven.
- Grating: angle frame 5 mm, serrated bars 5 x 25 at 30, second type 12.5; LOD1 = picture with alpha. Pit floor: silt, leaves, a can, a little standing water with sky mirror instead of `Pit_Dark`. 300 triangles, LOD1 40.
- L-gutter: keep; add silt in the dish, dark water line, weeds in every tenth joint, tyre black, cracked units.

**5. Paint and letters** (letters from nothing)
- 止まれ as shapes after the standard: 800 x 2,400 per letter, strokes 150 / 300, arcs with 12 or more segments, 300 to 600 triangles per word; on short lanes reduced in equal ratio to 6 m in all, never squeezed. Same way: 122, the 県道 text, arrows, bay numbers.
- Wear by place: wheel paths 0.4 to 0.5 m wide take 40 to 70 %, stone tops first (height of the asphalt decides), crescents where cars turn; between the paths 5 to 15 %. A ghost of the old layer 20 to 50 mm beside it on 4 of 8 zebras. Edge normal for 2 mm thickness, bead gloss 0.4 to 0.5.
- Stop lines to 2 m before the zebra. Two diamonds before each approach without a signal. Coloured strips: own wear, own edge with drips, dirt from the wall over it.

**6. Covers, from nothing** (relief modelled, baked to an atlas 2048 x 1024 = 1,000 px/m)
- 3 sewer and rain lids (own patterns: waves, hexagons, stripes; words おすい, うすい, 電気, ガス, no city sign), hydrant, valve, stop, meter box, concrete lid with two handles. Frame, 6 mm step and collar are geometry: 200 triangles, LOD1 60, LOD2 2.
- Polished tops 0.55 to 0.65 gloss and light grey, valleys dark and dull. Collar in 3 kinds: round concrete, square asphalt, none. 1 in 6 sunk by 10 to 15 mm with a dark ring. Yellow hydrant box as worn paint on the road.

**7. Where light falls** (gloss story for evening and night; no weather)
- Local damp places that need no rain: water sprinkled before 5 shops and doors in the evening (打ち水), drip line under 8 AC units and 3 machines, damp gutter dish at 6 places. Darkening 0.6 to 0.7, gloss 0.75 to 0.85, water in the lowest stones first (height from step 1), 0.5 to 4 m² each.
- Goal: at night at least one readable path of light on the ground in every street view, with mean brightness still 12.5 ± 0.5.

**8. Paving and plaza** (improve): plaza tile 2048 on 3.6 m (570 px/m) with 3 stone tones; band with own stone and 5 mm joint; slot drain as geometry (12 to 20 mm slot, steel edge, pit every 12 m); fields that sank 5 to 15 mm (mesh grid 0.6 m); 1 in 60 stones replaced; asphalt
strip across blocks on Pref 2; cut stones or mortar collar at every post and lid (4 sizes, 40 triangles); block edge row laid across. Total + 12,000 triangles.

**9. Lots and coin parks** (improve): lots as a 2 m grid with 20 to 40 mm slope to a drain; 2 drain types; paving joint every 4 to 5 m; bay lines 120 as double loop with worn ends; numbers; oil and rubber per bay (with step 2); cable cut to the pay machine; gravel and weeds along the fence.
Wheel stop and lock plate come from `yard`. + 6,000 triangles.

**Textures:** full version about + 35 MB net (asphalt 22, repairs 11, covers + paint + tactile 9, less what they replace) of the + 60 MB of thread C. Small version + 22 MB: second asphalt state at 1024, repair atlas 2048 x 1024.
**Leave out:** road crown (70 mm would touch traffic, rides, steps), displacement by tessellation, a wet town, vignettes or haze, real city lids, real utility names.

## 6. Sceptic's checklist

"Yes" is needed for every line. D / E / N = day, evening, night.
At 0.5 m (look down): 1. Are single stones, matrix and holes different things (D)? 2. Does the patch edge show a cut, a sealing band and a step (D)? 3. Is the letter on a cover readable and the relief lit from the right side (D, E)? 4. Has the lid's finger hole a thickness and a floor?
5. Do dots of the tactile paving have a dirty ring and a polished top? 6. Does paint sit *on* the stones and break at their tops?
At 1.5 m: 7. Could two square metres next to each other be told apart in a grey picture (D)? 8. Are at least two ages of repair in sight in every lane? 9. Do cracks branch and follow a joint, a track or a trench? 10. Is a grating a frame with bars over a dirty pit, not a black hole?
11. Does the kerb show a chip, a scrape or moss within 5 m? 12. Does each post stand in a collar or cut stones?
At 5 m: 13. Does every zebra have a dropped kerb and yellow paving on both sides? 14. Does the kerb go round the corner in a radius? 15. Are two wheel paths visible in the zebra? 16. Would a Japanese driver accept the 止まれ (shape, size, place)? 17. Is the stop line 1 m or more from the zebra?
18. Does a trench run lead somewhere (house, cover, gutter)? 19. Is the edge between road and wall dirty, broken, grown? 20. Has every lot a drain, numbers, oil?
At 25 m: 21. Is no tile repeat visible along R122 (D)? 22. Are wheel tracks and seams visible as long lines? 23. Does the asphalt change tone over 5 to 30 m without stripes or blobs? 24. Is a path of light on the road under lamp, signal and machine (E, N)? 25. Are paint, tar, lids and dry road four different glosses at night?
26. Is there no flicker, no moiré, no popping while walking (gratings, lids, tactile dots)? 27. Beside a photograph of a Saitama lane through the same filter: does a stranger need more than 5 seconds?

**Measured limits:** asphalt contrast at 128 mm ≥ 0.05, at 256 mm ≥ 0.04; mean colour ± 3 %; walk means evening 23.5 ± 0.5, night 12.5 ± 0.5; ≥ 1,000 px/m on asphalt, covers, letters; stop line gap 1.0 to 5.0 m everywhere; letters ± 3 % of the standard's ratio; dropped kerb 20 ± 5 mm; no
step over 20 mm that was not there before (walk, bike, scooter); no two coplanar layers (tiers 4 / 8 mm); family ≤ 330,000 triangles, fewer per evening view than today; materials of the markings ≤ 6; draw calls not above main; textures ≤ + 35 MB; shader ≤ 215 instructions, ≤ 13 samplers.

**Pictures needed before round 1** (none exist in today's state): day `st_r122_long`, `st_lane_tomare`, `busstop_*`, day walk; bike and scooter seats; new look-down views at 0.5 and 1.5 m on R122, a lane, a zebra, a cover, a lid run, the plaza and a coin park, each in day, evening and night.

**For the lead to decide:** (a) step 3 changes colliders and pavement heights at 9 junctions and all entrances: walk, bike, scooter and traffic checks must run again; (b) moving stop lines moves the stopping points of the traffic; (c) damp places without rain (step 7): yes or no;
(d) `IwTown.shader` and the wear map are shared with walls and buildings: one owner; (e) texture share: 35 or 22 MB; (f) who owns wheel stop, lock plate (`yard` has them) and the crossing ramp (`train` has the deck).
