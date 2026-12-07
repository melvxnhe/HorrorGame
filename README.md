# HorrorGame: Look Lab

The visual foundation for a first-person horror game in Unity: the look documented in
[How Fears to Fathom gets its look](docs/fears-to-fathom-visuals/README.md) ("the report", `§` = its sections), rebuilt from
scratch as a reusable package plus a small demo set that proves it. There is no game here yet (phase 1 was the look, phase B the audio; see `HANDOVER.md` for what comes next): no story, tasks, interaction,
AI or saving. Everything visual and everything audible is shown with debug keys.

Unity **6000.3.29f1**, Built-in render pipeline, Gamma colour space, Forward rendering, Post Processing v2 (§10.2).
Do not convert the project to URP. Nothing is taken from Fears to Fathom; external assets and their licences are in
[CREDITS.md](CREDITS.md).

## Open the Look Lab

1. Install Unity Hub and Editor 6000.3.29f1 (with Windows build support) and open this folder as a project.
   The first import takes a while. Git LFS must be installed before cloning (textures, lightmaps and captures are LFS files).
2. Open `Assets/LookLab/Scenes/LookLab_Evening.unity` and press Play. Click the Game view to lock the mouse; Esc releases it.
3. Press **F1** for the key panel.

Other scenes: `LookLab_Night.unity` (same set, lamps off, re-baked, §10.3 step 11) and `GreyBox.unity` (measurement scene).
A Windows build is made with `Tools/unity/build.sh windows` (output `Builds/Windows/LookLab.exe`, not in git).

## Debug keys

| Key | Action |
|---|---|
| F1 | show / hide the key panel (state, FPS, resolution, rig, preset, layers) |
| 1 2 3 4 5 | viewpoint rig: Walking, Sofa, Desk, Bed, Menu (1 s fade out, 0.5 s black, 1 s fade in, §8.2) |
| , . / | previous / next look preset on the active camera; `/` returns to the rig's own preset |
| N | evening <-> night |
| M | grey-box measurement scene |
| B G J T C H | look layers on/off: bleed, grain, row jitter, stretch tears, corner CA, gain |
| L | all look layers off: PPv2 picture through the chain's row resampling only (no grain, jitter, tears, bleed, gain) / on |
| O P | PPv2 ambient occlusion / bloom |
| X | death effect stack on/off, with its audio (heartbeat, glitch 1.5 s later) |
| F2 F3 F4 | HUD (crosshair + prompt), subtitle sample, notification |
| F5 | typed title card -> time caption -> off |
| F6 F7 F8 | texting window, menu canvas (switches to the Menu rig), hide all UI |
| F9 F10 F11 | window 1920x1080, 2560x1440, native fullscreen window (player only) |
| F12 | screenshot of the final frame to `<persistentDataPath>/LookLabShots/` |
| F Z | freeze / run the look clock; step one frame (for comparing stills) |
| W A S D, Shift, Tab, Q E | move, sprint, walk <-> fly, fly down / up (Walking rig) |
| mouse, right mouse | look; hold right mouse to zoom on Sofa, Desk, Bed (§8.1) |
| R | audio: alarm clock start (15 s fade-in, Bed rig is nearest) / stop + click (evening) |
| 6 | audio: spawn one passing car now (evening) |
| 7 | audio: force the other bed level (loud <-> quiet, 0.75 s ramp) |
| 8 | audio: footsteps Ep 1 exact (repeats allowed, pitch 1, no gain jitter) on / off, for A/B by ear |
| K | audio: big sting (pre-scare dip, sting at +4.5 s, bed restored 10 s later) |
| Y | audio: soft sting (evening Soft, night LowHit) |
| U | audio: located event outside the hall window (evening distant dog, night knock then glass) |
| 9 | audio: option T1 on / off: message sound on F6 and bed fade on F5 (on by default, DECISIONS A106; off = Ep 1) |
| 0 | audio: option T2, rig-switch duck 0 / -12 dB (off by default) |
| V | audio: mic level meter show / hide; opens / closes the microphone ("Unavailable" without a device, no error) |
| I | audio: inject one -5 dBFS mic frame (one loud peak; the meter moves for that frame) |
| - | audio: play the next voice line in order (4 narration, 2 phone, 3 body; subtitles; wraps) |

Details, capture commands and the key tour: [LOOKLAB.md](LOOKLAB.md).

## Reuse the look in your own scene

Everything reusable is in `Assets/FtfLook/` and does not reference the demo. Full guide: [Assets/FtfLook/README.md](Assets/FtfLook/README.md).

0. UI only: `Window > TextMeshPro > Import TMP Essential Resources` first (the font assets need the TMP shader). Keep the folder at `Assets/FtfLook`.
1. Once per project: run `Tools/FtfLook/Validate Project Settings (§10.2)` first, then `Apply Project Settings (§10.2)` (asks for confirmation). It overwrites,
   with the report section that requires each: colour space Gamma (§10.2 step 3); no render pipeline asset in Graphics and in the quality levels (§10.2 step 2);
   graphics tiers 1-3 Forward + HDR (§10.2 steps 4-5); **all quality levels deleted except one `FtfLook`** with pixel lights 4, anisotropic forced on, 2x MSAA, soft particles,
   realtime reflection probes, hard+soft shadows, High, Stable Fit, distance 150, 4 cascades, Distance Shadowmask, V-Sync off, full-res textures (§10.2 step 6);
   layer 13 renamed `pps` (§10.5 step 1); Windows graphics API Direct3D 11 only and Mono backend (§2 table); fullscreen window, native resolution, resizable (§10.2 step 9).
   Company and product name are not touched.
