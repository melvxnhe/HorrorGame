# LO far versions and draw calls: result of graphics round 2

Branch `fr/lo` (base 5bf15221). No new light bake, no FBX and no texture changed. Decisions FR-270..FR-274.
Pictures: `/home/user/fr_work/graphics/r2/LO/<time>_<view>[_1080]_old|new|merged.jpg` and `..._diff_x8.jpg` (difference to `old`, eight times as strong).
`old` = no occlusion data, near versions everywhere, layers as before; `new` = as the scene draws now; `merged` = the same with the shadow casters of a
player build, made in the Editor (no screenshots of the player itself).

## Built

| Change | What | Where |
|---|---|---|
| Houses hide things (FR-270) | 119 houses and walls had a pane, a fence or a curtain in their mesh and so hid nothing. Their opaque parts are occluders now, while the occlusion data is computed. Smallest occluder 3 m (was 4). Data 5.6 -> 8.6 MB per scene | `IwWorldBuilder.Perf.cs` `Solids` |
| Low things (FR-271) | New layer 10 `LowProp`: 29 kit pieces under 0.65 m high end at 100 m (`SmallProp` 200 m); wide low plants count as small, so their sun shadow ends at 40 m like that of the others | `KitLayer`, `IwDrawDistance` |
| Far versions (FR-272) | Wood on the mound from 60 m without twigs under 3 cm (41.1k -> 27.3k triangles of a mean view); shop rooms from 45 m without rods under 3 cm, crumbs and level faces (4.7k -> 3.5k) | `IwWorldBuilder.Far.cs` |
| Roof parts (FR-273) | Cells of 60 m that end at 130 m (19.9k -> 2.1k) | `IwWorldBuilder.Far.cs` |
| Shadow casters (FR-274) | In a player build the parts of a house or prop share one or two casters: 9,653 -> 1,959 material slots | `IwShadowMerge.cs` |
| Counting tool | `IwDrawCount.CountBatch`: triangles and draws of a view list in the Editor, about 1 minute per scene | `IwDrawCount.cs` |

The distance system is the one that was there (`IwDrawDistance` layers, LODGroup ends of `EndAt`). Far versions take their light from the probes of the near one; neither has a lightmap. The café's small
things already end at 30 m (V6); the houses now hide them earlier.

## Numbers

**Render census** (Linux player, evening, quality 2, 640 x 360; mean over the directions of a place). 60 of 64 views: the tool wrote 0 for `home_000` (before), `home_270` and `cafe_inside_315` (after)
and counted a neighbour twice, so those views and `cafe_inside_180` are left out on both sides.

| Place (views) | Draw calls | Batches | SetPass | Triangles | Shadow casters |
|---|---|---|---|---|---|
| home (6) | 14712 -> 5555 (-62 %) | 8899 -> 4430 (-50 %) | 6972 -> 3232 (-54 %) | 4.97M -> 3.66M (-26 %) | 6282 -> 1758 (-72 %) |
| p1 (8) | 11893 -> 7717 (-35 %) | 7379 -> 6238 (-15 %) | 5848 -> 4979 (-15 %) | 3.83M -> 3.43M (-10 %) | 4659 -> 1342 (-71 %) |
| r122_bus_stop (8) | 16443 -> 7348 (-55 %) | 7986 -> 5671 (-29 %) | 5396 -> 3955 (-27 %) | 4.92M -> 4.14M (-16 %) | 10956 -> 2411 (-78 %) |
| p7 (8) | 18525 -> 9599 (-48 %) | 9917 -> 7794 (-21 %) | 6578 -> 5501 (-16 %) | 5.24M -> 4.66M (-11 %) | 11356 -> 2549 (-78 %) |
| cafe_inside (6) | 17791 -> 6739 (-62 %) | 9641 -> 5590 (-42 %) | 5971 -> 3722 (-38 %) | 4.91M -> 3.76M (-24 %) | 11651 -> 2529 (-78 %) |
| pref2_lanterns (8) | 15576 -> 6395 (-59 %) | 8612 -> 5093 (-41 %) | 5743 -> 3371 (-41 %) | 4.58M -> 3.10M (-32 %) | 8899 -> 2097 (-76 %) |
| mound (8) | 12232 -> 2841 (-77 %) | 8062 -> 2309 (-71 %) | 6499 -> 1664 (-74 %) | 4.18M -> 2.49M (-40 %) | 4035 -> 1106 (-73 %) |
| plaza (8) | 14643 -> 9076 (-38 %) | 8706 -> 6994 (-20 %) | 6107 -> 5167 (-15 %) | 4.13M -> 3.70M (-10 %) | 6614 -> 1903 (-71 %) |
| **mean of 60** | **15159 -> 6960 (-54 %)** | 8609 -> 5549 (-36 %) | 6118 -> 3981 (-35 %) | **4.57M -> 3.61M (-21 %)** | 7996 -> 1950 (-76 %) |
| worst (`plaza_270`) | 43516 -> 29323 (-33 %) | 27617 -> 22481 (-19 %) | 19730 -> 17538 (-11 %) | 11.55M -> 10.56M (-9 %) | 18280 -> 4122 (-77 %) |

