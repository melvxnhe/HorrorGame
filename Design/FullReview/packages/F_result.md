# Package F: result (menus, settings, credits page)

Branch `fr/f`. **No Unity test was run** (build brief): the batches below are the integrator's. Done here:
- compile check 12 x ok before every commit, key scan OK
- the menu code itself run with dotnet 8 against small stand-ins for Unity (outside the repo), with the package F checks of `MenuTests`: 47 pass, 2 fail. The two wait for other packages:
  K's `credits.txt` and G's line in `GameInput`. In a throw-away copy of F + G with K's file and both lines from "Asks" the result is 49 pass, 0 fail, and that copy compiles (12 x ok)
- mutation runs: with a fix taken out, at least one check fails (02-3, 02-4, 02-5, 02-7, 02-10, 02-11, 02-12, 02-16, 13-6, 14-1, 12-8, 01-11)
- dry-run merges with b, g, h, j, k: the only conflict is the FR table in `DECISIONS.md`: keep all rows

Checks are in `Assets/Game/Editor/MenuTests.cs`, region `FullPass`, names "FR <finding> ...". Decisions: FR-60 .. FR-69.

| Finding | State | How | Check |
|---|---|---|---|
| 14-1 / 02-1 / 11-1 | done (menu side) | credits page reads `Resources/Credits/credits.txt` at run time; short built-in text with every CC BY author if it is missing; scrolls with wheel, keys, pad; Back stays on screen | FR 14-1 (8); one fails while the file is missing |
| 02-3 | done | focus is reset before the page is laid out | FR 02-3; stress test `focus` (two lit rows) |
| 02-4 | done | the wheel moves the list, not the focus; a pointer that lies still never takes the focus | FR 02-4 (3); page `opt_controls_wheel` |
| 02-5 | done | "Speaker names" and "Sound captions" hidden until something uses them | FR 02-5 |
| 02-6 (menu side) | done | hint line in keyboard or pad words, follows the device in use | FR 02-6; pages `main_pad`, `load_pad`, `credits_pad` |
| 02-7 | done | resolution / window mode applied 1 s after the last step or on leaving, asked once; no wrap from Native to the smallest | FR 02-7 (6) |
| 02-8 | done | microphone question, row and recording behind `MenuSettingsTable.MicInUse = false` | FR 02-8 |
| 02-9 | done (text) | the notice no longer promises a flicker "in one sequence" | FR 02-9. The effect itself: see Tracking |
| 02-10, 02-11 | done | conflicts found across walking, phone, app, pause and riding keys: swap or refuse; own default always free; notices use the row names | FR 02-10 (5), FR 02-11 (3) |
| 02-12 | done | "Reset to defaults" asks before it keeps another display mode, and lays the page out again | FR 02-12 (2) |
| 02-13 | built, not seen | windowed at Native = 80 % of the desktop; a size that does not fit becomes 80 % | FR 02-13 (2, the maths only). Needs a Windows PC |
| 02-16 | done | load rows show `<  Load  >`; arrows can be clicked; the hint names Delete | FR 02-16 (3); page `load_delete` |
| 02-18 | done | headings "Credits" and "Notices", no placeholder names | FR 02-18 |
| 02-19 | partly | settings and rows "Stick sensitivity", "Invert stick vertical"; **no effect until the G line below is in** | FR 02-19 (fails until then) |
| 12-8 | partly | Low 40 m / 2 cascades / lamp shadows from the bake / nearer detail, Medium 80 m / 2 cascades, High unchanged; **small-prop distances need the H line below** | FR 12-8 (5) |
| 12-8, AO + MSAA on Low | proposal, off | `MenuSettingsApplier.LowDropsAoAndMsaa` (FR-63) | FR 12-8 "keeps contact shadows ..." |
| 01-11 | done | play that starts without window focus pauses once the load has let go | FR 01-11 (4) |
| 03-12 | done (binding) | V also holds the phone close | FR 03-12 |
| 03-15 | done | stress test reports texts that TextMesh Pro drops whole | `UiStressTest` kind `vanished` |
| 13-6 (menu part) | done | "Controls" row in the pause menu | FR 13-6; "scene.the assembled evening scene has every row ..." |

