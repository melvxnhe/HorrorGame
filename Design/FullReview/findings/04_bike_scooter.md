# 04 Bike and rental scooters: review notes

**Read completely:** all of `Assets/Game/Runtime/Ride/` and `Runtime/Share/` except `ShareApp.cs` (only its calls into the system), `bike.json`, `share.json`, `GameAssembler.Bike.cs`, `GameAssembler.Share.cs`, `RideTests.cs`, `ShareTests.cs`, `EdgeRideTests.cs`, the player, interaction, clock and save code they use, `RailTravel.cs`, DECISIONS BK- and SC-rows, HANDOVER phases BK and SC, both review folders. Looked at the bike and scooter captures (day, evening, night).

**Run offline (`/tmp/review_04`):** the real `ShareModel` and `RideMath` compiled with dotnet: sign-up, quiz fail, reserve and expiry, second rental, blocked and full port, empty battery, fares from 0 to 24 h, load in the middle of a rental, load of an earlier save, story stock while a rental stands in a slot; speed, braking, coasting, steering, slope and wall contact at 30, 60 and 144 fps. Also a slot-by-slot count for 04-1, a flood fill of the layout for 04-3 and the kerb geometry for 04-8.

**Not checked, and why**
- Nothing ran in Unity. 04-1, 04-3, 04-4, 04-8 and 04-17 need a run; each says what to do.
- `CharacterController` behaviour on kerbs is calculated from the capsule shape, not measured.
- Traffic around a rider: read the gap code only (a rider going along is followed at the rider's speed, a standing one stops the car). Overtaking was not traced.
- Trains: the crossing is closed by world-edge colliders, so a rider cannot get onto the tracks; not tried in play.
- The model generators in `Tools/world/bike` and `share` were only skimmed. Sound was not listened to.

**Good, leave alone**
- `RideMath` gives the same acceleration, braking and coasting at 30, 60 and 144 fps; the values fit a mamachari and a 20 km/h scooter (steering excepted, 04-11).
- `ShareModel`: every branch above gave the right state. Fares are right at the edges (15 min 200, 15.01 min 400, 12 h 4000, then 200 per block again).
- Rental and bike survive saving while riding, train travel with a scene change, and the return to town.
- Renting checks first that the player can get on; an empty battery cannot trap a rental; no-ride zones park the vehicle outside.

**Missing tests**
- Player height and free space after every dismount: slot with a left neighbour, 1.2 m fence at 0.6 m, bicycle rack.
- Pulling away with W straight after renting from a slot.
- View direction before and after a slot snap at 30 degrees.
- `ShareModel`: load, then tick (04-9). `Jolted` count at 60 and 144 fps. Mouse steering at two frame rates.
- Standing at a wall with W held for 10 s: position must not change.
