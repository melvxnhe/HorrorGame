# HANDOVER

For whoever starts the next piece of work (audio, interaction, story, anything else). Written 2026-12-04, after the Look Lab phase was merged to `main`.

## Where things stand

- **Phase 1, the Look Lab, is finished**: the look (rendering, post-processing, lighting, camera feel, UI style) is built, measured against the report and merged to `main`. Milestones M0-M5 are approved in [PLAN.md](PLAN.md).
- **Nothing else exists yet**: no audio, no interaction, no story, no AI, no saving, no real menu. These were out of scope for phase 1 on purpose.
- **Open on the human's side** ([HUMAN_TODO.md](HUMAN_TODO.md)): the Windows player was built without errors but never run on a real PC (H5: Direct3D 11 picture, frame rate); visual sign-off by eye (H4).
- **Not published**: a beta release `v0.1.0-beta` was prepared but cloud sessions may not create GitHub releases or tags; the human publishes it from their own computer.

## Read in this order

1. [CLAUDE.md](CLAUDE.md): rules, key numbers, folder layout (loaded automatically in every session).
2. This file.
3. [README.md](README.md) and [LOOKLAB.md](LOOKLAB.md): how to open and drive the demo, every debug key, capture and build commands.
4. [Assets/FtfLook/README.md](Assets/FtfLook/README.md): how to reuse the look in a new scene.
5. [DECISIONS.md](DECISIONS.md): every deviation from the report with its reason. Read the rows of the area you touch before changing it.
6. Only when you touch lighting or the look: [LIGHTING.md](LIGHTING.md) section 13 (current state), [Captures/README.md](Captures/README.md), [LOOK_LOG.md](LOOK_LOG.md).

[PLAN.md](PLAN.md), [REVIEW_LOG.md](REVIEW_LOG.md) and LOOK_LOG are history of phase 1. They explain why things are as they are; they are not a to-do list.

## What exists

| Part | Where | Notes |
|---|---|---|
| Reusable look package | `Assets/FtfLook/` | Camera prefab, 8 presets + PPv2 profile, viewpoint rigs, head bob / FOV / fades, UI prefabs. Own assemblies (`FtfLook`, `FtfLook.Editor`, `FtfLook.UI`). Must not reference the demo. |
| Demo set | `Assets/LookLab/` | Scenes `LookLab_Evening`, `LookLab_Night`, `GreyBox`; viewer, debug overlay, set builder, bake, capture and build tools. |
| Checker and tools | `Tools/` | `look_check.py` (§10.12 checks), `walk_mean.py` (brightness on a walk), `Tools/unity/*.sh` (batch Editor, captures, builds, key tour), unit tests in `Tools/unity/tests/`. |
| Final screenshot set | `Captures/` | Index with what was checked: `Captures/README.md`. |
| The report | `docs/fears-to-fathom-visuals/` | Source of truth for everything visual. Do not edit. It covers visuals only (see "Audio" below). |

Scenes are generated: `SetBuilder` builds and `SetBake` bakes the rooms, then `LookLabAssembler` adds the runtime part (rigs, UI, debug overlay, colliders) under one root object `LookLabRuntime` and fills the build settings. The committed scenes are the assembled ones.

## Setting up a fresh cloud session

A new cloud container has the repository but may not have Unity. Check first, install only what is missing.

```
export PATH="$HOME/.local/bin:$PATH"
unity --version                      # Unity CLI; missing -> curl -fsSL https://unity.com/install.sh | bash
unity editors                        # needs 6000.3.29f1 with an install path
unity install 6000.3.29f1 -m windows-mono --yes --accept-eula --non-interactive --set-default    # about 9 GB
unity license status                 # needs "Unity Personal"
```

- **License**: signing in is a browser step only the human can do (`unity auth login` prints a link that lives 5 minutes; HUMAN_TODO H1). Without a license the Editor exits with code 198.
- **Git LFS**: textures, lightmaps and captures are LFS files. If a PNG is a small text pointer, run `git lfs pull`.
- **Python**: the tools need `numpy` and `Pillow`.
- `xvfb-run` must exist: the Editor runs in batch mode under a virtual display (`Tools/unity/run_method.sh` does this).
- The first Editor start imports the project (`Library/` is not in git); allow several minutes.
- No GPU in the container: rendering is software, slow, and frame rate cannot be judged. The Windows player cannot be run there at all.

## Check that nothing is broken

Run these before and after your own work. All must pass. They are checks only; the one thing they may rewrite is the difference images in `Captures/verify/`.

```
Tools/unity/run_method.sh FtfLook.EditorTools.FtfProjectSetup.ValidateBatch      # Built-in, Gamma, Forward (§10.2)
Tools/unity/run_method.sh LookLab.EditorTools.UiLookCheck.Run                    # 37/37
Tools/unity/run_method.sh LookLab.EditorTools.CameraFeelCheck.Run                # 76/76
Tools/unity/run_method.sh LookLab.EditorTools.LookVerify.Run                     # 49/49
for t in camera_feel looklab ui_timing; do bash Tools/unity/tests/$t/run.sh; done
python3 Tools/look_check.py Captures/evening/                                    # 32/32 on the committed frames
```

