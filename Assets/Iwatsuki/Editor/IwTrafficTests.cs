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
// The level-crossing stop (every car stops at the crossing) has no lane to test while the crossing is closed (TL-14): N/A, logged.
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
                PlayerBrake(g);
                RiderLeader(g);
                RiderPass(g);
                RiderInTheWay(g);
                BusyTown(g, sc);
                NoAlloc(g, sc);
                Debug.Log("FTF-CHECK traffic level crossing: N/A no lane crosses the railway while the crossing stays closed (TL-14)");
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
            if (k < 0) { Debug.Log("FTF-CHECK traffic stop sign: N/A no 止まれ lane"); return; }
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
    }
}
