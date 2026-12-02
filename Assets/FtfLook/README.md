# FtfLook: reusable look package

Built-in pipeline, Gamma, Forward, Post Processing v2 3.5.4 (hard rules 1 and 3). Values come from the report
(`docs/fears-to-fathom-visuals/README.md`, "§"). Nothing in this folder references `Assets/LookLab/` (rule 8).

Keep the folder at `Assets/FtfLook`: the builders and validators use that path and fail with a message if it moved.
Runtime types are in the global namespace and carry the prefix `Ftf` (`FtfRecipeLook`, `FtfLookCamera`, `FtfLookPreset`, ...); clashes with host code are avoided by that prefix.
Needs the packages `com.unity.postprocessing` 3.5.4, `com.unity.ugui` (TextMesh Pro) and, for the demo only, `com.unity.inputsystem`.

## Drop it into a new scene

0. For the UI part: `Window > TextMeshPro > Import TMP Essential Resources` first. The font assets use `Assets/TextMesh Pro/Shaders/TMP_SDF-Mobile.shader`, and `FtfUiBuilder` needs the Essentials to build them (`ValidateBatch` and the build step fail with that message if they are missing).
1. Project settings once. First run `Tools/FtfLook/Validate Project Settings (§10.2)` to see what differs. `Apply Project Settings (§10.2)` then asks for confirmation and **overwrites** this in your project (it does not touch company or product name):

| Setting overwritten | Report |
|---|---|
| Colour space Gamma | §10.2 step 3 |
| Graphics default render pipeline and each quality level's pipeline: none (Built-in) | §10.2 step 2 |
| Graphics tiers 1-3 (Standalone): rendering path Forward, HDR on | §10.2 steps 4-5 |
| Quality: every level deleted except one named `FtfLook`, default for all platforms | §10.2 step 6 |
| That level: pixel lights 4, anisotropic forced on, 2x MSAA, soft particles, realtime reflection probes, hard+soft shadows, High, Stable Fit, distance 150, 4 cascades, Distance Shadowmask, V-Sync off, full-resolution textures | §10.2 step 6 |
| Layer 13 renamed `pps` (whatever name it has now) | §10.5 step 1 |
| Windows player: Direct3D 11 only, automatic graphics API off | §2 table, §10.2 step 9 |
| Standalone scripting backend Mono | §2 table |
| Fullscreen window, native resolution by default, resizable window | §10.2 step 9 |

2. Per scene: `Tools/FtfLook/Apply Scene Defaults` (fog off, §10.2 step 7). Set Environment Lighting Source to Color (0.158, 0.162, 0.165) (§10.3 step 4).
3. Drag `Prefabs/FtfLookCamera.prefab` into the scene (it is tagged MainCamera; remove other cameras).
   Component order is fixed: Camera, PostProcessLayer, FtfRecipeLook, FtfLookCamera (§10.5: PPv2 runs first, then the image effect).
4. Drag `Prefabs/FtfPostVolume.prefab` into the scene (global volume on layer `pps`, profile `Presets/FtfLook_PostProfile.asset` = AO 0.47 + Bloom 3.26 and nothing else, §10.5 step 4).
5. Optional: assign the volume to `FtfLookCamera.postVolume` (needed only for the AO/bloom debug toggles).
6. Regenerate or check the assets with `Tools/FtfLook/Build Look Assets` / `Validate Look Assets`
   (batch: `Tools/unity/run_method.sh FtfLook.EditorTools.FtfLookAssetBuilder.BuildBatch` or `.ValidateBatch`).

Shaders `Hidden/FtfRecipe/Look` and `.../Extras` are held by serialized fields of `FtfRecipeLook` on the prefab, so a player build keeps them.

## Presets (`Presets/FtfLook_<State>.asset`, §4.2, §10.5; table in `FtfLookPreset.cs`)

