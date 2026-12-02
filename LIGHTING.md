# LIGHTING

How the demo sets `Assets/LookLab/Scenes/LookLab_Evening.unity` and `LookLab_Night.unity` are lit, so that later levels can be lit the same way.
`§` = section of the report (`docs/fears-to-fathom-visuals/README.md`). Every number below is in
`Assets/LookLab/Editor/SetLightingConfig.cs` or in the light tables of `SetBuilderLayout.cs`; tuning = changing a number and re-running the
two commands at the end. Deviations from the report: last section, with the `DECISIONS.md` row.

Status: **re-tuned with the reflection probes in the picture** (2026-12-02, DECISIONS LL13, G24-G27, G20; section 12 is the current measurement). Earlier tuning: M2 G13-G18, M3 G19-G23 (measured without reflections, superseded). Light intensities are the report's, except the night fill intensity (0.36, G20); the interior reflection probes run at intensity 0.55 (G27, the report states none).

## 1. Render settings (set by the builder, §10.2 step 7, §10.3 steps 4, 12, 13)

| Item | Value | § |
|---|---|---|
| Pipeline / colour space / path | Built-in, Gamma, Forward (project settings from `FtfProjectSetup`) | 10.2 |
| Environment Lighting Source | **Color**, (0.158, 0.162, 0.165) (= (0.096, 0.098, 0.100) x 1.65) | 10.3 step 4 |
| Realtime GI / Realtime Environment Lighting | off / default (no effect with Color ambient) | 7, 10.3 step 8 |
| Fog | **off** | 10.3 step 13 |
| Skybox | `Sky_Dusk` (Skybox/Cubemap, `glasshouse_sunset_2k.hdr` as Cube): exposure 0.30, tint (0.72, 0.34, 0.20), rotation 180. Night: `Sky_Night` (`rogland_clear_night_2k.hdr`), tint (0.32, 0.40, 0.55), exposure 0.35 (G22) | 10.3 step 12, G10 |
| Default reflection | Skybox, intensity 1 (interior probes override it) | |
| Quality (from `FtfProjectSetup`, unchanged) | Distance Shadowmask, Pixel Light Count 4, Hard and Soft Shadows, shadow distance 150, 4 cascades, aniso forced on, 2x MSAA | 10.2 step 6 |

## 2. Lights

| Light | Count | Values | Placement rule | § |
|---|---|---|---|---|
| **Sun** (Directional) | 1 | colour dusk (0.49, 0.18, 0.16), intensity 0.48, Mode **Realtime**, **Soft** shadows; direction (0.94, -0.21, 0.27) = 12 degrees above the horizon from the west-south-west | low through the west living-room window; patches land on the east wall and the floor. Night: (0.14, 0.25, 0.34), same intensity | 10.3 step 7 |
| **Baked fill** (Rectangle/Area) | 11 | white, intensity **0.2** (night scene **0.36**, G20), **Baked** only, 1.2 x 0.75..1.72 m, no shadows | 1 per window plus 1-2 per room ceiling, facing into the room (windows) or down (ceilings) | 10.3 step 5 |
| **Practical lamps** (Point) | 7 | colour (0.91, 0.55, 0.35), intensity **1**, Mode **Mixed**, **Soft** shadows, range 3.2-4.6 m | one per visible lamp fixture, just below the emissive shade; ranges per lamp below (tuned, G14). The light fixtures themselves cast no shadows (G16) | 10.3 step 6 |

Fill lights (`F_*`): living south window x2 (1.2 x 1.2 at x 2.0 / 3.2, z 0.3), living west window (1.2 x 1.6), living ceiling x2 (1.2 x 1.72 at (1.6, 2.55, 1.2) and (4.2, 2.55, 1.3), G25),
hall ceiling x2 (1.2 x 0.75 at (7.0, 2.55, 2.25) and the M2 one), hall window (1.2 x 0.75), bedroom window (1.2 x 1.2), bedroom ceiling x2 (1.2 x 1.72 at (14.4, 2.55, 2.0); 1.2 x 1.2 at (15.3, 2.55, 0.9)). 11 in total (G14, G19).

Mixed lamps (`L_*`, position, range; re-tune values, G25): Pendant (3.0, 1.98, 2.4) **3.5** (4.6 -> 4.0 G14, -> 3.4 G23, -> 3.5 G25); FloorLamp (4.75, 1.38, 4.0) 3.2; DeskLamp (5.45, 1.06, 0.56) **3.2** (4.6 in G14, back to 3.2 for the shadowmask channels, G25);
Hall1 (**7.4**, 2.4, 2.25) **3.6**; Hall2 (**11.9**, 2.4, 2.25) 3.2 (hall fixtures follow the lamps); BedCeiling (14.4, 2.4, 2.0) **4.4**; Bedside (13.5, 1.02, 3.77) **4.4**. The pendant shade is 0.44 m wide (was 0.60).

**The 4-Mixed-overlap rule.** In Shadowmask mode Unity silently bakes a Mixed light that is the fifth to reach a point (and with Pixel Light Count 4 only four
lights per object are per-pixel). `SetBuilder.CheckMixedOverlap()` (run by every build and every bake) counts, for a 0.25 m grid at y 0.1 / 1.0 / 1.7 / 2.5
in every room, the lamps whose range sphere contains the point, and logs
`FTF-CHECK MixedOverlap<=4: PASS max overlapping Mixed lamps=N at (x,y,z)`. Current result: max 4 at (4.75, 0.10, 1.50), living room (re-tune bake). Walls do not block
the sphere test, so it is conservative. Add a lamp or lengthen a range, rebuild, read the line.

