# Report: menus (Phase C, PLAN C5)

Worker: menus. Scope: RESEARCH_MENUS C.1 first launch, C.2 main menu, C.3 transitions and loading card, C.5 options, C.6 pause; C.4 save model called through an adapter.
Nothing was run in Unity, and I ran no git commands. Compiled offline only (see "Compile state").

## 1. Files

Runtime, `Assets/Game/Runtime/Menu/` (namespace `Game`, assembly Game):

| File | Class | What it does |
|---|---|---|
| MenuController.cs | `MenuController` (DefaultExecutionOrder -500) | Owns every menu and the mode changes Boot→Menu/Playing, Menu→Loading→Playing, Playing↔Paused, Return to title. Registers on `GameRoot.Menus`. Page stack, input (UI map + Player Move/Pause), first-launch cards, confirmations, loading card, pause, death card. |
| MenuBuilder.cs | `MenuBuilder`, `MenuBuildAssets` | Builds the whole menu UI from code: main canvas (camera space on the menu rig), overlay (options/pause/load/extras), cards, subtitle preview, dialog, calibration marks, mic test, EventSystem + InputSystemUIInputModule if the scene has none. |
| MenuPage.cs | `MenuPage` | One page: rows, focus, stacking of visible rows, scroll, layer (0 main, 1 panel, 2 card, 3 dialog). |
| MenuRow.cs | `MenuRow`, `MenuRowKind` | One row: Button, Choice, Slider, Rebind, Text. Focus = white + 4 px nudge left; pointer enter/click/drag; hidden rows are not drawn, never greyed. |
| MenuHitArea.cs | `MenuHitArea` | Invisible raycast target (no vertices). |
| MenuSettingsTable.cs | `MenuSettingsTable`, `MenuSettingDef`, `RebindDef` | One table for every C.5 setting: page, label, kind, range, choices, get/set on `GameSettings`, test value. `ResetPage`. Rebind rows. |
| MenuSettingsApplier.cs | `MenuSettingsApplier` (DefaultExecutionOrder 500) | Applies `GameSettings` live on `GameSettings.Changed`: display, quality, brightness, reduce effects, mixer volumes (dB = 20·log10 v, 0 % = -80), T1/T2, mono, mute when unfocused, subtitle style, title-card speed, microphone. `Current` static. |
| MenuSaveBridge.cs | `MenuSaveBridge` (static) | Adapter for the save API (reflection on `GameRoot.Saves` / type `Game.SaveSystem`, because the SaveSystem did not exist when I wrote this). |
| MenuBackdropGlide.cs | `MenuBackdropGlide` | Two-pose glide of the menu rig: 40 s each way, smoothstep, hold 5 s, unscaled time. Static `PathAt`. |
| MenuRebinder.cs | `MenuRebinder` | Interactive rebinding (Keyboard&Mouse group), Esc cancels, saves with `GameInput.SaveOverrides`. |
| MenuMicTest.cs | `MenuMicTest` | Live meter, threshold mark and "heard" flash, only while the Microphone page is visible. |
| MenuSubtitleBox.cs | `MenuSubtitleBox` | Optional box behind a subtitle text (setting "Background box" + opacity). |
| MenuMonoDownmix.cs | `MenuMonoDownmix` | Mono option: averages channels on the AudioListener. |
| MenuTexts.cs | `MenuTexts` (static) | All menu wording (our own, rule 5), date/place/playtime formatting with English fallback. |

Editor, `Assets/Game/Editor/` (namespace `Game.EditorTools`, assembly Game.Editor):

| File | What it does |
|---|---|
| GameAssembler.Menus.cs | `static partial void StepMenus(Ctx c)`: evening scene only, it builds the menu rig `MenuRig` (from the FtfRig_Menu prefab, AudioListeners removed) and gives it the backdrop pose and glide. It adds the rig to `c.switcher.rigs` as the start rig, finds or creates `FtfUiAudio`, builds the UI and sets `c.game.Menus`, then runs the checks (`CheckMenus`). `public static CheckPose(Ctx, MenuPoseFinder.Pose)`. |
| MenuPoseFinder.cs | Finds the backdrop pose. Candidates are on the Route 122 south pavement 18-48 m west of P7, looking east at the café (b_pref2_dollshop). The pose must be 25-40 m from the café, with the eye at 1.6 m. Checks: ground ray, capsule overlap, 4 view rays. Glide 1.2 m and 3° yaw. Prefectural Road 2 is the fallback. `Targets(out aim)` is public. |
| MenuTests.cs | Batch test `Game.EditorTools.MenuTests.RunBatch` (also menu item Tools/Game/Menu Tests). |

