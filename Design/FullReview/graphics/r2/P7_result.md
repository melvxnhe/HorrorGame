# P7 result: the café, graphics round 2

Branch `fr/p7`, base a5e7d960. Decisions FR-350..FR-358. Pictures (before | after, JPEG 85): `/home/user/fr_work/graphics/r2/P7/`; the lab scripts and scenes are in `/home/user/fr_work/scratch/p7`.

## Built

| Change | What it is | Where |
|---|---|---|
| Lamps in lacquer, brass, steel and stone (FR-350) | A table of up to 40 lamps (place, size, colour, cone, room) that the material turns into sharp mirror images. No light, no shadow, no bake. It follows the switches, the corridor's sensor and the open / closed state, and it is drawn at 0.65 in the open night café as the lit materials are (FR-358). The lamp bodies are out of the probes. | `IwRoomLamps.cginc`, `IwRoomLamps.cs`, `IwInterior.shader`, `GameAssembler.CafeLamps.cs`, `cafe_place.lamp_images()` |
| Panes that mirror the room from inside (FR-351) | From the street they are as clear as before. | `IwInteriorGlass.shader` |
| Kitchen in use (FR-352) | White tiles with joints to 1.9 m, scratched steel, sink, range, hood and dishwasher as shapes, toaster with glowing rods, microwave, water heater and gas hose, plates in a wire stand, cup rack, trays of eggs, sacks, oil can, tape with names, lists and notes about the work. | `cafe_work.py`, `textures/cafe.py` (`work_prints`, `work_steel`, `white_tile`) |
| Staff room and corridor (FR-353) | Wall fan, small fridge with kettle and cup noodles, router and cables, folded chair, plain clock; pipes, cleaning list, squeegee and brush. | `cafe_work.py` |
| Yard (FR-354) | Meters and conduits, tap and hose, cloths on a pole, a crate to sit on with an ash can, water bottles, two pots, broom, cartons in a bundle, a second bulkhead lamp. | `cafe_work.py` (`Small_Yard`) |
| Shelves over the back bar (FR-355) | Cups in stacks, bags of beans, jars, tins, a crate, a plant, in groups. | `cafe_dress.shelf_goods()` |
| Street lamp of the closed café (FR-356) | Three narrow cones that fit the side window; the patch on the wall above it is gone. | `cafe_place.py` |
| Shop window (FR-357) | Half curtain of linen on brass rods, lit through. | `cafe_work.half_curtain()` |
| Back rooms of the open night café (FR-358) | They came out up to 1.8 times as bright as in the evening (white walls, bounce x 5.5): three lamps have a share of their own. | `cafe_place.LATE_WHITE` |

## Dropped or left

- **Taken out: the damp wall feet of the yard, the stain of the rain pipe (round 1, IN-9) and its material `IW_Cafe_ExtStain`.** They were sheets 2 mm in front of the plaster, and every lab bake left them as black
  slabs with hard edges, at 3 and at 8 texels per metre. The cause was not found, and whether round 1's full bake had the slab at the rain pipe too was not looked at. The pipe cover, vent and run-off
  beside the back door (commit b4248d19) went with them: the run-off was such a slab, the cover came out dark brown. The wall beside the back door is as plain as before.
  **No Unity picture of the yard without the sheets has been made** (no free editor slot): checked are the exported mesh (0 faces of the material left), `cafe_build.py` (0 failing) and a Blender view of the shapes,
  `yard_shapes_blender_after.jpg`. The night layout test ran before this step as well.
- The small things end earlier: kitchen 6.8 m, staff room 5.6 m, yard 13 m (half of it on the lowest quality, `lodBias` 0.5; still further than the corners of the room).
- Not touched: item models at 1 m, the pastry case, the toilets.
- Seen, not new, not changed: in the dark closed café the pane of the staff door and a small thing on the kitchen shelf (by its place and size the glass syrup bottles) stand out as pale strips. They do so in the older committed night pictures too (set `cafe`).

## How it was measured

