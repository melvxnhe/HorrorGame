# UI stress test and fix loop (Phase C, 2026-12-11)

Trigger: Melvin played the Windows build and said that some UI buttons overlap. Task: break the UI on purpose, then fix it in a loop until it is clean.

Result:
- The automatic check reports **0 issues at all 9 resolutions on all 65 pages**. This holds for the temporary UI scene (round r8) and for the assembled `Iwatsuki_Evening` scene (round r7_scene).
- The visual review of every contact sheet found nothing overlapping, clipped or ugly.
- Melvin's overlap had one root cause: `MenuPage.ResetScroll`. It is fixed.

## 1. The test

**Entry point:** `Game.EditorTools.UiStressTest.RunBatch` in `Assets/Game/Editor/UiStressTest.cs`. The runner `Tools/game/ui_stress.sh <round> [args]` calls it, then writes the contact sheets with `Tools/game/ui_contact_sheet.py`.

**Arguments:**

| Argument | Effect |
|---|---|
| `-uiRound` | name of the round (output folder) |
| `-uiRes` | comma list of resolutions to run |
| `-uiPages` | id prefixes of the pages to run |
| `-uiSource temp\|scene` | `temp` (default) builds the UI in a new empty scene with the real builders: `GameAssembler.StepPhone`, `GameplayBuild` HUD / inspect / pockets / save picker, `MenuBuilder`. `scene` opens the assembled `Iwatsuki_Evening`. |
| `-uiPng 0` | skips the PNGs |

The test never saves a scene. Settings, saves (`Temp/ui_stress_saves`), texts, fonts and the item table are restored after every page.

**Output:** `Captures/ui_stress/<round>/`:
- `<res>/<page>.png`
- `contact_<res>.png`: one sheet per resolution, red boxes on the issues
- `issues.json`: rectangles in screen px
- `pages.tsv`
- `REPORT.md`

The Editor exit code is 0 only when there are no issues.

**Capture method:**
- Every root canvas is switched to Screen Space - Camera on an orthographic capture camera that renders into a RenderTexture of the target size.
- `canvas.scaleFactor` is set by hand with the CanvasScaler formula: MatchWidthOrHeight log-lerp, Expand = min, Shrink = max.
- Edit mode runs no lifecycle methods, so Awake / Update / LateUpdate of the UI components are called by reflection.

**Resolutions:** 1920x1080, 1280x720, 1366x768, 2560x1440, 3440x1440 (21:9), 1280x1024 (5:4), 1024x768 (4:3), 3840x2160, 800x600.

**Pages (65).** Stress pages are marked with *.

| Area | Pages |
|---|---|
| Main menu | no save, with saves, long place* |
| Options | the options root and all 6 option pages; Controls scrolled to the end; long key names ("Right Shoulder", "Left Stick Press", "Numpad Enter", ...); phone-key row; long microphone name with a 3440x1440 window setting; long mic error status; Extra-large subtitles with box and sans font; every Camera & comfort label and value tripled* |
| Load | 0, 1 and 5 saves; 5 saves with long place and chapter names* |
| Extras | Extras, Credits, Notices |
| Pause | pause; pause with a tripled chapter name*; pause > Options |
| Dialogs and cards | New Game, Quit and Delete confirms; confirm with tripled message and buttons*; Keep / Revert display; death card; the 4 first-launch cards; subtitles card with Extra large |
| Loading card | real place; long Japanese place* |
| Phone | thread list; thread with choices; list and thread with long English / Japanese / unbroken text, 3 choices and 7 threads*; feed; feed comments; map with route; map picker; peek of messages and map (miniature); notification banner |
| HUD | prompt; prompt "Right Shoulder  Put the receipt back in the drawer"; tripled prompt*; save toast; long toast* |
| Pockets | 0 items; 6 items; 6 long items* |
| Inspect | inspect; transcript; long transcript and title* |
| Save picker | picker; overwrite confirm; long slot texts* |

**Checks** (log lines `FTF-UI`, summary `FTF-UI total: N issues`):

| Check | Fails when | Notes |
|---|---|---|
| overlap | two texts or buttons overlap by more than 2 px | Parent / child pairs do not count. An opaque panel drawn after both hides the overlap. |
| overflow | a text's ink leaves its own rect | "Ink" = the union of the visible glyph quads. |
| truncated | TMP cut a real text with "..." | Allowed on stress pages, where it is counted as a note. |
| smallfont | text is under 14 px at the 1080p equivalent | |
| offscreen | an element leaves the screen | Full-screen backdrops do not count. |
| hittarget | a button is under 24 x 24 px at the 1080p equivalent | |
| focus | the default or first focused element is missing or only partly visible | menus, phone, pockets, picker |

