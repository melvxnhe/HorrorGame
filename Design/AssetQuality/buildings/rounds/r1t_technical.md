# Round 1, technical review (will it import, build, bake and run in Unity)

Reviewer r1t, 2026-12-25, read-only on branch `claude/project-thread-99t1nk` (`bq-base...HEAD` plus the uncommitted generated files). Work in progress until the line "finished" stands at the end.

## Breaks

**B1. The texture limit stops the build.** `Assets/Iwatsuki/Editor/IwMaterialBuilder.cs:158` still says `TextureLimitMb = 290f`. The project's own count (`python3 Tools/world/bldg_budget.py --textures --no-build`) says buildings 87.8 MB in 89 pictures, all registries 309.3 MB, "OVER the texture limit". `Build()` (line 147) then adds a problem and returns false, `BuildBatch` exits 1, the chain stops at its first step. Smallest repair: 480f here, and the same number where HANDOVER.md says "must stay under N MB" (`Tools/check_docs.py:106` compares the two).

**B2. `Tools/rebuild_all.sh --check` fails, 14 FAIL (part of `verify_all.sh`).** The worst of them: no step starts `Tools/world/station/shell_iwatsuki.py` and `shell_higashi.py`, so a full rebuild never makes the station shells again. The rest needs only a line in NOT_RUN or a step: `bldg_lab.py`, `bldg_views_cost.py`, `lab/port_windows.py`, `lab/vote.py`, `layout/backdrop_sight.py`, `station/shell_check.py`, `station/shell_lab.py`, `textures/win_cloth.py`, `win_rooms.py`, `win_sill.py`, `win_street.py` (these four are started by `bldg_tex/windows.py`, the check does not see it), and `blender/test_window_uv.py` (a line in `verify_all.sh`). Smallest repair: `models|station_art` gets the two shell scripts, the others go into NOT_RUN.

## Looks wrong

**L1. House Part: a comment swallows a statement.** `Assets/Iwatsuki/Shaders/IwHousePart.shader:105`: `... what chips shows something else gloss = lerp(gloss * min(relief.a * 2.0h, 1.5h), IN.look.b, gone); metal *= 1.0h - gone;` stands behind `//` on one line. So the gloss channel of the finish pictures and "gloss below" (vertex value `look.b`) are never used, and rusted or worn places keep the gloss and the metal of the paint. The lab port `Tools/world/lab/shaders/housepart.glsl` lacks the same line, so every lab picture was judged without it. Repair: a line break before `gloss =`, the same line in the port, one look in the lab.

**L2. Train scenery has no houses of `Bldg_BackLanes_3`.** `Tools/world/station/scenery_world.py:29` CHUNKS lists `Bldg_BackLanes` and `_2`; `_3` is new in this round (MODULES.md section 7: a new chunk must be added). Repair: add the name.

## Tidy

- **T1.** `looks/glass.json` rule `IW_Bldg_ShopGlass` matches no material now: "look without a material" warning.
- **T2.** No `.meta` yet for `IwHousePart.shader`, the new texture folders and `Assets/Iwatsuki/Station/Shell/`: Unity makes them at the first import; they must be committed together with the files, or every machine gets other GUIDs. Without the Shell FBX the station falls back to the old shell with a warning only.
- **T3.** `Int_BarProps` (Cafe_Props_Bar.fbx) has 8 normals that are not unit length.

- **T4.** `CREDITS.md` has no rows yet for the eight fonts of the shop signs; they stand ready in `CREDITS_A.md` (hard rule 4: merge before the branch goes to main). The licence text is there (`ShopFonts-OFL.txt`, SIL OFL 1.1, one copyright line per font), the eight files match it.
- **T5.** `IwWorldBuilder.cs:187` checks the sky in `IW_Bldg_ShopGlass`, which no longer exists: the check skips it without a word. Take the name out, or name the pane that the shops have now.

## Checked and fine (so far)

- Unity's own surface shader generator (UnityShaderCompiler, all 10 listed shaders and IwTown, every pass): 0 errors, 0 warnings, no "too many interpolators"; a planted error was caught.
- Microsoft's compiler in Unity's process: IwHousePart, IwHouseWall, IwFarTown, IwWallMark, IwWindowRim in all light variants; IwWindow (none, ROOM, SHOP, HALL) and IwInterior 170 of 170 variants. House Part uses up to TEXCOORD13 in the base pass and still compiles for vs_4_0. Not testable here: the GLCore / Vulkan translation of a Linux player.
- Replay of IwMaterialBuilder with the looks: 676 materials, no missing shader, property, keyword or texture; all material names in the FBX are known (`Glass` and `DeckUnder` of the station shells come from StationBuilder.Kit.cs:445-446).
- FBX: axes and scale as before, no mesh over 64,000 corners, UV layers in the order UVMap, Light, Sides, colour layer Col, exact 1/255 steps. IwLightmapUv, CopyMesh, Reduced and IwMeshTrim keep the third UV layer. Texture arrays load through SetProp and are counted.
- All 13 materials of the station shells find their pictures.

- **Compile (point 4): 0 errors in all 12 assemblies of ours, editor and player variant**, against Unity's real 6000.3 DLLs, PPv2 3.5.4 from source and Unity's own prebuilt TextMeshPro, uGUI and InputSystem. 19 old "obsolete" warnings (Game 14, LookLab.Editor 5). The way: the editor's folder `Editor/Data/Resources/PackageManager/ProjectTemplates/libcache/com.unity.template.3d-cross-platform-17.0.14/ScriptAssemblies/` holds real `UnityEngine.UI.dll`, `Unity.TextMeshPro(.Editor).dll`, `Unity.InputSystem.dll`; script `/home/user/bq/out/r1t/cc2.sh` (40 s; player: `cc3.sh`). The 9 errors of `compile_check.sh` come only from its stubs; smallest repair: let it reference that folder instead.
- `IW_Sign_Stop` (cut-out picture, 56 % empty, shader `Iwatsuki/Prop` without alpha test) is old: the same in the full build of 2026-12-24, which passed. `CutsOut()` seems to be fooled by the `_ALPHATEST_ON` of the fallback `Standard` (not provable without the editor). Not of this round.
- Lab ports against shaders (constants and code compared): House Wall, Far Town, Window (`port_windows.py --check` clean), Window Rim, Shop Room, Shop Pane, Wall Mark say the same; House Part differs only by L1 (both lack the line).
- Names in C#: every material name or prefix in C# that found something before still finds something, except `IW_Bldg_ShopGlass` (T5). `IW_Bldg_SignSpot`, `SignBandLit`, `SignVertLit`, `ShopGlassLit`, `IW_Window_Lit*`, `IW_Light_*`, `IW_Bldg_Facade*` find their new materials by prefix, so all of them go dark by day.
- Name rules: `_detail_fine` gets no collider, an end distance and a caster of its own; `_decal` / `_glow_decal` no shadow and no collider; `_c14_12_Merged` keeps the backdrop's density; `_roofkit_detail` cells; as MODULES.md section 10 says.
