// IwTrafficSoak.cs  -  the traffic as the PLAYER sees it (full-game pass, finding 07-13): the real IwTrafficSystem (spawning, removal, all ten
// vehicle types) steps for about 65 simulated minutes around a scripted camera, with the town's buildings, walls, poles and invisible
// boundary boxes as colliders (built from the layout JSON, no scene needed). The older busy-town test has no camera and no buildings, so
// it could not see what a player sees. Watches: the closed crossing on the rail road (18:40, 21:30), Route 122 walked up and down,
// the back lane, the east end of Pref Road 2, and a new game (traffic held by the game, then let go). Asserts:
//   * nothing appears or disappears with a bumper or the roof in view, nor behind a fence one can see through (FR-131);
//   * a look of a quarter of a second to the side and back takes no car off the street (FR-130);
//   * at most MaxAtClosure vehicles stand at a road's closed end (one car less at the east end), MaxHeldUp with the player in their way, and
//     few drive up to the closed crossing;
//   * on Route 122 cars keep coming (at least 2 moving vehicles seen per minute) and both directions carry minivans, hatchbacks and kei cars; no
//     full-size car on a kei lane;
//   * no first-in-line car stands more than 30 s at a junction for anything but a red light; a queue flows off at green; the stream out of
//     the back lane lets the main road go after a while;
//   * the street is alive 2 s after the game lets the traffic go;
//   * a pole hides no car, a wall hides one after half a second, an invisible boundary box hides nothing;
//   * a car parked where its road ends is passed by the ones that go on, without touching it or the oncoming cars;
//   * a bus that stands at its pole for two minutes is passed while the other side is free: no long queue, nobody touches it (FR-132);
//   * the timetable bus is as quiet indoors as the rest of the street, and a short look to the side does not take it away either;
//   * a vehicle's heading never snaps (sim alone, 60 steps per second).
// Called by IwTrafficTests.Run. About half a minute in the Editor.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static class IwTrafficSoak
    {
        const float Dt = 0.05f, EyeHeight = 1.6f, WalkSpeed = 1.5f, SeenRange = 150f;
        public const int MaxAtClosure = 3, MaxHeldUp = 6;
        /// <summary>The closed end of the rail road, Route 122 east of the home in both directions, the last lane before the kei-only exit.</summary>
        const string ClosureLane = "e23_rail_road_fc", EastLane = "e20_r122_fc", WestLane = "e20_r122_bc", EastEndLane = "e15_pref2_fc";

        static Action<string, bool, object> check;
        static float clockMinute;

        /// <summary>Walls of the layout one can see through (Tools/world/streets: cutout materials).</summary>
        static readonly string[] SeeThroughWalls = { "chainlink", "aluminium_fence", "steel_fence" };

        /// <summary>What one watch saw.</summary>
        class Seen
        {
            public int spawnedInView, removedInView, spawned, removed, steps, movingSeen, maxAtClosure, fullOnKei, upToClosure;
            public float longestWait; public string firstBad = "", waitAt = "";
            public readonly int[] east = new int[IwTrafficSim.TypeCount], west = new int[IwTrafficSim.TypeCount];
            public float Minutes { get { return steps * Dt / 60f; } }
            public override string ToString() { return spawned + " appeared (" + spawnedInView + " in view), " + removed + " left (" + removedInView + " in view)" + (firstBad.Length > 0 ? ", first: " + firstBad : ""); }
        }

        class Town : IDisposable
        {
            public readonly GameObject root = new GameObject("SoakTown");
            public readonly IwTrafficSystem sys;
            public readonly Camera cam;
            public readonly IwSignalController sig;
            public readonly Dictionary<string, object> layout;
            readonly List<GameObject> templates = new List<GameObject>();
            readonly List<Mesh> meshes = new List<Mesh>();
            readonly Plane[] planes = new Plane[6];
            readonly Transform boundaries, fences;
            readonly Material opaque = new Material(Shader.Find("Standard")), cutout = new Material(Shader.Find("Standard")) { renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest };
            readonly RaycastHit[] hits = new RaycastHit[64];
            readonly bool[] was = new bool[IwTrafficSim.MaxVehicles];
            readonly float[] age = new float[IwTrafficSim.MaxVehicles], wait = new float[IwTrafficSim.MaxVehicles], stand = new float[IwTrafficSim.MaxVehicles];
            readonly int[] lane = new int[IwTrafficSim.MaxVehicles];
            readonly bool[] counted = new bool[IwTrafficSim.MaxVehicles];
            readonly Vector3[] pos = new Vector3[IwTrafficSim.MaxVehicles], fwd = new Vector3[IwTrafficSim.MaxVehicles];
            readonly float[] half = new float[IwTrafficSim.MaxVehicles];

            public Town(IwLaneGraph g)
            {
                layout = J.O(J.Parse(File.ReadAllText(IwWorldConfig.LayoutPath)));
                var world = Child(root.transform, "World"); var solid = Child(world, "Solid");
                boundaries = Child(world, "Boundaries"); fences = Child(world, "Fences");
                foreach (var o in J.A(layout, "buildings"))
                {
                    var d = J.O(o); var c = J.V2(J.Get(d, "center")).Value; var s = J.V2(J.Get(d, "size")).Value; float h = Mathf.Max(2.5f, J.F(d, "height", 6f));
                    Box(solid, new Vector3(c.x, h * 0.5f, c.y), J.F(d, "facing"), new Vector3(s.x, h, s.y), opaque);
                }
                foreach (var o in J.A(layout, "walls"))
                {
                    var d = J.O(o); bool see = Array.IndexOf(SeeThroughWalls, J.S(d, "kind")) >= 0;
                    Line(see ? fences : solid, J.Polyline(J.Get(d, "polyline")), J.F(d, "height", 1f), 0.12f, see ? cutout : opaque);
                }
                foreach (var o in J.A(layout, "poles")) { var d = J.O(o); var p = J.V2(J.Get(d, "pos")).Value; Box(solid, new Vector3(p.x, 4f, p.y), 0f, new Vector3(0.34f, 8f, 0.34f), opaque); }
                foreach (var o in J.A(layout, "boundaries")) { var d = J.O(o); Line(Child(boundaries, J.S(d, "id")), J.Polyline(J.Get(d, "polyline")), Mathf.Max(1.8f, J.F(d, "height", 2f)), 0.3f, null); }
                var cg = new GameObject("SoakCamera"); cg.transform.SetParent(root.transform, false); cg.tag = "MainCamera"; cam = cg.AddComponent<Camera>(); cam.fieldOfView = 60f; cam.aspect = 16f / 9f;
                sig = root.AddComponent<IwSignalController>(); sig.graph = g;
                var tg = new GameObject("SoakTraffic"); tg.transform.SetParent(root.transform, false);
                sys = tg.AddComponent<IwTrafficSystem>();
                sys.graph = g; sys.signals = sig; sys.seed = 20260815;
                sys.types = new IwTrafficSystem.TypeEntry[IwTrafficSim.TypeCount];
                for (int t = 0; t < IwTrafficSim.TypeCount; t++)
                {
                    var sp = IwTrafficSim.DefaultSpec((IwTrafficSim.VType)t);
                    var go = IwTrafficTests.MakeRigTemplate("Soak_" + (IwTrafficSim.VType)t); templates.Add(go);
                    var rig = go.GetComponent<IwVehicleRig>(); rig.type = t; rig.length = sp.length; rig.width = sp.halfWidth * 2f; rig.wheelbase = sp.wheelbase;
                    sys.types[t] = new IwTrafficSystem.TypeEntry { name = go.name, prefab = go, pool = IwWorldBuilder.PoolSize[t] };
                }
                sys.Setup();
                Physics.SyncTransforms();
            }

            static Transform Child(Transform p, string n) { var t = new GameObject(n).transform; t.SetParent(p, false); return t; }
            /// <summary>A box as the world's meshes are: collider and renderer on one object. Without a material (null) nothing is drawn: an invisible box.</summary>
            static GameObject Box(Transform p, Vector3 c, float yaw, Vector3 size, Material m)
            {
                var t = Child(p, "B"); t.SetPositionAndRotation(c, Quaternion.Euler(0f, yaw, 0f)); t.gameObject.AddComponent<BoxCollider>().size = size;
                if (m != null) t.gameObject.AddComponent<MeshRenderer>().sharedMaterial = m;
                return t.gameObject;
            }
            static void Line(Transform p, List<Vector2> l, float h, float w, Material m)
            {
                for (int i = 1; i < l.Count; i++)
                {
                    Vector2 a = l[i - 1], b = l[i]; float len = Vector2.Distance(a, b); if (len < 0.05f) continue;
                    Box(p, new Vector3((a.x + b.x) * 0.5f, h * 0.5f, (a.y + b.y) * 0.5f), Mathf.Atan2(b.x - a.x, b.y - a.y) * Mathf.Rad2Deg, new Vector3(w, h, len), m);
                }
            }

            public void Dispose()
            {
                foreach (var t in templates) UnityEngine.Object.DestroyImmediate(t);
                foreach (var m in meshes) UnityEngine.Object.DestroyImmediate(m);
                UnityEngine.Object.DestroyImmediate(root); UnityEngine.Object.DestroyImmediate(opaque); UnityEngine.Object.DestroyImmediate(cutout);
            }

            public Vector3 Eye { get { return cam.transform.position; } }
            public void Look(Vector3 feet, float yaw) { cam.transform.SetPositionAndRotation(feet + Vector3.up * EyeHeight, Quaternion.Euler(0f, yaw, 0f)); }

            /// <summary>Free line of sight from the camera to p (the invisible boundary boxes and the see-through fences do not hide anything).</summary>
            bool Free(Vector3 p)
            {
                var d = p - Eye; float m = d.magnitude;
                int n = Physics.RaycastNonAlloc(Eye, d / m, hits, m, ~0, QueryTriggerInteraction.Ignore);
                for (int i = 0; i < n; i++) { var t = hits[i].collider.transform; if (!t.IsChildOf(boundaries) && !t.IsChildOf(fences)) return false; }
                return true;
            }
            bool InFrame(Vector3 p) { for (int i = 0; i < 6; i++) if (planes[i].GetDistanceToPoint(p) < 0f) return false; return true; }
            /// <summary>The player can see this vehicle: a bumper or the roof is in the picture, within SeenRange, with nothing in the way.</summary>
            bool InView(Vector3 p, Vector3 f, float h)
            {
                if ((p - Eye).sqrMagnitude > SeenRange * SeenRange) return false;
                GeometryUtility.CalculateFrustumPlanes(cam, planes);
                Vector3 a = p + f * (h - 0.1f) + Vector3.up * 0.8f, b = p - f * (h - 0.1f) + Vector3.up * 0.8f, c = p + Vector3.up * 1.4f;
                return InFrame(a) && Free(a) || InFrame(b) && Free(b) || InFrame(c) && Free(c);
            }

            /// <summary>One frame of the game: the camera is set, the traffic steps, what changed is written to s.</summary>
            public void Step(Seen s)
            {
                var g = sys.graph; var sim = sys.Sim;
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { var f = sim.V[i]; was[i] = f.active; age[i] = f.age; pos[i] = f.pos; fwd[i] = f.fwd; half[i] = f.active ? f.Half : 0f; }
                sig.clockOffset += Dt;
                sys.StepForTests(Dt, true);
                s.steps++;
                int atClosure = 0;
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
                {
                    var f = sim.V[i];
                    bool fresh = f.active && (!was[i] || f.age < age[i]);
                    if (was[i] && (!f.active || fresh))
                    {
                        s.removed++;
                        if (InView(pos[i], fwd[i], half[i])) { s.removedInView++; Bad(s, "gone in view", pos[i], f.type); }
                    }
                    if (!f.active) { counted[i] = false; wait[i] = stand[i] = 0f; continue; }
                    if (fresh)
                    {
                        s.spawned++; counted[i] = false; wait[i] = stand[i] = 0f; lane[i] = -1;
                        if (InView(f.pos, f.fwd, f.Half)) { s.spawnedInView++; Bad(s, "appeared in view", f.pos, f.type); }
                    }
                    var sg = g.segs[f.seg];
                    if (f.seg != lane[i])
                    {
                        if (sg.id == EastLane) s.east[(int)f.type]++; else if (sg.id == WestLane) s.west[(int)f.type]++; else if (sg.id == ClosureLane) s.upToClosure++;
                        lane[i] = f.seg;
                    }
                    if (sg.box == TlBox.Kei && !f.spec.kei) s.fullOnKei++;
                    if (!counted[i] && f.v > 1f && s.steps % 10 == 0 && InView(f.pos, f.fwd, f.Half)) { counted[i] = true; s.movingSeen++; }
                    stand[i] = f.v < 0.1f ? stand[i] + Dt : 0f;
                    if (stand[i] > 5f && (sg.id == ClosureLane || (sg.id == EastEndLane && f.next < 0))) atClosure++;   // (those that go on there only give way at the one-lane road)
                    // first in line at a junction, held by anything but a red light, a stop line or the barrier, though a way on has room
                    bool held = f.v < 0.1f && f.holding && f.next >= 0 && f.blockCode != 1 && f.blockCode != 4;
                    if (!held) wait[i] = 0f; else if (Room(f)) wait[i] += Dt;
                    if (wait[i] > s.longestWait) { s.longestWait = wait[i]; s.waitAt = f.type + " on " + sg.id; }
                }
                s.maxAtClosure = Mathf.Max(s.maxAtClosure, atClosure);
            }

            /// <summary>Straight on (or on any way of the vehicle's size when nothing goes straight on) the junction is free and the next lane has room.</summary>
            bool Room(IwTrafficSim.Veh f)
            {
                var g = sys.graph; bool straight = false, room = false, any = false;
                foreach (int c in g.segs[f.seg].next)
                {
                    var cg = g.segs[c]; int t = cg.next[0];
                    if (cg.turn == TlTurn.Round || !IwTrafficSim.Fits(f.type, cg.box) || !IwTrafficSim.Fits(f.type, g.segs[t].box)) continue;
                    bool free = sys.Sim.V.All(w => !w.active || (w.seg != t || w.s - w.Half > f.spec.length + 1.5f) && Array.IndexOf(cg.conflicts, w.seg) < 0 && !(w.committed && Array.IndexOf(cg.conflicts, w.next) >= 0));
                    any |= free;
                    if (cg.turn == TlTurn.Straight) { straight = true; room |= free; }
                }
                return straight ? room : any;
            }

            void Bad(Seen s, string what, Vector3 p, IwTrafficSim.VType t)
            {
                if (s.firstBad.Length > 0) return;
                s.firstBad = t + " " + what + " at " + p.x.ToString("0") + ", " + p.z.ToString("0") + ", " + (p - Eye).magnitude.ToString("0") + " m away";
            }

            /// <summary>One more box in the town: a wall, a fence one can see through, or an invisible box.</summary>
            public GameObject Blocker(string kind, Vector3 centre, Vector3 size) { return Box(kind == "wall" ? root.transform : kind == "fence" ? fences : boundaries, centre, 0f, size, kind == "wall" ? opaque : kind == "fence" ? cutout : null); }

            /// <summary>A wall chunk as the town has them, one mesh with two materials: an upright 12 x 6 m sheet facing -z, its left half (-x) solid, its right
            /// half a fence one can see through.</summary>
            public GameObject MixedWall(Vector3 centre)
            {
                var mesh = new Mesh { name = "MixedWall", subMeshCount = 2 }; meshes.Add(mesh);
                mesh.vertices = new[] { new Vector3(-6f, -3f, 0f), new Vector3(0f, -3f, 0f), new Vector3(6f, -3f, 0f), new Vector3(-6f, 3f, 0f), new Vector3(0f, 3f, 0f), new Vector3(6f, 3f, 0f) };
                mesh.SetTriangles(new[] { 0, 3, 4, 0, 4, 1 }, 0); mesh.SetTriangles(new[] { 1, 4, 5, 1, 5, 2 }, 1);
                var t = Child(root.transform, "MixedWall"); t.position = centre;
                t.gameObject.AddComponent<MeshCollider>().sharedMesh = mesh;
                t.gameObject.AddComponent<MeshRenderer>().sharedMaterials = new[] { opaque, cutout };
                return t.gameObject;
            }

            public void Clear() { IwTrafficTests.ClearTraffic(sys); }

            /// <summary>The camera stands at `feet` and looks along yaw; every 10 s it looks 150 degrees to the side for a quarter of a second. Returns the
            /// number of glances; gone: vehicles in plain view right before one that are not there right after it.</summary>
            public int Glance(Vector3 feet, float yaw, float minuteOfDay, float minutes, out int standing, out int gone, out string who)
            {
                clockMinute = minuteOfDay; Clear();
                var s = new Seen(); int glances = 0; standing = gone = 0; who = "";
                var seen = new bool[IwTrafficSim.MaxVehicles]; var old = new float[IwTrafficSim.MaxVehicles];
                for (float t = 0f; t < minutes * 60f; t += 10f)
                {
                    Look(feet, yaw); for (float x = 0f; x < 9.75f; x += Dt) Step(s);
                    for (int i = 0; i < seen.Length; i++) { var f = sys.Sim.V[i]; seen[i] = f.active && InView(f.pos, f.fwd, f.Half); old[i] = f.age; if (seen[i] && f.v < 0.1f) standing++; }
                    Look(feet, yaw + 150f); for (int k = 0; k < 5; k++) Step(s);
                    Look(feet, yaw); Step(s); glances++;
                    for (int i = 0; i < seen.Length; i++)
                    {
                        var f = sys.Sim.V[i]; if (!seen[i] || (f.active && f.age >= old[i])) continue;
                        gone++; if (who.Length < 160) who += ", " + f.type + " " + (f.pos - Eye).magnitude.ToString("0") + " m away";
                    }
                }
                return glances;
            }

            /// <summary>The camera stands at `feet` and looks from yaw0 to yaw1 and back (12 s per sweep) for `minutes` at a minute of the day.</summary>
            public Seen Stand(Vector3 feet, float yaw0, float yaw1, float minuteOfDay, float minutes)
            {
                clockMinute = minuteOfDay; Clear();
                var s = new Seen();
                for (float t = 0f; t < minutes * 60f; t += Dt) { Look(feet, Mathf.Lerp(yaw0, yaw1, 0.5f - 0.5f * Mathf.Cos(t * Mathf.PI / 12f))); Step(s); }
                return s;
            }

            /// <summary>The camera walks up and down a polyline at walking speed, looking ahead with a slow sweep to both sides.</summary>
            public Seen Walk(List<Vector2> path, float minuteOfDay, float minutes)
            {
                clockMinute = minuteOfDay; Clear();
                var s = new Seen(); float len = IwLayout.PolylineLength(path);
                for (float t = 0f; t < minutes * 60f; t += Dt)
                {
                    float d = t * WalkSpeed % (2f * len); bool back = d > len; if (back) d = 2f * len - d;
                    int i = 1; while (i < path.Count - 1 && d > Vector2.Distance(path[i - 1], path[i])) { d -= Vector2.Distance(path[i - 1], path[i]); i++; }
                    Vector2 a = path[i - 1], b = path[i], u = (b - a) * (1f / Mathf.Max(0.01f, Vector2.Distance(a, b))), p = a + u * d;
                    if (back) u = u * -1f;
                    Look(new Vector3(p.x, 0f, p.y), Mathf.Atan2(u.x, u.y) * Mathf.Rad2Deg + 35f * Mathf.Sin(t * 0.35f));
                    Step(s);
                }
                return s;
            }
        }

        public static void Run(IwLaneGraph g, Action<string, bool, object> report)
        {
            check = report;
            var savedClock = IwTownClock.Source; var savedPlayer = IwTrafficSystem.Player; bool savedSup = IwTrafficSystem.Suppressed; int savedQ = IwTrafficSystem.Quality;
            var watch = System.Diagnostics.Stopwatch.StartNew();
            Town town = null;
            try
            {
                IwTownClock.Source = () => clockMinute; IwTrafficSystem.Player = null; IwTrafficSystem.Suppressed = false; IwTrafficSystem.Quality = 1;
                town = new Town(g);
                Closure(town, "18:40", 18 * 60 + 40); Closure(town, "21:30", 21 * 60 + 30);
                Route122(town);
                BackLane(town);
                EastEnd(town);
                NewGame(town);
                Glances(town);
                Corner(town);
                OutOfSight(town);
                StandingBus(town);
                PasserAndSwing(town);
                TimetableBus(town);
                Queues(g);
                ParkedCar(g);
                Headings(g);
                Debug.Log("FTF-INFO traffic soak: " + (watch.ElapsedMilliseconds / 1000f).ToString("0.0") + " s of real time");
            }
            finally
            {
                if (town != null) town.Dispose();
                IwTownClock.Source = savedClock; IwTrafficSystem.Player = savedPlayer; IwTrafficSystem.Suppressed = savedSup; IwTrafficSystem.Quality = savedQ;
            }
        }

        static void NothingPops(string where, Seen s)
        {
            check("soak " + where + ": nothing appears or disappears in view (" + s.Minutes.ToString("0") + " min)", s.spawnedInView == 0 && s.removedInView == 0, s);
        }

        // ------------------------------------------------------------------------------------------------ watches
        /// <summary>The road to the closed level crossing, watched from its pavement: along the road to the barrier from 70 m away (the old code let
        /// cars vanish there in plain view), beside the last metres looking around, and from a spot in the turning circle, where the player holds
        /// everybody up. From behind the barrier no car comes: a watch there proves nothing.</summary>
        static void Closure(Town t, string at, float minute)
        {
            var s = t.Stand(new Vector3(-16.6f, 0f, 69.9f), 18f, 68f, minute, 5f);
            NothingPops("closed crossing " + at, s);
            check("soak closed crossing " + at + ": the watch sees the traffic there", s.movingSeen >= s.Minutes, s.movingSeen + " moving seen");
            s = t.Stand(new Vector3(29.5f, 0f, 114.3f), 0f, 360f, minute, 5f);
            NothingPops("beside the barrier " + at, s);
            check("soak closed crossing " + at + ": at most " + MaxAtClosure + " vehicles stand there", s.maxAtClosure <= MaxAtClosure, s.maxAtClosure + " at most, " + s.movingSeen + " moving seen");
            check("soak closed crossing " + at + ": at most 6 vehicles a minute drive up to it", s.upToClosure <= 6f * s.Minutes, s.upToClosure + " in " + s.Minutes.ToString("0") + " min");
            s = t.Stand(new Vector3(41.3f, 0f, 125.2f), 0f, 360f, minute, 5f);
            check("soak closed crossing " + at + ": with somebody standing in the turning circle the line stays at " + MaxHeldUp + " or less", s.maxAtClosure <= MaxHeldUp, s.maxAtClosure + " at most");
        }

        static void Route122(Town t)
        {
            var s = t.Walk(new List<Vector2> { new Vector2(-30f, 2.6f), new Vector2(0f, -3.6f), new Vector2(110f, -25.2f) }, 18 * 60 + 40, 15f);
            NothingPops("Route 122", s);
            check("soak Route 122: at least 2 moving vehicles seen per minute", s.movingSeen >= 2f * s.Minutes, s.movingSeen + " in " + s.Minutes.ToString("0") + " min");
            Func<int[], IwTrafficSim.VType[], int> sum = (n, types) => types.Sum(x => n[(int)x]);
            var kei = new[] { IwTrafficSim.VType.KeiTall, IwTrafficSim.VType.KeiHeight, IwTrafficSim.VType.KeiVan, IwTrafficSim.VType.KeiTruck };
            Func<int[], string> list = n => string.Join(" ", Enumerable.Range(0, n.Length).Where(i => n[i] > 0).Select(i => (IwTrafficSim.VType)i + " " + n[i]).ToArray());
            foreach (var dir in new[] { new KeyValuePair<string, int[]>("eastbound", s.east), new KeyValuePair<string, int[]>("westbound", s.west) })
                check("soak Route 122 " + dir.Key + ": minivans, hatchbacks and kei cars", dir.Value[(int)IwTrafficSim.VType.Minivan] > 0 && dir.Value[(int)IwTrafficSim.VType.Hatch] > 0 && sum(dir.Value, kei) > 0, list(dir.Value));
            check("soak: no full-size car on a kei lane", s.fullOnKei == 0, s.fullOnKei + " vehicle steps");
            check("soak Route 122: nobody first in line stands over 30 s for anything but a light", s.longestWait <= 30f, s.longestWait.ToString("0") + " s, " + s.waitAt);
        }

        static void BackLane(Town t)
        {
            var s = t.Walk(new List<Vector2> { new Vector2(-1.5f, -2f), new Vector2(-6.2f, -21.5f), new Vector2(-3f, -26.6f), new Vector2(72f, -41.6f) }, 18 * 60 + 40, 5f);
            NothingPops("back lane", s);
        }

        static void EastEnd(Town t)
        {
            var s = t.Stand(new Vector3(361.7f, 0f, 42.9f), 225f, 255f, 18 * 60 + 40, 10f);
            NothingPops("east end", s);
            check("soak east end: at most " + (MaxAtClosure - 1) + " cars that cannot go on stand there", s.maxAtClosure <= MaxAtClosure - 1, s.maxAtClosure + " at most, " + s.movingSeen + " moving seen");
        }

        /// <summary>The game holds the traffic behind its loading card and lets it go when play starts: 2 s later the street is alive (07-8).</summary>
        static void NewGame(Town t)
        {
            foreach (float minute in new[] { 17f * 60f + 58f, 18f * 60f + 40f })
            {
                clockMinute = minute; t.Clear(); t.Look(new Vector3(0f, 0f, -3.3f), 290f);   // the layout's spawn `start` (07-1): down Route 122 to P1
                var s = new Seen();
                IwTrafficSystem.Suppressed = true;
                for (float x = 0f; x < 8f; x += Dt) t.Step(s);
                int before = t.sys.Sim.ActiveCount;
                IwTrafficSystem.Suppressed = false;
                for (float x = 0f; x < 2f; x += Dt) t.Step(s);
                check("soak new game " + IwTownClock.Format(minute) + ": at least 12 vehicles 2 s after play starts, none appeared in view", t.sys.Sim.ActiveCount >= 12 && s.spawnedInView == 0,
                      before + " while held, " + t.sys.Sim.ActiveCount + " after 2 s; " + s);
            }
        }

        /// <summary>FR-130: the queue at a red light, seen from 45-60 m; the old code took cars that stood there in the first frame out of the picture.</summary>
        static void Glances(Town t)
        {
            int standing, gone; string who;
            int n = t.Glance(new Vector3(160f, 0f, -24f), 101f, 18 * 60 + 40, 20f, out standing, out gone, out who);
            check("soak glance at P7 from the west: after a look of 0.25 s to the side every car is still there", gone == 0 && standing > n / 4, n + " glances, " + standing + " standing vehicles in view, " + gone + " gone" + who);
            n = t.Glance(new Vector3(20f, 0f, 5f), -79f, 18 * 60 + 40, 20f, out standing, out gone, out who);
            check("soak glance at P1 from the east: after a look of 0.25 s to the side every car is still there", gone == 0 && standing > n / 4, n + " glances, " + standing + " standing vehicles in view, " + gone + " gone" + who);
        }

        /// <summary>FR-131: the places where a see-through fence stands before the road: the corner of P1 and the lane at the mound.</summary>
        static void Corner(Town t)
        {
            foreach (var at in new[] { new KeyValuePair<string, Vector3>("the corner of P1", new Vector3(-41f, 0f, 17f)), new KeyValuePair<string, Vector3>("Route 122 south pavement", new Vector3(-22f, 0f, 1f)), new KeyValuePair<string, Vector3>("the mound lane", new Vector3(16f, 0f, 57f)) })
                NothingPops("fences at " + at.Key, t.Stand(at.Value, 0f, 360f, 18 * 60 + 40, 10f));
        }

        /// <summary>07-3: what counts as out of sight, and for how long, before a trip that has ended is taken off the street.</summary>
        static void OutOfSight(Town t)
        {
            // far outside the town: a car seen from the side, 60 m away, with one thing halfway
            Vector3 feet = new Vector3(3000f, 0f, 0f), car = new Vector3(3000f, 0f, 60f); t.Look(feet, 0f); t.sys.StepForTests(0f);
            Func<string, float, float, GameObject> put = (kind, width, z) => t.Blocker(kind, new Vector3(3000f, 4f, z), new Vector3(width, 8f, 0.34f));
            Func<GameObject[], bool> hides = o => { Physics.SyncTransforms(); bool h = t.sys.Hidden(car, Vector3.right, 1.7f); foreach (var x in o) UnityEngine.Object.DestroyImmediate(x); return h; };
            bool pole = hides(new[] { put("wall", 0.34f, 30f) }), wall = hides(new[] { put("wall", 6f, 30f) }), box = hides(new[] { put("box", 6f, 30f) }), fence = hides(new[] { put("fence", 6f, 30f) });
            bool behind = hides(new[] { put("fence", 6f, 20f), put("box", 6f, 25f), put("wall", 6f, 30f) });
            check("soak out of sight: a wall hides a car, also behind a fence; a pole, a boundary box and a see-through fence do not", wall && behind && !pole && !box && !fence, "wall " + wall + ", behind a fence " + behind + ", pole " + pole + ", boundary " + box + ", fence " + fence);
            bool left = hides(new[] { t.MixedWall(new Vector3(3003f, 3f, 30f)) }), right = hides(new[] { t.MixedWall(new Vector3(2997f, 3f, 30f)) });
            check("soak out of sight: of one mesh with wall and fence only the wall hides", left && !right, "wall half " + left + ", fence half " + right);

            // a car on Route 122 whose trip has ended, in the picture but behind a wall right before the camera
            t.Clear(); clockMinute = 18f * 60f + 40f;
            var sim = t.sys.Sim; int seg = t.sys.graph.IndexOf(EastLane);
            var f = sim.Spawn(IwTrafficSim.VType.Minivan, seg, t.sys.graph.segs[seg].length * 0.5f, 0f, 14f);
            Vector3 eye = f.pos + new Vector3(0f, 0f, 60f); t.Look(eye, 180f);
            var screen = t.Blocker("wall", eye + new Vector3(0f, 2f, -1f), new Vector3(8f, 6f, 0.2f)); Physics.SyncTransforms();
            t.sys.StepForTests(Dt, true); f.wantsDespawn = true;      // (in the picture: its time out of sight starts at 0)
            int id = f.index; float age = f.age, goneAt = -1f;
            for (float x = Dt; x < 3f && goneAt < 0f; x += Dt) { float was = age; t.sys.StepForTests(Dt, true); age = sim.V[id].age; if (!sim.V[id].active || age < was) goneAt = x; }
            UnityEngine.Object.DestroyImmediate(screen); Physics.SyncTransforms();
            check("soak out of sight: a car goes only after " + IwTrafficSystem.HiddenHold + " s without a break behind a wall", goneAt >= IwTrafficSystem.HiddenHold && goneAt < 1f, "gone after " + goneAt.ToString("0.00") + " s");
        }

        /// <summary>Six cars standing at the light of the rail road flow off at green one after the other; a car on Route 122 that wants into the back
        /// lane while eight stream out of it is not held for longer than 30 s.</summary>
        static void Queues(IwLaneGraph g)
        {
            Func<IwTrafficSim, string, float, string, IwTrafficSim.VType, IwTrafficSim.Veh> put = (sim, lane, fromEnd, way, type) =>
            {
                int k = g.IndexOf(lane); var f = sim.Spawn(type, k, g.segs[k].length - fromEnd, 0f, 2f);
                if (f != null && way != null) f.next = g.IndexOf(way);
                return f;
            };
            const float dt = 0.05f;
            var a = new IwTrafficSim(g); a.Seed(3); a.hasPlayer = false;
            var row = Enumerable.Range(0, 6).Select(i => put(a, "e23_rail_road_bc", 4f + 6f * i, null, IwTrafficSim.VType.KeiTall)).ToArray(); int road = g.IndexOf("e23_rail_road_bc");
            float t = 0f; for (; t < 90f && row.Any(f => f != null && f.active && f.seg == road); t += dt) a.Step(dt);
            check("soak queues: six cars get away in one green of 20 s and a little", row.All(f => f != null) && t < 26f, t.ToString("0.0") + " s");

            var b = new IwTrafficSim(g); b.Seed(4); b.hasPlayer = false;
            var stream = Enumerable.Range(0, 8).Select(i => put(b, "e05_lane_a_bc", 4f + 6f * i, "c032", i % 2 == 0 ? IwTrafficSim.VType.KeiTall : IwTrafficSim.VType.Bicycle)).ToArray();
            var main = put(b, "e17_r122_fc", 0.5f, "c033", IwTrafficSim.VType.Bicycle);   // over the line, as the short lane there makes them stop
            int from = main != null ? main.seg : -1;
            for (t = 0f; t < 120f && main != null && main.seg == from; t += dt) b.Step(dt);
            check("soak queues: the stream out of the back lane holds a car on Route 122 for at most 30 s", stream.All(f => f != null) && main != null && t < 30f, t.ToString("0.0") + " s, " + stream.Count(f => f != null && g.segs[f.seg].id == "e05_lane_a_bc") + " still in the lane");
        }

        /// <summary>FR-52: a full-size car that cannot leave by the kei-only exit parks at the kerb of the last lane; kei cars drive round it while
        /// others come the other way, and nobody touches anybody.</summary>
        static void ParkedCar(IwLaneGraph g)
        {
            const float dt = 0.05f;
            var sim = new IwTrafficSim(g); sim.Seed(5); sim.hasPlayer = false;
            int east = g.IndexOf(EastEndLane), west = g.IndexOf(EastEndLane.Replace("_fc", "_bc"));
            var van = sim.Spawn(IwTrafficSim.VType.Minivan, east, 12f, 5f, 14f);
            for (float t = 0f; t < 40f && !van.parked; t += dt) sim.Step(dt);
            check("soak parked car: a minivan at the east end pulls over and parks at the kerb", van.active && van.parked && van.v < 0.01f && g.segs[van.seg].id == EastEndLane, "s " + van.s.ToString("0.0") + " of " + g.segs[east].length.ToString("0.0") + ", lateral " + van.lateral.ToString("0.00"));
            int passed = 0, touch = 0, sent = 0; float longest = 0f; string who = "";
            var inside = new float[IwTrafficSim.MaxVehicles];
            for (int step = 0; step < 6000; step++)
            {
                if (step % 300 == 0 && sent < 12 && sim.Spawn(sent % 3 == 2 ? IwTrafficSim.VType.Scooter : IwTrafficSim.VType.KeiTall, east, 3f, 4f, 14f) != null) sent++;
                if (step % 200 == 100) sim.Spawn(step % 400 == 100 ? IwTrafficSim.VType.KeiHeight : IwTrafficSim.VType.Hatch, west, 3f, 4f, 14f);
                sim.Step(dt);
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
                {
                    var f = sim.V[i]; if (!f.active || f == van) continue;
                    if (f.seg == east) { inside[i] += dt; longest = Mathf.Max(longest, inside[i]); }
                    else if (inside[i] > 0f) { inside[i] = 0f; passed++; }
                    if (f.wantsDespawn || f.seg != east && f.seg != west) { if (f.seg != east) sim.Despawn(f); continue; }
                    for (int j = 0; j < IwTrafficSim.MaxVehicles; j++)
                    {
                        var w = sim.V[j]; if (j == i || !w.active || (j < i && w != van) || !(w.seg == east || w.seg == west)) continue;
                        if (Touch(f, w)) { touch++; if (who.Length == 0) who = f.type + " / " + w.type + " on " + g.segs[f.seg].id + " s " + f.s.ToString("0.0") + " lat " + f.lateral.ToString("0.00"); }
                    }
                }
            }
            check("soak parked car: everybody who goes on passes it within a minute", passed >= sent - 1 && sent >= 10 && longest < 60f, passed + " of " + sent + " passed, longest " + longest.ToString("0") + " s on the lane");
            check("soak parked car: nobody touches it or an oncoming vehicle", touch == 0, touch + " steps" + (who.Length > 0 ? ", first " + who : ""));
        }

        /// <summary>FR-132: the last bus of the evening stands at its pole for two minutes; on the old code everything behind it stood too (up to 17 vehicles on
        /// Route 122). Now the others drive round it while nothing comes, and it pulls away when nobody is beside it.</summary>
        static void StandingBus(Town t)
        {
            const float hold = 125f;
            var poles = J.A(J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath))), "poles").Select(J.O).ToDictionary(p => J.S(p, "id"), p => J.V3(J.Get(p, "stopPoint")).Value);
            clockMinute = 18 * 60 + 15;
            foreach (var way in new[] { new[] { "busstop_museum_0", "busstop_honcho3_0" }, new[] { "busstop_honcho3_1", "busstop_museum_1" } })
            {
                var sim = t.sys.Sim; int stands = 0, sumQueue = 0, maxQueue = 0, passed = 0, touch = 0; float longest = 0f, slowest = 0f; string who = "";
                var wait = new float[IwTrafficSim.MaxVehicles]; var behind = new bool[IwTrafficSim.MaxVehicles];
                for (int round = 0; round < 5; round++)
                {
                    t.Clear(); var s = new Seen(); t.Look(poles[way[0]] + new Vector3(0f, 0f, 60f), 180f);
                    for (float x = 0f; x < 40f + 10f * round; x += Dt) t.Step(s);
                    // the bus, as a ride that comes to its kerb stop from 30 m away (tried until the lane is free there)
                    var req = new IwRideRequest { type = IwTrafficSim.VType.Bus, ownerRemoves = true, id = "soak_bus", stops = way.Select((p, i) => new IwRideStopDef { point = poles[p], kerb = true, dwell = 5f, hold = i == 0 }).ToArray() };
                    int seg; float at; new IwRoutePlanner(t.sys.graph).NearestLanePoint(poles[way[0]], IwTrafficSim.VType.Bus, true, out seg, out at);
                    IwRide ride = null; IwTrafficSim.Veh bus = null;
                    for (float x = 0f; x < 60f && ride == null; x += Dt)
                    {
                        t.Step(s); bus = sim.Spawn(IwTrafficSim.VType.Bus, seg, Mathf.Max(4f, at - 30f), 3f, 12f);
                        if (bus == null) continue;
                        if (sim.V.Any(o => o != bus && o.active && Touch(bus, o))) { sim.Despawn(bus); continue; }      // its rear reaches into the turn, where a car may still stand
                        t.sys.Bind(bus); ride = t.sys.PinVehicle(bus, req);
                    }
                    if (ride == null) continue;
                    Array.Clear(wait, 0, wait.Length); Array.Clear(behind, 0, behind.Length);
                    float stood = 0f, away = 0f; int most = 0; bool was = false;
                    for (float x = 0f; x < 240f && away < 5f; x += Dt)
                    {
                        t.Step(s);
                        if (ride.AtStop) was = true;
                        if (was) stood += Dt;
                        if (stood > hold) { ride.Release(); if (bus.v > 1f) away += Dt; else slowest = Mathf.Max(slowest, stood - hold); }
                        int queue = 0;
                        for (int i = 0; i < wait.Length; i++)
                        {
                            var f = sim.V[i]; if (!f.active || f == bus || f.age < Dt * 1.5f) { wait[i] = 0f; behind[i] = false; continue; }
                            var d = f.pos - bus.pos; float along = Vector3.Dot(d, bus.fwd); bool near = Vector3.Dot(f.fwd, bus.fwd) > 0.7f && Mathf.Abs(Vector3.Dot(d, new Vector3(bus.fwd.z, 0f, -bus.fwd.x))) < 8f;
                            if (ride.AtStop && near && along < 0f && along > -70f && f.v < 0.3f) { queue++; wait[i] += Dt; longest = Mathf.Max(longest, wait[i]); } else wait[i] = 0f;
                            if (near && along < -5f && along > -30f) behind[i] = true; else if (behind[i] && along > 5f) { behind[i] = false; if (ride.AtStop) passed++; }
                            if (!near || Mathf.Abs(along) > bus.Half + f.Half + 6f) continue;                // beside it, or swinging out and in
                            for (int j = 0; j < wait.Length; j++)
                            {
                                var w = sim.V[j]; if (!w.active || w == f || !Touch(f, w)) continue;
                                touch++; if (who.Length == 0) who = ", first " + f.type + " / " + w.type + " " + along.ToString("0") + " m along, " + stood.ToString("0") + " s after it stopped";
                            }
                        }
                        most = Mathf.Max(most, queue);
                    }
                    stands++; sumQueue += most; maxQueue = Mathf.Max(maxQueue, most);
                    ride.End(); t.sys.Release(bus);
                }
                string where = "soak standing bus at " + way[0].Substring(8);
                // 240 such rows with other seeds: 3.4 on average, 6 and 30 s at most; when nobody drives round it 4.4 to 10.8 and 116 s and more
                check(where + ": at most 4 vehicles behind it on average, 8 at any time, nobody for longer than 45 s", stands == 5 && sumQueue <= 4 * stands && maxQueue <= 8 && longest <= 45f,
                      stands + " stands of " + hold + " s, longest queues " + (sumQueue / Mathf.Max(1f, stands)).ToString("0.0") + " on average, " + maxQueue + " at most, longest wait " + longest.ToString("0") + " s");
                check(where + ": the others drive round it and touch nobody", passed >= 5 * stands && touch == 0, passed + " passed, " + touch + " steps touching" + who);
                check(where + ": let go, it pulls away within 15 s", slowest < 15f, slowest.ToString("0.0") + " s at most");
            }
            t.Clear();
        }

        /// <summary>R4T-1: a taxi is on its way round the standing bus when a minivan comes round the corner towards it, behind a bicycle. The old code let the minivan swing
        /// out for the bicycle, and the two drove through each other beside the bus. 40 starts: how far away it comes, how far the bicycle is ahead of it.</summary>
        static void PasserAndSwing(Town t)
        {
            var pole = J.A(J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath))), "poles").Select(J.O).First(p => J.S(p, "id") == "busstop_museum_0"); var g = t.sys.graph; var sim = t.sys.Sim;
            var point = J.V3(J.Get(pole, "stopPoint")).Value; int seg; float at; new IwRoutePlanner(g).NearestLanePoint(point, IwTrafficSim.VType.Bus, true, out seg, out at);
            string id = g.segs[seg].id; int other = g.IndexOf(id.EndsWith("_fc", StringComparison.Ordinal) ? id.Replace("_fc", "_bc") : id.Replace("_bc", "_fc")); float there = g.segs[other].length - at;
            int met = 0, touch = 0, starts = 0, through = 0; string who = ""; bool hadPlayer = sim.hasPlayer;
            foreach (float away in new[] { 20f, 25f, 30f, 35f, 40f, 45f, 50f, 55f })
                foreach (float ahead in new[] { 5f, 8f, 11f, 14f, 17f })
                {
                    t.Clear(); sim.hasPlayer = false;
                    var bus = sim.Spawn(IwTrafficSim.VType.Bus, seg, at - 12f, 3f, 2f); if (bus == null) continue;
                    t.sys.Bind(bus); var ride = t.sys.PinVehicle(bus, new IwRideRequest { type = IwTrafficSim.VType.Bus, ownerRemoves = true, id = "soak_bus", stops = new[] { new IwRideStopDef { point = point, kerb = true, dwell = 5f, hold = true } } });
                    for (float x = 0f; x < 30f && !bus.atStop; x += Dt) sim.Step(Dt);
                    var taxi = sim.Spawn(IwTrafficSim.VType.Taxi, seg, at - bus.Half - 16f, 5f, 2f);
                    for (float x = 0f; x < 20f && taxi != null && taxi.passLane < 0; x += Dt) sim.Step(Dt);
                    var bike = sim.Spawn(IwTrafficSim.VType.Bicycle, other, there - away + ahead, 4f, 1f); var van = sim.Spawn(IwTrafficSim.VType.Minivan, other, there - away, 8f, 1f);
                    if (taxi != null && taxi.passLane >= 0 && bike != null && van != null)
                    {
                        starts++; bool beside = false, hit = false;
                        for (float x = 0f; x < 15f && van.active && van.seg == other; x += Dt)
                        {
                            sim.Step(Dt); if (Vector3.Distance(van.pos, taxi.pos) < 6f) beside = true;
                            if (Touch(van, taxi)) { hit = true; if (who.Length == 0) who = ", first: minivan from " + away + " m, bicycle " + ahead + " m ahead, lateral " + van.lateral.ToString("0.00") + " and " + taxi.lateral.ToString("0.00"); }
                            if (van.s > there + 25f) { through++; break; }
                        }
                        if (beside) met++; if (hit) touch++;
                    }
                    ride.End(); t.sys.Release(bus);
                }
            t.Clear(); sim.hasPlayer = hadPlayer;
            check("soak standing bus: a minivan behind a bicycle does not swing out into the taxi that comes round the bus", starts >= 30 && met >= 15 && through >= starts * 3 / 4 && touch == 0, starts + " starts, " + met + " met beside each other, " + through + " vans past the bus within 15 s, " + touch + " touched" + who);
        }

        /// <summary>The timetable bus itself on an empty road: its idling engine and its doors follow the level of the street while the listener is in a building
        /// (FR-58; the old code left the bus at full level in the café), and past its last pole it goes only after AwayHold out of sight (FR-130).</summary>
        static void TimetableBus(Town t)
        {
            t.Clear(); t.sys.StepForTests(0f);
            var go = new GameObject("SoakBus"); go.transform.SetParent(t.root.transform, false);
            var clip = AudioClip.Create("SoakIdle", 48000, 1, 48000, false); var table = new TextAsset(File.ReadAllText(IwWorldBuilder.BusTimetablePath));
            var outside = typeof(IwTownSoundscape).GetProperty("OutsideGain"); float was = IwTownSoundscape.OutsideGain; int day = IwCalendar.ForcedDayIndex;
            try
            {
                IwCalendar.ForcedDayIndex = 0;      // Friday 15 Aug 2025: service
                var s = go.AddComponent<IwBusSystem>(); s.timetable = table; s.traffic = t.sys; s.autoSchedule = false; s.idleLoop = s.doorOpen = clip;
                s.poles = J.A(J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath))), "poles").Select(J.O).Select(p =>
                {
                    var pole = new GameObject(J.S(p, "id")).AddComponent<IwBusStop>(); pole.transform.SetParent(go.transform, false); pole.transform.position = J.V3(J.Get(p, "pos")).Value;
                    pole.stopId = J.S(p, "stop"); pole.dir = (int)J.F(p, "dir"); pole.busHeading = J.F(p, "busHeading"); pole.stopPoint = J.V3(J.Get(p, "stopPoint")).Value;
                    return pole;
                }).ToArray();
                s.Setup();
                t.Look(new Vector3(200f, 0f, 200f), 0f); t.sys.StepForTests(0f);
                // a taxi waits for somebody at the first legal place past the pole (GameAssembler.Transit BusStopAhead): its rear 5.2 m past the bus front
                int seg; float at, taxiHalf = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f; Vector3 along; int h = 0; Vector3 spot;
                t.sys.Planner.NearestLanePoint(s.CorePole(0, 0).stopPoint, IwTrafficSim.VType.Bus, true, out seg, out at);
                var taxi = t.sys.Sim.Spawn(IwTrafficSim.VType.Taxi, seg, at + 5.2f + taxiHalf, 0f, 1f); t.sys.Bind(taxi); t.sys.graph.Eval(seg, taxi.s, ref h, out spot, out along);
                t.sys.PinVehicle(taxi, new IwRideRequest { type = IwTrafficSim.VType.Taxi, ownerRemoves = true, id = "soak_taxi", stops = new[] { new IwRideStopDef { point = spot, kerb = true, hold = true } } });
                bool started = s.ForceRunForTests(0, s.Timetable.Stop(s.CorePole(0, 0).stopId).departures[0].minutes[3] - s.leadSeconds / 60f);
                var bus = started ? s.ActiveBus(0) : null;
                if (bus == null) { check("soak bus: a run starts", false, started); return; }
                Func<string, AudioSource> source = n => go.GetComponentsInChildren<AudioSource>(true).First(a => a.name == n);
                Action<float, float> step = (seconds, away) =>
                {
                    // seen from the air, 80 m beside it: nothing in the way; away = degrees the camera is turned off it
                    for (float x = 0f; x < seconds && bus.Active; x += Dt)
                    {
                        Vector3 p = bus.Ride.Veh.pos, eye = p + new Vector3(0f, 60f, -80f);
                        t.cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(p - eye) * Quaternion.Euler(0f, away, 0f));
                        t.sig.clockOffset += Dt;                                                         // the lights go on as in the game: which colour stood there by chance decided about the rows below (R4T-2)
                        s.StepForTests(Dt);
                    }
                };
                for (int i = 0; i < 400 && bus.Active && !bus.DoorsOpen; i++) step(0.5f, 0f);
                // at the pole, the engine idles: outdoors, then with the street at a quarter
                Vector3 near = bus.Ride.Veh.pos; t.cam.transform.position = near + new Vector3(0f, 2f, -10f);
                for (int i = 0; i < 40; i++) s.StepForTests(Dt);
                float idle = source("BusIdle0").volume, shot = source("BusFx0").volume;
                outside.SetValue(null, 0.25f); for (int i = 0; i < 4; i++) s.StepForTests(Dt);
                float idleIn = source("BusIdle0").volume, shotIn = source("BusFx0").volume; outside.SetValue(null, 1f);
                check("soak bus: its idling engine and its door sounds follow the level of the street", idle > 0f && shot > 0f && Mathf.Abs(idleIn - idle * 0.25f) < 1e-3f && Mathf.Abs(shotIn - shot * 0.25f) < 1e-3f,
                      "outdoors " + idle.ToString("0.00") + " / " + shot.ToString("0.00") + ", at a quarter " + idleIn.ToString("0.00") + " / " + shotIn.ToString("0.00"));
                // on to the end: well past the last pole, in view
                float pole1 = -1f; var last = s.CorePole(0, s.CorePoleCount(0) - 1);
                for (int i = 0; i < 1200 && bus.Active; i++)
                {
                    step(0.5f, 0f);
                    if (!bus.Active) break;
                    if (bus.AtPole == last) pole1 = bus.Ride.RouteMetres;
                    if (pole1 >= 0f && bus.Ride.RouteMetres > pole1 + s.leaveMetres + 5f) break;
                }
                check("soak bus: a taxi waiting right ahead of its pole does not hold it up", taxi.active && taxi.atStop && pole1 >= 0f, "taxi there " + (taxi.active && taxi.atStop) + ", the bus reached its last pole " + (pole1 >= 0f));
                bool there = bus.Active; step(0.25f, 150f); bool glance = bus.Active; step(1f, 0f); bool seen = bus.Active; step(4f, 150f);
                check("soak bus: past its last pole it stays through a look of 0.25 s to the side, and goes once it has been out of sight for a while", there && glance && seen && !bus.Active,
                      "in view " + there + ", after a glance " + glance + ", later " + seen + ", after 4 s out of sight " + bus.Active);
                s.ClearForTests();
            }
            finally
            {
                outside.SetValue(null, was); IwCalendar.ForcedDayIndex = day;
                UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(clip); UnityEngine.Object.DestroyImmediate(table); t.Clear();
            }
        }

        /// <summary>The two bodies overlap on the ground (separating axes of two oriented boxes).</summary>
        static bool Touch(IwTrafficSim.Veh a, IwTrafficSim.Veh b)
        {
            Vector3 d = b.pos - a.pos, ar = new Vector3(a.fwd.z, 0f, -a.fwd.x), br = new Vector3(b.fwd.z, 0f, -b.fwd.x);
            foreach (var n in new[] { a.fwd, ar, b.fwd, br })
            {
                float ra = a.Half * Mathf.Abs(Vector3.Dot(a.fwd, n)) + a.spec.halfWidth * Mathf.Abs(Vector3.Dot(ar, n)), rb = b.Half * Mathf.Abs(Vector3.Dot(b.fwd, n)) + b.spec.halfWidth * Mathf.Abs(Vector3.Dot(br, n));
                if (Mathf.Abs(Vector3.Dot(d, n)) >= ra + rb) return false;
            }
            return true;
        }

        /// <summary>07-12: the rear axle follows the road it came from, so no vehicle turns its nose by a jump when it enters a curve.</summary>
        static void Headings(IwLaneGraph g)
        {
            const float dt = 1f / 60f, limit = 1.5f;
            var sim = new IwTrafficSim(g); sim.Seed(99); sim.hasPlayer = false;
            var lanes = Enumerable.Range(0, g.SegCount).Where(i => !g.segs[i].connector).ToArray();
            var last = new Vector3[IwTrafficSim.MaxVehicles]; var lastAge = new float[IwTrafficSim.MaxVehicles];
            var rnd = new System.Random(11); int jumps = 0; float worst = 0f; string at = "";
            for (int step = 0; step < 20 * 60 * 60; step++)
            {
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { var f = sim.V[i]; if (f.active && f.wantsDespawn) sim.Despawn(f); }
                if (sim.ActiveCount < 20 && step % 30 == 0) { int k = lanes[rnd.Next(lanes.Length)]; sim.Spawn((IwTrafficSim.VType)rnd.Next(8), k, (float)rnd.NextDouble() * g.segs[k].length, 3f, 14f); }
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { last[i] = sim.V[i].fwd; lastAge[i] = sim.V[i].active ? sim.V[i].age : -1f; }
                sim.Step(dt);
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
                {
                    var f = sim.V[i]; if (!f.active || lastAge[i] <= 0f) continue;
                    float a = Vector3.Angle(last[i], f.fwd);
                    if (a > limit) jumps++;
                    if (a > worst) { worst = a; at = f.type + " on " + g.segs[f.seg].id + " s " + f.s.ToString("0.0"); }
                }
            }
            check("soak headings: no vehicle turns more than " + limit + " deg in a 60th of a second (20 min)", jumps == 0, jumps + " jumps, most " + worst.ToString("0.00") + " deg, " + at);
        }
    }
}