Draw calls fall in every view. Triangles rise in three (`p7_180` +0.7 %, `pref2_lanterns_045` +4 %, `plaza_180` +12 %): probably
because a house now goes into the shadow map whole, where before only some of its parts did.
Counts, not frame rate: this machine has no GPU. `render_census.bat` on Windows has to show what they are worth.

**Editor count** (`IwDrawCount`, evening, what the camera itself draws, without shadow and depth passes; mean of 102 views **439k -> 294k triangles (-33 %), 1496 -> 923 draws (-38 %)**; 101 views fall, `li_vending` rises):

| View | Triangles | Draws | | View | Triangles | Draws |
|---|---|---|---|---|---|---|
| in_queue | 358k -> 195k (-45 %) | 1184 -> 628 (-47 %) | | in_kitchen | 478k -> 120k (-75 %) | 2344 -> 417 (-82 %) |
| in_behindbar | 1105k -> 413k (-63 %) | 3699 -> 1544 (-58 %) | | in_booths | 287k -> 137k (-52 %) | 1057 -> 538 (-49 %) |
| in_street | 830k -> 412k (-50 %) | 2711 -> 1658 (-39 %) | | li_axis | 367k -> 346k (-6 %) | 1124 -> 1118 (-1 %) |
| li_shopwalk | 639k -> 574k (-10 %) | 3275 -> 2700 (-18 %) | | li_vending | 448k -> 476k (+6 %) | 1522 -> 1741 (+14 %) |
| st_shop_doll | 229k -> 155k (-32 %) | 787 -> 453 (-42 %) | | st_origin_fronts | 846k -> 623k (-26 %) | 3165 -> 2284 (-28 %) |
| st_r122_long | 1148k -> 814k (-29 %) | 4819 -> 3139 (-35 %) | | st_pref2_long | 507k -> 467k (-8 %) | 2570 -> 2282 (-11 %) |
| st_lane_dark | 1194k -> 733k (-39 %) | 4634 -> 2062 (-56 %) | | st_lane_corner | 923k -> 529k (-43 %) | 3900 -> 1952 (-50 %) |
| higurashi_4 | 687k -> 253k (-63 %) | 1841 -> 491 (-73 %) | | kaneko_4 | 246k -> 212k (-14 %) | 684 -> 570 (-17 %) |
| gr_mound_foot | 1362k -> 851k (-37 %) | 5186 -> 2467 (-52 %) | | gr_willow | 1723k -> 1294k (-25 %) | 6788 -> 4500 (-34 %) |
| gr_vending | 144k -> 123k (-15 %) | 385 -> 365 (-5 %) | | st_mound_wall | 544k -> 340k (-38 %) | 1792 -> 765 (-57 %) |

Against what round 1 added in the same views (counts of V5 and V6, theirs without occlusion): `in_queue` -46 % after +11.5 %, `li_shopwalk` -10 % after +6 %, `st_shop_doll` -32 % after +10 %,
`kaneko_4` -14 % after +3 %, `st_r122_long` -29 % after +3 %, `st_pref2_long` -8 % after +5 %.

**Size.** Linux development player 929 -> 1029 MB: each town scene holds 43 MB of caster meshes (uncompressed) and more occlusion data.

## Pictures at the switch distance

Through the filter, `merged` against `old`; pixels that differ by more than 4 of 255. The views at the switch distances are `*_mound_foot`, `wall_*`, `st_lane_dark` (mound wood, 60 to 75 m), `hibari_*`,
`higurashi_*`, `kaneko_10` (shop rooms, 45 to 60 m) and the long streets (low things at 100 m, roof parts at 130 m).

| Views | Pixels over 4 | Largest |
|---|---|---|
| Evening 960 x 540: gr_mound_foot, hibari_2, hibari_4, higurashi_2, higurashi_4, in_behindbar, in_kitchen, in_queue, li_shopwalk, st_railroad, wall_rrd_00 | 0 | 2-4 |
| st_pref2_long, wall_mlse_00, st_origin_fronts, st_lane_dark | 1, 1, 3, 11 | 5-11 |
| li_vending, li_axis, st_r122_long, st_curve | 23, 28, 47, 72 (0.014 %) | 10-23 |
| gr_junipers, kaneko_10, gr_plaza_trees | 77, 117, 210 (0.04 %) | 18-31 |
| st_shop_doll | 1199 (0.23 %) | 11 |
| Evening 1920 x 1080: hibari_2, st_r122_long | 0, 266 (0.013 %) | 3, 24 |
| Night 960 x 540: gr_mound_foot, higurashi_4, in_queue, li_axis, st_lane_dark | 0, 0, 0, 0, 4 | 3-6 |