## 2. Public API others use

- `GameRoot.Menus` is set to the `MenuController` (assembler and Awake).
- `MenuController`: `OpenPause()`, `Resume()`, `ReturnToTitle()`, `ShowDeathCard()`, `Confirm(message, yes, no, focusNo, onYes, onNo)`, `Page(id)`, `PlayHover()/PlayClick()`. Statics: `MenuController.Pending` (scene-change hand-over), `ScenePath(key)`, `QuitGame()`.
- `MenuSettingsApplier.Current.RescanSubtitles()`: call this after a HUD with subtitle texts is created, so the subtitle style applies to it.
- `MenuSettingsApplier.UserDb(GameSettings)`: the user dB for each exposed mixer parent, in the order of `MixerParams`.
- `MenuSettingsApplier.SensitivityFor(thresholdDb)` = -10 - threshold, which maps the user threshold onto `FtfMicInput.sensitivityDb`. The fixed trigger stays at -10 dBFS (S§8).
- The menu reads these statics, which already exist: `FtfRecipeLook.UserBrightness` (C-2), `FtfRecipeLook.ReduceScreenEffects` (C-4), `FtfHeadBob.amplitudeScale` (C-3; the player sets it from `GameSettings.HeadBobScale`).

Behaviour notes:

- **Pause.** Esc, or `GameRoot.FocusLost` when "Pause on focus loss" is on. Pause opens only in `Playing`, never while the phone, inspect or pockets are open, and is deferred while `FtfRigSwitcher.IsSwitching`. It sets `Time.timeScale = 0` and `AudioListener.pause = true`. UI cues still play, because the UI2D preset has ignoreListenerPause. The pause page shows "Last saved: ...". Return to title and Quit ask "Unsaved progress since <time> will be lost.", with No focused.
- **New Game and Continue.** These fade to black (1 s) and then show the loading card: black, with the date and place typed at 0.05 s per character (FtfTitleCard). The walking rig is swapped in under black with `SwitchImmediate`, then the game fades in. A save from another scene goes through `MenuController.Pending` and a scene load.
- **First launch.** Cards in this order: notice (at least 5 s), brightness (0.8-1.5 through the real filter, three dark marks), subtitles (on/off and size, live preview), headphones and microphone (opt-in, "Keep off" focused). `firstLaunchDone` is saved after the last card.

## 3. How the lead runs and tests it (Unity)

```
Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleEveningBatch   # StepMenus runs inside the assembler (evening: rig + UI; night/day: UI, no menu rig)
Tools/unity/run_method.sh Game.EditorTools.MenuTests.RunBatch                   # exit 0 = no FAIL
```

MenuTests prints `FTF-CHECK menus.<name>: PASS|FAIL` lines and a final `FTF-RESULT menus PASS|FAIL (n pass, m fail)`. Its blocks:

