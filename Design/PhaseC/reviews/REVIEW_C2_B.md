# REVIEW C2-B: café よたか珈琲店, in-engine pass (Reviewer B, round 2)

Reviewer B, 2026-12-11. Read-only: no Unity or Blender build was run, no file other than this one was edited, no git write.

**What I read:**
- the 10 evening and 10 night Unity captures (`Captures/world/unity/Iwatsuki_{Evening,Night}/cafe/`), each through the game look;
- the Blender previews `Captures/world/cafe_*.png`;
- `cafe_geo.py`, `cafe_place.py`, `cafe_materials.py`, `cafe_common.py`, `cafe_build.py`, `textures/cafe.py` (stones, tile);
- `GameAssembler.Cafe.cs`, `LightSwitch.cs`, `IwWorldCapture.cs`, `IwWorldConfig.cs`, `IwWorldBuilder.Lighting.cs`, `IwImportRules.cs`;
- the assembler logs in `Logs/`;
- the strings of `Cafe_Shell.fbx`;
- the evening lightmaps, converted read-only to PNG in /tmp.

**Coordinates:** café-local (x 0 NE → 12 SW, y 0 front glass → 14 back, z above FFL), as in `cafe_common.py`. Where a capture
position matters, I converted the camera with `cafe_common.to_local`. For example, behind_bar is at (1.2, 2.0) looking +y.

**Severity:**
- **blocker**: breaks the build's intent or play;
- **major**: clearly visible, or makes a capture or check misleading;
- **minor**: polish.

I did not critique the look itself (grain, smear, bloom, gain).

## Luma (mean of 0.299 R + 0.587 G + 0.114 B, 960 × 540)

| View | Evening | Night (as captured) | Evening: % of pixels at 255 |
|---|---|---|---|
| ext_front | 26.6 | 9.3 | 0.21 |
| lobby_in | 13.6 | 2.8 | 0 |
| front_floor | 22.9 | 4.2 | 0.02 |
| queue_bar | 24.1 | 11.8 * | 0.07 |
| behind_bar | 35.9 | 21.9 * | **4.05** |
| booths | 21.3 | 4.3 | 0.03 |
| siphon | 26.7 | 3.5 | **2.76** |
| corridor | 23.2 | 3.6 | 0 |
| staff_room | 39.6 | 29.0 * | 0 |
| kitchen | 33.0 | 24.8 * | 0.34 |
| **mean of the 10 views** | **26.7** | 11.5 | |

\* These night values are not the game's night (finding M1). The capture runs in edit mode, so the three switch lights and their
fixtures are still on. In play, `LightSwitch.Awake` turns them off.

The street walk set measured 24.48 (`walk_mean.py`, Captures/world/unity/Iwatsuki_Evening/walk).

---

## 1. Verification of the round-1 fixes in the engine

| Round-1 item | What the engine shows | Status |
|---|---|---|
| F1: logo no longer a clock | ext_front, fascia: a filled bird silhouette breaking a ring, with the crescent behind it. No ticks, no hands. Reads as a bird mark (at most an airline mark), never a clock. | **verified** |
| F1: vertical blade sign | ext_front, top left: a lit vertical box on the SW corner, the mark at the top. The text is not legible at 10 m, which is expected. | **verified** |
| F2: mosaic upper floor | The material is on every upper face. At dusk the front upper wall measures RGB (24, 17, 12) in the centre and (53, 32, 24) at the left edge. It reads as a dim warm-brown wall, and no tile pattern is visible. Cause: lighting, not the texture (albedo mean 219/214/200). The front faces SE, away from the dusk sun, so only the 0.158 ambient lights it. | **partly**: in place, but still brownish at dusk (m6) |
| D2: staff-room wall tidy | staff_room shows the toilet-side wall: the notice board above the bench, the calendar, the lockers and the boxes. Nothing overlaps. The west wall (time clock, card rack, shift board) is in no capture. | **partly** (west wall not captured) |
| B1: AC, detectors | front_floor: a cassette in the charcoal soffit. booths: the flush cassette. staff_room and kitchen: split units. The detectors are too small to see. | **verified** |
| D6: CCTV | staff_room, lower left: the 4-split monitor is lit. The dome cameras are not visible at this resolution. | **verified** (monitor) |
| B2: sample window | ext_front shows the showcase tube line, but at 9 m with grain the tiers and replicas are not readable. No capture is close to it. | **not verifiable**: add a view (m9) |
| B3: table dressing | front_floor and booths: a napkin holder, sugar and a POP on every table; sugar and menu on the booth tables. | **verified** |
| B4: cup wall | siphon: the shelves and cups are there, but they sit in the dark. They read as dots behind three blown globes. | **present, under-lit** (M3) |
| D4: downlights as spots | front_floor: the can discs are visible, but no pools on the floor. The floor is covered in dark blotches instead. | present; result is poor (M5) |
| D5: corridor sensor light, vestibule spot | Corridor: lit in the evening, off at night, `MotionLight` attached. The vestibule is the darkest evening view (13.6), mostly because of a black slab (M6). | sensor **verified**; vestibule see M6 |
| C-9: night starts dark | Not shown by the captures: they render the switch lights on (M1). | **not verifiable** from the captures |
| A4: external stair | kitchen, top left: the stair, its handrail and a red-lit yard wall are visible. But they are seen through a back wall that is missing (X1). | present; exposes X1 |
| B7: phone, TV | The pink phone is on the siphon counter. The TV is in no view. | phone **verified** |
| Exit signs | The back sign is visible at night in the corridor. The front sign's geometry is not in the FBX (X1). | **back only** |

