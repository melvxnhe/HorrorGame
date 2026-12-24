// IwTrafficTests.cs  -  edit-mode checks of Living Iwatsuki traffic (BUILD_PROMPT 7 gate M3) on the real lane graph asset, with the
// simulation stepped at 50 Hz (no rendering):
//   * graph: left-hand traffic (on every two-way road the opposite lane lies to the driver's RIGHT), every lane leads somewhere or is a
//     trip end, connectors join two lanes;
//   * a queue forms at a red light (nobody past the stop line, no overlaps) and clears on green;
//   * at a 止まれ line every car comes to a full stop first;
//   * a car brakes for the player standing in its lane, never overlaps the capsule, and taps the horn after 6 s (TL-23: Japanese drivers wait);
//   * 20 minutes of busy town (signals cycling, vehicles respawned): no two vehicles overlap, no two vehicles on crossing connectors at
//     once, nobody stuck for good, trips keep finishing;
//   * no allocation per step after warm-up.
// Car rides (Design/CarRides/BUILD_PROMPT.md 6.1-6.3, 8 R0 / R1):
//   * level crossing full stop (CR-1) on a synthetic lane (the real crossing stays closed, TL-14): every car stops RailStopWait at an
//     open crossing, the car behind too; railFullStop off = no stop; barrier down = held, barrier up again = the stop, then on;
//   * the player out of the sim (hasPlayer false: a car drives through the player's spot; PlayerInSim defaults to true and keeps the
//     bike's player mode);
//   * the route planner on the real graph (every lane pair: connected, right ends, fits the type, metres, shortest against a reference;
//     a goal behind on the same lane goes round; NearestLanePoint snaps to the lane);
//   * a pinned vehicle at sim level (kerb stop with dwell and hazards, exit mark, hold stop, last stop holds, never removed, Unpin,
//     JumpToStop), once with green lights and once with the real signal plans;
//   * rides through IwTrafficSystem (RequestRide, events in order, at most MaxRides, End, PinVehicle, the stuck guard, a red light is not
//     stuck, a pinned vehicle is never despawned, no allocation per frame).
// Run: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwTrafficTests.RunBatch    (exit 0 = no FAIL)
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwTrafficTests
    {
        static int fails, passes;
        static void Check(string n, bool ok, object d) { if (ok) passes++; else fails++; Debug.Log("FTF-CHECK traffic " + n + ": " + (ok ? "PASS" : "FAIL") + " " + d); }
        const float Dt = 0.02f;

        static uint BusySeed = 77;

        /// <summary>The busy-town soak only, for the seeds in IW_TRAFFIC_SEEDS (comma separated).</summary>
        public static void SoakBatch()
        {
            int code = 0;
            try
            {
                var env = Environment.GetEnvironmentVariable("IW_TRAFFIC_SEEDS") ?? "1,2,3";
                foreach (var part in env.Split(','))
                {
                    BusySeed = uint.Parse(part.Trim());
                    Debug.Log("FTF-INFO traffic soak seed " + BusySeed);
                    passes = 0; fails = 0;
                    var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
                    var sgo = new GameObject("SignalTest");
                    try { var sc = sgo.AddComponent<IwSignalController>(); sc.graph = g; BusyTown(g, sc); }
                    finally { UnityEngine.Object.DestroyImmediate(sgo); }
                    if (fails > 0) code = 1;
                    Debug.Log("FTF-CHECK traffic soak seed " + BusySeed + ": " + passes + " PASS, " + fails + " FAIL");
                }
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK traffic exception: " + e); code = 1; }
            EditorApplication.Exit(code);
        }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CHECK traffic exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool Finish()
        {
            Debug.Log("FTF-CHECK traffic summary: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        public static bool Run()
        {
            fails = passes = 0;
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            Check("lane graph asset", g != null, IwWorldBuilder.LaneGraphPath);
            if (g == null) return Finish();
            GraphChecks(g);
            var sgo = new GameObject("SignalTest");
            try
            {
                var sc = sgo.AddComponent<IwSignalController>(); sc.graph = g;
                SignalPhases(g, sc);
                RedLightQueue(g);
                StopSign(g);
                StopLanes(g);                                              // FR H
                PlayerBrake(g);
                RiderLeader(g);
                RiderPass(g);
                RiderInTheWay(g);
                BusyTown(g, sc);
                NoAlloc(g, sc);
                RailStopOpen();
                PlayerOutOfSim(g);
                Planner(g);
                PinnedRide(g, sc, false);
                PinnedRide(g, sc, true);
                SystemRides(g);
                NoAllocRide(g, sc);
                Func<Type, int> order = t => { var o = (DefaultExecutionOrder)Attribute.GetCustomAttribute(t, typeof(DefaultExecutionOrder)); return o != null ? o.order : 0; };
                Check("sound: the ear is compared with the cabin's zone before the vehicles move (both from the last frame)", order(typeof(IwTownSoundscape)) < Math.Min(order(typeof(IwTrafficSystem)), order(typeof(IwBusSystem))) && order(typeof(IwTimeOfDay)) < order(typeof(IwTownSoundscape)),
                      "time of day " + order(typeof(IwTimeOfDay)) + ", street sound " + order(typeof(IwTownSoundscape)) + ", traffic " + order(typeof(IwTrafficSystem)) + ", bus " + order(typeof(IwBusSystem)));
                IwTrafficSoak.Run(g, Check);                       // what the player sees (07-13)
            }
            finally { UnityEngine.Object.DestroyImmediate(sgo); }
            return Finish();
        }

        // ------------------------------------------------------------------------------------------------ graph
        static void GraphChecks(IwLaneGraph g)
        {
            int pairs = 0, wrong = 0;
            foreach (var a in g.segs.Where(s => !s.connector && s.dir == 0))
            {
                string bid = a.id.Substring(0, a.id.Length - 2) + "b" + a.id.Substring(a.id.Length - 1);
                int bi = g.IndexOf(bid);
                if (bi < 0 || a.shared >= 0) continue;
                pairs++;
                int h = 0; Vector3 p, d;
                g.Eval(Array.IndexOf(g.segs, a), a.length * 0.5f, ref h, out p, out d);
                // nearest point of the opposite lane
                var b = g.segs[bi]; float best = float.MaxValue; Vector3 q = p;
                for (int i = 0; i < b.ptCount; i++) { var x = g.pts[b.ptStart + i]; float dd = (x - p).sqrMagnitude; if (dd < best) { best = dd; q = x; } }
                var right = new Vector3(d.z, 0f, -d.x);
                if (Vector3.Dot(q - p, right) <= 0f) wrong++;
            }
            Check("left-hand traffic: the oncoming lane is on the driver's right", pairs > 0 && wrong == 0, pairs + " two-way roads, " + wrong + " wrong");
            int dead = 0;
            for (int i = 0; i < g.SegCount; i++)
            {
                var s = g.segs[i];
                if (s.next.Length > 0) continue;
                if (s.connector || !g.portals.Any(p => p.seg == i)) dead++;
            }
            Check("every lane leads on or is a trip end", dead == 0, dead + " dead ends without a portal");
            Check("connectors join two lanes", g.segs.Where(s => s.connector).All(s => s.next.Length == 1 && !g.segs[s.next[0]].connector), g.segs.Count(s => s.connector) + " connectors");
            Check("signal stops point at a signal", g.segs.All(s => s.stops.All(st => st.kind != TlStopKind.Signal || (st.signal >= 0 && st.signal < g.signals.Length))), g.signals.Length + " signals");
        }

        static void SignalPhases(IwLaneGraph g, IwSignalController sc)
        {
            bool ok = true; string why = "";
            for (int s = 0; s < g.signals.Length; s++)
            {
                float cyc = g.signals[s].Cycle;
                for (float t = 0f; t < cyc; t += 0.25f)
                {
                    int a = sc.LightAt(s, 0, t), b = sc.LightAt(s, 1, t);
                    if (a != 2 && b != 2) { ok = false; why = g.signals[s].junction + " both groups not red at " + t; }
                    if (sc.PedGreen(s, 0, t) && a == 2 && b != 2 && sc.LightAt(s, 1, t) == 0) { }
                }
            }
            Check("signals: the two groups are never both open", ok, ok ? "cycles " + string.Join("/", g.signals.Select(x => x.Cycle.ToString("0")).ToArray()) + " s" : why);
        }

        // ------------------------------------------------------------------------------------------------ red light
        static int FirstLaneWithStop(IwLaneGraph g, TlStopKind kind, float minLen)
        {
            for (int i = 0; i < g.SegCount; i++)
            {
                var s = g.segs[i];
                if (s.connector || s.box != TlBox.Car || s.length < minLen || s.next.Length == 0) continue;
                if (s.stops.Any(st => st.kind == kind && st.s >= s.length - 0.5f)) return i;
            }
            for (int i = 0; i < g.SegCount; i++)
            {
                var s = g.segs[i];
                if (s.connector || s.length < minLen || s.next.Length == 0) continue;
                if (s.stops.Any(st => st.kind == kind && st.s >= s.length - 0.5f)) return i;
            }
            return -1;
        }

        static void RedLightQueue(IwLaneGraph g)
        {
            int k = FirstLaneWithStop(g, TlStopKind.Signal, 60f);
            Check("red light: a signal lane >= 60 m", k >= 0, k >= 0 ? g.segs[k].id : "none");
            if (k < 0) return;
            var lane = g.segs[k];
            bool red = true;
            var sim = new IwTrafficSim(g) { Light = (s, gr) => red ? 2 : 0 };
            sim.hasPlayer = false;
            for (int i = 0; i < 4; i++) sim.Spawn(IwTrafficSim.VType.Hatch, k, 5f + i * 12f, 8f, 5f);
            Check("red light: 4 cars placed", sim.ActiveCount == 4, sim.ActiveCount);
            float maxFront = 0f, minGap = float.MaxValue;
            for (int step = 0; step < 60 / Dt; step++)
            {
                sim.Step(Dt);
                foreach (var f in sim.V.Where(v => v.active && v.seg == k)) maxFront = Mathf.Max(maxFront, f.s + f.Half);
                minGap = Mathf.Min(minGap, MinGap(sim));
            }
            var cars = sim.V.Where(v => v.active).OrderByDescending(v => v.s).ToArray();
            bool allStopped = cars.All(v => v.v < 0.05f && v.seg == k);
            float queueLen = cars.Length > 0 ? cars[0].s - cars[cars.Length - 1].s : 0f;
            Check("red light: the queue stops before the line", allStopped && maxFront <= lane.length + 0.6f,
                  "front bumper max " + maxFront.ToString("0.0") + " m of " + lane.length.ToString("0.0") + ", speeds " + string.Join("/", cars.Select(v => v.v.ToString("0.0")).ToArray()));
            Check("red light: the queue is tight but not touching (gaps 1-6 m)", minGap > 0.5f && queueLen < 4 * 4.0f + 3 * 6f, "min gap " + minGap.ToString("0.00") + " m, queue " + queueLen.ToString("0.0") + " m");
            red = false;
            int left = 0;
            for (int step = 0; step < 40 / Dt; step++)
            {
                sim.Step(Dt);
                minGap = Mathf.Min(minGap, MinGap(sim));
            }
            left = sim.V.Count(v => v.active && v.seg != k) + (4 - sim.ActiveCount);
            Check("red light: green clears the queue", left == 4, left + " of 4 left the lane; min gap all run " + minGap.ToString("0.00"));
        }

        /// <summary>Smallest bumper-to-bumper gap between two vehicles on the same segment (m).</summary>
        static int gapA, gapB;
        static float MinGap(IwTrafficSim sim)
        {
            float m = float.MaxValue;
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
            {
                var a = sim.V[i]; if (!a.active) continue;
                for (int j = i + 1; j < IwTrafficSim.MaxVehicles; j++)
                {
                    var b = sim.V[j]; if (!b.active || b.seg != a.seg) continue;
                    if (a.spec.twoWheeler != b.spec.twoWheeler && sim.G.segs[a.seg].box == TlBox.Car && !sim.G.segs[a.seg].connector) continue;   // passing
                    float gap = Mathf.Abs(a.s - b.s) - a.Half - b.Half;
                    if (gap < m) { m = gap; gapA = i; gapB = j; }
                }
            }
            return m;
        }

        // ------------------------------------------------------------------------------------------------ stop sign
        static void StopSign(IwLaneGraph g)
        {
            int k = FirstLaneWithStop(g, TlStopKind.Stop, 20f);
            if (k < 0) return;                                                       // StopLanes fails on it
            var lane = g.segs[k];
            var sim = new IwTrafficSim(g) { Light = (s, gr) => 0 };
            var f = sim.Spawn(IwTrafficSim.VType.KeiTall, k, Mathf.Max(0f, lane.length - 40f), 5f, 5f);
            Check("stop sign: car placed", f != null, lane.id);
            if (f == null) return;
            float minV = 99f; bool left = false; float waited = 0f;
            for (int step = 0; step < 40 / Dt && !left; step++)
            {
                sim.Step(Dt);
                if (!f.active) break;
                if (f.seg == k && lane.length - (f.s + f.Half) < 3f) { minV = Mathf.Min(minV, f.v); if (f.v < 0.05f) waited += Dt; }
                if (f.seg != k) left = true;
            }
            Check("stop sign: full stop at the line, then on", left && minV < 0.05f && waited >= IwTrafficSim.StopSignWait - 0.1f,
                  lane.id + ": min speed " + minV.ToString("0.00") + " m/s, stood " + waited.ToString("0.0") + " s, left " + left);
        }

        // ------------------------------------------------------------------------------------------------ the player
        static void PlayerBrake(IwLaneGraph g)
        {
            int k = -1;
            for (int i = 0; i < g.SegCount; i++) { var s = g.segs[i]; if (!s.connector && s.box == TlBox.Car && s.length > 70f && s.stops.Length == 0) { k = i; break; } }
            if (k < 0) for (int i = 0; i < g.SegCount; i++) { var s = g.segs[i]; if (!s.connector && s.length > 70f) { k = i; break; } }
            Check("player: a long lane", k >= 0, k >= 0 ? g.segs[k].id : "none");
            if (k < 0) return;
            foreach (var type in new[] { IwTrafficSim.VType.Minivan, IwTrafficSim.VType.KeiTall, IwTrafficSim.VType.Scooter, IwTrafficSim.VType.Bicycle })
            {
                var sim = new IwTrafficSim(g) { Light = (s, gr) => 0 };
                int h = 0; Vector3 p, d;
                g.Eval(k, 60f, ref h, out p, out d);
                sim.player = p; sim.hasPlayer = true; sim.playerRadius = 0.3f;
                var spec = IwTrafficSim.DefaultSpec(type);
                if (spec.twoWheeler) sim.player = p + IwTrafficSim.Left(d) * (g.segs[k].box == TlBox.Car ? 1.0f : 0.55f);
                var f = sim.Spawn(type, k, 5f, Mathf.Min(g.segs[k].speed, spec.v0Max), 5f);
                float minClear = float.MaxValue; int horns = 0; float stoppedAt = -1f;
                for (int step = 0; step < 25 / Dt; step++)
                {
                    sim.Step(Dt);
                    minClear = Mathf.Min(minClear, Clearance(f, sim.player, sim.playerRadius));
                    if (f.hornNow) horns++;
                    if (stoppedAt < 0f && f.v < 0.05f) stoppedAt = step * Dt;
                }
                Check("player: " + type + " stops before the player and never touches", f.v < 0.05f && minClear > 0.15f,
                      "speed " + f.v.ToString("0.00") + ", min clearance " + minClear.ToString("0.00") + " m, stopped after " + stoppedAt.ToString("0.0") + " s");
                Check("player: " + type + " sounds its horn (bicycle: bell) once after 6 s, then waits 10 s", horns >= 1 && horns <= 3, horns + " taps in 25 s");
                // the player steps aside: the vehicle drives on
                sim.player = p + IwTrafficSim.Left(d) * 6f;
                float s0 = f.s;
                for (int step = 0; step < 5 / Dt; step++) sim.Step(Dt);
                Check("player: " + type + " drives on when the player steps aside", f.s > s0 + 2f || f.seg != k, "moved " + (f.s - s0).ToString("0.0") + " m");
            }
        }

        /// <summary>Design/Bike BK-6: a player on the bike riding along a lane is a moving leader: the car behind follows at the rider's
        /// speed (never closer than 0.3 m to the rear wheel, no stop, no horn); a rider standing still in the lane is a stopped leader again
        /// (the car stops, and the horn may sound after 6 s).</summary>
        static void RiderLeader(IwLaneGraph g)
        {
            int k = -1;
            for (int i = 0; i < g.SegCount; i++) { var sg = g.segs[i]; if (!sg.connector && sg.length > 90f && sg.stops.Length == 0) { k = i; break; } }
            Check("rider: a lane of 90 m without stops", k >= 0, k >= 0 ? g.segs[k].id : "none");
            if (k < 0) return;
            var sim = new IwTrafficSim(g) { Light = (sx, gr) => 0 };
            float side = g.segs[k].box == TlBox.Car ? 0.2f : 0f;          // riding near the lane centre: the car cannot squeeze past
            float rs = 30f, rv = 4.0f; int h = 0; Vector3 p = Vector3.zero, d = Vector3.forward;
            sim.hasPlayer = true; sim.playerRadius = 0.32f; sim.playerMode = TlPlayerMode.Riding; sim.playerHalfLength = 0.9f;
            var f = sim.Spawn(IwTrafficSim.VType.KeiTall, k, 2f, Mathf.Min(g.segs[k].speed, 8f), 5f);
            float minGap = float.MaxValue, minV = float.MaxValue; int horns = 0;
            for (int step = 0; step < 12f / Dt && rs < g.segs[k].length - 5f; step++)
            {
                g.Eval(k, rs, ref h, out p, out d);
                sim.player = p + IwTrafficSim.Left(d) * side; sim.playerVel = d * rv; sim.playerFwd = d;
                sim.Step(Dt);
                rs += rv * Dt;
                if (f.seg == k && Mathf.Abs(f.lateral) < 0.6f) minGap = Mathf.Min(minGap, (rs - 0.9f) - (f.s + f.Half));
                if (step * Dt > 6f) minV = Mathf.Min(minV, f.v);
                if (f.hornNow) horns++;
            }
            Check("rider: the car follows a rider at 4 m/s without stopping (speed after 6 s >= 2.5 m/s)", minV >= 2.5f && minV < 20f, "min speed " + minV.ToString("0.00"));
            Check("rider: never closer than 0.3 m to the bike's rear wheel", minGap > 0.3f, "min gap " + minGap.ToString("0.00") + " m");
            Check("rider: no horn at a moving rider", horns == 0, horns + " taps");
            // the rider stops in the lane: a stopped leader, the car stops behind the rear wheel
            sim.playerVel = Vector3.zero;
            float stopGap = float.MaxValue;
            for (int step = 0; step < 10f / Dt; step++)
            {
                sim.Step(Dt);
                if (f.seg == k) stopGap = Mathf.Min(stopGap, (rs - 0.9f) - (f.s + f.Half));
                if (f.hornNow) horns++;
            }
            Check("rider: stops behind a standing rider (speed < 0.05, gap > 0.15 m)", f.v < 0.05f && stopGap > 0.15f, "speed " + f.v.ToString("0.00") + ", gap " + stopGap.ToString("0.00"));
            Check("rider: horn at most once for a standing rider (after 6 s)", horns <= 1, horns + " taps");
            // walking mode is unchanged: the same rider position with Walking and a velocity is still a stopped leader
            // (settle as a walker first: a walker is a circle, a rider a 1.8 m segment, so the stop point differs by about 0.9 m; R2 #2)
            sim.playerMode = TlPlayerMode.Walking; sim.playerVel = Vector3.zero;
            for (int step = 0; step < 4f / Dt; step++) sim.Step(Dt);
            sim.playerVel = d * rv;
            float s1 = f.s;
            for (int step = 0; step < 2f / Dt; step++) sim.Step(Dt);
            Check("rider: Walking mode ignores the velocity (stopped leader)", f.s - s1 < 0.3f, "moved " + (f.s - s1).ToString("0.00") + " m");
        }

        /// <summary>BK-14: a car passes a rider who keeps left (>= 0.6 m off the lane centre) slowly and with room; Oncoming() sees a
        /// vehicle coming the other way.</summary>
        static void RiderPass(IwLaneGraph g)
        {
            int k = -1;
            for (int i = 0; i < g.SegCount; i++) { var sg = g.segs[i]; if (!sg.connector && sg.box == TlBox.Car && sg.length > 80f && sg.stops.Length == 0) { k = i; break; } }
            if (k < 0) for (int i = 0; i < g.SegCount; i++) { var sg = g.segs[i]; if (!sg.connector && sg.box == TlBox.Car && sg.length > 60f) { k = i; break; } }
            Check("pass: a car lane of 60 m or more", k >= 0, k >= 0 ? g.segs[k].id + " " + g.segs[k].length.ToString("0") + " m" : "none");
            if (k < 0) return;
            var sim = new IwTrafficSim(g) { Light = (sx, gr) => 0 };
            float rs = 22f, rv = 3.0f, side = 1.0f; int h = 0; Vector3 p = Vector3.zero, d = Vector3.forward;
            sim.hasPlayer = true; sim.playerRadius = 0.32f; sim.playerMode = TlPlayerMode.Riding; sim.playerHalfLength = 0.9f;
            var f = sim.Spawn(IwTrafficSim.VType.KeiTall, k, 2f, Mathf.Min(g.segs[k].speed, 8f), 5f);
            float maxAlong = 0f, minClear = float.MaxValue; bool passed = false; int horns = 0;
            float end = g.segs[k].length - IwTrafficSim.PassEndClear - 2f;
            for (int step = 0; step < 25f / Dt && rs < end; step++)
            {
                g.Eval(k, rs, ref h, out p, out d);
                sim.player = p + IwTrafficSim.Left(d) * side; sim.playerVel = d * rv; sim.playerFwd = d;
                sim.Step(Dt);
                rs += rv * Dt;
                if (f.seg != k) break;
                float front = f.s + f.Half, rear = f.s - f.Half;
                if (front > rs - 1.0f && rear < rs + 1.0f) maxAlong = Mathf.Max(maxAlong, f.v);    // alongside the bike
                for (int w = -1; w <= 1; w++) minClear = Mathf.Min(minClear, Clearance(f, sim.player + d * (0.9f * w), 0.32f));
                if (f.hornNow) horns++;
                if (rear > rs + 1.0f) { passed = true; break; }
            }
            Check("pass: the car passes a rider keeping 1.0 m left at 3 m/s (like the AI two-wheelers)", passed, "rider at " + rs.ToString("0.0") + ", car rear " + (f.s - f.Half).ToString("0.0"));
            Check("pass: alongside at no more than rider + 3 m/s (+0.3)", maxAlong <= rv + IwTrafficSim.PassSpeedMargin + 0.3f, "max " + maxAlong.ToString("0.00") + " m/s");
            Check("pass: never closer than 0.25 m to the rider", minClear > 0.25f, "min clearance " + minClear.ToString("0.00") + " m");
            Check("pass: no horn while passing", horns == 0, horns + " taps");
            // oncoming check (unit): a vehicle 20 m ahead facing us is oncoming, at 50 m it is not, one going our way never is
            var a = sim.V[0]; for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) if (sim.V[i].active) { a = sim.V[i]; break; }
            var b = sim.Spawn(IwTrafficSim.VType.KeiVan, k, Mathf.Min(g.segs[k].length - 1f, a.s + 30f), 0f, 0f);
            if (b != null)
            {
                b.fwd = -a.fwd; b.pos = a.pos + a.fwd * 20f + IwTrafficSim.Left(a.fwd) * -3f;
                bool on20 = sim.Oncoming(a, IwTrafficSim.PassOncoming);
                b.pos = a.pos + a.fwd * 50f;
                bool on50 = sim.Oncoming(a, IwTrafficSim.PassOncoming);
                b.pos = a.pos + a.fwd * 20f; b.fwd = a.fwd;
                bool same = sim.Oncoming(a, IwTrafficSim.PassOncoming);
                Check("pass: Oncoming sees a car 20 m ahead coming at us, not one 50 m ahead, not one going our way", on20 && !on50 && !same, on20 + " / " + on50 + " / " + same);
            }
            else Check("pass: Oncoming unit check could spawn a second car", false, "spawn refused");
        }

        /// <summary>A rider coming head-on or crossing the lane is a stopped leader: the car (on green) stops before them.</summary>
        static void RiderInTheWay(IwLaneGraph g)
        {
            int k = -1;
            for (int i = 0; i < g.SegCount; i++) { var sg = g.segs[i]; if (!sg.connector && sg.length > 90f && sg.stops.Length == 0) { k = i; break; } }
            if (k < 0) return;
            for (int mode = 0; mode < 3; mode++)
            {
                bool crossing = mode >= 1, angled = mode == 2;   // angled: crossing bike whose centre is 1.6 m left (outside the old circle), front wheel in the path
                string n = mode == 0 ? "oncoming" : mode == 1 ? "crossing" : "crossing off-centre (bike footprint)";
                var sim = new IwTrafficSim(g) { Light = (sx, gr) => 0 };
                sim.hasPlayer = true; sim.playerRadius = 0.32f; sim.playerMode = TlPlayerMode.Riding; sim.playerHalfLength = 0.9f;
                var f = sim.Spawn(IwTrafficSim.VType.KeiTall, k, 2f, Mathf.Min(g.segs[k].speed, 8f), 5f);
                float rs = 70f; int h = 0; Vector3 p, d;
                float minClear = float.MaxValue, vNear = -1f;
                for (int step = 0; step < 20f / Dt; step++)
                {
                    g.Eval(k, rs, ref h, out p, out d);
                    var fw = crossing ? -IwTrafficSim.Left(d) : -d;                     // the crossing bike rides from left to right
                    sim.player = p + (angled ? IwTrafficSim.Left(d) * 1.6f : Vector3.zero);
                    sim.playerFwd = fw;
                    sim.playerVel = fw * (crossing ? 4f : 3f);                           // crossing: stays put (a slow crossing)
                    sim.Step(Dt);
                    if (!crossing && rs - (f.s + f.Half) > 4.5f) rs -= 3f * Dt;      // head-on rider closes in, stops 4.5 m short
                    if (f.seg != k) break;
                    for (int w = -1; w <= 1; w++) minClear = Mathf.Min(minClear, Clearance(f, sim.player + fw * (0.9f * w), 0.32f));   // centre and both wheels
                    if (rs - (f.s + f.Half) < 5f && vNear < 0f) vNear = f.v;
                }
                Check("rider " + n + ": the green car stops before the rider (speed < 0.05)", f.v < 0.05f, "speed " + f.v.ToString("0.00") + ", near-speed " + vNear.ToString("0.00"));
                Check("rider " + n + ": never touches the rider (clearance > 0.1 m)", minClear > 0.1f, "min clearance " + minClear.ToString("0.00") + " m");
            }
        }

        /// <summary>Distance from the player's capsule (circle) to the vehicle's footprint rectangle (m, negative = inside).</summary>
        static float Clearance(IwTrafficSim.Veh f, Vector3 player, float r)
        {
            var rel = player - f.pos; rel.y = 0f;
            var right = new Vector3(f.fwd.z, 0f, -f.fwd.x);
            float lx = Mathf.Abs(Vector3.Dot(rel, right)) - f.spec.halfWidth, lz = Mathf.Abs(Vector3.Dot(rel, f.fwd)) - f.Half;
            float outside = new Vector2(Mathf.Max(lx, 0f), Mathf.Max(lz, 0f)).magnitude;
            float inside = Mathf.Min(Mathf.Max(lx, lz), 0f);
            return outside + inside - r;
        }

        // ------------------------------------------------------------------------------------------------ busy town
        static void BusyTown(IwLaneGraph g, IwSignalController sc)
        {
            var sim = new IwTrafficSim(g);
            sim.Seed(BusySeed);
            float clock = 0f;
            sim.Light = (s, gr) => sc.LightAt(s, gr, clock);
            sim.hasPlayer = false;
            var lanes = Enumerable.Range(0, g.SegCount).Where(i => !g.segs[i].connector).ToArray();
            int target = 24, finished = 0, crossOverlap = 0, sameSegOverlap = 0, spawned = 0;
            float minGap = float.MaxValue;
            var still = new float[IwTrafficSim.MaxVehicles];
            int stuck = 0;
            var rnd = new System.Random(5);
            for (int step = 0; step < 20 * 60 / Dt; step++)
            {
                clock += Dt;
                // keep the town full; trip ends and dead ends leave at once (nobody watches)
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { var f = sim.V[i]; if (f.active && f.wantsDespawn) { sim.Despawn(f); finished++; } }
                if (sim.ActiveCount < target && step % 10 == 0)
                {
                    int k = lanes[rnd.Next(lanes.Length)];
                    var t = (IwTrafficSim.VType)rnd.Next(IwTrafficSim.TypeCount);
                    if (sim.Spawn(t, k, (float)rnd.NextDouble() * g.segs[k].length, 3f, 14f) != null) spawned++;
                }
                sim.Step(Dt);
                float gap = MinGap(sim);
                if (gap < -0.05f && sameSegOverlap++ < 3)
                {
                    var a = sim.V[gapA]; var b = sim.V[gapB];
                    Debug.Log("FTF-INFO traffic overlap t " + clock.ToString("0.0") + " on " + g.segs[a.seg].id + ": #" + gapA + " " + a.type + " s " + a.s.ToString("0.00") + " v " + a.v.ToString("0.0") + " c " + a.committed + " age " + a.age.ToString("0") +
                              " / #" + gapB + " " + b.type + " s " + b.s.ToString("0.00") + " v " + b.v.ToString("0.0") + " c " + b.committed + " age " + b.age.ToString("0"));
                }
                minGap = Mathf.Min(minGap, gap);
                crossOverlap += CrossingConflicts(sim);
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
                {
                    var f = sim.V[i];
                    if (!f.active) { still[i] = 0f; continue; }
                    still[i] = f.v < 0.05f && !f.atDeadEnd ? still[i] + Dt : 0f;
                    if (still[i] > 180f)
                    {
                        stuck++; still[i] = -1e9f;
                        if (stuck == 1)
                            for (int q = 0; q < IwTrafficSim.MaxVehicles; q++)
                            {
                                var w = sim.V[q]; if (!w.active) continue;
                                Debug.Log("FTF-INFO traffic   all: #" + q + " " + w.type + " " + g.segs[w.seg].id + " s " + w.s.ToString("0.0") + " v " + w.v.ToString("0.0") + " next " + (w.next >= 0 ? g.segs[w.next].id : "-") +
                                          " c " + w.committed + " h " + w.holding + " wait " + w.waitTime.ToString("0") + " park " + w.parkS.ToString("0") + " dead " + w.atDeadEnd + " block " + w.blockCode + "/" + (w.blockArg >= 0 && w.blockArg < 1000 ? g.segs[w.blockArg].id : w.blockArg.ToString()));
                            }
                        if (stuck <= 8) Debug.Log("FTF-INFO traffic stuck: " + f.type + " on " + g.segs[f.seg].id + " s " + f.s.ToString("0.0") + "/" + g.segs[f.seg].length.ToString("0.0") +
                                                  " next " + (f.next >= 0 ? g.segs[f.next].id : "-") + " committed " + f.committed + " holding " + f.holding + " gap " + f.hardGap.ToString("0.0"));
                    }
                }
            }
            Check("busy town: no two vehicles overlap on a segment (20 min, 24 vehicles)", sameSegOverlap == 0, "min gap " + minGap.ToString("0.00") + " m, " + sameSegOverlap + " overlapping steps");
            Check("busy town: never two vehicles on crossing connectors at once", crossOverlap == 0, crossOverlap + " steps");
            Check("busy town: nobody waits more than 3 min", stuck == 0, stuck + " vehicles");
            Check("busy town: trips keep finishing", finished > 40, finished + " trips ended, " + spawned + " spawned");
        }

        static int CrossingConflicts(IwTrafficSim sim)
        {
            var g = sim.G; int n = 0;
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
            {
                var a = sim.V[i]; if (!a.active || !g.segs[a.seg].connector) continue;
                for (int j = i + 1; j < IwTrafficSim.MaxVehicles; j++)
                {
                    var b = sim.V[j]; if (!b.active || !g.segs[b.seg].connector || b.seg == a.seg) continue;
                    if (Array.IndexOf(g.segs[a.seg].conflicts, b.seg) < 0) continue;
                    if ((a.pos - b.pos).sqrMagnitude < 2.0f * 2.0f) n++;   // only a real meeting counts (merges share their end)
                }
            }
            return n;
        }

        // ------------------------------------------------------------------------------------------------ allocation
        static void NoAlloc(IwLaneGraph g, IwSignalController sc)
        {
            var sim = new IwTrafficSim(g);
            float clock = 0f;
            sim.Light = (s, gr) => sc.LightAt(s, gr, clock);
            sim.hasPlayer = true; sim.player = new Vector3(0f, 0f, 0f);
            var lanes = Enumerable.Range(0, g.SegCount).Where(i => !g.segs[i].connector).ToArray();
            var rnd = new System.Random(9);
            for (int i = 0; i < 60 && sim.ActiveCount < 20; i++) { int k = lanes[rnd.Next(lanes.Length)]; sim.Spawn((IwTrafficSim.VType)rnd.Next(8), k, (float)rnd.NextDouble() * g.segs[k].length, 5f, 14f); }
            for (int i = 0; i < 300; i++) { clock += Dt; sim.Step(Dt); }
            long before = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 3000; i++) { clock += Dt; sim.Step(Dt); }
            long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            Check("no allocation per step after warm-up", bytes == 0, bytes + " B in 3000 steps, " + sim.ActiveCount + " vehicles");
            // the same with a riding player moving through the town (moving leader, passing, oncoming checks)
            sim.playerMode = TlPlayerMode.Riding; sim.playerHalfLength = 0.9f;
            int lk = lanes[0]; int hh = 0; float ls = 0f; Vector3 lp, ld;
            for (int i = 0; i < 300; i++) { clock += Dt; ls = (ls + 4f * Dt) % g.segs[lk].length; g.Eval(lk, ls, ref hh, out lp, out ld); hh = 0; sim.player = lp + IwTrafficSim.Left(ld) * 0.9f; sim.playerVel = ld * 4f; sim.playerFwd = ld; sim.Step(Dt); }
            before = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 3000; i++) { clock += Dt; ls = (ls + 4f * Dt) % g.segs[lk].length; g.Eval(lk, ls, ref hh, out lp, out ld); hh = 0; sim.player = lp + IwTrafficSim.Left(ld) * 0.9f; sim.playerVel = ld * 4f; sim.playerFwd = ld; sim.Step(Dt); }
            bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            Check("no allocation per step with a riding player", bytes == 0, bytes + " B in 3000 steps, " + sim.ActiveCount + " vehicles");
        }
    
        // ================================================================================================ car rides (Design/CarRides)

        // ------------------------------------------------------------------------------------------------ level crossing (CR-1)
        const float RailLine = 100f;

        /// <summary>A synthetic straight lane of 200 m with a level crossing (TlStopKind.Rail) at 100 m and an exit (Sink) at its end.</summary>
        static IwLaneGraph RailGraph()
        {
            var g = ScriptableObject.CreateInstance<IwLaneGraph>();
            g.name = "RailTestGraph";
            g.segs = new[] { new TlSeg { id = "rail_test_f0", connector = false, box = TlBox.Car, speed = 11f, length = 200f, ptStart = 0, ptCount = 3,
                                         stops = new[] { new TlStop { s = RailLine, kind = TlStopKind.Rail, signal = 0, group = 0 } } } };
            g.pts = new[] { new Vector3(0f, 0f, 0f), new Vector3(0f, 0f, 100f), new Vector3(0f, 0f, 200f) };
            g.ptS = new[] { 0f, 100f, 200f };
            g.portals = new[] { new TlPortal { seg = 0, kind = TlPortalKind.Sink, s = 200f, lot = "" } };
            return g;
        }

        /// <summary>Per vehicle at the test crossing: seconds stood with the front bumper within 2.5 m of the line, the furthest front
        /// bumper before it had stood RailStopWait, the lowest speed in the last 20 m before the line, and when its rear crossed.</summary>
        struct RailTrack { public float stood, maxFrontBefore, minV, passedAt; public bool passed; }
        static RailTrack NewTrack() { return new RailTrack { minV = 99f, passedAt = -1f }; }

        static void TrackRail(IwTrafficSim.Veh f, ref RailTrack t, float now)
        {
            if (t.passed || f == null || !f.active) return;
            float front = f.s + f.Half;
            if (RailLine - front < 2.5f && f.v < 0.05f) t.stood += Dt;
            if (t.stood < IwTrafficSim.RailStopWait - 0.1f) t.maxFrontBefore = Mathf.Max(t.maxFrontBefore, front);
            if (front > RailLine - 20f && f.s - f.Half < RailLine) t.minV = Mathf.Min(t.minV, f.v);
            if (f.s - f.Half > RailLine) { t.passed = true; t.passedAt = now; }
        }

        static string Rail(RailTrack t) { return "stood " + t.stood.ToString("0.00") + " s at the line, front max " + t.maxFrontBefore.ToString("0.00") + " (line " + RailLine + "), min v " + t.minV.ToString("0.00") + ", crossed " + t.passed + " at " + t.passedAt.ToString("0.0") + " s"; }

        /// <summary>CR-1 / BUILD_PROMPT 8 R0 "RailStopOpen": with the barrier up every vehicle stops at the line for RailStopWait, once,
        /// then crosses; the car behind does the same; railFullStop off = the old behaviour; barrier down = held; barrier up again =
        /// the 2 s stop first.</summary>
        static void RailStopOpen()
        {
            var g = RailGraph();
            try
            {
                var sim = new IwTrafficSim(g) { Light = null, RailClosed = c => false };
                sim.hasPlayer = false;
                Check("level crossing: the full stop is on by default (CR-1)", sim.railFullStop, sim.railFullStop);
                var a = sim.Spawn(IwTrafficSim.VType.KeiTall, 0, 50f, 10f, 5f);
                var b = sim.Spawn(IwTrafficSim.VType.Hatch, 0, 25f, 10f, 5f);
                Check("level crossing: two cars on the test lane (50 m and 25 m, 10 m/s)", a != null && b != null, sim.ActiveCount);
                if (a == null || b == null) return;
                var ta = NewTrack(); var tb = NewTrack();
                float now = 0f;
                for (int step = 0; step < 60f / Dt && !(ta.passed && tb.passed); step++) { sim.Step(Dt); now += Dt; TrackRail(a, ref ta, now); TrackRail(b, ref tb, now); }
                Check("level crossing open: the first car stops at the line (front within 2.5 m, v < 0.05) for RailStopWait, then crosses",
                      ta.passed && ta.stood >= IwTrafficSim.RailStopWait - 0.1f && ta.maxFrontBefore <= RailLine + 0.05f, Rail(ta));
                Check("level crossing open: the car behind also stops at the line for RailStopWait, then crosses",
                      tb.passed && tb.stood >= IwTrafficSim.RailStopWait - 0.1f && tb.maxFrontBefore <= RailLine + 0.05f, Rail(tb));
                Check("level crossing open: each car stops once (the second crossed after the first)", tb.passedAt > ta.passedAt, ta.passedAt.ToString("0.0") + " / " + tb.passedAt.ToString("0.0") + " s");

                // railFullStop off: no stop at an open crossing
                var sim2 = new IwTrafficSim(g) { Light = null, RailClosed = c => false, railFullStop = false };
                sim2.hasPlayer = false;
                var c2 = sim2.Spawn(IwTrafficSim.VType.KeiTall, 0, 50f, 10f, 5f);
                var tc = NewTrack(); now = 0f;
                for (int step = 0; step < 30f / Dt && c2 != null && !tc.passed; step++) { sim2.Step(Dt); now += Dt; TrackRail(c2, ref tc, now); }
                Check("level crossing, railFullStop off: the car crosses without stopping (min speed > 5 m/s)", c2 != null && tc.passed && tc.stood == 0f && tc.minV > 5f, Rail(tc));

                // barrier down: held before the line; up again: still the 2 s stop, then on
                bool closed = true;
                var sim3 = new IwTrafficSim(g) { Light = null, RailClosed = c => closed };
                sim3.hasPlayer = false;
                var d = sim3.Spawn(IwTrafficSim.VType.KeiTall, 0, 50f, 10f, 5f);
                if (d == null) { Check("level crossing closed: car placed", false, "spawn refused"); return; }
                float maxFront = 0f;
                for (int step = 0; step < 30f / Dt; step++) { sim3.Step(Dt); maxFront = Mathf.Max(maxFront, d.s + d.Half); }
                Check("level crossing closed: the car holds before the line for 30 s (block code 4)", d.v < 0.05f && maxFront <= RailLine && d.blockCode == 4 && RailLine - (d.s + d.Half) < 2.5f,
                      "speed " + d.v.ToString("0.00") + ", front max " + maxFront.ToString("0.00") + ", block " + d.blockCode);
                closed = false;
                var td = NewTrack(); now = 0f;
                for (int step = 0; step < 20f / Dt && !td.passed; step++) { sim3.Step(Dt); now += Dt; TrackRail(d, ref td, now); }
                Check("level crossing: barrier up again, the car still stands RailStopWait at the line, then crosses", td.passed && td.stood >= IwTrafficSim.RailStopWait - 0.1f, Rail(td));
            }
            finally { UnityEngine.Object.DestroyImmediate(g); }
        }

        // ------------------------------------------------------------------------------------------------ player out of the sim
        /// <summary>BUILD_PROMPT 6.1 / 8 R0 "PlayerOutOfSim": hasPlayer false skips all player code (a car drives through where the
        /// player stands, no braking); the same set-up with hasPlayer true stops (control). PlayerInSim defaults to true.</summary>
        static void PlayerOutOfSim(IwLaneGraph g)
        {
            Check("player out of sim: IwTrafficSystem.PlayerInSim defaults to true", IwTrafficSystem.PlayerInSim, IwTrafficSystem.PlayerInSim);
            int k = -1;
            for (int i = 0; i < g.SegCount; i++) { var s = g.segs[i]; if (!s.connector && s.box == TlBox.Car && s.length > 70f && s.stops.Length == 0) { k = i; break; } }
            if (k < 0) for (int i = 0; i < g.SegCount; i++) { var s = g.segs[i]; if (!s.connector && s.length > 70f) { k = i; break; } }
            Check("player out of sim: a lane longer than 70 m", k >= 0, k >= 0 ? g.segs[k].id : "none");
            if (k < 0) return;
            for (int pass = 0; pass < 2; pass++)
            {
                bool inSim = pass == 1;
                var sim = new IwTrafficSim(g) { Light = (s, gr) => 0 };
                int h = 0; Vector3 p, d;
                g.Eval(k, 60f, ref h, out p, out d);
                sim.player = p; sim.playerRadius = 0.3f; sim.hasPlayer = inSim;
                float v0 = Mathf.Min(g.segs[k].speed, 8f);
                var f = sim.Spawn(IwTrafficSim.VType.KeiTall, k, 5f, v0, 5f);
                if (f == null) { Check("player out of sim: car placed", false, g.segs[k].id); return; }
                float minV = float.MaxValue, minClear = float.MaxValue; bool through = false;
                for (int step = 0; step < 15f / Dt && !through; step++)
                {
                    sim.Step(Dt);
                    if (f.seg == k && f.s > 15f && f.s < 50f) minV = Mathf.Min(minV, f.v);
                    minClear = Mathf.Min(minClear, Clearance(f, p, 0.3f));
                    if (f.seg != k || f.s - f.Half > 61f) through = true;
                }
                if (!inSim)
                    Check("player out of sim: with hasPlayer false a car drives through the player's spot without braking", through && minClear < 0f && minV > 0.7f * v0,
                          "through " + through + ", min clearance " + minClear.ToString("0.00") + " m, min speed " + minV.ToString("0.00") + " of " + v0.ToString("0.0"));
                else
                    Check("player out of sim: the same car with hasPlayer true stops before the player (control)", !through && f.v < 0.05f && minClear > 0.15f,
                          "through " + through + ", speed " + f.v.ToString("0.00") + ", min clearance " + minClear.ToString("0.00") + " m");
            }
        }

        // ------------------------------------------------------------------------------------------------ route planner (6.2)
        /// <summary>Reference shortest costs (Bellman-Ford, same cost as the planner: length + ConnectorPenalty per connector) from (a, fromS)
        /// to the start of every segment.</summary>
        static void RefDist(IwLaneGraph g, IwTrafficSim.VType t, int a, float fromS, float[] dist)
        {
            int n = g.SegCount;
            for (int i = 0; i < n; i++) dist[i] = float.MaxValue;
            var ga = g.segs[a];
            for (int j = 0; j < ga.next.Length; j++) { int k = ga.next[j]; if (IwTrafficSim.Fits(t, g.segs[k].box)) dist[k] = Mathf.Min(dist[k], Mathf.Max(0f, ga.length - fromS)); }
            for (bool changed = true; changed;)
            {
                changed = false;
                for (int u = 0; u < n; u++)
                {
                    if (dist[u] == float.MaxValue) continue;
                    var gu = g.segs[u];
                    float du = dist[u] + gu.length + (gu.connector ? IwRoutePlanner.ConnectorPenalty : 0f);
                    for (int j = 0; j < gu.next.Length; j++) { int k = gu.next[j]; if (IwTrafficSim.Fits(t, g.segs[k].box) && du < dist[k] - 1e-4f) { dist[k] = du; changed = true; } }
                }
            }
        }

        /// <summary>Checks one planned route; null when it is right, else why not. cost = the planner's cost of the route.</summary>
        static string RouteError(IwLaneGraph g, IwTrafficSim.VType t, int[] route, int n, int a, float fs, int b, float ts, float metres, out float cost)
        {
            cost = 0f;
            if (route[0] != a) return "starts on " + g.segs[route[0]].id + " not " + g.segs[a].id;
            if (route[n - 1] != b) return "ends on " + g.segs[route[n - 1]].id + " not " + g.segs[b].id;
            for (int i = 0; i < n; i++) if (!IwTrafficSim.Fits(t, g.segs[route[i]].box)) return g.segs[route[i]].id + " does not fit " + t;
            for (int i = 0; i + 1 < n; i++) if (Array.IndexOf(g.segs[route[i]].next, route[i + 1]) < 0) return g.segs[route[i]].id + " does not lead to " + g.segs[route[i + 1]].id;
            float want;
            if (n == 1) { want = ts - fs; cost = want; }
            else
            {
                want = g.segs[a].length - fs + ts; cost = want;
                for (int i = 1; i < n - 1; i++) { var sg = g.segs[route[i]]; want += sg.length; cost += sg.length + (sg.connector ? IwRoutePlanner.ConnectorPenalty : 0f); }
            }
            if (!(metres > 0f)) return "metres " + metres;
            if (Mathf.Abs(metres - want) > 0.05f) return "metres " + metres.ToString("0.00") + " but the route is " + want.ToString("0.00");
            return null;
        }

        /// <summary>BUILD_PROMPT 6.2 / 8 R1: the planner on the real graph.</summary>
        static void Planner(IwLaneGraph g)
        {
            var pl = new IwRoutePlanner(g);
            var route = new int[IwTrafficSim.MaxRoute];
            var lanes = Enumerable.Range(0, g.SegCount).Where(i => !g.segs[i].connector).ToArray();
            var refd = new float[g.SegCount];
            var keiOk = new bool[g.SegCount, g.SegCount];
            foreach (var t in new[] { IwTrafficSim.VType.KeiTall, IwTrafficSim.VType.Hatch })
            {
                int planned = 0, none = 0, bad = 0, missed = 0, longer = 0; string why = "";
                foreach (int a in lanes)
                {
                    if (!IwTrafficSim.Fits(t, g.segs[a].box)) continue;
                    float fs = g.segs[a].length * 0.5f;
                    RefDist(g, t, a, fs, refd);
                    foreach (int b in lanes)
                    {
                        if (b == a || !IwTrafficSim.Fits(t, g.segs[b].box)) continue;
                        float ts = g.segs[b].length * 0.5f, m;
                        int n = pl.Plan(t, a, fs, b, ts, route, out m);
                        if (n == 0)
                        {
                            none++;
                            if (refd[b] < float.MaxValue) { missed++; if (why == "") why = "no route " + g.segs[a].id + " -> " + g.segs[b].id + " but one exists"; }
                            continue;
                        }
                        planned++;
                        if (t == IwTrafficSim.VType.KeiTall) keiOk[a, b] = true;
                        else if (!keiOk[a, b]) { bad++; if (why == "") why = "a Hatch reaches " + g.segs[a].id + " -> " + g.segs[b].id + ", a kei car not"; }
                        float cost;
                        string e = RouteError(g, t, route, n, a, fs, b, ts, m, out cost);
                        if (e != null) { bad++; if (why == "") why = g.segs[a].id + " -> " + g.segs[b].id + ": " + e; continue; }
                        if (cost > refd[b] + ts + 0.05f) { longer++; if (why == "") why = g.segs[a].id + " -> " + g.segs[b].id + " costs " + cost.ToString("0.0") + ", shortest " + (refd[b] + ts).ToString("0.0"); }
                    }
                }
                Check("planner " + t + ": every route on the real graph is connected, starts and ends right, fits the type, metres right", planned > 0 && bad == 0,
                      planned + " routes, " + none + " pairs without a way, " + bad + " wrong" + (why != "" ? "; " + why : ""));
                Check("planner " + t + ": shortest (length + " + IwRoutePlanner.ConnectorPenalty + " m per connector) and no way missed (reference Bellman-Ford)", planned > 0 && missed == 0 && longer == 0,
                      missed + " missed, " + longer + " longer than the reference" + (why != "" ? "; " + why : ""));
            }
            // a full-size car never gets a route onto a kei-only lane
            int keiLane = -1, keiBad = 0, keiPairs = 0;
            foreach (int a in lanes) if (g.segs[a].box == TlBox.Kei) { keiLane = a; break; }
            if (keiLane >= 0)
                foreach (int a in lanes)
                {
                    if (g.segs[a].box == TlBox.Kei) continue;
                    float m;
                    keiPairs++;
                    if (pl.Plan(IwTrafficSim.VType.Hatch, a, 1f, keiLane, 1f, route, out m) != 0) keiBad++;
                }
            if (keiLane >= 0) Check("planner: a Hatch gets no route onto a kei-only lane", keiBad == 0, g.segs[keiLane].id + ": " + keiBad + " of " + keiPairs + " starts got one");
            // same lane: ahead = one segment; behind = round the block (more than one segment, starts and ends on it)
            int loops = 0, badLoop = 0, aheadBad = 0; string lw = "";
            foreach (int a in lanes)
            {
                float L = g.segs[a].length; if (L < 20f) continue;
                float m;
                int n = pl.Plan(IwTrafficSim.VType.KeiTall, a, 0.2f * L, a, 0.8f * L, route, out m);
                if (n != 1 || route[0] != a || Mathf.Abs(m - 0.6f * L) > 0.05f) { aheadBad++; if (lw == "") lw = g.segs[a].id + " ahead: " + n + " segments, " + m.ToString("0.0") + " m"; }
                n = pl.Plan(IwTrafficSim.VType.KeiTall, a, 0.8f * L, a, 0.2f * L, route, out m);
                if (n == 0) continue;
                loops++;
                float cost;
                string e = n > 1 ? RouteError(g, IwTrafficSim.VType.KeiTall, route, n, a, 0.8f * L, a, 0.2f * L, m, out cost) : "1 segment";
                if (e != null || m <= 0.4f * L) { badLoop++; if (lw == "") lw = g.segs[a].id + " behind: " + (e ?? "metres " + m.ToString("0.0")); }
            }
            Check("planner: a goal ahead on the same lane is that lane alone", aheadBad == 0, aheadBad + " wrong" + (lw != "" ? "; " + lw : ""));
            Check("planner: a goal behind on the same lane goes round the block (route longer than 1 segment)", loops > 0 && badLoop == 0, loops + " lanes can go round, " + badLoop + " wrong" + (lw != "" ? "; " + lw : ""));
            // NearestLanePoint: a point on a lane snaps to that lane (a single carriageway may give its other direction, at the same spot)
            int snaps = 0, exact = 0, snapBad = 0, carOnKei = 0; string sw = "";
            foreach (int a in lanes)
            {
                var sg = g.segs[a]; if (sg.ptCount < 2) continue;
                int h = 0; Vector3 p, d;
                g.Eval(a, sg.length * 0.5f, ref h, out p, out d);
                int seg; float s;
                bool ok = pl.NearestLanePoint(p + Vector3.up * 0.7f, IwTrafficSim.VType.KeiTall, false, out seg, out s);
                snaps++;
                Vector3 q = p;
                if (ok) { int h2 = 0; Vector3 d2; g.Eval(seg, s, ref h2, out q, out d2); }
                float dist = new Vector2(q.x - p.x, q.z - p.z).magnitude;
                bool same = ok && seg == a && Mathf.Abs(s - sg.length * 0.5f) < 0.05f;
                if (same) exact++;
                if (!ok || dist > 0.01f || (!same && sg.shared < 0)) { snapBad++; if (sw == "") sw = sg.id + " -> " + (ok ? g.segs[seg].id + " s " + s.ToString("0.00") : "none") + ", " + dist.ToString("0.000") + " m off"; }
                if (sg.box == TlBox.Kei && pl.NearestLanePoint(p, IwTrafficSim.VType.Hatch, false, out seg, out s) && g.segs[seg].box == TlBox.Kei) carOnKei++;
            }
            Check("planner: NearestLanePoint snaps a point on a lane to that lane (within 1 cm)", snaps > 0 && snapBad == 0, snaps + " lanes, " + exact + " exact" + (sw != "" ? "; " + sw : ""));
            Check("planner: NearestLanePoint for a Hatch never picks a kei-only lane", carOnKei == 0, carOnKei + " kei lanes picked");
            long before = GC.GetAllocatedBytesForCurrentThread();
            float mm; int s0; float ss;
            for (int i = 0; i < 50; i++) { pl.Plan(IwTrafficSim.VType.KeiTall, lanes[0], 1f, lanes[lanes.Length - 1], 1f, route, out mm); pl.NearestLanePoint(Vector3.zero, IwTrafficSim.VType.KeiTall, true, out s0, out ss); }
            long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            Check("planner: no allocation per Plan / NearestLanePoint call", bytes == 0, bytes + " B in 50 + 50 calls");
        }

        // ------------------------------------------------------------------------------------------------ helpers for ride tests
        /// <summary>Three lanes in a row (k0 -> connector -> k1 -> connector -> k2) for ride routes: no single carriageways, no stop
        /// before the lane end, k0 a good start for a kei car. Public: CarRideTests (Game) use it too.</summary>
        public static bool FindChain(IwLaneGraph g, out int k0, out int k1, out int k2)
        {
            k0 = k1 = k2 = -1;
            var sim = new IwTrafficSim(g);
            float[][] mins = { new[] { 70f, 60f, 40f }, new[] { 60f, 45f, 30f } };
            foreach (var mn in mins)
                for (int a = 0; a < g.SegCount; a++)
                {
                    if (!ChainLane(g, a, mn[0]) || sim.BadStart(a, IwTrafficSim.VType.KeiTall) || sim.deadEnd[a]) continue;
                    foreach (int c1 in g.segs[a].next)
                    {
                        if (g.segs[c1].next.Length == 0) continue;
                        int b = g.segs[c1].next[0];
                        if (b == a || !ChainLane(g, b, mn[1]) || sim.deadEnd[b]) continue;
                        foreach (int c2 in g.segs[b].next)
                        {
                            if (g.segs[c2].next.Length == 0) continue;
                            int c = g.segs[c2].next[0];
                            if (c == a || c == b || !ChainLane(g, c, mn[2])) continue;
                            k0 = a; k1 = b; k2 = c; return true;
                        }
                    }
                }
            return false;
        }

        static bool ChainLane(IwLaneGraph g, int k, float minLen)
        {
            var s = g.segs[k];
            if (s.connector || s.shared >= 0 || s.length < minLen || s.ptCount < 2) return false;
            foreach (var st in s.stops) if (st.s < s.length - 0.5f) return false;     // no mid-lane stop (a level crossing)
            return true;
        }

        /// <summary>Plans a route from (seg, s) through (segs[i], ss[i]) like IwTrafficSystem.BuildRoute: the stops' route indices go to
        /// ridx. Returns the route length (0: no way); metres = driven metres to the last point.</summary>
        static int PlanThrough(IwLaneGraph g, IwRoutePlanner pl, IwTrafficSim.VType t, int seg, float s, int[] segs, float[] ss, int n, int[] route, int[] ridx, out float metres)
        {
            metres = 0f;
            var leg = new int[IwTrafficSim.MaxRoute];
            int len = 0; route[len++] = seg;
            int cs = seg; float css = s;
            for (int i = 0; i < n; i++)
            {
                float m;
                int ln = pl.Plan(t, cs, css, segs[i], ss[i], leg, out m);
                if (ln == 0 || len + ln - 1 > route.Length) return 0;
                for (int j = 1; j < ln; j++) route[len++] = leg[j];
                ridx[i] = len - 1; metres += m; cs = segs[i]; css = ss[i];
            }
            return len;
        }

        static float KerbFor(IwLaneGraph g, int seg) { return g.segs[seg].box == TlBox.Car ? IwTrafficSim.KerbOffsetCar : IwTrafficSim.KerbOffsetKei; }

        // ------------------------------------------------------------------------------------------------ pinned ride, sim level (6.1)
        /// <summary>BUILD_PROMPT 6.1 / 8 R1: a pinned kei car on a planned route with a kerb stop (dwell 2 s), an exit mark, a hold stop and
        /// a last kerb stop: it stops within 0.5 m of each stop, pulls KerbOffset to the kerb, shows hazards while it stands, leaves only
        /// after the dwell / the release, never stops at the exit, never wants to be removed and holds at the end; Unpin makes it ordinary
        /// traffic; JumpToStop puts it at a stop. realSignals: the real signal plans instead of green everywhere.</summary>
        static void PinnedRide(IwLaneGraph g, IwSignalController sc, bool realSignals)
        {
            string tag = realSignals ? "pinned ride (real signals)" : "pinned ride";
            int k0, k1, k2;
            if (!FindChain(g, out k0, out k1, out k2)) { Check(tag + ": three lanes in a row for a route", false, "none found"); return; }
            var sim = new IwTrafficSim(g);
            float clock = 0f;
            if (realSignals) sim.Light = (s, gr) => sc.LightAt(s, gr, clock); else sim.Light = (s, gr) => 0;
            sim.hasPlayer = false;
            var pl = new IwRoutePlanner(g);
            float L1 = g.segs[k1].length, L2 = g.segs[k2].length;
            var segs = new[] { k0, k0, k1, k2 };
            var ss = new[] { 30f, 50f, L1 * 0.5f, L2 * 0.5f };
            var route = new int[IwTrafficSim.MaxRoute]; var ridx = new int[4];
            float metres;
            int len = PlanThrough(g, pl, IwTrafficSim.VType.KeiTall, k0, 3f, segs, ss, 4, route, ridx, out metres);
            Check(tag + ": a route over three lanes (" + g.segs[k0].id + ", " + g.segs[k1].id + ", " + g.segs[k2].id + ")", len >= 5, len + " segments, " + metres.ToString("0.0") + " m");
            if (len == 0) return;
            var stops = new IwTrafficSim.RideStop[4];
            stops[0] = new IwTrafficSim.RideStop { routeIdx = ridx[0], s = ss[0], dwell = 2f, kerb = true };
            stops[1] = new IwTrafficSim.RideStop { routeIdx = ridx[1], s = ss[1], exit = true };
            stops[2] = new IwTrafficSim.RideStop { routeIdx = ridx[2], s = ss[2], hold = true };
            stops[3] = new IwTrafficSim.RideStop { routeIdx = ridx[3], s = ss[3], kerb = true };
            var f = sim.Spawn(IwTrafficSim.VType.KeiTall, k0, 3f, 0f, 5f);
            if (f == null) { Check(tag + ": car placed", false, "spawn refused"); return; }
            bool pinOk = sim.Pin(f, route, len, stops, 4);
            Check(tag + ": Pin takes the planned route (next = route[1], route length = planned metres)", pinOk && f.pinned && f.next == route[1] && Mathf.Abs(sim.RouteLength(f) - metres) < 0.05f,
                  "pinned " + f.pinned + ", next " + (f.next >= 0 ? g.segs[f.next].id : "-") + ", route length " + sim.RouteLength(f).ToString("0.00") + " / " + metres.ToString("0.00"));
            if (!pinOk) return;
            if (!realSignals)
            {
                var broken = new[] { k0, k2 };
                var wrongStart = new[] { k1 };
                bool r1 = sim.Pin(f, broken, 2, stops, 0), r2 = sim.Pin(f, wrongStart, 1, stops, 0);
                Check(tag + ": Pin refuses a route that is not connected or does not start on the vehicle's segment, and changes nothing", !r1 && !r2 && f.pinned && f.routeLen == len && f.stopCount == 4,
                      r1 + " / " + r2 + ", route " + f.routeLen + ", stops " + f.stopCount);
            }

            var reached = new bool[4]; var err = new float[4]; var stood = new float[4]; var latMax = new float[4]; var latAbs = new float[4];
            var leftAfter = new float[] { -1f, -1f, -1f, -1f };
            bool prevAt = false, hazOffAtStop = false, hazDriving = false, despawn = false, exitStop = false, exitSeen = false, lost = false, holdOk = false, movedAtStop = false;
            int atIdx = -1; float t = 0f, releasedAt = -1f, leftBAt = -1f;
            float maxT = realSignals ? 900f : 400f;
            for (int step = 0; step < maxT / Dt; step++)
            {
                clock += Dt; t += Dt;
                sim.Step(Dt);
                if (!f.active || !f.pinned) { lost = true; break; }
                if (f.wantsDespawn) despawn = true;
                if (f.exitPassed) exitSeen = true;
                if (f.atStop)
                {
                    int i = f.stopIdx;
                    if (!prevAt) { atIdx = i; reached[i] = true; err[i] = Mathf.Abs(f.RouteMetres - sim.StopMetres(f, i)); if (f.stops[i].exit) exitStop = true; }
                    stood[i] += Dt;
                    if (!f.hazards) hazOffAtStop = true;
                    if (f.v > 0.05f) movedAtStop = true;
                    latMax[i] = Mathf.Max(latMax[i], f.lateral); latAbs[i] = Mathf.Max(latAbs[i], Mathf.Abs(f.lateral));
                    if (i == 2 && f.holdAtStop && stood[2] >= 6f) { holdOk = true; f.holdAtStop = false; releasedAt = t; }
                    if (i == 3 && stood[3] >= 8f) break;
                }
                else
                {
                    if (prevAt && atIdx >= 0) { leftAfter[atIdx] = stood[atIdx]; if (atIdx == 2) leftBAt = t; }
                    if (f.hazards && f.stopIdx < f.stopCount && (!f.stops[f.stopIdx].kerb || f.stopDist > IwTrafficSim.KerbApproach + 0.5f)) hazDriving = true;
                }
                prevAt = f.atStop;
            }
            string st = "reached " + string.Join("/", reached.Select(x => x ? "y" : "n").ToArray()) + " after " + t.ToString("0") + " s, errors " + string.Join("/", err.Select(x => x.ToString("0.00")).ToArray()) + " m";
            Check(tag + ": reaches the kerb stop, the hold stop and the last stop, each within 0.5 m of the stop point",
                  !lost && reached[0] && reached[2] && reached[3] && err[0] < 0.5f && err[2] < 0.5f && err[3] < 0.5f, st + (lost ? ", LOST its pin" : ""));
            Check(tag + ": the exit mark is passed (exitPassed) and never stopped at", exitSeen && !exitStop && !reached[1], "exitPassed " + exitSeen + ", stopped there " + exitStop);
            Check(tag + ": pulls to the kerb at kerb stops (lateral reaches KerbOffset), stays central at the other stop",
                  latMax[0] >= KerbFor(g, k0) - 0.02f && latMax[3] >= KerbFor(g, k2) - 0.02f && latAbs[2] < 0.05f,
                  "lateral " + latMax[0].ToString("0.00") + " / " + latAbs[2].ToString("0.00") + " / " + latMax[3].ToString("0.00") + ", kerb offsets " + KerbFor(g, k0) + " / " + KerbFor(g, k2));
            Check(tag + ": hazards on while standing at a stop, off while driving away from kerb stops", !hazOffAtStop && !hazDriving, "off at a stop " + hazOffAtStop + ", on while driving " + hazDriving);
            Check(tag + ": stands still at stops and leaves the kerb stop only after its 2 s dwell (and promptly)", !movedAtStop && leftAfter[0] >= 2f - 0.05f && leftAfter[0] <= 2f + 0.1f,
                  "left after " + leftAfter[0].ToString("0.00") + " s, moved at a stop " + movedAtStop);
            Check(tag + ": stays at the hold stop until holdAtStop is cleared, then leaves", holdOk && leftAfter[2] >= 6f - 0.05f && leftBAt >= 0f && leftBAt - releasedAt <= 0.1f,
                  "held " + holdOk + ", stood " + leftAfter[2].ToString("0.00") + " s, left " + (leftBAt - releasedAt).ToString("0.00") + " s after the release");
            Check(tag + ": holds at the last stop (8 s, speed 0, still pinned)", f.atStop && f.stopIdx == 3 && f.v == 0f && stood[3] >= 8f - Dt && f.pinned,
                  "at stop " + f.atStop + " #" + f.stopIdx + ", v " + f.v.ToString("0.00") + ", stood " + stood[3].ToString("0.0"));
            Check(tag + ": never wants to be removed (no trip end, no dead-end give-up)", !despawn, despawn);
            Check(tag + ": RouteMetres = RouteLength at the last stop", Mathf.Abs(f.RouteMetres - sim.RouteLength(f)) < 0.5f, f.RouteMetres.ToString("0.00") + " / " + sim.RouteLength(f).ToString("0.00"));
            if (realSignals) return;

            // Unpin: ordinary traffic again
            sim.Unpin(f);
            int seg0 = f.seg; float s0 = f.s;
            bool clean = !f.pinned && f.routeLen == 0 && f.stopCount == 0 && !f.hazards && !f.atStop && (f.next >= 0 || g.segs[f.seg].next.Length == 0);
            for (int step = 0; step < 10f / Dt; step++) sim.Step(Dt);
            Check("pinned ride: Unpin makes it ordinary traffic (no route, no stops, a next chosen) and it drives on", clean && (f.seg != seg0 || f.s > s0 + 2f),
                  "clean " + clean + ", moved from " + g.segs[seg0].id + " " + s0.ToString("0.0") + " to " + g.segs[f.seg].id + " " + f.s.ToString("0.0"));

            // JumpToStop
            var f2 = sim.Spawn(IwTrafficSim.VType.KeiTall, k0, 3f, 0f, 3f);
            if (f2 == null || !sim.Pin(f2, route, len, stops, 4)) { Check("pinned ride: JumpToStop vehicle placed and pinned", false, f2 == null ? "spawn refused" : "pin refused"); return; }
            bool j2 = sim.JumpToStop(f2, 2);
            bool at2 = j2 && f2.seg == route[ridx[2]] && f2.routeIdx == ridx[2] && Mathf.Abs(f2.s - ss[2]) < 0.01f && f2.v == 0f && f2.stopIdx == 2;
            sim.Step(Dt);
            bool stand2 = f2.atStop && f2.stopIdx == 2 && f2.holdAtStop;
            bool j1 = sim.JumpToStop(f2, 1);
            bool skipExit = j1 && f2.seg == k0 && f2.stopIdx == 2 && !f2.atStop;
            bool j0 = sim.JumpToStop(f2, 0);
            bool kerb0 = j0 && f2.stopIdx == 0 && Mathf.Abs(f2.lateral - KerbFor(g, k0)) < 1e-4f;
            bool refuse = !sim.JumpToStop(f2, 4) && !sim.JumpToStop(f2, -1) && !sim.JumpToStop(null, 0) && !sim.JumpToStop(f, 0);
            Check("pinned ride: JumpToStop puts the car at a stop (segment, s, standing), the next step it is at the stop", at2 && stand2, "at " + at2 + ", standing " + stand2);
            Check("pinned ride: JumpToStop to an exit mark counts the mark as passed; to a kerb stop puts it at the kerb; bad indices and unpinned cars are refused",
                  skipExit && kerb0 && refuse, skipExit + " / " + kerb0 + " / " + refuse);

            // review CR-R1 #2: the player standing on the lane at the pick-up: the car rolls up behind them and counts as arrived
            Vector3 stop0 = f2.pos;
            sim.Despawn(f2);
            var f3 = sim.Spawn(IwTrafficSim.VType.KeiTall, k0, 3f, 0f, 5f);
            var holdStops = new IwTrafficSim.RideStop[2];
            holdStops[0] = new IwTrafficSim.RideStop { routeIdx = ridx[0], s = ss[0], hold = true };
            holdStops[1] = stops[3];
            if (f3 == null || !sim.Pin(f3, route, len, holdStops, 2)) { Check("pinned ride: player at the stop, vehicle placed", false, "spawn or pin refused"); return; }
            sim.hasPlayer = true; sim.player = stop0; sim.playerVel = Vector3.zero; sim.playerMode = TlPlayerMode.Walking;
            bool arrived = false; float tp = 0f; int horns = 0;
            for (int step = 0; step < 60f / Dt && !arrived; step++) { sim.Step(Dt); tp += Dt; if (f3.hornNow) horns++; arrived = f3.atStop && f3.stopIdx == 0; }
            Vector3 dp = sim.player - f3.pos; dp.y = 0f;
            Check("pinned ride: the player standing at the pick-up: the car stops behind them, counts as arrived, does not honk",
                  arrived && dp.magnitude > f3.Half + sim.playerRadius && horns == 0, "arrived " + arrived + " after " + tp.ToString("0.0") + " s, " + dp.magnitude.ToString("0.00") + " m from the player, horns " + horns);
            sim.hasPlayer = false;
        }

        // ------------------------------------------------------------------------------------------------ rides through the system (6.3)
        static readonly string[] TestHotspots = { "Hotspot_DoorOutside", "Hotspot_DoorInside", "Hotspot_Belt", "Hotspot_Window", "Hotspot_Radio", "Hotspot_GloveBox", "Hotspot_Visor" };

        /// <summary>A body template made in code (inactive): IwVehicleRig with the kei tall sizes. Public: CarRideTests use it.</summary>
        public static GameObject MakeRigTemplate(string name)
        {
            var go = new GameObject(name);
            go.SetActive(false);
            var rig = go.AddComponent<IwVehicleRig>();
            rig.type = (int)IwTrafficSim.VType.KeiTall; rig.length = 3.4f; rig.width = 1.48f; rig.wheelbase = 2.52f;
            return go;
        }

        /// <summary>A ride body template made in code: the rig plus an IwCabin with a front_left seat (eye 1.25 m up, 0.36 m left) and the
        /// seven Hotspot_* children (trigger boxes) the game puts its cabin controls on. Public: CarRideTests use it.</summary>
        public static GameObject MakeRideBodyTemplate(string name)
        {
            var go = MakeRigTemplate(name);
            var cab = go.AddComponent<IwCabin>();
            var sg = new GameObject("Seat_front_left"); sg.transform.SetParent(go.transform, false); sg.transform.localPosition = new Vector3(-0.36f, 1.25f, 0.05f);
            var seat = sg.AddComponent<IwSeatAnchor>(); seat.id = "front_left"; seat.yawLimit = 110f; seat.phoneAllowed = true;
            cab.seats = new[] { seat };
            for (int i = 0; i < TestHotspots.Length; i++)
            {
                var h = new GameObject(TestHotspots[i]); h.transform.SetParent(go.transform, false); h.transform.localPosition = new Vector3(-0.5f, 1f, 0.1f * i);
                var bc = h.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = Vector3.one * 0.15f;
            }
            return go;
        }

        /// <summary>An IwTrafficSystem set up in edit mode (Setup, manual spawning) with a pool of kei tall bodies and optional ride bodies.
        /// Public: CarRideTests use it.</summary>
        public static IwTrafficSystem MakeSystem(IwLaneGraph g, GameObject keiTemplate, GameObject rideBodyTemplate, out GameObject root)
        {
            root = new GameObject("RideTestTraffic");
            var sys = root.AddComponent<IwTrafficSystem>();
            sys.graph = g; sys.manualSpawn = true; sys.seed = 4242;
            sys.types = new IwTrafficSystem.TypeEntry[IwTrafficSim.TypeCount];
            sys.types[(int)IwTrafficSim.VType.KeiTall] = new IwTrafficSystem.TypeEntry { name = "kei_tall_test", prefab = keiTemplate, pool = 4 };
            sys.rideBodyPrefabs = rideBodyTemplate != null ? new[] { rideBodyTemplate } : new GameObject[0];
            sys.Setup();
            return sys;
        }

        /// <summary>Removes every vehicle (bodies back to their pools).</summary>
        public static void ClearTraffic(IwTrafficSystem sys)
        {
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { var v = sys.Sim.V[i]; if (v.active) sys.Release(v); }
        }

        static Vector3 LanePoint(IwLaneGraph g, int k, float s) { int h = 0; Vector3 p, d; g.Eval(k, s, ref h, out p, out d); return p; }

        /// <summary>Pick-up (kerb, hold) at 0.4 of k0, an exit mark at 0.8 of k0, a kerb stop with 2 s dwell at 0.6 of k1, the last kerb
        /// stop at 0.5 of k2, as world points (the system snaps them).</summary>
        static IwRideRequest ChainRequest(IwLaneGraph g, int k0, int k1, int k2, GameObject body, string id)
        {
            float L0 = g.segs[k0].length, L1 = g.segs[k1].length, L2 = g.segs[k2].length;
            return new IwRideRequest
            {
                type = IwTrafficSim.VType.KeiTall, bodyPrefab = body, id = id,
                stops = new[]
                {
                    new IwRideStopDef { point = LanePoint(g, k0, 0.4f * L0), kerb = true, hold = true, id = "pickup" },
                    new IwRideStopDef { point = LanePoint(g, k0, 0.8f * L0), exit = true, id = "mark" },
                    new IwRideStopDef { point = LanePoint(g, k1, 0.6f * L1), kerb = true, dwell = 2f, id = "mid" },
                    new IwRideStopDef { point = LanePoint(g, k2, 0.5f * L2), kerb = true, id = "drop" },
                }
            };
        }

        /// <summary>BUILD_PROMPT 6.3 / 8 R1: rides through IwTrafficSystem in edit mode (Setup + StepForTests).</summary>
        static void SystemRides(IwLaneGraph g)
        {
            int k0, k1, k2;
            if (!FindChain(g, out k0, out k1, out k2)) { Check("rides: three lanes in a row for a route", false, "none found"); return; }
            var kei = MakeRigTemplate("TestKeiTall");
            var body = MakeRideBodyTemplate("TestKeiTall_Ride");
            var dummy = new GameObject("RideTestPlayer"); dummy.transform.position = new Vector3(-5000f, 0f, -5000f);
            var far = new GameObject("RideTestFarView"); far.transform.position = new Vector3(5000f, 0f, 5000f);
            var savedPlayer = IwTrafficSystem.Player; var savedMode = IwTrafficSystem.PlayerMode;
            GameObject root = null;
            try
            {
                IwTrafficSystem.Player = dummy.transform; IwTrafficSystem.PlayerMode = TlPlayerMode.Walking; IwTrafficSystem.PlayerInSim = true;
                var sys = MakeSystem(g, kei, body, out root);
                Check("rides: IwTrafficSystem set up in edit mode (Setup)", sys.Sim != null && sys.Planner != null && IwTrafficSystem.Current == sys, sys.Sim != null);
                if (sys.Sim == null) return;

                // PlayerInSim false: no player code in the sim, the bike's player mode is kept
                sys.Sim.playerMode = TlPlayerMode.Riding;
                IwTrafficSystem.PlayerInSim = false; sys.StepForTests(Dt);
                bool outOk = !sys.Sim.hasPlayer && sys.Sim.playerMode == TlPlayerMode.Riding;
                IwTrafficSystem.PlayerInSim = true; sys.StepForTests(Dt);
                bool inOk = sys.Sim.hasPlayer && sys.Sim.playerMode == TlPlayerMode.Walking && (sys.Sim.player - dummy.transform.position).sqrMagnitude < 1e-4f;
                Check("player out of sim: PlayerInSim false takes the player out of the system's sim and keeps the player mode; true puts them back", outOk && inOk, outOk + " / " + inOk);

                // a ride: request, pick-up, release, the stops in order
                var req = ChainRequest(g, k0, k1, k2, null, "test_ride_1");
                var r = sys.RequestRide(req);
                Check("rides: RequestRide gives a pinned ride with a pooled body", r != null && r.Veh != null && r.Veh.pinned && r.Rig != null && r.State == IwRideState.Driving && r.RouteLength > 0f,
                      r != null ? "route " + r.RouteLength.ToString("0") + " m, start " + g.segs[r.Veh.route[0]].id + " " + r.Veh.routeStartS.ToString("0.0") : "null");
                if (r == null) return;
                var f = r.Veh;
                var ev = new int[32]; int evN = 0;
                r.StopReached += (x, i) => { if (evN < ev.Length) ev[evN++] = 100 + i; };
                r.StopLeft += (x, i) => { if (evN < ev.Length) ev[evN++] = 200 + i; };
                r.ExitPassed += (x, i) => { if (evN < ev.Length) ev[evN++] = 300 + i; };
                r.Ended += x => { if (evN < ev.Length) ev[evN++] = 400; };
                bool despawn = false;
                float t = 0f;
                for (; t < 180f && !r.AtStop; t += Dt) { sys.StepForTests(Dt); if (!f.active || f.wantsDespawn) despawn = true; }
                Check("rides: the car drives to the pick-up and stops there (StopReached 0, AtStop, within 0.5 m, hazards)",
                      r.AtStop && r.CurrentStop == 0 && evN == 1 && ev[0] == 100 && Mathf.Abs(f.RouteMetres - sys.Sim.StopMetres(f, 0)) < 0.5f && f.hazards,
                      "after " + t.ToString("0.0") + " s: at stop " + r.AtStop + " #" + r.CurrentStop + ", events " + evN + ", off by " + Mathf.Abs(f.RouteMetres - sys.Sim.StopMetres(f, 0)).ToString("0.00") + " m");
                for (int i = 0; i < 3f / Dt; i++) sys.StepForTests(Dt);
                Check("rides: a hold stop keeps the car until Release", r.AtStop && r.State == IwRideState.AtStop && evN == 1, "at stop " + r.AtStop + ", events " + evN);
                r.Release();
                long before = GC.GetAllocatedBytesForCurrentThread();
                for (t = 0f; t < 400f && !(r.AtStop && r.CurrentStop == 3); t += Dt) { sys.StepForTests(Dt); if (!f.active || f.wantsDespawn) despawn = true; }
                long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
                for (int i = 0; i < 2f / Dt; i++) sys.StepForTests(Dt);
                var want = new[] { 100, 200, 301, 102, 202, 103 };
                bool order = evN == want.Length; for (int i = 0; i < want.Length && order; i++) order = ev[i] == want[i];
                string evs = string.Join(",", ev.Take(evN).Select(x => x.ToString()).ToArray());
                Check("rides: events in order: StopReached 0, StopLeft 0, ExitPassed 1, StopReached 2, StopLeft 2, StopReached 3 (codes 1xx/2xx/3xx)", order, evs + " after " + t.ToString("0") + " s");
                Check("rides: the pinned car is never removed or marked for removal", !despawn && f.active && f.pinned, "despawn " + despawn + ", active " + f.active);
                Check("rides: holds at the last stop; RouteMetres = RouteLength there", r.AtStop && r.CurrentStop == 3 && Mathf.Abs(r.RouteMetres - r.RouteLength) < 0.5f,
                      r.RouteMetres.ToString("0.0") + " / " + r.RouteLength.ToString("0.0"));
                Check("rides: no allocation per frame while a ride drives through its stops (StepForTests + ride events)", bytes == 0, bytes + " B");

                // at most MaxRides; a ride body with its cabin
                var r2 = sys.RequestRide(ChainRequest(g, k0, k1, k2, body, "test_ride_2"));
                Check("rides: a second ride with a ride body gets the body's IwCabin (front_left seat)",
                      r2 != null && r2.Rig != null && r2.Rig.poolType < 0 && r2.Cabin != null && r2.Cabin.Seat("front_left") != null && sys.RideCount == 2,
                      r2 == null ? "null" : "cabin " + (r2.Cabin != null) + ", rides " + sys.RideCount);
                // fill the remaining slots (MaxRides 4 since the transit build: 2 for the game, 2 for the bus), then one more is refused
                var extra = new System.Collections.Generic.List<IwRide>();
                for (int i = sys.RideCount; i < IwTrafficSystem.MaxRides; i++) { var rx = sys.RequestRide(ChainRequest(g, k0, k1, k2, null, "test_ride_x" + i)); if (rx != null) extra.Add(rx); }
                int full = sys.RideCount;
                var r3 = sys.RequestRide(ChainRequest(g, k0, k1, k2, null, "test_ride_3"));
                Check("rides: at most " + IwTrafficSystem.MaxRides + " rides at a time (one more request gives null)", r3 == null && full == IwTrafficSystem.MaxRides && sys.RideCount == IwTrafficSystem.MaxRides,
                      (r3 == null ? "null" : "one ride too many") + ", " + full + " rides");
                foreach (var rx in extra) rx.End();
                if (r2 != null) { r2.CabinListener = true; Check("rides: CabinListener can be switched on", r2.CabinListener, r2.CabinListener); r2.CabinListener = false; }

                // End: Ended once, the car is ordinary traffic again
                r.End(); r.End();
                int ended = 0; for (int i = 0; i < evN; i++) if (ev[i] == 400) ended++;
                Check("rides: End raises Ended once, unpins the car (ordinary traffic) and frees the slot", ended == 1 && r.State == IwRideState.Ended && f.active && !f.pinned && sys.RideCount == (r2 != null ? 1 : 0),
                      "ended " + ended + ", pinned " + f.pinned + ", rides " + sys.RideCount);
                if (r2 != null) r2.End();
                ClearTraffic(sys);

                // PinVehicle and the stuck guard: blocked by a person standing in the lane (not a light, not a stop) = a queue: StuckQueued
                var fv = sys.Sim.Spawn(IwTrafficSim.VType.KeiTall, k0, 3f, 0f, 3f);
                var preq = new IwRideRequest { id = "pin_test", stops = new[] { new IwRideStopDef { point = LanePoint(g, k1, 0.5f * g.segs[k1].length), kerb = true, id = "s" } } };
                var pr = fv != null ? sys.PinVehicle(fv, preq) : null;
                Check("rides: PinVehicle takes over a driving car (route from its segment)", pr != null && pr.Veh == fv && fv.pinned && fv.route[0] == k0 && sys.RideCount == 1,
                      pr != null ? "route " + fv.routeLen + " segments" : "null");
                if (pr != null)
                {
                    Check("rides: PinVehicle refuses a car that is already pinned", sys.PinVehicle(fv, new IwRideRequest { stops = preq.stops }) == null, "ok");
                    int stuckEv = 0, reachedEv = 0;
                    pr.StuckChanged += x => stuckEv++;
                    pr.StopReached += (x, i) => reachedEv++;
                    dummy.transform.position = LanePoint(g, k0, Mathf.Min(45f, g.segs[k0].length - 20f));
                    float stuckAt = -1f, lastMove = 0f, refM = fv.RouteMetres;
                    for (t = 0f; t < 85f && stuckAt < 0f; t += Dt)
                    {
                        sys.StepForTests(Dt);
                        if (fv.RouteMetres - refM > 0.5f) { refM = fv.RouteMetres; lastMove = t; }
                        if (pr.Stuck) stuckAt = t;
                    }
                    Check("stuck guard: a ride car blocked in its lane (no light, no stop) raises Stuck after StuckQueued (" + IwTrafficSystem.StuckQueued + " s) without progress",
                          stuckAt > 0f && stuckEv == 1 && stuckAt - lastMove >= IwTrafficSystem.StuckQueued - 0.1f && stuckAt - lastMove <= IwTrafficSystem.StuckQueued + 0.5f && fv.v < 0.05f && !fv.holding,
                          "stuck at " + stuckAt.ToString("0.0") + " s, last progress " + lastMove.ToString("0.0") + " s, events " + stuckEv + ", holding " + fv.holding);
                    dummy.transform.position = new Vector3(-5000f, 0f, -5000f);
                    for (t = 0f; t < 15f && pr.Stuck; t += Dt) sys.StepForTests(Dt);
                    Check("stuck guard: progress clears Stuck (StuckChanged again)", !pr.Stuck && stuckEv == 2, "stuck " + pr.Stuck + ", events " + stuckEv);
                    bool skip = pr.SkipToStop(0);
                    bool placed = skip && fv.seg == k1 && fv.v == 0f;
                    sys.StepForTests(Dt);
                    Check("stuck guard: SkipToStop puts the car at the stop; StopReached follows", placed && pr.AtStop && reachedEv == 1, "placed " + placed + ", at stop " + pr.AtStop + ", reached " + reachedEv);
                    pr.End();
                }
                ClearTraffic(sys);

                // a red light is not stuck: a pinned car first at a red signal for 45 s (> StuckAfter) stays not stuck
                int ks = -1, kt = -1;
                for (int a = 0; a < g.SegCount && ks < 0; a++)
                {
                    var sa = g.segs[a];
                    if (!ChainLane(g, a, 40f) || !sa.stops.Any(x => x.kind == TlStopKind.Signal && x.s >= sa.length - 0.5f)) continue;
                    foreach (int c in sa.next) { if (g.segs[c].next.Length == 0) continue; int b = g.segs[c].next[0]; if (b != a && ChainLane(g, b, 30f)) { ks = a; kt = b; break; } }
                }
                if (ks < 0) Debug.Log("FTF-CHECK traffic stuck guard at a red light: N/A no signal lane with a lane of 30 m after it");
                else
                {
                    var oldLight = sys.Sim.Light;
                    bool red = true;
                    sys.Sim.Light = (s, gr) => red ? 2 : 0;
                    var fr = sys.Sim.Spawn(IwTrafficSim.VType.KeiTall, ks, g.segs[ks].length - 25f, 0f, 3f);
                    var rr = fr != null ? sys.PinVehicle(fr, new IwRideRequest { id = "red_test", stops = new[] { new IwRideStopDef { point = LanePoint(g, kt, 0.6f * g.segs[kt].length), kerb = true, id = "s" } } }) : null;
                    if (rr == null) Check("stuck guard at a red light: ride pinned", false, fr == null ? "spawn refused" : "PinVehicle null");
                    else
                    {
                        int sEv = 0; rr.StuckChanged += x => sEv++;
                        for (t = 0f; t < 45f; t += Dt) sys.StepForTests(Dt);
                        Check("stuck guard: 45 s first at a red light is not stuck (holding, block code 1)", !rr.Stuck && sEv == 0 && fr.seg == ks && fr.v < 0.05f && fr.holding && fr.blockCode == 1,
                              "stuck " + rr.Stuck + ", on " + g.segs[fr.seg].id + ", v " + fr.v.ToString("0.00") + ", holding " + fr.holding + ", block " + fr.blockCode);
                        red = false;
                        for (t = 0f; t < 60f && !rr.AtStop; t += Dt) sys.StepForTests(Dt);
                        Check("stuck guard: on green the car goes on to its stop", rr.AtStop, "after " + t.ToString("0.0") + " s");
                        rr.End();
                    }
                    sys.Sim.Light = oldLight;
                }
                ClearTraffic(sys);

                // the system never despawns a pinned vehicle (Manage with the view far away: an ordinary car there is removed, the ride not)
                if (Camera.main != null) Debug.Log("FTF-CHECK traffic rides: pinned car vs despawn: N/A a camera is in the open scene (Manage would use it)");
                else
                {
                    var manage = typeof(IwTrafficSystem).GetMethod("Manage", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                    var fo = sys.Sim.Spawn(IwTrafficSim.VType.KeiTall, k2, 10f, 0f, 3f);
                    if (fo != null) sys.Bind(fo);
                    var fp = sys.Sim.Spawn(IwTrafficSim.VType.KeiTall, k0, 3f, 0f, 3f);
                    if (fp != null) sys.Bind(fp);
                    var mr = fp != null ? sys.PinVehicle(fp, new IwRideRequest { id = "keep_test", stops = preq.stops }) : null;
                    if (manage == null || fo == null || mr == null) Check("rides: pinned car vs despawn: set-up", false, "manage " + (manage != null) + ", cars " + (fo != null) + "/" + (mr != null));
                    else
                    {
                        sys.listener = far.transform;
                        var args = new object[] { Dt };
                        for (int i = 0; i < 300; i++) { sys.StepForTests(Dt); manage.Invoke(sys, args); }        // 6 s: twice AwayHold
                        Check("rides: the system never removes a pinned car (view 7 km away: an ordinary car there is removed, the ride stays)", !fo.active && fp.active && fp.pinned && mr.State != IwRideState.Ended,
                              "ordinary active " + fo.active + ", ride active " + fp.active + " pinned " + fp.pinned);
                        sys.listener = null;
                        mr.End();
                    }
                    ClearTraffic(sys);
                }
            }
            finally
            {
                IwTrafficSystem.Player = savedPlayer; IwTrafficSystem.PlayerMode = savedMode; IwTrafficSystem.PlayerInSim = true;
                if (root != null) UnityEngine.Object.DestroyImmediate(root);
                UnityEngine.Object.DestroyImmediate(kei); UnityEngine.Object.DestroyImmediate(body);
                UnityEngine.Object.DestroyImmediate(dummy); UnityEngine.Object.DestroyImmediate(far);
            }
        }

        // ------------------------------------------------------------------------------------------------ allocation with a ride
        /// <summary>BUILD_PROMPT 4 "0 GC per frame": a pinned car driving through its stops (dwell, exit mark, last stop) among town
        /// traffic with the real signal plans: no allocation per step.</summary>
        static void NoAllocRide(IwLaneGraph g, IwSignalController sc)
        {
            int k0, k1, k2;
            if (!FindChain(g, out k0, out k1, out k2)) { Check("no allocation with a pinned ride: route", false, "no lanes"); return; }
            var sim = new IwTrafficSim(g);
            float clock = 0f;
            sim.Light = (s, gr) => sc.LightAt(s, gr, clock);
            sim.hasPlayer = true; sim.player = new Vector3(-5000f, 0f, -5000f);
            var pl = new IwRoutePlanner(g);
            var segs = new[] { k0, k0, k1, k2 };
            var ss = new[] { 30f, 50f, g.segs[k1].length * 0.5f, g.segs[k2].length * 0.5f };
            var route = new int[IwTrafficSim.MaxRoute]; var ridx = new int[4]; float metres;
            int len = PlanThrough(g, pl, IwTrafficSim.VType.KeiTall, k0, 3f, segs, ss, 4, route, ridx, out metres);
            var f = len > 0 ? sim.Spawn(IwTrafficSim.VType.KeiTall, k0, 3f, 0f, 5f) : null;
            var stops = new[]
            {
                new IwTrafficSim.RideStop { routeIdx = ridx[0], s = ss[0], dwell = 2f, kerb = true },
                new IwTrafficSim.RideStop { routeIdx = ridx[1], s = ss[1], exit = true },
                new IwTrafficSim.RideStop { routeIdx = ridx[2], s = ss[2], dwell = 1f },
                new IwTrafficSim.RideStop { routeIdx = ridx[3], s = ss[3], kerb = true },
            };
            if (f == null || !sim.Pin(f, route, len, stops, 4)) { Check("no allocation with a pinned ride: car pinned", false, f == null ? "spawn refused" : "pin refused"); return; }
            var onRoute = new bool[g.SegCount]; for (int i = 0; i < len; i++) onRoute[route[i]] = true;
            var lanes = Enumerable.Range(0, g.SegCount).Where(i => !g.segs[i].connector && !onRoute[i]).ToArray();
            var rnd = new System.Random(11);
            for (int i = 0; i < 40 && lanes.Length > 0 && sim.ActiveCount < 9; i++)
            {
                int k = lanes[rnd.Next(lanes.Length)]; var t = (IwTrafficSim.VType)rnd.Next(IwTrafficSim.TypeCount);
                if (!sim.BadStart(k, t)) sim.Spawn(t, k, (float)rnd.NextDouble() * g.segs[k].length, 4f, 14f);
            }
            for (int i = 0; i < 20; i++) { clock += Dt; sim.Step(Dt); }
            int arrivals = 0; bool prev = f.atStop;
            long before = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 6000; i++)
            {
                clock += Dt; sim.Step(Dt);
                for (int j = 0; j < IwTrafficSim.MaxVehicles; j++) { var w = sim.V[j]; if (w.active && w.wantsDespawn && !w.pinned) sim.Despawn(w); }
                if (f.atStop && !prev) arrivals++;
                prev = f.atStop;
            }
            long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            Check("no allocation per step with a pinned car driving through its stops (dwell, exit mark, last stop) in traffic", bytes == 0 && arrivals >= 1,
                  bytes + " B in 6000 steps, " + arrivals + " stop arrivals, stop index " + f.stopIdx + ", " + sim.ActiveCount + " vehicles");
        }

        // ---- FR H
        /// <summary>15-12: StopSign needs a 止まれ lane. Both ends of lane_a have one: a lane file without them is a FAIL.</summary>
        static void StopLanes(IwLaneGraph g)
        {
            foreach (var id in new[] { "e05_lane_a_bc", "e06_lane_a_fc" })
            {
                int k = Array.FindIndex(g.segs, s => s.id == id);
                Check("stop sign: lane " + id + " ends at a 止まれ line", k >= 0 && g.segs[k].stops.Any(st => st.kind == TlStopKind.Stop && st.s >= g.segs[k].length - 0.5f),
                      k < 0 ? "no such lane" : g.segs[k].length.ToString("0.0") + " m");
            }
            Check("stop sign: there is a lane long enough to drive the stop", FirstLaneWithStop(g, TlStopKind.Stop, 20f) >= 0, "20 m");
        }
    }
}
