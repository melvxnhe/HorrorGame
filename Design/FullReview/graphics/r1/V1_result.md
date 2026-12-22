# V1: sky, sun, car paint and glass (graphics loop, round 1)

Branch `fr/v1`. Pictures: `/home/user/fr_work/graphics/r1/V1/` (`<view>_<evening|night>_before.jpg` / `_after.jpg`, 960x540, quality 85).
"Before" is the state 43796a20 (scenes, bake, materials), "after" the same scenes and bake with V1 only.

Pictures: town `spawn_origin`, `spawn_mound`, `st_r122_long`, `st_r122_long_*_cars` (posed cars with lamps), `st_junction`, `li_store`, `shop1`, `house1`, `busstop_museum_1`, 11 walk frames; `rail_*` four plazas; `spawn_origin_day`. `*_oldsun_after` = the new sky with the old sun (285 / 10). `st_r122_long_day` and `house1_day` have no before.

## Changes

| Change | State | What and why |
|---|---|---|
| ST-1, LI-1, LI-2, GR-2 | built | Own dusk and night sky from `Tools/world/sky/make_skies.py` (deterministic). Colours painted (ramps in the script, in 8-bit values of the finished picture), cloud shapes real: opacity and relief taken from one CC0 photograph (`Tools/world/sky/src/clouds.png`). Dusk: glow at bearing 287, violet away from it. Night: city light low in the south (Tokyo) and west-south-west, veiled moon, 46 faint stars. No building, no hill. Day keeps its photograph (flat horizon, nothing in it), but its sun stood at bearing 34 while the light comes from 245: turned by 149 degrees. |
| LI-3 | built, other value | Sun 287 / **6** instead of 285 / 10. The critic asked for 4; tested 4, 6, 7.5 and 10. At 4 the wall at the mound is plain grey, at 6 the roofs opposite cut the red light half way up. Moon 120 / 25 instead of 300 / 15: the loud blue wall is gone, fronts along Route 122 get form and wire shadows. |
| LI-10, GR-7, ST-8 | built | Three own shaders that mirror a small cube of the same sky with a dark row of houses, some lit windows and lamps: `Iwatsuki/Window`, `Iwatsuki/Paint`, `Iwatsuki/Clear Glass`. Global reflections stay 0. The mirror follows the baked light on the surface (dark places stay dark), its lower half is dark road (no glow from below), car bodies get road dirt up to 0.6 m. Also steel posts, bollards, vending machine bodies and rail heads: a dull rim only. |
| ST-14 | built | Rooms behind lit panes (`_Room`): own size per window, ceiling lamp, door or cupboard, curtains 9 cm behind the glass. Shops and the convenience store (`_Shop`): ceiling with strip lamps, shelves at 1.5 and 3.4 m. Glass halls (`_Hall`). The light bake still sees the flat picture (Meta pass): window spill unchanged. |
| GR-14 | built | First pictures of driving cars with lamps on (posed on Route 122, not in play mode: moving traffic is still to be looked at). The old light cone was a solid white box: removed. New `Iwatsuki/Road Glow`: two low beams that multiply the road (grain and markings light up), a red patch behind the car, strength follows the ambient light. Lamp emission raised so the bloom takes it. |

Not happy with, seen in the after pictures:

- At 6 degrees less of the town gets red light: the shutter wall at the bend (`walk_003`) and the plaza floor (`walk2_006`) lie in shade now. The long red patches on the plaza were good. If a jury misses them, 7.5 degrees brings part of them back (one number in `IwWorldConfig`).
- The moon lights the fronts along Route 122 (`walk_001_night` from 15.4 to 23.9). They have form now, but they are blue, and too bright for this night. The lamps there (V2) must win against it.
- `spawn_mound_night`: the first wall of the night walk is nearly black until its lamp comes.
- All shops with the same glass share two or three interiors; an estate agent has book shelves. Real rooms are ST-9.
- Dark day windows are only a little livelier than before: the mirrored day sky is held at 0.5 so that the town does not turn into mirrors.

Dropped: a cone of light in the air (no fog in this look); reflection on asphalt under flat angles (ST-8's last sentence; the ground shader is V3's, see asks).

## What the integrator must run

1. Merge `fr/v1`. Generated materials, prefabs and scenes are not in it.
2. `bash Tools/unity/run_method.sh Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch` (materials with the looks of `Tools/world/materials/looks/*.json`; a look that matches nothing is a WARN).
3. `bash Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.SkiesBatch` (sky materials and import settings; also part of the world build). Checks: `sky follows the light`, `only the moon has a shorter shadow distance`.
4. The normal scene build. The sun and moon are written into the scenes there (`BuildLighting`; rail: `RailScenes`). **No re-bake is needed for V1**: the ambient is a flat colour, sun and moon are Realtime, the glass keeps its old Meta pass. Exception: the Day scene's reflection probes hold the sky, bake them again with the turned day sky.
5. `PatchTrafficBatch` (vehicle prefabs with the new lamps; part of the world build). Afterwards `Assets/Iwatsuki/Generated/Traffic/TL_BeamMesh.asset` and `Materials/TL_HeadBeam.mat` are used by nothing: delete them. `TL_GlowMesh.asset` stays (bicycle and share scooter).
6. `python3 Tools/world/sky/make_skies.py --check` (painted bearings against `IwWorldConfig`; a good candidate for `verify_all.sh`).
7. Whoever moves the sun or the moon later: change `GLOW_AZ` / `MOON_AZ` / `MOON_EL` in the script too and run it.
8. `Tools/game/render_census.sh` (see "Cost"). The repo holds no baseline yet (`render_census_baseline.json`): run it once on the state before the round and once after.

