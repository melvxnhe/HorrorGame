# Taxi and bus runtime contract (lead, Dec 20, 2026)

The interface between the Iwatsuki side (traffic types, prefabs, the bus schedule) and the game side (hail, call, ride, pay, bus ride).
Build prompt: `Design/Transit/BUILD_PROMPT.md` 10-12. Ride core: `Assets/Iwatsuki/Scripts/Traffic/Rides/IwRide.cs`, `IwTrafficSystem.RequestRide / PinVehicle`
(car rides thread, `Design/CarRides/BUILD_PROMPT.md` 6, `RIDE_BODY_CONTRACT.md`). Stubs with these exact signatures are in the tree;
the owners fill them. Change a signature only together with this file and the other side.

## Iwatsuki side (owner: Iwatsuki engineer)

### Types (IwTrafficSim)
- `VType.Taxi = 8`, `VType.Bus = 9`, `TypeCount = 10`. Specs: Taxi length 4.40, halfWidth 0.85, wheelbase 2.75, car accel / decel; Bus length 7.0,
  halfWidth 1.04, wheelbase 4.1, accel 0.9, decel 2.5, v0Max 13.9 m/s, not kei (wide lanes only, `Fits`).
- Free traffic: `PickType` turns a car spawn into a Taxi with `IwTrafficSystem.TaxiShare(minuteOfDay)` (0.06 by day, 0.04 from 22:00 to 05:00, tunable fields
  `taxiShareDay`, `taxiShareNight`); a Bus is never picked by the free spawner (pool 2, used by `IwBusSystem` through `RequestRide` with `bodyPrefab = null`).
- Taxi pool 4. Bodies are pooled prefabs WITH their cabin (`IwCabin` + `IwSeatAnchor` children + `IwTaxiRig`): a hailed taxi keeps its body (`PinVehicle`).
- Existing per-type code that assumed 0-5 cars / 6 bicycle / 7 scooter must treat 8 and 9 as cars (paint: none for both; their paint is fixed).

### Prefabs (IwWorldBuilder.Traffic, `Assets/Iwatsuki/Generated/Traffic/Veh_Taxi.prefab`, `Veh_Bus.prefab`)
Built like the other cars (wheel pivots, lamps, indicators, night beam, LODGroup, collider, Vehicle layer, `IwVehicleRig`), plus LOD0-only interior
(`Cabin_LOD0`, `Driver_LOD0`, passengers), `IwCabin` (seats from `Vehicles.json` `Veh_Taxi.seats` / `Bus.json` `seats`, phoneAllowed true, exitLocal on the
kerb side: taxi rear_left (-1.35, 0, -1.1); bus seats exit through the front door: exitPoint of Bus.json), an `IwIndoorZone` child (`CabinZone`), and:
- Taxi: `IwTaxiRig` (dash sign rows, meter digits, rear-left sliding door, roof sign), trigger box `Hotspot_TaxiDoor` (layer Default) outside the rear-left door,
  trigger box `Hotspot_TaxiPay` on the seat-back pay screen.
- Bus: `IwBusRig` (front / middle doors, destination signs, next-stop display, stop buttons, passengers, kneel), trigger box `Hotspot_BusBoard` at the middle
  door (outside), `Hotspot_BusExit` beside the fare box (inside), `Hotspot_BusButton_<n>` on each stop button, `Hotspot_BusIC` on the IC reader.

### Components (Assets/Iwatsuki/Scripts/Transit/)
- `IwTaxiRig` (on the taxi root): `SetSign(IwTaxiSign)`, `SetFare(int yen)` (meter digits, -1 = blank), `SetDoor(float open01)`, `Door01`, `RearSeat`,
  `DoorHotspot`, `PayHotspot`. No allocation.
- `IwBusRig` (on the bus root): `SetDoors(float front01, float mid01)`, `SetDestination(int row)`, `SetNextStop(int row)`, `SetStopLamps(bool)`,
  `SetPassengers(int n)`, `SetKneel(float t01)`, `Seats`, hotspots. Rows from `Transit_BusDest/bus_atlas.json` (0 府内一丁目, 1 慈恩寺観音, 2 回送, 3-6 つぎは ..., 7 とまります).
