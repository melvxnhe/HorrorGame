# c6street: strips, poles, panes, two trees, one lamp

Branch `fr/c6street`, rows FR-647 .. FR-652 (653 is not used). No bake was made. Findings: C6A-1, C6A-2, C6A `better` (walk_023), R8-2, R8-3, R8-4, R8-5.

| Finding | Cause | Change | Proof |
|---|---|---|---|
| C6A-1 pale pieces on dark ground (walk2_009) | the finding is right: the strips lay 0.6 m apart on their light page | `gap=PAGE_GAP` (1.3 m) for the strips too in `streets_edges.py` (FR-647). `ground_uv2.py` is unchanged | `streets_edges.py --check` now looks at the strips, by points on the outlines instead of the middles of the faces: old mesh 3,859 places FAIL, new mesh 0, pieces 0 in both |
| R8-2 poles and lamps without a row | the finding is right | two rows 1.5 / 1.5 / 0.75 in `TexelTable` (FR-648) | test `lightmap_uv` takes its files from the source of `GapFor`: with the old table 2 FAIL (`Streets_Poles`, `Streets_Lamps`), now 7 PASS. `Bldg_Backdrop` is left out: 2 m at 0.4 texels per metre is 0.8 texels, and nobody comes near it |
| R8-3 panes brighter than the sky | the finding is right | shader 1.5 -> 0.9, hall glass 0.16 -> 0.13 (FR-649). The skies step reads the shares out of the shader, multiplies the material's number by the largest one and allows 1.0 | evening / night, brightest pane: houses 1.09 / 1.25 -> 0.84 / 0.97, shop fronts 1.00 / 1.16 -> 0.78 / 0.89, halls 1.34 / 1.54 -> 0.84 / 0.97. The skies step was run in Unity on the new values: 3 PASS (0.84 / 0.97, 0.84 / 0.97, 0.78 / 0.90); the old ones are calculated |
| R8-4 papers | the finding is right | note in `glass.json`: 0.4 of the sky head on, twice along the surface. **The lamps of kitchen and staff room in LIGHTING.md are corrected by c6cafe** (same line, so I left it alone) | |
| R8-5 `fill` stays | the finding is right | `q.pop("fill", None)` (FR-652) | `lights_r2.py` with `FILL = {}` on the committed layout: before, R03 keeps 1.4; now no lamp has a `fill` |
| C6A-2 dogwood lit evenly | the finding is right | see below (FR-650) | see below |
| C6A `better`, walk_023 | | lamp `lamp_g2_wall_flats_wakaba`, strength 0.8 (FR-651), **not at the place of the finding** | see below |

## C6A-2, the dogwood beside the phone box

`SetTreeLights` in `IwWorldBuilder.Plants.cs`: a street tree whose trunk stands within 4 m of a phone box or a drinks machine gets one LightProbeProxyVolume of 4 x 8 x 4 points; its far version (LOD1) reads the same one. It runs in the build and in a relight (`PlaceLightProbes`) and in `PatchPerfBatch`; `IwWorldValidate` has a new row for it.

Two trees fit, not one: `v_street_tree_011` (phone box, 3.2 m) and `v_street_tree_015` (drinks machine at the hall, 2.6 m).

Rendered in Unity in one run, without and with the volumes, on the coarse night bake of `wt/c5night` (luma of 255; nothing else in the pictures changes):

| Place | before | after |
|---|---|---|
| walk2_015, top / middle / lowest leaves | 21.5 / 19.4 / 17.7 | 6.8 / 8.2 / 13.0 |
| walk2_012, the crown at the left edge | 18.1 | 7.7 |
| `v_street_tree_015`, top / lowest leaves | 9.8 / 6.9 | 8.3 / 7.2 |
| walk2_008, 009, 010 | | the same to 0.02 |

Cost at run time: 2 volumes more (79 -> 81 in the night scene), 128 points each, 4 to 8 KB of texture each, filled once when the scene loads (refresh `Automatic`, nothing moves). No draw call more: a tree has a probe value of its own already and shares no batch. Pixels of these two crowns read a small 3D texture. Captures fill the volumes by themselves (FR-554; the log says "81 filled").

Mean of the night: walk2_015 -1.2, walk2_012 -0.2, so -0.08 on route 2 and -0.03 over both routes.

## The lamp for walk_023