**Shadowmask channels (G25).** The point count is not enough: Unity gives each Mixed lamp one of the 4 shadowmask channels, and two lamps conflict when their
**bounding boxes** (centre +- range on every axis) intersect; a lamp left without a channel is baked silently ("Baked" in `Light.bakingOutput`). The lamp order
changes between builds. `CheckMixedOverlap` therefore also logs the box graph and runs a greedy 4-channel assignment over all lamp orders:
`FTF-CHECK MixedChannelOrders=0 failing: PASS 0 of 5040 ...`. The authority is the bake check `MixedLampsBakeOutput` (every lamp Mixed/Shadowmask with a channel).
Box graph now: Pendant 3, FloorLamp 3, DeskLamp 3, Hall1 6, Hall2 3, BedCeiling 3, Bedside 3 overlaps. Hall lamp 2 must stay off the desk and floor lamps' boxes
(desk lamp 3.2, hall 2 at x 11.9); a longer desk lamp range brings back failing orders.

## 3. Lightmapping (`LookLab_Evening.lighting`, a `LightingSettings` asset next to the scene; §10.3 step 8)

| Setting | Value |
|---|---|
| Baked Global Illumination / Realtime GI | on / off |
| Lighting Mode (Mixed) | **Shadowmask** |
| Directional Mode | **Directional** (CombinedDirectional) |
| Lightmap Size (max) | **512**; the set packs into one 256x256 page (the slab faces under the walls are gone, G15; DECISIONS G4) |
| Lightmap Resolution | **10** texels per unit; scale in lightmap 1 for every renderer |
| Lightmapper | Progressive **CPU** (no GPU in the container) |
| Samples | direct 128, indirect 1024, environment 256, bounces 2 (min 1), sampling Fixed |
| Filtering | Auto (resolves to OpenImageDenoise, denoiser type 2, for direct, indirect and AO) |
| Compress Lightmaps | on; padding 2; packing XAtlas (Unity 6 default); AO off |
| Auto Generate | off (bake on demand) |
| Bake time | about 60 s on 4 cores (batch, `Lightmapping.Bake()`) |
| Output | 1 colour page, 1 directional page, 1 shadowmask page (evening only), `LightingData.asset` in `Assets/LookLab/Scenes/LookLab_Evening/` (Git LFS) |

World meshes are **Contribute GI + Batching Static + Reflection Probe Static** with generated lightmap UVs (`Unwrapping.GenerateSecondaryUVSet`, saved as mesh assets in
`Assets/LookLab/Art/Generated/Meshes/`). Imported props: *Generate Lightmap UVs* on. No LODs, no occlusion culling. Props that are thin or articulated
(potted plant, shrub, desk lamp) are batching-static only and probe-lit: they poisoned the whole lightmap with artefacts (DECISIONS G6). The yard is not baked (G9).

## 4. Probes (§10.3 step 9)

| Probe | Count | Values |
|---|---|---|
| Light Probe Group | 1 group, 162 placed, 162 valid after the bake | grid 1 m, two heights (0.5 and 1.6 m) through the living room, hall and bedroom, plus rows in the yard in front of the south and west windows. Unity drops probes that fall inside geometry |
| Reflection probes, interior | 3 (living, hall, bedroom) | **Baked**, resolution **128**, box projection **off**, importance 2, HDR, **intensity 0.55** (G27). Capture points (G26): living (2.0, 1.0, 1.5), hall (9.2, 1.0, 2.25), bedroom (14.0, 1.0, 2.6), away from the lamps; influence boxes on the rooms: living centre (3.0, 1.3, 2.25) 6.2 x 2.6 x 4.7, hall (9.2, 1.3, 2.25) 6.0 x 2.6 x 1.8, bedroom (14.4, 1.3, 2.0) 4.4 x 2.6 x 4.4 (`ReflectionProbe.center` holds the offset) |
| Reflection probe, exterior | 1 | resolution 128, **box projection on**, 200 x 30 x 200 m, Baked (the report reads realtime-on-awake, G5), importance 1 |

## 5. Emissives (§10.3 step 10, §7)

Standard material, emission on, **Global Illumination = Baked** (`MaterialGlobalIlluminationFlags.BakedEmissive`) so that the glow reaches the lightmaps.

| Material | Emission | Used for |
|---|---|---|
| `LampShade` | (1.0, 0.80, 0.55) x **1.2** (the only emitter above the bloom threshold 1.0, §7) | pendant, floor lamp, desk lamp, bedside lamp shades |
| `BulbEmissive` | same | the (unused) CC0 lamp model bulb |
| `FixtureLight` | (1.0, 0.80, 0.55) x 1.0 | ceiling fixtures (hall, bedroom) |
| `GardenLamp` | (1.0, 0.88, 0.65) x 1.0 | garden lamp heads (§6.3) |
| `WindowLit` | (1.0, 0.85, 0.55) x 1.0 | lit-window quads of the neighbour houses (§6.3) |

Bloom (threshold 1.0, soft knee 0.5, from the PPv2 profile) picks values up from about 0.5 and passes everything above 1.5 in full.

## 6. Import rules (§10.3 steps 1-3, §6.1, `ArtImport.cs`)

- Textures: **bilinear, mipmaps on, default compression (DXT/BC), Repeat, aniso left at the default, max 2048**; never downscaled or stylised, never point filtered.
  Colour maps sRGB; normal maps Normal map type; roughness, AO, metalness, masks sRGB off. Poly Haven `.exr` normal maps are re-written as 8-bit PNG
  (`Art/Generated/Textures`), the alpha of the plant is merged into its albedo.
