# P10 small life: result of graphics round 2

Branch `fr/p10`, decisions FR-380..FR-389. Pictures: `/home/user/fr_work/graphics/r2/P10/`: `before_*.jpg`, `after_*.jpg` (same views, evening; `*_night`, `*_day` too) and `motion_*.jpg` (series, times in the
picture, last field = where it moved). Everything is placed by `IwWorldBuilder.SmallLife.cs` from `Assets/Iwatsuki/Layout/iwatsuki_smalllife.json`; every item has its own seed, made from its id. No sound, no story, no
new light, no external file.

## Built

| Thing | What | Shader (all vertex work, clock = `_IwWind`) | Scenes |
|---|---|---|---|
| Cloth in the wind | 45 props: shop banners, laundry stands, tarpaulins; laundry on the balconies of 16 houses near the routes (561 pieces); 36 scaffold sheets over the shop at the station road; in the game scenes also the café's two banners and its ice flag | `IwCloth`, `IwHidden` | all three |
| Insects | midges and moths at 12 street lamps and 3 places with vending machines; they glow only near the lamp | `IwInsects` | evening, night |
| On lit panes | 7 moths and lacewings on machines and phone box; one gecko that walks a few cm every half minute | `IwSitter` | evening, night |
| Old tube | `lamp_sec_lane_mound_R03` stutters every 22 to 70 s, at most three dark moments in a second | `IwLampDip` + `IwSmallLife.cs` | evening, night |
| Drips | two hoses (under the scaffold, noodle shop): drop, ring, wet spot | `IwDrip` | evening, night |
| Noodle shop | curtain 手打そば outside, kitchen fan, a little steam. At night the shutters are down: no curtain, no steam, the fan stands still and dark | `IwCloth`, `IwRotor`, `IwSteam` | evening, day (fan body: all) |
| Television | bluish light behind the curtains of three upstairs rooms, a new shot every 2 to 9 s | `IwTvGlow` | evening, night |
| Bats | 5 at the moat and the lane | `IwBirds` | evening |

**Dropped:** a flight of crows (built, but 80 m away it did not show: 10 pixels of sky in four pictures; the list `crows` in the data file is empty, builder and shader still know it), wind chimes and insect zapper (nothing without a sound), blur of the outdoor units' fans, cobwebs, a curtain for the sweets shop (its own hangs inside = closed), a curtain that breathes in an open window
(reads as a person).

## When it rests

| Case | What happens |
|---|---|
| Pause, scene change | Everything reads game time (`_IwWind.w` = `Time.time`), so `timeScale` 0 holds it. The component is part of the scene and lets go of the rig switcher in `OnDisable` |
| Menu | everything under `SmallLife/Live` is off while `MenuRig` is active; cloth stays, it is part of the houses |
| Out of view | nothing runs on the CPU: movement is in the vertex shader of renderers that the frustum, the occlusion data and a LODGroup (22 to 110 m) end. The scaffold sheets have no such end, they stand for a part of the house. The tube sleeps beyond 60 m |
| Per frame | one `Update`: two comparisons, no search, no garbage (test: 20000 calls) |
| Quality Low | `lodBias` 0.5 halves the LOD distances; the component passes the share on (`_IwLifeReach`), so insects, sitters, drips, steam and television light still fade out before they end |
| "Reduce screen effects" | the tube burns steadily; a stutter that has begun ends in the same frame. Also steady when the camera draws no depth picture (the proposal FR-63 to drop AO on Low). Nothing else here flashes |
| Café closed / open | banners and ice flag are children of the café's props: `CafeHours` switches them with the rest (evening, `night_open`, day) |

## Cost

19 views of the evening scene with occlusion data (`IwDrawCount`), after against before; no light, no shader pass over the screen except the tube's box while it is dark (0.05 to 1.6 s).

| | mean | worst view |
|---|---|---|
| triangles | +0.28 % | +2.3 % `scaffold_near`; most in number +3.8k `home_lamp` (+0.6 %) |
| draws | +0.6 % | +11 of 1608 `noodle`; +1.6 % `scaffold_near` |
| shadow triangles / draws | +0.3 % / +0.2 % | +1.0 % / +5 `laundry7` |

52 renderers and 8.5k triangles of its own in the evening, 2 textures of 512 x 256. (Counted with the crows, one draw more than now.)

## From lightmap to light probes

| Renderers | Before | Now |
|---|---|---|
| Laundry on 16 houses (`World/SmallLife/Cloth/Cloth_b_*`, one renderer per house) | part of the house chunk, lightmap | light probes |
| Scaffold sheets (`World/SmallLife/Cloth/ScaffoldNet_*`, one renderer) | part of the chunk `b_mound_apartment80s`, lightmap | **lightmap of its own (UV2, 6 texels per metre, side of the street): needs a new bake of evening, night (both states) and day**. Until then it stands on probes and is dark beside its lamp. Tried in a small lab bake: same brightness as round 1 (`after_lab_scaffold_evening.jpg`) |
| Banners, laundry stands, tarpaulins, café banners | light probes | light probes; only `BatchingStatic` is gone |

The house chunks keep their lightmaps and UVs. The old cloth slots stay in them with the material `<name>_Still` (`Iwatsuki/Hidden`): it draws nothing, casts nothing, and is cut out in the bake.

## The integrator must run

