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
