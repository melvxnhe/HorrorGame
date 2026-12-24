# Graphics loop, round 1: packages

Source: `r1/critic_light.json` (LI-), `critic_streets.json` (ST-), `critic_ground.json` (GR-), `critic_interior.json` (IN-). Average scores of the start: evening light
3.3-4.5, night 2.6, materials 4.1, form 5.7, believability 4.2 of 10.

| Package | Changes | Owns (nobody else edits these) |
|---|---|---|
| V1 Sky, sun, paint and glass | LI-1, LI-2, LI-3, ST-1, GR-2, LI-10, GR-7, ST-8, ST-14, GR-14 | `Tools/world/sky/`, `Assets/Iwatsuki/Art/Skies/`, sky and sun values of `IwWorldConfig`, `EnsureSkies`, `IwGlass`, `IwCarPaint`, `IwCarGlass` shaders, window glass and vehicle materials in the registries, `Tools/world/traffic`, `transit`, vehicle lamps |
| V2 Light | LI-4, LI-5, ST-4, GR-13, LI-6, LI-7, ST-5, ST-6, LI-11, LI-8, GR-1, LI-12, GR-3, LI-15, lantern part of GR-11 | `IwWorldBuilder.Lighting.cs`, new `IwWorldBuilder.LightPools.cs`, `IwLightPool` shader, lamp values of `IwWorldConfig`, `lamps` and `emitters` of the layout, lamp and vending emission |
| V3 Ground, roads, walls | ST-2, ST-3, LI-14, ST-7, GR-9, GR-10, GR-11 | `IwTown` / `IwGround` shaders, `nature_ground.py`, road, marking and kerb parts of `streets_world.py` and `streets_lib.py`, `SetStatic` and lightmap scale, `IwImportRules`, asphalt, paving, lot and wall materials |
| V4 Plants | GR-4, GR-5, GR-6, GR-8, GR-12, GR-15 | `IwFoliage` shader, `nature_lib.py`, `nature_fill.py`, `nature_mound.py`, `nature_kit.py`, planter in `streets_kit.py`, plant materials |
| V5 Fronts and roofs | ST-9, ST-10, ST-11, ST-12, ST-13, LI-13 | `buildings.py`, `textures/buildings_textures.py`, facade, sign, shutter and shop materials |
| V6 Café and items | IN-2, IN-3 (café), IN-4, IN-5, IN-9, IN-10, IN-11, IN-12, IN-14, IN-15 | `Tools/world/cafe/`, `textures/cafe.py`, `GameAssembler.Cafe.cs`, café materials, item models |
| V7 Stations and train | IN-1, LI-9, IN-3 (station, train), IN-6, IN-7, IN-8, IN-13, IN-16 | `Assets/Game/Editor/Rail/`, `Tools/world/station/`, `Assets/Iwatsuki/Station/`, `RailCapture` poses of `views/rail_shots.txt` |

Light budget (LI critic, measured on mocks): own dusk sky -1.5 of 255 in the walk mean, pools and shop light +2.7 evening / +2.3 night. The means stay at 23.5 / 12.5: paid with the
lower sun, the darker moon-lit walls and the indirect scale, never by dimming the pools.

## Rules for the builders
- The registry can name a shader now: `"shader"`, `"props"`, `"keywords"`, `"bumpScale"`, `"reflections"` (`IwMaterialBuilder`). Own shaders: Built-in Forward surface shaders with
  baked directional lightmap, shadowmask, light probes, instancing where the material uses it, a Meta pass (surface shaders have one), `ShadowCaster` through the fallback, no `#pragma target` above 3.5.
- Take the largest gain first. A change that does not show in the picture at the real brightness and through the filter is dropped, and the result file says so.
- Every package proves its work with pictures: before / after of its own views from Unity in the builder's own project copy.
- Tests that measure a value you change on purpose are changed with a reason, never removed.
- Result file `Design/FullReview/graphics/r1/V<n>_result.md`: per change: built / dropped and why, before / after pictures (paths), triangles and draw calls, what the integrator must run,
  lines for LIGHTING.md, CREDITS.md, DECISIONS (FR-150 + 10 x n: V1 FR-160.., V2 FR-170.. , ... V7 FR-220..).
