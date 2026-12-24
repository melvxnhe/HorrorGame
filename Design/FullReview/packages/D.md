# Package D: Taxi, bus and car rides

Findings: 05-2, 05-3, 05-4, 05-5, 05-6, 05-9, 05-10, 05-12, 05-13 (option a), 05-V1, 01-13, 13-8 part (3), 13-9 (option a: the bus takes real money from the IC card or coins and never keeps a player who is short; taxi and
scooter stay app receipts), 13-12, 11-10, 11-11 and 11-15 (TransitAudio, CarCabinAudio parts).

**Owns:** `Assets/Game/Runtime/Transit/`, `Assets/Game/Runtime/Car/`, `Assets/Iwatsuki/Scripts/Transit/IwBusSystem.cs`, `Assets/Iwatsuki/Scripts/Traffic/Rides/`, `Assets/Game/Content/rides.json` (no story content),
`Assets/Game/Editor/`: GameAssembler.Transit.cs, GameAssembler.Car.cs, TransitGameTests, CarRideTests; `Assets/Iwatsuki/Editor/IwWorldBuilder.Transit*.cs`, IwTransitTests; and in `Assets/Game/Runtime/Phone/MapApp.cs` ONLY the methods
`TickTaxi` and `TaxiState` plus the taxi button handler (the rest of MapApp: package J).

**Seams and notes**

- Write the 05-12 test first (which places can be reached from where), then 05-2, 05-3, 05-5, 05-4, 13-12.
- `IwTrafficSystem.cs` / `IwTrafficSim.cs` belong to package E. 05-3 needs one change there: describe it exactly in "Asks" AND add it as a minimal, separate commit titled "ASK E: ..." so that the merge is visible.
- 05-5: the station's route point moves to the town side of the station edge (-56.5, -63.5) (package J changes places.json); do not depend on the old point.
- 05-4: shorter wait (1-2 min) and the pick-up shown on the map with a walking route. MapApp helpers you need (second pin) may be added inside your methods.
- The bus can now be met in a normal game: a new game starts at 17:58 and the last bus leaves the museum stop at 18:17. Go through that hour in the code: does the bus come, stop, open, take the player, let them out, and what does the player
  see who has no idea where the stop is?

DECISIONS numbers: see the FR table head for block D.
