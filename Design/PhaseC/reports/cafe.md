# Phase C report: café (よたか珈琲店, b_cafe_yotaka)

Worker: cafe, 2026-12-11. I ran no git and no Unity process. Blender work used the bpy venv. The offline compile
`TMPDIR=/tmp/cc_cafe bash Tools/game/compile_check.sh all` builds **Game and Game.Editor with 0 errors**, including
`GameAssembler.Cafe.cs` against the real interaction classes. Plan reference is CAFE_DESIGN.md ("CD§"). Plan changes are listed in §6.

## 1. Files

| Path | What |
|---|---|
| `Tools/world/cafe/cafe_common.py` | café frame (CD§2): front NE corner, facing 145, FFL 0.18, partition lines; `to_world`, `world3`, `bearing_of_local`. No bpy |
| `Tools/world/cafe/cafe_layout.py` | layout patch. Replaces `b_pref2_dollshop` by `b_cafe_yotaka` (type `cafe`, 12 x 14, 2 storeys, same list index), clears the footprint, side passage and yard, moves one planter, adds bike rack + 2 bikes, gate post, 2 potted olives, 2 AC emitters, re-points the wire drop, and rewrites `Tools/world/layout/NAMES.md`. Runs `validate_layout.validate`. `--check` = dry run. Idempotent |
| `Tools/world/blender/buildings.py` | **my one allowed edit** (main loop, about line 1659): `if b["type"] == "cafe": continue` (the café is built by `cafe_build.py`) |
| `Tools/world/textures/cafe.py` | procedural textures, deterministic (about 12 s): 20 materials + 4 atlases (Signs, Vinyl, Menu, Paper) + `Cafe_Signs/Cafe_Atlas_index.json` (67 cells) |
| `Tools/world/cafe/cafe_materials.py` | the `IW_Cafe_*` registry definition (colour, maps, smoothness, surface, `_Night` states) |
| `Tools/world/cafe/cafe_lib.py` | mesh builder (polygon soup, metric UVs, the mirrored café frame handled in `to_object(world=True)`), preview materials |
| `Tools/world/cafe/cafe_geo.py` | static geometry: shell, joinery, fixed props, outside works |
| `Tools/world/cafe/cafe_kits.py` | 37 kit pieces (origins and fronts in the file header) |
| `Tools/world/cafe/cafe_place.py` | interactables, props, lights, probes → content JSON. No bpy |
| `Tools/world/cafe/cafe_build.py` | the driver: textures → chunks → kits → registry → content (→ previews) |
| `Tools/world/cafe/cafe_preview.py` | Blender Cycles CPU self-check renders |
| `Tools/world/materials/cafe.json` | generated registry: 89 entries (80 materials + 9 `_Night` states), only names a mesh uses |
| `Assets/Iwatsuki/Art/World/Cafe_Shell.fbx`, `Cafe_Props_Bar.fbx`, `Cafe_Props_Floor.fbx`, `Cafe_Props_Back.fbx`, `Cafe_Outside.fbx` | world chunks in world position (IwWorldBuilder imports them like every other chunk) |
| `Assets/Iwatsuki/Art/Kit/Cafe_*.fbx` (37) | kit pieces, own origin, front -Y |
| `Assets/Iwatsuki/Art/Textures/Cafe_*/` | 24 texture folders, 15 MB PNG (LFS by `.gitattributes`) |
| `Assets/Game/Content/cafe.json` | generated: 36 interactables, 45 prop placements, 38 lights, 2 reflection probes, 219 light probes |
| `Assets/Game/Editor/GameAssembler.Cafe.cs` | `static partial void StepCafe(Ctx c)` |
| `Captures/world/cafe_*.png` | 7 previews (§4) |

Object-name rules inside the chunks (used by `GameAssembler.Cafe`):
- `Int_*`: interior. Lightmap scale x6.67, which gives about 10 texels/m (the world is 1.5).
- `Floor_*`: one footstep surface each, through the registry `surface` field.
- `Ext_*`: exterior.
- `Small_*`: cups, jars, paper. Their MeshColliders are removed.

## 2. Pipeline (exact order)

