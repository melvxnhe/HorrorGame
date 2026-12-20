# How the taxi and bus work gets done: the agent team

Dec 20, 2026 · written by the taxi and bus thread at Melvin's request ("plan how theyre gonna get their work done ... what team of opus 5.5 agents theyre gonna use and set up").

All agents run on Claude Opus 5.5. The lead is this thread's session; the others are sub-agents it starts with a written brief and checks when they report back.

| Agent | Owns (files) | Does | Does not |
|---|---|---|---|
| **Lead** (this thread) | `Assets/Iwatsuki/Scripts/Transit/`, `Assets/Iwatsuki/Editor/IwWorldBuilder.Transit.cs`, `IwTransitTests.cs`, Game-side taxi / bus code, docs | plan, briefs, every Unity run (one Unity process at a time), integration with the car thread's ride core, tests, captures, commits, pull request, replies to Melvin | hand art or sound work to itself while an agent owns it |
| **Taxi artist** | `Tools/world/transit/taxi_build.py`, `taxi_textures.py`, `Assets/Iwatsuki/Art/Traffic/Veh_Taxi.fbx`, `Taxi.json` | the taxi body (tall universal-design taxi, about 4.40 x 1.70 x 1.75 m, LOD0-2, wheels), invented livery ゆうづつ交通, roof sign, door decals, start-fare sticker, dashboard sign plane, sliding rear-left door as its own object, cabin for the rear seat (seats, lace covers, dashboard, meter display, seat-back card), driver figure, seat and sign positions | run Unity, commit, touch other owners' files except the one-line hook in `vehicles_build.py` |
| **Bus artist** | `Tools/world/transit/bus_build.py`, `bus_textures.py`, `Assets/Iwatsuki/Art/Traffic/Veh_Bus.fbx`, `Bus.json` | the community bus (about 7.0 x 2.1 x 3.1 m small low-floor bus, front and middle door as objects, LED destination signs 府内一丁目 / 慈恩寺観音, side sign 岩槻区コミュニティバス, invented colours, interior with seats, stop buttons, fare box and IC reader, driver and 0-3 passenger figures), seat and door positions | same as above |
| **Sound designer** | `Tools/transit_audio/`, `Assets/Iwatsuki/Audio/Transit/` | own-synthesis clips: taxi (hybrid idle and electric whine, door motor and latch, meter beep, indicator relay, belt click, AC fan), bus (diesel idle and pull-away, air-brake and kneel hiss, door motor, door chime, stop-button chime, IC beep, fare-box coins); asset hygiene check (`Tools/audio_check.py assets`) | ElevenLabs (audio rule 5: none needed), Unity renders (the lead renders) |
| **Reviewer** (two rounds, near the end) | `Design/Transit/reviews/R1.md`, `R2.md` | reads the whole diff as a stranger against CLAUDE.md, the build prompt and the plan; files MUST / SHOULD / NIT findings with file:line | fix anything (the lead answers every finding in writing) |

## Order

1. Lead: bus stops, timetable, tariff, map pins (done in commit 3414920), first Unity import, B1 patch and tests.
2. Taxi artist, bus artist and sound designer run in parallel (they share no files). The lead waits for the car thread's ride core meanwhile, then rebases onto it.
3. Lead: Unity prefabs for taxi and bus, taxis in traffic, hailing, calling, meter, payment, the bus system and the bus ride, all on the ride core.
4. Reviewer round 1, lead fixes, reviewer round 2, lead fixes.
5. Lead: captures, audio render, perf walk, Windows build, docs, pull request.

## Rules every brief repeats

- CLAUDE.md hard rules and audio rules; no real business names or logos; no story text; own work only (nothing to credit) unless a CC0 source is logged in CREDITS.md.
- Blender work runs with `/home/user/bpyvenv/bin/python` (bpy 5.3); Blender axes as everywhere in the world (front = -Y, the car's right = -X, z up).
- Agents never run Unity, never commit or push, never edit files outside their row; the lead reviews and commits.
- `/mnt/project-files` is a network mount: trailing slash on its path, never search the whole folder, re-read a shared file about ten seconds after writing it.
