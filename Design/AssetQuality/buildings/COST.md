# What the buildings cost (P12, 2026-12-25)

**Limits** (against `main`, tag `bq-base`): triangles in the engine's fixed views +8 % of the whole picture in the mean; draw calls not one more; pictures of the buildings +60 MB; meshes in proportion.

**State now** (mean of the 64 engine views, with the rule of the patch file): houses **109.4 k** triangles against 114.9 k at main (-5 %), the whole picture **-1 %**, **305 draws** against 348, no view over +8 % (worst +6 %). As built 1,359,766 triangles (main 989,536, +37 %), pictures +19 MB.
Round 1 as merged stood at 181.9 k triangles (+58 %), 54 of 64 views over +8 %. **Inside the limits in the mean**; single views may still have a few draws more than main (`p1_135` 1,202 against 1,172, `p7_090` 413 against 408). The next rounds have about 35 k triangles per view and 43 draws to spend.

## 1. How it is measured

`$P Tools/world/blender/bldg_views_cost.py --rules=far` (`P=/home/user/bpyvenv/bin/python`; 2 to 3 minutes, no Unity; options in its head). It runs the generator of two versions, puts every object of the houses into the 64 views of the engine's census
(8 places x 8 directions) and into 69 more (walk, close views), leaves out what is hidden (a depth picture of the houses of main) or past its distance rule, and counts triangles and draws (renderers x materials).

- **Checked against the engine** (`--calibrate`, `Tools/game/render_census_baseline.json`, evening, all passes): over the 64 views the correlation is 0.975 for visible renderers, 0.935 for triangles, 0.968 for draw calls. One triangle here is 4.9 in the census, because the
  engine draws the scene about three times (depth, light, effects) and its occlusion lets a little more through. So **compare versions with it; the absolute numbers are the engine's**.
- The houses are 31 % of the triangles in the picture at main; the rest of the town (260 k of 375 k) is taken as unchanged. +8 % of the picture is therefore +26 % for the houses.
- In the evening and at night the sun is baked: no shadow passes for houses. **By day** the casters within 150 m are drawn once more; there the engine has not been counted (section 6).
- Pictures: `--textures` (seconds), from the file sizes and `IwImportRules`.

## 2. Step by step

Buildings alone, mean of the 64 engine views.

| State | As built | In the view | against main | Draws |
|---|---|---|---|---|
| main | 989,536 | 114.9 k | | 348 |
| round 1 merged | 1,556,743 | 181.9 k | +58 % | 300 |
| 1. thin and tiny pieces end (then at 45 m) | 1,556,743 | 143.5 k | +25 % | 298 |
| 2., 3. faces nobody sees, fewer sides (first version) | 1,295,067 | 129.1 k | +12 % | 298 |
| 4. far town in cells, and 2. made exact (more faces stay) = **now** | **1,359,766** | **109.4 k** | **-5 %** | **305** |
| now, but without the C# rule | 1,359,766 | 137.9 k | +20 % | 321 |

What each step does:

1. **Thin and tiny pieces end at 40 m** (`bldg/far.py` `fine`, object `<id>_detail_fine`): pieces under 30 mm thick or under 150 mm long: clips, handles, rods, cables, brackets, slats. Under a pixel wide at that distance (1080 rows, 60 degrees: a pixel is 43 mm at 40 m). Needs the C# rule in
   `patches/IwWorldBuilder.Far.fine-end.patch`; without it everything works as before and the pieces are simply drawn at every distance.
2. **Faces nobody sees go** (`unseen`): rays from every small face to eyes all round, 0.7 to 30 m away, also flat along the walls, from the mound, from the outside stairs of `b_mlse_03`, and to the day's sun (its shadow). Backs of pipes, boxes and tiles, undersides, insides.
3. **Round things**: pipes 3 to 8 sides by radius and height (all had 8 or 10), pots 8 above the ground floor, no end faces on steps under 7 mm (gutter sleeves, pipe rings).
4. **Far town in cells of 80 m** (`buildings.shared_objects`): the far houses of a chunk were one object, so one visible corner drew all of them (29 k triangles in the mean view). Now 9 k, for 3 draws more. The same cells for contact shadows and window light.

## 3. Nothing to see

Lab pictures of the same place before | after (`bldg_lab.py --pair`, day, 960 x 540 each half). "Differs" = share of pixels that differ by more than 12 of 255.

