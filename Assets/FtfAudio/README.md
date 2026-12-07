# FtfAudio: reusable audio package (Phase B)

Ambience, footsteps, stings, UI sounds, voice, microphone and the tools to render and check them, for the first-person horror game.
Built from `docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md` ("the spec", `S§` = its sections; research: `docs/fears-to-fathom-audio/README.md`, `A§`).
Every number in code carries its S§. Reasons for every deviation: `DECISIONS.md` rows A1-A106. Rules for working here: `CLAUDE.md` "Audio (phase B)".

## Dependencies

| Direction | Rule |
|---|---|
| `FtfAudio` -> `FtfLook` | uses `FtfRigSwitcher` (+ `FtfFadeSequencer.Phase`), `FtfViewpointRig`, `FtfHeadBob` (the `Stepped` event, DECISIONS A22) |
| `FtfAudio` -> `FtfLook.UI` | uses `FtfSubtitle` (voice subtitles) and `FtfLevelMeter` (mic meter, S§8.5) |
| `FtfAudio` -> TextMesh Pro | only because `FtfLook.UI` needs it (DECISIONS A81, deviation from S§1) |
| `FtfLook`, `FtfLook.UI` -> `FtfAudio` | never. The mic meter is wired by a persistent UnityEvent (`FtfMicInput.onMeter` -> `FtfLevelMeter.SetLevel`), set in the Editor or by the generator (A74) |
| `FtfAudio` -> `LookLab` | never. `LookLab` references `FtfAudio` (keys, glue, render scenarios) |

Assemblies: `FtfAudio` (`Runtime/`, references `FtfLook`, `FtfLook.UI`, `Unity.TextMeshPro`) and `FtfAudio.Editor` (`Editor/`, references `FtfAudio`, `FtfLook`). The package reads no keys and no UI objects: a host calls its public methods.

## What is in it

Runtime types are in the global namespace with the prefix `Ftf` (A12); Editor tools are in `FtfAudio.EditorTools`.

| Part | Types | Spec |
|---|---|---|
| Scene root | `FtfAudioRoot`: holds the mixer reference, applies the `Play` snapshot at scene load, `ApplySnapshot`, `Group(name)` | S§2.2, A8 |
| Mixer | `Mixer/FtfAudioMixer.mixer` (built by `FtfAudioMixerBuilder`): Master > Ambience (Beds, Underscore, Positional), Foley (Footsteps, Props), Voice (Narration, Diegetic, Body), Stingers (Stings2D, Located3D), UI, Music (MenuMusic, Score); snapshots `Play`, `PreScare`, `Death`, `Menu`; no effects | S§2 |
| Source presets | `FtfAudioSourcePreset` assets `Presets/Sources/FtfSource_*.asset`: Bed2D, Underscore, Body2D, Sting2D, UI2D, Narration2D, Prop3D, RoomHum3D, Diegetic3D, Located3D, Vehicle3D | S§3 |
| One-shot cues | `FtfAudioCue` (clips, leaf, preset, gain, pitch and gain jitter, no-repeat) played by `FtfAudioPlayer` (pool, one seeded RNG, `PlayCue`, `PlayCueScheduled`, event log) | S§5.4, S§1 |
| Ambience | `FtfAmbienceController` + `FtfAmbienceProfile` (`Presets/FtfAmbience_Evening`, `_Night`) + `FtfAudioZone` boxes + `FtfVehicleSpawner`: 2D bed (loud / quiet), night drone, room hum, alarm clock, cars | S§4 |
| Listener | `FtfListenerFollower`: the one AudioListener follows `FtfRigSwitcher.Active`; `ListenerTeleported` (Doppler guard) | S§10.2 |
| Footsteps | `FtfFootsteps` (one step per `FtfHeadBob.Stepped`), `FtfSurfaceMap` (PhysicsMaterial -> set), `FtfFootstepSet`; surfaces Wood, Carpet, Grass, Paving in `Presets/Surfaces`, `Presets/Footsteps` | S§5 |
| Stings and events | `FtfStingDirector`: `PressBigSting`, `PressSoftSting`, `PressLocated`, `SetDeath`; optional doorbell repeat | S§6 |
| UI and menu sounds | `FtfUiAudio`: `OnNotificationShown`, `OnTextingChanged`, `OnTitleCardChanged`, `PlayHover`, `PlayClick`, menu drone from `RigChanged`; options T1 (on by default) / T2 (off by default); defaults in `FtfAudioMath.Default*` | S§6.1, A10, A106 |
| Voice | `FtfVoicePlayer`: `PlayNarration`, `PlayPhone`, `PlayBody` with `FtfSubtitle` | S§7 |
| Microphone | `FtfMicInput` (Open, Close, Inject, `onMeter`, `LoudPeak`), `FtfMicTrigger` (one-shot), `FtfMicCore` (pure logic behind `IFtfMicDevice`) | S§8 |
| Maths | `FtfAudioMath` (no UnityEngine; unit-tested outside Unity) | S§4.2, S§4.4, S§5, S§8 |
| Event log | `FtfAudioEventLog`: CSV of every cue, step, key mark, rig and teleport row; off unless `Begin()` was called, no cost when off (A97) | S§11.1 |
| Render tooling | `FtfAudioRenderCapture` (WAV + log + guards), `FtfAudioListenerTap` (real-time tap), `FtfWavWriter`, `FtfAudioStem` (stem filter), `FtfAudioCalibration` (Step 0) | S§11.1, A2 |
| Editor | `FtfAudioSetup` (AudioManager), `FtfAudioMixerBuilder`, `FtfAudioPresetBuilder` (presets, cues, profiles, step sets), `FtfAudioImportRules` (clip import by folder / name), `FtfAudioStep0` | S§9, S§2.3 |

