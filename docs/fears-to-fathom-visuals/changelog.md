# Changelog: what the review changed

Final sign-off by the lead, 2026-12-01. Reviewed draft: `report/draft_v1_reviewed.md`. Final report: `report/final.md`
(reading page: `report/page/index.html`). Full issue-by-issue log: section 13 of the final report.

## Reviews
- Reviewer A (evidence and accuracy): 37 issues (2 critical, 15 major, 20 minor); 77 primary-level checks, 64 supported.
- Reviewer A helper (existence): 72 file references, 73 section pointers, 3 frame ids, 7 links checked; 3 items to fix.
- Reviewer B (technical soundness and recreation): 34 issues (1 critical, 16 major, 17 minor).
- All 74 items were addressed. Two were accepted only in part (A34, B34); none was rejected.

## Claims narrowed
- "Menus are drawn inside the filter" now covers Episodes 1-4 only (no menu frames exist for 5 and 6).
- "Grain pattern new every frame" is measured for Episodes 1, 2, 3 and 6; likely for 4 and 5.
- Row jitter is "sub-pixel"; an amplitude is given for Episode 1 only.
- "Textures out-resolve the screen" now applies to interior props (1.3-1.9 texels per pixel at 1 m); scene median 0.6.
- Characters' photo-projected faces, smoother Episode 5 characters and detailed Episode 6 heads are LIKELY, not CONFIRMED.
- A flashlight is seen in Episodes 3-5 (not "from Episode 3 on").

## Numbers and facts corrected
- Bleed size stated one way throughout (kernel reach 43 px, not 42; emulated, measured and cross-episode figures named).
- Head bob: vertical bounce at 1.38 Hz, sway and roll at 0.69 Hz.
- Pipeline order: MSAA resolve before the bloom step.
- Shadows at the reference quality level: Mixed lamps cast realtime shadows (Distance Shadowmask); the baked
  shadowmask matters only beyond 150 m or at the three lowest quality levels.
- Bloom threshold behaviour: soft knee starts at 0.5.
- Ambient occlusion "thickness 1.57" is stored but ignored in the mode used.
- Reflection probes: three baked interior probes without box projection, one box-projected exterior probe
  (not custom; realtime likely). Settled by a new file check.
- Canvas Scaler values per canvas, title-card strings per scene, menu button order: re-read from the files.
- Grain texture size given with its basis (240 rows x 240*aspect columns; 426 x 240 at 16:9).
- Mean-luma statement given with its basis (per-episode median 23-40; night scenes about 8-13).
- Stretch bands: displacement 1-5 rows; emulated rate kept separate from the observed presence.
- Standard-shader and rendering-mode counts given with their populations.

## Added
- Camera state "bed, awake" (extras switched off by script).
- Seven conflict rows: grain columns 426 vs 426.67 at 4K, grain-tint strength, blocky textures in the Episode 4
  minigame, Episode 1 version labels, reflection-probe mode, and the split of two player claims by episode.
- Caveats for scene-specific framing devices in later episodes (viewfinder, binoculars, red edge tint).
- Recreation guide: Post Processing v2 setup steps, static flags and lightmap UVs, directional light mode,
  premultiplied ambient colour, Mixed-light overlap limit, quality-level values, in-filter canvas setup,
  URP differences, per-scene check targets, and an exact statement of what the validation covers.

## Code (Appendix A)
- Printed in full (the reviewed draft only pointed to the files).
- Built-in script: serialized shader reference, presets for every Episode 1 camera state plus Custom,
  no C# 7 local function, clamp addressing pinned.
- Shaders: `#pragma target 3.5` on every pass; optional gamma exponent in the gain pass.
- URP feature: shader must be assigned, material no longer leaks, runs once per camera stack.
- Still not compiled in Unity.

## Figures
- Figures 2, 7, 14, 27 and 28 regenerated (withdrawn "~1 px" figure, phone and font labels, minigame texture
  note, corrected pipeline order and labels, added bed state).

## Removed as out of scope
- Licence advice, "co-op" as a feature label, "donationware", "the game does not pause".

## New evidence gathered during cross-check and review
- `evidence/frames/followup_crosscheck.md` (Episode 6 grain-grid re-measurement, tear detector, stretch bands
  in footage, head-bob frequency, corner chromatic aberration, grain tint)
- `evidence/code/followup_dither.md` (dither amplitude read from bytecode)
- `evidence/files/followup_phone_ui.md`, `followup_occlusion.md`, `followup_reflection_probes.md`

## Not changed
- No finding about what produces the look was overturned by either review.

## Open after sign-off
- No capture from a running game; no files for Episodes 2-6; recreation code uncompiled.
- Could not be read: SteamDB, PCGamingWiki, GitHub, Reddit, Fandom, Sportskeeda, Destructoid, YouTube.
