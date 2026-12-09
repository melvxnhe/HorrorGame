# Nature owner, asset upgrade U1, round 1 (2026-12-09)

Brief: PLAN.md (U1), RESEARCH.md 3.4 and section 5 item 13 (weeds at junctions) and "+ Trees". All procedural and our own:
**no downloads** this round (the Poly Haven weed plants of RESEARCH 4.1 were not needed; the WeedAtlas is drawn per species).
Rebuild: `/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py` (about 25 s, deterministic: textures and JSON
byte-identical on a re-run, checked by md5). The build now asserts kit pieces <= 8 k, chunks <= 300 k, nature chunks <= 600 k.

## What changed

**A. Trees (nature_lib.py: `branch`, `octa`, `leaf_clump`, `_sample_clumps`, `_attach`, new `tree_broadleaf`, `tree_ginkgo`,
`tree_shrub`, `tree_juniper`, `tree_pine`).** The old crowns were one lumpy shell of cards around an opaque dark blob. Now:
- Skeleton: trunk with root flare (8 sides) forks into 4-7 scaffold limbs (species angles), each with a second-order fork; every
  leaf clump gets its own bowed branch from the nearest limb point, so branch structure shows under and inside the crown.
- Crowns are 20-38 leaf clumps kept at least 1.15 x radius apart (sky gaps, scalloped silhouette). A clump = 13-22 spray cards
  radiating from its centre (twig base inwards) + an 8-tri dark core; custom normals blend crown- and clump-outward (clumps
  shade as volumes), inner "shade clumps" near the scaffolds keep the crown centre from going see-through.
- Species: zelkova (6-7 steep scaffolds, vase), round (camphor/oak dome), cherry (low fork, 4-5 wide gnarled limbs, flat
  umbrella, drooping outer clumps), ginkgo (central leader to 0.94 H, golden-angle laterals, spur clusters, crown narrowing to
  the top), pine niwaki (leaning S-trunk 0.17 m at the foot, 7 pads + head on near-horizontal limbs that fork under each pad,
  dark flat underside, horizontal needle brushes on top, a rim of outward-leaning brushes), Kaizuka juniper (5-lobe twisting
  core, flame-tuft cards on 7 spirals following the twist), shrub (7-11 clumps on a dome, bare stems below).
- Mound wood (Nature_MoundTrees, detail 0.5): same generator, 80 % of the clumps, 15 cards each: still a dense dark mass
  over the pale wall (W§8) but with real branch silhouettes at its edges. Trunk collider records (`baked_trunks`) unchanged.
- Leaf atlas redrawn (2048, 1024 per quadrant): broadleaf = twig sprays with ovate leaves in two layers and sky gaps (was a
  round leaf disc); juniper = three twisted flame tufts; pine = needle brushes on six horizontal twigs; ginkgo = fan leaves on
  spurs. PlantAtlas grass/weed quadrants: clumped blades fanning from narrow bases, foxtails, fleabane; bamboo/willow unchanged
  in design (redrawn at 2048).

**B. August weeds and dirt (nature_ground.py: `weed_clump`, `ground_card`, `ground_z`, new `build_weeds`).**
New `IW_Nature_WeedAtlas` (2048 x 1024, 8 cells): crabgrass (メヒシバ), foxtail (エノコログサ), fleabane (ヒメジョオン), mugwort
(ヨモギ), dokudami (ドクダミ), rosette top view (plantain/clover), moss patch top view, dry grass. A clump = 2 crossed upright
cards of one species (species by height) + 1-2 cards splayed 35-55° outwards (away from the wall) + sometimes a flat rosette or
moss card; heights 0.08-0.6 m, groups of 1-3 clumps. Placed inside Nature_Weeds from the layout (no layout edit):
| Edge | groups | spacing |
|---|---|---|
| layout walls (block / low_stone both faces, under chain-link / steel fences) | 207 | 1.0-2.6 m |
| front-yard block walls of the buildings owner (mirrored from buildings.py `front_yard`, street face) | 276 | 1.0-2.8 m |
| lane edges without pavement (asphalt meets wall / lot) | 684 | 1.0-2.6 m |
| back of the pavement | 462 | 1.2-3.0 m |
| kerb foot in the gutter (raised kerbs): small tufts / moss strips in the joints | 146 + 129 moss | 1.6-4.0 m |
| utility pole bases (2-4 clumps in a ring) | 47 poles | - |
| railway fence / ballast shoulders, empty lots (as before, clumps now mixed species) | 1193 + 730 | as before |
Ground height: clumps on a raised pavement stand at its `kerb_height` (`ground_z`), else street level; cards sink 3 cm.
Layout kit `Tree_Weeds` / `Tree_GrassPatch` use the same clumps (24 / 26 clumps per patch).