---

## 2. Findings

### X1 (BLOCKER): the interior faces of the outer walls are never exported

**Where:** `cafe_geo.shell()`.
- Line 91 creates `iw = MB()  # interior wall faces (ground floor)`.
- Lines 105, 109, 119, 124, 329 and 330 fill it:
  - the NE wall's inner face (PaintWhite);
  - the SW wall's inner face;
  - the back wall's inner face (KitchenPanel, with the back-door and kitchen-window holes);
  - the front bulkhead above the glazing (z 3.0-3.3);
  - **the front exit sign** (ExitGreen box and SignsAlways quad).
- `iw` is never put into `o`. The function returns Floor_*, Ext_Shell, Int_Partitions, Int_Cladding, Int_Ceiling and Int_Joinery only.

**Proof:** `strings Assets/Iwatsuki/Art/World/Cafe_Shell.fbx` lists exactly those ten objects and no interior-wall object. The outer walls are
built one-sided (`outer_wall(..., sides="-" / "+")`, outward faces only). So from inside, Unity culls them and you look straight through.

**Visible in the engine:**
- **corridor:** the band above the back door is RGB (57, 34, 32) in the evening and (8, 10, 12) at night. That is the dusk sky / yard, then the night sky.
- **staff_room:** a red-brown panel above the lockers, RGB (61, 38, 35). It is the yard seen through the back wall.
- **kitchen:** the external stair and the lit yard wall fill the top left, through the back wall (the real window is only 0.8 × 0.6 m at x 1.8-2.6).
  The neighbour's brown wall shows above the fridge through the NE wall.
- **front:** there is a see-through 0.25 m slot along the whole front at z 3.05-3.3.
- **night:** the green front exit sign above the 風除室 door does not exist. Only its light does.
- **bake:** the back rooms take in sky and directional light and lose their own bounce through the missing walls. The kitchen, corridor and
  staff-room lightmaps are wrong.

**Why the previews missed it:** Cycles renders back faces. In `cafe_bar.png` the wall beyond the bar is cream ExtPlaster seen from behind,
not PaintWhite. This is most likely a regression from the F2 rewrite (the `outer_wall` helper).

**Fix:**
1. In `shell()`, before `return o`: `o["Int_Walls"] = iw`. The `Int_` prefix gives it the x6.67 lightmap scale in
   `GameAssembler.CafeChunks`.
2. Guard it twice:
   - in `cafe_build.build_chunks`, fail if any `MB` created in `shell()` has faces but no entry (or simply assert that the names
     `Int_Walls` and `Ext_Shell` are present);
   - in `GameAssembler.CafeChunks`, add an FTF-CHECK "cafe: Int_Walls renderer present".
3. Rebuild: cafe_build → IwWorldBuilder.BuildAllBatch → AssembleAllBatch → both bakes → recapture.