1. Nothing in Blender. `python3 Tools/world/textures/small_life.py` only if the two textures should be drawn again (they are in the commit).
2. Merge P3 and P4 first, then `IwMaterialBuilder.BuildBatch` (new `looks/cloth.json`), then `IwWorldBuilder.BuildAllBatch` (or `IwWorldBuilder.PatchSmallLifeBatch [-iwScene Evening]` in a built scene, one minute per scene, no bake).
3. `GameAssembler` (café banners and ice flag get their cloth there), then the bakes of evening, night and day (see above), `PatchPerfBatch`, `OcclusionBatch`.
4. `Iwatsuki.EditorTools.IwSmallLifeTests.RunBatch`, `IwWorldValidate`.
5. **No generated file is in this branch**: the builder writes `Assets/Iwatsuki/Generated/SmallLife/`, `Generated/Light/SmallLife_*.asset` and 10 changed `Materials/IW_Fill_*` (Nobori, Towel, Shirt, Tarp) again. They belong in the merge commit.
6. One-line hooks in files of others: `IwWorldBuilder.cs` (`BuildSmallLife(...)` after `BuildGroundFx(...)`; `files.Add(SmallLifePath)`), `IwShadowMerge.cs` (`"Iwatsuki/Hidden"` in `NoShadow`),
   `GameAssembler.Cafe.cs` (one line in `CafeProp`), `IwWorldCapture.cs` (field `at`, `IwSmallLife.Pose`). `git merge-tree` finds no conflict with P1 to P9 as they stood at 08:15.

What the builder does not find is a WARN `small life: ...` in the build log. Checked against the other branches:

- **P3** (its new FBX, piece by piece): laundry `IW_Bldg_ClothWhite / Blue / Pink / Yellow / Grey` has the same names, colours and numbers of pieces on the same 18 houses; the scaffold sheets, the six television windows and the
  front of the noodle shop are where they were; `IW_Bldg_SteelDark`, `PipeGrey` and `ACBody` (curtain rod, hose, fan body) are still in its registry. **Do not delete the `.mat` files of these three nor `IW_Bldg_Cloth*`**: P3's
  result calls them unused. P3 took the painted curtain out, so the real one is the only one (evening and day).
- **P4**: the new machines keep `IW_Vend_Front_*` for header and milk plate; the header lies in front of the clear panel, so moths and gecko sit 2 cm before the glass, not behind it. Look at `vend_near` once after the merge.
- **P1, P6, P7**: no lamp, prop or café banner used here changed its id, place or colour.

## Checks

| Check | Result |
|---|---|
| `IwSmallLifeTests.RunBatch` on the three patched scenes | 49 PASS, 0 FAIL: data ids, tube (at most 3 dark moments a second, starts 0.38 s apart or more, dark 1.6 % of the time, steady with the option), shaders compile, no shadow, collider, light or static flag, every end by distance, menu, open and closed noodle shop, 0 bytes in 20000 calls. After this run only the crows were taken out of the data |
| `IwWorldValidate` (before the last changes to data, fades and tube) | 0 FAIL, 1 WARN (the day scene of this tree is not baked) |
| Compile (`wcompile.sh`) | 12 assemblies ok |
| Moths | median 1.3 to 1.7 m/s, at most 6 (computed; 8 before the last change) |
| Tube seen from the road beside it | the road gets 11 % darker for a tenth of a second, the whole picture 6 % |
| `check_secrets.py` | OK before every commit |

Not run here: a full bake, `GameAssembler` with the café's cloth in the game scenes (tried on the café props in a lab scene only), quality Low in a player (the shaders' share is a line of code and a test of the LOD distances is
missing), the built player, anything with the open café at night on screen.

## Asks

- P1: when `lamp_sec_lane_mound_R03`, `lamp_rail_road_R00` or a machine light moves or changes colour, small life follows after a patch; the box of the old tube covers 7 m round the lamp.
- P4: new banners and laundry move by themselves when their prop is `Prop_Nobori*`, `Prop_LaundryPole*` or `Prop_BlueSheet` (or add a line to `kit_cloth`).

## Lines for the tracking files

- LIGHTING.md: "Moving cloth (FR-381): laundry near the routes stands on light probes, one renderer per house; the scaffold sheets of `b_mound_apartment80s` have a renderer and a lightmap of their own. House chunks keep
  a slot `*_Still` that draws nothing. The old tube at `lamp_sec_lane_mound_R03` is a box that takes baked light away, not a light."
- HANDOVER.md: "Small life (P10): data `iwatsuki_smalllife.json`, builder `IwWorldBuilder.SmallLife.cs`, tests `IwSmallLifeTests`. `IW_EXTRA_SHOTS` views may have `at` (seconds): views 0.1 s apart make a series."
- HUMAN_TODO.md: "In the game, evening: stand under the lamp at the lane by the mound for a minute (midges, a stutter of the tube), at the three vending machines (moths, gecko), look up at the scaffold on the station road and
  at the noodle shop. Does anything flicker, look like a glitch, or draw the eye too much?"
- CREDITS.md, own drawings: "`SmallLife_Creatures_Color.png`, `SmallLife_Noren_Soba_Color.png`: own drawings, `Tools/world/textures/small_life.py`" (the lettering uses the font named in that script, already in CREDITS).
- DECISIONS.md: FR-380..FR-389 are in the branch.

## Not happy with

- The scaffold sheets are cut-out nets: where one hangs in front of a lit sign or window (the vertical sign beside the shop at the station road), its holes shimmer a little when it moves. The brightness of the sign stays the
  same (42.2 to 42.5 over 1.4 s) and round 1 did it as soon as the player walked. If it draws the eye in the game, set `swing` of `IW_Bldg_ScaffoldNet` in the data file to 0.4.
- Laundry in back yards is so dark in the evening that its movement is hardly seen. It costs nothing more, so it stays.
- On quality Low the laundry of a balcony ends at 55 m instead of 110 m without a fade.
- Bats were judged in one picture and by numbers only, not in a moving one.
