# Café fixes for review C2, Reviewer B (Design/PhaseC/reviews/REVIEW_C2_B.md)

Date: 2026-12-11. Worker: café modeller.

- I ran no Unity process and no git write command. I did not edit `docs/`, `Assets/Iwatsuki/Editor`, `Assets/Game/Runtime` or `Tools/game/cafe_shots.json`. M1 (the capture start-state hook) is the lead's.
- Offline compile: `TMPDIR=/tmp/cc_cafe bash Tools/game/compile_check.sh all` exits 0 (Game, Game.Editor).
- `python3 Tools/check_secrets.py` prints OK (6790 files).
- Build, run last: `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures --preview`.
  - The textures (`Tools/world/textures/cafe.py`) were rebuilt in this pass, before that run.
  - The build logs:
    - `export check: 5 chunks, 18 objects, 18 MBs made, all exported`;
    - `[clearance] OK (0 failing checks)`;
    - `[faces] OK (0 failing rooms)`.

## 1. Per finding

| Finding | Status | What changed (files) |
|---|---|---|
| **X1** interior wall faces never exported | **fixed** | `cafe_geo.shell()` now exports `o["Int_Walls"] = iw`. That object holds the NE, SW and back inner faces, the front bulkhead and the front exit sign. It gets the `Int_` lightmap scale.<br>**Guard 1 (build, hard stop before the export):**<br>- `cafe_geo.EXPECTED_OBJECTS` lists every object of every chunk.<br>- `cafe_build.check_groups()` fails if a chunk is missing an expected object, if an expected object is empty, if a chunk has an object that is not listed, or if any `MB` with faces was created while building the chunks and reached no chunk.<br>- `cafe_lib.MB` logs its creation line while `cafe_lib.TRACK` is set; `extend()` marks the merged MB as consumed.<br>- After each export, `check_fbx()` reads the FBX back and checks the `Model` node of every expected name (the same check the reviewer did with `strings`).<br>**Guard 2 (assembler):** in `GameAssembler.CafeChunks`:<br>- FTF-CHECK `cafe: Int_Walls renderer present (interior faces of the outer walls, review C2-B X1)`;<br>- FTF-CHECK `cafe: every exported chunk object has a renderer`, from the new `chunkObjects` map in `cafe.json`. A single-object FBX such as Cafe_Outside may collapse into the chunk root; then any renderer counts.<br>**Guard 3: the one-sided check (new `Tools/world/cafe/cafe_faces.py`, section 2).**<br>**Previews:** they now cull back faces like Unity (`cafe_lib.get_mat`: a back-facing sample is a Transparent BSDF). The previews would have shown X1. |
| **M1** captures show switch lights on | **not mine** | This is the lead's (`LightSwitch.ApplyNow`, `IwWorldCapture.BeforeCapture`). |
| **M2** POS screen = showcase tube | **fixed** | **New material** `IW_Cafe_ScreenPOS`:<br>- colour (0.05, 0.05, 0.06) on the Extra atlas;<br>- emission (0.30, 0.34, 0.38) × Extra emission;<br>- `_Night` dark.<br>**New Extra cells:** `pos` (an invented order grid: tiles, order list, 会計) and `card_screen` (タッチしてください).<br>The staff screen is now a quad facing −x on the screen housing, and the card-terminal screen is a +z quad. The showcase material is no longer used on either.<br>Files: `cafe_materials.py`, `cafe_geo.props()`, `textures/cafe.py` (`register_screens`). |
| **M3** blown siphon globes, dark cup wall | **fixed** | **New material** `IW_Cafe_LightGlobe`: colour (0.95, 0.88, 0.75), emission (0.80, 0.58, 0.36), `_Night` dark. It is used on:<br>- the 3 siphon spheres;<br>- the floor-lamp shade;<br>- the 3 new banquette pendants (M7).<br>**`IW_Cafe_LightWarm`:** emission 1.25 / 0.98 / 0.69 → **1.0 / 0.78 / 0.52**.<br>**`siphon_1..3`:** 0.5 / range 2.5 → **0.8 / 3.0**.<br>Files: `cafe_materials.py`, `cafe_geo.props()`, `cafe_place.lights()`. |
| **M4** green displays brightest, lit at night | **fixed** | **New material** `IW_Cafe_DisplayVFD`:<br>- colour (0.03, 0.06, 0.05);<br>- emission (0.10, 0.42, 0.36) × Extra emission;<br>- `_Night` dark.<br>**New Extra cells:** `vfd_customer` (ご注文 / 合計 ¥2,110) and `vfd_change` (お預り / お釣り), blue-green on a dot raster.<br>**Both displays** are now a PlasticBlack housing with a VFD quad.<br>**`IW_Cafe_LEDGreen`:** 1.5 → **(0.1, 0.9, 0.25)**. It stays on small LEDs (ice machine, AC units, emergency lights) and on the 12 × 7 cm time-clock display, which is a clock and stays on at night. |
| **M5** blotchy front floor bake | **fixed (steps 1, 2); hook for step 4** | **Step 1:** `down_*` (12) and `track_*` (4) have `shadows: "None"`.<br>**Step 2:** the three cross-ducts moved from y 1.6 / 3.4 / 5.2 to **2.1 / 4.3 / 6.3**. They now clear the cans at y 3.2 / 5.4 by ≥ 0.7 m and no longer collide with the cassette, the round duct or the detectors.<br>**Step 3** (DirectSamples 64 → 256, or Advanced filtering) is in `IwWorldConfig`, which is **not mine**. If the floor is still blotchy after steps 1-2, the lead should change it there.<br>**Step 4 is ready, not active:**<br>- `cafe.json` has a new key `floorScaleInLightmap` (6.67, the same as the interior).<br>- `CafeChunks` applies it to `Floor_*`.<br>- Set it to 13.3 in `cafe_place.content()` only if the floor is still blotchy. |
| **M6** 風除室 black slabs | **fixed** | **Side screen:** two 5 cm posts, a head and a sill (SteelBlack) around the glass (x 10.19-10.21).<br>**Pocket screen:**<br>- posts at x 9.28-9.33 and 10.12-10.17, with a head and a sill;<br>- glass at y 1.99-2.01, x 9.33-10.12.<br>The guest extinguisher's 消火器 sign is now a sticker on the glass (x 10.188).<br>See `Captures/world/cafe_lobby.png` (new view). |
| **M7** café does not glow from the street | **fixed (values); not measurable here** | **Lights (`cafe_place.lights()`):**<br>- front row `down_01..03` (y 1.0): 0.8 → **1.2**;<br>- `window_1..3`: 0.5 → **0.8**;<br>- `showcase`: 0.3 → **0.6**;<br>- paid for in the back of house: `mixed_2` 1.0 → **0.8**, `mixed_3` 0.9 → **0.7**.<br>**The optional pendants are added:** three small opal cones (`IW_Cafe_LightGlobe`, emissive only, no extra light) over the banquette tables at z 1.62-1.78. They are visible through the front glass (`cafe_interior_front.png`).<br>**Not measurable here:** the targets (glass band ≥ 45, café views ≤ 27, none above 32, with the ×1.3 gain) need the lead's bake and capture. |
| **M8** exit signs light nothing | **fixed** | `exit_front` and `exit_back`: range 1.5 → **3.5**, intensity 0.15 → **0.3**. With X1 fixed, the front sign's geometry exists again.<br>**Not added:** the optional 常夜灯 is a design call for the lead (see section 4). |
| **m1** back-of-house reflections | **fixed** | **Third probe** `cafe_probe_service`:<br>- box x 0.2-11.8, y 10.6-13.8, z 0-2.5;<br>- captured in the kitchen (1.8, 12.2, 1.3).<br>`IW_Cafe_KitchenPanel` smoothness 0.45 → 0.3. |
| **m2** fridge seam | **fixed** | `Cafe_Fridge_Door_Tall` 0.57 → **0.58** wide. The doors (hinges at y 10.82 and 11.98) meet at y 11.40 without overlapping, so there is no z-fight.<br>The face frame round the doors was also added (see section 2). |
| **m3** green stone looks topographic | **fixed** | `textures/cafe.py stones()`, StoneGreen only. It now has a verde look:<br>- one meandering main vein, 1.5-7 px wide (the width is value / gradient, so it is even along the line);<br>- a fine crackle of two noise families, faded by a mask;<br>- a light and dark mottle;<br>- vein colour (0.30, 0.42, 0.34).<br>The black stone and the marble are byte-identical to before (their random draws are untouched). |
| **m4** siphons read as black boxes | **partly** | **Done:**<br>- a coffee-filled lower bulb (`IW_Cafe_Coffee`, r 0.05) inside the glass bulb;<br>- the brass upright is 1 × 3 cm (was 2 × 8).<br>**Not done:** the denser lab glass (alpha 0.35). Transparency is set in `CafeGlassMaterial` for the one name `IW_Cafe_Glass`. A second registry glass would be opaque in IwMaterialBuilder. If wanted, the lead can give `CafeGlassMaterial` a second alpha. |
| **m5** queue arrows read as stray triangles | **fixed** | **New Extra cell** `queue_arrow`: a cream round floor sticker with a brown arrow towards the pick-up and 「お並びください」. Four of them lie in the queue lane (0.3 m), replacing the black triangles. |
| **m6** upper façade brown at dusk | **fixed (values)** | Two Baked K3000 points, `fascia_wash_1/2`, at local (3.5 / 8.5, −0.45, 3.85): 0.3, range 3.0, no shadows, open scenes only. They stand in for the sign box's spill on the mosaic. |
| **m7** chairs have no shadow | **fixed** | `GameAssembler.CafeProp`: every `Cafe_Chair*` gets ContributeGI and ReflectionProbeStatic flags and keeps `receiveGI = LightProbes`. They cast into the bake and stay probe-lit. |
| **m8** ceiling panels clip | **fixed** | `IW_Cafe_LightCool` 1.1 / 1.06 / 1.0 → **0.9 / 0.87 / 0.82**. |
| **m9** capture coverage | **proposed** (file not mine) | Five views for `Tools/game/cafe_shots.json` are in section 5.<br>The Blender previews have three new views: `cafe_lobby`, `cafe_behind_bar` and `cafe_kitchen`. |
| **m10** misleading glass log line | **fixed** | `CafeChunks` counts the slots that already use `Cafe_GlassClear` too. The log line is now `glass slots N (a swapped now, b already clear)`. |