Every brightness number for corridor, kitchen and staff_room will change after this.

### M1 (major): the night captures do not show the game's night

**Cause:**
- `IwWorldCapture.CaptureBatch` opens the scene in edit mode and renders.
- `LightSwitch` applies its state only in `Awake()`, which runs in play mode only (no `[ExecuteAlways]`).
- The assembler sets `on = false` from the night override, so the FTF-CHECK "night starts dark" passes. But the `Light` components
  `mixed_1..3` stay enabled, and the fixture emissives (IW_Cafe_LightStrip, IW_Cafe_LightCool) stay lit.

**Effect:**
- night kitchen 24.8, staff_room 29.0, behind_bar 21.9 and queue_bar 11.8 (the bar strip) are what the player sees only after switching
  the lights on;
- the real night start is near black;
- any night walk mean taken through the café is wrong.

**Fix (do not disable the Mixed lights at assembly):** that would drop their shadowmask channel from the night bake, and they could
then not be switched on correctly at run time. Instead:
1. Add `public void ApplyNow() { Init(); Apply(); }` to `LightSwitch`.
2. Give `IwWorldCapture` a static hook, `public static Action<Scene> BeforeCapture`, called after `em.Apply(ts.night)`.
3. Register it from Game.Editor with `[InitializeOnLoadMethod]`: for each `LightSwitch`, call `ApplyNow()`. Do the same for
   `MotionLight` (start disabled).
4. Restore after the capture, or do not save the scene.

### M2 (major): the white rectangle behind the bar is the staff POS screen

**Where:** `cafe_geo.props()` line 618, `box(bar, 1.969, 1.97, 2.46, 2.74, 1.36, 1.56, "IW_Cafe_Showcase", skip="X")`. This is the
touch screen at 0.98 m from the behind_bar camera.
- It uses the showcase tube material: emission (1.0, 1.0, 1.05) on albedo (0.95, 0.97, 1.0).
- After the ×1.3 gain it is a flat 255 slab, 4.05 % of the frame, and the main reason behind_bar measures 35.9.
- The card-terminal screen (line 625) uses the same material.

**Fix:**
1. Add a new material `IW_Cafe_ScreenPOS` in `cafe_materials.py`: colour (0.05, 0.05, 0.06), emission (0.30, 0.34, 0.38) with an
   `emissionTex` cell `pos` in the Extra atlas (a simple order grid), `night_off=True`.
2. Use it on lines 618 and 625.

Expected: behind_bar falls to about 30, and the screen reads as a screen.

### M3 (major): the siphon globes are blown and the cup wall is dark

**Where:** `cafe_geo.props()` line 750, `sphere(..., "IW_Cafe_LightWarm")`, with emission **(1.25, 0.98, 0.69)**. Every channel clips
after the gain, so the 2700 K opal globes render as pure white discs with a blue smear (2.76 % of the siphon frame at 255). Meanwhile the
lights they stand for (`siphon_1..3`: Point, 0.5, range 2.5) barely reach the cup wall at x 0.2-0.4. This makes it the worst contrast in
the café: glowing balls over a black shelf wall.

**Fix:**
1. Add a new material `IW_Cafe_LightGlobe`: colour (0.95, 0.88, 0.75), emission ≈ (0.80, 0.58, 0.36). The brightest channel × 1.3
   ≈ 1.04, so the centre just blooms and the hue stays warm.
2. Use it for the 3 siphon spheres and the floor-lamp shade (line 807).
3. Lower `IW_Cafe_LightWarm` to about (1.0, 0.78, 0.52). It stays for the small downlight discs.
4. In `cafe_place.lights()`, change `siphon_1..3` to intensity 0.5 → 0.8 and range 2.5 → 3.0, so the cup wall (B4) is lit.

### M4 (major): the green displays on the counter are the brightest thing at the order point

**Where:** `cafe_geo.props()` lines 615 (customer display, 16 × 6 cm) and 623 (change-machine display).
- Both use `IW_Cafe_LEDGreen`, emission **(0.2, 1.5, 0.4)**. That is RGB (100-131, 255, 155) in queue_bar.
- The material has no `_Night` state, so at night two saturated mint rectangles glow on the till of a closed shop (night queue_bar:
  RGB (133-176, 255, 224-231)).

