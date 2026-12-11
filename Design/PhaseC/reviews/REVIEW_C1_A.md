# Review C1, Reviewer A: Phase C game code (Assets/Game/Runtime, Assets/Game/Editor)

Date: 2026-12-11. This was a read-only review. I did not run Unity, because a bake was running.
The offline compile `TMPDIR=/tmp/cc_reviewA bash Tools/game/compile_check.sh all` passes for Game and Game.Editor.

Scope:
- player: `GamePlayer`
- interaction kit: Interactor, doors, drawers, pickups, inspect, pockets
- `SaveSystem`, `GameSession`, `SavePicker`
- phone: controller, messenger, feed, map
- menus: `MenuController`, pages, rows, applier, rebinder, mic test
- the editor assembler steps

Severities:
- **blocker** = ship-stopping.
- **major** = a player will hit it in normal play, or it breaks a whole input device or feature.
- **minor** = an edge case, a confusing behaviour or a cheap hardening.

## Findings

### 1. major: a load gives the player control while the loading card is still on screen
- Files:
  - `Assets/Game/Runtime/Save/SaveSystem.cs:485-490` (`ApplyInPlace` ends with `r.SetMode(GameMode.Playing)`)
  - called from `Assets/Game/Runtime/Menu/MenuController.cs:750` (`LoadSave`, same scene) and `:786` (`Arrive`, after a scene load)
- What goes wrong:
  - `LoadSave` first calls `MenuSaveBridge.Load(d)`, and that already sets the game to Playing. After that comes `TypeCard`: two lines at 0.05 s/char, about 2-3 s. Then `FinishIntoPlay`: a 1.2 s hold and a 0.5 s fade.
  - So for about 4 s the black loading card (FtfTitleCard, sort 100) covers a game that is live:
    - WASD moves the player.
    - Mouse look turns the player.
    - E or **left click**, the click a player uses to "skip" a card, uses whatever is in front of the camera: it takes the item, opens the door.
    - Tab raises the phone and I opens the pockets.
    - The clock and the message timers run.
  - The player arrives somewhere other than the saved spot, or with a state already changed. `Arrive` does the same for about 1.7 s.
- Fix:
  - Let the menu own the transition. In `ApplyInPlace`, only switch to Playing when nobody else is running it: `if (r.Mode != GameMode.Loading) r.SetMode(GameMode.Playing);`.
  - Alternatively, add a parameter `ApplyInPlace(SaveData, bool enterPlay = true)`, and have `MenuSaveBridge.Load` pass false.
  - `FinishIntoPlay` already sets Playing at the right moment, after the card and under black.

### 2. major: the world's dev console and debug tools ship in the game build and break the game state
- Files:
  - `Assets/Iwatsuki/Scripts/IwSceneKeys.cs:21-29`. `RuntimeInitializeOnLoadMethod` creates `IwDebugTools` (IwSceneKeys + IwDevConsole) in every build that contains the evening scene, which is the game build.
  - `GameBuild` builds without `GAME_DEV` (`Assets/Game/Editor/GameBuild.cs:65-69`).
  - `GameRoot.Awake` (`Assets/Game/Runtime/Core/GameRoot.cs:69`) only suppresses key N.
  - PLAN 1 #4 says the console exists "only with the define GAME_DEV". No such define exists anywhere.
- What goes wrong when the player presses F1 or the key left of 1 (^ on German keyboards):
  - The console opens, but it only disables `IwWalker`, which is gone. So GamePlayer, Interactor, the phone (Tab) and the pockets (I) still read every key typed into the console.
  - Esc closes the console and opens the pause menu in the same frame. The console then forces `Cursor.lockState = Locked` (`IwDevConsole.cs:40-47`), so the pause menu has a hidden, locked cursor.
  - `time evening` calls `SceneManager.LoadScene` without `MenuController.Pending`. The evening scene boots into the **main menu** in the middle of a game.
  - `time night` / `spawn` move the player outside the save system.
- Fix:
  - Game side, allowed: in `GameRoot.Awake`, `#if !GAME_DEV` destroy the `IwDebugTools` object (`GameObject.Find("IwDebugTools")`, once).
  - Better, a lead request: a static `IwDevConsole.Suppressed`, the same pattern as `IwSceneKeys.Suppressed`, and a `GAME_DEV` scripting define on `-ftfDev` builds.

### 3. major: the phone cannot be used with a gamepad, and inspect has no pad controls
- Files:
  - `Assets/Game/Runtime/UI/GameUi.cs:91`: every phone `Button` gets `Navigation.Mode.None`.
  - No phone code selects anything for the EventSystem.
  - `Tools/game/make_inputactions.py:29,34`: App1-3, Zoom and Drag have no Gamepad bindings.
