# PLAN: Look Lab (visual foundation, "Fears to Fathom"-style look)

Lead: FABLE. Source of truth: `docs/fears-to-fathom-visuals/README.md` ("the report"; `§` = its sections).
Scope: the look only (rendering, post, lighting, camera feel, UI style) in a small demo set.
Out of scope: story, quests, interaction, NPC/AI, dialogue logic, scare logic, saving, functional menus, audio, phone logic.

Status legend: `[ ]` open, `[~]` in progress, `[x]` done, `[!]` blocked (see HUMAN_TODO.md).

## Fixed decisions (details and reasons in DECISIONS.md)

| Topic | Decision |
|---|---|
| Engine | Unity **6000.3.29f1** (Unity 6.3 LTS, newest LTS on 2026-12-02). Built-in pipeline and `com.unity.postprocessing` **3.5.4** both supported. Fallback 2022.3 LTS not needed. |
| Pipeline | Built-in, Gamma, Forward (§10.2). Never URP. |
| Route | B (§10.1): PPv2 + our `FtfRecipeLook`. No paid assets. |
| Project location | Unity project at the repo root (`Assets/`, `Packages/`, `ProjectSettings/`). |
| Reusable part | `Assets/FtfLook/` (own asmdef, no reference to the demo). |
| Demo part | `Assets/LookLab/` (scenes, fly camera, debug overlay, capture and build scripts). |
| Verification | `Tools/look_check.py` on PNG captures; results in `LOOK_LOG.md`. |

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
    Scenes/                        GreyBox, LookLab_Evening, LookLab_Night, LookLab_Menu
    Scripts/                       fly/walk camera, debug overlay
    Editor/                        scene builders, bake, capture CLI, build CLI
    Art/                           CC0 textures, models, skies (LFS)