The phone peek is a deliberate miniature (C-28), so it is exempt from the font and hit-size minimums.

**Allow-list.** The list is in the code, and each entry has its reason in REPORT.md:
1. The gamepad focus frame `PadFocus` overlaps its button on purpose.
2. The banner header "MESSAGES" / "now" stays at its FtfLook §8.2 size (9 units, 12.8 px at 1080p). FtfLook is not ours to change.
3. The banner's soft shadow reaches past the screen corner by design (§8.2).
4. The banner's message preview is one line ending in "...". The full text is in the messenger.

## 2. Rounds

| Round | Code state | Issues (total; per resolution in the order above) | What they were |
|---|---|---|---|
| r1 (before) | original UI, plus the harness fixes listed below | **1139**; 119 / 120 / 120 / 145 / 157 / 112 / 111 / 145 / 110 | smallfont 453, overlap 337, overflow 217, offscreen 77, truncated 36, focus 10, hittarget 9. Details below. |
| r2 | first fix set (section 3) | **101**; 11 / 11 / 11 / 11 / 10 / 12 / 12 / 11 / 12 | 93 truncated, 8 overflow (pause last-saved line). Details below. |
| r3 | taller single-line rects, banner title 24 high | **8**, all `pause_long` overflow | Visual review also found the feed comments sheet empty. Section 3 gives the cause and fix. |
| r4 | feed comments fix, guards against measuring inactive TMP | **8** (same) | The last-saved line was written while the options panel was still hidden. |
| r5 | `MenuPage.Refit` when the panel is shown | **0** | Visual review: the "Keys" heading on the Controls page sat with the group above it. |
| r6 | Keys heading spacing | **0** | Visual review clean. |
| — | `GameAssembler.AssembleAllBatch` | 0 FAIL in all 3 scenes | The 1 WARN (menu pose fallback) predates this work. |
| r7_scene | the assembled evening scene | **0** | The first try had 32 offscreen hits on the brightness calibration. Cause: the game rebinds that camera canvas to the active rig, so it was no longer on the capture camera. Fixed in the harness. |
| r8 (final) | final code | **0** | 162 allowed truncation notes, all on stress pages. |

**r1 details:**
- Phone texts at 11-14 units, below 14 px.
- Phone dock key digit over the app icons.
- Main menu Quit below the screen.
- First-launch, dialog and death-card buttons on top of their heading and body.
- 21:9 cards and panels running off the bottom.
- Option labels running into their values.
- Long microphone name and mic error off the panel.
- Subtitle preview, loading-card title and banner body overflowing.
- Pocket item descriptions cut.
- Messenger contact name cut.
- Comments Close button too small (24 x 24).

Two harness artefacts are included in r1: a stress value leaking into `opt_camera` (8) and an empty stress thread list (9).

**r2 details:**
- Sublines and slot lines cut to "Café staff room..." at the "·". The static Inter assets have no U+00B7, so it and any Japanese text come from the fallback font, whose line is 1.45 em high and did not fit the 12-18-unit rects.
- The pause last-saved line was not refit.

**Contact sheets:**
- Before: `Captures/ui_stress/r1/contact_<res>.png`
- After: `Captures/ui_stress/r8/contact_<res>.png`
- Assembled scene: `Captures/ui_stress/r7_scene/contact_<res>.png`

r1 and r8 keep all per-page PNGs (about 78 MB each). r2-r7 keep only the sheets, REPORT.md and issues.json.

## 3. Fixes (root causes)

