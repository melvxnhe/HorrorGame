# LIGHTING

How the demo set `Assets/LookLab/Scenes/LookLab_Evening.unity` is lit, so that later levels can be lit the same way.
`§` = section of the report (`docs/fears-to-fathom-visuals/README.md`). Every number below is in
`Assets/LookLab/Editor/SetLightingConfig.cs` or in the light tables of `SetBuilderLayout.cs`; tuning = changing a number and re-running the
two commands at the end. Deviations from the report: last section, with the `DECISIONS.md` row.

Status: **tuned** to the §10.12 evening luma targets (OPUS tuning pass, DECISIONS G13-G18); before/after in section 10. Light intensities are still the report's.

## 1. Render settings (set by the builder, §10.2 step 7, §10.3 steps 4, 12, 13)

| Item | Value | § |
|---|---|---|
| Pipeline / colour space / path | Built-in, Gamma, Forward (project settings from `FtfProjectSetup`) | 10.2 |
| Environment Lighting Source | **Color**, (0.158, 0.162, 0.165) (= (0.096, 0.098, 0.100) x 1.65) | 10.3 step 4 |
| Realtime GI / Realtime Environment Lighting | off / default (no effect with Color ambient) | 7, 10.3 step 8 |
| Fog | **off** | 10.3 step 13 |
| Skybox | `Sky_Dusk` (Skybox/Cubemap, `glasshouse_sunset_2k.hdr` as Cube): exposure 0.30, tint (0.72, 0.34, 0.20), rotation 180. Night: `Sky_Night` (`rogland_clear_night_2k.hdr`), exposure 0.6, ready for M3 | 10.3 step 12, G10 |
| Default reflection | Skybox, intensity 1 (interior probes override it) | |
| Quality (from `FtfProjectSetup`, unchanged) | Distance Shadowmask, Pixel Light Count 4, Hard and Soft Shadows, shadow distance 150, 4 cascades, aniso forced on, 2x MSAA | 10.2 step 6 |

## 2. Lights

| Light | Count | Values | Placement rule | § |
|---|---|---|---|---|
| **Sun** (Directional) | 1 | colour dusk (0.49, 0.18, 0.16), intensity 0.48, Mode **Realtime**, **Soft** shadows; direction (0.94, -0.21, 0.27) = 12 degrees above the horizon from the west-south-west | low through the west living-room window; patches land on the east wall and the floor. Night: (0.14, 0.25, 0.34), same intensity | 10.3 step 7 |
| **Baked fill** (Rectangle/Area) | 9 | white, intensity **0.2**, **Baked** only, 1.2 x 0.75..1.72 m, no shadows | 1 per window plus 1-2 per room ceiling, facing into the room (windows) or down (ceilings) | 10.3 step 5 |
| **Practical lamps** (Point) | 7 | colour (0.91, 0.55, 0.35), intensity **1**, Mode **Mixed**, **Soft** shadows, range 3.2-4.6 m | one per visible lamp fixture, just below the emissive shade; ranges per lamp below (tuned, G14). The light fixtures themselves cast no shadows (G16) | 10.3 step 6 |

Fill lights (`F_*`): living south window x2 (1.2 x 1.2 at x 2.0 / 3.2, z 0.3), living west window (1.2 x 1.6), living ceiling x1 (1.2 x 1.72 at (1.6, 2.55, 1.2)),
hall ceiling (1.2 x 0.75), hall window (1.2 x 0.75), bedroom window (1.2 x 1.2), bedroom ceiling x2 (1.2 x 1.72 at (14.4, 2.55, 2.0); 1.2 x 1.2 at (15.3, 2.55, 0.9)). 9 in total (G14).

