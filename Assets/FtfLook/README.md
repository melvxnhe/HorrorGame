# FtfLook: reusable look package

Built-in pipeline, Gamma, Forward, Post Processing v2 3.5.4 (hard rules 1 and 3). Values come from the report
(`docs/fears-to-fathom-visuals/README.md`, "§"). Nothing in this folder references `Assets/LookLab/` (rule 8).

## Drop it into a new scene

1. Project settings once: menu `Tools/FtfLook/Apply Project Settings (§10.2)` (Gamma, Forward, HDR tiers, quality level, layer 13 `pps`).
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

## Debug and capture helpers (on `FtfRecipeLook` / `FtfLookCamera`)

- Debug layer mask `debugLayers` (`FtfLayers`): Bleed, Grain, Jitter, Tears, CornerCA, Gain, BlurHole, Dream and the four menu noise layers. An "off" layer is an exact identity; the preset values are untouched.
- Fixed clock: `SetFixedClock(frame, time)` / `StepFixedClock()` make grain, jitter, tears and noise reproducible.
- Death stack (visual only): `DeathActive`, `SetDeath(bool)`, `ToggleDeath()` (§4.2 last row).
- `FtfLookCamera.Apply(preset)` / `ApplyState(state)` switch looks at run time; the Menu preset switches the PPv2 layer off.
