// IwTrafficSim.cs  -  the traffic simulation of Living Iwatsuki (Design/TownLife/BUILD_PROMPT.md 7.2), plain C#, no Unity objects:
// IwTrafficSystem (the MonoBehaviour) owns one, feeds it the player and the signal lights, and draws the vehicles. Tests drive it alone.
//
// Model (per vehicle, every step):
//   * Car following: Intelligent Driver Model, a = a_max [1 - (v/v0)^4 - (s*/s)^2], s* = s0 + vT + v dv / (2 sqrt(a b)),
//     T 1.5 s, s0 2 m, a 1.4 m/s^2, b 2.0 m/s^2 (scooters a 1.8, bicycles v0 4-5 m/s). The leader is the nearest of: the vehicle
//     ahead on this segment and the next two, a stop line the vehicle may not pass, the end of a lane it may not leave yet, a dead end,
//     and the player (a stopped leader).
//   * Curves: the speed limit ahead tapers, v <= sqrt(v_next^2 + 2 * 1.5 * distance to the slower segment).
//   * Junctions: a vehicle commits to its next connector within the commit distance of the lane end when (1) its stop allows it
//     (signal green, or amber it cannot stop for; 止まれ: stopped 1.5 s first), (2) no conflicting connector is occupied or committed,
//     (3) for a lower-priority turn (or a stop / yield line) no higher-priority vehicle reaches a conflicting connector within 4 s,
//     (4) the target lane has room for it (junction-box rule) and (5) a shared single carriageway has no oncoming vehicle in it.
//   * The player is never hit: within 45 m every vehicle checks the player's capsule against its swept path for the next 1.8 s (pure
//     maths, no physics query); the player becomes a stopped leader, and a hard limit keeps the bumper 0.4 m clear of the capsule.
//     Blocked by the player for more than HornAfter (6 s): one short horn tap (cooldown 10 s).
//   * A player on the bike (Design/Bike, DECISIONS BK-6) is a MOVING leader: when they ride faster than 0.5 m/s within 35 deg of the
//     vehicle's direction at the hit point, the leader speed vl is their speed along that direction and the gap is measured to the
//     bike's rear wheel (half length 0.9 m behind the point the game passes in); a car on a wide lane swings out to pass a slow bike
//     like an AI two-wheeler; the horn sounds only when the rider also stands (< 0.5 m/s). Head-on or crossing riders, and walkers,
//     stay stopped leaders.
//   * Passing that rider (BK-14) only on car lanes, with the rider at least 0.6 m left of the lane centre, 10 m or more before the
//     lane end and nothing oncoming within 35 m; the car then swings 0.5 m right and passes at no more than rider + 3 m/s until it is
//     clear; the swept-path check (PlayerGap with the car's lateral) still stops it if the swing is not enough.
//   * Two-wheelers ride the kerb side of the lane (left, 1.0 m off the lane centre, 0.55 m on narrow lanes); on wide lanes cars pass
//     them with a 0.5 m swing to the right instead of following.
//   * Level crossings (Design/CarRides, DECISIONS CR-1): with the barrier up every vehicle still stops at the line for RailStopWait
//     (2.0 s; Road Traffic Act art. 33), once per crossing, then goes; barrier down: held as before.
//   * Pinned vehicles (Design/CarRides 6.1, rides): never removed, follow a planned route (route[], routeIdx) instead of random turns, brake
//     to their stops (a stopped virtual leader at the stop point), pull KerbOffset toward the kerb over the last 15 m of a kerb stop,
//     show hazards while stopped, dwell, and leave when the dwell is over and the stop is not held. An exit stop is only a mark: the
//     system tells the game when it is passed. At the end of the route the vehicle waits until the ride lets it go.
//   * Trip ends (full-game pass, FR-50, FR-52): a vehicle that cannot drive out of town from its lane (full-size cars: every lane, the only
//     exit is kei-only) ends its trip in one of the lots on its way, picked when it enters a lane. If the player watches it there it drives on and goes
//     at the next unseen moment. Where the road ends for it, it pulls over to the kerb, stops and switches off; the others pass it.
//   * What stands at the kerb of a car lane (a bus at its stop, a waiting taxi: a ride at a kerb stop) is passed when the other side stays free for as
//     long as that takes and there is room ahead of it; until then the others wait far enough behind to swing out (FR-132). Nobody starts to pass
//     one that is about to leave (Veh.leaving), and it waits for those that are beside it.
//   * Turn-round connectors (TlTurn.Round, FR-50): kei cars and two-wheelers turn round in the junction before the closed level crossing.
//     While vehicles stand there (the player is in their way) the others choose another road (Jammed).
//   * A first-in-line vehicle that has waited long for its connector takes another way that is free now (FR-54).
// No allocation after construction: fixed arrays, vehicles reused (IwTrafficSystem pools their GameObjects).
using System;
using UnityEngine;

namespace Iwatsuki
{
    /// <summary>How the player moves (Design/Bike BK-6): Walking = a stopped leader; Riding / Driving = a moving leader when going along.</summary>
    public enum TlPlayerMode { Walking = 0, Riding = 1, Driving = 2 }

    public sealed class IwTrafficSim
    {
        public const int MaxVehicles = 40;
        const int MaxPerSeg = 24;
        public const float CarT = 1.5f, CarS0 = 2.0f, CarA = 1.4f, CarB = 2.0f, MaxDecel = 8.0f, CurveDecel = 1.5f;
        public const float PlayerCheckRange = 45f, PlayerClear = 0.4f, HornAfter = 6f, HornCooldown = 10f;
        public const float MovingLeaderMin = 0.5f, MovingLeaderCos = 0.819f;     // 0.5 m/s, cos 35 deg (BK-6)
        // passing a rider (Design/Bike BUILD_PROMPT 8.4, BK-14): only on car lanes (>= 5.5 m roads, TL-5), rider far enough left that
        // the 0.5 m swing clears them (at least 0.6 m, about 0.96 m for a kei car), 10 m or more before the lane end, nothing coming the other way within 35 m; swing 0.5 m, at most rider + 3 m/s
        public const float PassRiderLat = 0.6f, PassEndClear = 10f, PassOncoming = 35f, PassSpeedMargin = 3f, PassSwing = -0.5f;
        public const float StopSignWait = 1.5f, YieldHorizon = 4f, ImpatientAfter = 15f, CommitStall = 8f;
        /// <summary>Stop at an open level crossing before going (CR-1). Off = the old behaviour (stop only while the barrier is down).</summary>
        public bool railFullStop = true;
        public const float RailStopWait = 2.0f;
        // rides (Design/CarRides 6.1)
        public const int MaxRoute = 128, MaxStops = 8;
        /// <summary>A ride car stopped by the player this close to its stop point counts as arrived (review CR-R1 #2).</summary>
        public const float PlayerStopAccept = 8f;
        public const float KerbOffsetCar = 0.75f, KerbOffsetKei = 0.3f, KerbApproach = 15f, StopLook = 150f;

        public enum VType { KeiTall = 0, KeiHeight = 1, KeiVan = 2, KeiTruck = 3, Minivan = 4, Hatch = 5, Bicycle = 6, Scooter = 7, Taxi = 8, Bus = 9 }   // 8, 9: transit (Design/Transit/RUNTIME_CONTRACT.md)
        public const int TypeCount = 10;

        public struct Spec
        {
            public float length, halfWidth, accel, decel, v0Max, wheelbase;
            public bool kei, twoWheeler;
        }

        /// <summary>Default sizes (U1 numbers, Tools/world/traffic/vehicles_build.py Vehicles.json overrides length / width).</summary>
        public static Spec DefaultSpec(VType t)
        {
            switch (t)
            {
                case VType.KeiTall: return new Spec { length = 3.4f, halfWidth = 0.74f, accel = CarA, decel = CarB, v0Max = 99f, wheelbase = 2.52f, kei = true };
                case VType.KeiHeight: return new Spec { length = 3.4f, halfWidth = 0.74f, accel = CarA, decel = CarB, v0Max = 99f, wheelbase = 2.46f, kei = true };
                case VType.KeiVan: return new Spec { length = 3.4f, halfWidth = 0.74f, accel = 1.2f, decel = CarB, v0Max = 99f, wheelbase = 2.35f, kei = true };
                case VType.KeiTruck: return new Spec { length = 3.4f, halfWidth = 0.74f, accel = 1.2f, decel = CarB, v0Max = 99f, wheelbase = 1.9f, kei = true };
                case VType.Minivan: return new Spec { length = 4.7f, halfWidth = 0.9f, accel = CarA, decel = CarB, v0Max = 99f, wheelbase = 2.85f };
                case VType.Hatch: return new Spec { length = 4.0f, halfWidth = 0.85f, accel = CarA, decel = CarB, v0Max = 99f, wheelbase = 2.55f };
                case VType.Bicycle: return new Spec { length = 1.85f, halfWidth = 0.32f, accel = 0.8f, decel = 1.8f, v0Max = 4.5f, wheelbase = 1.08f, kei = true, twoWheeler = true };
                case VType.Taxi: return new Spec { length = 4.4f, halfWidth = 0.85f, accel = CarA, decel = CarB, v0Max = 99f, wheelbase = 2.75f };
                case VType.Bus: return new Spec { length = 7.0f, halfWidth = 1.04f, accel = 0.9f, decel = 2.5f, v0Max = 13.9f, wheelbase = 4.1f };
                default: return new Spec { length = 1.75f, halfWidth = 0.35f, accel = 1.8f, decel = CarB, v0Max = 8.3f, wheelbase = 1.18f, kei = true, twoWheeler = true };
            }
        }

        public sealed class Veh
        {
            public int index;
            public bool active;
            public VType type;
            public Spec spec;
            public int seg, next = -1;      // current segment, chosen next segment (-1: none, a dead end)
            public float s, v, a;
            public float v0f = 1f;          // driver's speed factor (0.9-1.05)
            public bool committed;          // may enter `next` (a connector) at the lane end
            public float stopTimer;         // time stopped at a 止まれ line
            public bool stopSignDone;
            public float waitTime;          // time spent waiting at a lane end (tie-break at equal priority)
            public bool holding;            // last step: held by a stop line / lane end (others do not yield to it)
            public int blockCode, blockArg;  // debug: why the last commit failed (1 light/stop sign, 2 conflict, 3 box, 4 level crossing; arg conflict id, 1000+vehicle, -1 oncoming, -2 room)
            public float blockedByPlayer, hornCooldown;
            public bool hornNow;            // set for one step when the horn should sound
            public float parkS = -1f;       // lot to end the trip at (s on the current lane), -1 none
            public bool atDeadEnd, wantsDespawn;
            public float lateral;           // current sideways offset from the lane centre (m, + = left)
            public float swingTarget;       // extra sideways swing when passing a two-wheeler (m, + = left)
            public bool passingPlayer;      // overtaking the riding player: keep the swing and the speed cap until clear (BK-14)
            public int passLane = -1;       // passing what stands at the kerb of this lane (FR-132), -1: nothing
            public float passEnd, passLat;  // the front of the last one standing there (s), the lateral that clears them all
            public bool leaving;            // a ride at a kerb stop about to pull away (doors closing): nobody starts to pass it any more
            public float hardGap;           // this step's travel limit (never closer to a leader / the player)
            public float commitStall;       // time a committed vehicle has stood still before its line
            public int hint;
            public Vector3 pos, fwd;        // world position on the ground and heading (set by Pose)
            public float age;
            public float deadQueue;         // time stood still on a dead-end lane with no way on (TL-31)
            public int prev = -1;           // the segment it came from: the rear axle is still on it at a segment start (-1: none)
            public float kerbS = -1f;       // the road ends for it here: where it pulls over (s on this lane), -1 none (FR-52)
            public bool parked;             // stands there, engine and lamps off
            public float parkedFor;
            public uint rng;
            // level crossing full stop (CR-1): the crossing this vehicle has already stopped at (segment, s) and the time stood there
            public int railDoneSeg = -1;
            public float railDoneS, railTimer;
            // ---- rides (Design/CarRides 6.1): set only through Pin / Unpin
            public bool pinned;
            public readonly int[] route = new int[MaxRoute];
            public readonly float[] routeCum = new float[MaxRoute];   // route metres at the start of route[i]
            public int routeLen, routeIdx;
            public float routeStartS;                                  // s on route[0] where the ride began
            public readonly RideStop[] stops = new RideStop[MaxStops];
            public int stopCount, stopIdx;                             // stopIdx: the next stop not yet reached / left
            public bool atStop, holdAtStop, exitPassed, hazards;
            public float dwellLeft, stopDist = float.MaxValue;         // stopDist: route metres to the next stop (MaxValue: none near)
            public float stuckTime;