| Houses | Pictures (distance) | Differs |
|---|---|---|
| `b_mlse_01`, `b_r122s_00`, `b_west_brown4` | roof edge from below, balcony, things on the wall, a window (2 to 8 m); quarter view (8 to 12 m) | 0.00 to 0.09 % |
| `b_u2_a_003`, `b_r122n_14`, `b_west_brown4`, `b_mlse_01`, `b_mound_apartment80s` | balcony, roof edge twice, back, from the pavement (2 to 12 m) | 0.00 to 0.04 % |
| 21 houses along four streets (cameras `walk1_012f`, `walk1_212f`, `walk2_088f`, `F2b`), 5 to 45 m | the street as one walks it | 0.00 to 0.13 % |
| 36 houses in the same four streets, houses up to 110 m away: with and without the 40 m rule | what the end of the thin pieces changes | 0.00 to 0.03 % |

A first version of `unseen` with one test point per face left hairlines of sky at roof edges (up to 0.8 % of the pixels); since then corners and long sides are tested too, and eyes stand along the walls. Pictures: `/home/user/bq/out/p12/lab/pair3*` to `pair6*`.

## 4. Budget per house

Triangles per house as built, mean of the type. **may cost** = what the next rounds have to keep as the mean of the type; whoever adds something takes something else out. The columns of the families are what stands now (the module that made the face); a family may rise by 10 % as long as the house stays under **may cost**.

| Type (houses) | main | round 1 merged | now | of it ends at 40 m | **may cost** | roofs | walls | windows | doors | balconies | fittings | yard | shops | forms | far town |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A house (71) | 7078 | 11716 | 10046 | 3173 | **11100** | 3642 | 547 | 1432 | 969 | 429 | 2178 | 753 | 0 | 91 | 0 |
| B flats of wood and light steel (22) | 2704 | 4284 | 3738 | 1375 | **4200** | 425 | 330 | 873 | 677 | 0 | 1265 | 144 | 0 | 20 | 0 |
| C house with a shop (31) | 4221 | 7715 | 6666 | 2188 | **7400** | 2261 | 407 | 1354 | 565 | 304 | 1547 | 0 | 152 | 0 | 72 |
| D old shop house (4) | 4512 | 9165 | 8734 | 730 | **9700** | 6235 | 198 | 521 | 536 | 0 | 1021 | 0 | 221 | 0 | 0 |
| E concrete block (9) | 11907 | 18000 | 15376 | 6934 | **17000** | 195 | 904 | 3699 | 2076 | 2539 | 5226 | 0 | 16 | 572 | 146 |
| F light steel block (8) | 4812 | 5878 | 5278 | 1914 | **5900** | 827 | 685 | 2048 | 357 | 0 | 936 | 0 | 119 | 42 | 262 |
| G hall (2) | 355 | 2147 | 2055 | 89 | **2300** | 0 | 498 | 0 | 0 | 0 | 0 | 0 | 19 | 0 | 1538 |
| J shed, garage (8) | 1105 | 2801 | 2363 | 557 | **2600** | 1608 | 149 | 182 | 43 | 0 | 128 | 0 | 40 | 210 | 0 |