- `IwBusSystem` (under `IwatsukiRuntime/Transit`, built by `IwWorldBuilder.Transit`): runs the timetable on the town clock (`IwTownClock`) on service days
  (`IwCalendar.BusRuns`). Per run: requests a ride of type Bus out of view about RideApproach route metres before the first core pole, stops at each
  core pole of that direction (kerb, hold), arrives at the pole by its timetable minute (holds until the minute if early, dwell >= 20 s), kneels, opens the
  doors, closes them and leaves when the dwell and the minute are over and `HoldDoors` is false; after the last core pole it drives on and is removed once it
  is out of view and more than 60 m away. Sounds: idle / drive loops on the bus, air brake, kneel, doors, door chime (clips in `Assets/Iwatsuki/Audio/Transit/`).
  API for the game:
  - `static IwBusSystem Current`
  - `IwBusSystem.Bus` (class, pooled, no allocation per frame): `Ride`, `Rig` (IwBusRig), `Dir`, `RunIndex`, `NextPole` (IwBusStop or null), `AtPole`
    (IwBusStop it stands at with the doors open, or null), `DoorsOpen`, `StopRequested`, `LastCorePole`.
  - `Bus BusAt(IwBusStop pole)` (standing there with doors open), `Bus ActiveBus(int i)`, `int ActiveCount`
  - `void HoldDoors(Bus b, bool hold)` (the player is boarding / getting off: keep the doors open), `void RequestStop(Bus b)` (the stop button: lamps on,
    chime, the bus stops at its next pole even if nobody waits; in this build it stops at every core pole anyway), `void PlayChime(Bus b)`
  - events `Arrived(Bus, IwBusStop)`, `Departing(Bus, IwBusStop)`, `LeftCore(Bus)`
  - `bool ForceRunForTests(int dir, float minuteOfDay)` and `void StepForTests(float dt)` for the tests.

## Game side (owner: game engineer), Assets/Game/Runtime/Transit/

- `TaxiDirector` (GameRuntime/Transit, wired by `GameAssembler.Transit`):
  - Hail: looking at a free taxi (rig type Taxi, sign 空車, not pinned) within 25 m, Interact ("Hail") -> `PinVehicle` with one kerb stop about 25-60 m ahead
    of the taxi on its route near the player (never within 5 m of a junction or zebra; the planner's kerb snap), hold; the rig shows 賃走 only once hired.
  - Call: `TaxiDirector.Call(placeId or null)` from Michishirube ("Call a taxi" button on the place card); after 3-8 game minutes `RequestRide(type Taxi)` to a
    kerb point near the player, sign 迎車, meter starts with the 500 yen pick-up fee when the player gets in.
  - At the pick-up: hazards (core), door opens (`IwTaxiRig.SetDoor` over 2 s with Taxi_Door_Motor), "Get in" on `Hotspot_TaxiDoor` -> fade (§8.1 grammar)
    -> `CarPassenger.Board(ride, rig.RearSeat)` -> destination list (Home, Café, Shrine, Museum, Konbini, the map pin; Station only when its scene
    exists) -> re-pin through `ride.End()` + `PinVehicle(f, req)` to the destination (kerb, hold) -> meter (`IwTaxiMeter`) runs on the ride's metres and speed,
    `SetFare` each step + Taxi_Meter_Beep; "Stop here" while riding re-pins to the next kerb spot.
  - Arrival: "Pay" on `Hotspot_TaxiPay` (or the prompt) adds the receipt item `taxi_receipt` (items.json) and stores the fare / time / from / to in the save
    (GameState flags or a small save field), Taxi_Pay_Beep; then "Get out" -> fade -> put down kerb side (the car director's exit candidates) -> `ride.End()`
    -> autosave "Taxi".
  - Prompts (English, short): "Hail", "Get in", "Pay", "Get out", "Stop here", "Call a taxi".
- `BusDirector`: at a bus standing at a pole with open doors (`IwBusSystem.BusAt`), "Get on" on `Hotspot_BusBoard` -> `HoldDoors(true)` -> fade -> seat on a free
  `bus_n` seat (not one a passenger figure uses) -> `HoldDoors(false)`; "Tap card" on `Hotspot_BusIC` (Bus_IC_Beep, records the boarding pole); stop buttons
  ("Press") -> `RequestStop` (lamps + Bus_Stop_Chime); at a pole "Get off" on `Hotspot_BusExit` -> pay 178 yen IC if tapped, else 180 cash (Bus_Coins)
  -> fade -> put down at the pole's pavement -> autosave "Bus". At the last core pole the player must get off (the bus leaves the town area): prompt and
  hold the doors until they do.
- Map: a "Call a taxi" button on the Michishirube card when a destination is set (not for bus stops); the bus strip stays.
- Seats allow the phone. While seated: no save, Interactor limited to the vehicle's hotspots (the core's CarPassenger rules).
- No story text, no voices; chimes only.