**C. Hedge (`Tree_Hedge`).** Dark inner mass set 0.11 m back, both clipped faces built of 7 x 7 overlapping small spray
cards at jittered depth with a slight belly, an uneven top (28 cards), 5 August shoots above the clipped line, bare stems in a
10 cm dark gap at the foot. Still a 1 m tiling segment along local X (no hedge items in layout v3).

**D. Mound / shrine ground (nature_mound.py: `_terrain_mesh`, `ground_material`).** The terrain CDT now has a constrained
3 m circle around the shrine: gravel forecourt (`IW_Nature_Gravel`) with a clean round edge and 28 edging stones (open at the
stair top); worn bare earth (`IW_Nature_Soil`) along the steps and around the memorial (noisy edge); moss carpet
(`IW_Nature_MossGround`) on north-facing slopes and in noise patches; leaf litter elsewhere (faces: litter 2589, moss 148,
soil 52, gravel 84).

## Triangles (before -> after)

| Piece / chunk | before | after | instances (layout) |
|---|---|---|---|
| Tree_JuniperColumn | 820 | 1 214 | 5 |
| Tree_PineNiwaki | 632 | 1 968 | 8 |
| Tree_Ginkgo | 2 536 | 3 960 | 1 |
| Tree_Cherry | 1 992 | 4 056 | 2 |
| Tree_Broadleaf_0 / _1 | 2 304 / 2 304 | 5 148 / 5 172 | 0 (all broadleaf are baked on the mound) |
| Tree_Shrub | 340 | 740 | 0 (baked) |
| Tree_Hedge | 162 | 578 | 0 |
| Tree_Weeds / Tree_GrassPatch | 112 / 128 | 340 / 328 | 68 / 12 |
| Tree_WeepingWillow, Tree_Bamboo, Tree_Potted_* | unchanged | unchanged | 1, 0, 87 |
| Nature_Mound | 3 889 | 4 195 | chunk |
| Nature_MoundTrees | 71 032 | 128 030 | chunk |
| Nature_Ground | 7 636 | 7 636 | chunk |
| Nature_Weeds | 23 944 | 77 194 | chunk |
| **chunks total** | **106 501** | **217 055** | |
Instanced kit in the world: about 41 k before -> about 78 k after. Nature total about 148 k -> about 295 k (world budget 4.5 M).

## Albedo means (alpha > 0.5 texels, Rec.709 luma of the sRGB values)

| Texture | old | new | change |
|---|---|---|---|
| LeafAtlas broadleaf / juniper / pine / ginkgo | 0.201 / 0.237 / 0.180 / 0.309 | 0.201 / 0.237 / 0.180 / 0.309 | 0 % (calibrated per quadrant, `calibrate()`) |
| PlantAtlas grass / weeds / bamboo / willow | 0.325 / 0.331 / 0.319 / 0.376 | 0.325 / 0.331 / 0.319 / 0.376 | 0 % |
| WeedAtlas (new; ground cover) | - | 0.307 overall (cells 0.25-0.38) | -7 % vs PlantAtlas weeds 0.331 |
| MossGround (new; replaces part of LeafLitter) | LeafLitter 0.195 | 0.195 | 0 % |
| Gravel (new, 28 m² forecourt) | LeafLitter 0.195 | 0.492 x tint 0.8 = about 0.39 | new small surface |
| FoliageDense, LeafLitter, Soil, DirtGrass, Bark, Stone, RetainingWall | | byte-identical | 0 % |
Atlas coverage changed (broadleaf card 0.47 -> 0.48, juniper 0.61 -> 0.26, ginkgo 0.44 -> 0.24): crowns now show sky through
gaps instead of the dark core; the leaf colour itself is unchanged, so lit foliage keeps its brightness.

## New materials (Tools/world/materials/nature.json, now 24 entries)

`IW_Nature_WeedAtlas` (cutout), `IW_Nature_Gravel` (tint 0.8), `IW_Nature_MossGround` (tiling 0.5). Textures
`Assets/Iwatsuki/Art/Textures/Nature_WeedAtlas/` (2048 x 1024), `Nature_Gravel/`, `Nature_MossGround/` (1024).
LeafAtlas and PlantAtlas are now 2048 x 2048 (were 1024).