            public float Half { get { return spec.length * 0.5f; } }
            /// <summary>Route metres driven since the ride began (0 when not pinned).</summary>
            public float RouteMetres { get { return pinned && routeLen > 0 ? routeCum[routeIdx] + s - routeStartS : 0f; } }
        }

        /// <summary>A stop of a pinned vehicle's route (Design/CarRides 6.1): route index, s on that segment (the vehicle's centre at rest),
        /// pull to the kerb, dwell seconds, held until released, exit = a mark only (never stops).</summary>
        public struct RideStop { public int routeIdx; public float s, dwell; public bool kerb, hold, exit; }

        public readonly IwLaneGraph G;
        public readonly Veh[] V = new Veh[MaxVehicles];
        public Func<int, int, int> Light;            // (signal, group) -> 0 green, 1 amber, 2 red; null = always green
        public Vector3 player;
        public bool hasPlayer;
        public float playerRadius = 0.35f;
        /// <summary>The player's velocity (m/s, world) and mode; with playerHalfLength the bike's rear sits that far behind `player`.</summary>
        public Vector3 playerVel;
        public TlPlayerMode playerMode;
        public float playerHalfLength;
        /// <summary>The ridden vehicle's heading (flat unit vector) or zero: with it the player is a segment of +-playerHalfLength along it
        /// (so a crossing or angled bike's wheels count, not only its centre); zero = a circle at `player` (review R1 #8).</summary>
        public Vector3 playerFwd;
        float gapRiderLat;              // last PlayerGap hit: the player's sideways offset from the lane centre (m, + = left)
        public int ActiveCount { get; private set; }
        public float time;

        readonly int[] segCount, segList, reserve, sharedCount0, sharedCount1;
        readonly float[] sharedWait0, sharedWait1;   // longest wait of a vehicle held at a lane end for each direction of a single-lane corridor
        readonly int[] connInto;                     // per lane: number of vehicles on / committed to connectors that end in it
        readonly float[] segSpeedNext;               // scratch
        uint seed = 12345;

        public IwTrafficSim(IwLaneGraph g)
        {
            G = g;
            int n = g.SegCount;
            segCount = new int[n]; segList = new int[n * MaxPerSeg]; reserve = new int[n]; connInto = new int[n];
            segSpeedNext = new float[n];
            int sh = Mathf.Max(1, g.sharedIds.Length);
            sharedCount0 = new int[sh]; sharedCount1 = new int[sh];
            sharedWait0 = new float[sh]; sharedWait1 = new float[sh];
            for (int i = 0; i < MaxVehicles; i++) V[i] = new Veh { index = i };
            // dead-end lanes: no way on and no exit portal (the closed crossing at P6), and lanes whose every way on is dead
            deadEnd = new bool[n];
            for (int i = 0; i < n; i++)
            {
                var sg = g.segs[i];
                if (sg.connector || WaysOn(sg) > 0) continue;
                bool exit = false;
                for (int p = 0; p < g.portals.Length; p++) if (g.portals[p].seg == i && g.portals[p].kind == TlPortalKind.Sink) exit = true;
                deadEnd[i] = !exit;
            }
            for (bool changed = true; changed;)
            {
                changed = false;
                for (int i = 0; i < n; i++)
                {
                    var sg = g.segs[i];
                    if (deadEnd[i] || sg.connector || WaysOn(sg) == 0) continue;
                    bool all = true;
                    for (int j = 0; j < sg.next.Length; j++) { var c = g.segs[sg.next[j]]; if (c.turn != TlTurn.Round && (c.next.Length == 0 || !deadEnd[c.next[0]])) all = false; }
                    if (all) { deadEnd[i] = true; changed = true; }
                }
            }
            carTrap = new bool[n];
            for (bool changed = true; changed;)
            {
                changed = false;
                for (int i = 0; i < n; i++)
                {
                    var sg = g.segs[i];
                    if (carTrap[i] || sg.connector || sg.box == TlBox.Kei || deadEnd[i]) continue;
                    bool sink = false;
                    for (int p = 0; p < g.portals.Length; p++) if (g.portals[p].seg == i && g.portals[p].kind == TlPortalKind.Sink) sink = true;
                    if (sink) continue;
                    bool way = false;
                    for (int j = 0; j < sg.next.Length; j++)
                    {
                        var c = g.segs[sg.next[j]];
                        if (c.box == TlBox.Kei || c.next.Length == 0) continue;
                        var t = g.segs[c.next[0]];
                        if (t.box != TlBox.Kei && !carTrap[c.next[0]]) { way = true; break; }
                    }
                    if (!way) { carTrap[i] = true; changed = true; }
                }
            }
            // dead-end lanes with a lot somewhere along them (a trip can end there); the others only lead to the closure (TL-31)
            deadLot = new bool[n];
            for (int p = 0; p < g.portals.Length; p++) if (g.portals[p].kind == TlPortalKind.Lot && g.portals[p].seg >= 0 && g.portals[p].seg < n) deadLot[g.portals[p].seg] = true;
            for (bool changed = true; changed;)
            {
                changed = false;
                for (int i = 0; i < n; i++)
                {
                    var sg = g.segs[i];
                    if (!deadEnd[i] || deadLot[i] || sg.connector) continue;
                    for (int j = 0; j < sg.next.Length; j++) { var c = g.segs[sg.next[j]]; if (c.next.Length > 0 && deadLot[c.next[0]]) { deadLot[i] = true; changed = true; break; } }
                }
            }
            // where can a vehicle of each size drive out of town, and how many lots lie on its way where it cannot (FR-52)
            sink = new bool[n];
            for (int p = 0; p < g.portals.Length; p++) if (g.portals[p].kind == TlPortalKind.Sink && g.portals[p].seg >= 0 && g.portals[p].seg < n) sink[g.portals[p].seg] = true;
            leavesKei = Leaving(false); leavesFull = Leaving(true);
            lotsKei = LotsOnTheWay(false, leavesKei); lotsFull = LotsOnTheWay(true, leavesFull);
        }

        /// <summary>Connectors leaving a lane, turn-rounds not counted (deadEnd, carTrap and deadLot describe the roads, not who can turn round).</summary>
        int WaysOn(TlSeg sg) { int c = 0; for (int j = 0; j < sg.next.Length; j++) if (G.segs[sg.next[j]].turn != TlTurn.Round) c++; return c; }

        bool WayFits(int conn, bool full)
        {
            var c = G.segs[conn];
            return c.next.Length > 0 && !(full && (c.box == TlBox.Kei || G.segs[c.next[0]].box == TlBox.Kei));
        }

        /// <summary>Per lane: some way leads from it out of the town (to an exit portal).</summary>
        bool[] Leaving(bool full)
        {
            int n = G.SegCount; var r = new bool[n];
            for (bool changed = true; changed;)
            {
                changed = false;
                for (int i = 0; i < n; i++)
                {
                    var sg = G.segs[i];
                    if (r[i] || sg.connector || (full && sg.box == TlBox.Kei)) continue;
                    bool ok = sink[i];
                    for (int j = 0; j < sg.next.Length && !ok; j++) ok = WayFits(sg.next[j], full) && r[G.segs[sg.next[j]].next[0]];
                    if (ok) { r[i] = true; changed = true; }
                }
            }
            return r;
        }

        /// <summary>Per lane a vehicle cannot leave the town from: the most lots on a way on, after this lane. Lanes that only lead to the
        /// closure do not count: a trip ends before them.</summary>
        int[] LotsOnTheWay(bool full, bool[] leaves)
        {
            int n = G.SegCount; var r = new int[n];
            for (int pass = 0; pass < 12; pass++)                          // the longest way has fewer lanes; also ends on a loop
                for (int i = 0; i < n; i++)
                {
                    var sg = G.segs[i];
                    if (sg.connector || leaves[i]) continue;
                    int best = 0;
                    for (int j = 0; j < sg.next.Length; j++)
                    {
                        if (!WayFits(sg.next[j], full)) continue;
                        int t = G.segs[sg.next[j]].next[0];
                        if (!Closing(t)) best = Mathf.Max(best, r[t] + LotsOn(t, 0f));
                    }
                    r[i] = Mathf.Min(best, 99);
                }
            return r;
        }

        /// <summary>The lane ends at the closure: a dead end with no way on but a turn-round.</summary>
        bool Closing(int k) { return deadEnd[k] && WaysOn(G.segs[k]) == 0; }

        int LotsOn(int k, float from)
        {
            int c = 0;
            for (int i = 0; i < G.portals.Length; i++) if (G.portals[i].kind == TlPortalKind.Lot && G.portals[i].seg == k && G.portals[i].s >= from) c++;
            return c;
        }

        /// <summary>Can a vehicle of type t drive out of the town from lane k? (False: its trip must end in a lot, FR-52.)</summary>
        public bool CanLeave(int k, VType t) { return DefaultSpec(t).kei ? leavesKei[k] : leavesFull[k]; }

        /// <summary>May ordinary traffic of type t appear at s on lane k: it can drive out of the town from there, or a lot lies ahead on its
        /// way before the closure (FR-52). Rides ask BadRideStart, taxi stops Unleavable.</summary>
        public bool CanStart(int k, float s, VType t)
        {
            if (CanLeave(k, t)) return true;
            return !Closing(k) && LotsOn(k, s + ParkLook) + (DefaultSpec(t).kei ? lotsKei : lotsFull)[k] > 0;
        }

        /// <summary>Full-size cars at a time on the lanes they were kept off before (the eastbound corridor, TL-31), so it never fills with them;
        /// and how many of one direction may be past their trip's end because the player watches them, before no more follow.</summary>
        public const int MaxFullOnTraps = 4, MaxOverdue = 1;

        /// <summary>Room for one more full-size car on lane k (FR-52)?</summary>
        public bool RoomForFull(int k)
        {
            int c = 0;
            for (int i = 0; i < MaxVehicles; i++) { var f = V[i]; if (f.active && !f.pinned && !f.spec.kei && carTrap[f.seg]) c++; }
            return (!carTrap[k] || c < MaxFullOnTraps) && !Overdue(k);
        }