## 2. One-sided geometry check (`Tools/world/cafe/cafe_faces.py`)

**How it works:**
- It rebuilds the chunk meshes (café-local, no Blender objects) and puts all 10 645 polygons into a `mathutils` BVH tree.
- It casts 4000 rays (a Fibonacci sphere) from 1-3 points in each of 12 interior rooms and 3 exterior spots.
- The closed door leaves and fridge doors are kit pieces, so they are added as two-sided proxy rectangles.
- The first face a ray hits must face the ray. A coplanar opposite pair, such as the awning, counts as two-sided.

**When a room fails:**
- back faces on more than 0.2 % of its rays;
- a back-face cluster of 3 or more rays on Int_Walls, Int_Partitions, Int_Ceiling, Ext_Shell or Floor_*;
- inside rooms only: more than 0.2 % of its rays escaping.

**Run:** about 1 s, by `cafe_build.py` after the clearance check. The build exits 1 when the check fails. It can also run alone: `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_faces.py -v`.

**Proof that it catches X1:** with `Int_Walls` removed, all 12 rooms fail (0.9-27 % back faces; WC 11.8 %, pantry 17.1 %).

**What it found besides X1, all fixed:**
- **Back-door threshold:** the 0.2 m wall depth under the back door had no floor, which left a slot into the slab. It now has a stainless sill (`Int_Walls`).
- **Kitchen window** (x 1.8-2.6, z 1.5-2.1): the hole was open to the yard. It now has an aluminium frame, a mullion and frosted `IW_Cafe_GlassRibbed`.
- **Kitchen fridge carcass:** it had an open front above and beside the kit doors. It now has a stainless face frame (top rail z 1.82-1.9 and 2 cm stiles).
- **Posters taped inside the glass** (festival poster, お盆 notice): they were one-sided quads facing the street. A blank back quad was added to each (`cafe_geo.paper_back`).
- **Pick-up sign and queue menu stand:** both had open backs. A SteelBlack stand was added to the sign and a board between the two menus.