## Renders (Captures/world/upgrade/, Cycles 960 x 540, eye 1.6 m, FOV 60, dusk light of preview.py; not the look check)

`nature_<view>_before.png` / `_after.png` for: cherry (7 m, against the sky), broadleaf (14-17 m), garden (pine niwaki,
juniper, shrub at 4.6-6.6 m), hedge (3 m), weeds (kit patches at 2.6-3 m), wallbase (b_mlse_05 front wall, 2.3 m),
wallbase2 (origin juniper house), mound (spawn "mound"), ground (shrine forecourt, Nature_Mound only), kit (sheet).
Script: `Tools/world/blender/nature_u1_preview.py kit|world|ground <tag>`. World views load the nature and buildings chunks
only; the streets FBX in this checkout are LFS pointers, so roads are grey stand-ins and there are no kerbs/walls of the streets
owner in the shots. `nature_mound_before.png` may have been rendered with the new atlases on the old meshes (the texture
rebuild ran while that render was in progress); the crown geometry in it is the old one.

## Gaps / known issues

- Kerb-foot and gutter tufts use the layout road widths, not the streets owner's final kerb / L-gutter geometry (not built in
  this checkout); if the U1 gutter apron is raised above 0, the 12 mm moss cards could sit under it. Check in the integrated
  preview.
- Front-yard wall lines mirror `buildings.py front_yard` (wall centre at local y = -D/2 - yard_depth + 0.25); if the buildings
  owner moves the wall in U1, re-run nature_build.py. Gate / parking openings are not mirrored (a few tufts stand in them).
- Juniper reads a bit like a narrow cypress at distance; the Kaizuka flame tufts could be bigger and more twisted.
- Ginkgo crown is open (young-tree look) for an 1896 tree; the old ginkgo wants denser spur clumps and a heavier lower crown.
- Bamboo and willow are unchanged in geometry (lower priority this round).
- No wind animation, no seasonal variation, no normal maps for the cards.

## Notes for Unity (unity owner)

- New cutout material `IW_Nature_WeedAtlas`: same import as the other atlases (alphaIsTransparency, mipMapsPreserveCoverage,
  cutoff 0.5). The 2048 atlases want `maxTextureSize` 2048.
- Ground cards (moss, rosettes) are one-sided, 12 mm above the ground: no collider (chunk name contains "weed").
- Kit pieces are still one mesh each; colliders stay as now (trunk capsules by kind, `baked_trunks` unchanged).
- Tree crowns have many more alpha-tested cards per pixel than before: check overdraw / frame time on the mound view on Windows.
- Suggest Nature_MoundTrees and Nature_Weeds on light probes (not lightmapped), Nature_Mound lightmap-static as before.

# Round 2 (2026-12-09): review SHOULDs Nature 1-3, bamboo and willow, weeds against the real streets world

Rebuild unchanged: `/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py` (about 25 s, no errors, all budget
asserts pass; textures and both JSON byte-identical on a second run, checked by md5). No downloads; everything procedural.

## What changed

**Nature 3 - weeds kept out of parked cars (nature_ground.py: new `car_footprints`, `Site`, `_placed`).** At build time the weeds
read the layout `props` (Prop_KeiCar / Prop_Minivan / Prop_Car*, position and facing as the layout creator leaves them, so nudges
are followed; an optional per-instance `pos` / `facing` / `offset` in Prop_Instances.json is honoured too), the FBX per prop id
from `Prop_Instances.json` and its box from `Prop_Colliders.json` (`size` x / z, `center` offset). A weed is refused inside the box
+ 0.2 m + 0.5 x clump height (so a 0.6 m foxtail keeps 0.5 m away). The same test, with 4 cm + 0.3 x height, keeps weeds out of
vending / pay machines, gas cylinders, water heaters, AC units, planters, the post box and garbage nets. A refused weed is still
built into a scratch mesh, so the random sequence (and every other weed) does not change when a car moves. Result: 120 weed
pieces skipped for cars, 22 for solid props; check: 0 of 60 cars has any weed vertex above 0.1 m inside its body box.

