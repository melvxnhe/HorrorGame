# Review C2, Reviewer A: Phase C game code, round 2

Date: 2026-12-11. This was a read-only review. I did not run Unity, because a bake was running.

Inputs:
- the round-1 review `Design/PhaseC/reviews/REVIEW_C1_A.md`
- the fix report `Design/PhaseC/reports/fixes_C1_A.md`
- the fix commit `ab29c36`
- the uncommitted `GameAssembler.Cafe.cs` change and the new `Assets/Game/Runtime/Interaction/MotionLight.cs`

Compile: `TMPDIR=/tmp/cc_review2 bash Tools/game/compile_check.sh all` passes for Game and Game.Editor with no errors.

Severities are the same as in round 1:
- **blocker**: stops shipping, for example a progress soft-lock in a normal flow.
- **major**: a player will hit it in normal play, or it breaks a whole input device.
- **minor**: an edge case, a cosmetic problem, or cheap hardening.

## 1. Verification of the round-1 findings

| # | Round-1 finding | Status | Evidence (file:line) |
|---|---|---|---|
| 1 | Control returns while the loading card is still on screen | **verified** | `SaveSystem.cs:554` switches to Playing only when the mode is not Loading.<br>`MenuController.cs:795`: `FinishIntoPlay` hands over control under black.<br>`Arrive` (`:865`) and `LeaveToBlack` (`:765`) set Loading first.<br>`SaveSystem.NewGame` (`:269-276`) does not change the mode. |
| 2 | The dev console ships and breaks state | **verified** | `IwSceneKeys.cs:29-31`: the console exists only under `GAME_DEV \|\| DEVELOPMENT_BUILD \|\| UNITY_EDITOR`.<br>`GameBuild.cs:70` sets `GAME_DEV` on `-ftfDev` builds.<br>`IwSceneKeys.cs:48`: `Load` is refused while `Suppressed`.<br>`GameRoot.cs:56-59,65,70`: the gates include the console, and the console is part of `WantsCursor`.<br>`GameRoot.cs:110-116` fixes the cursor the console sets.<br>Callers that ignore input while the console is open: `MenuController.cs:303,315,339`, `InspectView.cs:306`, `PocketsView.cs` (Update) and `SavePicker.cs:136`.<br>Update order checked: MenuController (-500) runs before the console (0), and `consoleWasOpen` covers the frame in which the console closes. |
| 3 | No gamepad for the phone or inspect | **verified, with new problems** | Bindings: `make_inputactions.py` (AppPrev/AppNext on LB/RB, Zoom on the triggers).<br>`GameUi.cs:93` gives buttons Automatic navigation; `PhoneController.cs:128-129` patches old scenes.<br>`PhoneController.cs:287-313`: selection and frame.<br>PadDefault / PadScroll in Messenger, Feed and Map.<br>`InspectView` `ReadInput`: stick rotate, trigger zoom.<br>New problems: N2, N3 and N5 below. |
| 4 | DSP stings keep running through a pause | **verified (game side)**; R1 still open | `MenuController.cs:299,309,345-356`: the pause waits while `K == Dip` and for `glitchDelay + 0.25 s` after DeathOn.<br>Open: the Sting-phase restore and the knock/doorbell timers still run during a pause (FtfAudio hook R1).<br>New side effect: N4. |
| 5 | One Esc resumes and closes the overlay | **verified for Esc / Back** | `MenuController.cs:908` sets `PauseConsumedFrame`.<br>`PhoneController.cs:230`, `InspectView.cs:306`, `PocketsView.cs` (Update) and `SavePicker.cs:136` ignore that frame.<br>Not covered: the Interactor and the phone's pad selection (N2). |
| 6 | Phone and views stay live under the pause | **verified** | `PhoneController.cs:209-211,218`: no app Tick and no message Tick while paused.<br>`:363-365`: raycasters and the dim are off.<br>`FeedApp.cs:262` pauses the video; Tick (`:318`) resumes it.<br>`InspectView.cs:301`, `PocketsView.cs` (Update) and `SavePicker.cs:135` return while Paused. |
| 7 | Mode changes do not tell the views | **verified** | `InspectView.cs:76`, `PocketsView.cs:55` and `SavePicker.cs:50` close on a mode other than Playing/Paused.<br>`ForceClose` frees the gate at once (`SavePicker.cs:54-60`, `PocketsView.ForceClose`).<br>`SaveSystem.cs:529-531` closes inspect, pockets and the picker.<br>The pockets' pending reopen is dropped outside Playing.<br>Traced: a death card over the picker, the save ritual over a picker that just closed, and a pause plus load over an inspect view. |
| 8 | The dialog lets clicks through | **verified** (the Blocker needs R0, the scene re-assembly) | `MenuBuilder.cs:458-459`: full-screen blocker.<br>`MenuController.cs:264-269`: the run-time raycaster fallback (the canvases are siblings, so the dialog keeps its own raycaster).<br>`:212`: `Push` refuses a page that is already on the stack. |
| 9 | No autosave; a stale "Last saved" | **verified** | `MenuController.cs:789-800,815,877`: autosave after New Game, both in the same scene and across scenes.<br>`SaveSystem.cs:414-424`: timed autosave, with the gates.<br>`:274,533,378`: RunSave.<br>`:279`: label.<br>Small new issue: N7. |
| 10 | SetResolution on every scene load; no revert | **verified** | `MenuSettingsApplier.cs:48,130`: static `lastDisplay` and `displayBooted`.<br>`MenuController.cs:372,377-414`: Keep/Revert. The 15 s countdown runs on unscaled time.<br>Esc, Revert and the timeout all restore the values. The delayed save waits (`:297`), and the file keeps the old mode if the game hangs in an unsupported one. |
| 11 | Rebinding conflicts; wrong "Put back" key | **verified, with one edge case** | `MenuRebinder.cs:32-48`: keyboard first.<br>`:146-147`: the wheel is excluded.<br>`:67-97`: swap or refuse.<br>Swaps on a Move composite part and refusals for left/right/middle mouse were traced and are correct.<br>Edge case: N8. |
| 12 | PhoneLocked survives load and New Game | **verified** | `SaveSystem.cs:275,551`. |
| 13 | Clock and messages run on the death card | **verified** | `GameRoot.cs:68,84`: Frozen, cleared on every mode change.<br>`MenuController.cs:937` sets it after `SetMode(Scripted)`.<br>`GameClock.cs` and `PhoneController.cs:211` check it. |
| 14 | A corrupt settings file resets everything | **verified** | `GameSettings.cs:84-99`: `LoadFrom`, then the `.bak` fallback.<br>An empty, unparsable or version-0 file counts as unreadable. |
| 15 | Performance hot spots | **partly** (as reported) | Unread count only on Changed (`PhoneController.cs:413`).<br>Typing buffer (`MessengerApp.cs:189-195,222-224`); the caret index logic was checked and is correct.<br>Header cache (`SaveSystem.cs:178-201`): `ApplyInPlace` clones (`:528`), so the cached headers are never the live state.<br>`Physics.SyncTransforms` in `InteractionUtil.OverlapsPlayer` is unchanged (still open). |

