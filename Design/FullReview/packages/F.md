# Package F: Menus, settings, credits page

Findings: 14-1 / 02-1 / 11-1 (menu side), 02-3, 02-4, 02-5, 02-7, 02-8, 02-9, 02-10, 02-11, 02-12, 02-13, 02-16, 02-18 (the two headings and no placeholder names; the game's name stays IWATSUKI), 02-19, 12-8 (with `Low` also dropping contact shadows and
edge smoothing only if the picture stays inside the look: write it as FR row, off by default), 01-11, 03-15, 13-6 (only the "Controls" row in the pause menu).

**Owns:** `Assets/Game/Runtime/Menu/` except MenuSubtitleBox.cs, MenuSaveBridge.cs and the method `ApplySubtitles`; `Assets/Game/Editor/`: MenuTests, UiStressTest, GameAssembler.Menus.cs; `Assets/Game/Runtime/Core/GameSettings.cs`; `Assets/Game/Resources/GameControls.inputactions`
and `Tools/game/make_inputactions.py`; `Tools/game/ui_stress.sh`.

**Seams and notes**

- The credits page reads `Assets/Game/Resources/Credits/credits.txt` (package K writes it: names, sources, licence versions, wrapped plain text) at runtime, scrolls with mouse wheel, keys and pad, and falls back to a short built-in text if the file is
  missing (a test must fail in that case). No scene change needed for it.
- 03-15 first: the improved stress test must report exactly the seven vanished texts of finding 03-2 on today's scenes (package J fixes them).
- Package G owns GameInput / Interactor and shows gamepad glyphs in prompts (02-6). If you need a new binding or label, ask G through "Asks"; `GameInput.KeyLabel(...)` keeps its name and signature.
- 02-8: the microphone question goes away until something uses it (keep the code, hide the card and the row behind one constant).

DECISIONS numbers: see the FR table head for block F.
