# CLAUDE.md

Instructions for every Claude agent working in this repo.

## Status: read this first

**Phase 1 (the "Look Lab") is finished and on `main` since 2026-12-03.** A new session starts with [HANDOVER.md](HANDOVER.md): what exists, how to set up a fresh container, how to check that nothing is broken, traps, open items. Then DECISIONS.md for the area you touch. PLAN.md, REVIEW_LOG.md and LOOK_LOG.md are the history of phase 1.

**Phase B (audio) is finished and on `main` since 2026-12-07** (merge 066f1bb, Lead sign-off in PLAN.md). What exists, how to check it and what is open: HANDOVER.md "Phase B (audio)". Audio rules and numbers: the "Audio (phase B)" section below. PLAN.md "Audio (Phase B)", REVIEW_LOG.md, AUDIO_LOG.md and DECISIONS.md rows A1-A106 are its history; the human's listening sign-off (HUMAN_TODO H10) is still open.

**Phase W (the Iwatsuki street world) is in progress** on branch `claude/project-thread-tpumox`: read [WORLD.md](WORLD.md) and HANDOVER.md "Phase W" before touching `Assets/Iwatsuki/` or `Tools/world/`; decisions are DECISIONS rows W1-W23. Scenes built, baked and captured on 2026-12-09 (W24-W31); the human's look sign-off is H19.

**Phase C (playable core and café) is in progress** on branch `claude/project-thread-9idzfr`: read HANDOVER.md "Phase C" and `Design/PhaseC/PLAN.md` before touching `Assets/Game/` or `Tools/world/cafe/`; decisions are DECISIONS rows C-1..C-52.

**Phase T (town audio: the 時の鐘 bell, the 17:00 chime, cicadas by time of day) is in progress** on branch `claude/project-thread-4c4d0q`: read HANDOVER.md "Phase T" and `Design/TownAudio/PLAN.md` before touching `Assets/Iwatsuki/Audio/Town/`, `IwTown*` or `Tools/town_audio/`; decisions are DECISIONS rows T-1..T-11.