If you changed anything that can alter the picture (camera, post stack, lighting, materials, scene content in the three rooms), also re-capture and re-check as LOOKLAB.md describes, and run the walk (`Tools/unity/capture.sh evwalk`, `nwalk`, then `Tools/walk_mean.py`; targets 23.5 and 12.5, tolerance 0.5). In the built player: `Tools/unity/build.sh linux`, `Tools/unity/player_capture.sh`, `WALK=1 Tools/unity/player_capture.sh Captures/player-walk 1920x1080`, `Tools/unity/player_tour.sh`.

## Rules for the next phase

- **Still in force**: CLAUDE.md hard rules 1-9. In short: Unity 6000.3.29f1, Built-in pipeline, Gamma, Forward, never URP; no paid assets; every external asset in CREDITS.md with URL and license; nothing taken from Fears to Fathom; the report stays the source of truth for visuals; deviations get a row in DECISIONS.md; `Assets/FtfLook/` stays free of demo and game references.
- **No longer a limit**: the "out of scope" list of phase 1 (audio, interaction, story, AI, saving, menus, phone logic). Build what the human asks for in the new session, and only that.
- **Suggested, not decided**: put game code and content in a new folder such as `Assets/Game/` with its own assembly that references `FtfLook`, and leave `Assets/LookLab/` as the measurement demo. Record the choice in DECISIONS.md.
- **Git**: one branch per milestone or feature, small commits, merge to `main` only after its check passes. No pull request unless the human asks.

## Audio: what a new session will find

- The report says nothing usable about sound: it is a visual analysis. There is **no source of truth for audio in this repository**; the human has to give the brief (style, references, what to build).
- Unity's audio module is in `Packages/manifest.json` and audio is enabled in the project settings. There are no audio files, mixers or audio sources in the project.
- Each assembled scene has exactly **one AudioListener, on a fixed object `LookLabRuntime/AudioListener`**, not on a camera. It was put there so that switching viewpoint rigs never leaves zero or two listeners. For positional sound it must follow the active camera: `FtfRigSwitcher.RigChanged` (event with the old and the new rig) is the hook. The assembler creates the listener (`Assets/LookLab/Editor/LookLabAssembler.cs`) and checks "active AudioListener <= 1".
- Useful timings that already exist: rig switch 1 s fade out, 0.5 s black, 1 s fade in (`FtfRigSwitcher.Phase`); head bob 1.38 Hz vertical at 1.5 m/s; its phase lives in a private `FtfBobState` inside `FtfHeadBob` (`Assets/FtfLook/Runtime/Camera/`) and is not exposed, so footsteps in step with the bob need a small public accessor or event added there; evening/night switch on key N (`LookLabTimeOfDay`).
- Audio assets fall under the same rules: free licenses only, logged in CREDITS.md, nothing from the game.

## Traps that cost time in phase 1

- **One Editor per project folder.** A killed Editor leaves `Temp/UnityLockfile`; remove it before the next run.
- **Reflection probes in batch captures.** The Editor binds baked reflection probes late; a batch capture must call `EditorLightingBind.BindNow()` after opening the scene, or every reflection is black and brightness reads far too low (DECISIONS LL13). `LookCapture` does this.
- **After `SetBuilder` or a re-bake, run the assembler again** (`LookLab.EditorTools.LookLabAssembler.AssembleAllBatch`) and commit the scenes; otherwise rigs, UI and colliders are missing.
- **Brightness is a walk mean**, not a single view (DECISIONS L32, G28). Single views range from 12 to 56 in the evening; that is expected.
- **Capture from a clean, committed tree.** Sidecars record the commit and add `-dirty` otherwise; final sets must not be dirty.
- **`look_check` fails a frame whose trail check finds no usable edge** unless the sidecar skips it. Interior views skip (b); it is measured on the grey-box and on the `EdgePrint` pose.
- **Player captures are slow**: about 14 minutes for 33 frames at 1080p, about 50 minutes for the 92 walk frames.
- **`Tools/unity/compile_check.sh` is not reliable**: on 2026-12-03 it reported missing types on a tree the Editor compiled without errors. Not investigated. Trust the Editor's compile.
- **Containers restart.** Background jobs die, files survive. Commit and push at every sensible point.
- **Cloud sessions cannot create GitHub releases or push tags** (HTTP 403).

## Known residuals of the look

Declared in DECISIONS.md, accepted by the Lead; change them only on purpose:

| Item | Value | Row |
|---|---|---|
| Menu brightness with its canvas | 25.9, report "about 23" | LL21 |
| Evening frames with true blacks | 89 % (Editor), 87 % (player), target 90 % | G33 |
| Evening bake: reflection intensity 0, indirect intensity 0.5 (night 1 / 1) | differs between the two scenes | G32 |
| Fill lights | 9, report about 30 for a whole house | G31 |
| Lens flares on exterior lamps | not built | L34 |
| Windows / Direct3D 11 player | built, never run | HUMAN_TODO H5 |
