# Fix round 4: result (graphics faults: findings R2X-1..6 and the open asks of the graphics packages)

Branch `fr/fix4`, base 12c29e69. **Nothing ran in Unity**: no scene, no test, no game picture. Done here: compile check 12 x ok, D3D11 / GLCore shader compile, key scan,
credits and layout checks, offline pictures. "Computed" = from file sizes and the shader compiler, not measured in the game.
DECISIONS: FR-250..FR-257 (FR-258, FR-259 free). Pictures: `/home/user/fr_work/graphics/r1/FIX4/`. **A new light bake is not needed.**

## Findings

| Finding | Cause | Change | Proof |
|---|---|---|---|
| R2X-1 bus lettering in black boxes | `IW_Bus_Livery` is a cut-out, but had been moved to `Iwatsuki/Paint`, which cuts nothing out. Copies set the shader after the properties, which resets the queue | Standard again; shader first in `TlMat`, `LampMat`, bike and scooter lamps | `IwMaterialBuilder` now FAILs on a cut-out with a shader that cannot (FR-250). A script with the same rule finds no other case. No picture of the bus yet |
| R2X-2 textures +17 % | new textures, and 25 of all of them are finer than the screen can show | half import size for these 25 (35 files), shutter relief 256 px wide: 314.8 -> **282.4 MB, +4.9 %** over 269.3 (computed) | `half_textures_nearest_view.jpg`: difference at the nearest view 0.0 to 1.3 of 255. The builder FAILs above 290 MB (FR-254) |
| R2X-3 calendars | first weekday typed in by hand | computed from `IwCalendar.StartYear` | `goods_before_after.jpg` |
| R2X-4 prices | kind and price were rolled apart | each kind of sheet has its own prices (FR-257), invented; no agency, no address | same picture |
| R2X-5 meshes with `CopySerialized` | three places left | one `IwEditorUtil.CopyMesh`, all eight UV sets (FR-251) | compiles; no mesh is copied the old way in `Assets/Iwatsuki` and `Assets/Game` |
| R2X-6 dead look rule | material gone since the new fronts | rules and the two unused `.mat` files deleted (the fronts use `IW_Bldg_ShopGlassLit_<Cool, Doll, Keep, Sweet, Cafe>`, they stay) | see "Merge" below |

## Asks

| Ask | What it was | Change |
|---|---|---|
| Black board before 喫茶ひぐらし | the TV light of the place beat `tv_brass`: a quad hanging 0.42 m before the glass, black in Editor pictures, glowing in the street in play. A second one (`tv_talk`) hung before a door | each TV beat names its screen; the café has a TV set on its back wall, the flat uses its kitchen window; off in the scene file. New row in `IwBeatTests` (FR-253). `tv_and_estate_preview.jpg` |
| Banners | words were rolled at random | 19 words follow their shop, 4 new flags: 雛人形, 水ようかん, 入居者募集, 健康診断 (FR-252). In the layout only these 19 texts differ: no place, collider or random number. The A-board says お気軽にどうぞ instead of cold drinks. `banners.jpg` |
| Same shelves in all shops | no old front texture is left; it was one cell of the new goods atlas, `shelf_books`, in seven rooms | repainted as office files. `office_shelves.jpg` |
| Cracks look painted | closed even net, plus a 17 m net of tar lines and black seams | thin, forking, broken lines, mostly beside repairs; tar net gone; seams open in stretches; bitumen grey (FR-256). `cracks_before_after.jpg`: offline render at picture brightness, before and after the filter |
| Shader cost | see below | see below |

## Shader cost (D3D11, arithmetic instructions, base pass / pass of a street lamp; FR-255)

| Surface | Before | Now | Standard |
|---|---|---|---|
| Town ground | 203 / 206 | 178 / 178 | 154 / 153 |
| Asphalt with cracks | 203 / 206 | 184 / 184 | |
| Road paint | 203 / 206 | 173 / 175 | |
| Walls | 207 / 210 | 194 / 194 | |
| Café | 218 / 163 | 181 / 155 | |
| Café velvet | 218 / 163 | 190 / 163 | |

