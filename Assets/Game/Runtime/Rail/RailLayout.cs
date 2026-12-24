// RailLayout.cs  -  THE shared coordinate contract of the train ride (Design/Train/CONTRACT.md). The station builder, the carriage
// builder, the runtime (gates, trains, ride) and the tests all read these numbers; change them here only, never copy them.
// Units metres, degrees. Station scene axes: +x = east along the line (towards Kasukabe, eastbound trains move +x), +z = north,
// y up; origin = middle of the platforms at rail-top height. Yaw 0 looks along +z.
// Iwatsuki (TD-06, research station_and_line.md): 2 platforms / 3 tracks; Track 1 = side platform (to Omiya), on the East-exit side;
// Tracks 2 and 3 = island (to Kasukabe / Kashiwa); one gate line on 2F over the tracks; free passage about 9 x 45 m; no platform doors.
// Our arrangement (south to north): East exit plaza | station front | P1 | T1 | T2 | island | T3 | north fence.
using UnityEngine;

namespace Game
{
    public static class RailLayout
    {
        // ------------------------------------------------------------------ heights
        public const float RailTopY = 0f;
        public const float PlatformTopY = 1.10f;        // platform surface above rail top
        public const float CarFloorY = 1.15f;           // car floor above rail top (a 5 cm step up from the platform)
        public const float ConcourseY = 7.50f;          // 2F floor (free passage + paid concourse)
        public const float ConcourseCeiling = 3.20f;    // clear height above the 2F floor
        public const float PlazaY = 0f;                 // East-exit plaza, street level (same as rail top here: the line runs at grade)

        // ------------------------------------------------------------------ tracks and platforms (Iwatsuki)
        public const float PlatformX0 = -70f, PlatformX1 = 70f;      // platform length 140 m (6-car train 120 m)
        public const float Track1Z = -7.00f, Track2Z = -2.80f, Track3Z = 9.30f;
        public const float PlatformEdgeGap = 1.55f;                  // track centre to platform edge (car half width 1.40 + 0.15)
        public static readonly Vector2 P1Z = new Vector2(-13.55f, Track1Z - PlatformEdgeGap);          // side platform, z range (5 m)
        public static readonly Vector2 IslandZ = new Vector2(Track2Z + PlatformEdgeGap, Track3Z - PlatformEdgeGap); // 9 m island
        public const float NorthFenceZ = 13.0f;
        public const float StationFrontZ = -19.0f;                   // south wall of the station building at ground level
        public const float LineX0 = -400f, LineX1 = 400f;            // rails drawn this far (trains appear / vanish beyond the platform)

        /// <summary>Track centre z of a platform track number at Iwatsuki (1, 2, 3).</summary>
        public static float TrackZ(int track) { return track == 1 ? Track1Z : track == 2 ? Track2Z : Track3Z; }
        /// <summary>Which side of a car faces the platform at a track: +1 = the car's +z side (north), -1 = -z side.</summary>
        public static int PlatformSide(int track) { return track == 1 ? -1 : track == 2 ? +1 : -1; }