At the place in the finding, (20.252, 2.25, 52.015), a post of the bicycle shelter stands exactly between walk_023 and the lamp. I tried 23 places along the front with the light model of c5lamps (`scratch/c5lamps`), on the dump of the built town. Chosen: 3.7 m to the right of the middle, (22.446, 2.25, 54.061), brick behind it, slab 0.5 m above: the posts of the shelter stand black before a dim brick wall, the lamp itself shows at x 215, y 198 of 960 x 540. Farther right (+5.8 m) the light is stronger, but the lamp would hang over the edge of a wall part.

Calculated: walk_023 +0.35 of 255 (4.45 -> 4.8), 2 % of the picture brighter, at most 56 of 255; about +0.01 over both routes, in the evening half as much again. From walk_022 a garden tree hides it.

Probes: at most 42 more. Last evening build 14,143, the three lamps of round 5 at most 126, this one 42: 14,311 of 14,500 (without what c6cafe adds; the café's probes are a group of its own).

`validate_layout.py` OK, `check_walkable.py` PASS (0 failing stations), `light_build.py` builds `Light_Fittings_WallFlatsWakaba`. Not rendered: a new baked lamp needs the bake.

## Cost

| Part | Light map | Other |
|---|---|---|
| strips | page 32,000 -> 37,900 m2, 0.24 million texels (+0.04) | no triangle, no draw |
| poles, lamps | 8,119 m2 -> 18 k texels, 288 m2 -> 0.6 k (upper bounds) | none; correction at most 3.7 of the 4 allowed |
| panes, trees, `fill` | none | see above |

Darker panes: the mean share of a pane falls by about 8 %, so evening about -0.04 and night about -0.02 of 255 (estimate from c5glass' measured -0.46 for half the mirror).

## For the integrator, in this order

1. Merge. `DECISIONS.md` rows are appended at the end, as in the other trees. In `LIGHTING.md` I changed lines of sections 14.2 and 14.4 only.
2. Layout. With no other change of the layout: `python3 Tools/world/layout/lights_r2.py` (adds one lamp, changes nothing else: 75 -> 76). If the layout is built anew anyway, `build_layout.py` calls it. Then `/home/user/bpyvenv/bin/python Tools/world/layout/validate_layout.py` and `/home/user/bpyvenv/bin/python Tools/world/layout/check_walkable.py` (2 minutes). Commit `iwatsuki_layout.json`; until then `check_docs.py` has 1 FAIL (LIGHTING.md already says 76 lamps).
3. Meshes, with `/home/user/bpyvenv/bin/python`: the houses of c6houses and the café of c6cafe first, then `Tools/world/blender/light_build.py`, last `Tools/world/blender/streets_edges.py`, then `streets_edges.py --check` (0.00 m2, 0 places).
4. Unity: `IwMaterialBuilder.BuildBatch`, then `IwWorldBuilder.SkiesBatch` (the glass check; run here: all PASS, share 2.05).
5. `IwWorldBuilder.BuildAllBatch`: **a relight is not enough**, the density of poles and lamps is written into the scene when a chunk is placed. No re-import of the FBX is needed for the poles (their gap is the same, `IwImportRules.Version` stays 2).
6. `GameAssembler.AssembleAllBatch`, then the full bake of evening, night and day, then assemble again, as in `Tools/rebuild_all.sh`. Between step 3 and the bake the strips show wrong light.
7. `IwWorldValidate.ValidateBatch`: new row "street trees beside a phone box or a drinks machine are lit from below", 2 trees. `bash Tools/unity/tests/lightmap_uv/run.sh`: 7 PASS.

Nothing of mine needs a bake of the station scenes.

## To look at after the full bake (960 x 540)

| View | Where | Expected |
|---|---|---|
| walk2_009 night | x 412-488, y 457-540 and x 622-698, y 364-408 | as dark as the ground round it |
| walk2_015, walk2_012 night | the dogwood | black-green on top, lit leaves over the box |
| walk_023 night | x 140-315, y 140-260 | a dim brick wall behind the posts of the bicycle shelter, one small lamp |
| any street, evening | concrete poles near a lamp | light falls off smoothly up the shaft, no steps of 2 m |
| pictures of the plaza, evening | dark glass walls of the hall | no pane brighter than the sky |
| log of the build | `FTF-BUILD probes` | under 14,500 |

Files of others touched: none.