```
python3 Tools/world/layout/build_layout.py --no-map             # lead's layout (only when the layout is rebuilt)
python3 Tools/world/cafe/cafe_layout.py                          # café patch + NAMES.md + validate (VALIDATION OK, cafe:1, max mixed overlap 2)
/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py   # skips type "cafe"; 22 s
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py     # textures + chunks + kits + registry + content; about 20 s
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures --preview        # + 6 previews (about 3.5 min)
/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures --preview-night  # + night floor preview
$PY Tools/world/layout/draw_map.py                               # lead: redraw map_topdown.png (I did not)
# Unity (lead), one process at a time:
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch
Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch
Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch   # then BakeNightBatch (the café lights must exist first)
```

Checks I ran:
- `build_layout.py --no-map` reproduces the original layout (md5 1731aec2…).
- `+ cafe_layout.py` then gives 3105ba68… twice, so the patch is idempotent.
- Rebuilding `cafe_build.py` writes byte-identical `cafe.json` (registry and content) and atlas PNGs.

Expected FTF-CHECK lines (all PASS) from the assembler:
- `cafe: content file parses`
- `cafe: clear glass material`
- `cafe: world chunks in the scene 5/5`
- `cafe: kit models found`
- `cafe: registry materials found`
- `cafe: persistent ids unique`
- `cafe: Mixed lights in the café <= 3`
- `cafe: Mixed lights overlapping <= 4`
- `cafe: one save point`
- `cafe: every interactable has a collider`
- `cafe: interactables built (<scene>)`
- `cafe: light switches wired`
- night only: `cafe: night dressing`

Expected WARN: `Drawer has no field 'startOpen'` (night). See request R1.

## 3. Triangles

| Chunk | Triangles | Objects |
|---|---|---|
| Cafe_Shell | 4,468 | Floor_Tile, Floor_Checker, Floor_Service, Floor_Wood, Floor_Carpet, Ext_Shell 2,032, Int_Partitions 300, Int_Cladding 130, Int_Ceiling 256, Int_Joinery 1,726 |
| Cafe_Props_Bar | 3,718 | Int_BarProps 1,474, Small_Bar 2,244 |
| Cafe_Props_Floor | 5,134 | Int_FloorProps 4,954, Small_Floor 180 |
| Cafe_Props_Back | 962 | Int_BackProps 622, Small_Back 340 |
| Cafe_Outside | 646 | Ext_Outside 646 |
| **Total chunks** | **14,928** | the brief aimed at 60-90k for the shell; the café reads well at 15k (previews), so I left headroom rather than pad it |
| Kits (37 pieces) | 3,590 | largest: Bentwood chair 422 (x9 placed), Door_Plain 292, WC door 296 |

## 4. Textures and previews

Textures:
- Own procedural (`textures/cafe.py`): TileGrey, AntiSlip, Checker, PlankDark, OakLight, Slats, Walnut, WalnutPlain, BrickTile,
  StoneBlack, StoneGreen, Marble, Velvet, Leather, Carpet, StainedGlass (+ emission), RibbedGlass, Shutter, Coir, Chalk.
  Most have normal maps.
- Atlases: Signs (+ emission), Vinyl (cutout), Menu (+ emission), Paper.
- Lettering is Noto Sans/Serif CJK, already in CREDITS.
- The nightjar mark is my own drawing.
- All names and texts are invented. Staff 佐伯 (manager), 宮下, 東, 小野寺, 堀, (新人). The newspaper masthead 埼玉地域新報 is marked 見本・架空.
- I reused the Look Lab ambientCG sets PaintedPlaster017 and Metal009 (CC0, already credited).

Previews, Blender Cycles CPU (I looked at every one; fixes went in before the final run):
- `cafe_exterior_dusk.png`: Route 122 side at dusk.
- `cafe_interior_front.png`: bar, menu boards, main floor, banquette.
- `cafe_interior_back.png`: booths, sofa corner, window counter.
- `cafe_bar.png`
- `cafe_staffroom.png`: lockers, bench.
- `cafe_plan.png`: top-down cut at 2.25 m with zone labels.
- `cafe_night_floor.png`: night dressing, with chairs upside down on the tables and the shutters down. Emissives are not switched in this preview.

## 5. Content and assembler (`StepCafe`)

