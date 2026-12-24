# 13 Game flow: one player, all systems together

No Unity run and no play test. Everything comes from reading code, scene YAML and JSON, plus small Python checks (scratch in `/tmp/review_13/`): flood fill of the walkable town with the player radius, walking times, bus and train timetables, a money simulation.

**Read completely:** HANDOVER.md, HUMAN_TODO.md, the PLAYTEST.md files, DECISIONS rows R, CR, SC, TX and C-30..C-52. `Assets/Game/Runtime`: Core, Save, Player, Transit (without audio / dev commands), BikeRider, PlayerBike, RideVehicle, CarPassenger, CarRideDirector, ShareSystem / Model / App / Scooter, PhoneController, MapApp, PlaceTriggers, MessengerModel, Rail (without RailSounds, SceneryStrip), nearly all of Interaction, the menu controller and texts. Iwatsuki: clock, calendar, bus timetable, scene keys, spawn, zones. All JSON in Content and Resources except walkgraph and perf_routes.

**Not read, or only searched:** Traffic/ and Trains/, IwBusSystem, bus and taxi rigs, IwBeatDirector, IwDevConsole, IwTownSoundscape (clock-jump part read), all audio and dev-command classes, SharePort, BikeViewmodel, RideMath, RideParking, CarCabinControl, MessengerApp, PhoneUiBuilder, WalkGraph, MenuBuilder / Row / Rebinder, UI/, Perf/. Other reviewers have these areas; I needed only their interfaces. Earlier reviews were searched for each finding, not read in full.

**Not checked:** feel, real loading times, whether the station gap in the fence is visible at dusk, and a save made while sitting on a bench (position inside the bench collider after loading).

**Checked and sound, leave alone**
- New Game and return to title reset the state of every system.
- Pause against phone, pockets and lists; focus loss.
- Loading a save out of the taxi, bus, car, bike, scooter and train ride: each puts the player down cleanly.
- No autosave in cars or on trains; a taxi or bus ride ends cleanly on station travel.
- Bike and rental survive the station scenes; the NoRide zone at the station edge (R-24).
- The taxi list consumes its key press; "Call a taxi" hides itself without its system.
- Gate, fare adjustment and staff-window logic on the paid side.
- Every place, port, pole and the station edge can be reached on foot from the start.

**Seen too, already reported by others (not repeated):** date after midnight (14-5), prompts show keyboard keys on a pad (02-6; `BenchWait.SeatedPrompt` also hard-codes "E", so a rebound key is wrong there), "Touch card" / "Tap card" (14-14), contradictions in the café papers (14-15), no Noriba app in the rail scenes (02-2; a running rental cannot be seen or ended there while its meter runs).

**Smaller, not worth a finding:** pad RB rings the bike bell and changes the phone app when stopped with the phone up (`BikeRider.cs:408` has no `phoneUp` check, line 413 has); one station under three names ("Iwatsuki Station", "Iwatsuki Station, East Exit", "Iwatsuki Station east exit").

**Tests missing:** see 13-18. The most useful one is "from New Game, without the console, which feature can be reached within an hour".

**Questions for Melvin:** start time (13-1), how day and night are reached (13-2), real money everywhere or nowhere (13-9), pocket limit (13-17), places without a function (13-19).
