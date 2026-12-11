# Fixes for review C2, Reviewer A (Design/PhaseC/reviews/REVIEW_C2_A.md)

Date: 2026-12-11. Worker: gameplay programmer. Unity was not run, because the lead is baking. There are no git writes.

Offline compile: `TMPDIR=/tmp/cc_fix2 bash Tools/game/compile_check.sh all` gives 0 errors for Game and Game.Editor.

Scope:
- Only run-time code (`Assets/Game/Runtime/**`) and the edit-mode tests changed.
- No assembler, builder, scene, FtfLook, FtfAudio, Iwatsuki or docs file was touched. Nothing needs a re-assembly.
- The input action asset is unchanged, so `make_inputactions.py` was not re-run.

## Per finding

| # | Status | What changed (files) |
|---|---|---|
| N1 blocker: key items gone after Return to title + New Game | **fixed** | **Two-way sync.** `Interaction/PickupItem.cs` `SyncWithPockets` is now two-way: `SetTaken(GameState.HasItem(itemId))` whenever that differs. On `GameState.Reset` (New Game, a load, a title reset), an item that is no longer in the pockets shows again and can be taken. On a load, `SaveSystem.ApplyInPlace` calls `RestoreState` after `Adopt`, so the saved state still wins.<br>**Title reset.** `Menu/MenuController.cs` `Awake`: when `WillBootToMenu()` (first boot, Return to title from pause or the death card), it calls `GameState.Adopt(new SaveData())` before any `Start`. The title never carries the previous run's pockets, flags or phone. The cross-scene New Game (night/day to evening) is covered by part 1: `Arrive` calls `NewGame` and raises Reset. |
| N2 major: pad A on "Resume" also uses the object / presses a phone button | **fixed** | **New frame stamp.** `Core/GameRoot.cs` adds `static int ResumedFrame`, stamped in `SetMode` on every entry into Playing (play mode only). It also adds `static bool InputConsumedThisFrame` (the frame is `ResumedFrame` or `MenuController.PauseConsumedFrame`).<br>**Interactor.** `Interaction/Interactor.cs` uses nothing in that frame. The prompt still updates.<br>**Phone.** `Phone/PhoneController.cs`:<br>- In that frame, `PadNavigation` starts a hold, and no phone button is selected until Submit (pad A / Enter / Space) is released.<br>- In general, a fresh selection is never made while Submit is held. This also covers "the first A after the mouse presses an invisible focus" (N5).<br>**Views.** `InspectView`, `PocketsView`, `SavePicker` and `PhoneController.HandleInput` now check `GameRoot.InputConsumedThisFrame` in place of `MenuController.PauseInputConsumed`. This covers a superset of the same frames. |
| N3 major: pad-only player stuck in a key rebind | **fixed** | `Menu/MenuRebinder.cs` `Tick`:<br>- The pad's **B (buttonEast) or Start** cancels a pending or running rebind, so the menu works again. MenuController already ignores input in the next frame.<br>- A **10 s timeout** (`MenuRebinder.TimeoutSeconds`) also cancels it.<br>`Menu/MenuTexts.cs` `RebindHint` is now "Press a key  (Esc or pad B cancels)". |
| N4 minor: deferred pause pops up after a death card / load | **fixed** | `Menu/MenuController.cs`: `pausePending = false` in `LeaveToBlack`, `ShowDeathCard` and `FinishIntoPlay` (just before Playing). `Update` also clears it whenever the mode is neither Playing nor Paused. |
| N5 minor: pad focus samples the device only while the phone is fully up | **fixed** | **Every-frame poll.** `Core/GameInput.cs` adds `PollDevices()`, the same per-frame poll without allocation. `PhoneController.Update` calls it every frame, unconditionally. The North tap that raises the phone now counts as pad use, so the default button is focused when the phone is up. A key press clears pad use in its own frame, so Tab no longer raises the phone with a stale pad frame.<br>**First d-pad press.** The press that turns the focus on selects the default. The EventSystem would then move that same press past it, so a new `PhoneController.LateUpdate` puts the selection back. It does this only in the frame the focus was made, and only when the selection stayed in the phone. |
| N6 minor: keyboard-only dead ends (phone, look) | **partly** | **Phone (fixed).**<br>- `GameInput.KeyNavActive` is set by an arrow key and cleared by mouse or pad input. Other keys leave it as it is: Enter / Space submit, 1-3, Tab.<br>- `GameInput.NavFocus` = `PadActive \|\| KeyNavActive`.<br>- `PhoneController.PadNavigation` uses `NavFocus`. Arrow keys therefore select phone buttons through uGUI automatic navigation, with the amber frame, and Enter / Space press them.<br>- A keyboard-only player can now open threads, choose replies, use the dock and pick map destinations.<br>**Look (not done).** Arrow-key look is **not added**, because it is not trivial:<br>- `GameInput.LookDegrees` treats every non-pad control as mouse counts, so it would need a deg/s path for keys.<br>- An arrow composite on `Look` would be a binding without a Controls row. `MenuRebinder.ResolveConflicts` would then refuse any rebind of a walk key to an arrow ("kept for Look").<br>- It needs a Controls row, or an exclusion. Listed under Known gaps. |
| N7 minor: "Last saved" names the autosave after a slot save | **fixed** | `Save/SaveSystem.cs` `WriteManual`: after the autosave mirror, `RunSave` is set back to the manual capture when the manual write succeeded. `LastWritten` still ends at the mirror. |
| N8 minor: "Put back" rebound to a mouse button shows the right mouse button | **fixed** | `Menu/MenuRebinder.cs`:<br>- `PrimaryIndex` chooses the keyboard-first binding by the asset's **default path** (`binding.path`), not the override (`effectivePath`), so a row keeps the same binding index after any rebind.<br>- `IsKeyboardMouse` uses the default path for group-less bindings.<br>- `ResolveConflicts` still compares effective paths, as before. |
| N9 minor: motion light reacts outside the corridor | **fixed** | `Interaction/MotionLight.cs`: new `public static bool Contains(BoxCollider, Vector3)`. It tests in the box's local space: `InverseTransformPoint(p) - center`, against `size / 2` on each axis. `Update` uses it in place of `zone.bounds.Contains`. |
| N10 minor: FOV slider in the pause menu shows nothing | **fixed** | `Player/GamePlayer.cs` `ApplySettings`: in `GameMode.Paused`, it calls `walkingRig.Tick(1f)` once. The Lerp factor `5 * dt` clamps to 1, so the current FOV snaps to the new base. The walking rig has `lookEnabled: 0`, so Tick only sets the FOV.<br>FtfLook is unchanged, so there is **no** new `FtfViewpointRig.SnapFov`: FtfLook is off limits. |