- Still 12 to 26 % over Standard: that is the wear itself. No cheap variant for "Low": the game's quality levels do not use shader LOD.
- In evening and night the town reads no reflection probe any more, so fewer instructions really run (ground about 135, was 169). This needs Unity to hand the shader an
  intensity of 0. **Not confirmed without Unity**; if it does not, the picture is the same and only this saving is missing.
- Same picture: old and new formulas compared with random numbers. Ground equal, walls within 0.0002. The café highlight differs only where light comes from nearly everywhere.
- Correction to R2: its 160 for the café was compiled without the define of the base pass. The true old value is 218.

## Merge

- The scenes **committed on this branch** are older than the new fronts and still name the two deleted materials. The scenes built on 2026-12-22 in the main tree do not. Commit
  those together with this merge, or the old scenes show missing materials.
- Conflicts are likely only in `DECISIONS.md` and in generated `.mat` files (this branch changes no `.mat`, it deletes two).

## Batches for the integrator, in this order

1. Open or refresh: Unity re-imports 35 pictures whose `.meta` changed, 11 changed or new pictures, `Bldg_RailRoad.fbx` and two shaders.
2. `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch`. **Must run**: without it asphalt has no cracks, paint no wear, and the café mirrors the wrong box. It must log no FAIL and a
   texture sum near 282 MB. Commit the `.mat` files it writes.
3. On the built and baked scenes: `IwWorldBuilder.PatchTrafficBatch`, `PatchTransitBatch`, `PatchBeatsBatch`, `PatchPropsBatch` (or a full `BuildAllBatch`).
4. `Game.EditorTools.GameAssembler.AssembleAllBatch` (its code is part of the assembly hash).
5. `Game.EditorTools.GameSceneChecks.ConfirmWorldBatch`, town and rail scenes: builder files, layout and `StationBuilder.Kit.cs` changed, the stamp is stale.
6. `IwBeatTests.RunBatch`, `IwWorldValidate.ValidateBatch`, `Tools/test_all.sh`, `Tools/game/render_census.sh`, then pictures.

Contact shadows, signal light and lit doors only change how they are written; the next world build does it.

**Why no bake:** the TV light and the banners are not lightmap static. The lightmapped parts of `Bldg_RailRoad.fbx` are unchanged, the TV set is in the unbaked shop room. The road
keeps its mean brightness (wear map 121.69 before and after), the thinner cracks change the light it throws back by under 2 %.

## Generators

None has to run, their output is committed. To repeat it: `shop_textures.py`, `streets_fill_textures.py`, `town_wear.py`, `cafe_materials.py`, `place_beats.py`,
`build_layout.py --banners` (not a full run: it would undo the later café step), then `streets_kit.py --instances` and `buildings.py`.

## What to look at in the first pictures

- Bus from the side and behind: letters without boxes. `st_scaffold_cafe`: no board, TV set inside, glow only while the beat plays.
- `gr_rail_verge`, `st_start`, `li_axis`: do cracks read as cracks in lamp light? This was judged offline only, and no automatic check covers it.
- Shop fronts: doll shops, sweet shop, estate agent, clinic; station roofs, leaves and manholes for the halved textures.
- Café: mirror strength on counter and floor, velvet seats.

## Checks that could not run

`IwMaterialBuilder` (three new FAIL rows), `IwBeatTests` (one new row), `IwWorldValidate` and `PatchPropsBatch` (now also find swaps of an older file), all scene builds, player memory.

## For the lead

- **Shop name:** the estate agent's sign ひいらぎ不動産 is also the name of a real company in Ashikaga, Tochigi (ひいらぎ不動産株式会社). The name is older than this round and was not
  changed. Rename it?
- HANDOVER: a cut-out needs a shader that cuts out; a new TV beat needs a row in `SCREENS`; banner words are in `BANNERS`; a new texture counts against 290 MB.
- `StationArt` and its emission (5.3 MB each) are in no registry and stay as they are.
