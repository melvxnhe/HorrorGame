# Look Lab: how to use it

The Look Lab is a small walkable demo set that shows the visual look documented in `docs/fears-to-fathom-visuals/README.md` ("the report", `§` = its sections). It is debug tooling only: every action is a key, nothing is a game system.

## Open it

1. Unity Hub: install Editor **6000.3.29f1**, open the repository folder as a project (first import takes a while).
2. Open `Assets/LookLab/Scenes/LookLab_Evening.unity` (the night variant is `LookLab_Night.unity`; `GreyBox.unity` is the measurement scene).
3. Press Play. Click the Game view to lock the mouse (Esc releases it). **F1** shows the key panel.

Built-in pipeline, Gamma colour space, Forward rendering, Post Processing v2 (§10.2). Never convert to URP.

## Keys

The panel (F1) lists them with their current state. The keys work while the panel is hidden.

| Key | Action |
|---|---|
| F1 | show / hide the panel |
| 1 / 2 / 3 / 4 / 5 | rig: Walking / Sofa / Desk / Bed / Menu (1 s fade out, 0.5 s hold, 1 s fade in, §8.2) |
| , / . | look preset previous / next on the active camera (all 8, rig unchanged); / = back to the rig's own |
| N | evening <-> night scene (grey-box: realtime switch) |
| M | grey-box scene |
| B / G / J / T / C / H | layer on/off: bleed, grain, row jitter, stretch tears, corner CA, gain |
| L | all look layers off: PPv2 picture through the chain's row resampling only (no grain, jitter, tears, bleed, gain) / on |
| O / P | PPv2 ambient occlusion / bloom |
| X | death effect stack on/off, with its audio (heartbeat, glitch 1.5 s later) |
| F2 / F3 / F4 | UI: HUD (crosshair + prompt) / subtitle sample / notification |
| F5 | typed title card -> time caption -> off |
| F6 / F7 / F8 | texting window / menu canvas (switches to the Menu rig) / hide all UI |
| F9 / F10 / F11 | window 1920x1080 / 2560x1440 / native fullscreen window (player only) |
| F12 | screenshot of the final frame (panel hidden) to `<persistentDataPath>/LookLabShots/`, path shown on screen |
| F / Z | freeze / run the fixed clock (grain, jitter, tears stand still: compare stills) / step one frame |
| W A S D, Shift, Tab, Q / E | walk (Walking rig): move, sprint, walk <-> fly, fly down / up |
| mouse, right mouse | look; hold right mouse to zoom on Sofa / Desk / Bed (§8.1) |
| R | audio: alarm clock start (amplitude fade over 15 s) / stop + off click (evening scene; S§10.3) |
| 6 | audio: spawn one passing car now (evening scene) |
| 7 | audio: force the other bed level, quiet <-> loud, 0.75 s ramp; the panel shows zone, bed level, snapshot, cars, alarm |
| 8 | audio: footsteps Ep 1 exact (repeats allowed, pitch 1, no gain jitter) on / off, for A/B by ear; the panel shows the last step (surface / clip) (S§10.3, S§5.4) |
| K | audio: big sting (pre-scare dip, sting at +4.5 s, bed restored 10 s later) (S§6) |
| Y | audio: soft sting (evening Soft, night LowHit) (S§6) |
| U | audio: located event outside the hall window (evening distant dog, night knock then glass) (S§6) |
| 9 | audio: option T1 on / off: message sound on F6 and bed fade on F5 (on by default; off = Ep 1) (DECISIONS A10, A106) |
| 0 | audio: option T2, rig-switch duck 0 / -12 dB (off by default) (DECISIONS A10, A106) |
| V | audio: mic level meter show / hide; opens / closes the microphone ("Unavailable" without a device, no error) (S§8.4, S§8.5) |
| I | audio: inject one -5 dBFS mic frame (one loud peak; the meter moves for that frame) (S§8.4) |
| - | audio: play the next voice line in order (4 narration, 2 phone, 3 body; subtitles; wraps) (S§7; DECISIONS A99) |

Walk mode (Tab toggles fly) uses a CharacterController with gravity; the assembler gives every mesh a MeshCollider (DECISIONS LL10), so run the assembler again after the set builder regenerates a scene, otherwise the viewer falls out of the world.

Persistent data path: Windows `%USERPROFILE%\AppData\LocalLow\HorrorGame\Look Lab\LookLabShots`.
The panel also shows FPS (average over 0.5 s, min / max over 5 s), resolution, rig, preset, time of day, active layers and the clock state. Audio lines: zone, bed level, snapshot, last step (surface / clip), cars, alarm, options T1 / T2 and the mic state (the panel fits at 1280x720, DECISIONS A91).

## What each rig and preset shows

| Rig (key) | FOV | Preset (evening / night) | Shows |
|---|---|---|---|
| Walking (1) | 60, +5 sprint | WalkingLit / WalkingDark | grain 0.020 / 0.016, bleed 2 px, gain x1.3 / x2.0, head bob (§8.1, §4.2) |
| Sofa (2) | 55.4, zoom 30 | SeatedLit / SeatedDarkNoGain | corner chromatic aberration, mouse cone (§4.2, §8.1) |
| Desk (3) | 55.4, zoom 25 | SeatedLit / SeatedDarkNoGain | same look as the sofa |
| Bed (4) | 60, zoom 40 | DrowsyBedLit / DrowsyBedDark (AwakeBed with `.`) | 16-px blur hole, dream warp, corner CA (§4.2); AwakeBed = same view, extras off |
| Menu (5) | 47.3 | Menu | grain 0.033, bleed 2.5 px, gain x1.36, menu noise layers, no PPv2; menu text goes through the filter (§4.2, §10.6) |

