# Hand-over sections of the phases, as they were on 2026-12-20

These are the phase sections of HANDOVER.md before the full review (phase FR). They are **history**: how each phase was built, its own
rebuild order and its test counts of that day. Nothing here is kept up to date.

- What is true now: [HANDOVER.md](../HANDOVER.md).
- The rebuild order and the tests now: `Tools/rebuild_all.sh --list` and `Tools/test_all.sh --list` (DECISIONS FR-89).
- Known to be out of date here: the start at 18:40 (now 17:58), the town that never changes with the clock, one closed café at night,
  `IwWorldBuild` and `Builds/Windows-Iwatsuki` (deleted; one build, `GameBuild`), all test counts, the "Open items" lists.

## Phase B (audio)

Finished 2026-12-07; on `main` since merge 066f1bb (branch `audio-m4-review`). Source of truth for audio: the spec `docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md` ("S§") and the research `docs/fears-to-fathom-audio/README.md` ("A§"). Do not edit `docs/`. Rules and key numbers are in CLAUDE.md "Audio (phase B)"; the reasons are DECISIONS rows A1-A106 (A106: option T1 on by default, the H13 decision); the measured state is the last rows of AUDIO_LOG.md.

### What exists

| Part | Where | Notes |
|---|---|---|
| Package | `Assets/FtfAudio/` | Reuse guide: `Assets/FtfAudio/README.md`. Mixer `Mixer/FtfAudioMixer.mixer` (built by code, S§2), presets, cues, 57 clips. |
| Ambience | `FtfAmbienceController`, `FtfAmbienceProfile` (Evening, Night), `FtfAudioZone`, `FtfVehicleSpawner` | 2D bed with loud / quiet zones, night opening drone, room hum, alarm clock (key R), cars (evening). |
| Footsteps | `FtfFootsteps`, `FtfSurfaceMap`, `FtfFootstepSet` | One step per `FtfHeadBob.Stepped` event (FtfLook change, A22); 4 surfaces, 26 clips. |
| Events | `FtfStingDirector` (K, Y, U, X), `FtfUiAudio` (F4, menu, options T1 / T2), `FtfVoicePlayer` (narration, phone, body) | Debug-key driven; the package reads no keys. |
| Microphone | `FtfMicInput`, `FtfMicTrigger`, `FtfMicCore` | Trigger and level meter (`FtfLevelMeter` in `FtfLook.UI`, wired by a persistent UnityEvent); closed by default. |
| Listener | `FtfListenerFollower` | The one AudioListener follows the active rig. |
| Render tooling | `FtfAudioRenderCapture`, `FtfAudioListenerTap`, `FtfAudioEventLog`, `FtfAudioCalibration`, `FtfAudioStem`, `FtfWavWriter` | Real-time listener tap, because `AudioRenderer` gives no samples in the container (A2). |
| Demo | `Assets/LookLab/Scripts/LookLabAudioKeys`, `LookLabAudioGlue`, `LookLabAudioCapture`; assembler step "Audio" | Keys in README.md / LOOKLAB.md; the whole `LookLabRuntime/Audio` branch is generated. |
| Sources | 39 own synthesis (`Tools/audio_synth/ftf_synth.py`, deterministic), 18 ElevenLabs (`Tools/elevenlabs/`, prompts in `Assets/FtfAudio/Generated/prompts.md`, 17 raw deliveries in `Tools/elevenlabs/raw/`) | Every file has a CREDITS.md row (57 of 57). |
| Checkers | `Tools/audio_check.py` (modes `assets`, `step0`, `render`), `audio_check_extra.py`, `audio_check_set.sh` | Header of `audio_check_set.sh` maps every S§11.3 target to its block. |
| Renders | `Captures/audio/final/` | 61 renders from the Linux build of 698b7cd (T1 on by default, A106); `check_set.txt` = the checker output. |

The assembler (`LookLabAssembler`, step "Audio", S§10.1) needs the mixer and the presets to exist: run `FtfAudioMixerBuilder.BuildBatch` and `FtfAudioPresetBuilder.BuildBatch` first on a project where they were removed (they are idempotent and keep GUIDs); `RebuildBatch` / the menu "Rebuild Mixer (new GUIDs!)" breaks every reference to the mixer.

### Set up for audio work in a fresh container

1. `git lfs pull` and then `git lfs checkout` (see the LFS trap below). Unity and the Editor as in "Setting up a fresh cloud session".
2. Python venv for the checkers. The repo has no install script; this is how `/home/user/ftf_audio_work/venv` was made (its `pyvenv.cfg`: `python3 -m venv`, Python 3.13) and the packages the tools import:
   ```
   python3 -m venv /home/user/ftf_audio_work/venv
   /home/user/ftf_audio_work/venv/bin/pip install numpy scipy soundfile soxr pyloudnorm pillow
   ```
   Versions of the last run: numpy 2.5.5, scipy 1.18.1, soundfile 0.14.0, soxr 1.2.0, pyloudnorm 0.2.0, Pillow 13.0.0. Who needs what: `audio_check*.py`, `audio_synth/`, `elevenlabs/process.py`: numpy, scipy, soundfile, soxr; `look_check.py`, `walk_mean.py`: numpy, Pillow; `docs/fears-to-fathom-audio/tools/test_audiometrics.py`: pyloudnorm (cross-check only); `check_secrets.py`: standard library only. `ffmpeg` is optional (resampling and mp3 decoding only). UnityPy was used only in the research phase A and is not needed.
   `audio_check_set.sh`, `verify_all.sh` and the tests use that venv path if it exists; elsewhere set `PY=/path/to/venv/bin/python` (or have numpy, scipy, soundfile, soxr, Pillow in `python3`).
3. ElevenLabs only if you generate: `export ELEVENLABS_API_KEY=proxy-injected` in the cloud container (the real key is a network secret the proxy injects, `request_credential` adds it; scripts never see it). Outside the cloud the variable holds the real key and stays out of the repo. Read DECISIONS A1 first.
4. Renders need the Linux player: `Tools/unity/build.sh linux`, then `Tools/unity/audio_render.sh <scenario>` (scenario names: header of `Assets/LookLab/Scripts/LookLabAudioCapture.cs`). Renders run in real time (a 300 s tour takes 300 s; all 61 of the final set took 5914 s) and need `xvfb-run`.

### Check that nothing is broken (audio)

Run the look suite above first (it must still read 50/50, 76/76, 49/49, 32/32), then:

```
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioSetup.ValidateBatch           # AudioManager (S§9.1)
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioMixerBuilder.ValidateBatch    # mixer (S§2)
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioPresetBuilder.ValidateBatch   # presets, cues, profiles (S§3, S§4.2)
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioImportRules.ValidateBatch     # clip import settings (S§9.2)
Tools/unity/run_method.sh LookLab.EditorTools.LookLabAssembler.AssembleAllBatch      # twice: same FTF-CHECK lines; one listener per scene
for t in audio_math mic step_event; do bash Tools/unity/tests/$t/run.sh; done        # 101/101, 64/64, 30/30
bash Tools/verify_all.sh                                                            # secrets, look_check 32/32, test_audio_check (38 tests), test_audiometrics
bash Tools/audio_check_set.sh Captures/audio/final                                  # 301 PASS in 104 blocks, 0 FAIL blocks
/home/user/ftf_audio_work/venv/bin/python Tools/audio_check.py assets Assets/FtfAudio/Audio/                          # 57 files
python3 Tools/audio_check.py step0 Captures/audio/step0/step0_player_tap.wav        # 21 PASS, 0 FAIL
```

Expected values (AUDIO_LOG, last rows, 2026-12-07):

