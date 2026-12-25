# The bar: `shrine` (愛宕神社 on its mound, and the mound's retaining wall)

Written 2026-12-25, before anything is built. Trees, ferns, soil and leaves belong to the plants thread. Not one story object is asked for: everything here stands at real small shrines.

**How sure each number is.** [M] measured here in the generator, the FBX, the layout or the committed pictures. [P] seen in photographs of the real place (49 photos on the first page listed in section 2, looked at only). [S1]-[S3] read on
the page named. [K] craft knowledge, *not* checked on a page: the shared WebFetch budget ran out half way, so the builder checks a [K] number before it carries a decision. "Local frame" = the one in `nature_shrine.py` (front = -Y, metres).

## 1. What exists

`Nature_Shrine.fbx`: solid 6,463 triangles (1 material, lightmapped at 10 texels/m, render mesh = collider) + detail 2,074 (3 materials, probes, no collider). `Nature_Mound.fbx`: wall 400 + plaque 10 + `_detail` 696 (7 materials). No LOD anywhere. All [M].

| Asset | Function | Triangles | Picture | Placed | Nearest the player gets | Screen time (guess) |
|---|---|---|---|---|---|---|
| Steps, 25 x 1.5 m, rise 201, tread 196 mm (45.7 deg) | `step` | 60 each, 1,500 | atlas rows `riser`, `tread` 512 px/m | 1 flight | 0 m, walked on; eye 1.6 m | highest of the shrine |
| Cheek walls + dry stone walls | `build`, `field_stones`, `edge_wall` | about 1,400 | row `stone`, `tread` | 2 + 2 | 0.3 m | high |
| Hall 1.44 x 1.34 m body, plinth 2.9 x 3.0 m, ridge 3.0 m | `hall` | 2,442 with its rope and lanterns | rows `wood`, `beam`, `copper` | 1 | 0.4 m | high |
| Torii, posts 1.9 m apart, 2.95 m high | `torii` | 770 with rope | row `paint` | 1 | 0.1 m | high (frames every view) |
| Stone lanterns 1.62 m | `stone_lantern` | 503 | `stone` | 2 | 0.3 m | middle |
| Offertory box 0.72 x 0.44 x 0.47 m | `offertory` | 138 | cell `hono` | 1 | 0.4 m | middle |
| Bell, bell rope, straw ropes, 14 paper strips (4 + 4 + 6) | `hall`, `shimenawa`, `shide`, `tree_rope` | about 700 | cells | 1 set | 0.3 m | middle |
| Paper lanterns, one lit | `paper_lantern` | 144 | cells `chochin*` | 2 | 0.4 m | high (brightest thing up there) |
| Kōshin stone, two Jizō | `koshin`, `jizo` | 40; 320 | `koshin`, `face`, `bib` | 1; 2 | 0.4 m | low |
| War memorial stone 2.5 m | `memorial` | 58 | `stone` | 1 | 0.3 m | low |
| Handrail, right side only | `rail` | about 300 | cell `metal` | 1 | 0 m | high |
| Retaining wall 66.0 m, 3.92 m high, 0.35 m thick | `nature_mound.build_wall` | 400 | `Nature_RetainingWall` 2048 x 1024 on 8 x 4 m = 256 px/m, **no normal map** | 1 | 0.4 m (1.5 m pavement) | very high: `spawn_mound`, `st_mound_wall`, walk route |
| Plaque 0.45 x 0.34 m; 13 pipes, drain, marks | `build_wall`, `wall_things` | 10; 696 | `Nature_Plaque` 512 | 1 | 0.4 m | middle |
| Two votive lamps 献灯 | `light_build.votive` (file of `poles`) | in `Light_Fittings` | shared | 2 | 0.4 m | high |
| Black railing at the wall, 66 m, 0.8 m high | `streets_small.guard_pipe` (file of `yard` / `walls`) | in `Streets_Walls` | shared | 1 | 0.1 m | very high |

Textures: atlas colour 2048 + normal 1024, wall, plaque: about 5.5 MB. **Not in the game:** guardian stones (狛犬), stone fence (玉垣), any electric wiring, any metal fitting. **No picture exists** of the shrine by day, none of the hall nearer than 6 m, none of box, bell, stones, memorial or plaque close up.

## 2. How the real thing is built