- Materials: Unity **Standard** (metallic workflow), opaque (Cutout only for the shrub). Albedo + normal everywhere, occlusion where the set has a map.
  Smoothness = constant `1 - mean(roughness)` clamped to 0.2..0.6; generated metallic(R)/smoothness(A) maps only for the wood floor and the metal.
  Texel density: UVs are in world units, one repeat covers 1.0-3.0 m (see `ArtImport.Specs`).
- Models: *Generate Lightmap UVs* on, no LODs, importer scale so real sizes are right (sofa 1.96 m wide, desk 2.34 m, plant 0.7 m), materials replaced,
  prefab variants in `Assets/LookLab/Prefabs/Props/`. A prefab keeps the FBX root rotation (`Place` multiplies the yaw onto it).
- Architecture: boxes from `SetBuilder` (walls split around openings, skirting, casings, window frames, ceiling and floor slabs 0.2 / 0.3 m thick against light leaks),
  UVs in world units, UV2 generated, assets saved in `Generated/Meshes`, scene stays small.

## 7. Night (M3, §10.3 step 11, DECISIONS G19-G22)

`SetBuilder.BuildNight()` / `BakeNight()` build `LookLab_Night.unity` from the same geometry, layout and albedos as the evening, with the `SetLightingConfig.Night` time set:
Mixed lamps **inactive** (lamp shades non-emissive), sun (0.14, 0.25, 0.34) intensity 0.48 Realtime, `Sky_Night` tint (0.32, 0.40, 0.55) exposure 0.35, ambient unchanged
(0.158, 0.162, 0.165), the same 11 fills at **0.36** (`SetLightingConfig.NightFillIntensity`, G20; 0.35 in M3). Own `LookLab_Night.lighting` with the evening settings. Look preset `WalkingDark` (gain x2.0).

Levers used, in the Lead's order:
1. **Shared fills 9 -> 11** at 0.2 (G19): living ceiling 1 -> 2, hall ceiling 1 -> 2. Night walking 6.5-8.0 -> about 7-8.5. The evening was rebalanced (pendant range, G23).
   Same pass: albedo tints kept their luma but lost saturation (G19), because the lamps-off interior read orange (R/B 1.7-1.9).
2. **Night sky** tint/exposure (G22): cold blue only in the windows; does not light the interior (environment lighting is a flat colour).
3. **Night fill intensity 0.35** (G20, deviation): the only lever left that reaches 12.5; ambient, gain, post, lamp and sun intensities untouched. Re-tune with reflections: 0.36 (section 12).

Bake (`FTF-BAKE`, 59.5 s with the second Editor sharing the 4 cores):
```
FTF-BAKE lightmaps: 1 color pages [256x256], 1 directional pages, 0 shadowmask pages
FTF-CHECK NoShadowmaskAtNight: PASS 0 shadowmask pages (no Mixed light enabled, §10.3 step 11)
FTF-CHECK Lights: PASS 7 Mixed lamps, 11 Baked area lights, sun Realtime
FTF-CHECK MixedOverlap<=4: PASS ... 0 active lamps
FTF-BAKE page 0: 256x256, mean RGB 0.0979/0.0984/0.0986, mean luma 0.0983, max 0.213
FTF-BAKE page 0: 256x256, mean RGB 0.1476/0.1146/0.0951, mean luma 0.1202, max 1.239
FTF-BAKE done: 12/12 checks pass
```
(M3 evening bake, after G19 and G23. The night bake's block is in section 7.)
Filtering Auto resolved to OptiX here (OpenImageDenoise for the evening); same setting. The page mean 0.098 is above the report's Level 2 pages (0.024-0.076) because of
the 0.35 fills: the picture luma is the target. PNG x6: `Captures/lightmaps/LookLab_Night_page0_x6.png`.

Measured (8-bit captures with the look, 1920x1080 / 2560x1440; target night walking 12.5

> **Measured without reflections, superseded** (DECISIONS LL13): these Editor captures had black specular reflections. Re-measured with reflections: see section 12., check range 10.6-14.4; p1 = 1st percentile):

| Pose | Preset | Mean luma | p1 | R/B | Sat | Look off (x1, no look) |
|---|---|---|---|---|---|---|
| WalkLiving | WalkingDark | **12.61 / 12.61** | 2.0 | 1.49 | 0.33 | 5.37 |
| WalkBedroom | WalkingDark | **12.02 / 12.01** | 1.2 | 1.61 | 0.38 | 5.07 |
| WalkHallway | WalkingDark | **12.94 / 12.93** | 1.8 | 1.40 | 0.29 | 5.53 |
| WindowView | WalkingDark | 17.81 / 18.12 | 2.0 | 1.24 | 0.19 | 8.20 |
| DarkCornerEvening | WalkingDark | 11.60 / 11.60 | 2.0 | 1.44 | 0.31 | 4.86 |
| Sofa | SeatedDarkNoGain (FOV 55.4) | 7.40 / 7.45 | 1.0 | 1.50 | 0.33 | |
| Desk | SeatedDarkNoGain (FOV 55.4) | 4.66 / 4.66 | 1.1 | 1.96 | 0.49 | |
| Bed | DrowsyBedDark | 12.34 / 12.34 | 3.1 | 1.85 | 0.46 | |
| Bed | AwakeBed | 8.04 / 8.03 | 0.9 | 1.86 | 0.46 | |

True blacks everywhere (p1 <= 3.1). Colour: a warm grey, blue only in the window panes; R/B 1.4-1.6 on the walking views is above the report's 1.08-1.26 (the
floor wood and the warm-white fills; see the end of this section). Margins: bedroom 12.0 is 1.4 above the lower bound 10.6, hallway 12.9 is 1.5 below 14.4.
`look_check Captures/night/`: **28/28 PASS**.