- Audio validators: all PASS. Assembler: both Look Lab scenes and the grey box, same FTF-CHECK lines on every run.
- `audio_check_set.sh Captures/audio/final`: `SET-TOTAL 301 PASS in 104 blocks run`, `SET-SUMMARY blocks with a FAIL: 0; skipped renders: 0 (STRICT=1)`. Printed WAIVE lines, and only these: A76 (tour LRA 18.99 LU against 20) and six A80 lines; a fresh render of e-f7 may add WAIVE A15 on the A-MENU 20 ms line (3 of 4 renders in AT1, A106: frame / DSP-block timing, allowed by A103) (visual frame 21-37 ms against 20 ms). Printed SUPP lines: step0 21 PASS / 0 FAIL; assets 338 PASS / 3 FAIL (the three known: `FtfSting_Big_01` rise, `FtfSting_Big_02` centroid, both intermediates of the layered sting, A85; `FtfDog_Distant_01` rise 54 ms, A102).
- Key tour in the Linux player (`Tools/unity/player_tour.sh`, 1280x720): 57 checks, 0 failed (includes the audio keys and Minus).
- Windows build (`Tools/unity/build.sh windows`): 0 errors; never run (H5, H12).

If you change anything audible (a clip, a gain, the mixer, the head bob, `FtfAudio*` code on the render path): rebuild the Linux player, re-render the affected scenarios from that one build, run `audio_check_set.sh`, add rows to AUDIO_LOG.md. A set must come from one build: every report names the commit of its build.

### Traps (audio)

- **LFS pointers.** After a checkout, or after a partial fetch (`git lfs pull --skip`-style, `GIT_LFS_SKIP_SMUDGE=1`), run `git lfs checkout`. Otherwise every WAV under `Assets/FtfAudio/Audio/`, `Tools/elevenlabs/raw/` and `Captures/audio/` is a small text pointer instead of audio, and the checks fail in odd ways (read errors, wrong lengths). Test: `head -c 4 Assets/FtfAudio/Audio/Ambience/FtfBed_Evening.wav` must print `RIFF`.
- **One Unity process at a time.** Editor batch runs, builds and the Linux player renders share `Library/` and the lock file; two at once break both. Do not start a render while an Editor runs.
- **A build adds `InputSystem_Actions` to the `preloadedAssets` of `ProjectSettings/ProjectSettings.asset` temporarily.** After a build `git status` must show no change in `ProjectSettings/`; if it does, restore that file (`git checkout -- ProjectSettings`). Never commit it. The AUDIO_LOG build rows say "ProjectSettings clean afterwards".
- **The key tour overwrites `Captures/player-tour/`.** After `player_tour.sh` restore the committed set: `git checkout -- Captures/player-tour/`.
- **`Tools/unity/log_guard.sh` fails a run** (`run_method.sh`, `build.sh`, `audio_render.sh`, `player_capture.sh`, `player_tour.sh`) whose log has `Script error` or `error CS<n>`, whatever the exit code (A96). A `Start(...)` with parameters on a MonoBehaviour logs a "Script error" on every domain load and was invisible to the build report for four milestones.
- **STRICT mode.** `audio_check_set.sh` treats a folder named `final` as strict: a missing S§11.2 render is a FAIL, not a SKIP (A93). Test other sets in a folder with another name. The checker prints PASS / FAIL / WAIVE / SUPP; a WAIVE needs its DECISIONS row.
- **The ElevenLabs key is a proxy-injected network secret.** The scripts run with a placeholder value of `ELEVENLABS_API_KEY` in the cloud container; a real value must never be written to a file, a log or a commit. `check_secrets.py` takes about two minutes (it scans `Captures/` too).
- **Sound Effects has no seed.** A new call gives a new take. Identical rebuilds of the 17 generated assets come from the raw deliveries in `Tools/elevenlabs/raw/` through `Tools/elevenlabs/process.py` (deterministic, A48, A100); the command of each asset is in `prompts.md`. Do not delete a raw file. TTS has fixed seeds (A54).
- **Levels are calibrated by render, not by arithmetic** (A13). Gains are linear: one measuring render gives the exact dB offset. Clip gain, pan law (mono 2D loses 3 dB), roll-off and the Vorbis import all move the result, so a changed clip or cue gain means a new render, never a guess.
- **Real-time renders.** The capture is a real-time tap at 50 fps with every Camera disabled (A2, A4); the picture of an audio render is never judged. Guards in every report (written audio vs DSP clock, frame time, frames over 30 ms) fail the render with exit code 5.
- **Event-log notes cost nothing when logging is off** (A97): keep new log strings inside `if (FtfAudioEventLog.Active)`.
- **Debug panel.** The F1 panel is about 755 px tall; it fits at 720p after A91, with one long "Audio options" line overrunning its background.
- **Listener.** Never put an AudioListener on a camera or rig of a new scene: the assembler disables every other listener, and a second one breaks A-LIST.

### Open items (audio)

| Item | Where | What |
|---|---|---|
| Listening sign-off | HUMAN_TODO H10 | 18 items of S§12 with key and render each. No log says "sounds right" until the human answers. |
| Microphone on Windows | H11 | The container has no microphone; the mic law is tested with fake devices only (64/64). |
| Audio in the Windows build, UI warm-up hitch | H12 (with H5) | The UI warm-up at start takes 1.3-5.3 s under software GL (A88). Windows was never run. |
| Sounds too close to the game? | H17 | By ear: notification and stingers (rule 5). |
| Overlapping events | DECISIONS A94 | Y or U during the K peak, or K during the death-stack tail, are never rendered or limited. The K sting has 0.2 dB of true-peak headroom (-1.21 dBTP). The phase that adds scare logic needs a limiter on the Stings bus or a scheduling rule. |
| Distant dog | A102 | Rise 54 ms against the S§6.2 located-event target of 10 ms; kept, a known FAIL in the SUPP asset lines. |
| Located3D min distance 5.0 m | A84 | Deviation from S§3 / S§4.3: inside 5 m (hall, WalkHallway 4.66 m, Bed 4.9 m) key U does not change with distance. |
| Tour LRA | A76, A82 | 18.99 LU against 20 (WAIVE, Lead ruling): the value follows the tour's timing. |
| Start timing against the visual frame | A80 | Scheduled cues start 21-37 ms after the visual frame, 20 ms is the S§11.3 target (WAIVE A80, limit 45 ms). Start against the stamp is 0 ms. |
| Capture tooling inside `FtfAudio` | REVIEW_LOG RB-6 | `FtfAudioRenderCapture`, `FtfAudioListenerTap`, `FtfWavWriter`, `FtfAudioEventLog`, `FtfAudioCalibration`, `FtfAudioStem` live in the runtime assembly. A separate asmdef was refused for now (small, no effect when unused); do it when the package is reused. |
| Voice noise floor | A57 | The S§7 noise floor of TTS lines is not measured (no room-tone take); judged by ear in H10. |
| No door or switch sounds | A21 | No asset in the spec's list; another `FtfAudioCue` asset when a game needs one. |
| No voice keys beyond Minus | A67, A99 | Dialogue logic is not built; `FtfVoicePlayer` plays the lines it is given. |


## Phase W (the Iwatsuki street world)