The levels and constants in the Editor builders (`FtfAudioPresetBuilder`) are the calibration of this project; each carries its S§ and DECISIONS row.

## Use it in a new scene

1. **Once per project.** Menu `Tools/FtfAudio/Apply Audio Settings (S§9.1)` (AudioManager: 48 000 Hz, DSP buffer 1024, 32 real / 512 virtual voices, Stereo, no spatializer). Then `Tools/FtfAudio/Build Mixer (S§2)` and `Tools/FtfAudio/Build Presets and Profiles (S§3, S§4.2)`. Both builders keep existing assets (GUIDs stay); `Rebuild Mixer (new GUIDs!)` breaks every reference to the mixer. Batch: `Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioMixerBuilder.BuildBatch` and `FtfAudioPresetBuilder.BuildBatch`, each with a `ValidateBatch` (FTF-CHECK lines). The look package must be set up first (`FtfLook` project settings), because the rig switcher comes from it.
2. **One `FtfAudioRoot`** with `mixer` = `Mixer/FtfAudioMixer.mixer`.
3. **One AudioListener**, a scene object that is never reparented and never inactive, with `FtfListenerFollower` (`switcher` = your `FtfRigSwitcher`). No other AudioListener in the scene (A-LIST, S§11.3).
4. **One `FtfAudioPlayer`** (pool size 16, a seed) for cues.
5. **Ambience**: an `FtfAmbienceController` with `profile` = Evening or Night asset, the five presets (`bedPreset` Bed2D, `underscorePreset` Underscore, `humPreset` RoomHum3D, `propPreset` Prop3D, `vehiclePreset` Vehicle3D), `humAnchor`, `alarmAnchor`, `player`, optional `droneAnchor` (default: the profile's position (8.2, 1.5, 2.2)) and `FtfVehicleSpawner` components (line start / end, evening only). Add `FtfAudioZone` boxes: a Quiet box lowers the bed by the profile offset (-12 dB evening, -14 dB night) while the listener is inside; everywhere else is loud. Input code calls `AlarmToggle()`, `SpawnCarNow()`, `ForceOtherLevel()`, `SetCarsEnabled(bool)`.
6. **Footsteps**: `FtfFootsteps` on the player object: `headBob` (the walking rig's `FtfHeadBob`, which raises `Stepped`), `feet` (a transform at the player's feet), `map` = `Presets/Footsteps/FtfSurfaceMap`, `preset` = Body2D, `profile`, `group` = Footsteps, optional `surfaceMask` (layers the surface raycast sees; default all). Put a `PhysicsMaterial` from `Presets/Surfaces` on the floor colliders; a collider without one sounds as Wood, never silent. `ep1Exact` / `ToggleEp1Exact()` is the A/B switch.
7. **Events**: `FtfStingDirector` (`player`, `night`, `locatedEmitter`, the nine cues from `Presets/Cues`), `FtfUiAudio` (`player`, `switcher`, `menuRig`, the notification / hover / click cues, `menuDrone`), `FtfVoicePlayer` (lines with clips and text, `subtitle`). Your code calls their public methods; for the death effect call `SetDeath(true)` on the frame the visual starts.
8. **Microphone** (optional): `FtfMicInput` (`switcher`, `menuRig`), `FtfMicTrigger`. Wire `onMeter` to `FtfLevelMeter.SetLevel` as a persistent call.
9. **Clips**: keep the `Assets/FtfAudio/Audio/<Ambience|Foley|Stingers|UI|Voice|Music>` layout. `FtfAudioImportRules` (an AssetPostprocessor) sets the S§9.2 import settings by folder; ambience and event clips are matched by their `Ftf...` file-name prefix (`FtfBed_`, `FtfDrone_`, `FtfRoomHum`, `FtfCar_`, `FtfDog_`, `FtfEvent_`, `FtfSting_`, `FtfBody_`). Check with `FtfAudioImportRules.ValidateBatch`.
10. **Check**: assembler-style validation of your scene (one listener, wiring) is your own; the package's checks are `FtfAudioSetup`, `FtfAudioMixerBuilder`, `FtfAudioPresetBuilder` and `FtfAudioImportRules` `ValidateBatch`, and the unit tests `bash Tools/unity/tests/audio_math/run.sh` (99/99), `mic/run.sh` (64/64), `step_event/run.sh` (30/30).

The Look Lab does all of this in `LookLabAssembler` (step "Audio", S§10.1); read `BuildAudio` in `Assets/LookLab/Editor/LookLabAssembler.cs` as a worked example.

## What is Look Lab calibration (and stays as it is unless you recalibrate)

- **Cue and profile gains** (`FtfAudioPresetBuilder`: `CueGains`, profile `bedLoudDb`, `droneDb`, `humDb`, `carDb`, `stepBaseDb` -15.31 dB) were set by render at the Look Lab poses (WalkHallway, WalkLiving, the AR-F7 menu) against the S§0 anchor (DECISIONS A13 method: gains are linear, one measuring render gives the exact offset). In another scene with other distances and rooms they are a starting point; recalibrate by render and `audio_check.py`.
- **Drone position**: the profile default (8.2, 1.5, 2.2) is the Look Lab house centre; set `droneAnchor` in your scene (A97).
- **Spawner street line**: `FtfVehicleSpawner` default `lineStart` (-60, 0.5, -14), `lineEnd` (80, 0.5, -14) is the street south of the Look Lab; set your own line and `FtfAudioZone` boxes.
- **Located3D** has a 5.0 m minimum distance, not 2.5 m (A84): the located event does not change with distance inside 5 m.
- **Surfaces**: the Look Lab rugs are `SetBuilder.Rugs` carpet triggers; footsteps need `PhysicsMaterial`s on your floors (A97 `surfaceMask` selects which layers are tested).
- **Event positions** of the demo (room hum (1.0, 0.9, 5.0), alarm clock (13.5, 0.75, 3.77), located emitter (10.7, 1.2, 0.3), zones) are generator code in `LookLabAssembler`, not package data.

## Constraints

- **Keep the folder at `Assets/FtfAudio`.** The import rules (`AudioRoot`), the mixer builder (`MixerPath`), the preset builder (`Assets/FtfAudio/...` asset paths), the tests and the checkers use that path. Moving it means changing those constants.
- **Only `Ftf*` file names get the S§9.2 import rules** where the rule is by name (see step 9). A clip with another name in `Ambience/` is not governed and keeps Unity's default import; add a branch to `FtfAudioImportRules.RuleFor` for it.
- **Capture tooling writes to `Captures/audio/`** (`outputPath` defaults of `FtfAudioRenderCapture` and `FtfAudioListenerTap`); the demo's `audio_render.sh` passes its own path. The capture classes are inside the runtime assembly (REVIEW_LOG RB-6: a separate assembly was refused for now); they do nothing unless a host starts them.
- The mixer is built through Unity's internal mixer API by reflection (A7); `FtfAudioMixerBuilder` throws a clear error if an editor version changes it (risk R5, no fallback built).
- `FtfAudioCue` / source `volume` is capped at 1.0: every profile or cue level is <= 0 dB, so make-up gain lives on mixer leaves (`Stings2D` +3.0 dB, A60) or in the assets.
- No reverb, spatializer, ducking, run-time EQ or master limiter (S§15, S§2.1); do not add them without a DECISIONS row.

## Audio files and where they come from

57 clips under `Audio/` (Git LFS), every one in `CREDITS.md`:

| Source | Count | How |
|---|---|---|
| Our own synthesis | 39 (beds, drone, hum, car, alarm, clicks, heartbeat, glitch, menu drone, UI, 26 footsteps, doorbell, ...) | `python Tools/audio_synth/ftf_synth.py --out <dir>`; deterministic seeds (the 39 regenerate sample-identical); measured with `Tools/audio_synth/measure_synth.py` |
| ElevenLabs | 18 (narration and phone lines, body sounds, stings, located events, notification, distant dog) | `Tools/elevenlabs/sfx.py` / `tts.py` (key from the environment, never in the tree), then `Tools/elevenlabs/process.py` offline; exact prompts, settings and hashes in `Generated/prompts.md`; the 17 raw deliveries are in `Tools/elevenlabs/raw/` (the Sound Effects API takes no seed, so the raw takes are the only way to rebuild a file byte-identical) |

The ElevenLabs rule (only narration, NPC voices, stingers and special one-off sounds; plan confirmed with the human; every file logged; key never committed) is DECISIONS A1. No Freesound or kenney.nl sound is used (A9, A20). Nothing is taken from Fears to Fathom.

## Build, render and check

```
export PATH="$HOME/.local/bin:$PATH"
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioPresetBuilder.BuildBatch        # presets, cues, profiles + FTF-CHECK lines
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioImportRules.ValidateBatch       # clip import settings (S§9.2)
bash Tools/unity/tests/audio_math/run.sh                                               # 101/101
```

Renders (built Linux player): `Tools/unity/audio_render.sh <scenario> [out.wav] [-ftfAudioStem Beds|Underscore|Positional|...]`; scenarios and guards: header of `Assets/LookLab/Scripts/LookLabAudioCapture.cs`.
Checks (needs a Python venv with numpy, scipy, soundfile, soxr; HANDOVER.md "Phase B (audio)"): `bash Tools/audio_check_set.sh Captures/audio/final` (301 PASS in 104 blocks on the committed set), `python3 Tools/audio_check.py assets Assets/FtfAudio/Audio/`, `python3 Tools/check_secrets.py`. Every run goes into `AUDIO_LOG.md`.