Everything goes under `GameRuntime/Cafe/{Interactables, Props, Lights, Probes}` and is rebuilt on every run.
- **Kit instance:** root (yaw `facing - 180`, roll) → `Model` (`AxisWrapperEuler`) → FBX. Registry materials; at night the `_Night` state where one exists.
- **Interactables:** each carries a `GamePersistentId` whose id is the cafe.json id.
  - Doors, drawers and the bench get solid BoxColliders. Switches, pickups and readables get trigger boxes (min 8 cm).
  - All moving parts are children of an identity group, so `openOffset` / `openOffsets` are world vectors.
  - Doors (DoorHinged): `cafe_door_staff`, `_kitchen`, `_staffroom`, `_back`, `_wc`, `_upstairs`, `cafe_gate_side`.
    - `cafe_door_back` is locked and opens with `back_door_key`.
    - `cafe_door_upstairs` is always locked.
  - Lockers: `cafe_locker_1..6` (DoorHinged). Locker 3 is the player's: blank name strip, open, holding the apron and the key. Lockers 1, 2, 4, 5 and 6 are locked.
  - Fridges (DoorHinged): `cafe_fridge_milk`, `cafe_fridge_kitchen`.
  - `cafe_door_wc_acc` (DoorSliding).
  - AutoDoors `cafe_door_outer` and `cafe_door_inner`: a sensor object plus one leaf each; `locked` at night.
  - Drawers: `cafe_drawer_register` (night override `startOpen`), `cafe_drawer_bar_1..3`.
  - LightSwitches `cafe_switch_1..3`. Each one drives one Mixed light, its fixtures' renderers and the `Toggle` rocker.
  - SavePoint `cafe_save_bench` ("Café staff room").
  - Inspectables:
    - `cafe_shift_board`, `cafe_notice_board`, `cafe_closing_list`, `cafe_newspaper`, `cafe_menu`.
    - `cafe_staff_notice`: keepable, itemId `staff_notice`, transcript copied from items.json.
  - PickupItems:
    - `cafe_apron` (apron) and `cafe_keyring` (back_door_key).
    - `cafe_order_slip` (order_slip; night only since R2P-6).
    - `cafe_receipt` (receipt; night only).
  - All English transcripts are our own placeholders.
- **Props, by scene:**
  - Every scene: switch fixtures (strip, 3 ceiling panels) and the kitchen fridge's left door.
  - Evening and day: 15 chairs (9 bentwood, 6 plywood) on the floor, the A-board, and the 営業中 plaque.
  - Night: the chairs upside down on the tables, the 準備中 plaque, 2 shutters (static, lightmapped), 4 wet strips and the 足元注意 sign.
- **Lights:**
  - Baked, evening and day: 12 downlights, 4 track spots, 3 siphon pendants, 3 booth pendants, 2 sconces, the floor lamp, 3 window pendants, 4 toilet lights, the showcase.
  - Exit signs: every scene.
  - Mixed, every scene, switches 1-3: `mixed_1` bar strip 3500 K, `mixed_2` kitchen 5000 K, `mixed_3` staff room 5000 K.
  - Colours are CD§6 sRGB values.
  - **Intensities and ranges are first values and need tuning in the bake.** Point 0.4-1.0, ranges 1.5-4.5.
- **Probes:**
  - Reflection probes: front and back, baked, importance 2, box projection off (the room is at 145°, the box is a world AABB).
  - Light probes: a 1.5 m grid at 0.5, 1.3 and 2.2 m, plus the doorways.
- **World chunks:**
  - Interior lightmap scale x6.67.
  - MeshColliders removed from `Small_*`.
  - `IW_Cafe_Glass` slots switched to the generated `Assets/Iwatsuki/Art/Textures/Cafe_Glass/Cafe_GlassClear.mat` (Standard Transparent, premultiplied, alpha 0.18). Constant `CafeTransparentGlass`.
- **Checks:**
  - Mixed lights in the café ≤ 3.
  - `IwWorldBuilder.MaxBoxOverlap` over every Mixed light in the scene ≤ 4. Python estimate: at most 2 café lights overlap; the street lamps are more than 13 m away.

## 6. Proposed DECISIONS rows

1. **Café plan changes vs CD§3, so every door opens and the toilets fit:**
   - Kitchen x 0.2-3.48 (10.5 m²), corridor 3.6-4.7, staff room 4.82-7.84, toilets 7.96-11.8 with a lobby (y 10.66-11.70).
   - Condiment station moved to the front half (x 9.0-10.6, y 6.6-7.2).
   - Sofa corner x 10.3-11.8, y 7.3-10.5. Siphon counter ends at y 9.7 (bar flap 9.7-10.54).
   - Showcase x 7.9-9.4. Staff bench along the toilet wall.