Overlay UI (HUD, notification, title card, texting window) is Screen Space - Overlay and stays crisp; the menu canvas is Screen Space - Camera and is smeared with the picture (§10.6, check c).

## Audio (phase B)

The audio keys are in the table above (R 6 7 8 K Y U 9 0 V I -, plus X, F4, F5, F6, F7 for the sounds of those effects). They only call `FtfAudio` components; the demo wiring (`LookLabAudioKeys`, `LookLabAudioGlue`) is generated by the assembler under `LookLabRuntime/Audio`, so run the assembler again after `SetBuilder` (HANDOVER trap). Key 9 and key 0 switch the two options of DECISIONS A10 (T1 message sound and bed fade, T2 rig-switch duck); T1 is on by default and T2 is off (A106). In the menu rig (key 5 or F7) the menu drone plays and everything else is silent from the swap (A103).

Without a sound device (the container) the player still runs; the mic reports "Unavailable" and the voice key `-` advances without `isPlaying` (the tour handles both).

Renders (Linux player, real-time listener tap, cameras off; scenario names and arguments are in the header of `Assets/LookLab/Scripts/LookLabAudioCapture.cs`):

```
Tools/unity/build.sh linux
Tools/unity/audio_render.sh <scenario> [out.wav]            # e.g. e-walk, n-walk, e-k, n-tour; writes the WAV, <name>.csv (event log) and <name>.txt (report)
bash Tools/audio_check_set.sh Captures/audio/final           # all S§11.3 checks on a set; STRICT for a folder named final
```

The committed final set (`Captures/audio/final/`, 61 renders from the build of 8034fc3) passes with 301 checks in 104 blocks and 0 failing blocks; the checker prints WAIVE lines for A76 and A80 only. The key tour covers every audio key, including Minus and the second press that is ignored while a line plays: 57 checks, 0 failed (AUDIO_LOG).

## Captures and checks

Acceptance checks are in `CLAUDE.md` / §10.12; the checker is `Tools/look_check.py` (see `Tools/README.md`).

Editor (batch, renders through the real chain into a RenderTexture; overlay UI is drawn by an unfiltered UI camera, L13):

```
Tools/unity/capture.sh greybox          # Captures/greybox/*.png + .json
python3 Tools/look_check.py Captures/greybox/
```

Player (real frames including real Screen Space - Overlay UI):

```
Tools/unity/build.sh linux                      # Builds/Linux/LookLab.x86_64
Tools/unity/player_capture.sh                   # Xvfb + software OpenGL, then look_check on Captures/player
Tools\windows_capture.bat Builds\Windows\LookLab.exe     # Windows, Direct3D 11, then look_check
```

Walk mean in the player (the brightness check, DECISIONS L32): `WALK=1 Tools/unity/player_capture.sh Captures/player-walk 1920x1080` captures the
46 walk-route frames in the evening and in the night scene and runs `Tools/walk_mean.py` on both (targets 23.5 and 12.5, tolerance 0.5).

Key tour (functional check of every debug key in a real player, with synthetic key presses on a virtual Input System keyboard; the X11 keyboard
device is disabled under Xvfb): `Tools/unity/player_tour.sh [outDir] [WxH]` prints `FTF-TOUR PASS/FAIL` lines and writes numbered PNGs of the key moments
(`Captures/player-tour/`). Software rendering runs at about one frame per second or slower, so fades and the 3 s subtitle take many frames of real time
(the rig switcher caps each frame at 0.1 s); the tour waits on state, not on time.

Player captures also write debug variants of the Evening walking view (`-allLookOff`, `-aoOff`, `-bloomOff`) next to the normal shots. `allLookOff` is the PPv2 picture through the chain's row resampling only (no grain, jitter, tears, bleed, gain), not a plain camera picture.

The player capture starts the player with `-ftfCapture <dir> [-ftfCaptureRes 1920x1080,2560x1440] [-ftfCaptureOnly <text>] [-ftfCaptureSettle <frames>]`. It never runs without that argument. On this container it runs on software OpenGL (pixels are right, speed is not); only the Windows PC checks Direct3D 11.

## Build

```
Tools/unity/build.sh windows      # Builds/Windows/LookLab.exe  (needs the Editor's windows-mono module)
Tools/unity/build.sh linux        # Builds/Linux/LookLab.x86_64
```
`-ftfDev` after the target makes a development build. The log ends with `FTF-BUILD result=..., errors=N, warnings=N, size=..., duration=...`; details in `Builds/build_<target>_report.txt`. `Builds/` is git-ignored.

## Reuse the look in a new scene

Details: `Assets/FtfLook/README.md`.

1. Menu `Tools/FtfLook/Apply Project Settings (§10.2)` once per project (Gamma, Forward, HDR, quality level, layer 13 `pps`).
2. Per scene: `Tools/FtfLook/Apply Scene Defaults (fog off, §10.2 step 7)` and set the environment ambient colour to (0.158, 0.162, 0.165).
3. Add `Assets/FtfLook/Prefabs/FtfLookCamera.prefab` (or the rigs in `Prefabs/Rigs/`) and remove other cameras.
4. Add `Assets/FtfLook/Prefabs/FtfPostVolume.prefab` (AO 0.47 + bloom 3.26 only).
5. Pick a preset (`FtfLookCamera.Apply(preset)` or a rig's `preset` / `darkPreset`); add UI prefabs from `Assets/FtfLook/UI/Prefabs/` as needed.
