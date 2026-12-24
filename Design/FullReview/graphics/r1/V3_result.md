# V3 result: ground, roads and walls (graphics loop, round 1)

Branch `fr/v3`. Changes ST-2, ST-3, LI-14, ST-7, GR-9, GR-10, GR-11 (without the lantern light, V2's).
Pictures: `/home/user/fr_work/graphics/r1/V3/` (before / after, 960 x 540, game camera and filter).

## What was built

| Change | State | What it is |
|---|---|---|
| "check first" (red / olive / violet lanes) | found, gone | Not paint and not a material: every ribbon quad, gutter lid and paint bar had a lightmap chart of its own with 1-3 texels (Unity's unwrap at 1.5 texels per metre), so each quad took one arbitrary sample of the dusk sun (red), the sky (blue) or a lamp (yellow). Planar lightmap UVs remove it. |
| ST-2 | built | `Tools/world/blender/ground_uv2.py`: the second UV layer of all flat chunks is the plan of the town, one scale for both axes; faces that lie under others share or leave the page. Unity's unwrap is off for these files (`IwImportRules.PlanLightmapUv`). Paint, patches and lids now get the light of the road under them. Overhead wires and leaf cards take probes. |
| ST-3 / LI-14 | built | Three parts. (1) `IwWorldBuilder.LightmapScale.cs`: texels per metre by chunk and by distance to the two walk routes (table at the top of the file), pages 1024, `Streets_Ground_Lots` split by cell. (2) New find: walls and buildings never got the density that was asked for. Unity's unwrap gives each facet a chart with a gap; a block wall object has 4 000 facets of 0.03 m2, so of the 3 to 4 texels per metre asked for 0.18 arrived on block walls and 0.30 on houses (measured in a test bake). `IwLightmapUv.cs` (runs in the FBX import) lays whole wall fronts out as one chart, thin parts read the light of the wall they sit on: the density now arrives as asked (measured, mean over near and far: walls 2.99 of 2.98, houses 0.71 of 0.71, ground 3.4 of 3.4), vertices +1 %, triangles unchanged. Light pools on house walls, shade under eaves and glow of windows on soffits show for the first time (`gr_lane_lot`, `st_start`). (3) Baked AO: on. Compared with and without on the evening pictures: eaves and wall feet get depth, no dirt look; it costs 0.7 to 1.0 of 255 of the mean. The with / without pair was baked before the new wall charts |
| ST-7 | built | Shader `IW/Town` (`Assets/Iwatsuki/Shaders/IwTown.shader`) with two painted maps from `Tools/world/textures/town_wear.py`: ground (wheel tracks, oil strip and bays, resurfacing joints, braking zones, trenches, dirty edges, drift, moss, 0.125 m per texel over 512 x 256 m) and one value per building or wall (tone, splash, moss, streaks). Read by world position: no tile, no chunk seam, one dirt for road, paint and lids. Paint is worn through where the wheels run. Retaining wall: panel joints every 2 m, moss on the lower 0.6 m. |
| GR-9 | built | `Tools/world/blender/streets_edges.py` -> `Streets_Edges.fbx`: 780 flat pieces (gravel, soil, moss, grass, leaves, petals) on soft / hard borders, wall feet, gutters beside trees and under crape myrtles; one material, 9.3 k triangles in 19 cells, none on paint, no collider. New find: every yard was a sheet 10 cm over the base plate without a side, so one looked under it, a black ruler line along every lane. `nature_ground.py` now gives the yards an earth rim (8.5 k triangles). |
| GR-10 | built | Relief for yard, soil, litter, moss, gravel, dirt grass; new yard and soil colour tiles without marks that repeat; asphalt bump 0.45. The macro variation is the wear map, not a second tile. |
| GR-11 | built | Plaza floor laid along the long edge in setts of four tones, dark granite band 0.4 m every 5.4 m, slot drain, polish where people walk, petals and leaves round the trees. By day the mottle was too cloudy; it is halved now (`gr_plaza_trees_day_after` is from before that, the evening picture from after). At night the four tones vanish in the shade, band and drain stay. |

## Dropped or left

- Chipped kerb geometry: at 23 of 255 a 3 cm chip is below the grain; the kerbs get moss, dust and tone from the wear map instead.
- Height blend between two ground materials (GR-10): the drift and moss of the wear map break up along the noise and do the same without a second material set.
- The brown speckle band at building feet: it belongs to the contact decals / facade texture (Asks).
- Weed skirts at the borders: V4 plants them; the atlas has only flat grass and moss.

## Numbers

| | before | after |
|---|---|---|
| Polygons of the ground chunks (whole town) | 329 401 | 341 555 (+3.7 %) incl. Streets_Edges |
| Renderers / material slots of the ground chunks (whole town) | 158 / 620 | 198 / 668 (the 32 lots cells are culled one by one now) |
| Texture reads of the ground pixel | Standard: 2 | 5 (3 more: wear map, noise twice); walls 6 |
| New textures | - | wear map 4096 x 2048, plot map 1024 x 512, noise 512, yard / plaza / soil / normals 512-1024, edge atlas 1024: 26 MB, of it 11 MB the wear map (BC7) |
| Lightmap, whole town | 921 k texels of pages, most of it gaps between charts | 1 235 k texels asked for by the table: about two pages of 1024 (6 to 8 MB per scene) |
| Test bake of the four places (evening, 24 / 96 / 48 samples, 1 216 k texels of pages) | - | 249 to 563 s, by load of the machine |
| Mean luma, single views, evening | st_start 33.2, st_mound_wall 32.0, gr_lane_lot 9.9, st_pref2_long 21.0, gr_plaza_trees 18.0, gr_parked_cars 22.5, st_lane_tomare 23.2 | 32.3, 30.4, 8.6, 22.4, 17.3, 21.0, 18.4 (its lane was one of the falsely bright ones) |
| Mean luma, single views, night | st_start 14.9, st_mound_wall 21.4, gr_plaza_trees 9.8 | 14.1, 19.7, 9.7 |
| Mean luma, single views, day | st_start 62.0, gr_plaza_trees 127.1 | 66.6, 125.8 |

The after pictures come from a test bake of four places of the town (what lies further away is cut), not from a full bake; I did not use the one full evening bake.

## What I am not happy with, and what is not tested

- No full bake and no walk means with this package. Looked at in the town only, evening, night and day; the rail, station and other scenes were not looked at.
- The ground shader is not as cheap as Standard: 3 more texture reads per pixel, 4 on walls. Frame time cannot be measured here.
- The border pieces are flat; from a low angle they read as decals. They need V4's weeds.
- Paint wear on long edge lines breaks up a little regularly (`st_mound_wall`, right line).
- The machine ran out of memory several times while two bakes ran side by side. At least one of V2's light bakers died next to a run of mine, probably more.

Checks: `check_clearance.py` PASS (0 hits), `check_walkable.py` PASS (0 failing stations), `check_lanes.py` PASS, offline compile ok, no shader error or warning in the Editor log.

## What the integrator must run

1. Merge notes
   - `IwMaterialLooks.cs`, the hook in `IwMaterialBuilder.cs` and `Shaders.meta` are byte-identical to V1's.
   - `IwWorldConfig.BackdropScaleInLightmap` is gone. The other branches still have `SetStatic(inst, true, backdrop ? IwWorldConfig.BackdropScaleInLightmap : 1f);` in `BuildChunks`: take my line `SetStatic(inst, true, 1f);` (the density table does it).
   - `IwWorldBuilder.Lighting.cs`: one line of mine, `ls.ao = false;` -> `SetBakedOcclusion(ls);`.
   - `IwImportRules.cs` (V1 changed it too: texture rules): keep both sides. Mine are `PlanLightmapUv`, the `IwLightmapUv` lines, `OnPostprocessModel`, `ReimportChunksBatch`, the `Town_` texture block.
   - `Assets/Iwatsuki/Shaders.meta` (V2 added its own): keep the one of V1 / V3 / V4.
   - V4's `SetPlantLight` comes after `SetStatic` and stays as it is.
2. Generators, in this order (`/home/user/bpyvenv/bin/python`, about 5 min together):
   `Tools/world/blender/streets_build.py --notex`, `Tools/world/blender/nature_build.py --u2` (or the ground step of it), buildings if V5 changed them, then `Tools/world/blender/streets_edges.py` (last: it is draped over the finished chunks).
   Only if the layout changed: `Tools/world/textures/town_wear.py` first (35 s, 1.3 GB). The textures are committed.
3. Unity: `Iwatsuki.EditorTools.IwImportRules.ReimportChunksBatch` (the lightmap layouts are made in the import; without it the old charts stay), `IwMaterialBuilder.BuildBatch`, then the world build and the bakes.
4. A fresh Library may lose the script class of `FtfLookCamera` ("no FtfLookCamera" in the capture): reimport `Assets/FtfLook/Runtime`, then the prefabs.
5. The light baker needs 3-4 GB beside the Editor; do not run a generator next to a bake on this machine.

## Lines for DECISIONS.md

| FR-180 | 2026-12-22 | Roads, ground and walls of the town use our own shader `IW/Town` (Built-in, Forward, Standard lighting; directional lightmap, shadowmask, probes, Meta pass) with a painted wear map of the whole town read by world position. | Large-scale wear was missing (ST-7, GR-10) and tiled textures repeat along 60 m. One map ties road, paint, lids and kerbs together; 3 more texture reads. Only albedo and smoothness change, no grading. |
| FR-181 | 2026-12-22 | The lightmap UVs of flat chunks are the plan of the town, written in Blender; Unity's unwrap is off for them. | One chart of 1-3 texels per quad made the coloured lanes and stripes (ST-2). |
| FR-182 | 2026-12-22 | Against W8 (1.5 texels per metre everywhere, 512 pages): density by chunk and distance to the walk routes, pages 1024. | Detail goes where the player walks; far backs and base plate pay for it. Fewer pages = fewer batches. A page of 1024 replaces four of 512. Whole town 1 235 k texels, before 921 k. |
| FR-183 | 2026-12-22 | Baked ambient occlusion on in the town (max distance 1.5 m, exponent indirect 1.2, direct 0.4). | Judged on pictures with and without: corners, eaves and wall feet get shade at a scale the filter keeps; costs up to 1.0 of 255 of the mean. |
| FR-184 | 2026-12-22 | Yards, gardens and plots have an earth rim (11 cm down on 6-13 cm out). | They were sheets over the base plate; the gap to the gutter was a black line along every lane. Walkable areas and kerb heights unchanged (checks pass). |
| FR-185 | 2026-12-22 | Borders of soft and hard ground carry flat cut-out pieces of one atlas (`Streets_Edges`), 5 mm over the ground, never on paint. | GR-9: no ruler lines; one material, one mesh per cell. |
| FR-186 | 2026-12-22 | Buildings, walls, poles, railway and mound get their lightmap UVs from `IwLightmapUv` in the FBX import, not from Unity's unwrap: large faces of one plane share a chart, parts narrower than 0.18 m read the light of the face they sit on, roofs and undersides at half scale. | Unity's unwrap gave each facet its own chart and gap; walls got 0.18 and houses 0.30 texels per metre instead of 3 to 4. |

## Lines for LIGHTING.md (section 13, world)

- Lightmap density: table in `IwWorldBuilder.LightmapScale.cs` (FR-182). A new chunk without a row gets 1.5 texels per metre.
- Flat chunks bring their own lightmap UVs (`ground_uv2.py`); a new flat chunk goes into `FILES` there and into `IwImportRules.PlanLightmapUv`.
- Baked AO is on (FR-183): `IwWorldBuilder.LightmapScale.cs` SetBakedOcclusion. The densities in the table are true densities on the surface (PageFactor corrects for gaps); the log line `FTF-BUILD lightmap density` gives the texels per chunk.
- Buildings, walls, poles, railway and mound: lightmap UVs from `IwLightmapUv.cs`, made in the FBX import (FR-186). A new chunk of that kind goes into `IwLightmapUv.GapFor`.

## Lines for CREDITS.md

None: all textures are our own (generated by the scripts above), no download.

## Asks

- V2: the walk means must be set after this package. Single views in the evening and at night lose 0.1 to 1.7 of 255, the TOMARE lane 4.8, `st_pref2_long` gains 1.4 (table above).
- Whoever owns the café: its rooms still use Unity's unwrap and get about 1 of the 10 texels per metre they ask for (`Int_Ceiling` 1.01, `Int_Walls` 0.73). Adding the files to `IwLightmapUv.GapFor` would mend it, but their light would change; not done here.
- V5: the brown speckle band at the building feet (facade textures) now lies under the splash dirt of `IW/Town`; please take it out of the textures.
- V4: weed cards at the 780 border pieces would hide their flatness from low angles; positions are the borders of `Tools/world/textures/town_ground_mask.png`.
