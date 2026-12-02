# DECISIONS

One line per decision or deviation from the report (`docs/fears-to-fathom-visuals/README.md`), with the reason.
`§` = report section. Newest entries at the bottom of each block.

## Setup

| # | Date | Decision / deviation | Reason |
|---|---|---|---|
| D1 | 2026-12-02 | Unity **6000.3.29f1** (6.3 LTS) instead of the original 2018.4.14f1 (§10.2 step 1). | Hard rule 1: latest LTS that still supports Built-in + PPv2. Checked: `unity releases --lts` lists 6000.3.29f1 as newest LTS; the 6000.3 manual documents the Built-in pipeline without a deprecation notice and names the Post-Processing Version 2 package as its post solution; `com.unity.postprocessing` 3.5.4 (2026-03-13) declares Unity >= 2019.4. Fallback 2022.3 not needed. |
| D2 | 2026-12-02 | Route B (§10.1): PPv2 + own `FtfRecipeLook`. | Hard rule 3: no paid assets (route A needs two paid store packages). |
| D3 | 2026-12-02 | Unity project sits at the repo root; reusable look in `Assets/FtfLook/` (own asmdefs), demo in `Assets/LookLab/`. | Rule 8: the look must be reusable without the demo. A folder with asmdefs can be copied or exported as a `.unitypackage`; an embedded UPM package was considered and rejected as extra friction for a single-project repo. |
| D4 | 2026-12-02 | §10.2 project settings are applied and validated by an editor script (`FtfLook/Editor`), not by hand. | Reproducible, reviewable, reusable in the later game project (rule 8). |
| D5 | 2026-12-02 | Hard rules 4 and 5 are missing from the brief's numbering. Read as: rule 4 = "log every external asset in CREDITS.md" (the unnumbered line after rule 3); rule 5 = "nothing taken from Fears to Fathom" (as Reviewer B's task names it): no game assets, code, logo, texts, or fonts extracted from the game. | Keeps the reviewer's check meaningful; to be confirmed by the human (HUMAN_TODO). |
| D6 | 2026-12-02 | The Editor runs in a Linux cloud container without GPU (software rendering). Captures come from the Editor's Game-view render path, not from a Windows player. | Only environment available. The original is Direct3D 11 (§2); the Direct3D 11 path of the Windows build needs a human check (HUMAN_TODO). |
| D7 | 2026-12-02 | Input System package only (`activeInputHandler: 1`); viewing camera and debug overlay use `UnityEngine.InputSystem`. | Unity 6 template default; the legacy Input Manager is not needed. Not a report topic (tooling). |
| D8 | 2026-12-02 | One quality level `FtfLook` for all platforms carrying the §10.2 step 6 values, instead of Unity's six stock levels with "Fantastic" as default. | §10.2 step 6 says to set the values explicitly because stock levels changed after 2019.3; a single level removes the "which level is active" ambiguity. |
| D9 | 2026-12-02 | Windows player: Direct3D 11 only (auto graphics API off), Mono backend, fullscreen window at native resolution, no launcher dialog. | §2 (original is D3D11 + Mono); §10.2 step 9 (launcher dialog removed in 2019.3: start at native resolution). |
| D10 | 2026-12-02 | `com.unity.pipeline` 1.0.1 added (live Editor control from the Unity CLI); collab-proxy, visual scripting, timeline and the development feature set removed from the template manifest. | Hard rule 2 (use the Unity CLI/plugin); lean manifest. No effect on rendering. |
| D11 | 2026-12-02 | `ProjectSettings.asset` pre-seeded with Gamma before the first import; `FtfProjectSetup.Apply()` stays the authority for all §10.2 settings. | First import already happens in the right colour space (§10.2 step 3). |

## Look

