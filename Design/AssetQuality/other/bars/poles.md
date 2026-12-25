# Bar: `poles` (power poles, wires, street lamps, small lamp fittings)

Written 2026-12-25, before anything is built. Marks: **[V]** read in the source named, **[P]** seen in the reference photos P1-P3, **[K]** trade knowledge without a source read here (builder: check against photos),
**[M]** measured or calculated here. Picture paths are short: `Day/`, `Eve/`, `Night/` = `Captures/world/unity/Iwatsuki_{Day,Evening,Night}/`; boxes are pixels (x0,y0)-(x1,y1) of the 960x540 picture.
Not reached: the shared web-fetch budget ran out many times. No data sheet was read for transformer, cut-out, line-post / strain insulator, arrester, drop wire, cable closure, LED lamp heads: their sizes are [K].

## 1. What exists

| Asset | File / generator | Triangles [M] | Materials | Pictures | Placed | Nearest to the player | Screen time (guess) |
|---|---|---|---|---|---|---|---|
| Shafts, guard sleeves, sheets, wrap adverts | `Streets_Poles` (`build_poles`, `PO.shaft`) | 9,900 of 110,552 | 3 | concrete 1024 (2 m tile, shared), stripes 1024, `PoleThings` 1024 | 53 poles, 12.0-14.0 m; 32 sleeves | 10 stand 1.65 m from the walk line; one can touch all of them | 80 % of outdoor time |
| Arms, insulators, racks, straps, step bolts, 12 transformer poles, switches, pipes, leads, stay wires (12) | `Streets_Poles_detail` (`build_poles`, `streets_poles.py`) | 100,600 | 7-9 per cell | none (plain colours) except plates and adverts | arms: 11 x 1, 32 x 2, 10 x 3 | 2 m (bolts, pipes); arms 8-13 m up | 80 % |
| Wires, telephone bundles, joint sleeves, service drops, wall hooks | `Streets_Wires` (`build_wires`, `PO.bundle`) | 48,836 | 2-3 per cell | none | 58 pole-to-pole spans (10-43 m, mean 29 m), 115 drops | 2-3 m over the eye | 80 %, most of it sky |
| Road lamps on pole arms (22), security lamps (5), scooter port posts (3), three-lantern posts (14) | `Streets_Lamps` (`build_lamps`) | 37,296; one lantern post about 1,790 | 2-6 per cell | none | 44 | lantern foot: touch; heads 3-7 m up | 50 % |
| Small fittings: wall box 6, canopy 10, plaza post 5, votive lantern 2, wall arm 3, eave bulb 2, soffit row, board arm, relay mast, ground spot | `Light_Fittings` (`light_build.py`) | 6,572; a wall box has **34** | 2-6 per object, 79 in all | paper 256x160 | 26 objects | 1.5-3 m | 15 % |

- Family total: **203,256 triangles, 412 material slots** (191 + 87 + 55 + 79), so up to 412 draw calls. No LOD at all: a 60 m cell is drawn in full detail at 200 m. `FarRules` (`IwWorldBuilder.Far.cs`) has no row for poles.
- Own pictures: 1024 plates + 1024 things + 1024 stripes, colour only. Not one normal map or smoothness map above the shaft's concrete.
- Per pole [M]: 1,048-2,529 triangles without a transformer (mean 1,745), 2,930-3,774 with one (mean 3,249).
- Topology [M]: 28 through poles, 3 corner poles, **20 end poles**, 2 without a line; 31 poles carry a crossing span. The layout keeps places, heights, routes and lamp positions: all of this work is generator work.
- Anti-aliasing: the project has **2x MSAA** (`QualitySettings`, camera allows it). The capture tools draw into a target without it, and quality level Low switches it off (`MenuSettingsApplier`). Wires must be right **without** MSAA.

## 2. How the real thing is built

Reference photos (free stock, look only): **P1** two transformers from below https://www.pakutaso.com/en/20210139014post-32920.html ; **P2** pole against the evening sky https://www.pakutaso.com/en/20200437093post-23866.html ;
**P3** straight up an old shaft https://www.pakutaso.com/en/20110917268post-669.html . TEPCO part specifications ("T:"): index https://www.tepco.co.jp/about/procurement/invited/supplier/dst_equip-j.html