**Integration 5 - weeds against the streets world now in the tree.** Measured first (round-1 weeds against the real
`Streets_*`, `Bldg_*`, `Nature_Ground`, `Nature_Mound` meshes): 3 553 pieces
floated 5-8 cm (the streets ground base lies at -0.08, the lot ground at -0.06, the lanes at -0.03; round 1 assumed 0), about 700 were buried: kerb and pavement-edge weeds 0.08-0.15 m (kerb tufts and pavement-edge weeds at z 0 inside the 0.15 m kerb / pavement), 326 stood inside block walls
(about 326, 0.6-1.5 m under the coping). Now every weed goes through `Site.fix`: ray cast down onto the highest upward surface of those
chunks within -0.6 / +0.45 m of the layout guess (not wires, lamps, paint, decals, `detail` parts); an upward ray from just above
that ground that meets the back of a face means "inside a solid" (wall, pole, building): wall-foot weeds step out along their
`away` direction (up to 0.32 m) until clear, others are dropped; a ground more than 0.2 m below the guess is an open catch-basin
pit (dropped). Totals: 5 208 snapped, 114 moved out of a wall face, 214 dropped inside solids. Kerb tufts and moss now sit on the
L-gutter apron against the kerb face (road edge - 0.035 m; round 1 put them 5 cm inside the kerb block); kerb-less edges grow
beyond the 0.36 m covered U-gutter (+0.42 m) plus a few small tufts in the asphalt / U-wall joint (`edge_joint`),
instead of on the gutter lids. Kerb tufts a little denser (one group per 1.2-3.2 m, 35 % moss strips). The build imports the
world FBX (about 2 s); without the streets FBX (LFS pointers) the site only does the footprint test.
Note for the lead: `nature_build.py` must run after the streets / buildings chunks and after the layout creator's car nudges.

**Nature 1 - Kaizuka juniper (nature_lib.py: `tree_juniper`, new `bent_card`, `_rot`; nature_textures.py: new `_flame`,
`q_juniper`).** The juniper quadrant of the LeafAtlas now holds two flame tufts in half-width cells (`JUNIPER_TUFT` rects): a
twisting tongue with a lobed, irregular outline and 2-3 side tongues, fine scale sprigs, a darker throat and centre. The column
is a dark lobed twisting core (set back to 0.78 R) carrying about 150 tufts (estimated from the spiral step; round 1 had flat card pairs) on 9 spirals
that follow the twist. A tuft (0.40-0.58 m high, 0.25-0.4 m wide at the foot, smaller towards the top) = 3 bent cards crossed
30-50 degrees apart about the tuft axis, each in two segments whose upper half curls further round the twist (row sides rotated
0.2-0.45 rad), from either tongue and either mirror (4 shapes), plus a dark inner card behind the tuft whose normal points down
and inwards, so the gaps between tufts read dark, not as sky or cardboard. Four tufts form the twisting tip.
`bent_card` writes explicit triangles with the same diagonal on the front and back sheet: a twisted quad is not planar, and two
sheets split along different diagonals cross each other by centimetres (this showed as self-shadowed cards with bright bars in
the Cycles preview, and would z-fight / shadow-acne in Unity).

**Nature 2 - the 1896 ginkgo (`tree_ginkgo`, new `tube_mod`, `chichi`).** Trunk radius 0.045 H + 0.05 (about 0.9 m at 19 m; 1.75 x that at the foot), built by `tube_mod`: 18 sides, rings every 0.35 m up to 7 m, 14 burls (gaussian bumps 14-32 % of the
radius), bark fluting, five root buttresses at the foot. Chichi (乳, the hanging woody growths of old ginkgos): 3 under each of the
three heavy low limbs and 4 on the trunk at 2-5.5 m. Three heavy low limbs at 3-5 m run out almost level and then rise, each with
two leafy sub-limbs. Ascending laterals in golden-angle order from 0.30 H with spur clumps along their whole
length (from 18 % of the length on the lower two thirds, every 1.15 m; round 1 had two clumps per limb), clump radius about 1.2 m,
8 inner shade clumps along the leader. 11 cards per clump. Model 18.96 m high, crown radius 7.87 m (the widest reach is the low limbs).

