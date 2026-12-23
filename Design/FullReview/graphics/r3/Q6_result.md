# Q6: stations (graphics round 3, repairs of review round 4)

Status: done. Branch `fr/q6`, DECISIONS FR-480 to FR-488. Pictures: `/home/user/fr_work/graphics/r3/Q6/` (`_before` = round 2, `_after` = now).
RailTests: 183 PASS, 0 FAIL, all six scene builds 0 FAIL. This was run **with the pictures, signs and shader of package Q5** in the tree; `fr/q6` alone lacks them (see "What the integrator runs").
All pictures come from quick bakes (`-railQuick`, 960 x 540). No full bake was made.

## Points

### R4R-1: glowing line of sky under the railway fences (FR-480)

- Cause: the retaining box of the corridor edge had become an upright face without a top (round 2), and the ground plane starts 0.3 m further out.
- Change: `StationBuilder.FenceFoot` (face + concrete kerb under the fence), on all four edges.
- Proof: RailTests row "no sky under the fence": 0 of 1540 sight lines open on all 8 rows. Pictures `fence_foot`, `Higashi_Station_Evening_island_train`.

### R4R-2: evening and night share one mesh file (FR-481)

- Cause: which tubes burn depends on the time, the file name did not.
- Change: a batch that asks for the time (`mb.Night`) gets a `_Night` twin: `Canopy_P1`, `Canopy_Island`, `Hi_Canopy`, `Hi_DeckShell`, `PlazaProps`, `Hi_NorthRooms`.
- Every other shared path: a build of all six rail scenes in one Editor run compares everything they write (`RailAssets`). No other case.
- Guard: `RailAssets` in `RailScenes.Build`. `rebuild_all.sh` builds evening and night in separate runs, it cannot see a clash there; the RailTests rows "lamps and burning tubes belong together" and "meshes and materials of its own time of day" can.
- Proof, burning tubes evening / night: platform 1 68 / 38, island 80 / 44, Higashi 84 / 46, plaza props 11 / 8.

### Critic 9: salmon sun patches (FR-482)

- Cause: the rail scenes kept the Realtime sun with sharp shadows; the town got the wide Baked one in FR-290.
- Change: `RailScenes.AddSky`, stations and running train; `LIGHTING.md` 14.1 and 16.
- Proof: the patches are gone in `paid_concourse` of both stations and in `Train_Interior_Evening_window_seat`. RailTests row "sun, moon and sky glow are Baked".
- Left: a faint reddish spot on the hall floor at the left edge of `gates_free_side` (Higashi, evening). It was there in round 1; not looked into.

### Critic 10: the street's drinks machines (FR-483)

`Prop_VendingMachine`, `_B`, `_C` with the town's materials at all seven places of each station, one lamp each. Pictures `vending`, `plaza_vending`, `n_vending`.

### Critic 12: Higashi plazas (FR-484)

Rooms behind the shop windows (shop, café that is closed at night with the chairs on the tables, a closed shop with a chair and cartons), a shutter with a poster, street trees, cars and bicycles of the town, bicycles in the racks as a picture of the town's own one.
Pictures `north_shops`, `shop_windows`, `dark_shop`, `railing_bikes`, `taxi_rank`. The bicycles at the railing are hard to see at night.

### Brightness (FR-486), mean of 255 in quick bakes

| Scene | Views | Round 1 | Round 2 | Now |
|---|---|---|---|---|
| Iwatsuki evening | 6 | 52.6 | 65.9 | 51.5 |
| Iwatsuki night | 16 | 48.4 | 52.6 | 44.0 |
| Higashi evening | 4 | 53.4 | 69.0 | 56.7 |
| Higashi night | 4 | 35.3 | 42.6 | 37.2 |

The platforms are within 11 % of round 1 (Higashi night `platform_mid` -9 %, Iwatsuki night `n_edge` -11 %), except the closed kiosk at night (`n_kiosk` -18 %). Lower than round 1 on purpose: the closed ticket machines, the darker drinks machines, the small name board. Still brighter: `north_plaza` of Higashi
(evening 51.7 against 43.4, night 39.3 against 27.5): round 1 had no name board and no warm lamp there. Only these views were taken with the final values.

### Asks of package Q5 (FR-487, FR-488)

- Train window: distances, speeds, blended shader, queues, defaults: the same code as `Q5_cruise.patch`, **do not apply that patch again**.
- Ticket machines: one works, one is out of order (Iwatsuki), one asleep. The working one shows its idle text in the editor's pictures, too. Higashi has its own timetable. New views `left` of the running train.

### Found on the way

- **Shrubs without tops (FR-485)**: `Bush` took a power of cos(90 degrees), which is slightly negative: not a number. Shrubs and crowns had lost their top faces, and three meshes had bounds up to 9.5 m short. Fixed; a build now fails on such a corner.
- **Lost script links**: in the Library that the worktrees were copied from, seven scripts of `Assets/FtfLook/Runtime` had no class (`FtfFovKick`, `FtfHeadBob`, `FtfRigSwitcher`, `FtfScreenFade`, `FtfViewpointRig`, `FtfLookCamera`, `FtfRecipeLook`). Every
  scene built there has no walking rig ("no FtfLookCamera"), 2 FAIL per scene. Repair: import those scripts again with `ImportAssetOptions.ForceUpdate`. Package Q2's logs show the same message.
- **Triangle count of the rail pictures** added all levels of detail of a thing. `RailCapture.Count` now takes the one that is drawn; `sceneTris` still means all.
- FR-20 (every lamp x 0.65 at night) has an exception now: platform lamps x 0.65 x 1.5. The RailTests row was changed to expect exactly that.

## Cost

| View (evening, Higashi) | Triangles before / now | Draws before / now |
|---|---|---|
| north_plaza | 102k / 101k | 432 / 478 (+11 %) |
| island_train | 167k / 164k | 695 / 723 (+4 %) |
| paid_concourse | 76k / 73k | 310 / 338 (+9 %) |

**The draws are over the +2 % of the budget.** They come from the kits (5 to 7 materials each) and the new rooms; the stations have no occlusion culling, so what stands behind the building counts, too. New texture: `BikeCards.png`, 1024 x 512.

## What the integrator runs

1. Merge `fr/q5` and `fr/q6` together (a trial merge has no conflict). `fr/q6` alone does not build (by reading the code, not tried): the pictures `tm_broken`, `tm_sleep`, `tm_money_off`, `h_timetable` are in Q5's `art.json`.
2. The town's material import before the rail scenes (`rebuild_all.sh` has that order; in `SeqBatch` it is the step `materials`).
3. All six rail scenes, full bake, then RailTests.
4. `Tools/world/station/bike_card.py` only when the town's bicycle changes.
5. Can be deleted, no rail scene and no prefab uses them any more: `Station_VendRed`, `Station_VendBlue`, `Station_VendFront(_Night)`, `TicketMachine_1`, `TicketMachine_2`, `Hi_TicketMachine_1` (materials).

## What the integrator looks at

- Full bake against the table above: a quick bake can differ. The numbers to turn: `CanopyLightIntensity`, `HCanopyLightIntensity`, `CanopyNight`, `HallBounceIntensity` in `StationBuilder.cs`.
- `shop_windows`, `dark_shop`: noise or light leaks in the rooms with the full bake.
- Walking over the Higashi plazas: do bicycles (26 m), trees (18 m) and cars (8 m, 60 m) change without a visible jump? Only still pictures were looked at.
- Running train at night with Q5's scenery: built and tested, no picture taken here.
- One of three ticket machines works: is that wanted for the game? The others give no prompt.
