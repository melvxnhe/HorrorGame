# LIGHTING

**Which section is current:** the Look Lab = section 13; the town = section 14; the café = section 15; stations and train = section 16; what to do after a bake = section 17; trying out light = section 18. Sections 1 to 8 and 11 explain how the Look Lab is lit.

How the demo sets `Assets/LookLab/Scenes/LookLab_Evening.unity` and `LookLab_Night.unity` are lit, so that later levels can be lit the same way.
`§` = section of the report (`docs/fears-to-fathom-visuals/README.md`). Every number below is in
`Assets/LookLab/Editor/SetLightingConfig.cs` or in the light tables of `SetBuilderLayout.cs`; tuning = changing a number and re-running the
two commands at the end. Deviations from the report: section 11, with the `DECISIONS.md` row.

Status: **walk-mean pass** (2026-12-03, DECISIONS G28-G33; **section 13 is the current state and measurement**). The report's 23-24 (evening) and 12.5 (night) are judged as means over a scripted walk (G28), the albedo is back near the report's 0.5 (G29), the night fill is the report's 0.2 again (G20 removed). Earlier states: re-tune with reflections (section 12, G24-G27, superseded), M2 G13-G18, M3 G19-G23. Light intensities are all the report's; the evening interior reflection probes run at 0 and the evening lightmapper at indirect intensity 0.5 (G32; the report states neither).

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
| **Sun** (Directional) | 1 | colour dusk (0.49, 0.18, 0.16), intensity 0.48, Mode **Realtime**, **Soft** shadows; evening direction (0.94, -0.21, 0.27) = 12 degrees above the horizon from the west-south-west | low through the west living-room window; patches land on the east wall and the floor. Night: (0.14, 0.25, 0.34), same intensity | 10.3 step 7 |
| **Baked fill** (Rectangle/Area) | 9 | white, intensity **0.2** in both scenes (G31; was 0.36 at night, G20 removed), **Baked** only, 1.2 x 0.75..1.72 m, no shadows | 1 per window plus 1-2 per room ceiling, facing into the room (windows) or down (ceilings) | 10.3 step 5 |
| **Practical lamps** (Point) | 7 | colour (0.91, 0.55, 0.35), intensity **1**, Mode **Mixed**, **Soft** shadows, range 3.2-4.6 m | one per visible lamp fixture, just below the emissive shade; ranges per lamp below (tuned, G14). The light fixtures themselves cast no shadows (G16) | 10.3 step 6 |

Fill lights (`F_*`, G31): living south window (1.2 x 1.2 at x 2.0, z 0.3), living west window (1.2 x 1.6), living ceiling x2 (1.2 x 1.72 at (1.6, 2.55, 1.2) and (4.2, 2.55, 1.3)),
hall ceiling (1.2 x 0.75 at (9.2, 2.55, 2.25)), hall window (1.2 x 0.75), bedroom window (1.2 x 1.2), bedroom ceiling x2 (1.2 x 1.72 at (14.4, 2.55, 2.0); 1.2 x 1.2 at (15.3, 2.55, 0.9)). 9 in total;
the second living south-window fill (3.2, 1.5, 0.3) and the second hall ceiling fill (7.0, 2.55, 2.25) were removed in the walk-mean pass (G31).

Mixed lamps (`L_*`, position, range; walk-mean values, G31): Pendant (3.0, 1.98, 2.4) **3.5**; FloorLamp (4.75, 1.38, 4.0) 3.2; DeskLamp (5.45, 1.06, 0.56) 3.2 (shadowmask channels, G25);
Hall1 (7.4, 2.4, 2.25) **3.2**; Hall2 (11.9, 2.4, 2.25) 3.2; BedCeiling (14.4, 2.4, 2.0) **3.6**; Bedside (13.5, 1.02, 3.77) **3.6**. The pendant shade is 0.44 m wide.

Earlier ranges: pendant 4.6 -> 4.0 (G14) -> 3.4 (G23) -> 3.5 (G25); desk lamp 4.6 (G14) -> 3.2 (G25); hall 1 x 7.6 -> 7.4, 3.2 -> 3.6 (G25) -> 3.2 (G31); hall 2 x 10.8 -> 11.9 (G25);
bedroom ceiling 4.0 -> 4.6 (G14) -> 4.4 (G25) -> 3.6 (G31); bedside 3.2 -> 4.6 (G14) -> 4.4 (G25) -> 3.6 (G31).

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
| Indirect Intensity | **0.5 in the evening**, 1 (default) at night (G32, lever 5: §10.3 step 8 says the original lightmapper is unknown) |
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
| Reflection probes, interior | 3 (living, hall, bedroom) | **Baked**, resolution **128**, box projection **off**, importance 2, HDR, **intensity 0 in the evening, 1 at night** (G32; was 0.55 in both, G27). Capture points (G26): living (2.0, 1.0, 1.5), hall (9.2, 1.0, 2.25), bedroom (14.0, 1.0, 2.6), away from the lamps; influence boxes on the rooms: living centre (3.0, 1.3, 2.25) 6.2 x 2.6 x 4.7, hall (9.2, 1.3, 2.25) 6.0 x 2.6 x 1.8, bedroom (14.4, 1.3, 2.0) 4.4 x 2.6 x 4.4 (`ReflectionProbe.center` holds the offset) |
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
- Albedo: material `_Color` tints only darken neutrally (equal R, G, B) so each surface keeps its texture's hue; effective albedo of the big surfaces about 0.5 (G29, table in section 13).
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
(0.158, 0.162, 0.165), the same 9 fills at the report's **0.2** (`SetLightingConfig.NightFillIntensity`, G31; 0.35 in M3 and 0.36 in the re-tune, G20, both superseded). Night sun direction (-0.35, -0.70, -0.62): moon from the north-north-east, 44 degrees up (G30). Own `LookLab_Night.lighting` with the evening settings. Look preset `WalkingDark` (gain x2.0).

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
capture sets `evposes` / `evdebug` (unfiltered views, `Captures/` not committed).

## 9, 10 and 12: moved