**Bamboo (`tree_bamboo`; `q_bamboo` redrawn).** The PlantAtlas bamboo cell is now a hanging spray (twig from the top centre,
twiglets ending in drooping palmate fans of narrow leaves, all inside the cell; round 1 clipped at the cell edge). Culms rise
from a tight clump and arch out (mixed heights, more splay); from 45 % of the height branch pairs leave the nodes alternating
sides, rise and droop, with sprays hanging at the bend and at the tip; sprays on the whip tips; dead stubs at the foot. The
foliage sits in tiers along the culms instead of a cloud of random cards. Mound bamboo (21 baked, detail 0.5): 9 culms, about 1.3 k tris each.

**Weeping willow (`tree_willow`).** Leaning trunk forking at 0.34 H into 4-5 ascending scaffolds that arch over, second-order arcs
out and down; 360 pendulous strands hang from the arching upper parts as curtains, each a 3-segment bent card (out from the
twig, then nearly plumb, slight sway) carrying a quarter-width sub-rect of the strand cell (0.13-0.22 m wide), 30 % crossed by a
second card. The opaque blob crown and its core are
gone (airy crown, sky between the curtains).

Not done: the cherry / broadleaf limb kinks (NIT 4), hedge and pine untouched.

## Triangles (round 1 -> round 2)

| Piece / chunk | round 1 | round 2 | instances (layout) |
|---|---|---|---|
| Tree_JuniperColumn | 1 214 | 4 538 | 5 |
| Tree_Ginkgo | 3 960 | 7 792 | 1 |
| Tree_WeepingWillow | 1 564 | 6 236 | 1 |
| Tree_Bamboo | 2 128 | 5 616 | 0 (all 21 baked on the mound) |
| other kit pieces | unchanged | unchanged | |
| Nature_Mound | 4 195 | 4 195 | chunk |
| Nature_MoundTrees | 128 030 | 140 386 | chunk (bamboo) |
| Nature_Ground | 7 636 | 7 636 | chunk |
| Nature_Weeds | 77 194 | 79 298 | chunk |
| **chunks total** | **217 055** | **231 515** | budget 600 k |
Instanced kit in the world: about 78 k -> about 103 k (+16.6 k junipers, +3.8 k ginkgo, +4.7 k willow). Nature total about
295 k -> about 335 k (world budget 4.5 M). Every kit piece <= 8 k (ginkgo 7 792 is the largest).

## Albedo means (alpha > 0.5 texels, Rec.709 luma, `calibrate()` per quadrant)

| Texture cell | round 1 | round 2 | coverage r1 -> r2 |
|---|---|---|---|
| LeafAtlas q1 juniper (two flame tufts) | 0.237 | 0.237 (0 %) | 0.26 -> 0.27 |
| PlantAtlas q2 bamboo (hanging spray) | 0.319 | 0.320 (+0.3 %) | 0.24 |
| all other atlas cells, WeedAtlas, ground textures | | byte-identical | |

## Renders (Captures/world/upgrade/, Cycles 960 x 540, eye 1.6 m, FOV 60, dusk light of preview.py)

Same cameras as round 1: `nature_garden_r2.png` (pine, juniper, shrub), `nature_wallbase_r2.png`, `nature_wallbase2_r2.png`
(the origin junipers, now behind the streets owner's block wall), `nature_mound_r2.png`, `nature_kit_r2.png` (sheet).
New: `nature_juniper_r2.png` (two junipers at 2.6 / 4.2 m against the light) and `nature_juniperlit_r2.png` (same from the sun
side), `nature_ginkgo_r2.png` (22 m) and `nature_ginkgotrunk_r2.png` (trunk, low limbs and chichi from 6 m),
`nature_bamboo_r2.png` (bamboo and willow), `nature_carweeds_r2.png` / `nature_carweeds2_r2.png` (behind `pr_minivan_012` /
`008`, the cars with the most weeds in round 1), `nature_kerb_r2.png` (R122 kerb foot from the carriageway).
World views now load every Streets_* chunk and place props and vegetation with the lead's Snapper (`preview.Snapper`), so they are
the integrated check of item 5: weeds stand on the apron, lids and ground base, none floating or buried, none through a car.

## Gaps / notes

- `nature_build.py` now depends on other owners' outputs (streets and buildings chunks, layout props): run it last.
- In the lane views the strip between the U-gutter and the yard walls is the streets ground base (-0.08) and renders almost black
  at dusk; the weeds there are correctly on it but barely visible (streets owner's surface, not changed).
- Ginkgo crown spread: check against the review target in the integrated view; the kit is scaled by the layout height in Unity.
- The juniper column has about 4 x the alpha cards of round 1 (5 instances): check overdraw on Windows at the origin lane.