**Fix:**
1. Add `IW_Cafe_DisplayVFD`: colour (0.03, 0.06, 0.05), emission (0.10, 0.42, 0.36) with a digits cell, `night_off=True`. Use it on both
   displays.
2. Keep `IW_Cafe_LEDGreen` for LEDs of 2 cm or less, and lower it to (0.1, 0.9, 0.25).

### M5 (major): blotchy dark smudges on the white front floor (a lightmap artefact, not the texture)

**Evidence:**
- `Cafe_TileGrey_Color.png` is clean: mean 189, std 8.4; only the grout goes below 184 (1st percentile 130). The normal map is almost flat
  (std 11).
- The Cycles preview of the same floor (`cafe_interior_front.png`) is clean.
- The blobs (about 0.3 m, roughly evenly spaced, soft-edged) also cover the empty queue lane, so they are not furniture contact shadows.
  The chairs are non-static and are not in the bake at all.
- UV2 overlap is unlikely: `Floor_Tile` is two large quads, and overlaps give hard-edged, smeared errors, not soft round blobs.

**Most likely cause:** an undersampled direct bake, denoised into blotches.
- About 20 baked lights overlap on the front half: 12 down spots at 80°, 4 track spots, 3 window spots, the vestibule and the showcase.
- They all have Soft shadows (the default in `cafe_place.add()`).
- The bake uses `IwWorldConfig.DirectSamples = 64` and `FilterMode.Auto` (denoiser). That works for the street, but is far too little for
  a room lit by 20 overlapping soft-shadowed lights. A bright floor (albedo about 0.74) shows every blob.

**Contributing:** two downlights sit inside duct geometry. `down` lights at (5.8, 3.2) and (5.8, 5.4), z 2.93, lie exactly on the edges
of the duct boxes `box(ce, 5.4, 6.6, y ± 0.2, 2.9, 2.95)` for y 3.4 and 5.2 (`shell()` Int_Ceiling). Half of each cone starts inside a
box, which gives large irregular shadows.

**The hard-edged dark triangles in queue_bar are not artefacts.** They are the queue-lane floor arrows (`cafe_geo` lines 901-903),
which read as stray black triangles (m5).

**Fix, cheapest first:**
1. In `cafe_place.lights()`, set `shadows="None"` for `down_*` and `track_*`. Real downlight shadows are faint, and the SAO post effect
   gives the contact darkness.
2. Move the three cross-ducts in `shell()` so they clear the cans: y (1.6, 3.4, 5.2) → (2.1, 4.3, 6.3), or move those two downlights
   0.25 m in x.
3. If still blotchy: set `IwWorldConfig.DirectSamples` 64 → 256 (direct samples are cheap next to indirect 512), or set
   `filteringMode` to Advanced with a Gaussian direct filter (radius 1) and the denoiser for indirect only.
4. Last resort: a separate `floorScaleInLightmap` (for example 13.3, which gives 20 texels/m on `Floor_*`) in `cafe.json`, read by
   `CafeChunks`.

Check each step on front_floor and queue_bar, and with the Baked Lightmap scene view.

### M6 (major): the 風除室's glass side wall and door pocket are solid black slabs

**Where:** `cafe_geo.shell()` lines 205-206 and 215.
- `box(ip, 10.17, 10.23, Y0, 1.83, 0, 2.6, "IW_Cafe_SteelBlack", skip="")` is a **solid** 6 cm slab, 1.7 m long and 2.6 m high.
  The glass `box(ip, 10.19, 10.21, ...)` sits inside it and is never seen.
- The "door pocket guide" `box(ip, 9.28, 10.17, 1.98, 2.02, 0, 2.6, SteelBlack)` is a 0.9 × 2.6 m black panel. The comment says
  "fixed glass screen".

**Effect:**
- In lobby_in the right half of the frame is flat black (13.6, the darkest evening view).
- From the floor, the entrance reads as a black box instead of a glass vestibule.

**Fix:**
1. Replace each solid box with a frame: two 0.05 m posts at y Y0 and 1.78-1.83, a 0.05 m head at 2.55-2.6 and a sill, all
   SteelBlack.
2. Keep the glass box as it is.
3. Do the same for the pocket screen: glass at y 1.99-2.01 for x 9.3-10.17 in a frame.