The MotionLight (`Assets/Game/Runtime/Interaction/MotionLight.cs`, wired in `GameAssembler.Cafe.cs:334-335`) was reviewed:
- The player pivot is at the feet (`GamePlayer.cs:137`).
- The café floor is at world y 0.18, and the trigger spans y 0.18-1.98, so a player on the corridor floor is detected.
- Only lights that start off are driven by it: the night scene (`cafe.json` `"night": {"enabled": false}`).
- No LightSwitch shares this light (`"switch": 0`).
- One issue: N9.

## 2. New findings

### N1. blocker: after "Return to title", New Game starts with the key items gone (the back door cannot be opened)

Files:
- `Assets/Game/Runtime/Interaction/PickupItem.cs:28,31`: `Start` calls `SyncWithPockets`, which only ever hides an item.
- `GameState.Data` is static. Nothing resets it on the way to the title: `MenuController.cs:923-929` (`ReturnToTitleRun`) and `BootToMenu` (`:625-653`).
- `SaveSystem.cs:269-276` (`NewGame`) raises `GameState.Reset`, but `SyncWithPockets` never shows an item again.

What goes wrong:
1. The player takes the apron and `back_door_key` and goes to the title, by the pause menu or the death card.
2. The evening scene is loaded fresh, but `GameState.Data` still holds the old pockets. Each `PickupItem.Start` therefore hides its item and marks it taken.
3. New Game resets the state, but the items stay hidden and cannot be interacted with (`CanInteract` is false when taken).
4. `cafe_door_back` is locked with `back_door_key` (`cafe.json:99-101`), so the back door can never be opened in that run.

The same happens for a New Game started from the night or day scene (the cross-scene path). Continue / Load are not affected: `RestoreState` reapplies each item's saved state.

Fix, both parts:
1. Make the sync two-way on a state reset: `void SyncWithPockets() { SetTaken(GameState.HasItem(itemId), false); }`. On a load, `RestoreState` runs after Reset and still wins.
2. In `MenuController.Awake`, when `WillBootToMenu()` is true, call `GameState.Adopt(new SaveData())` before any `Start` runs. The title scene then never shows a previous run's state.