        /// <summary>MaxOverdue full-size cars or more of lane k's direction (toward the closure, or toward the kei-only exit) have ended their
        /// trip in view of the player and are still about.</summary>
        bool Overdue(int k)
        {
            int c = 0;
            for (int i = 0; i < MaxVehicles; i++) { var f = V[i]; if (f.active && !f.pinned && !f.spec.kei && f.wantsDespawn && carTrap[f.seg] == carTrap[k]) c++; }
            return c >= MaxOverdue;
        }
        readonly bool[] sink, leavesKei, leavesFull;
        readonly int[] lotsKei, lotsFull;
        /// <summary>A lot this close ahead is too near to turn in.</summary>
        public const float ParkLook = 5f;

        /// <summary>Lanes a full-size car (minivan, hatchback) cannot leave: every way on is a narrow kei lane, or leads only to such
        /// lanes, and there is no exit there (TL-31: cars queued at their end for good).</summary>
        readonly bool[] carTrap;
        /// <summary>No vehicle starts on a lane that only leads to the closure; no full-size car on a lane it could not leave (TL-31).</summary>
        public bool BadStart(int seg, VType t) { return (deadEnd[seg] && !deadLot[seg]) || (!DefaultSpec(t).kei && carTrap[seg]); }
        /// <summary>Is lane `seg` a car trap (a full-size car cannot leave it, TL-31)? False for a bad index. Transit review R1 #2: the taxi
        /// never stops for a fare on such a lane.</summary>
        public bool CarTrap(int seg) { return seg >= 0 && seg < carTrap.Length && carTrap[seg]; }
        /// <summary>Could a vehicle of type t standing on lane `seg` never drive on to the rest of the town (a car trap for a full-size car,
        /// or a dead end that only leads to the closure)? The taxi's kerb spots skip such lanes (transit review R1 #2).</summary>
        public bool Unleavable(int seg, VType t) { return seg < 0 || seg >= carTrap.Length || BadStart(seg, t); }
        /// <summary>BadStart for a ride (IwTrafficSystem.RequestRide): a ride whose owner removes the vehicle itself after its last stop
        /// (IwRideRequest.ownerRemoves, the community bus) may start on a car-trap lane; never on a lane that only leads to the closure.</summary>
        public bool BadRideStart(int seg, VType t, bool ownerRemoves) { return ownerRemoves ? deadEnd[seg] && !deadLot[seg] : BadStart(seg, t); }

        /// <summary>Dead-end lanes that have a lot along them or beyond (TL-31).</summary>
        readonly bool[] deadLot;
        /// <summary>Route weight of a lane that only leads to the closure, with no lot to end the trip in (TL-31: nearly never; a queue
        /// built up there and held half the town's cars).</summary>
        public const float ClosureOnlyWeight = 0.002f;
        /// <summary>A vehicle queued on a dead-end lane with no way on gives up after this many seconds standing (turns into a driveway:
        /// it ends its trip and is removed when out of sight, TL-31).</summary>
        public const float DeadQueueGiveUp = 8f;

        /// <summary>Lanes that only lead to a closed road (trips there end in a lot or wait at the closure).</summary>
        public readonly bool[] deadEnd;
        public const float DeadEndWeight = 0.15f;

        // ------------------------------------------------------------------------------------------------ random (no allocation)
        public uint NextRand() { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return seed; }
        public float Rand01() { return (NextRand() & 0xFFFFFF) / 16777216f; }
        public void Seed(uint s) { seed = s == 0 ? 1u : s; }

        // ------------------------------------------------------------------------------------------------ spawn / despawn
        public static bool Fits(VType t, TlBox box) { return box != TlBox.Kei || DefaultSpec(t).kei; }

        /// <summary>Activates a vehicle of type t at s on segment k (a lane). Returns null when the vehicles are used up or the place is
        /// taken (within `gap` m of another vehicle on the same lane, or a shared carriageway with oncoming traffic).</summary>
        public Veh Spawn(VType t, int k, float s, float v, float gap = 10f)
        {
            if (k < 0 || k >= G.SegCount) return null;
            var g = G.segs[k];
            if (g.connector || !Fits(t, g.box)) return null;
            if (!PlaceFree(k, s, gap)) return null;
            if (g.shared >= 0 && (OncomingOnShared(g.shared, g.dir) || OtherEndsTurn(g.shared, g.dir, 0f))) return null;
            Veh f = null;
            for (int i = 0; i < MaxVehicles; i++) if (!V[i].active) { f = V[i]; break; }
            if (f == null) return null;
            f.active = true; f.type = t; f.spec = SpecOf(t); f.seg = k; f.s = Mathf.Clamp(s, 0f, g.length); f.v = Mathf.Max(0f, v); f.a = 0f;
            f.v0f = 0.9f + 0.15f * Rand01();
            f.committed = false; f.commitStall = 0f; f.stopTimer = 0f; f.stopSignDone = false; f.waitTime = 0f; f.holding = false;
            f.blockedByPlayer = 0f; f.hornCooldown = 0f; f.hornNow = false; f.parkS = -1f; f.atDeadEnd = false; f.wantsDespawn = false; f.deadQueue = 0f;
            f.swingTarget = 0f; f.passingPlayer = false; f.passLane = -1; f.hint = 0; f.age = 0f; f.rng = NextRand();
            f.prev = -1; ClearKerb(f);
            f.railDoneSeg = -1; f.railTimer = 0f;
            ClearRide(f);
            f.lateral = TargetLateral(f);
            f.next = ChooseNext(f, k);
            PickPark(f);
            Pose(f);
            ActiveCount++;
            Rebuild();
            return f;
        }

        public void Despawn(Veh f)
        {
            if (f == null || !f.active) return;
            f.active = false; ActiveCount--;
            ClearRide(f);
        }

        static void ClearKerb(Veh f) { f.kerbS = -1f; f.parked = false; f.parkedFor = 0f; }

        // ------------------------------------------------------------------------------------------------ rides (Design/CarRides 6.1)
        static void ClearRide(Veh f)
        {
            f.pinned = false; f.routeLen = 0; f.routeIdx = 0; f.routeStartS = 0f; f.stopCount = 0; f.stopIdx = 0;
            f.atStop = false; f.holdAtStop = false; f.leaving = false; f.exitPassed = false; f.hazards = false; f.dwellLeft = 0f; f.stopDist = float.MaxValue; f.stuckTime = 0f;
        }

        /// <summary>Pins a vehicle to a route (segments in driving order; route[0] must be the vehicle's segment) with up to MaxStops stops
        /// (route index ascending). It is never removed while pinned. Returns false (and changes nothing) for a bad route.</summary>
        public bool Pin(Veh f, int[] route, int routeLen, RideStop[] stops, int stopCount)
        {
            if (f == null || !f.active || route == null || routeLen < 1 || routeLen > MaxRoute || route[0] != f.seg) return false;
            for (int i = 1; i < routeLen; i++)
            {
                var a = G.segs[route[i - 1]]; bool ok = false;
                for (int j = 0; j < a.next.Length; j++) if (a.next[j] == route[i]) ok = true;
                if (!ok) return false;                                              // not connected
            }
            stopCount = Mathf.Clamp(stopCount, 0, MaxStops);
            ClearRide(f);
            f.pinned = true;
            Array.Copy(route, f.route, routeLen); f.routeLen = routeLen; f.routeIdx = 0; f.routeStartS = f.s;
            float cum = 0f;
            for (int i = 0; i < routeLen; i++) { f.routeCum[i] = cum; cum += G.segs[route[i]].length; }
            for (int i = 0; i < stopCount; i++) f.stops[i] = stops[i];
            f.stopCount = stopCount;
            f.parkS = -1f; f.wantsDespawn = false; f.atDeadEnd = false; f.deadQueue = 0f; f.passingPlayer = false; f.passLane = -1; f.swingTarget = 0f; ClearKerb(f);
            // a vehicle already committed to another connector gives it back (the route decides now)
            int nx = ChooseNext(f, f.seg);
            if (nx != f.next) { f.committed = false; f.commitStall = 0f; f.next = nx; }
            Rebuild();
            return true;
        }

        /// <summary>Ends the ride: the vehicle drives on as ordinary traffic (random turns, trip ends, may be removed again).</summary>
        public void Unpin(Veh f)
        {
            if (f == null || !f.pinned) return;
            ClearRide(f);
            if (!G.segs[f.seg].connector || f.next < 0) { f.committed = false; f.next = ChooseNext(f, f.seg); }
            f.age = 0f;
        }

        /// <summary>Total length of the pinned route from where the ride began to its last stop (or the route end).</summary>
        public float RouteLength(Veh f)
        {
            if (f == null || !f.pinned || f.routeLen == 0) return 0f;
            if (f.stopCount > 0) { var st = f.stops[f.stopCount - 1]; return f.routeCum[st.routeIdx] + st.s - f.routeStartS; }
            return f.routeCum[f.routeLen - 1] + G.segs[f.route[f.routeLen - 1]].length - f.routeStartS;
        }

        /// <summary>Route metres of stop i measured like Veh.RouteMetres.</summary>
        public float StopMetres(Veh f, int i) { var st = f.stops[i]; return f.routeCum[st.routeIdx] + st.s - f.routeStartS; }

        /// <summary>Puts a pinned vehicle at stop i at once (a fade covers it, CR-9): on the stop's segment at its point, standing; stops
        /// before i count as done. Returns false when i is out of range.</summary>
        public bool JumpToStop(Veh f, int i)
        {
            if (f == null || !f.pinned || i < 0 || i >= f.stopCount) return false;
            var st = f.stops[i];
            f.routeIdx = st.routeIdx; f.seg = f.route[st.routeIdx]; f.s = Mathf.Clamp(st.s, 0f, G.segs[f.seg].length);
            f.v = 0f; f.a = 0f; f.hint = 0; f.committed = false; f.commitStall = 0f; f.stopSignDone = false; f.stopTimer = 0f; f.waitTime = 0f;
            f.railDoneSeg = -1; f.railTimer = 0f; f.prev = -1; f.passLane = -1; ClearKerb(f);
            f.stopIdx = i; f.atStop = false; f.exitPassed = false; f.stuckTime = 0f;
            while (f.stopIdx < f.stopCount && f.stops[f.stopIdx].exit && StopMetres(f, f.stopIdx) <= f.RouteMetres) f.stopIdx++;
            f.next = ChooseNext(f, f.seg);
            f.lateral = st.kerb && !st.exit ? KerbOffset(f) : 0f;
            Pose(f);
            Rebuild();
            return true;
        }

        /// <summary>Moves a pinned vehicle back along its current segment by `metres` (no further than the segment start), e.g. off
        /// the player after a jump (review CR-R1 #2).</summary>
        public void BackOff(Veh f, float metres)
        {
            if (f == null || !f.active) return;
            f.s = Mathf.Max(0f, f.s - metres); f.v = 0f; f.atStop = false;
            Pose(f); Rebuild();
        }

        public float KerbOffset(Veh f) { return G.segs[f.seg].box == TlBox.Car ? KerbOffsetCar : KerbOffsetKei; }

        /// <summary>Route metres from the vehicle's centre to stop i (negative: passed); MaxValue when farther than `limit`.</summary>
        float DistToStop(Veh f, int i, float limit)
        {
            var st = f.stops[i];
            if (st.routeIdx < f.routeIdx) return -1f;
            float d = (f.routeCum[st.routeIdx] + st.s) - (f.routeCum[f.routeIdx] + f.s);
            return d > limit ? float.MaxValue : d;
        }

