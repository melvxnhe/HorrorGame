# FtfAudio: reusable audio package (Phase B)

Ambience, cues and render tooling for the first-person horror game, built from `docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md`
("the spec", `S§` = its sections). One-way reference: `FtfAudio` -> `FtfLook`; `FtfLook` and `Assets/LookLab` never the other way round
(`FtfAudio` must not reference `LookLab`). Every number in code carries its S§.

## What is here (AM1 "Ambience")

| Part | File | Spec |
|---|---|---|
| Mixer | `Mixer/FtfAudioMixer.mixer` (built by `FtfAudioMixerBuilder`) | S§2 |
| Source presets | `Presets/Sources/FtfSource_*.asset` (`FtfAudioSourcePreset`, built by `FtfAudioPresetBuilder`) | S§3 |
| Profiles | `Presets/FtfAmbience_Evening.asset`, `_Night.asset` (`FtfAmbienceProfile`) | S§4.2 |
| Controller | `FtfAmbienceController`: 2D bed with loud / quiet level (0.75 s ramp, 3.0 s fade-in, night start 5.5 s), night drone, room hum, alarm clock | S§4.2, S§4.3 |
| Zones | `FtfAudioZone`: axis-aligned box, tested against the listener position (no physics) | S§4.3 |
| Cars | `FtfVehicleSpawner`: seeded spawner on a line, Doppler guard | S§4.4, S§10.2 |
| Listener | `FtfListenerFollower`: the one AudioListener follows `FtfRigSwitcher.Active`, raises `ListenerTeleported` | S§10.2 |
| Cues | `FtfAudioCue` + `FtfAudioPlayer` (pool, seeded RNG, event log) | S§5.4 |
| Import rules | `Editor/FtfAudioImportRules` (AssetPostprocessor by folder) | S§9.2 |
| Render tooling | `FtfAudioRenderCapture`, `FtfAudioListenerTap`, `FtfAudioEventLog` | S§11.1 |
| Pure maths | `FtfAudioMath` (unit-tested outside Unity: `bash Tools/unity/tests/audio_math/run.sh`) | S§4.2, S§4.4 |

Audio files are in `Audio/` (LFS, every file in `CREDITS.md`); the AM1 set is our own synthesis (`Tools/audio_synth/ftf_synth.py`).

## Use it in a scene

1. One `FtfAudioRoot` (reference to `Mixer/FtfAudioMixer.mixer`): applies the `Play` snapshot at scene load.
2. One AudioListener, never reparented, with `FtfListenerFollower` (`switcher` = your `FtfRigSwitcher`).
3. One `FtfAmbienceController`: `profile` = Evening or Night asset, the five presets (`Bed2D`, `Underscore`, `RoomHum3D`, `Prop3D`, `Vehicle3D`),
   `humAnchor` and `alarmAnchor` transforms, optional `FtfVehicleSpawner` components (evening), an `FtfAudioPlayer`.
4. `FtfAudioZone` boxes: Quiet zones lower the bed by the profile's offset (-12 dB evening, -14 dB night) while the listener is inside; everywhere else is loud.
5. Your input code calls `AlarmToggle()`, `SpawnCarNow()`, `ForceOtherLevel()`, `SetCarsEnabled(bool)`; the package reads no keys.

## Build and check (batch)

```
export PATH="$HOME/.local/bin:$PATH"
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioPresetBuilder.BuildBatch     # presets, cue, profiles + FTF-CHECK lines
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioImportRules.ValidateBatch    # clip import settings (S§9.2)
bash Tools/unity/tests/audio_math/run.sh
```

Renders (built Linux player): `Tools/unity/audio_render.sh <scenario> [out.wav] [-ftfAudioStem Beds|Underscore|Positional]`; scenarios and guards: header of
`Assets/LookLab/Scripts/LookLabAudioCapture.cs`.