The old bake log, the first tuning pass and the re-tune with reflections (2026-12-02, DECISIONS G13-G27) are superseded by section 13. They stand in [Design/HANDOVER_HISTORY.md](Design/HANDOVER_HISTORY.md), "Look Lab light". The bake checks (`FTF-CHECK`) still run after every bake of the Look Lab: 13 in the evening, 12 at night, all PASS (13.4).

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
| ~~Night fill intensity 0.36 (report 0.2)~~ removed in the walk-mean pass: night fill 0.2 | G20, G31 |
| Desk seated view, EdgePrint and Menu poses, per-state FOV, print raised | G21 |
| Night sky tint / exposure | G22 |
| Pendant range 3.4 | G23 |
| ~~Re-tune with reflections: albedo tints~~ superseded by G29 | G24 |
| Lamp ranges / placement, shadowmask channel check, fill move | G25 |
| Reflection probe capture points, own-material smoothness | G26 |
| ~~Interior reflection intensity 0.55~~ superseded by G32 | G27 |
| Walk-mean measurement: the report's 23-24 / 12.5 judged as means over a scripted walk | G28 |
| Albedo tints: neutral, effective albedo about 0.5 (report §6.1 0.54) | G29 |
| Night moon direction from the north-north-east (§7: no directional light indoors) | G30 |
| 9 shared fills (report ~30 per house), lamp ranges | G31 |
| Evening: interior reflection intensity 0 and lightmapper indirect intensity 0.5 (report states neither; night 1 / 1) | G32 |
| EdgePrint (b) ROIs on the print's art; evening blacks p1 <= 6 on 89 % of walk frames (target 90 %) | G33 |

## 13. Walk-mean pass (2026-12-03, DECISIONS G28-G33; current state)

**Why.** An independent review compared the re-tuned set (section 12) with the report: §6.1 measures Episode 1's albedo textures at mean luminance 0.54,
median saturation 0.18 ("the darkness is not in them"), and §7 puts the darkness in low light. Section 12 did the opposite: tints took the effective albedo
to 0.22-0.29, near-neutral, three of them blue-shifting colour corrections, and single lamp-facing views (3 lamps in frame) were forced to 23-24. The report's
23-24 (evening) and 12.5 (night) are **means over the longplay's walking seconds** (fig 4: "Walking-camera mean luma, longplay 1-s means 24.3 ... not from
the two frames shown"; §7, §10.12 item 4); the one lit frame it shows (F0093, 4 lamps) reads 40.8, R/B 2.63, p1 about 5.3. So: albedo back near the report,
the report's light values kept, brightness judged as a **walk mean** (G28). Section 12's per-frame targets are superseded.

### 13.1 Walk-mean measurement (G28)

`LookCapture` sets `evwalk` / `nwalk`: a scripted walk along `SetBuilder.WalkRoute`, **one frame every 0.75 m of path** (46 frames), eye 1.6 m, looking along
the direction of travel, pitch -5 degrees, FOV 60, preset WalkingLit / WalkingDark, whole look on, fixed clock, 1920x1080. The sidecars skip check (d): no
per-frame mean target. `Tools/walk_mean.py <dir> --target 23.5 --tol 0.5` prints per frame mean luma (Rec.601, 0-255), p1, R/B (ratio of channel means),
saturation (HSV saturation of the frame's mean colour, as the earlier stats), blue-dominant share (B > 1.3 R and B > 20), then the walk mean (mean of the
per-frame means), min / max, mean R/B, mean saturation, share of frames with p1 > 6, PASS/FAIL, exit code 0/1. Sofa look-around: `evsofa` / `nsofa`, the Sofa
pose (seated, FOV 55.4, SeatedLit / SeatedDarkNoGain) turned by -40, -20, 0, +20, +40 degrees (reported, not tuned for). The night pose set no longer has `AwakeBed` (Episode 1 has no awake-bed state in the night scene, §4.2, reviewer A8); DrowsyBedDark stays.

Route (x, z in metres; defined once from the layout before any tuning, never moved; >= 0.4 m from walls and tall furniture, low furniture below eye height
may come closer in plan; the bedroom door passage has about 0.35-0.4 m to the jamb and the open leaf):

| # | Waypoint | Leg |
|---|---|---|
| 0 | (5.0, 2.2) | start, living room inside the hall door |
| 1 | (5.0, 3.3) | north along the east wall (floor lamp, north wall) |
| 2 | (4.2, 2.0) | south-south-west (desk, desk lamp, south window) |
| 3 | (1.3, 1.7) | west across the room to the west window |
| 4 | (1.0, 2.4) | north-north-west into the dark north-west corner (armchair, bookcase) |
| 5 | (2.3, 2.0) | east-south-east between armchair and coffee table |
| 6 | (2.3, 3.15) | north to the sofa and north wall |
| 7 | (2.3, 1.9) | south to the south window |
| 8 | (5.2, 2.2) | east to the hall door |
| 9 | (6.6, 2.25) | through the door |
| 10 | (11.8, 2.2) | along the hall |
| 11 | (12.9, 2.15) | through the bedroom door |
| 12 | (13.3, 1.0) | bedroom: south towards the window |
| 13 | (15.0, 0.85) | east along the south wall (window, wardrobe) |
| 14 | (13.2, 1.3) | back west (bookcase, door) |
| 15 | (13.25, 2.0) | north to the bedside lamp and the bed head |
| 16 | (12.9, 2.15) | to the door |
| 17 | (11.8, 2.2) -> (6.6, 2.25) -> (5.0, 2.2) | back along the hall to the start (end point not shot again) |

Path 34.5 m: frames 0-17 living room, 18-27 hall, 28-35 bedroom, 36-45 hall and back. A dev sample of every 3rd frame (`-ftfEvery 3`) read within 0.1 of the
full set on the baseline (evening 21.57 vs 21.48, night 14.22 vs 14.12). Viewed: no frame is inside geometry; some frames look at a wall from 1-1.5 m.

### 13.2 Albedo (G29)

Texture mean = mean of the gamma-encoded colour map, luminance Rec.601 (the way §6.1 measured the Episode 1 textures); effective = tint x texture mean.
Tints darken neutrally (equal R, G, B) or not at all, so every surface keeps its texture's hue. Wallpaper normal strength 0.3 and the G13 asset fixes (coffee
table, sofa fabric (0.62, 0.62, 0.55), neighbour houses) kept.