- **SettingsRoundTrip:** temp folder, `settings.json` written twice (`.bak` made), every `MenuSettingDef` round-trips its test value, defaults, `ResetPage`, clamping.
- **Maths:** slider → dB (100 % = 0, 50 % = -6.02, 0 % = -80), default user dB all 0, mic threshold mapping, glide `PathAt` (ends, hold, midpoint), subtitle sizes, English date fallback.
- **UiBuild:** builds the UI in a temp scene and checks every page id, rows, canvas modes and sort orders, start rig, subtitle preview colour (#F4E352), one EventSystem, the mic closed, and calibration marks.
- **Pose:** opens the evening scene. It checks the assembled MenuRig (25-40 m, eye 1.6 m, no overlap, view rays, glide < 1.5 m / < 8°), or runs MenuPoseFinder if no rig is assembled yet.

The assembler's `CheckMenus` adds its own FAILs for:

- pages and rows;
- the menu rig as start rig, with FOV 47.3 (§8.1);
- the main canvas bound to the menu camera;
- exactly one AudioListener, one EventSystem and one FtfUiAudio;
- the game mic closed.

It WARNs when the pose uses the Prefectural Road 2 fallback or the café is partly hidden. Judge the pose by capture.

Still to do in Unity:

- capture the menu (target mean luma about 23, §10.12) and append a LOOK_LOG row;
- check by eye that the café is in frame and the wordmark does not cover it.

## 4. Compile state

- With my rename (below), my runtime and editor code compiles with 0 errors and 0 warnings. Tested with an isolated build: the full runtime minus `Runtime/Phone/**`, plus the full editor (`/tmp/cc_menus/iso2`).
- `TMPDIR=/tmp/cc_menus bash Tools/game/compile_check.sh all` still fails today, only in the phone worker's files (`PhoneUiBuilder.cs`: `MapApp`, `FeedApp`, `PhoneStyle` missing; work in progress). The Game.Editor errors in that run come from the stale Game.dll that the failed runtime build leaves behind. They disappear once Phone compiles.
- **Important fix, made in my own folder:** my row class was first called `MenuItem`. In namespace `Game.EditorTools`, `Game.MenuItem` hides `UnityEditor.MenuItem`, which broke the `[MenuItem]` attributes in GameAssembler.cs and GameplayTests.cs. I renamed it to `MenuRow` (file `MenuRow.cs`). Rule for every worker: no runtime type in namespace `Game` may share a name with a UnityEditor or UnityEngine type that editor code uses (MenuItem, Selection, Editor, Tools, ...).

## 5. Proposed DECISIONS rows

The lead assigns the numbers.

| Decision | Reason |
|---|---|
| Options, Load, Extras and Pause are a Screen Space - Overlay canvas (crisp, no colour trail): a flat 70 % black panel on the right 45 %, with the scene visible on the left. Only the main menu list and the wordmark are Screen Space - Camera on the menu rig (smeared, §10.6). | RM C.5: settings must be readable, and acceptance check 3 (§10.12) wants overlay text without a trail. |
| FOV slider 55-80, default 60 (§8.1). The sprint, seated and zoom FOVs keep their offsets from the base. The menu rig stays at 47.3. "Sprint FOV change" On/Off. | RM C.5 comfort: 60 is the report value; a higher FOV reduces motion sickness. Values below 55 are not offered. |
| Menu backdrop: an evening view from the Route 122 south pavement, 25-40 m west of P7, looking east at the café (the building that replaces b_pref2_dollshop). Eye at 1.6 m. Two-pose glide: 40 s each way, smoothstep, 5 s hold, translation < 1.5 m, yaw < 8°, unscaled time. Found by code (`MenuPoseFinder`) with ground, overlap and view-ray checks. Fallback: the Prefectural Road 2 pavement SW of P7 (WARN). | The brief and RM C.2: the menu shows the game's world, slow motion, no cuts. The FtfRig_Menu FOV of 47.3 (§8.1) is kept. |
| Pause: `Time.timeScale = 0` and `AudioListener.pause = true`. UI cues still play (UI2D, ignoreListenerPause). Pause opens only in Playing, never over the phone, inspect or pockets, and is deferred while a rig switch runs. Esc or `GameRoot.FocusLost` (setting) opens it. Grain keeps moving (it uses frameCount, §4.1), so the still frame does not look frozen. | RM C.6. A live paused frame keeps the look; deferring during the 2.5 s rig switch avoids a stuck fade. |
| Volume sliders 0-100 % map to dB = 20·log10(v), and 0 % = -80 dB. They write the exposed parents MasterVol ... MusicVol (snapshots never touch them, §2.1 of the spec). The menu-music ramp is added on top of MusicVol. | Audio spec S§2.1: user volume lives on the exposed parents only, so snapshots and the calibrated levels (A13) stay exact at 100 %. |
| Microphone test: a separate `FtfMicInput` recorder runs only while the Microphone options page is visible. This is an exception to "suspended on the Menu rig" (A70); the game mic stays closed. The threshold slider (-30..-3 dBFS) maps onto `sensitivityDb`, so the fixed trigger of -10 dBFS (S§8) is unchanged. | RM C.5: the player must see the mic work before playing. The recorder is closed as soon as the page is left. |
| Graphics quality Low / Medium / High changes only shadow resolution, shadow distance and texture mip limit. AO, bloom and every FtfRecipeLook value stay (§4.1, §10.5). The project has one quality level; High = the current settings. | The look is the game's identity (§10.11); quality may only lower cost. |
| Mono audio: channel average on the AudioListener (`OnAudioFilterRead`). Off by default; it does not change the renders. | RM C.5 accessibility. |
| Japanese date and place text uses English fallback ("Fri 15 Aug, 21:40", "Iwatsuki, Honcho") as long as Inter / VT323 lack the glyphs (`TMP_FontAsset.HasCharacter`). | The project has no CJK font asset; see request 5. |

## 6. Requests to the lead (changes outside my folders)

1. **SaveSystem API.** The bridge looks for these members on `GameRoot.Saves` (or a `Game.SaveSystem` instance):
   - `bool HasAnySave`
   - `SaveData NewestSave()`
   - `IList<SaveData> ListSaves()`
   - `void Load(SaveData)`
   - `void DeleteSlot(SaveKind, int)`
   - `void NewGame()`
   - `string LastSavedLabel()`

   It warns once for each missing member and falls back to `GameState.Adopt` / `GameState.NewGame`. If the save worker uses other names, I adapt only `MenuSaveBridge.cs`. `Load` is called only after the right scene is loaded: `MenuController` switches scenes through `Pending`.
2. **FtfStingDirector and pause (FtfAudio, not edited).** The big sting is `PlayScheduled` on the DSP clock (`kDspSting`), and the DSP clock keeps running in pause. A pause during `KPhase.Dip` would fire the sting into the pause menu, or late. Fix: add `OnPause(bool)` to FtfStingDirector. On resume it shifts `kDspSting` and the restore time by the paused DSP duration and calls `SetScheduledStartTime`. The alternative is a read-only `IsPending` that the menu uses to defer the pause. For now `OpenPause` only warns once when `K == Dip`.
3. **FtfUiAudio writes AmbienceVol itself** (the T1/T2 offset), which overwrites the user's Ambience slider. My applier writes the user dB plus `ui.AmbienceOffsetDb` again in LateUpdate. Proper fix: give FtfUiAudio a `userAmbienceDb` field that it adds itself.
4. **Build settings:** `Iwatsuki_Day.unity` is not in the build list (Evening and Night are). `LoadScene` refuses scenes that are not in the build and logs an error.
5. **CJK fallback font:** a free Noto Sans JP / Noto Serif JP subset as a TMP fallback for Inter and VT323 (CREDITS row, OFL). Until then English fallback is used (§5 row).
6. **GameSettings additions** (only through the report, as the brief says): controller look sensitivity X/Y, invert Y for the pad, vibration on/off, hold-to-zoom vs toggle. RM C.5 lists them; they are not in `GameSettings`, so the Controls page does not offer them yet.
7. **Gameplay must read these settings:**
   - `crosshair`, `interactionPrompts`, `holdToPress`, `sprintToggle`, `crouchHold`, `mouseSensitivity`, `mouseSmoothing`, `invertX/Y`, `phoneTabAlwaysUse`, `fov`, `sprintFov`, `HeadBobScale`. The menu only stores them and raises `GameSettings.Changed`.
   - `speakerNames` and `soundCaptions`, which need the subtitle system.
8. **HUD:** after GamePlayer or the HUD creates subtitle texts, call `MenuSettingsApplier.Current?.RescanSubtitles()` (it also rescans once a frame after Start).
9. **EventSystem:** MenuBuilder creates the scene's only EventSystem + `InputSystemUIInputModule` (actions = `GameInput.Asset`) if none exists. The phone worker should reuse it, not add a second one. `CheckMenus` fails on two.
10. **FtfMicInput.Current:** the mic test toggles the game mic's `enabled` to restore `Current` after its own recorder closes. A public `FtfMicInput.SetCurrent(this)` would be cleaner.

## 7. CREDITS rows

None. No new external asset; fonts are the existing Inter, Libre Baskerville and VT323 (already credited).

## 8. Known gaps

- Nothing has been run in Unity. Menu luma (target about 23), pose framing and the readability of the wordmark over the café are not checked by eye or capture.
- Load list rows show kind, date, place and play time, without thumbnails.
- Speaker names and sound captions are only stored (request 7).
- Brightness calibration shows the marks on black through the gameplay filter, not over a night still. The menu tape noise may run over the calibration card (it is the menu rig's look). Reduce screen effects removes it.
- No chapter select, no night or day menu backdrop (the menu rig exists only in the evening scene; Return to title reloads the evening scene).
- Credits text has "[placeholder: team names]".
- Controller-only rebinding is not offered: rebinds cover the Keyboard&Mouse group.
- The DSP sting during pause is not fixed (request 2).