**Result now:** every room is OK.
- The only remaining back faces are 1-4 rays per room that graze the open stool foot rings, which is allowed.
- 0 rays escape from the inside rooms.

## 3. Counts (build of 2026-12-11, this pass)

**Triangles:**
- Chunks: 24 650 in total.
  - Cafe_Shell 6422, of which Int_Walls 124
  - Cafe_Props_Bar 6946
  - Cafe_Props_Floor 8626
  - Cafe_Props_Back 1412
  - Cafe_Outside 1244
- Kits: 44 pieces, 4434 tris.

**Lights: 42** (+2: `fascia_wash_1/2`).

| Mode | Count |
|---|---|
| Baked | 38 (20 Spot, 18 Point) |
| Mixed | 3 |
| Realtime | 1 |

**Registry:** 108 entries. Six are new: ScreenPOS, DisplayVFD and LightGlobe, each with its `_Night` state.

**Probes:** 3 reflection probes, 219 light probes.

**Content:** 36 interactables, 50 props. `cafe.json` has the new keys `chunkObjects` and `floorScaleInLightmap`.

**Clearance:** unchanged, every check PASS. The new interior wall faces sit on the old wall lines, and no route leg got narrower.

## 4. DECISIONS rows (IDs for the lead, after C-34)

| ID | Decision | Reason |
|---|---|---|
| C-35 | Every café world chunk exports exactly the objects of `cafe_geo.EXPECTED_OBJECTS`. `cafe_build.py` stops when an expected object is missing or empty, when an unlisted one appears, or when a filled mesh builder reaches no chunk. It also reads each FBX back for its Model names. `GameAssembler.CafeChunks` checks `Int_Walls` and every `chunkObjects` entry. | Review C2-B X1: the interior faces of the outer walls were modelled but never exported. Unity culled the one-sided outer walls, and the back rooms showed the yard and the sky. |
| C-36 | One-sided geometry check `Tools/world/cafe/cafe_faces.py`, run by every café build: from every room the first face a ray hits must face it, with the doors closed. The Blender previews cull back faces like Unity. | Cycles renders back faces, so the previews hid X1. The check found 4 more holes: the back-door threshold, the open kitchen window, the fridge carcass front and the one-sided posters. |
| C-37 | Register screens and displays get their own dim emissive materials, dark at night: `IW_Cafe_ScreenPOS` (emission 0.30-0.38) and `IW_Cafe_DisplayVFD` (0.10 / 0.42 / 0.36), with own atlas cells. `IW_Cafe_LEDGreen` 1.5 → 0.9 is only for LEDs ≤ 2 cm and the time clock. | Review C2-B M2 and M4: the showcase-tube and LED materials clipped to 255 after the ×1.3 gain (4 % of the behind-bar frame), and the till glowed at night. |
| C-38 | Opal globes and shades use `IW_Cafe_LightGlobe` (emission 0.80 / 0.58 / 0.36). `IW_Cafe_LightWarm` 1.25 → 1.0. Siphon lights 0.8, range 3.0. `IW_Cafe_LightCool` 1.1 → 0.9. | Review C2-B M3 and m8: the brightest emissive channel × 1.3 should land at about 1.0, so the centre just blooms and the hue stays warm. The cup wall needs the siphon light. |
| C-39 | Café down and track spots bake without shadows. The front cross-ducts moved off the cans (y 2.1 / 4.3 / 6.3). | Review C2-B M5: about 20 overlapping soft-shadowed baked spots at 64 direct samples gave blotches on the white tile. SAO gives the contact darkness. |
| C-40 | 風除室 screens are black steel frames around clear glass, not solid slabs. | Review C2-B M6: the vestibule read as a black box, the darkest evening view. |
| C-41 | Street glow: front downlights 1.2, window spots 0.8, showcase 0.6, three opal banquette pendants (emissive only), and two Baked fascia wash points (0.3, range 3). The back of house pays: mixed_2 0.8, mixed_3 0.7. | Review C2-B M7 and m6: an open chain café at 19:00 should be the brightest façade on its block (target glass band ≥ 45, café views ≤ 27). |
| C-42 | Exit signs (誘導灯) light range 3.5, intensity 0.3. | Review C2-B M8: at range 1.5 the light never reached the floor. The night route should read without a torch. |
| C-43 | Third café reflection probe `cafe_probe_service` (back of house). Kitchen panel smoothness 0.3. | Review C2-B m1: the kitchen reflected the street probe's sky. |
| C-44 | Café chairs are ContributeGI static (probe-lit). | Review C2-B m7: the chairs cast no baked shadow and floated. They never move within a scene. |