| Part | Construction and size (mm) |
|---|---|
| Shaft | Spun concrete, top 190, taper 1/75, 12-15 m long, 1/6 in the ground; 330-357 at the ground [V, `Tools/world/upgrade/RESEARCH.md` 2.8]. Two mould seams opposite each other (2-3 wide, slight step), closed cap, sunk maker's stamp at 1.5-2.5 m, bolt sockets every 450 [K] |
| Straps | Two half bands with **ears and bolts** (M12-M16), 40-50 wide, 3-4 thick; light ones: perforated strap 25 x 1.2 with a tensioning tube [V, https://www.inaba.co.jp/jappy/assets/pdf/JAPPY2025_26_9.pdf]. P1 and P3 show **one about every 0.3-0.5 m** near the equipment, none of them level or evenly spaced |
| Cross arm | **Hollow square steel tube**, lengths **1.8 / 1.5 / 1.2 / 0.9 m**, end plate against sparrows (防雀板), reinforcing plate at the holes, zinc at least 350 g/m2 (dull, spangled grey) [V, T: 軽腕金 6D-033]. End-type arm: square tube with 2.3 wall, M16 and M12 x 100 bolts, 1,250 or 1,050 long [V, T: 6D-038]; outer size 75 x 75 [K]. Held by one U-bolt or band and **one** flat brace, often double arms at end poles [P1, P2] |
| Line insulators | White or brown glaze on a zinc-coated pin set in cement [V, T: 6C-001]. Through pole: pin / line-post, 100-130 wide, 150-250 high [K]. End, corner and branch pole: **strain insulators lying in the line** (barrel 90-120 x 150-250, dark skirts, light band), clamp with a black cover, a **jumper loop** 200-400 deep past the pole [P1, P3] |
| High-voltage wire | Aluminium 240 mm2: conductor 20, **26 x 28 outside, black, two spiral ribs 1.0 x 1.5 with a pitch of 6 m** [V, T: HAl-OC 6A-033]. Smaller lines 14-18 [K] |
| Low voltage, drops | 3-4 wires on spools in a vertical rack; every tap is a black clip box 60-90 long [P1, P3]. To the house: **one twisted cable** of 2-3 cores, 10-20 in all, gripped, with a drip loop; beside it one flat telephone / fibre drop of 3-6 [K] |
| Transformer | Drum 400-600 wide, 650-1,000 high, 10-100 kVA [K]. P1: the bottom is an **open ring foot with a cross beam**, hollow, not a disc; rolled seams, lid clamp ring with bolts, one capped high-voltage bushing on the flank of the lid, 3 low-voltage ends with **thick grey-brown leads in 300-500 loops**; hung on a flat hanger with one slanted strut. P2: older ones have cooling ribs all round. Two on one pole hang at different heights and angles |
| Cut-out, switch, arrester | Porcelain barrel 80-110 x 300-400 or box 110 x 170 x 300 with a hinged door; line switch box 500-700 with 6 bushings and 2 pull cords; arrester 90 x 250 with skirts, earth lead down the shaft in a moulding [K] |
| Telephone level | Attachment 6.4 and 6.7 m, others up to 6.1 m [V, RESEARCH 2.8]. Each cable is tied to a steel strand by a **spiral that is seen as a wave** [P2, lower right]; joint sleeve 120-180 x 500-800, terminal box 300 x 200 x 120, booster, tails, **slack coils of 600-900**, small tags |
| Step bolts | Zinc-coated, anti-slip shank, marked head [V, T: 6E-004]; about 16 x 200 with **hex head**, on two sides, from 1.8 m up [K; P1, P3 show the heads] |
| Stay wire | Strand 9-12 with a white **ball insulator** (biggest figures of the drawing 100 and 90) [V, T: 6C-14]; guard of yellow polyethylene over black, **Munsell 2.5Y 8/12**, upper and lower pipe with a joint, top end cut to a V, bottom end cut slanting [V, T: 6D-15], about 2 m long (test points to 1,900) |
| Adverts | Saitama rule (Tokorozawa): **wrap advert between 1.2 and 3.2 m**; hanging advert at most 1.2 x 0.6 m, lower edge at least 4.5 m over the road, 3 m over a pavement [V, https://www.city.tokorozawa.saitama.jp/kurashi/jutaku/keikan/okugaikoukokubutu/okugaikoukoku_200904kijun.files/dentyuu2016.pdf] |
| Tiger sleeve | Marks the pole day and night, the yellow part reflects [V, https://kuruma-news.jp/post/480052]. Ribbed PE or steel sheet, overlapping seam at the back, 2-3 steel straps, dents and paint of cars at 0.4-0.8 m [K] |
| Plates | Bent to the pole's curve, enamel or film on aluminium, two straps [K] |
| Lamps | Road lamp 600-700 x 250-300 x 90, glass over rows of LED lenses, 60.5 arm; security lamp 300-400 x 110-130 x 70 with photo cell; lantern post: cast aluminium base with a door for the fuses and 4 anchor bolts under caps, roof casting, 4-6 acrylic panes with a lamp one can see behind them, 5 m [K] |

**Variants of a small town:** through pole; end pole (double arms, strain insulators, stay wire); corner / branch pole; one transformer; two or three; switch pole; telephone-heavy pole (coils, boxes, fan of drops); lamp pole.
Every one of ours can be chosen from the layout's own topology and flags, nothing has to be invented by hash alone.

**Ageing** [K, colours checked on P1-P3]
- *5 years:* pale even grey, sharp stamp, bright zinc, black wires with a sheen, clean porcelain.
- *20 years:* darker top metre, brown-grey run under every strap (40-300 long), zinc dull with white bloom, dust on top faces of arms, bird droppings below them, advert colours bleached on the sun side (red first), paper remains, wire black turned grey.
- *40 years:* sand laid bare (P3: the shaft is speckled, not smooth), hair cracks along the length, green-black film on the north side to 1.5 m, damp dark foot of 0.1-0.3 m, red rust at bolts, cut edges and the lower lip of the transformer, one
  strap that slipped, cables without a use tied back, lichen dots. Scraped paint of cars at 0.4-0.8 m, tape, staples and glue squares at 1.2-1.7 m, hand grease on the hatch of the lantern post.

## 3. The strongest examples, and why

1. **Wires: "Wire Antialiasing", Emil Persson, GPU Pro 5 (2014), pp. 211-218** (https://www.gameenginegems.com/gemsdb/article.php?id=1223 ; summary https://geeks3d.com/?p=8334). The wire's radius never falls under one pixel; what is
   gained in width is taken from the alpha. A wire is a calm grey line at every distance. Limit for us: section 4, fault 1.
2. **Japanese Utility Pole Set, Fab** (https://www.fab.com/listings/212ee993-a021-49b6-a240-15509dcb535c): pole 1,080 triangles, extras 4,370, equipment 24,741-70,557; 4096 pictures; **no LODs, wires ready-made pieces**. Strong: the equipment knot.
3. **Japanese Utility Poles Modular Pack, TurboSquid** (https://www.turbosquid.com/3d-models/japanese-utility-poles-modular-pack-2328918): 6 poles from 30 parts, 47,507-137,546 triangles, 4 maps of 4096. Strong: every bolt is there; normal, roughness and occlusion
   in one set. Our way past both: the same outline and close view at a tenth of the triangles, wires that never break up, a different pole for every place, ageing that follows water and hands. They sell a kit; we show a street.
4. **Forza Horizon 6** (Japan, 2026): newest big-budget Japanese roadside (artists via https://80.lv/articles/take-a-closer-look-at-the-world-of-forza-horizon-6). The articles read say nothing about its poles; sceptics should compare screenshots, not my word.

What makes such poles strong: (a) an outline with a **thick knot** between 5 and 9 m and thin, calm lines around it; (b) nothing regular: straps, loops, angles; (c) dull zinc, wet-looking porcelain, soft rubber and rough
concrete side by side; (d) at the foot, traces of people.

## 4. Today against the bar (worst first)

1. **Wires are rows of dots.** `Day/spawns/spawn_west` (440,110)-(560,165); `Day/views/day_sun` (650,200)-(960,370); `Eve/views/st_r122_long` (545,65)-(620,135). Darkness along four wires varies by **0.36-0.59** of its mean [M]. Two causes.
   (a) Three-sided opaque tubes thinner than a pixel. (b) The game's filter reads every second pixel to the left (bleed 2 px), so any detail narrower than 2 px sideways turns into a comb of 2 px period.
   The filter stays, so the **wire** has to be drawn for it. Simulated through the filter's row average and its 22 taps, true width 0.87 px (= today's 18.5 mm wire at 20 m, 1080 rows); ripple after the filter, 0 = calm line:

   | Angle of the wire on screen | today, no MSAA | 2x MSAA | Persson (1 px) + 2x | exact coverage, 1 px | **soft edge matched to the filter** |
   |---|---|---|---|---|---|
   | 17 degrees | 0.31 | 0.12 | 0.10 | 0.04 | **0.03** |
   | 45 degrees | 0.26 | 0.26 | 0.17 | 0.11 | **0.07** |
   | 72 degrees | 0.84 | 0.87 | 0.80 | 0.62 | **0.08** |
   | 88 degrees | 1.00 | 0.75 | 0.71 | 0.70 | **0.08** |

   From: `build_wires`, `m.tube(pts, 0.0115 / 0.0145, 3, "IW_Wire")`; leads and jumpers in `streets_poles.py` the same.
2. **Physically impossible line ends.** `Day/views/li_axis` (525,95)-(580,150). Wires pull sideways on upright pin insulators on 20 end poles, 3 corner poles and 31 crossing poles. No strain insulator or jumper loop exists in the town. From: `pole_slot("hv")`.
3. **Thin, regular outline.** `Day/views/st_junction` (555,85)-(592,150), `Eve/views/st_r122_long` (613,15)-(650,265): a stick with two or three equal bars, like a comb. P2 has a dark knot of about 1 x 3 m. 12 poles have a transformer, 6 a switch, 35 neither. From: `dress`, `ARM_OFFS`, `ARM_STEP` equal for all.
4. **Wrong cross arm.** An open L of two 6 mm plates, 1.9 m long, no holes, bolts or end plates. Real: hollow square tube of 1.8 / 1.5 m. Against the sky the L is a hair line from the side and a slab from below. From: `build_poles`, "crossarms".
5. **Everything above the eye has one flat colour.** Steel, zinc, porcelain, tank, rubber: 5 plain materials, no rust, run, dust or dropping anywhere. From: `streets.json` (`albedo: null`).
6. **53 times the same concrete.** `Day/walk/walk_020` (675,0)-(725,165): smooth pale tube, no seam, stamp, run, crack or green foot; 2 m tile. From: `shaft`, `IW_Pole_Concrete`.
7. **Straps are bare rings.** No ear, bolt or end of strap; same height on every pole. From: `band`, all `md.lathe(...)` straps.
8. **Transformer is a closed tin.** `Day/views/li_axis` (548,125)-(570,150): from below, where one always looks, a smooth black disc. No open foot, beam, seam, clamp ring; leads three-sided and black. From: `transformer`.
9. **Tiger sleeve is a painted cylinder.** `Day/walk/walk_026` (800,118)-(935,540): perfect stripes, no seam, strap, dent, scrape or dirt; it takes a tenth of the picture. From: `IW_Stripe_YB` lathe in `build_poles`.
10. **Plates are flat boards on a round pole.** `Day/walk/walk_026` (808,130)-(833,243): the middle stands 12 mm off the concrete, the edges 21-27 mm [M]. From: `md.panel(... pw 0.11 / 0.14)`.
11. **Bends made of sticks.** `Day/views/day_sun` (398,285)-(500,335): the bow of the map lamp has 8 visible corners. The shaft itself has 14 sides: corners 4.5 mm proud, 2.8 px at 1.5 m [M]. From: `board_arm` (8 points), `SHAFT = 14`.
12. **Lanterns are white paper.** `Eve/views/li_lantern` (313,0)-(412,40): every pane one flat burnt colour, no lamp, frame shadow or glass edge; the foot (362,305)-(383,338) is a bottle shape without door or bolts; 14 identical posts. From: `lantern`, `build_lamps`.
13. **Telephone cables are smooth tubes.** `Eve/views/st_pref2_long` (100,60)-(240,135): no spiral, tag or coil at the joint, sleeves are capsules always 1.7-2.1 m from the pole. From: `PO.bundle`, `build_wires`.
14. **Service drops as two loose wires** 15 cm apart, 115 times, straight into a spool on the wall. Real: one twisted cable with grip and drip loop plus a thin telephone drop. From: `build_wires` (else branch), `drop_hooks`.
15. **Wrap adverts hang too high**: 2.80-4.15 m; the rule says at most 3.2 m, and at eye height they would be read. 250 px per metre. From: `shaft`, `bands`.
16. **Lamp heads have a blank white pane.** `Day/views/li_axis` (430,72)-(480,104): 0.44 x 0.17 m of one colour, no LED rows, no glass. From: `arm_lamp_head`, `security_lamp`.
17. **Wall lamps are three boxes.** 34 triangles, knife edges, hung at 2.5-3 m beside doors. From: `wall_box`; also `soffit_row`, `port_lamp`, `relay_mast`.
18. **The pole is stuck into the ground.** `Day/walk/walk_020` (665,420)-(715,432): no joint, damp line, weeds or patch in the asphalt. From: `shaft` (ends at -0.1).
19. **Step bolts without heads, stay wires without ball insulator**, guard one plain yellow pipe with closed ends. From: `build_poles` (three-sided tubes, `m.cyl`).
20. **No LOD, 412 draw calls**: rods of 0.2 px shimmer at 100 m and cost as much as in front of the eye.

## 5. Build list (in order of gain)

Sizes on screen, 1080 rows, FOV 60: one pixel = 0.53 mm at 0.5 m, 1.6 mm at 1.5 m, 5.3 mm at 5 m, 27 mm at 25 m, 64 mm at 60 m. Bevels: 1.5-3 mm below 3.5 m, 4-6 mm above, always weighted normals.

1. **Wire ribbons and shader `Iwatsuki/Wire` (new; from nothing).** One strip, 2 triangles per piece: position = centre line, normal slot = direction of the wire, UV = (side, radius), vertex colour = tint and dust. The vertex shader turns it to the camera; the pixel shader
   gives coverage and the round shading of a cylinder. Edge profile: a tent with a half base of `max(|cos a|, 2 |sin a|)` px (a = angle on screen) folded with the true width; the energy is kept, so a wire of half a pixel is half as dark (lift of at
   most x1.2 for legibility). Blended, no depth write, after the sky; works without MSAA. Probe light as now. Shadow pass at **true** width, only for radius of 13 mm or more. Colour 0.03-0.07, never 0. All rods thinner than 25 mm use it from LOD1 on: leads, jumpers,
   drops, stay wires, step bolts, braces. Pieces: 1 per 2.5 m of span, 8-18; loops one per 15 degrees. **Target: all wires and leads under 25,000 triangles (today about 52,000)**. Offer it to `train` for the overhead line.
2. **Rebuild the pole head from nothing as a kit** chosen by topology: through, end, corner, branch, 1 / 2 transformers, switch, telephone-heavy: **8 heads, at least 3 dressings each**, jitter of straps (height ±60 mm, roll ±2 degrees), arm lengths 1.8 / 1.5 / 0.9, one-sided arms where a wall is near.
   Parts: square-tube arm 75 with end plate, 6 bolts, band with ears; line-post and strain insulator (12 / 8 / 6 sides), clamp cover, jumper loop, tap boxes, cut-out, arrester, switch, rack.
   Knot rule: between 5 m and the lowest arm the outline covers 2.5 times the bare shaft on equipment poles, 1.6 times on the others. Wires must still meet `pole_slot`; strain insulators sit inside the first 0.5 m of the span.
3. **Transformer** (two sizes, plain and ribbed): open ring foot with cross beam, seams, clamp ring with 8 bolts, lugs, hanger and strut, capped bushing, thick grey-brown lead loops, kVA plate curved. 24 / 14 / 8 sides; **2,600 / 700 / 150**.
4. **Shaft and foot (rebuild).** 32 sides to 4.5 m, 16 above (LOD1 16 / 10, LOD2 8); seams, stamp, sockets as normal map; joint, damp ring and a rim of dirt at the ground (weeds: ask `road` / plants). Concrete detail tile 1 m at 1024, plus **4 ageing masks**
   of the whole unrolled pole, 512 x 2048, turned and mirrored by pole: no two neighbours alike. Straps have ears and a bolt up to 7 m.
5. **One picture set for all metal, porcelain, rubber and plastic (`Poles_Kit`)**: colour 2048, normal 1024, mask 1024 (metal, occlusion, smoothness), baked from high-poly parts. 512 px per metre below 3.5 m, 256 above. Smoothness: zinc 0.35-0.5, porcelain 0.8-0.85, rubber 0.25, tank paint 0.4,
   rust 0.1. So **2 opaque materials per pole** (shaft lightmapped, kit).
6. **Things at eye height**: tiger sleeve as a real sheet (2.5 mm lip, seam at the back, 3 straps, 3 states: new, scraped, dented); plates curved; wrap adverts moved to 1.95-3.15 m; sheet against posters with studs; paper, tape and glue; riser pipe with saddles and mouth. New print atlas
   2048 with smoothness in the alpha, **700 px per metre** below 3.2 m, 350 for hanging adverts. Sun side bleached. Invented names only, texts as they are.
7. **Telephone level**: bundle with lashing wave (normal and tint in the ribbon, real small strips under 12 m), strand, joint sleeve (3 kinds), terminal box with 4-8 tails, coils of 600-900 on 1 pole in 4, tags. **Drops**: one twisted cable (tint pattern, pitch 100-150 mm) with grip and drip loop, one thin telephone drop.
8. **Lantern posts (rebuild).** Cast base with door, 4 capped bolts, fluted shaft of 24 sides, collars, three scroll arms with cast knuckles, lantern with 6 panes of 3 mm, frame, roof with drip lip, **a lamp one can see** (bright core, falloff to 35 % at the pane's edges, dead flies and dust below).
   3 states: straight, one lamp dimmer and dirtier, one post leaning 0.7 degrees with scraped base. **5,000 / 1,600 / 400**, 1 opaque material + 1 lamp picture.
9. **Road and security lamps, port posts.** Housing with split line, latch, fins, drip edge; glass pane; LED lens picture 256 x 128 as emission, plus dust and insects; arm 60.5 of 12 sides with a smooth bow (16 pieces), cable entry. Road lamp **1,400 / 450 / 120**, security lamp **900 / 300 / 80**, port post 800 / 250 / 80.
10. **Small fittings.** Wall box (rebuild): base, gasket, ribbed opal cover, cage or visor, 2 screws, cable: 500-700; enamel shade: rolled rim, chip marks, socket, 28 sides, bows of 16 pieces: 700; canopy lamp 24 sides: 260; plaza post 900; votive lantern: wood joints, paper sagging, 1,100;
    soffit row, relay mast: bevels, vents, bolts. LOD1 at a third, from 15 m. All on `Poles_Kit` + one lamp picture.
11. **LODs and objects.** One object per pole with a LOD group (106 draws); lamp housings on poles join its kit mesh; leads join the wire cells (19 draws); lenses one mesh per cell and kind, names kept; lantern posts 14 + lenses; fittings 2 each. LOD group: LOD0 to 22 m, LOD1 to 60 m, LOD2 beyond, no end (one sees 300 m down the axis). Only parts under 0.75 px may go at a change.

| Budget | Today | Target |
|---|---|---|
| Pole without transformer, LOD0 / 1 / 2 (without leads) | 1,745 with leads, no LOD | **6,000 / 1,900 / 450** |
| Transformer or switch pole (without leads) | 3,249 with leads, no LOD | **11,000 / 3,200 / 750** |
| Triangles of the family in one evening view | not measured (whole cells) | at most 90,000; mean not above today |
| Draw calls of the family, whole town | 412 slots | **at most 230** |
| Pictures | about 2 MB, colour only | at most +10 MB: kit 5, prints 2.8, concrete and masks 4, lamps 0.3, minus what they replace |

Geometry: outline, straps with ears, bolts under 7 m, loops, plates' curve, lens rim. Picture: threads, stamp, seams, sockets, cracks, runs, lashing, LED rows, stripes.
**From nothing:** wires, arms and insulators, transformer, shaft, lantern post, wall box, lamp heads. **Keep:** routing (`route_plan`, `drop_hooks`), `pole_slot`, `guy_plan`, lamp positions, advert texts, names `IW_Lamp_LED_Cool`, `IW_Lamp_Lantern_Warm`, `Streets_*`.

**For the lead to decide:** (a) a new shader for wires that calms the filter's comb on them (the filter itself is untouched; recommended); (b) one LOD object per pole instead of 60 m cells: new light bake, changes in `IwWorldBuilder` (`LightmapScale`, `ProbeLitChunks`, `Far`), `IwLightmapUv`;
(c) +10 MB of the 60 MB of thread C; (d) capture tools with 2x MSAA as in the player, or keep the harder case; (e) low telephone poles of 7-8 m between the power poles would do much for the outline, but need the layout: not in this round.

## 6. Sceptic's checklist

At 0.5 m
1. Is the shaft round (no corner in the outline), with seam, stamp, sand grain and a run under a strap?
2. Do plates and adverts follow the curve, with an edge, screws or straps, and is all Japanese text sharp?
3. Does the tiger sleeve have thickness, a seam, straps, scrapes at bumper height? Is any stripe pattern stretched or cut?
4. Is there a joint, damp line or dirt where pole and lantern post meet the ground?
5. Can one see zinc, rust, porcelain, rubber, concrete apart with the colours taken away (smoothness only)?

At 1.5 m
6. Do two neighbouring poles differ in stains, plates, papers, straps?
7. Does the lantern post have a door, bolts, casting edges, a scraped base? Are the 14 posts not all the same?
8. Has every strap an ear and a bolt, every pipe saddles and a mouth?
9. Is there paper, tape, glue where hands reach, and none where they do not?
10. Wall lamps and shades: rounded edges, cover thicker than nothing, a source behind the glass, a cable?

At 5 m (also straight up at 45-60 degrees)
11. Transformer from below: open foot with beam, not a disc? Leads thick, looped, touching what they feed?
12. Does no wire end in the air, inside a body or beside an insulator?
13. End, corner and branch poles: strain insulators and jumper loops? Stay wire with ball insulator and two-piece yellow guard?
14. Arms: hollow square tubes with end plates, brace, bolts?
15. Are all bows smooth (no corner sharper than 6 degrees)? Are LED rows and glass seen in the lamp heads?
16. Do drops arrive as a twisted cable with a loop, never on a window?

At 25 m and against the sky (10-60 m)
17. Is there a knot between 5 and 9 m, thin lines around it, and at least 4 clearly different pole heads in one street view?
18. Is every wire an unbroken line, thinner with distance, never dotted, never thicker than a near one?
19. Walking slowly: do wires, bolts and braces stay calm? Is there no visible jump at a LOD change?
20. Evening: are poles and wires dark but not pure black, with a faint light edge on the side of the sunset?
21. Do wires stay in front of the sky and behind houses and leaves, without a halo?
22. Night: does each lamp show its source shape, with no flat white rectangle and no light without a fitting?
23. Does the picture at 60 m keep the outline of the picture at 20 m?

Measured limits
24. Darkness along a free wire over at least 100 px, day, filtered, sky even: standard deviation / mean **at most 0.15** (today 0.36-0.59), in the capture without MSAA.
25. Ripple of period 2 px through the filter **at most 0.10** at every angle, true widths 0.4-2 px (simulation as in fault 1).
26. Eight camera steps of 1/8 px: the summed darkness of a wire changes by at most 5 %.
27. Corner of any outline below 3.5 m stands out by at most 1 mm; pixel density at least 512 per metre there, 700 for print.
28. Draw calls at most 230, wires and leads under 25,000 triangles, LOD numbers of section 5 within 10 %.
29. No body goes through another by more than 2 mm except bolts and pins; no edge below 3.5 m without a bevel.
30. Lamp positions, `pole_slot` points, colliders of shafts and clearances (5 m over roads, 0.2 m from windows) as before.