Files outside V1's own that changed: `IwDrawDistance.cs` (moon: 100 m), `IwMaterialBuilder.cs` (3 lines: the looks), `IwImportRules.cs` (1 line: sky pictures have their own rule), `IwWorldBuilder.Traffic.cs` (lamps and road light only).

## Walk mean

11 frames (walk2_000, 002, 004, 006, 008, walk_001, 003, 005, 007, 009, 011), 960x540, same scenes and same bake, `Tools/walk_mean.py`:

| | before | after | V1 changes it by | target |
|---|---|---|---|---|
| Evening | 27.21 | 27.74 | **+0.53** | 23.5 +- 0.5 |
| Night | 13.93 | 15.19 | **+1.26** | 12.5 +- 0.5 |

Both means were above the target before V1. The sky itself is brighter where it is seen toward the glow (Route 122 at dusk +1.9), shop windows are darker (`walk2_000` -7.1, `shop1` -20). Night: moon on the fronts of Route 122 (+8.5 in `walk_001`), wall at the mound darker (-8.0 in `walk_005`); blue-dominant pixels 11.9 % before, 19.2 % after. p1 stays under 6 in every frame (true blacks). These are 11 of the walk's frames, not the whole walk: the integrator must measure the full set after V2's bake.

`Tools/look_check.py` on 4 pairs: grain (a) and artifacts (e) PASS before and after. The bleed test (b) fails or finds no usable edge in these views, before as well as after; no picture gets an overall PASS on either side. The look filter is not touched.

## Cost

No render census was run (it needs a development player build): **the integrator must run `Tools/game/render_census.sh`**. Editor batch mode gives no render counters; the numbers below are counted from the code, the import log and, for shadows, from the geometry (`MeshRenderer` bounds against the view volume extended toward the light, LOD 0, 150 m). They compare old and new, they are not the renderer's own counters.

| | before | after |
|---|---|---|
| Triangles, draw calls in the static town | | no mesh and no renderer changed, only shaders and existing materials (SetPass calls not measured) |
| Draws per car with lamps on | 3 (two cones of 16 triangles, one road glow) | 2 (road light in front, red light behind) |
| Sun shadow casters, 17 dusk views, mean / worst | 619 / 1438 | 603 / 1441 |
| Moon shadow casters, 15 night views, mean / worst | 386 / 1438 | 346 / 831 with the new limit of 100 m (559 / 1375 without it) |
| Texture memory (BC6H) | one sky cube, 1024 px a face, about 8 MB | the same, plus one mirrored cube of 256 px, about 0.5 MB |

The limit: from behind the viewer the moon would drag half the town into the shadow map. `IwDrawDistance` now ends the moon's shadows at 100 m; with and without it at most 0.07 % of the pixels differ, the means are equal. **Single night views are still above the +5 % budget**: `walk_001` / `st_junction` have 831 casters instead of 117, because they look away from the moon now, `walk_003`, `walk_005`, `walk_007` and `spawn_mound` have 15 to 40 % more. All stay under the old worst view. The new pixel cost (interior mapping: one room per pixel, only on lit glass) cannot be judged here: HUMAN_TODO, frame rate at the shops of the station street on the PC.

## Rail scenes

Four plaza views, before (r0) and after; the sun and the moon were set by the scratch tool to what `RailScenes.AddSun` will write, the scenes are not rebuilt.

- Iwatsuki plaza at dusk (30.0 -> 37.0): the glasshouse over the station is gone, the afterglow stands behind the station roof. The best picture of the change.
- Higashi north plaza at dusk (42.1 -> 39.3): away from the glow the sky is violet; the red patch on the stairs is nearly gone.
- Iwatsuki plaza at night (13.7 -> 22.7): the moon lights the front from behind the viewer. Readable, but the kerbs are flat blue. V7 should look at its lamps against it.
- Higashi north plaza at night (32.2 -> 19.9): the loud blue facade is dark, the moon stands over the roof.
- Not looked at: platforms, concourses, both train interiors (`window_seat`), Higashi south forecourt. The train scenes set no `RenderSettings.sun`, so the sky is not turned there; that fits their unturned sun, but nobody has seen the picture.

## Asks

