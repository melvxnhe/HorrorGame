# Phase C report: gameplay (C1 player, C2 interaction, C4 saving)

Worker: gameplay, 2026-12-11. No git, no Unity run (lead runs both). Offline compile: **0 errors in my files**: Core + Player +
Interaction + Save (runtime) and my editor files compile clean when built alone (`Tools/game/compile_check.sh` logic, `TMPDIR=/tmp/cc_gameplay`).
The full `compile_check.sh all` currently fails in `Runtime/Phone/` (FeedApp / MapApp not written yet, phone worker in progress). Because
`Game.dll` is then missing, every editor file shows "type not found" errors, mine included. That is a knock-on failure, not a fault in my code.

## 1. What I built

### C1 Player: `Assets/Game/Runtime/Player/`

| File | Class | Public API |
|---|---|---|
| `GamePlayer.cs` | `GamePlayer : MonoBehaviour` (RequireComponent CharacterController) | fields `head`, `walkingRig`, `walkSpeed 1.5`, `sprintSpeed 2.0`, `eyeHeight 1.6`, `standHeight 1.8`, `radius 0.3`, `crouchEyeHeight 1.05`, `crouchHeight 1.2`, `crouchSeconds 0.25`, `crouchSpeedFactor 0.6`, `peekSpeedFactor 0.7`, `pitchLimit 85`, test hooks `useScriptedMove/scriptedMove/scriptedSprint`; `Yaw`, `Pitch`, `Crouched`, `Sprinting`, `HorizontalSpeed`, `EyeHeightNow`, `Controller`, `Eye`; `Init()`, `ApplySettings()`, `GetCapsule(out a, out b, out r)`, `CanStand()`, `SetCrouched(bool, instant)`, `Teleport(feet, yaw, pitch)`, `CaptureInto(SaveData)`, `RestoreFrom(SaveData)`, `Tick(dt)` |

Behaviour:
- Same hierarchy and numbers as IwWalker. `FtfHeadBob.SetMoveState` and `FtfFovKick.SetSprinting` are called every frame. FtfFootsteps
  stays on the player and is untouched.
- Input:
  - All input comes from GameInput actions, and only while `GameRoot.LookAllowed` / `MoveAllowed` say so.
  - Look uses `GameInput.LookDegrees()` (sensitivity and invert from settings).
  - Optional smoothing: settings `mouseSmoothing` 1 = 30 ms, 2 = 70 ms, as an exponential remainder, so the total rotation is unchanged. Default is off (§8.1).
- Sprint: hold, or toggle via `sprintToggle`. The toggle ends when the player stops.
- Crouch: toggle, or hold via `crouchHold`. The eye moves 1.6 to 1.05 m over 0.25 s and the controller goes 1.8 to 1.2 m. Speed is x0.6 and there is no sprint.
  Standing up is refused under a ceiling (capsule overlap); in hold mode the player stays down until there is room.
- Phone in Peek: speed x0.7, no sprint.
- `GameSettings.Changed`:
  - The rig's base FOV is set to `settings.fov`. The rig lerps to it with its §8.1 zoom formula.
  - The sprint kick only plays when `sprintFov` is on.
  - `FtfHeadBob.amplitudeScale` is set to `HeadBobScale` (C-3). Steps keep firing.

### C2 Interaction: `Assets/Game/Runtime/Interaction/`

Contract classes (names and fields exactly as in TEAM_BRIEF; each is in its own file):