### N2. major: the pad's A on "Resume" also uses the object under the crosshair (and can send a phone reply)

Files:
- `make_inputactions.py`: `buttonSouth` is both UI `Submit` and Player `Interact`.
- `MenuController.cs:332`: `Top.Submit()` leads to `Resume()` (`:901-909`) in MenuController.Update (order -500).
- `Interactor.cs:93-104` (order 0) runs later in the same frame. It sees Playing and `Interact.WasPressedThisFrame()`, and calls `Use(t)`.
- `PhoneController.cs:293-304` (order -100): after a pause opened by focus loss over the phone in Use, the first Playing frame selects the app's `PadDefault()` (`lastPadPref` was cleared while paused). The EventSystem then submits that same A press on it.

Player impact:
- A pad player who resumes with A while facing a door, a pickup or the save bench toggles the door, opens the inspect view or opens the slot picker.
- With the phone up (a focus-loss pause), A on Resume presses the messenger's first reply choice, which is a story answer, or "like" / Destination.

Mouse clicks are not affected, because `OnPointerClick` fires on release.

Fix:
- In `Interactor.Update`, return when `MenuController.PauseInputConsumed`.
- In `PhoneController.PadNavigation`, do not change the selection in the frame `PauseInputConsumed` is true. Wait until A is released first: `Gamepad.current.buttonSouth.isPressed`.

### N3. major: a pad-only player is stuck after pressing A on any key-binding row

Files:
- `MenuRebinder.cs:140-152`: the operation excludes `<Gamepad>` and cancels only through `<Keyboard>/escape`.
- `MenuController.cs:295`: while `rebinder.Active`, Update returns before any menu input.
- Nothing calls `MenuRebinder.Cancel()` anywhere in `Assets/Game`.

Player impact:
- In Options > Controls, A on "Interact", "Move forward" or any other key row starts a keyboard rebind.
- No pad button can finish or cancel it, and B and Start do nothing. The menu is dead until a keyboard key or mouse button is pressed, and that press is then bound.
- This is a hard dead end on a pad-only setup (TV, Steam Deck without touching the trackpad).

Fix, either option:
- In `MenuController.Update`, while `rebinder.Active`, cancel when the pad's East or Start was pressed this frame: `if (Gamepad.current != null && (Gamepad.current.buttonEast.wasPressedThisFrame || Gamepad.current.startButton.wasPressedThisFrame)) rebinder.Cancel();`. A 10 s timeout is a cheap extra guard.
- Or skip `Begin` when `GameInput.PadActive`, and show "Key bindings are for keyboard and mouse" in the hint line.

### N4. minor: a deferred pause survives a death card or a load and pops up right after the next load

Files:
- `MenuController.cs:105,305-310`: `pausePending` stays true while a sting is pending.
- `:360` sets it on focus loss.
- Only the Playing branch clears it. `ShowDeathCard` (`:932-942`), `LeaveToBlack` (`:761-770`) and `FinishIntoPlay` (`:789-800`) leave it set.

Player impact:
1. The player presses Esc during a scare's 4.5 s dip, and the story then shows the death card (Scripted).
2. The player chooses "Continue from last save".
3. As soon as `FinishIntoPlay` hands over control in the same scene, the pause menu opens by itself.

Fix: set `pausePending = false` in `LeaveToBlack`, `ShowDeathCard` and `FinishIntoPlay`, or whenever the mode leaves Playing.

### N5. minor: the phone's pad focus follows the last device only while the phone is fully up

Files:
- `PhoneController.cs:293`: `pad = st == Use && up >= 1f && !paused && GameInput.PadActive`. The short-circuit means `PadActive` is not sampled at all while walking or while the phone is rising.
- `GameInput.cs:65-80` samples on demand, and a key press counts only in the frame it happens.

Player impact:
- **Pure pad player:**
  - The first raise of a session shows no focus frame, because the tap on North is over before `up` reaches 1.
  - The first d-pad press then both selects the default and moves past it.
  - The first A press presses a button the player could not see was focused.
- **Keyboard-and-mouse player who touched the pad earlier:** Tab raises the phone with an amber frame and a selected button. Space or Enter then presses that button.

Fix: sample `GameInput.PadActive` once at the top of `PhoneController.Update`, or in `GameRoot.Update`, every frame and unconditionally.

### N6. minor: keyboard-only play has dead ends (the phone and look)

Files:
- `make_inputactions.py`: no keyboard binding for `Look`.
- `PhoneController.cs:294-297`: any key press makes `PadActive` false, and then the phone selection is cleared. The UI `Navigate` arrows therefore never move between phone buttons.