        /// <summary>The next stop that is not an exit mark (index), or -1 when none is left.</summary>
        public int NextRealStop(Veh f)
        {
            for (int i = f.stopIdx; i < f.stopCount; i++) if (!f.stops[i].exit) return i;
            return -1;
        }

        /// <summary>A pinned vehicle's next real stop lies ahead on the segment it is on: it must not take the junction at the lane end
        /// (it would hold the connector for the whole stop; review of R1, test agent #1).</summary>
        bool StopAheadOnSeg(Veh f)
        {
            int j = NextRealStop(f);
            return j >= 0 && f.stops[j].routeIdx == f.routeIdx;
        }

        /// <summary>True when no real stop (not an exit mark) comes after stop j: the car waits there for the player.</summary>
        bool LastRealStop(Veh f, int j) { for (int k = j + 1; k < f.stopCount; k++) if (!f.stops[k].exit) return false; return true; }

        /// <summary>Stop logic of a pinned vehicle for this step: the gap to its next stop (as a stopped leader) and the stop's state.</summary>
        void RideStopStep(Veh f, float dt, ref float gap, ref float vl, ref float hard, ref bool stopObstacle)
        {
            f.hazards = false;
            float gap0 = gap, vl0 = vl, hard0 = hard; bool so0 = stopObstacle;
            // exit marks: passed = tell the game once (the system reads the passed indices and clears exitPassed)
            while (f.stopIdx < f.stopCount && f.stops[f.stopIdx].exit)
            {
                float de = DistToStop(f, f.stopIdx, StopLook);
                if (de == float.MaxValue || de > 0f) break;
                f.exitPassed = true; f.stopIdx++;
            }
            // brake for the next real stop, looking past exit marks still ahead (test agent #2)
            int j = NextRealStop(f);
            if (j < 0) { f.stopDist = float.MaxValue; return; }    // past the last stop (or none): hold at the route end
            var st = f.stops[j];
            float d = DistToStop(f, j, StopLook);
            f.stopDist = d;
            if (d == float.MaxValue) return;
            bool last = LastRealStop(f, j);      // review CR-R1 #4: exit marks after it do not make it a passing stop
            if (f.atStop)
            {
                f.v = 0f; f.hazards = true;
                gap = 0f; vl = 0f; hard = 0f; stopObstacle = true;
                if (f.dwellLeft > 0f) f.dwellLeft -= dt;
                if (f.dwellLeft <= 0f && !f.holdAtStop && !last)
                {
                    f.atStop = false; f.leaving = false; f.stopIdx = j + 1; f.hazards = false;
                    gap = gap0; vl = vl0; hard = hard0; stopObstacle = so0;   // the other constraints of this step stay (test agent #3)
                }
                return;
            }
            if (st.kerb && d < KerbApproach) f.hazards = true;
            // a stopped leader at the stop point: IDM with s0 = 1 m for stop obstacles, so the obstacle sits 1 m beyond the point
            float g = Mathf.Max(0f, d) + 1.0f;
            if (g < gap) { gap = g; vl = 0f; stopObstacle = true; }
            hard = Mathf.Min(hard, Mathf.Max(0f, d));
            // review CR-R1 #2: the player standing on the lane at the stop (e.g. waiting at the pick-up) keeps the car short of the
            // point; it counts as arrived once it has come to rest behind them, within PlayerStopAccept m of the point
            bool playerAtStop = hasPlayer && f.v < 0.5f && d < PlayerStopAccept && PlayerGap(f) <= Mathf.Max(0f, d - f.Half) + 2.5f;
            if ((d < 0.35f || playerAtStop) && f.v < 0.5f)
            {
                // exit marks at (or just before) the stop point count as passed now
                while (f.stopIdx < j) { if (f.stops[f.stopIdx].exit) f.exitPassed = true; f.stopIdx++; }
                f.v = 0f; f.atStop = true; f.dwellLeft = st.dwell; f.holdAtStop = st.hold; f.hazards = true; f.stuckTime = 0f;
            }
        }

        public void Clear() { for (int i = 0; i < MaxVehicles; i++) V[i].active = false; ActiveCount = 0; Rebuild(); }

        /// <summary>Per-type sizes; IwTrafficSystem replaces them with the model's measured length / width.</summary>
        public readonly Spec[] specs = new Spec[TypeCount];
        bool specsSet;
        Spec SpecOf(VType t)
        {
            if (!specsSet) { for (int i = 0; i < TypeCount; i++) specs[i] = DefaultSpec((VType)i); specsSet = true; }
            return specs[(int)t];
        }
        public void SetSpec(VType t, float length, float halfWidth, float wheelbase)
        {
            SpecOf(t);
            var s = specs[(int)t]; s.length = length; s.halfWidth = halfWidth; s.wheelbase = wheelbase; specs[(int)t] = s;
        }

        public bool PlaceFree(int k, float s, float gap)
        {
            int c = segCount[k];
            for (int i = 0; i < c; i++) { var w = V[segList[k * MaxPerSeg + i]]; if (w.active && Mathf.Abs(w.s - s) < gap) return false; }
            return true;
        }

        bool OncomingOnShared(int shared, int dir) { return dir == 0 ? sharedCount1[shared] > 0 : sharedCount0[shared] > 0; }
        /// <summary>Single-lane corridors take turns: once someone has waited ShareTurn s to enter from the other end (and longer
        /// than `myWait`), nobody new enters from this end until they are through.</summary>
        bool OtherEndsTurn(int shared, int dir, float myWait)
        {
            float other = dir == 0 ? sharedWait1[shared] : sharedWait0[shared];
            return other > ShareTurn && other > myWait;
        }
        public const float ShareTurn = 6f;

        int ChooseNext(Veh f, int k)
        {
            var g = G.segs[k];
            if (f.pinned && f.routeLen > 0)
            {
                // the planned route: find k from the current route index on (a route may pass a segment twice)
                for (int i = f.routeIdx; i < f.routeLen; i++)
                    if (f.route[i] == k) { f.routeIdx = i; return i + 1 < f.routeLen ? f.route[i + 1] : -1; }
                return -1;
            }
            if (g.next.Length == 0) return -1;
            if (g.connector) return g.next[0];
            float sum = 0f;
            bool full = !DefaultSpec(f.type).kei;
            for (int i = 0; i < g.next.Length; i++) if (NextFits(f.type, g.next[i])) sum += Weight(g, g.next[i], full);
            if (sum <= 0f) return -1;
            float x = Rand01() * sum;
            int last = -1;
            for (int i = 0; i < g.next.Length; i++)
            {
                if (!NextFits(f.type, g.next[i])) continue;
                last = g.next[i];
                x -= Weight(g, g.next[i], full);
                if (x < 0f) return g.next[i];
            }
            return last;
        }

        // a full-size car avoids lanes it could not leave again (TL-31)
        float Weight(TlSeg from, int conn, bool full)
        {
            int t = G.segs[conn].next[0];
            float w = !full && leavesKei[t] && deadEnd[t] ? TurnRoundWeight : RouteWeight(from, conn);
            if (Jammed(t)) w *= JamWeight;
            return full && carTrap[t] ? w * ClosureOnlyWeight : w;
        }

        /// <summary>JamSize vehicles stand on the closed road this lane is, or on every one it leads to (somebody stands in their turning
        /// circle): drivers see the line and take another way, so it does not grow (FR-50). Ends always: a dead end only leads to dead ends.</summary>
        public bool Jammed(int seg)
        {
            if (!deadEnd[seg]) return false;
            var g = G.segs[seg];
            if (WaysOn(g) > 0)                                                // cars standing here wait for a light, not for the closure
            {
                for (int i = 0; i < g.next.Length; i++) { var c = G.segs[g.next[i]]; if (c.turn != TlTurn.Round && !Jammed(c.next[0])) return false; }
                return true;
            }
            int n = 0;
            for (int i = 0; i < segCount[seg]; i++) { var w = V[segList[seg * MaxPerSeg + i]]; if (w.active && w.seg == seg && !w.parked && w.v < 0.5f) n++; }
            return n >= JamSize;
        }
        public const int JamSize = 2;
        const float JamWeight = 0.01f;

        /// <summary>Route choice weight of a connector: dead ends and single-lane back lanes are taken less often (through
        /// traffic stays on the main roads, as it does in a real town).</summary>
        float RouteWeight(TlSeg from, int conn)
        {
            int t = G.segs[conn].next[0];
            if (deadEnd[t]) return deadLot[t] ? DeadEndWeight : ClosureOnlyWeight;
            var tg = G.segs[t];
            if (tg.shared >= 0 && tg.shared != from.shared) return SharedLaneWeight;
            return 1f;
        }
        public const float SharedLaneWeight = 0.3f;
        /// <summary>How likely a vehicle starts on a lane, against 1 on a through road: quiet back lanes and the road to the closed crossing
        /// carry little traffic (as in RouteWeight).</summary>
        public float StartWeight(int seg) { return deadEnd[seg] ? DeadEndWeight : G.segs[seg].shared >= 0 ? SharedLaneWeight : 1f; }
        /// <summary>Weight of the road to the closed crossing for those that turn round there (kei cars, two-wheelers; FR-50).</summary>
        public const float TurnRoundWeight = 0.3f;
        public const float NoPassBeforeEnd = 12f;

        bool NextFits(VType t, int conn)
        {
            var c = G.segs[conn];
            if (!Fits(t, c.box)) return false;
            return c.next.Length > 0 && Fits(t, G.segs[c.next[0]].box);
        }

        // ------------------------------------------------------------------------------------------------ occupancy
        void Rebuild()
        {
            Array.Clear(segCount, 0, segCount.Length);
            Array.Clear(reserve, 0, reserve.Length);
            Array.Clear(connInto, 0, connInto.Length);
            Array.Clear(sharedCount0, 0, sharedCount0.Length);
            Array.Clear(sharedCount1, 0, sharedCount1.Length);
            Array.Clear(sharedWait0, 0, sharedWait0.Length);
            Array.Clear(sharedWait1, 0, sharedWait1.Length);
            for (int i = 0; i < MaxVehicles; i++)
            {
                var f = V[i];
                if (!f.active) continue;
                if (f.holding && !f.committed && f.next >= 0)
                {
                    var cn = G.segs[f.next];
                    if (cn.next.Length > 0)
                    {
                        var tg = G.segs[cn.next[0]];
                        if (tg.shared >= 0 && G.segs[f.seg].shared != tg.shared)
                        {
                            if (tg.dir == 0) { if (f.waitTime > sharedWait0[tg.shared]) sharedWait0[tg.shared] = f.waitTime; }
                            else if (f.waitTime > sharedWait1[tg.shared]) sharedWait1[tg.shared] = f.waitTime;
                        }
                    }
                }
                int k = f.seg;
                if (segCount[k] < MaxPerSeg) segList[k * MaxPerSeg + segCount[k]++] = i;
                var g = G.segs[k];
                if (g.connector)
                {
                    reserve[k]++;
                    if (g.next.Length > 0) connInto[g.next[0]]++;
                    // a vehicle on a connector into a shared lane already counts for that lane's direction
                    if (g.next.Length > 0) CountShared(G.segs[g.next[0]], 1);
                }
                else CountShared(g, 1);
                if (f.committed && f.next >= 0)
                {
                    reserve[f.next]++;
                    var c = G.segs[f.next];
                    if (c.next.Length > 0) { connInto[c.next[0]]++; CountShared(G.segs[c.next[0]], 1); }
                }
            }
        }