| Problem | Root cause | Fix | Files |
|---|---|---|---|
| **Melvin's overlap**: main-menu Quit below the screen; card, dialog and death-card buttons on top of their text | `MenuPage.ResetScroll` set `content.y = 0` on every page. On pages without a scroll viewport, the content is the page or card rect placed by the builder, so the rect jumped. | Scrolling only moves content when the page has a viewport, and it keeps the content's rest position. | `Runtime/Menu/MenuPage.cs` |
| 21:9: cards, panel pages and the main list run off the bottom (canvas only 335 units high) | Game canvases used 800 x 600 with match width | Game canvases use **800 x 450 with Expand** (`GameUi.ScreenReference` / `ConfigureScaler`). Same layout as before at 16:9, 4:3 and 5:4; height-limited on ultra-wide. The subtitle preview and the FtfLook prefabs keep the HUD scaler. | `Runtime/UI/GameUi.cs`, `Runtime/Menu/MenuBuilder.cs`, `Editor/GameplayBuild.cs` |
| Option label and value overlap (long labels, long key names, long device names) | Fixed widths, no wrapping | `MenuRow.Fit`: the value column takes its text width (at most half the row), the label gets the rest, both wrap, and the row grows (minimum 18). Pages restack when a value changes. Text rows (credits, notices, last-saved) grow too. | `Runtime/Menu/MenuRow.cs`, `MenuPage.cs`, `MenuBuilder.cs` |
| Card / dialog body running under the buttons | Fixed body heights | `MenuPage.fitBody` / `fitFrame`: the body takes its preferred height, the rows sit below it, and the card or dialog box grows around both. The dialog rows moved into their own "Rows" rect. | `MenuPage.cs`, `MenuBuilder.cs` |
| Pause last-saved line not grown | It is written in `onOpened` while the options panel is still inactive. TMP cannot measure then. | `MenuController.UpdateLayers` calls `MenuPage.Refit()` when it shows the panel. `Fit` / `FitFrame` skip inactive objects. `GetComponentInParent(true)`. | `MenuController.cs`, `MenuRow.cs`, `MenuPage.cs` |
| Feed comments empty on first open (a real game bug, found visually) | Rows were created and measured under the still-inactive sheet. A TMP that has not run Awake measures 10x too small (`m_isOrthographic` is only set in Awake), so the rows were 3.6 units high. | Activate the sheet before making and measuring the rows | `Runtime/Phone/FeedApp.cs` |
| Sublines cut at "·" or at Japanese text | Single-line rects lower than the fallback line height | Continue subline 22 high (row 58); load rows 38 (label 18, subline 16); pocket names 18 and descriptions 26 (two lines, rows 54); save picker label 18 and detail 16; messenger list name 30; banner title 24 | `MenuBuilder.cs`, `GameplayBuild.cs`, `MessengerApp.cs`, `GameAssembler.Phone.cs` |
| Phone text under 14 px | Phone units are 0.986 px at 1080p when the phone is up | `PhoneStyle.MinText = 15`: dock key digits, carrier, battery, badges, Reply hint, "既読", feed counts, video-card text. Feed place and next turn are 16. Dock 74 high with icons raised 4 so the digits sit under them. Video card 72 high. | `PhoneUiBuilder.cs`, `MessengerApp.cs`, `FeedApp.cs`, `MapApp.cs` |
| Comments Close too small to hit | The 24-unit icon was the button | 40 x 40 transparent button with the 24-unit icon inside | `FeedApp.cs` |
| Loading card: long place off the screen | Fixed size 69.5 | Instance override: auto-size from 69.5 down to 34.75. Normal titles keep 69.5. | `Editor/GameAssembler.Menus.cs` (`LoadingCardFit`) |
| Banner body off the right edge; "LOOK LAB" header | Prefab placeholder; no wrap or ellipsis | Instance overrides: title and body are one line with "...", title 24 high, header reads "MESSAGES" | `Editor/GameAssembler.Phone.cs` (`BannerFit`) |
| Mic test status off the panel | One line, 14 high | Two lines (24 high, ellipsis); test area 78 high; rows viewport bottom 114 | `MenuBuilder.cs` |
| Extra-large subtitle preview overflow | Rect 56 high | 96 high, bottom-aligned, so the text sits at the same place as the HUD subtitle | `MenuBuilder.cs` |
| Main Continue subline and load rows: long place | No ellipsis | Ellipsis; the full text is on the Load page | `MenuBuilder.cs` |
| "Keys" heading read as part of the group above | Same height and top alignment as a row | 26 high, bottom-aligned | `MenuBuilder.cs` |

Tests updated on purpose: `MenuTests` now checks the scalers. Menu canvases must be 800 x 450 Expand; the subtitle preview and the loading card must keep the FtfLook HUD 800 x 600 match-width scaler.

The visual style is unchanged: same fonts, colours and flat panels. No new effects were added.