Mixed lamps (`L_*`, position, range; tuned values, G14): Pendant (3.0, 1.98, 2.4) **4.0** (was 4.6); FloorLamp (4.75, 1.38, 4.0) 3.2; DeskLamp (5.45, 1.06, 0.56) **4.6** (was 3.2);
Hall1 (7.6, 2.4, 2.25) 3.2; Hall2 (10.8, 2.4, 2.25) 3.2; BedCeiling (14.4, 2.4, 2.0) **4.6** (was 4.0); Bedside (13.5, 1.02, 3.77) **4.6** (was 3.2). The pendant shade is 0.44 m wide (was 0.60).

**The 4-Mixed-overlap rule.** In Shadowmask mode Unity silently bakes a Mixed light that is the fifth to reach a point (and with Pixel Light Count 4 only four
lights per object are per-pixel). `SetBuilder.CheckMixedOverlap()` (run by every build and every bake) counts, for a 0.25 m grid at y 0.1 / 1.0 / 1.7 / 2.5
in every room, the lamps whose range sphere contains the point, and logs
`FTF-CHECK MixedOverlap<=4: PASS max overlapping Mixed lamps=N at (x,y,z)`. Current result: max 4 at (5.5, 0.1, 1.75), living room. Walls do not block
the sphere test, so it is conservative. Add a lamp or lengthen a range, rebuild, read the line.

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
| Reflection probes, interior | 3 (living, hall, bedroom) | **Baked**, resolution **128**, box projection **off**, importance 2, HDR |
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

## 7. Night readiness (M3, §10.3 step 11)

`SetBuilder.BuildNight()` / `BakeNight()` take the same geometry and layout with the `SetLightingConfig.Night` time set: Mixed lamps **inactive** (lamp shades non-emissive),
sun (0.14, 0.25, 0.34), `Sky_Night`, scene `LookLab_Night.unity` with its own lighting settings and bake. With no Mixed light enabled, no shadowmask page is written
(the bake check logs `NoShadowmaskAtNight`). The look preset for it is `WalkingDark` (gain x2.0). Batch: `SetBuilder.BuildNightBatch`, `SetBuilder.BakeNightBatch`, capture set `nightcheck` (walking views, WalkingDark); measured feasibility numbers in section 10. Nothing in the layout code depends on the time of day.

## 8. Commands

```
source Tools/unity/editor_env.sh
Tools/unity/run_method.sh LookLab.EditorTools.ArtImport.ImportBatch          # textures, materials, prefabs, skies (30 s)
Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BuildEveningBatch   # scene + FTF-CHECK MixedOverlap (15 s); a rebuild drops the old bake
Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BakeEveningBatch    # bake + FTF-CHECK lines + lightmap stats (about 60 s); pages as PNG in Captures/lightmaps/
Tools/unity/capture.sh evening                                               # 14 shots x 1080p / 1440p (about 11 min)
python3 Tools/look_check.py Captures/evening/
```

Dev: `FTF_BAKE_VARIANT="off:Bed|nofill|nomixed"` bakes with objects or light groups switched off without saving the scene (how artefact sources were bisected);
`Tools/unity/dev_cycle.sh`; capture sets `evposes` / `evdebug` (unfiltered views, `Captures/` not committed).

## 9. Checks of the last bake (`FTF-CHECK`)

```
FTF-BAKE start Evening: lightmapper=ProgressiveCPU samples direct/indirect/env=128/1024/256 bounces=2 filtering=Auto denoiserDirect/Indirect/AO=OpenImage/OpenImage/OpenImage cores=4
FTF-BAKE Lightmapping.Bake() returned True after 53.7 s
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
FTF-CHECK Lights: PASS 7 Mixed lamps, 9 Baked area lights, sun Realtime
FTF-CHECK MixedLamps.count=7 ranges 3.2..4.6: PASS
FTF-CHECK MixedOverlap<=4: PASS max overlapping Mixed lamps=4 at (5.50, 0.10, 1.75) (living), 7 active lamps
FTF-BAKE done: 12/12 checks pass
```
Standing checks after the tuning pass: see the end of section 10.

## 10. Measured (after the tuning pass)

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
