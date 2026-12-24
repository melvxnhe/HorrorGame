# V4 plants: result of graphics round 1

Branch `fr/v4`. Pictures: `/home/user/fr_work/graphics/r1/V4/before/*.jpg` and `after/*.jpg` (960 x 540, game camera and filter, same views). The
"after" pictures have a QUICK bake (1 texel per metre, one bounce) and test probes that a scratch tool moved out of plants and walls, because V2's
probes were not in this branch: judge the plants in them, not ground shadows, lamp pools (blocky edges on the road come from that bake) or the railway fence.
Evening pictures of the rail verge, kudzu under the lamp, lane lot and willow are from the last state; all others (and all night and day ones) were taken before two small last changes
(low belt without shadow, shaded leaves a little more olive).

## Built

| Change | What | Where |
|---|---|---|
| GR-4 | Shader `IW/Foliage`: wrapped diffuse 0.4, light through the leaf 0.7 (sun, Mixed lamps, probes from the far side), one card for both sides, hue and value drift over 8-30 m, slow wind (4-5 cm sway, 1 cm flutter that ends 24 m from the eye), Meta and shadow pass, lightmap and shadowmask work. Wind only in the running game, never in captures | `Assets/Iwatsuki/Shaders/IwFoliage.shader`, `Scripts/IwWind.cs` |
| GR-5 | Trees grown from a skeleton: limbs, leaf pads with gaps to the sky, loose rim twigs, bare twigs, normals bent outwards. Street trees: zelkova, dogwood, cherry, young ginkgo, crape myrtle. Camphor, oak and zelkova on the mound. LOD1 for all (up to 30 % of LOD0) | `nature_trees.py`, `nature_kit.py`, `nature_fill.py` |
| GR-5 | Leaf atlases keep their coverage in the mips; mound trees and weeds take light probes through a proxy volume per cell instead of lightmaps | `.meta` of 7 atlases, `IwWorldBuilder.Plants.cs` |
| GR-6 | Planter: two dwarf azaleas of different size over the rim, a gap with soil and dry leaves, three weeds, chipped corner, dirt line at the foot. Collision box as before | `streets_kit.py` `planter()` |
| GR-8 | `Nature_WeedsVerge`: belt on both sides of both railway fences, tall clumps (horseweed, goldenrod not yet in flower, susuki) that stand over the boards, kudzu over the fence in five places | `nature_verge.py` |
| GR-12 | Mound: relief of 12 cm, worn steps with moss and leaves in the corners, roots, half-sunk stones, bamboo grass, ferns, aoki, yatsude, palms, ivy over the wall, a rope beside the steps; the foot of the open slopes is closed with bamboo grass | `nature_mound.py`, `nature_wild_textures.py` (new own atlas) |
| GR-15 | Five junipers of their own height and width, three hedge pieces that overlap (no joints), two shrubs; empty lots: tall growth at the back, patches, a trodden diagonal path | `nature_kit.py`, `nature_verge.py` |

The knee-high belt of the verge is its own object, `Nature_WeedsLow`, without shadow (FR-199, to save 5,000-8,000 triangles in the shadow pass).