Not reached: R/B 1.08-1.26 and saturation 0.18 on the interior. Taking it there needs a cooler fill colour or a less warm floor; both change the evening (shared) and
were left for the Lead.

## 8. Commands

```
source Tools/unity/editor_env.sh
Tools/unity/run_method.sh LookLab.EditorTools.ArtImport.ImportBatch          # textures, materials, prefabs, skies (30 s)
Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BuildEveningBatch   # scene + FTF-CHECK MixedOverlap (15 s); a rebuild drops the old bake
Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BakeEveningBatch    # bake + FTF-CHECK lines + lightmap stats (about 60 s); pages as PNG in Captures/lightmaps/
Tools/unity/capture.sh evening                                               # 16 shots x 1080p / 1440p (about 20 min)
python3 Tools/look_check.py Captures/evening/
Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BuildNightBatch     # night scene (same layout, lamps inactive)
Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BakeNightBatch      # bake + FTF-CHECK incl. NoShadowmaskAtNight
Tools/unity/capture.sh night                                                 # 14 shots x 1080p / 1440p
python3 Tools/look_check.py Captures/night/
```

Dev capture sets `evcore` (the five evening shots with a luma target: three walking, Sofa, Menu) and `ncore` (the three night walking shots), for fast tuning loops: `Tools/unity/capture.sh evcore -ftfRes 1920x1080 -ftfOut <dir>`.
Dev: `FTF_BAKE_VARIANT="off:Bed|nofill|nomixed"` bakes with objects or light groups switched off without saving the scene (how artefact sources were bisected);
`Tools/unity/dev_cycle.sh`; capture sets `evposes` / `evdebug` (unfiltered views, `Captures/` not committed).

## 9. Checks of the last bake (`FTF-CHECK`)

```
FTF-BAKE start Evening: lightmapper=ProgressiveCPU samples direct/indirect/env=128/1024/256 bounces=2 filtering=Auto denoiserDirect/Indirect/AO=OpenImage/OpenImage/OpenImage cores=4
FTF-BAKE Lightmapping.Bake() returned True after 54.0 s
FTF-BAKE lightmaps: 1 color pages [256x256], 1 directional pages, 1 shadowmask pages
FTF-CHECK Lightmapping.lightmapper=ProgressiveCPU: PASS
FTF-CHECK LightmapSize=512: PASS max 512, pages 256x256
FTF-CHECK LightmapResolution=10: PASS 10 texels/unit
FTF-CHECK DirectionalMode=Directional: PASS 1/1 directional pages
FTF-CHECK LightingMode=Shadowmask: PASS
FTF-CHECK ShadowmaskWritten: PASS 1 shadowmask pages
FTF-CHECK BakedGI=on RealtimeGI=off: PASS
FTF-CHECK LightmapCount>0: PASS 1 pages
FTF-CHECK LightProbes: PASS baked 162 valid of 162 placed
FTF-CHECK ReflectionProbes: PASS 4 probes, 4 baked, 1 box-projected, res 128 x4
FTF-CHECK Ambient=(0.158,0.162,0.165) fog=off: PASS
FTF-CHECK Lights: PASS 7 Mixed lamps, 11 Baked area lights, sun Realtime
FTF-CHECK MixedLamps.count=7 ranges 3.2..4.6: PASS
FTF-CHECK MixedOverlap<=4: PASS max overlapping Mixed lamps=4 at (5.50, 0.10, 1.75) (living), 7 active lamps
FTF-BAKE page 0: 256x256, mean RGB 0.1476/0.1146/0.0951, mean luma 0.1202, max 1.239
FTF-BAKE done: 12/12 checks pass
```
(M3 evening bake, after G19 and G23. The night bake's block is in section 7.)
Standing checks after the tuning pass: see the end of section 10.

> Superseded: the current bake check block is in section 12.

## 10. Measured (after the tuning pass)

> **Measured without reflections, superseded** (DECISIONS LL13): these Editor captures had black specular reflections. Re-measured with reflections: see section 12.

Mean luma (BT.601, 0-255) of the 8-bit captures with the look, 1920x1080 / 2560x1440, first bake (report values) -> tuned. p1 = 1st percentile (true blacks: <= 6).
§10.12 target for evening walking / sofa: 23-24 (check range 20.0-27.0, +-15 %).

| Pose | Preset | First bake | Tuned | p1 tuned | §10.12 target |
|---|---|---|---|---|---|
| WalkLiving | WalkingLit | 57.1 / 57.2 | **25.5 / 25.6** | 2.2 | 23.5 |
| WalkBedroom | WalkingLit | 32.0 / 31.9 | **22.5 / 22.4** | 1.8 | 23.5 |
| WalkHallway | WalkingLit | 52.7 / 52.7 | **22.8 / 22.8** | 2.8 (was 10.9) | 23.5 |
| Sofa | SeatedLit | 41.6 / 41.7 | **23.7 / 23.7** | 2.0 | 23.5 |
| WindowView | WalkingLit | 40.4 / 40.6 | 21.1 / 21.3 | 2.0 | none |
| DarkCornerEvening | WalkingLit | 44.8 / 44.8 (p1 31.5) | 12.7 / 12.7 | 2.4 | none (moved to a real dark corner, G17) |
| Desk | SeatedLit | 72.0 / 72.1 | 51.5 / 51.7 | 3.6 | none (now looks up at the print, G18; 2.0 % clipped, all of it the lamp shade) |
| Bed | DrowsyBedLit | 25.1 / 25.1 | 17.9 / 17.8 | 5.4 | none |
| Bed | AwakeBed | 25.0 / 25.1 | 18.0 / 17.9 | 3.1 | none |

Colour: R/B 2.8-3.8 (report frame F0093: 2.63, Level 1 walking: 2.36); warm orange-brown as in fig 1 / 4, a little warmer than the report.

Levers, in the order the Lead set (G13-G18):
1. **Albedo** (material `_Color`, textures untouched): wallpaper (0.39, 0.31, 0.21) + normal-map strength 0.3, plaster (0.55, 0.46, 0.34), ceiling (0.35, 0.32, 0.28),
   carpet (0.48, 0.43, 0.38), sofa (0.62, 0.62, 0.55); coffee table plain stained wood (0.42, 0.30, 0.20). This alone took the living room from 57 to about 27.
2. **Baked fill** (count stays 9, intensity 0.2): living ceiling 2 -> 1, bedroom ceiling 1 -> 2. Measured effect of moving/removing a fill: < 1 level.
3. **Lamp ranges** (inside 3.2-4.6) and placement: pendant 4.0, desk lamp 4.6, bedroom ceiling 4.6, bedside 4.6; pendant shade 0.44 m wide. These balance the
   living room (too bright) against the bedroom (too dark), 2-3 levels each.
4. **Intensities**: not changed (lamps 1, fill 0.2, sun 0.48).

Fixed in the same pass: the dark wavy band along the ceiling-wall junction was the shadow of the pendant's own closed shade (fixtures now cast no shadows, G16;
not AO, not the lightmap: the band stays with AO off and goes with the lamp shadows off); the dark corner is a real one (living-room north-west corner); the hall got a black
console so it has true blacks (the flat ambient (0.158) lifts every occluded surface, so blacks need a dark object); coffee-table X, pink sofa, sky (tint (0.58, 0.32, 0.24),
exposure 0.22), neighbour silhouettes (0.07 / 0.04), bed pose raised to 1.25 m.

