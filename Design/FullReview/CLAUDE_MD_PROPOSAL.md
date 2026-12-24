# Proposal: a shorter CLAUDE.md

For the owner to accept, change or refuse (HUMAN_TODO Q13, finding 15-9). **CLAUDE.md itself has not been changed.** When phase FR is on `main`, write "finished, on `main` since <date>" in place of the branch name in A and B.

Why: CLAUDE.md is read at the start of every session. Its status part has grown to thirteen paragraphs about branches that are finished and combined, and it does not say how to rebuild or test the game. The text below says the same in less than half the length. All details stand in HANDOVER.md, section by section.

## A. The status part, new

Replaces everything from `## Status: read this first` up to the line before `## Mission of phase 1 (done)`.

```
## Status: read this first

The project is a playable first-person game world (Iwatsuki, one summer evening) without a story yet. A new session starts with [HANDOVER.md](HANDOVER.md): what exists, set-up of a fresh container, rebuild, checks, traps, open items. Then the DECISIONS rows of the area you touch.

**In progress: phase FR** (full review of the whole game, repairs, graphics loop), branch `claude/project-thread-1dr5wr`: HANDOVER.md "Phase FR", `Design/FullReview/PLAN.md`, `GRAPHICS_LOOP.md`, DECISIONS FR-1 on.

Before you change something, read its HANDOVER section and the papers named there (rows FR-* exist for every area; the HANDOVER section names them):

| Area | Folders | HANDOVER section | Papers | DECISIONS |
|---|---|---|---|---|
| Look Lab (phase 1, finished) | `Assets/FtfLook/`, `Assets/LookLab/` | Look Lab | LOOKLAB.md, LIGHTING.md 1-13 | D, G, L, LL |
| Audio package (phase B, finished) | `Assets/FtfAudio/` | Phase B (audio) | "Audio (phase B)" below | A1-A106 |
| The town | `Assets/Iwatsuki/`, `Tools/world/` | Phase W | WORLD.md, LIGHTING.md 14-18 | W, U1, U2, FR |
| Player, phone, menus, saving, café | `Assets/Game/`, `Tools/world/cafe/` | Phase C | `Design/PhaseC/PLAN.md` | C |
| Town sound | `Assets/Iwatsuki/Audio/Town/`, `Tools/town_audio/` | Phase T | `Design/TownAudio/PLAN.md` | T |
| Traffic, trains, place beats | `Assets/Iwatsuki/Scripts/Traffic/`, `Trains/`, `Tools/town_life/` | Phase TL | `Design/TownLife/PLAN.md` | TL |
| Train ride, stations | `Assets/Game/Runtime/Rail/`, `Assets/Iwatsuki/Station/` | Phase R | `Design/Train/BUILD_PROMPT.md` | R |
| Bike, scooter | `Assets/Game/Runtime/Ride/`, `Share/` | Phase BK, Phase SC | `PLAN.md` and `BUILD_PROMPT.md` in `Design/Bike/` and `Design/Scooter/` | BK, SC |
| Car, taxi, bus | `Assets/Game/Runtime/Car/`, `Transit/`, `Assets/Iwatsuki/Scripts/Transit/` | Phase CR, Phase TX | `Design/CarRides/BUILD_PROMPT.md` and `RIDE_BODY_CONTRACT.md`, `Design/Transit/BUILD_PROMPT.md` and `RUNTIME_CONTRACT.md` | CR, TX |

**Rebuild:** `Tools/rebuild_all.sh` (the one order; `--list`). **Test:** `Tools/test_all.sh`; before every commit `python3 Tools/check_secrets.py`.
Scenes are made by code and never edited by hand. One Unity process at a time.
No story on your own: ask the owner before you write or change messages, notes, names or events (rule of 2026-12-12).

Build what the human asks for in the session, and only that. The hard rules below stay in force; the phase-1 "out of scope" list no longer limits new work.
```

## B. If you want to keep the long version

Then only this paragraph is added, after the paragraph "The four travel branches ...":

```
**Phase FR (full review of the whole game, repairs, graphics loop) is in progress** on branch `claude/project-thread-1dr5wr`: read HANDOVER.md "Phase FR", `Design/FullReview/PLAN.md` and `GRAPHICS_LOOP.md` before touching anything in `Assets/Game/`, `Assets/Iwatsuki/` or `Tools/world/`; decisions are DECISIONS rows FR-1 on. The rebuild order is `Tools/rebuild_all.sh`, the tests are `Tools/test_all.sh`; other orders in older papers are history.
```

## C. Small additions in the other parts

1. **Mission of phase 1:** delete the sentence "None of these exists in the project yet." It is no longer true.
2. **Folder layout**, new lines:

```
  Iwatsuki/                        the town: Layout/ (one JSON for all positions), Art/, Materials/, Shaders/ (own shaders), Scripts/, Editor/, Scenes/ (generated)
  Game/                            the game: Runtime/, Editor/ (assembler, tests, build), Content/ (data), Resources/
Tools/
  setup_env.sh, rebuild_all.sh, test_all.sh       environments; the one rebuild order; all tests
  world/materials/looks/           how a material looks (shader, dirt, mirror), laid over the generated registry
  audio_levels.py / .json          one level table for all sounds of the game
```

3. **Audio rules**, new rule 9:

```
9. A new sound needs a row in `Tools/audio_levels.json` and its name in CREDITS.md. A work under CC BY also goes into `Assets/Game/Resources/Credits/credits.txt`, the page the player reads. `Tools/verify_all.sh` checks all three.
```

4. **Targets:** add "In the town the walk mean is the mean of both walk routes; a single route may be 2 to 3 away from the other (shop fronts)."
5. **Lighting table:** add under "Baked area lights": "Look Lab. Stations 1.0 to 1.1 and the train car 0.95, because the baker works in linear light (FR-220). The town and the café: LIGHTING.md 14 and 15."
6. **Tracking files:** LIGHTING.md is "current state: sections 13 to 18"; new line "`Design/FullReview/graphics/VISUAL_LOG.md`: what the graphics loop changed and why".
7. **Who does what:** mark the table as history, or delete it. The later phases were organised differently.
8. **Lines that are out of date:**
   - Audio checks: `verify_all.sh` is "secrets, look_check, checker unit tests (about 2 min)". Now: "every check that needs no Editor (about 4 min); exit code 0 = passed, 1 = a step failed, 2 = not a full run".
   - Audio rule 7: "the 39 own clips" and "the 18 ElevenLabs clips" are those of `Assets/FtfAudio/`. The town and the game have more own clips, listed in CREDITS.md.
   - Lighting table: "size 512, ~10 texels/unit" and the light mode "Realtime" of the sun hold for the Look Lab only. The town has pages of 1024 and a Baked sun and moon in the evening and at night (LIGHTING.md 14).

What stays as it is: the hard rules, the key numbers, the audio numbers, "What not to add", the acceptance checks, the environment part.
