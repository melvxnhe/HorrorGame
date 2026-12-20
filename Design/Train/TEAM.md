# Train ride build: how the work is split (2026-12-20)

Melvin asked each thread to plan its team. The build prompt is [BUILD_PROMPT.md](BUILD_PROMPT.md); the shared numbers are
`Assets/Game/Runtime/Rail/RailLayout.cs`; file ownership and interfaces are in [CONTRACT.md](CONTRACT.md).

| Who | Model | Owns | Runs Unity? |
|---|---|---|---|
| Lead (this thread) | Opus 5.5 | contract, RailNames / RailTimetable / IcCard / GameScenes / RailLayout, gates, machines, boards, platform trains, RideController, StationEdge, RailRuntimeBuilder, GameAssembler.Rail, RailTests, DECISIONS R rows, HANDOVER, commits, PR | yes, the only one |
| Helper 1: Station builder | Opus 5.5 | `Assets/Game/Editor/Rail/StationBuilder*.cs`: Iwatsuki station geometry, props with named anchors, lights for the bake | no (offline compile check only) |
| Helper 2: Carriage | Opus 5.5 | `Assets/Game/Editor/Rail/CarriageBuilder*.cs`, `Assets/Game/Runtime/Rail/SceneryStrip.cs`, `Tools/world/station/scenery.py` | no |
| Helper 3: Signs and sound | Opus 5.5 | `Tools/world/station/signs.py`, `Tools/world/station/rail_audio.py`, `Assets/Iwatsuki/Station/Signs/`, `Assets/Iwatsuki/Station/Audio/`, the Japanese font, CREDITS rows | no |
| Helper 4: Research, then review | Opus 5.5 | Higashi-Iwatsuki layout notes; at the end two independent reviews (code vs. CLAUDE.md rules; playthrough flow) | no |

Rules for every helper:
- Only the lead opens Unity (one Editor per project). Helpers may run `Tools/game/compile_check.sh` once `Library/ScriptAssemblies` exists.
- Work only in your own files; read anything. Never edit `docs/`, scenes, or another owner's file: ask the lead.
- Helpers do not commit or push; the lead reviews, runs, and commits.
- No story content (game-design rule): signs, boards and announcements are real station wording, nothing invented about people or events.
- No Tobu logo, no real business names (W§5a). Every external asset gets a CREDITS.md row (name, URL, licence).
- `/mnt/project-files` is a network mount: trailing slash on its path, never search the whole folder.

Order: lead writes the contract (done) -> helpers 1-4 in parallel -> lead integrates R2-R6 in Unity -> helper 4 reviews (two passes) -> lead fixes, captures, builds, PR.