**The real place [P].** One straight flight of 27 steps between smooth cheek walls, each with a painted white steel pipe rail; a small weathered timber hall at the top, its porch roof in green copper, the rear roof in grey tile; retaining walls of coursed dressed blocks
with a coping, green with algae; an old white-painted steel railing round the platform, rust bleeding from every bar foot; guardian stones given in 1931 before the steps; upright inscribed stones to both sides. The hall was rebuilt after the 1923 earthquake and
repaired in 1974. Photos and facts: https://jinjamemo.com/archives/iwatsukiatagojinja.html , https://omiya-saitama.mypl.net/article/osusumespot_omiya-saitama/87676 , https://www.asahi-net.or.jp/~DG8H-NSYM/iwatsuki-jou.html
What makes it believable and is missing in ours: the porch posts are sun-bleached almost white while boards 40 cm behind them are dark brown; bare twisted red-white lamp wire with grey sockets sags across the carved porch; a rusty strip light hangs askew;
votive stickers sit on the beams; the porch rope is a thin yellow-green cord with four paper strips; cracks in the steps are filled with pale mortar.

**Hall** (small one-bay hall with a long front slope, footprint and plinth stay as they are). Dimensions in mm, [K] unless marked:
| Part | Size | Notes |
|---|---|---|
| Foundation stones 礎石 | 240 x 240 x 60 proud, top chamfer 25 | one under every post, dark damp ring on the timber above it, 3-8 gap filled with grit |
| Body posts / porch posts | 110 round or square; 120 square with 12 chamfer on all four edges | drying crack down one face, 2-5 wide; foot scarf repair 根継ぎ on one |
| Tie beams: 地長押, 内法長押, 頭貫 | 90-110 high, 45 deep, 5 chamfer | run past the corner and are cut in a nose 木鼻 with one spiral groove 5 deep |
| Bracket on each post: 大斗, 肘木, 巻斗 x 3 | 180 x 180 x 110; 330 x 70 x 85 with a curved underside; 105 x 105 x 65 | shadow gaps of 2-4 between the blocks; frog-leg strut 蟇股 between the posts, 35 thick, cut through |
| Eave purlin 桁 | 100 x 120 | rounded nose at the gable |
| Rafters, two layers in front | 45 x 55, at 115-125 centre to centre = 22 across | end grain once painted white, now half gone; planks 12 thick, 150 wide visible between them |
| Eave edge | 木負 60 x 45, 茅負 70 x 60, 裏甲 25, copper drip turned down 25 | four separate shadow lines, 150-170 high in all, rising 60-70 to the corners |
| Copper roof | sheets 130 x 560 [S2], at least 0.35 thick, 0.4 advised [S2]; fold at least 15 [S2]; each course 3-4 proud of the next | brown after 3-6 months, green much later [S2]; pitch at least 3 in 10 [S2] (ours falls to 2.2 in 10 over the last 0.76 m [M]) |
| Gable | bargeboard 破風 170 x 35 plus a second layer 60 x 20; pendant 懸魚 200 x 260 x 35 carved, with a six-petal boss | copper cap along the top edge |
| Ridge | box 210 x 150 under copper with 15 lips, billets 鰹木 115 dia with metal end caps, crossed finials 85 x 32 cut at the tip | |
| Walls | boards 180-240 wide, 24 thick, laid across between grooved posts, 1-3 open joints | raised grain 1-2 on the weather side |
| Doors | square lattice above (bars 18 x 21, 62 clear), boards below [P]; frame 60 x 34; leaves meet with a 3-6 gap | hinge straps, ring pull on a rosette, hasp and brass padlock |
| Veranda | boards 130 wide, 30 thick, 3 gaps, ends out over the beam; rail posts 60 | worn pale in front of the doors |