**Phase TL (town life: phone in hand while walking, place beats, traffic, Tobu trains and the level crossing) is in progress** on branch `claude/project-thread-fwn3o4` (PR #9): read HANDOVER.md "Phase TL" and `Design/TownLife/PLAN.md` before touching `Assets/Iwatsuki/Scripts/Traffic/`, `Trains/`, `IwBeat*`, `Tools/town_life/` or `Tools/world/traffic/`; decisions are DECISIONS rows TL-1..TL-31. Story hooks: `Design/TownLife/STORY_HOOKS.md`.

**Phase R (rail: riding the Tobu train from 岩槻 to 東岩槻 and back) is in progress** on branch `claude/project-thread-3lpd7r`: read HANDOVER.md "Phase R" and `Design/Train/BUILD_PROMPT.md` before touching `Assets/Game/Runtime/Rail/`, `Assets/Game/Editor/Rail/`, `Assets/Iwatsuki/Station/` or `Tools/world/station/`; decisions are DECISIONS rows R-1..R-24.

**Phase BK (the rideable city bike: riding, parking, traffic around a rider, own bike model and sounds) is in progress** on branch `claude/project-thread-68kj19`: read HANDOVER.md "Phase BK" and `Design/Bike/PLAN.md` + `BUILD_PROMPT.md` before touching `Assets/Game/Runtime/Ride/`, `Assets/Game/Content/bike.json`, `Assets/Game/Art/Bike/`, `Assets/Game/Audio/Bike/`, `Tools/world/bike/` or `Tools/bike_audio/`; decisions are DECISIONS rows BK-1..BK-19 (no BK-13). The traffic sim's player modes (`SetPlayerMotion`) are shared with the later car / scooter work.

**Phase CR (car rides as a passenger: a pinned traffic car on a planned route, cabin, seat, belt, stops, skip; the shared seated-ride core for the taxi and bus) is in progress** on branch `claude/project-thread-lnrzgx`: read HANDOVER.md "Phase CR" and `Design/CarRides/BUILD_PROMPT.md` + `RIDE_BODY_CONTRACT.md` before touching `Assets/Game/Runtime/Car/`, `Assets/Game/Content/rides.json`, `Assets/Iwatsuki/Scripts/Traffic/Rides/`, `IwRoutePlanner`, the ride parts of `IwTrafficSim` / `IwTrafficSystem`, `Tools/world/car/` or `Tools/car_audio/`; decisions are DECISIONS rows CR-1..CR-15.

**Phase SC (rental share scooters: のりば ports, the phone app, the seated e-scooter on the bike's riding seam) is in progress** on branch `claude/project-thread-opnbcm` (on top of the bike branch): read HANDOVER.md "Phase SC" and `Design/Scooter/PLAN.md` + `BUILD_PROMPT.md` before touching `Assets/Game/Runtime/Share/`, `RideVehicle.cs`, `Assets/Game/Content/share.json`, `Assets/Game/Art/Share/`, `Assets/Game/Audio/Share/`, `Tools/world/share/` or `Tools/share_audio/`; decisions are DECISIONS rows SC-1..SC-13.

**Phase TX (taxis and the community bus: hailing and calling a taxi, meter, receipt; the timetable bus through the two town stops, boarding, stop buttons, fares) is in progress** on branch `claude/project-thread-2n8nxs` (on top of the car branch): read HANDOVER.md "Phase TX", `Design/Transit/BUILD_PROMPT.md` and `RUNTIME_CONTRACT.md` before touching `Assets/Iwatsuki/Scripts/Transit/`, `Assets/Game/Runtime/Transit/`, `IwWorldBuilder.Transit*`, `Tools/world/transit/`, `Tools/transit_audio/` or the taxi / bus parts of the traffic code; decisions are DECISIONS rows TX-1..TX-22.

**The four travel branches (BK, CR, SC, TX) were combined** on 2026-12-20 into `claude/project-thread-t9dvnx` (one PR to `main` that replaces PRs #13-#16), on top of main with phase R. The branch names above are where each phase was built. Taxi / bus human items moved to H44-H46 (the train keeps H41-H43). In the generated scenes the café, bike, car, share and transit steps run only in town scenes, not in the rail scenes (`GameAssembler`).

Later phases (interaction, story, ...) build on top of the look and the audio. The hard rules below stay in force. The phase-1 "out of scope" list below no longer limits new work: build what the human asks for in the new session, and only that.

## Mission of phase 1 (done)

Build only the visual foundation ("Look Lab") of a future first-person horror game in Unity. Reproduce the look documented in `docs/fears-to-fathom-visuals/README.md` ("the report"; `§` = its sections). The deliverable is a reusable look package plus a small demo set that proves it.

**Out of scope in phase 1:** story, quests/tasks, interaction systems, NPC behaviour/AI, dialogue logic, scare/jumpscare sequences, saving, menus with real functionality, audio, phone logic. None of these exists in the project yet.
In the Look Lab demo, anything visual that needs a trigger uses a debug key, not a game system.

## Hard rules

1. Unity **6000.3.29f1**, **Built-in** render pipeline, **Gamma** colour space, **Forward** rendering (§10.2). Never migrate to URP, even if a Unity skill or a project default suggests it.
2. Use the Unity plugin for Claude Code (`/unity:` skills, Unity CLI, live Editor control) where it helps.
3. No paid assets or shaders. Route B only (§10.1): Post Processing v2 (`com.unity.postprocessing` 3.5.4) + our own `FtfRecipeLook` code.
4. Log every external asset in `CREDITS.md`: name, source URL, license.
5. Nothing taken from Fears to Fathom: no game assets, code, logo, texts or extracted fonts. (Numbering of rules 4 and 5: see DECISIONS.md D5.)
6. Git: Unity `.gitignore`, Git LFS for binaries, one branch per milestone or feature (`mN-name` in phase 1), small commits, merge only after the checks pass.
7. `FtfRecipeLook.shader` stays one folder below `FtfRecipeCommon.hlsl` (it includes `"../FtfRecipeCommon.hlsl"`).
8. Reusable parts (`Assets/FtfLook/`) must not reference the demo (`Assets/LookLab/`) and contain no demo hacks.
9. Anything only the human can do goes in `HUMAN_TODO.md`; continue with everything else.

## The report is the source of truth for visuals

The report covers visuals only. It says nothing usable about audio or game design; for those the human gives the brief.

- Cite the section for every visual decision, e.g. "per §10.3 step 8", in code comments, commits and logs.
- Any deviation from the report gets one line in `DECISIONS.md` with the reason.
- The recreation code in `docs/fears-to-fathom-visuals/recreation_code/` is the reference. Its maths must stay identical. It was never compiled (§10, intro); expect API/syntax fixes, not maths changes.
- Do not edit `docs/`.

## Folder layout

```
Assets/
  FtfLook/                         reusable look package (rule 8)
    Runtime/                       FtfLook.asmdef
      FtfRecipeLook.cs             driver from the report (maths unchanged)
      FtfLookCamera.cs             camera component: preset, PPv2 layer sync
      FtfLookPreset.cs             preset asset type
      FtfLookExtras.cs             menu noise + death stack (visual only)
      Camera/                      head bob, FOV, viewpoint rig, zoom, screen fade
      UI/                          FtfLook.UI.asmdef: subtitle, title card, notification, crosshair, menu binder, typewriter; UI/Shaders/ backdrop blur
      Shaders/
        FtfRecipeCommon.hlsl
        Look/FtfRecipeLook.shader  includes "../FtfRecipeCommon.hlsl" (rule 7)
        Look/FtfRecipeExtras.shader
    Editor/                        FtfLook.Editor.asmdef: project-settings validator, preset and rig builders
      UI/                          FtfLook.UI.Editor.asmdef: UI prefab and font-asset builder
    Presets/                       FtfLookPreset assets + PPv2 profile
    Prefabs/                       FtfLookCamera, FtfPostVolume; Rigs/ viewpoint rigs
    UI/                            fonts, sprites, UI prefabs
    README.md                      how to reuse
  FtfAudio/                        reusable audio package (phase B; may reference FtfLook, FtfLook.UI, TMP; never LookLab)
    Runtime/                       FtfAudio.asmdef: root, player, cues, ambience, footsteps, stings, UI audio, voice, mic, render tooling
    Editor/                        FtfAudio.Editor.asmdef: AudioManager setup, mixer builder, preset builder, import rules, Step 0
    Mixer/                         FtfAudioMixer.mixer (built by code)
    Presets/                       Sources/ (AudioSource presets), Cues/, Footsteps/, Surfaces/, FtfAmbience_Evening / _Night
    Audio/                         57 clips (LFS): Ambience, Foley, Stingers, UI, Voice, Music
    Generated/prompts.md           every ElevenLabs file: exact prompt, settings, hashes (written by Tools/elevenlabs/prompts_md.py)
    README.md                      how to reuse
  LookLab/                         demo only
    Scenes/                        GreyBox, LookLab_Evening, LookLab_Night (the menu is a rig in the evening scene)
    Scripts/                       LookLab.asmdef: fly/walk viewer, debug overlay, rig input, UI showcase, player capture;
                                   LookLabAudioKeys / LookLabAudioGlue / LookLabAudioCapture (audio debug keys, event glue, render scenarios)
    Editor/                        LookLab.Editor.asmdef: set builder, bake, assembler (incl. the audio step), capture CLI, build CLI
    Art/                           CC0 textures, models, skies (LFS)
    Materials/, Prefabs/           generated by the set builder
  TextMesh Pro/                    TMP essentials (imported)
  InputSystem_Actions.inputactions Unity default actions file, unused
Tools/                             look_check.py, walk_mean.py, reference renderer
  audio_check.py, audio_check_extra.py, audio_check_set.sh   audio checkers (S§11.3); test_audio_check.py tests them
  check_secrets.py, verify_all.sh  key scan (rule 10); cheap Editor-free checks in one run
  elevenlabs/                      sfx.py, tts.py, process.py, prompts_md.py, generated_log.jsonl, raw/ (the 17 raw deliveries, LFS)
  audio_synth/                     ftf_synth.py: the 39 own-synthesis clips (deterministic), measure_synth.py
  unity/                           batch helpers: run_method.sh, capture.sh, build.sh, player_capture.sh, player_tour.sh,
                                   audio_render.sh, log_guard.sh, tests/ (incl. audio_math, mic, step_event), checks/
Captures/                          final screenshot set + measurements (LFS)
  audio/                           step0/, am1-am4/ (history), final/ (61 renders, event logs, reports, check_set.txt; LFS)
docs/                              the report (unchanged)
```

## Key numbers

Copied from the report so you do not have to reread it. If a number matters for a decision, check the cited section.

### Post stack (§4.1, §10.5)

| Item | Value | § |
|---|---|---|
| Ambient Occlusion | Scalable Ambient Obscurance, intensity 0.47, radius 0.25, quality Medium | 4.1, 10.5 |
| Bloom | intensity 3.26, threshold 1.0, soft knee 0.5, diffusion 7, no dirt texture | 4.1, 10.5 |
| Other PPv2 effects | none (no grading, vignette, grain, CA, DoF, motion blur) | 10.5 |
| Post-process Layer | Anti-aliasing No, Stop NaN on, **Directly to Camera Target OFF**; none on the menu camera | 10.5 |
| Grain | 0.016 (0.020 lit walking, 0.033 menu), 240-row grid, point-sampled | 4.1, 10.5 |
| Row jitter | 0.5 px | 4.1, 10.5 |
| Stretch tears | on | 4.1, 10.5 |
| Colour bleed | 2.0 px (2.5 menu), 22 one-sided taps, reach 43 px | 4.1, 10.5 |
| Gain | x1.3 evening, x2.0 night, x1.36 menu | 4.1, 10.5 |
| Scale bleed with resolution | `scaleBleedWithResolution = false` | 10.7 |

### Lighting (§7, §10.3)

| Item | Value |
|---|---|
| Ambient | Source Color, (0.158, 0.162, 0.165) (= (0.096, 0.098, 0.100) x 1.65) |
| Baked area lights | white, intensity 0.2, Baked only, 1.2 x 0.75-1.72 m |
| Mixed point lamps | colour (0.91, 0.55, 0.35), intensity 1, range 3.2-4.6 m, soft shadows; max 4 overlapping |
| Directional light | intensity 0.48, Realtime, soft shadows; dusk (0.49, 0.18, 0.16), night (0.14, 0.25, 0.34) |
| Lightmapping | Baked GI on, Realtime GI off, Shadowmask, Directional mode, size 512, ~10 texels/unit |
| Night | same scene, Mixed lamps off, re-baked (no shadowmask written), gain x2.0 |
| Fog | off |

### Camera (§8.1, §10.4)

| Item | Value |
|---|---|
| FOV | 60 walking; 65 sprint, eased 0.75 s; 55.4 seated; 60 bed; 47.3 menu |
| Zoom targets | 40 bed, 30 sofa, 25 desk; `fov = Lerp(fov, target, 5*dt)`; no zoom while walking |
| Head bob | vertical 3.6 cm at 1.38 Hz; lateral 5 cm (night 3 cm) + 0.25 deg roll at 0.69 Hz; no idle sway (values at 1.5 m/s) |
| Rig switch | one rig per viewpoint, 1 s fade out, 0.5 s hold, 1 s fade in |

### UI (§10.6)

| Item | Value |
|---|---|
| Subtitle colour | #F4E352, serif font, no outline/shadow/box |
| Title card | white on black, typed at 0.05 s/char |
| Overlay UI | Screen Space - Overlay (crisp): subtitles, prompts, crosshair, notification, phone |
| Menu UI | Screen Space - Camera, plane distance just beyond near plane (smeared with the picture) |

### Targets (§10.12)

Mean luma: evening walking/sofa 23-24 of 255, night walking about 12.5, menu about 23; true blacks.
These are means over a walk (the report measured the longplay's walking seconds, fig 4), not per-view limits: judge them with `Tools/walk_mean.py` on the walk capture sets (DECISIONS L32).

## Audio (phase B)

Spec: `docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md` ("the spec", `S§` = its sections; targets S§11.3). Research: `docs/fears-to-fathom-audio/README.md` (`A§`). Same rules as for the report: cite the S§ in code, commits and logs, one DECISIONS row per deviation (audio rows A1-A106), do not edit `docs/`.

### Audio rules (phase B)

1. Assemblies: `FtfAudio` may reference `FtfLook`, `FtfLook.UI` and TextMesh Pro (A81). `FtfLook` and `FtfLook.UI` never reference `FtfAudio` (the mic meter is wired by a persistent UnityEvent, A74). `FtfAudio` never references `LookLab`; `LookLab` references `FtfAudio`.
2. Demo wiring is generator code only (S§10.1): `LookLabAssembler` rebuilds everything under `LookLabRuntime/Audio` on every run. No hand edits in the scenes.
3. Exactly one AudioListener per scene: the unparented object `LookLabRuntime/AudioListener` with `FtfListenerFollower`, which follows `FtfRigSwitcher.Active` and `RigChanged` (S§10.2). Never put a listener on a camera or a rig.
4. Footsteps play from `FtfHeadBob.Stepped` (two per lateral bob cycle, A22). The bob values are unchanged (golden test `Tools/unity/tests/step_event`).
5. ElevenLabs (rule 10 of the phase B brief; verbatim in DECISIONS A1, read it before any generation): only for narration, NPC voices, stingers and special one-off sounds (A92); the plan is confirmed with the human (H8, "creator"); every generated file has a CREDITS.md row and an entry in `Assets/FtfAudio/Generated/prompts.md`; scripts are in `Tools/elevenlabs/`; the key is the env var `ELEVENLABS_API_KEY` (a proxy-injected network secret in the cloud container, the scripts run with a placeholder value), never in the tree, a log or a commit.
6. Key scan: `python3 Tools/check_secrets.py` must print OK before every commit (A1, A98). It scans the tree, `Logs/`, `Builds/**/*.txt` and `Captures/`.
7. Everything else of the hard rules stays: free licences only, every external asset in CREDITS.md, nothing taken from Fears to Fathom (rule 5: our own wording, our own sounds; the 39 own clips come from `Tools/audio_synth/ftf_synth.py`, the 18 ElevenLabs clips from `Tools/elevenlabs/`).
8. Not added (S§15, S§2.1): runtime reverb, spatializer, occlusion, ducking (except the off-by-default option T2), run-time EQ, sound on screen fades, typing sound, timer-driven ambient stingers, a master limiter, score under walking.

### Key numbers (audio)

Absolute anchor (S§0): evening loud bed R_E = -31.1 LUFS ST p50, night R_N = -39.6; evening walk route -30.0 ± 1.5 LUFS-I (measured -30.81, A47). Gains are linear: one measuring render gives the exact dB offset (A13 method). Cue and profile levels in `FtfAudioPresetBuilder` are calibrated on the Look Lab renders.

| Item | Value | S§ |
|---|---|---|
| AudioManager | 48 000 Hz, DSP buffer 1024, 32 real / 512 virtual voices, Stereo, no spatializer | 9.1, A6 |
| Mixer | Master > Ambience (Beds, Underscore, Positional), Foley (Footsteps, Props), Voice (Narration, Diegetic, Body), Stingers (Stings2D, Located3D), UI, Music (MenuMusic, Score); no effects; exposed parents MasterVol, AmbienceVol, FoleyVol, VoiceVol, StingersVol, UIVol, MusicVol (snapshots never touch them) | 2.1 |
| Snapshots | `Play` (applied at every scene load); `PreScare` and `Death` (Beds, Underscore, Positional, Located3D -80 dB; Death also Footsteps), 0.02 s; `Menu` (all -80 except MenuMusic and UI), at the rig swap; restore 2.0 s | 2.2 |
| Bed levels | loud R_E / R_N; quiet zone -12 dB evening, -14 dB night; ramp 0.75 s linear in dB; fade-in 3.0 s from -40 dB; night bed starts at 5.5 s; night opening drone at t = 0, once, no loop | 4.2 |
| Calibrated profile dB | evening bed -6.93, night bed -15.14, night drone -11.68, room hum -13.86 / -18.96, car -0.1 | A13 |
| Alarm | linear amplitude fade 15 s, M max R_E + 22 ± 3; off at night | 4.2 |
| Cars | seeded spawner, wait 10-60 s, speed 4-15 m/s, Vehicle3D (Doppler 1, min 7 m); Doppler zeroed for 2 frames after a listener jump > 0.5 m | 4.4, 10.2 |
| Steps | `stepBaseDb` -15.31 dB; night profile -10.4 dB; pitch 0.97-1.03; gain ± 1 dB; no immediate repeat; interval 0.725 s walk / 0.599 s sprint; A-FEET-E R_E - 4.4 ± 2 LU; sets Wood 8, Carpet 8, Grass 5, Paving 5; unmapped surface = Wood | 5, A47 |
| Big sting (K) | `PreScare` now, sting at +4.5 s on the DSP clock, restore 10 s after the sting; M max -8 ± 1 LUFS; true peak <= -1.0 dBTP; cue -0.4 dB | 6.1, A85, A86 |
| Soft sting (Y) | evening R_E + 13 ± 3 LU, rise 0.3-1.0 s; night low hit R_N + 22 ± 3 LU | 6.1 |
| Located event (U) | night R_N + 22 ± 3, evening R_E + 12 ± 3 from WalkHallway; Located3D min distance 5.0 m (deviation A84) | 6.1 |
| Death stack (X) | `Death` snapshot + heartbeat on the visual frame, glitch 1.5 s later (A62); combined M max -9 ± 2 | 6.1 |
| UI | notification R_E + 15 ± 2 (starts on the `Show()` frame); title card and texting window silent; menu drone ST p50 -23.9 ± 1, hover -22.3, click -16.4 (M max) | 6.1 |
| Options (A10, A106) | T1 **on by default** (H13): F6 message sound, F5 bed fade -18 dB over 1 s; key 9 turns it off (Ep 1). T2 off by default: rig-switch duck -12 dB (key 0). Defaults in `FtfAudioMath.Default*` | 6.1 |
| Scheduled starts | `PlayScheduled` two DSP blocks (about 43 ms) ahead; the log stamp is the scheduled time | A61 |
| Voice | narration / phone -23 ± 1 LUFS-I as asset (render R_E + 8 ± 2); body K-weighted -20 ± 2; subtitle max(3 s, clip + 0.5 s) | 7, A52, A53 |
| Microphone | trigger: peak > -10 dBFS; meter `clamp01(1 + dBFS/35)`, slew 1.5 per s; 1 s ring; closed by default, suspended on the Menu rig | 8 |
| True peak, every render | <= -1.0 dBTP (worst on the final set -1.21) | 11.3 A-TP |

### Audio checks and log

Run with the checker venv (HANDOVER.md "Phase B (audio)" says how to make it; the scripts find `/home/user/ftf_audio_work/venv` or use `PY=<python>`):

```
bash Tools/audio_check_set.sh Captures/audio/final         # every S§11.3 render check; STRICT on a folder named final
/home/user/ftf_audio_work/venv/bin/python Tools/audio_check.py assets Assets/FtfAudio/Audio/  # asset hygiene (needs numpy, scipy, soundfile)
python3 Tools/check_secrets.py                             # before every commit
bash Tools/verify_all.sh                                   # secrets, look_check, checker unit tests (about 2 min)
```

Expected on the committed final set (render of 698b7cd, A106): `SET-TOTAL 301 PASS in 104 blocks run`, 0 FAIL blocks, WAIVE A76 (tour LRA) and 6 x A80 only. A fresh render of e-f7 may add WAIVE A15 on the A-MENU 20 ms line (timing, A103 / A106); that is allowed, a FAIL is not. Renders are made by `Tools/unity/audio_render.sh <scenario>` in the built Linux player (real-time listener tap, A2).
After every change to audio, levels, the mixer or anything the renders depend on: render, run the check, append a row to `AUDIO_LOG.md` (rows are never edited). Look-suite runs of phase B go in AUDIO_LOG too, not LOOK_LOG (A95). Judging by ear is the human's (H10); no log claims "sounds right" before that.

## What not to add (§10.11)

Leave these out: vertex snapping, affine texture warping, point-filtered world textures, palette or ordered dithering, a low-resolution render target or screen pixelation, scanlines, vignette, LUT or colour grading, depth of field, motion blur, lens/barrel distortion, full-screen symmetric chromatic aberration, a camcorder HUD (REC dot, timecode, battery), constant tape noise or tracking bars in gameplay. Also no fog and no flashlight (§10.3 step 13). The "low resolution" impression comes only from the 240-row grain plus the horizontal smear.

## Acceptance checks (§10.12)

1. On a dark flat area, the row-difference spectrum peaks at 240 cycles per screen height.
2. Bright vertical edges trail colour to the right only, visibly about 20-40 px at 1080p, faint ghost edge about 11-15 px out; horizontal structures stay sharp vertically.
3. Overlay text has no colour trail; menu text has one.
4. Mean luma matches the targets above, with true blacks.
5. No periodic scanline pattern, no radial darkening.

Run: `python3 Tools/look_check.py <png or folder>`; brightness on the walk sets: `python3 Tools/walk_mean.py <folder> --target 23.5 --tol 0.5`. After every change to the look or lighting: capture, run the check, append a row to `LOOK_LOG.md`.

## Who does what (phase 1 team; a new phase may organise itself differently)

| Model | Role |
|---|---|
| FABLE | planning, decisions, sign-off |
| OPUS | shaders, rendering, look matching, reviews |
| SONNET | Unity implementation |
| HAIKU | sourcing, license checks, captures, builds, logs |

Escalation: SONNET fails twice -> OPUS with the error log. HAIKU needs judgment -> SONNET.

## Environment

- Linux cloud container, no GPU. Rendering is software (Xvfb). Frame rate cannot be judged here.
- Unity CLI at `~/.local/bin/unity`; add it to PATH: `export PATH="$HOME/.local/bin:$PATH"`.
- Editor 6000.3.29f1 is installed through the CLI and needs a signed-in license. A fresh container may have neither: HANDOVER.md "Setting up a fresh cloud session".
- Cloud sessions cannot create GitHub releases or push tags.
- The Windows build cannot be run here; the Direct3D 11 path is checked by the human.

## Tracking files

| File | Purpose |
|---|---|
| PLAN.md | milestones, owners, status, acceptance criteria, risks |
| DECISIONS.md | every decision and every deviation from the report, with reason |
| HUMAN_TODO.md | things only the human can do |
| LOOK_LOG.md | one row per capture + look_check run |
| AUDIO_LOG.md | one row per audio render + check run and per look-suite run in phase B (A95) |
| CREDITS.md | every external asset: name, URL, license |
| LIGHTING.md | lighting setup and bake settings per scene (current state: section 13) |
| HANDOVER.md | start point for a new session: state, setup, checks, traps, open items |
| REVIEW_LOG.md | reviewer issues and the written answer to each (M5; phase B: AM4 credits check, Reviewers A and B) |
