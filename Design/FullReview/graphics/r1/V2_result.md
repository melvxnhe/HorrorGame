# V2 result: light in the town (graphics loop, round 1)

Branch `fr/v2`. Pictures (before | after, JPEG 85): `/home/user/fr_work/graphics/r1/V2/`; the "after" pictures carry V1's sky, sun and moon (stand-in) and V3's ground UVs. Evening: one full-quality bake with sky exposure 0.85; night, day, cars and crossing: quick bakes (night: moon 0.25, sky 0.6). `_after` = no old picture of that place.

## What is built

| Change | State | What it is |
|---|---|---|
| LI-4 / LI-7 / ST-5 pools | built, **baked** | `IwWorldBuilder.Lighting.cs`: every lamp = a core spot with a cut-off (cone by kind: poles 74, lanes 96, security and port 100, lanterns 86 degrees) + a Baked fill point that reaches the pole, the wall and the eaves. Lane heads hang at 4.8 m. +-12 % per lamp, two tired lamps |
| the pool mesh of LI-4 | **not used for lamps** | compared in pictures (`compare_pool_mesh.jpg`): a painted pool lights the road only; wall, plants, cars and people beside it stay black, and it adds to the baked light. The baked pool lights all of them, stops at kerbs and has the shadow of what stands in it. Condition: V3's plan UVs (with Unity's unwrap a road quad has one texel and no pool shows) |
| LI-5 / ST-4 / GR-13 windows, signs, machines, phone box | built | `IwWorldBuilder.LightSources.cs` finds glowing faces by material, joins them to panels and puts one Baked rectangle light in front of each: 13 shops, store, hall, signs, 4 rows of machines, booth. New fronts of V5 get their light by themselves. Machine fronts (0.56, 0.61, 0.67) instead of (1, 1, 1): the bottles show |
| ST-6 lit doors | built | every second door of five lanes glows and lights its step in the evening (never three in a row), all at night |
| LI-6 home and ports | built | the entrance lamp at home burns at 18:40; a light under each port sign |
| LI-11 security lamps | built | five small LED lamps (one greenish) in the lanes, from a late layout step (nothing else moved). Dark on purpose: `rail_road_R01` and the end of the retaining wall |
| LI-8 / GR-1 probes | built | `IwWorldBuilder.Probes.cs`: rings round lamps, props and trunks, rows along windows, machines and lanes, 4 heights, none inside solids, slits or crowns. A bake with more than 1 % black probes beside the roads fails |
| LI-12 / GR-3 contact shadows | built | `IwWorldBuilder.LightPools.cs`, `IwContactShadow.shader`: 802 blobs cut out of the ground mesh (cars with darker wheels, trunks, machines, benches, planters, poles); moving vehicles, the own bike and share scooters carry one quad. Fades out at 45-60 m |
| LI-15 coloured breath | built | `IwLightPool.shader`, `IwLightBreath.cs`: 7 signal heads and 4 crossing lamps tint the road, switched with the lamp |
| GR-11 lanterns | built | own cone and own scale `lanternLampScale` |
| Quick bake | built | `-iwBakeQuick` with every bake batch (1 texel per m, 64 / 64 / 32 samples, 1 bounce, small things left out: 4 minutes with two other Editors running, 2-3 alone). `IwWorldBuilder.RelightAndCaptureBatch -iwScene Evening -iwBakeQuick -iwBalance "poleLampScale=2.4,shopLight=0.9"` places the light again in the built scene, bakes and takes pictures |

