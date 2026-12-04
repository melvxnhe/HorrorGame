# CLAUDE.md

Instructions for every Claude agent working in this repo.

## Status: read this first

**Phase 1 (the "Look Lab") is finished and on `main` since 2026-12-03.** A new session starts with [HANDOVER.md](HANDOVER.md): what exists, how to set up a fresh container, how to check that nothing is broken, traps, open items. Then DECISIONS.md for the area you touch. PLAN.md, REVIEW_LOG.md and LOOK_LOG.md are the history of phase 1.

Later phases (audio, interaction, story, ...) build on top of the look. The hard rules below stay in force. The phase-1 "out of scope" list below no longer limits new work: build what the human asks for in the new session, and only that.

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
6. Git: Unity `.gitignore`, Git LFS for binaries, one branch per milestone (`mN-name`), small commits, merge only after the milestone check passes.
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
      FtfLookPreset.cs             preset asset type
      FtfLookExtras.cs             menu noise + death stack (visual only)
      Camera/                      head bob, FOV, viewpoint rig, zoom, screen fade
      UI/                          typewriter text, UI style helpers
      Shaders/
        FtfRecipeCommon.hlsl
        Look/FtfRecipeLook.shader  includes "../FtfRecipeCommon.hlsl" (rule 7)
        Look/FtfRecipeExtras.shader
    Editor/                        FtfLook.Editor.asmdef: project-settings validator, preset generator
    Presets/                       FtfLookPreset assets + PPv2 profile
    Prefabs/                       FtfLookCamera, FtfPostVolume, viewpoint rigs
    UI/                            fonts, sprites, UI prefabs
    README.md                      how to reuse
  LookLab/                         demo only
    Scenes/                        GreyBox, LookLab_Evening, LookLab_Night (the menu is a rig in the evening scene)
    Scripts/                       fly/walk camera, debug overlay
    Editor/                        scene builders, bake, capture CLI, build CLI
    Art/                           CC0 textures, models, skies (LFS)
Tools/                             look_check.py, reference renderer, helper scripts
Captures/                          final screenshot set + measurements (LFS)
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

## What not to add (§10.11)

Leave these out: vertex snapping, affine texture warping, point-filtered world textures, palette or ordered dithering, a low-resolution render target or screen pixelation, scanlines, vignette, LUT or colour grading, depth of field, motion blur, lens/barrel distortion, full-screen symmetric chromatic aberration, a camcorder HUD (REC dot, timecode, battery), constant tape noise or tracking bars in gameplay. Also no fog and no flashlight (§10.3 step 13). The "low resolution" impression comes only from the 240-row grain plus the horizontal smear.

## Acceptance checks (§10.12)

1. On a dark flat area, the row-difference spectrum peaks at 240 cycles per screen height.
2. Bright vertical edges trail colour to the right only, visibly about 20-40 px at 1080p, faint ghost edge about 11-15 px out; horizontal structures stay sharp vertically.
3. Overlay text has no colour trail; menu text has one.
4. Mean luma matches the targets above, with true blacks.
5. No periodic scanline pattern, no radial darkening.

Run: `python3 Tools/look_check.py <png or folder>`; brightness on the walk sets: `python3 Tools/walk_mean.py <folder> --target 23.5 --tol 0.5`. After every change to the look or lighting: capture, run the check, append a row to `LOOK_LOG.md`.

## Who does what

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
| CREDITS.md | every external asset: name, URL, license |
| LIGHTING.md | lighting setup and bake settings per scene (current state: section 13) |
| HANDOVER.md | start point for a new session: state, setup, checks, traps, open items |
| REVIEW_LOG.md | reviewer issues and the written answer to each (M5) |
