# Package B: Stations (builders, gates, boards, signs)

Findings: 06-1, 06-2, 06-9, 06-11, 06-12, 06-13, 06-15, 06-16 (edit-mode part), 13-7, 13-9 (only the helper IcCard.YenEn), 14-2, 14-14 (rail files and the IC card item text), 02-14.

**Owns:** `Assets/Game/Runtime/Rail/`: TicketGate, StaffWindow, IcCard, GateReader, FareMachine, DepartureBoard, RailSubtitle, RailNames; `Assets/Game/Runtime/Menu/MenuSubtitleBox.cs` and the method
`ApplySubtitles` in MenuSettingsApplier (rest of that file: package F); `Assets/Game/Editor/Rail/`: StationBuilder*.cs, RailWiring, RailScenes, RailTests; `Tools/world/station/` except scenery.py; the IC card row in
`Assets/Game/Content/items.json`.

**Seams and notes**

- The station scenes will be rebuilt and re-baked once by the integrator (RailScenes / bake batches): put every geometry and light fix in the generators, order 14-2, 06-2, then the rest.
- The later graphics loop will work on the stations again; here fix what is broken, not taste.
- 06-13: the forecourt at 岩槻 needs a readable lit station name and a way for the eye to the entrance, inside the look's light rules (CLAUDE.md lighting table).
- Station name boards / announcements text with 七里: romanise "Nanasato" everywhere (14-2), including Tools/world/station/timetable.py output if it stores romaji.

DECISIONS numbers: see the FR table head for block B.
