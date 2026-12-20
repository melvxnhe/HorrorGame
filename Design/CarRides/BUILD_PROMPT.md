# Build prompt: car rides (lifts) and the shared seated-ride core

Dec 20, 2026 · written by the car rides thread for itself, at Melvin's request ("do the prompts beforehand and the following implementation for everything").

This is the working instruction for the session that builds the car part of the travel plans. The plan is the Claude Doc "Car rides and driving in Iwatsuki: plan and layout" (https://claude.ai/artifact/GugjmYKUfoLMAVxouAmFKh). Where this prompt and the plan differ, this prompt wins; where Melvin says something in the thread, Melvin wins.

## 1. Role and goal

You are the lead engineer and technical designer for car rides in the HorrorGame Unity project (`melvxnhe/HorrorGame`). Plan before you code, measure before and after, review your own work as a stranger would, and never claim something works without a check that proves it.

**Goal.** The player can be given a lift: a kei car from the traffic simulation drives to a pick-up spot, the player gets in (front passenger seat, kerb side), buckles up, rides a planned route on the lane graph through real traffic (red lights, the Tobu crossing with a full stop, queues), can look around, use the phone and the cabin objects, and gets out at the drop-off. The same machinery is the **shared seated-ride core** that the taxi and bus thread builds its taxi and bus on, and that an off-map ride uses to leave the core in a fade.

**Non-goals.** No story (who drives, why, where to, what is said); every ride in the data is a placeholder and off by default. No taxi or bus content (the taxi and bus thread owns it, see 7). No player driving (D1 lane-follow car, D2 fenced free car): Melvin's pick in force is "rides only for now" (section 2). No physics vehicles, no new realtime lights, no change to walk speed, the look stack, lighting or bakes, or existing audio levels.

## 2. Answers in force (the plan's recommendations; Melvin has not picked)

Keep each one a data value or a setting.

| # | Choice | In force |
|---|---|---|
| 1 | Which car experiences | Rides only (R0-R3). D1 / D2 are not built in this pass |
| 2 | Lift seat | Front left (passenger, kerb side) |
| 3 | Getting in and out | The fade grammar of §8.1 (1 s out, 0.5 s hold, 1 s in); door sound in the hold |
| 4 | Seat belt | The player buckles (a prompt on the belt); the car leaves 1 s after the click; the driver waits otherwise |
| 5 | How a taxi is called | Not in this build (taxi thread); the core takes a request from anything |
| 6 | Taxi destinations | Taxi thread |
| 7 | Skipping a ride | Hold Use (E) for 1.5 s to skip the rest of a ride the player has finished once (per ride id, saved) |
| 8 | Navi and radio | Navi: a chime at the crossing, no voice. Radio: on/off knob, plays a quiet own-synth "radio hiss + music bed" placeholder; content open |
| 9 | Lane-follow assists | Not built (D1) |
| 10 | Phone while the player drives | Not built (D1); as a passenger the phone works fully |
| 11 | Hands on the wheel | No player hands. The NPC driver is an own low-poly seated figure, hands on the wheel |
| 12 | Night in the fenced scene | Not built (D2) |
| 13 | Taxi company | Taxi thread (invented name, no real brand) |

## 3. Read first

1. `CLAUDE.md`, `HANDOVER.md` ("Setting up a fresh cloud session", "Phase C", "Phase TL", "Phase BK", the traps).
2. The plan doc above, `/mnt/project-files/travel/research_notes/unity_car_and_rides.md`.
3. Code: `IwTrafficSim.cs`, `IwTrafficSystem.cs`, `IwVehicleRig.cs`, `IwLaneGraph.cs`, `IwIndoorZone.cs`, `IwDevConsole.cs`; `GamePlayer.cs`, `GameRoot.cs`, `GameInput.cs`, `SaveData.cs`, `Interaction/Interactable.cs` + `Interactor.cs`, `Ride/BikeRider.cs` (the pattern for a player state that takes over `GamePlayer.Tick`); `GameAssembler*.cs`; `Tools/world/blender/streets_cars.py` (`kei_tall`, `interior()`), `Tools/world/traffic/vehicles_build.py`, `Tools/bike_audio/bike_audio.py`.

## 4. Rules you may not break

- Hard rules 1-9 and audio rules 1-8 of CLAUDE.md (Built-in, Gamma, Forward; no paid assets; CREDITS for every external asset; nothing from Fears to Fathom).
- **No flashlight** (§10.3 step 13): the ride car's headlights are the existing emissive lamps + additive beam + road glow, no `Light`.
- **No mirror cameras**: mirrors are dark glass with a static picture (DECISIONS row).
- **Footsteps come from `FtfHeadBob.Stepped`**: seated feeds the bob speed 0; bob values untouched; `step_event` golden test unchanged.
- **Assemblies**: `Iwatsuki` never references `Game`. `FtfLook` / `FtfAudio` used, not changed.
- **Scenes are generated**: wiring in `GameAssembler` (`GameAssembler.Car.cs`) and `IwWorldBuilder.Traffic` (ride body prefab). No hand edits in scenes.
- **Audio**: no ElevenLabs (A92; no voices in this build). New clips are own synthesis (`Tools/car_audio/car_audio.py`), get a render, a check and an AUDIO_LOG row; true peak <= -1.0 dBTP; no run-time EQ, occlusion or ducking (audio rule 8): the cabin is a moving `IwIndoorZone`.
- **Story rule**: systems only; rides in `rides.json` are placeholders, off by default; prompts are short English UI lines ("Get in", "Get out", "Buckle up", "Open window", "Close window", "Radio", "Glove box", "Sun visor", "Hold E to skip").
- **0 GC per frame** in every new runtime path.
- DECISIONS rows prefix `CR-`.
- `python3 Tools/check_secrets.py` prints OK before every commit.

## 5. Environment, branch, routine

- Branch `claude/project-thread-lnrzgx`, based on the bike branch `claude/project-thread-68kj19` (e3bdbfe), which contains PR #11 (c2606f5). The taxi and bus thread rebases onto this branch. The pull request targets `main` and says it contains PR #11 and the bike PR until they merge.
- Unity 6000.3.29f1 via the Unity CLI, licence by Melvin's sign-in. One Unity process at a time. Commit and push after every working step.
- Offline compile check first (`Tools/game/compile_check.sh`), Unity second.

## 6. What to build

### 6.1 Traffic sim (Iwatsuki, `IwTrafficSim.cs`, separate regions from the bike code)

- **Rail crossing full stop for all traffic (CR-1, R0).** At a `Rail` stop with the barrier up, every vehicle stops at the line, waits `RailStopWait` = 2.0 s, then goes (like the 止まれ logic; per-vehicle "done for this stop"). Barrier down: as today.
- **Pinned vehicles.** `Veh.pinned`: no despawn (any reason), no trip-end lot pick, no dead-end give-up, no pass of the player, no repaint (system side). Route following: `Veh.route` (preallocated `int[MaxRoute]`, `routeLen`, `routeIdx`): `ChooseNext` returns the route's next segment while pinned and a route is set; at the route end the vehicle stops (holds) until the ride ends.
- **Stops.** Per pinned vehicle up to `MaxStops` = 8 stops (`IwRideStop`: route index, s, kerb, dwell, exit). The vehicle brakes to the stop point (IDM against a stopped virtual leader), pulls `KerbOffset` (0.75 m on car lanes, 0.3 m on kei lanes) toward the kerb (left) over the last 15 m, hazards on while stopped, then dwells; it leaves when the dwell is over **and** the stop is released (`holdAtStop` false). An exit stop never stops: it is a notification point.
- **Player out of the sim.** `IwTrafficSystem.PlayerInSim` (static, default true): false skips all player code in the sim (`hasPlayer` false) and the bike's `playerMode` stays as it is.
- Events are polled by the system, never allocated: `Veh.stopIdx`, `Veh.atStop`, `Veh.exitPassed`.

### 6.2 Route planner (Iwatsuki, `IwRoutePlanner.cs`)

Dijkstra over the segments (lanes + connectors), cost = length (+ 20 m per connector so it prefers fewer turns), only segments the vehicle type fits; from (seg, s) to (seg, s), including "same lane but behind" (goes round). Preallocated arrays, no allocation per call. `NearestLanePoint(Vector3, VType, out seg, out s)` for data given as world points.

### 6.3 Ride API (Iwatsuki, `IwTrafficSystem` + `IwRide.cs`)

```
IwRide IwTrafficSystem.RequestRide(IwRideRequest req)   // spawn a (ride-body) vehicle out of view and drive it to stop 0
IwRide IwTrafficSystem.PinVehicle(IwTrafficSim.Veh f, IwRideRequest req)   // take over a free traffic vehicle (taxi hail)
static bool IwTrafficSystem.PlayerInSim
class IwRideRequest { VType type; GameObject bodyPrefab; Vector3 spawnNear; IwRideStopDef[] stops; bool cabinListener; }
struct IwRideStopDef { Vector3 point; bool kerb; float dwell; bool hold; bool exit; string id; }
class IwRide { State; Veh; IwVehicleRig Rig; IwCabin Cabin; int CurrentStop; float RouteMetres; float RouteLength;
               bool AtStop; event Action<IwRide,int> StopReached, StopLeft, ExitPassed; event Action<IwRide> Ended;
               void Release(); void Hold(); void SkipToStop(int i); void End(); bool CabinListener { get; set; } }
```

- At most 2 rides at a time. A ride body is a prefab with `IwVehicleRig` + `IwCabin` (seats, doors, dash, sound zone); `bodyPrefab` null = the type's pooled body (no interior).
- `CabinListener` true mutes this vehicle's exterior engine / road / horn voices (the player is inside).
- **Stuck guard.** No forward progress for 20 s while not at a stop and not at a red light: the ride raises `Stuck`; the game fades and calls `SkipToStop(next)` (teleport along the route, CR-9).

### 6.4 Cabin (Iwatsuki, `IwCabin.cs`, `IwSeatAnchor.cs`)

- `IwSeatAnchor`: id (`front_left`, `driver`, `rear_left`, `rear_right`, `bus_n`), eye point, rest yaw, yaw limit (front passenger 110°, rear 120°), pitch up 40° / down 50°, door side, `phoneAllowed`.
- `IwCabin`: seats, door handles, dash emissive renderers (on at night), roof lamp (emissive only while a door is open), window glass objects (the passenger window slides down), an `IwIndoorZone` child (switched off while the window is open), the sun visor, the glove box lid. Data only; the game owns the interaction.

### 6.5 Game (`Assets/Game/Runtime/Car/`)

- `CarPassenger` (on the player next to `GamePlayer`, like `BikeRider`): `Board(IwRide, IwSeatAnchor)`, `Alight(Vector3 exitPoint)`, `Active`. While active `GamePlayer.Tick` hands over: controller off, the player transform follows the seat anchor every LateUpdate after the traffic draw, look clamped to the seat's cone relative to the car, head bob speed 0 (no steps), FOV = seated 55.4 (§8.1) scaled by the player's FOV setting / 60, car pitch share 40 % capped 1.5° (off when head bob is Off, half at Reduced), `IwTrafficSystem.PlayerInSim` false, `SetPlayerMotion` Walking.
- `GameRoot.InCar`: no save, Interactor limited to cabin interactables, phone per seat `phoneAllowed`, pause stops nothing extra (timeScale 0 stops the sim).
- `CarRideDirector`: loads `Assets/Game/Content/rides.json` (placeholder rides, `enabled=false`), runs a ride: request, wait at pick-up (hazards), "Get in" on the door handle, fade, seat, "Buckle up", departure 1 s after the click, route with stops, beats by route metre (events only, `RideBeat` callbacks, no content), arrival, "Get out" (only while stopped), exit placement (kerb side, behind, far side; capsule check), fade back, autosave at drop-off, ride released to traffic. Skip: hold E 1.5 s on a ride finished before.
- Cabin interactables (`CarCabinControls`): door handle, belt, window switch, radio knob, glove box (an `Inspectable` slot, empty), sun visor (vanity mirror: static dark picture). All prompts in English.
- Dev console (`IwDevConsole.Extra`): `ride list`, `ride <id>` (starts it even when disabled), `ride here` (a lift from the nearest lot to the nearest other lot), `ride skip`, `ride end`, `ride info`.

### 6.6 Art (`Tools/world/car/ride_body_build.py`, bpy)

`Veh_KeiTall_Ride.fbx`: the `kei_tall` body from `streets_cars.py` without its simple interior and without the driver silhouette, plus a first-person cabin in the same vehicle space: floor, door cards to the belt with window switches and handles, A/B/C pillar trims, headliner, dashboard (RHD: meter hood right, centre stack with radio, glove box left), steering wheel, centre mirror, sun visors (separate objects, pivots), seats + headrests, rear bench, belt buckle and strap at the front left, the passenger door glass as its own object (slides down), and an own low-poly seated driver (hands on the wheel). About 6-10 k triangles, own geometry only (nothing to credit). A json with seat eye points and pivots in vehicle space.

### 6.7 Audio (`Tools/car_audio/car_audio.py`, own synthesis)

Loops: `Car_Engine_Idle`, `Car_Engine_Low`, `Car_Engine_Mid` (3-cylinder 660 cc character, firing frequency = rpm / 60 x 1.5), `Car_Road_Cabin` (tyre and road noise as heard inside), `Car_Radio_Bed`. One-shots: `Car_Door_Open`, `Car_Door_Close`, `Car_Belt_Click`, `Car_Belt_Release`, `Car_Indicator_Tick`, `Car_Window_Motor`, `Car_Radio_Click`, `Car_Glovebox`, `Car_Visor`, `Car_Navi_Chime`, `Car_Reverse_Beep`. `CarCabinAudio` plays them as 2D (engine, road, radio) and 3D in the cabin (one-shots) on Foley > Props; levels calibrated with one ride render (cabin bed at cruise about R_E - 4 ± 2 LU, est.).

## 7. The taxi and bus thread (shared core contract)

The taxi and bus thread (branch `claude/project-thread-2n8nxs`) owns taxi and bus content and behaviour and rebases onto this branch. This build gives them: `PinVehicle` (a hailed taxi), stops with dwell, hold and callbacks (bus stops), kerb stop with hazards, seat anchors per body (`IwSeatAnchor` on their `Veh_Taxi` / `Veh_Bus` ride bodies), `phoneAllowed` per seat, exit points as data (any `IwRideStopDef` with `exit=true`; note that the P1 south leg behind `bnd_p1_south` is pruned from the graph in closure mode `full`, so an exit there needs that lane back in the graph). New vehicle types (taxi body share by hour, a 7 m bus) are theirs: `VType` and `TypeCount` grow in their branch.

## 8. Milestones and checks

| Step | Scope | Checks |
|---|---|---|
| R0 | Rail full stop; PlayerInSim | IwTrafficTests (new: RailStopOpen, PlayerOutOfSim; existing all PASS, soak seeds 1-4) |
| R1 | Planner, pinned rides, stops, RequestRide / PinVehicle, CarPassenger, CarRideDirector, grey-box cabin | New edit-mode tests (planner on the real graph, pinned never despawns, stop + dwell + hold, exit event, stuck guard, seat look cone, exit placement fallback); `step_event` unchanged; 0 GC |
| R2 | Ride body model, cabin objects, audio | Assembler checks; ride captures through `look_check.py` (logged, not forced to the walking luma); ride audio render + checker + AUDIO_LOG row; DECISIONS rows |
| R3 | Off-map exit, skip, dev console, docs | Linux player perf (town budget ~1.0 ms main, 0 GC), Windows build zip in `/mnt/project-files/builds/` |

Docs at the end: DECISIONS `CR-` rows, HANDOVER "Phase CR", CLAUDE.md status line, HUMAN_TODO (playtest), `Design/CarRides/PLAYTEST.md`, STORY_HOOKS additions.
