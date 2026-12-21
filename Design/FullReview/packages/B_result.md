# Package B: result (branch fr/b)

| Finding | Status | How | Check |
|---|---|---|---|
| 06-1 board cells overlap | done | `DepartureBoard`: columns in em of the letter size, auto-size off, last train as 終電 / Last in the type column, 6両 / 6c. Runtime: works on the boards in today's scenes. Letters 10.6 cm (Japanese), 8.6 cm (English). | RailTests "board columns ..." (real font), "rows fit the departure boards" |
| 06-2 night brighter than evening | done, needs rebuild + bake | `Cfg.NightLight` = 1.3 / 2.0 on every lamp (`MakeLight`) and every emissive `_Night` twin (FR-20). | "every lamp x 0.65 of the evening", "night emission x 0.65" |
| 06-9 gate closes on a step back | done | `TicketGate.Watch`: closes only when the player leaves at the other end or the time is up; a second tap on the open lane holds it (FR-24). | "gate: ..." (8 checks) |
| 06-11 centre handrail walk-through | done, needs rebuild | `StairSet`: thin sloped colliders per flight and landing (both stations). | "centre rail of ... is solid" |
| 06-12 sky wedge under the stair roofs | done, needs rebuild + bake | Roof on the walls' slope in `StreetStairShell` and `HStreetStairs`: gap 0.275 m -> below 0. | "no gap between walls and roof of ..." |
| 06-13 岩槻 entrance | done, needs rebuild + bake | Lit sign 岩槻駅 / Iwatsuki Station (own drawing, `signs.py`), warm baked lamp under the eave, pole Plaza_6 to x 3.4. Better than the verdict: the planted island is split too, because it blocked the straight way from the town side (FR-23). | "lit station name ...", "warm lamp ...", "straight way ..." |
| 06-15 dark LED panels, lamp heads | done; the 81 `.mat` files are patched, so today's scenes already show it | GI flag None (TL-22), LED panel cool x 1.1, lamp head cool x 1.4. | "every emissive material emits" (55 failed before) |
| 06-16 tests | edit-mode part done | New RailTests listed here. The RailSmoke steps are package A's (asks below). | - |
| 13-7 no money, no way home | done | `StaffWindow` lets a player without money in at 東岩槻 and out for what is on the card; `IcCard.Stranded / EnterOpen / AdjustCost`; machine hints "Ask at the staff window." (FR-22). | "money: a way home from every state" (72,813 states, 0 stuck; 270 / 891 stuck without the rules), 4 "staff: ..." |
| 13-9 amounts | helper done | `IcCard.YenEn(int)` = "1,300 yen", used in the gate, staff window and machines. The question who really takes money is Melvin's. | "yen in English", "amounts through YenEn ..." |
| 14-2 七里 | done | Nanasato in `RailNames`, the station signs and fare charts (id `shichiri` stays: saves). Signs show it at once (PNG only). | "七里 is Nanasato" |
| 14-14 touch / tap | done (rail files, IC card text) | "Tap card" everywhere. | "gate and bus use the same word" |
| 02-14 rail subtitles | done | `RailSubtitle` puts the Japanese line above the measured English text; `MenuSubtitleBox.also` = one box behind both. | "announcement lines at size ..." (3 sizes, box) |

## What was run, what not

- Run: compile 12 x ok before every commit; `check_secrets.py` OK. The gate and money tests ran offline (dotnet, the real `IcCard`,
  `TicketGate`, `StaffWindow`, `FareMachine` with small stubs for the Unity types): 14 PASS, and they FAIL with each fix taken out.
  Material scan over the `.mat` files: 122 lit, 0 dark, 31 night pairs at 0.65. `signs.py` reproduces the untouched signs byte for byte.
  Column widths, board heights, the roof line and the view to the sign were calculated with the real font and the real scene sizes.
- Not run: RailTests in the editor, the station builds, the bakes, every capture. No picture of the new stations exists yet.

## The integrator runs, in this order (one Unity at a time)

1. `Tools/unity/run_method.sh Game.EditorTools.RailScenes.BuildIwatsukiBatch` and `...BuildHigashiBatch`: both times of day, **with bake**
   (evening and night share the meshes, so neither may be left out). After package A's merge, because of `SpawnFromTown`.
2. `Tools/unity/run_method.sh Game.EditorTools.RailTests.RunBatch`: 0 FAIL. Before step 1 its scene part fails (lamps, centre rails, roofs,
   entrance); everything above it must pass at once.
3. `rail_smoke.sh`, then the rail captures (`RailCapture`; four new views in `shots.json`: east_stairs and board_free at 00:15 at 岩槻
   by night, north_stairs at 東岩槻), `look_check.py`, one LOOK_LOG row.

What to judge on the captures: night island and concourse darker than evening (mean luma); LED panels white but without a wide glow (if they
glow, lower `t["LedPanel"]` in `StationBuilder.Kit.cs`); the station name readable in `plaza`, evening and night (aim 12-16 mean luma at
night); no red or sky wedge in `east_stairs` / `north_stairs`; the 00:15 board shows 終電 / Last in red.

## Asks

- **A**: `RailLayout.SpawnFromTown` to x 1.2 (at x 0 the player walks into the end of the centre rail, which is solid now); RailSmoke: tap
  through the `Interactor`, step back out of the lane, walk through; walk straight from the town spawn up to the concourse; read a board text.
- **A**: `TaxiStand.cs` lines 26, 27, 35 and `RideController.cs` line 258 through `IcCard.YenEn` ("1300 yen" in the "not enough cash" line);
  `RideController.cs` line 10, comment: Nanasato.
- **D**: amounts in the bus and taxi lines through `IcCard.YenEn`.
- **F**: UiStressTest pages with the two announcement lines (approach at track 2, no more trains) at three sizes with the box on. RailTests
  measures them on the 800 x 600 reference only, not at every resolution.
- **K**: CREDITS.md, station signs row (about line 228): 40 PNGs instead of 36, with the entrance sign `front_iwatsuki`.

## What a tester should look at

- Both stations at night against the evening: platforms, concourse, forecourt. From the town side: do you find the entrance at once?
- A gate: tap, one step in, one step back, tap again, go through. The same on the way out. Two quick taps still say "not read".
- The boards from the ticket machines and from the platform, both languages, after 00:00 as well.
- Announcements with subtitle size Large and the box on. The street stairs: walk against the centre rail from the side.
- With the dev console or an old save: 東岩槻, 100 yen on the card, 0 cash. Ask the staff, ride, ask the staff at 岩槻.

## Lines for the tracking files

- HANDOVER "Phase R": stations changed by the full pass (FR-20..FR-25); RailTests opens the four station scenes now and needs them rebuilt.
- LOOK_LOG: one row for the station captures of step 3. LIGHTING.md, if it lists the stations: night lamps x 0.65, warm lamp "Entrance".
- HUMAN_TODO (H41-H43 group): judge the look of the two stations at night and the entrance sign.
- LEDGER: 06-1, 06-9, 13-7, 14-2, 14-14, 02-14 closed in code; 06-2, 06-11, 06-12, 06-13, 06-15 after the rebuild; 13-9 open (question).

Suggestion, not done: 東岩槻 has no lit name over its two entrances either; `StationFront` and `sign_front` would only need its text.
