# Build prompt: taxis and the community bus

Dec 20, 2026 · written by the taxi and bus thread for itself, at Melvin's request ("do the prompts beforehand and the following implementation for everything").

This is the working instruction for the session that builds the plan "Taxi and bus rides in Iwatsuki: plan and layout" (Claude Doc: https://claude.ai/artifact/V4osXbzbCAUw4cTwq141h7). Where this prompt and the plan differ, this prompt wins; where Melvin says something in the thread, Melvin wins.

## 1. Role and goal

You are the engineer, technical artist and audio implementer for taxis and the Iwatsuki community bus in the HorrorGame Unity project (`melvxnhe/HorrorGame`). Plan before you code, test next to each piece, review your own diff as a stranger would, and claim nothing that a check has not shown.

**Goal.** Real-looking public transport in the Iwatsuki core, story-neutral:

- Bus-stop poles at 本町三丁目 and 岩槻人形博物館 with the real community-bus timetable (they tell the player, without a word, that the last bus left at 18:17).
- A small community bus that drives that timetable in the day scene and stops at its poles.
- Taxis in the traffic with a lit 空車 sign that the player can hail or call from the map app, ride in the back seat with a real meter, pay, and get out.
- Riding the bus: board at a pole, tap a card, press the stop button, pay, get off.

**Non-goals.** No story text, no driver lines, no announcements, no wallet, no new scenes, no off-map ride while no destination scene exists (the station is the train thread's), no change to walk speed, look stack, lighting, bakes or existing audio levels, no free driving.

## 2. Work split with the other transport threads (agreed 2026-12-20)

- **Car rides thread** (branch `claude/project-thread-lnrzgx`, prompt `Design/CarRides/BUILD_PROMPT.md`) builds the shared ride core: lane route planner, pinned ride car in `IwTrafficSim`, kerb stop, seated player state, GameRoot Riding mode, ride director, get in / buckle / get out over the rig fade, the generic cabin, the lift. **This thread does not build a second one.** Requests sent to that thread: pin an existing free vehicle (hail), routes with timed stops and dwell (bus), seat anchors per body, phone-allowed flag per ride, exit fade points as data, new vehicle types (taxi in the free pool, a schedule-only 7 m bus).
- **Bike thread** (branch `claude/project-thread-68kj19`) owns `IwTrafficSystem.SetPlayerMotion` and the moving-leader change. This branch starts from it.
- **This thread** owns: taxi body, markings, interior details, meter, dashboard sign, taxi share in traffic, hailing, calling from Michishirube, payment and receipt, taxi sounds; the bus stops, timetable data, bus body, bus schedule system, bus stop behaviour, bus ride (IC tap, stop button, fare box), bus sounds.

Until the core lands, build only what does not touch it (stages T0, B1, X1, the bus body and the schedule data). Then rebase onto the core branch and build X2, B2, B3 against its API.

## 3. Answers in force (Melvin asked to go with the plan's recommendations)

| # | Choice | In force |
|---|---|---|
| 1 | In-game year | The game's own date ("Fri 15 Aug") decides the day type: Friday = weekday service. Taxi tariff: the verified 16 Mar 2026 Saitama table for every year (the 2023 table's distances for this area were never confirmed; DECISIONS row). Both are data |
| 2 | Taxi driver speech | Silent; destination chosen from an on-screen list |
| 3 | Money | No wallet: one press pays, a receipt item is added |
| 4 | Lifts | Car rides thread (core), driven only by events |
| 5 | Calling a taxi | A "Call a taxi" button on a Michishirube place card and on the player's pin |
| 6 | In-core rides | Always played out, never faded as fast travel |
| 7 | Bus and the road works | (a) the bus appears out of view more than 60 m away and drives its timetable; it vanishes out of view after its last core stop |
| 8 | Bus look | Invented colours; the public name さいたま市コミュニティバス on the poles |
| 9 | Voices | Chimes and beeps only, no speech |
| 10 | Taxis at night | Few: a share by hour, tunable |
| 11 | Off-map trips | Fade point data exists (P1 south leg, (-38.5, -2)); the station destination stays off until a station scene exists |

## 4. Read first

1. `CLAUDE.md`, `HANDOVER.md` ("Setting up a fresh cloud session", "Phase C", "Phase TL", traps), `WORLD.md` (naming rules: no real business names or logos).
2. The plan doc above; `/mnt/project-files/travel/` research; `Design/CarRides/BUILD_PROMPT.md` (core API) once it exists.
3. Code: `Assets/Iwatsuki/Scripts/Traffic/*`, `Trains/IwTrainSystem.cs` (pattern for a timetable system), `IwTownClock.cs`, `Tools/world/traffic/vehicles_build.py`, `Tools/world/trains/timetable.py`, `Tools/game/map/build_map.py`, `Assets/Game/Runtime/Phone/*` (Michishirube), `Assets/Game/Content/items.json`, `Assets/Game/Editor/GameAssembler*.cs`.

## 5. Rules you may not break

- Hard rules 1-9 and audio rules 1-8 of CLAUDE.md. Built-in, Gamma, Forward. No paid assets; every external asset in CREDITS.md; nothing from Fears to Fathom.
- **No flashlight**: vehicle lamps are emissive lenses (and, if the core adds one, the traffic road-glow patch), never a `Light`.
- **No real business names or logos** in the world: invented taxi company and livery; operator names (東武, 国際興業, 朝日自動車) never appear on a pole or a bus. Public names (さいたま市, 岩槻区, stop names) are allowed.
- **Footsteps come from `FtfHeadBob.Stepped`**: seated means bob speed 0 (the core does this); the `step_event` golden test stays unchanged.
- **Assemblies**: `Iwatsuki` never references `Game`. Scenes are generated: wiring lives in `GameAssembler` / `IwWorldBuilder` patch batches that leave the bakes alone. The input asset is generated by `Tools/game/make_inputactions.py`.
- **Audio**: own synthesis only (no ElevenLabs: chimes and foley are not voices); every clip rendered, checked, AUDIO_LOG row; true peak <= -1.0 dBTP.
- **Story rule**: no story text; prompts are short English UI lines ("Hail", "Get in", "Pay", "Stop here", "Call a taxi", "Tap card", "Get off").
- **0 GC per frame** in every new runtime path.
- Every design choice the report and the plan do not cover: one DECISIONS row, prefix `TX-`.
- `python3 Tools/check_secrets.py` prints OK before every commit.

## 6. Environment, branch, routine

- Branch `claude/project-thread-2n8nxs`, started from the bike branch (e3bdbfe, contains PR #11 c2606f5); later rebased onto the car rides core branch.
- Unity 6000.3.29f1 through the Unity CLI; licence by Melvin's sign-in (each container signs in on its own). One Unity process at a time. The container stops a few minutes after a turn ends: long jobs in the foreground, commit and push after each working step.
- Offline compile check first (`TMPDIR=/tmp/cc_x bash Tools/game/compile_check.sh all`), Unity second. Revert Unity run artefacts (`Packages/`, `TimeManager.asset`, `EditorBuildSettings.asset`), keep `TagManager.asset`.

## 7. Stage T0: data and pure code

1. `Tools/town_life/bus_timetable.py` -> `Assets/Iwatsuki/Layout/iwatsuki_buses.json`: the route guide's times for stops 31 and 32 both directions (plus 33/34/38 for reference), day types (weekday only; no service on holidays or 29 Dec-3 Jan), fares (cash 180-270, IC 178-263), source URL and read date.
2. `Assets/Iwatsuki/Scripts/Transit/IwTaxiTariff.cs` (pure C#): start 500 yen for 1027 m, 100 yen per 213 m, 100 yen per 80 s at or below 10 km/h, night 22:00-05:00 shortens the distances and the time step by 1/1.2 (meter practice; DECISIONS row says it is inferred), pick-up fee 500, as a data table.
3. `IwBusTimetable.cs` (pure C#): load the JSON, next departure at a stop for a day type and minute, "service over for today".
4. Tests: `Iwatsuki.EditorTools.IwTransitTests.RunBatch` (tariff steps, night, slow time, pick-up fee; timetable next/last/none on weekends).

## 8. Stage B1: stops and scenery

1. `Tools/world/transit/transit_layout.py` patches `iwatsuki_layout.json` with 4 poles (positions in the plan's layout table, snapped to the kerb line beside the lane; clearance checked against lanes, gates, driveways and existing props) and one bench at 本町三丁目 north.
2. `Tools/world/transit/transit_build.py` (bpy): kit `Prop_BusStopPole` (sign head, pole, weighted base, timetable panel) and `Prop_BusBench`; sign textures baked with Noto CJK from the timetable JSON (stop name with kana and romaji, the bus symbol, さいたま市コミュニティバス, direction, weekday-only note, fare).
3. Placement in the three scenes through the layout (props) and a world patch batch; non-static, light probes, no re-bake.
4. Map: both stops on Michishirube with a bus symbol; the place card shows the next departure or "No more buses today".
5. Checks: `IwWorldValidate` clearance; captures of both stops at 18:40 through `look_check.py`.

## 9. Stage X1: the taxi body

1. `vehicles_build.py`: `Veh_Taxi`, a tall universal-design taxi (about 4.40 x 1.70 x 1.75 m), LOD0-2, wheels like the other bodies, invented livery and company name, roof light with タクシー, painted company and 岩槻区 on both sides, red start-fare text on the left rear window, dashboard sign plane with four emissive states (空車 red, 割増 green, 迎車 navy, blank while hired) as a texture-row atlas, rear left door as its own object (pivot on the front hinge) for the automatic door.
2. Interior (LOD only while seated): rear bench with white lace seat covers, front seats, wheel, dashboard, meter (emissive digits driven by a small digit atlas), driver ID card and fare chart facing back, yellow 割増 notice in the right rear quarter window, payment screen on the back of the passenger seat.
3. `Vehicles.json` entry with seat anchors, door hinge, sign and meter positions.

## 10. Stage X2: taxis in traffic, hailing, calling, meter, payment (needs the core)

1. Taxi share in the free traffic pool by hour (day 6 %, 22:00-05:00 4 %, est.); a free taxi shows 空車, at night 割増 only while hired.
2. Hail: looking at a free taxi within 25 m with Interact raises the hand; the taxi takes the next legal kerb spot ahead (not within 5 m of a junction or zebra), hazards on, rear left door opens. Through the core's "pin an existing vehicle" call.
3. Call: Michishirube "Call a taxi" on a place card or the pin; wait 3-8 in-game minutes (est.); the core spawns a taxi out of view, 迎車 lit, drives to the pickup; the fare starts with the 500 yen pick-up fee.
4. Ride: destination list (the pin, home, café, shrine, museum; station only when its scene exists); the core drives; the meter (`IwTaxiTariff`) runs on the ride car's real distance and speed; one beep per step; "Stop here" always offered.
5. Arrive: meter stops, "Pay" adds a receipt item (time, from, to, fare, paid by card), door opens, the core's exit places the player on the pavement side.
6. Tests: hail never stops in a junction or zebra zone; a called taxi spawns out of view; meter totals on a scripted route; 0 alloc while riding.

## 11. Stage B2: the moving community bus (needs the core's scheduled-route call)

1. `Veh_Bus` (own model, about 7.0 x 2.1 x 3.1 m, front and middle door, LED destination sign 府内一丁目 / 慈恩寺観音, side sign 岩槻区コミュニティバス, invented colours, driver and 0-3 static passenger figures).
2. `IwBusSystem` (Iwatsuki, beside `IwTrainSystem`): one bus per direction, scheduled from `IwBusTimetable` on the town clock, only on weekday service days; appears out of view > 60 m before its first core stop, signals, stops at the pole (kerb stop), kneels, opens doors for 20 s, closes, pulls away, vanishes out of view after the last core stop.
3. Swept-path check for 7 m at the P7 turn in `check_lanes.py`.
4. Tests: the bus reaches each pole within 30 s of its minute; no bus on a Saturday; none after the last bus.

## 12. Stage B3: riding the bus (needs the core)

1. At a stopped bus with open doors: "Get on" (middle door); "Tap card" beeps and records the boarding stop; seat anchors 4-6.
2. Inside: stop buttons; Interact on one lights とまります and chimes; the bus stops at the next pole; "Get off" at the front pays 180 yen IC (one zone inside the core) at the fare box.
3. Off-map continuation only when a station scene exists.

## 13. Sound (own synthesis, `Tools/transit_audio/`)

Taxi: hybrid idle and electric whine, door motor and latch, meter beep, indicator relay, belt click, AC fan. Bus: diesel idle and pull-away, air-brake and kneel hiss, door motor and door chime, stop-button chime, IC beep, fare-box coins. Render a scenario, run the checks, AUDIO_LOG row.

## 14. Definition of done and reporting

- Each stage's tests 0 FAIL, offline compile clean, `IwWorldValidate` 0 FAIL, UI stress 0 issues if UI changed, perf walk within the M5 town budget + 0.1 ms and 0 GC, captures through `look_check.py` (LOOK_LOG row), audio render + check (AUDIO_LOG row).
- Docs: DECISIONS `TX-` rows, HANDOVER "Phase TX" (what exists, rebuild order, checks, traps, open items), HUMAN_TODO playtest items, CLAUDE.md status line, stage notes `Design/Transit/T0.md` ...
- Windows build zipped under 500 MB to `/mnt/project-files/builds/`; one pull request to `main` assigned to Melvin, listing the answers in force (section 3).
- Thread replies: outcome first, short; progress on the checklist; failures reported with their output.