2. Per scene: `Tools/FtfLook/Apply Scene Defaults (fog off, §10.2 step 7)` and ambient colour (0.158, 0.162, 0.165) (§10.3 step 4).
3. Add `Assets/FtfLook/Prefabs/FtfLookCamera.prefab` (or the viewpoint rigs in `Prefabs/Rigs/`) and `FtfPostVolume.prefab`.
4. Pick a preset from `Assets/FtfLook/Presets/` (`FtfLookCamera.Apply(preset)`): WalkingLit, WalkingDark, SeatedLit,
   SeatedDarkNoGain, DrowsyBedLit, DrowsyBedDark, AwakeBed, Menu.
5. UI prefabs are in `Assets/FtfLook/UI/Prefabs/`: overlay HUD with subtitle, notification, title card, texting window, menu canvas.
6. Light the scene as written in [LIGHTING.md](LIGHTING.md) (§10.3): the look depends on dark, warm, mostly baked lighting.

## How the look is verified

`Tools/look_check.py` measures the five acceptance checks of §10.12 on a PNG: 240-row grain grid, right-only colour bleed,
crisp overlay text vs smeared menu text, mean brightness with true blacks, no scanlines or vignette.
The final screenshot set with its measurements is in `Captures/`; every run is logged in [LOOK_LOG.md](LOOK_LOG.md).

```
python3 Tools/look_check.py Captures/evening/
```

Brightness is judged on a scripted walk through all rooms, not on single views, because the report's numbers are means over
walking seconds (fig 4): evening 23-24, night 12-13 (measured: 23.55 / 12.33 in the Editor capture, 23.78 / 12.35 in the built player).

```
python3 Tools/walk_mean.py Captures/evening-walk --target 23.5 --tol 0.5
python3 Tools/walk_mean.py Captures/night-walk --target 12.5 --tol 0.5
```

`Captures/README.md` lists every folder of the set, what was checked on it and the known residuals.

## Audio (phase B)

`Assets/FtfAudio/` is the reusable audio package: a mixer with groups and snapshots, evening and night ambience (2D bed with loud and quiet zones, night opening
drone, room hum, alarm clock, passing cars), footsteps driven by the head bob, stings with a pre-scare dip, located events, UI sounds, voice lines with subtitles,
a microphone trigger with a level meter, and the tools to render and measure all of it. It does not reference the demo. Reuse guide: [Assets/FtfAudio/README.md](Assets/FtfAudio/README.md).
The 57 clips are our own synthesis (39) or ElevenLabs generations (18); every one is in [CREDITS.md](CREDITS.md), and the exact prompts are in `Assets/FtfAudio/Generated/prompts.md`.
The spec behind it is `docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md` ("S§").

Try it in the Look Lab with the audio keys of the table above: R, 6, 7, 8, K, Y, U, 9, 0, V, I, - (and X, F4, F7 for the sounds of those effects).
The sound is real-time: it needs speakers or headphones and a build or Editor with an audio device. Listen on one fixed volume; whether it sounds right is the human's call (HUMAN_TODO H10).

Renders and checks (Linux player, no sound card needed; the venv for the checkers is described in `HANDOVER.md`, "Phase B (audio)"):

```
Tools/unity/build.sh linux
Tools/unity/audio_render.sh e-walk                      # one scenario to Captures/audio/e-walk/; names: header of Assets/LookLab/Scripts/LookLabAudioCapture.cs
bash Tools/audio_check_set.sh Captures/audio/final      # every S§11.3 check on the final set of 61 renders: 301 PASS in 104 blocks, 0 FAIL blocks
/home/user/ftf_audio_work/venv/bin/python Tools/audio_check.py assets Assets/FtfAudio/Audio/
python3 Tools/check_secrets.py                          # no ElevenLabs key anywhere in the tree
```

Every audio run is logged in [AUDIO_LOG.md](AUDIO_LOG.md).

## Project documents

| File | Content |
|---|---|
| [HANDOVER.md](HANDOVER.md) | start here for new work: what exists, fresh-session setup, checks, traps, open items |
| [PLAN.md](PLAN.md) | milestones, acceptance criteria, approvals |
| [DECISIONS.md](DECISIONS.md) | every decision and every deviation from the report, with the reason |
| [LIGHTING.md](LIGHTING.md) | lighting setup and bake settings |
| [LOOK_LOG.md](LOOK_LOG.md) | one row per capture and check run |
| [AUDIO_LOG.md](AUDIO_LOG.md) | one row per audio render and check run, and per look-suite run in phase B |
| [REVIEW_LOG.md](REVIEW_LOG.md) | reviewer issues and the answer to each |
| [HUMAN_TODO.md](HUMAN_TODO.md) | what only a person can do (Windows run on a real GPU, visual and listening sign-off, microphone test) |
| [CREDITS.md](CREDITS.md) | external assets: name, source, licence |