- **V2 (light)**: the new skies and the moon change the walk mean, see "Walk mean"; the lever for the sky alone is `SkyDuskExposure` / `SkyNightExposure`. At night the mound wall (spawn_mound, walk_010 to 014) lies in shade now and waits for its lamp.
- **V3 (ground)**: for a wet or worn far road that takes the sky's colour, `IwSkyMirror.cginc` has `IwSkyTexel(direction, smoothness)`; three lines in the ground shader, only under about 6 degrees.
- **V5 (buildings)**: (a) the window atlas stays 4 x 4 cells; the shader replaces the picture in the two upper rows of `WinLit` by a room and takes colour and brightness from the mean of the emission cell. Sash bars must be black in the emission picture. (b) `ShopGlassLit` and `StoreGlass` draw their own depth. A front that gets a real room (ST-9) needs another glass: `Iwatsuki/Clear Glass`, `_MirrorFront` 0.07. (c) The store's door is a black hole beside the lit glass: use the store glass in the door leaf.
- **V6 (café)**: `IW_Cafe_Glass` and `IW_Cafe_Mirror` can take `Iwatsuki/Clear Glass` and `Iwatsuki/Paint` with one rule in `Tools/world/materials/looks/`.
- **V7 (rail)**: train and station glass likewise. The rail scenes need nothing for the sky: `IwSky` turns it with their sun.

## Register lines

CREDITS.md (both rows pass `check_credits.py`):

```
| Iwatsuki dusk and night sky, mirrored skies (own pictures) | `Tools/world/sky/make_skies.py` in this repo (deterministic) | Own work; cloud shapes from the row below | Own (repo owner) | 2026-12-22 | `Assets/Iwatsuki/Art/Skies/iw_*.exr`; dusk and night sky, and what glass and car paint mirror (the day one from the Kloofendal row; DECISIONS FR-160, FR-162) |
| Evening Road 01 (Pure Sky) (Poly Haven HDRI, 4K HDR) | https://polyhaven.com/a/evening_road_01_puresky | Jarod Guest, Sergej Majboroda (Poly Haven) | CC0 1.0 (page) | 2026-12-22 | `Tools/world/sky/src/clouds.png`: opacity and relief of its clouds, no colours; source of the own skies |
```

DECISIONS.md:

```
| FR-160 | 2026-12-22 | The town has its own dusk and night sky (`Tools/world/sky/make_skies.py`). The Look Lab's two photographs stay in the Look Lab. | Outdoors they showed a glasshouse and forested hills over a town on a flat plain, and their light came from another side than the sun. |
| FR-161 | 2026-12-22 | Sun 287 / 6 (was 285 / 10), moon 120 / 25 (was 300 / 15); the day sky is turned by 149 degrees so that its sun stands where the light comes from. | Pictures at 4, 6, 7.5 and 10 degrees: at 6 the roofs cut the red light half way up the walls. The moon behind the walk lit the big walls more than the lamps did. |
| FR-162 | 2026-12-22 | Glass, car paint and polished metal mirror a small cube of the scene's sky in their own shaders (`IwSkyMirror.cginc`); the global reflection intensity stays 0 (FR-86). The mirrored sky is 2.4 times (dusk) and 2 times (night) as bright as the visible one. | FR-86 removed a lift of all blacks; only smooth things may mirror. The picture's sky is far darker against the walls than a real dusk, at 1:1 the panes stayed black. |
| FR-163 | 2026-12-22 | Rooms, shops and halls behind lit glass are drawn by the window shader (interior mapping); the light bake keeps the flat picture. | Depth at eye level without geometry and without a change of the baked window spill. |
| FR-164 | 2026-12-22 | Looks lie over the material registries as rules (`Tools/world/materials/looks/*.json`). | The registries are written by the Blender generators of several owners; a look written there would be lost with the next run. |
| FR-165 | 2026-12-22 | No visible light cone at the head lamps; the lamps' light on the road is a multiplying quad (`Iwatsuki/Road Glow`), no Light component. | No fog in this look (§10.3 step 13), and the first picture of a driving car showed the cone as a solid white box. |
| FR-166 | 2026-12-22 | HDR pictures of this Gamma project are stored linear: Unity's importer puts the sRGB curve on them, whatever the sRGB switch says. | Measured on the first capture (exponent 0.47 between painted and shown value); the same picture with the switch off (mean 21.23 and 21.22). |
| FR-167 | 2026-12-22 | The moon casts shadows only of what stands within 100 m of the camera (`IwDrawDistance.MoonShadow`); the sun keeps the quality level's 150 m. | With the moon behind the walk the shadow casters rose by 45 % on average; the limit brings them under the old value and changes at most 0.07 % of the pixels. |
```

LIGHTING.md (world part):

```
Skies: Iwatsuki/Sky, tint 0.5, exposure 1 / 1 / 0.55 (dusk / night / day), rotation 0 / 0 / 149, painted for north; IwSky turns them with the scene's light (rail scenes +43).
Sun 287 / 6 (0.49, 0.18, 0.16) x 0.48; moon 120 / 25 (0.14, 0.25, 0.34) x 0.48; both Realtime, soft shadows; moon shadows up to 100 m.
Mirrored sky (glass, paint, metal only): strength 2.4 / 2 / 0.5, full at a baked luma of 0.06 / 0.03 / 0.25; global reflection intensity 0 / 0 / 0.5.
Car lamps: head 3.0, tail 1.3, brake 3.0 (emission); road light 1.7 x and 3.5 x the road's own colour at an ambient of 0.16.
```
