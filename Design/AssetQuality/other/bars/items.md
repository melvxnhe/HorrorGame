# Bar: `items` (everything the player holds or looks at close to the eye)

Written 2026-12-25, before anything was built. px = pixels at 1920 x 1080. Triangles counted in the FBX files; sizes on screen calculated from `InspectView.cs` (FOV 60, 0.35 m, closest 0.22 m, bounding radius 9 cm).

**Missing evidence.** No picture in the repository shows an item in the inspect view, and none shows the present phone. `Captures/ui_stress/*/inspect*.png` show only the title and the key line over a grey page; `phone_peek.png` is older than FR-372. So sections 1 and 4 rest on geometry, textures and code. The first job of the first builder is a studio picture of all things in the views of section 6. Nobody can vote before that.

**Sources.** Page reading was not possible in this session (the shared fetch budget was used up), so no source page was opened. Marks: [T] = stated in the title of a search result, page not read; [K] = trade knowledge, **check before it is built in**; [C] = read or measured in this repository. Links are at the end of section 2.

## 1. What exists

Pocket items (`cafe_items.py`, `item_paper.py`): one FBX, one material (Standard), colour 2048, metal/gloss 1024. No normal map, no occlusion map. Loaded from `Resources` when first opened; not in any scene.
Things in the cafe (`cafe_kits.py`, `cafe_place.py`): one of each, 1-3 materials, pictures from `Cafe_Paper` / `Cafe_Menu` / `Cafe_Signs` (2048 each).

| Thing | Close-up model: tris, size mm | On screen at rest (in the cafe) | Texture px per mm | Cafe model: tris, materials | Where, nearest | Screen time (guess) |
|---|---|---|---|---|---|---|
| Phone body | UI sprites `ph_frame` (256 px), `ph_body`; 440 x 944 units | 342 x 734 in the hand, 433 x 929 held up | 4.9 px of screen per mm | none | always at hand | **10-25 % of play** |
| Back-door key + tag | 710; 126 x 28 x 5 | 397 x 88 | tag 11, steel 8 | 104, 3 | locker 3 shelf, 0.4 m | 5-15 s, needed to go on |
| Staff notice | 560; 146 x 208 | 201 x 286 | 4.9 | 32, 3 | over the notice board, 0.4 m | 10-20 s |
| Order slip | 448; 80 x 180 | 150 x 337 | 5.7 | 12, 2 | work top (night), 0.6 m | 5-10 s |
| Receipt | 704; 59 x 136 | 147 x 337 | 7.6 | 12, 1 | beside the register (night), 0.6 m | 5-10 s |
| Taxi receipt | 480; 58 x 109 | 169 x 316 | 9.0 | none | pockets only | 3-5 s |
| IC card | 220; 86 x 54 | 299 x 189 | 7.7 | none | pockets, gates | 3-5 s |
| Apron | 798; 260 x 192 x 43 | 280 x 206 | 4.1 | 84, 2 | hangs in locker 3, 0.5 m | 5-10 s |
| Newspaper | none, cafe model is shown | 202 x 286 | **1.2** | **12**, 2 | sofa table, 0.6 m | 10 s |
| Menu booklet | none | 203 x 285 | 2.5 | **12**, 2 | window counter, 0.5 m | 10 s |
| Clipboard | none | 268 x 384 | 2.7 | 26, 3 | corridor wall, 0.4 m | 10-20 s |
| Shift board, notice board | none | 379 x 281 | 1.8 | 14, 2 and 24, 3 | staff room walls, 0.5 m | 10-20 s each |
| Plaque open / closed | not inspectable | - | 1 | 58, 4 | behind the entrance glass, 0.5 m | passed often |
| Bus timetable plate | the stop's own sheet (family `signs`) | about 255 x 408 | - | quad | 4 poles | 10 s |

The player's hands today: `HandL/R_LOD0` on bike and scooter only, 906 / 924 triangles, **1.1 px per mm** (whole figure on one 1024 picture), made for 0.44 m and closed round a grip.

## 2. How the real thing is built

