# Train ride: story hooks (empty on purpose)

The rail code raises events and has places where story content could go later. Nothing here is filled: story is decided with Melvin
in the story thread (project rule), so every hook is unused and every text in the game is neutral station text.

## Events (`Assets/Game/Runtime/Rail/RailHooks.cs`)

| Event | Arguments | Raised when |
|---|---|---|
| `GateTapped` | station, lane, entering, result | any touch on a gate reader (Ok, LowBalance, NotRead, ...) |
| `TrainArrived` | station, track, run | a timetabled train stops at a platform of the scene the player is in |
| `TrainDeparted` | station, track, run | it leaves |
| `Boarded` | station, run | the player rides out (pull-out starts) |
| `Alighted` | station, run | the doors open at the destination after a ride |
| `WaitedOnBench` | station, minutes | a bench skip moved the clock |

Also usable: `Interactable.Feedback` ("sit", "use", "rest") from seats, benches, the staff window and the taxi stand;
`PlatformTrain.Departing` (any departure); `SaveData.rail` (card balance, where the card entered, km ridden).

## Places that could take content later

- Announcements: `PlatformTrain` (approach, doors) and `RideController` (on board, "まもなく") show text subtitles; voices could replace
  them once Melvin approves the lines (ElevenLabs rule).
- The carriage is empty (DECISIONS R-14): passengers, a phone message at a set station, a figure on the platform.
- The ride-back and taxi cards (`RideController.RideBack`, `TaxiStand`) are plain fade cards that could carry a line.
- The last train (終電 on the boards) and the empty 東岩槻 after midnight.

## Open questions for Melvin

1. Does the story use the train at all (where does the player go, and why)?
2. Should something happen on a specific train or at a specific time (the boards and the timetable are real, to the minute)?
3. Money: what does the player earn and spend (the card and cash are placeholders)?
4. Should the night ride feel different (empty car, a stop that is not on the line)?