**Torii**: a surveyed stone one: post 2.45-2.47 m long, 264 at the top, 275 at the foot (9 : 1); tie beam total length 5/3 of the post spacing; the lintel's curve begins at the post tops ([S1] https://www.cst.nihon-u.ac.jp/research/gakujutu/55/pdf/I-14.pdf ).
Wood: paint in 3-4 coats, flakes 10-60 with lifted edges, bare silver wood to 0.3-0.5 m over the ground, black band 根巻 or stone collar at the foot, wedges with end grain, copper cap on lintel and tie-beam ends.
**Steps and stones**: granite pieces 0.6-0.9 m long, two per step, joints 3-6 with mortar, staggered from step to step. Fronts with chisel rows 4-8 apart and 1-2 deep (ノミ切り) or fine axe lines 2-3 apart (小叩き); treads bush-hammered, polished smooth in the middle. [K]
**Rope**: three strands, laid to the left, 6-8 tapering toward the ends; straw ends stick out 5-30; tied round the post with a real knot. **Paper**: one sheet, cut twice or three times, folded: leaves hang together at uncut corners, lie in turn before and behind each other, curl, yellow from below. [K]
**Bell** 本坪鈴: brass, 180 dia, a slot with two round eyes, seam round the belly, forged hook. **Paper lantern**: 250 dia, bamboo ribs 2-3 at 12-15 = about 26 rings, lacquered wooden hoops 30 high, wire bail, one bulb inside. [K]
**Concrete wall**: at least one weep hole of 75 inner diameter per 3 m2, staggered; expansion joint at least every 20 m, through the whole section ([S3] https://www.city.hamamatsu.shizuoka.jp/documents/166900/08_youheki.pdf ). For our 257 m2 that is 86 holes (old walls often have fewer [K], but whoever knows the rule counts).
Form boards 900 x 1800; tie plugs 25-30 dia at 450-600, set back 3-5; pour line as a V groove 20; top edge chamfered 20. Pipe VP75: 89 outside, cut 10-30 proud. [K]
Copper data [S2]: https://jcda.or.jp/publication/pamphlet/pdf/p.roof_20211130kaitei.pdf

**Ageing** ([P] and [K])
| | 5 years | 20 years | 40+ years |
|---|---|---|---|
| Timber | honey to grey-brown, sharp edges | sun side silver, raised grain, checks; sheltered side stays brown | porch posts nearly white, feet black and soft, insect holes 1-2, patches let in |
| Vermilion | chalky on top faces | cracks along the grain, flakes at joints and end grain | bare to knee height, colour kept only under the lintel and behind the rope |
| Copper | brown, dull | green on edges and drips, brown under the tree drip line | even blue-green plate, dark runs below every fold, moss in the folds |
| Granite | sharp tooling | crusts of lichen on tops and weather side, moss in joints | tread hollowed 10-15 in the middle, noses chipped, one block sunk 8-15 |
| Concrete | clean, pale fins | dark runs from the top edge, lime under joints, rust at plugs | cracks with lime, patches, algae to 0.6 m, green under every weep pipe |
| Pipe rail | gloss white | rust at welds and underside | paint shells, brown runs on the cheek wall, bright where hands slide |

Hands: rail top, door ring, bell rope from 0.7 to 1.2 m, rim of the offertory box. Shoes: middle 0.7 m of the treads, veranda edge, the slab before the box. Water: roof drip line on the plinth, under each weep pipe, at step ends. Stuck on: votive stickers (invented names), a fire-extinguisher or "no fire" plate.

## 3. The strongest examples, and why

Page budget ran out: these are judged from general knowledge of the released games; the links were found by search and **not read**. The builder should open two of them first.
- **Ghost of Tsushima** (shrines at the end of a climb). Strong: silhouette first (lintel and ridge read against the sky at 50 m), the climb framed by the gate, only 3-4 colours, paper and cloth moving in one wind, moss following water and shade, wide soft bevels.
  Studio collection https://magazine.artstation.com/2020/08/sucker-punch-productions-ghost-of-tsushima-art-blast/ ; fan breakdown https://80.lv/articles/breakdown-tranquil-forest-shrine-environment-inspired-by-ghost-of-tsushima
- **Assassin's Creed Shadows / Sekiro** (timber halls). Strong: true joinery (post, bearing block, arm, purlin, rafter) with shadow gaps, end grain treated as its own material, roof layers seen from below.
- **Ghostwire: Tokyo** (small town shrines). Strong: the ordinary things: vending light on stone, laminated notices, wire and conduit, coin box with polished rim. Sacred place + municipal repair. Closest to what we want.
  https://www.unrealengine.com/en-US/developer-interviews/ghostwire-taps-into-the-charm-of-tokyo-to-deliver-a-compelling-experience
- **Silent Hill f** (2025, 1960s Japanese town): stone steps and small shrines with wet, dark, high-contrast smoothness. https://neobards.com/?p=18325
- **Portfolio**: small hokora in UE5 https://artemostapchuk.artstation.com/projects/3EP23D ; mountain shrine https://80.lv/articles/recreating-mountain-shrine-in-3d-inspired-by-journey-through-japan
None of these shows a *real, half-municipal* shrine: cast repairs, white pipe rail, bare bulbs, expansion joints. That is where ours can be the best: truth of the place, not more ornament.

## 4. Today against the bar (worst first)

Boxes are x0,y0-x1,y1 in the 960 x 540 pictures.
1. **The hall has no carpentry.** `gr_shrine_gate` 285,90-620,135: a thin dark line, nine fat stubs, then black. No bracket, no eave layers, no planks between rafters. A sceptic: "a garden shed with a curved lid". `hall()`: roof = one skin of 6 x 5 quads, 12 rafters at 0.21 m (real: 22), eave edge 85 mm in two strips.
2. **One dead smoothness for everything.** Copper, lacquer, trodden stone, wet moss, pipe and timber share one value, 0.12, metal 0; the wall has 0.10; there is no mask map (`nature.json`). At night nothing answers the lanterns except by colour.
3. **The retaining wall is a flat picture.** `spawn_mound` day 500,190-840,370 and `st_mound_wall` 720,0-960,400: no normal map, no chamfer, no groove, joints only drawn; the same 8 m stand there 8.25 times. `nature_textures.py` "RetainingWall", `build_wall`.
4. **25 copies of one step.** `gr_shrine_steps` 370,180-610,540: one 1.5 m slab per step, no joint, crack, repair or sunk block; every nose the same wavy line, every end rounded alike (`gr_shrine_gate` 170,205-800,540). `step()` has 6 segments and four pictures.
5. **Moss is camouflage.** Cheek walls in `gr_shrine_gate` 0,215-330,540 and 650,240-890,540: even green-grey blots with hard speckled edges over the whole top, no direction, no thickness. `mossy()`, the 1 m "mossy tops" patch of row `tread`, used on every upward face of the family.
6. **Paper strips are white dominoes.** `gr_shrine_gate` 385,0-615,35 and 420,135-560,175; `gr_shrine_steps` 440,95-535,175: all alike, all step to the right, leaves do not hang together, no fold, no curl, brightest thing after the lamps. `shide()`.
7. **The bell is made of wood** and so is the lock: `lathe(..., "beam")`, `d.box(..., "beam")`. The brass cell of the atlas is drawn and never used [M]. The hall has no metal at all.
8. **The lit paper lantern is a white egg.** `gr_shrine_gate` 380,128-408,162: 御神燈, ribs and hoops burnt away, no bulb centre, no cord, and no wire to say where the light comes from. `paper_lantern` 10 sides, 6 rings.
9. **Weep holes cannot be right.** All at 0.90 m, every 2 m = 33 holes for 257 m2 (rule: 86, staggered); the 13 modelled pipes have 72 mm outside, 53 mm inside (rule: 75 inside); the other 20 are painted black discs. `PIPES`, "weep pipes" in the picture.
10. **The rope is a printed hose.** 7 sides, strands only drawn, and its ends stop free 1-2 cm in front of the posts, no knot (`shimenawa`, x = +-0.88, posts at +-0.95). Both ropes are the same thing in two lengths.
11. **The handrail repeats its rust every 0.55 m**, six-sided, posts run into it without weld; the rail edge shows flat faces in `gr_shrine_gate` 700,100-960,310. `rail()`: `cell="metal"`, reps 0.55.
12. **The plaque pretends to have text**: rows of blank rectangles under 愛宕神社, on the pavement at reading height, no relief, no screws. `nature_textures.plaque()`.
13. **The memorial is a blank box** of 58 triangles with one pointed top; no real one is without a title. `memorial()`.
14. **Dry stone walls look like stacked planks.** `gr_shrine_steps` 565,240-680,420: big flat cushions of nine faces, black gaps, no corner bond, rain stripes running vertically through every stone. `field_stones()`; the row `stone` is a 1 m *upright* picture and is laid on everything.
15. **Torii proportions**: posts 11.9 : 1 (survey 9 : 1), tie beam 1.34 x the spacing (survey 1.67) [M]; ten sides at 0.1 m from the eye; paint loss is flat colour. `gr_shrine_gate` 335,0-380,205.
16. **Lichen is a paint splash**: single white blots of 30-130 mm with noisy rims, the same on lantern, step and plinth; no rings, no grey-green skin, no small colonies (`lichen()`).
17. **Stone lanterns are closed**: 7 cm behind the window stands a brown board; corner curls are five-sided worms; both lanterns are the same model. `stone_lantern()`.
18. **The wall ends like a cut cake.** `gr_mound_foot` day 345,175-415,345: slope of 3.3 m over the end metres, no top edge, plain block; ivy cards stand off as square lumps.
19. **Copper is brick-pattern paint**: courses 94 x 375 mm drawn on a smooth skin (real 130 x 560), olive (green to red 1.17, blue to red 0.92) where the real plate in shade measures 1.27 and 1.43 [M/P]. `copper()`.
20. **No age gradient in the wood**: mean brightness of `wood` 0.20, `beam` 0.15 [M]; the real sunlit porch post is over twice as bright as the board behind it. Everything is equally old and equally dark.

## 5. Build list, in order of gain

**From nothing:** hall, steps, retaining wall surface, both ropes, all paper strips, bell, paper lanterns, memorial, plaque, side walls of the steps. **Rework:** torii, stone lanterns, offertory box, handrail, Kōshin stone, Jizō. **Keep:** every place, footprint, height and the walk width.

**Budgets.** LOD0 of the shrine at most 75 k triangles (now 8.5 k), LOD1 (from 12 m) 25 k, LOD2 (from 35 m) 7 k; wall with its things 8 k / 3 k / 0.8 k. Materials: one opaque, one cloth / paper, one glow (as now), one for the wall (7 now in `_detail`: go down to 2).
Textures of the family at most 12 MB (now 5.5): shrine timber-metal-paper set colour 2048, normal 1024, mask 1024; stone set colour 2048, normal 1024, mask 1024; wall colour 2048 x 1024, normal 1024 x 512, mask 512 x 256. If memory is freed: stone normal to 2048 first (+4 MB, tooling marks live there).
**Collider:** the present solid mesh stays as an invisible collider (same treads, same walk tests); the new mesh gets none. **Density:** 512 px/m everywhere, 1024 px/m within hand's reach (box front, name board, plaque, door, rail, stone faces), wall 512 px/m up to 2.4 m high.

| # | What | LOD0 / 1 / 2 | Bevel | Variants | Geometry | Picture |
|---|---|---|---|---|---|---|
| 1 | **Materials**: mask map (smoothness, metal, occlusion), 14 surfaces, targets below | | | | | all |
| 2 | **Hall** after the table in section 2 | 24 k / 8 k / 2 k | timber 3-6 mm, porch posts 12 | 1 | every post, tie, bracket block, rafter, plank, eave layer, copper course (3 mm step), lattice bar, strap, lock, foundation stone | grain, checks under 2 mm, nails, end grain, stickers |
| 3 | **Steps**: 2-3 stones each, joints open 4 mm, rise +-6 mm, tilt up to 1.5 deg, hollow up to 14 mm in the middle, 5 chipped noses, 1 block sunk 12 mm, 4 cracks filled pale | 7 k / 2 k / 0.6 k | nose 8 at the ends, 25 worn in the middle | 12 stones, turned and mixed so that no two neighbours match | nose, joints, chips over 8 mm, sunk block | tooling rows, bush-hammer pits, polish |
| 4 | **Cheek walls and side walls**: cheeks rendered smooth with a chamfered top (as at the real place); side walls of coursed dressed blocks 350-450 x 270-300 with corner bond, joint 5-10 set back 15 | 6 k / 2 k / 0.6 k | 8-15 | 10 blocks | each block, joint, coping 100 mm | chisel marks, algae, roots' stain |
| 5 | **Retaining wall**: V groove at the pour line, 20 mm chamfer at the top, four real joints with filler, board pattern 900 x 1800, plugs set back 3 mm, about 88 pipes in two staggered rows (0.75 and 2.25 m high, 1.5 m apart, 0.75 m offset), ends that return into the bank with a proper sloped top | 8 k / 3 k / 0.8 k | 20 | concrete tile 4 x 4 m + mask in vertex colours; no stain twice within 20 m | grooves, chamfer, joints, pipes (89 outside, 77 inside, 60 deep), drain, plaque | pores, fins, runs, lime, cracks |
| 6 | **Paper and rope**: torii rope of three real strands, tied; porch rope a thin cord 14 mm; 14 strips (torii 4, porch 4, old tree 6), each folded from one sheet | 4.5 k / 1.2 k / 0.3 k | | 5 strip shapes, one torn, mirrored both ways | strands, knots, 60 straw ends, folds, curl | fibre, water stain |
| 7 | **Paper lanterns**, both alike in build, one out; cord to a junction box under the eave; sockets and one dead strip light (no new light in the scene) | 2 x 1.1 k / 0.3 k / 0.1 k | hoops 2 | 2 texts: 御神燈, 奉納 | 26 ribs, hoops, bail, bulb, cable with clips | paper fibre, soot at the upper opening |
| 8 | **Torii**: posts 0.26 m at the foot, 0.245 at the top, 24 sides; tie beam 3.1 m; curve from the post tops outward; copper caps; collar stone | 4 k / 1.5 k / 0.5 k | 6-10 | 1 | paint lips over 15 mm at eye height, checks over 3 mm, wedges, nail heads | thin cracks, chalk |
| 9 | **Bell, bell rope, offertory box, door metal** | 4 k / 1.2 k / 0.2 k | 2-4 | 1 | bell slot and eyes, three-strand rope 50 mm, V-shaped slats, corner straps, padlock, carved 奉納 4 mm deep | worn brass, coin scratches |
| 10 | **Stone lanterns**, hollow, open on two sides, one with a replaced roof in paler granite | 2 x 3.5 k / 1.2 k / 0.3 k | 4-8 | 2 | true fire box, six curls with a spiral, petals on the platform | tooling, lichen |
| 11 | **Handrail**: 42.7 pipe, 34 posts, 16 sides, bends of radius 80, weld beads, plates with 4 bolts, white paint over grey over rust | 2.5 k / 0.8 k / 0.2 k | | no 1 m the same as another | bends, welds, bolts | chips, runs |
| 12 | **Inscribed stones**: memorial as a natural slab on a rough base block, title cut 6-8 mm; Kōshin letters cut; Jizō with modelled nose, lids, hands, robe folds, all worn; bib as cloth with a hem | 1.5 k + 1.2 k + 2 x 3 k; LOD1 a third | 3-10 | | letters over 5 mm deep, faces | small letters, lichen |
| 13 | **Plaque**: cast plate, raised rim, real readable text, four domed screws, green runs under it | 0.4 k | 3 | 1 | rim, screws, title | small letters in normal map |

**Smoothness targets** (0 to 1): dry weathered wood 0.10-0.18, hand-worn wood 0.40-0.50, granite 0.12-0.20, trodden granite 0.35-0.45, moss 0.03-0.06, green copper 0.18-0.25, brown copper 0.38-0.48, worn brass 0.55-0.70, old lacquer 0.45-0.55, vermilion 0.20-0.30, galvanised or painted pipe 0.35-0.50, rust 0.08, concrete 0.10-0.18, algae film on concrete 0.25-0.35.
**Growth rules.** Moss only in joints, at step ends, on north and shaded tops, on the lowest 0.15-0.3 m; its edge is 3-10 mm thick and rounded (normal map; relief as mesh on six places near the steps). Lichen: four kinds (grey-green skin, white crust with a darker middle, mustard dots under 10 mm, dark film), 3-60 mm, 70 % under 15 mm, on weather sides only. Algae where water runs. Runs start at an edge, a joint or a plug, never in the open.
**Light.** Lamps, strengths and places stay. The lit paper must keep its writing: letters at most a third of the paper's brightness, hoops black, upper and lower fifth 40-60 % of the middle, nothing at full white before the filter.

**For the lead to decide**
1. *Who owns what:* the wall's black railing is made in `streets_small.guard_pipe` (yard / walls), the 献灯 lamps in `light_build.votive` (poles). Proposal: railing to `walls`, lamps to `shrine`, one owner each.
2. *Guardian stones and stone fence do not exist.* The real place has both. Proposal: a pair of guardian stones 1.2 m high with base at local x +-2.05, y -1.25 (free of the 1.6 m way; the three wayside stones stay), 2 x 4 k triangles, not in round 1; no stone fence (the house stands 0.5 m from the steps). New colliders and a decision are needed for the pair.
3. *Text.* Memorial: only the neutral old title 紀念碑, no names, no war text. Plaque: 愛宕神社 and two factual sentences about the rampart 大構. Both need a yes; stickers need invented names in `NAMES.md`.
4. *A second handrail* on the left cheek, as at the real place? It narrows nothing (it stands on the wall).
5. *Collider split* (new mesh, old collider), LODs for a lightmapped chunk, and the mask map in the shared shader. *Memory* of +6.5 MB, well over an even share of the thread's +60 MB for 16 families.
6. *Steepness* 45.7 deg stays (map), but the reviewers should know: the real flight looks much flatter in the photographs.

## 6. Sceptic's checklist

Pictures wanted (studio, then engine), day / evening / night: hall front at 5 m and 1.5 m; under the eave looking up; hall from the side and behind; steps from the foot, from the 12th step, straight down at one nose from 0.5 m; torii joint from below; each stone at 1.5 and 0.5 m; box and bell at 0.5 m; wall at 0.5, 1.5, 5, 25 m along it; both wall ends; plus `gr_shrine_gate`, `gr_shrine_steps`, `st_mound_wall`, `gr_mound_foot`, `spawn_mound`.

1. From the foot of the steps (25 m): do torii and roof read as such by outline alone, without colour?
2. Can you point at post, bearing block, arm, purlin, rafter, plank, eave board and copper, eight different things, in one picture from 1.5 m?
3. Does every post stand on a stone, every rafter end on a beam, every beam end somewhere sensible? Any floating or passing-through part?
4. Are there at least 20 rafters in front, and can you see planks between them?
5. Do you see the step of each copper course at the eave from 5 m by day?
6. Is the porch post clearly paler than the wall behind it, and its foot darker?
7. Do two different things in the evening picture shine differently (rail, bell, trodden step, copper)?
8. Can you find two identical steps, chips or cracks in the flight? (must be no)
9. Are the treads made of separate stones with joints that do not line up?
10. Is the middle of the tread smoother and paler than the ends, and is moss only where no shoe goes?
11. Is there moss on a vertical dry face or in the sun? (must be no)
12. Do chisel marks show in grazing light at 0.5 m, and do they run in rows?
13. Do lichens come in several kinds and sizes, most of them smaller than a coin?
14. Are the paper strips folded and joined, and do no two neighbours match?
15. Can you follow one strand of the torii rope round the rope, and see how it is tied?
16. Is the lantern text readable at 5 m in evening and night, raw and through the filter?
17. Can you say where the lantern's electricity comes from?
18. Is the bell metal, and does the door have hinges, pull and lock?
19. Can you look through a stone lantern's fire box?
20. Does the plaque read as real sentences at 0.5 m, with nothing real named except 愛宕神社 and 岩槻?
21. Walking the 66 m of wall: is any stain, crack or board pattern seen twice within 20 m? (must be no)
22. Do the wall's groove, chamfer and plugs cast shadow in the low evening light?
23. Do dark runs on the wall start at an edge, joint, plug or pipe, every one of them?
24. Does each pipe have a dark inside, a rim and a run below it?
25. Does the end of the wall look like something a builder would have finished?
26. Does the handrail show round at 0.5 m, welds at the posts, rust below and bare metal on top?
27. Is there anything that belongs to a film set: skulls, blood, broken statues, talismans all over? (must be no)
28. Is there one sign of present-day care: patch, new board, cable, sticker, extinguisher plate?

**Measured limits:** triangles, materials and megabytes of section 5; density 512 +-15 % px/m, 1024 +-15 % on the named parts; no stretch over 1.2; no visible polygon corner on round parts at 0.5 m (16 sides under 60 mm, 24 over); weep holes at least 86, inside at least 75 mm; torii post ratio 9.5-10.8 : 1, tie beam 1.6-1.67 x spacing; rafter spacing 110-130 mm;
treads, footprints and walk widths within 5 mm of today (torii posts +25 mm); the two shrine views at most +12 % triangles (thread C's limit; WORLD.md says 5 % for a new chunk, so the lead confirms), all other fixed views +2 %, no view more draw calls than now; if it does not fit, the back and roof of the hall lose first; lit paper letters to paper at least 1 : 3; `winding.py` clean; no LOD jump seen when walking up the steps.