| Material | Texture | Texture mean RGB, luma, median sat | Tint before (G24) -> effective luma, sat, R/B | Tint now -> effective RGB | Effective luma, sat, R/B |
|---|---|---|---|---|---|
| Wallpaper (living walls) | Wallpaper001A | (0.877, 0.881, 0.862), 0.878, 0.02 | (0.269, 0.258, 0.256) -> 0.229, 0.06, 1.07 | 0.60 -> (0.526, 0.528, 0.517) | **0.527**, 0.02, 1.02 |
| Plaster (hall, bedroom walls) | PaintedPlaster017 | (0.745, 0.748, 0.732), 0.745, 0.02 | (0.390, 0.380, 0.388) -> 0.286, 0.02, 1.02 | 0.70 -> (0.521, 0.523, 0.513) | **0.522**, 0.02, 1.02 |
| Ceiling | Plaster002 | (0.850, 0.837, 0.823), 0.839, 0.03 | (0.266, 0.259, 0.256) -> 0.219, 0.07, 1.07 | 0.60 -> (0.510, 0.502, 0.494) | **0.504**, 0.03, 1.03 |
| Carpet | Carpet016 | (0.736, 0.691, 0.578), 0.691, 0.21 | (0.341, 0.350, 0.407) -> 0.244, 0.06, 1.07 | 0.72 -> (0.530, 0.497, 0.416) | **0.498**, 0.21, 1.27 |
| Wood floor | WoodFloor070 | (0.349, 0.212, 0.053), 0.235, 0.86 | (0.50, 0.70, 1.00) blue-shift -> 0.145, 0.70, 3.29 | none (1) | **0.235**, 0.85, 6.59 |
| Trim (skirting, casings) | Wood049 | (0.483, 0.388, 0.304), 0.407, 0.37 | (0.60, 0.70, 0.85) blue-shift -> 0.276, 0.11, 1.12 | none (1) | **0.407**, 0.37, 1.59 |
| Dark wood (wardrobe doors, frames) | Wood029 | (0.378, 0.206, 0.083), 0.243, 0.78 | (0.60, 0.85, 1.00) blue-shift -> 0.180, 0.64, 2.74 | none (1) | **0.243**, 0.78, 4.57 |

Area-weighted (walls about 128 m2 at 0.52, ceilings 51 m2 at 0.50, wood floor 39 m2 at 0.235, carpets 12 m2 at 0.50, trim small): about **0.47** (G24: about 0.22).
The wood floor and dark wood cannot reach 0.45 under a darken-only tint; they are the textures' own values. Furniture models (bed, desk, nightstands, chair,
armchair, shelf) stay untinted with their Poly Haven albedos; door leaf (0.55, 0.55, 0.50), wardrobe paint (0.62, 0.60, 0.54) unchanged.

### 13.3 Levers and measured effects (in the Lead's order)

Walk means at 1080p; "sub" = every 3rd frame (16 frames), otherwise the full 46. p1 share = frames with p1 > 6.

| Step | Change | Evening walk (p1 share) | Night walk | Note |
|---|---|---|---|---|
| baseline | section 12 state (G24 tints, 11 fills, night fill 0.36, reflections 0.55) | 21.48 (33 %) | 14.12 | night blue-dominant 1.73 % (patches on walls/floor) |
| 1 albedo | G29 tints; also reflections 1.0 (lever 4 "try 1.0 first"), night fill 0.2, night sun (G30) | 37.26 sub (100 %) | 13.55 sub | albedo x2.2 on the walls roughly doubles every term; night at the report fill already near 12.5 |
| 2+3 fills, ranges | fills 11 -> 9 (living south B, hall ceiling B), all lamp ranges 3.2 | 33.82 sub (94 %) | **12.20 sub** | night PASS at fill 0.2; 2 fills = -1.35 night, ranges+fills -3.4 evening |
| 5 indirect | lightmapper indirect intensity 0.5 (both scenes) | 28.93 sub (94 %) | 11.02 sub | bounce of lamps and fills halved |
| 4 reflections | interior probes 1 -> 0.5 / 0.25 / 0 (capture-time override, dev) | 25.95 / 24.46 / 22.97 sub (50 / 19 / 12 %) | 10.01 / - / 8.98 sub | linear, about -5.9 evening per unit; the only lever that moves p1 by more than 1 level |
| 4 reflections, full | 0.1 / 0 | 23.23 (15 %) / 22.62 (11 %) | - | |
| 3 ranges | refl 0: pendant 3.5, hall 1 3.6, bedroom ceiling 3.6, bedside 3.6 | 24.11 (13 %) | - | +1.5 mean, +1 frame over p1 6 (hall frames 40-41) |
| 3 ranges | hall 1 back to 3.2 | **23.55 (11 %)** | - | final evening |
| night | own settings: reflections 1, indirect 1 (Unity defaults), fill 0.2 | - | **12.33** | final night; blacks met with reflections on |

Physics in one line: at night only fills, ambient and their bounce (plus specular reflections) light the rooms, so night ~ fills; in the evening the lamps
add about 2-3 times that, mostly as bounce off the 0.5 walls, which also lifts the darks. Indirect 0.5 and reflections 0 in the evening cut exactly that
lift; at night neither is needed.

### 13.4 Final values

| Item | Evening | Night | Report | DECISIONS |
|---|---|---|---|---|
| Fills | 9 at 0.2 (living 4: south window, west window, 2 ceiling; hall 2: ceiling, window; bedroom 3: window, 2 ceiling) | same 9 at **0.2** | 0.2, ~30 per house at windows and ceilings | G31 (G20 removed) |
| Lamp ranges | pendant 3.5, floor 3.2, desk 3.2, hall 1 3.2, hall 2 3.2, bedroom ceiling 3.6, bedside 3.6 | inactive | 3.2-4.6 | G31 |
| Interior reflection intensity | **0** | 1 | not stated | G32 |
| Lightmapper indirect intensity | **0.5** | 1 | not stated (lightmapper unknown, §10.3 step 8) | G32 |
| Sun / moon direction | (0.94, -0.21, 0.27), 12 degrees, from west-south-west | **(-0.35, -0.70, -0.62)**, 44 degrees, from north-north-east | not stated; §7 "interiors receive almost no directional light" | G30 |
| Fixed (untouched) | ambient (0.158, 0.162, 0.165), lamp (0.91, 0.55, 0.35) x 1, sun 0.48 Realtime and colours, gains x1.3 / x2.0, PPv2 profile, `Assets/FtfLook`, lightmap settings §10.3 step 8, emissive shades, probe count/size/modes | | | |