## 4. Test runs after the loop

| Run | Result |
|---|---|
| `Game.EditorTools.GameplayTests.RunBatch` | 98 PASS, 0 FAIL |
| `Game.EditorTools.GameplayTests.RunPlayBatch` | 0 FAIL |
| `Game.EditorTools.MenuTests.RunBatch` | 57 pass, 0 fail |
| `Game.EditorTools.PhoneTests.RunBatch` | 33 PASS, 0 FAIL |
| `Game.EditorTools.GameAssembler.AssembleAllBatch` | Evening, Night and Day: 0 FAIL (1 old WARN in Evening) |

`ProjectSettings/TimeManager.asset` was rewritten by Unity on its own. It was restored to HEAD.

## 5. Re-assembly and rebake

**Yes, re-assembly is needed, and it was done.** `GameAssembler.AssembleAllBatch` rebuilt Iwatsuki_Evening, Iwatsuki_Night and Iwatsuki_Day with the new builders.

As expected, assembly recreated the café lights and lost their bake data. **The lead needs to rebake the three scenes** before captures or a build.

## 6. Known limits

- The FtfLook HUD subtitle (FtfOverlayHud) is FtfLook code and was not changed. At Extra large, two lines grow upward out of its 56-unit rect. Bottom-aligned, this is harmless, but it is not measured by this test (only the menu preview is).
- Window resolutions and the real Windows / Direct3D path are not checked here. The test renders through a RenderTexture in the Linux batch Editor with the CanvasScaler formula done by hand. Melvin should confirm in a build (HUMAN_TODO candidate).
- The harness does not cover Japanese UI fonts in the menus (`GameFonts` fallback only), hover states, or animation mid-states (phone raise, banner slide, title typing). Pages are measured at rest.
- The check measures glyph ink from round r2 on. Round r1 used TMP `textBounds` (line height and trailing letter spacing), so r1 and r2+ overflow counts are not strictly comparable.
- Night and Day scenes were assembled but not stress-tested. Their UI comes from the same builders.

## 7. DECISIONS rows (proposed)

```
| C-46 | 2026-12-11 | Game-built canvases (menus, HUD, inspect, pockets, save picker) use an 800 x 450 reference with ScreenMatchMode.Expand (GameUi.ScreenReference). The subtitle preview and the FtfLook prefabs (loading card, banner, HUD) keep 800 x 600 match width. | UI stress test: with match width, 21:9 gave an 800 x 335 canvas and cards and pages ran off the bottom. Expand is identical to the FtfLook units at 16:9, 4:3 and 5:4, and is height-limited on ultra-wide. |
| C-47 | 2026-12-11 | Option and text rows fit their text (MenuRow.Fit): the value column is as wide as its text (at most half the row), label and value wrap, and the row grows (minimum 18 units). | Long labels, key names ("Right Shoulder") and device names ran into each other at fixed widths (UI stress test). |
| C-48 | 2026-12-11 | First-launch cards, the death card and the confirm dialog size themselves: the body takes its preferred height, the buttons sit below it, the frame grows around both. Pages without a scroll viewport are never moved by scrolling. | Melvin's overlapping buttons: ResetScroll moved the card and dialog content to y = 0, so the buttons covered the text and the main menu Quit left the screen. Fixed body heights also let longer text run under the buttons. |
| C-49 | 2026-12-11 | Phone text is at least 15 units (PhoneStyle.MinText, about 14.8 px at 1080p with the phone up); dock 74 high; comments Close is a 40 x 40 hit area around the 24-unit icon. The peek miniature (C-28) is exempt. | UI stress test minimums: 14 px text, 24 px hit targets at 1080p. |
| C-50 | 2026-12-11 | FtfLook prefab instances get game-side overrides (FtfLook itself untouched): loading-card title auto-sizes 69.5 -> 34.75; banner title and body are one line with "...", title 24 high, header "MESSAGES". The banner header keeps its §8.2 size (9 units, under 14 px; allow-listed). | A long place name ran off the screen and a long message off the banner; the header showed the Look Lab placeholder. §8.2 sizes kept where FtfLook defines them. |
| C-51 | 2026-12-11 | Single-line UI texts that can show the fallback font (Japanese, and "·", which the static Inter assets lack) get rects at least 1.45 em high. | The fallback line did not fit, so TMP replaced whole sublines with "..." (round r2 of the UI stress test). |
```