Dropped or left to others: uneven boards, gaps in the fence and the ballast shoulder of GR-8 (V3's files, see Asks).

## Numbers

Triangles and draws in the frustum with LOD, without occlusion (evening scene, all renderers; shadow = casters within 40 m). Counted by a scratch tool in the
Editor, not by `render_census.sh` (needs a player build): run the census after the merge.

| View | Triangles | Draws | Shadow casters |
|---|---|---|---|
| spawn_plaza | 2798k -> 2481k (-11 %) | 13607 -> 13172 (-3 %) | 259k -> 220k (-15 %) |
| spawn_mound | 523k -> 505k (-3 %) | 1724 -> 1738 (+1 %) | 429k -> 403k (-6 %) |
| walk_010 | 1345k -> 1222k (-9 %) | 5629 -> 5460 (-3 %) | 523k -> 489k (-7 %) |
| walk_004 | 746k -> 697k (-7 %) | 2683 -> 2666 (-1 %) | 414k -> 386k (-7 %) |
| walk_005 | 525k -> 507k (-4 %) | 1752 -> 1766 (+1 %) | 414k -> 389k (-6 %) |
| walk2_007 | 639k -> 600k (-6 %) | 2236 -> 2228 (-0 %) | 333k -> 280k (-16 %) |
| gr_plaza_trees | 162k -> 145k (-11 %) | 490 -> 485 (-1 %) | 278k -> 235k (-15 %) |
| gr_willow | 2057k -> 1859k (-10 %) | 9259 -> 9079 (-2 %) | 274k -> 231k (-16 %) |
| gr_rail_verge | 372k -> 362k (-3 %) | 895 -> 909 (+2 %) | 412k -> 387k (-6 %) |
| gr_shrine_steps | 258k -> 256k (-1 %) | 340 -> 352 (+4 %) | 575k -> 536k (-7 %) |
| gr_shrine_gate | 251k -> 250k (-0 %) | 294 -> 306 (+4 %) | 554k -> 517k (-7 %) |
| gr_mound_foot | 1939k -> 1758k (-9 %) | 9071 -> 8748 (-4 %) | 414k -> 387k (-7 %) |
| gr_junipers | 2010k -> 1783k (-11 %) | 9804 -> 9340 (-5 %) | 491k -> 433k (-12 %) |
| gr_lane_lot | 525k -> 500k (-5 %) | 992 -> 983 (-1 %) | 595k -> 551k (-7 %) |

Pieces LOD0 (old -> new): zelkova 5854 -> 4288, dogwood 5262 -> 2546, crape myrtle 5550 -> 1822, big ginkgo 7792 -> 4824, willow 7670 -> 6068, juniper 4538 -> 2518, hedge
578 -> 444, shrub 740 -> 1086. Nature chunks together 355,941 -> 313,893, the new verge (21,776) included. One new texture (2048 x 1024).

## The integrator must run

1. After the merge of V3 (`nature_ground.py`): `/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py` (textures, registry, Tree_* kit, Nature_* chunks; about 1 minute
   without the textures, 1.6 GB) and `Tools/world/blender/streets_kit.py` (`Prop_Planter.fbx`). New files: `Nature_WeedsVerge.fbx`, `Tree_JuniperColumn_B..E`, `Tree_Shrub_B`,
   `Tree_Hedge_B/_C`, `Tree_StreetTree_D/_E`, `IW_Nature_WildAtlas.mat`, `IW_Tree_WoodLeafAtlas.mat`; commit them with the `.meta` files Unity makes.
2. `IwWorldBuilder.BuildAllBatch`, the three bakes, `PatchPerfBatch`, `OcclusionBatch` (new chunk and new cells), then `IwWorldValidate`.
3. Merge notes: `IwWorldBuilder.cs` gets one line `SetPlantLight(name, inst);` after `SetChunkPerf(name, inst);` (V3 changes the line above it); `IwMaterialBuilder.cs` one line
   (`doubleSidedGI` for this shader); `IwWorldConfig.cs` one word (`"weedslow"` in `FlatTokens`). `Assets/Iwatsuki/Shaders.meta` is byte-identical to V1's and V3's.

## Checks

- Compile check 12 x ok; `check_secrets.py` OK; `check_walkable.py` PASS (18 waived narrow places, none new); `check_lanes.py` PASS; `validate_layout.py` OK; `streets_kit.py --check` PASS.
- World build evening, night and day: 0 FAIL. `IwWorldValidate`: routes, ground and boundaries PASS; 3 FAIL "occlusion data: none", expected until `OcclusionBatch` has run (step 2).
- Collision: hedges, pots, pines and planter as before, junipers by trunk capsule, shrub box smaller (1.9 instead of 3.6 m, FR-197). Occlusion flags unchanged. Only leaf and moss cards lie on
  the shrine way; the verge keeps 3.95 m from the rail axis.
- NOT done: render census, a full bake, a run in the player (so the wind and its effect on the grain have been checked by numbers only, nobody has seen them move), occlusion with the new cells.

## The dark railway fence in the "after" pictures

In `gr_rail_verge` the board fence beside lamp R02 has 17 (red channel, of 255) after against 33 before; the road in front is equal (29). Four quick bakes with the same settings: with the verge 17.2, verge
without shadow 17.2, no verge 17.0, no foliage at all (1887 renderers off) 17.3. So the plants do not darken it. What is left is the quick bake (1 instead of 1.5 texels per metre, 1 instead of 2
bounces); which of the two was not tested. After the full bake the fence must be back at about 30 in this view: please look.

## Not happy with

- Final light not seen: every "after" picture uses the quick bake and my test probes, not V2's.
- Crape myrtle blossom shows less than before; the verge is nearly black away from the lamps.

## Disturbance of other runs

The machine is at its 14 GB limit with two Unity runs, the integrator's Unity and a bake. Three kernel kills fell together with my work: 04:16 (my own Unity run, my Blender run was the cause),
04:34 and 07:03 (each time a light baker, V2's runs ended with rc 137 at 04:36 and 07:07) while a script of mine was running with little memory free; probably my part in it. Since then my scripts wait for free
memory. If V2 reports a lost bake at these times, that is the reason.

## Lines for the tracking files

- LIGHTING.md: "Plants: IW/Foliage. Kit plants take the scene's probes; the chunks Nature_MoundTrees, Nature_Weeds and Nature_WeedsVerge take them through one
  LightProbeProxyVolume per cell (16 x 4 x 16, set by `IwWorldBuilder.Plants.cs`). They cast baked shadow but have no lightmap. A probe inside a crown is dark on purpose; a probe inside a
  trunk, wall or the mound makes the plants around it black."
- CREDITS.md: "Nature_WildAtlas (kudzu, goldenrod, horseweed, susuki, bamboo grass, fern, aoki, yatsude, palm): own drawing, `Tools/world/textures/nature_wild_textures.py`". No
  external file was used.
- DECISIONS: FR-190..FR-199 are in the FR table.
- HANDOVER: "Leaves: vertex colour R openness, G 1 - wind, B 1 - yellowing; `nature_trees.soften()` writes R and the bent normals. A generator that drops vertex colours still works (white)."

## Asks

- V2: nothing open. `IwWorldBuilder.Probes.cs` (read in your worktree, not run with these plants) already stands the plant rings on the soil of the mound and drops probes in solids.
- V3: (a) `nature_ground._build_weeds`, lots: skip tufts with `NL.poly_dist(q, nature_verge.lot_path(lot)) < 0.42`, then the trodden path is really free. (b) GR-8 fence: uneven and
  leaning boards, three gaps with a missing board, posts 2 cm off, 25 cm ballast shoulder. (c) `IW_Nature_Stone` steps look clean next to the moss.
- Lead: `wlib.split_cells` drops vertex colours; `nature_lib` wraps it (`_split_cells_with_colours`). It belongs into `wlib`.
- Lead: `Nature_Mound` is one mesh with stone and leaf litter, so its collider sounds like paving everywhere (WARN "mixes footstep surfaces", was so before).
