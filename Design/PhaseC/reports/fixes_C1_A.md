# Fixes for review C1, Reviewer A (Design/PhaseC/reviews/REVIEW_C1_A.md)

Date: 2026-12-11. Worker: gameplay programmer. Unity was not run, because a bake was running. There are no git writes.

Offline compile:
- `TMPDIR=/tmp/cc_gamefix bash Tools/game/compile_check.sh all` gives 0 errors for Game and Game.Editor.
- The changed Iwatsuki scripts were compiled separately against Library/ScriptAssemblies (Build succeeded). This was done without `UNITY_EDITOR` / `GAME_DEV`, so it is the release path.

Input asset: `python3 Tools/game/make_inputactions.py` was re-run. The JSON is regenerated and was not edited by hand. Only additions: 73 lines.

## Per finding

| # | Status | What changed (files) |
|---|---|---|
| 1 major: control during the loading card | **fixed** | `Save/SaveSystem.cs` `ApplyInPlace`: `SetMode(Playing)` only when the mode is not `Loading`. The menu's `FinishIntoPlay` hands over control after the card, under black. A direct load (tests, the GameSession path in Boot) still goes to Playing. |
| 2 major: dev console ships and breaks state | **fixed** | **Console only in dev builds:** `Iwatsuki/Scripts/IwSceneKeys.cs` adds `IwDevConsole` only under `#if GAME_DEV \|\| DEVELOPMENT_BUILD \|\| UNITY_EDITOR`. `Editor/GameBuild.cs` adds `extraScriptingDefines = { "GAME_DEV" }` on `-ftfDev` builds. A release build has no console.<br>**Treated as a UI modal:** `Core/GameRoot.cs` adds `static DevConsoleOpen` (`IwDevConsole.IsOpen`, and it stays true for the rest of the closing frame). It closes Look/Move/Interact/PhoneAllowed and is added to `WantsCursor`. `GameRoot.LateUpdate` re-applies the game's cursor rule when the console opens or closes, so the console's forced lock is overridden in the same frame.<br>**Ignored while it is open:** `MenuController` (pause check, `overlayOpenLastFrame`, menu input), `InspectView`, `PocketsView` and `SavePicker`.<br>**Scene switch:** `IwSceneKeys.Load` refuses while `Suppressed` (the game sets it), so `time evening/night` can no longer boot the evening scene into the main menu. `IwDevConsole` prints "time switching is off in the game". `spawn`/`fly`/`pos` need `IwWalker`, which is absent in the game, so they do nothing. |
| 3 major: gamepad phone and inspect | **fixed** | **Bindings** (`Tools/game/make_inputactions.py`): new actions `AppPrev`/`AppNext` on LB/RB; `Zoom` gets a 1D-axis composite with LT (out) and RT (in). `Core/GameInput.cs` adds `AppPrev`, `AppNext`, `PadActive` (last device was the pad; one poll per frame, no allocation) and `FromPad(action)`.<br>**Navigation:** `UI/GameUi.cs` builds buttons with `Navigation.Automatic`. `PhoneController.Init` switches old scenes' `None` buttons to Automatic at run time.<br>**Selection and focus:** `Phone/PhoneController.cs`: in Use with the pad, it selects the app's `PadDefault()` when that changes, otherwise the dock button of the current app. It draws an amber 3-unit focus frame (four flat bars) on the selection. The right stick goes to `PhoneApp.PadScroll`. LB/RB cycle the apps (`CycleApp`). With the mouse, or when the phone is down or paused, a phone selection is cleared. `PhoneApp.cs` adds the virtuals `PadDefault` and `PadScroll`.<br>**Per app:**<br>- `MessengerApp`: default = first reply choice → else back button (in a thread) → first thread row (list); the right stick scrolls.<br>- `FeedApp`: default = like button (comment close when the sheet is open); right stick down/up = next/previous clip.<br>- `MapApp`: default = Destination (first place row when the picker is open); LT/RT step the zoom.<br>**Inspect** (`InspectView`): the right stick rotates without a button, the triggers zoom continuously (`padZoomSpeed` 0.35 m/s), and the hint shows pad labels. **Deviation:** Drag gets no pad binding. A stick on `Drag` would also "click" GameUiList rows under the mouse pointer (pockets, picker), so rotation reads `Look` from the pad instead. |
| 4 major (latent): stings through the pause | **fixed (game side)**; FtfAudio hook requested | `MenuController.TrackStings()` (public API only: `K`, `DeathOn`, `glitchDelay`) defers the pause (`pausePending`, as for a rig switch) while `K == Dip`, and for `glitchDelay + 0.25 s` after `DeathOn` goes true. The old warning now fires only for `KPhase.Sting`: the 10 s restore still runs on the DSP clock during a pause. The night knock → glass timer (`knockAt`, private) and the doorbell repeat are not visible from outside. See request R1. |
| 5 minor: one Esc resumes and closes the overlay | **fixed** | `MenuController.PauseConsumedFrame` / `PauseInputConsumed` is set in `Resume`. `PhoneController.HandleInput`, `InspectView`, `PocketsView` and `SavePicker` ignore that frame. |
| 6 minor: phone and views live under the pause | **fixed** | `PhoneController`: when Paused, no app `Tick`, raycasters and dim off, `PhoneApp.OnPause(bool)` (FeedApp pauses the VideoPlayer; Tick resumes it). Messages already do not tick while Paused. `InspectView.Tick`, `PocketsView.Update` and `SavePicker.Update` return while Paused. |
| 7 minor: mode changes do not tell the views | **fixed** | `InspectView`, `PocketsView` and `SavePicker` subscribe to `GameRoot.ModeChanged` (hooked in OnEnable, re-hooked in Update when the root changes). They close themselves when the new mode is not Playing/Paused.<br>New `PocketsView.ForceClose()` and `SavePicker.ForceClose()` free their gate at once, not in LateUpdate. Otherwise the picker's deferred release would clear the death card's `SetUiModal(true)` and lock the cursor. A pending pockets reopen is dropped outside Playing. `SaveSystem.ApplyInPlace` also force-closes the picker. |
| 8 minor: dialog lets clicks through | **fixed** | `MenuBuilder.BuildDialog`: a full-screen `MenuHitArea` "Blocker" is placed first under the box (needs the scenes re-assembled). For scenes built before that, `MenuController.UpdateLayers` also turns off the overlay and card canvases' GraphicRaycasters while a dialog is up. `Push` refuses a page that is already on the stack. |
| 9 minor: no autosave | **fixed** | **Autosave after New Game:** `MenuController.FinishIntoPlay(autosavePlace)` calls `MenuSaveBridge.RequestAutosave` after the fade-in, once the player has control. It runs both for a same-scene New Game and for a cross-scene one (`PendingTransition.autosavePlace` → `Arrive`).<br>**Timed autosave:** `SaveSystem.TickAutosaveTimer` writes every `GameSettings.autosaveMinutes` of play: default 10, 0 = off, new Options row "Autosave while playing" Off/5/10/15/30 on Camera & comfort. Time counts only while Playing with no phone, inspect, pockets, modal UI or console open. Any save written resets it, and so do a load and New Game.<br>**Scene change / area transition:** there is no such hook in the game code. Scenes change only through load and New Game, and nothing in Runtime triggers areas. `SaveSystem.RequestAutosave(place)` is the call for one later.<br>**Pause/quit line:** `LastSavedLabel` now uses `SaveSystem.RunSave`, the save this playthrough last wrote or loaded. It is null after New Game, so the line reads "Not saved yet".<br>**Continue** already loads the newest save of any kind by `savedUtc` (unchanged; now verified by a test). |
| 10 minor: SetResolution on every scene load, no revert | **fixed** | `MenuSettingsApplier`: `lastDisplay` and `displayBooted` are static, so the display mode is set at the first boot and on a real change only.<br>**Revert box:** `MenuController` adds a 15 s **Keep / Revert** box after a Resolution or Window-mode change: `AskKeepDisplay`, `TickDisplayRevert` with a seconds countdown in the text, and `MenuTexts.DisplayKeep`. "Revert" is focused. Esc, Revert or timeout restore the last kept values. While the box is up the delayed settings save waits. The kept values are captured when the Display page opens. |
| 11 minor: rebinding conflicts, wrong "Put back" key | **fixed** | `MenuRebinder`:<br>- `PrimaryIndex` prefers `<Keyboard>` over `<Mouse>`, so Put back = Q.<br>- The wheel is excluded (`<Mouse>/scroll`, `<Mouse>/scroll/*`).<br>- After a rebind, `ResolveConflicts` swaps with another Controls row on the same key. It refuses the key (and restores the old one) when a binding without a row holds it: right mouse = Back, middle mouse = Phone, left mouse = Interact/Drag.<br>- The outcome is shown for 4 s in the menu hint line (`Notice`). |
| 12 minor: PhoneLocked survives load / new game | **fixed** | Reset in `SaveSystem.ApplyInPlace` and `SaveSystem.NewGame`. |
| 13 minor: clock and messages on the death card | **fixed** | `GameRoot.Frozen` is set by `ShowDeathCard` and cleared by every mode change. `GameClock` and `PhoneController` (Messages.Tick) skip while Frozen. |
| 14 minor: corrupt settings reset everything | **fixed** | `GameSettings.Load` → `LoadFrom(path)`: falls back to `settings.json.bak` before the defaults. An empty or unparsable file counts as unreadable. |
| 15 minor: hot spots | **partly** (as briefed) | **Done:**<br>- Unread count: computed only on `Messages.Changed` or a state reset (`PhoneController.RefreshDock`).<br>- Reply typing: no string per frame. A `char[]` buffer plus `TMP_Text.SetCharArray`, updated only when the shown length changes (`MessengerApp`).<br>- Save headers: `SaveSystem.Info` is cached per file and re-parsed only when the file or its .bak changed (size, write time), or after this process wrote or deleted a save.<br>- `LastSavedLabel` no longer parses files.<br>**Not done:** `Physics.SyncTransforms` in `InteractionUtil.OverlapsPlayer`, left for the performance thread. |

