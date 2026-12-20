# Living Iwatsuki: story hooks

Town life adds systems only (BUILD_PROMPT section 10). It contains no story content: every content file is flagged placeholder, overheard voices are unintelligible, TVs are generic, and no phone message was added or changed.

This file lists every hook where story content can attach later, with its id and how to use it. Melvin decides the content in the "Visualize the existing story" thread.

## Phone messages (`Assets/Game/Content/messages.json`)

| Hook | How content attaches | Example |
|---|---|---|
| `delivery.prefer: "walking"` + `maxWaitSeconds` (default 180) | The message is held just before its typing starts until the player has walked outdoors faster than 0.5 m/s for 5 s, or until `maxWaitSeconds` have passed (TL-10). | A friend's long message that should be read on the way to work. |
| `delivery.after: "beat:place:<id>"` | The message is delivered after the player enters a place (see "Places" below). | A text that arrives at the crossing. |
| `delivery.after: "flag:<key>"` | The message is delivered once a story flag is set: `visited.<id>`, a place-beat flag, or any flag set by story code. | A follow-up once the player has been to the mound. |
| `expiresAfter` (seconds) on a choice message | Unanswered choices lapse that many seconds after the player has **seen** the question (TL-28). The answer is then recorded as `expired`. | An Oxenfree-style reply window. |
| `delivery.choice: "expired"` | A follow-up message that reacts to the silence. | "you there?" |

## Places (`Assets/Game/Resources/place_triggers.json`)

Real places only, no story attached. On every entry a place fires the beat `place:<id>`; on the first entry it sets the flag `visited.<id>`.

| Place id | Radius | Where |
|---|---|---|
| `crossing_p6` | 14 m | the level crossing where the rail road meets P6 |
| `cafe` | 12 m | in front of よたか珈琲店, NE corner of P7 |
| `mound` | 22 m | 愛宕神社 mound |
| `konbini` | 12 m | in front of ともしびマート |
| `plaza_p8` | 16 m | junction P8 on prefectural road 2 |

A new place is one entry in that file (`id`, centre, `radius`). No scene change is needed.

## スキマ clips (`Assets/Game/Content/feed.json`)

| Hook | How content attaches |
|---|---|
| `nearPlace: "<place id>"`, `nearRadius` (default 40 m) | While the player is within `nearRadius` of the place, an unwatched clip moves up to the next position of the feed. |

## Place beats (`Assets/Iwatsuki/Audio/Beats/beats.json`, written by `Tools/town_life/place_beats.py`)

There are 10 story-neutral beats, all flagged placeholder:

- `neighbours_wall`, `family_window`, `kitchen_window`
- `tv_talk`, `tv_brass`
- `dog_gate`, `furin_eave`, `shutter_down`
- `scooter_start`, `bike_bell`

| Hook | How content attaches |
|---|---|
| `flag` on a beat | When the beat starts, `IwBeatDirector.BeatFired(beatId, flag)` is raised and GameRoot sets the flag if it is not empty. Every flag is empty now. Give a beat a flag to let a message follow it (`after: "flag:<key>"`). |
| A new beat | An entry in `place_beats.py`: building, window, time window, clip. Then run `PatchBeatsBatch` (no re-bake). |
| `IwBeatDirector.Suppressed` | No new beat starts and running ones fade out, for example during a scripted scene. |

## Trains and the level crossing (`IwTrainSystem.Current`)

| Hook | What it does |
|---|---|
| `TrainApproaching(dir)` | The crossing bell starts for a train (dir 0 eastbound to Kasukabe, 1 westbound to Omiya). It is raised from the plan, so westbound trains, whose bell rings before they enter the world, raise it too. |
| `TrainPassing(dir)` | The front of the train reaches the crossing. |
| `TrainCleared(dir)` | The rear of the train has left the crossing. |
| `HoldNext(dir)` | The next train of that direction that has not entered and whose bell has not started does not run: no bell, no train. |
| `ForceTrain(dir, consist, empty)` | A train runs soon: consist 0 is six cars, 1 is five cars. It keeps the 35 s bell lead and queues behind trains of its direction. It returns the time it enters. `empty` is a flag only, because the cars have no passengers yet. |

Nothing in the game listens to these events yet. Wiring one to the phone is one line in `GameRoot`, for example `TrainPassing += d => phone.FireBeat("train_pass")`. A message can then use `after: "beat:train_pass"`.

The dev console has `train east|west [5]` and `trains` for testing.

## Traffic (`IwTrafficSystem`)

| Hook | What it does |
|---|---|
| `IwTrafficSystem.Suppressed` | Stops new vehicles from spawning; the ones already driving finish their trips. The game sets it outside free play. |
| `IwTrafficSystem.Quality` | 0 Low / 1 Medium / 2 High (the Town traffic setting). |
| A specific car (parked, recurring) | Not a hook yet. It needs a story decision first (see the questions below). |

## Bike (phase BK: `PlayerBike`, `BikeRider`, `Assets/Game/Content/bike.json`)

Systems only, every hook off by default (Design/Bike/BUILD_PROMPT section 4, "Story rule"). DECISIONS BK-1..BK-18.