## Tests added (edit mode unless noted)

**`GameplayTests.TestReviewFixesC2`** (new, runs after `TestReviewFixes`). Edit mode runs no `OnEnable`, so the test hooks the pickups' `GameState.Reset` subscription by reflection and unhooks it in `finally`.
- **N1:**
  - Take the apron, then `SaveSystem.NewGame()`: the pickup is visible, collidable and `CanInteract`, and it is not in the pockets.
  - Take it again, then `GameState.Adopt(new SaveData())` (the title reset): it is visible again.
  - Take it, save slot 2, New Game (it shows), then load slot 2: it is hidden and taken again (the load still wins).
- **N7:** after `WriteManual(2, …, mirrorAutosave: true)`, `LastSavedLabel()` contains "Slot 2".
- **N9:** a box turned by yaw 145 (1.1 x 1.8 x 3.14 m): a point inside counts as inside. A point 0.45 m beside the box does not, even though the world AABB contains it.
- **N10:** in Paused, FOV 75 with `ApplySettings()` sets `walkingRig.CurrentFov` to 75 at once.

**`GameplayTests` play mode (`PlayDriver` phase 0)**, **N2:** entering Playing stamps `GameRoot.ResumedFrame`, and `InputConsumedThisFrame` is true in that frame.

**`MenuTests.ReviewFixes`:**
- **N8:** on the asset copy, Back rebound to `<Mouse>/backButton` keeps `PrimaryIndex` at the same index.
- **N3:** `MenuRebinder.Begin`, with `startedAt` moved back past the timeout, then `Tick()`: the rebinder is no longer Active and the done callback ran. The pad B / Start path cannot be tested without a pad device.

Not covered by an automatic test:
- **N4:** the private coroutine state needs the built menu pages.
- **N5 / N6:** device input.

These need a manual check in the Editor:
1. Pad: tap Y to raise the phone. A frame should be on the default button.
2. Keyboard only: Tab, then the arrows. The frame should move and Enter should press.
3. Pad: pause with Start while facing a door, then press A on Resume. The door must not move.
4. Pad: Options > Controls, A on a key row, then B. The rebind should cancel.

**Unity test methods for the lead** (after the bake; no re-assembly is needed for these fixes):
1. `Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunBatch`
2. `Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunPlayBatch`
3. `Tools/unity/run_method.sh Game.EditorTools.MenuTests.RunBatch`
4. `Tools/unity/run_method.sh Game.EditorTools.PhoneTests.RunBatch` (regression run; the phone navigation changed)

## Proposed DECISIONS rows

| C-xx | decision | reason |
|---|---|---|
| C-xx | On the way to the title (first boot, Return to title), the game state is cleared (`GameState.Adopt(new SaveData())` in `MenuController.Awake`). Pickups sync two-way with the pockets on every state reset: an item not in the pockets shows again, and the saved object state of a load still wins. | Review C2-A #1: after Return to title, New Game started with the key items hidden and not takeable (the back door could never open). |
| C-xx | Input that resumes play is not passed on. In the frame the game enters Playing (`GameRoot.ResumedFrame`), the interactor, the phone, inspect, the pockets and the picker ignore their input. The phone makes no new button selection while Submit is held. | Review C2-A #2: the pad's A on "Resume" is also Interact and the phone's Submit (one button, two maps). |
| C-xx | A key rebind is cancelled by Esc, the pad's B or Start, or a 10 s timeout. Controls rows always rebind the same binding, chosen once by the asset's default path (keyboard before mouse). | Review C2-A #3 (a pad-only player was stuck in a rebind) and #8 (a row rebound to a mouse button pointed at another binding). |
| C-xx | Keyboard-only players navigate the phone with the arrow keys (uGUI automatic navigation, the same amber focus frame as the pad) and press with Enter / Space. Mouse or pad input turns the keyboard focus off. There is no arrow-key look yet. | Review C2-A #6: without a mouse the phone could not be used. Arrow look needs a deg/s key path and a Controls row (else the rebinder refuses arrows for walking). |

## Known gaps and requests to the lead

- **Arrow-key look is not added (N6).** It needs:
  - a keyboard path in `GameInput.LookDegrees` (deg/s, like the stick)
  - a `Look` composite in `make_inputactions.py`
  - a Controls row, or an exclusion in `MenuRebinder.ResolveConflicts`, so that walking keys can still be rebound to arrows

  This is suggested as a small follow-up.
- **R1 is still open.** The FtfStingDirector pause hook is unchanged from round 1.
- **The keyboard focus survives a phone close.** A keyboard-only player who used the arrows keeps the focus frame on the next raise. This is intended: the mouse or a pad clears it.
- **No re-assembly is needed.** The fixes act at run time on the scenes as they are assembled now.
