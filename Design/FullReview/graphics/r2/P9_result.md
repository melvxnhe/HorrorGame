# P9 Screen: result of graphics round 2 (branch fr/p9)

State of each step; the newest state wins. Decisions: DECISIONS FR-370..FR-378 (FR-379 is free).

## Built
- **Seven issues of the last stress run**: the middle dot came from the fallback font, whose line is 1.45 em high, so the handle with its age and the battery line were cut; the label of the bus stop was drawn at 10.9 px in hand and is above the 11 px minimum now (font size 16).
- **Title pose** (`MenuPoseFinder`, FR-370). Cause of the fallback: only Route 122 west of P7 was tried, and newer houses hide the café from there. The finder now takes the pavement of Prefectural Road 2 beside P7: (234.28, 1.52, -47.05), yaw 25.7, 22 m from the front, 5 of 5 rays clear, nothing within 5 m.
- **Menus and panels** (FR-371, 375): bold title over a hairline, focus band with a red mark, quieter values, slider knobs, coloured key hints, English dates, first card as a left column, loading card that never runs out of its line.
- **Save pictures** (FR-376): load page and slot picker show the 320 x 180 pictures that every save writes.
- **Phone** (FR-372): metal band, black glass, camera hole, side keys, dock with app icons, two faint lights on the glass; feed, map, messenger and rental app restyled.
- **Feed** (FR-373): eleven photographs of the finished town, `Tools/game/clips/stills.json` + `PhoneClipRender.StillsBatch` + `make_stills.py`. Subjects, captions and file names unchanged.
- **Map picture** (FR-374): `Tools/game/map/build_map.py`, day and night.
- **Title-card font** (FR-377): accented letters and the middle dot added in place.
- **Papers** (FR-378): `Tools/world/cafe/item_paper.py`, hook in `cafe_items.py`: staff notice, order slip, receipt, taxi receipt drawn at 2048 with fibres, folds, crumples, worn thermal print. Models unchanged.

## Cost
Textures: papers atlas about +4 MB, phone icons +2.8 MB (16 to 33 pictures, counted uncompressed), map and feed the same sizes as before; together under the +8 MB of the brief. No triangles or draws in the world. Save pictures (0.23 MB each) are loaded when the page opens and freed when it closes.

## Checks (my tree, last run 2026-12-23 06:31)
- `UiStressTest`: 120 pages at each of the nine resolutions, 0 issues (`Captures/ui_stress/p9_all`, not in git).
- `PhoneTests` 135, `ShareTests` 125, `GameplayTests` 213, `TransitGameTests` 156: 0 FAIL. `test_build_map.py` 13 OK.
- `MenuTests` 118 PASS, 0 FAIL on an evening scene assembled in my tree (0 FAIL, 0 WARN); that scene is put back and not committed.
- `look_check.py` on the assembled title, 1920 x 1080: grain 240.0 c/H, no row pattern, p1 3.1. Its default luma line fails (mean 38 against 23); for a single picture only the blacks count (DECISIONS G28), and the old title stood at 39.6.

## Dropped
- Glass reflection of the surroundings on the phone: two drawn lights instead (a live reflection is out of budget).
- New item models: P7 owns them.

## Weak points
- The signal mast and a pole of the pavement still stand in the title picture, right of the middle, behind the name and the entries. They are clear of the café.
- The night sky of the feed pictures shows faint steps: the night scene is very dark and is lifted from 8 bits.
- The papers were judged on their drawn sheet, not in the running inspect view. Nothing here was seen in a running player; the pictures are from the batch Editor.

## What the integrator must run
- `Game.EditorTools.GameAssembler.AssembleAllBatch` (menus, phone, HUD, pickers and the title pose are generated into the scenes). No light bake.
- `MenuTests` only after it: three pose checks read the saved evening scene and fail on one assembled before FR-370.
- `MenuTests` and `GameplayTests` not in one Editor session in that order: in batch mode `Time.frameCount` stands still, so the mark of a closed menu (`MenuController.PauseConsumedFrame`) swallows the simulated E of the check "R2P-1: one press of E". Alone or before `MenuTests` it passes.
- Optional, after a change of the town that shows in the feed: `PhoneClipRender.StillsBatch`, then `make_stills.py`.

## Lines for other files
- HANDOVER, phase C: the title pose comes from the pavement of Prefectural Road 2 (FR-370); feed pictures: `Tools/game/clips/stills.json` (FR-373); papers: `cafe_items.py --atlas` draws only the two pictures (FR-378).
- LOOK_LOG: the title row above, after the integrator's own capture (`MenuTownCapture`).

## Asks
- P3 / P4: if a pole or sign is moved on the south-east pavement of Prefectural Road 2 near P7, look at the title again.