| Hook | What it does |
|---|---|
| `PlayerBike.Main` | The player's bike in the scene. |
| `PlayerBike.SetCondition(Ok / Flat / ChainOff / Missing / Moved / Removed)` | Flat: pushed (Use), or ridden at <= 1.5 m/s with a flap; ChainOff: pushed, no drive; Missing / Removed: hidden; Moved: stands at `movedTo` (x, y, z, yaw). Saved. |
| `PlayerBike.locked`, `keyItemId` | Locked by default after parking; with `keyItemId` set, only a player with that item can unlock it ("Locked" otherwise). |
| `PlayerBike.ForceDismount(reason, instant)` / `BikeRider.ForceDismount` | Gets the player off now; the reason is shown for 2 s as the prompt line. |
| `PlayerBike.PlaceAtSpot(id)` | Parks the bike at a spot from bike.json (home, cafe_rack). |
| `BikeRider.SetProfile(id)` | Switches the ride profile (mamachari, mamachari_assist). |
| `BikeRider.RideChanged(bool)`, `PushChanged(bool)` | The player got on / off, started / stopped pushing. |
| `BikeRider.BellRung(pos)`, `Jolted`, `HardStop(pos, speed)` | Bell, kerb or knock, a stop against something above 2.5 m/s. |
| `BikeRider.NearMiss(pos, speed, kind)` | CarAhead: the front wheel stopped against a car above 1 m/s; Horn: a car honked at the rider. |
| `PlaceTrigger.requireOnFoot` | A place that only fires on foot (riding through does not count, getting off inside does). |
| bike.json `zones` | No-ride (stairs, mound, café) and no-park (the P6 crossing) areas with an optional reason line. |

## Car rides (phase CR: `CarRideDirector`, `IwRide`, `Assets/Game/Content/rides.json`)

Systems only. Every ride in rides.json is a disabled placeholder (story rule). DECISIONS CR-1..CR-15.

| Hook | What it does |
|---|---|
| `CarRideDirector.Current.StartRide(id, force)` / `StartRide(CarRideDef)` | Starts a ride. Returns null when it started, else the reason (unknown body, too many stops, a ride already running, on the bike...). |
| `CarRideDirector.Beat(rideId, beatId)` | Fires when the car passes a rides.json `beats` entry (route metres). No content. |
| `CarRideDirector.Changed(rideId, what)` | requested, at_pickup, boarded, buckled, departed, stop:<id>, exit:<id>, stuck, unstuck, skipped, alighted, gave_up (180 s at the pick-up without the player), failed, ended. |
| rides.json `stops[].exit` | An exit mark: the car never stops there, `exit:<id>` fires as it drives past (the hook for an off-map ride: fade and load elsewhere). |
| rides.json `radio`, `seat`, `body`, `pickup`, `stops[].dwell / kerb` | Radio on at the start, seat id (front_left), ride body prefab, pick-up and stops. |
| `IwTrafficSystem.RequestRide(IwRideRequest)` / `PinVehicle` | The shared seated-ride core (the taxi and bus use it too): a pinned traffic car on a planned route with stops (kerb, dwell, hold, exit). |
| `IwRide` events | StopReached, StopLeft, ExitPassed, StuckChanged, Ended; `Release`, `Hold`, `SkipToStop`, `End`. |
| `GameRoot.CarPhoneAllowed` | The phone while seated (on by default). |

## Share scooters (phase SC: `ShareSystem`, `ShareModel`, `Assets/Game/Content/share.json`)

Systems only, every hook off by default (Design/Scooter/BUILD_PROMPT, "Story rule"). DECISIONS SC-1..SC-13.

| Hook | What it does |
|---|---|
| `ShareSystem.I`, `.Model` | The のりば service in the scene and its state (saved in `SaveData.share`). |
| `ShareModel.RideStarted(vehicleId)`, `RideEnded(receipt)`, `PortEntered(portId)` | A rental began, ended (receipt: number, ports, minutes, metres, yen, photo), the player came within 6 m of a port. |
| `ShareModel.SetStock(port, n)` | n scooters docked at a port (the rest go offline). |
| `ShareModel.SetBlockedSlots(port, n)` | n slots taken by others: a full port. |
| `ShareModel.SetBattery(id, 0..1)` | A scooter's battery (under 10 % slows it, 0 % no drive). |
| `ShareModel.SetUnlockFails(id, on)` | The scooter refuses to unlock ("Couldn't unlock"). |
| `ShareScooter.ModeChanged`, `RentTried(scooter, result)` | Pavement mode toggled; a rent attempt and why it failed. |
| `ShareSystem.SlotChanged(port, slot)` | The rented scooter was parked in a free slot, or left it. |
| `BikeRider.RideChanged`, `NearMiss`, `HardStop`, `ForceDismount` | The bike's hooks work for the scooter too (shared riding state). |

## Open questions for Melvin

These come from the plan's "Story content needed" list. Each is shown with the hook that would carry the answer.

| Question | Hook |
|---|---|
| Which messages arrive during walks, and which of them wait for a walk (`prefer: walking`)? | `delivery.prefer`, `maxWaitSeconds` |
| Which places fire a story beat when you arrive (the crossing, the café, the mound, the convenience store, others)? | `place_triggers.json`, `after: "beat:place:<id>"`, `visited.<id>` |
| Can any reply time out, Oxenfree style, or do all replies wait for you? | `expiresAfter`, `delivery.choice: "expired"` |
| Which スキマ clips are tied to a place and surface when you are near it? | `nearPlace`, `nearRadius` |
| Overheard neighbours: indistinct murmur, or real lines (and in which language, given that spoken lines are English)? | new beat clips plus a beat `flag` |
| What is on the TVs: generic, or something specific on one screen? | TV beats (`tv_talk`, `tv_brass`), the curtain flicker |
| Is the level crossing a story place (a train at an odd hour, an empty train, someone waiting on the other side)? | `ForceTrain`, `HoldNext`, the train events, place `crossing_p6` |
| Does any vehicle mean something (a car parked outside at night, a delivery van that keeps passing)? | new traffic hook (not built) |
| Obon week: do bon-odori music, hand fireworks or the 16 August fireworks appear in the world, and when? | new beats or town audio (Phase T) |
