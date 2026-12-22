# Package I: result (world generators, café papers)

Branch `fr/i`. No scene, map picture or lane file is committed: they come from the batches below.

## Findings

| Finding | State | How | Check |
|---|---|---|---|
| 07-1 start on a driving line | done (needs world build) | Layout spawn `start` (0, 0.15, -3.3) on the south pavement of Route 122, facing 290: the first picture is the street down to the P1 crossing. Last in the list, so reflection probes and the fallback stay on `origin`. Player line in `IwWorldBuilder.Runtime.cs` | `validate_layout.py` (on a pavement, off every carriageway); `check_walkable.py` (clear circle); GameplayTests "FR 07-1" (3.07 m from the nearest driving line, `origin` 0.16 m) |
| 07-6 stop lines | done (needs lanes, world build) | One sign in `build_junctions`. All 7 lines at P1 and P7 moved to the arriving half; gratings, patches and paint wear beside them moved along (only on r122, r122_w, rail_road, p1_south, pref2) | `validate_layout.py`: the old layout fails with 7 errors, the new one passes |
| 12-1 town-wide meshes | done (needs world build, bakes) | `wlib.split_wide`: 18 meshes in 60 m cells, the mound trees in 30 m cells, `<name>_cXX_ZZ` | `fbx_diff.py` old / new: "split, all faces the same" (position, UV, normal, material) for all but two: `Streets_Walls` (the hoarding's text, 13-5) and `Streets_Markings`. Corrected in fix round 2 (I-C2): `Streets_Markings` changed by more than the 7 stop lines of 07-6. 45,792 of its 91,426 triangles are gone and 45,766 are new (45,522 differ in position only), because the paint wear of the five roads named in 07-6 was rolled again. Not visible in play: painted pixels in a top view at 4 px/m 36,474 before, 36,437 after. streets_preview wirecheck, manholes, coplanar: same numbers as before |
| 13-5 part (3) detour sign | done (needs materials, world build) | Kit `Prop_DetourBoard` (歩行者通路 岩槻駅 → / 歩行者は通れます　車両通行止め) on the west panel of the hoarding, next to the gap. Kit props are not static: no bake depends on it. Two mistakes found beside it are fixed: the text 工事中 on the hoarding was mirrored on the town side, and the 岩槻駅 board on Route 122 faced people who walk away from the station | `check_clearance.py` 0 hits |
| 14-3 papers of 2026 | done | `cafe.py` computes all weekdays from 2025 and stops if `IwCalendar.StartYear` differs; rota, newspaper, festival, calendar, `cafe.json` | GameplayTests "FR 14-3" (old file: "Tuesday 11 August" fails) |
| 14-6 allergy table | done | Full food names, eight allergens in full, real marks, same atlas cell | asserts in `cafe.py` (no overlap) |
| 14-7 rubbish and notice boards | done | ごみ収集所, もえるごみ 月・木, 資源物1類 水, 資源物2類 金; 回覧板 on the fixed board is now 交通安全 | looked at |
| 14-9 石田印房 | done | 久禮田印房, same sign cell | see "Not proven" |
| 14-10 repeated names | done, wider than the verify entry | 9 shops and 5 apartment blocks renamed, so every name stands on one building. Three free names of the pool, eleven new ones; the pool's free names with common surnames are left out, because such a name caused 14-9 | `validate_layout.py`: no name twice within 100 m (old layout: 6 errors) |
| 14-11 small Japanese errors | done | Photo caption, festival organiser, upright ー on the two café flags, small kana in vertical signs (スナック夕霧) | looked at |

## Nothing else moved (old against new files)

- Unchanged generators reproduce the committed files: 13 building, 12 street, 4 nature chunks, 173 kits (by face content), all textures and JSON byte for byte. One
  exception: `Assets/Iwatsuki/Art/Kit/Prop_Instances.json` on the branch is older than the café patch of the layout (`pr_bicycle_059` instead of
  `pr_cafe_bike_1`, `_2`). Written again in fix round 2 (I-C1): the two bicycles at the café get frame colours 1 and 4.
- Layout: only the items named above differ. Buildings: 7 sign faces in 3 chunks have new UVs, the other 10 chunks are the same.
- Kits: one new, 173 the same. Lanes from the new layout (`--out` in a scratch file): same lanes, connectors and signals, points move by up to 0.1 m, `check_lanes.py` PASS.
- Footsteps: three ground cells (`Nature_Ground_c11_10`, `_c13_08`, `_c14_08`) now sound like grass. They are mostly grass; before, one surface counted for the whole town.

## The integrator runs, in this order

Package H's `Tools/rebuild_all.sh` has these stages (`--from data`). By hand:

1. Derived data: `Tools/world/traffic/build_lanes.py`, `check_lanes.py`, `Tools/game/map/build_map.py` and its test (after packages E and J are merged).
2. Only if the generators changed again in the merge: `build_layout.py`, **then** `cafe_layout.py`, `buildings.py`, `streets_build.py`, `nature_build.py`, `cafe_build.py`,
   `check_clearance.py`, `check_walkable.py`. These need `scipy` in the bpy venv.
3. Unity: `IwImportRules.ReimportBatch`, `IwMaterialBuilder.BuildBatch` (new `IW_Sign_Detour.mat`), `IwWorldBuilder.BuildAllBatch` (new `Generated/Kit/Prop_DetourBoard.prefab`),
   `RailScenes.BuildAllBatch`, `GameAssembler.AssembleAllBatch`, `IwWorldBuilder.BakeEveningBatch`, `BakeNightBatch`, `BakeDayBatch`.
4. `IwWorldValidate.ValidateBatch`, `GameplayTests.RunBatch`, `IwTrafficTests.RunBatch`, `IwWorldCapture.CaptureBatch`, `look_check.py`, `walk_mean.py`, LOOK_LOG row.
   Compare the render census (12-6) before and after at the lanterns on Prefectural Road 2 and at P7: triangles should at least halve.

## Not proven here

- No Unity run: the split in the scene, the new lightmap packing and the picture. A mesh wider than 341 m was scaled down in its lightmap page (512 px at 1.5 texels/m). Its
  light gets sharper with the cells, so walk_mean may move a little.
- The two GameplayTests checks compile and their logic was run in Python on the old and new data, not in Unity.
- Shop names: the web search found no shop with a new name, but it is fuzzy (it does not find the known 石田印房 either). A person should look before release.

## Asks

- Lead / Melvin (story, not changed): the rota on the staff board gives the new hire the 15th off, and the 15th is the first game day. The CCTV picture shows 08/11 and the
  fridge log ends on the 12th.
- Not in any finding, not changed: the two 40 signs on Route 122 (`pr_signround_003`, `_004`) stand on the wrong side for the drivers they face.

## What a tester should look at

- New game: you stand on the pavement, the crossing with its green light ahead, no car passes through you.
- P1 and P7: every stop line lies in front of the waiting cars, on the left half of their road.
- South of P1: the board on the hoarding reads the right way round, the arrow points to the gap, the gap leads on to the station.
- Walk Route 122 from the café to P1 in the evening: no hole or dark seam every 60 m in roads, walls, wires or weeds; nothing pops at the edge of the view.
- Café: rota 10(日) to 16(土), newspaper 8月11日（月）, allergy table readable when you inspect it.

## Lines for the tracking files

- HANDOVER "Phase W": "Town-wide meshes are cut into cells at export (FR-91): look for `Streets_Walls_c08_09`, not `Streets_Walls`. `Tools/world/blender/fbx_diff.py <old> <new>`
  shows what a generator run changed. Restore unchanged FBX files before a commit (their time stamps differ, W23)."
- HANDOVER, setup: "The bpy venv needs `scipy` (fill_u2, check_walkable, cafe_clearance, audit_empty). After `build_layout.py` always run `cafe_layout.py`."
- WORLD.md, spawns: "`start` = the player's first position (FR-93); `origin` = the Street View spot, for captures and tests."
- HUMAN_TODO: "Look over the 12 new invented names (rare surnames, plant names) in `Tools/world/layout/NAMES.md` (FR-94)."
- LOOK_LOG: one row after the bakes (new light packing by the cells).