        // ------------------------------------------------------------------ the 2F concourse (Iwatsuki)
        public static readonly Vector2 PassageX = new Vector2(-4.5f, 4.5f);    // free passage (自由通路), 9 m wide
        public static readonly Vector2 PassageZ = new Vector2(-32f, 18f);      // runs across the tracks
        public static readonly Vector2 PaidX = new Vector2(PassageX.y, 20f);   // paid concourse east of the gate line
        public static readonly Vector2 PaidZ = new Vector2(-12.5f, 6.5f);
        public const float GateLineX = 4.5f;                           // free side x < GateLineX, paid side beyond GateX1
        public const float GateLength = 1.8f;                           // cabinet length along x
        public static float GateX1 { get { return GateLineX + GateLength; } }
        /// <summary>Lane centres along z (7 lanes, the last one wide for wheelchairs). Cabinets sit between lanes.</summary>
        public static readonly float[] GateLaneZ = { -4.0f, -3.1f, -2.2f, -1.3f, -0.4f, 0.5f, 1.55f };
        public static readonly float[] GateLaneWidth = { 0.55f, 0.55f, 0.55f, 0.55f, 0.55f, 0.55f, 0.90f };
        public const float CabinetWidth = 0.32f, CabinetHeight = 1.0f;
        // machines (front face position, the way the player faces when using it)
        public static readonly Vector3 TicketMachine0 = new Vector3(PassageX.y - 0.35f, ConcourseY, -10.5f);   // 3 machines, 1.1 m apart in +z, face -x (free side)
        public const float TicketMachinePitch = 1.1f;
        public static readonly Vector3 FareAdjust = new Vector3(GateX1 + 0.35f, ConcourseY, -6.0f);             // paid side, faces +x
        public static readonly Vector3 StaffWindow = new Vector3(GateLineX, ConcourseY, 3.6f);                    // booth x 4.5..6.3, z 2.4..5.0
        public static readonly Vector3 DepartureBoardFree = new Vector3(GateLineX - 0.1f, ConcourseY + 2.55f, -1.2f);   // faces -x
        public static readonly Vector3 DepartureBoardPaid = new Vector3(GateX1 + 0.1f, ConcourseY + 2.55f, -1.2f);       // faces +x
        // stairs from the paid concourse down to the platforms (top at x = PaidX.y, running +x)
        public static readonly Vector2 StairP1Z = new Vector2(-12.6f, -9.6f);
        public static readonly Vector2 StairIslandZ = new Vector2(1.5f, 4.5f);
        public const float StairTopX = 20f, StairRun = 13f;           // bottom at x = 33 (two flights with a landing, rise 6.4 m)
        // stairs of the free passage down to street level
        public const float EastStairTopZ = -32f, EastStairRun = 15f;  // runs -z down to the plaza (bottom z = -47)
        public const float WestStairTopZ = 18f, WestStairRun = 15f;   // runs +z (bottom z = 33)

        // ------------------------------------------------------------------ the East-exit plaza (Iwatsuki)
        public static readonly Vector2 PlazaX = new Vector2(-28f, 28f), PlazaZ = new Vector2(-80f, -47f);
        public static readonly Vector3 SpawnFromTown = new Vector3(1.2f, PlazaY, -76f);   // arrival from the town edge, facing +z (yaw 0), beside the centre rail of the stairs
        public const float SpawnFromTownYaw = 0f;
        public static readonly Vector2 TownEdgeZ = new Vector2(-80f, -78.5f);             // walking into this band (whole plaza width) returns to town
        public static readonly Vector3 WestExitEdge = new Vector3(0f, PlazaY, 33f);      // bottom of the west stairs: also returns to town (R-7)

        // ------------------------------------------------------------------ benches (sit and wait, R4) and boards on the platforms
        public static readonly float[] BenchX = { -32f, -12f, 44f };
        public static readonly float[] PlatformBoardX = { -20f, 40f };

