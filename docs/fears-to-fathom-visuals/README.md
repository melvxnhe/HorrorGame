# How Fears to Fathom gets its look: a technical breakdown of the visuals

> **About this copy.** This folder holds the report, its 30 figures (`figures/`), the recreation code (`recreation_code/`), a styled HTML version (`index.html`) and the review changelog (`changelog.md`). The evidence folder the report points to (`evidence/…`, `tools/…`, `report/review_*.md`: extracted game data, decompiled code, frame captures, analysis scripts) is not part of this repository.

Research report on the graphics of the indie horror series *Fears to Fathom* (Rayll / Rayll Studios). Visuals only. Research date 2026-12-01.

## What this report rests on

- **Episode 1 "Home Alone" is the only episode with file-level ground truth.** The official free itch.io build (v1.1.2, July 2021) was unpacked, its assets catalogued, its code decompiled and its shaders disassembled. Statements about how something is *built* are confirmed for that build only.
- **Episodes 2–6 were studied from pixels and public sources.** They are paid titles and their files were not obtained. 608 public frames from all six episodes (store screenshots, trailers, community screenshots, gameplay recordings) were measured with the same scripts. For these episodes, what the image *looks like* can be confirmed; how it is *made* is at most likely.
- **No frame was captured from a running game.** The game could not be run in the research environment (Linux container without GPU; installing wine was blocked), so there is no RenderDoc capture, no draw-call count and no settings-on/off comparison. The rendering pipeline in section 3 is reconstructed from files and code and then checked against public frames.
- **The developer has said almost nothing technical in public.** Store text, patch notes and an itch "Made with Unity" field are the only first-party statements found; interviews that might say more could not be opened.

**Labels.** Every claim carries one of: **[C]** CONFIRMED (seen in the files, the code or the frames, or stated by the developer), **[L]** LIKELY (strong indirect evidence), **[S]** SPECULATION. "[C px]" means confirmed in pixels only: the appearance is measured, the mechanism behind it is not. Evidence pointers use the keys in section 12.5 (A = asset findings, K = code findings, F1 = Episode 1 frame analysis, FX = cross-episode frame analysis, FU = follow-up measurements, R = recipe, P = public sources, X = cross-check).

**Episodes** (Steam release dates): 1 Home Alone (2021-07-02), 2 Norwood Hitchhike (2022-01-06), 3 Carson House (2023-01-09), 4 Ironbark Lookout (2023-10-20), 5 Woodbury Getaway (2024-09-12), 6 Scratch Creek (2026-06-10). The number 6 is inferred from release order. (P§1)

**Contents**

