# Nature owner, fill pass U2

## Round 1 (2026-12-09)

All procedural and our own; no downloads. Code: `Tools/world/blender/nature_fill.py` (new generators),
`nature_kit.py` (`KIT_U2`, LOD export), `nature_ground.py` (yard / garden decals, tilled ridges), `nature_lib.py` (materials,
`GARDEN` UV rects, `KIND_TO_KIT`, optional `trunk_r` of `tree_broadleaf`), `nature_build.py --u2` (partial rebuild),
`Tools/world/textures/nature_fill_textures.py` (called by `nature_textures.main()`), previews `nature_u2_preview.py`.

Rebuild of only the U2 parts (used this round, about 8 s; leaves Mound / MoundTrees / Weeds alone because other owners' chunks
are mid-edit): `/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py --u2`. The full `nature_build.py` builds the
same pieces too (the lead's final rebuild order is unchanged). Deterministic (string seeds).

### Pieces (Assets/Iwatsuki/Art/Kit/, origin = footprint centre on the ground, front = Blender -Y)

| Piece | kind (variant % n) | LOD0 tris | LOD1 | model h (m) | what |
|---|---|---|---|---|---|
| Tree_FlowerBed | flower_bed (0) | 134 | - | 0.636 | 1 m bed in a brick edging (both long sides, open ends: tiles), marigold front, petunia, salvia back, top-view bloom cards |
| Tree_FlowerBed_B | flower_bed (1) | 118 | - | 0.536 | 1 m informal strip on a soil mound (fence / wall foot), no edging |
| Tree_GreenCurtain | green_curtain (0) | 368 | - | 2.432 | morning glory on a 10 cm green net, 1.8 m, 2 orange planters, 2 green poles + bar |
| Tree_GreenCurtain_B | green_curtain (1) | 396 | - | 2.408 | goya (fruit, yellow flowers), styrofoam planters |
| Tree_CropRow | crop_row (0) | 296 | - | 1.851 | 3 m, tomatoes in 2 rows on an A-frame of garden poles |
| Tree_CropRow_B | crop_row (1) | 140 | - | 1.000 | 3 m, 5 eggplants on stakes |
| Tree_CropRow_C | crop_row (2) | 304 | - | 2.182 | 3 m, cucumbers on a net between 3 poles |
| Tree_CropRow_Taro | crop_row (3) | 80 | - | 1.285 | 3 m, 5 taro clumps (big leaves) |
| Tree_Sunflower | sunflower | 522 | - | 2.041 | 3-5 stalks, leaves, heads nodding to -Y (single-sided head card + green cone back) |
| Tree_TallWeeds | tall_weeds | 382 | - | 0.972 | horseweed / tall grass cards + U1 WeedAtlas clumps, radius 1 m |
| Tree_StreetTree | street_tree (0) | 5 854 | 858 (14.7 %) | 8.222 | young zelkova (U1 branch + clump generator, trunk r 0.13) in a 1.2 m cast-iron grate |
| Tree_StreetTree_B | street_tree (1) | 5 262 | 778 (14.8 %) | 5.058 | dogwood-like round crown, trunk r 0.09, same grate |
| Tree_VineWall | vine_wall | 350 | - | 2.195 | ivy patch 2 m wide on the plane y = 0 (cards at y -0.02..-0.08), woody stems, ragged top |
| Tree_GardenMix / _B | garden_mix | 878 / 878 | - | 1.178 / 0.953 | shrub, 3 garden rocks, flowers in front, grass tufts, moss / rosette ground cards |
| Tree_PottedCluster | potted_cluster (0) | 436 | - | 0.694 | styrofoam box of green onions + 5 pots (terracotta, cream, grey, orange, green plastic) |
| Tree_PottedCluster_B | potted_cluster (1) | 268 | - | 1.260 | styrofoam box with a staked tomato + 3 pots |
| Tree_PottedCluster_C | potted_cluster (2) | 622 | - | 0.727 | 8 items, back row on a plank stand on two blocks |

Every piece <= 3 k (street trees <= 8 k); only the street trees are over 1 k, they carry `_LOD0` / `_LOD1` objects in the FBX
(Unity LODGroup as for the cars). Instances in the current layout (v6, 139 flower_bed, 114 crop_row, 108 tall_weeds, 50 vine_wall,
41 garden_mix, 41 potted_cluster, 25 sunflower, 16 street_tree, 3 green_curtain) cost about 260 k tris at LOD0.

### How the layout should place each kind (also in `nature_baked_ids.json` kind_to_kit: `note`, `segment`, `collider`)

Uniform scale = `height / model_height`, clamped to `scale_clamp` (so a kind's footprint scales with its height).

| kind | scale_clamp | height to give | facing / position |
|---|---|---|---|
| flower_bed | 0.85-1.2 | 0.55-0.7 (B 0.45-0.6) | 1 m segment along local X (`segment` 1.0; pitch = 1.0 x scale): tile like hedge; front (-Y) to the path; facing = bearing of the side people see |
| green_curtain | 0.9-1.12 | 2.2-2.6 | net at local y = 0; put the origin 0.15-0.3 m out from the house wall, facing = the wall's outward bearing (in front of a south / west 1F window) |
| crop_row | 0.85-1.15 | piece height (1.0-2.2) | 3 m along local X (`segment` 3.0); best on a free ridge of `vegetable_ridges` (see below): pos = ridge midpoint, facing = ridge bearing + 90 |
| sunflower | 0.8-1.15 | 1.7-2.2 | clump r 0.4 m; heads face local -Y: facing about 90 (east, real) or towards the walk route; plot edges, gardens |
| tall_weeds | 0.6-1.3 | 0.6-1.25 | patch radius = scale x 1 m; cover a lot with several items 1.6-2 m apart, taller at edges / corners |
| street_tree | 0.8-1.2 | 7-9 (B 4.5-6) | origin = grate centre on the pavement / plaza; grate 1.2 m (x scale) must not touch kerbs, benches, bollards |
| vine_wall | 0.7-1.3 | 1.6-2.6 | origin on the wall foot line (wall face = local y 0), facing = the wall face's outward bearing; 2 m wide x scale |
| garden_mix | 0.8-1.25 | 0.9-1.4 | front-garden corner, radius 0.75 m x scale; front to the street |
| potted_cluster | 0.85-1.15 | piece height (0.7 / 1.26 / 0.73) | 1.3 x 0.5 m along local X, back edge (+Y, y = +0.25) against the wall, front -Y to the street |

Colliders (for the lead, `IwWorldConfig`): `NoColliderKinds` += tall_weeds, vine_wall, sunflower; `TrunkKinds` += street_tree
(capsule 0.2 m is right for the 0.26 m trunk); flower_bed, green_curtain, crop_row, garden_mix, potted_cluster keep the bounds box.
Not done in the Unity builder by me (creators do not run Unity).

### Ground (Nature_Ground.fbx)

- New lot use `yard`: `IW_Nature_Yard` (packed light grey-beige earth with worn fine gravel, sRGB mean 0.436 / luma 0.446, tile
  2 m), a 1.8 x 2.4 m poured concrete pad in a corner when the lot is > 25 m2 and the pad fits (`IW_Nature_ConcretePad`, luma 0.588),
  a stepping-stone path (5-9 stones, 0.62 m pitch) through the middle along the long side, avoiding the pad.
- `garden` (> 12 m2): base unchanged (Grass004 lawn, albedo unchanged); added a 0.45 m gravel band inside the outline
  (`IW_Nature_Gravel`, existing) and stepping stones over the lawn.
- `vegetable_plot`: ridges are now trapezoids (0.6 m foot, 0.24 m flat top, 0.18 m high, 0.9 m pitch along the longest edge) with
  hoed tops in a new `IW_Nature_SoilDry` (u along the row: hoe marks across; luma 0.220 vs Soil 0.192, only on the ridge tops = 27 %
  of the plot: lot mean +4 %, inside +-8 %). Every third ridge keeps U1's low leafy greens; the others are tilled and free.
  Their lines are written to `nature_baked_ids.json` -> `vegetable_ridges` {lot id: [{a, b ([x, z] ends), top (ridge top y), planted}]}
  so the layout can put crop_row items on them (on the current layout: 18 plots, 113 ridges).
- Decals are a separate object `Nature_Ground_decal` (no MeshCollider by the "decal" token): gravel band and pad at
  ground + 6 mm, stone tops at ground + 12 mm (6 mm over a band they cross) with a 12 mm skirt. The soft ground keeps 2 cm over
  street level. Nature_Ground 7 636 -> 17 467 tris (of which decals 8 453), on the current layout (41 yard, 34 garden, 19 vegetable
  plots). Existing big surfaces (Soil, Grass, DirtGrass, Gravel textures) are byte-identical.

### New materials (nature.json; albedo = sRGB mean / Rec.709 luma)

| Material | albedo | notes |
|---|---|---|
| IW_Nature_GardenAtlas (cutout) | per cell, luma calibrated: flowers 0.40 (marigold, petunia, bed top), sunflower head 0.50, salvia 0.32, leaves 0.30-0.36 (sunflower leaf 0.33, eggplant 0.30, tomato 0.32, cucumber 0.32, taro 0.36, tall weeds 0.33, tall grass 0.35, ivy 0.30, curtains 0.33 / 0.32), net 0.36 | 2048, 16 cells; leaves mid green (lighter than the U1 LeafAtlas broadleaf 0.20) |
| IW_Nature_Yard / ConcretePad / SoilDry | 0.436 / 0.583 / 0.211 (luma 0.446 / 0.588 / 0.220) | 1024 tiles, 2 m |
| IW_Nature_TreeGrate | 0.340 (luma 0.346) | weathered iron, soil in the slots (small and dark by nature) |
| IW_Nature_Styrofoam | 0.75 | dirty white (RESEARCH_U2 #C8C6BC) |
| IW_Nature_PotCream / PotGrey / PotOrange / PotGreen | 0.77 / 0.53 / 0.43 / 0.40 | RESEARCH_U2 1: terracotta + cream + grey dominate; no black pots |
| IW_Nature_PlantGreen / GardenPole / Brick | 0.32 / 0.38 / 0.41 | sunflower stalks and head backs / green-coated garden poles / bed edging |

### Renders (Captures/world/fill/, Cycles 960 x 540, eye 1.6 m, FOV 60; dusk = preview.py evening, day = plain sun)

`nature_garden_{dusk,day}_r1.png` (house-front stand-in wall 6.8 m away: both curtains, pot clusters, ivy, 2 x 3 bed segments,
garden mixes), `nature_gardenclose_*_r1.png` (3.6 m), `nature_crops_*_r1.png` (four crop rows, sunflowers, tall weeds at 4-11 m),
`nature_street_*_r1.png` (both street trees 8-11 m), `nature_grate_*_r1.png` (grate from 3 m), `nature_ground_*_r1.png` (test lots:
yard, garden, vegetable plot with crop rows set on its free ridges from `vegetable_ridges`). The day light comes from behind the
stand-in wall in some views (the fronts are in shade); colours read in `nature_crops_day` / `nature_street_day` / `nature_garden_day`.

Looked at and fixed this round: tomato / eggplant rows read as thin pillars (wider cards, 3 + 1 per plant), ivy stood off the
wall like a shrub (flatter, fewer outer cards), curtain vine tips raised the model height to 2.56 (lowered to 2.41-2.43), marigold /
eggplant / ivy cells too sparse (redrawn denser).

### Known gaps / next round

- Street trees use the U1 LeafAtlas (luma 0.20, as every U1 broadleaf): dark crowns in the day render; a lighter leaf cell for
  plaza trees would help brightness (round 2, with the RESEARCH_U2 plaza list: crape myrtle in bloom).
- Tomato and eggplant cells are drawn as one plant per card: from the side the rows still read a bit columnar at 4-6 m.
- Green curtain at 2.4 m; RESEARCH_U2 says nets 2.2-3.0 m: a taller variant hooked to eaves would be cheap.
- No kudzu on fences, no persimmon / fig yard tree yet (RESEARCH_U2 section 1 / 5).
- The yard texture repeats visibly at 2 m in a top-down view.
- Unity builder: new kinds' colliders (above); `vegetable_ridges` is data for the layout only.

## Round 2 (2026-12-09, review REVIEW_U2_1 "Nature")

Rebuilt with `nature_build.py --u2` (U2 textures, registry, U2 kit, Nature_Ground; 11 s) on the layout current at that moment.

| Item | Status | What |
|---|---|---|
| SHOULD 1 street-tree crowns near-black | done | New `Nature_StreetLeafAtlas` (2048, same 2 x 2 QUAD layout as the U1 LeafAtlas; `nature_fill_textures.street_leaf_atlas()`): q0 summer zelkova (fresh yellow-green) **luma 0.320**, q1 crape myrtle leaves + pink panicles **0.355**, q2 dogwood (a bit bluer) **0.310**, q3 spare zelkova 0.320 (U1 LeafAtlas broadleaf cell: 0.201). Materials `IW_Tree_StreetLeafAtlas` (cutout) and `IW_Tree_StreetFoliageCore` (FoliageDense at tint 1.0 instead of 0.85). `nature_fill.street_tree()` builds with the U1 generator as before, then `_street_leaves()` moves only its own leaf faces to the new atlas (UV shift to the variant's quadrant) and tilts their normals toward the sky (+0.7 z before normalising), so the crown underside seen from the pavement is sky-lit. U1 trees and `IW_Tree_LeafAtlas` are untouched. Crown pixel luma in the same front-lit view, old atlas vs new on the same mesh (`nature_treeAB_{day,dusk}_r2_front.png`, left old / right new): day 0.061 -> 0.093, dusk 0.029 -> 0.042 (+45-50 %) |
| SHOULD 1 crape myrtle variant | done | `Tree_StreetTree_C` (サルスベリ in pink bloom, 4.2 m model 4.69 m, crown r 2.0 m, trunk r 0.07, same 1.2 m grate): LOD0 5,550 / LOD1 778. Own kind **`crape_myrtle`** (pieces `[Tree_StreetTree_C]`, scale 0.8-1.2, collider trunk), so the existing `street_tree` variants keep their pieces; the layout places 1-3 as plaza accents |
| SHOULD 2 empty-lot weed cover | done | `Tree_TallWeeds` +8 low clumps between the tufts (382 -> 494 tris). New `Tree_TallWeeds_B` (`tall_weeds(wide=True)`): radius 1.5 m (model radius 1.76), 34 tall horseweed / grass stalks over the inner 80 %, a continuous foxtail / mugwort layer of WeedAtlas clumps on a jittered 0.42 m grid over the whole disc (0.35-0.7 m, lower to the rim), 14 low crabgrass / rosette cards at the rim; 1,068 tris, LOD1 320; model height 1.06 (A 0.97, so the layout's height / scale stays right). `tall_weeds` pieces are now `[Tree_TallWeeds, Tree_TallWeeds_B]`: half of the existing items (odd variants) become the wide mat with no layout change; with the layout's 1.6-2 m spacing the B mats overlap their neighbours. Recommended spacing 1.2-1.5 m (kind note). Budget: about 90 items in the layout -> about +36 k tris. Renders `nature_weeds_{dusk,day}_r2.png`, `nature_weeds_day_r2_front.png` (A / B alternating at 1.4 m) vs `nature_weedsold_*_r2.png` (A only at 1.8 m, the round-1 placement) |
| NICE 1 taro / eggplant fans | not done | time |
| NICE 2 end-capped flower bed | not done | time |

Renders (Cycles 960 x 540): `nature_street_{dusk,day}_r2.png` (default day sun is behind the trees), `nature_street_day_r2_front.png`
(sun behind the camera; zelkova, dogwood, crape myrtle at the left edge), `nature_treeAB_*_r2_front.png`, weeds above. The preview
script `nature_u2_preview.py` got `--front` (sun from SSW), `--dayonly` and the views `weeds` / `weedsold`.

For the lead (Unity): new kind `crape_myrtle` -> `IwWorldConfig.TrunkKinds` (capsule as street_tree). The builder reads pieces
from `nature_baked_ids.json` kind_to_kit, so Tree_TallWeeds_B and Tree_StreetTree_C need nothing else; both carry `_LOD0` /
`_LOD1` objects. New textures `Nature_StreetLeafAtlas` (cutout, 2048).