        void CountShared(TlSeg g, int d)
        {
            if (g.shared < 0) return;
            if (g.dir == 0) sharedCount0[g.shared] += d; else sharedCount1[g.shared] += d;
        }

        // ------------------------------------------------------------------------------------------------ step
        public void Step(float dt)
        {
            if (dt <= 0f) return;
            time += dt;
            Rebuild();
            for (int i = 0; i < MaxVehicles; i++) if (V[i].active) Accel(V[i], dt);
            for (int i = 0; i < MaxVehicles; i++) if (V[i].active) Move(V[i], dt);
            for (int i = 0; i < MaxVehicles; i++) if (V[i].active) Pose(V[i]);
        }

        void Accel(Veh f, float dt)
        {
            var g = G.segs[f.seg];
            f.age += dt;
            f.hornNow = false;
            f.swingTarget = 0f;
            if (f.hornCooldown > 0f) f.hornCooldown -= dt;
            if (f.parked) { f.parkedFor += dt; f.v = 0f; f.a = 0f; f.hardGap = 0f; f.holding = false; f.blockedByPlayer = 0f; return; }
            float v0 = Mathf.Min(g.speed, f.spec.v0Max) * f.v0f;
            // curve / slower segment ahead
            float toEnd = g.length - f.s;
            if (f.next >= 0)
            {
                var c = G.segs[f.next];
                float vn = Mathf.Min(c.speed, f.spec.v0Max);
                if (vn < v0) v0 = Mathf.Min(v0, Mathf.Sqrt(vn * vn + 2f * CurveDecel * Mathf.Max(0f, toEnd)));
            }
            float gap = float.MaxValue, vl = 0f, hard = float.MaxValue;
            bool stopObstacle = false;
            // 0. a car alongside a two-wheeler on a wide lane swings out (passing)
            if (!f.spec.twoWheeler && g.box == TlBox.Car && !g.connector)
            {
                int c0 = segCount[f.seg];
                for (int i = 0; i < c0; i++)
                {
                    var w = V[segList[f.seg * MaxPerSeg + i]];
                    if (w.active && w.spec.twoWheeler && Mathf.Abs(w.s - f.s) < f.Half + w.Half + 5f && !WaitsBehind(f, w)) { f.swingTarget = -0.5f; break; }
                }
            }
            // 0b. round a car parked at the kerb where the road ends for it (FR-52), slowly
            if (!g.connector)
            {
                int c0 = segCount[f.seg];
                for (int i = 0; i < c0; i++)
                {
                    var w = V[segList[f.seg * MaxPerSeg + i]];
                    if (w == f || !w.active || !w.parked || !HasWayOn(f)) continue;
                    float d = w.s - f.s, both = f.Half + w.Half;
                    if (d < -both - 1f || d > both + ParkedLook) continue;
                    f.swingTarget = Mathf.Min(f.swingTarget, ParkedClear(f, w) - TargetLateral(f));
                    v0 = Mathf.Min(v0, ParkedPassSpeed);
                }
            }
            // 0c. round a ride that stands at the kerb, while the other side is free (FR-132)
            PassStanding(f, ref v0);
            // 1. vehicles ahead (this segment and the next two)
            FindLeader(f, ref gap, ref vl, ref hard);
            // 2. stop lines / lane end
            f.holding = false;
            if (!g.connector)
            {
                float lineGap = StopLine(f, g, dt);
                if (lineGap < float.MaxValue)
                {
                    f.holding = true;
                    float lg = lineGap - f.Half;                                  // front bumper to the line
                    if (lg < gap) { gap = lg; vl = 0f; stopObstacle = true; }
                    hard = Mathf.Min(hard, lg);
                    if (lg < 1.5f && f.v < 0.4f) { f.v = 0f; }                     // come to rest at the line (no crawling)
                }
            }
            // 2b. a pinned vehicle's ride stops (Design/CarRides 6.1)
            if (f.pinned) RideStopStep(f, dt, ref gap, ref vl, ref hard, ref stopObstacle);
            // 3. the player
            if (hasPlayer)
            {
                float pvl;
                float pg = PlayerGap(f, out pvl);
                if (pg < float.MaxValue)
                {
                    if (pg < gap) { gap = pg; vl = pvl; stopObstacle = false; }
                    hard = Mathf.Min(hard, pg + pvl * dt);
                    // a slow rider ahead on a wide lane: pass like an AI two-wheeler, only where it is safe (BK-6, BK-14)
                    if (pvl > 0f && !f.pinned && !f.spec.twoWheeler && g.box == TlBox.Car && !g.connector && pvl < v0 - 1f
                        && gapRiderLat >= Mathf.Max(PassRiderLat, f.spec.halfWidth + playerRadius + 0.35f + PassSwing + 0.05f)   // the swing must clear them (R2 #4)
                        && toEnd > f.Half + PassEndClear && !Oncoming(f, PassOncoming))
                        f.passingPlayer = true;
                    bool riderStands = playerMode == TlPlayerMode.Walking || new Vector2(playerVel.x, playerVel.z).sqrMagnitude < MovingLeaderMin * MovingLeaderMin;
                    if (f.v < 0.5f && riderStands) f.blockedByPlayer += dt; else if (!riderStands) f.blockedByPlayer = 0f;
                    if (f.pinned && (f.atStop || f.stopDist < PlayerStopAccept)) f.blockedByPlayer = 0f;   // no horn at its own passenger
                    if (f.blockedByPlayer > HornAfter && f.hornCooldown <= 0f) { f.hornNow = true; f.hornCooldown = HornCooldown; f.blockedByPlayer = 0f; }
                }
                else f.blockedByPlayer = 0f;
                // overtaking the rider: swing out and pass no faster than rider + 3 m/s until the car is clear ahead
                if (f.passingPlayer)
                {
                    float along = 0f, side = 0f;
                    bool near = playerMode != TlPlayerMode.Walking && RiderRelative(f, out along, out side)
                                && along > -(f.Half + 2.5f) && along < f.Half + 12f && Mathf.Abs(side) < 3f;
                    if (near && along > f.Half && Oncoming(f, PassOncoming)) near = false;   // still behind and something comes: give up the pass (R2 #4)
                    if (near && !g.connector)
                    {
                        f.swingTarget = PassSwing;
                        float rs = Mathf.Sqrt(playerVel.x * playerVel.x + playerVel.z * playerVel.z);
                        v0 = Mathf.Min(v0, rs + PassSpeedMargin);
                    }
                    else f.passingPlayer = false;
                }
            }
            else f.passingPlayer = false;
            // IDM
            float a = f.spec.accel, b = f.spec.decel;
            float free = 1f - Pow4(f.v / Mathf.Max(0.1f, v0));
            float acc;
            if (gap < float.MaxValue)
            {
                float s0 = stopObstacle ? 1.0f : (f.spec.twoWheeler ? 1.0f : CarS0);
                float sStar = s0 + Mathf.Max(0f, f.v * CarT + f.v * (f.v - vl) / (2f * Mathf.Sqrt(a * b)));
                float sg = Mathf.Max(0.05f, gap);
                acc = a * (free - (sStar / sg) * (sStar / sg));
            }
            else acc = a * free;
            if (f.v > v0 + 0.5f) acc = Mathf.Min(acc, -CurveDecel);
            f.a = Mathf.Clamp(acc, -MaxDecel, a);
            f.hardGap = hard;
            if (f.v < 0.1f && !f.atStop && BeingPassed(f)) { f.hardGap = 0f; f.swingTarget = f.lateral - TargetLateral(f); }      // it pulls away from the kerb when those beside it are through (FR-132)
        }

        static float Pow4(float x) { float y = x * x; return y * y; }

        void Move(Veh f, float dt)
        {
            if (f.parked) return;
            float v = Mathf.Max(0f, f.v + f.a * dt);
            float ds = Mathf.Max(0f, (f.v + v) * 0.5f * dt);
            if (ds > f.hardGap) { ds = Mathf.Max(0f, f.hardGap); v = Mathf.Min(v, ds / dt); }
            f.v = v;
            if (v < 0.05f && f.hardGap < 0.05f) f.v = 0f;
            if (f.next < 0 && !f.pinned && !f.wantsDespawn && f.v < 0.1f && f.blockedByPlayer <= 0f)
            {
                f.deadQueue += dt;
                if (f.deadQueue > DeadQueueGiveUp) { f.atDeadEnd = true; f.wantsDespawn = true; }
            }
            else f.deadQueue = 0f;
            float s = f.s + ds;
            // lateral easing toward its target
            float tl = TargetLateral(f) + (f.atStop ? 0f : f.swingTarget);      // at its stop it stays at the kerb, whoever rides by
            f.lateral = Mathf.MoveTowards(f.lateral, tl, Mathf.Min(0.8f, 0.1f + 0.3f * v) * dt);     // nobody slides sideways while standing
            var g = G.segs[f.seg];
            if (!f.pinned && f.parkS >= 0f && s >= f.parkS && f.s < f.parkS) f.wantsDespawn = true;
            while (s > g.length)
            {
                if (f.next < 0)
                {
                    s = g.length; f.v = 0f;
                    if (!f.pinned) { f.atDeadEnd = true; f.wantsDespawn = true; }
                    break;
                }
                s -= g.length;
                f.prev = f.seg; f.seg = f.next; f.hint = 0; f.kerbS = -1f;
                f.committed = false; f.commitStall = 0f; f.stopSignDone = false; f.stopTimer = 0f; f.waitTime = 0f; f.parkS = -1f;
                f.railDoneSeg = -1; f.railTimer = 0f;
                g = G.segs[f.seg];
                f.next = ChooseNext(f, f.seg);
                if (!g.connector) PickPark(f);
            }
            f.s = s;
        }

        void PickPark(Veh f)
        {
            // trip end: a lot further along this lane, chosen now and then (TL-7); a vehicle that cannot leave the town picks one of the lots
            // on its way, each equally likely, so the last one takes whoever is left (FR-52)
            if (f.pinned || f.wantsDespawn) return;
            bool must = !CanLeave(f.seg, f.type);
            if (f.age < 40f && !must) return;
            int pick = -1;
            if (must)
            {
                int here = LotsOn(f.seg, f.s + ParkLook);
                pick = Overdue(f.seg) ? 0 : (int)(Rand01() * (here + (f.spec.kei ? lotsKei : lotsFull)[f.seg]));     // the first one it can
                if (pick >= here) return;                                  // a later one
            }
            for (int i = 0; i < G.portals.Length; i++)
            {
                var p = G.portals[i];
                if (p.kind != TlPortalKind.Lot || p.seg != f.seg || p.s < f.s + ParkLook) continue;
                if (must ? pick-- == 0 : Rand01() < 0.35f) { f.parkS = p.s; return; }
            }
        }

        float TargetLateral(Veh f)
        {
            if (f.pinned)
            {
                // a kerb stop: pull toward the kerb (left) over the last KerbApproach m, stay there while stopped (Design/CarRides 6.1)
                int ns = NextRealStop(f);
                if (ns >= 0)
                {
                    var st = f.stops[ns];
                    if (st.kerb && !G.segs[f.seg].connector)
                    {
                        if (f.atStop) return KerbOffset(f);
                        if (f.stopDist < KerbApproach) return KerbOffset(f) * (1f - Mathf.Max(0f, f.stopDist) / KerbApproach);
                    }
                }
                if (!f.spec.twoWheeler) return 0f;
            }
            // the road ends for it: over to the kerb on the last KerbApproach m (FR-52)
            if (f.kerbS >= 0f && !f.spec.twoWheeler) return KerbOffset(f) * (1f - Mathf.Clamp01((f.kerbS - f.s) / KerbApproach));
            if (!f.spec.twoWheeler) return 0f;
            var g = G.segs[f.seg];
            return g.box == TlBox.Car ? 1.0f : 0.55f;
        }

