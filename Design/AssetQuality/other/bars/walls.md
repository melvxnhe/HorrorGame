# The bar: `walls` (garden walls, fences, guard rails, gates, hoarding)

Written 2026-12-25 against main of 2026-12-24. Numbers were measured in the files unless marked: **[S]** read in the linked source today, **[R]** from the repo's earlier research
(`Tools/world/upgrade/RESEARCH.md` 2.3, `Tools/world/fill/RESEARCH_U2.md`), **[K]** trade knowledge, not checked today: open the link before you build on it (the shared web-fetch budget was used up, see end of section 2).

**The finding that decides everything: most of the wall beside the player is not in this family's file.** The garden walls at the street line are made by `buildings.py` (`block_run`, `fence_top`, `gate_pier`; thread A),
with a second set of pictures. Measured in the models: within 1.5 m of a kerb stand 207 m of block walls built with the houses, against 30 m from `streets_world.py` (within 4 m: 319 against 103). Building only `Streets_Walls` better changes little on screen.
Ask 1 at the end: one wall kit, used by both generators.

## 1. What exists

`Assets/Iwatsuki/Art/World/Streets_Walls.fbx`: 102,089 triangles, 30 objects, 23 materials. 45 % of the triangles (45,986) are cap stones and footings, mostly end faces hidden in 6 mm joints.
Player distance: walls beside the lanes 0.5-3 m, back-land dividers 1-15 m. "Near" = metres within 1.5 m / 4 m of a kerb. Screen time is a guess.

| Asset (generator) | In the town | Near | Triangles | Material, picture | Screen time |
|---|---|---|---|---|---|
| Block walls `block`, h 0.8-1.4 (`block_wall`) | 154 walls, 843 m | 21 / 89 m | 67 per metre | `IW_Wall_Block`, `_Mortar`, `IW_Kerb_Concrete` cap; 1024² = 1.6 m (640 px/m) + normal | high |
| House front walls + returns (`buildings.block_run`, thread A) | 77 core houses, 600 m built; 473 far ones | 207 / 319 m | 34k in core chunks | `IW_Bldg_BlockWall` 1024² = 2 m (512 px/m), `IW_Bldg_WallCap` 256 px/m | **highest** |
| Pierced row | 85 walls, 450 m; + about 170 m on houses | | 688 | `Streets_BlockPierced` and `Bldg_BlockPierced`: two cut-out cards, different patterns | high |
| Block + steel fence `block_fence`, h 1.6 | 45 walls, 298 m | 9 / 14 m | | as above + `IW_Fence_SteelBars` (cut-out) | high (origin) |
| "Rusty" wall `w_p1_rustyblock` | 1, 31 m, h 1.4 | in a lane | 972 | `Streets_BlockWallRusty` 1024² + normal | medium |
| Aluminium fence, h 1.2 | 105, 611 m | 15 / 46 m | 7.1k | `IW_Fence_AluBars` cut-out card, plain colour frame | medium |
| Chain-link, h 1.2 (1.5, 1.8) | 52, 429 m | 16 / 30 m | 4k | `IW_Fence_ChainLink` cut-out 512² = 0.5 m | medium |
| Railway board fence, h 1.2 | 2, 148 m | 139 m | 1.5k | `IW_Fence_Board` 1024² = 1.2 m, one two-sided sheet | **high** (railway road) |
| Board screens, h 1.8 | 7, 60 m | 0 | (with above) | same | low |
| Guard rail at the mound, h 0.8 | 1, 66 m | 66 m, 2.1 m from the walk | about 5k | `IW_Steel_Black`, plain colour | **high** |
| Bamboo fence, h 1.5 | 18, 143 m | 0 | 4.2k | `IW_Fence_Bamboo` 1024² = 1 m; poles use a wood picture | low |
| Steel fence (plaza, car park), h 0.6 / 1.0 | 2, 81 m | | (bars) | cut-out card | low |
| Low stone wall at the museum, h 0.7 | 2, 31 m | 4 m from walk 2 | 20 | dark tint on the kerb concrete | medium |
| Hoarding, h 3; red-white closing bars | 12 m; 4 places | 1-3 m | 16; 80 | `IW_Hoarding` 1024² per 3 m panel | low |
| `Prop_SlidingGate` / `Prop_GatePost` | 1 / 4 | 1-2 m, origin | 286 / 22 | plain black; kerb concrete | medium |
| `Prop_RopeFence` / `Prop_ChainBarrier` | 9 / 1 | 1-2 m | 720 / 184 | `IW_Stripe_YB` | low |
| Welded steel mesh fence | none (the picture `Fill_WeldMesh` serves other props) | | | | missing |