Two finds that explain the old picture: (1) roads had one lightmap texel per quad (V3 fixes it). (2) 121 renderers have lightmap UVs without area; Unity gives them the
whole first page and they write thousands of dots over the roads there (spots in every pool, also in today's bakes). The bake now gives such renderers to the probes (`EmptyLightmapUvs`).

## Numbers

| | before | after |
|---|---|---|
| Road in the pool, `li_lamp` evening / night (of 255) | 33 / 21 | 47 / 27 |
| Road between two pools, same view | 15 / 11 | 8 / 4 |
| Pool under the lanterns, `li_lantern` evening / night | 37 / 23 | 59 / 52 |
| Ground in front of the machines, `li_vending` evening / night | 20 / 4 | 46 / 38 |
| Zebra crossing at the junction at night, `li_junction` | 11 | 29 |
| Median road brightness over the walk, darkest tenth / middle / brightest frame: evening walk | 9 / 17 / 42 | 7 / 10 / 62 |
| the same, night walk | 4 / 11 / 21 | 4 / 9 / 42 |
| Black probes beside the roads | 1161 of 6247 (all) | evening 30 of 8510 (full bake), night 53 of 8347, day 74 of 8001 |
| Darkest 1 % of every walk frame (true blacks) | - | at most 4.0 evening, 2.0 night |

Run-time lights: no new ones. 6 lamps keep a Mixed core as before, at most 2 overlap (limit 4).
Extra draw calls per view (contact shadows, coloured breath, lit doors; frustum count, no occlusion): 2-14 in 23 of 27 views, up to 23 in the long lane view `st_lane_dark`; 900 to 7 300 flat triangles
(whole town 37 meshes, 11.9 k triangles). The lamp chunks: +932 triangles (36 148 to 37 080), 14 to 15 renderers. Probes: about 13 000 (was 6 247), 1.3 MB per scene. No new texture.

## Balance: one block, `IwTimeSet` in `IwWorldConfig.cs` ("THE LIGHT BALANCE")

Walk means (walk / walk2; "24 s" = the 12 + 9 old frames, "12 s" = twice as many; quick bakes unless noted):

| State | evening 24 s | evening 12 s | night 24 s | night 12 s |
|---|---|---|---|---|
| before the package | 23.1 / 25.4 | - | 13.1 / 12.7 | - |
| V2 with V1's sky, sun and moon as V1 committed them (night lamps then 8 % stronger than now) | 23.5 / 26.9 | 24.6 / 26.4 | 16.0 / 17.8 | - |
| **V2 with the recipe below** | 22.2 / 25.4 | **23.3 / 24.8** | 12.9 / 14.1 | **13.6 / 12.6** |
| the same, full-quality evening bake (11 minutes alone, 4 pages) | 22.9 / 25.5 | **23.7 / 24.8** | - | - |

**Recipe: `SkyDuskExposure` 0.85, `SkyNightExposure` 0.6, moon `sunIntensity` 0.25 (V1's three values, not set by me), my lamp values as committed.** V1's room glass (not in my pictures) should take
another 0.4 / 0.8 in the evening (estimate from V1's pictures), which would put both routes at 23.3 to 24. The two routes differ by 1 to 3 of 255 as before; judge their average. If it is still off, in this order:

| Value | Step | Moves the walk mean (walk / walk2) | What it does to the picture |
|---|---|---|---|
| `SkyDuskExposure` | -10 % | evening -0.7 / -0.9 | only the sky; no bake needed |
| `SkyNightExposure` | -10 % | night about -0.3 / -0.4 | only the sky; no bake needed |
| moon `sunIntensity` (night) | 0.48 to 0.30 | night -1.3 / -1.5 | fronts of Route 122 get darker, the pools win; the moon is Realtime: no bake needed |
| `indirectIntensity` (evening) | +0.1 | evening +0.55 | the space between the pools; keep it under 0.7 |
| `poleLampScale`, `laneLampScale`, `lanternLampScale` together | +20 % | evening +1.3 / +1.2, night +1.0 / +1.0 | pools; keep the road at 60 (evening) and 40 (night) of 255 or less in the capture at the lamp |
| `shopLight`, `signLight`, `vendingLight`, `boothLight`, `porchLight` | +20 % | small (not measured alone) | local only: use them for single places, not for the mean |
| cones (`PoleSpotAngle` ...) | | more than the strength does (not measured alone) | last resort: the size of a pool |

## What the integrator must run (in this order)

1. Merge V3 before or together with V2: without the plan UVs the pools have no shape.
   `Shaders.meta` is now the one of V1 / V3 / V4. In `IwWorldBuilder.Lighting.cs` take V3's line `SetBakedOcclusion(ls);` for `ls.ao = false;`. In `IwWorldConfig.cs` keep V1's sun, moon and sky values and
   my balance lines (same blocks). `IwWorldBuilder.Traffic.cs`: V1 changed lamps, I added one contact-quad line.
2. Layout is committed (made by `Tools/world/layout/build_layout.py`; the new lamps come from its last step). Do not run the fill again for V2.
3. `Tools/world/blender/streets_build.py --notex` (V3's list too): rebuilds `Streets_Lamps` with the lane heads at 4.8 m and the five LED lamps. `town_wear.py` only if you want its lamp-foot dirt at the new posts.
4. `IwImportRules.ReimportChunksBatch`, `IwMaterialBuilder.BuildBatch` (machine fronts, `IW_Lamp_LED_Green`), `IwWorldBuilder.BuildAllBatch`, `GameAssembler`.
5. Judge with the quick bake first: `uprev.sh Iwatsuki.EditorTools.IwWorldBuilder.RelightAndCaptureBatch -iwScene Evening -iwBakeQuick ...`; its walk mean was 0.0 to 0.7 of 255 away from the full bake, its pools a little weaker.
6. Final bakes (one scene per Editor run; the light baker needs 3-4 GB beside the Editor and is killed silently when the memory is gone: the batch now fails with "no lightmap came back").
7. `IwWorldBuilder.OcclusionBatch` after the bakes, `IwWorldValidate` (new checks: sources of light present, contact shadows present, at most 1 % black probes), then the walk means.
8. `BuildEveningBatch` ends with **one FAIL that comes with V3's ground meshes, not with the light**: "trains: track bed under both tracks ... 1 odd of 276". The first sample (s = 0) lies exactly on the
   outer edge of the ground at (-314.47, -185.05); 2 cm inside, the bed is there (-0.06 m). Fix in `IwWorldBuilder.Trains.cs` (not my file): `float s = Mathf.Clamp(i * TrainRailStep, 0.05f, sys.lineLength - 0.05f);`.

Tests: `wcompile` 12 of 12; `BuildEveningBatch` ran through the whole town builder; `IwWorldValidate` on the three scenes: all light, probe, shadow and lamp checks PASS, only occlusion data missing (step 7) and,
in the two scenes I did not rebuild, the shadow switch of V3's new marking meshes (step 4 sets it). `check_clearance --props-only`, `check_walkable`, `validate_layout` PASS.
Not run: `GameAssembler`, a player build, frame rate, the night in full quality, my light on V1's, V4's and V5's real files together.

Not happy with: the black strips in front of the doll shops (first ask); the bicycle stands on the plaza (`gr_bikes`) lie between two lamps and are nearly black; night only judged in quick bakes.

## Asks

- **V3 (important)**: `Streets_GroundBase` is not only "visible in slits": it is the 0.5-2 m strip between pavement and house in front of the doll shops, beside port A, behind the kerb in front of the machines at
  (82, -9) and more (measured: `li_shopwalk`, `sc_port_a`, `gr_vending`). At 0.15 texels per metre one black texel from under the house covers it: a black strip right where the shop light is strongest. Please give
  it the lots' density near the routes (split by cell as `Streets_Ground_Lots`), or cover the strips with lots pieces.
- V1: at night the moon on the fronts of Route 122 adds 8 of 255 there (at 0.48); the lamps then have to be darker than the picture wants. Please take 0.25 and night sky exposure 0.6 (recipe above).
- V5: name new lit materials like the old ones (`IW_Bldg_ShopGlassLit`, `StoreGlass`, `CivicGlassLit`, `SignBandLit`, `PorchLamp`) or add them to `SourceMaterials` in `IwWorldBuilder.LightSources.cs`: only then they light the street.
- V6: the cafe's 219 probes are black at night (its lamps are run-time lights, indirect 0.1); my check leaves that group out.
- V7: the machines at both stations now show their bottles (shared material) but light nothing: a Baked rectangle in front of each, as `Src_Vending_*`.

## Lines for the tracking files

CREDITS.md: none (no external file). LIGHTING.md, new section:

### 14. Light in the town (graphics loop r1, package V2; DECISIONS FR-170..FR-177)

**Lamps** (`IwWorldBuilder.Lighting.cs`). A street lamp is two lights: a core spot with a cut-off (74 degrees on 7.2 m poles, 96 on the 4.8 m lane poles, 100 on security lamps and port posts, 86 in lanterns) and a Baked "Fill" point light (0.5 / 0.55 of the core, times 2.5 at the pole head) that reaches the wall behind the pole. The baker ignores the inner angle: the cone's outer angle alone sets the size of a pool, and the size, not the strength, sets the walk mean. Six lamps keep a Mixed core (max 2 overlapping), brightened x1.5 against the steeper run-time falloff (bounce / 1.5), so they equal their Baked neighbours. +-12 % variation by name, two tired lamps at 72 %. Lanes: heads at 4.8 m; five small LED security lamps; one long dark stretch on purpose (rail_road_R01 and the retaining wall).
**What glows gives light** (`IwWorldBuilder.LightSources.cs`). The builder looks for glowing faces by material, joins them to panels and puts one Baked rectangle light in front of each shop window, sign band and row of vending machines (machines also a small point light for the wall beside them), one Baked point light at each lit door lamp and in the phone box. New buildings get their light by themselves. In the evening every second door of five lanes is lit (never three in a row).
**Probes** (`IwWorldBuilder.Probes.cs`). Rings round lamps, props and trunks, rows along windows and lanes, heights 0.1 / 0.5 / 2.5 / 6 m; a place inside a solid (four of nine rays meet a back face first), a slit under 1.1 m or a crown is dropped. Bake check: at most 1 % black probes beside the roads.
**On the ground** (`IwWorldBuilder.LightPools.cs`). Contact shadows (multiplied, cut out of the ground mesh, 45 m cells, faded out at 45-60 m), and the coloured light of signals and crossing lamps (`IwLightBreath`). Lamp pools are in the lightmap only; no painted pool on top.
**Balance block**: `IwTimeSet` in `IwWorldConfig.cs` ("THE LIGHT BALANCE").
**Meshes without lightmap UVs** (UV area 0) are given to the probes before every bake (`EmptyLightmapUvs`): Unity gives them the whole first page and they write dots over the roads.
**Quick bake**: `-iwBakeQuick` (1 texel/m, 64/64/32 samples, 1 bounce) with every bake batch; `IwWorldBuilder.RelightAndCaptureBatch -iwScene Evening -iwBakeQuick -iwBalance "poleLampScale=2.4,shopLight=0.9"` places the light again in the built scene, bakes and takes pictures in one run. Never commit a quick bake.

DECISIONS.md:

| FR-170 | 2026-12-22 | Street lamps are two lights: core spot with a cut-off by kind (74 / 96 / 100 / 86 degrees) + Baked fill point; Mixed cores x1.5 with bounce / 1.5 | §7 has no street lamps; one 120-degree spot lit the road evenly (evening 38.6 at the lamp, 28.7 at 9-12 m) because a gamma lightmap flattens the falloff: the pool has to come from the cone |
| FR-171 | 2026-12-22 | Lit windows, sign bands, vending machines, the phone box and door lamps each get one Baked light, found from the finished geometry by material | §7 / §10.3 step 5 use Baked area lights for windows and tubes; no list to keep, new fronts get light by themselves |
| FR-172 | 2026-12-22 | Every second door lamp of five lanes glows in the evening (IwNightEmissives stays night only): its glass is copied into one small mesh per scene | an evening-lit twin material in buildings.py would light all of them or need a second model |
| FR-173 | 2026-12-22 | Light probes sit in rings outside solids and crowns, max 14000; a bake with more than 1 % black probes beside the roads fails | 1161 of 6247 were black; narrow gaps under eaves are dark for real, hence not 0 |
| FR-174 | 2026-12-22 | Contact shadows are a multiplied, computed blob on a copy of the ground (no texture, no light, fade 45-60 m) | texel 0.67 m and SAO radius 0.25 m leave the range 0.25-1 m empty; the report's rooms had furniture in lightmap range |
| FR-175 | 2026-12-22 | Signals and crossing lamps light the road through a multiplied, coloured copy of the ground, switched at run time; street lamps do not use it | a painted pool lights only the ground, not walls, plants and people, and adds to the baked one |
| FR-176 | 2026-12-22 | Lane lamps hang at 4.8 m; five small LED security lamps, one post lamp per scooter port, one lamp at home are added in a late layout step; rail_road_R01 and the retaining wall stay dark | Japanese lane lamps hang at 4.5-5 m; the dark stretch is wanted |
| FR-177 | 2026-12-22 | Quick bake (-iwBakeQuick) and RelightAndCaptureBatch for judging light; never committed | a full bake takes 11 to 15 minutes of the whole machine |