The spots are slivers one or two rows high at the far end of a street (five spots looked at five times enlarged: not to be told apart). `st_shop_doll` is not from this package: a planter and two flower stands beside the
camera are up to 11 of 255 darker with occlusion on than with it off, and the same 1219 pixels differ with the old occlusion data. Mean brightness is the same to 0.02 everywhere else.
No picture was taken while walking through a switch.

## The integrator must run

No light bake, no Blender. After the merge, on the scenes with the new bakes:
1. `IwWorldBuilder.PatchPerfBatch` (a full `BuildAllBatch` does the same). Writes 35 kit prefabs (layers), `Generated/Far/*.asset` (new, LFS by `.gitattributes`) and the three town scenes; it keeps the bakes.
2. `IwWorldBuilder.OcclusionBatch` as the last step, as always: about 1 minute per scene.
3. `Game.EditorTools.GameSceneChecks.ConfirmWorldBatch` when the scenes are not built anew (`IwWorldBuilder*.cs` and `IwWorldConfig.cs` count for the world stamp).
4. Player build as usual. The log must show three lines `FTF-BUILD shadow merge Iwatsuki_...: 18xx casters`. An incremental build keeps scenes: `BuildCallbackVersion` in `IwShadowMerge.cs` goes up with every change of its result.
5. Then a new `Tools/game/render_census_baseline.json` (`SAVE_BASELINE=1`).

Meshes: only new ones in `Generated/Far` (reduced copies of `Nature_MoundTrees*`, `*_shop_detail`, `*_roofkit_detail`) and the casters inside the player.

## Checks
- Compile check (`wcompile.sh`) 12 x ok; `check_secrets.py` OK.
- `PatchPerfBatch` and `OcclusionBatch`: every check PASS in the three town scenes; the bakes stayed. A second patch run changes nothing.
- `IwWorldValidate`: 151 PASS, 3 FAIL, 1 WARN. The FAILs are 19 banners per scene that do not wear the cloth of `Prop_Instances.json` (FR-252 is newer than the scenes I copied): **run `PatchPropsBatch`** if the
  scenes are not built anew. The WARN is the missing day bake.
- Two player builds with the shadow casters, census without exceptions. The scene checks of the build: 19 FAIL, all of them stamps of the
  generator code (step 3), so it was built with `-allowIncomplete`.

## Not done, options
- Far version of the house details (`Bldg_*_detail`): about 6k triangles of a mean view (2 %). They are lightmapped: with the next full bake as a second LOD level, not before.
- `plaza_270` and the plaza stay the heaviest views: open ground, little that hides. The next gain is there (backdrop and streets in one look).
- By my estimate the shadow map takes most of the triangles that are left. Less would need far casters without the small parts, or fewer cascades, and both change shadows.
- The three town scenes each hold the same casters. Shared assets would save about 60 MB of the player (estimate).
- Not run: day pictures, the walk sets, the whole game in the player, a census at night.

## Disturbance of other runs

22:21 UTC on 2026-12-22 I ran a census player (2 GB) outside the two Unity slots. The kernel killed the integrator's light baker for lack of memory: **`bake_d` ended with FAIL at 22:25:35 and the step chain
stopped there**. I stopped my player and touched nothing else; the day bake and all steps after it have to be started again. Since then my players ran only inside a slot, with 6 GB free.

`fill.sh` needs `rsync`, which is not installed; I copied with `tar` and the same excludes. After it 15 scripts of `FtfLook` had no class in the copied Library; a forced reimport of them helped.

## Lines for the tracking files
- HANDOVER.md (performance): "Shadow casters of houses and props are merged in player builds only (`IwShadowMerge`, FR-274): a shadow that is wrong in the player and right in the Editor comes from there;
  `IwWorldCapture -iwShadowMerge` shows it in the Editor."
- HANDOVER.md (traps): "The render census can write 0 for one view and count another twice (slow software frames). Leave such views out on both sides."
- LOOK_LOG.md: "LO: occlusion with opaque parts, far versions, merged casters; 23 evening and 5 night views, 0 to 0.04 % of the pixels over 4 of 255 (`st_shop_doll` 0.23 %, as before)."