Pictures of the family today: about 13 MB. Shader of the walls: `IW/Town` with `_TOWN_WALL` (streaks, splash, moss, mottling by world position; reads no vertex colour; smoothness is one number, 0.08).

## 2. How the real thing is built

**Block wall (コンクリートブロック塀).** Hollow blocks on a 400 x 200 mm module, 100 / 120 / 150 thick [S1 for 120 and 150]; face 390 x 190, joint 10 mm [R].
Law and design guide: at most 2.2 m high; a buttress (控壁) every 3.4 m when higher than 1.2 m, projecting at least 1/5 of the height [S2], 400 mm or more and at least as thick as the wall [S1]; expansion joint at most every 30 m [S1];
top of the footing at least 50 mm above ground [S1]; bars D10 / D13, upright every 400-800 mm, level bars every 600-800 mm, 20 mm cover [S1].
**Pierced blocks (透かしブロック): never two side by side, one over the other or diagonally, never in the top or bottom course** [S1]. What one sees in the street: one pierced block, two or three plain ones, one pierced, in the second course from the top; one pattern per wall [K].
- Cap (笠木): for a 100 mm wall a home centre sells pieces of **390 x 120 x 70, 4.7 kg** [S3, read as mm; the page's unit is unclear]: the cap follows the 400 mm module and stands only **10 mm** over each face (ours: 600 mm pieces, 25 mm over, 60 high). Flat or saddle-backed, arris 3-8 mm; many old walls end in a trowelled mortar bed 15-30 mm thick instead [K].
- Block face: pressed dry concrete with 2-6 mm stone grit, open pores 1-4 mm, arris radius 1-3 mm, broken along 5-10 % of its length. Joints pressed in with an iron, hollow, 3-6 mm deep, 8-13 mm wide in handwork, smears of mortar on the block beside them [K].
- Ends and corners: closed-end blocks, half blocks every second course, a cut block of at least half a length placed inside the run, never a sliver; at a corner the courses interlock [K].
- Often the lot lies higher: the lowest 1-3 courses are thicker and hold soil, with weep holes (水抜き, 50-75 mm pipe, every 2-3 m) and a stain under each [K].

**What stands beside the lanes of a small Kanto town** [R shares, K details]: plain grey block (half of the plots, 1960s-80s); the same painted beige or cream with a rolled or sprayed coat; coloured split-face or ribbed blocks with brown caps (1990s on);
1-3 courses of block with an aluminium or welded-mesh fence (newer houses); old walls of Oya stone (大谷石: soft green-grey tuff with brown pits, stones 300 x 900 mm) beside old farm plots; precast plank walls (万年塀: posts about every 1.8 m, planks 300 mm high, 40 mm thick) at yards and tracks.

**How a block wall ages** [K; the state checklist names cracks and lean, S2]:

| Age | What one sees and where |
|---|---|
| 5 years | even light grey, block tones 5-10 % apart (each batch drinks water differently); first grey runs under every **cap joint**, because the water enters there; white lime bloom under joints and at the foot |
| 20 years | black algae film on the cap and the top course, fading down in tongues of 0.1-0.4 m that start at joints; brown splash band 0.15-0.3 m over the soil; cap joints washed out 5-15 mm; hair cracks stepping along the joints; first repairs, lighter and smoother |
| 40 years | upright cracks at 400 / 800 mm (along the steel) with a **thin** brown run below, a flake of 50-150 mm off the face with the ribbed bar showing; lichen discs 10-60 mm, white and orange, on caps; moss cushions in joints on the north side; one or two caps chipped, shifted or missing; a lean of 1-2 degrees between buttresses; two or three blocks replaced |
| Hands, cars | bumper scrape 0.4-0.6 m high with paint at drives, a corner knocked off at 0.3-0.6 m, polished cap end at the gate, tape marks, screw holes with plugs, wire stubs, a grey patch where a letter box was |

**Aluminium fence.** Pressed profiles: posts 40-60 mm square every 2.0 m set 100-150 mm deep into the block holes, rails 35-50 mm, upright bars about 20 x 20-25 mm with gaps under 100 mm, plastic end caps, screws 4 mm; anodised bronze, silver, black. Bronze goes chalky and pink-brown on the sun side, white bloom at the cut ends; no rust [K; drawings S4].
**Steel mesh fence (メッシュフェンス).** Welded wires 3-5 mm, openings about 50 x 150 mm, the panel folded to a V two or three times for stiffness, posts 40-60 mm round every 2 m, clips; green, brown, white [K; data S5].
**Chain-link (菱形金網).** Woven wire 2.6-4 mm, openings 50-56 mm, ends knuckled at the top and bottom, flattened spirals that overlap at each crossing (relief 6-9 mm); posts 48.6 or 60.5 mm, rails 42.7 mm, tension wire, concrete foot 180-300 mm square at each post; green plastic skin or zinc [K; data S5]. Ages with rust at the cut ends first, a slack belly where people climb, bindweed.
**Board fence at the railway.** Boards 120-180 x 12-15 mm, gaps 5-20 mm that open as the wood dries, two nailed rails 45 x 60, posts 90 x 90 with a sloped top or old sleepers; silver on the weather side, black-green foot, cupped, split at the nails, tops 5-20 mm uneven [K].
**Bamboo (建仁寺垣).** Upright split culms 30-45 mm, skin outward, 4-5 rows of battens (押縁) in pairs, tied with black palm rope in a cross knot every 300-400 mm, a roll on top (玉縁), end posts of cedar log 90-120 mm. Green in the first year, straw after two, silver-grey after five; the plastic version stays yellow [K; S6].
**Pedestrian rail (横断防止柵).** Post 60.5 mm every 2-3 m, two beams 42.7 mm, 0.7-0.8 m high, cast in or on a plate with four M12 bolts, sleeve joints with a set screw, pressed caps; dark brown or white paint over zinc; chips at bumper height, rust ring in the first 50 mm above the concrete, brown stain on the flag [K; S7].
**Gate and pier.** Pier 390-440 mm of block with render or tile, a cap; letter slot, blank plate (rule: no names), intercom, lamp. Sliding leaf: aluminium, wheels in the lower rail, a floor track of 15-20 mm set in concrete, guide post with rollers, catch post, handle with lock at 0.9 m [K].
**Hoarding.** Pressed steel sheets 1.2 mm, 500 mm covering width, 2-3 m high, ribs 25-30 mm deep, clamped to 48.6 mm scaffold tubes with raking props every 1.8-2 m; the text board is a **separate** sheet, once per site, beside the permit boards [K; S8].

Sources. S1 design guide of the block makers' association: https://www.pref.kumamoto.jp/uploaded/attachment/43024.pdf (newer: https://www.jcba-jp.com/useful/images/designer_pdf_full.pdf). S2 https://www.mlit.go.jp/common/001251611.pdf .
S3 https://www.cainz.com/g/4526994200999.html . S9 artist's notes: https://80.lv/articles/how-to-create-a-japanese-street-view-using-unreal-engine-5-zbrush . **Found by search but not opened (web-fetch budget used up; read them first in the build round):** JIS A 5406
https://webdesk.jsa.or.jp/preview/pre_jis_a_05406_000_000_2023_j_ed10_ch.pdf ; S4 fence manuals https://assets.lixil.com/content/dam/lixil-assets/manual/202207/C351E.pdf ; S5 https://www.nipponsteel.com/product/construction/handbook/pdf/6-22.pdf , 6-25 and
https://asahi-fence.co.jp/ebook/pdf/ebook_pdf008.pdf ; S6 https://projects.mcah.columbia.edu/jaanus/node/3130 ; S7 https://www.mlit.go.jp/road/sign/kijyun/pdf/20040331bougosaku.pdf ; S8 https://www.cainz.com/g/4996129453970.html ;
damage photos https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn1182pdf/ks1182_05.pdf ; Oya stone https://www.city.utsunomiya.lg.jp/_res/projects/default_project/_page_/001/009/231/29_11oyaishi.pdf ; plank walls https://www.nilim.go.jp/lab/bcg/siryou/kpr/prn0062pdf/kp006218.pdf .

## 3. The strongest examples, and what makes them strong

Only S9 could be read today; the rest is judged from what is generally known of these works. Compare pictures by eye in the build round.
- **Japanese street, Unreal 5 + ZBrush (S9)** [S]: 1024 px per metre; wall modules with extra edges only so that cracks and colour strength can be painted into the vertices; near roofs from single tiles, far roofs from one sheet; repeats broken by turning and mirroring. Our plan is the same idea.
- **The Last of Us Part I / II** (https://jonathan_benainous.artstation.com/projects/r9VNn6 , https://adobe.com/products/substance3d/magazine/designing-the-last-of-us-3d-materials-and-shaders.html): layers blended by height, so moss and mortar sit **in** the joint and run out over the stone with a broken edge, never as a soft cloud; wet, dry and painted parts differ in shine first, colour second; every stain has a source.
- **Ghostwire: Tokyo** (https://gameinformer.com/feature/2022/12/16/back-alleys-and-side-streets): lanes that read as Japan at once, through right part sizes, pierced blocks, caps, meters and plates on the wall. Its weak side, repeated wall panels, is where we can be better.
- **Modular street with trim sheets and decals** (https://80.lv/articles/005cg-001agt-sanxia-street-1940-modular-approach-trim-sheets-decals): one trim sheet for all edges, a few decals for the story; many looks, few draw calls.
- What a portfolio judge looks for: arrises that catch a line of light, a joint one can see into from the side, a top line that is not a ruler, no picture seen twice, one or two events per wall and then rest.

## 4. Today against the bar (worst first)

Pictures in `Captures/world/unity/`; "day" = `Iwatsuki_Day/views` or `spawns` of 2026-12-24. No capture shows a wall nearer than 3 m: make such shots first. (`Iwatsuki_Day/walk` is of 2026-12-09 and out of date.)

| # | Fault, place in the picture | What a sceptic says | Source |
|---|---|---|---|
| 1 | **The walls are planks, not blocks.** day `st_lane_corner` (0-270, 250-390) and (775-960, 320-500); `st_railroad` (835-960, 250-370); scooter `sc_seat_view` top right | "Grey horizontal cladding." Level joints are 10 mm dark grooves in the mesh; upright joints exist only as a soft line in the picture. The game's smear keeps half or less of a 10 mm upright line beyond 5 m or at a slant, all of a level one. Block tones differ by only 7 of 255, the drawn streaks inside a block by 8, so the streaks win | `block_wall` (courses), `tex_walls`; same in `buildings.block_run` |
| 2 | **44 of 45 `block_fence` walls have no fence.** All but the origin wall are solid block to 1.66 m; 176 of 188 bar triangles have zero height; a black strip 5 cm high floats in the top of the cap. Measured round `w_u2_222` | "What is that black bar?" | `build_wall`: the layout gives no `block_height`, so `bh = h` and `fence_height = 0` |
| 3 | **Chain-link disappears.** `sc_seat_view` top, 8.5 m: bare posts, no mesh. The picture has 11 % wire; from the third mip step no texel passes the cut (gone from about 5-7 m); bars go at about 50-70 m | "Posts with nothing between them" | `tex_walls` (2 mm wire), import without `mipMapsPreserveCoverage` |
| 4 | **Pierced row: an endless ribbon of squashed ovals.** day `li_pref2` (750-870, 255-275), `st_railroad` (835-960, 265-290); house version, round holes, `st_lane_corner` (5-260, 270-300) | Forbidden by the design guide, no wall looks like it; circles drawn 2 : 1 too flat (4 : 1 picture on an 8 : 1 strip); paper-thin, no depth in the hole; every wall over 1.2 m has it | `tex_walls` pierced part, `pierced = bh >= 1.2` |
| 5 | **Railway fence is one dark board 148 m long.** day `gr_mound_foot` (0-170, 255-300), `st_railroad` (360-535, 248-265), evening `gr_rail_verge` left | Gaps are painted black on a sheet without thickness: no train light, no sky between boards; the top is a ruler line; the same 8 boards every 1.2 m = 92 times | `board_fence.boards`, `tex_walls` board part |
| 6 | **Block faces are satin plastic.** `Streets_BlockWall_Color.png` at full size | No grit, no pores, no broken arris, all joints 9 mm and dead straight, streaks run through joints and start nowhere; the same 1.6 m repeats up to 19 times on one wall | `tex_walls` |
| 7 | **Two makes of the same wall in one lane** (`st_lane_corner` left and right): other grey, cap, joint, pierced pattern, and rows that do not meet | "Two artists" | `Streets_*` and `Bldg_*` |
| 8 | **Nothing ever happened to them.** No crack, chip, repair, rust run, lime bloom, lean, missing cap, replaced block or painted wall on 1,141 m; dirt is a soft cloud unrelated to joints or caps | "Fresh from the generator" | `block_wall`, `IW/Town` streaks from free noise |
| 9 | **Wall ends.** 98 of 199 walls end in a sliver under 100 mm in every second course; end faces have no joints; at corners slabs run through each other. `st_lane_corner` left end | "Cut with a knife" | `block_wall` ends (`uv None`), walls not planned on the module |
| 10 | **Cap is a bright line, not a stone.** `st_lane_corner`, `spawn_origin` (383-655, 288-300) | 600 mm pieces on 400 mm blocks, 2.5 times too far out, no dirt, no shade under it, all level to the millimetre | `cap`, `units()` |
| 11 | **Bar fences are flat cards.** `st_lane_corner` (565-770, 250-300); evening `walk_019` left | Seen along the lane, real bars 20-25 mm deep close up at about 15 degrees; ours stay see-through at any angle. No brackets, no block base, posts stand in a strip | `screen()` with `AluBars` / `SteelBars` |
| 12 | **Rust as camouflage** on the P1 wall | Blobs all over the face; real rust is a thin run under a crack over a bar | `tex_walls` rust = 1 |
| 13 | **Guard rail is black plastic.** `gr_mound_foot` (215-310, 260-350); old `walk_026` right | Good form since FR-324, but one flat colour: no chips, no zinc, no rust foot, no bolts, 6-7 sided tubes at 2 m | `SM.guard_pipe`, `IW_Steel_Black` |
| 14 | **Gate and pier are boxes.** `spawn_origin` (655-720, 282-325): the first gate a player sees | Pier 22 triangles; leaf without guide post, catch, handle or lock | `sliding_gate`, `gate_post` |
| 15 | **Hoarding prints 工事中 on every 3 m panel**; flat, no ribs, tubes or clamps | "Copy and paste" | `build_hoarding` |
| 16 | **Museum wall**: one tinted box without joints; evening `walk2_015` right | Honed stone has joints, thickness, a shine | `build_wall` low_stone |
| 17 | **Bamboo without ropes**, bamboo poles with a wood picture; the **chain is a striped pipe**; the rope has no twist | Fails in ten seconds at 0.5 m | `build_wall`, `chain_barrier`, `rope_fence` |

Away from lamps a wall stands at 3-4 of 255 at night (`Night/walk/..walk_020`) and about 8 in the evening (`gr_junipers`): there only the top line, the tone steps and lit edges count. Do not brighten them; give them edges.

## 5. Build list, in order of gain

**A. Wall kit for all block walls. Rebuild from nothing** (`Tools/world/blender/wall_kit.py`, called by `streets_world.py` and, if the lead agrees, by `buildings.py`).

Geometry or picture? Geometry for whatever has an edge one can see from the side; picture for grain below 4 mm. No parallax shader: it gives no outline, costs reads in the most used wall shader and swims at the slant one walks along.

| Part | LOD0, 0-7 m | LOD1, 7-25 m | LOD2, over 25 m |
|---|---|---|---|
| Block (street side) | own body: face 382 x 182 + four 4 mm sloped edges = 10 triangles; set in or out by up to 1.5 mm, turned up to 0.3 degrees; at 1 corner in 8 a chip of 8-30 mm (2-6 triangles) | one flat piece per block, 2 triangles, same picture cell | one strip per course and 2 m |
| Joint | **one** mortar plane 5 mm behind the faces, seen between the blocks; washed-out places 10-15 mm deep | drawn in the cell border | drawn |
| Back side, unless the player can stand there | 2 triangles per block | same | same |
| Cap | pieces on the 400 mm module, 390 long, 10-15 mm over the faces, 60-70 high; edge 6 mm; height +-2 mm, turned +-0.3 degrees; 1 in 8 chipped (15-60 mm), 1 in 40 missing; 18-30 triangles | one sweep per 2 m | box |
| Pierced block | real hole, webs 25-30 mm, tapered 3 degrees, 100-160 triangles; six patterns (diamond, wave, pine, seven treasures, cross in circle, slats) | the same up to 15 m, then painted | painted |
| Triangles per metre, both sides, h 1.26 | at most 260 | 75 | 15 |

- **Picture:** one block sheet 2048² colour + normal, 1024 px per metre: 40 different block faces, each with half its joint round it (so neighbours in the mips are mortar beside mortar), and two rows for cap top, cap side, footing and mortar. Each block takes a random cell, half of them mirrored: about 80 faces. 10 of the 40 are events: broken corner with the hollow showing, hair crack, crack with rust run, flake with bar, lime crust, repair smear, new block, plugged holes, scrape, lichen. Smoothness in alpha (mortar 0.05, block 0.08-0.14, old paint 0.25, damp 0.35).
- **Readable through the filter:** block mean tones differ by 12-16 of 255 (one standard deviation), streaks inside a block by less than 5, joints 25-40 % darker than the face over 9-12 mm. Tone **steps** survive the smear, thin upright lines do not.
- **No repeats on long walls, three scales:** cell per block (0.4 m); colour painted into the vertices along the wall (runs that start at cap joints and cracks, algae on the top course, splash at the foot, damp; 2-6 m); one look per wall and one or two events per 5 m (a repaired stretch, a lean of up to 1.5 degrees between buttresses, a cap line that sags 5-15 mm over 10 m). No event cell twice within 6 m; the rest of the wall stays calm.
- **Looks, chosen by wall id:** grey 5-20 years 45 %, grey 40 years 20 %, painted beige or cream and flaking 12 %, split-face or ribbed with brown cap 13 %, Oya stone 5 % (300 x 900 stones, soft 10-20 mm edges, brown pits, sanded foot), precast plank wall 5 % (back plots and the 1.8 m screens). The last two and the paint share a second sheet of 1024².
- **Module:** cut block of at least 190 mm inside the run, joints 8-12 mm take up the rest, half blocks and closed ends at ends, interlocked corners, end faces with their joints. Pierced: every 3rd or 4th block, second course from the top, one pattern per wall, on 40 % of the walls over 1.2 m. Buttress laid of blocks and tied in, with its own mortar cap, only on walls that are meant to be legal (two thirds).
- **P1 wall:** no rust blobs; 4-6 upright cracks at 400 / 800 mm with thin runs, three flakes with the bar, one missing cap, a strong lean.
- **`block_fence` repaired:** 5 courses + 0.6 m fence as at the origin (ask 2). Collider plain, no skin: the mortar body carries it.

**B. Railway board fence. Rebuild from nothing.** Single boards 6.7 per metre: 12-15 mm thick, 120-180 wide, gap 5-20 mm through which one sees track and train light, tops +-15 mm, lean +-0.6 degrees, cup 2-4 mm, 1 in 12 split or short, 1 in 40 replaced (paler); two rails 45 x 60 nailed on the track side; posts 90 x 90 with a sloped top. 24 boards in the picture, 800 px per metre along the board. LOD0 14 triangles a board (about 100 per metre), LOD1 8 (from 12 m), LOD2 one strip per 2 m with real gaps every 0.6 m (from 40 m). Keep the three hurt bays and the glove (FR-454). Under 25k triangles in all.

**C. All bar fences and gates: real bars.** Aluminium (2 profiles, bronze / silver / black), steel fence on walls, plaza, car park, sliding gate. Bar 20 x 22 mm, 3 visible faces with 1.5 mm edges at LOD0 (10 triangles; to 8 m), 4 at LOD1 (to 25 m), card with kept coverage beyond. Posts 50 mm every 2 m with caps, brackets and screws; 1-3 courses of block under half of the aluminium fences (total height unchanged). At most 170 / 60 / 6 triangles per metre.

**D. Chain-link and welded mesh.** Chain-link at LOD0: woven picture 1024 px per metre with normal, wire 3.2 mm, knuckled top and bottom edge, belly of 10-40 mm between posts, tension wire, ties, posts 48.6 mm with 10 sides, caps and feet; kept coverage to 15 m; beyond that a blended veil of about 12 %. New welded mesh with V folds as real geometry for the folds (wires as picture), green or brown, for half of the 1.2 m "chainlink" plot lines. At most 60 triangles per metre.

**E. Guard rail.** 12-sided posts and beams with smooth normals, foot plate with four domed bolts or a concrete collar, set screws, stamped caps with a rim; from the metal sheet: dark brown paint over zinc, chips at 0.35-0.6 m, rust ring in the first 50 mm, stain on the flags; the hit bay stays. 260 / 110 / 30 triangles per metre.

**F. Gate and pier. Rebuild from nothing.** Pier 0.40 m of blocks from kit A with half its render, cap, letter slot, blank plate, bell, plugged holes: 900 / 300 / 60. Leaf 3.0 x 1.2: frame, real bars, wheels, floor track, guide post with rollers, catch post, handle and lock: 2,600 / 900 / 120. Same for the sliding leaves of the houses (thread A).

**G. Small ones.** Hoarding from nothing: ribbed sheets (12 triangles each), tubes, clamps, props, one text board and one notice per site, mud line, dents: 4k. Museum wall: stones 600-900 long, 5 mm joints, honed top, shine 0.35-0.5, plate on spacers: 1.5k. Chain: real links near (48 triangles each, 40 mm pitch), card beyond 6 m. Rope: twist in the normal. Bamboo: rope knots, node rings on battens, split top roll, cedar posts, two ages (straw, silver) and one yellow plastic: 160 / 50 / 8 per metre.

**Picture memory:** block sheet 8, second wall sheet 2, metal sheet (black, bronze, silver, zinc, green skin, rust, bolts) 2.7, wood and bamboo 1024 x 2048 4, mesh 0.7, hoarding 0.7 = **18 MB against 13 MB today**; minus the `Bldg_Block*` pictures if A uses the kit: about **+3 MB**.
**Triangles:** `Streets_Walls` at most 260k stored for LOD0 and at most +20k in any fixed view (102k in all today). **Materials:** 23 down to at most 8. One object per wall (median length 4.8 m, cut at 12 m).

**Technical traps, checked in the code:**
1. `IwLightmapUv`: a face under 0.08 m² gets no light of its own and follows a larger neighbour. A block face is 0.074 m²: a wall of single blocks would have no light chart and turn patchy. The kit must write its own second UV set (one flat chart per wall side, 3 texels per metre, blocks laid on it) and be listed like `PlanLightmapUv`.
2. At 3 light texels per metre no shade reaches a joint or the underside of the cap: put it into the vertices (cap shadow 30-50 mm at 0.55-0.7, joint 0.5, foot 0.7).
3. Every chunk object gets a MeshCollider unless its name holds `detail` or `decal`: mortar body = `Streets_Walls` (collider, hides things behind it), skin = `..._detail`. The hiding body must stay inside the visible wall.
4. World chunks have no LODs (`IwWorldBuilder.Far.cs` has rules by name only). Without them only the 420 m within 4 m of a kerb (both generators) may get LOD0.
5. `IwTrafficSoak.SeeThroughWalls`, `nature_border.py`, `check_clearance.py` and the ivy use wall lines and heights from the layout: do not move a wall or its top by more than 20 mm.

**Asks to the lead:** (1) one wall kit for `streets_world.py` **and** `buildings.py` (message to thread A: `block_run`, `fence_top`, `gate_pier`, sliding leaf). (2) May the 44 `block_fence` walls get their fence? They fall from 1.66 m solid to 1.06 m + bars: one sees over them, so views, hidden objects, draw calls and the bake change.
(3) `IW/Town` `_TOWN_WALL`: multiply and mask by vertex colour (R shade, G run, B moss, A damp; a mesh without colours reads white: A must be stored inverted), smoothness from albedo alpha. (4) Import: `mipMapsPreserveCoverage` for all cut-out pictures: one line, brings the chain-link back at once.
(5) Own second UV set and LOD groups for `Streets_Walls`. (6) Are Oya stone and plank walls welcome? (7) The closing bars at dead ends (`build_barrier`): here or with `signs`?

## 6. Sceptic's checklist

At **0.5 m** (day, raw and filtered)
1. Can you see single stones of grit and pores in the block face, sharp, with no blur? 2. Is every joint a real recess: does its depth show from the side at 20 degrees? 3. Do the edges of blocks catch light, and are some broken? 4. Is there a cap joint with washed-out mortar and dirt that starts exactly there?
5. In a pierced block, can you look through the thickness and see lit inner faces? 6. Chain-link: do wires pass over and under? 7. Guard rail: bolts, paint edge, zinc and rust in three different shines? 8. Gate: wheel, track, catch, handle, lock?

At **1.5 m**
9. Can you count blocks, both ways, on every block wall? 10. Is no block face seen twice within 3 m? 11. Do ends show half blocks and joints that turn the corner? 12. Has every stain a source above it? 13. Does the cap cast a shade on the top course? 14. Is there one event, and is the rest calm? 15. Board fence: light and track through the gaps, uneven tops, no board twice?
16. Bamboo: rope knots, nodes on every pole?

At **5 m**
17. Through the game's filter: blocks, not planks, front on and at 30 degrees? 18. Do neighbouring walls differ in age or make, yet meet cleanly? 19. Are pierced blocks single, round or square as drawn, never in the top or bottom course? 20. Along an aluminium fence at 10-15 degrees, do the bars close? 21. Does each fence stand on something? 22. Is the top line of a 10 m wall not a ruler?

At **25 m**
23. Does the chain-link still show as a veil? 24. No flicker or crawl of bars while walking? 25. No visible change when LODs switch (video at walking speed)? 26. Does the railway fence read as boards?

Evening and night: 27. Beside a lane lamp, do joints and arrises draw fine lines of light? 28. Does train light flicker through the railway fence? 29. Is no wall face brighter than before by more than 5 % (walk means 23.24 / 12.42 stay)?

**Measured limits:** upright joint at least 25 % darker than the face in the raw picture and 12 % after the filter at 5 m front on; standard deviation of block means 12-16 of 255; same cell never within 3 m; no pierced pair touching; no block under 190 mm; 0 triangles of zero area; coverage of every cut-out within +-15 % of its first mip up to 25 m; 1024 px per metre on street sides,
at least 512 elsewhere; no two walls side by side with the same look and seed; `Streets_Walls` at most 8 materials and at most +20k triangles in any fixed view; pictures at most 18 MB; colliders unchanged within 20 mm except where ask 2 is granted; `winding.py`, `check_clearance.py --pairs-only`, `check_walkable.py`, `check_ways_back.py` pass.
