# c8street: things and materials outside

Branch `fr/c8street`, rows FR-710 to FR-718 (719 is not used). No Unity run, no bake. FBX files are not in the branch: the generators write them (below). The only binary in it is `Bldg_ScaffoldNet_Color.png`.

| Fault (votes) | Cause | Change | Proof | Cost |
|---|---|---|---|---|
| `gr_parked_cars` night, wheel stops like blue tubes (5) | middle of the stop at 0.0 m, under the lowest light probe: Unity mixes probes 100 to 220 m away | light is read 0.45 m above the foot, for every kit prop whose middle is under 0.3 m (FR-710) | calculated from the baked probes: front face at night (109, 118, 127) -> (34, 28, 22), evening (17, 12, 12) -> (48, 37, 24). The old values fit the pictures, so the cause is proved; the new ones are not seen in Unity | none |
| `gr_shrine_gate`, risers and left border stretched, rail post loose, papers float (5) | riser 2.5 x stretched, coping sheared and 1.66 x stretched, papers started behind the rope's front, rail ended in the air | FR-711 | Blender picture before and after | +60 triangles |
| `gr_shrine_steps` evening and night, house wall one plain surface, bright window frame askew (5 + 5) | 8.5 m of ribbed steel without a thing on it; the window picture has a pale sash of its own inside the black frame | FR-712 | Blender picture; `check_houses.py` PASS | about 1,000 triangles in the whole town for all house changes |
| `st_railroad`, tall sign of speckle (3) | no sign: the net of the scaffold, 2.9 m from a street lamp, broke into dots in its smaller pictures | FR-713 | texels at the cut-off 43 to 56 % -> 0 to 1 % | none |
| `st_r122_long`, sign strip an empty white bar | 11 m band, one name of 2.5 m in the middle | name twice, joints every 1.8 m (FR-714) | Blender picture | in the number above |
| `li_vending`, row seems to hover | feet stand in the shadow behind the kerb | concrete slab (FR-715) | Blender picture | +8 triangles a machine |
| `li_vending`, dark block before the red machine (1) | the letterbox post of the house behind, 0.3 m from the machine | steps back 1.2 m (FR-718) | traced; Blender picture | none |
| `li_shopfront`, `st_shop_doll`, bare lamp in the air | hangs outside under the roof, but stood before the lit ceiling of the shop | 0.24 m higher (FR-717) | traced through both views | none |
| `st_scaffold_cafe`, bluish strip (3) | bare slab edge in the light of a cool LED street lamp | brown cover, brown rim (FR-716) | traced; new colour calculated | +12 triangles |
| `st_lane_corner` evening, front flat pink | white panel in the light of the dusk sky: right | streaks and rust break it up (FR-712); the colour stays | `check_houses.py` | above |

Left alone:

- `gr_vending` night, cans flicker into stripes: the cans are right; it is the grain and the smear of the filter at 960 px, and the filter is fixed. Specks over the machines: the insects of the town (`IwSmallLife`).
- `st_lane_corner`, post box too dark: a red box at dusk away from any lamp. A lamp for it is a matter of the light package.
- `st_r122_long`, bench: it has its contact shadow; I found no fault in it.

## Light

Means (estimated, not measured): evening walk -0.02 to -0.05 (café band: about -0.4 in the one or two pictures that see it; net), night walk 0 to -0.03 (net, wheel stops). No lamp is stronger or weaker; two lamps hang 0.24 m higher. No surface that was black gets brighter except the wheel stops in the evening.

## What the integrator runs, in this order

1. Merge. `iwatsuki_layout.json` differs in `pos` and `hang` of `lamp_g2_eave_pref2_dollshop2` and `lamp_g2_eave_p2se_08` only. After a conflict: `python3 Tools/world/layout/lights_r2.py` writes them again.
2. `nature_build.py` (shrine; writes `nature_baked_ids.json`: `Nature_Shrine` 8,537 triangles).
3. `buildings.py --no-tex` (the net is committed; a full texture run writes the same). Its log must say "entrance post of b_r122n_03 steps back". Total 989,536 triangles (988,512 before).
4. `streets_build.py --notex` (or `streets_kit.py`) for `Prop_VendingMachine*.fbx`; `light_build.py` for the two lamps.
5. `streets_edges.py` last, then `streets_edges.py --check`; `check_houses.py`: rims, twice, signs, plates, hooks PASS.
6. Unity: `IwImportRules.ReimportChunksBatch` (new light map layout of houses and shrine), `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch`: **a relight is not enough**, the anchor of FR-710 is made with the kit prefabs. Then `GameAssembler.AssembleAllBatch`.
7. Full bake of evening, night and day. Nothing here needs a bake of the station scenes.

## To look at after the bake

| View | Expected |
|---|---|
| `gr_parked_cars` evening and night | wheel stops as warm and as dark as the ground beside them, no blue |
| `gr_shrine_gate` | even stones on steps and borders, papers on the rope, both rail ends in the ground |
| `gr_shrine_steps` | things on the steel wall; window with one black frame |
| `st_railroad` | a dark green sheet with folds beside the lamp, no dots |
| `st_r122_long` | the school's name near both ends of its band |
| `li_vending`, `gr_vending` | grey slab under the row; nothing before the side of the red machine |
| `li_shopfront`, `st_shop_doll` | lamp before the dark beam, not before the ceiling |
| `st_scaffold_cafe`, walk_005 | brown edge over the sign, no blue line under it |
| any view | small low props (lock plates, hose reels, box stacks): no odd colour |

## Files of others touched

- `lights_r2.py` and two lamps of the layout (c8light): FR-717.
- `IwWorldBuilder.Kit.cs` (light anchor, c8light): one call and one new method, FR-710.