| # | Date | Decision / deviation | Reason |
|---|---|---|---|
| L1 | 2026-12-02 | Report code: `vert_img`/`v2f_img` replaced by own `vert_ftf`/`v2f_ftf` with a float2 UV (`FtfBuiltinBlit.cginc`). | `v2f_img` carries a half2 UV; too coarse for per-row maths at 1080p+ under reduced precision (§3 step 12). Vertex maths identical. |
| L2 | 2026-12-02 | Report code: pass 0 works in "picture space": if the source arrives flipped on Direct3D (`_MainTex_TexelSize.y < 0`), v is mirrored before the row/tear maths and again for the sample; screen size read as `abs(_MainTex_TexelSize.zw)`. | Keeps tear rows "counted from the bottom" and the row snap pairing identical on Direct3D 11 and OpenGL/Vulkan. No change on the normal path. |
| L3 | 2026-12-02 | Report code: chain format is `src.format`, but R11G11B10 HDR sources are promoted to ARGBHalf. | R11G11B10 mantissas are coarser than the 8-bit store the look relies on; the original camera was FP16 (§2, §3 step 12). |
| L4 | 2026-12-02 | Report code, API only: cached shader property IDs; `rtA` hidden (`HideAndDontSave`); `[ExecuteAlways]`; `Step()` takes the material; `ApplyPreset()` routes through `FtfLookSettings.ApplyState()` with the report's switch body unchanged. | Compile/lifetime fixes and one shared preset table; no maths change. `FtfRecipeCommon.hlsl` is byte-identical to the report file. |
| L5 | 2026-12-02 | Presets exist twice by design: the report's `CameraState` enum + `ApplyPreset()`, and `FtfLookPreset` assets generated from the same table. All 8 states checked against §4.1/§4.2/§10.5/fig 28: no difference found. | Brief asks for preset assets (rule 8); the enum keeps the report API. Menu jitter/tears are not stated in the report: defaults (0.5 px, on) kept. |
| L6 | 2026-12-02 | Per-layer debug toggles are a mask (`debugLayers`) ANDed with the preset; "off" is an exact identity (bleed off = plain copy of the 8-bit RT, gain off = x1.0, grain 0, jitter 0, tears inactive, CA/blur/dream pass skipped). | Look Lab needs layer toggles without destroying preset values. |
| L7 | 2026-12-02 | Fixed clock (`useFixedClock`, `fixedFrame`, `fixedTime`) drives grain, jitter, tears, dream and extras; default is live time. | Reproducible captures. |
| L8 | 2026-12-02 | NEW, not in route B: menu-only tape noise, line noise, signal noise, floating lines as an extra pass between pass A's 8-bit RT and the bleed pass (own design; amounts per layer; on only in the Menu preset). Measured cost about +0.7/255 mean luma after x1.36. | §4.1 row 8 and §10.5 say the menu has them and route B lacks them; the report gives no maths, so they are our design. Placed before the bleed so the bleed smears them (fig 5). §10.11 forbids them in gameplay states. |
| L9 | 2026-12-02 | NEW, not in route B: death/jumpscare effect stack (dark-weighted grain before VHS, depth-masked red ghost, depth-masked distortion, radial zoom blur, dream 1.0, 382 x 576 low-res tape pass with coarse chroma and tracking band, gain x2.0), switched by `DeathActive`. Own implementations. | §4.2 last row, §10.5, §5, fig 6 describe the stack; route A's assets are paid (rule 3). Effect only: no scare logic, spot light or camera freeze. While on, the death gain replaces the preset gain (the original stack sits on the night walking camera, x2.0). |
| L10 | 2026-12-02 | Death ghost/distortion read `_CameraDepthTexture`; objects without a ShadowCaster pass (unlit, camera-space UI) are ignored by them. Depth flag set only while the stack is on. | Accepted limit: the death stack is not used on the menu. |
| L11 | 2026-12-02 | `FtfLookCamera` switches the PPv2 layer off for presets with `usesPostProcessing = false` (Menu) and holds AO/bloom toggles on the runtime profile copy (play mode only). | §4.2/§10.5 step 5: the menu camera has no PPv2. One camera prefab can then show every state. |
| L12 | 2026-12-02 | Observation, no change: pure white edges get a blue-violet trail. | It follows from the report's transposed-YIQ matrix (§4.3) and matches figs 1 and 5; not a port bug. |
| L13 | 2026-12-02 | Captures are rendered in batch edit mode through the real chain (HDR camera -> PPv2 AO + bloom -> FtfRecipeLook) into an exact-size 8-bit RenderTexture, with the fixed clock. Overlay UI is drawn for the shot by a separate unfiltered UI camera after the filter. | No Game view here: a GUI Editor under Xvfb stops at Unity's "Editor Software Terms" dialog (human only), and Screen Space - Overlay canvases cannot render into a RenderTexture (§3 step 17, §10.6). Draw order is the same as a real overlay; the true overlay path is to be confirmed from a player capture (planned for M4/M5) and by the human on Windows. |
| L14 | 2026-12-02 | Grey-box edge targets (pillar, red panel, shelf, chart whites) are kept below the bloom knee (< 0.5 before gain); window and lamp shades stay above 1.0. | A bloom halo from pure white destroys the flat surround the §10.12 edge measurement needs; emitters above 1.0 remain as the bloom demonstration (§10.3 step 10). Test-scene choice, not a look change. |
| L15 | 2026-12-02 | Grey-box scene is realtime-lit only (no bake) with its own lighting settings asset. | Its only purpose is the §10.12 proof of the filter; baked lighting is M2. |
| L16 | 2026-12-02 | Preset assets, the PPv2 profile and both prefabs are generated by `FtfLookAssetBuilder` and checked by its `ValidateBatch` (40 checks). | D4, rule 8: reproducible and reviewable. |

## Lighting

| # | Date | Decision / deviation | Reason |
|---|---|---|---|

## Camera

| # | Date | Decision / deviation | Reason |
|---|---|---|---|

## UI

| # | Date | Decision / deviation | Reason |
|---|---|---|---|
| U1 | 2026-12-02 | TextMesh Pro Essentials (Liberation Sans, OFL) imported to `Assets/TextMesh Pro/` for the grey-box UI test only. | §10.6 step 3 needs TMP; the gate test uses the default font, the real subtitle/title fonts are chosen in M4. |