**Check (b)** runs unskipped on the Desk shot: a 3 mm yellow mounted print (1.30 x 0.80 m) on the south wall above the desk, seen square-on, ROI markers on its east
edge and its top and bottom edges. Result: right share 0.92 / 0.95, extent90 33 / 37 px, vertical-edge width 1.6 / 2.2 px (1080p / 1440p). The west edge is not used: the
board's own lamp gradient reads as a left "tail" there (right share 0.68-0.76 between bakes).

`look_check Captures/evening/`: **28/28 PASS**. Tools/test_look_check.py: 61/61. Standing checks: `FtfProjectSetup.ValidateBatch` PASS, `FtfLookAssetBuilder.ValidateBatch` PASS,
`LookVerify.Run` PASS (49/49), `FtfShaderCheck.Run` PASS, bake FTF-CHECK 12/12 (section 9).

Lightmap page (decoded EXR, mean of used texels; report Level 1 page means luma 0.026-0.075, max 0.69):

| Page | Size | Mean RGB | Mean luma | Max |
|---|---|---|---|---|
| First bake p0 / p1 | 256 / 128 | 0.160 / 0.123 / 0.097, 0.153 / 0.124 / 0.106 | 0.129 / 0.129 | 0.945 / 0.726 |
| Tuned p0 | 256x256 | 0.143 / 0.110 / 0.091 | 0.116 | 0.808 |

The page mean dropped only 10 %: the picture got darker mainly through albedo (the lightmap stores incoming light, not albedo). It stays above the report's pages
(different lightmapper and encoding; the picture luma is the target, §10.3 step 8 notes the lightmapper difference). PNG at x6: `Captures/lightmaps/LookLab_Evening_page0_x6.png`.

