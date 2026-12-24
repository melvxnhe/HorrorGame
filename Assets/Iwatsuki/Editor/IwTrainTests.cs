// IwTrainTests.cs  -  edit-mode checks of the Living Iwatsuki trains and level crossing (BUILD_PROMPT 8, gate M4), no rendering:
//   * timetable: the file loads, names its source, has both directions over the whole day, a plausible 5-car share;
//   * the crossing sequence of every train of the day against the numbers (bell 35 s before the front reaches the crossing, arms
//     start down 6 s after the bell and are down 15 s after it, i.e. 20 s before the train; down while any train is on the crossing;
//     up again 6 s after the rear has cleared; bell off when they start rising), within 0.5 s;
//   * two trains in a row: the arms stay down between them (from the day's own pairs, and a forced pair);
//   * direction arrows on for each train's direction while its bell rings;
//   * the system in the Evening scene stepped at 50 Hz: a train runs the whole line and its cars stay on the rails; with the player
//     standing on the track ahead the train stops short of them (never closer than 4 m), sounds the horn, keeps the crossing closed
//     while it waits, and goes on when the player has left; no allocation per step after warm-up;
//   * cars on the crossing: N/A while the crossing is closed to road traffic (TL-14), logged;
//   * review M5: the free run steps a float game clock (7 ms steps, as in the game) and the front still reaches the crossing at the
//     planned time; westbound trains raise all three events too; HoldNext leaves no bell or closure for the held train; ForceTrain
//     keeps the 35 s bell lead (westbound too) and queues behind a running train; two 5-car trains at once both get 5 cars; no
//     allocation over the whole held run (horn included).
// Run: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwTrainTests.RunBatch    (exit 0 = no FAIL)
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwTrainTests
    {
        static int fails, passes;
        static void Check(string n, bool ok, object d) { if (ok) passes++; else fails++; Debug.Log("FTF-CHECK trains " + n + ": " + (ok ? "PASS" : "FAIL") + " " + d); }
        static string F(float v) { return v.ToString("0.##", CultureInfo.InvariantCulture); }
        const float Dt = 0.02f, Tol = 0.5f;

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CHECK trains exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool Run()
        {
            fails = 0; passes = 0;
            var scene = EditorSceneManager.OpenScene(IwWorldConfig.ScenePath(IwWorldConfig.All.First()), OpenSceneMode.Single);
            var sys = UnityEngine.Object.FindFirstObjectByType<IwTrainSystem>(FindObjectsInactive.Include);
            Check("scene has IwTrainSystem", sys != null, scene.name);
            if (sys == null) return Finish();
            // FR-57: the four gains are stored in the scenes, so a change in the code needs PatchTrainsBatch
            var bell = sys.crossing != null ? sys.crossing.bell : null;
            Check("levels in the scene (roll 0.6, motor 0.35, clatter 0.5, bell " + F(IwWorldBuilder.CrossingBellVolume) + "): no overload at the barrier",
                Mathf.Approximately(sys.rollGain, 0.6f) && Mathf.Approximately(sys.motorGain, 0.35f) && Mathf.Approximately(sys.clackGain, 0.5f) && bell != null && Mathf.Approximately(bell.volume, IwWorldBuilder.CrossingBellVolume),
                F(sys.rollGain) + " / " + F(sys.motorGain) + " / " + F(sys.clackGain) + " / " + (bell != null ? F(bell.volume) : "no bell"));
            Timetable(sys);
            var plan = PlanFor(sys, null);
            Sequence(plan);
            InARow(plan, sys);
            Arrows(plan);
            Debug.Log("FTF-CHECK trains cars stop at the crossing: N/A the crossing is closed to road traffic (DECISIONS TL-14), no lane crosses the tracks");
            Live(sys);
            return Finish();
        }

        static bool Finish()
        {
            Debug.Log("FTF-CHECK trains total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        static IwTrainSystem.TtFile Load(IwTrainSystem sys) { return JsonUtility.FromJson<IwTrainSystem.TtFile>(sys.timetable.text); }

        static IwTrainPlan PlanFor(IwTrainSystem sys, List<Vector3> dayOverride)
        {
            var f = Load(sys);
            var day = dayOverride ?? f.trains.Select(e => new Vector3(e.dir, e.consist, e.@event)).ToList();
            var p = new IwTrainPlan { sPlatform = sys.sPlatform, sCrossing = sys.sCrossing, lineLength = sys.lineLength, dwell = f.dwellSeconds };
            p.Build(day);
            return p;
        }

        // ------------------------------------------------------------------------------------------------ timetable
        static void Timetable(IwTrainSystem sys)
        {
            Check("timetable asset", sys.timetable != null, sys.timetable != null ? sys.timetable.name : "missing");
            if (sys.timetable == null) return;
            var f = Load(sys);
            int n = f.trains?.Length ?? 0;
            Check("timetable source recorded", !string.IsNullOrEmpty(f.source) && f.source.Length > 20, f.source);
            Check("timetable size (a weekday of trains through Iwatsuki)", n > 200 && n < 400, n + " trains");
            int east = f.trains.Count(e => e.dir == 0), west = n - east;
            Check("both directions", east > 80 && west > 80, east + " east, " + west + " west");
            float lo = f.trains.Min(e => e.@event), hi = f.trains.Max(e => e.@event);
            Check("spread over the day (first before 6:00, last after 23:00)", lo < 360f && hi > 1380f, F(lo / 60f) + " h .. " + F(hi / 60f) + " h");
            float share = f.trains.Count(e => e.consist == 1) / (float)n;
            Check("5-car share (TL-18: about 1 in 7)", share > 0.05f && share < 0.3f, F(share * 100f) + " %");
            // evening of the game (18:00-23:00): trains every few minutes each way
            var eve = f.trains.Where(e => e.dir == 0 && e.@event >= 1080f && e.@event < 1380f).Select(e => e.@event).OrderBy(x => x).ToList();
            float gap = eve.Count > 1 ? eve.Zip(eve.Skip(1), (x, y) => y - x).Max() : 999f;
            Check("evening eastbound headway (largest gap 18-23 h under 20 min)", gap < 20f, eve.Count + " trains, largest gap " + F(gap) + " min");
            Check("dwell", f.dwellSeconds >= 20f && f.dwellSeconds <= 60f, F(f.dwellSeconds) + " s");
        }

        // ------------------------------------------------------------------------------------------------ crossing sequence
        static float FrontX(ref IwTrainPlan.Train tr, float t) { float d = IwTrainPlan.D(ref tr, t, out _, out _); return d + tr.length * 0.5f; }

        static void Sequence(IwTrainPlan p)
        {
            int bad = 0, n = 0; string first = null;
            for (int i = 0; i < p.trains.Length; i++)
            {
                var tr = p.trains[i];
                if (tr.tA < 0f || tr.tA > 86400f) continue;      // copies of the day before / after
                n++;
                float xC = p.Sign(tr.dir) * (p.sCrossing - p.sPlatform);
                string why = null;
                // the front reaches the crossing island BellLead s after the bell
                float front = FrontX(ref tr, tr.tBell + IwTrainPlan.BellLead);
                if (Mathf.Abs(front - (xC - IwTrainPlan.IslandHalf)) > 0.5f) why = "front at bell+35 s is " + F(front - xC) + " m from the crossing";
                bool bell; float down;
                p.Crossing(tr.tBell + 0.05f, out bell, out down);
                if (!bell) why = why ?? "bell off just after tBell";
                // arms down 15 s after the bell (20 s before the train), and down while the train is on the crossing
                foreach (float t in new[] { tr.tBell + IwTrainPlan.LowerEnd + Tol, tr.tHit, (tr.tHit + tr.tClear) * 0.5f, tr.tClear - 0.05f })
                {
                    p.Crossing(t, out bell, out down);
                    if (!bell || down < 0.999f) { why = why ?? ("not closed at t-tBell " + F(t - tr.tBell) + " s (down " + F(down) + ")"); break; }
                }
                if (tr.tHit - (tr.tBell + IwTrainPlan.LowerEnd) < 20f - Tol) why = why ?? "arms down only " + F(tr.tHit - tr.tBell - IwTrainPlan.LowerEnd) + " s before the train";
                // the rear has cleared at tClear
                float rear = FrontX(ref tr, tr.tClear) - tr.length;
                if (Mathf.Abs(rear - (xC + IwTrainPlan.IslandHalf)) > 0.5f) why = why ?? "rear at tClear " + F(rear - xC) + " m";
                // arms start down no earlier than 6 s after this train's bell unless an earlier closure is still running
                p.Crossing(tr.tBell + IwTrainPlan.LowerStart - Tol, out bell, out down);
                bool merged = p.closures.Any(c => c.start < tr.tBell - 1f && c.end >= tr.tBell);
                if (!merged && down > 0.001f) why = why ?? "arms moving before bell+6 s (down " + F(down) + ")";
                if (why != null) { bad++; if (first == null) first = (tr.dir == 0 ? "east " : "west ") + F(tr.tA / 3600f) + " h: " + why; }
            }
            Check("every train of the day: bell 35 s ahead, arms down 15 s after the bell, closed until the rear clears", bad == 0, n + " trains, " + bad + " off" + (first != null ? "; first: " + first : ""));
            // after the last closure ends: rising over RiseTime, bell off
            int ok = 0, tot = 0;
            foreach (var c in p.closures)
            {
                if (c.start < 0f || c.end > 86400f) continue;
                tot++;
                bool b1, b2; float d1, d2, d3;
                p.Crossing(c.end + 0.05f, out b1, out d1);
                p.Crossing(c.end + IwTrainPlan.RiseTime * 0.5f, out b2, out d2);
                p.Crossing(c.end + IwTrainPlan.RiseTime + 0.05f, out _, out d3);
                bool next = p.closures.Any(o => o.start > c.start && o.start < c.end + IwTrainPlan.RiseTime + 0.1f);
                if (next || (!b1 && !b2 && d1 > 0.95f && d2 > 0.2f && d2 < 0.8f && d3 < 0.001f)) ok++;
            }
            Check("after each closure: bell off, arms rise over 6 s", ok == tot, ok + " of " + tot + " closures");
        }

        static void InARow(IwTrainPlan p, IwTrainSystem sys)
        {
            // the day's own pairs: a train whose bell starts before the previous one's arms are back up
            int pairs = 0, bad = 0;
            var byBell = p.trains.Where(x => x.tA > 0f && x.tA < 86400f).OrderBy(x => x.tBell).ToList();
            for (int i = 1; i < byBell.Count; i++)
            {
                var a = byBell[i - 1]; var b = byBell[i];
                if (b.tBell > a.tClear + IwTrainPlan.RiseTime) continue;
                pairs++;
                for (float t = a.tHit; t < b.tClear; t += 1f) { p.Crossing(t, out bool bell, out float down); if (!bell || down < 0.999f) { bad++; break; } }
            }
            Check("two trains in a row (the day's pairs): closed from the first train to the second's clearing", bad == 0, pairs + " pairs, " + bad + " opened in between");
            // a forced pair: westbound 60 s after an eastbound, so the second bell starts while the first train is on the crossing
            var day = new List<Vector3> { new Vector3(0, 0, 600f), new Vector3(1, 1, 601.5f) };
            var q = PlanFor(sys, day);
            var t0 = q.trains.Where(x => x.tA > 0f && x.tA < 86400f).OrderBy(x => x.tHit).ToList();
            bool closed = true;
            float from = t0.First().tHit, to = t0.Last().tClear;
            for (float t = from; t < to; t += 0.5f) { q.Crossing(t, out bool bell, out float down); if (!bell || down < 0.999f) { closed = false; break; } }
            Check("two trains in a row (forced east + west pair): one closure, never opened in between", closed && q.closures.Count(c => c.start > 0f && c.end < 86400f) == 1,
                  "closed " + F(to - from) + " s, " + q.closures.Count(c => c.start > 0f && c.end < 86400f) + " closure(s)");
        }

        static void Arrows(IwTrainPlan p)
        {
            int bad = 0, n = 0;
            foreach (var tr in p.trains)
            {
                if (tr.tA < 0f || tr.tA > 86400f) continue;
                n++;
                p.Arrows((tr.tBell + tr.tClear) * 0.5f, out bool e, out bool w);
                if ((tr.dir == 0 && !e) || (tr.dir == 1 && !w)) bad++;
            }
            bool quiet = true;
            p.Arrows(p.closures[0].start - 30f, out bool e0, out bool w0); if (e0 || w0) quiet = false;
            Check("direction arrows show each train's direction while its bell rings, and nothing outside a closure", bad == 0 && quiet, n + " trains, " + bad + " missing");
        }

        // ------------------------------------------------------------------------------------------------ review M5: story API
        static void Forced(IwTrainSystem sys, float tq)
        {
            // a forced westbound train keeps the 35 s bell lead; a second forced westbound queues behind it; two 5-car trains at once
            IwTrafficSystem.Player = null;
            sys.Init();
            var bells = new List<float>(); var passT = new List<float>();
            Action<int> onBell = d => { if (d == 1) bells.Add(lastT); };
            Action<int> onPass = d => { if (d == 1) passT.Add(lastT); };
            sys.TrainApproaching += onBell; sys.TrainPassing += onPass;
            lastT = tq; sys.Step(tq, Dt);
            float in1 = sys.ForceTrain(1, 1, false);
            float in2 = sys.ForceTrain(1, 0, false);
            var p = sys.Plan;
            int f1 = -1, f2 = -1;
            for (int i = 0; i < p.trains.Length; i++) if (p.trains[i].source == -1 && p.trains[i].dir == 1) { if (Mathf.Abs(p.trains[i].tEnter - in1) < 0.01f) f1 = i; if (Mathf.Abs(p.trains[i].tEnter - in2) < 0.01f) f2 = i; }
            if (f1 < 0 || f2 < 0) { Check("story: forced trains in the plan", false, f1 + "/" + f2); return; }
            var t1 = p.trains[f1]; var t2 = p.trains[f2];
            bool queued = t2.tEnter >= t1.tExit + 4.9f;
            int maxCars = 0;
            for (float t = tq; t < t2.tExit + 10f; t += Dt)
            {
                lastT = t; sys.Step(t, Dt);
                maxCars = Mathf.Max(maxCars, sys.GetComponentsInChildren<IwTrainCar>(false).Length);
            }
            sys.TrainApproaching -= onBell; sys.TrainPassing -= onPass;
            bool bellOk = t1.tBell >= tq && bells.Any(x => Mathf.Abs(x - t1.tBell) < 0.1f) && passT.Any(x => Mathf.Abs(x - t1.tHit) < 0.3f);
            Check("story: ForceTrain(west) rings after the call and its bell leads the train by 35 s", bellOk && Mathf.Abs(t1.tHit - t1.tBell - IwTrainPlan.BellLead) < 0.5f,
                  "bell " + F(t1.tBell - tq) + " s after the call, train at the crossing " + F(t1.tHit - t1.tBell) + " s after the bell; events " + bells.Count + " bells, " + passT.Count + " passings");
            Check("story: a second ForceTrain(west) queues behind the first (enters after it has left) and runs", queued && passT.Any(x => Mathf.Abs(x - t2.tHit) < 0.3f),
                  "enters " + F(in1 - tq) + " / " + F(in2 - tq) + " s after the call");
            Check("story: one train at a time per direction (never more than 2 consists shown)", maxCars <= 12, maxCars + " cars at most");
            // two 5-car trains at once (east and west): both get five cars
            sys.Init();
            float t0 = tq + 1000f; lastT = t0; sys.Step(t0, Dt);
            sys.ForceTrain(0, 1, false); sys.ForceTrain(1, 1, false);
            int both = 0;
            for (float t = t0; t < t0 + 200f; t += Dt)
            {
                sys.Step(t, Dt);
                if (sys.Info(0, out _, out _, out _) && sys.Info(1, out _, out _, out _)) { both = sys.GetComponentsInChildren<IwTrainCar>(false).Length; break; }
            }
            Check("story: two 5-car trains at once both get 5 cars (two 5-car sets in the pool)", both == 10, both + " cars shown");
        }

        static float lastT;

        // review M5 R2-C3: the day count drives the midnight wrap; a console jump inside one day is no wrap
        static void Midnight(IwTrainSystem sys)
        {
            IwTrafficSystem.Player = null;
            sys.Init();
            const float Day = 86400f;
            float t0 = Day - 15f;
            sys.Step(t0, Dt, 0);
            float fin = sys.ForceTrain(0, 0, false);
            var ft = sys.Plan.trains.First(x => x.source == -1 && Mathf.Abs(x.tEnter - fin) < 0.01f);
            var bellT = new List<float>(); var passT = new List<float>();
            float cur = t0; int missing = 0;
            Action<int> a1 = d => { if (d == 0) bellT.Add(cur); }, a2 = d => { if (d == 0) passT.Add(cur); };
            sys.TrainApproaching += a1; sys.TrainPassing += a2;
            for (float t = t0; t < ft.tExit + 60f; t += Dt)
            {
                int day = t >= Day ? 1 : 0;
                cur = t;
                sys.Step(t - day * Day, Dt, day);
                if (t > ft.tEnter + 1f && t < ft.tExit - 1f && !sys.Info(0, out _, out _, out _)) missing++;
            }
            sys.TrainApproaching -= a1; sys.TrainPassing -= a2;
            int bells = bellT.Count(x => Mathf.Abs(x - ft.tBell) < 1f), passes = passT.Count(x => Mathf.Abs(x - ft.tHit) < 1f);
            bool dup = false;
            for (int i = 1; i < bellT.Count; i++) if (bellT[i] - bellT[i - 1] < 1f) dup = true;
            Check("midnight: a forced train running across 00:00 (enters " + F(ft.tEnter - Day) + " s from it) stays in the world, one bell and one passing",
                  ft.tEnter < Day && ft.tExit > Day && missing == 0 && bells == 1 && passes == 1 && !dup,
                  "missing frames " + missing + ", bell " + bells + ", passing " + passes + (dup ? ", a bell fired twice" : ""));
            // a console jump from 00:01 to 23:59 of the same day: the forced train keeps its time (no day shift)
            sys.Init();
            sys.Step(60f, Dt, 5);
            float tin = sys.ForceTrain(1, 1, false);
            sys.Step(Day - 60f, Dt, 5);
            bool kept = false;
            foreach (var tr in sys.Plan.trains) if (tr.source == -1 && Mathf.Abs(tr.tEnter - tin) < 0.01f) kept = true;
            Check("midnight: a clock jump within one day does not shift forced trains by a day", kept, kept ? "kept at " + F(tin) + " s" : "shifted");
        }

        static void HoldNextLive(IwTrainSystem sys)
        {
            IwTrafficSystem.Player = null;
            sys.Init();
            var p = sys.Plan;
            // an isolated eastbound evening train
            int k = -1;
            for (int i = 0; i < p.trains.Length; i++)
            {
                var c = p.trains[i];
                if (c.dir != 0 || c.tA < 19 * 3600f) continue;
                if (p.trains.Any(o => !o.Equals(c) && Mathf.Abs(o.tEnter - c.tEnter) < 360f)) continue;
                k = i; break;
            }
            if (k < 0) { Check("story: an isolated eastbound train for HoldNext", false, "none"); return; }
            var tr = p.trains[k];
            float t0 = tr.tEnter - 60f;
            sys.Step(t0, Dt);
            bool ok = sys.HoldNext(0);
            int bells = 0; bool rang = false, shown = false;
            Action<int> onBell = d => bells++;
            sys.TrainApproaching += onBell;
            for (float t = t0; t < tr.tExit + 10f; t += Dt)
            {
                sys.Step(t, Dt);
                if (sys.crossing != null && sys.crossing.BellOn) rang = true;
                if (sys.Info(0, out _, out _, out _)) shown = true;
            }
            sys.TrainApproaching -= onBell;
            Check("story: HoldNext(east) - the held train never shows, no bell rings and the crossing stays open for it", ok && !shown && !rang && bells == 0,
                  "held " + ok + ", shown " + shown + ", rang " + rang + ", " + bells + " bell events");
        }

        // ------------------------------------------------------------------------------------------------ the live system
        static void Live(IwTrainSystem sys)
        {
            var savedPlayer = IwTrafficSystem.Player;
            var player = new GameObject("TestPlayer").transform;
            try
            {
                sys.crossing?.Init();
                sys.Init();
                var plan = sys.Plan;
                // first eastbound train after 19:00 that has no other train within 6 minutes either way
                int k = -1;
                for (int i = 0; i < plan.trains.Length; i++)
                {
                    var c = plan.trains[i];
                    if (c.dir != 0 || c.tA < 19 * 3600f) continue;
                    if (plan.trains.Any(o => !o.Equals(c) && Mathf.Abs(o.tEnter - c.tEnter) < 360f)) continue;
                    k = i; break;
                }
                Check("live: an isolated eastbound evening train", k >= 0, k >= 0 ? F(plan.trains[k].tA / 3600f) + " h" : "none");
                if (k < 0) return;
                var tr = plan.trains[k];
                // 1) free run: the whole line, cars on the rails, the three story events once each in order
                IwTrafficSystem.Player = null;
                var ev = new List<string>();
                Action<int> a1 = d => ev.Add("approach" + d), a2 = d => ev.Add("pass" + d), a3 = d => ev.Add("clear" + d);
                sys.TrainApproaching += a1; sys.TrainPassing += a2; sys.TrainCleared += a3;
                float t = tr.tEnter - 2f, maxOff = 0f, passAt = float.NaN; bool seen = false, exited = false;
                Action<int> ap = d => { if (float.IsNaN(passAt)) passAt = t; };
                sys.TrainPassing += ap;
                var rigs = new List<Transform>();
                double clockMin = (tr.tEnter - 2f) / 60.0;
                Func<string, AudioSource> voice = n => sys.transform.Find(n) != null ? sys.transform.Find(n).GetComponent<AudioSource>() : null;
                var motor = voice("TrainMotor"); var roll = voice("TrainRoll");
                var savedListener = sys.listener; sys.listener = player;                      // beside the platform: the motor is heard starting and rolling out
                var pl = sys.lineA + sys.lineU * sys.sPlatform; player.position = new Vector3(pl.x, 1.6f, pl.y);
                float motorWas = 0f, rollWas = 0f, jump = 0f, motorMax = 0f, rollMax = 0f;
                while (t < tr.tExit + 5f)
                {
                    // the game's clock: minutes in a float (about 7 ms steps at this hour), advanced at 60 fps
                    clockMin += (1.0 / 60.0) / 60.0; t = (float)clockMin * 60f;
                    sys.Step(t, 1f / 60f);
                    if (motor != null && roll != null)
                    {
                        jump = Mathf.Max(jump, Mathf.Abs(motor.volume - motorWas), Mathf.Abs(roll.volume - rollWas));
                        motorWas = motor.volume; rollWas = roll.volume; motorMax = Mathf.Max(motorMax, motorWas); rollMax = Mathf.Max(rollMax, rollWas);
                    }
                    if (sys.Info(0, out float s, out _, out _))
                    {
                        seen = true;
                        if (rigs.Count == 0) rigs.AddRange(sys.GetComponentsInChildren<IwTrainCar>(false).Select(r => r.transform));
                        foreach (var r in rigs)
                        {
                            if (!r.gameObject.activeInHierarchy) continue;
                            var rel = new Vector2(r.position.x, r.position.z) - sys.lineA;
                            float lat = Vector2.Dot(rel, new Vector2(-sys.lineU.y, sys.lineU.x));
                            maxOff = Mathf.Max(maxOff, Mathf.Abs(lat - sys.trackOffset), Mathf.Abs(r.position.y - sys.RailY(0, Vector2.Dot(rel, sys.lineU))));
                        }
                    }
                    else if (seen) { exited = true; break; }
                }
                sys.listener = savedListener;
                Check("live: the levels of motor and wheels never step (at most " + F(IwTrainSystem.VoiceSlew) + " per second; 11-11)", motorMax > 0.2f && rollMax > 0.4f && jump <= IwTrainSystem.VoiceSlew / 60f + 1e-4f, "largest step " + jump.ToString("0.0000", CultureInfo.InvariantCulture) + " a frame, loudest " + F(motorMax) + " / " + F(rollMax));
                Check("live: free run enters, runs the line and leaves", seen && exited, "seen " + seen + ", left " + exited + " at " + F((t - tr.tA) ) + " s after arrival");
                Check("live: cars on the eastbound rails (lateral and height)", maxOff < 0.05f, F(maxOff) + " m");
                sys.TrainApproaching -= a1; sys.TrainPassing -= a2; sys.TrainCleared -= a3; sys.TrainPassing -= ap;
                Check("live: events TrainApproaching, TrainPassing, TrainCleared once each, in order", string.Join(",", ev) == "approach0,pass0,clear0", string.Join(",", ev));
                // a fast screen: every step of a train at full speed is as long as its frame (FR-662; a float clock gave steps of 0 or 8 ms)
                float shortest = float.MaxValue, longest = 0f, was = float.NaN; const float fast = 1f / 144f;
                sys.Init(); clockMin = (tr.tD + IwTrainPlan.VMax / IwTrainPlan.Accel) / 60.0;                  // it has just reached full speed
                for (float tf = 0f; tf < 10f; tf += fast)
                {
                    clockMin += fast / 60.0; sys.Step((float)clockMin * 60f, fast);
                    if (!sys.Info(0, out float sf, out float vf, out _) || vf < IwTrainPlan.VMax - 1e-3f) { was = float.NaN; continue; }
                    if (!float.IsNaN(was) && tf > 4f) { shortest = Mathf.Min(shortest, sf - was); longest = Mathf.Max(longest, sf - was); }
                    was = sf;
                }
                float even = IwTrainPlan.VMax * fast;
                Check("live: at 144 fps a train at full speed moves evenly (each step within 3 % of speed x frame; FR-662)", longest > 0f && shortest > even * 0.97f && longest < even * 1.03f, F(shortest * 100f) + ".." + F(longest * 100f) + " cm, wanted " + F(even * 100f));
                Check("live: on a float game clock the front reaches the crossing at the planned time (within 0.3 s)", Mathf.Abs(passAt - tr.tHit) < 0.3f, "passing " + F(passAt - tr.tHit) + " s from the plan");
                // westbound: the bell starts before the train enters the world; all three events still come, in order
                int kw = -1;
                for (int i = 0; i < plan.trains.Length; i++)
                {
                    var c = plan.trains[i];
                    if (c.dir != 1 || c.tA < 19 * 3600f) continue;
                    if (plan.trains.Any(o => !o.Equals(c) && Mathf.Abs(o.tEnter - c.tEnter) < 360f)) continue;
                    kw = i; break;
                }
                if (kw >= 0)
                {
                    var tw = plan.trains[kw];
                    sys.Init(); ev.Clear();
                    sys.TrainApproaching += a1; sys.TrainPassing += a2; sys.TrainCleared += a3;
                    for (float tt = tw.tBell - 5f; tt < tw.tExit + 5f; tt += Dt) sys.Step(tt, Dt);
                    sys.TrainApproaching -= a1; sys.TrainPassing -= a2; sys.TrainCleared -= a3;
                    Check("live: westbound events (bell " + F(tw.tEnter - tw.tBell) + " s before it enters) once each, in order", string.Join(",", ev) == "approach1,pass1,clear1", string.Join(",", ev));
                }
                else Check("live: an isolated westbound evening train", false, "none");
                // 2) the player on the eastbound track 40 m beyond the crossing: the train must stop short of them
                var n = new Vector2(-sys.lineU.y, sys.lineU.x);
                float sP = sys.sCrossing + 40f;
                var pp = sys.lineA + sys.lineU * sP + n * sys.trackOffset;
                player.position = new Vector3(pp.x, 0.3f, pp.y);
                IwTrafficSystem.Player = player;
                sys.Init();       // fresh slots
                int horn0 = sys.HornCount;
                t = tr.tEnter - 2f;
                float minGap = float.MaxValue, waitStart = -1f, leftAt = -1f, movedAt = -1f, creepMax = 0f; bool held = false, closedWhileHeld = true;
                long alloc = 0; int allocSteps = 0;
                float tEnd = tr.tExit + 120f;
                while (t < tEnd)
                {
                    bool measure = t > tr.tEnter + 5f;           // the whole run: the hold, the horn and the pull-away
                    long before = measure ? GC.GetAllocatedBytesForCurrentThread() : 0;
                    sys.Step(t, Dt); t += Dt;
                    if (measure) { alloc += GC.GetAllocatedBytesForCurrentThread() - before; allocSteps++; }
                    if (!sys.Info(0, out float s, out float v, out bool holding)) continue;
                    float front = s + tr.length * 0.5f;
                    if (IwTrafficSystem.Player != null) minGap = Mathf.Min(minGap, sP - front);
                    if (holding && v < 0.01f)
                    {
                        if (!held) { held = true; waitStart = t; }
                        if (sys.crossing != null && (!sys.crossing.BellOn || sys.crossing.Down < 0.99f) && front > sys.sCrossing - 140f) closedWhileHeld = false;
                        if (t - waitStart > 45f && IwTrafficSystem.Player != null) { IwTrafficSystem.Player = null; leftAt = t; }    // the player steps off after 45 s
                    }
                    if (leftAt > 0f && movedAt < 0f && v > 0.05f) movedAt = t;
                    if (leftAt > 0f && s - tr.length * 0.5f < sP) creepMax = Mathf.Max(creepMax, v);
                    if (held && IwTrafficSystem.Player == null && front > sP + 10f) break;
                }
                Check("live: with the player on the track the train stops short (never closer than 4 m)", held && minGap >= 4f, "held " + held + ", closest " + F(minGap) + " m");
                int horns = sys.HornCount - horn0;
                Check("live: the driver blasts once, then taps at most " + IwTrainSystem.HornTaps + " times in 45 s (no car alarm)", horns >= 2 && horns <= 1 + IwTrainSystem.HornTaps, horns + " soundings");
                Check("live: after the player has left the train waits about " + IwTrainSystem.RestartWait + " s", movedAt > 0f && movedAt - leftAt >= IwTrainSystem.RestartWait - 0.5f, movedAt > 0f ? F(movedAt - leftAt) + " s" : "never moved");
                Check("live: it creeps (<= " + F(IwTrainSystem.Creep) + " m/s) until its rear has passed the spot", creepMax <= IwTrainSystem.Creep + 0.05f, F(creepMax) + " m/s");
                Check("live: the crossing stays closed while the train waits near it", closedWhileHeld, closedWhileHeld ? "closed" : "opened");
                Check("live: the train goes on when the player has left", sys.Info(0, out float s2, out _, out _) && s2 + tr.length * 0.5f > sP + 10f || !sys.Info(0, out _, out _, out _), "front past the player's spot");
                Check("live: no allocation per step after warm-up", allocSteps > 0 && alloc == 0, alloc + " B over " + allocSteps + " steps");
                // 3) the story API: a forced 5-car westbound train in a quiet minute arrives and rings the crossing
                IwTrafficSystem.Player = null;
                sys.Init();
                float tq = tr.tExit + 30f;
                bool rang = false, seenW = false; int cars = 0;
                sys.Step(tq, Dt);
                sys.ForceTrain(1, 1, true);
                for (float tt = tq; tt < tq + 240f; tt += Dt)
                {
                    sys.Step(tt, Dt);
                    if (sys.crossing != null && sys.crossing.BellOn) rang = true;
                    if (sys.Info(1, out _, out _, out _) && !seenW) { seenW = true; cars = sys.GetComponentsInChildren<IwTrainCar>(false).Length; }
                }
                Check("live: ForceTrain(west, 5-car) runs and rings the crossing", seenW && rang && cars == 5, "seen " + seenW + ", rang " + rang + ", " + cars + " cars");
                Forced(sys, tr.tExit + 400f);
                Midnight(sys);
                HoldNextLive(sys);
            }
            finally
            {
                IwTrafficSystem.Player = savedPlayer;
                UnityEngine.Object.DestroyImmediate(player.gameObject);
            }
        }
    }
}