**Back-door key.** A maker's key is nickel silver (洋白), warm grey, not chrome; cut copies are often nickel-plated brass that shows yellow where the plating is gone [T1]. About 55-60 mm long, bow 22-25 mm, blade 8-9 mm wide, 2.0-2.3 mm thick [K]. Parts: stamped bow with 0.3 mm rounded rim and a 5-6 mm hole; code number stamped 0.1 mm deep; milled side grooves with sharp shoulders; five or six V cuts of 90-100 degrees with flat roots, tip bevelled on both sides. Wear: bright polished ridges of the cuts, fine scratches along the blade, dark grease in groove and stamp, yellow at bow rim and hole after 10 years.
**Key tag (キーホルダー型名札).** Coloured plastic body about 57 x 26-30 x 5 mm, window lid with a snap edge, paper card under the window, a moulded eye, a split ring of **two turns** (24 mm outside, 1.6-2 mm flat wire, ends visible) [K, makers' pages T2]. The card lies 0.5-1 mm under the plastic; the plastic has scratches and a highlight, the ink does not. Corners go white, dust sits in the snap edge.
**Order slip (お会計票).** 75 x 177 mm, single sheet from a pad [T3]. Thin wood-free or tinted paper, 0.07 mm; green or red rules of 0.2 mm; head glued, torn at a perforation (holes about 1 mm, bridges 0.5 mm): the edge is a row of tiny fibres, not teeth. Ballpoint: line 0.5-0.7 mm, darker at turns and ends, pressed 0.05 mm into the sheet, embossed on the back.
**Receipt.** 58 mm roll, print width 48 mm = 384 dots, 8 dots per mm (203 dpi); a kanji is 24 x 24 dots = 3 mm, double size 6 mm [K, T4]. So: 5 mm bare margin left and right, stair steps in every diagonal, no grey tones. Paper 0.06 mm, coated: satin on the print side, matt behind. Upper and lower edge serrated by the cutter (pitch 1-1.5 mm, depth 0.5-1 mm). Curls towards the print side with the radius of the roll. Folds, nails and heat leave grey lines on the coating; hand grease bleaches the print.
**Taxi receipt.** Same paper, shorter; the values print in the same dots as the labels.
**Staff notice.** A5 copy paper, 0.09 mm, laser print in black with a very light gloss; body type 10.5-12 pt (3.7-4.2 mm). Folded twice: the second fold crosses the first, so one quarter of the first crease points the other way; fibres break and the toner flakes along 0.3-0.5 mm. One pin hole of 1 mm with a raised rim, a round dent from the pin's head, the upper edge greyer than the part that was covered.
**IC card.** ID-1 card: 85.60 x 53.98 x 0.76 mm, corner radius 3.18 [K]. Transport cards have a small half-round **notch in the edge at the lower right**, so that blind people find the right way round [T5]. Laminated: white core line visible in the edge; offset dots of the print (150-175 lines per inch); satin overlay film; scratches in arcs from the wallet, gloss worn on the raised coil area, dirt in the edge.
**Apron.** Polyester/cotton twill, 200-250 g/m2, a bib apron 80-90 cm long [K]. Twill rib 0.5-0.7 mm, hem folded twice (15 mm) with lock stitch every 2.5-3 mm at 2 mm from the edge, bar tacks at the pocket corners, ties of 25-30 mm flat tape. Embroidery: threads of 0.35-0.4 mm lying across each stroke, 0.5-1 mm proud, cloth drawn in round it. Folded: 8-12 layers, 25-40 mm high, rolls at the folds, flat at the open side. Coffee spots, lint, faded along the folds.
**Local newspaper.** Page 406 x 546 mm; folded once 406 x 273, folded twice 273 x 203 [T6]. Vertical type, 12 to 15 steps (段) per page, title box upright in the upper right corner, thin column rules, one grey halftone photograph, advertisements in the lowest steps, date and page number in the head line. Newsprint 43 g/m2, 0.065 mm, warm grey, print shows through from behind. The fold is round (radius 2-4 mm), the open edges are a stair of 8-16 sheets, cut edge zigzag; used for a day: fluffy corners, one page slipped by 5-10 mm.
**Menu booklet (tatami or book cover).** A4 or 220 x 310 mm cover board 2 mm wrapped in leatherette with 1 mm grain, foil print pressed 0.2 mm deep, round corners 4 mm, metal corner pieces or a cord through the spine, clear pockets with the pages, 6-10 mm thick, always gaping 2-5 mm at the open side; greasy bloom on the cover, worn grain at the corners.
**Clipboard (用箋挟).** 230 x 310-330 mm board of 2.5-3 mm hardboard or grey card with cloth back; steel clip 100-120 mm wide: base plate with two rivets, spring roll 8 mm, lever with a hanging hole, rubber or bent lip that **presses on the paper**. A4 sheet 210 x 297, three or four sheets under it, corners curled, a pencil on a string.
**Boards.** Shift board: enamelled steel sheet, aluminium U frame 12-15 mm, plastic corners, tray, magnets 20 x 7 mm that hold a printed sheet; ghosts of wiped marker. Notice board: cork 5 mm (grain 1-3 mm) in a wooden frame, old pin holes; every sheet its own, only the upper edge fixed, lower corners stand off 5-20 mm and throw a shadow; pins with a waist, 10 mm high.
**Plaque 営業中 / 準備中.** Solid wood 12-15 mm, edge radius 2 mm, letters carved or printed, screw eyes, a twisted cord of 2-3 mm with a knot; a pale rub mark on the glass or door behind it.
**The phone.** A phone of 2025 is about 147-150 x 70-72 x 7.5-8 mm [K]; nearly nine of ten people in Japan use a case [T7]. Soft clear case: 1.2 mm lip above the glass, corners thickened to 2.5 mm, slightly yellow, dust line inside the edge, a lifted corner. Held in one hand by about half of all users [K, T8]: phone lies on the fingers, little finger under the lower edge or behind, three finger ends round the far edge to their first joint, ball of the thumb against the near edge, thumb free over the lower half of the glass. Grease film on the glass: smears of the thumb, visible only when the screen is dark or in a grazing light.
**Hands.** Measured values of Japanese hands: AIST data [T9]; take length and breadth from there, not from a Western base mesh.

Sources: T1 kagidoakobayashi.com/news/what-are-keys-made-of, orenoaikagi.jp/blog/?p=4751 · T2 kokuyo.com/stationery/category/other-officesupplies/nametag/5301, monotaro.com/s/c-10652 · T3 hisago.co.jp/products/2015_ · T4 sanei-elec.co.jp/wp/wp-content/uploads/2022/06/utp58g.pdf, img.yfisher.com/m43062/1754276854v0t.pdf (data sheets to read for the dots) · T5 news.yahoo.co.jp/articles/0d07221ab5a0cdfd3953550896947163d749b82e?page=3, dinf.ne.jp/doc/japanese/prdl/jsrd/norma/n249/n249_01-04.html · T6 kamiconsal.jp/shinbunshiokisa (page size, not read), bizpa.net/mag/post-14 (steps) · T7 survey title "スマホケース調査 9割近くがカバー装着派", Mediaseek, 2026-05-29 · T8 uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php · T9 airc.aist.go.jp/dhrt/hand/data/list.html

## 3. The strongest examples, and what makes them strong [K, from knowledge of the games; no pages read]

- **Resident Evil 7 / Village, "examine":** the object fills two thirds of the height, stands alone, has its own soft light with one clear edge light, and always a back worth turning to. Strong: scale, light made for the object, reward for turning. The papers are weaker than the metal things.
- **The Last of Us Part II, letters:** real handwriting (several letters of the first game were written by hand by the team: gamesradar.com/some-the-last-of-us-collectible-letters-were-handwritten-by-the-dev-team), each with its own pen, pressure and paper; held in Ellie's hands, light of the place falls on them. Strong: the person who wrote it is visible.
- **Gone Home:** things have a printed front, sides and back, prices, small print; no hands, no wear to speak of. Strong: care for print design.
- **Alien: Isolation, tools in the hand; Firewatch, map and compass:** hand and thing move together with walk and look; thumb and light react. Strong: the hand gives size and weight.
- **Fears to Fathom, episode 1:** phone as flat windows, without a hand; its phone *model* has 93,680 triangles (report, polygon budget list) and is no better for it. We can beat it clearly: hand, case, light of the screen on the thumb.
- **Portfolio props** (80.lv, "Creating a weathered toolbox for S.T.A.L.K.E.R. 2", "Making the PS1 console"): bevel on every edge, dirt only where hands do not reach, roughness carries more of the picture than colour.

What nobody does well and we can: thermal print in true dots, a fold that is the same in geometry, light and ink, print pressed into the paper, a card with core line and notch.

## 4. Today against the bar (worst first)

P = place in a picture; G = where it comes from. Texture boxes are in pixels of the original 2048 files.

1. **The phone floats.** No hand, no case, no thickness: a flat picture at the lower right edge with 36 px of air all round. Sceptic: "a menu, not a phone in my hand", and it is on screen more than any other thing. Same light under a lamp, in the cafe, in the dark. P: `ui_stress/r8/1920x1080/phone_peek.png` right edge (older body, same principle). G: `PhoneUiBuilder.Build` ("phone body"), `make_icons.device_frame`, `PhoneController.ApplyPose`.
2. **The thing on the shelf is not the thing in the view.** Key: brass with a **white blank** tag, close up steel with a **red** tag. Notice: the pinned sheet shows the *customers'* notice (お盆期間中の営業時間のお知らせ), close up it is スタッフ各位. Slip: a printed call ticket with ピザトースト, close up a handwritten 伝票 with チーズトースト. Receipt: a blank white slab of 12 triangles. Apron: empty white patch, close up an embroidered name. P: `Cafe_Paper_Color.png` box 1024,768-1536,1536 and 1536,1792-1792,2048 against `Items_Color.png`. G: `cafe_kits.keyring / paper_notice / flat_paper / apron`.
3. **Small, and the size depends on the compass.** The view fits the box of the turned model along the world axes. Facing north the notice is 391 px high; the cafe stands 35 degrees off the axes, there it is **286 px, 26 % of the picture**, body type 11 px, under a filter whose colour trail alone is 22 px wide. G: `InspectView.BuildCopy` (`WorldBounds`, `targetRadius` 0.09).
4. **No light and no material.** The copy gets light probes, a 10 % glow of its own colour and nothing that glances off. It is drawn at queue 4000 with shadows off, so it has no shadow on itself and, as far as the code shows, no ambient occlusion. Gloss is one flat value per cell (7 values in the whole map), steel has metal 0.35. Paper, plastic, steel and cloth answer alike. G: `ItemModelBuilder.Build` (SelfLight), `InspectView.BuildCopy`, `cafe_items.atlas` (`met`, `smo`).
5. **The newspaper is grey bars.** Horizontal lines in four columns, under a horizontal title: no Japanese paper looks like that. 1.2 px per mm, picture stretched 1.41 times in width, body a closed box of 8 mm. The *decoration* paper at the siphon counter (`Cafe_Small`) has upright title, headline, photo and vertical type; the one the player reads is worse. P: `Cafe_Paper_Color.png` 1792,1536-2048,2048. G: `textures/cafe.py` "newspaper", `cafe_kits.newspaper`.
6. **Painted light.** Crumples, folds and hollows are painted into the colour from upper left (up to 24 %); turned over or round, the light stays where it was. On the receipt the painted facets come from another random field than the bumps of the mesh, so light and form contradict each other. P: `Items_Color.png` 1180,0-1576,1024, large grey polygons. G: `item_paper.light / finish / crumple` against `cafe_items.curled`.
7. **The key is a drawing of a key.** Hard 90 degree edges everywhere, bow of 18 corners, no stamp, groove UVs pulled from two points, five random notches. The ring is a closed torus (not two turns) and runs **through solid plastic**: the tag's eye is a painted steel-coloured disc. The label lies on top of the tag, not behind a window. G: `cafe_items.back_door_key`.
8. **Clipboard: the clip does not hold the paper.** A grey box 100 x 30 x 14 mm begins exactly where the sheet ends. Sheet 210 x 280 (no such size) with the print stretched 12 %; no rivets, lever, hole, second sheet. G: `cafe_kits.clipboard`.
9. **Boards are one flat picture.** Four "pinned" notes without thickness, shadow, curl; pins are red discs with highlight none; all sheets the same pure white, same margins; the last one runs into its edge (朝8時までに裏のストッカーへ). In the engine the board reads as a lit window. P: `Iwatsuki_Night/cafe_open/..._in_staff_960x540.png` centre; `Cafe_Paper_Color.png` 1024,0-2048,768. G: `textures/cafe.py` "notice_board", `cafe_kits.board_notice / board_shift`.
10. **Type set for a game, not printed.** Notice body 8 mm high (23 pt) on an A5 sheet. Receipt: smooth outline type with grey tones instead of 24 x 24 dots, 3.5 mm margins instead of 5, straight ends instead of a cut edge. G: `cafe_items.atlas`.
11. **Handwriting is a font.** Klee One, one stroke width, one colour, no pressure, no dent; manager, waiter and key tag share a hand. P: `Items_Color.png` 740,140-1160,430. G: `T.HAND` everywhere.
12. **Slip: drawn tear, crooked layout.** The perforation is a row of grey triangles printed on a straight edge; チーズトースト runs into the line of the count column. P: `Items_Color.png` 724,0-1180,12 and 1040,370-1100,420. G: `cafe_items.atlas` "slip".
13. **Paper has no edge.** `sheet()` makes front and back 0.3 mm apart (paper is 0.09) and no rim: seen along the edge one looks between them.
14. **Menu booklet: a closed box of 12 triangles.** The read text lists prices, the thing cannot show them; no spine, no gap, no pages, no grain. P: `Cafe_Menu_Color.png` 1024,1024-1536,1792. G: `cafe_kits.menu_booklet`.
15. **IC card: vector poster.** Flat shapes, seven grey bars as small print, no notch, no scratches, no core line, one gloss. P: `Items_Color.png` 600,1032-1260,1448. G: `cafe_items.atlas` "card".
16. **Apron: a cushion.** Three stacked slabs with a wavy lid, ties as round tubes of five sides, twill rib of 2-3 mm (real 0.6), embroidery hatched with 2.8 mm stripes. In the locker: seven boxes. G: `cafe_items.apron / twill`, `cafe_kits.apron`.
17. **Taxi receipt: five blurs.** The ride's date, places and fare are known (they stand in the read text) but the paper shows smears. G: `item_paper.rubbed`.
18. **Scene things open turned.** Only pocket items are set upright for the reader; newspaper and booklet keep the heading they lie in, so from the wrong side of the table they open upside down, and the view cannot roll them. G: `InspectView.BuildCopy` (`baseRot`) for things without `itemId`.
19. **Plaque.** 1 px per mm, sharp-edged board, cord as two flat ribbons without knot or eye. G: `cafe_kits.plaque`.

## 5. Build list (in order of gain)

**Rebuild from nothing:** all papers' surfaces, key + tag, newspaper, menu booklet, clipboard, both boards' sheets, apron (both), phone body with case, all cafe copies. **Keep:** every word, the card's and the bird's motif, the item ids, the InspectView controls, the phone's screens.

**B1. One truth per thing.** One generator writes for each thing: LOD0 (inspect), LOD1 (cafe, seen at 0.4-2 m), LOD2 (beyond 4 m), same shape, colours, words. Cafe versions share **one** 1024 atlas `Items_World` (colour, normal, mask) made by scaling the big one down, so 23 material slots become about 11. The words of `items.json` / `cafe.json` transcripts count; the pinned notice and the slip in the cafe take them over.

**B2. The view itself (`InspectView.cs`).** (a) Fit from the model's own axes, not the world's. Upright things 72 % of the picture height (780 px), wide things 48 % of the width (920 px); closest zoom 1.4 times that. The distance of 0.35 m can stay (a test pins it), only the scale changes. (b) Scene things open upright for the reader. (c) Own layer and own light: one key light from the upper left in front (angle 35-45 degrees, soft shadow **of the copy on itself**), one weak edge light from behind right; colour and strength taken from the light at the eye (clamped, so that paper has luma 70-130 of 255 after the filter in day, evening and night); own glow down to 0.03. Lights only on that layer. (d) Opaque material keeps occlusion from its map, because screen AO does not reach it. (e) No depth of field, no vignette (report 10.11).

**B3. Maps.** No light in the colour. Per atlas: colour (BC7), normal (BC5), mask (metal, occlusion, detail weight, smoothness; BC7) and two tiled detail normals of 512 (paper fibre 40 mm, twill 20 mm). Density so that the closest zoom at 1440 lines has about 1 texel per pixel (at 1080 lines 1.3). Areas are added up: each atlas is 85-90 % full.

| Atlas | Content, px per mm | Size | Memory |
|---|---|---|---|
| `Items_Paper` | notice 9.7, slip 11.5, both receipts 13.6 (1.7 texel per printer dot) | colour 4096 x 2048, others half | about 16 MB |
| `Items_Things` | card front 17, back 8, tag 14, key 14, apron 3.5 + detail, its embroidery 8 | colour, normal 2048 x 2048, mask 1024 | about 12 MB |
| `Items_Read` | newspaper 4.2, booklet cover 4, clipboard sheet 4.4, board sheets 2.8 (booklet pages: the existing cells of `Cafe_Menu`) | colour 4096 x 2048, others half | about 16 MB |
| `Items_World` | everything for the cafe | colour, normal 1024, mask 512 | about 3 MB, the only part in a scene |

Today 6.7 MB. Only the atlas of the opened thing is loaded (12-16 MB; 44 MB once all were opened); free them when the scene changes. The phone case has its own 1024 set (4 MB).

**B4. Papers.** Each sheet is a developable surface: real folds (hinge lines with 0.4 mm radius), curl as part of a cylinder, corners up; thickness 0.09 / 0.06 mm with a **rim strip**, edges cut as they are (serration, perforation) in geometry, 0.5 mm steps. One height field drives mesh, normal map, occlusion and ink loss. Notice 2,500 tris, slip 2,000, receipt 4,000 (crumple as real facets), taxi 2,000. Backs: show-through of the print (4-8 %), pen marks embossed. Type at real sizes, thermal type drawn with a 24-dot bitmap look on the 8 per mm grid. Handwriting: strokes with pressure and speed (width 0.45-0.8 mm, blobs at stops, skips), **three hands**: manager, waiter, whoever wrote the tag; same words.

**B5. Key, ring, tag.** 6,000 tris. Bevel 0.15-0.3 mm on every edge (2 segments on the bow), grooves with walls, cuts with flat roots, invented code stamped, two-turn ring that runs through a real eye, tag in two parts with window lid (transparent sheet 0.8 mm, own gloss and scratches), card under it. Metal 1.0; smoothness 0.35-0.8 with polished ridges. Decide one colour pair for shelf and view: nickel silver + red tag.

**B6. Hand and phone** (needs family `people`, see below). Body and case 4,000 tris: lip 1.2 mm, corner radius as the sprite (9.9 mm), keys, slit for the speaker, camera glass; case clear, slightly yellow. The lit screen stays the crisp overlay.

**B7. Newspaper** 5,000 tris: 12 leaves as a bent stair, round fold, one page slipped. Upright title 埼玉地域新報, headline and photo of the existing `Cafe_Small` picture, date line; vertical body as strokes that cannot be read at any zoom (no new words).
**B8. Clipboard** 3,500 (real clip pressing on 4 sheets, A4), **notice board** 5,000 (cork, frame, 4 sheets + pins as own bodies, old holes), **shift board** 4,000 (frame, magnets, printed sheet, wiped marker ghosts), **menu booklet** 3,000 (opens to the two existing pages `photo_1`, `photo_2`; closed it gapes).
**B9. Apron.** Folded 9,000 tris from a cloth simulation in Blender (12 layers, flat ties); in the locker 2,500 tris hanging from the hook by its strap with real folds; embroidery as normal and height 0.6 mm, threads 0.4 mm.
**B10. Card** 700 tris with notch, core line, offset dots, coil relief 0.05 mm, wallet scratches. **Plaque** 600 tris: edge 2 mm, eyes, twisted cord with knot, carved letters.

LOD1 for the cafe: key 900, papers 150-300, newspaper 600, booklet 500, clipboard 700, boards 900 each, plaque 400: together under 10,000 triangles and fewer draws than today. LOD2: 12-60. Variants: one model each; two extra states only (slip with and without cup ring, notice pinned flat / folded after the pocket).

### Should a hand hold things?

**Phone: yes, and it is the largest single gain of this family.** Right hand, bare forearm, short sleeve, the same person as on the bike.
- **How.** Recommended: hand, case and metal band stand in the world 0.19 m in front of the eye (there 1 mm = 4.9 px, the scale of the phone in the hand), drawn last over cleared depth as the inspect copy is; so lamp light, gain, grain and smear act on them as on everything. The screen stays overlay and is laid over by the same position (sway, lean, raise). Fallback if the two do not lie exactly on each other: a small second camera into a texture under the overlay. Make **one test picture of each in evening and night** and let the lead choose.
- **Picture.** Phone 110 px instead of 36 px from the right edge, so that the ball of the thumb is seen; three finger ends 60-75 px round the left edge; wrist leaves at the lower right corner. The screen lights thumb and finger ends in the mean colour of the open app.
- **Needed from `people`:** a right and a left hand with forearm to 250 mm, 7,000-9,000 triangles each, own 2048 map set (skin at 10 px per mm or more: knuckle folds, nails as geometry with 0.4 mm free edge, veins, slight tan line), size from the AIST data for a young adult, skin tone equal to `People_youth`. Poses as separate meshes or 20 bones: `phone_hold`, `phone_scroll_up`, `phone_scroll_down`, `phone_tap` (thumb moves 80-120 ms), `phone_two_hands` (held up); later `card_tap`, `give_paper`. The present 1.1 px per mm hands cannot be used. On bike and scooter `HandR` leaves the bar while the phone is up.

**Inspect view: no hand for now.** The player may turn a thing by any angle; a hand would have to let go, slip through or block the back. The strongest examine views have none. Try later only for papers: thumb and forefinger at the lower edge while the sheet is turned less than 35 degrees.

## 6. Sceptic's checklist

Fixed pictures per thing: rest, closest zoom, turned 45 degrees, back, along the edge, each in day, evening, night **with** the look filter and once without; the cafe version at 0.5 m and 1.5 m; the phone in hand under a street lamp, in the dark lane, in the cafe, in the sun.

1. Does the thing fill 65-80 % of the height, or 45-55 % of the width, in **every** heading of the player? (measure at 0, 35 and 45 degrees: difference 2 % or less)
2. Is it the same thing in the cafe and in the view: colour, material, words, folds, place of the stains?
3. Do highlight and shade move when it turns? Is there any light that stays with the colour?
4. Can paper, plastic, steel, cloth and card be told apart from a grey picture alone?
5. Does steel show a bright line on its edges and a dark side? Metal 0.9 or more in the map?
6. Edge view of a sheet: closed rim, 0.05-0.1 mm, no gap, no second sheet behind?
7. Does each fold of the light lie on a fold of the outline, and is the ink gone there?
8. Back of every thing: show-through, dents, dirt, or a deliberate blank with fibre?
9. Receipt under the closest zoom: dots of 1/8 mm, 5 mm margins, cut edge? Slip: perforation as outline?
10. Body type of the notice 3.7-4.5 mm on the sheet and still readable at the closest zoom (14 px or more)?
11. Do three pieces of handwriting look like three people? Does one letter that occurs twice look different?
12. Key: number of corners visible on bow or ring? Hole through the tag? Ring of two turns? Label behind the window (it shifts against the scratches when turned)?
13. Clipboard: does the clip touch and press the paper?
14. Boards: does every sheet cast its own shadow and stand off at a corner? Are the pins bodies?
15. Newspaper: vertical type, upright title, stair of leaves, round fold? Can any body text be read (must be no)?
16. Card: notch lower right, core line, print dots, scratches that show only in the highlight?
17. Apron: rib of the cloth 0.5-0.8 mm, stitches 2.5-3 mm, flat ties, layers countable at the open side?
18. Do newspaper and booklet open upright from every side of the table?
19. Night: luma of the paper 70-130, darkest fold not above 12, nothing but metal and window glint above 245?
20. Phone: does a hand hold it? Do finger ends press on the case, or cut into it or hover (tolerance 0.5 mm)?
21. Does the hand change when the player walks from lamp to dark? Does the screen light the thumb?
22. Does the crisp screen stay inside the case at full lean and during step and raise (error 1 px or less)?
23. Does the thumb cover text that must be read in the hand view? (lower 15 % at most, never the highlighted line)
24. Phone at 1.5 m from a wall or in a doorway: does anything of hand or case cut into the wall?
25. Cafe at 1.5 m: does each thing still have thickness and a shadow? Beyond 5 m: is the outline unchanged when the LOD changes? (25 m: not visible, nothing to test but the draw)
26. Are all words letter for letter those of `items.json`, `cafe.json` and the present pictures?

Limits: texel per pixel at closest zoom 0.85 or more at 1440 lines, 1.1 at 1080; LOD0 700-9,000 triangles; one material per thing (tag window + 1); cafe scene +10,000 triangles, +3 MB and **no more draw calls than today** (23 slots now); 16 MB or less loaded for one opened thing, 44 MB for all; opening without a hitch above 50 ms (preload with the scene's first pickup in reach).

## For the lead

1. Hand in the world (filtered) or in a texture (crisp): choose from the two test pictures. The report keeps the *phone* crisp (10.6); a hand in the picture is new and needs a DECISIONS row.
2. The cafe copies of slip and pinned notice carry other words than the transcript. Proposal: transcript wins, no new word anywhere.
3. Newspaper: only the words that exist on the two present pictures, or three headlines translated from the transcript?
4. Taxi receipt: may the paper print the ride's own values (they already stand in the read text)?
5. `InspectView.cs` gets an own light and layer; that is an addition to the look rules (no flashlight, no effect): DECISIONS row.
6. Case for the phone: neutral and clear, without a strap or sticker, so that the story stays free.
