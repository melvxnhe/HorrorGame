# c4sky: sky, sun and horizon (C4G-1, C4G-4, C4G-5, C4G-7, C4G better, C4B-2; FR-591..FR-597)

Files of others that were touched: `Tools/world/layout/build_layout.py` (7 lines, `build_backdrop_field`). The layout JSON is not committed.

| Finding | Cause | Change | Proof |
|---|---|---|---|
| C4G-1 sun 62 degrees off | the shader turned the photograph the other way round than `SkyDayRotation` meant | `make_skies.py` turns the photograph itself (its sun is found in the picture) and writes `iw_day_sky.exr`; no rotation left in shader and config | drawn sky measured by `BrightestSky`: sun at 244.8 / 48.0, light 245 / 42; before, the picture at yaw 183 showed the sun and the one at 245 did not. The same check reads moon 119.7 / 25.2 (light 120 / 25) and, turned for the stations, 163.1 (163) |
| C4G better 1, sky darker than the road | exposure 0.55 | 0.8 with a new `iw_day_refl.exr` | li_axis: mean of the picture 64 -> 87, sky clearly brighter than the road (before: darker); clouds white, cables and roofs stand out |
| C4G better 2, shade too dark | a Realtime sun gives the bake nothing | sun Mixed + scene mode Baked Indirect by day | Two quick lab bakes of the day (origin, mound lane, café; `sunBounce` 0 and 1), same code otherwise. Walls in the shade: cream wall li_axis 57 -> 67, its base 49 -> 57, grey wall st_junction 56 -> 70, charcoal wall gr_lane_lot 24 -> 25 (hardly any sunlit ground in front of it). Sunlit road 123 -> 124. Bake check: 0 shadowmask pages, sun and the 3 café lamps `Mixed/IndirectOnly`. Café: in_tables mean 59 -> 59, shadows as before. One bounce and part of the town in the lab: the full bake (2 bounces) gives a little more |
| C4G-4 evening windows by day | lamp light painted into the colour atlas | the five lit house windows become `IW_Window_Dark` by day | `ApplyDayMaterials` in the lab bake: 237 window slots unlit; st_junction and li_axis show the lit panes without it (d0) and none with it (d1). The condition of the new check in `IwWorldValidate` counts 344 lit slots in the day scene as committed, so the check would fail there; 0 after a test script swapped the materials the same way. `ValidateBatch` itself was not run, and the count was not repeated on a scene built by the real step |
| C4G-5 hair line in the sky | pixels on an edge of the sky cube read a tiny mip | sky read at level 0, cubes without mips | step across the cube edge in the cloud: -12.8 levels in spawn_plaza before; now nothing above the picture's own noise (rms 1.2) at bearing 315 in li_axis, and no line seen in the 6 day pictures |
| C4G-7 lit sign spot by day | `IW_Bldg_SignSpot` missing in the list | added | same check as C4G-4 |
| C4B-2 bare horizon | no house between bearings 142 and 172, nothing painted in the sky | town edge painted into all three skies (1 to 3.5 degrees), and 15 backdrop houses on the field behind the museum's car park | the four walk pictures again with the new sky and the houses, evening / night: walk2_009 18.84 -> 18.75 / 10.57 -> 10.48, walk2_010 19.00 -> 18.77 / 10.83 -> 10.56 (closed skyline behind the car), and where no gap is in view walk2_011 20.35 -> 20.35 / 8.89 -> 8.88, walk2_013 34.07 -> 34.07 / 20.78 -> 20.80; red to blue the same to 1 %. Only these 4 of the 17 walk2 pictures were taken again; if the other 13 do not move, the walk2 means go down by 0.02. Day (6 pictures, light of the old bake): houses and town edge close the view at walk2_009, walk2_010 and from the car park, no bare plain, sun at bearing 245. The houses came from a test model put into the scene, not from a full `buildings.py` |

Also repaired: `RelightBatch` / the lab gave the day scene the evening's lit windows and lamps back and baked their light; it now runs `ApplyDayMaterials` (`IwWorldRelight.cs`). The flat ambient of the day is x1.15 (0.41, 0.45, 0.50), since the sky got brighter; not in the lab pictures, calculated (shade scales with it: 67 -> about 77, 25 -> about 29).

**Not run:** full `buildings.py`, `cafe_layout.py`, `validate_layout.py`, `check_clearance.py`, a full bake, `ValidateBatch`, the test suites, any picture of a rail scene. The new ambient has not been seen in a picture. Two lab failures are open, both read as effects of the lab and not checked on a full bake: d0 23 of 2128 light probes black (d1: 7, PASS), d1 11 of 14 reflection probes baked (`IwWorldLab` turns those outside its areas off).

**Cost.** Textures: -2.1 MB per scene (sky cubes without mips). Triangles: +1,210 (15 houses, all in `Bldg_Backdrop_East`), no new draw call. Day scene: no shadowmask pages. Repository: `iw_day_sky.exr` 4.8 MB new, the photograph moved without change. On quality Low the three café lamps draw their shadows at run time by day (before: from the mask).

**What the integrator runs, in this order**
1. `build_layout.py`, `cafe_layout.py` (15 buildings `b_bd_sm_000`..`014`, nothing else new from this package), then `buildings.py`.
2. `make_skies.py` is not needed again (pictures committed; `--check` must say 6 x PASS).
3. Unity: the normal world build of all three scenes (`EnsureSkies` writes the sky materials and runs the new checks: 3 x "its brightest spot stands where the light comes from", 1 x "turns with the light of the rail scenes"; `ApplyDayMaterials` deletes the five old `IW_Window_Lit*_Day.mat`, commit that together with the new day scene). `BuildLighting` sets the sun, `ApplyLightingSettings` the mode.
4. Full bake of all three scenes, `ValidateBatch`.

**To look at after the full bake**
- Day: li_axis, st_junction, gr_lane_lot: shade readable, sunlit road not above about 135, no light leaks at the foot of walls. If the shade is still too dark: `sunBounce` 1 -> 1.3, not the ambient.
- Day, plaza looking south-west and up: sun behind the hall, shadows pointing away from it.
- Evening and night: walk2_009, walk2_010: closed skyline behind the car. The other walk pictures must not have moved.
- Rail scenes use the same dusk and night sky: through the train window the painted edge stands behind the built houses; look once at the far end of the line.