        // ------------------------------------------------------------------------------------------------ parked where the road ends (FR-52)
        /// <summary>Room left between a car parked at the end of its road and the lane end, so the others get back into line; how far ahead
        /// they start to swing out, how fast they pass, and the space between them.</summary>
        public const float KerbPassRoom = 13f, ParkedLook = 16f, ParkedPassSpeed = 4.5f, ParkedSide = 0.35f;
        const float KerbGap = 2.3f;            // bumper to bumper in the row (a leader is followed at 2 m)

        /// <summary>Can this vehicle drive on past the lane it is on? (Not: it parks behind the parked ones.)</summary>
        static bool HasWayOn(Veh f) { return f.next >= 0 || f.pinned; }
        /// <summary>The lateral at which f goes past the parked car w (w stands at the left kerb).</summary>
        static float ParkedClear(Veh f, Veh w) { return w.lateral - w.spec.halfWidth - ParkedSide - f.spec.halfWidth; }

        /// <summary>f drives past the parked car w instead of queueing behind it; not before it has swung clear of it.</summary>
        bool PassesParked(Veh f, Veh w)
        {
            if (!w.parked) return false;
            if (w.seg != f.seg) return f.pinned || CanLeave(w.seg, f.type);      // still on the way there
            if (!HasWayOn(f)) return false;
            return w.s - f.s - f.Half - w.Half > 5f || f.lateral < ParkedClear(f, w) + 0.15f;
        }

        /// <summary>The road ends for f on this lane: where it pulls over, and the parked state once it stands there. Returns the distance
        /// from its centre to the line its front must not pass.</summary>
        float KerbStop(Veh f, TlSeg g)
        {
            if (f.kerbS < 0f)
            {
                float s = g.length - KerbPassRoom - f.Half;
                int c = segCount[f.seg];
                for (int i = 0; i < c; i++)
                {
                    var w = V[segList[f.seg * MaxPerSeg + i]];
                    if (w != f && w.active && w.kerbS >= 0f && w.s >= f.s) s = Mathf.Min(s, (w.parked ? w.s : w.kerbS) - w.Half - f.Half - KerbGap);
                }
                f.kerbS = Mathf.Min(Mathf.Max(s, f.s + f.v * f.v / (2f * CurveDecel) + 0.5f), Mathf.Max(f.s, g.length - f.Half - 0.3f));
            }
            if (f.v < 0.05f && f.kerbS - f.s < 1.5f) { f.parked = true; f.atDeadEnd = true; f.wantsDespawn = true; }
            return f.kerbS - f.s + f.Half + 1.1f;
        }

        // ------------------------------------------------------------------------------------------------ passing a ride that stands at the kerb (FR-132)
        /// <summary>Room a vehicle leaves behind a ride that stands (or is about to stop) at the kerb, on top of the usual gap, so that it can swing out;
        /// how far ahead it looks, how fast it passes, how slowly it swings out right behind, and how far over the lane centre its right side may
        /// come: the lanes of a road lie 3.5 m apart or more, so even then it misses what comes the other way.</summary>
        public const float StandRoom = 4.5f, StandLook = 25f, StandSpeed = 5.5f, StandSwingSpeed = 2.3f, StandReach = 2.55f;
        const float PasserLook = 60f;          // how far ahead of an oncoming car somebody who passes a standing ride counts
        const float StandNear = 4.5f;          // closer than this it only goes on once it has swung clear

        /// <summary>Lanes where one can be passed: the other direction has a lane of its own.</summary>
        bool PassableLane(int k) { var g = G.segs[k]; return !g.connector && g.box == TlBox.Car && g.shared < 0; }

        /// <summary>A ride at a kerb stop that will be there for a while.</summary>
        bool StandsAtKerb(Veh w)
        {
            return w.pinned && w.atStop && !w.leaving && (w.holdAtStop || w.dwellLeft > 4f) && w.stopIdx < w.stopCount && w.stops[w.stopIdx].kerb && PassableLane(w.seg);
        }

        /// <summary>f is on its way round w (d: distance from centre to centre along the way): not a leader, once f has swung clear of it.</summary>
        bool PassesStanding(Veh f, Veh w, float d)
        {
            return f.passLane >= 0 && w.seg == f.passLane && w.v < 0.1f && w.s <= f.passEnd && w.passLane < 0
                   && (d - f.Half - w.Half > StandNear || f.lateral < f.passLat + 0.15f);
        }

        /// <summary>Somebody is on the way round this vehicle at the kerb.</summary>
        public bool BeingPassed(Veh w)
        {
            if (w.lateral < 0.1f || w.spec.twoWheeler) return false;
            for (int i = 0; i < MaxVehicles; i++) { var o = V[i]; if (o.active && o != w && o.passLane == w.seg && w.s <= o.passEnd) return true; }
            return false;
        }

        /// <summary>Starts, keeps up or ends the pass of what stands at the kerb ahead of f: the swing and the speed.</summary>
        void PassStanding(Veh f, ref float v0)
        {
            if (f.parked) return;
            float end;                                                          // centre of f to the front of the last standing one, along the way
            if (f.passLane >= 0)
            {
                if (!AlongWay(f, f.passLane, f.passEnd, out end) || end < -f.Half - 1f) { f.passLane = -1; return; }     // through: back into line
                // it has left, or something comes: back into line, as long as it can still wait where it has room to swing out again
                float ahead = NextStanding(f, end);
                if (ahead == float.MaxValue ? f.lateral > f.passLat * 0.5f
                    : ahead - f.Half - f.v * f.v / (2f * CurveDecel) > StandNear + 1f && Comes(f, end + f.Half + 2f)) { f.passLane = -1; return; }
            }
            else if (!StartPass(f, out end)) return;
            f.swingTarget = Mathf.Min(f.swingTarget, f.passLat - TargetLateral(f));
            float near = NextStanding(f, end) - f.Half;
            v0 = Mathf.Min(v0, f.lateral > f.passLat + 0.15f && near < 2f * StandNear ? StandSwingSpeed : StandSpeed);
        }

        /// <summary>Distance from f's centre to s on lane k along its way (this segment, the next, and the lane after a connector); false: not there.</summary>
        bool AlongWay(Veh f, int k, float s, out float d)
        {
            d = s - f.s;
            if (f.seg == k) return true;
            if (f.next < 0) return false;
            d += G.segs[f.seg].length;
            if (f.next == k) return true;
            var c = G.segs[f.next];
            if (G.segs[f.seg].connector || c.next.Length == 0 || c.next[0] != k) return false;
            d += c.length;
            return true;
        }

        /// <summary>Distance to the rear of the first standing vehicle of the row f passes that is still ahead of it (MaxValue: none).</summary>
        float NextStanding(Veh f, float end)
        {
            float best = float.MaxValue; int k = f.passLane;
            for (int i = 0; i < segCount[k]; i++)
            {
                var w = V[segList[k * MaxPerSeg + i]];
                if (w == f || !w.active || w.seg != k || w.v > 0.1f || w.passLane >= 0 || w.s > f.passEnd) continue;
                float d = end - (f.passEnd - w.s);
                if (d + w.Half > -f.Half) best = Mathf.Min(best, d - w.Half);
            }
            return best;
        }

        /// <summary>f starts to pass now: next on its way (behind nobody but others that pass) stands a ride at the kerb, near enough and with room to
        /// swing out, room ahead of it, nobody comes and the player is not in the way.</summary>
        bool StartPass(Veh f, out float end)
        {
            end = 0f;
            // the first vehicle ahead
            int k = f.seg; float dist = -f.s; Veh w = null; float dw = 0f;
            for (int depth = 0; depth < 3 && k >= 0 && w == null; depth++)
            {
                var g = G.segs[k];
                if (g.connector && g.turn != TlTurn.Straight) return false;                 // out of a turn: on the lane first
                for (int i = 0; i < segCount[k]; i++)
                {
                    var o = V[segList[k * MaxPerSeg + i]]; float d = dist + o.s;
                    if (o == f || !o.active || o.seg != k || d <= 0f || (w != null && d >= dw)) continue;
                    if (o.passLane >= 0 && o.v > 1f) continue;                                                             // on its way round
                    if (o.spec.twoWheeler && !f.spec.twoWheeler && o.v < 0.3f && d < f.Half + o.Half) continue;            // waits beside f, until f is gone
                    w = o; dw = d;
                }
                dist += g.length;
                if (dist - f.Half > StandLook) break;
                k = depth == 0 ? f.next : (g.next.Length == 1 ? g.next[0] : -1);
            }
            if (w == null || !StandsAtKerb(w)) return false;
            float gap = dw - f.Half - w.Half;
            if (gap > StandLook || gap < StandNear) return false;
            // it and those that stand right ahead of it
            int lane = w.seg; float endS = w.s + w.Half, lat = ParkedClear(f, w);
            for (bool more = true; more;)
            {
                more = false;
                for (int i = 0; i < segCount[lane]; i++)
                {
                    var o = V[segList[lane * MaxPerSeg + i]];
                    if (o == f || !o.active || o.seg != lane || !StandsAtKerb(o) || o.s + o.Half <= endS + 0.01f || o.s - o.Half - endS > f.spec.length + StandRoom) continue;
                    endS = o.s + o.Half; lat = Mathf.Min(lat, ParkedClear(f, o)); more = true;
                }
            }
            if (lat - f.spec.halfWidth < -StandReach) return false;
            // back into line ahead of it: before the lane end and behind whoever is there (one that drives on makes room meanwhile)
            float room = G.segs[lane].length - endS - 1f;
            for (int i = 0; i < segCount[lane]; i++)
            {
                var o = V[segList[lane * MaxPerSeg + i]];
                if (o == f || !o.active || o.seg != lane || o.s + o.Half <= endS + 0.01f) continue;
                room = Mathf.Min(room, o.s - o.Half - endS + 3f * Mathf.Min(o.v, 5f));
            }
            if (room < f.spec.length + 4f) return false;
            end = dw + (endS - w.s);
            float way = end + f.Half + 2f;
            if (f.pinned && f.stopDist < way + KerbApproach) return false;                  // its own stop is there
            if (f.spec.twoWheeler ? Follows(f) : Comes(f, way)) return false;               // a two-wheeler stays on its own side of the road
            float along, side;
            if (hasPlayer && RiderRelative(f, out along, out side) && along > 0f && along < way + 3f && Mathf.Abs(side - (lat - f.lateral)) < f.spec.halfWidth + playerRadius + 0.8f) return false;
            f.passLane = lane; f.passEnd = endS; f.passLat = lat;
            return true;
        }