Bake checks: evening 13/13 PASS (`MixedLampsBakeOutput` PASS: every lamp Mixed/Shadowmask with a channel; `MixedChannelOrders=0 failing: PASS 0 of 5040`),
night 12/12 PASS (`NoShadowmaskAtNight` PASS); `LookVerify.Run` 49/49 PASS.

### 13.5 Results (final captures, sidecar commits 2dabeb6 / 9003150)

Walk sets (`Captures/evening-walk`, `Captures/night-walk`, 46 frames each, `Tools/walk_mean.py`):

| Set | Walk mean (target) | Min - max | Mean R/B (report) | Mean sat (report) | p1 > 6 | Rooms (living / hall / bedroom) | Blue-dominant px |
|---|---|---|---|---|---|---|---|
| Evening, before (section 12 state) | 21.48 | 11.36 - 42.70 | 2.30 | 0.56 | 33 % | 22.47 / 20.54 / 21.59 | 0.00 % |
| **Evening, after** | **23.55** (23.0-24.0) PASS | 11.67 - 56.34 | **2.44** (2.36) | **0.59** (0.59) | **11 %** (target <= 10 %) | 26.95 / 22.34 / 18.92 | 0.00 % |
| Night, before (fill 0.36) | 14.12 | 10.59 - 20.26 | 1.12 | 0.11 | 0 % | 14.50 / 13.59 / 14.59 | 1.73 % |
| **Night, after (fill 0.2)** | **12.33** (12.0-13.0) PASS | 6.43 - 21.28 | **1.16** (1.12; 1.08-1.26) | **0.14** (0.18) | **0 %** | 14.29 / 10.65 / 12.11 | 1.31 % (windows only) |

Evening frames over p1 6: 0 and 1 (living room start, facing the floor lamp at 1-1.5 m: means 42.0 and 56.3, p1 8.6 and 11.8; the lamp's bloom veils
the frame), 33 (bedroom towards the bedside lamp, 6.9), 40 and 41 (hall heading west, 6.9 and 6.5). Frame 1 (56.3) is above the "about 40" of F0093: a
1 m view of a shade at emission 1.2 with bloom 3.26.

Fixed poses at 1080p (no per-frame mean target any more; check (d) keeps blacks only, sidecar `expectLuma` [0, 255]):

| Pose | State | Mean before -> after | p1 before -> after | R/B before -> after |
|---|---|---|---|---|
| WalkLiving | WalkingLit | 23.57 -> 27.46 | 4.7 -> 2.1 | 2.26 -> 2.38 |
| WalkBedroom | WalkingLit | 22.21 -> 19.65 | 5.4 -> 1.3 | 2.45 -> 2.50 |
| WalkHallway | WalkingLit | 21.51 -> 24.68 | 5.1 -> 2.3 | 2.37 -> 2.65 |
| Sofa | SeatedLit | 21.24 -> 24.24 | 4.8 -> 3.0 | 2.52 -> 2.68 |
| Menu | Menu | 22.54 -> 24.74 | 5.1 -> 2.8 | 2.10 -> 2.19 |
| WalkLiving | WalkingDark | 13.01 -> 11.99 | 3.9 -> 3.2 | 1.22 -> 1.23 |
| WalkBedroom | WalkingDark | 11.78 -> 9.81 | 2.6 -> 2.0 | 1.28 -> 1.31 |
| WalkHallway | WalkingDark | 12.33 -> 7.34 | 2.0 -> 2.0 | 1.10 -> 1.21 |
| Sofa | SeatedDarkNoGain | 8.88 -> 9.13 | 2.0 -> 2.0 | 1.13 -> 1.06 |

Sofa look-around (1080p, yaw -40 / -20 / 0 / +20 / +40): evening SeatedLit 30.13 / 23.93 / 24.23 / 20.07 / 19.75, mean **23.62** (R/B 2.69, p1 2.8-3.5);
night SeatedDarkNoGain 6.04 / 8.13 / 9.13 / 8.66 / 10.45, mean 8.48 (no gain, no target).

Night moonlight (G30): blue-dominant share on the night walk 1.73 % -> 1.31 %; the patches on walls and floor are gone (frames 14-16 and 22-24 had 3-7 %,
now below 0.5 %); what remains is the moonlit yard, fence and sky through the windows (checked by eye on 3 frames with the blue mask).