- The whole town may have **1,500,000** triangles as built (now 1,359,766, main 989,536), the 64 views **144,000** triangles of houses in the mean (= +8 % of the picture) and **348** draws of houses (main).
- Memory of the meshes: about 126 bytes per triangle (position, normal, tangent, colour, two uv sets, index), so about 170 MB against 125 at main. An estimate, not Unity's count.
- A new object per house costs a draw in every view in which the house stands: only for something that ends early or saves triangles elsewhere. A new material on a house costs one too: use the paints and finishes (MODULES.md section 4).
- Pictures: the pictures of the building materials take 77.5 MB after import (main 58.3, +19.1; limit +60). `--textures` lists them.
- Check with `--types` (table above) and `--functions=40` (which function's triangles stand in the most pictures).

## 5. Distance rules

| Object | Ends / changes | Where |
|---|---|---|
| `<id>`, `<id>_detail` | never (occlusion only) | |
| `<id>_detail_fine` | 40 m from its nearest corner | **patch file**, `IwWorldBuilder.Far.cs` `SetFar` |
| `<chunk>_roofkit_detail` | cells of 60 m, 130 m | `IwWorldBuilder.Far.cs`, as before |
| `<id>_shop_detail` | version without small parts from 45 m | as before |
| `<chunk>_c14_12_Merged`, `_decal`, `_glow_decal` | never, but cells of 80 m that culling can drop | generator, no C# needed |

## 6. What is left

- **The biggest things in view now**: window frames 16 k, pantiles 7.8 k, eave tiles 5.9 k, shop rooms 6 k, walls 5.8 k, far town 8.5 k, yard walls 3.5 k, air conditioners 3.2 k per view (mean of all 133 views).
- **Modelled roof tiles** (`roof_cover.pantiles`, `eave_tiles`: together about 14 k, with ridges, verges and end tiles 20 k per view): the wave is the roof surface itself. An object of its own for them that ends at 60 m, and a flat slope with the picture of the tiles from there on, would take out most of that; it needs a
  second C# rule (an object that begins at a distance). Not begun.
- **Window frames** (`windows.window`: 16 k per view, the largest single item): simpler frames for upper floors, or a flat version from 45 m on by the same rule.
- **Day**: the sun's shadow pass draws `<id>_detail_fine` as a caster of its own within 45 m. If the day is over its draw limit in the engine, let these objects cast no shadow (one more line in `SetFar`: `r.shadowCastingMode = ShadowCastingMode.Off`): their shadows are under 30 mm wide.
- Not measured here: Unity's own numbers. After joining: build, `OcclusionBatch`, `render_census`, and compare with `Tools/game/render_census_baseline.json`.

## 7. The 64 engine views

| View | Buildings: main | round 1 merged | now | | Whole picture against main: merged | now | Draws of buildings: main | merged | now |
|---|---|---|---|---|---|---|---|---|---|
| home_000 | 31.7 k | 38.2 k | 22.8 k | -28 % | +3 % | -4 % | 95 | 56 | 59 |
| home_045 | 58.0 k | 89.3 k | 64.7 k | +11 % | +12 % | +2 % | 194 | 140 | 151 |
| home_090 | 68.3 k | 105.1 k | 76.4 k | +12 % | +15 % | +3 % | 227 | 179 | 189 |
| home_135 | 71.3 k | 111.1 k | 79.2 k | +11 % | +14 % | +3 % | 268 | 226 | 231 |
| home_180 | 127.4 k | 208.7 k | 122.4 k | -4 % | +16 % | -1 % | 424 | 367 | 368 |
| home_225 | 116.2 k | 182.8 k | 100.4 k | -14 % | +13 % | -3 % | 370 | 303 | 304 |
| home_270 | 29.7 k | 31.5 k | 8.3 k | -72 % | +1 % | -8 % | 90 | 34 | 28 |
| home_315 | 32.2 k | 31.8 k | 8.6 k | -73 % | -0 % | -8 % | 96 | 37 | 31 |
| p1_000 | 78.1 k | 110.2 k | 69.1 k | -12 % | +8 % | -2 % | 226 | 156 | 165 |
| p1_045 | 139.2 k | 198.5 k | 127.0 k | -9 % | +11 % | -2 % | 435 | 350 | 361 |
| p1_090 | 444.7 k | 732.4 k | 440.6 k | -1 % | +24 % | -0 % | 1390 | 1335 | 1355 |
| p1_135 | 369.6 k | 626.9 k | 391.8 k | +6 % | +25 % | +2 % | 1172 | 1170 | 1202 |
| p1_180 | 84.5 k | 130.4 k | 91.9 k | +9 % | +19 % | +3 % | 227 | 180 | 195 |
| p1_225 | 45.7 k | 64.9 k | 43.0 k | -6 % | +10 % | -1 % | 144 | 87 | 93 |
| p1_270 | 60.1 k | 83.1 k | 41.2 k | -31 % | +12 % | -10 % | 149 | 80 | 73 |
| p1_315 | 45.6 k | 59.8 k | 25.2 k | -45 % | +8 % | -12 % | 125 | 56 | 56 |
| r122_bus_stop_000 | 33.7 k | 58.5 k | 24.5 k | -27 % | +27 % | -10 % | 134 | 75 | 62 |
| r122_bus_stop_045 | 93.9 k | 173.7 k | 90.6 k | -4 % | +25 % | -1 % | 321 | 274 | 260 |
| r122_bus_stop_090 | 152.3 k | 238.3 k | 164.8 k | +8 % | +18 % | +3 % | 490 | 426 | 442 |
| r122_bus_stop_135 | 129.0 k | 222.1 k | 151.4 k | +17 % | +24 % | +6 % | 398 | 362 | 380 |
| r122_bus_stop_180 | 55.6 k | 92.8 k | 56.6 k | +2 % | +25 % | +1 % | 177 | 131 | 136 |
| r122_bus_stop_225 | 31.3 k | 48.8 k | 27.8 k | -11 % | +15 % | -3 % | 110 | 81 | 81 |
| r122_bus_stop_270 | 246.8 k | 368.9 k | 208.0 k | -16 % | +18 % | -6 % | 739 | 673 | 676 |
| r122_bus_stop_315 | 231.4 k | 342.4 k | 188.8 k | -18 % | +16 % | -6 % | 691 | 628 | 629 |
| p7_000 | 106.3 k | 171.3 k | 97.5 k | -8 % | +17 % | -2 % | 269 | 198 | 204 |
| p7_045 | 169.9 k | 253.2 k | 182.8 k | +8 % | +13 % | +2 % | 409 | 364 | 385 |
| p7_090 | 166.3 k | 264.1 k | 191.8 k | +15 % | +18 % | +5 % | 408 | 389 | 413 |
| p7_135 | 52.2 k | 89.8 k | 57.3 k | +10 % | +28 % | +4 % | 169 | 118 | 120 |
| p7_180 | 49.0 k | 83.3 k | 50.2 k | +2 % | +23 % | +1 % | 150 | 102 | 108 |
| p7_225 | 71.4 k | 141.2 k | 84.9 k | +19 % | +29 % | +6 % | 259 | 210 | 217 |
| p7_270 | 381.1 k | 612.8 k | 357.6 k | -6 % | +24 % | -2 % | 1186 | 1127 | 1149 |
| p7_315 | 336.1 k | 531.6 k | 299.9 k | -11 % | +24 % | -4 % | 1037 | 976 | 990 |
| cafe_inside_000 | 21.8 k | 42.6 k | 11.0 k | -49 % | +15 % | -8 % | 72 | 29 | 20 |
| cafe_inside_045 | 65.0 k | 114.7 k | 75.2 k | +16 % | +13 % | +3 % | 189 | 158 | 167 |
| cafe_inside_090 | 95.0 k | 153.4 k | 115.9 k | +22 % | +14 % | +5 % | 252 | 222 | 241 |
| cafe_inside_135 | 74.6 k | 112.3 k | 78.7 k | +6 % | +19 % | +2 % | 194 | 157 | 161 |
| cafe_inside_180 | 55.8 k | 79.9 k | 51.0 k | -9 % | +15 % | -3 % | 127 | 84 | 85 |
| cafe_inside_225 | 24.7 k | 47.3 k | 12.5 k | -49 % | +21 % | -12 % | 83 | 42 | 28 |
| cafe_inside_270 | 41.4 k | 64.7 k | 27.6 k | -33 % | +18 % | -11 % | 144 | 86 | 71 |
| cafe_inside_315 | 41.4 k | 80.5 k | 27.8 k | -33 % | +33 % | -12 % | 144 | 89 | 70 |
| pref2_lanterns_000 | 81.5 k | 126.0 k | 71.5 k | -12 % | +19 % | -4 % | 219 | 174 | 179 |
| pref2_lanterns_045 | 89.7 k | 140.9 k | 93.4 k | +4 % | +14 % | +1 % | 246 | 228 | 243 |
| pref2_lanterns_090 | 75.4 k | 122.9 k | 77.3 k | +3 % | +12 % | +0 % | 224 | 207 | 224 |
| pref2_lanterns_135 | 27.5 k | 43.9 k | 32.4 k | +18 % | +10 % | +3 % | 106 | 82 | 88 |
| pref2_lanterns_180 | 94.8 k | 150.8 k | 98.7 k | +4 % | +22 % | +2 % | 259 | 219 | 227 |
| pref2_lanterns_225 | 157.9 k | 266.2 k | 178.0 k | +13 % | +24 % | +4 % | 444 | 396 | 407 |
| pref2_lanterns_270 | 154.4 k | 258.1 k | 169.4 k | +10 % | +23 % | +3 % | 426 | 371 | 382 |
| pref2_lanterns_315 | 64.7 k | 97.2 k | 58.8 k | -9 % | +20 % | -4 % | 147 | 77 | 70 |
| mound_000 | 30.5 k | 20.5 k | 8.4 k | -73 % | -3 % | -7 % | 85 | 20 | 24 |
| mound_045 | 38.8 k | 47.5 k | 27.7 k | -29 % | +2 % | -3 % | 128 | 96 | 99 |
| mound_090 | 36.1 k | 47.2 k | 26.1 k | -28 % | +3 % | -3 % | 121 | 93 | 93 |
| mound_135 | 15.2 k | 19.7 k | 0.3 k | -98 % | +5 % | -16 % | 46 | 13 | 4 |
| mound_180 | 54.9 k | 75.4 k | 28.3 k | -48 % | +9 % | -11 % | 180 | 108 | 100 |
| mound_225 | 59.4 k | 80.3 k | 34.8 k | -41 % | +8 % | -9 % | 200 | 123 | 120 |
| mound_270 | 47.0 k | 60.9 k | 22.2 k | -53 % | +6 % | -12 % | 146 | 68 | 74 |
| mound_315 | 27.4 k | 27.0 k | 7.2 k | -74 % | -0 % | -18 % | 82 | 19 | 18 |
| plaza_000 | 80.3 k | 119.5 k | 83.3 k | +4 % | +19 % | +1 % | 195 | 149 | 155 |
| plaza_045 | 26.8 k | 37.6 k | 23.5 k | -12 % | +13 % | -4 % | 79 | 51 | 54 |
| plaza_090 | 24.2 k | 35.2 k | 21.6 k | -11 % | +17 % | -4 % | 73 | 47 | 43 |
| plaza_135 | 15.0 k | 20.8 k | 9.0 k | -40 % | +9 % | -10 % | 55 | 29 | 24 |
| plaza_180 | 21.6 k | 38.5 k | 15.2 k | -30 % | +13 % | -5 % | 89 | 46 | 41 |
| plaza_225 | 651.0 k | 1070.2 k | 630.1 k | -3 % | +27 % | -1 % | 2005 | 1977 | 2004 |
| plaza_270 | 789.4 k | 1285.6 k | 778.8 k | -1 % | +25 % | -1 % | 2403 | 2393 | 2444 |
| plaza_315 | 163.1 k | 255.0 k | 156.9 k | -4 % | +16 % | -1 % | 521 | 444 | 456 |
| **mean of 64** | **114.9 k** | 181.9 k | **109.4 k** | **-5 %** | +18 % | **-1 %** | **348** | 300 | **305** |

Views over +8 % of the whole picture: none.

## 8. Walk and close views

| View | Buildings: main | round 1 merged | now | | Whole picture against main: merged | now | Draws of buildings: main | merged | now |
|---|---|---|---|---|---|---|---|---|---|
| spawn_origin | 138.9 k | 196.5 k | 115.9 k | -17 % | +14 % | -6 % | 476 | 395 | 379 |
| spawn_crossing | 62.8 k | 105.7 k | 55.6 k | -12 % | +9 % | -1 % | 241 | 178 | 192 |
| spawn_mound | 38.8 k | 47.4 k | 27.2 k | -30 % | +2 % | -3 % | 128 | 94 | 96 |
| spawn_plaza | 737.4 k | 1209.7 k | 736.6 k | -0 % | +27 % | -0 % | 2289 | 2277 | 2322 |
| spawn_west | 112.9 k | 157.2 k | 91.2 k | -19 % | +14 % | -7 % | 279 | 200 | 200 |
| st_start | 109.5 k | 154.3 k | 81.6 k | -25 % | +14 % | -9 % | 261 | 187 | 185 |
| st_junction | 91.1 k | 124.9 k | 75.5 k | -17 % | +13 % | -6 % | 229 | 152 | 150 |
| st_lane_corner | 160.2 k | 269.1 k | 168.1 k | +5 % | +27 % | +2 % | 540 | 469 | 480 |
| st_lane_dark | 178.6 k | 274.2 k | 155.5 k | -13 % | +16 % | -4 % | 525 | 468 | 483 |
| st_mound_wall | 39.9 k | 47.5 k | 27.4 k | -31 % | +2 % | -3 % | 131 | 96 | 98 |
| st_pref2_long | 126.6 k | 200.4 k | 144.1 k | +14 % | +16 % | +4 % | 334 | 324 | 343 |
| st_r122_long | 276.6 k | 410.8 k | 229.7 k | -17 % | +18 % | -6 % | 807 | 744 | 748 |
| st_railroad | 76.6 k | 107.4 k | 65.1 k | -15 % | +8 % | -3 % | 230 | 154 | 162 |
| st_scaffold_cafe | 34.6 k | 50.0 k | 27.2 k | -21 % | +14 % | -7 % | 73 | 59 | 47 |
| st_shop_doll | 55.8 k | 74.0 k | 56.5 k | +1 % | +15 % | +1 % | 118 | 99 | 100 |
| st_backdrop_row | 25.6 k | 24.9 k | 5.9 k | -77 % | -1 % | -25 % | 64 | 14 | 10 |
| in_street | 57.1 k | 100.2 k | 58.7 k | +3 % | +19 % | +1 % | 162 | 125 | 114 |
| in_front | 87.3 k | 145.9 k | 102.2 k | +17 % | +21 % | +5 % | 215 | 180 | 190 |
| walk1_012f | 97.0 k | 149.8 k | 88.1 k | -9 % | +20 % | -3 % | 241 | 176 | 165 |
| walk1_012b | 360.5 k | 580.8 k | 357.4 k | -1 % | +20 % | -0 % | 1119 | 1070 | 1095 |
| walk1_038f | 79.1 k | 110.2 k | 70.9 k | -10 % | +8 % | -2 % | 230 | 156 | 167 |
| walk1_038b | 384.4 k | 618.0 k | 374.4 k | -3 % | +22 % | -1 % | 1171 | 1139 | 1166 |
| walk1_062f | 53.3 k | 63.8 k | 40.4 k | -24 % | +6 % | -7 % | 127 | 78 | 76 |
| walk1_062b | 142.8 k | 224.9 k | 139.5 k | -2 % | +20 % | -1 % | 423 | 346 | 355 |
| walk1_088f | 38.8 k | 53.2 k | 33.6 k | -13 % | +3 % | -1 % | 152 | 122 | 130 |
| walk1_088b | 135.9 k | 197.3 k | 112.0 k | -18 % | +19 % | -7 % | 345 | 268 | 278 |
| walk1_112f | 38.7 k | 47.5 k | 27.7 k | -28 % | +2 % | -3 % | 128 | 96 | 99 |
| walk1_112b | 73.3 k | 99.9 k | 54.9 k | -25 % | +10 % | -7 % | 217 | 148 | 143 |
| walk1_138f | 36.0 k | 47.2 k | 28.3 k | -21 % | +5 % | -3 % | 108 | 94 | 98 |
| walk1_138b | 59.4 k | 80.3 k | 33.7 k | -43 % | +6 % | -7 % | 200 | 123 | 121 |
| walk1_162f | 36.9 k | 44.6 k | 31.5 k | -15 % | +3 % | -2 % | 114 | 85 | 96 |
| walk1_162b | 55.9 k | 92.2 k | 33.5 k | -40 % | +9 % | -6 % | 195 | 126 | 116 |
| walk1_188f | 193.8 k | 328.8 k | 213.4 k | +10 % | +25 % | +4 % | 644 | 599 | 611 |
| walk1_188b | 61.5 k | 106.4 k | 54.5 k | -11 % | +9 % | -1 % | 239 | 177 | 176 |
| walk1_212f | 158.0 k | 272.4 k | 169.8 k | +7 % | +29 % | +3 % | 538 | 473 | 482 |
| walk1_212b | 37.5 k | 48.4 k | 34.1 k | -9 % | +5 % | -1 % | 100 | 71 | 82 |
| walk1_238f | 177.7 k | 280.2 k | 162.7 k | -8 % | +17 % | -2 % | 526 | 474 | 490 |
| walk1_238b | 67.9 k | 99.5 k | 77.4 k | +14 % | +17 % | +5 % | 208 | 177 | 189 |
| walk1_262f | 150.8 k | 233.0 k | 122.3 k | -19 % | +13 % | -5 % | 436 | 374 | 375 |
| walk1_262b | 84.6 k | 131.6 k | 96.8 k | +14 % | +19 % | +5 % | 267 | 246 | 262 |
| walk2_012f | 141.1 k | 221.4 k | 166.2 k | +18 % | +17 % | +5 % | 349 | 343 | 361 |
| walk2_012b | 410.0 k | 677.2 k | 408.6 k | -0 % | +27 % | -0 % | 1284 | 1242 | 1277 |
| walk2_038f | 101.1 k | 162.8 k | 112.5 k | +11 % | +14 % | +3 % | 293 | 276 | 295 |
| walk2_038b | 213.4 k | 359.6 k | 236.2 k | +11 % | +26 % | +4 % | 641 | 580 | 591 |
| walk2_062f | 76.8 k | 122.8 k | 78.7 k | +2 % | +13 % | +1 % | 223 | 207 | 221 |
| walk2_062b | 207.7 k | 349.6 k | 226.9 k | +9 % | +25 % | +3 % | 572 | 531 | 546 |
| walk2_088f | 74.8 k | 119.1 k | 85.3 k | +14 % | +15 % | +4 % | 211 | 195 | 204 |
| walk2_088b | 302.2 k | 478.5 k | 287.8 k | -5 % | +20 % | -2 % | 867 | 796 | 811 |
| walk2_112f | 24.6 k | 37.8 k | 23.4 k | -5 % | +9 % | -1 % | 81 | 60 | 59 |
| walk2_112b | 73.1 k | 116.9 k | 76.4 k | +5 % | +18 % | +1 % | 201 | 151 | 155 |
| walk2_138f | 37.9 k | 52.6 k | 38.5 k | +2 % | +9 % | +0 % | 102 | 69 | 77 |
| walk2_138b | 605.6 k | 999.7 k | 598.4 k | -1 % | +25 % | -0 % | 1866 | 1835 | 1870 |
| walk2_162f | 74.7 k | 127.8 k | 71.3 k | -5 % | +20 % | -1 % | 232 | 175 | 175 |
| walk2_162b | 27.3 k | 39.5 k | 25.6 k | -6 % | +11 % | -1 % | 88 | 63 | 68 |
| walk2_188f | 31.2 k | 50.2 k | 38.5 k | +23 % | +15 % | +6 % | 96 | 65 | 75 |
| walk2_188b | 355.5 k | 579.9 k | 351.6 k | -1 % | +22 % | -0 % | 1010 | 964 | 990 |
| near_F1_walk | 83.8 k | 144.2 k | 77.5 k | -8 % | +21 % | -2 % | 278 | 228 | 219 |
| near_F2_base | 22.8 k | 29.7 k | 13.7 k | -40 % | +9 % | -12 % | 51 | 28 | 27 |
| near_F2b_base | 90.3 k | 154.7 k | 103.2 k | +14 % | +25 % | +5 % | 279 | 248 | 252 |
| near_F3_roofedge | 31.6 k | 51.6 k | 21.0 k | -34 % | +13 % | -7 % | 95 | 71 | 67 |
| near_F4_window | 33.0 k | 48.6 k | 33.2 k | +1 % | +23 % | +0 % | 92 | 78 | 84 |
| near_F5_walk | 99.1 k | 147.7 k | 102.7 k | +4 % | +18 % | +1 % | 260 | 215 | 230 |
| near_F6_door | 23.0 k | 41.2 k | 19.3 k | -16 % | +18 % | -4 % | 58 | 36 | 25 |
| near_F7_door | 26.7 k | 44.4 k | 9.1 k | -66 % | +19 % | -18 % | 103 | 51 | 41 |
| near_F8_door | 22.8 k | 31.3 k | 15.3 k | -33 % | +27 % | -25 % | 54 | 37 | 36 |
| near_F8b_fittings | 24.7 k | 42.5 k | 6.7 k | -73 % | +25 % | -25 % | 87 | 44 | 29 |
| near_F9_walk | 38.4 k | 59.5 k | 43.3 k | +13 % | +8 % | +2 % | 117 | 98 | 109 |
| near_F10_shop_walk | 77.2 k | 141.4 k | 87.2 k | +13 % | +21 % | +3 % | 263 | 212 | 223 |
| near_F10_room_wall | 50.0 k | 83.8 k | 48.5 k | -3 % | +19 % | -1 % | 165 | 118 | 120 |
| **mean of the others** | **120.5 k** | 190.2 k | **115.8 k** | **-4 %** | +18 % | **-1 %** | **360** | 317 | **323** |