        /// <summary>Somebody drives towards f and would be there before it is back in line after `way` m, or passes something itself. One that stands
        /// waits for its own turn; two-wheelers keep to their kerb.</summary>
        bool Comes(Veh f, float way)
        {
            float t = way / 4f + 0.5f;
            for (int i = 0; i < MaxVehicles; i++)
            {
                var o = V[i]; bool passing = o.passLane >= 0;
                if (o == f || !o.active || o.parked || (!passing && (o.v < 0.5f || o.spec.twoWheeler))) continue;
                if (o.fwd.x * f.fwd.x + o.fwd.z * f.fwd.z > -0.5f) continue;            // not heading toward f
                float dx = o.pos.x - f.pos.x, dz = o.pos.z - f.pos.z, along = dx * f.fwd.x + dz * f.fwd.z;
                if (along < -f.Half - o.Half || along > way + o.Half + t * Mathf.Max(o.v, passing ? StandSpeed : 0f)) continue;
                if (Mathf.Abs(-dx * f.fwd.z + dz * f.fwd.x) < 8f) return true;
            }
            return false;
        }

        /// <summary>f does not swing out for the two-wheeler w now: somebody who drives round a ride at the kerb comes towards it over the middle of the road (FR-501).
        /// He looked before he went, but f can have come round a corner since. Too late when f is beside w already or cannot slow down behind it any more.</summary>
        bool WaitsBehind(Veh f, Veh w)
        {
            float closing = w.s > f.s ? Mathf.Max(0f, f.v - w.v) : 0f;
            if (Mathf.Abs(w.s - f.s) < f.Half + w.Half + 0.2f + closing * closing / 8f) return false;                  // 4 m/s2; 0.2: nearer than one that waits ever comes (0.3)
            for (int i = 0; i < MaxVehicles; i++)
            {
                var o = V[i];
                if (o == f || !o.active || o.passLane < 0 || o.fwd.x * f.fwd.x + o.fwd.z * f.fwd.z > -0.5f) continue;
                float dx = o.pos.x - f.pos.x, dz = o.pos.z - f.pos.z, along = dx * f.fwd.x + dz * f.fwd.z;
                if (along > -f.Half - o.Half && along < PasserLook && Mathf.Abs(-dx * f.fwd.z + dz * f.fwd.x) < 8f) return true;
            }
            return false;
        }

        /// <summary>A car is beside this two-wheeler or closing up on it.</summary>
        bool Follows(Veh f)
        {
            for (int i = 0; i < segCount[f.seg]; i++)
            {
                var o = V[segList[f.seg * MaxPerSeg + i]];
                if (o != f && o.active && o.seg == f.seg && !o.spec.twoWheeler && !o.atStop && o.s - o.Half < f.s + f.Half && o.s + o.Half > f.s - f.Half - 1.5f * o.v) return true;
            }
            return false;
        }

        // ------------------------------------------------------------------------------------------------ leaders
        void FindLeader(Veh f, ref float gap, ref float vl, ref float hard)
        {
            float dist = 0f;
            int k = f.seg; float from = f.s;
            for (int depth = 0; depth < 3 && k >= 0; depth++)
            {
                var g = G.segs[k];
                int c = segCount[k];
                float best = float.MaxValue; Veh lead = null;
                for (int i = 0; i < c; i++)
                {
                    var w = V[segList[k * MaxPerSeg + i]];
                    if (w == f || !w.active) continue;
                    if (w.s < from || (w.s == from && depth == 0 && w.index < f.index)) continue;
                    if (PassesParked(f, w) || PassesStanding(f, w, dist + w.s - from)) continue;
                    if (IgnoreTwoWheeler(f, w, g)) continue;
                    if (w.pinned && w.hazards && f.passLane < 0 && PassableLane(k) && !(f.pinned && f.stopDist < dist + w.s - from))
                    {
                        // it pulls over to a kerb stop or stands there: far enough behind it to swing out later, also with others in between (FR-132);
                        // not a ride whose own stop comes first
                        float room = dist + w.s - from - f.Half - w.Half - StandRoom;
                        if (room < gap) { gap = room; vl = w.v; }
                    }
                    if (w.s < best) { best = w.s; lead = w; }
                }
                if (lead != null)
                {
                    float gg = dist + (best - from) - f.Half - lead.Half;
                    if (gg < gap) { gap = gg; vl = lead.v; }
                    hard = Mathf.Min(hard, gg - 0.3f);
                    return;
                }
                dist += g.length - from;
                if (dist > 90f) return;
                // next segment on the path
                k = depth == 0 ? f.next : (g.next.Length == 1 ? g.next[0] : -1);
                from = 0f;
            }
        }

        bool IgnoreTwoWheeler(Veh f, Veh w, TlSeg g)
        {
            if (f.spec.twoWheeler || !w.spec.twoWheeler || g.connector || g.box != TlBox.Car) return false;
            if (w.passLane >= 0 || (f.passLane >= 0 && w.v > 0.3f)) return false;       // round a bus only one after the other (FR-132)
            // no passing at the junction: a two-wheeler near the lane end (or already through) is queued behind like any vehicle
            if (w.committed || g.length - w.s < NoPassBeforeEnd) return false;
            // pass it: swing out while close
            float d = w.s - f.s;
            if (w.seg == f.seg && f.stopDist < 2f * KerbApproach && d > f.Half + w.Half + 0.5f) return false;      // its own stop is near: not into the kerb in front of it
            if (WaitsBehind(f, w)) return false;                                                                   // until the other one is past (FR-501)
            if (w.seg == f.seg && d < f.spec.length + 6f) f.swingTarget = Mathf.Min(f.swingTarget, -0.5f);
            return true;
        }

        // ------------------------------------------------------------------------------------------------ stop lines and junctions
        /// <summary>Distance from the vehicle's centre to the line its front must not pass this step (float.MaxValue: none).</summary>
        float StopLine(Veh f, TlSeg g, float dt)
        {
            float toEnd = g.length - f.s;
            // mid-lane stops (rail crossings, M4) and the stop at the lane end
            for (int i = 0; i < g.stops.Length; i++)
            {
                var st = g.stops[i];
                if (st.s < f.s - 0.5f) continue;
                bool atEnd = st.s >= g.length - 0.5f;
                if (atEnd) break;
                if (st.kind != TlStopKind.Rail) continue;
                if (RailClosed != null && RailClosed(st.signal)) { f.railTimer = 0f; f.blockCode = 4; return st.s - f.s - 0.2f; }
                // CR-1: barrier up, stop once at the line (2 s), then go
                if (!railFullStop || (f.railDoneSeg == f.seg && Mathf.Abs(f.railDoneS - st.s) < 0.01f)) continue;
                if (st.s - f.s - f.Half < 2.5f && f.v < 0.05f)
                {
                    f.railTimer += dt;
                    if (f.railTimer >= RailStopWait) { f.railDoneSeg = f.seg; f.railDoneS = st.s; f.railTimer = 0f; continue; }
                }
                f.blockCode = 4;
                return st.s - f.s - 0.2f;
            }
            if (f.pinned && StopAheadOnSeg(f))
            {
                // the ride stop holds it (RideStopStep): no commit at the lane end yet, and a commit made before is given back
                if (f.committed) { f.committed = false; f.commitStall = 0f; }
                return float.MaxValue;
            }
            if (f.next < 0)
            {
                if (!f.pinned && !f.spec.twoWheeler && !sink[f.seg]) return KerbStop(f, g);
                if (toEnd - f.Half < 1.6f && f.v < 0.4f && !f.pinned) { f.atDeadEnd = true; f.wantsDespawn = true; }
                return toEnd - 0.3f;                                          // dead end: stop at the end, leave when nobody sees it
            }
            if (f.committed)
            {
                // a committed vehicle that cannot move for long while still before its line gives the junction back
                if (f.v < 0.05f) f.commitStall += dt; else f.commitStall = 0f;
                if (f.commitStall < CommitStall || toEnd - f.Half < -0.1f) return float.MaxValue;
                f.committed = false; f.commitStall = 0f; f.waitTime = ImpatientAfter * 0.5f;
            }
            if (AnyAhead(f)) return float.MaxValue;                            // not first in line: follow the leader
            float front = toEnd - f.Half;                                     // front bumper to the lane end (= the stop line)
            float commitDist = Mathf.Max(10f, f.v * f.v / (2f * CarB) + 6f);
            if (front > commitDist) return float.MaxValue;
            if (!f.pinned && !g.connector && toEnd > f.spec.wheelbase * 0.1f && Jammed(G.segs[f.next].next[0]))
            {
                int c = ChooseNext(f, f.seg);                                 // a line has formed since this way was chosen
                if (c >= 0) f.next = c;
            }
            bool hasStop = false; TlStop stop = default(TlStop);
            for (int i = g.stops.Length - 1; i >= 0; i--) if (g.stops[i].s >= g.length - 0.5f) { stop = g.stops[i]; hasStop = true; break; }
            bool ok = true;
            if (hasStop)
            {
                switch (stop.kind)
                {
                    case TlStopKind.Signal:
                        int light = Light != null ? Light(stop.signal, stop.group) : 0;
                        if (light == 2) ok = false;
                        else if (light == 1) ok = front < f.v * f.v / (2f * 4f) + 0.5f;   // amber: go only if it cannot stop
                        break;
                    case TlStopKind.Stop:
                        if (!f.stopSignDone)
                        {
                            if (front < 3f && f.v < 0.05f) { f.stopTimer += dt; if (f.stopTimer >= StopSignWait) f.stopSignDone = true; }
                            ok = f.stopSignDone;
                        }
                        break;
                }
            }
            bool impatient = f.waitTime > ImpatientAfter;                    // long wait: only what is physically in the way counts
            f.blockCode = ok ? 0 : 1;
            if (ok) { ok = JunctionClear(f, f.next, hasStop && stop.kind != TlStopKind.Signal, impatient); if (!ok) f.blockCode = 2; }
            if (ok) { ok = BoxClear(f, f.next, impatient); if (!ok) f.blockCode = 3; }
            if (ok) { Commit(f); return float.MaxValue; }
            if (f.v < 0.5f) f.waitTime += dt;
            // held by other traffic for long: another way that is free now (FR-54, adds to TL-16); a ride keeps its route. The front axle may
            // be a little over the line (the ways part slowly: no snap of the heading)
            if (!f.pinned && f.blockCode != 1 && toEnd > f.spec.wheelbase * 0.1f && f.waitTime > (Behind(f) ? OtherWayQueued : OtherWayAlone))
            {
                int alt = OtherWay(f, g, hasStop && stop.kind != TlStopKind.Signal);
                if (alt >= 0) { f.next = alt; f.blockCode = 0; Commit(f); return float.MaxValue; }
            }
            return toEnd - 0.2f;
        }

        /// <summary>A first-in-line vehicle waits this long for its connector before it takes another way that is free: with vehicles
        /// queueing behind it, and alone (07-11: one car waiting for the back lane held Route 122 for up to two minutes).</summary>
        public const float OtherWayQueued = 10f, OtherWayAlone = 20f;

        /// <summary>A vehicle stands or drives close behind f on its lane.</summary>
        bool Behind(Veh f)
        {
            int k = f.seg, c = segCount[k];
            for (int i = 0; i < c; i++) { var w = V[segList[k * MaxPerSeg + i]]; if (w != f && w.active && !w.parked && w.s < f.s && f.s - w.s < f.Half + w.Half + 12f) return true; }
            return false;
        }

        /// <summary>Another connector f may take right now (its size fits, the junction is clear, room behind it); -1 none. Never one that only leads
        /// to the closure or, for a full-size car, into a lane it could not leave when its own way does not.</summary>
        int OtherWay(Veh f, TlSeg g, bool minor)
        {
            bool full = !f.spec.kei; int code = f.blockCode, arg = f.blockArg;
            for (int i = 0; i < g.next.Length; i++)
            {
                int c = g.next[i];
                if (c == f.next || !NextFits(f.type, c) || Weight(g, c, full) < Mathf.Min(0.1f, Weight(g, f.next, full))) continue;
                if (JunctionClear(f, c, minor, false) && BoxClear(f, c, false)) return c;
            }
            f.blockCode = code; f.blockArg = arg;
            return -1;
        }