        // ------------------------------------------------------------------ Higashi-Iwatsuki (TD-07): research higashi_iwatsuki.md (2026-12-20)
        // One island platform, two tracks: Track 1 = south, to Omiya (dir 1); Track 2 = north, to Kasukabe / Kashiwa (dir 0). Bridge
        // station building (2006) with one gate line on 2F; the paid area is WEST of the gate (mirrored from Iwatsuki); North exit
        // (bus, taxi, police box) at the north-west, South exit (car loop, bike park) at the south-east. No platform doors in 2025/2026.
        // Same axes and heights as Iwatsuki; origin = centre of a stopped 6-car train. Estimates from the aerial (medium confidence).
        public static class Higashi
        {
            public const float Track1Z = -6.0f, Track2Z = 6.0f;
            public static readonly Vector2 IslandZ = new Vector2(Track1Z + PlatformEdgeGap, Track2Z - PlatformEdgeGap);   // (-4.45, 4.45)
            public const float PlatformX0 = -64f, PlatformX1 = 80f, CanopyX0 = -60f, CanopyX1 = 68f;
            public const float FenceZ = 10f;                                            // both sides, +-
            public static float TrackZ(int track) { return track == 1 ? Track1Z : Track2Z; }
            public static int PlatformSide(int track) { return track == 1 ? +1 : -1; }
            // stairs on the island centre line (rise PlatformTopY -> ConcourseY)
            public const float EscStairBottomX = -17f, EscStairTopX = -2f;              // escalator (up) with stairs beside it, runs +x up
            public const float StairBBottomX = 23f, StairBTopX = 10f;                   // second stairs, runs -x up
            public static readonly Vector2 ElevatorX = new Vector2(2f, 4f);
            // 2F: paid concourse west of the gate line, free passage east of it
            public static readonly Vector2 PaidX = new Vector2(-2f, 22f), PaidZ = new Vector2(-3f, 10f);
            public const float GateLineX = 22f;                                         // paid side x < GateLineX, free side x > GateLineX + GateLength
            public static float GateX1 { get { return GateLineX + GateLength; } }
            public static readonly float[] GateLaneZ = { -1.0f, -0.1f, 0.8f, 1.7f, 2.85f };   // 5 lanes, the last one wide (est.)
            public static readonly float[] GateLaneWidth = { 0.55f, 0.55f, 0.55f, 0.55f, 0.90f };
            public static readonly Vector2 PassageX = new Vector2(23.8f, 32f), PassageZ = new Vector2(-3f, 27.8f);   // N-S leg + north hall
            public static readonly Vector2 EastWingX = new Vector2(32f, 58f), EastWingZ = new Vector2(-10.6f, -1f);   // over track 1
            public static readonly Vector2 SouthDeckX = new Vector2(49f, 58f), SouthDeckZ = new Vector2(-20f, -10.6f);
            public static readonly Vector3 TicketMachine0 = new Vector3(26f, ConcourseY, 10.6f);      // free side, north of the gate (est.), face -z? see builder
            public static readonly Vector3 FareAdjust = new Vector3(GateLineX - 0.35f, ConcourseY, -2.2f);   // paid side, faces -x
            public static readonly Vector3 StaffWindow = new Vector3(GateLineX, ConcourseY, 5.0f);
            public static readonly Vector3 DepartureBoardFree = new Vector3(GateX1 + 0.1f, ConcourseY + 2.55f, 1.0f);   // faces +x
            public static readonly Vector3 DepartureBoardPaid = new Vector3(GateLineX - 0.1f, ConcourseY + 2.55f, 1.0f); // faces -x
            // exits
            public const float NorthStairTopZ = 27.8f, NorthStairBottomZ = 42f;        // runs +z down, x 24..32
            public static readonly Vector2 NorthPlazaX = new Vector2(-17f, 33f), NorthPlazaZ = new Vector2(40f, 76f);
            public const float SouthStairTopZ = -20f, SouthStairBottomZ = -36f;        // runs -z down, x 50..56
            public static readonly Vector2 SouthStairX = new Vector2(50f, 56f);
            public static readonly Vector2 SouthLoopX = new Vector2(6f, 38f), SouthLoopZ = new Vector2(-44f, -17f);
            public static readonly Vector2 SouthBikeX = new Vector2(59f, 71f);
            public const float LevelCrossingX0 = 128f, LevelCrossingX1 = 143f;         // road across the line (scenery)
            public const float FootbridgeX = -135f;
            public static readonly float[] BenchX = { -40f, -28f, 40f, 52f };
            public static readonly float[] PlatformBoardX = { -10f, 16f };
            // added for StationBuilder.Higashi (2026-12-20; research "Proposed game layout" tables, est.): stair z ranges, machine
            // bank, spawns, the south plaza walkable area
            public static readonly Vector2 EscalatorZ = new Vector2(-1.6f, -0.4f);     // escalator (visual, runs up in the evening)
            public static readonly Vector2 EscStairZ = new Vector2(-0.2f, 1.8f);       // the stairs beside the escalator
            public static readonly Vector2 StairBZ = new Vector2(-1.2f, 1.2f);
            public static readonly Vector2 ElevatorZ = new Vector2(-1.2f, 1.2f);
            public static readonly Vector2 NorthStairX = new Vector2(24f, 32f);        // stairs x 24..28.8 + escalator beside them
            public const int TicketMachineCount = 2;
            public const float TicketMachinePitch = RailLayout.TicketMachinePitch;      // machines side by side along +x from TicketMachine0;
                                                                                        // they face -z (the user faces +z)
            public static readonly Vector2 SouthPlazaX = new Vector2(4f, 59f), SouthPlazaZ = new Vector2(-46f, -11f);
            public static readonly Vector3 SpawnNorth = new Vector3(26.4f, PlazaY, 47f);   // north plaza, facing the station (yaw 180)
            public const float SpawnNorthYaw = 180f;
            public static readonly Vector3 SpawnSouth = new Vector3(51.8f, PlazaY, -40f);  // south forecourt, facing the station (yaw 0)
            public const float SpawnSouthYaw = 0f;
            public static readonly Vector3 SpawnIsland = new Vector3(28f, PlatformTopY, 1.5f);   // island, facing track 2 (yaw 0)
            public const float SpawnIslandYaw = 0f;
        }