**Optional, for the lead to decide (M8):** one 常夜灯 per zone, a Baked downlight at 0.1 with `scenes=["night"]` over the bar end and over the booths. Not added.

## 5. Capture views proposed for `Tools/game/cafe_shots.json` (m9; the file is not mine)

```json
{"set": "cafe", "name": "cafe_showcase_street", "pos": [237.7015, 1.75, -28.6704], "yaw": 325.0, "pitch": 8},
{"set": "cafe", "name": "cafe_staff_west_wall", "pos": [230.638, 1.78, -16.4034], "yaw": 52.14, "pitch": 3},
{"set": "cafe", "name": "cafe_exit_front", "pos": [233.0393, 1.78, -23.1453], "yaw": 170.87, "pitch": -15},
{"set": "cafe", "name": "cafe_yard_backdoor", "pos": [230.0519, 1.65, -13.8229], "yaw": 71.7, "pitch": 3},
{"set": "cafe", "name": "cafe_corridor_switches", "pos": [232.612, 1.78, -13.5563], "yaw": 159.04, "pitch": 5}
```

| View | Café-local camera | Looks at |
|---|---|---|
| `cafe_showcase_street` | (8.65, −2.0) on the pavement, 2 m out | the showcase |
| `cafe_staff_west_wall` | (7.4, 12.1) | the time clock / card rack wall (x 4.82) |
| `cafe_exit_front` | (9.3, 5.2) | the front exit sign at z 2.81, so it looks up |
| `cafe_yard_backdoor` | (6.4, 14.55), at yard height | the back door |
| `cafe_corridor_switches` | (4.15, 13.3) | the switches and the staff door |