**Night feasibility** (scratch build + bake, not committed; M3 owns night): with the same albedos, `BuildNight` + `BakeNight` gives **no shadowmask page** (FTF-CHECK
NoShadowmaskAtNight PASS), lightmap mean luma 0.071 (report Level 2: 0.024-0.076), and walking mean luma with x2.0 of **6.6 (living), 6.5 (bedroom), 4.2 (hall)** against
12.5: about half the target, p1 0.0-0.3. Night needs its own fill / moon / sky work in M3; the albedos are not the limiting factor (the night lightmap is already in the
report's range).

### M3 rebalance (G19, G21, G23)

> **Measured without reflections, superseded** (DECISIONS LL13): these Editor captures had black specular reflections. Re-measured with reflections: see section 12.

The shared changes for night (11 fills, less saturated tints) and the Desk / EdgePrint / Menu poses moved the evening; the pendant range (4.0 -> 3.4) brought it back.
Same light intensities as M2. 1920x1080 / 2560x1440:

| Pose | Preset | M2 | M3 | p1 M3 | R/B M3 |
|---|---|---|---|---|---|
| WalkLiving | WalkingLit | 25.5 / 25.6 | **23.80 / 23.88** | 2.2 | 2.60 |
| WalkBedroom | WalkingLit | 22.5 / 22.4 | **21.74 / 21.67** | 2.1 | 3.18 |
| WalkHallway | WalkingLit | 22.8 / 22.8 | **23.09 / 23.11** | 3.4 | 2.91 |
| Sofa | SeatedLit, FOV 55.4 (M2: 60) | 23.7 / 23.7 | **22.75 / 22.82** | 2.1 | 3.17 |
| Menu | Menu, FOV 47.3 (new) | | **21.26 / 21.28** (target 23, 19.55-26.45) | 3.1 | 2.29 |
| WindowView | WalkingLit | 21.1 / 21.3 | 19.54 / 19.73 | 2.0 | 2.48 |
| DarkCornerEvening | WalkingLit | 12.7 / 12.7 | 10.79 / 10.79 | 1.9 | 2.55 |
| Desk | SeatedLit, FOV 55.4 (seated desk view now, G21) | 51.5 (print view) | 47.90 / 48.00 | 3.5 | 3.40 (1.6 % clipped: the lamp shade) |
| EdgePrint | SeatedLit, FOV 60 (check (b)) | | 43.98 / 44.04 | 3.6 | 3.01 |
| Bed | DrowsyBedLit / AwakeBed | 17.9 / 18.0 | 18.51 / 18.65 | 5.2 / 2.9 | 4.2 |

Check (b) runs on `EdgePrint` and PASSES at both resolutions. Lightmap page mean luma 0.120 (M2 0.116). `look_check Captures/evening/`: **32/32 PASS**;
`Captures/night/`: 28/28; `Captures/greybox/`: 44/44. Standing checks (M3 end): `FtfProjectSetup.ValidateBatch` PASS, `FtfLookAssetBuilder.ValidateBatch` PASS,
`LookVerify.Run` PASS (49/49), bake FTF-CHECK 12/12 for both scenes.


## 11. Deviations from the report

| Deviation | DECISIONS |
|---|---|
| Progressive CPU, sample counts, filtering Auto | G3 |
| Pages 256 + 128 instead of 512 (set is small) | G4 |
| Exterior reflection probe baked, not realtime-on-awake | G5 |
| Box-built bookcases and desk lamp; plants and lamp probe-lit | G6 |
| Smoothness / packed maps / model scales | G7 |
| 7 Mixed + 9 baked lights instead of ~20 + ~30 | G8 |
| Yard not lightmapped | G9 |
| Dusk sky tint, exposure, rotation | G10 |
| Window openings without glass | G11 |
| First bake not tuned to the luma targets | G12 |
| Albedo tints, coffee table material, sky tint/exposure, neighbour colours | G13 |
| Fill placement (living 1 / bedroom 2 ceiling fills) and lamp ranges | G14 |
| Slab faces only inside the rooms | G15 |
| Light fixtures cast no shadows (ceiling band) | G16 |
| Dark corner pose, sofa / bed poses, hall console | G17 |
| Mounted print and Desk pose for check (b) | G18 |
| 11 shared fills, less saturated albedo tints | G19 |
| Night fill intensity 0.36 (report 0.2) | G20 |
| Desk seated view, EdgePrint and Menu poses, per-state FOV, print raised | G21 |
| Night sky tint / exposure | G22 |
| Pendant range 3.4 | G23 |
| Re-tune with reflections: albedo tints | G24 |
| Lamp ranges / placement, shadowmask channel check, fill move | G25 |
| Reflection probe capture points, own-material smoothness | G26 |
| Interior reflection intensity 0.55 (report states none) | G27 |

## 12. Re-tune with reflections (2026-12-02, DECISIONS LL13, G24-G27, G20)

(LL13 is the capture-tool row in the Look Lab block of DECISIONS.md on the M5 line, commit 16a598d; it is not in this branch's DECISIONS.md yet.)

Every number in sections 7 and 10 was measured with black specular reflections (the Editor capture bound the baked reflection probes too late, LL13).
With them bound, the M3 bake read evening 30-34 with p1 8-12 (blacks lifted) and night 14.9-16.2. This pass brings it back with the Lead's lever order
(intensities, ambient, lamp colour, gains, post and `FtfLook` untouched):

| Lever | From | To | Effect measured (1080p) | DECISIONS |
|---|---|---|---|---|
| Albedo tints (v1, near-neutral, about 0.8 x G19 luma) | G19 tints | wallpaper (0.269, 0.258, 0.256), plaster (0.390, 0.380, 0.388), ceiling (0.266, 0.259, 0.256), carpet (0.341, 0.350, 0.407), floor (0.50, 0.70, 1.00), trim (0.60, 0.70, 0.85), dark wood (0.60, 0.85, 1.00) | evening -3 to -4, p1 still 7.6-8.2; night colour reached (R/B 1.1-1.3) | G24 |
| Reflection probe capture points (a) | room centres, 1.3 m | living (2.0, 1.0, 1.5), hall y 1.0, bedroom (14.0, 1.0, 2.6); boxes stay on the rooms | < 0.3 (box fix w4 -> w5) | G26 |
| Own-material smoothness | lacquer 0.45, laptop 0.5 | 0.25, 0.3 | keeps the black console black | G26 |
| Lamp ranges / placement | pendant 3.4, desk 4.6, hall 1 (7.6) 3.2, hall 2 (10.8) 3.2, bedroom 4.6 / 4.6 | pendant 3.5, desk **3.2**, hall 1 (7.4) 3.6, hall 2 (**11.9**) 3.2, bedroom 4.4 / 4.4 | all 7 lamps keep a shadowmask channel in every lamp order; Sofa -2 (desk lamp), bedroom +2.3, hall +0.9 | G25 |
| Living ceiling fill B | (4.2, 2.55, 3.2) | (4.2, 2.55, 1.3) | Sofa +0.27, Living +0.09 | G25 |
| Interior reflection intensity (b) | 1 | **0.55** | linear; 1 -> 0: Living -7.8, Sofa -5.8, Bedroom -8.8, Hall -5.7, Menu -5.6, p1 6.0-7.5 -> 1.5-2.3 | G27 |
| Night fill (G20) | 0.35 | **0.36** | 0.35 -> mean 12.16, 0.36 -> 12.37, 0.37 -> 12.97 | G20 |

**Evening** (1920x1080; before = M3 bake with reflections bound, `LOOK_LOG` 2026-12-02 re-measure; after = this bake; 1440p mean for every pose)

| Pose | Preset | Target | Mean before | Mean after | Mean after 1440p | p1 before / after | R/B before / after | Sat before / after |
|---|---|---|---|---|---|---|---|---|
| WalkLiving | WalkingLit | 23.5 (20.0-27.0) | 33.75 | **23.57** | 23.67 | 8.5 / 4.7 | 2.62 / 2.26 | 0.62 / 0.56 |
| WalkBedroom | WalkingLit | 23.5 (20.0-27.0) | 30.02 | **22.21** | 22.20 | 9.0 / 5.4 | 3.12 / 2.45 | 0.68 / 0.59 |
| WalkHallway | WalkingLit | 23.5 (20.0-27.0) | 30.54 | **21.51** | 21.54 | 10.2 / 5.1 | 2.91 / 2.37 | 0.66 / 0.58 |
| Sofa | SeatedLit | 23.5 (20.0-27.0) | 31.40 | **21.24** | 21.32 | 8.1 / 4.8 | 2.99 / 2.52 | 0.67 / 0.60 |
| Menu | Menu | 23 (19.55-26.45) | 30.08 | **22.54** | 22.56 | 9.6 / 5.1 | 2.39 / 2.10 | 0.58 / 0.52 |
| WindowView | WalkingLit | none | 29.69 | 21.82 | 21.98 | 8.5 / 5.7 | 2.44 / 2.14 | 0.59 / 0.53 |
| DarkCornerEvening | WalkingLit | none | 18.81 | 12.63 | 12.63 | 6.0 / 3.2 | 2.61 / 2.18 | 0.62 / 0.54 |
| Desk | SeatedLit | none | 59.69 | 42.39 | 42.47 | 10.7 / 6.3 | 3.16 / 2.96 | 0.68 / 0.66 |
| EdgePrint | SeatedLit | none | 54.68 | 38.00 | 38.06 | 11.4 / 7.7 | 2.86 / 2.49 | 0.65 / 0.60 |
| Bed | DrowsyBedLit | none | 26.01 | 18.31 | 18.23 | 12.1 / 7.9 | 3.70 / 2.75 | 0.73 / 0.64 |
| Bed | AwakeBed | none | 26.13 | 18.34 | 18.26 | 9.2 / 6.0 | 3.74 / 2.76 | 0.73 / 0.64 |

**Night** (1920x1080; before = M3 bake with reflections bound, `LOOK_LOG` 2026-12-02 re-measure; after = this bake; 1440p mean for every pose)

| Pose | Preset | Target | Mean before | Mean after | Mean after 1440p | p1 before / after | R/B before / after | Sat before / after |
|---|---|---|---|---|---|---|---|---|
| WalkLiving | WalkingDark | 12.5 (10.6-14.4) | 15.75 | **13.01** | 13.01 | 5.2 / 3.9 | 1.47 / 1.22 | 0.32 / 0.18 |
| WalkBedroom | WalkingDark | 12.5 (10.6-14.4) | 14.90 | **11.78** | 11.77 | 4.3 / 2.6 | 1.55 / 1.28 | 0.36 / 0.22 |
| WalkHallway | WalkingDark | 12.5 (10.6-14.4) | 16.22 | **12.33** | 12.33 | 4.0 / 2.0 | 1.37 / 1.10 | 0.27 / 0.09 |
| WindowView | WalkingDark | none | 22.67 | 21.60 | 21.89 | 4.6 / 4.0 | 1.14 / 1.01 | 0.12 / 0.04 |
| DarkCornerEvening | WalkingDark | none | 15.39 | 12.41 | 12.40 | 4.2 / 3.0 | 1.38 / 1.10 | 0.28 / 0.09 |
| Sofa | SeatedDarkNoGain | none | 9.41 | 8.88 | 8.92 | 2.2 / 2.0 | 1.39 / 1.13 | 0.28 / 0.11 |
| Desk | SeatedDarkNoGain | none | 5.95 | 7.25 | 7.26 | 2.9 / 2.4 | 1.76 / 1.72 | 0.43 / 0.42 |
| Bed | DrowsyBedDark | none | 15.37 | 12.11 | 12.10 | 5.2 / 3.9 | 1.69 / 1.32 | 0.41 / 0.24 |
| Bed | AwakeBed | none | 10.00 | 7.88 | 7.87 | 2.2 / 1.2 | 1.70 / 1.32 | 0.41 / 0.24 |

`look_check`: `Captures/evening/` **32/32 PASS** (check (b) on EdgePrint PASS at both resolutions), `Captures/night/` **28/28 PASS**, `Captures/greybox/` **44/44 PASS**;
`LookVerify.Run` **PASS (49/49)**. True blacks: p1 4.7-5.4 on the evening luma shots, 2.0-3.9 on the night walking shots. The evening shots without a luma
target that look into a lamp (Desk, EdgePrint, Bed) keep p1 6.0-7.9 (no check applies).

Not reached:
- **Sofa 21.24** (target 23.0-23.5; check range 20.0-27.0 PASS). The Sofa view looks at the south wall and the desk lamp; the desk lamp range had to go 4.6 -> 3.2 for the
  shadowmask channels (G25), which cost the view about 2 levels. Every other living-room lever (pendant, floor lamp, fills, reflection level) moves WalkLiving at least as much
  as the Sofa (capture tests: pendant 3.8 = Sofa +1.36 / Living +1.29, floor lamp 4.0 = +0.37 / +1.05, fill move +0.27 / +0.09).
- **WalkLiving 23.57** is 0.07 above the 23.0-23.5 band (inside §10.12's 23-24); Menu 22.54 is inside 22.5-23.5.
- **Evening R/B** on WalkLiving (2.26), WindowView (2.14) and Menu (2.10) is below 2.36-2.63 (bedroom, hall, sofa 2.37-2.52 are inside); the living room has the most white fill
  (5 of 11 fills). Warming the living-room albedo would push the night living R/B (1.22) past 1.26, so it was left.
- **Night bedroom R/B 1.28 / saturation 0.22** (target 1.08-1.26 / about 0.18): the warm bed frame, wardrobe and wood floor; plaster made a touch cooler (1.30 -> 1.28).
  Hall 1.10 / 0.09 and living 1.22 / 0.18 are inside.

**Probe-mean check** (bake log `FTF-BAKE probe ...`: mean of the stored probe image, gamma-space values; `0.22 x mean x 255` = the dielectric specular at normal
incidence, before intensity and gain). Lift = capture with interior probe intensity 1 minus intensity 0 (final layout, 1080p, look on: x1.3 evening, x2.0 night):

| Room | Probe mean luma (evening / night) | 0.22 x mean x 255 x gain (evening / night) | Measured lift, evening | Measured lift, night | Share explained |
|---|---|---|---|---|---|
| Living | 0.0453 / 0.0226 | 3.3 / 2.5 | WalkLiving 7.76, Sofa 5.82, Menu 5.62 | 3.65 | evening 43-59 %, night 70 % |
| Hall | 0.0296 / 0.0155 | 2.2 / 1.7 | 5.73 | 2.49 | 38 % / 70 % |
| Bedroom | 0.0734 / 0.0178 | 5.4 / 2.0 | 8.76 | 2.47 | 62 % / 81 % |

Measured: the lift is all specular and linear in the probe intensity (0.55 gives 0.55 x the lift, e.g. WalkLiving 19.31 + 0.55 x 7.76 = 23.58, captured 23.57), and it is what
lifts the blacks (p1 2.0 at intensity 0, 6.4 at 1 on WalkLiving). The 0.22 x mean rule ranks the rooms right (bedroom > living > hall in the evening) and explains 40-60 % of the
evening lift and 70-80 % of the night lift. Inferred, not measured: the rest is the Fresnel rise at grazing angles (floors, walls and ceiling seen edge-on reflect up to about
smoothness + 0.22 of the probe in the Standard shader) and the lamp side of the probe being brighter than its whole-sphere mean in the directions the camera reflects. The probe
image is stored as 1024 x 128 (8 slots of 128 for 6 faces); if two slots are empty the face mean is 4/3 of the logged value (not checked: the EXR is PIZ-compressed).

**Editor vs player.** The Editor capture matches the built player to about 0.5 luma; the player's bloom halo next to a lamp is about 20 % brighter than the Editor
capture, and the player mean reads about 0.5 higher (measured before this pass, LL13; left as is). Player WalkLiving is therefore expected at about 24.

Bake checks (final bakes, the scenes in `Assets/LookLab/Scenes/`):
```
FTF-BAKE Lightmapping.Bake() returned True after 51.1 s
FTF-BAKE lightmaps: 1 color pages [256x256], 1 directional pages, 1 shadowmask pages, mode Single, Dual
FTF-CHECK ReflectionProbes: PASS 4 probes, 4 baked, 1 box-projected, res 128,128,128,128
FTF-CHECK Lights: PASS 7 Mixed lamps, 11 Baked area lights, sun Realtime
FTF-CHECK MixedLampsBakeOutput=Mixed+shadowmask channel: PASS L_BedCeiling=Mixed/Shadowmask/ch1, L_Bedside=Mixed/Shadowmask/ch0, L_DeskLamp=Mixed/Shadowmask/ch0, L_FloorLamp=Mixed/Shadowmask/ch1, L_Hall1=Mixed/Shadowmask/ch2, L_Hall2=Mixed/Shadowmask/ch3, L_Pendant=Mixed/Shadowmask/ch3
FTF-CHECK MixedLamps.count=7 ranges 3.2..4.6: PASS
FTF-CHECK MixedOverlap<=4: PASS max overlapping Mixed lamps=4 at (4.75, 0.10, 1.50) (living), 7 active lamps
FTF-INFO MixedBoxGraph: overlapping boxes per lamp L_Pendant=3, L_FloorLamp=3, L_DeskLamp=3, L_Hall1=6, L_Hall2=3, L_BedCeiling=3, L_Bedside=3; a greedy 4-channel assignment fails in 0 of 5040 lamp orders
FTF-CHECK MixedChannelOrders=0 failing: PASS 0 of 5040 greedy lamp orders leave a lamp without a shadowmask channel (bounding-box overlap, G25)
FTF-BAKE page 0: 256x256, mean RGB 0.1224/0.1041/0.0901, mean luma 0.107, max 1.3447
FTF-BAKE probe RP_Living ... intensity 0.55: mean luma 0.0453, max 1.7002; RP_Hall 0.0296, max 1.54; RP_Bedroom 0.0734, max 1.583; RP_Exterior (intensity 1) 0.1
FTF-BAKE done: 13/13 checks pass, 51.1 s
Night: FTF-CHECK NoShadowmaskAtNight: PASS 0 shadowmask pages; page 0 mean luma 0.0993, max 0.2172; probes 0.0226 / 0.0155 / 0.0178; FTF-BAKE done: 12/12 checks pass, 52.5 s
```
(all other FTF-CHECK lines as in section 9, PASS.)

By eye (final frames against fig 4 / fig 1 / fig 11): the evening still reads as warm lamp-lit rooms (orange pools under the shades, bloom on the shades, dull red
dusk in the windows), but darker and flatter on the walls than the fig 4 F0093 frame (mean 40.8, a brighter frame than the scene mean 24.3); the lamp pools are small
because the ranges sit at the low end. The night is a dark near-neutral grey with blue only in the windows, as in fig 4 right.