        // ------------------------------------------------------------------ the car (60000-series-like 20 m car; CarriageBuilder)
        // Car-local axes: origin = car centre at rail-top height, +x along the car, +z = the car's left side when +x is forward.
        public const float CarLength = 20.0f;          // over couplers
        public const float CarBodyLength = 19.5f;
        public const float CarWidth = 2.80f;           // outside body width
        public const float CarHeight = 4.05f;          // roof top above rail top
        public const float CarInnerWidth = 2.60f;
        public const float CarCeiling = 2.30f;         // above the car floor
        public static readonly float[] DoorX = { -7.23f, -2.41f, 2.41f, 7.23f };   // door centres, 4 double doors per side
        public const float DoorWidth = 1.30f, DoorHeight = 1.85f;
        public const float SeatDepth = 0.50f, SeatHeight = 0.43f;                  // long seats along the walls between the doors
        public const int CarsPerTrain = 6;
        /// <summary>Car centre x of car i (0 = car 1, the Omiya end, -x) for a train stopped at the platform centre.</summary>
        public static float CarCenterX(int i, int cars = CarsPerTrain) { return (i - (cars - 1) * 0.5f) * CarLength; }

        // ------------------------------------------------------------------ the ride (RideController)
        public const float PullOutSeconds = 14f;       // walking paused, train leaving the platform, then the cruise scene
        public const float PullInSeconds = 18f;        // the destination scene starts this long before the stop
        public const float Accel = 0.611f;             // m/s^2 (IwTrainPlan; 60000 series 2.2 km/h/s)
        public const float Brake = 0.75f;              // m/s^2 service brake used for the stop
        public const float VMax = 22.2f;               // m/s (80 km/h between Iwatsuki and the neighbours)
        /// <summary>Running speed that covers a leg of <paramref name="metres"/> in <paramref name="seconds"/> with Accel out of the stop and
        /// Brake into the next one (v T - v^2 (1/2a + 1/2b) = d): 15.3 m/s for the 2.4 km to 東岩槻 in 3 minutes. VMax when the time is too short.</summary>
        public static float CruiseTop(float metres, float seconds)
        {
            float k = 0.5f / Accel + 0.5f / Brake, disc = seconds * seconds - 4f * k * metres;
            return disc <= 0f ? VMax : Mathf.Clamp((seconds - Mathf.Sqrt(disc)) / (2f * k), 3f, VMax);
        }
        /// <summary>Speed (m/s) on the clock: <paramref name="since"/> seconds after leaving, <paramref name="left"/> seconds before the stop.</summary>
        public static float CruiseSpeed(double since, double left, float top)
        {
            return (float)System.Math.Max(0.0, System.Math.Min(System.Math.Min(Accel * since, top), Brake * left));
        }
    }
}