- What goes wrong:
  - A pad player can raise the phone (North) and lower it (East), but cannot:
    - pick a reply choice (the story's 2-3 answers)
    - open a thread
    - switch apps
    - scroll the feed
    - choose a map destination
  - A message that waits for an answer blocks that player.
  - Inspect cannot rotate or zoom on a pad. This part is a known gap in the gameplay report.
  - The menus do support the pad, so the player expects the rest to work too.
- Fix:
  - Add pad bindings:
    - App1-3: d-pad left/right to cycle, or the shoulders.
    - Zoom: the triggers.
    - Inspect: a "hold LT + right stick" path, so `InspectView.ReadInput` rotates with `GameInput.LookDegrees()` while a pad trigger is held.
  - In the phone, while in Use and when the last device is a Gamepad:
    - set the buttons to `Navigation.Automatic`
    - `EventSystem.SetSelectedGameObject` on the first choice, thread row or picker row
    - map d-pad up/down to `FeedApp.Step(±1)`

### 4. major (latent): DSP-scheduled stings keep running through the pause
- Files:
  - `Assets/Game/Runtime/Menu/MenuController.cs:793-807` (`OpenPause` only logs a warning)
  - `Assets/FtfAudio/Runtime/FtfStingDirector.cs:81-89,133-177` (sting, restore, door knock and death-stack times are all on `AudioSettings.dspTime`, which keeps advancing while `AudioListener.pause` is true)
- What goes wrong:
  - If a scare fires and the player pauses within 4.5 s (by Esc or by alt-tab, which pauses on focus loss by default), the sting no longer lines up with the picture. It starts late, out of sync, or right on resume.
  - The 10 s `PreScare` restore runs on during the pause, so a long pause comes back with the restore already done and the sting still pending.
  - The door-knock repeats (`doorAt`) bunch up on resume.
  - This is latent only because no game code triggers stings yet. The first story scare will hit it.
- Fix (Game side, no FtfAudio edit):
  - Defer the pause while the director is in `KPhase.Dip`, the same way as a running rig switch: at `:284` use `if ((switcher != null && switcher.IsSwitching) || (stings != null && stings.K == FtfStingDirector.KPhase.Dip)) pausePending = true;`.
  - The proper fix is the `OnPause(bool)` hook already requested in the menus report. It should shift `kDspSting`, the restore time and `doorAt`/`knockAt` by the paused DSP time.

### 5. minor: one Esc on the pause menu both resumes and closes the overlay that was open before the pause
- Files:
  - `MenuController.cs:306-307, 809-816`. `Resume` runs in MenuController.Update at order -500.
  - In the same frame:
    - `PhoneController.cs:235` (order -100) sees Playing and `Pause.WasPressedThisFrame`, and lowers the phone.
    - `InspectView.cs:300` puts the item back.
    - `PocketsView.cs:117` closes the pockets.
    - `SavePicker.cs:194` closes the picker.
- What goes wrong: a pause on focus loss opens over an open phone, inspect, pockets or picker (`pausePending` skips the overlay check, which is intended). Pressing Esc to resume then also closes what the player was doing.
- Fix: in `Resume`, set a static `MenuController.PauseConsumedFrame = Time.frameCount` (like `PhoneController.BackConsumedFrame`). The phone, InspectView, PocketsView and SavePicker ignore Pause/Back in that frame.

### 6. minor: the phone, inspect and pockets keep running and taking input while the game is paused
- Files:
  - `PhoneController.cs:200-206`. App `Tick(udt)` runs in any mode, on unscaled time.
  - `MessengerApp.cs:181-193`. The reply typing finishes during the pause and calls `M.Answer`, which sets flags and schedules messages.
  - `FeedApp.cs:280,296`. The clip timer and the VideoPlayer keep playing.
  - `InspectView.cs:278-311`. `ReadInput` has no mode check: R, the wheel and drag-rotate work while paused.
  - The phone canvas (sort 30) stays raycastable on the left 55 % that the pause panel (sort 200, right 45 %) does not cover. Answers, likes and map picks can be clicked through the pause menu.
- Fix:
  - In `PhoneController.Update`, when `root.Mode == Paused`: skip `CurrentApp.Tick`, disable the raycasters, and pause the feed's VideoPlayer (a `PhoneApp.OnPause(bool)`).
  - Return early from `InspectView.Tick`, `PocketsView.Update` and `SavePicker.Update` when `GameRoot.I.Mode == GameMode.Paused`.

### 7. minor: mode changes reset the gate flags without telling the views that own them
- Files:
  - `GameRoot.cs:77-84`. `SetMode(next)` sets `phone = Down; inspecting = false; pocketsOpen = false` silently for every mode other than Playing and Paused. No event reaches InspectView, PocketsView or SavePicker.
  - `MenuController.ShowDeathCard` (`:839-848`, Scripted) and `LeaveToBlack` (`:680`, Loading + `SetUiModal(false)`).
- What goes wrong:
  - A death card over an open inspect view or pockets list leaves them on screen and still reading Esc, R, I and E.
  - A focus-loss pause with the save picker open, followed by Load, leaves the picker visible and live after the load (`ApplyInPlace` closes only inspect and pockets). The modal gate is released, so the player walks around with the slot picker on screen and can still save from it.
- Fix:
  - InspectView, PocketsView and SavePicker subscribe to `GameRoot.ModeChanged` and close themselves (`ForceClose` / `Close`) when the new mode is not Playing or Paused.
  - `ApplyInPlace` also calls `picker.Close()`.

### 8. minor: the confirm dialog does not block clicks on the page under it
- Files:
  - `Assets/Game/Runtime/Menu/MenuBuilder.cs:451-470`. MenuDialog only has a 380 x 150 box.
  - `MenuController.UpdateLayers:248`. Only `mainGroup.blocksRaycasts` is turned off when a dialog is up, not the options/pause overlay.
- What goes wrong:
  - With "Return to title?" open, a click on "Quit" or "Load" in the pause list behind it:
    - pushes the same `confirm` page a second time, which overwrites `confirmYes`; after one answer the dialog comes back with the wrong action;
    - or opens the load page under a dialog that then comes back on Back.
- Fix: put a full-screen transparent `Image` (raycastTarget) first under the MenuDialog canvas. Or give the overlay panel a CanvasGroup with `blocksRaycasts = !dialog`. Also refuse `Push(p)` when `stack.Contains(p)`.

### 9. minor: nothing ever autosaves, so Continue and "Last saved" point at the previous playthrough
- Files:
  - `SaveSystem.RequestAutosave` (`:350`) has no caller.
  - `MenuController.NewGameRun` (`:720-735`) writes no save.
  - `SaveSystem.LastSavedLabel` (`:242-249`) and the pause/quit warnings use the newest file on disk, not this session.
- What goes wrong:
  - After New Game, until the player rests at the café bench:
    - "Return to title" followed by "Continue" silently loads the **old** game.
    - The quit/title warning says "Last saved: 3 h ago (Slot 1)" for a save of a different game, so a player thinks this run is saved.
- Fix:
  - Call `RequestAutosave(<place>)` at the end of `NewGameRun` (after `FinishIntoPlay` sets Playing) and at chapter or beat hooks.
  - Make `LastSavedLabel` use `SaveSystem.LastWritten` for this session, and return "" (shown as "Not saved yet") when this session has not saved.

### 10. minor: `Screen.SetResolution` is forced on every scene load, and resolution changes apply without a revert
- Files: `Assets/Game/Runtime/Menu/MenuSettingsApplier.cs:55-68, 123-131`. `OnEnable` calls `ApplyAll(true)`, and `lastDisplay` is an instance field.
- What goes wrong:
  - Every Return to title and every cross-scene load sets the display mode again. On exclusive fullscreen that is a mode switch, a black flicker of 1-2 s behind the loading card.
  - On the Display page, each left/right step of Resolution or Window mode applies at once, with no "Keep this display? (15 s)" revert. An unsupported mode can leave the player with nothing to see.
- Fix: make `lastDisplay` static, so only the first boot forces it. Add the usual 15 s revert dialog for resolution and window-mode changes.

### 11. minor: rebinding allows conflicts and binds the wrong key for "Put back"
- Files: `Assets/Game/Runtime/Menu/MenuRebinder.cs:24-37, 79-89`.
- What goes wrong:
  - There is no duplicate check. Interact can be bound to W, or Pockets to Tab, which then raises the phone and opens the pockets with one press.
  - `<Mouse>/scroll` is not excluded, so a wheel notch can become a binding.
  - `PrimaryIndex("Back")` returns `<Mouse>/rightButton`, the first Keyboard&Mouse binding. The "Put back" row therefore shows "Right Button" and rebinds the mouse button, not Q.
- Fix:
  - After `OnComplete`, scan the Player map for the same `effectivePath` and swap or clear it, or refuse with a message.
  - Add `.WithControlsExcluding("<Mouse>/scroll")`.
  - In `PrimaryIndex`, prefer `<Keyboard>` paths before `<Mouse>` paths.

### 12. minor: `PhoneLocked` survives a load and a new game
- File: `GameRoot.cs:61`. It is an auto-property that `ApplyInPlace` and `NewGame` never reset.
- What goes wrong: a story beat that locks the phone, followed by a load from pause in the same scene, leaves the phone locked with no way to unlock it.
- Fix: reset `GameRoot.I.PhoneLocked = false` in `SaveSystem.ApplyInPlace` and `SaveSystem.NewGame`.

### 13. minor: messages and the clock run during the death card
- File: `PhoneController.cs:196` and `GameClock.cs:13` tick in `GameMode.Scripted`. `ShowDeathCard` uses Scripted.
- What goes wrong: a timed message arrives over the death card with a banner and the T1 sound, and the in-game clock advances. If the player then picks "Return to title", that is harmless, but it is audible and visible on a card meant to be still.
- Fix: in `ShowDeathCard`, use a mode that does not tick, or a `GameRoot.Frozen` flag that GameClock and the messenger respect.

### 14. minor: a corrupt settings file resets everything, including the first-launch flag and the key bindings
- File: `Assets/Game/Runtime/Core/GameSettings.cs:95-107`.
- What goes wrong: `Load` never reads `settings.json.bak`, which `AtomicFile` writes on every save. One bad file means the first-launch cards come back and the rebinds are lost.
- Fix: fall back to `FilePath + ".bak"` before using defaults, the same way `SaveSystem.ReadFile` does.

### 15. minor (performance hot spots, brief)
- `InteractionUtil.OverlapsPlayer` (`InteractionUtil.cs:26`) calls `Physics.SyncTransforms()` every frame while any leaf moves:
  - `DoorHinged.cs:120`, `DoorSliding.cs:86`, `Drawer.cs:58`
  - `AutoDoor.cs:57`, every closing frame
  - A whole-scene sync per moving door in a big world is expensive.
  - Fix: sync only when the cheap bounds pre-test hits. Compute the leaf bounds from the transform, not from `Collider.bounds`.
- `PhoneController.RefreshDock` (`:206`) runs `Messages.TotalUnread()` every frame, even with the phone down. It scans all threads × delivered × read lists, with no allocation but O(n²) string compares.
  - Fix: recompute only on `Messages.Changed`.
- `MessengerApp.cs:187` allocates `Substring + "|"` every frame while a reply types.
- `RefreshSaves` / `LastSavedLabel` parse all 5 save files (plus .bak fallbacks) on every pause open and every confirm box.
  - Fix: cache them, and invalidate on `SaveSystem.Saved` or a delete.

## Checked and fine (no finding)

- **Assemblies:**
  - FtfLook / FtfLook.UI reference neither Game nor FtfAudio.
  - Game does not reference LookLab.
  - The FtfLook additions (`UserBrightness`, `ReduceScreenEffects`) are static fields only.
- **Listeners:** the menu-rig listener is removed in `GameAssembler.Menus.cs:49`, and the one-listener check is in place.
- **Look rules:** no banned effects. The phone, inspect and menu dims are flat panels, with no blur, vignette or REC HUD.
- **Event subscriptions:** GamePlayer, Interactor, PickupItem, PocketsView, PhoneController, MenuController and MenuSettingsApplier unsubscribe correctly.
- **Esc ownership in normal play:**
  - The `overlayOpenLastFrame` check and the LateUpdate gate release keep the closing Esc of the phone, inspect, pockets and picker from also pausing.
  - The rebind's Esc does not pop the page (`ignoreInputUntilFrame`).
- **Save files:**
  - atomic write + `.bak` fallback
  - newer versions refused
  - scene-keyed object states
  - the phone section is cloned at capture
  - the rotation keeps 2 autosaves
  - Start-order of SaveSystem (-500) vs PhoneController.HookSaves is covered by `GameState.Reset`.
- **Cross-scene loads:** `MenuController.Pending` with `Arrive`, and `WillBootToMenu` / `IsLoading` guards. Time scale and listener pause are restored before the scene loads.

## Summary

The architecture (gates on GameRoot, a scene-keyed save, menu-owned transitions) is sound and compiles. The serious problems are at the seams: a load hands control back while the loading card still hides the screen (1); the dev console ships in release builds and breaks Esc, the cursor and the scene flow (2); a pad player cannot use the phone at all (3); and DSP-timed scares will drift through the pause once the story triggers them (4).
Most of the rest come from views that do not hear about mode changes and pause (5-7, 13), plus a menu dialog that lets clicks through (8), no autosave (9), and small settings and rebinding issues (10-12, 14).
Counts: blocker 0, major 4, minor 11.