### M7 (major): the open chain café does not read as open from the street

**Measurements:**
- ext_front, glass band: luma 24.9 (banquette part 20.5).
- The konbini window in the same frame: 142.
- The street walk mean: 24.5.

So the lit, open café is exactly as bright as the dark street around it. Inside, front_floor (22.9) and booths (21.3) are on the walk
target, but the bright rooms are the back-of-house ones: staff_room 39.6 and kitchen 33.0.

**Judgement:**
- The interior reads moody and lived-in, which suits the game.
- But a chain café at 19:00 in August is the brightest façade on its block, and the player's first view of the workplace should be warm
  and inviting, so that the night version lands.

**Causes:**
- The front lights are tuned to the walk mean.
- Directly behind the glass are dark surfaces: the velvet banquette back, the charcoal ceiling and the awning shade.
- The back rooms carry the light budget instead of the guest floor.

**Fix (target: ext_front glass band ≥ 45, front_floor about 27, the 10-view café mean ≤ 27):**
1. In `cafe_place.lights()`:
   - the front row `down_01..03` (y 1.0): 0.8 → 1.2;
   - `window_1..3`: 0.5 → 0.8;
   - `showcase`: 0.3 → 0.6.
2. Optional: 3 small `IW_Cafe_LightLinear` pendants over the banquette tables. Lamps seen from the pavement sell "open" more than any
   floor pool.
3. Pay for it in the back of house: `mixed_3` 0.9 → 0.7, `mixed_2` 1.0 → 0.8.
4. Re-measure after X1, because the leak currently changes those rooms.

### M8 (major): at night the exit signs do not light the floor

**Where:** `cafe_place.lights()`.
- `exit_front` hangs at z 2.78 and `exit_back` at z 2.2, both with **range 1.5**. Their light never reaches the floor.
- The night guest floor measures 3.5-4.3 even with the bar strip wrongly on (M1). In play it is darker.
- The front exit sign geometry is missing (X1).

**Fix:**
1. `exit_*` range 1.5 → 3.5 and intensity 0.15 → 0.3. That leaves a faint green pool under each sign, as a real 誘導灯 gives, and
   the route stays readable without a flashlight.
2. Optional, a design call for the lead: one 常夜灯 per zone. A Baked downlight at 0.1 with `scenes=["night"]` over the bar end and
   the booths.

### Minor

- **m1 (back-of-house reflections):** no café reflection probe covers y 10.6-13.8. `cafe_place.reflection_probes()` boxes stop at
  10.6, so the kitchen panels (smoothness 0.45) and the stainless reflect the street probe's sky (red at dusk, blue at night).
  - Fix: add a third probe `cafe_probe_service` (x 0.2-11.8, y 10.6-13.8, z 0-2.5).
  - Optionally lower `IW_Cafe_KitchenPanel` smoothness to 0.3.
- **m2 (fridge seam):**
  - Where: `IW_Cafe_FridgeInside` (always on, emission 0.6), `cafe_geo` lines 494 and 436.
  - What: it shows as a full-height bright seam through the 2 cm gap between the kitchen fridge doors. kitchen, x ≈ 665: luma about 200
    in the evening, 255 at night.
  - Fix: widen the door kit to 0.585 (`cafe_kits` `fridge_door(0.57, ...)`) so the doors meet, or set the interior emission to 0 and
    give the door kit an inner emissive face.
- **m3 (green stone):** the green stone of the siphon counter reads as a topographic map.
  - Where: `textures/cafe.py stones()`, `v = |sin((f*9 + ramp)·π)|`, which draws iso-contours of fbm.
  - Fix: frequency 9 → 3, ramp 0..6 → 0..16 (diagonal veins), multiply the veins by a second fbm mask so they fade in and out, and
    use vein colour (0.30, 0.42, 0.34).
- **m4 (siphons):** the siphons read as black boxes with brown posts. The glass is at 18 % alpha and the brass upright (2 × 8 × 35 cm)
  dominates.
  - Fix: a coffee-filled lower bulb (`IW_Cafe_Coffee` sphere, r 0.05), a slightly denser lab-glass material (alpha 0.35), and the post
    at 1 × 3 cm.