Lab scene: the evening and night scenes cut down to 30 m round the café, the café put in by the real `GameAssembler` steps, quick bake (`-iwBakeQuick`), pictures 640 x 360 with the
game's camera and filter. "Before" is the untouched evening scene with its full bake, same cameras. **No full bake of the new café has been made.**

## Brightness (mean of 255)

| Evening | before (full bake) | now (quick bake) | | before | now |
|---|---|---|---|---|---|
| tables | 46.7 | 48.0 | kitchen | 48.6 | **72.5** |
| booths | 48.5 | 49.5 | kitchen, sink / range | - | 73.6 / 60.2 |
| queue | 51.8 | 53.1 | corridor | 34.7 | **56.5** |
| siphon counter | 58.6 | 58.0 | staff room | 31.1 | **43.3** |
| behind the bar | 52.0 | 50.3 | yard | 34.1 | 35.3 (with the black sheets, before they were taken out) |
| till / back bar | 48.6 / 45.6 | 48.2 / 42.9 | street, 10 m from the front | 43.2 | 45.2 |

The guest room stays within 3 of 255; the back rooms are brighter on purpose (FR-352, FR-353). The glass of the shop window from the street: median 45 -> 57, target 60 (measured in an earlier lab picture
of this package, not again in the last one).

| Open night café | bounce as it was | **now** | evening |
|---|---|---|---|
| kitchen | 120.1 | **76.8** | 72.5 |
| kitchen, sink | 123.3 | **77.5** | 73.6 |
| staff room | 79.8 | **47.9** | 43.3 |
| corridor | 97.4 | **50.9** | 56.5 |
| tables / siphon counter / booths | 55.2 / 63.9 / 58.6 | 54.0 / 61.1 / 58.3 | 48.0 / 58.0 / 49.5 |
| street, 10 m from the front | 44.8 | 44.1 | 45.2 |

Closed night café: tables 14.7, queue 7.7, kitchen 4.8, side passage 27.9, yard 6.2 (step before: 14.7, 7.7, 4.8, 27.3, -). Only the lamps that are left on are mirrored.

## Triangles, draws, textures (`IwDrawCount`, evening scene, after occlusion)

| View | triangles | draws | View | triangles | draws |
|---|---|---|---|---|---|
| in_street | 412k -> 417k (+1.2 %) | 1649 -> 1614 (-2.1 %) | in_kitchen | 117k -> 128k (+9.9 %) | 388 -> 368 (-5.2 %) |
| in_front | 303k -> 310k (+2.3 %) | 1287 -> 1271 (-1.2 %) | in_siphon | 139k -> 151k (+8.3 %) | 431 -> 411 (-4.6 %) |
| in_tables | 294k -> 299k (+1.6 %) | 1086 -> 1055 (-2.9 %) | in_boothtable | 74k -> 80k (+7.4 %) | 361 -> 347 (-3.9 %) |
| in_queue | 194k -> 199k (+2.4 %) | 611 -> 580 (-5.1 %) | in_yard | 319k -> 333k (+4.5 %) | 1354 -> 1343 (-0.8 %) |
| in_behindbar | 417k -> 422k (+1.1 %) | 1533 -> 1502 (-2.0 %) | in_staff | 134k -> 140k (+4.1 %) | 516 -> 502 (-2.7 %) |
| in_booths | 135k -> 140k (+3.4 %) | 519 -> 488 (-6.0 %) | in_corridor | 282k -> 293k (+3.8 %) | 883 -> 881 (-0.2 %) |
| in_sofa | 156k -> 161k (+3.1 %) | 551 -> 543 (-1.5 %) | n_passage | 242k -> 245k (+1.1 %) | 1014 -> 991 (-2.3 %) |

- Counted before the sheets of the yard were taken out: views that see the yard now have up to 526 triangles less (chunks 60 812 -> 60 286).
- **Over the budget of +2 % triangles:** every view inside the back rooms and some of the guest room (worst fixed view `in_kitchen`, +11.6k). They stay far below the street views (412k), and the draws fall
  in all but one (`n_sink` +0.2 %; shared materials with the colour in the vertices). If triangles have to go: `shelf_goods` 2.6k, stools 2.4k, `Int_Lamps` 1.9k.
