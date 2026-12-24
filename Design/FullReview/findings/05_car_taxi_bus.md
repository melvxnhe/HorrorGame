# 05 Car lifts, taxis, community bus

**What a player can start in the release build:** only a taxi (hail or map call). It drives west only, 65-94 s for the longest trip (museum to home, 528 m), always for 500 or 1,000 yen. The bus never runs in reachable time, lifts have no trigger.

**Read completely:** `Runtime/Car/`, `Runtime/Transit/`, `Scripts/Transit/`, `Traffic/Rides/`, `IwRoutePlanner`, `IwTrafficSim`, `IwTrafficSystem`, `GameAssembler.Car/.Transit`, `rides.json`, `iwatsuki_buses.json`, `iwatsuki_transit.json`, HANDOVER CR / TX, DECISIONS CR and TX, `Design/CarRides`, `Design/Transit` with R1 and R2, `IcCard`, `TaxiStand`, `StationEdge`. The taxi part of `TransitGameTests` was read in full, of the other test files only the list of checks. The model sheets and four evening bus-stop captures were looked at, of the night set only one crop.

**Measured offline** (scratch, not in the repo): the real lane graph, planner, traffic sim and `TransitMath` compiled with dotnet 8 and small UnityEngine stubs. 299 pavement points: 77 where no called taxi can come, 34 where one comes but reaches nothing. Ride times over 14 signal phases, the queue behind a held taxi, "Stop here", hailing.

**Not checked, and why**
- Anything that needs play mode: how the seat feels, pop-in of taxis, sound levels, frame cost while riding. No measurement of a ride exists; the perf walk never rides. The tests report 0 B per frame while riding, and one called-taxi search took 0.5 ms here.
- Cabin clipping was judged from numbers only: the walking camera's near plane is 0.1 m (0.3 m is the menu), its corner reaches 0.15 m, 0.18 m at FOV 80; the nearest taxi headrest is about 0.19 m away. That is tight at FOV 80: look back over the shoulder in the taxi once. Bus and kei cabins were not measured part by part.
- Hands are not built (open choice H37).

**Sound, leave alone**
- The fixes claimed in R1 and R2 are in the code. A second call is refused, the clock jumping during a call ends the wait, saving is blocked while seated, a load resets both directors, a stuck ride with the player seated moves on behind a fade.
- Exits: kerb side first, then behind, far side, front, then a ring, outside the body and not behind a wall (only if nothing at all is free, exit 0).
- "Stop here" works on 92-99 % of the way; the rest is the last 50 m, where the press does nothing.
- Meter arithmetic, holiday table 2025-26, 15 Aug 2025 = Friday, timetable and fares agree with the data files. Obon Friday counts as a normal weekday, as the timetable says.
- Hailing finds a legal kerb almost everywhere westbound (22-37 m walk on average).

**Missing tests:** every place to every other place by taxi, spawn place per call, map button against taxi list, station switch, receipt date after midnight, bus boarding at each pole (05-12).