- **m5 (queue arrows):** the arrows read as stray black triangles. Fix: give them a stem, or use light-coloured footprint stickers
  (a SignsFlat cell).
- **m6 (upper façade at dusk):** the upper façade reads brown at dusk. Fix: a Baked K3000 point (0.3, range 3) just above the fascia,
  standing in for the sign box's spill, washes the tile. This is a cheap way to make F2 read.
- **m7 (chair shadows):** the chairs have no shadow at all (non-static kits, every light Baked), so they float slightly. Fix: the open-scene
  chairs do not move, so in `GameAssembler.CafeProp` mark them `ContributeGI` static as for the shutters, and keep them probe-lit
  (`receiveGI = LightProbes`).
- **m8 (ceiling panels):** the kitchen and staff panels (`IW_Cafe_LightCool`, 1.1) clip. That is acceptable, but 0.9 stops the bloom
  washing the walls.
- **m9 (capture coverage):** add `cafe_shots.json` views for:
  - the showcase from the pavement at 2 m;
  - the staff-room west wall;
  - the front exit sign;
  - the night route: the yard at the back door, and the corridor at the switches.
- **m10 (glass log line):** the log line "0 glass slots" is misleading on re-runs. The scenes already hold 12 (evening) and 11 (night)
  references to `Cafe_GlassClear`. Count the slots that already use it too.

---

## 3. Overall judgement

**Evening:**
- The materials, dressing and hybrid story now read in the engine: menu boards, stained-glass pendants, velvet booths, table
  dressing, cup wall, AC and CCTV.
- The dark look suits it, and the guest floor sits on the walk target.
- What spoils it is a small set of technical faults: a missing wall object (X1), three blown emissive materials (M2-M4), a noisy bake on the
  brightest floor (M5) and a black vestibule (M6).
- With those fixed and about 30 % more light behind the front glass (M7), the café would be the inviting island the story needs.

**Night:**
- The closed café is properly dark, the night dressing is right, and the back exit sign and the corridor sensor light give the route.
- But the captures cannot prove it: they show the switch lights on (M1).
- The exit signs light nothing (M8), and the front one does not exist (X1).

## 4. Top 8 (in order)

| # | Change | Where | Finding |
|---|---|---|---|
| 1 | Export the interior wall faces: `o["Int_Walls"] = iw`, plus a build check and an assembler check; rebuild and rebake | `cafe_geo.shell()`, `cafe_build.py`, `GameAssembler.CafeChunks` | X1 |
| 2 | Captures apply the game's start state (switches off, sensor light off) before rendering | `LightSwitch.ApplyNow`, `IwWorldCapture.BeforeCapture` hook from Game.Editor | M1 |
| 3 | Clean the front-floor bake: down/track spots `shadows="None"`, move the cross-ducts off the two cans, then DirectSamples 256 or Advanced filtering if needed | `cafe_place.lights()`, `cafe_geo.shell()`, `IwWorldConfig` | M5 |
| 4 | Emissive pass: POS screen material (no more showcase tube), opal globe material at about 0.8, VFD material for the displays (night off), LightWarm 1.25 → 1.0; siphon lights 0.8 / 3.0 | `cafe_materials.py`, `cafe_geo.props()`, `cafe_place.lights()` | M2, M3, M4 |
| 5 | 風除室 side wall and pocket screen as frames around glass, not solid black slabs | `cafe_geo.shell()` lines 205, 215 | M6 |
| 6 | Make the open café glow from the street: front downlights 1.2, window 0.8, showcase 0.6 (optional banquette pendants); take back mixed_2 / mixed_3 | `cafe_place.lights()` | M7 |
| 7 | Night wayfinding: exit lights range 3.5 / 0.3 (front sign restored by #1); optional 常夜灯 | `cafe_place.lights()` | M8 |
| 8 | Back-of-house reflection probe, and close the fridge-door seam | `cafe_place.reflection_probes()`, `cafe_kits.fridge_door` | m1, m2 |

After 1-5: rebuild, rebake both scenes, recapture (with the m9 views), and re-measure. Brightness targets:
- evening café views: mean ≤ 27, no view above 32;
- ext_front glass band ≥ 45;
- night: the route views readable from the exit and sensor lights alone.