Also added to `UiStressTest` because B and G asked for it: `rail_approach_*`, `rail_lasttrain_*` (three subtitle sizes, box on) and `pockets_8`.

## Batches for the integrator, in this order

1. Merge K, G, H, B, J, then put in the two lines under "Asks". `MenuTests` fails without them on purpose.
2. `GameAssembler.AssembleAllBatch`: the pause "Controls" row and the two stick rows are built into the 9 scenes. Everything else of F works without it.
3. `bash Tools/unity/run_method.sh Game.EditorTools.MenuTests.RunBatch`
4. `bash Tools/game/ui_stress.sh fr1`, then `bash Tools/game/ui_stress.sh fr1_scene -uiSource scene`. Expected `vanished`: exactly 7 different texts before J (4 x Dock/Key, 3 x Feed Btn/Count),
   0 with J. Without B, `rail_*` pages overlap at the larger sizes. The new pages have never been rendered: if one reports an issue, look at its picture before you change the UI.
5. Player build, then the junction at Low, Medium and High: one LOOK_LOG row each.

## Asks

- **G / integrator**, `GameInput.LookDegrees` (same lines as in G's result):
  ```csharp
  bool pad = Look.activeControl != null && Look.activeControl.device is Gamepad;
  float k = pad ? 180f * Time.unscaledDeltaTime * s.stickSensitivity : FtfLookMath.DegreesPerCount * s.mouseSensitivity;
  return new Vector2(d.x * k * (s.invertX ? -1f : 1f), d.y * k * ((pad ? s.stickInvertY : s.invertY) ? -1f : 1f));
  ```
- **H / integrator**, `MenuSettingsApplier.ApplyQuality`, before `bool plain = ...` (the class exists only on H's branch):
  `Iwatsuki.IwDrawDistance.SetDistances(PropDistances[q].x, PropDistances[q].y);`
- **G, optional ask to F not done:** a row for damaged saves on the load page. Today they are left out of the list; it needs G's `SaveSlotInfo.unreadable`.
- **K, J:** nothing. `credits.txt` has the right path and format; V is bound and J's phone code reads it.

## Checks that could not be run here

`MenuTests.RunBatch` and `UiStressTest` as a whole, the scene check, the real text layout, the first-launch and loading coroutines, real key names from the Input System, everything in a built player.
The stand-ins measure text by an estimate, so "fits its one line" is only sure after batch 3.

## What a tester should look at

- **Low in a built player:** do fixed things still cast lamp shadows (café, stations, night town)? The setting needs a shader variant that Unity may strip from a build; only the player shows it.
- Windows: windowed at Native: is the title bar reachable? Step through resolutions, wait, Revert; leave the page inside the first second.
- Controls page: wheel to the end with the pointer on the list, then arrow keys with the mouse lying still.
- Credits to the end with wheel, keys and pad. Load page: arrows, Delete, right click.
- Rebind V, F and the right mouse button; put the phone on the bell's key. Restart: still there?
- Alt-tab during a loading card. First launch: three cards, no microphone question.

## Lines for the tracking files

- **HUMAN_TODO:** windowed mode at Native on the PC (title bar, taskbar); look at Low with and without contact shadows and edge smoothing.
- **HANDOVER:** the credits come from `Assets/Game/Resources/Credits/credits.txt`, no scene build needed. The microphone question returns with `MenuSettingsTable.MicInUse`.
  Before the first scene calls `SetDeath`, "Reduce screen effects" must cover the death stack (FR-67): it does not today.
- **HANDOVER, test count:** take it from the first real `MenuTests` run; none is claimed here.
- **LOOK_LOG:** one row per quality level (batch 5).
- **Questions for the human:** May Low drop contact shadows and edge smoothing (FR-63)? Shall sound captions and speaker names be built, or their rows removed for good?