I assumed negative pitch looks up (Unity's x rotation). Please check `cafe_exit_front`.

## 6. Run order for the lead (Unity, one process at a time)

```
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures   # optional: already built; logs export check, clearance OK, faces OK
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch      # new: IW_Cafe_ScreenPOS/DisplayVFD/LightGlobe (+_Night); changed LightWarm, LightCool, LEDGreen, KitchenPanel; Cafe_Extra + Cafe_StoneGreen textures
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch      # Cafe_Shell now has Int_Walls; all 5 café chunks and the fridge door kit changed
Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch        # new lights, probe, chair statics, new checks
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch   # then BakeNightBatch (after M1's capture hook if you want true night captures)
# recapture both scenes (+ the section 5 views), re-measure: café views mean <= 27, none > 32; ext_front glass band >= 45
```

**Expected new FTF-CHECK lines (all PASS):**
- `cafe: Int_Walls renderer present (interior faces of the outer walls, review C2-B X1)`;
- `cafe: every exported chunk object has a renderer`.

**The log line now shows:**
- `lightmap scale x6.67 (floors x6.67)`;
- `glass slots N (a swapped now, b already clear)`;
- `3 reflection probes`.

**Tuning after the bake, if needed (all in `cafe_place.lights()`):**
- **Front floor still blotchy:**
  1. first `IwWorldConfig.DirectSamples` 64 → 256 (not my file);
  2. then `floorScaleInLightmap` 13.3 in `cafe_place.content()`.
- **Glass band still under 45:**
  1. first `down_01..03` (1.2) and `window_*` (0.8);
  2. then a Baked point at 0.4, range 2, no shadows, under each banquette pendant.
- **Café mean above 27:** lower `mixed_2` and `mixed_3` first.
- **After X1:** corridor, kitchen and staff-room brightness will change, because the walls now close those rooms in the bake.

## 7. Not done / open

- **M1** (capture start state): lead.
- **M5 step 3** (`IwWorldConfig` samples): lead, if needed.
- **m4 lab-glass alpha:** needs a second transparent glass in `CafeGlassMaterial`.
- **M8 常夜灯:** design call.
- **No engine numbers:** every luma target needs the lead's bake and capture.
