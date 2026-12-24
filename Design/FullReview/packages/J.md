# Package J: Phone

Findings: 03-2, 03-3 / 06-4 / 13-4, 03-4 / 13-5 parts (1) and (2), 03-5 / 06-6, 03-7, 03-8, 03-9 (option a, messages and reservations through `GameState.Skipped`; ShareModel itself is package C), 03-10, 03-11, 03-12, 03-13 / 13-16, 03-14 (option a: upright English labels over the unchanged
picture), 03-16, 03-17, 03-18 (option a), 03-V1, 13-8 parts (1) and (2).

**Owns:** `Assets/Game/Runtime/Phone/` (in MapApp.cs not the methods `TickTaxi`, `TaxiState` and the taxi button handler: package D); `Assets/Game/Editor/`: PhoneTests, PhoneClipRender, PhoneImportRules, GameAssembler.Phone.cs; `Assets/Game/Content/places.json`, `walkgraph.json`; `Tools/game/map/`; `Tools/town_life/bus_timetable.py`,
`Assets/Iwatsuki/Layout/iwatsuki_buses.json`, `Assets/Iwatsuki/Scripts/Transit/IwBusTimetable.cs`; `Assets/Game/Art/Map/`.

**Seams and notes**

- 'Home' stays on the map (question 03-19 is still open).
- In rail scenes the map should show something true and useful: the station the player is in, or the train's position between stations, not a wrong dot.
- 03-6 (scooter route) uses your new station link; ShareApp is package C.
- Phone text, icons and pages are built by PhoneUiBuilder into nine scenes: say which changes need the re-assembly.
- 03-12 needs keys that can be read without new bindings where possible; a new binding goes to package F (GameControls.inputactions) as an ask.

DECISIONS numbers: see the FR table head for block J.