## Tests added / changed (edit mode)

**`GameplayTests.TestReviewFixes`:**
- #1: a load in Loading stays Loading.
- #2: console open closes every gate and frees the cursor; `IwSceneKeys.Load` is refused while Suppressed.
- #7: `ApplyInPlace` closes the picker and frees the modal; pockets `ForceClose`.
- #12: PhoneLocked is reset by load and New Game.
- #9: after New Game the label is ""; the timed autosave counts free play only and writes at 5 min; the label follows the run; Continue = the newest autosave; 0 = off.
- #15: header cache identity and refresh after a write.

**`MenuTests.ReviewFixes`:**
- #14: settings .bak fallback, and defaults when neither file reads.
- #11: Put back = `<Keyboard>/q`; a swap with another row; a refusal for a row-less binding (on a copy of the asset).
- #3: LB/RB and LT/RT bindings; GameUi buttons navigate automatically.
- #4: `TrackStings` is true for Dip and a fresh death stack, false for Idle and Sting.

**`MenuTests.UiBuild`:** #8 dialog blocker.

Existing checks unchanged in intent:
- "load: mode Playing" still holds, because the test root is Playing, not Loading.
- The settings round-trip covers the new `autosaveMinutes` row automatically, with test value index 3 (15 min).

**Unity test methods for the lead** (in this order, after the bake and after the scenes are re-assembled):
1. `Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunBatch`
2. `Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunPlayBatch`
3. `Tools/unity/run_method.sh Game.EditorTools.MenuTests.RunBatch`
4. `Tools/unity/run_method.sh Game.EditorTools.PhoneTests.RunBatch` (model tests; unchanged, a regression run)