Started 2026-12-08 on branch `claude/project-thread-tpumox` (PR #1). The human decided the game is openly set in the real Iwatsuki,
Saitama City (signs Japanese, spoken lines English, mid-August, made-up shop names, no house numbers). Contract: [WORLD.md](../WORLD.md);
generators and how to rebuild: [Tools/world/README.md](../Tools/world/README.md); decisions: DECISIONS rows W1-W23.

- **What exists**: a layout JSON from the brief's coordinates (`Assets/Iwatsuki/Layout/`), Blender-made FBX chunks and kit props with
  procedural textures (`Assets/Iwatsuki/Art/`), a material registry, the world builder / validator / capture code (`Assets/Iwatsuki/Editor/`),
  a first-person walker and small runtime parts (`Assets/Iwatsuki/Scripts/`), Blender composition previews (`Captures/world/`).
- **Unity run done 2026-12-09** (W24-W31): `Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity` / `_Night.unity` built and baked (~6.5 min each),
  validator 0 FAIL, walk means evening 22.9 / 23.2, night 12.8 / 12.3, look_check 10/10 on the spawns (LOOK_LOG). Rebuild: `Tools/world/unity/README.md` "Run order". Open: the human's look sign-off (H19).
- **Player build** (W32): `Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuild.BuildWindows` (or `BuildLinux`) -> `Builds/Windows-Iwatsuki/Iwatsuki.exe`,
  evening first, key **N** cycles evening / night / day keeping the player's place (`IwSceneKeys`); dev console on the key left of 1 or F1 (`IwDevConsole`: time, spawn, pos, speed, fly). Product name "Iwatsuki" only during the build. Look Lab builds (`Tools/unity/build.sh`) never pack the world scenes.
- **Day scene** (W33): `Iwatsuki_Day` = `IwWorldConfig.Day`; build `BuildDayBatch`, bake `BakeDayBatch` (~7 min). Not judged against the report (it has no day).
- **First-run risks** (`Tools/world/unity/README.md` "Not verified"): APIs shimmed in the offline compile, the axis wrapper (the probe check
  decides), lamp intensity (likely too dark, W10), bake time, edit-mode ground snap raycasts, the walk-route capsule sweep.
- **Asset upgrade U1** (2026-12-09, DECISIONS U1-1..U1-6, branch `claude/project-thread-hlmvum`): realistic cars (6 body types,
  LOD0/LOD1), building depth (eaves, gutters, sash windows, equipment, balconies, yard walls, gates, carports), poles/cables/kerbs/
  gutters/manholes/lamps/vending machines, trees and weeds; three review rounds. Everything is in `Tools/world/upgrade/` (start with
  PLAN.md). **Rebuild order matters**: `build_layout.py` -> `buildings.py` -> `streets_build.py` -> `nature_build.py`, then
  `Tools/world/upgrade/check_clearance.py` must print PASS (0 car / prop hits). Bakes now take ~15 min (evening, night), ~9 min (day).
- **Fill pass U2** (2026-12-10, DECISIONS U2-1..U2-5, branch `claude/fill-empty-spaces-*`): "fill every empty space". Back land as
  real plots (infill houses, workshop type J, ~1,060 small lots with dividers), front dressing of every house / shop / apartment, plaza
  edges, coin parkings, empty lots, roadside items; 34 new prop kits (`streets_fill.py`), new plant kinds (`nature_fill.py`), building
  backs and facade fill. Everything is in `Tools/world/fill/` (start with PLAN.md). Layout v6 = `build_layout.py` + `fill_u2.py`.
  After the rebuild order above also run `Tools/world/layout/check_walkable.py` (PASS) and `Tools/world/fill/audit_empty.py` (targets
  in PLAN.md). Captures: pass `-iwRes 960x540` for the walk sets (the default is 1920x1080 and takes 4x as long); the cloud container
  is stopped a few minutes after a turn ends, so long Unity jobs must be watched in the foreground.
- **Not built** (story-neutral world): traffic, trains, crossing barrier animation, the bell / train / cicada sounds (layout `emitters` only),
  interiors, Urakōji (P13 is a point), the player's house (lot `lot_hiraya_reserved` is kept free, W§9).

## Phase C (playable core and café)

Started 2026-12-11 on branch `claude/project-thread-9idzfr`. The human asked for the playable core (first-person controller,
picking up and using objects, phone UI, saving, a real main menu) and a very in-depth café where the main character works.
Plan, research and design: `Design/PhaseC/` (start with PLAN.md, then CAFE_DESIGN.md); worker reports in `Design/PhaseC/reports/`,
reviews in `Design/PhaseC/reviews/`; decisions DECISIONS C-1..C-52.

- **Code**: `Assets/Game/` (assemblies `Game`, `Game.Editor`; nothing references `Game`). `GameRoot` (mode state machine, input
  gates, services), `GameSettings` (settings.json), `SaveSystem` (3 manual slots + 2 rolling autosaves), `GamePlayer`, interaction
  contract (doors, sliding / auto doors, drawers, switches, pickups, inspect, save point, `MotionLight`), pockets, phone with
  Kotozute / ことづて (messenger), Sukima / スキマ (short-video feed, placeholder stills) and Michishirube / みちしるべ (offline map +
  A* navigation; all phone text is English since C-52), main / pause /
  options menus (45 settings, rebinding, Keep / Revert display box). Content is data: `Assets/Game/Content/*.json`.
  Input: `Assets/Game/Resources/GameControls.inputactions`, generated by `Tools/game/make_inputactions.py` (never hand-edit).
- **Café よたか珈琲店** at the NE corner of the P7 junction (replaced the doll shop lot): generators `Tools/world/cafe/`
  (`cafe_layout.py` patches the layout, `cafe_build.py` builds chunks, kits, textures, `cafe.json`, previews and runs
  `cafe_clearance.py`), placed in the scenes by `GameAssembler.Cafe`.
- **Scenes**: the three Iwatsuki scenes are built by IwWorldBuilder and then made playable by `Game.EditorTools.GameAssembler`
  (rebuilds `GameRuntime` every run; the evening scene hosts the main menu rig). The dev console exists only in the Editor,
  development builds and `GAME_DEV`.
- **Run order after any change**: `python3 Tools/world/cafe/cafe_layout.py` (only if the café footprint or outside props moved),
  `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py`, then in Unity (one process at a time, `Tools/unity/run_method.sh`):
  `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch`, `Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch`,
  `Game.EditorTools.GameAssembler.AssembleAllBatch`, the bakes (`IwWorldBuilder.BakeEveningBatch`, `BakeNightBatch`, `BakeDayBatch`,
  about 10-15 min each), `Game.EditorTools.GameBuild.BuildWindows`.
- **Checks**: offline compile `TMPDIR=/tmp/cc_x bash Tools/game/compile_check.sh all`; Unity `Game.EditorTools.GameplayTests.RunBatch`
  and `RunPlayBatch`, `MenuTests.RunBatch`, `PhoneTests.RunBatch`, `Iwatsuki.EditorTools.IwWorldValidate.ValidateBatch`
  (all must end with 0 FAIL); `/home/user/bpyvenv/bin/python Tools/world/upgrade/check_clearance.py` PASS.
- **Traps**: after a rebase or a fresh clone run `git lfs pull` and check that no LFS file is still a pointer (Unity then imports
  empty textures and kit models without an error); the café kit pieces import without lightmap UVs on purpose (`IwImportRules`);
  the scenes are regenerated, never edited by hand.
- **Open**: drink-making (later phase, in PLAN.md), real スキマ video clips, the story content (all messages are placeholders),
  an FtfStingDirector pause hook (the game defers the pause instead), the performance pass (separate thread), human items H20-H23.
- **Build** (2026-12-11): `Game.EditorTools.GameBuild.BuildWindows` -> `Builds/Windows-Game/Iwatsuki.exe`, 1.24 GB, 0 errors, 16 warnings (obsolete TMP `enableWordWrapping`); zipped with `zip -9` to stay under the 500 MB file limit of the project folder (`/mnt/project-files/builds/Iwatsuki_Windows_PhaseC.zip`). Revert `ProjectSettings/EditorBuildSettings.asset` after a build.
- **UI stress test** (2026-12-11, after Melvin saw overlapping buttons): `Tools/game/ui_stress.sh <round>` runs
  `Game.EditorTools.UiStressTest.RunBatch` (65 pages x 9 resolutions incl. 800x600, 4:3, 21:9, 4K; overlap, overflow, off-screen,
  hit-target and focus checks; contact sheets in `Captures/ui_stress/<round>/`). Must report `FTF-UI total: 0 issues` after any UI
  change. Report: `Design/PhaseC/reports/ui_stress.md`.
- **Known residuals (2026-12-11)**: the café front floor shows dark blotches in the bake (lightmap noise; try `IwWorldConfig.DirectSamples`
  64 -> 256 or a higher floor lightmap scale, both cost bake time); evening walk means after the café went in are 24.5 / 25.0
  (step-12 sets, target 23.5; the same frames of the U2 set gave 23.45 / 24.53), night 12.8 / 13.3, not re-tuned; the closed café at
  night is lit only by exit signs and the switches (dark on purpose); the night kitchen keeps a lit ceiling panel; arrow-key look for
  keyboard-only players is not built.

## Phase T (town audio: the sound clock and the cicadas)

Started 2026-12-13 on branch `claude/project-thread-4c4d0q` (Melvin: ideas 22 and 25 of the "What to add next" doc). Plan, research, sourcing
and review: `Design/TownAudio/` (PLAN.md first); decisions DECISIONS T-1..T-11; human items H24 (chime melody), H25 (listening).

- **What exists**: `IwTownClock` (static clock; the Game installs `GameState.Data.clockMinutes`, holds it while booting / loading and marks
  a jump on New Game / load), `IwTownSoundscape` (cicada beds per species, two 3D hotspots at the layout's cicada emitters, the bell at
  `em_bell` at 06:00 / 12:00 / 18:00, the 17:00 chime; at most 7 voices), `IwTownSoundProfile` (built from
  `Assets/Iwatsuki/Audio/Town/town_sound.json` by `IwWorldBuilder.Town.cs`), `IwIndoorZone` (the café, placed by `GameAssembler.Cafe`;
  the layer drops 14 dB inside). Dev console: `clock HH:MM`, `bell`, `chime`, `cicadas on|off`, `town`.
- **Sounds**: 10 clips in `Assets/Iwatsuki/Audio/Town/` from `Tools/town_audio/process.py` (raw recordings in `Tools/town_audio/raw/`,
  licences in `SOURCES.json` and CREDITS.md) and `synth.py` (the chime). Rebuild: `Tools/town_audio/README.md`.
- **Checks without Unity**: `bash Tools/world/unity/compile_check.sh` (PASS), `bash Tools/unity/tests/town_audio/run.sh` (54/54),
  `/home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/simulate.py` (every T-5 target met), `.../python -I Tools/town_audio/check.py` (0 FAIL).
- **Unity run (2026-12-13)**: `IwWorldBuilder.BuildTownProfileBatch` (profile), `IwWorldBuilder.PatchTownBatch` and
  `GameAssembler.PatchCafeIndoorZoneBatch` (only the town objects and the café zone, the bakes stay, T-11), then `IwWorldValidate.ValidateBatch`
  0 FAIL (12 town lines per scene), `GameplayTests` 98/98 and play 0 FAIL, `MenuTests` 64/64, `PhoneTests` 33/33, `GameBuild.BuildWindows`
  0 errors. After changing only `town_sound.json` or a clip: `BuildTownProfileBatch` is enough (scenes keep the reference). A full
  `BuildAllBatch` + `AssembleAllBatch` also builds the town layer and the zone (then re-bake as in Phase C).
- **Known limits**: with the clock at real time (`GameClock`, 1 game minute per real minute) the evening cicadas stop about 40 real minutes
  after 18:40, and the bell and chime only ring on their own if a scene's clock reaches 06:00 / 12:00 / 17:00 / 18:00 (use the console).
  The existing FtfAmbience bed still plays at full level inside the café (no FtfAudioZone there; only the town layer has the indoor zone).
  The cicada beds are collages of one or two takes per species; judged by spectrogram, not by ear (H25).

## Phase TL (town life: "Living Iwatsuki")

Started 2026-12-14 on branch `claude/project-thread-fwn3o4` (PR #9). Melvin asked for walking to feel less slow without changing the walk speed or the map.

Where to read more:

- Plan and build prompt: `Design/TownLife/PLAN.md`, `BUILD_PROMPT.md`.
- Stage notes: `M0.md`, `M3.md`, `M4.md`, `M5.md`.
- Review answers: `reviews/M5.md`. Story hooks: `STORY_HOOKS.md`. Playtest: `PLAYTEST.md`.
- Decisions: DECISIONS TL-1 to TL-31 (TL-31: traffic queues fixed and density raised after the first playtest). Human items: H26 to H31.

### What exists

- **Phone in hand while walking (M1).**
  - Tab tap brings the phone up in hand (63 % of the screen height, walk speed 1.5 m/s). Hold RMB / LT for Focus. Sprint lowers the phone.
  - `delivery.prefer: walking`, `expiresAfter` (counts from seen), place triggers (`Assets/Game/Resources/place_triggers.json`), feed `nearPlace`.
- **Place beats (M2).**
  - `IwBeatDirector` reads `Assets/Iwatsuki/Audio/Beats/beats.json` (written by `Tools/town_life/place_beats.py`).
  - 10 beats at real houses, up to 3 voices, TV curtain flicker.
- **Traffic (M3).**
  - Generated lane graph: `Tools/world/traffic/` (`build_lanes.py`, `check_lanes.py`).
  - Sim and system: `Assets/Iwatsuki/Scripts/Traffic/` (`IwTrafficSim` pure C#, `IwTrafficSystem`, `IwSignalController`, `IwVehicleRig`).
  - Own vehicle models: `Tools/world/traffic/vehicles_build.py` (bpy). Sounds: `Tools/town_life/traffic_audio.py`.
  - Left-hand traffic, signals at P1 and P7, cars never hit the player, full road-works closures (TL-14). Town traffic setting Low / Medium / High.
- **Trains (M4).**
  - The real weekday timetable (`Assets/Iwatsuki/Layout/iwatsuki_trains.json`, from NAVITIME).
  - `IwTrainPlan` (pure C# speed profile, crossing timing), `IwTrainSystem` (pools, sound, story API), `IwLevelCrossing`.
  - The P6 crossing with a works closure (TL-23).
- **Shared.**
  - `IwDopplerGuard`: Doppler 0 for 2 frames on a listener jump or a voice hop.
  - Layer 8 "Vehicle".
  - Voice budget of 8 (TL-25).

### Rebuild order

1. Lanes: `python3 Tools/world/traffic/build_lanes.py`, then `check_lanes.py` (PASS).
2. Vehicle models, if changed: `vehicles_build.py` (needs `pip install bpy`).
3. Clips, if changed: `traffic_audio.py`, `train_audio.py`, `process.py`.
4. Unity patch batches. They leave the bakes alone, so no re-bake is needed: `IwWorldBuilder.PatchBeatsBatch`, `PatchTrafficBatch`, `PatchTrainsBatch`.
5. Then `IwWorldValidate.ValidateBatch`.

### Checks

Tests:

- `Iwatsuki.EditorTools.IwTrainTests.RunBatch` (35)
- `IwTrafficTests.RunBatch` (31)
- `IwTrafficTests.SoakBatch` (`IW_TRAFFIC_SEEDS`)
- `IwBeatTests.RunBatch` (16)
- `Game.EditorTools` GameplayTests (101 + play), PhoneTests (46), MenuTests
- `Tools/game/ui_stress.sh`

Performance:

- Cloud perf walk: `bash Tools/game/perf_walk.sh <out> evening|night` (Linux player, `-batchmode -nographics`, about 5 minutes; TL-12).
- Baseline: `Captures/perf/m0_baseline`. M5: `Captures/perf/m5`.

Captures:

- Posed train shots: `IW_TRAIN_AT=dir:sec` and `IW_EXTRA_SHOTS=Tools/town_life/train_shots.json` with `IwWorldCapture.CaptureBatch`.

### Traps

- **TagManager.** `ProjectSettings/TagManager.asset` holds layer 8 "Vehicle": keep it when you revert Unity run artifacts. Revert only `Packages/`, `TimeManager.asset` and `EditorBuildSettings.asset`.
- **Emission.** The Standard shader drops `_EMISSION` if the GI flag is EmissiveIsBlack; use None (TL-22). Setting `Material.shader` clears keywords.
- **Barrier mesh.** The split barrier FBX is mirrored against the kit wrapper; it is turned 180 degrees.
- **Rails.** The rails sit at a flat 0.30 m.
- **Float clock.** The float town clock steps about 7 ms; anything that moves on it must smooth or accumulate in double (TL-29).
- **Development build size.** A development Windows build zips to about 540 MB, over the project folder's 500 MB limit. Split it into two zips (M5.md).

### Open items

- H26: Windows perf walk on Melvin's PC.
- H28, H29, H30: listening (beats, traffic, trains).
- H31: playtest (PLAYTEST.md).
- Deferred follow-ups: see M5.md "Open".

## Phase R (rail: riding the Tobu train)

Started 2026-12-20 on branch `claude/project-thread-3lpd7r`. Melvin asked for a plan per transport method, then "do the prompts beforehand and the following implementation". The player walks from the town into 岩槻 station, pays with an IC card, rides the Tobu Urban Park Line one stop to 東岩槻 and back.

Where to read more:

- Build prompt (defaults picked for Melvin's open choices in section 2): `Design/Train/BUILD_PROMPT.md`. Team plan: `TEAM.md`. Shared coordinates: `CONTRACT.md` and `RailLayout.cs`. Signs and sounds: `SOUNDS.md`.
- Reviews: `Design/Train/reviews/` (R1 code, R1 flow, R1 answers, R2). Story hooks: `Design/Train/STORY_HOOKS.md`.
- Decisions: DECISIONS R-1 to R-24 (R-24: no riding into the station, added when the travel PRs were combined). Human items: H41 to H43.
- Research notes and the plan doc: `/mnt/project-files/travel/train/`.

### What exists

- **Scenes** (all generated, `Assets/Iwatsuki/Scenes/Station/`): `Iwatsuki_Station_Evening/Night`, `Higashi_Station_Evening/Night`, `Train_Interior_Evening/Night`. Keys `st_<station>_<time>` and `train_<time>` (`GameScenes`); the day town maps to the evening rail scenes (R-6).
- **Data and money** (`Assets/Game/Runtime/Rail/`): `RailNames` (line, km, fares, which types stop where), `RailTimetable` (reads the shared `iwatsuki_trains.json`; service day from 04:00), `IcCard` (balance, entry, exit, charge, adjust; save section `rail`), placeholder money 1,240 yen card / 3,000 yen cash (R-2).
- **Station devices**: `TicketGate` + `GateReader`, `FareMachine` (charge / adjust), `StaffWindow`, `DepartureBoard`, `BenchWait`, `PlatformTrain` (timetabled trains with doors, melody, announcements), `RailStation` (per-scene station facts, track-bed rescue), `TaxiStand` (東岩槻).
- **The ride** (`RideController`, R-11): pull-out in the station (14 s, locked to the car), cruise in the carriage scene (scenery strips, LCD, cabin sound, free walking), pull-in at the destination. Passed stops (七里, 豊春, 春日部 for expresses) show a card and bring the player back (R-10). No autosave during a ride (R-18).
- **Scene travel**: `RailTravel` (one fade, one load, save captured in memory), `RailSpawn` (named arrival points), `StationEdge` (walk-in portals: town ↔ 岩槻).
- **Assets**: signs `Assets/Iwatsuki/Station/Signs/` (`Tools/world/station/signs.py`), 17 own-synthesis sounds `Assets/Iwatsuki/Station/Audio/` (`rail_audio.py`), scenery strips (`scenery.py`), BIZ UDPGothic font (OFL).

### Rebuild order

1. Signs / sounds / scenery, if changed: `/home/user/h3venv/bin/python -I Tools/world/station/{signs,rail_audio,scenery}.py` (venv: pillow, numpy, scipy, soundfile).
2. Scenes: `Tools/unity/run_method.sh Game.EditorTools.RailScenes.BuildIwatsukiBatch` (then `BuildHigashiBatch`, `BuildTrainBatch`); about 6 min per station scene with the bake, 20 s for the carriage. `-railOnly=evening|night`, `-railNoBake`.
3. Town portal (town lightmaps untouched): `Game.EditorTools.GameAssembler.PatchTownRailBatch`. Runtime-only station additions after a bake: `PatchRailStationsBatch`.
4. Build settings come from `GameBuild.Scenes` (town + rail scenes).

### Checks

- `Game.EditorTools.RailTests.RunBatch` (55): fares, card, timetable, bench, scene keys, platform tracks, expresses.
- Scripted ride in the Linux player: `Tools/game/rail_smoke.sh [HH:MM] [speed]` (needs `GameBuild.BuildLinux -ftfDev`); 岩槻 → carriage → 東岩槻 → back → town → station, the track-bed rescue and the taxi after the last train. Expect `RAIL-SMOKE total ... 0 FAIL`.
- Captures: `Game.EditorTools.RailCapture.CaptureBatch -railRes 960x540` (views in `Tools/world/station/shots.json`, output `Captures/rail/`), then `python3 Tools/look_check.py Captures/rail/<scene>/views`.
- Offline compile without a dotnet SDK: Unity's bundled Roslyn (`<Editor>/Data/DotNetSdkRoslyn/csc.dll` run by `<Editor>/Data/NetCoreRuntime/dotnet`) against `Library/ScriptAssemblies`; the build thread's script was `/home/user/cc.sh` (not in the repo).

### Traps

- **`GetComponent<T>() ?? AddComponent<T>()` fails in the Editor** (Unity's fake null): use `RailEditorUtil.Ensure<T>`.
- **`SaveSystem.Restored` is an instance event**: subscribe through `SaveSystem.Instance`.
- **`TextAsset.text` allocates a new string on every read**: cache parsed data per asset instance.
- **Fades**: `FtfRigSwitcher` writes its fade alpha every frame; hold black in `LateUpdate` on `GameRoot.I.switcher.fade`.
- **Bakes die when the container stops**: rerun one time of day with `-railOnly=night`.
- **Rail scenes have their own `.lighting` asset** (5 texels/unit, R-15); the town's are not touched.

### Open items

- H41 playtest, H42 listening, H43 choices (seated passengers, rail subtitles when subtitles are off).
- Deferred: a sign at the 岩槻 plaza (needs a rebuild + re-bake), voices for the announcements (after Melvin approves the lines), other stations, Saturday timetable, mobile card.

## Phase BK (the rideable city bike)

Started 2026-12-18 on branch `claude/project-thread-68kj19` (on top of PR #11). Melvin asked for a plan per transport method, then for the bike to be built ("Great can u do this? Create a prompt for yourself first").

Where to read more:

- Plan and build prompt: `Design/Bike/PLAN.md` (Claude Doc https://claude.ai/artifact/NdTZo1NybfYNYaoTDHo1ph), `BUILD_PROMPT.md`.
- Stage notes: `Design/Bike/B1.md` .. `B4.md`. Reviews: `Design/Bike/reviews/`. Story hooks: `Design/TownLife/STORY_HOOKS.md` "Bike".
- Decisions: DECISIONS BK-1 to BK-19 (no BK-13). Human items: H32 (ride playtest), H33 (listening), H34 (open plan choices).

### What exists

- **Riding** (`Assets/Game/Runtime/Ride/`): `BikeRider` (on the player, states OnFoot / Mounting / Riding / Dismounting, push mode), `RideMath` (all numbers), `RideProfile` + `Assets/Game/Content/bike.json` (profiles mamachari and mamachari_assist, spots home and cafe_rack, zones, prompts), `PlayerBike` (Interactable: unlock and ride, lock on park, conditions, save section), `RideParking`, `NoRideZone`, `BikeViewmodel` (turning bar, levers, bell, stand, dynamo lamp), `BikeAudio`, `BikeDevCommands`.
- **Player hooks**: `GamePlayer` hands its frame to the rider while riding (`RidePose`, `SetRideEye`, `SetRideController`, `RideMove`, `EndRide`, `moveCap` for pushing); `GameRoot.Riding / RidePocketsPhone`; `Interactor.SetRidePrompt`; `PlaceTrigger.requireOnFoot`.
- **Input**: the Ride map in `Assets/Game/Resources/GameControls.inputactions` (generated by `Tools/game/make_inputactions.py`), seven rebind rows and three options in the settings.
- **Traffic** (shared, in Iwatsuki): `IwTrafficSystem.SetPlayerMotion(pos, vel, mode)`, moving leader in `IwTrafficSim.PlayerGap`, safe passing (BK-14), `PlayerHonked`. `IwBeatDirector.LeadFor` (loop lead by speed). `IwDevConsole.Extra` (commands from other assemblies).
- **Model**: `Tools/world/bike/bike_build.py` (bpy) -> `Assets/Game/Art/Bike/PlayerBike.fbx` + `PlayerBike.json`; materials built by the assembler into `Assets/Game/Art/Bike/Materials/`.
- **Sounds**: `Tools/bike_audio/bike_audio.py` -> `Assets/Game/Audio/Bike/` (12 clips) + the traffic freewheel and bell.
- **Wiring**: `GameAssembler.Bike.cs` (step "Bike": rider, bike at the home spot, zones, audio). `AssembleAllBatch` is the bike's patch batch: it only replaces GameRuntime, no re-bake.

### Rebuild order

1. Model, if changed: `/home/user/bpyvenv/bin/python Tools/world/bike/bike_build.py` (prints the near-plane margin; fails below 0.35 m).
2. Clips, if changed: `/home/user/ftf_audio_work/venv/bin/python -I Tools/bike_audio/bike_audio.py`, then `Tools/audio_check.py assets Assets/Game/Audio/Bike/`.
3. Input asset, if the Ride map changed: `python3 Tools/game/make_inputactions.py`.
4. Unity: `Game.EditorTools.GameAssembler.AssembleAllBatch` (no re-bake).

### Checks

- `Game.EditorTools.RideTests.RunBatch` (edit mode: maths, content, input, zones, save, mount / dismount, places on foot, push, conditions, console) and `RideTests.RunPlayBatch` (play mode: 0 steps while riding, 0 B per tick, cruise speed, kerb 0.15 climbs / step 0.30 stops, zone stop, phone).
- `Iwatsuki.EditorTools.IwTrafficTests.RunBatch` (adds rider leader, passing, head-on and crossing riders, 0 alloc while riding), `IwBeatTests.RunBatch` (lead by speed).
- The phase C and TL suites (GameplayTests, PhoneTests, MenuTests, `ui_stress.sh`) and the `step_event` golden test must stay green.

### Traps

- **Offline compile.** Without a Unity licence the C# can still be compiled against the editor's own DLLs with `dotnet` (see `Design/Bike/B1.md` "Offline compile"); it catches compile errors only, not behaviour.
- **Material names.** The world's Blender helpers assert the `IW_` prefix; the bike's materials are `IW_BK_*`.
- **Near plane.** Anything added to the bar or the forearms must stay 0.35 m from the eye (0.3 m near plane); the generator checks it.
- **Push mode** turns the bike's colliders off; it can clip a wall on the player's right (accepted, BK-16).

### Open items

- H32 ride playtest, H33 listening, H34 the plan's open choices.
- Unity-only steps not yet run in the build session are listed in `Design/Bike/B4.md` "Status".

## Phase CR (car rides as a passenger)

Started 2026-12-20 on branch `claude/project-thread-lnrzgx` (on top of the bike branch `claude/project-thread-68kj19`, which is on top of PR #11). Melvin asked for a plan per transport method, then: "do the prompts beforehand and the following implementation for everything" (open choices: the plan's recommendations).

Where to read more:

- Plan: Claude Doc https://claude.ai/artifact/GugjmYKUfoLMAVxouAmFKh. Build prompt: `Design/CarRides/BUILD_PROMPT.md` (section 2 = choices in force). Ride body contract: `Design/CarRides/RIDE_BODY_CONTRACT.md`. Playtest: `Design/CarRides/PLAYTEST.md`. Story hooks: `Design/TownLife/STORY_HOOKS.md` "Car rides".
- Decisions: DECISIONS CR-1 to CR-15. Human items: H35 (ride playtest), H36 (listening), H37 (open plan choices).

### What exists

- **Traffic core** (Iwatsuki, shared with the taxi and bus thread): `IwTrafficSim` pinned vehicles (route, stops with kerb / dwell / hold / exit marks, hazards, kerb pull, no despawn), rail full stop (CR-1), `JumpToStop`, `BackOff`; `IwTrafficSystem` rides (`RequestRide`, `PinVehicle`, ride body pool, `PlayerInSim`, cabin mute, stuck guard, `RideTick` events); `IwRoutePlanner`; `Rides/IwRide`, `IwCabin`, `IwSeatAnchor`; `IwVehicleRig.SetIndicator(2)` = hazards.
- **Game** (`Assets/Game/Runtime/Car/`): `CarPassenger` (the seated player, takes over `GamePlayer.Tick` like `BikeRider`), `CarRideDirector` (one per scene: rides.json, phases, fades, belt, stops, skip, chime, beats, events), `CarCabinControl` (door, belt, window, radio, glove box, visor hotspots), `CarCabinAudio`, `CarMath`, `CarDevCommands` (`ride list|<id>|here|skip|end|info`). `GameRoot.InCar / CarPhoneAllowed / CarTransition`; `SaveSystem` waits for the ride; `Interactor.restrictTo`.
- **Data**: `Assets/Game/Content/rides.json`, two disabled placeholder rides.
- **Model**: `Tools/world/car/ride_body_build.py` (bpy, `/home/user/bpyvenv`) -> `Assets/Iwatsuki/Art/Traffic/Veh_KeiTall_Ride.fbx` + `.json`; the prefab `Assets/Iwatsuki/Generated/Traffic/Veh_KeiTall_Ride.prefab` is built by `IwWorldBuilder.Traffic` (`PatchTrafficBatch`).
- **Sounds**: `Tools/car_audio/car_audio.py` -> `Assets/Game/Audio/Car/` (16 clips, deterministic).
- **Wiring**: `GameAssembler.Car.cs` (step "Car" after "Bike").

### Rebuild order

1. Model, if changed: `/home/user/bpyvenv/bin/python Tools/world/car/ride_body_build.py`.
2. Clips, if changed: `/home/user/ftf_audio_work/venv/bin/python -I Tools/car_audio/car_audio.py`, then `Tools/audio_check.py assets Assets/Game/Audio/Car/`.
3. Unity: `Iwatsuki.EditorTools.IwWorldBuilder.PatchTrafficBatch` (prefabs + the Traffic object, no re-bake), then `Game.EditorTools.GameAssembler.AssembleAllBatch`.

### Checks (2026-12-20)

- `Game.EditorTools.CarRideTests.RunBatch` 45/0; `Iwatsuki.EditorTools.IwTrafficTests.RunBatch` 122/0 (rail stop, planner, pinned ride, player at the pick-up, system rides, 0 alloc); soak seeds 1-4 PASS; assembler 0 FAIL in all three scenes.
- Still green: `step_event` golden (30), PhoneTests, IwBeatTests, GameplayTests (edit + play), MenuTests, IwTrainTests, RideTests edit 82/0 (bike branch head 1beab72 merged in).
- Windows development build: 0 errors, `Iwatsuki_Windows_CarRides_Dev_part1.zip` + `_part2.zip` in the project's builds folder.

### Traps

- **New scene in an edit-mode test unloads assets.** `GameplayTests.BuildScene()` unloads what nothing references: load the lane graph again after it (it becomes fake-null, "no sim").
- **Shared GUIDs.** The car-core `.meta` files come from the taxi thread (59fac1c); never let Unity make new ones for those paths.
- **No lane crosses the railway** with the closures on, so ride routes never meet the crossing (CR-1 is tested on a synthetic graph).
- **LFS pointers.** A fresh clone may have LFS pointers for the bike files: `git lfs pull` before assembling, or the bike step throws.

### Open items

- H35 playtest, H36 listening, H37 the plan's open choices.
- Not done in this pass: ride captures through `look_check.py`, a ride audio render + AUDIO_LOG row (needs a render scenario in the game player), a Linux player perf run (only the editor 0-alloc test ran).

## Phase SC (rental share scooters)

Started 2026-12-20 on branch `claude/project-thread-opnbcm` (on top of the bike branch `claude/project-thread-68kj19`, which holds PR #11). Melvin asked for a plan per transport method, then "do the prompts beforehand and the following implementation for everything"; open plan choices use the plan's recommended options (HUMAN_TODO H40 lists them).

Where to read more:

- Plan and build prompt: `Design/Scooter/PLAN.md` (Claude Doc https://claude.ai/artifact/Pk7BnkVhd4H1FWzMS4zKwx), `BUILD_PROMPT.md`, team set-up `TEAM.md`.
- Stage notes: `Design/Scooter/SC1.md` .. `SC4.md`. Review: `Design/Scooter/reviews/R1.md`. Story hooks: `Design/TownLife/STORY_HOOKS.md` "Share scooters".
- Decisions: DECISIONS SC-1 to SC-13. Human items: H38 (ride playtest), H39 (listening), H40 (the picks in force).

### What exists

- **Shared riding seam** (`Assets/Game/Runtime/Ride/RideVehicle.cs`): `PlayerBike` and `ShareScooter` both derive from `RideVehicle`; `BikeRider` rides any of them (`SpeedCap`, `CanDrive`, `ToggleMode`, `SnapParking`, `RideCondition`, `HasBell`, `Hidden`). Ride profile field `kerbSpeed`; zone flag `motorOnly` (`NoRideZone.Motor` is set while a throttle profile is mounted).
- **Rental** (`Assets/Game/Runtime/Share/`): `ShareModel` (plain C#: rent, reserve, fare, battery, docked charging, stranded end, receipts), `ShareSystem` (owns model, ports, scooters, save hooks), `ShareScooter` (Interactable: rent on hold-E, lamps, battery bars, lock LED, speed lamp in pavement mode), `SharePort` (slots and LEDs), `ShareAudio`, `ShareContent` + `Assets/Game/Content/share.json` (operator のりば, profile escooter, ports A/B/C + station pin, fleet of 8, fares, quiz, prompts).
- **Phone app** Noriba (`ShareApp`, fourth dock icon N, key 4; the operator's in-world signs read のりば, the phone text is English per C-52): sign-up, rules quiz (setting "Scooter rental rules quiz": Ask / Skip), map of ports, reserve, unlock, ride screen, end-ride photo, receipts. `PhoneController.OpenAppAt`, `MapApp.SetDestinationPoint`.
- **Input**: `Player/App4` (4) and `Ride/Mode` (M, d-pad down) in `GameControls.inputactions`; two rebind rows.
- **Save**: `SaveData.share` (`ShareSave`, no version bump).
- **Model**: `Tools/world/share/share_build.py` (bpy) -> `Assets/Game/Art/Share/ShareScooter.fbx` + `.json` (5442 tris), import rules `ShareImportRules.cs`.
- **Sounds**: `Tools/share_audio/share_audio.py` -> `Assets/Game/Audio/Share/` (9 clips: motor loop, unlock, lock, beeps, kickstand, ...).
- **Wiring**: `GameAssembler.Share.cs` (step "Share" after "Bike": ports, scooters at stock, zones, audio, road-glow material `Assets/Game/Art/Share/Materials/SH_RoadGlow.mat`). Like the bike, `AssembleAllBatch` only replaces GameRuntime.

### Rebuild order

1. Model, if changed: `/home/user/bpyvenv/bin/python Tools/world/share/share_build.py`.
2. Clips, if changed: `/home/user/ftf_audio_work/venv/bin/python -I Tools/share_audio/share_audio.py`, then `Tools/audio_check.py assets Assets/Game/Audio/Share/`.
3. Input asset, if a map changed: `python3 Tools/game/make_inputactions.py`.
4. Unity: `Game.EditorTools.GameAssembler.AssembleAllBatch`.
5. Port captures: `IW_EXTRA_SHOTS=Tools/world/share/port_shots.json` with `Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch -iwOnly sc_ -iwNoWalk`.

### Checks

- `Game.EditorTools.ShareTests.RunBatch` (model, content, input, zones, bench riding with the real model, slot return off-axis, charging, stranded end, refused mount).
- `RideTests.RunBatch` / `RunPlayBatch` (now 8 profile rows incl. the scooter mode row), `PhoneTests.RunBatch` (`CheckShareApp`), `MenuTests.RunBatch`, `GameplayTests.RunBatch`, the `step_event` golden test.
- `Game.EditorTools.EdgeRideTests.RunPlayBatch`: the bike ridden into the station edge in the real town scene (R-24).
- `AssembleAllBatch` runs the share step's own checks (3 ports, slots grounded, outside no-ride zones, free of world colliders, stock docked).

### Traps

- **Front probe.** The bike branch's `BikeRider.FrontBlocked` (a thin box swept forward from `stepOffset` up to `probeUp + probeRadius`, walls only steeper than `slopeLimit + 3`) serves the scooter too; the scooter keeps `probeUp` 0.5 like the bike (an early 0.45 workaround was dropped in the merge).
- **Edit-mode speed.** `CharacterController.velocity` is 0 in edit-mode tests; measure displacement.
- **`NoRideZone.Motor`** is static: tests must reset it in `finally`.
- **Materials folders** must exist before `AssetDatabase.CreateAsset`; the share step makes its own.

### Open items

- H38 ride playtest, H39 listening, H40 the picks in force. Not done from review R1: Return with E at the port (SC-5, the app ends rides), a mode letter on the display, a 0-GC test beyond the rider tick. No audio render path exists for Iwatsuki (same as BK-19).

## Phase TX (taxis and the community bus)

Started 2026-12-18 (plan) and built 2026-12-20 on branch `claude/project-thread-2n8nxs`, on top of the car branch `claude/project-thread-lnrzgx` (merged at ff5cdcf, which carries the bike branch and main with PR #11 / #12). Melvin asked for a plan per transport method, then: "do the prompts beforehand and the following implementation for everything"; open choices went with the plan's recommendations (`Design/Transit/BUILD_PROMPT.md` section 3).

Where to read more:

- Plan: Claude Doc https://claude.ai/artifact/V4osXbzbCAUw4cTwq141h7. Build prompt `Design/Transit/BUILD_PROMPT.md`; interface between the Iwatsuki and game sides `Design/Transit/RUNTIME_CONTRACT.md`; team `Design/Transit/TEAM.md`; reviews `Design/Transit/reviews/R1.md`, `R2.md` (with the fix answers).
- Decisions: DECISIONS TX-1 to TX-22. Human items: H44 (playtest), H45 (listening), H46 (look of the stops, taxi and bus). They were H41-H43 on the taxi branch and were renumbered when the travel PRs were combined, because the train (H41-H43) reached main first.

### What exists

- **Data and pure code** (Iwatsuki, `Assets/Iwatsuki/Scripts/Transit/`): `IwBusTimetable` (`Assets/Iwatsuki/Layout/iwatsuki_buses.json`, from `Tools/town_life/bus_timetable.py`), `IwCalendar` (game date, holidays, bus service days), `IwTaxiTariff` (tariff table + allocation-free `IwTaxiMeter`), `IwBusStop`.
- **Stops**: four poles (本町三丁目 and 岩槻人形博物館, both directions) with own timetable and stop-name signs, bench at 本町三丁目 towards 府内 (`Tools/world/transit/transit_textures.py`, `transit_build.py` -> `Assets/Iwatsuki/Art/Transit/`, `iwatsuki_transit.json`), placed under `IwatsukiRuntime/Transit/Stops` by `IwWorldBuilder.Transit`.
- **Vehicles**: `Veh_Taxi` (`Tools/world/transit/taxi_build.py`, `taxi_textures.py`) and `Veh_Bus` (`bus_build.py`, `bus_textures.py`, `Bus.json`), prefabs in `Assets/Iwatsuki/Generated/Traffic/` built by `IwWorldBuilder.Traffic` / `.TransitVehicles` with `IwCabin` seats, hotspots and the rigs `IwTaxiRig` (dash sign, meter digits, sliding door) and `IwBusRig` (doors, destination / next-stop signs, stop lamps, figures, kneel).
- **Traffic**: taxis in the free spawner (6 % day / 4 % night), `IwBusSystem` runs one bus per timetable run through the two town poles on service days (TX-10..TX-12).
- **Game** (`Assets/Game/Runtime/Transit/`): `TaxiDirector` (hail, call from Michishirube's "Call a taxi", destination list `TransitMenu`, meter, Stop here, Pay with the receipt item, get out), `BusDirector` (get on, tap card, stop buttons, get off and pay, forced get-off at the last town pole), `TransitAudio`, `TransitHotspot`, `TransitMath` (kerb spots, no-stop zones, fares, receipt), `TransitDevCommands` (`taxi call|cancel|info`, `bus next|info`). Map: bus stops as places with a "next bus" strip. Wiring `GameAssembler.Transit.cs`.
- **Sounds**: `Tools/transit_audio/transit_audio.py` -> `Assets/Iwatsuki/Audio/Transit/` (23 clips, deterministic), `Tools/transit_audio/check.py`.

### Rebuild order

1. Timetable / stops data, if changed: `python3 Tools/town_life/bus_timetable.py`, `python3 Tools/world/transit/transit_textures.py`, then `/home/user/bpyvenv/bin/python Tools/world/transit/transit_build.py`; map data `python3 Tools/game/map/build_map.py`.
2. Models, if changed: `taxi_build.py` / `bus_build.py` with `/home/user/bpyvenv/bin/python` (textures first).
3. Clips, if changed: `/home/user/ftf_audio_work/venv/bin/python -I Tools/transit_audio/transit_audio.py`, then `Tools/transit_audio/check.py` and `Tools/audio_check.py assets Assets/Iwatsuki/Audio/Transit/`.
4. Unity (no re-bake): `Iwatsuki.EditorTools.IwWorldBuilder.PatchTrafficBatch`, `Iwatsuki.EditorTools.IwWorldBuilder.PatchTransitBatch`, then `Game.EditorTools.GameAssembler.AssembleAllBatch`.

### Checks (2026-12-20)

- `Iwatsuki.EditorTools.IwTransitTests.RunBatch` 123/0 (`RunDataBatch` 34/0 without scenes); `Game.EditorTools.TransitGameTests.RunBatch` 122/0 (meter, receipt, fares, kerb spots on the real lane graph, a whole called-taxi ride, a whole bus ride both directions, put-down, stuck escape, 0 alloc while riding).
- Still green after the merge: IwTrafficTests 122/0, CarRideTests 45/0, RideTests 82/0, GameplayTests 101/0, PhoneTests 46/0, MenuTests 57/0, IwTrainTests 35/0, IwBeatTests 17/0; patch batches and assembler 0 FAIL (the old menu-pose WARN only); UI stress rounds tx1 / tx2 0 issues (tx2 has the destination menu pages).
- Bus-stop captures `Captures/world/unity/Iwatsuki_{Evening,Night}/transit` look_check 8/8 PASS (LOOK_LOG); clip checks 71 + 89 PASS (AUDIO_LOG).
- Perf walk (Linux dev player, evening, `Captures/perf/tx_evening`): main thread 1.342 / 1.205 ms (M5 1.362), traffic 0.126 ms (M5 0.089, within the +0.1 ms budget), GC 15.2 / 2.5 B per frame (M5 27.3: the same periodic phone allocations, none from transit). The walk runs at 18:40, after the last bus.

### Traps

- **Exit marks after the last stop hold a ride for good** (car core CR-R1 #4): give a ride a plain end stop if it should drive on (the bus does).
- **The eastbound corridor is a car trap** (TL-31): a full-size ride cannot start there unless `ownerRemoves`, and a taxi stop there could reach nothing (TX-11, TX-13).
- **Hotspots added at run time** need `Interactor.InvalidateLookups()` (the Interactor caches "nothing here" per collider).
- **Shared GUIDs** with the car thread (see Phase CR traps); the ride body prefab and cabin materials came from that branch.
- **Edit-mode tests that open a new scene** unload assets loaded before (reload the lane graph after `GameplayTests.BuildScene()`).

### Open items

- H44 playtest, H45 listening, H46 look. No player audio render or ride captures (need play mode); no Linux perf numbers for riding beyond the perf walk in this pass.
- The taxi's Station destination is still off although the station scenes now exist (phase R): `GameAssembler.Transit` checks the old path `Assets/Iwatsuki/Scenes/Iwatsuki_Station.unity` (TX-19), and the `station` place in places.json lies outside the core, not at the town's station edge. Turning it on needs a drop-off at the `fromstation` spawn and is left open; the plan doc's layout table still shows the first pole positions (TX-2 has the final ones).

## Look Lab light: sections 9, 10 and 12 of LIGHTING.md (superseded 2026-12-03 by its section 13)

Moved here on 2026-12-23, unchanged. "Section" means a section of LIGHTING.md.

### 9. Checks of the last bake (`FTF-CHECK`)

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

### 10. Measured (after the tuning pass)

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

#### M3 rebalance (G19, G21, G23)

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

### 12. Re-tune with reflections (2026-12-02, DECISIONS LL13, G24-G27, G20)

**Superseded by section 13.** The per-frame targets of this section (fixed lamp-facing poses forced to 23-24 / 12.5) are replaced by the walk-mean rule (G28, L32): the report's numbers are means over walking seconds (fig 4 caption, §7, §10.12 item 4). The values below are kept as history.

(LL13 is the capture-tool row in the Look Lab block of DECISIONS.md.)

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
