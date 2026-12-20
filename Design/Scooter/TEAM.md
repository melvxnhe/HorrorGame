# How the scooter build gets done (team plan)

Dec 20, 2026 · written at Melvin's request: "for each thread I want them to plan how they're gonna get their work done ... what team of Opus 5.5 agents they're gonna use and set up".

## Team (all Claude Opus 5.5)

| Agent | Owns | Files it may change | Runs |
|---|---|---|---|
| **Lead** (this thread) | SC1 rental core, integration, every Unity run, docs, commits, the PR | everything; the only one who commits | Unity (one process at a time), offline compile, tests |
| **App** | SC2: the のりば phone app (sign-up + quiz, ports list + route, ride page, return photo, receipts), `MapApp.SetDestinationPoint`, a dock of four | `Assets/Game/Runtime/Share/ShareApp.cs`, `Assets/Game/Runtime/Phone/*`, `Assets/Game/Editor/PhoneUiBuilder.cs` / `GameAssembler.Phone.cs`, `Assets/Game/Editor/PhoneTests.cs` | offline compile only |
| **Model** | SC3 look: the seated e-scooter as own geometry (`Tools/world/share/share_build.py`, bpy), FBX + info JSON with the part names the assembler expects | `Tools/world/share/`, `Assets/Game/Art/Share/` | Blender as a Python module (bpy) |
| **Sound** | SC3 sound: 9 own-synthesis clips (`Tools/share_audio/share_audio.py`), loudness and true-peak checks, import rules | `Tools/share_audio/`, `Assets/Game/Audio/Share/`, an import-rule file in `Assets/Game/Editor/` | Python checker venv |
| **Reviewer** | SC4: a fresh read of the whole diff (correctness, 0 GC per frame, assembly rules, generator-only wiring), findings in `Design/Scooter/reviews/R1.md` | only the review file | read-only |

## Why this split

- Unity can run only one process at a time in the container (`Library/` lock), so every Unity step stays with the lead; helpers never start Unity.
- The three helpers touch disjoint files, so they work in parallel in the same checkout without conflicts; none of them commits.
- The interface between them is already fixed in code: `ShareSystem` / `ShareModel` (app), the part names in `GameAssembler.Share.cs` (model), the clip names in `WireShareAudio` (sound).
- The reviewer starts only when the code is complete and gets the code, not the lead's conclusions.

## Order

1. Lead: SC1 code (done), Unity import, `ShareTests` / `RideTests` / assembler.
2. In parallel: App, Model, Sound.
3. Lead: integrate, rebuild scenes, run every gate, captures, audio render.
4. Reviewer, then the lead answers each finding.
5. Lead: docs (DECISIONS SC-*, HANDOVER, HUMAN_TODO, CLAUDE.md), Windows build, PR.