Tools/                             look_check.py, reference renderer, helper scripts
Captures/                          final screenshot set + measurements (LFS)
docs/                              the report (unchanged)
```

## Milestones

Each milestone: own branch `mN-name`, small commits, captures + `look_check.py` + Lead approval, then merge to `main`.

### M0 Setup (branch `m0-setup`)
| Task | Owner | Status |
|---|---|---|
| Read report and repo, write PLAN.md | FABLE | [x] |
| Decide Unity version, folder layout, package structure | FABLE | [x] |
| Install Unity CLI + Editor 6000.3.29f1 + Windows Mono build support | HAIKU | [~] |
| Unity sign-in and license | HUMAN | [!] |
| CLAUDE.md, DECISIONS.md, HUMAN_TODO.md, LOOK_LOG.md, CREDITS.md | SONNET | [ ] |
| Unity `.gitignore`, Git LFS attributes | SONNET | [ ] |
| Create project, apply §10.2 settings by editor script, install PPv2 3.5.4 | SONNET | [ ] |

Acceptance: project opens without console errors; Gamma + Forward + Built-in verified by script; PPv2 resolves; quality settings match §10.2 step 6; fog off.

### M1 Look gate (branch `m1-look-gate`)
| Task | Owner | Status |
|---|---|---|
| Integrate FtfRecipeLook, make it compile, maths identical | OPUS | [ ] |
| PPv2 layer/volume per §10.5 (AO 0.47, Bloom 3.26/1.0/0.5, nothing else) | SONNET | [ ] |
| Presets per §4.2/§10.5 (8 states) as assets | OPUS | [ ] |
| Menu noise layers + death effect stack (visual only, debug key) | OPUS | [ ] |
| Look camera prefab + preset assets | SONNET | [ ] |
| `Tools/look_check.py` | OPUS | [ ] |
| Capture script: every state x evening/night at 1080p and 1440p | SONNET | [ ] |
| Grey-box test room | SONNET | [ ] |
| Run captures + look_check, log to LOOK_LOG.md | HAIKU | [ ] |
| Fix until all §10.12 checks pass | OPUS | [ ] |

Acceptance (GATE, nothing in M2 or M4 starts before): in the grey-box room, look_check passes
(a) grain peak at 240 rows per screen height, (b) right-only colour bleed on vertical edges with horizontal structures sharp,
(e) no scanline pattern and no radial vignette, at 1080p and 1440p; all 8 presets render and differ as §4.2 says.
Checks (c) UI crisp vs smeared and (d) scene luma targets are verified with a test overlay in M1 and fully in M2/M4.

### M2 Demo set and lighting (branch `m2-set-lighting`)
| Task | Owner | Status |
|---|---|---|
| Source CC0 textures/models/skies, log in CREDITS.md | HAIKU | [ ] |
| Import settings (bilinear, mips, default compression, lightmap UVs) | SONNET | [ ] |
| Build the set: living room (sofa, desk), bedroom, hallway, window view | SONNET | [ ] |
| Lighting per §10.3, bake | SONNET | [ ] |
| Tune to luma targets, compare with figures 1, 4, 11, 23 | OPUS | [ ] |
| LIGHTING.md | SONNET | [ ] |

Acceptance: evening walking/sofa captures mean luma 23-24/255 after x1.3 with true blacks; lightmaps 512, ~10 texels/unit, Directional, Shadowmask; ambient (0.158, 0.162, 0.165); at most 4 Mixed lamps overlapping.

### M3 Night and camera feel (branch `m3-night-camera`)
| Task | Owner | Status |
|---|---|---|
| Night scene per §10.3 step 11, re-bake, gain x2.0 | SONNET | [ ] |
| Fly/walk viewing camera | SONNET | [ ] |
| Camera feel per §8.1/§10.4 (FOV, bob, roll, no idle sway) | SONNET | [ ] |
| Fixed rigs (sofa, desk, bed) with presets, look cone, zoom, fades 1/0.5/1 s | SONNET | [ ] |

Acceptance: night walking mean luma about 12.5/255; no shadowmask written at night; bob 3.6 cm at 1.38 Hz, sway 5 cm (night 3 cm) + 0.25° roll at 0.69 Hz measured from logged camera transforms; rig switch timing 1 / 0.5 / 1 s.

### M4 UI look (branch `m4-ui-look`)
| Task | Owner | Status |
|---|---|---|
| Verify font licenses, log in CREDITS.md | HAIKU | [ ] |
| Overlay canvas demo: crosshair, prompt, subtitle, notification | SONNET | [ ] |
| Menu demo on Screen Space - Camera canvas with Menu preset | SONNET | [ ] |
| Subtitle style, title card typed at 0.05 s/char | SONNET | [ ] |
| Texting-window mock (own design) | SONNET | [ ] |
| UI prefabs | SONNET | [ ] |

Acceptance: look_check (c): overlay text has no colour trail, menu text has one; menu mean luma about 23/255; canvas scalers per §10.6.

### M5 Look Lab and review (branch `m5-looklab-review`)
| Task | Owner | Status |
|---|---|---|
| Debug overlay (F1) with all toggles | SONNET | [ ] |
| Windows build via CLI, fix errors, frame-rate check | HAIKU / SONNET | [ ] |
| Reviewer A (look fidelity), fresh context | OPUS | [ ] |
| Reviewer B (quality, reuse, rules), fresh context | OPUS | [ ] |
| Fix or rebut every issue in writing (REVIEW_LOG.md) | FABLE | [ ] |
| README, final screenshot set with measurements, sign-off | FABLE | [ ] |

Acceptance: both reviews answered issue by issue; final captures (every state x evening/night, 1080p + 1440p) pass look_check; Windows build produced without errors.

## Risks the Lead is tracking

1. **No Unity license in the cloud container** until the human signs in. Everything that needs the Editor waits; code is compile-checked against the Editor's managed DLLs meanwhile.
2. **No GPU here.** Editor runs on software rendering (Xvfb + llvmpipe or lavapipe). Stills are fine; frame rate cannot be judged here. The Windows build cannot be run here (Direct3D 11 path unverified by us): human check.
3. **Push access to the repo is not granted yet.** Commits are local until it is.
4. **The report's Unity code was never compiled.** Expect API/shader fixes; the maths must stay identical (§10.9 lists what was validated).
5. **Lightmapper differs from the 2018 original.** Baked brightness will differ (§10.3 step 8); tune by measured luma, not by copying intensities blindly, and log every deviation.