        bool AnyAhead(Veh f)
        {
            int k = f.seg, c = segCount[k];
            for (int i = 0; i < c; i++) { var w = V[segList[k * MaxPerSeg + i]]; if (w != f && w.active && w.s > f.s && !PassesParked(f, w) && !PassesStanding(f, w, w.s - f.s)) return true; }
            return false;
        }

        /// <summary>Takes the next connector now: counted at once, so a vehicle decided later in the same step sees it.</summary>
        void Commit(Veh f)
        {
            f.committed = true; f.waitTime = 0f;
            reserve[f.next]++;
            var c = G.segs[f.next];
            if (c.next.Length > 0) { connInto[c.next[0]]++; CountShared(G.segs[c.next[0]], 1); }
        }

        public Func<int, bool> RailClosed;   // M4: crossing index -> barrier down (null: always open)

        bool JunctionClear(Veh f, int c, bool minor, bool impatient)
        {
            var cg = G.segs[c];
            for (int i = 0; i < cg.conflicts.Length; i++)
            {
                int c2 = cg.conflicts[i];
                if (reserve[c2] > 0) { f.blockArg = c2; return false; }
                if (impatient) continue;
                var g2 = G.segs[c2];
                bool theyGoFirst = minor || g2.priority > cg.priority;
                if (!theyGoFirst && g2.priority < cg.priority) continue;
                // anyone about to take c2 within YieldHorizon seconds?
                for (int j = 0; j < MaxVehicles; j++)
                {
                    var w = V[j];
                    if (!w.active || w == f || w.next != c2) continue;
                    // one that stands does not hold up others, except on the bigger road once it has waited long: the queue of a back
                    // lane that streams out one after the other lets it go first (FR-54)
                    if (w.holding && !(theyGoFirst && w.blockCode == 2 && w.waitTime > OtherWayQueued && w.waitTime > f.waitTime)) continue;
                    var wl = G.segs[w.seg];
                    float wt = (wl.length - w.s) / Mathf.Max(1f, w.v);
                    if (wt > YieldHorizon) continue;
                    if (!theyGoFirst)
                    {
                        // equal priority: the one waiting longer (then the nearer one, then the lower index) goes first
                        if (w.waitTime < f.waitTime - 0.1f) continue;
                        if (Mathf.Abs(w.waitTime - f.waitTime) <= 0.1f && wt > (G.segs[f.seg].length - f.s) / Mathf.Max(1f, f.v)) continue;
                    }
                    f.blockArg = 1000 + j;
                    return false;
                }
            }
            return true;
        }

        bool BoxClear(Veh f, int c, bool impatient)
        {
            var cg = G.segs[c];
            if (cg.next.Length == 0) return true;
            int t = cg.next[0];
            var tg = G.segs[t];
            if (tg.shared >= 0 && OncomingOnShared(tg.shared, tg.dir)) { f.blockArg = -1; return false; }
            if (tg.shared >= 0 && G.segs[f.seg].shared != tg.shared && OtherEndsTurn(tg.shared, tg.dir, f.waitTime)) { f.blockArg = -3; return false; }
            f.blockArg = -2;
            // no other way crosses this one: nothing to keep clear, one car follows the next (a queue at the light of the rail road let one
            // car through every 9 s, two in a green, because the short lane behind the bend has room for one; FR-54)
            if (cg.conflicts.Length == 0) return true;
            // room at the start of the target lane for this vehicle plus everyone already heading into it
            float need = impatient ? f.spec.length * 0.6f : f.spec.length + 1.5f;
            float firstS = float.MaxValue;
            int n = segCount[t];
            for (int i = 0; i < n; i++)
            {
                var w = V[segList[t * MaxPerSeg + i]]; float rear = w.s - w.Half - (w.pinned && w.hazards && tg.box == TlBox.Car ? StandRoom : 0f);     // where f would wait behind it (FR-132)
                if (rear < firstS && !PassesStanding(f, w, float.MaxValue)) firstS = rear;
            }
            float queued = impatient ? 0f : connInto[t] * 5f;
            if (firstS == float.MaxValue) firstS = tg.length;
            return firstS - queued >= need;
        }

        // ------------------------------------------------------------------------------------------------ the player
        float PlayerGap(Veh f) { float vl; return PlayerGap(f, out vl); }

        /// <summary>Gap (m) from the front bumper to the player along the path ahead (float.MaxValue: not in the way) and the leader
        /// speed vl: 0 for a walker or a rider not going along; the rider's speed along the path for a rider going along (BK-6).</summary>
        float PlayerGap(Veh f, out float vl)
        {
            vl = 0f;
            var d = player - f.pos; d.y = 0f;
            if (d.sqrMagnitude > PlayerCheckRange * PlayerCheckRange) return float.MaxValue;
            float look = f.Half + Mathf.Max(6f, f.v * 1.8f + 4f);
            float reach = f.spec.halfWidth + playerRadius + 0.35f;
            float r2 = reach * reach;
            // walk the path ahead in 0.75 m steps
            int k = f.seg; float s = f.s; int hint = f.hint; float walked = 0f;
            int depth = 0;
            while (walked <= look && k >= 0)
            {
                var g = G.segs[k];
                Vector3 p, dir;
                G.Eval(k, s, ref hint, out p, out dir);
                p += Left(dir) * f.lateral;
                float dx = player.x - p.x, dz = player.z - p.z;
                bool seg = playerMode != TlPlayerMode.Walking && playerHalfLength > 0f && playerFwd.x * playerFwd.x + playerFwd.z * playerFwd.z > 0.5f;
                if (seg)
                {
                    // nearest point of the bike's centre line to the path sample
                    float t = Mathf.Clamp(-(dx * playerFwd.x + dz * playerFwd.z), -playerHalfLength, playerHalfLength);
                    dx += playerFwd.x * t; dz += playerFwd.z * t;
                }
                if (walked >= f.Half * 0.5f && dx * dx + dz * dz < r2)
                {
                    var lf = Left(dir);
                    gapRiderLat = dx * lf.x + dz * lf.z + f.lateral;          // + = left of the lane centre
                    float back = 0f;
                    if (playerMode != TlPlayerMode.Walking)
                    {
                        float sp = Mathf.Sqrt(playerVel.x * playerVel.x + playerVel.z * playerVel.z);
                        if (sp > MovingLeaderMin && (playerVel.x * dir.x + playerVel.z * dir.z) / sp > MovingLeaderCos)
                        {
                            vl = playerVel.x * dir.x + playerVel.z * dir.z;
                            back = seg ? 0f : playerHalfLength;            // the rear wheel is what the car follows (the segment hit is already at it)
                        }
                    }
                    return Mathf.Max(0f, walked - f.Half - PlayerClear - back);
                }
                if (walked < f.Half * 0.5f && dx * dx + dz * dz < r2 * 0.5f) return 0f;   // already alongside: hold still
                s += 0.75f; walked += 0.75f;
                if (s > g.length)
                {
                    s -= g.length; hint = 0;
                    k = depth == 0 ? f.next : (g.next.Length == 1 ? g.next[0] : -1);
                    depth++;
                }
            }
            return float.MaxValue;
        }

        public static Vector3 Left(Vector3 dir) { return new Vector3(-dir.z, 0f, dir.x); }

        /// <summary>The player's position relative to the vehicle: along its heading from its centre, and sideways (+ = left).</summary>
        bool RiderRelative(Veh f, out float along, out float side)
        {
            float dx = player.x - f.pos.x, dz = player.z - f.pos.z;
            along = dx * f.fwd.x + dz * f.fwd.z;
            side = -dx * f.fwd.z + dz * f.fwd.x;
            return true;
        }

        /// <summary>Is any other vehicle coming the other way within `range` ahead, close to this one's line (within 6 m sideways)?</summary>
        public bool Oncoming(Veh f, float range)
        {
            for (int i = 0; i < MaxVehicles; i++)
            {
                var o = V[i];
                if (o == f || !o.active) continue;
                if (o.fwd.x * f.fwd.x + o.fwd.z * f.fwd.z > -0.5f) continue;            // not heading toward us
                float dx = o.pos.x - f.pos.x, dz = o.pos.z - f.pos.z;
                float along = dx * f.fwd.x + dz * f.fwd.z;
                if (along < 0f || along > range) continue;
                float side = -dx * f.fwd.z + dz * f.fwd.x;
                if (Mathf.Abs(side) < 6f) return true;
            }
            return false;
        }

        // ------------------------------------------------------------------------------------------------ pose
        /// <summary>Centre position on the ground and heading (from the axles: the rear follows the front along the path).</summary>
        public void Pose(Veh f)
        {
            Vector3 pf, pr, df, dr;
            float hw = f.spec.wheelbase * 0.5f;
            int h = f.hint;
            PathPoint(f, f.s - hw, ref h, out pr, out dr);
            f.hint = h;
            int h2 = h;
            PathPoint(f, f.s + hw, ref h2, out pf, out df);
            var fwd = pf - pr; fwd.y = 0f;
            float m = fwd.magnitude;
            f.fwd = m > 1e-4f ? fwd / m : df;
            f.pos = (pf + pr) * 0.5f + Left(f.fwd) * f.lateral;
        }

        /// <summary>Point at arc length s measured on the vehicle's current segment (s may run past either end: the next segment ahead, the one
        /// it came from behind; the straight extension where there is none). Without the one behind the nose snapped by up to 5 degrees when
        /// a vehicle entered or left a curve (07-12).</summary>
        void PathPoint(Veh f, float s, ref int hint, out Vector3 p, out Vector3 dir)
        {
            var g = G.segs[f.seg];
            if (s < 0f)
            {
                if (f.prev >= 0 && s + G.segs[f.prev].length > 0f)
                {
                    int hb = int.MaxValue;                                      // from the end (Eval clamps the cursor)
                    G.Eval(f.prev, s + G.segs[f.prev].length, ref hb, out p, out dir);
                    hint = 0;
                    return;
                }
                G.Eval(f.seg, 0f, ref hint, out p, out dir);
                p -= dir * (-s);
                hint = 0;
                return;
            }
            if (s > g.length && f.next >= 0)
            {
                int hh = 0;
                G.Eval(f.next, s - g.length, ref hh, out p, out dir);
                return;
            }
            G.Eval(f.seg, Mathf.Min(s, g.length), ref hint, out p, out dir);
            if (s > g.length) p += dir * (s - g.length);
        }

        static int Side(TlTurn t) { return t == TlTurn.Left ? -1 : t == TlTurn.Right || t == TlTurn.Round ? 1 : 0; }

        /// <summary>Indicator for the turn ahead: -1 left, +1 right, 0 none (blinks from 30 m before the turn and through it).</summary>
        public int Indicator(Veh f)
        {
            var g = G.segs[f.seg];
            if (g.connector) return Side(g.turn);
            if (f.kerbS >= 0f && !f.pinned) return !f.parked && f.kerbS - f.s < 30f ? -1 : 0;     // pulling over
            if (f.next < 0 || g.length - f.s > 30f) return 0;
            return Side(G.segs[f.next].turn);
        }
    }
}