`look_check`: evening 32/32, night 26/26, evening-walk 46/46, night-walk 46/46, evening-sofa 5/5, night-sofa 5/5 PASS (walk and look-around frames skip (d) and (b); the pose sets' beauty poses run (d) as blacks only). `walk_mean.py`: evening PASS, night PASS.

**Not met:** target 3 asks p1 <= 6 on at least 90 % of the walk frames; the evening walk has 41 of 46 (89 %). Every lever that lowers the five frames
also lowers the walk mean below 23 (reflections 0 with all ranges 3.2: 22.62, still 5 frames); see DECISIONS G33.

### 13.6 Built player (final integration run, commit 8efa62d)

The Linux player agrees with the Editor capture: evening walk mean 23.78 (Editor 23.55), night 12.35 (12.33); single views within 0.5 in the evening (WalkLiving 27.91 / 27.46) and within 0.05 at night. Evening frames with p1 <= 6: 40 of 46 in the player (41 in the Editor). The menu rig now looks at the house from the south garden (pose `Menu`, DECISIONS LL21): 22.57 without the canvas, 25.9 with it in the player. Rows in LOOK_LOG "Final integration run".

## 14. Light in the town (phase FR, state of 2026-12-24; DECISIONS FR-160..FR-199, FR-230..FR-236, FR-290..FR-344, FR-438, FR-442, FR-465, FR-508, FR-550..FR-554, FR-562, FR-576..FR-582, FR-591..FR-597, FR-611, FR-613, FR-618..FR-628, FR-647..FR-651, FR-657, FR-660)

All numbers are in `IwTimeSet` and the constants round it in `Assets/Iwatsuki/Editor/IwWorldConfig.cs` ("THE LIGHT BALANCE"). Each number stands once in this section; change it here when you change the code (`Tools/check_docs.py` compares the main ones). Where they came from: `Design/FullReview/graphics/r1/V1_result.md`, `V2_result.md`, `G1_result.md`, `r2/P1_result.md`, `r3/Q1_result.md`; the last tuning of the evening is FR-508.

### 14.1 Sky, sun, moon, mirrors

| | Evening | Night | Day |
|---|---|---|---|
| Sky exposure (tint 0.5; shader `Iwatsuki/Sky`, own pictures, FR-231) | 0.65 (FR-508, FR-611) | 0.55 | 0.8 (FR-592); the photograph is turned to the sun light in the picture file (FR-591) |
| `Sun` / `Moon`: colour | (0.49, 0.18, 0.16) | (0.14, 0.25, 0.34) | (1.0, 0.95, 0.86) |
| ... azimuth of the object (the sky turns with it) | 287 | 120 | 245 |
| ... mode, strength, elevation, width | Baked, 0.48, 13 degrees high, 32 wide | Baked, 0.20, 25 high, 7 wide | Mixed for its bounced light only (`sunBounce` 1, scene mode Baked Indirect, FR-593), 0.85, 42 high; light and shadows at run time |
| `SkyGlow` (second Baked directional light, FR-290) | (0.40, 0.30, 0.42) x 0.3 from 300 / 38, 80 wide: the afterglow | (0.36, 0.33, 0.36) x 0.12 from 200 / 24, 75 wide: the town's light over the roofs | none |
| Indirect light x | 0.55 | 0.1 | 1.0 |
| Flat ambient | the report's (0.158, 0.162, 0.165) | the same | (0.41, 0.45, 0.50) (FR-593) |
| Global reflection intensity | 0 | 0 | 0.5 |
| Sky mirrored in glass, paint, metal (`ReflDusk` / `ReflNight` / `ReflDay`), full from a baked luma of | 2.05, 0.06 | 2.0, 0.03 | 0.5, 0.25 |

- All three skies carry the edge of the town along the horizon (low roofs, trees, far flats, 1 to 3.5 degrees; `with_skyline` in `make_skies.py`, FR-595): it shows only where no house stands in the way. `EnsureSkies` and `IwWorldValidate` draw the sky and check that its sun or moon stands where the light comes from.
- By day the picture of the sky is cut at 12 (`DAY_WHITE` in `make_skies.py`, FR-657): the bare sun disc would get into the reflection probes and glare in the shade. Leaves take the sun 1.3 fold (`IW/Foliage`, FR-660); only the day has a sun at run time.
- In the evening and at night the town has no Realtime sun: every shadow of the sky light is in the lightmap. A change of sun, moon or glow needs a bake. Only the sky exposure and the mirror strength do not.
- The rail scenes have the same wide Baked sun or moon and the same `SkyGlow` (`RailScenes.AddSky`, FR-482), turned by 43 degrees into their own axes, as `IwSky` turns the sky there. Inside the running train both are at half at night (FR-224). By day a rail scene would get the Realtime sun.
- Wet-looking ground mirrors the sky at a grazing angle (`IW/Town`, `_SkySheen`; asphalt and road paint take a quarter, other ground an eighth) and shows the highlight of baked lamps. The highlight comes from the directional lightmap, so it needs `Directional` mode (FR-300). Both follow `ReflDusk` and the lamps by themselves.
- Lamps of cars: head 3.0, tail 1.3, brake 3.0 (emission); their light on the road is 1.7 and 3.5 times the road's own colour at an ambient of 0.16.
- Car paint draws the row of street lamps as a line along shoulder and roof edge (`_LampLine` in `Tools/world/materials/looks/vehicles.json`, FR-465). It is no light and needs no bake.

### 14.2 Lamps (`IwWorldBuilder.Lighting.cs`)

- The layout has 77 lamps (`iwatsuki_layout.json`, "lamps"): 44 street lamps and 33 small ones. A street lamp is two lights: a core spot and a Baked fill point (`Fill`) that reaches the wall behind the pole. The fill has 0.5 (evening) / 0.55 (night) of the core, times 2.5 at road poles, 0.6 at security lamps and 0.5 at port posts, and reaches 4 to 8 m by kind. Cone angles: pole 74 (7.2 m high, tilted 10 degrees), lane 96 (4.8 m), security lamp 100 (4.5 m), port post 100, lantern 86.
- What a baked lamp gives (measured on the full bake, FR-623): strength^2.2 x cosine / (1 + 25 d2 / range2) in linear light, less from 0.8 of the range on, nothing at the range; the picture shows the 1/2.2 power of it. So the falloff looks flat and the end of the range looks like an edge: a small lamp near a wall needs a range that ends beyond that wall, with less strength. `fill` in a layout lamp multiplies its second light alone (`lamp_sec_rail_road_R03` 1.4: only the fill reaches the retaining wall, FR-624; `lamp_r122_L04` 0.35: a pale wall 2.4 m away burnt to white, FR-705).
- `throw` in a layout lamp is a second Baked cone from the same head (`Throw`: bearing, degrees under the horizon, cone, range, strength x core x fill factor), as soft as the pools. Two lamps have one: `lamp_rail_road_R02` lights the retaining wall with it in place of its fill, whose end drew a hard arch there (FR-702), `lamp_rail_road_R04` the sign and barrier of the level crossing (FR-704). Table `THROW` in `lights_r2.py`.
- The rim of a pool is soft: `IwWorldBakeLights.cs` gives the baker the inner angle, `LampInner` = 0.3 of the cone (FR-291). This holds for spots directly under `Lighting/Lamps`; station lamps are baked as Unity does it, and so are those of the café without an `inner` share in `cafe.json` (its ceiling and aisle spots have one, FR-720). The outer angle sets the size of a pool, and the size sets the walk mean more than the strength does.
- Seven lamps are Mixed (at most 2 overlap, limit 4), x1.8 (`MixedCoreBoost`) with bounce / 1.8 against the steeper run-time falloff: the core of six street lamps, and the spot under the willow. At run time a spot knows no inner angle and Unity's own cookie ends in a hard rim, so each has a cookie with the fall of the baked cones (`LampCookie` in `IwWorldBuilder.Lighting.cs`, one picture of 128 px for each width of cone in `Assets/Iwatsuki/Generated/Light`, FR-703); the baker does not get it. Everything else is Baked. Strength varies by ±12 % by name; two tired lamps run at 72 %.
- Strength factors, evening / night: pole 2.3 / 1.0, lane 2.5 / 1.0, security 2.2 / 1.15, lantern 1.7 / 1.05, port 1.35 / 0.55, small 1.1 / 0.6 (all small kinds but the next two), park 1.9 / 0.95 (`park_post`, `relay_mast`). By day all lamps are off.
- One long dark stretch on purpose: `rail_road_R01` and the retaining wall. The old tube at `lamp_sec_lane_mound_R03` is a box that takes baked light away for a moment (`Iwatsuki/LampDip`, FR-388), not a light.
- Small lamps `lamp_g2_*` (FR-292, FR-438; written by `Tools/world/layout/lights_r2.py`): kinds `votive`, `eave_bulb`, `canopy`, `canopy_eve`, `park_post`, `relay_mast`, `wall_arm` (enamel shade on an arm over a shutter, 146 degrees), `wall_box` (bulkhead lamp on a house wall, a point 0.24 m in front of it, or `reach` m: 0.44 at the flats' gable and at the mound foot, FR-576, FR-577), `board_arm` (enamel shade over the town map, FR-579), `soffit_row` (seven panels under the canopy of the store, one Baked area light of `size` for the row, FR-580) and `ground_spot`. One light each, no fill. `canopy_eve` is off at night.
- `ground_spot` is the lamp under the willow on the plaza (FR-509, FR-578): 124 degrees wide with a rim that fades, aimed 45 degrees up, intensity 2.4 in the layout, 2.2 m from the trunk on the far side of the flower ring: it lights the trunk from the ground up and burns neither the bark nor the flowers (FR-700). It is Mixed, because the tree is lit by probes and a baked lamp would not reach it. `"bare": true` = the fitting belongs to somebody else (the paper lantern at the shrine hall); `"fitting"` = a fitting other than that of the kind (FR-456; no lamp uses it now). The fittings are the chunk `Light_Fittings` (`Tools/world/blender/light_build.py`), lit by probes, not in the bake, no shadow, because the light sits inside the lantern.

### 14.3 What glows gives light (`IwWorldBuilder.LightSources.cs`)

- The builder finds glowing faces by material, joins them to panels and puts one Baked rectangle in front of each shop window, sign band and row of vending machines, a point at each lit door lamp and in the phone box. New buildings get their light by themselves. Factors, evening / night: shop and sign 0.85 / 0.45, vending 1 / 0.7, phone box 1 / 0.55, porch 1 / 0.42. A door lamp reaches 4.5 m, at night less where a car is parked: a car takes one probe for its whole body, so the light ends 0.6 m before its middle, 2.4 m at least (FR-709).
- Some pane materials are not drawn bright themselves; their emission only says colour and strength of the light in front: `IW_Bldg_ShopGlassLit_<Cool|Doll|Keep|Sweet|Cafe>` (shop rooms) and `IW_Bldg_StoreGlass` (the store).
- The shop rooms and the store are real rooms with vertex light (`IW_Bldg_ShopRoom`, `_Light` 2.0 evening, 0 at night but for one lamp, `_LampLeft`; `IW_Bldg_StoreRoom`). No lightmap, no probes, no shadow (`IwWorldBuilder.Fronts.cs`).
- Doors: `IW_Window_LitDoor` = hall light behind the door glass, dark at night; `IW_Window_LitDoorAll` = on all night, dimmed. 87 of 309 doors in the evening, 12 at night (FR-310).
- Windows: 29 % lit in the evening, 14 % at night (18 % with the back yards).
- Light of a lit window or house door on the wall round it (`Tools/world/blender/window_rims.py`, one `IW_Window_LitRim_<wall picture>` for each wall picture, shader `IwWindowRim`, FR-562): a copy of the wall 5 mm in front of it that adds light = picture of the wall x its colour x light of the room x size of the window. Strength 0.32 of the light in the window right under it, a third of that above it, unlike on the two sides (FR-619), in the evening and at night; none by day. Strips on the inside of the frame and on the sill take more. Not in the bake.
- The big glass halls (`IW_HALL` in `IwWindow.shader`, FR-442) turn a little more than half of their lamps off at night. They learn that it is night from the sky material (`_Night`).
- The night has gain x2.0 against x1.3, so what glows needs less emission there: twins `<Name>_Night` and `night_emission` in `Tools/world/materials/looks/night.json` (vending fronts and `IW_Vend_Kit` 0.6; FR-235).
- By day the materials of `DayNoEmissionPrefixes` are dark (street lamps, lit windows, house fronts).

### 14.4 Lightmap and probes

- Density by chunk and by distance to the walk routes: `TexelTable` in `IwWorldBuilder.LightmapScale.cs`, for example roads 3.5 / 2.5 / 1.5 texels per metre (up to 12 m / 30 m / beyond), walls 3 / 2 / 0.75, houses 2.5 / 1.25 / 0.6, the shrine 10. The log line `FTF-BUILD lightmap density` gives the texels per chunk. A new chunk without a row gets 1.5 on average over its whole page, gaps included, so its faces get less; a chunk with wide gaps must have a row (poles and lamps, FR-648).
- Flat chunks bring their own lightmap UVs (`Tools/world/blender/ground_uv2.py`): a new one goes into `FILES` there and into `IwImportRules.PlanLightmapUv`. Small parts from different places lie 1.3 m apart on their page (`gap=PAGE_GAP` in `streets_edges.py`; soil pieces FR-638, strips FR-647; `--check` finds nearer ones). Buildings, walls, poles, railway and mound get them in the FBX import (`IwLightmapUv.cs`; a new kind goes into `GapFor` and needs a row in `TexelTable`). A mesh without lightmap UVs is given to the probes before every bake (`EmptyLightmapUvs`).
- Baked AO on, 1.5 m. Pages of 1024, Shadowmask (day: Baked Indirect, FR-593: no shadowmask pages), Directional.
- Lit by probes instead: wires, `Nature_MoundTrees`, `Nature_Weeds`, `Nature_WeedsVerge`, kit plants, `Light_Fittings`, `Nature_Shrine_detail` (own probe volume). Plant chunks have one LightProbeProxyVolume per cell, a point every 1.9 m (`IwWorldBuilder.Plants.cs`, FR-236). Two street trees that stand beside a phone box or a drinks machine have one of 4 x 8 x 4 points each, all other trees one light for the whole crown (FR-650). They cast baked shadow. A probe inside a crown is dark on purpose; one inside a trunk, a wall or the mound blackens the plants round it.
- About 14,000 light probes (2026-12-23: evening 13,988, night 14,037, day 12,983; `ProbeBudget` 14,500, FR-552) plus the group `ShrineProbes` (`IwWorldBuilder.Probes.cs`): rings round lamps, props and trunks, rows along windows and lanes, heights 0.1 / 0.5 / 2.5 / 6 m. Bake check: at most 1 % black probes beside the roads.
- Contact shadows and the coloured light of signals and crossing lamps lie on the ground as meshes (`IwWorldBuilder.LightPools.cs`, `IwLightBreath`; they end at 95 m, edges and strips at 110 m, FR-234). Lamp pools are in the lightmap only.
- Moving cloth (FR-381): laundry near the routes stands on probes, one renderer per house. The scaffold sheets of `b_mound_apartment80s` have a renderer and a lightmap of their own. House chunks keep a slot `*_Still` that draws nothing (`Iwatsuki/Hidden`).
- Cars, bus and taxi: the light of their own cabin lamps is in the vertex colour (`_CabinLight` in `Iwatsuki/Cabin` and `Iwatsuki/Person`, `Tools/world/blender/cabin_light.py`); one `ProbeAnchor` per vehicle gives the light from outside.
- Far versions (mound wood, shop rooms) take their light from the place of the near version and have no lightmap (FR-272).

## 15. The café (phase FR; DECISIONS FR-210..FR-218, FR-260..FR-266, FR-294, FR-350..FR-358, FR-490..FR-497, FR-513, FR-532, FR-583..FR-589, FR-608, FR-629, FR-641..FR-645, FR-659, FR-720..FR-727)

**Lightmap.** The café chunks bring their own second UV set (`Tools/world/cafe/cafe_lightmap.py`): charts to scale, three texels apart (FR-644: with two, dark things took light from bright neighbours on the page), a page per object. `density()` in `cafe_build.py` sets the texels per metre: guest floor 20, service floor 14, table tops 24, joinery tops and small things 20, walls 10, back of house 9, ceiling 8 / 5, undersides 6, outside 1 to 6, the rest 14.
**Lamps** (`cafe_place.py`). All Baked but the three switch lamps (`mixed_1` to `mixed_3`, Mixed) and the corridor sensor. Open: cans over tables and queue, track over the work top, LED line on the counter, a wash down the oak wall, pendants with a weak lamp upwards, sconces, floor lamp, shelves, pastry case, menu glow, window head onto the pavement. Kitchen (`mixed_2`) 1.05 at 5.5 m, staff room (`mixed_3`) 0.92 at 3.8 m (FR-629). Closed at night: street light through the grille as three narrow cones (31 degrees), pastry standby, monitor, insect lamp, a spot close behind the pass window, two exit signs; they carry `bounceIntensity` 2.5 to 5.8 (FR-725, FR-751), because the bounce of the night is 0.1. The lamp over the back door burns on after closing at 0.38 (evening 0.8, open at night 0.52), so the yard is not black (FR-492, FR-645). Exit signs glow at 1.0, in the night scene at 0.55 (FR-643).

**Light probes** (`cafe_place.light_probes`). A grid of 1.5 m without the points inside furniture (`BURIED`, FR-608), and columns of its own where a room is narrow: corridor, doorways, the free aisle behind the bar (FR-642). A door between two rooms is two renderers, one per face, each lit 0.2 m before the leaf on its own side, with a column of probes there (`probeSides`: back door FR-585, staff-room door FR-641). `cafe_faces.py` fails when a face, a notice, a switch or a hand at the bar takes more than 30 % of its light from another room or from more than 2.5 m away.
**The closed café at night: lamps that somebody turns on.** The three switch lamps and the sensor lamp burn at 0.65 of their evening strength, the ratio of the two gains: 0.52, 0.68 and 0.598 (`mixed_1` to `mixed_3`, no bounce, FR-497), sensor 0.455 (evening 0.7, FR-513). Their bodies glow at the same 0.65 (material `<Name>_Late`), and so do their pictures in glass and lacquer (`IwRoomLamps`, FR-532); the sensor lamp's body lights and goes dark with its light (FR-490). What burns by itself after closing (exit signs, standby lamps, insect lamp, back door) has values of its own and is not scaled. By day the three lamp bodies outside (back door, meters, office window) are dark (FR-491), and eight ceiling spots along the two window fronts burn at 0.6 (`DAY_LOW`, FR-659).
**Two lights in the night scene** (FR-260..FR-265). The café is open until 22:00, so `Iwatsuki_Night` is baked twice: first open (pages, probes and the three café pictures go to `Scenes/Iwatsuki_Night_Open/`, asset `IwLightState`), then closed, as the scene's own LightingData. `IwWorldBuilder.BakeStates` (`IwWorldSecondLight.cs`) does both in every bake of the night scene. `CafeHours` swaps them in play. What one state lacks lies 500 m under the ground for its bake, so both have the same layout; the bake and `GameSceneChecks` fail on any renderer that differs. The open state has the evening's lamps and glow x `LATE` 0.65. Their bounce gets back inside what the night takes from it (0.1 instead of 0.55): `bounceIntensity` 2.17, because Unity converts intensity x bounceIntensity to linear light as one number, so the factor counts to the power 2.2 (2.17^2.2 = 5.5; FR-750). On the pavement it is 2.0. To look at a state: `-cafeState open|closed` with the scene captures, `cafe open|closed|auto` in the console. The walk means of the night are those of the closed state. The guest never sees the change: it waits until nobody can see the front (`IwSight`, FR-408).
**Mirrors** (FR-350, FR-351). `IW/Interior` = Standard plus the highlight of baked lamps, the room's probe as a turned box, velvet sheen, vertex colours (`_BakedSpec`, `_Mirror`, `_Sheen`; all 0 = Standard). Polished things and the window glass (`IW/InteriorGlass`) also mirror the lamp bodies themselves: `lamp_images()` in `cafe_place.py` writes a table of up to 40 lamps per state into `cafe.json`, `IwRoomLamps` hands it to the shaders. These pictures light nothing. A lamp with `follow` goes out with its switch.
**What stands outside** and touches a box of the café's three probes takes none of them (FR-266, FR-294; `GameAssembler.CafeMirror.cs`, all scenes). `GameAssembler.PatchCafeMirrorBatch` repairs built scenes without an assembly.

## 16. Stations and train (phase FR; DECISIONS FR-220..FR-229, FR-360..FR-367, FR-480..FR-488)

Constants: `StationBuilder.Cfg` and `CarriageBuilder.Cruise.cs`. At night every lamp and glow of the stations runs at 0.65 (gain 1.3 / 2.0).

- Halls: one Baked rectangle per burning ceiling panel, 1.2 x 1.72 m, 1.0 (Iwatsuki) / 1.1 (Higashi), a weak rectangle from the floor back to the ceiling (0.10); stairs 1.2 at 5 m; Mixed spots over the gates 1.0 at 4.6 m. Hall probes 256 px, box-projected; every polished floor uses the probe of its own hall (FR-364). Floors have 2x, stairs 3x lightmap scale.
- Platforms: Baked points under the canopy tubes, 0.50 at 岩槻 and 0.64 at 東岩槻, at night x 1.5 on top of the night factor 0.65 (FR-486), range 7.5 m, every 5 m. One group is out in the evening, every second one at night (the last train is near).
- Plazas: spots at 5.88 m, 125 degrees, 16 m; Mixed 2.0, Baked 1.1 (the same pool needs two numbers). Shelters 1.2, taxi rank 2.2.
- What glows gives light: vending machines 3.0, name board over the entrance 1.1, screens 0.5, shop 0.45, posters 0.35.
- Entrances: a second, wide light in front of the name board for roof and walls, 1.1 at 岩槻 and 0.45 at 東岩槻; a warm lamp under the eave, 1.5 and 1.2 (FR-486).
- Sun, moon and glow of the sky are Baked and wide, as in the town (14.1, FR-482): a change needs a bake.
- Train: two rows of 8 Baked rectangles 0.95 under the lamp strips, bounce 0.45, lamp colour (0.94, 1.0, 0.94), two Mixed lamps 0.45 at 4.6 m; probe 512 px. The window glass mirrors 9 % at dusk, 50 % at night.

## 17. After a bake, and still open

1. `Iwatsuki.EditorTools.IwWorldBuilder.OcclusionBatch`. The order of all steps: `Tools/rebuild_all.sh --list`.
2. The walk means of both routes (evening 23.5, night 12.5, each ± 0.5 as the mean of both routes; `python3 Tools/walk_mean.py`).
3. The shadow meshes of a player build (`IwShadowMerge`, FR-274) are not in the bake. They need no new bake.

**Measured on the final full bakes of 2026-12-24** (every 12th frame, 640x360): evening 21.89 and 24.58, mean of both routes **23.24**; night 11.62 and 13.21, mean **12.42**. Both on target. (The bakes before graphics round 8, some hours earlier: 23.48 and 12.72. Softer lamp rims and darker shutters took the rest.)

The numbers come from `python3 Tools/walk_mean.py <captures>/Iwatsuki_Evening/walk <captures>/Iwatsuki_Evening/walk2 --target 23.5 --tol 0.5`, and `Iwatsuki_Night` with `--target 12.5`: with two folders it judges the mean of the two routes (FR-754). `rebuild_all.sh` does the same.

## 18. Light lab and balance

**Quick bake**: `-iwBakeQuick` (1 texel per metre, 64 / 64 / 32 samples, 1 bounce) works with every bake batch. `IwWorldBuilder.RelightAndCaptureBatch -iwScene Evening -iwBakeQuick -iwBalance "poleLampScale=2.4,shopLight=0.9"` places the light again in the built scene, bakes and takes pictures in one run. Never commit a quick bake.
**Lab** (`IwWorldLab.cs`): `IwWorldBuilder.LabBatch -iwLabFile <runs.json> -iwBakeQuick -iwOneState` cuts a copy of the built scene down to a few circles, then places the light, bakes and takes pictures once per entry, with any field of `IwTimeSet` or any `...Angle`, `LampInner` changed: about five minutes per try instead of fifteen. The copies lie in `Assets/Iwatsuki/Scenes/Lab` (never committed; delete them after a new build of the town, they are not renewed). A run without `"lab"` is the whole town. A lab has fewer lamps and houses than the town: compare lab with lab, judge walk means only in the whole town.
**What moves the walk mean** (two labs along the routes, 26 m on each side, quick bakes; start 22.9 evening, 12.2 night, before the other packages of round 2):

| Change | Evening | Night | Bake |
|---|---|---|---|
| sky exposure -10 % | -0.55 | -0.15 | no |
| `glowIntensity` +0.1 | +0.54 | | yes |
| the four street-lamp factors +20 % | +1.0 | +0.85 | yes |

Order and limits: `Design/FullReview/graphics/r2/P1_result.md`.
**Memory**: a quick bake of the whole town beside two other Editors was killed on a 16 GB machine; a lab of one route takes about 3 GB.

**Materials that glow** (windows, signs, the light round windows): a relight builds them again from the registries, so a value changed in the `.mat` is lost. Change it in the generator (for the light round windows: `RIM` and `rim_look` in `buildings.py`) and in the registry it writes (`Tools/world/materials/*.json`), then run the material step. The light round windows needs no bake; a sign, shop window or machine also gives baked light and needs one.