2. **Single-leaf automatic doors:** the outer door is 1.0 m and the inner 風除室 door 1.0 m, each sliding NE behind fixed glass. This replaces the 1.6 m bi-parting door; the frontage left no room.
3. **The three switch lights are Mixed in every scene,** not only at night (CD§6 says Baked in the evening). One rig serves all scenes and the switches work in the evening too. They stay ≤ 3 in the café and ≤ 4 overlapping.
4. **Café interior lightmap scale x6.67** (about 10 texels/m, like the Look Lab rooms) on `Int_*` / `Floor_*` / `Small_*`. The world stays at 1.5.
5. **Clear glass is Standard Transparent,** generated by the café step. The registry glass is an opaque placeholder because IwMaterialBuilder only knows opaque and cutout. Lead decides; switch off with `CafeTransparentGlass = false`.
6. **Upper floor not modelled:** a closed, dark shell with the lit office window as an emissive (evening). `cafe_door_upstairs` is permanently locked.
7. **Story placements (placeholders, story writer to confirm):**
   - The back-door key and the apron are in locker 3, which is open; the other 5 lockers are locked.
   - The order slip is in the evening and night scenes; the receipt (20:47) is night only.
   - The side gate is unlocked and closed in every scene, so the night exit through the back door is never trapped.
8. **`Cafe_*` kit pieces are probe-lit and non-static** (they move). The night shutters are the one exception: static and lightmapped.

## 7. CREDITS rows

None new. No external asset was added. Already credited and used here:
- Noto Sans CJK / Noto Serif CJK (SIL OFL): lettering baked into the café atlases.
- ambientCG PaintedPlaster017 and Metal009 (CC0): via Look Lab paths.

If CREDITS lists by use, add "café atlases (Tools/world/textures/cafe.py)" to the Noto rows.

## 8. Known gaps

- **Unity side not run by me.** No import, no bake, no in-game test. The FBX axis convention is the world's own (`wlib.export_fbx`, wrapper yaw 180); the hinge and slide directions are computed from it and are worth one look in the Editor:
  - door swings: staff door into the corridor, WC into the WC, back door outwards, lockers towards the room;
  - drawer pulls;
  - `Toggle` pivot.
- **Light values are first guesses.** I did not check them against the 23/255 walk target.
- **Mixed lights switched off keep their baked indirect light** (Unity Mixed behaviour). If that shows in the kitchen, the lead can make the switch lights Realtime.
- **`startOpen` does not exist on Drawer,** so the till drawer is closed at night. CD§6 wants it open (R1).
- **Glass:**
  - Transparent glass in the bake and its shadows are not verified.
  - The opaque registry glass, if kept, hides the interior from the street.
- **Polish (first pass):**
  - the register / POS (simple boxes);
  - the fridge interiors (a lit panel, no shelves);
  - the name strips of the lockers.
- **Missing scripts:** these named scripts do not exist in the repo, so I used only `build_layout.py` and `validate_layout.py`:
  - `Tools/world/fill/` (fill_u2.py, PLAN.md);
  - `Tools/world/upgrade/check_clearance.py`;
  - `Tools/world/layout/kit_sizes.py`;
  - `check_walkable.py`.
- **Day scene:** the content has `day` entries; the Iwatsuki_Day scene and its time set are the lead's.

## 9. Requests to the lead

- **R1 (gameplay):** add a serialized `startOpen` (bool, applied in `Init`) to `Drawer`, and ideally to `DoorHinged` / `DoorSliding`. The assembler already sets it by name when the field exists (the night till drawer). Until then it logs a WARN.
- **R2:** `Tools/world/layout/NAMES.md` is rewritten by my `cafe_layout.py`:
  - 人形の松葉屋 is dropped;
  - よたか珈琲店 and 喫茶 よたか are added.

  `build_layout.py` alone would bring the doll shop back. Run `cafe_layout.py` after it, or fold the patch into `build_layout.py`.
- **R3:** redraw `Captures/world/map_topdown.png` (`draw_map.py`).
- **R4:** the `buildings.py` re-run rewrote all 12 `Bldg_*.fbx` and their textures (identical material set; Bldg_Pref2 now has 21 buildings, 10,538 tris). Please re-import them with the café.
- **R5:** add the DECISIONS rows in §6 and the HUMAN_TODO item "look at the café in the Editor (door swings, light levels, glass)".
- **R6:** run order in Unity is `IwMaterialBuilder.Build` (the new `cafe.json` registry) → `IwWorldBuilder.Build` → `GameAssembler` → bake. Without the material build, the check `cafe: registry materials found` FAILs.