| Asset | Grain | Bleed px | Gain | Extras | PPv2 |
|---|---|---|---|---|---|
| WalkingLit | 0.020 | 2.0 | x1.3 | none | yes |
| WalkingDark | 0.016 | 2.0 | x2.0 | none | yes |
| SeatedLit | 0.016 | 2.0 | x1.3 | corner CA 0.8 | yes |
| SeatedDarkNoGain | 0.016 | 2.0 | x1.0 | corner CA 0.8 | yes |
| DrowsyBedLit | 0.016 | 2.0 | x1.3 | BlurHole, CA 0.658, dream 1.5 | yes |
| DrowsyBedDark | 0.016 | 2.0 | x2.0 | BlurHole, CA 0.658, dream 1.5 | yes |
| AwakeBed | 0.016 | 2.0 | x1.3 | none | yes |
| Menu | 0.033 | 2.5 | x1.36 | tape/line/signal noise, floating lines | no (layer off) |

All presets: 240 noise rows, jitter 0.5 px, tears on, bleed not scaled with resolution (§10.7).

Two things to know when you use the presets in a game:
- **Drowsy bed blur.** The 16 px blur outside the centre is the report's code unchanged and reads stronger than the report's own frame (fig 3; DECISIONS L33). Its strength and extent are preset fields; lower them on a copy of the preset if it is too much, the shader stays as it is.
- **Lens flares.** Episode 1 has lens flares on exterior lamps, on the walking cameras only (§3 step 8). This package ships none (DECISIONS L34). If your scene uses Unity flares, add a Flare Layer to the walking rig's camera.

## Debug and capture helpers (on `FtfRecipeLook` / `FtfLookCamera`)

- Debug layer mask `debugLayers` (`FtfLayers`): Bleed, Grain, Jitter, Tears, CornerCA, Gain, BlurHole, Dream and the four menu noise layers. An "off" layer removes only that layer's effect (no grain, jitter, tears, bleed or gain); the preset values are untouched. "All look layers off" is the PPv2 picture through the chain's row resampling only: pass A still resamples the rows (2-row average, "row snap"), clamps and stores 8 bit, and no layer switches that off.
- Fixed clock: `SetFixedClock(frame, time)` / `StepFixedClock()` make grain, jitter, tears and noise reproducible.
- Death stack (visual only): `DeathActive`, `SetDeath(bool)`, `ToggleDeath()` (§4.2 last row).
- `FtfLookCamera.Apply(preset)` / `ApplyState(state)` switch looks at run time; the Menu preset switches the PPv2 layer off.

## UI look (`Runtime/UI/`, assembly `FtfLook.UI`; builder in `Editor/UI/`, assembly `FtfLook.UI.Editor`; §8.2, §10.6)

`FtfLook.UI` references only TextMesh Pro and uGUI (not `FtfLook`, not the demo). Style constants: `FtfUiStyle`; timing/scaler maths without Unity types: `FtfUiMath`.

1. Menu `Tools/FtfLook/UI/Build UI Assets` (batch: `FtfLook.EditorTools.FtfUiBuilder.BuildBatch`; check with `.ValidateBatch`) writes `UI/FontAssets` (static SDF), `UI/Sprites` (our own drawn PNGs), `UI/Materials/FtfBackdropBlur.mat` and `UI/Prefabs`.
2. Drop a prefab into the scene; each root carries its own Canvas:

| Prefab | Canvas | Scaler | Behaviour |
|---|---|---|---|
| `FtfOverlayHud` | Overlay | 800 x 600, match 0 | `FtfCrosshair.overInteractable`, `FtfSubtitle.Show(text, seconds)` / `Hide()` (instant, 3 s default) |
| `FtfNotification` | Overlay | 1024 x 768, Expand | `FtfNotificationBanner.Show(title, body)` (1 s in, 5 s hold, 1 s out) |
| `FtfTitleCard` | Overlay | 800 x 600, match 0 | `FtfTitleCard.Play(lines)` (0.05 s/char), `PlayTimeCaption(text)` (0.2 s/char), `Hide()` |
| `FtfTextingWindow` | Overlay | 1024 x 768, match 0.956 | static mock; `FtfBackdropBlur` shader blurs and darkens (x0.557) the picture behind |
| `FtfMenuCanvas` | Screen Space - Camera | 800 x 600, match 0 | `FtfMenuCanvasBinder.Bind(camera)` sets the camera and plane distance near + 0.04 |

Fonts: Libre Baskerville (subtitles, unmodified variable file because of its Reserved Font Name), VT323 (cards), Inter Regular/Medium/Bold (static instances). Licences in `UI/Fonts/*/OFL.txt`, rows in `CREDITS.md`.