- [1. Executive summary](#1-executive-summary)
- [2. Tech stack overview](#2-tech-stack-overview)
- [3. Rendering pipeline, scene to final frame (Episode 1)](#3-rendering-pipeline-scene-to-final-frame-episode-1)
- [4. Post-processing stack](#4-post-processing-stack)
- [5. Shader catalog (Episode 1)](#5-shader-catalog-episode-1)
- [6. Asset stats (Episode 1)](#6-asset-stats-episode-1)
- [7. Lighting breakdown (Episode 1)](#7-lighting-breakdown-episode-1)
- [8. Camera and UI/HUD breakdown (Episode 1)](#8-camera-and-uihud-breakdown-episode-1)
- [9. Per-episode comparison](#9-per-episode-comparison)
- [10. Recreation guide](#10-recreation-guide)
- [11. Annotated screenshots and frame-capture images](#11-annotated-screenshots-and-frame-capture-images)
- [12. Sources, files and tools](#12-sources-files-and-tools)
- [Conflicts between sources and the call made on each](#conflicts-between-sources-and-the-call-made-on-each)
- [13. Review log](#13-review-log)
- [Appendix A. Recreation code](#appendix-a-recreation-code)

---

## 1. Executive summary

The series is widely described as "low-poly PS1-style". The Episode 1 files do not support that description: the world is ordinary PBR content with high-resolution bilinear textures, and none of the classic PS1 techniques is present. What makes the picture recognisable is a short image-effect chain bought from the asset store, applied at full resolution over a very dark, coarsely baked scene.

### The signature (measured in the frames of all six episodes unless noted)

1. **One-sided colour bleed to the right.** Colour trails to the right of every vertical edge and light, with a faint luma ghost edge; nothing to the left, nothing vertically. In Episode 1 the filter reaches 43 px and the trail is visible over roughly 20–40 px at 1080p; a threshold metric gives 12–34 px across the six episodes' frames (mixed resolutions). This is the most recognisable ingredient and the only one that survives heavy video compression. [C px] all six; mechanism [C] Ep 1, [L] Ep 2–6. (FX§3.1; K§D)
2. **Faint, coarse, brighten-only grain on a 240-row screen grid.** Cells are 1/240 of the screen height (4.5 px at 1080p, 9 px at 4K). Grid [C px] all six; a new pattern every frame is measured in Episodes 1, 2, 3 and 6 and [L] for 4 and 5. (FX§3.2; FU§1)
3. **The image is full resolution.** No screen-level pixelation and no low-resolution render target in any episode, including 4K and 32:9 shots. The "low-res" impression is the grain grid plus the horizontal smear. [C] Ep 1; [C px] all six. (K§D.6; FX§3.8)
4. **Sub-pixel shimmer of alternate rows** (±0.5 px in the Episode 1 code; 0.04–0.26 px measured in Episode 1 stills) and thin moving "stretch" bands. Subtle; visible mainly in uncompressed stills and in motion. Jitter [C] Ep 1, present [C px] Ep 2–5, [L] Ep 6; stretch bands [C] and seen in footage for Ep 1 only. (FX§3.3; FU§3)
5. **Very dark exposure with true blacks.** The per-episode median of world-frame mean luma is 23–40 of 255; individual night scenes go down to about 8–13. Blacks are not lifted. [C px] (FX§3.7; F1§B.1 #9c)
6. **Crisp UI over a degraded picture.** Narration subtitles, prompts and the phone are drawn after the filter [C px] all six. Menus are drawn inside it in Episodes 1–4 [C px] (no menu frames exist for 5 and 6), and so is the NPC dialogue text from Episode 2 on [C px]. Canvas setup [C] Ep 1. (FX§3.11; A§I)
7. **None of the usual "VHS filter" clichés:** no scanlines, no lens distortion, no depth of field; no vignette, motion blur or colour-grade signature detected; no camcorder HUD (REC dot, timecode) in normal play. Later episodes add scene-specific framing devices instead (a camera viewfinder and binoculars mask in Episode 4, a red edge tint in Episode 2). [C] Ep 1; [C px] or not detected Ep 2–6. (K§L; FX§3)

### How Episode 1 builds it (file-confirmed)

8. **Unity 2018.4.14f1, Built-in render pipeline, Forward, Gamma colour space, Mono, Direct3D 11.** [C] (A§A)
9. **The chain:** ambient occlusion and bloom (Post Processing v2) → "VHS Pro" image effect (grain, row jitter, stretch, bleed) → on some cameras Camera Filter Pack extras → a plain brightness multiply → overlay UI. Order of the scripted effects [C]; PPv2-first is engine behaviour [L]. (K§C)
10. **The bleed is a 22-tap, one-sided horizontal filter** in a YIQ-like colour space, taps 2 px apart (reach 43 px), defined in screen pixels, so it is relatively weaker at higher resolutions. [C] (K§D.3)
11. **The grain is generated at 240 rows × 240·aspect columns (426 × 240 at 16:9)** and point-sampled; the picture itself is never downsampled (the effect's "screen lines" setting is 0 = native). [C] (K§D.6)
12. **The only colour "grade" is a brightness multiply:** ×1.3 in the evening scene, ×2.0 in the night scene, ×1.36 in the menu. No LUT, no colour grading. [C] (K§F)
13. **Bloom 3.26 (threshold 1.0, soft knee 0.5) and ambient occlusion 0.47** are the only Post Processing v2 effects, plus its ±1/255 anti-banding dither. [C] (K§E; `evidence/code/followup_dither.md`)
14. **The first 8-bit clamp happens inside the VHS effect**, before the brightness multiply, so the gain amplifies grain and clips highlights. 8-bit format [L]; no banding found in frames. (K§D.6; F1§B.1 #9b)
15. **Extra effects belong to camera rigs and are switched by a few scripted events; none is animated over time.** Corner chromatic aberration sits on seated and bed cameras only. A "drowsy" grid blur plus warp runs on the bed camera at game start and is switched off if the player returns to bed awake. A heavy glitch stack with a 382 × 576 downsample is switched on only at the death/jumpscare. [C] (K§C, §F)
16. **Tape noise and line noise exist only in the main menu.** [C] (K§D.4)
17. **Nothing is adjustable in game.** Episode 1 has no settings menu; resolution and quality come from Unity's launcher dialog. [C] (K§L)

### What the "retro" impression is not

18. **No vertex snapping, no affine texture warping, no stylistic dithering, no palette reduction, no point-filtered world textures, no fog, no unlit or vertex-lit world shading** in Episode 1. [C]; affine [L] for one unchecked workaround. (K§L)
19. **Textures are modern:** 481 world textures, mostly 1024² and 2048², all bilinear with mipmaps, with normal/metallic/occlusion maps on Unity's Standard shader [C]. At 1080p, interior props carry about 1.3–1.9 texels per screen pixel at 1 m, the scene median about 0.6 [L]. (A§D)
20. **Polygon budgets are uneven, not low:** median prop 265 triangles, but a 93,680-triangle phone and a 175,000-triangle police car; no LODs. [C] (A§E)
21. **The genuinely low-poly element is the characters:** 542 and 1,436 triangles, flat Lambert shading [C]; their faces look photo-projected [L]. (A§E.9)
22. **The assets look like a kit-bash of store and free packs** (modular house, grocery props, car, skybox pack, Mixamo animations). [L], from naming patterns only.

### Lighting and darkness (Episode 1)

23. **Baked lighting at very low resolution:** 512² lightmap pages at about 9.4 texels per metre, roughly 80–180 times coarser than the textures. Baked shadows are soft blotches. [C] (A§G.2)
24. **Dark by construction:** flat grey ambient (0.096 × 1.65), thirty weak baked area lights (0.2), twenty warm point lamps, one tinted realtime directional light at 0.48. [C] (A§G.1)
25. **Night is a second scene:** the same level re-baked with the lamps switched off, shown with a ×2.0 instead of ×1.3 gain. Data [C]; re-bake reading [L]. (A§G.3)
26. **No flashlight and no fog in Episode 1.** [C] A flashlight is seen in Episodes 3–5 [C px]; haze in Episodes 2, 5 and 6 [L]. (FX§4.2)

### Camera and UI (Episode 1)

27. **Field of view 60° walking (65° sprinting), 55.4° seated.** Head bob from a stock controller: 3.6 cm vertical bounce at 1.38 Hz, 5 cm sway at 0.69 Hz. **No handheld-camera simulation:** the "camcorder" instability is purely image-space. [C] (K§H)
28. **Yellow (#F4E352) serif subtitles without outline or box; VCR OSD Mono title cards typed onto black; Inter for everything else; a macOS-Messages-style phone.** [C] (A§I)

### Across the series

29. **The filter signature is constant from 2021 to 2026; everything around it grows:** larger outdoor environments and driving (Ep 2), an in-game graphics menu (Ep 2), a flashlight and diegetic retro screens (Ep 3–4), gamma calibration and native ultrawide (Ep 4), smoother characters (Ep 5, [L]), daylight, dense foliage, more detailed heads ([L]) and a redesigned UI (Ep 6). [C px] unless marked. (FX§4)
30. **Unity is confirmed for Episodes 2–5 and likely for Episode 6; engine version, pipeline and post-processing implementation of Episodes 2–6 are unknown.** (P§3)
31. **The developer's own description changed:** store pages say "photo-realistic graphics" for Episodes 1–5 and drop the phrase for Episode 6; "VHS film aesthetic" stays. [C] store text. (P§2)
32. **The effect cannot be switched off:** no toggle in Episode 1 [C]; players report none in Episodes 4 and 6 [L]. (P§3)

### Biggest limits

33. File and code evidence covers one build of one episode.
34. No capture from a running game exists.
35. Episode 5 footage is weak; chromatic aberration, vignette, bloom strength and ambient occlusion could not be quantified in frames.
36. The recreation code is an uncompiled transcription of a Python reference; that reference was checked numerically against the emulated original shaders.

---

## 2. Tech stack overview

Ground truth exists for **Episode 1 only** (official free itch.io build v1.1.2, files dated 2021-07-11). A player posted the engine log of the Steam build in a Steam discussion in July 2021 (copy in `evidence/public/raw/logs/`); it matches the itch files down to the build hash.

| Item | Episode 1 | Label | Evidence |
|---|---|---|---|
| Engine | Unity **2018.4.14f1** (build hash `05119b33d0b7`), Windows x64. The menu shows "v1.1.2"; the build's internal bundle version is "1.0" | [C] | A§A; P§3 (C051) |
| Scripting backend | **Mono** (managed `Assembly-CSharp.dll`; no `GameAssembly.dll`) | [C] itch build; [L] Steam build | A§A; K§A.1 |
| Render pipeline | **Built-in** (no SRP asset, no URP/HDRP assemblies) | [C] | A§A |
| Rendering path | **Forward** in all three graphics tiers; every camera uses the player setting | [C] | A§A |
| Colour space | **Gamma** | [C] | A§A |
| Graphics API | Direct3D 11 only (all game shaders compiled for one platform; the player log says Direct3D 11.0) | [C] data; platform-id mapping [L] | A§A; P§3 (C052) |
| Camera | HDR on, MSAA allowed (2× only at quality "Beautiful"/"Fantastic"), no post-process AA, no dynamic resolution, no render scale | [C] | A§A–B; K§C |
| Resolution / quality selection | Unity's launcher dialog (six stock levels "Fastest"…"Fantastic"; serialized default "Fantastic"). **No in-game graphics code at all**: no `Screen.SetResolution`, no `QualitySettings` call, no v-sync, brightness, FOV or VHS toggle | [C] | A§B; K§L |
| Code size | 753 types in two assemblies; only **81** are game-specific. Camera Filter Pack 301, Easy Save 231, TextMesh Pro/SoftMask 74, controller kits 65, VHS Pro 1 | [C] counts; "game-specific" grouping is name-based [L] | K§A.2–A.3 |

**Packages and plugins that shape the picture (Episode 1)**

| Package | What it does here | Attribution | Evidence |
|---|---|---|---|
| **VHS Pro** (`postVHSPro` + six `Hidden/postVHSPro_*` shaders) | the base look on all 10 cameras: bleed, grain, row jitter, stretch tears | class and menu name "VHS Pro" [C]; that it is the Asset Store product of that name [L]; never named by the developer | K§A.4, §D |
| **Camera Filter Pack** (298 classes, 294 shaders shipped; 11 classes placed in scenes) | final brightness gain, corner chromatic aberration, "drowsy" blur and warp, the death/jumpscare stack | pack name [C]; vendor [L] | K§A.4, §F |
| **Unity Post Processing Stack v2** | ambient occlusion + bloom + anti-banding dither only | [C]; package version not recoverable | K§E |
| **First Person All-in-One** (`FirstPersonAIO`) | walking controller: head bob, sprint FOV kick, crouch | name [C]; author [L] | K§H |
| Amplify Shader Editor output (4 shaders) | bottle glass, labels, recolourable grocery props | [C] | K§B, §G |
| TextMesh Pro, Lean GUI/Transition, Soft Mask | subtitles and title cards, UI tweens, rounded notification panel | [C] present | K§A.4 |

**Episodes 2–6.** No files were available (paid titles; not obtained). What public sources establish: Unity for Episodes 2–5 (the developer's own "Made with Unity" field on the itch pages, read 2026-12-01; claims C044–C047) **[C]**; Unity for Episode 6 **[L]** (a player's first-hand test that `-force-d3d11` and `-vulkan` both work; a Steam guide showing Unity Netcode class names). Unity version, render pipeline, scripting backend and graphics API of Episodes 2–6 are **unknown**. Episode 6's store page lists DirectX 12 as a requirement, which is not proof of a D3D12 renderer **[S]**. (P§3, §6)

---

## 3. Rendering pipeline, scene to final frame (Episode 1)

No RenderDoc capture exists: the game could not be run in the research environment (no Windows/GPU; installing wine was blocked). The sequence below is reconstructed from the scene files, the decompiled C#, the disassembled shaders and Unity 2018.4's Built-in behaviour, and then checked against real Steam-build frames (section 4.3). Steps marked [C] are read from files or code; [L] is engine behaviour that the files imply but do not record.

Reference camera: the **first-person walking camera of "Scene 1"** at the default quality level "Fantastic".

| # | Step | What happens | Resolution | Label |
|---|---|---|---|---|
| 1 | Culling | ~1,520 active renderers, ~1,400 of them static-batched into 8 combined meshes. No LOD groups. **No baked occlusion-culling data** exists in the build (0 occlusion objects in all files), so culling is frustum-only | – | counts and absence [C]; frustum-only [L] |
| 2 | Shadow maps | Directional light (soft, 4 cascades, 150 m). The 20 warm Mixed point lamps run in **Distance Shadowmask** mode at this quality level, so those treated as per-pixel lights (at most 4 per object) cast realtime cube shadows inside the 150 m shadow distance, which covers the whole house. A few event lights (desk spot, fridge) | shadow-map sizes are engine heuristics | light list and settings [C]; which lamps get shadow maps in a given frame, and map sizes [L] |
| 3 | Depth pre-passes | Camera depth texture for screen-space directional shadows; **depth-normals pass** because the AO effect requests it | full | AO request [C]; depth pass [L] |
| 4 | Forward opaque | Unity **Standard** PBR per object: **directional lightmaps** (18 × 512² pages), the realtime directional light, the Mixed lamps as realtime direct light (additive passes for up to 4 pixel lights per object, the rest as vertex/SH light); dynamic objects and the characters use **light probes** (251); baked **reflection probes** (128²). The baked shadowmask (Scene 1 only) is used beyond the shadow distance, or at the three lowest quality levels, which use plain Shadowmask mode | full (2× MSAA at the top two quality levels) | shader variants, assets and quality settings [C]; per-object light assignment and shadowmask use [L] |
| 5 | Skybox | "Deep Dusk" (Scene 1) / "Cold Night" (Scene 1 Dark) / a night cubemap (menu); visible through windows | full | [C] asset |
| 6 | **Ambient occlusion** (PPv2, command buffer) | Scalable Ambient Obscurance, 10 samples, computed at **half resolution**, multiplied onto the image after opaques and **before** transparents | ½ × ½ | [C] code |
| 7 | Transparents | Fade/Transparent Standard materials, GrabPass bottle glass, labels | full | [C] materials |
| 8 | Lens flares | Walking cameras only (~45 exterior lamp flares). Where the engine draws them relative to the image effects is not established | – | component [C]; order [S] |
| 9 | MSAA resolve | The 2× target is resolved before PPv2 reads the camera image (at the latest here; possibly already before step 6) | – | [L] |
| 10 | **Bloom + final pass** (PPv2, command buffer) | NaN-kill copy → bloom prefilter (threshold 1.0, soft knee 0.5) into a half-res HDR buffer, 6 down/up levels at 1080p → "Uber" pass with keywords `BLOOM` + `FINALPASS` (bloom gain 0.254) and a rotating **blue-noise dither** (triangular, ±1/255, added last) | bloom ½ and smaller; composite full, float | [C] code and bytecode |
| 11 | **VHS Pro, grain texture** | A point-filtered texture of 240 rows × 240·aspect columns (**426 × 240** at 16:9) is refilled with hash noise every frame | 426 × 240 at 16:9 | [C] |
| 12 | **VHS Pro, pass 1** | Row snap to the image's own line count: no change of resolution, but a half-row shift and, if the camera image is sampled bilinearly, a two-row average that softens the picture slightly in the vertical. Thin "stretch" bands of displaced rows. ±0.5 px shift of alternate rows. Grain added. Written into a full-size **point-filtered** target created without a format argument, i.e. most likely 8-bit: **the first clamp to [0,1] and 8-bit quantisation of the HDR image** | full | code, size and point filter [C]; bilinear source and 8-bit format [L] |
| 13 | **VHS Pro, pass 2** | One-sided 22-tap **horizontal colour bleed** (taps 2 px apart, all on one side, reach 43 px) | full | [C] |
| 14 | Camera Filter Pack extras | Only on some cameras: corner chromatic aberration (seated, bed), "BlurHole" + "Dream" (bed) | full | [C] |
| 15 | **Brightness gain** | `out = colour × 1.3` (Scene 1), `× 2.0` (Scene 1 Dark), `× 1.36` (menu); saturation and contrast left at 1 | full | [C] |
| 16 | Back buffer | 8-bit; second clamp (anything above 1/1.3 or 1/2.0 of the VHS output clips to white) | full | [L] |
| 17 | **Overlay UI** | Crosshair, prompts, subtitles, notification, phone: Screen Space – Overlay canvases drawn after the whole chain, so they are **not** VHS-processed | full | canvas modes [C]; draw order [L]; crisp result [C] in frames |

![Figure 27: Ep1 frame pipeline with resolution and confidence per stage](figures/fig_27_ep1_frame_pipeline_diagram.jpg)

***Figure 27.** Ep1 frame pipeline with resolution and confidence per stage. 18 boxes in the corrected order: transparents -> MSAA resolve (LIKELY) -> bloom -> Uber + dither (CONFIRMED from bytecode) -> VHS grain -> pass 1 -> pass 2 (22 one-sided taps, reach 43 px) -> CFP -> x1.3/x2.0 -> overlay UI. Draw-call count is SPECULATION. Drawn diagram; no frame quality tier.*

**Why PPv2 comes before VHS regardless of component order.** PPv2's `PostProcessLayer` has no `OnRenderImage`; it injects command buffers at `BeforeImageEffectsOpaque` (AO) and `BeforeImageEffects` (bloom, final pass). Unity runs those before any `OnRenderImage` script. VHS Pro and all Camera Filter Pack effects are `OnRenderImage` scripts and run in component order afterwards. [L] (engine behaviour; the absence of `OnRenderImage` in the PPv2 DLL is [C]). (K§C, §E.2)

**Is anything below output resolution?** AO (half-res), the bloom pyramid, the grain texture, shadow maps, and texture-space data (512² lightmaps, 128² reflection probes, the 853 × 480 video texture on the in-game TV). **The 3D picture itself is rendered and post-processed at the output resolution.** [C] from files and code, and [C] in frames: the grain grid measures exactly 240 rows per screen height at seven different screen heights, and horizontal detail reaches Nyquist. The single exception is the death/jumpscare stack, where one Camera Filter Pack effect renders through a 382 × 576 temporary texture. (K§D.6; F1§A.1, §B.1 #3d, #10a, #13)

**Draw-call and overdraw numbers were not measured.** An order-of-magnitude estimate from the counts (0.6–2k draw calls per frame at "Fantastic") is [S]; a real capture would be needed. (F1§A.1)

**The other camera states** differ only in step 8 (flares exist on walking cameras only) and after step 13 (see 4.2). The exception is the main menu, which has no PPv2 at all (no AO, no bloom) and whose UI canvas is Screen Space – Camera, so the menu text is part of the 3D image and goes through VHS. [C] (K§C.2; F1§A.5)

---

## 4. Post-processing stack

![Figure 1: Ep1 walking camera: the VHS signature on one frame](figures/fig_01_ep1_walking_signature.jpg)

***Figure 1.** Ep1 walking camera: the VHS signature on one frame. Rightward colour bleed on two bright lamp edges (CONFIRMED, chroma ~14-20 px at 1080p), blocky 240-line grain in a dark corner (contrast-stretched inset, CONFIRMED), crisp overlay crosshair (CONFIRMED). No vignette or scanline pattern (vignette LIKELY absent, scanlines CONFIRMED absent). Source frame F0093 (Ep1 Steam community); quality tier A.*

### 4.1 Every effect, in order (Episode 1, normal play)

| Order | Effect | Source | Settings (Episode 1) | On which cameras | Label |
|---|---|---|---|---|---|
| 1 | Ambient occlusion | PPv2 Scalable AO | intensity **0.47** (authored); radius 0.25, quality Medium (defaults); half-res, 10 samples. The profile also stores "thickness 1.57", a setting only the other AO mode reads | 9 gameplay cameras (not the menu) | [C] |
| 2 | Bloom | PPv2 | intensity **3.26** (authored → gain 0.254); threshold 1.0, soft knee 0.5, diffusion 7 (defaults); no dirt texture | 9 gameplay cameras | [C] values; visible strength [S] |
| 3 | Dither | PPv2 final pass | rotating 64² blue noise, triangular remap, amplitude ±1/255, same offset on R, G, B, added as the last instruction; anti-banding, not a stylistic dither | 9 gameplay cameras | [C] (read from the selected `BLOOM FINALPASS` program) |
| 4 | **Film grain** | VHS Pro | amount **0.016** (0.020 on the Scene 1 walking camera, 0.033 in the menu); generated at **240 lines** (426 × 240 at 16:9), point-sampled, new pattern every frame; **brighten-only**, at most about +4/255 before the gain; yellowish by construction (B/R 0.63 in the shader maths; weaker in compressed frames) | all 10 | [C] |
| 5 | Row jitter | VHS Pro | horizontal jitter 0.5: alternate rows shifted by up to ±0.5 px, new value each frame (measured in Episode 1 stills: 0.04–0.26 px) | all 10 | [C] |
| 6 | Stretch tears | VHS Pro | "stretch" on: thin moving bands of rows displaced vertically. Emulated: bands of ~5–8 rows in ~90 % of frames, covering ~0.5 % of rows. Observed in real Episode 1 footage: bands 3–7 rows tall, displaced 1–5 rows, in 27 of 120 frames of a static shot with strong vertical detail | all 10 | setting [C]; emulated rate is not an observed rate; presence in footage [C] |
| 7 | **Colour bleed** | VHS Pro | bleed on, amount **2.0** px tap spacing (2.5 in the menu), 22 taps, one-sided, hard-coded "old three phase" kernel; reach 43 px (54 px in the menu) | all 10 | [C] |
| 8 | Tape noise, line noise, signal noise, floating lines | VHS Pro | on **only in the main menu** | menu | [C] |
| 9 | Chromatic aberration | Camera Filter Pack "Chromatic Plus" | red sampled 0.005 UV to the side (9.6 px at 1920 wide), blue 0.005 UV vertically (5.4 px at 1080 high); these are the full shifts, blended in by a corner mask, so the visible ghost is weaker. Mask size 0.8 (sofa, desk: outer 2.3 % of the screen) or 0.658 (bed: outer 10 %) | seated and bed cameras only; **not** on walking cameras | [C] |
| 10 | Peripheral blur | Camera Filter Pack "BlurHole" | 5 × 5 taps 16 px apart, clear elliptical centre (radius 0.32) | bed and under-bed cameras | [C] |
| 11 | Dream warp | Camera Filter Pack "Distortion Dream" | strength 1.5; horizontal displacement driven by the image's own red channel | bed and under-bed cameras | [C] |
| 12 | **Brightness gain** | Camera Filter Pack "Bright/Contrast/Saturation" | brightness **1.3** / **2.0** / **1.36**; contrast 1, saturation 1 | 8 of 10 cameras (missing on the two seated cameras of Scene 1 Dark) | [C] |

![Figure 2: Ep1 seated camera: corner chromatic aberration vs centre](figures/fig_02_ep1_seated_corner_ca.jpg)

***Figure 2.** Ep1 seated camera: corner chromatic aberration vs centre. Code samples red +0.005 UV right (9.6 px at 1920) and blue +0.005 UV vertical (5.4 px at 1080) under a corner mask (Size 0.8, 2.3 % of screen), so the visible ghost is weaker than the full shift (CONFIRMED in code). A follow-up tile test found a red ghost in 24 % of seated/bed corner tiles vs 0-6 % elsewhere: presence LIKELY, magnitude not established. Source frame F0050 (Ep1 longplay 187.5 s); quality tier B.*

**Not in the stack** (each checked in files and shaders, Episode 1): colour grading or LUT, vignette, scanlines, lens distortion/fisheye, depth of field, motion blur, fog, pixelation or resolution scaling, palette or ordered dithering, CRT curvature, auto-exposure, screen-space reflections, post-process anti-aliasing. [C] (K§L; A§J). VHS Pro's own scanline, fisheye, vignette and twitch options are not even compiled into the build.

### 4.2 Looks per camera state

Each viewpoint is its own camera rig with its own effect components; scripts swap rigs behind a black fade (1 s out, 0.5 s hold, 1 s in). Nothing changes VHS Pro or PPv2 at run time; four scripts switch Camera Filter Pack components on and off instantly. [C] (K§C, §H.5)

| State | Chain after AO + bloom | Label |
|---|---|---|
| Walking, Scene 1 | VHS (grain 0.020, bleed 2.0) → ×1.3 | [C] |
| Walking, Scene 1 Dark | VHS (grain 0.016) → ×2.0 | [C] |
| Seated (sofa, desk), Scene 1 | VHS → corner chromatic aberration (0.8) → ×1.3 | [C] |
| Seated, Scene 1 Dark | VHS → chromatic aberration; **no brightness component** (so no gain; whether this is visible as a darker view is [L], not seen in frames) | [C] data |
| "Drowsy" bed / under-bed (Scene 1 at game start; Scene 1 Dark on waking and under the bed) | VHS → BlurHole → chromatic aberration (0.658) → Dream 1.5 → ×1.3 or ×2.0 | [C] |
| Bed, awake (Scene 1, when the player goes back to bed before finishing the chores) | VHS → ×1.3; a script switches BlurHole, chromatic aberration and Dream off | [C] |
| Main menu | no AO/bloom; VHS with tape/line/signal noise, grain 0.033, bleed 2.5 → ×1.36; **UI inside the image** | [C] |
| Death / jumpscare (Scene 1 Dark) | Film Grain (32) → VHS → 3D Ghost → 3D Anomaly → Focus blur → Dream 1.0 → **Real VHS (382 × 576)** → ×2.0, all switched on at once | [C] code; which of the camera's two Film Grain components the script reaches is engine behaviour [L]; on-screen result [L] from one frame |

![Figure 28: Ep1 per-camera effect chains](figures/fig_28_ep1_per_camera_chains.jpg)

***Figure 28.** Ep1 per-camera effect chains. Walking, L1 back-in-bed-awake (VHS -> x1.3, extras switched off by bedSwitch, CONFIRMED), seated (L2 seated cameras have no gain), drowsy bed, menu and death chains with parameters and frame-test status. Order CONFIRMED; PPv2-before-OnRenderImage and overlay-after-chain LIKELY. Drawn diagram; no frame quality tier.*

A detail that the scene files alone get wrong: the five horror effects on the Scene 1 Dark walking camera are **saved enabled** but a script switches them off when the scene loads; they return only at the jumpscare or death. [C] (K§C.4)

![Figure 3: Ep1 bed camera at game start: drowsy periphery](figures/fig_03_ep1_bed_drowsy_periphery.jpg)

***Figure 3.** Ep1 bed camera at game start: drowsy periphery. Bed stack BlurHole (16 px taps, radius 0.32) + Chromatic_Plus 0.658 + Dream 1.5 is CONFIRMED in code; in frames the 16 px peripheral blur is a statistical bump (+0.156) not obvious by eye (CONFIRMED test). Subtitle and prompt crisp. Inset 1 contrast-stretched. Source frame x099 (analyst extract, longplay 99.0 s); quality tier B.*

![Figure 6: Ep1 death/jumpscare frame (Real_VHS 382x576) vs a normal frame](figures/fig_06_ep1_jumpscare_vs_normal.jpg)

***Figure 6.** Ep1 death/jumpscare frame (Real_VHS 382x576) vs a normal frame. Jumpscare frame has heavy tracking noise, no 240-line grid and ~100x less near-Nyquist detail (measured, LIKELY consistent with the 382x576 Real_VHS pass); stack Film_Grain -> VHS -> Ghost -> Anomaly -> Focus -> Dream -> Real_VHS -> x2.0 is CONFIRMED in code. Crop 3 contrast-stretched. Source frames F0069, x300; quality tier B.*

### 4.3 What the bleed and grain do, and the check against real frames

**Bleed.** Each output pixel is a weighted sum of 22 samples taken 2 px apart, all on one side of the pixel, computed in a YIQ-like space with the conversion matrix applied transposed. The "luma" channel gets a short, ringing low-pass; the two "chroma" channels a long linear ramp. Result: colour trails **to the right** of every vertical edge, luma shifts slightly with a faint ghost edge, and horizontal structures stay sharp in the vertical. Because the taps are 2 px apart on a point-sampled image, single-pixel detail turns into a comb. The kernel is defined in **screen pixels**, so it is relatively weaker at higher resolutions. Structure and weights [C] (shader disassembly). **One way to state the size, used throughout this report:** the kernel reaches 43 px at bleed 2.0 (54 px in the menu); emulated at 1080p, a colour step is 90 % complete at +26 px and luma shifts by about 2–4 px; in real Episode 1 frames the trail is visible over roughly 20–40 px and 90 % of the change lies within about 11–20 px. A separate threshold metric (extent above 8 % of the peak) used for the cross-episode comparison gives 12–34 px across episodes and source resolutions. (K§D.3; F1§B.1; FX§3.1)

![Figure 8: The bleed explained: clean texture vs emulated chain vs real screenshot](figures/fig_08_ep1_bleed_painting_kernels.jpg)

***Figure 8.** The bleed explained: clean texture vs emulated chain vs real screenshot. Same painting clean / run through the game's own VHS shaders in the emulator / real screenshot; fitted kernels show a one-sided horizontal bleed with ringing lobe at +8..+16 px and a ~40 px Cr ramp with the 2-px comb (CONFIRMED, B.1 #1b/#2a). Source frame F0096; quality tier A.*

**Checked on real Steam-build frames** (F1§B.1): the predictions were generated by running the game's own disassembled shaders in an emulator, then compared with public Episode 1 frames.

| Quantity | Predicted from the files | Measured in Steam footage | Result |
|---|---|---|---|
| Horizontal vs vertical edge width (luma 10–90 %) | 4.1 px vs 0.8–1.6 px | 2.0–4.0 px (median 2.9) vs 0.3–2.2 px (median 1.1) | agrees [C] |
| Kernel shape | one-sided, ringing lobe at +9…+15 px | fitted lobe at +8…+16 px, absent vertically | agrees [C] |
| Chroma tail | ramp to the right; 90 % of the change at +26 px; chroma lags luma 9.6 px | right side only; fitted kernel ramps to ~+40 px; lag 10.4 px; 90 % point at 11–20 px in whole-frame averages | direction and shape agree [C]; measured tail shorter than predicted (partly) |
| Grain grid | 240 rows per screen height | peak at exactly 240/H on 7 screen heights (768–1600) | agrees [C] |
| Grain amplitude, sign | std ≈1.3–1.9 levels, brighten-only | std 1.64–1.68, positive skew | agrees [C]/[L] |
| Grain refresh | new pattern every frame | consecutive-frame correlation 0.09–0.13 | agrees [C] |
| Row jitter | ±0.5 px (mean 0.32) | sub-pixel, 0.04–0.26 px in original screenshots; invisible in video | partly [L] |
| Stretch tears | thin moving bands | found in 27 of 120 frames of a static sofa shot (3–7 rows tall, moving 8–10 rows per frame) | present [C]; rate not comparable |
| Corner chromatic aberration | seated/bed only; red offset 9.6 px, blue 5.4 px | red ghost at +8…+11 px in 24 % of seated-corner tiles vs 0–6 % elsewhere; blue at 4–7 px in 64 % vs 7–23 %; ghost far weaker than predicted | presence at the predicted offsets [L]; magnitude not established |
| Vignette, scanlines, barrel distortion | none | none found | agrees [L]/[C]/[L] |
| Banding in dark areas | possible (8-bit × 2.0) | none found; grain acts as dither | [L] |
| UI | overlay crisp, menu processed | subtitles crisp without chroma tail; menu logo smeared with a ~25 px red trail | agrees [C] |
| Tearing | no tear effect in the chain | none in 25,585 frames of the Episode 1 recording | [C] for the recording (a screen recording cannot show monitor tearing) |

![Figure 9: The 240-line grain grid: spectral proof and a stretched crop](figures/fig_09_ep1_grain_grid_240.jpg)

***Figure 9.** The 240-line grain grid: spectral proof and a stretched crop. Measured grid frequency follows 240/H across screen heights 768-1600 (CONFIRMED); stretched dark crop shows 6 px blocky grain rows at 1440 high. Grain texture is 426x240 point-filtered (files/code CONFIRMED). Source frame F0086; quality tier A/B/C stills (plot), A (crop).*

![Figure 10: Edge profiles: 3D image vs crisp overlay UI](figures/fig_10_ep1_edge_profiles_3d_vs_ui.jpg)

***Figure 10.** Edge profiles: 3D image vs crisp overlay UI. 3D edges blur horizontally only (10-90 % 2.0-4.0 px, median 2.9) and chroma ramps right over ~30-40 px; overlay UI is a crisp step with no chroma tail (CONFIRMED). Source frames F0084, F0086, F0089, F0090, F0093, F0094, F0096, F0009, F0043, F0002; quality tier A/B.*

No rendering difference between the itch build v1.1.2 (files) and the Steam build shown in the footage (menu label "v1.7") was found; the menus differ in content (the Steam menu lists later episodes). [L] (F1§D)

---

## 5. Shader catalog (Episode 1)

388 shader objects are in the build (350 in the game's own files, 38 engine resources); only **28** are used by any material. No game-specific shader was written by hand for this episode: everything is Unity built-in, a Unity package, or third-party. [C] (K§B)

| Shader | Origin | Purpose | Key techniques | Active |
|---|---|---|---|---|
| `Hidden/postVHSPro_Tape` | VHS Pro | builds the grain texture | hash noise cubed, written per frame into a 426 × 240 point target | normal play |
| `Hidden/postVHSPro_First` | VHS Pro | geometry + grain | native-line snap, moving stretch bands, alternate-row jitter, grain add in a luma-like channel | normal play |
| `Hidden/postVHSPro_Second` | VHS Pro | colour bleed | one-sided 22-tap horizontal kernel in transposed YIQ | normal play |
| `Hidden/postVHSPro_Third`, `_Forth` | VHS Pro | phosphor feedback trail | frame difference + screen blend | never (feedback off) |
| `CameraFilterPack/Color_BrightContrastSaturation` | Camera Filter Pack | final gain | `colour × brightness` (S = C = 1) | normal play |
| `CameraFilterPack/Color_Chromatic_Plus` | Camera Filter Pack | corner chromatic aberration | R and B sampled with a fixed UV offset under an elliptical mask | seated/bed cameras |
| `CameraFilterPack/Blur_BlurHole` | Camera Filter Pack | drowsy peripheral blur | 5 × 5 taps, 16 px stride, clear centre | bed cameras |
| `CameraFilterPack/Distortion_Dream` | Camera Filter Pack | wavy warp | self-referential horizontal displacement | bed cameras; death |
| `CameraFilterPack/Real_VHS` | Camera Filter Pack | glitch at death | **382 × 576 downsample**, coarse chroma grid, flipbook overlay, tracking band | death/jumpscare only |
| `CameraFilterPack/3D_Ghost`, `3D_Anomaly`, `Blur_Focus`, `Film_Grain` | Camera Filter Pack | death look | depth-masked ghosting/distortion, radial zoom blur, dark-weighted grain | death/jumpscare only |
| `CameraFilterPack/TV_Chromatical`, `Noise_TV` | Camera Filter Pack | – | – | placed but **never active**: the first is disabled on both walking cameras and never enabled; the second sits on the TV object, which has no camera |
| 283 other `CameraFilterPack/*` (294 minus the 11 placed) | Camera Filter Pack | – | includes pixelate, dither, LUT and TV variants | **never** (on no object) |
| `Hidden/PostProcessing/ScalableAO`, `Bloom`, `Uber`, `CopyStd` | PPv2 | AO, bloom, composite + dither | half-res AO, 6-level bloom pyramid, `BLOOM`+`FINALPASS` | normal play |
| other PPv2 shaders (FXAA, SMAA, TAA, DoF, motion blur, SSR, LUT baker, fog) | PPv2 | – | – | never |
| `Standard` | Unity | all world surfaces | PBR metallic; baked directional lightmaps + shadowmask + realtime lights; fog variants stripped | 183 of 194 renderer-used materials; 4,268 of 4,305 mesh renderers |
| `Standard (Masked color)`, `Custom/Label`, `Custom/Glass`, `Custom/Liquid` | Amplify Shader Editor output | grocery props, jar labels, bottle glass | Standard lighting + mask tint; GrabPass refraction | a handful of props |
| `Custom/SimpleGrabPassBlur` | unknown | blur behind the phone UI | 3 GrabPass blur passes + tint | while the phone is open |
| `Ciconia Studio/Double Sided/Standard/Diffuse Bump` | third party | window blinds | lit, cull off | normal play |
| `Legacy Shaders/Diffuse` | Unity | **both characters** | Lambert | normal play |
| `Skybox/Cubemap`, `Mobile/Skybox`, TextMesh Pro SDF, `UI/Default`, `Sprites/Default` | Unity / TMP | sky, text, UI | – | normal play |

**PS1-style techniques: searched for, not found (Episode 1).** [C] unless noted (K§L):
- **Vertex snapping/jitter:** no vertex program of any world shader rounds positions.
- **Affine (non-perspective) texture mapping:** every interpolated input is perspective-correct at the hardware level; a hand-made UV×w workaround was not searched for exhaustively, so [L].
- **Dithering / colour-depth reduction:** none as a style; only PPv2's anti-banding dither.
- **Pixelation / low-resolution rendering:** none in normal play.
- **Fog, scanlines, vignette, lens distortion:** none.
- **Unlit, vertex-lit or toon world shading:** none; the world is standard PBR.

---

## 6. Asset stats (Episode 1)

### 6.1 Textures

805 texture objects, 1,259 MiB. **481 world textures** (362 albedo/packed maps + 119 normal maps) hold 81 % of the bytes. [C] (A§D)

| World-texture resolution | Count | | Property | Value |
|---|---|---|---|---|
| 2048 × 2048 | 152 | | Filter mode | **Bilinear on all 481** (0 point-filtered) |
| 1024 × 1024 | 198 | | Mipmaps | full chains on all but the skybox faces |
| 512 × 512 | 94 | | Formats | DXT5 345, DXT1 135, BC7 1 |
| other (1024×2048, 1024×512, …) | 37 | | Anisotropy | 1 on 477, 16 on 4 (forced on at the top two quality levels) |
| | | | Wrap | Repeat 466, Clamp 15 (of the 481) |

![Figure 25: Ep1 texture contact sheet](figures/fig_25_ep1_texture_sheet.jpg)

***Figure 25.** Ep1 texture contact sheet. 68 sampled textures: photo-derived 2048^2 wall albedo, props atlas with a photographic flag, DXT5nm normal maps; 481 world textures, 74.6 % of bytes at 2048 side (CONFIRMED). Unused pack textures and Unity leftovers appear in the sheet. Source: Ep1 itch v1.1.2 asset export.*

- The 75 **point-filtered** textures in the build are PPv2 blue-noise tiles (72), an SMAA lookup, one unused reticle and one drawn UI icon (a 14 × 14 "message" icon). None is a world texture. [C]
- **Texel density** (measured on 4,608 static-batch slices): area-weighted median 588 texels/m; interior props about 1,290–1,810 texels/m. A 1080p screen at FOV 60 shows about 935 px per metre at 1 m distance, so interior props carry about 1.3–1.9 texels per screen pixel at 1 m, and the scene median about 0.6 at 1 m (1.2 at 2 m). Texture detail is therefore at or above screen resolution at normal viewing distances. Measurement [C]; per-pixel arithmetic [L].
- **Palette** of 141 albedo textures: mean luminance 0.54, median saturation 0.18. The textures are mid-bright and moderately desaturated; the darkness is not in them. [C] numbers; reading [L].
- **Style:** house textures are photo-derived PBR sets; character skins are photo-projected faces on 1024² sheets. [L] (visual inspection of exported samples)
- Lightmaps: 36 colour + 36 directional pages of 512² DXT5, 18 shadowmask pages (Scene 1 only), together 3 % of texture memory. [C]

### 6.2 Models

450 game meshes (plus 22 combined static-batch meshes and 13 Unity primitives). [C] (A§E)

| Category | Meshes | Median tris | Max tris | Total tris |
|---|---|---|---|---|
| Characters | 2 | 989 | 1,436 | 1,978 |
| Props | 279 | 265 | 93,680 | 472,103 |
| Environment | 169 | 56 | 9,393 | 66,460 |
| All | 450 | 204 | 93,680 | 540,541 |

- **Characters:** Grandpa 1,436 triangles / 65 bones; Paula 542 triangles / 29 bones. Both humanoid rigs, **Legacy Diffuse** material, one 1024² texture, no blendshapes, not lightmapped (they sample light probes). Active characters are 0.4–0.6 % of a scene's triangles. [C]
- **Outliers:** a phone model of 93,680 triangles (65× the grandpa), a police car of 175,144 in total (one 31,358-triangle wheel ×4), a 26,520-triangle water bottle. The top 20 renderers hold 41–47 % of each scene's triangles, while the 85 % of renderers with ≤500 triangles hold about 20 %. [C]
- **Scene totals:** 351,144 (menu) / 763,524 (Scene 1) / 893,438 (Scene 1 Dark) triangles. [C]
- **No LODs** (0 LOD groups). Static batching covers 3,874 of 4,242 mesh renderers. 57 meshes are collision proxies. [C]
- **Provenance:** naming patterns point to a kit-bash of store or free assets (a modular house pack, a grocery pack with its own Amplify shaders, a "CrownVic" car, an "AllSky" skybox pack, "MilkShape3D"/"Bip01" character rigs, clips named `mixamo.com`). [L], from names only; no vendor is stated in the files and the developer has named none.

![Figure 24: Ep1 character textures and sky textures](figures/fig_24_ep1_characters_and_skies.jpg)

***Figure 24.** Ep1 character textures and sky textures. Photo-projected faces on a 2000s UV sheet, Legacy Diffuse, not lightmapped, 542 and 1,436 triangles (CONFIRMED numbers; PS1/PS2-budget reading LIKELY); Deep Dusk, MoonBurst, Cold Night sky faces. Tile labels added by the annotation stage. Source: Ep1 itch v1.1.2 asset export.*

### 6.3 Materials

429 materials. Of the 194 used by renderers, **183 are Unity Standard** (94.3 %); **4,268 of 4,305 mesh renderers** (99 %) carry at least one Standard material. [C] (A§F; K§G, §M #12–13)

| Property | Value |
|---|---|
| Rendering modes of the 195 Standard-family materials | Opaque 165, Cutout 16, Transparent 11, Fade 3 (of the 183 used by renderers: 155 / 14 / 11 / 3) |
| Map coverage | albedo 362, normal 150, metallic/gloss 128, occlusion 100, emission map 7 |
| Smoothness | 125 of 208 lit materials sit at 0.5–0.6 (Unity's default 0.5): most were never tuned [L] |
| Emissive surfaces | **7** effective: garden lamps, lit-window quads, devices (clock, radio, wall TV), interior lamps (emission 1.2), the TV screen (emission map = an 853 × 480 video render texture), the phone screen, a second clock |
| Unlit world materials | none |

### 6.4 Animation data

20 clips: Mixamo-named humanoid clips at 30 fps (walks, turns), a 60 fps jumpscare clip that cuts in with a 0.019 s transition, legacy door and fridge clips at 60 fps, tree sway. Mecanim with root motion; no IK, no NavMesh, **no deliberately stepped or low-frame-rate animation**. [C] (A§E.10; K§K)

---

## 7. Lighting breakdown (Episode 1)

| Aspect | Scene 1 (evening) | Scene 1 Dark (night) | Label |
|---|---|---|---|
| Global illumination | baked; realtime GI off | same | [C] |
| Lightmaps | 18 pages × 512², directional mode, + shadowmask | 18 pages × 512², directional, **no shadowmask** | [C] |
| Lightmap texel density | scene mean **9.4 texels/m** (walls 12.8, floors 14.4, props ~7) | same layout | [C] measurement |
| Baked lights | 30 white area lights, intensity 0.2 | same | [C] |
| Mixed lights | 20 warm point lamps (0.91, 0.55, 0.35), intensity 1, range 3.2–4.6 m, soft shadows | the same 20 lamps, **inactive** | [C] |
| Directional light | intensity 0.48, dull red (0.49, 0.18, 0.16) | intensity 0.48, cold blue (0.14, 0.25, 0.34) | [C] |
| Ambient | flat (0.096, 0.098, 0.100) × 1.65, gamma space | same | [C] |
| Skybox | "Deep Dusk" | "Cold Night" | [C] |
| Light probes / reflection probes | 251 / 4 at 128²: three **baked** interior probes (no box projection) and one **box-projected** exterior probe (200 × 30 × 200 m) whose mode is not baked and not custom; realtime-on-awake is the likely reading | same | counts, sizes, box flags, interior mode [C]; exterior mode [L] |
| Fog | off | off | [C] |
| Final gain | ×1.3 | ×2.0 | [C] |

![Figure 4: Ep1 Scene 1 (lamps on, x1.3) vs Scene 1 Dark (lamps off, x2.0)](figures/fig_04_ep1_scene1_vs_dark.jpg)

***Figure 4.** Ep1 Scene 1 (lamps on, x1.3) vs Scene 1 Dark (lamps off, x2.0). Analyst scene numbers: L1 walking mean Y 24.3, R/B 2.36, sat 0.59; L2 walking Y 12.5, R/B 1.12, sat 0.18 (near-neutral, not blue overall); CONFIRMED measurement, lighting setup CONFIRMED in files. One inset is a x4 display gain (annotation only). Source frames F0093, x300; quality tier A (F0093), B (x300).*

- **Baked versus realtime.** The world is baked. Realtime light is limited to the directional light (mode Realtime), the Mixed lamps' direct light and their shadows (realtime inside the 150 m shadow distance at the top quality levels; from the baked shadowmask at the three lowest), and small event lights switched by scripts (desk spot, sofa spot, fridge and microwave lights, police lights, an "intruder" light, a red-orange jumpscare spot). [C] (A§G; K§I)
- **The night scene is the evening scene re-baked with the lamps off.** The two scenes share the same lightmap layout; the warm bounce is gone at night (brightest decoded lightmap value 0.69 vs 0.17) and no shadowmask was written, which is what Unity does when no enabled light is Mixed at bake time (the lamps are inactive and the directional light is Realtime). Measurement [C]; the re-bake reading [L]. (A§G.3)
- **Day to night is a scene load, not a runtime switch.** After the homework sequence a script recolours the directional light to blue and swaps the skybox behind a black screen; the night itself is a separate scene. [C] (K§I)
- **How darkness is handled.** Light levels are baked very low (lightmap page means 0.02–0.08), the image passes through VHS at 8 bits, and a plain multiply brings it back up (×1.3 / ×2.0). Consequences: grain is amplified by the same factor, highlights clip, and the result is still very dark on screen (mean luma 24/255 in Scene 1 walking footage, 12.5/255 in Scene 1 Dark). Values [C]; why it was built this way [S]. The developer's patch note "Fixed low brightness" (2021-07-04) is the only public statement near this topic. (A§G; F1§B.1 #9c; P§2)
- **Colour of the night scene.** The files give it a cold-blue directional light and a blue skybox, but measured frames of the night interior are near-neutral warm-grey (R/B 1.12 over the longplay's night walking seconds; 1.08–1.26 on five frames in an independent check; saturation 0.18); blue appears in windows and exteriors only. [C] both; they are consistent because interiors receive almost no directional light. (F1§B.1 #9c)
- **Shadows.** Quality-level dependent: soft shadows, 4 cascades and 150 m at "Fantastic"; hard-only at "Simple"; none at the two lowest levels. Area lights cast none; contact shading comes from the coarse bake and AO. [C] settings; visual contribution [L].
- **Flashlight.** None exists in Episode 1 (no light on the player rig, no input). [C]
- **Emissives.** Lamps and screens are emissive materials baked into the lightmaps; the interior lamp material (1.2) is the only emitter above the bloom threshold of 1.0, and emitters at 1.0 still contribute through the soft knee, which starts at 0.5. The TV shows real video through an 853 × 480 render texture. Values [C]; what blooms on screen [L].
- **Police lights** at the end use a square-wave script (3 and 4 Hz) that multiplies the light colour by −1 on the off half; how that renders is [S].

![Figure 23: Lightmaps: Level 1 vs Level 2 pages 2 and 8 at x6 exposure](figures/fig_23_lightmaps_level1_vs_level2.jpg)

***Figure 23.** Lightmaps: Level 1 vs Level 2 pages 2 and 8 at x6 exposure. Level 1 has warm bounce blobs around the 20 Mixed lamps, Level 2 is neutral grey with the same UV layout (page 2 mean RGB 0.077/0.055/0.043 vs 0.028/0.027/0.028; L1 max 0.69, L2 max 0.169; CONFIRMED measurement). Level 2 = re-bake with lamps off is LIKELY. Source: Ep1 itch v1.1.2 asset export.*

---

## 8. Camera and UI/HUD breakdown (Episode 1)

### 8.1 Camera

| Property | Value | Label |
|---|---|---|
| Field of view (vertical) | walking **60°** (65° sprinting); bed 60°; sofa and desk **55.4°**; menu 47.3° | [C]; walking FOV measured in a frame at 57–60° [L] |
| Zoom | hold right mouse: bed 40°, sofa 30°, desk 25°, eased with `Lerp(fov, target, 5·dt)`; disabled on the walking camera | [C] |
| Head bob (walking, 1.5 m/s) | vertical bounce 3.6 cm at **1.38 Hz** (once per step); lateral sway 5 cm (evening) / 3 cm (night) and 0.25° roll at **0.69 Hz**. Sprint (2 m/s): 1.67 Hz / 0.83 Hz, +5° FOV in 0.75 s | [C] code and values; real speeds depend on physics [L]. One walking segment of the longplay shows a roll peak at 0.72 Hz [L]; amplitudes could not be measured |
| Update rate | bob and FOV kick run in the 50 Hz physics step; mouse look every frame | [C]; visibility [S] |
| Mouse look | walking: effectively unsmoothed; seated/bed: `axis × 80 × dt` (frame-rate dependent), clamped to a cone | [C] |
| Camera shake | one event only: 3 cm random jitter for 0.2 s when the figure at the window stares; that event is gated by **microphone loudness** (the one audio-to-visual link) | [C] |
| Handheld/camcorder simulation | **none**: no idle sway, no noise on the camera transform. The instability is purely image-space (row jitter, stretch tears) | [C] |
| Cutscene camera | none; at the jumpscare the camera is frozen and the figure animates into view | [C] |
| Lens effects | corner chromatic aberration on seated/bed cameras; lens flares on exterior lamps (walking cameras); no distortion, vignette, DoF or motion blur | [C] |
| Camcorder framing | **no viewfinder HUD** (no REC dot, battery, timecode) in normal play. Later episodes have scene-specific framing devices instead: a camera viewfinder and a binoculars mask in Episode 4, a red tint at the screen edges in Episode 2 | [C] files; [C px] in the sampled frames of all six episodes |

(K§H; F1§B.1 #12)

### 8.2 UI and HUD

| Element | Design | Behaviour | Label |
|---|---|---|---|
| Canvas setup | in-game canvases are **Screen Space – Overlay** with Scale With Screen Size: crosshair, subtitles and intro use an 800 × 600 reference matched to width (×2.4 at 1920); phone 1024 × 768, match 0.956; notification and photo pop-up 1024 × 768 in Expand mode. The **menu canvas is Screen Space – Camera** (plane distance 0.34, camera near plane 0.3) | overlay UI stays crisp over the degraded picture; menu UI is degraded with it | modes and scalers [C]; effect [C] in frames |
| Narration subtitles | TextMesh Pro, font built from **Jenriv Regular** (a serif), colour **#F4E352**, no outline, no shadow, no box, bottom centre; TMP font size about 37 px at 1920 wide | instant on/off, default 3 s; no typewriter | [C] |
| Title and date cards | TextMesh Pro font built from **VCR OSD Mono**, size 69.5, white on black. Scene 1: "FEARS TO FATHOM / EPISODE 1", "HOME ALONE", "JULY 12". Scene 1 Dark: "SEASON I / EPISODE I", "HOME ALONE", "JUNE 12, 2008" | typed at 0.05 s per character | [C] |
| Time captions | same VCR font, size 23.4 ("3 hours later...", "12:38 AM", "1:16 AM") | typed at 0.2 s per character | [C] |
| HUD/menu text | **Inter** (Regular, Bold, Light, Medium) | – | [C] |
| Crosshair | white ring sprite (~24 px at 1920) plus a grey dot that appears over interactables | static | [C] |
| Notification | white rounded banner (alpha 0.77) with blurred shadow; a 14 × 14 point-filtered message icon, the only deliberately pixelated element | slides in 1 s, holds 5 s, slides out 1 s | [C] |
| Phone / texting | **macOS-Messages-style draggable windows** (light-grey panel, red/amber/green title-bar dots, title "Messages ‣ \<contact\>") with **iMessage-style bubbles**: sent **#0980FF** with white text, received **#F3F3F3** with #323232 text, Inter 13; a GrabPass blur (tint 0.557) blurs and darkens the game image behind it; a photo pop-up card on a 72 % black dimmer | opens instantly on Esc; messages are pre-made bubbles switched visible; time-driven effects keep animating behind it | [C] (files; window look also seen in frame F0044) |
| Transitions | full-screen black image with linear alpha fades (1 s for seat changes, 3 s at scene start) | – | [C] |
| Main menu | live 3D exterior behind right-aligned Inter-Bold entries (Episodes, Discord, Credits, Exit); a pink hand-lettered title logo | camera glides between two poses; no options page | [C] |

(A§I; K§J; `evidence/files/followup_phone_ui.md`)

![Figure 5: Ep1 UI inside the filter (menu) vs after the filter (overlay)](figures/fig_05_ep1_menu_vs_overlay_text.jpg)

***Figure 5.** Ep1 UI inside the filter (menu) vs after the filter (overlay). Menu logo and entries are smeared with a ~25 px red trail and noise because the menu canvas is Screen Space - Camera (CONFIRMED); gameplay subtitle and prompt are crisp overlay (CONFIRMED in frames; order after the chain LIKELY engine behaviour). Source frames F0036, F0043, F0050; quality tier B.*

![Figure 7: Ep1 UI sheet: banner, pixel icon, phone, time caption, subtitle, prompt](figures/fig_07_ep1_ui_sheet.jpg)

***Figure 7.** Ep1 UI sheet: banner, pixel icon, phone, time caption, subtitle, prompt. Six crops with labels from the Ep1 itch files: Inter, macOS-Messages-style draggable windows with iMessage-style bubbles (#0980FF / #F3F3F3), VCR OSD Mono for time caption and title cards, Jenriv Regular #F4E352 subtitle, 14x14 point-filtered icon at ~2.7x; all overlay canvases (CONFIRMED in files). Source frames F0044, F0056, F0043, F0050; quality tier B (frames), Ep1 files.*

![Figure 26: Ep1 UI sprites incl. the 14x14 pixel icon](figures/fig_26_ep1_ui_sprites.jpg)

***Figure 26.** Ep1 UI sprites incl. the 14x14 pixel icon. Title logo, 14x14 point-filtered "imessage icon pixel" (the only deliberately pixelated drawn element, CONFIRMED), crosshair ring, Round10 panel, AlertB, one 2048^2 UI atlas. Unused leftover images (7c3, Creatives, Screenshot_19) and Unity splash deliberately omitted. Source: Ep1 itch v1.1.2 asset export.*

---

## 9. Per-episode comparison

**How to read this table.** Episode 1 cells rest on files and code. Episodes 2–6 cells rest on **pixels only** (608 public frames measured with the same scripts) and on public statements; every mechanism named for them is at most [L]. "px" = seen or measured in frames. Frame ids refer to `evidence/frames/captures_log.csv`. (FX§2–5; P§3)

| Attribute | Ep 1 Home Alone (2021-07) | Ep 2 Norwood Hitchhike (2022-01) | Ep 3 Carson House (2023-01) | Ep 4 Ironbark Lookout (2023-10) | Ep 5 Woodbury Getaway (2024-09) | Ep 6 Scratch Creek (2026-06) |
|---|---|---|---|---|---|---|
| Engine | Unity 2018.4.14f1, Built-in, Mono, D3D11 [C] | Unity [C]; version unknown | Unity [C]; unknown | Unity [C]; unknown | Unity [C]; unknown | Unity [L]; D3D11 and Vulkan can be forced [L] |
| Resolution / pixelation | native, none [C] | native, none [C px] | native, none [C px] | native incl. 32:9, none [C px] | native, none [C px] | native 4K, none [C px] |
| Colour bleed: right-only chroma tail (extent above 8 % of peak, in pixels of the source frame; mixed resolutions) | ~21–32 px [C px]; mechanism [C] | ~29–34 px [C px] | ~19 px [C px] | ~17 px [C px] | ~12–19 px [C px] | ~24–26 px at 4K [C px] |
| Grain on a 240-row screen grid | yes [C] | yes [C px] | yes [C px] | yes, cleanest [C px] | yes [C px] | yes in 4K gameplay [C px]: 13 of 14 stills pass a local detector (an earlier "39 of 39" count used a faulty test and is withdrawn); community screenshots carry an extra fine noise of unknown cause |
| Grain pattern new every frame | yes [C] | yes [C px] | yes [C px] | not measured (no static frame pair) [L] | not measured (source too compressed) [L] | yes [C px] |
| Sub-pixel jitter of alternate rows (amplitude known for Ep 1 only: ±0.5 px in code, 0.04–0.26 px measured) | yes [C] | present [C px] | present, fewer frames [C px] | present [C px] | present [C px] | [L] |
| Tape/line noise | menu only [C] | seen in the menu [C px]; none found in gameplay [L] | seen in menu/credits [C px]; none found in gameplay [L] | none found in gameplay [L] | none seen [L] | none found in gameplay [L] |
| Chromatic aberration | corners, seated/bed cameras [C] | not detected (weak method) | not detected | not detected | not detected | not detected |
| Vignette / scanlines / lens distortion | none [C] | none [C px] for scanlines and distortion; vignette not detected; a red edge tint appears as a fear effect | same as Ep 2 without the tint | same; scene-specific masks only (binoculars, camera viewfinder, CRT frame and a dark rounded border in the minigame) | none found | none found |
| DoF / motion blur | none [C] | none seen [L] | none seen [L] | none seen [L] | none seen [L] | none at ≤3.5 px/frame [L] |
| Colour | dark; warm evening, near-neutral night interior; no LUT [C] | warm interiors, blue nights | low saturation; teal "dream" scene | gold dusk, blue nights | brighter, cold snow nights | purple nights, golden daylight |
| Glow on lights (bloom as its cause [L] outside Ep 1; strength [S]) | PPv2 bloom [C]; weak on lamps in frames | lamps, headlights [C px] | street lamps [C px] | strip light, fire [C px] | snow, headlights [C px] | very large headlight glare [C px] |
| Tearing drawn into the image | none in 25,585 frames | none in the clips | none | none (2,789 frame pairs incl. menu and minigame) | none | none |
| Fog | none [C] | distance haze [L] | not evident | not evident | snow haze [L] | fog with lamp glow [L] |
| Flashlight | none [C] | none seen (car headlights) | **yes**, hard circular beam + torch model [C px] | yes [C px] | yes [C px, weak source] | not seen in the sample |
| Texture filtering | bilinear, no point-filtered world texture [C] | no blocky world textures seen | same | same in the world; the gun in the retro FPS minigame has visibly blocky textures [C px, by eye] | no blocky world textures seen | same |
| Lighting | baked lightmaps + few realtime lights [C] | baked-looking interiors, dynamic headlights [L] | + flashlight [L] | dusk skies, fire [L] | warm cabins, cold exteriors [L] | low sun with crisp foliage shadows; realtime sun [L] |
| Characters | 542 / 1,436 tris, photo faces [C] | same generation [L] | same [L] | better shaded [L] | smoother, more modern [L] | detailed photo-based heads, visible player bodies [L] |
| Environment scale | one house and yard [C] | night roads, gas station, motel; driving | house, store, street | forest, lake, lookout tower, diner; driving | snowy town, office, garage, cabin; driving | daytime suburb with dense foliage, long drives, graveyard; other players' full-body characters visible |
| Narration subtitle | yellow serif, no box, drawn on top [C] | same [C px] | same | same | same (faint backing? weak source) | **yellow sans-serif** [C px] |
| NPC dialogue | none | **pixel font with choices, inside the filter** [C px] | same | same | same | "Name: text" pixel font on a dark box, inside the filter [C px] |
| Title/time cards | VCR-style mono on black [C] | same | same | same | not seen | **bold pixel font** on a grained card [C px] |
| Phone UI | macOS-Messages-style windows over a blurred game image [C] | + signal icon | same | same | + second app, audio message | **compact bottom-right panel** with tabs [C px] |
| HUD extras | crosshair, prompts [C] | item icon, progress bar, **mic-level meter**, red fear tint at screen edges | item icons, progress bar | item icons, mic meter | item icons, mic meter | red mic icon, "to Speak" hints, speech icons over heads |
| Graphics settings | Unity launcher only [C] | page added by patch 2022-01-09 [C] (developer patch note): quality slider, texture resolution, AA, V-Sync, Windowed [C px, F0177] | "Options" entry (page not seen) | "Options" + **gamma calibration** screen [C px, F0368]; players describe quality, texture scale, V-Sync [L] | not seen | not seen; players say no VHS toggle [L] |
| VHS toggle | none [C] | no source | no source | none [L] | no source | none [L]; a third-party "no VHS" mod exists |
| Special screens | TV with video [C] | – | security-camera viewer, flat retro desktop [C px] | desktop on a **curved CRT**, FPS minigame, camera viewfinder, binoculars [C px] | flat retro desktop | CRT TV, phone minigame |

![Figure 11: Episode 1: representative frame (dusk porch)](figures/fig_11_ep1_representative.jpg)

***Figure 11.** Episode 1: representative frame (dusk porch). Right-hand blue tails on garden lights (observed + Ep1 code CONFIRMED), crisp overlay prompt, Deep Dusk sky, fog off (CONFIRMED in files); very dark exposure. Sky inset contrast-stretched. Source frame F0003 (Ep1 Steam store); quality tier B.*

![Figure 12: Episode 2: night drive, dashboard glow, mic meter, pixel-font dialogue](figures/fig_12_ep2_representative.jpg)

***Figure 12.** Episode 2: night drive, dashboard glow, mic meter, pixel-font dialogue. Observed: dashboard lights bleed right; narration subtitle serif and crisp; haze LIKELY scene fog; NEW pixel-font NPC dialogue drawn inside the filter (LIKELY two UI layers) and a vertical mic-level meter. Source frames F0099, F0100, F0160; quality tier B.*

![Figure 13: Episode 3: flashlight and the EyeNet camera view](figures/fig_13_ep3_representative.jpg)

***Figure 13.** Episode 3: flashlight and the EyeNet camera view. Observed: first handheld flashlight with a hard circular beam and torch model (boxes only), localised UI prompt, NEW EyeNet camera viewer (monospace overlay, noisy picture). Mechanism LIKELY by analogy only. Source frames F0294, F0288; quality tier A.*

![Figure 14: Episode 4: outdoor scale, CRT desktop, minigame, gamma screen](figures/fig_14_ep4_representative.jpg)

***Figure 14.** Episode 4: outdoor scale, CRT desktop, minigame, gamma screen. Observed: golden-hour lookout deck, curved-CRT retro desktop, FPS minigame with HUD (full-resolution render, no screen-level pixelation; the minigame gun textures look blocky, an art choice seen by eye) and a gamma calibration screen "Suggested 0.9 - 1.3" (tier C). How gamma is applied is unknown. Source frames F0376, F0357, F0383, F0368; quality tier A (F0376, F0383), B (F0357), C (F0368).*

![Figure 15: Episode 5: snow, string lights, BAIT icon, flat desktop](figures/fig_15_ep5_representative.jpg)

***Figure 15.** Episode 5: snow, string lights, BAIT icon, flat desktop. Observed: red/warm right-hand trails on string-light bulbs, BAIT HUD item icon, falling snow/blue haze (LIKELY fog), snow-lit road with headlight cone, flat teal retro desktop. Ep5 gameplay video (tier C) not used for grain/jitter. Source frames F0488, F0390, F0397; quality tier A (F0488), B (F0390, F0397).*

![Figure 16: Episode 6: daylight foliage, dialogue box, mic icon, phone panel, new subtitle font](figures/fig_16_ep6_representative.jpg)

***Figure 16.** Episode 6: daylight foliage, dialogue box, mic icon, phone panel, new subtitle font. Observed: red mic icon, "Name: text" pixel-font dialogue box inside the filter, dense foliage and 4K detail, compact bottom-right phone panel (Messages/NavGo), yellow sans-serif narration (changed from serif). Ep6 community shots carry extra fine noise of unknown cause (SPECULATION). Source frames F0544, F0585, F0581; quality tier B.*

![Figure 17: Cross-episode: colour bleed on bright highlights Ep1-Ep6](figures/fig_17_cross_bleed_highlights.jpg)

***Figure 17.** Cross-episode: colour bleed on bright highlights Ep1-Ep6. In every episode colour trails off to the RIGHT of bright lights, with no left or vertical tail (CONFIRMED in pixels); same one-sided kernel as Ep1 is LIKELY for Ep2-Ep6. Fringe colour varies (SPECULATION why). Source frames F0003, F0099, F0286, F0386, F0488, F0560; quality tier A/B.*

![Figure 18: Cross-episode: title cards and subtitles](figures/fig_18_cross_subtitles_titlecards.jpg)

***Figure 18.** Cross-episode: title cards and subtitles. VCR-style monospace cards on clean black (Ep1-Ep4) vs bold pixel font on grained card (Ep6); yellow serif narration Ep1-Ep5 vs yellow sans-serif Ep6; Ep6 dialogue box. Ep5 subtitle frame is tier C. Source frames F0056, F0145, F0283, F0351, F0584, F0043, F0132, F0270, F0346, F0433, F0581, F0544; quality tier A/B (F0433 C).*

![Figure 19: Cross-episode: phone UI and special screens](figures/fig_19_cross_phone_special_screens.jpg)

***Figure 19.** Cross-episode: phone UI and special screens. macOS-style Messages windows Ep1-Ep5 (signal icon from Ep2, red app/audio in Ep5) vs bottom-right panel in Ep6; EyeNet, retro desktops, FPS minigame, CRT TV. F0447 (tier C) contains a streamer webcam square that is not the game. Source frames F0044, F0102, F0257, F0350, F0447, F0585, F0288, F0289, F0383, F0357, F0397, F0606; quality tier A/B (F0447 C).*

![Figure 20: Cross-episode: NPC close-ups Ep1-Ep6](figures/fig_20_cross_characters.jpg)

***Figure 20.** Cross-episode: NPC close-ups Ep1-Ep6. Low-poly photo-face heads in Ep1-Ep4, smoother Ep5, most detailed Ep6 (visual impressions, LIKELY; the Ep1 character textures also look photo-projected, LIKELY). Source frames F0088, F0190, F0298, F0387, F0486, F0599; quality tier A/B.*

![Figure 21: Cross-episode: environments Ep1-Ep6](figures/fig_21_cross_environments.jpg)

***Figure 21.** Cross-episode: environments Ep1-Ep6. One establishing shot per episode showing the growth in scale/density from one house to a sunny dense suburb; fog from Ep2 on is LIKELY (visual only). F0089 carries an uploader watermark. Source frames F0089, F0198, F0286, F0375, F0396, F0544; quality tier A/B.*

![Figure 22: Settings menus: Ep2 Graphics Settings and Ep4 gamma screen](figures/fig_22_settings_menus_ep2_ep4.jpg)

***Figure 22.** Settings menus: Ep2 Graphics Settings and Ep4 gamma screen. Ep2 page options: quality slider "Ultra", "Texture Full Res", "AA: Off", V Sync, Windowed, Back, with a glitch line through the menu (UI inside the filter, LIKELY); Ep4 gamma slider "Suggested 0.9 - 1.3". Observed only; effect on the pipeline unknown. Source frames F0177, F0368; quality tier B (F0177), C (F0368).*

![Figure 29: Ultrawide: native 32:9 (Ep4) and 21:9 (Ep1) renders](figures/fig_29_ultrawide_32x9_21x9.jpg)

***Figure 29.** Ultrawide: native 32:9 (Ep4) and 21:9 (Ep1) renders. Hor+ native renders with straight lines and the filter intact (240-row grid, bleed ghosts) at 5120x1440 and 3440x1440; no UI-crop check possible. Source frames F0386, F0384, F0086; quality tier A.*

![Figure 30: Colour statistics and vignette test](figures/fig_30_colour_stats_vignette_test.jpg)

***Figure 30.** Colour statistics and vignette test. Very dark in every episode (median mean luma 23-40), blacks not lifted, no episode-wide grade; no common radial vignette (corner/centre ratios are content-driven; Ep4/Ep5 undeterminable). Quality tier A/B.*

**What stays constant from Episode 1 to Episode 6** (the signature): right-only colour bleed with luma ghost edges; faint brighten-only block grain on a 240-row grid (refresh every frame measured in Episodes 1, 2, 3 and 6); sub-pixel row jitter (Episodes 1–5; Episode 6 [L]); a full-resolution image with no screen-level pixelation; no scanlines, lens distortion, depth of field or motion blur found; very dark exposure (per-episode median of mean luma 23–40 of 255); crisp narration subtitles, prompts and phone drawn on top of the filter; no camcorder HUD in normal play. Menu UI inside the filter is seen in Episodes 1–4; no menu frames exist for 5 and 6. [C px] for the appearance; that later episodes use the same asset and settings as Episode 1 is [L], with one detail that does not match exactly: at 4K, Episodes 4–6 measure 426.6–426.7 grain columns per screen width (square cells), where the Episode 1 code would give 426. (FX§4.1; FU§1)

**What changes:** scale and openness of environments (from Episode 2), driving and headlights (2), in-filter pixel-font dialogue and a mic meter (2), an in-game graphics menu (2), a flashlight (3), diegetic retro screens (3, 4), gamma calibration and native ultrawide (4), smoother characters (5, [L]), daylight, dense foliage, detailed heads ([L]) and a redesigned UI (6). The developer's store text says "photo-realistic graphics" for Episodes 1–5 and drops the phrase for Episode 6. [C px] / [C] store text. (FX§4.2; P§5)

**On "deliberate screen tearing".** One review of Episode 4 describes deliberate tearing. A detector that can see a tear drawn into the image found none in 11,957 frame pairs across Episodes 2–6 (a synthetic control was caught 1,998 times in 2,000). What the frames do show is the row jitter and the bleed's ghost edges, and tape-noise lines in menus. Monitor tearing from an uncapped frame rate cannot appear in a screen recording, so it is neither confirmed nor excluded. The claim stays [S]. (FU§2)

**Caveats that limit this table.** Episode 5 gameplay footage is a 2.5–3.7 Mbps stream with a webcam inset. The chromatic-aberration detector missed the known Episode 1 case, so "not detected" is not "absent". Vignette, bloom extent and colour casts depend on which scenes the sample contains. No menu frames exist for Episodes 5 and 6, and no options-page frames for Episodes 3 and 4. No frames with settings toggled (low vs high, effect on vs off) were found for any episode. (FX§7)

---

## 10. Recreation guide

**What this guide is.** A procedure to rebuild the Episode 1 look in a fresh Unity project, using the values read from the Episode 1 files, plus optional modules observed in later episodes. Two things to know before relying on it:

- **The shader and C# code in Appendix A has not been compiled or run in Unity** (no Unity in the research environment; installing a stand-alone shader compiler for a syntax check was not permitted). What was verified is the maths: a Python reference of the same algorithm was compared against the game's own disassembled shaders run in an emulator (10.9). The Unity code is a line-by-line transcription of that reference. A reviewer read it against Unity's APIs and it was revised afterwards; that is review, not a compile.
- **File-level facts are Episode 1 only.** Following this guide reproduces Episode 1. The pixel signature (bleed, grain, jitter) was measured in all six episodes, so that part transfers; lighting, cameras and UI of later episodes are known from frames only.

How close the result gets also depends on scene content, which this guide can only describe statistically.

### 10.1 Two routes

| Route | What you do | Fidelity |
|---|---|---|
| **A. Same parts as the game** | Built-in pipeline + Post Processing v2 + the two third-party packages Episode 1 uses ("VHS Pro" and "Camera Filter Pack"), configured with the values in 10.5 | highest, by construction. The exact package versions in the 2021 build are unknown, and that the store products are the same ones is [L] (class and menu names match). |
| **B. From scratch** | Built-in pipeline + Post Processing v2 + the `FtfRecipeLook` script and shader from Appendix A | the Python reference of this code matches the emulated original (10.9); the HLSL and C# are transcriptions of it, not compiled or executed. Constants (YIQ basis, 22 tap weights) were measured from the original shader by emulation. |

A URP variant of route B is included (10.8); it will not match as closely.

### 10.2 Project setup

| Step | Where in Unity | Episode 1 value | Label |
|---|---|---|---|
| 1 | Unity version | 2018.4.14f1 originally. Any version that still offers the Built-in pipeline and the Post Processing package should work. In 2018.4, set Player > Scripting Runtime Version to ".NET 4.x Equivalent" | original [C]; newer versions [L] |
| 2 | Graphics > Scriptable Render Pipeline Settings | none (Built-in) | [C] |
| 3 | Player > Other Settings > Color Space | **Gamma** | [C] |
| 4 | Graphics > Tier Settings > Rendering Path | Forward. On each camera: Rendering Path "Use Graphics Settings" | [C] |
| 5 | Camera | HDR on, MSAA allowed, Clear Flags Skybox, near 0.1, far 1000 | [C] |
| 6 | Quality (top level) | Pixel Light Count 4; Anisotropic Textures Forced On; Anti Aliasing 2x Multi Sampling; Soft Particles on; Realtime Reflection Probes on; Shadows Hard and Soft; Shadow Resolution High; Shadow Projection Stable Fit; Shadow Distance 150; Shadow Cascades Four; Shadowmask Mode Distance Shadowmask; V Sync Count Don't Sync. From Unity 2019.3 the stock levels have other names and defaults, so set these explicitly | [C] |
| 7 | Lighting > Other Settings > Fog | off | [C] |
| 8 | Package Manager | install **Post Processing** (`com.unity.postprocessing`) | [C] package; version not recoverable |
| 9 | Resolution | Episode 1 relies on Unity's launcher dialog, which was removed in Unity 2019.3; in newer versions start at native resolution or add your own option | [C] original |

If you must work in Linear colour space, the Appendix A shaders convert to gamma-encoded values before the VHS passes and back after the gain; lighting values below were authored for Gamma space and will not carry over one-to-one. [L]

### 10.3 Scene and lighting

1. **Geometry and flags.** Simple modular architecture (Episode 1 pieces have a median of 56–86 triangles). Mark world meshes Static: at least *Lightmap Static* (called *Contribute GI* from Unity 2019.2) and *Batching Static*. Enable *Generate Lightmap UVs* in the import settings of every model without a second UV set. No LODs. [C] for the result (static batching, UV2 on 318 meshes); the editor flags themselves are not stored in a build [L]
2. **Materials.** Unity Standard (metallic workflow) everywhere; albedo + normal on most, metallic/occlusion maps where available; smoothness around the default 0.5. [C]
3. **Textures.** 1024² and 2048² photo-derived textures, **bilinear with mipmaps**, DXT1/DXT5, default import settings. Do not lower them or switch to point filtering; the softness comes later. [C]
4. **Ambient.** Lighting > Environment > Environment Lighting Source **Color**. Episode 1 stores colour (0.096, 0.098, 0.100) with an intensity multiplier of 1.65, and the baked probes show the multiplier was in effect. The editor shows the multiplier only for the Skybox source [L], so enter the product directly: **(0.158, 0.162, 0.165)**. [C] values
5. **Baked fill.** ~30 white Area lights (Baked only), intensity 0.2, size 1.2 × 0.75–1.72 m, at windows and ceilings. [C]
6. **Practical lamps.** ~20 Point lights, Mode **Mixed**, colour (0.91, 0.55, 0.35), intensity 1, range 3.2–4.6 m, soft shadows. Keep at most four Mixed lights overlapping at any point: in Shadowmask mode Unity silently bakes the excess ones (check with the Scene view's Light Overlap mode). With Pixel Light Count 4, only the four most important lights per object are per-pixel and shadowed. Values [C]; the two limits are engine behaviour [L]
7. **Sun/moon.** One Directional light, intensity 0.48, Mode **Realtime**, soft shadows, tinted to the sky: dull red (0.49, 0.18, 0.16) at dusk, cold blue (0.14, 0.25, 0.34) at night. [C]
8. **Lightmapping.** Lighting > Mixed Lighting: Baked Global Illumination on, Lighting Mode **Shadowmask**. Realtime Global Illumination off. Lightmapping Settings: Directional Mode **Directional**, Lightmap Size **512**, Lightmap Resolution **10** texels per unit (Episode 1 measures 9.4 texels/m on average). The coarse, blotchy bake is part of the look. [C] for the resulting data; which lightmapper and sample counts were used is not recoverable, and baked brightness differs between lightmappers
9. **Probes.** A light-probe group through the walkable space (Episode 1: 251 probes). Three baked reflection probes at 128² for the interior (box projection off) and one large box-projected exterior probe. [C]; the exterior probe's refresh mode is [L] realtime-on-awake
10. **Emissives.** Lamp shades and screens as emissive Standard materials at 1.0–1.2, with the material's Global Illumination set to Baked so they reach the lightmap. Bloom (threshold 1.0, soft knee 0.5) starts to pick up values from about 0.5 and passes everything above 1.5 in full, so emitters at 1.0 glow a little and the 1.2 lamp material glows most. Values [C]; bloom behaviour from the PPv2 code [C]; on-screen strength [S]
11. **Night version.** Duplicate the scene, deactivate the 20 Mixed lamps, switch sky and sun colour, keep the directional light Realtime, and **re-bake**. With no Mixed light enabled, no shadowmask is written, as in Episode 1. Raise the final gain from 1.3 to 2.0 (10.5). Data [C]; re-bake reading [L]
12. **Sky.** A dusk and a night skybox; the sky is mostly seen through windows. [C]
13. **No flashlight, no fog** in Episode 1. Later episodes: 10.10.

### 10.4 Characters, camera, controller

- **Characters:** 500–1,500 triangles, humanoid rig with ≤65 bones, one 1024² diffuse texture (Episode 1's look photo-projected [L]), **Legacy Shaders/Diffuse**, not lightmapped, lit by probes; Mixamo-style 30 fps clips with normal interpolation; no facial animation. [C]
- **Field of view:** walking 60° (65° while sprinting, eased in over 0.75 s); seated 55.4°; bed 60°; menu 47.3°. Hold-to-zoom targets 40°/30°/25° with `fov = Lerp(fov, target, 5·dt)`. [C]
- **Head bob** (Episode 1 uses the First Person All-in-One controller; values at 1.5 m/s walking): vertical bounce 3.6 cm at 1.38 Hz (once per step); lateral sway 5 cm (3 cm in the night scene) and 0.25° roll at 0.69 Hz; sprint 2 m/s gives 1.67 Hz / 0.83 Hz. No idle sway. [C] code and values; realised speeds [L]
- **One rig per viewpoint:** give each seat/bed/walking view its own camera with its own effect components, keep only one active (Episode 1 tags all of them MainCamera and uses `SetActive`), and switch behind a 1 s fade-out, 0.5 s hold, 1 s fade-in. [C]

### 10.5 Post stack

**Post Processing v2 setup** (the values are [C]; the editor steps are how the package works):

1. Create a user layer for volumes (Episode 1 uses layer 13, named "pps").
2. Add a **Post-process Layer** component to each gameplay camera: Trigger = the camera's transform; Layer = the volume layer (the default "Nothing" renders nothing); Anti-aliasing = No Anti-aliasing; Stop NaN Propagation on; **Directly to Camera Target off** (if it is on, PPv2 writes to the back buffer and the image-effect scripts below no longer run after it).
3. Create a GameObject on the volume layer with a **Post-process Volume**, Is Global ticked, and a new profile.
4. Add these two effects to the profile:

| Effect | Values |
|---|---|
| Ambient Occlusion | Mode Scalable Ambient Obscurance, Intensity 0.47, Radius 0.25, Quality Medium |
| Bloom | Intensity 3.26, Threshold 1.0, Soft Knee 0.5, Diffusion 7, no dirt texture |
| everything else | not added (no colour grading, vignette, grain, chromatic aberration, DoF, motion blur) |

5. Do not put a Post-process Layer on the menu camera.

**Then the image-effect scripts.** Their order in the camera's inspector, top to bottom, is the order they run in (use Move Up / Move Down; the Script Execution Order setting does not affect it). PPv2 runs before them regardless.

| Order | Route A component | Route B (`FtfRecipeLook`) field | Value |
|---|---|---|---|
| 1 | VHS Pro: Film Grain **on** | `grain`, `noiseLines` | 0.016 (0.020 on the lit-scene walking camera), 240 lines |
| 1 | VHS Pro: horizontal jitter | `jitterPx` | 0.5 |
| 1 | VHS Pro: stretch | `tears` | on |
| 1 | VHS Pro: bleed, "old three phase" mode | `bleedPx` | 2.0 |
| 1 | VHS Pro: screen lines | – | **0** (native). In the 2021 build the component's code default is 240, which would pixelate the picture |
| 1 | VHS Pro: scanlines, vignette, fisheye, twitch, feedback, tape/line/signal noise | – | **off** in gameplay. In the 2021 build fisheye and the noise layers default to on, so switch them off explicitly |
| 2 | Camera Filter Pack "Blur – BlurHole" (bed only) | `blurHole` | size 16, radius 0.32, spot size 1.48, inside 0.39 |
| 3 | Camera Filter Pack "Color – Chromatic Plus" (seated and bed only) | `cornerCA` | offset 0.005, smooth 0.26, size 0.8 (seated) or 0.658 (bed) |
| 4 | Camera Filter Pack "Distortion – Dream" (bed only) | `dreamWarp` | 1.5 |
| last | Camera Filter Pack "Color – Bright/Contrast/Saturation" | `brightness` | **1.3** lit scene, **2.0** dark scene; contrast 1, saturation 1 |

Route A component defaults are those of the 2021 build's decompiled code [C]; a current store version may differ.

**Route B presets** (`state` field): WalkingLit (grain 0.020, ×1.3), WalkingDark (×2.0), SeatedLit (corner CA 0.8, ×1.3), SeatedDarkNoGain (corner CA, no gain, as on Episode 1's night sofa and desk cameras), DrowsyBedLit / DrowsyBedDark (blur + CA 0.658 + dream, ×1.3 / ×2.0), AwakeBed (extras off), Menu (grain 0.033, bleed 2.5, ×1.36), Custom (edit freely). Assign the shader `Hidden/FtfRecipe/Look` to the component's `shader` field; a player build strips shaders that nothing references.

**Menu camera:** no PPv2; VHS with grain 0.033, bleed 2.5 and tape noise, line noise, signal noise and floating lines on; gain 1.36. Route B does not implement the menu noise layers.

**Death/jumpscare state** (route A only; outline in R§4g): switch on at once a dark-weighted grain before VHS, depth-masked ghost and distortion, a radial zoom blur, the dream warp at 1.0 and a 382 × 576 downsample-with-tracking-noise pass, plus a red-orange spot light, and freeze the camera.

### 10.6 UI

1. Put narration subtitles, prompts, crosshair, notification and phone on **Screen Space – Overlay** canvases. Canvas Scaler: Scale With Screen Size; 800 × 600 reference with Match = 0 (width) for subtitles, crosshair and intro; 1024 × 768 with Match 0.956 for the phone; 1024 × 768 in Expand mode for the notification. They are drawn after the image effects and stay crisp. [C]
2. Put the **main menu** on a **Screen Space – Camera** canvas: Render Camera = the menu camera, Plane Distance just beyond its near plane (Episode 1: 0.34 with near 0.3) so scene geometry cannot cover it. It is then smeared with the picture. [C]
3. Subtitles: TextMesh Pro, a serif face (Episode 1 uses Jenriv Regular), colour #F4E352, no outline, no shadow, no backing box, TMP font size about 37 px at 1920 wide, shown and hidden instantly. [C]
4. Title/date cards: VCR OSD Mono, white on full black, typed at 0.05 s per character. [C]
5. Body UI font: Inter. Phone: macOS-Messages-style draggable windows with iMessage-style bubbles (#0980FF sent, #F3F3F3 received). [C]
6. No REC dot, timecode or battery overlay. [C]

### 10.7 Resolution

The original bleed, jitter and tears are defined in **screen pixels**; the grain is fixed at **240 rows of the screen**. The game therefore looks cleaner at 1440p or 4K than at 1080p, while its grain keeps the same screen-relative size and stands out more against the sharper picture. To match the shipped game, keep it that way (`scaleBleedWithResolution = false`). This is what Episode 1 does [C] and what the Episode 6 4K measurement suggests for later episodes [L].

To get the proportions of 1080p footage at any output size instead (design advice, not something the game does): either scale the bleed with `scaleBleedWithResolution` (implemented; jitter, tear height and blur stride would have to be scaled by hand, and above ~1.5× the 2-px comb becomes a coarser comb unless the tap table is resampled), or run the VHS passes in a 1080-row intermediate texture and upscale the result.

### 10.8 URP variant

Appendix A contains a `ScriptableRendererFeature` for Unity 6000.0 / URP 17 (RenderGraph API) that inserts the VHS passes and the gain after URP's own post-processing. It will not look the same as route B without further tuning. Steps and differences:

1. Add the feature to the Universal Renderer Data asset and **assign the shader** `Hidden/FtfRecipe/LookURP` in its settings.
2. Keep Render Graph enabled (Graphics > Render Graph > Compatibility Mode off), or the pass is never called.
3. Enable Post Processing on the camera and add a Volume with Bloom. URP's Bloom intensity is a linear multiplier, while PPv2 maps its 3.26 to a gain of 0.254; use **Intensity ≈ 0.25**, Threshold 1.0.
4. Add the Screen Space Ambient Occlusion feature with **After Opaque** on (the equivalent of PPv2's forward AO), downsampled, radius 0.25, low intensity (about 0.5).
5. Render Scale 1 and no upscaling; otherwise the pixel-defined parameters are in render pixels.
6. The corner chromatic aberration, peripheral blur and dream warp passes are not ported.

The API names used were judged correct for Unity 6000.0 by the reviewer; newer 6.x versions may raise obsolete-API warnings for the texture-descriptor fields. URP projects are Linear, so the shader does the look on gamma-encoded values internally. Everything in this subsection is [S] until compiled and compared.

### 10.9 How the from-scratch code was checked

The comparison is between a Python reference of the recipe and the game's original shaders run in an emulator. It validates the maths, not the Unity files.

| Test (Python reference vs emulated original shaders) | Result |
|---|---|
| Bleed pass: step edges, 1-px lines, colour bars, bleed 2.5, a real Episode 1 texture | max error ≤0.13/255, RMSE ≤0.037/255 |
| Tap weights | match the 22 weight vectors in the disassembly to 4e-5 |
| Full chain without grain (bleed 2.0, gain 1.3, 8-bit store) | with stretch-band rows and "parity-flip" rows masked: max 1–2 levels, 95–97 % identical values. Unmasked: max 14–18 levels on the ≈5 % of rows where the original's float32 "every other row" test picks the opposite row; 94.5–95.2 % identical |
| Grain statistics | mean 0.0039 vs 0.0040, max 0.0159 vs 0.0160, tint G/R 0.968 vs 0.956, B/R 0.634 vs 0.621, 240-line peak in both |
| Stretch bands | 87 % of frames / 0.52 % of rows vs 90 % / 0.52 % |
| Corner chromatic aberration, dream warp | max 0.011/255, 0.028/255 |
| Peripheral grid blur | **not validated** (transcribed from the disassembly; the emulator could not run that shader) |
| HLSL and C# files; the C# stretch-band and jitter generators (which use a different hash from the Python reference); sampler and wrap-mode assumptions | **not validated** (not compiled, not executed) |

Differences by design: the grain uses a different hash (same statistics), the stretch bands use a different generator calibrated to the same rates, and the jitter uses a per-frame hash instead of `sin(13000·t)`. An independent reviewer re-ran the validation script and got identical output. Source: R§4h, `evidence/frames/analysis/recipe/`, `report/review_B.md`.

### 10.10 Optional modules from later episodes

Seen in frames only; how they are built in the games is unknown. Suggestions, not findings.

| Module | Seen in | Suggested build |
|---|---|---|
| Handheld flashlight with a hard circular beam and a torch model at lower left | Ep 3–5 | realtime Spot light on the camera with a hard-rimmed cookie; rendered before the VHS chain so the beam edge is smeared |
| Distance haze | Ep 2, 5, 6 | scene fog matched to the sky colour, before VHS |
| Pixel-font NPC dialogue that carries the bleed | Ep 2–6 | a Screen Space – Camera canvas (Render Camera set, plane just beyond the near plane) so it is inside the filter; narration stays on an overlay canvas. Bloom affects such a canvas, AO does not |
| Mic-level meter, item icons, progress bars | Ep 2–5 | overlay UI |
| Diegetic retro screens (flat desktop; curved CRT in Ep 4) | Ep 3–5 | render the desktop to a texture and show it on a bezel mesh; the main VHS pass applies on top. Gameplay itself has no CRT curvature |
| Gamma calibration | Ep 4 | expose a gamma exponent applied after the gain (`pow(saturate(c·gain), 1/γ)`; the `gamma` field in route B) |
| Graphics settings | Ep 2 onward | quality level, texture resolution, AA, V-Sync, windowed |

### 10.11 What not to add

If the goal is fidelity to Episode 1, leave these out. Each is absent in the Episode 1 files and, where it could be measured, was not found in the sampled frames of the later episodes: vertex snapping, affine texture warping, point-filtered world textures, palette or ordered dithering, a low-resolution render target or screen pixelation, scanlines, vignette, LUT or colour grading, depth of field, motion blur, lens/barrel distortion, full-screen symmetric chromatic aberration, a camcorder HUD, constant tape noise or tracking bars in gameplay. One exception in the frames: the retro FPS minigame inside Episode 4 uses blocky textures on its gun model as an in-minigame art choice. The colour fringes people notice are the one-sided bleed, and the "low resolution" impression is the 240-row grain plus horizontal smear.

### 10.12 Checking your result against the game

1. On a dark flat area, the row-difference spectrum should peak at 240 cycles per screen height.
2. Bright vertical edges should trail colour to the **right only**, visibly for roughly 20–40 px at 1080p, with a faint ghost edge about 11–15 px out; horizontal structures stay sharp in the vertical.
3. Overlay text must show no colour trail; menu text must.
4. Mean luma (Episode 1 footage): evening scene walking or on the sofa ≈ 23–24 of 255; night scene walking ≈ 12.5; menu ≈ 23; with true blacks.
5. No periodic scanline pattern, no radial darkening.

Reference measurements: F1§B.

---

## 11. Annotated screenshots and frame-capture images

No RenderDoc capture exists (the game could not be run). The figures are public frames with callouts, measurement plots, exported game assets and two diagrams. All are in `evidence/frames/annotated/` (copies used by this report: `report/figures/`); each image carries its source frame ids, source type and quality tier, and says where an inset is magnified or contrast-stretched. Full captions: `evidence/frames/annotated/figures.md`. Figures 2, 7, 14, 27 and 28 were regenerated after the review.

| Fig | File | Shows | Supports |
|---|---|---|---|
| 1 | [`fig_01_ep1_walking_signature.jpg`](figures/fig_01_ep1_walking_signature.jpg) | Ep 1 walking frame: right-side bleed on lamps, stretched grain inset, crisp crosshair | §4 |
| 2 | [`fig_02_ep1_seated_corner_ca.jpg`](figures/fig_02_ep1_seated_corner_ca.jpg) | Ep 1 seated camera: corner fringe vs centre | §4.1 |
| 3 | [`fig_03_ep1_bed_drowsy_periphery.jpg`](figures/fig_03_ep1_bed_drowsy_periphery.jpg) | Ep 1 bed camera stack | §4.2 |
| 4 | [`fig_04_ep1_scene1_vs_dark.jpg`](figures/fig_04_ep1_scene1_vs_dark.jpg) | Evening vs night scene with measured luma and colour cast | §7 |
| 5 | [`fig_05_ep1_menu_vs_overlay_text.jpg`](figures/fig_05_ep1_menu_vs_overlay_text.jpg) | Menu text inside the filter vs crisp overlay subtitle | §8.2 |
| 6 | [`fig_06_ep1_jumpscare_vs_normal.jpg`](figures/fig_06_ep1_jumpscare_vs_normal.jpg) | Death stack frame (382 × 576 pass) vs normal frame | §4.2 |
| 7 | [`fig_07_ep1_ui_sheet.jpg`](figures/fig_07_ep1_ui_sheet.jpg) | Notification, phone, time caption, subtitle, prompt with fonts and colours | §8.2 |
| 8 | [`fig_08_ep1_bleed_painting_kernels.jpg`](figures/fig_08_ep1_bleed_painting_kernels.jpg) | Clean texture vs emulated chain vs real screenshot; fitted kernels | §4.3 |
| 9 | [`fig_09_ep1_grain_grid_240.jpg`](figures/fig_09_ep1_grain_grid_240.jpg) | 240-row grain grid across screen heights; stretched grain crop | §4.3 |
| 10 | [`fig_10_ep1_edge_profiles_3d_vs_ui.jpg`](figures/fig_10_ep1_edge_profiles_3d_vs_ui.jpg) | Edge profiles: 3D image vs overlay UI | §4.3 |
| 11 | [`fig_11_ep1_representative.jpg`](figures/fig_11_ep1_representative.jpg) | Annotated representative frame, Episode 1 | §9 |
| 12 | [`fig_12_ep2_representative.jpg`](figures/fig_12_ep2_representative.jpg) | Annotated representative frame, Episode 2 | §9 |
| 13 | [`fig_13_ep3_representative.jpg`](figures/fig_13_ep3_representative.jpg) | Annotated representative frame, Episode 3 | §9 |
| 14 | [`fig_14_ep4_representative.jpg`](figures/fig_14_ep4_representative.jpg) | Annotated representative frame, Episode 4 (incl. CRT desktop, minigame, gamma screen) | §9 |
| 15 | [`fig_15_ep5_representative.jpg`](figures/fig_15_ep5_representative.jpg) | Annotated representative frame, Episode 5 | §9 |
| 16 | [`fig_16_ep6_representative.jpg`](figures/fig_16_ep6_representative.jpg) | Annotated representative frame, Episode 6 | §9 |
| 17 | [`fig_17_cross_bleed_highlights.jpg`](figures/fig_17_cross_bleed_highlights.jpg) | Right-hand colour trails in all six episodes | §9 |
| 18 | [`fig_18_cross_subtitles_titlecards.jpg`](figures/fig_18_cross_subtitles_titlecards.jpg) | Subtitle and title-card styles per episode | §9 |
| 19 | [`fig_19_cross_phone_special_screens.jpg`](figures/fig_19_cross_phone_special_screens.jpg) | Phone UI and diegetic screens per episode | §9 |
| 20 | [`fig_20_cross_characters.jpg`](figures/fig_20_cross_characters.jpg) | Character close-ups Ep 1–6 | §9 |
| 21 | [`fig_21_cross_environments.jpg`](figures/fig_21_cross_environments.jpg) | One establishing shot per episode | §9 |
| 22 | [`fig_22_settings_menus_ep2_ep4.jpg`](figures/fig_22_settings_menus_ep2_ep4.jpg) | Ep 2 Graphics Settings page; Ep 4 gamma screen | §9 |
| 23 | [`fig_23_lightmaps_level1_vs_level2.jpg`](figures/fig_23_lightmaps_level1_vs_level2.jpg) | Lightmap pages, evening vs night, 6× exposure | §7 |
| 24 | [`fig_24_ep1_characters_and_skies.jpg`](figures/fig_24_ep1_characters_and_skies.jpg) | Character textures and sky faces | §6 |
| 25 | [`fig_25_ep1_texture_sheet.jpg`](figures/fig_25_ep1_texture_sheet.jpg) | 68 sampled textures | §6.1 |
| 26 | [`fig_26_ep1_ui_sprites.jpg`](figures/fig_26_ep1_ui_sprites.jpg) | UI sprites incl. the 14 × 14 icon | §8.2 |
| 27 | [`fig_27_ep1_frame_pipeline_diagram.jpg`](figures/fig_27_ep1_frame_pipeline_diagram.jpg) | Pipeline diagram with resolution and confidence per stage | §3 |
| 28 | [`fig_28_ep1_per_camera_chains.jpg`](figures/fig_28_ep1_per_camera_chains.jpg) | Effect chain per camera state | §4.2 |
| 29 | [`fig_29_ultrawide_32x9_21x9.jpg`](figures/fig_29_ultrawide_32x9_21x9.jpg) | Native 32:9 and 21:9 renders | §9 |
| 30 | [`fig_30_colour_stats_vignette_test.jpg`](figures/fig_30_colour_stats_vignette_test.jpg) | Exposure statistics and vignette test | §9 |

Not available: menu/settings frames for Episodes 5 and 6, options pages for Episodes 3 and 4, any low-vs-high or effect-on/off comparison pair, RenderDoc captures, per-pass timings.

---

## 12. Sources, files and tools

### 12.1 Game files

- Episode 1 "Home Alone", official free itch.io build **v1.1.2**, from <https://rayll.itch.io/fears-to-fathom>. The download is named "Fears To Fathom v1.1.2.zip" on itch (listed there as 848 MB; 889,815,771 bytes) and stored locally as `game/ep1_v1.1.2.zip`; files inside are dated 2021-07-11. Unpacked under `game/ep1/`.
- Episodes 2–6: no files (paid; not obtained).

### 12.2 Tools

| Purpose | Tool |
|---|---|
| Asset reading | UnityPy 1.25.4 + TypeTreeGeneratorAPI 0.0.10 (Python); scripts in `tools/files/` |
| Decompilation | .NET SDK 8.0.428, ilspycmd 8.2.0.7535 |
| Shader bytecode | a DXBC parser/disassembler written for this project (`tools/code/dxbc.py`) and an emulator that runs the disassembled shaders on images (`evidence/code/analysis/dxbc_emu.py`) |
| Frames | ffmpeg/ffprobe, Pillow, numpy, OpenCV; scripts in `evidence/frames/analysis/` and `tools/frames/` |
| Not used | AssetRipper, AssetStudio, UABEA (not needed); RenderDoc, wine (could not be installed) |

### 12.3 Frame sources (608 frames, 17 videos; `evidence/frames/sources.md`, `evidence/frames/captures_log.csv`)

- Steam store screenshots and trailers for all six apps (store.steampowered.com; appids 1671340, 1763050, 2120900, 2506160, 2961530, 4121170).
- Steam community screenshots (steamcommunity.com, the screenshots hub of each app), 14–16 per episode.
- Gameplay recordings from archive.org uploads: longplays for Episodes 1–4, a stream recording for Episode 5 (2.5–3.7 Mbps AV1, webcam inset), a 4K60 recording for Episode 6.

### 12.4 Public sources (`evidence/public/`; 142 link rows in three CSV files)

Primary: Steam store pages and news feeds of the six apps; the developer's itch.io pages and devlog (https://rayll.itch.io/); Steam discussion boards of the six apps (1,198 topics listed), including the player-posted engine log at <https://steamcommunity.com/app/1671340/discussions/0/3051734893988644683/> (local copy: `evidence/public/raw/logs/thread_1671340_3051734893988644683.txt`). Secondary: Wikipedia, Kotaku, Inverse, IGN India (article), Indie Hive, GameGrin, TapTap, Adventure Gamers, Toasty & Crispy, an Unreal Engine forum thread. The itch pages of Episodes 2–5 were read live on 2026-12-01 and are not archived in the evidence folder.

**Could not be read** (blocked or bot-checked; not circumvented): SteamDB, PCGamingWiki, GitHub (incl. the Episode 6 "no VHS" mod repository), Reddit, Fandom, Sportskeeda (developer Q&A), Destructoid, YouTube (incl. an IGN India interview video). Steam board search throttled after ~160 queries.

### 12.5 Evidence map

| Key used in this report | File |
|---|---|
| A | `evidence/files/findings_assets.md` (+ `interpretation.md`, `catalogs/verification.md`, `followup_reflection_probes.md`, `followup_phone_ui.md`, `followup_occlusion.md`) |
| K | `evidence/code/findings_code.md` (+ `shader_analysis.md`, `scripts_analysis.md`, `effect_chain_per_camera.md`, `followup_dither.md`) |
| F1 | `evidence/frames/frame_breakdowns_ep1.md` |
| FX | `evidence/frames/episode_comparison.md` |
| FU | `evidence/frames/followup_crosscheck.md` |
| R | `evidence/frames/recipe.md` |
| P | `evidence/public/findings_public.md` (+ `credibility.md`, `claims.md`, `dev_statements.md`) |
| X | `report/crosscheck.md` |

---

## Conflicts between sources and the call made on each

| # | Conflict | Sources | Call | Why |
|---|---|---|---|---|
| 1 | "Photo-realistic graphics" vs "PS1-era retro" | developer's store text (Ep 1–5) vs press and players | Neither is a technical description. Report both as statements; describe the image from files and frames | Episode 1 files show PBR content under a VHS filter: not PS1 techniques, not photorealism |
| 2 | "Low-poly, low-res" vs asset statistics | common description vs Ep 1 files | Trust the files | 481 bilinear world textures at 512–2048 px; full-resolution rendering; only the two characters are low-poly |
| 3 | Night scene "cold blue" vs "near neutral" | Ep 1 files (blue directional light and sky) vs measured frames (R/B 1.12 in one sample, 1.08–1.26 in another) | Both true; say "blue key light and sky, dark neutral-grey interior" | Interiors get almost no directional light; ambient and lightmaps are neutral |
| 4 | Horror effects "enabled" on the night walking camera | scene file (saved state) vs code | Trust the code | A script disables them at scene load and re-enables them only at the jumpscare |
| 5 | "240 lines" = low resolution | setting name vs shader code | Trust the code | 240 sizes only the grain texture; the screen-lines setting is 0 (native) |
| 6 | Shader count 350 vs 388 | two extraction passes | Both correct | 350 in the game's own files; 388 including Unity's built-in resources |
| 7 | Grain texture 427 vs 426 px wide (Episode 1) | two analysts | 426 at 16:9 | integer truncation in the script (`(int)(240·w/h)`) |
| 8 | Grain columns: 426 (Ep 1 code) vs 426.6–426.7 measured at 4K in Ep 4–6 | Ep 1 code vs frames | Unresolved; reported as an open detail | square 9.00 px cells at 4K; the difference may mean later episodes size the grain differently |
| 9 | Emissive materials 33 / 9 / 7 | catalogue, code notes, verification | 7 | only 7 have the emission keyword on *and* a non-black colour |
| 10 | "The Post Processing Stack makes the VHS filter" | player claim vs Ep 1 files | Trust the files, for Episode 1 | the stack does only AO, bloom and dither |
| 11 | "A higher quality level gives heavier grain" | player claim (posted on the Ep 2 board, episode not stated) vs Ep 1 files | For Episode 1, trust the files (grain is fixed per camera); for other episodes it cannot be judged | Ep 1 files cannot refute a claim that may be about Ep 2 |
| 12 | Phone UI "iOS" vs "macOS" | asset analyst vs frame analyst | macOS-Messages-style windows with iMessage-style bubbles | frame F0044 and the files show title-bar dots and draggable windows |
| 13 | Episode 6 grain grid "39 of 39 frames" | frame analyst vs cross-checker | Claim holds, count withdrawn | the first detector was not a local test; a documented re-measurement finds the grid in 13 of 14 4K stills |
| 14 | Stretch bands "in 90 % of frames" | emulation vs footage | State the emulated rate as emulated; presence in footage is confirmed | bands were found in real Ep 1 footage, at a rate that depends on content |
| 15 | Chroma tail length (11–43 px in different places) | emulation, kernel fit, threshold metrics | One statement, given in section 4.3: reach 43 px; emulated 90 % point +26 px; visible over ~20–40 px and 90 % within ~11–20 px in Ep 1 frames at 1080p; threshold metric 12–34 px across episodes | different metrics of the same kernel; compression hides the faint end |
| 16 | Grain tint strength | shader maths (B/R 0.63) vs frames (0.93 in full-chroma stills, ~1.0 in chroma-subsampled stills, 0.48–0.68 in temporal video residuals) | Yellowish by construction; strength on screen not established | each frame source distorts chroma differently |
| 17 | "No point-filtered textures" vs blocky gun textures in the Ep 4 minigame | Ep 1 files and world frames vs one minigame clip | Both stand: no blocky world textures; the minigame uses them as its own art style | the frame itself is not pixelated; the finding is by eye |
| 18 | "Deliberate screen tearing" (Ep 4 review) vs no tears in recordings | press vs frame measurement | [S]; no tear effect is drawn into the image | recordings cannot show monitor tearing |
| 19 | Which episode the player-described settings (quality slider, texture scale, V-Sync) belong to | credibility review ("most like Ep 4") vs frame F0177 | Episode 2 has these options (Ep 4 may too) | the Ep 2 settings page is visible in a frame |
| 20 | Scratch Creek release 2025 vs 2026 | a wiki snippet vs Steam | 2026-06-10 | Steam store data and dated developer posts |
| 21 | DirectX 11 vs 12 across episodes | store requirements | A change in stated requirements, not a conflict; only Ep 1's Direct3D 11 is technically confirmed | a requirement line does not prove the renderer |
| 22 | Steam build vs itch build of Episode 1 | footage (menu label v1.7) vs files (v1.1.2) | Same rendering as far as testable [L]; menu content differs | every predicted effect appears in the Steam footage; Steam parameter values cannot be read |
| 23 | Episode 1 version labels: Steam patch notes "v1.3" (2021-07-04) and "v1.1.0" (07-10), itch devlog "v1.1.1", menu "v1.1.2", internal bundle version "1.0" | developer posts vs files | Labels cannot be reconciled; contents can (the itch devlog covers both Steam posts) | the local build shows v1.1.2 in its menu and is dated 2021-07-11 |
| 24 | Exterior reflection probe "Custom" vs raw mode value 1 | first file pass vs re-check | Not custom (no custom cubemap assigned) [C]; realtime-on-awake [L] | the enum numbering decides it and a stale baked cubemap is also present |

Source: X§4, §6; `evidence/public/credibility.md` §D; FU; `evidence/files/followup_reflection_probes.md`; `report/review_A.md`.

---

## 13. Review log

Two independent reviewers (Opus, fresh context: draft and evidence folder only) reviewed the draft of 2026-12-01; a helper (Haiku) checked that every referenced file, frame id, section pointer and link exists. Reviews: `report/review_A.md`, `report/review_A_existence.md`, `report/review_B.md`. The reviewed draft is kept as `report/draft_v1_reviewed.md`. Every issue is listed with its resolution; none was rebutted in full, two in part.

**Reviewer A, evidence and accuracy** (77 primary-level checks: 64 supported, 11 not or partly, 2 not checkable)

| # | Sev. | Issue | Resolution |
|---|---|---|---|
| A1 | critical | Menus "inside the filter" claimed for all six episodes; no menu frames for Ep 5–6 | Fixed: [C px] Ep 1–4 only (summary #6, §9) |
| A2 | critical | Grain "new each frame" claimed for all six; measured in Ep 1, 2, 3, 6 only | Fixed: row split; Ep 4–5 [L] |
| A3 | major | Withdrawn "half-pixel" jitter wording; amplitude claimed for Ep 2–5 | Fixed: "sub-pixel"; amplitude stated for Ep 1 only |
| A4 | major | Emulated bleed lengths labelled as confirmed observations | Fixed: §4.3 separates kernel [C], emulated and measured values |
| A5 | major | "Textures out-resolve the screen" generalised from interior props | Fixed: 1.3–1.9 for interior props, 0.6 scene median; [L] |
| A6 | major | Chroma-trail length given six ways; reach 42 vs 43 px | Fixed: one statement in §4.3, used everywhere; 43 px |
| A7 | major | "Mean luma 23–40" without basis | Fixed: per-episode median; per-scene values in 10.12 |
| A8 | major | "Same asset and settings" omits the 426 vs 426.67 column finding | Fixed: caveat in §9, conflict row 8 |
| A9 | major | Figures 2, 7, 27 carry withdrawn text | Fixed: figures 2, 7, 14, 27, 28 regenerated |
| A10 | major | Reflection probes described as box-projected baked | Fixed after a new file check: three baked interior probes without box projection, one box-projected exterior probe (not custom; realtime [L]) |
| A11 | major | Canvas Scaler values wrong for phone and notification | Fixed after a file re-read (§8.2, 10.6) |
| A12 | major | "Back in bed, awake" camera state dropped | Fixed: row added in §4.2; summary #15 reworded |
| A13 | major | Blocky gun textures in the Ep 4 minigame contradict "no point filtering in all six" | Fixed: caveat in §9 and 10.11, conflict row 17 |
| A14 | major | Grain-vs-quality claim judged beyond its episode | Fixed: conflict rows 10–11 limited to Ep 1 |
| A15 | major | "Up to 20 shadowed lamps" without the 4-pixel-light limit | Fixed: §3 steps 2 and 4 |
| A16 | major | "Only values above 1.0 bloom" wrong and mislabelled | Fixed: soft-knee wording (§7, 10.3) |
| A17 | major | 426 × 240 without the 16:9 basis | Fixed throughout |
| A18 | minor | "Photo-projected faces" [C] vs [L] | Fixed: [L] |
| A19 | minor | "Smoother characters (Ep 5)" under a blanket [C px] | Fixed: [L] |
| A20 | minor | Tape-noise absence in gameplay labelled [C px] | Fixed: presence in menus [C px], absence [L] |
| A21 | minor | Ep 1 bleed cell label; "dark, warm" ignores the neutral night | Fixed |
| A22 | minor | No-HUD / no-vignette statements need the Ep 2 and Ep 4 framing devices | Fixed: summary #7, §8.1, §9 |
| A23 | minor | Below-resolution list omits TV texture and reflection probes | Fixed (§3) |
| A24 | minor | Stretch displacement 1–5 rows; "rare" | Fixed |
| A25 | minor | "283 other shaders on no camera" miscounted | Fixed: 11 placed, two of them never active |
| A26 | minor | Which Film Grain component the script reaches | Fixed: [L] note in §4.2 |
| A27 | minor | Title strings mixed between scenes | Fixed after a file re-read |
| A28 | minor | Rendering-mode counts lack their population | Fixed (§6.3) |
| A29 | minor | Lamp range and wrap counts inconsistent | Fixed |
| A30 | minor | Blue shift is vertical; offsets are full shifts under a mask | Fixed (§4.1) |
| A31 | minor | Missing version-label conflict | Added: conflict row 23 |
| A32 | minor | Missing grain-tint conflict | Added: conflict row 16 |
| A33 | minor | Archive size and name; local copy of the engine log | Fixed (§12.1, §12.4) |
| A34 | minor | Out of scope: "co-op", licence advice, "donationware", "does not pause" | Removed or reworded. Rebutted in part: that other players' bodies are visible (Ep 6) and that effects keep animating behind the phone are visual facts and stay, reworded |
| A35 | minor | Flashlight "from Episode 3" | Fixed: Ep 3–5 |
| A36 | minor | "Grain gets coarser" | Fixed (10.7) |
| A37 | minor | Unity for Ep 2–5 rests on pages not archived | Fixed: claim ids and read date given; noted in §12.4 |

**Reviewer A helper, existence check** (72 file references, 73 section pointers, 3 frame ids, 7 links)

| # | Issue | Resolution |
|---|---|---|
| E1 | Cited archive name does not exist locally | Fixed (§12.1 gives both names) |
| E2 | Engine log cited without a local copy | Fixed: local path given |
| E3 | One link rate-limited on re-check; HTML entities in a URL template; run-on list; empty review log | Fixed: template removed, list split, this log written |

**Reviewer B, technical soundness and recreation**

| # | Sev. | Issue | Resolution |
|---|---|---|---|
| B1 | critical | Appendix A contained no code | Fixed: the five files are printed in Appendix A |
| B2 | major | `Shader.Find` on a hidden shader fails in player builds | Fixed in code (serialized shader reference; URP requires assignment) and in 10.5, 10.8 |
| B3 | major | Head-bob vertical bounce is 1.38 Hz, not 0.69 Hz | Fixed (summary #27, §8.1, 10.4) |
| B4 | major | AO "thickness 1.57" is ignored in this AO mode | Fixed: removed from the guide, explained in §4.1 |
| B5 | major | Bloom threshold statement ignores the soft knee | Fixed (§7, 10.3) |
| B6 | major | MSAA resolve placed after PPv2 | Fixed: moved before the bloom step (§3, fig. 27) |
| B7 | major | Shadowmask role overstated at "Fantastic" | Fixed: Distance Shadowmask wording (§3, §7) |
| B8 | major | Directional light mode missing | Fixed: Realtime (§7, 10.3) |
| B9 | major | Ambient ×1.65 cannot be entered with a Color source | Fixed: premultiplied colour (10.3) |
| B10 | major | PPv2 setup steps missing | Fixed: five steps in 10.5 |
| B11 | major | Four-Mixed-light overlap limit not mentioned | Fixed (10.3) |
| B12 | major | Lightmap UVs and static flags missing | Fixed (10.3) |
| B13 | major | "Row snap … no loss" inaccurate | Fixed (§3) |
| B14 | major | URP: bloom mapping, AO mode, stacking, setup | Fixed in 10.8 and in the feature code |
| B15 | major | Presets incomplete and overriding manual edits | Fixed in code (nine states incl. Custom) |
| B16 | major | Self-check luma target fails a correct night rebuild | Fixed: per-scene targets (10.12) |
| B17 | major | "Numerically matches" overstates what was validated | Fixed: 10.1, 10.9 and summary #36 say what was and was not validated, incl. the unmasked figures |
| B18 | minor | C# 7 local function | Fixed in code; runtime note in 10.2 |
| B19 | minor | Wrap mode not pinned | Fixed in code |
| B20 | minor | `#pragma target` missing on most passes | Fixed in both shaders |
| B21 | minor | URP material leak | Fixed in code |
| B22 | minor | Gamma calibration should be a curve | Fixed: `gamma` field and 10.10 |
| B23 | minor | Resolution advice exceeds the code; grain wording | Fixed (10.7) |
| B24 | minor | Reach and trail figures disagree | Fixed (as A6) |
| B25 | minor | "Rare" stretch bands | Fixed |
| B26 | minor | Texel-per-pixel arithmetic | Fixed (as A5) |
| B27 | minor | Lens-flare order unlabelled; "differ only after step 13" | Fixed: [S]; sentence corrected |
| B28 | minor | Summary should say the check ran through a Python reference | Fixed |
| B29 | minor | Shadow-casting lamp count | Fixed (as A15) |
| B30 | minor | Material-mode denominators | Fixed (as A28) |
| B31 | minor | Subtitle "37 px tall" is the font size | Fixed |
| B32 | minor | Quality-level names in newer Unity; anisotropic setting | Fixed (10.2) |
| B33 | minor | In-filter canvas needs Render Camera and plane distance | Fixed (10.6, 10.10) |
| B34 | minor | URP API names judged correct; soften "expect compile errors" | Accepted in part: 10.8 reports the reviewer's judgment, but the whole URP path stays [S] because nothing was compiled |

**What the review changed, in short.** Two claims were narrowed from "all six episodes" to the episodes actually measured. The bleed size is now stated one way. The pipeline order (MSAA resolve), the shadowmask description, the head-bob frequency, the bloom threshold behaviour, the reflection probes and the canvas scalers were corrected, three of them after new file checks. The recreation guide gained the missing editor steps and its code was revised and printed in full. Five figures were regenerated. Seven conflicts were added to the conflicts table. No finding about what makes the look was overturned.

**Process notes.** Models were used as assigned (Fable for planning, conflict calls, drafting and review fixes; Opus for analysis, cross-check and reviews; Sonnet for extraction, verification, write-ups and figures; Haiku for cataloguing, logging and existence checks). Reviewer B's run was interrupted once by a usage limit and resumed on the same model; no fallback model was needed. Two findings write-ups were saved by the lead from the agents' returned text because the environment refused those file writes.

---

## Appendix A. Recreation code

Five files, in `recreation_code/` next to this document (originally `report/appendix_code/`): `FtfRecipeCommon.hlsl`, `builtin/FtfRecipeLook.shader`, `builtin/FtfRecipeLook.cs`, `urp/FtfRecipeLookURP.shader`, `urp/FtfRecipeLookFeature.cs`. They are the revised versions of the files in `evidence/frames/analysis/recipe/unity/` (the versions the reviewers read). Changes made after review: the Built-in script takes its shader as a serialized reference, covers every Episode 1 camera state in its presets, no longer uses a C# 7 local function and pins clamp addressing; every shader pass declares `#pragma target 3.5`; the gain pass has an optional gamma exponent; the URP feature requires the shader to be assigned, no longer leaks its material and runs once per camera stack. **Not compiled.** Place the `.hlsl` file one folder above the two shader folders, as the include paths expect.

### FtfRecipeCommon.hlsl

```hlsl
// FtfRecipeCommon.hlsl  -  pipeline-independent maths of the "Fears to Fathom"-style VHS look (recipe.md, section 4).
// Original code written for the research recipe. Constants: transposed-YIQ basis and bleed taps extracted from the
// Episode 1 (itch v1.1.2) shaders by emulation (evidence/frames/analysis/recipe/tap_weights.csv). No asset code copied.
// Numerically validated against the emulated original by recipe_vhs.py / validate_recipe.py (same maths in numpy).
#ifndef FTF_RECIPE_COMMON_INCLUDED
#define FTF_RECIPE_COMMON_INCLUDED

// Rows: Y' (the channel treated as luma), I', Q'.  NOTE: this is the NTSC matrix TRANSPOSED, as in the original.
static const float3x3 FTF_RGB2YIQ = float3x3(
    0.2989,  0.5959,  0.2115,
    0.5870, -0.2744, -0.5229,
    0.1140, -0.3216,  0.3114);
// Exact inverse of the matrix above.
static const float3x3 FTF_YIQ2RGB = float3x3(
    1.000196,  1.000073,  0.999989,
    0.955984, -0.271989, -1.106017,
    0.621137, -0.647014,  1.702974);
// Adding g to Y' is the same as adding g * FTF_GRAIN_TINT to RGB (warm, yellowish grain).
static const float3 FTF_GRAIN_TINT = float3(1.000196, 0.955984, 0.621137);

// 22 one-sided taps; tap k sits (k + 0.5) * bleed pixels to the LEFT of the output pixel. Unit DC gain.
static const float FTF_LUMA_W[22] = {
    0.15869, 0.48605, 0.33810, 0.15869, 0.01121, -0.06666, -0.07528, -0.04335, -0.00587, 0.01512, 0.01671,
    0.00850, 0.00116, -0.00083, 0.00061, 0.00171, 0.00077, -0.00116, -0.00222, -0.00173, -0.00051, 0.00030 };
static const float FTF_CHROMA_W[22] = {
    0.10098, 0.09722, 0.09259, 0.08723, 0.08129, 0.07494, 0.06833, 0.06164, 0.05500, 0.04855, 0.04239,
    0.03661, 0.03128, 0.02645, 0.02211, 0.01829, 0.01496, 0.01211, 0.00969, 0.00768, 0.00601, 0.00466 };

// PCG3D integer hash (Jarzynski & Olano 2020, public). Needs shader model 3.5+ (uint ops).
uint3 FtfPcg3d(uint3 v)
{
    v = v * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> 16u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    return v;
}
float FtfHash01(uint3 p) { return (float)(FtfPcg3d(p).x >> 8) * (1.0 / 16777216.0); }

// Tear bands are chosen on the CPU once per frame (see the C# script): x = first row, y = row count,
// z = source row that the band repeats, w = 1 if active. Rows are counted from the bottom (v = 0).
float FtfTearRow(float row, float4 t0, float4 t1, float4 t2)
{
    if (t0.w > 0.5 && row >= t0.x && row < t0.x + t0.y) row = t0.z;
    if (t1.w > 0.5 && row >= t1.x && row < t1.x + t1.y) row = t1.z;
    if (t2.w > 0.5 && row >= t2.x && row < t2.x + t2.y) row = t2.z;
    return row;
}

// Pass A geometry: returns the UV to read the camera image at, and (out) the grain cell coordinates' UV.
// screen = (width, height). jitterPx = per-frame signed value in [-jitter, +jitter] pixels.
float2 FtfPassAUV(float2 uv, float2 screen, float jitterPx, float4 t0, float4 t1, float4 t2)
{
    float row = floor(uv.y * screen.y);
    row = FtfTearRow(row, t0, t1, t2);
    float v = (row + 1.0) / screen.y;                 // ceil(v*H)/H: read on the row boundary -> 2-row average (bilinear)
    float u = uv.x;
    if (fmod(row, 2.0) > 0.5) u += jitterPx / screen.x; // every other line: half-pixel horizontal shimmer
    return float2(u, v);
}

// Brighten-only grain on a (noiseLines x noiseLines*aspect) screen grid, new pattern every frame.
float3 FtfGrain(float2 uvA, float2 screen, float noiseLines, float amount, uint frame)
{
    float nl = min(noiseLines, screen.y);
    float nx = nl * screen.x / screen.y;
    uint2 cell = uint2((uint)max(floor(uvA.x * nx), 0.0), (uint)max(floor(uvA.y * nl), 0.0));
    float h = FtfHash01(uint3(cell, frame));
    return amount * h * h * h * FTF_GRAIN_TINT;
}

#endif
```

### builtin/FtfRecipeLook.shader

```hlsl
// FtfRecipeLook.shader  -  Built-in render pipeline (Unity 2018.4 .. 2022.3, also Unity 6 Built-in).
// Pass 0 VHS-A (row snap, tears, jitter, grain)   Pass 1 VHS-B (one-sided 22-tap bleed in transposed YIQ)
// Pass 2 brightness gain   Pass 3 corner chromatic aberration   Pass 4 peripheral grid blur   Pass 5 dream warp
// Driven by FtfRecipeLook.cs (OnRenderImage). Original code for the research recipe; not compiled here (no Unity).
// Revised after review: #pragma target 3.5 on every pass (the shared include uses uint maths), optional gamma.
Shader "Hidden/FtfRecipe/Look"
{
    Properties { _MainTex ("Source", 2D) = "white" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always

        CGINCLUDE
        #include "UnityCG.cginc"
        #include "../FtfRecipeCommon.hlsl"
        sampler2D _MainTex;
        float4 _MainTex_TexelSize;          // (1/w, 1/h, w, h)
        float  _FtfFrame, _FtfJitterPx, _FtfGrain, _FtfNoiseLines, _FtfBleed, _FtfBrightness, _FtfTime;
        float4 _FtfTear0, _FtfTear1, _FtfTear2;
        float  _FtfCAOffset, _FtfCASize, _FtfCASmooth;
        float  _FtfBlurStride, _FtfBlurRadius, _FtfBlurSpot, _FtfBlurAlpha, _FtfBlurInside;
        float  _FtfDream;
        float  _FtfGamma;                   // optional player gamma applied after the gain (1 = off, as in Episode 1)
        ENDCG

        Pass // 0  VHS-A: geometry + grain. Source must be BILINEAR (2-row average at the row boundary).
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float2 screen = _MainTex_TexelSize.zw;
                float2 uvA = FtfPassAUV(i.uv, screen, _FtfJitterPx, _FtfTear0, _FtfTear1, _FtfTear2);
                float3 c = saturate(tex2Dlod(_MainTex, float4(uvA, 0, 0)).rgb);     // HDR -> [0,1] here
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = LinearToGammaSpace(c);       // Ep1 ran in Gamma space: do the whole look on gamma-encoded values
                #endif
                c += FtfGrain(uvA, screen, _FtfNoiseLines, _FtfGrain, (uint)_FtfFrame);
                return float4(c, 1);                                               // written to an 8-bit RT
            }
            ENDCG
        }

        Pass // 1  VHS-B: one-sided horizontal bleed. Source must be POINT filtered (comb on fine detail).
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float dx = _FtfBleed * _MainTex_TexelSize.x;        // bleed is in SCREEN PIXELS, like the original
                float3 acc = 0;
                [unroll] for (int k = 0; k < 22; k++)
                {
                    float2 p = float2(i.uv.x - (k + 0.5) * dx, i.uv.y);
                    float3 yiq = mul(FTF_RGB2YIQ, tex2Dlod(_MainTex, float4(p, 0, 0)).rgb);
                    acc += yiq * float3(FTF_LUMA_W[k], FTF_CHROMA_W[k], FTF_CHROMA_W[k]);
                }
                return float4(mul(FTF_YIQ2RGB, acc), 1);
            }
            ENDCG
        }

        Pass // 2  brightness gain (the only "grade"): x1.3 lit scene, x2.0 dark scene, x1.36 menu
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float3 c = saturate(tex2D(_MainTex, i.uv).rgb * _FtfBrightness);   // values above 1/gain clip to white
                c = pow(c, 1.0 / max(_FtfGamma, 0.001));                          // 1.0 = unchanged
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = GammaToLinearSpace(c);       // back to linear for the (sRGB) back buffer
                #endif
                return float4(c, 1);
            }
            ENDCG
        }

        Pass // 3  corner chromatic aberration (seated / bed cameras only)
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float3 c = tex2D(_MainTex, i.uv).rgb;
                float3 s = float3(tex2D(_MainTex, i.uv + float2(_FtfCAOffset, 0)).r, c.g,
                                  tex2D(_MainTex, i.uv + float2(0, _FtfCAOffset)).b);
                float m = 1 - smoothstep(0, 1, (_FtfCASize - length(i.uv - 0.5)) / _FtfCASmooth); // UV space: elliptical
                return float4(lerp(c, s, m), 1);
            }
            ENDCG
        }

        Pass // 4  drowsy peripheral blur: 5x5 equal taps, stride in pixels, clear-ish centre
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float3 acc = 0;
                [unroll] for (int y = -2; y <= 2; y++)
                [unroll] for (int x = -2; x <= 2; x++)
                    acc += tex2D(_MainTex, i.uv + float2(x, y) * _FtfBlurStride * _MainTex_TexelSize.xy).rgb;
                float3 blur = acc / 25.0;
                float3 c = tex2D(_MainTex, i.uv).rgb;
                float t = smoothstep(0, 1, saturate((length(i.uv - 0.5) - _FtfBlurRadius) / (_FtfBlurSpot * 0.15)));
                float3 inside = lerp(c, blur, _FtfBlurInside);
                return float4(lerp(inside, blur, t * _FtfBlurAlpha), 1);
            }
            ENDCG
        }

        Pass // 5  dream warp: horizontal shift driven by the picture's own red channel (slowly circling zoomed view)
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float2 p = (i.uv + float2(sin(0.75 * _FtfTime), cos(0.75 * _FtfTime))) * _FtfDream * 0.15;
                float off = tex2D(_MainTex, p).r * _FtfDream * 0.05;
                return float4(tex2D(_MainTex, i.uv + float2(off, 0)).rgb, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
```

### builtin/FtfRecipeLook.cs

```csharp
// FtfRecipeLook.cs  -  Built-in render pipeline driver for Hidden/FtfRecipe/Look.
// Put it on the camera BELOW a Post-process Layer in the inspector (PPv2 Bloom + Scalable AO run first via command
// buffers, as in Episode 1; "Directly to Camera Target" must be off on that layer).
// Order per camera state (Ep1 itch v1.1.2): VHS-A -> 8-bit point RT -> VHS-B -> [BlurHole] -> [corner CA] -> [Dream] -> gain.
// Original code for the research recipe. Not compiled here (no Unity available).
// Revised after review: shader is a serialized reference (Shader.Find returns null in player builds for an
// unreferenced Hidden shader), presets cover every Episode 1 camera state and no longer fight manual edits,
// no C# 7 local function, clamp addressing pinned on every source.
using UnityEngine;

[RequireComponent(typeof(Camera))]
[ImageEffectAllowedInSceneView]
public class FtfRecipeLook : MonoBehaviour
{
    // Episode 1 camera states. "Custom" leaves every field as set in the inspector.
    public enum CameraState { WalkingLit, WalkingDark, SeatedLit, SeatedDarkNoGain, DrowsyBedLit, DrowsyBedDark, AwakeBed, Menu, Custom }

    [Tooltip("Assign Hidden/FtfRecipe/Look. Reset() fills it in the editor.")]
    [SerializeField] Shader shader;

    [Header("Camera state preset (Episode 1 values); choose Custom to edit freely")]
    public CameraState state = CameraState.WalkingLit;

    [Header("VHS")]
    [Range(0, 0.1f)] public float grain = 0.016f;           // Ep1: 0.016 gameplay, 0.020 lit-scene walking, 0.033 menu
    public int noiseLines = 240;                             // grain grid rows per screen height
    [Range(0, 2)] public float jitterPx = 0.5f;               // alternate-row shimmer amplitude (px)
    public bool tears = true;                                // thin 5-8 row repeated-line bands
    [Range(0, 6)] public float bleedPx = 2.0f;                // tap spacing in screen px (Ep1 2.0, menu 2.5)
    public bool scaleBleedWithResolution = false;            // false = pixel-fixed like the original
    [Header("Grade")]
    public float brightness = 1.3f;                          // Ep1: 1.3 lit, 2.0 dark scene, 1.36 menu, 1.0 = none
    [Range(0.5f, 2f)] public float gamma = 1f;                // optional player gamma after the gain (Ep1: none = 1)
    [Header("Seated / bed extras")]
    public bool cornerCA = false; public float caOffset = 0.005f, caSize = 0.8f, caSmooth = 0.26f;
    public bool blurHole = false; public float blurStride = 16f, blurRadius = 0.32f, blurSpot = 1.48f, blurAlpha = 1f, blurInside = 0.39f;
    public bool dreamWarp = false; public float dream = 1.5f;

    Material mat;
    RenderTexture rtA;                                       // the 8-bit, point-filtered intermediate (texPass12 equivalent)
    static readonly float[] TearProb = { 0.88f, 0.06f, 0.02f };
    static readonly int idFrame = Shader.PropertyToID("_FtfFrame"), idJit = Shader.PropertyToID("_FtfJitterPx"),
        idGrain = Shader.PropertyToID("_FtfGrain"), idLines = Shader.PropertyToID("_FtfNoiseLines"),
        idBleed = Shader.PropertyToID("_FtfBleed"), idBright = Shader.PropertyToID("_FtfBrightness"),
        idGamma = Shader.PropertyToID("_FtfGamma"), idTime = Shader.PropertyToID("_FtfTime");
    static readonly int[] idTear = { Shader.PropertyToID("_FtfTear0"), Shader.PropertyToID("_FtfTear1"), Shader.PropertyToID("_FtfTear2") };

    void Reset() { shader = Shader.Find("Hidden/FtfRecipe/Look"); }   // editor-time convenience only

    void OnValidate() { ApplyPreset(); }

    public void ApplyPreset()
    {
        if (state == CameraState.Custom) return;
        grain = 0.016f; bleedPx = 2f; brightness = 1.3f; jitterPx = 0.5f; tears = true; gamma = 1f;
        cornerCA = false; blurHole = false; dreamWarp = false; caSize = 0.8f; dream = 1.5f;
        switch (state)
        {
            case CameraState.WalkingLit:       grain = 0.020f; break;
            case CameraState.WalkingDark:      brightness = 2f; break;
            case CameraState.SeatedLit:        cornerCA = true; break;
            case CameraState.SeatedDarkNoGain: cornerCA = true; brightness = 1f; break;            // Ep1 night sofa/desk: no gain
            case CameraState.DrowsyBedLit:     cornerCA = true; blurHole = true; dreamWarp = true; caSize = 0.658f; break;
            case CameraState.DrowsyBedDark:    cornerCA = true; blurHole = true; dreamWarp = true; caSize = 0.658f; brightness = 2f; break;
            case CameraState.AwakeBed:         break;                                              // bed view with the extras off
            case CameraState.Menu:             grain = 0.033f; bleedPx = 2.5f; brightness = 1.36f; break;
        }
    }

    void OnDisable()
    {
        if (rtA) { rtA.Release(); DestroyImmediate(rtA); }
        if (mat) DestroyImmediate(mat);
    }

    static float H01(int a, int b)
    {
        unchecked
        {
            uint x = (uint)(a * 73856093 ^ b * 19349663);
            x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16;
            return (x >> 8) / 16777216f;
        }
    }

    void SetTears(int frame, int h)
    {
        for (int j = 0; j < 3; j++)
        {
            Vector4 t = Vector4.zero;
            if (tears && H01(frame, 7919 * (j + 1)) < TearProb[j])
            {
                int len = 5 + (int)(H01(frame, 31 + j) * 4f);                // 5..8 rows
                int r0 = (int)(H01(frame, 57 + j) * (h - len));
                int drop = (int)(H01(frame, 97 + j) * 5f);                    // repeat a row 0..4 below the band
                t = new Vector4(r0, len, Mathf.Max(r0 - drop, 0), 1);
            }
            mat.SetVector(idTear[j], t);
        }
    }

    RenderTexture Temp(int w, int h, RenderTextureFormat fmt)
    {
        // raw storage of gamma-encoded values; clamp addressing (the dream warp samples outside [0,1])
        var rt = RenderTexture.GetTemporary(w, h, 0, fmt, RenderTextureReadWrite.Linear);
        rt.filterMode = FilterMode.Bilinear; rt.wrapMode = TextureWrapMode.Clamp;
        return rt;
    }

    RenderTexture Step(RenderTexture cur, int pass, int w, int h, RenderTextureFormat fmt)
    {
        var nxt = Temp(w, h, fmt);
        Graphics.Blit(cur, nxt, mat, pass);
        RenderTexture.ReleaseTemporary(cur);
        return nxt;
    }

    void OnRenderImage(RenderTexture src, RenderTexture dst)
    {
        if (shader == null || !shader.isSupported) { Graphics.Blit(src, dst); return; }
        if (!mat) mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        int w = src.width, h = src.height, frame = Time.frameCount;
        if (!rtA || rtA.width != w || rtA.height != h)
        {
            if (rtA) { rtA.Release(); DestroyImmediate(rtA); }
            rtA = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            rtA.filterMode = FilterMode.Point; rtA.wrapMode = TextureWrapMode.Clamp;
            rtA.Create();
        }
        float bleed = scaleBleedWithResolution ? bleedPx * h / 1080f : bleedPx;
        mat.SetFloat(idFrame, frame);
        // per-frame value with the same arcsine distribution as the original's sin(13000*t)
        mat.SetFloat(idJit, jitterPx * Mathf.Sin(6.2831853f * H01(frame, 1)));
        mat.SetFloat(idGrain, grain); mat.SetFloat(idLines, noiseLines); mat.SetFloat(idBleed, bleed);
        mat.SetFloat(idBright, brightness); mat.SetFloat(idGamma, gamma); mat.SetFloat(idTime, Time.time);
        mat.SetFloat("_FtfCAOffset", caOffset); mat.SetFloat("_FtfCASize", caSize); mat.SetFloat("_FtfCASmooth", caSmooth);
        mat.SetFloat("_FtfBlurStride", blurStride); mat.SetFloat("_FtfBlurRadius", blurRadius); mat.SetFloat("_FtfBlurSpot", blurSpot);
        mat.SetFloat("_FtfBlurAlpha", blurAlpha); mat.SetFloat("_FtfBlurInside", blurInside); mat.SetFloat("_FtfDream", dream);
        SetTears(frame, h);

        src.filterMode = FilterMode.Bilinear;                   // 2-row average at the snapped row boundary
        src.wrapMode = TextureWrapMode.Clamp;                   // the top row is read at v = 1.0 exactly
        Graphics.Blit(src, rtA, mat, 0);                         // VHS-A -> 8-bit point RT (clamp + quantise here)

        RenderTexture cur = Temp(w, h, src.format);
        Graphics.Blit(rtA, cur, mat, 1);                         // VHS-B bleed (reads the point-filtered rtA)
        if (blurHole)  cur = Step(cur, 4, w, h, src.format);
        if (cornerCA)  cur = Step(cur, 3, w, h, src.format);
        if (dreamWarp) cur = Step(cur, 5, w, h, src.format);
        Graphics.Blit(cur, dst, mat, 2);                         // brightness gain (+ optional gamma), last
        RenderTexture.ReleaseTemporary(cur);
    }
}
```

### urp/FtfRecipeLookURP.shader

```hlsl
// FtfRecipeLookURP.shader  -  URP (Unity 6 / URP 17.x) version of the two VHS passes + gain.
// Used by FtfRecipeLookFeature.cs through RenderGraph blit passes (Blitter / Blit.hlsl full-screen triangle).
// Pass 0 VHS-A   Pass 1 VHS-B   Pass 2 gain.  (Corner CA / blur / dream: port passes 3-5 of the Built-in shader the same way.)
// Original code for the research recipe. Not compiled here (no Unity available) - see recipe.md "unsure" list.
Shader "Hidden/FtfRecipe/LookURP"
{
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always Blend Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        // Blit.hlsl provides Vert, Varyings (texcoord), _BlitTexture, _BlitScaleBias and the
        // sampler_PointClamp / sampler_LinearClamp samplers.
        #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
        #include "../FtfRecipeCommon.hlsl"
        float4 _FtfScreen;                  // (w, h, 1/w, 1/h) of the camera colour target, set from C#
        float  _FtfFrame, _FtfJitterPx, _FtfGrain, _FtfNoiseLines, _FtfBleed, _FtfBrightness;
        float4 _FtfTear0, _FtfTear1, _FtfTear2;
        ENDHLSL

        Pass
        {
            Name "FtF VHS A"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            float4 Frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 uvA = FtfPassAUV(i.texcoord, _FtfScreen.xy, _FtfJitterPx, _FtfTear0, _FtfTear1, _FtfTear2);
                float3 c = saturate(SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_LinearClamp, uvA, 0).rgb);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = LinearToSRGB(c);             // URP projects are Linear; Ep1 did all of this on gamma values
                #endif
                c += FtfGrain(uvA, _FtfScreen.xy, _FtfNoiseLines, _FtfGrain, (uint)_FtfFrame);
                return float4(c, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "FtF VHS B"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            float4 Frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float dx = _FtfBleed * _FtfScreen.z;
                float3 acc = 0;
                [unroll] for (int k = 0; k < 22; k++)
                {
                    float2 p = float2(i.texcoord.x - (k + 0.5) * dx, i.texcoord.y);
                    float3 yiq = mul(FTF_RGB2YIQ, SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_PointClamp, p, 0).rgb);
                    acc += yiq * float3(FTF_LUMA_W[k], FTF_CHROMA_W[k], FTF_CHROMA_W[k]);
                }
                return float4(mul(FTF_YIQ2RGB, acc), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "FtF Gain"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            float4 Frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 c = saturate(SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_PointClamp, i.texcoord, 0).rgb * _FtfBrightness);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = SRGBToLinear(c);             // the final URP blit re-encodes to sRGB
                #endif
                return float4(c, 1);
            }
            ENDHLSL
        }
    }
}
```

### urp/FtfRecipeLookFeature.cs

```csharp
// FtfRecipeLookFeature.cs  -  URP ScriptableRendererFeature, RenderGraph API (Unity 6000.0+, URP 17.x).
// Inserts VHS-A -> 8-bit point texture -> VHS-B -> gain AFTER URP's own post-processing (Bloom etc.), mirroring
// Ep1's order (PPv2 first, then the OnRenderImage chain). Screen Space - Overlay UI is drawn later and stays crisp.
// Original code for the research recipe. Not compiled here (no Unity available) - see the report, section 10.8.
// Revised after review: shader must be assigned in the inspector, material no longer leaks, runs once per camera stack.
using UnityEngine;
using UnityEngine.Experimental.Rendering;               // GraphicsFormat
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.RenderGraphModule.Util;    // RenderGraphUtils.BlitMaterialParameters / AddBlitPass
using UnityEngine.Rendering.Universal;

public class FtfRecipeLookFeature : ScriptableRendererFeature
{
    [System.Serializable]
    public class Settings
    {
        public Shader shader;                               // Hidden/FtfRecipe/LookURP
        public RenderPassEvent passEvent = RenderPassEvent.AfterRenderingPostProcessing;
        [Range(0, 0.1f)] public float grain = 0.016f;
        public int noiseLines = 240;
        [Range(0, 2)] public float jitterPx = 0.5f;
        public bool tears = true;
        [Range(0, 6)] public float bleedPx = 2.0f;
        public bool scaleBleedWithResolution = false;
        public float brightness = 1.3f;
    }
    public Settings settings = new Settings();
    Material material; FtfPass pass;

    public override void Create()
    {
        // Create() runs again on every inspector change: release the previous material first.
        if (material != null) CoreUtils.Destroy(material);
        // Assign the shader in the feature's inspector. Shader.Find would return null in a player build,
        // because an unreferenced Hidden shader is stripped.
        material = settings.shader != null ? CoreUtils.CreateEngineMaterial(settings.shader) : null;
        if (material == null) Debug.LogWarning("FtfRecipeLookFeature: assign Hidden/FtfRecipe/LookURP in the feature settings.");
        pass = new FtfPass(settings, material) { renderPassEvent = settings.passEvent };
    }

    public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
    {
        if (material == null) return;
        var cam = renderingData.cameraData.cameraType;
        if (cam != CameraType.Game && cam != CameraType.SceneView) return;
        if (!renderingData.cameraData.resolveFinalTarget) return;     // camera stacks: run once, on the last camera
        renderer.EnqueuePass(pass);
    }

    protected override void Dispose(bool disposing) { CoreUtils.Destroy(material); }

    class FtfPass : ScriptableRenderPass
    {
        readonly Settings s; readonly Material m;
        static readonly float[] TearProb = { 0.88f, 0.06f, 0.02f };
        public FtfPass(Settings s, Material m) { this.s = s; this.m = m; requiresIntermediateTexture = true; }

        static float H01(int a, int b) { unchecked { uint x = (uint)(a * 73856093 ^ b * 19349663); x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return (x >> 8) / 16777216f; } }

        public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
        {
            var resources = frameData.Get<UniversalResourceData>();
            if (resources.isActiveTargetBackBuffer) return;          // need an intermediate colour texture
            TextureHandle src = resources.activeColorTexture;
            TextureDesc desc = renderGraph.GetTextureDesc(src);
            int w = desc.width, h = desc.height, frame = Time.frameCount;

            // per-frame uniforms (material is owned by this feature; one camera assumed - see notes)
            m.SetVector("_FtfScreen", new Vector4(w, h, 1f / w, 1f / h));
            m.SetFloat("_FtfFrame", frame);
            m.SetFloat("_FtfJitterPx", s.jitterPx * Mathf.Sin(6.2831853f * H01(frame, 1)));
            m.SetFloat("_FtfGrain", s.grain); m.SetFloat("_FtfNoiseLines", s.noiseLines);
            m.SetFloat("_FtfBleed", s.scaleBleedWithResolution ? s.bleedPx * h / 1080f : s.bleedPx);
            m.SetFloat("_FtfBrightness", s.brightness);
            for (int j = 0; j < 3; j++)
            {
                Vector4 t = Vector4.zero;
                if (s.tears && H01(frame, 7919 * (j + 1)) < TearProb[j])
                {
                    int len = 5 + (int)(H01(frame, 31 + j) * 4f), r0 = (int)(H01(frame, 57 + j) * (h - len));
                    t = new Vector4(r0, len, Mathf.Max(r0 - (int)(H01(frame, 97 + j) * 5f), 0), 1);
                }
                m.SetVector("_FtfTear" + j, t);
            }

            // 8-bit UNorm, point-filtered intermediate = the original's texPass12 (clamp + 1/255 quantisation point)
            TextureDesc a = desc;
            a.name = "_FtfVhsA"; a.colorFormat = GraphicsFormat.R8G8B8A8_UNorm; a.depthBufferBits = DepthBits.None;
            a.filterMode = FilterMode.Point; a.wrapMode = TextureWrapMode.Clamp; a.msaaSamples = MSAASamples.None; a.clearBuffer = false;
            TextureHandle texA = renderGraph.CreateTexture(a);
            TextureDesc b = desc; b.name = "_FtfVhsB"; b.depthBufferBits = DepthBits.None; b.msaaSamples = MSAASamples.None; b.clearBuffer = false;
            TextureHandle texB = renderGraph.CreateTexture(b);
            TextureHandle texC = renderGraph.CreateTexture(b);

            renderGraph.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(src, texA, m, 0), "FtF VHS A");
            renderGraph.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(texA, texB, m, 1), "FtF VHS B");
            renderGraph.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(texB, texC, m, 2), "FtF Gain");
            resources.cameraColor = texC;                             // later passes / final blit read our result
        }
    }
}
```