| Class | Contract fields | Extras I added |
|---|---|---|
| `Interactable` (abstract) | `verb = "Use"`, `holdToUse`, `interactable = true`, `lockedPrompt = "Locked"`; `virtual CanInteract`, `virtual Prompt`, `abstract Interact(Interactor)` | `virtual Locked`; `protected virtual DefaultVerb`: a verb left at "Use" shows the type default (Open / Take / Look / Read / Rest); `static event Action<Interactable,string> Feedback` with "open", "close", "locked", "unlock", "take", "inspect", "keep", "putback", "on", "off", "rest", "blocked", "full" (a hook for sound and story) |
| `DoorHinged : Interactable, IGameStateful` | `leaf`, `openAngle = 90`, `duration = 0.6`, `locked`, `keyItemId` | `swingBothWays`: chooses the side away from the player at each opening; otherwise the sign of `openAngle` sets the direction. Ease-out swing, 1.2 degree rattle when locked, prompt "Unlock" when the key is in the pockets (the key stays in the pockets). State `o=;l=;s=`. `SetOpen(bool, animate)`, `Step(dt)`, `IsOpen`, `Angle` |
| `DoorSliding : Interactable, IGameStateful` | `leaf`, `openOffset`, `duration = 0.5`, `locked`, `keyItemId` | the same lock and key logic; state `o=;l=` |
| `AutoDoor : MonoBehaviour, IGameStateful` | `leaves`, `openOffsets`, `radius = 1.6`, `duration = 0.8`, `locked` | optional `player` (empty = GameRoot's player), `SetLocked`, `OpenAmount`; state `l=` |
| `Drawer : Interactable, IGameStateful` | `body`, `openOffset`, `duration = 0.35` | state `o=` |
| `LightSwitch : Interactable, IGameStateful` | `lights`, `emissiveRenderers`, `on = true` | uses a MaterialPropertyBlock for `_EmissionColor` (shared materials are never edited); optional `toggle` transform; prompt "Switch off" / "Switch on"; state `on=` |
| `PickupItem : Interactable, IGameStateful` | `itemId`, `inspectFirst = true` | `Take()`, `Taken`. Full pockets (6) give the toast "Your pockets are full". A taken item hides its renderers and colliders but stays in the scene. An item already in the pockets hides itself at Start and on `GameState.Reset`. State `taken` / `here` |
| `Inspectable : Interactable` | `title`, `transcript`, `canKeep`, `itemId` | **also `IGameStateful`** (the "kept" state; null when `canKeep` is off, so read-only boards need no persistent id); `Keep()`; adds to `GameState.Data.inspectedItems` |
| `SavePoint : Interactable` | `placeName = "Café staff room"` | verb "Rest"; `CanInteract` is false outside `GameMode.Playing` (so it is hidden in scripted sequences) |

Other classes in this folder:
- `Interactor` (on the player):
  - Ray: sphere cast radius 0.05, reach 2.0, mask everything except Ignore Raycast.
  - It picks the nearest `CanInteract` hit. A solid collider in front stops the cast; trigger colliders count.
  - It drives the FtfCrosshair dot and the prompt line "E  Open" (the key label is cached; the line is rebuilt only when the target or prompt changes).
  - A 0.6 s hold with a fill ring applies unless `holdToPress` is on.
  - Methods: `Probe()`, `Use(it)`, `Current`, `PromptLine`, `Eye`. It loads `items.json`.
- `GameHud`: crisp overlay with:
  - FtfCrosshair (ring, dot, sizes from FtfUiStyle), the prompt, the hold ring, the toast and the "Saving" / "Saved" indicator (bottom right, shown for at least 1.5 s, "Saved" for 2 s).
  - Each changing element sits on its own nested canvas.
  - It follows the `crosshair` setting (RingAndDot / DotOnly / Off) and `interactionPrompts`.
  - API: `GameHud.I.Toast(text)`, `SaveStarted()`, `SaveFinished(ok)`, `SetTarget`, `SetHold`.
- `InspectView`, step by step:
  1. It builds a render copy (meshes and materials only, with the lightmap index and scale-offset copied).
  2. The copy moves to 0.35 m in front of the camera in 0.25 s (ease-out), scaled to a 9 cm bounding radius.
  3. Flat objects turn to face the viewer; other objects keep world up.
  4. A flat black 60 % backdrop (a camera-child quad, shader `Game/InspectDim`, ZTest Always + ZWrite On, queue 3990; the copy is drawn at queue 4000) dims everything behind it. The backdrop follows the copy back while it travels.
  5. Controls: LMB drag rotates (pitch clamped to 80), the wheel zooms 0.22-0.5 m, R toggles the transcript panel (crisp), E keeps (keyboard only, because LMB is the drag), RMB / Q / Esc put it back.
  6. Time keeps running. The original is hidden while the copy is out.
  - API: `Open(model, title, transcript, keepable, Func<bool> keep, Action putBack, camera)`, `OpenItem(itemId, putBack, camera)`, `Keep()`, `PutBack()`, `ForceClose()`, `Tick(dt)`, `FlushGate()`.
- `PocketsView`:
  - The I key opens it when `InteractAllowed`. It shows at most 6 rows (name and one line of text from items.json) and "Nothing in your pockets." when empty.
  - Click, Enter or E inspects the item; put back returns to the list. I / RMB / Q / Esc close it.
- `GameUiList`: keyboard and mouse list selection without an EventSystem. Arrows or W/S move, Enter/Space/E (keyboard) activate, hover selects and a left click activates. It reads only GameInput actions.
- `ItemDatabase` / `ItemDef`: reads items.json. `Get`, `Has`, `NameOf`, `All`, `Load`, `EnsureLoaded`.
- `InteractionUtil`:
  - `OverlapsPlayer`: the leaf-against-capsule test with a bounds early-out.
  - `SolidColliders`, `SetVisible`, `EaseOut`, and helpers for the `k=v;k=v` state strings.
- `GameplayFonts`: texts that contain Japanese switch to a dynamic TMP font asset. It is made once from `Resources/NotoSansCJKjp-Regular-JIS` (the font another worker placed at `Assets/Game/UI/Fonts/Resources/`). The Inter assets are Latin only.
- `Shaders/GameInspectDim.shader`.

**Doors never push the player.** After every animation step, the leaf's solid colliders are tested against the player's capsule (inflated by 2 cm).
If they overlap, the step is undone and the leaf stops. The next press reverses it. Drawers and auto doors (while closing) do the same.

**Esc and menus:** inspect, pockets and the save picker release their GameRoot gate in **LateUpdate** of the closing frame. The Esc that
closes them therefore never opens the pause menu in the same frame. MenuController already checks the overlays of the last frame, so the two fit together.

`Assets/Game/Content/items.json`: `apron`, `back_door_key`, `order_slip`, `staff_notice`, `receipt`. Each has `name`, `nameJa`, `description`,
`transcript` (English), `inspectModel` (optional Resources prefab path) and `placeholder: true`. All wording is ours and marked as placeholder.

### C4 Saving: `Assets/Game/Runtime/Save/`

- `SaveSystem` (registers as `GameRoot.Saves`, `SaveSystem.Instance`):
  - **Files** in `persistentDataPath/saves/`:
    - `slot_1..3.json` and `auto_0.json` (newest) / `auto_1.json` (previous). Each autosave rotates `auto_0` to `auto_1`, so only 2 are kept.
    - An optional `<same name>.png` holds a 320 x 180 thumbnail: the active camera rendered once through the look, without the overlay UI. It is skipped in batch mode and when there is no graphics device.
    - Files are JSON through JsonUtility, written by `AtomicFile` (temp file, then replace, keeping a `.bak`).
  - **Read:** `ReadFile` falls back to `.bak` when a file does not parse. `Migrate()` is the saveVersion hook, with a `static event Migrating`; saves from a newer game version are refused (null).
  - **Static API:** `Dir`, `DirectoryOverride` (tests), `PathOf`, `ScenePathOf(key)`, `Read`, `Info`, `List()` (Autosave, Previous, Slot 1-3), `ListNewestFirst()`, `Newest()`, `AnySaveExists`, `Delete`.
  - **Menu API** (the exact names MenuSaveBridge reaches by reflection): `HasAnySave`, `NewestSave()`, `ListSaves()`, `Load(SaveData)`, `DeleteSlot(kind, slot)`, `NewGame()`, `LastSavedLabel()` ("4 min ago (Autosave)").
  - **Capture:**
    - Copies `GameState.Data` and adds the player (position, yaw, pitch, crouch).
    - Adds every `IGameStateful` on an object with a `GamePersistentId`, keyed **`<sceneKey>:<id>`** (`#Type` is appended for a second component on the same object).
    - Then raises `event Action<SaveData> Capturing`. The phone hooks it by reflection; the name and signature match.
  - **Restore:**
    - `Load(d)`: if the save belongs to this scene it is applied in place (`ApplyInPlace`): close inspect / pockets → `GameState.Adopt` → player → objects → `event Restored` → walking rig active → `GameMode.Playing`.
    - If it belongs to another scene, `GameSession` loads `Assets/Iwatsuki/Scenes/Iwatsuki_<Evening|Night|Day>.unity` by build index. The new scene's `SaveSystem.Start` then applies the save.
    - `LoadSlot`, `Continue()`.
  - **Autosave:** `RequestAutosave(place)` writes at once when allowed (Playing, phone not in Use, not inspecting, no modal UI, not scripted, no ritual running). Otherwise it stays pending and is written on the first allowed frame (`AutosavePending`, `FlushPendingAutosave()`). `WriteAutosaveNow` is not gated.
  - **Manual:** `WriteManual(slot, place, mirrorAutosave = true, png)`. The autosave mirrors a save-point save (RM C.4 (b)).
  - **Save point flow:** `OpenPicker(place)` → `SavePicker` → `SaveFromPicker` → ritual: `GameMode.Scripted` (no input, cursor locked), thumbnail, 1 s fade to black, write, 0.3 s hold, 1 s fade in, back to Playing, then "Saved" for 2 s. The fade sets `FtfScreenFade.Alpha` on the switcher's fade in LateUpdate, after the switcher's own push.
  - **Other events:** `Saved`; `static LastWritten`.
- `SavePicker`:
  - Shows slots 1-3 with their header ("8月15日 (金) 21:40 · Café staff room · 0:42 played", or "Empty") and Cancel, on a flat 70 % black.
  - "Overwrite this save?" opens with **No** focused. Keyboard and mouse both work.
  - Holds `SetUiModal(true)` while open. API: `Open`, `Close`, `Choose(row)`, `Confirm(bool)`, `IsOpen`, `Confirming`, `FlushGate`.
- `GameSession`: DontDestroyOnLoad. It runs the async load behind its own IMGUI black and carries the save until the new scene has applied it.
  API: `HasPending`, `IsLoading` (true from the request until the new scene has applied the save), `events Loading(path) / Loaded(SaveData)`, `LoadAndApply(path, data)`.

### Editor (`Assets/Game/Editor/`)

- `GameAssembler.Player.cs` `StepPlayer`: `DestroyImmediate(IwWalker)`, adds `GamePlayer` wired to `c.head` / `c.walkingRig` (the eye height is taken from the walker), sets `c.game.Player`. Checks are FTF-CHECK lines.
- `GameAssembler.Interaction.cs` `StepInteraction`: the Interactor on the player (eye = walking camera, items.json); GameHud, Inspect and Pockets under `GameRuntime/Gameplay`; sets `c.game.Interactor`.
- `GameAssembler.Save.cs` `StepSave`: `GameRuntime/Gameplay/Save` (SaveSystem + SavePicker); sets `c.game.Saves`. It also checks that `ScenePathOf(sceneKey)` equals the scene path.
- `GameplayBuild.cs` (my file, shared by the steps and the tests):
  - It holds all the generator code: `AddPlayer`, `AddInteraction`, `BuildHud`, `BuildInspect`, `BuildPockets`, `AddSave`, `BuildSavePicker`.
  - Canvases are Screen Space Overlay with the 800 x 600 reference canvas matched to width (FtfUiStyle) and Inter fonts.
  - Sorting orders: HUD 12, inspect 35, pockets 36, save picker 50.
  - `CheckContent(scene, report)` is **for GameValidate**. It checks that item ids resolve, that every Interactable has a collider, and that every IGameStateful has a unique `GamePersistentId` (read-only Inspectables are exempt).
- `GameplayTests.cs`: see below.

## 2. How the lead runs and tests it

1. Assemble as before: `Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch`. Look for FTF-CHECK lines starting `player:`, `interaction:`, `save:`.
2. **Edit-mode tests:** `Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunBatch` (menu: Tools/Game/Gameplay Tests (edit mode)).
   - It builds a temporary unsaved scene: ground, the player built as the world builder does (IwWalker first, then the swap), the walking rig prefab, a hinged door, a locked door + key, a drawer, a switch with a light, two pickups, a readable, a save point and an auto door.
   - It calls the logic directly and writes about 80 FTF-CHECK lines; exit 0 means no FAIL.
   - Saves go to `Temp/gameplay_tests_saves` (never to the real saves). Settings are restored and never written.
   - Covered:
     - Player: FOV and bob-Off settings, steps fire at bob Off with the camera not moving, capture / restore with crouch, no standing under a ceiling.
     - Interactor: picks the door, nothing beyond 2 m, blocked by a wall, gate closed while the phone is up.
     - Doors: 90 degrees, swings away from the player, close, restore, **stops at the player instead of pushing**, locked + key; auto door open / locked / away.
     - Drawer, switch, pickup, pocket limit 6, inspect open / pose / put back / keep, pockets list and select.
     - Saving: slot 1 round trip (flags, pockets, doors, drawer, switch, player, mode); autosave rotation keeps 2; gated autosave pending then written; corrupt file → .bak; list / newest / delete; a newer version is refused; Capturing / Restored hooks.
     - Picker: modal, overwrite confirmation with No, Cancel. Save point: "Rest", hidden while Scripted.
   - One check is WARN-only: a CharacterController walk in edit mode, because `CharacterController.Move` may not run outside play mode.
3. **Play-mode variant:** `Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunPlayBatch`.
   - It uses the same scene, enters play mode (run_method.sh does not pass `-quit`), and an `[InitializeOnLoad]` driver with SessionState survives the domain reload.
   - Checks: a 3 s scripted walk (3.5-5 m, at least 3 steps with the bob Off); the Interactor picks the door; the prompt is "E  Open"; the door opens; the pickup goes to the pockets; a slot 1 save / load restores pockets and position. Then it exits itself.
   - A 120 s watchdog fails the run if play mode never starts. **Not verified here.** Entering play mode with an untitled scene in batch mode is the risky part.
   - If it does not run, use this manual list in the Editor (evening scene, after AssembleAll):
     1. Walk and sprint; check FOV 65.
     2. C crouch, then try to stand under a counter.
     3. Options: bob Off, so steps are heard but the view does not move.
     4. FOV 75.
     5. Aim at a door; the prompt reads "E  Open"; the door opens away from you. Stand in its arc: it stops.
     6. Drawer, switch.
     7. Take the apron (toast); take the key (inspect, then E); I shows both. Select one, then put it back: you return to the list.
     8. A locked back door opens with the key.
     9. Notice board: R shows the transcript; Esc puts it back and **does not** pause.
     10. Staff-room bench "Rest": picker, then slot 1, then fade, then "Saved". Again on slot 1: "Overwrite this save?" with No focused.
     11. Move and open doors, then Load slot 1 from the pause menu: everything is back.
     12. Autosave is not written while the phone is in Use.

## 3. Proposed DECISIONS rows (text)

- **C-g1 Player:**
  - `Game.GamePlayer` replaces `IwWalker` in the game scenes (the generator swaps it); IwWalker stays for the world tools.
  - Numbers from RP R1: crouch eye 1.05 m over 0.25 s, controller 1.2 m, speed x0.6, no sprint, no standing under a ceiling; phone Peek x0.7 and no sprint (RP R2).
  - Mouse smoothing is an option, off by default (§8.1: unsmoothed).
  - The sprint FOV kick (+5, §8.1) plays only when the `sprintFov` option is on.
- **C-g2 Interaction:**
  - Sphere cast 0.05 m, reach 2.0 m from the walking camera; a solid collider stops the cast.
  - Press by default; hold 0.6 s only for `holdToUse`; the `holdToPress` option turns all holds into presses (RP R5.1-R5.3).
  - Prompt line "<key>  <verb>" in Inter under the crosshair; locked objects show "Locked" without a key. No outlines or glow (RP R5.2).
- **C-g3 Inspect view, deviation from RP R5.8:** a flat black 60 % backdrop instead of "darkened and blurred". The look rules allow no extra screen effects (§10.11), and the brief asks for a flat 60 %.
  - It is a camera-child quad (ZTest Always / ZWrite On) with the copy drawn after it.
  - The copy is scaled to a 9 cm bounding radius so small and large items read alike.
  - The PPv2 AO of the world behind may tint the copy slightly. The copy is not in the depth texture; accepted.
- **C-g4 Doors and drawers never push the player:** a step that would make the moving part overlap the player's capsule is undone and the part stops (RP R5.4).
  `swingBothWays` doors pick the side away from the player.
- **C-g5 Overlay gates:** inspect, pockets and the save picker release their GameRoot gate in LateUpdate of the closing frame, so one Esc closes them without also pausing (RP R1 "Esc first closes phone / inspect, then pauses").
- **C-g6 Saves:**
  - World-object states are keyed `<sceneKey>:<persistentId>`, so the evening, night and day scenes keep separate states. Pocket items are global: an item that is already in the pockets hides its pickup in every scene.
  - `.bak` holds the previous version of a slot; a corrupt file falls back to it.
  - A save-point save also writes the rolling autosave (RM C.4 (b)).
  - During the save ritual the mode is `Scripted`.
  - The thumbnail is 320 x 180, rendered once through the look; there is none in batch mode.
- **C-g7 Japanese text in the gameplay overlay:** a dynamic TMP font made at run time from the Noto Sans CJK JP font in Resources, used only for texts that contain Japanese. The FtfLook Inter assets stay untouched.
- **C-g8 Canvas sorting orders** for the gameplay overlays: HUD 12, inspect 35, pockets 36, save picker 50.

## 4. CREDITS rows

None new. I use the existing FtfLook fonts and sprites. The Noto Sans CJK JP font in `Assets/Game/UI/Fonts/Resources/` was added by another worker, and its CREDITS row is theirs.

## 5. Requests to the lead

1. **IwWorldValidate conflict:** `Assets/Iwatsuki/Editor/IwWorldValidate.cs` line ~101 checks "one IwWalker with CharacterController, head and rig". After the game assembly there is none, because the brief asks for `DestroyImmediate`.
   Either run IwWorldValidate before `GameAssembler`, or let it accept `Game.GamePlayer`. Iwatsuki cannot reference Game, so the check would match by type name, or the game scenes would get a GameValidate equivalent. Line ~217 (`GetComponentInParent<IwWalker>`) is the same issue.
2. **GameValidate** can call `Game.EditorTools.GameplayBuild.CheckContent(scene, (name, ok, detail) => c.Check(...))`.
3. **Menus** (already compatible as far as I can see):
   - MenuSaveBridge member names exist on `SaveSystem`.
   - When MenuController loads another scene itself and then calls `Load(d)` there, the save is applied in place.
   - When `Load(d)` is called with a save of another scene, `GameSession` does the scene load. In that case the boot code of the new scene should skip the main menu while `GameSession.IsLoading` is true: `SaveSystem.Start` runs at order -500 and sets `GameMode.Playing`.
   - `ApplyInPlace` sets `GameMode.Playing`; menus should restore `Time.timeScale` on that mode change if the pause menu froze it.
4. **Café:**
   - Use item ids from `items.json` (`back_door_key` on locker 3 / the back door, `apron`, `order_slip`; readables carry their own `title` and `transcript`).
   - Put a `GamePersistentId` on every door, drawer, switch, pickup, auto door and keepable inspectable.
   - A door's `leaf` pivot must be the hinge.
   - `SavePoint` on `cafe_save_bench`.
   - `AutoDoor.player` can stay empty.
   - New items: send them to me / the lead for `items.json`.
5. **Audio:** `Interactable.Feedback` (static event) is the hook for door, lock, switch and pickup sounds. I add no sounds.
6. **Phone:** `SaveSystem.Capturing` / `Restored` are instance events of `Action<SaveData>`, matching the reflection hook in PhoneController. `RequestAutosave` refuses while the phone is in Use and writes later.
7. No EventSystem is needed for my UI (own hit testing through GameInput).
8. Please run `GameplayTests.RunBatch` and `RunPlayBatch` and the full compile after the phone files are complete. The shader `Game/InspectDim` is only checked by the Unity import.

## 6. Known gaps

- Not run in Unity. These are unverified:
  - the batch play-mode entry;
  - whether `CharacterController.Move` works in the edit-mode walk (WARN only);
  - the dynamic CJK font creation;
  - shader compile.
- **Inspect lighting:** the copy keeps the source's lightmap index and scale-offset, so it shows its baked light, not the light at the camera. Pocket items from another scene appear as a plain box unless `inspectModel` names a Resources prefab.
- **Sounds:** no locked-door rattle sound and no other sounds. There is only the Feedback hook and a small visual rattle.
- **Gamepad:** no glyphs. Inspect rotation uses the Look delta while Drag (LMB) is held, so it does not work on a gamepad yet.
- **Thumbnails:** written but not shown in the save picker. The menus' load page can show them through `SaveSlotInfo.thumbnailPath` or `SaveData.thumbnailFile`.
- **Scene-switch load:** the GameSession fade does not show the menus' loading card (they can listen to `GameSession.Loading`).
- `NewGame()` uses placeholder start clocks per scene (evening 18:40, night 23:30, day 10:00).