## Requests to the lead

- **R0: Re-run the game assembler** (`GameAssembler.AssembleAllBatch`) on the three scenes. It brings in:
  - the dialog Blocker (#8)
  - the new Options row "Autosave while playing" (#9)
  - phone buttons with Automatic navigation (#3; also patched at run time)

  It also needs one Unity import for the regenerated `GameControls.inputactions` and the changed Iwatsuki scripts.
- **R1 (FtfAudio, not edited):** give `FtfStingDirector` a `SetPaused(bool)` / `OnPause(bool)` hook. While paused it should shift `kDspSting`, the restore time, `knockAt` and `doorAt` by the paused DSP time. That fixes the Sting-phase restore and the night knock → glass / doorbell repeats running through a pause. The game side would call it from `MenuController.OpenPause` / `Unpause`.
- **R2:** world-only builds (`IwWorldBuild`) without `-ftfDev` now have no dev console either (the lead's rule: release builds never create it). Pass `-ftfDev` when the human needs the console for H19 look reviews.
- **R3 (later):** an area-transition hook (trigger volumes or chapter beats) should call `SaveSystem.RequestAutosave(place)`. There is no such hook yet.

## Proposed DECISIONS rows

| C-xx | The world's dev console (`IwDevConsole`) is created only in the Editor, development builds and builds with the scripting define `GAME_DEV`. `GameBuild` sets `GAME_DEV` on `-ftfDev` builds. In the game the console is a UI modal (`GameRoot.DevConsoleOpen` closes every input gate and frees the cursor), and `IwSceneKeys.Load` (`time`, key N) is refused while a `GameRoot` exists. | Review C1-A #2: in a release build the console let typed keys reach the player, phone and pockets, broke Esc and the cursor, and loaded scenes outside the save / menu flow (PLAN 1 #4). |
| C-xx | Autosave: once after New Game, when the player has control, and every N minutes of free play (Options "Autosave while playing" Off / 5 / 10 / 15 / 30, default 10; counts only while Playing with no phone / inspect / pockets / modal / console open). There is no autosave on entering the café save-point area. The pause / quit "Last saved" line follows the save this playthrough last wrote or loaded, not the newest file on disk. | Review C1-A #9 (lead brief): Continue and "Last saved" pointed at the previous playthrough. |
| C-xx | Resolution and window mode are applied at the first boot and on a change only. A change opens a 15 s Keep / Revert box ("Revert" focused, Esc or timeout reverts). | Review C1-A #10: a mode switch on every scene load, and no way back from an unsupported mode. |
| C-xx | Gamepad phone: LB / RB switch apps, the d-pad / left stick move between buttons (uGUI automatic navigation) with an amber 3-unit focus frame, A presses, the right stick scrolls lists or steps feed clips, LT / RT zoom the map one level per pull. Inspect on the pad: the right stick rotates without a button, LT / RT zoom continuously. `Drag` gets no pad binding. | Review C1-A #3. A stick on the `Drag` button action would also click GameUiList rows under the mouse pointer. The frame is a flat UI element (no glow, no blur; look rules). |
| C-xx | The pause is deferred (like a running rig switch) while a FtfStingDirector big sting is in its PreScare dip, and for `glitchDelay` + 0.25 s after the death stack goes on. Read through the director's public API, FtfAudio unchanged. | Review C1-A #4: DSP-scheduled events keep running through `AudioListener.pause`. The full fix (a pause hook that shifts the DSP times) is a lead request. |
| C-xx | Rebinding swaps keys between two Controls rows, and refuses a key that a binding without a row holds (right / middle / left mouse). The mouse wheel never binds. A row shows its keyboard binding first (Put back = Q). | Review C1-A #11. |

## Known gaps

- **#4:** the Sting-phase 10 s restore and the night knock → glass / doorbell repeats still run on the DSP clock through a pause (R1).
- **#9:** no area-transition autosave, because no hook exists (R3).
- **#15:** `Physics.SyncTransforms` is unchanged (performance thread).
- **Pad, messenger:** the list and thread rows are not auto-scrolled to the selection. The right stick scrolls instead. Long thread lists (more than about 8 threads) need the stick to bring lower rows into view.
- **Pad, feed:** a clip cannot be paused on the pad (the click-to-pause gesture is mouse only).
- **#10:** the Keep / Revert box also appears in the Editor, where the resolution is not applied. This is harmless.
