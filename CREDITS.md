# CREDITS

Every external asset (texture, model, sky, font, package, code snippet) is logged here before it is committed: name, source URL, author, license, date retrieved, where it is used. No row, no commit.

| Name | Source URL | Author | License | Retrieved | Used in |
|---|---|---|---|---|---|
| Unity Post Processing Stack v2 (`com.unity.postprocessing` 3.5.4) | https://docs.unity3d.com/Packages/com.unity.postprocessing@3.5/manual/index.html | Unity Technologies | Unity Companion License (stated on https://docs.unity3d.com/Packages/com.unity.postprocessing@3.5/license/LICENSE.html, checked 2026-12-02) | 2026-12-02 | `Packages/manifest.json`; AO and bloom (report §10.5) |
| PCG3D hash (in `FtfRecipeCommon.hlsl`) | https://jcgt.org/published/0009/03/02/ | Mark Jarzynski and Marc Olano, "Hash Functions for GPU Rendering", JCGT 9(3), 2020 | Published paper, public algorithm; no code copied, implemented from the paper | 2026-12-02 | `Assets/FtfLook/Runtime/Shaders/FtfRecipeCommon.hlsl` (grain, jitter) |
| `FtfRecipeLook` recreation code (shader, HLSL, C#) | `docs/fears-to-fathom-visuals/recreation_code/` in this repo | Own work, written for this repo's report | Own (repo owner) | 2026-12-02 | `Assets/FtfLook/Runtime/` |

## Not used / forbidden

- Anything from the Fears to Fathom games: game assets, code, logo, texts, extracted fonts (CLAUDE.md rule 5).
- Paid store assets: VHS Pro, Camera Filter Pack (route A, report §10.1). We use route B only.
- Any asset without a clear license (CC0 or equivalent permissive only for art; check fonts separately).
