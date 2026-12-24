# 01 Player, interaction, saving: review notes

15 findings: 0 blocker, 4 major, 10 minor, 1 idea. Details: `01_player_save.json`. Nothing was run in Unity; two small offline simulations (door blocking, downhill grounding) are in `/tmp/review_01/`.

## Read completely
`Assets/Game/Runtime/` Core, Player, Interaction, Save, UI; `GameAssembler.cs` + `.Interaction`, `.Player`, `.Save`; `items.json`; `GameplayTests.cs`; the seams `PlayerBike`, `BikeRider`, `CarPassenger`, `ShareSystem`, `RailTravel`, `RideController`, `BenchWait`, `TrainSeat`, `StationEdge`, `TransitCommon`, `TransitMenu`; DECISIONS C-rows, HANDOVER phase C, reviews C1-A and C2-A with their fixes. Partly: `CarRideDirector`, `MenuController`, `PhoneController`, `TaxiDirector`, `BusDirector`, `PlatformTrain`.

## What is saved
| State | Saved | Restored | Note |
|---|---|---|---|
| Position, view, crouch | yes | yes | seated on a bench: saved as crouched (01-9) |
| Clock, flags, pockets, inspected items, play time | yes | yes | date after midnight wrong (01-7) |
| Doors, drawers, switches, pickups, locks | yes | yes | per scene key; evening and night are separate |
| Phone (threads, pending, apps) | yes | yes | raised phone goes down, intended |
| Own bike (also while riding) | yes | yes | mid-mount and pushing: parked where it stands |
| Rental scooter, meter, reservation, receipts | yes | yes | |
| IC card, cash, entry station | yes | yes | |
| Car, taxi, bus ride | no | no | saving waits until the player is out; a called taxi is dropped by a load |
| Train ride | no | no | saving waits; the waiting autosave survives the scene changes |
| Settings | own file | yes | atomic, with .bak |
| Place beats, traffic, corridor motion light | no | no | harmless; `SaveData.firedBeats` is never written |

Saving is blocked in fades, loads, rides, inspect, phone in use and modal lists; a request then waits. Writes are atomic with a .bak, a damaged file falls back to it, a newer version is refused (but see 01-12). A missing item id shows the id as its name.

## Not checked, and why
- Real `isGrounded` behaviour on the ramps (01-6), the autosave hitch (01-14), the load race with real load times (01-1): need Unity.
- Whether the invisible boundary walls close the town everywhere. A safety floor covers the world rectangle; there is no rescue for a player below it.
- Being hit by trains or cars: both brake for the player by design (TL-21, BK-6); not tested here.
- Key glyphs for gamepads: known, postponed in the phase C plan.

## Good, leave alone
Gate ownership in `GameRoot`; the "input consumed this frame" guards; scene-keyed object states; the two-way pickup sync; the menu's own transition record; the car director's `tookScripted` guard. All C1-A and C2-A fixes I looked for are in the code. No event leak found: every static subscriber unsubscribes, save events are per scene. Domain reload is on, so statics are safe; do not switch it off without a reset pass (`RailTravel.Hook`, `BenchWait.seated`, `GameSession.pending`).

## Missing tests
Load and return to title during a pull-out; load while seated; door blocked, then the player steps back; sprint down a 29 degree ramp at 30 / 60 / 240 fps (step count); hold-to-use and its prompt; focus loss during a load; labels past 1440 minutes; an unreadable slot in the picker; a full set of items; a throwing `Capturing` listener.