Player impact:
- Without a mouse, a player cannot turn.
- A player also cannot open a thread, choose a reply, switch apps with the dock or pick a map destination. App keys 1-3 and the lower key work.
- The menus, the pockets and the save picker do work with the keyboard alone (`GameUiList`, MenuController navigation).
- Keyboard and mouse together have no dead end.

Fix:
- Treat a keyboard `Navigate` press like pad input in the phone: select `PadDefault()` and show the frame. Submit is already Enter/Space.
- Optional: arrow-key look bindings for accessibility.

### N7. minor: after a manual save, "Last saved" names the autosave, not the slot

Files: `SaveSystem.cs:344-352`. `WriteManual` calls `Done(manual)` and then `WriteAutosaveNow` calls `Done(auto)`, so `RunSave` ends up as the autosave mirror (`:378`), and `LabelFor` (`:289`) prints "(Autosave)".

Player impact: the player saves in Slot 1 at the bench, and the pause / quit line says "Last saved: just now (Autosave)".

Fix: in `WriteManual`, after the mirror, set `RunSave = d` (the manual capture).

### N8. minor: "Put back" rebound to a mouse button shows the right mouse button and rebinds it next time

Files:
- `MenuRebinder.cs:37-46`: the row's binding is found by the current effective path, keyboard first and then mouse.
- `Back`'s bindings are `[<Mouse>/rightButton, <Keyboard>/q, …]` (`make_inputactions.py`).

Player impact:
1. The player rebinds "Put back" to a mouse side button.
2. The Back action now has no keyboard binding, so `PrimaryIndex` returns index 0 (the right mouse button).
3. The row shows "Right Button", as if the rebind failed.
4. The next rebind of that row changes the right mouse button, and the conflict check maps the wrong binding to the row.

Fix: fix each row's binding index once from the asset's default paths, for example by the binding `id` of the default keyboard binding, instead of looking it up again by the current override.

### N9. minor: the corridor motion light also reacts outside the corridor

Files:
- `MotionLight.cs:33`: `zone.bounds.Contains(...)` tests the world AABB.
- The trigger is rotated by `yaw 145` (`cafe.json`, `cafe_corr_sensor.trigger`).

Player impact: the 1.1 x 3.14 m box becomes an AABB of about 2.7 x 3.2 m. At night the light switches on when the player is up to about 0.8 m beyond the corridor walls, in the rooms next to it.

Fix: test in the box's local space:
`var lp = zone.transform.InverseTransformPoint(pos) - zone.center;`
then `Mathf.Abs(lp.x) <= zone.size.x * 0.5f && …` for each axis.

### N10. minor: the FOV option shows no change while paused

Files:
- `GamePlayer.cs:110` sets `walkingRig.fieldOfView`.
- The rig eases to it with `Time.deltaTime` (`FtfViewpointRig.cs:116-117,132`), which is 0 under the pause.

Player impact: the picture is visible on the left 55 % beside the pause panel, but moving the "Field of view" slider in the pause menu changes nothing until the player resumes.

Fix: while paused, have `GamePlayer.ApplySettings` snap the rig FOV, for example with a small `FtfViewpointRig.SnapFov()` that sets `currentFov = fieldOfView` and calls `ApplyFov()`.

## 3. Play-through trace (first-time player)

The flow traced:
1. Boot: the first-launch cards, then the main menu.
2. New Game, then the walk to the café, the doors (AutoDoor, DoorHinged swing / staff), the apron and the key (inspect, then Keep).
3. The save point: picker, then ritual.
4. The phone: messages, reply typing and send, feed, map destination and route.
5. Pause, then Options: FOV, brightness, volume, a key rebind.
6. The bench save, Return to title, then Continue.

This flow works on keyboard and mouse. Exceptions:
- N1 when the player starts another New Game after returning to the title.
- N10 (FOV in pause).
- N7 (save label).

The checked transitions hold:
- **Mode changes:** Loading is held until the card is gone. Pockets, inspect and the picker close on mode changes.
- **The ritual:** Scripted, and the gate is freed in LateUpdate.
- **Continue:** the newest file by `savedUtc` (the autosave mirror).
- **Autosaves:** the New Game autosave runs after the fade-in, and the cached headers are cloned before use.

On the pad, the dead end is N3, and the misfires are N2 and N5. On the keyboard alone, the dead ends are N6.

## Summary

- Round 1: 14 of 15 findings are verified fixed. #15 is partly fixed, as reported (`SyncTransforms` is open). #4 has its known FtfAudio gap (R1).
- New findings: **blocker 1** (N1), **major 2** (N2, N3), **minor 7** (N4-N10).