- All 43 views: triangles +1.0 to +13.6 % (`n_booth`, 92k -> 104k), draws -7.0 to +0.2 %.
- Textures of the café registry: 74.1 -> **75.3 MB (+1.2)**: new `Cafe_WhiteTile` 0.50 and `Cafe_WorkSteel` 1.00, dropped `Cafe_Brushed_Normal` 0.33. Per view (own café textures that are loaded, half of
  what the Editor counts): kitchen 63, staff room 62, corridor 55, yard and guest room 65, shop front and street 67 MB; at most +1.2 MB in each.
- Pixel cost: a polished material (`_LAMPS`) and the panes run through up to 40 lamps per pixel, those of other rooms are left at once. Not measured on a graphics card.

## Tests

| What | Result |
|---|---|
| `GameplayTests.RunBatch` | **215 PASS, 0 FAIL**, two of them new: the mirrored lamps follow the wall switch in the open café (2, switch off 1), and after closing time only the lamps left on are mirrored (1, switch on 2) |
| Both café states in one lightmap layout (night lab, quick bake) | PASS: 85 renderers, 1 page, **0 differ**; bake 0 FAIL. Run before the sheets of the yard were taken out |
| Evening lab, quick bake | **1 FAIL**: "no black light probes beside the roads (GR-1; at most 1 %)", 7 of 531. The probes stand on the road at `b_r122n_14..16`, not in the café; the lab scenes of the earlier steps failed the same way (6 and 7), the night lab passes (1 of 499). Probably the town cut off at 30 m, **not proven: read this line in the full evening bake** |
| `cafe_build.py`: clearance and wall-hung things / one-sided faces | 0 failing checks, 49 things on 11 walls, 0 interpenetrations / 0 failing rooms |
| Lamps in the table | 40 of 40 in the open café, 9 in the closed one, 5 follow a switch. **The table is full**: one lamp more needs a larger `IW_ROOM_LAMPS` and `IwRoomLamps.Most` |
| `restore_cafe_ids.py --check` | lab scenes 96 of 96 and 34 of 34 linked; evening 249 of 249, night 210 of 210. `Iwatsuki_Day` 14 of 94: the same in the base tree (its bake is older than its scene), the day bake repairs it |
| `GameplayTests.RunLoadBatch` (play mode, real night town) | not run: it needs the assembled scene with its real bake |

## What the integrator runs, in this order

1. Merge `fr/p7`. Conflicts are likely only in `DECISIONS.md`. Files of others that are touched: `GameplayTests.cs` (9 lines in `TestCafeHours`), `CafeHours.cs` (2 lines).
2. `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py` (textures, chunks, kit, registry, `cafe.json`, both checks; about a minute). It gives the committed JSON files again.
3. `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch` (new materials with their `_Night` and `_Late` states: commit them).
4. World build: the chunks `Cafe_*` have three new objects (`Int_Lamps`, `Small_Staff`, `Small_Yard`) and new material slots.
5. `Game.EditorTools.GameAssembler.AssembleAllBatch`, **before** the bakes (light texels, lamp table, pane material `Cafe_GlassClear`).
6. Bakes: evening, night (both states: takes twice as long) and day. All three are needed: walls, lamps and the half curtain changed.
7. `OcclusionBatch`, `restore_cafe_ids.py --check`, `GameSceneChecks.RunBatch`, `GameplayTests.RunBatch` and `RunLoadBatch`, pictures.

## For others

- P1: the café from the street (`in_street`) goes from 43.2 to 45.2 in the evening.
- Look at after the full bake: the yard (`in_yard`, walls without dark slabs), the kitchen by night (77 in the quick bake) and the half curtain from the street.
- Numbers to turn: `LATE_WHITE` (back rooms at night), `lamp_images()` (last factor of each lamp), `mixed_2` / `mixed_3` in `cafe_place.py`; `_Lamps` per material.
