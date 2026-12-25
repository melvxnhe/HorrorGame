// IwWorldBuilder.Traffic.cs  -  the traffic layer of a world scene (Living Iwatsuki M3, Design/TownLife/BUILD_PROMPT.md 7):
//   Assets/Iwatsuki/Generated/Traffic/IwLaneGraph.asset      iwatsuki_lanes.json as an asset, road heights sampled from the World chunks
//   Assets/Iwatsuki/Generated/Traffic/Veh_<type>.prefab      the moving vehicles (Assets/Iwatsuki/Art/Traffic/*.fbx + Vehicles.json from
//                                                            Tools/world/traffic/vehicles_build.py): wheel pivots, LODGroup, lamp states,
//                                                            indicators, night beam + road glow, kinematic box collider, IwVehicleRig
//   Assets/Iwatsuki/Generated/Traffic/Materials/TL_*.mat     vehicle copies of the IW_ materials with GPU instancing on (the world's
//                                                            own materials keep it off), lamp On / Brake variants, paints, rider tops
//   IwatsukiRuntime/Traffic                                  IwTrafficSystem + IwSignalController (the lenses of the P1 / P7 heads)
// Generator code only, idempotent. PatchTrafficBatch replaces only the Traffic object in the three baked scenes (no re-bake, like T-11);
// the full world build calls BuildTraffic too. Vehicles are dynamic: no lightmap UVs, light probes on, shadows from LOD0 only.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string TrafficArtDir = "Assets/Iwatsuki/Art/Traffic";
        public const string TrafficGenDir = "Assets/Iwatsuki/Generated/Traffic";
        public const string TrafficMatDir = TrafficGenDir + "/Materials";
        public const string LaneGraphPath = TrafficGenDir + "/IwLaneGraph.asset";
        public const string LanesJsonPath = "Assets/Iwatsuki/Layout/iwatsuki_lanes.json";
        public const string TrafficObjectName = "Traffic";
        public const string TrafficAudioDir = "Assets/Iwatsuki/Audio/Traffic";
        public const string TransitAudioDir = "Assets/Iwatsuki/Audio/Transit";
        public const string BusJsonPath = TrafficArtDir + "/Bus.json";

        public static readonly string[] VehicleFbx = { "Veh_KeiTall", "Veh_KeiHeight", "Veh_KeiVan", "Veh_KeiTruck", "Veh_Minivan", "Veh_Hatch", "Veh_Bicycle", "Veh_Scooter", "Veh_Taxi", "Veh_Bus" };   // 8, 9: transit (RUNTIME_CONTRACT.md)
        internal static readonly int[] PoolSize = { 7, 6, 4, 3, 7, 7, 7, 3, 4, 2 };   // 44 bodies (the sim runs at most 40) for the High cap of 36 (TL-31)

        // car paint: the Japanese mix (white / pearl most, then black, silver, grey, a few blue, red, beige and pastel kei colours, R1.4)
        static readonly string[] CarPaints = { "White", "Black", "Silver", "Grey", "Cream", "PaleGreen", "PaleBlue", "PinkBeige", "DarkBlue", "Red" };
        static readonly float[] CarPaintW = { 32, 18, 14, 8, 6, 4, 4, 4, 6, 4 };
        static readonly float[] KeiPaintW = { 30, 16, 10, 6, 9, 7, 7, 7, 4, 4 };
        static readonly float[] WorkPaintW = { 85, 0, 15, 0, 0, 0, 0, 0, 0, 0 };
        static readonly Dictionary<string, Color> ExtraColours = new Dictionary<string, Color>
        {
            { "IW_Veh_BikeFrame", new Color(0.62f, 0.63f, 0.64f) },
            { "IW_Veh_BikeMetal", new Color(0.55f, 0.56f, 0.57f) }, { "IW_Veh_BikeDark", new Color(0.04f, 0.04f, 0.045f) },
            { "IW_Veh_Seat", new Color(0.06f, 0.055f, 0.05f) }, { "IW_Veh_ScooterBody", new Color(0.86f, 0.86f, 0.83f) },
            { "IW_Car_DashLight", new Color(0.03f, 0.03f, 0.035f) }, { "IW_Car_RoofLamp", new Color(0.75f, 0.74f, 0.7f) },   // ride body (Design/CarRides)
        };
        static readonly Color[] ScooterPaints = { new Color(0.86f, 0.86f, 0.83f), new Color(0.55f, 0.08f, 0.08f), new Color(0.05f, 0.05f, 0.055f), new Color(0.84f, 0.78f, 0.63f), new Color(0.62f, 0.73f, 0.83f) };
        static readonly Color[] BikeFrames = { new Color(0.62f, 0.63f, 0.64f), new Color(0.05f, 0.05f, 0.055f), new Color(0.86f, 0.86f, 0.83f), new Color(0.66f, 0.78f, 0.68f), new Color(0.55f, 0.1f, 0.12f), new Color(0.12f, 0.2f, 0.4f) };
        static readonly Color[] RiderTops = { new Color(0.35f, 0.38f, 0.42f), new Color(0.82f, 0.82f, 0.8f), new Color(0.1f, 0.1f, 0.12f), new Color(0.45f, 0.18f, 0.16f), new Color(0.2f, 0.32f, 0.5f), new Color(0.55f, 0.5f, 0.35f), new Color(0.3f, 0.45f, 0.35f) };

        public static void PatchTrafficBatch() { RunBatch(() => IwWorldConfig.All.Select(PatchTraffic).ToList().All(ok => ok)); }

        static bool trafficAssetsDone;

        /// <summary>Moving vehicles and trains sit on this layer (ProjectSettings/TagManager, layer 8; BUILD_PROMPT 7.2): ground probes that
        /// must not land on a car roof (PerfWalk) leave it out; the player, interaction and footsteps still collide with it.</summary>
        public const string VehicleLayerName = "Vehicle";
        static int VehicleLayer() { int l = LayerMask.NameToLayer(VehicleLayerName); return l >= 0 ? l : 0; }

        /// <summary>Only the vehicle prefabs and their materials, no scene opened (the scenes link the prefabs).</summary>
        public static bool BuildVehicles()
        {
            var res = new Result();
            EnsureFolder(TrafficGenDir); EnsureFolder(TrafficMatDir);
            registry = IwMaterialBuilder.LoadRegistry(); matCache = new Dictionary<string, Material>();
            BuildVehiclePrefabs(res);
            Debug.Log("FTF-BUILD vehicle prefabs: done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        static bool PatchTraffic(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN traffic patch: scene missing, skipped: " + path); return true; }
            var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
            var res = new Result();
            var rt = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RuntimeRootName);
            Check(res, "traffic patch " + ts.name + ": IwatsukiRuntime present", rt != null, scene.name);
            if (rt == null) return false;
            var audio = rt.transform.Find("Audio"); var al = rt.transform.Find("AudioListener");
            var audioRoot = audio != null ? audio.GetComponent<FtfAudioRoot>() : null;
            BuildTraffic(res, rt.transform, ts, audioRoot, al);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD traffic patch " + ts.name + ": done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        static void BuildTraffic(Result res, Transform runtimeRoot, IwTimeSet ts, FtfAudioRoot audioRoot, Transform listener)
        {
            for (int i = runtimeRoot.childCount - 1; i >= 0; i--) if (runtimeRoot.GetChild(i).name == TrafficObjectName) UnityEngine.Object.DestroyImmediate(runtimeRoot.GetChild(i).gameObject);
            EnsureFolder(TrafficGenDir); EnsureFolder(TrafficMatDir);
            if (matCache == null) matCache = new Dictionary<string, Material>();
            if (!trafficAssetsDone)
            {
                Physics.SyncTransforms();
                BuildLaneGraph(res);
                BuildVehiclePrefabs(res);
                trafficAssetsDone = true;
            }
            var graph = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(LaneGraphPath);
            Check(res, "traffic: lane graph asset", graph != null, LaneGraphPath);
            if (graph == null) return;
            var go = new GameObject(TrafficObjectName); go.transform.SetParent(runtimeRoot, false);
            var sig = go.AddComponent<IwSignalController>();
            sig.graph = graph;
            BuildSignalLenses(res, sig, graph);
            var sys = go.AddComponent<IwTrafficSystem>();
            sys.graph = graph; sys.signals = sig; sys.listener = listener;
            sys.group = audioRoot != null ? audioRoot.Group("Positional") : null;
            Check(res, "traffic: mixer group Positional", sys.group != null, sys.group != null ? "found" : "missing");
            sys.vehiclePreset = SrcPreset(res, "Vehicle3D");
            sys.headLamps = registry != null && registry.Values.Any(s => s.keywords.Contains("IW_RETRO"));     // signs with film want to know the lit vehicles (IwHeadLamps)
            sys.types = new IwTrafficSystem.TypeEntry[IwTrafficSim.TypeCount];
            int prefabs = 0;
            for (int t = 0; t < IwTrafficSim.TypeCount; t++)
            {
                var e = new IwTrafficSystem.TypeEntry { name = VehicleFbx[t], pool = PoolSize[t] };
                e.prefab = AssetDatabase.LoadAssetAtPath<GameObject>(TrafficGenDir + "/" + VehicleFbx[t] + ".prefab");
                if (e.prefab != null) prefabs++;
                if (t <= 5)
                {
                    e.paints = CarPaints.Select(c => TlMat("IW_Car_Body_" + c)).ToArray();
                    e.paintWeights = (t == 2 || t == 3 ? WorkPaintW : t <= 1 ? KeiPaintW : CarPaintW).ToArray();
                }
                else if (t >= 8) e.paints = new Material[0];   // taxi / bus: livery painted in the model (transit_taxi.json, transit_bus.json)
                else if (t == 7) e.paints = ScooterPaints.Select((c, i) => ColourMat("TL_ScooterBody_" + i, c, 0.75f, 0.1f)).ToArray();
                else e.paints = BikeFrames.Select((c, i) => ColourMat("TL_BikeFrame_" + i, c, 0.6f, 0.3f)).ToArray();
                TrafficSound(e, t);
                sys.types[t] = e;
            }
            sys.riderTops = RiderTops.Select((c, i) => ColourMat("TL_RiderTop_" + i, c, 0.15f, 0f)).ToArray();
            // ride bodies (Design/CarRides 6.6): the kei tall with a cabin, painted from the kei paints
            var rideBody = AssetDatabase.LoadAssetAtPath<GameObject>(RideBodyPrefabPath);
            sys.rideBodyPrefabs = rideBody != null ? new[] { rideBody } : new GameObject[0];
            sys.ridePaints = CarPaints.Select(c => TlMat("IW_Car_Body_" + c)).ToArray();
            Check(res, "traffic: ride body prefab wired (IwCabin with a front_left seat)", rideBody != null && rideBody.GetComponent<IwCabin>() != null && rideBody.GetComponent<IwCabin>().Seat("front_left") != null,
                rideBody != null ? rideBody.name : "missing " + RideBodyPrefabPath);
            Check(res, "traffic: ride paints", sys.ridePaints.Length == CarPaints.Length && sys.ridePaints.All(m => m != null), sys.ridePaints.Length);
            sys.horn = AssetDatabase.LoadAssetAtPath<AudioClip>(TrafficAudioDir + "/Traffic_Horn.wav");
            sys.bell = AssetDatabase.LoadAssetAtPath<AudioClip>(TrafficAudioDir + "/Traffic_Bell.wav");
            sys.road = AssetDatabase.LoadAssetAtPath<AudioClip>(TrafficAudioDir + "/Traffic_Road.wav");
            Check(res, "traffic: clips horn, bell, road", sys.horn != null && sys.bell != null && sys.road != null, (sys.horn != null) + "/" + (sys.bell != null) + "/" + (sys.road != null));
            Check(res, "traffic: layer " + VehicleLayerName + " exists (TagManager)", LayerMask.NameToLayer(VehicleLayerName) >= 0, LayerMask.NameToLayer(VehicleLayerName));
            Check(res, "traffic: vehicle prefabs", prefabs == IwTrafficSim.TypeCount, prefabs + " of " + IwTrafficSim.TypeCount);
            Debug.Log("FTF-BUILD traffic: " + ts.name + ", " + graph.SegCount + " segments, " + graph.portals.Length + " portals, " + graph.signals.Length +
                      " signals, " + sig.lenses.Count + " lenses, pools " + string.Join("/", PoolSize.Select(p => p.ToString(CultureInfo.InvariantCulture)).ToArray()));
        }

        static void TrafficSound(IwTrafficSystem.TypeEntry e, int t)
        {
            // the taxi drives on the car loop; the bus on its own diesel loop (Assets/Iwatsuki/Audio/Transit/Bus_Drive_Loop.wav) when it exists
            string clip = t == 6 ? "Traffic_Freewheel" : t == 7 ? "Traffic_Scooter" : t == 2 || t == 3 ? "Traffic_KeiVan" : t <= 1 ? "Traffic_Kei" : "Traffic_Car";
            e.loop = AssetDatabase.LoadAssetAtPath<AudioClip>(TrafficAudioDir + "/" + clip + ".wav");
            if (t == (int)IwTrafficSim.VType.Bus) { var bus = AssetDatabase.LoadAssetAtPath<AudioClip>(TransitAudioDir + "/Bus_Drive_Loop.wav"); if (bus != null) e.loop = bus; }
            e.loopGain = t == 6 ? 0.5f : 1f;
            e.pitchIdle = t == 6 ? 0.9f : t == 7 ? 0.85f : 0.8f;
            e.pitchFast = t == 6 ? 1.2f : t == 7 ? 1.45f : 1.3f;
        }

        static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/'), leaf = Path.GetFileName(path);
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, leaf);
        }

        // ------------------------------------------------------------------------------------------------ lane graph
        static float GroundY(float x, float z, float fallback)
        {
            float best = float.NegativeInfinity;
            foreach (var h in Physics.RaycastAll(new Vector3(x, fallback + 20f, z), Vector3.down, 60f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (h.normal.y < 0.5f || h.collider is CharacterController) continue;
                var t = h.collider.transform;
                bool chunk = false;
                while (t != null) { if (t.name == "Chunks") { chunk = true; break; } t = t.parent; }
                if (!chunk) continue;
                if (h.point.y > best) best = h.point.y;
            }
            return float.IsNegativeInfinity(best) ? fallback : best;
        }

        static void BuildLaneGraph(Result res)
        {
            var root = J.O(J.Parse(File.ReadAllText(LanesJsonPath)));
            var g = ScriptableObject.CreateInstance<IwLaneGraph>();
            g.closureMode = J.S(root, "closureMode", "full");
            var nodes = J.A(root, "nodes"); var nodeIdx = new Dictionary<string, int>();
            var nodePos = new List<Vector2>();
            foreach (var n in nodes) { var d = J.O(n); nodeIdx[J.S(d, "id")] = nodeIdx.Count; nodePos.Add(J.V2(J.Get(d, "pos")) ?? Vector2.zero); }
            g.nodes = nodePos.ToArray();
            var lanes = J.A(root, "lanes").Select(J.O).ToList();
            var conns = J.A(root, "connectors").Select(J.O).ToList();
            var segs = new List<TlSeg>(); var pts = new List<Vector3>(); var ptS = new List<float>();
            var idx = new Dictionary<string, int>();
            var shared = new List<string>();
            var sigIdx = new Dictionary<string, int>();
            var signals = J.A(root, "signals");
            for (int i = 0; i < signals.Count; i++) sigIdx[J.S(J.O(signals[i]), "junction")] = i;
            int badY = 0;
            Action<Dictionary<string, object>, bool> add = (d, isConn) =>
            {
                var s = new TlSeg { id = J.S(d, "id"), connector = isConn, speed = J.F(d, "speed", 8f), priority = J.I(d, "priority"), length = J.F(d, "length") };
                string box = J.S(d, "box", "car");
                s.box = box == "kei" ? TlBox.Kei : box == "bike" ? TlBox.Bike : TlBox.Car;
                string sh = J.S(d, "shared");
                if (!string.IsNullOrEmpty(sh)) { int k = shared.IndexOf(sh); if (k < 0) { k = shared.Count; shared.Add(sh); } s.shared = k; }
                string id = s.id;
                s.dir = id.EndsWith("_bc", StringComparison.Ordinal) || id.EndsWith("_bk", StringComparison.Ordinal) ? 1 : 0;
                if (isConn)
                {
                    int ni; s.node = nodeIdx.TryGetValue(J.S(d, "node") ?? "", out ni) ? ni : -1;
                    string turn = J.S(d, "turn", "straight");
                    s.turn = turn == "left" ? TlTurn.Left : turn == "right" ? TlTurn.Right : turn == "round" ? TlTurn.Round : TlTurn.Straight;
                }
                var p = J.A(d, "pts");
                s.ptStart = pts.Count; s.ptCount = p.Count;
                float acc = 0f; Vector3 prev = Vector3.zero;
                for (int i = 0; i < p.Count; i++)
                {
                    var v = J.V2(p[i]).Value;
                    float y = GroundY(v.x, v.y, 0f);
                    if (Mathf.Abs(y) > 8f) badY++;
                    var q = new Vector3(v.x, y, v.y);
                    if (i > 0) { var dd = q - prev; dd.y = 0f; acc += dd.magnitude; }
                    pts.Add(q); ptS.Add(acc); prev = q;
                }
                if (acc > 0.01f) { float k = s.length / acc; for (int i = s.ptStart; i < pts.Count; i++) ptS[i] *= k; }
                var stops = new List<TlStop>();
                var sl = J.A(d, "stops");
                if (sl != null)
                    foreach (var o in sl)
                    {
                        var sd = J.O(o); string kind = J.S(sd, "kind");
                        var st = new TlStop { s = J.F(sd, "s") };
                        if (kind == "signal") { st.kind = TlStopKind.Signal; st.group = J.S(sd, "group") == "B" ? 1 : 0; }
                        else if (kind == "stop") st.kind = TlStopKind.Stop;
                        else if (kind == "rail") st.kind = TlStopKind.Rail;
                        else st.kind = TlStopKind.Yield;
                        stops.Add(st);
                    }
                s.stops = stops.OrderBy(x => x.s).ToArray();
                idx[s.id] = segs.Count; segs.Add(s);
            };
            foreach (var d in lanes) add(d, false);
            foreach (var d in conns) add(d, true);
            // signals: the node of a lane's signal stop is the lane's "to" node
            foreach (var d in lanes)
            {
                var s = segs[idx[J.S(d, "id")]];
                string to = J.S(d, "to");
                for (int i = 0; i < s.stops.Length; i++)
                {
                    if (s.stops[i].kind != TlStopKind.Signal) continue;
                    int sgi = -1;
                    for (int k = 0; k < signals.Count; k++) if (J.S(J.O(signals[k]), "node") == to) sgi = k;
                    var st = s.stops[i]; st.signal = sgi; s.stops[i] = st;
                    if (sgi < 0) Warn(res, "traffic: signal stop on " + s.id + " has no signal at node " + to);
                }
            }
            // next / conflicts
            var nexts = new Dictionary<int, List<int>>();
            foreach (var d in conns)
            {
                int c = idx[J.S(d, "id")];
                int from, to;
                if (idx.TryGetValue(J.S(d, "from"), out from)) { if (!nexts.ContainsKey(from)) nexts[from] = new List<int>(); nexts[from].Add(c); }
                if (idx.TryGetValue(J.S(d, "to"), out to)) segs[c].next = new[] { to };
            }
            foreach (var kv in nexts) segs[kv.Key].next = kv.Value.ToArray();
            // single-lane corridors: shared carriageways joined lane to lane form ONE corridor (lane_a's two edges), so oncoming vehicles
            // never meet nose to nose at the joint; the travel direction is carried through the joint
            {
                var groupOf = Enumerable.Range(0, shared.Count).ToArray(); var flip = new int[shared.Count];
                bool changed = true;
                while (changed)
                {
                    changed = false;
                    for (int x = 0; x < segs.Count; x++)
                    {
                        var X = segs[x]; if (X.connector || X.shared < 0) continue;
                        foreach (int c in X.next)
                        {
                            if (segs[c].next.Length == 0) continue;
                            var Y = segs[segs[c].next[0]]; if (Y.shared < 0) continue;
                            int gx = groupOf[X.shared], gy = groupOf[Y.shared];
                            if (gx == gy) continue;
                            // Y's group joins X's; Y must travel the same corridor direction as X
                            int delta = X.dir ^ flip[X.shared] ^ Y.dir ^ flip[Y.shared];
                            for (int q = 0; q < shared.Count; q++) if (groupOf[q] == gy) { groupOf[q] = gx; flip[q] ^= delta; }
                            changed = true;
                        }
                    }
                }
                var names = new List<string>(); var newIdx = new Dictionary<int, int>();
                for (int q = 0; q < shared.Count; q++)
                {
                    int gq = groupOf[q];
                    if (!newIdx.ContainsKey(gq)) { newIdx[gq] = names.Count; names.Add(string.Join("+", Enumerable.Range(0, shared.Count).Where(z => groupOf[z] == gq).Select(z => shared[z]).ToArray())); }
                }
                foreach (var sg in segs) if (sg.shared >= 0) { int q = sg.shared; sg.dir ^= flip[q]; sg.shared = newIdx[groupOf[q]]; }
                shared = names;
            }
            var conf = new Dictionary<int, HashSet<int>>();
            foreach (var o in J.A(root, "conflicts"))
            {
                var d = J.O(o); int a, b;
                if (!idx.TryGetValue(J.S(d, "a"), out a) || !idx.TryGetValue(J.S(d, "b"), out b)) continue;
                if (!conf.ContainsKey(a)) conf[a] = new HashSet<int>(); if (!conf.ContainsKey(b)) conf[b] = new HashSet<int>();
                conf[a].Add(b); conf[b].Add(a);
            }
            // connectors that start from the same lane or end in the same lane also conflict (they share the lane end / start)
            for (int a = 0; a < segs.Count; a++)
                for (int b = a + 1; b < segs.Count; b++)
                {
                    if (!segs[a].connector || !segs[b].connector || segs[a].next.Length == 0 || segs[b].next.Length == 0) continue;
                    if (segs[a].next[0] != segs[b].next[0]) continue;
                    if (!conf.ContainsKey(a)) conf[a] = new HashSet<int>(); if (!conf.ContainsKey(b)) conf[b] = new HashSet<int>();
                    conf[a].Add(b); conf[b].Add(a);
                }
            foreach (var kv in conf) segs[kv.Key].conflicts = kv.Value.OrderBy(x => x).ToArray();
            // portals
            var portals = new List<TlPortal>();
            foreach (var o in J.A(root, "portals"))
            {
                var d = J.O(o); int k;
                if (!idx.TryGetValue(J.S(d, "lane"), out k)) continue;
                string kind = J.S(d, "kind");
                var p = new TlPortal { seg = k, lot = J.S(d, "lot") ?? "" };
                if (kind == "lot") { p.kind = TlPortalKind.Lot; p.s = J.F(d, "s"); }
                else if (kind == "source") { p.kind = TlPortalKind.Source; p.s = 0f; }
                else { p.kind = TlPortalKind.Sink; p.s = segs[k].length; }
                portals.Add(p);
            }
            // signals
            var sigs = new List<TlSignal>();
            foreach (var o in signals)
            {
                var d = J.O(o);
                var s = new TlSignal { junction = J.S(d, "junction"), offset = J.F(d, "offset") };
                int ni; s.node = nodeIdx.TryGetValue(J.S(d, "node") ?? "", out ni) ? ni : -1;
                var ph = new List<TlPhase>();
                foreach (var po in J.A(d, "phases"))
                {
                    var pd = J.O(po);
                    var p = new TlPhase { seconds = J.F(pd, "seconds"), group = -1, light = 2 };
                    if (J.Has(pd, "green")) { p.light = 0; p.group = J.S(pd, "green") == "B" ? 1 : 0; }
                    else if (J.Has(pd, "amber")) { p.light = 1; p.group = J.S(pd, "amber") == "B" ? 1 : 0; }
                    ph.Add(p);
                }
                s.phases = ph.ToArray();
                s.heads = J.A(d, "heads").Select(J.O).Select(h => new TlHead { prop = J.S(h, "prop"), ped = J.S(h, "kind") == "ped", group = J.S(h, "group") == "B" ? 1 : 0 }).ToArray();
                sigs.Add(s);
            }
            g.segs = segs.ToArray(); g.pts = pts.ToArray(); g.ptS = ptS.ToArray(); g.portals = portals.ToArray(); g.signals = sigs.ToArray();
            g.sharedIds = shared.ToArray();
            var old = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(LaneGraphPath);
            if (old != null) { EditorUtility.CopySerialized(g, old); EditorUtility.SetDirty(old); UnityEngine.Object.DestroyImmediate(g); }
            else AssetDatabase.CreateAsset(g, LaneGraphPath);
            AssetDatabase.SaveAssets();
            Check(res, "traffic: lane heights from the chunks (|y| <= 8 m)", badY == 0, badY + " odd of " + pts.Count + " points");
            Debug.Log("FTF-BUILD traffic lane graph: " + segs.Count(s => !s.connector) + " lanes, " + segs.Count(s => s.connector) + " connectors, " + pts.Count + " points, " +
                      portals.Count + " portals, " + sigs.Count + " signals, closure mode " + g.closureMode);
        }

        // ------------------------------------------------------------------------------------------------ signal lenses
        static void BuildSignalLenses(Result res, IwSignalController sig, IwLaneGraph graph)
        {
            var world = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(r => r.name == WorldRootName);
            var kit = world != null ? world.transform.Find("Kit") : null;
            int heads = 0, missing = 0;
            for (int si = 0; si < graph.signals.Length; si++)
                foreach (var h in graph.signals[si].heads)
                {
                    var t = kit != null ? kit.Find(h.prop) : null;
                    if (t == null) { missing++; continue; }
                    heads++;
                    foreach (var r in t.GetComponentsInChildren<Renderer>(true))
                    {
                        var mats = r.sharedMaterials; bool changed = false;
                        for (int i = 0; i < mats.Length; i++)
                        {
                            if (mats[i] == null) continue;
                            string n = IwMaterialBuilder.CleanName(mats[i].name);
                            string pre = h.ped ? "IW_PedSignal_" : "IW_Signal_";
                            if (!n.StartsWith(pre, StringComparison.Ordinal) || !(n.EndsWith("_On", StringComparison.Ordinal) || n.EndsWith("_Off", StringComparison.Ordinal))) continue;
                            string col = n.Substring(pre.Length, n.LastIndexOf('_') - pre.Length);
                            int colour = col == "Green" ? 0 : col == "Amber" ? 1 : col == "Red" ? 2 : -1;
                            if (colour < 0) continue;
                            var on = RegistryMaterial(pre + col + "_On"); var off = RegistryMaterial(pre + col + "_Off");
                            if (on == null || off == null) continue;
                            sig.lenses.Add(new IwSignalController.Lens { renderer = r, index = i, signal = si, group = h.group, ped = h.ped, colour = colour, on = on, off = off });
                        }
                        if (changed) r.sharedMaterials = mats;
                    }
                }
            Check(res, "traffic: signal heads found", missing == 0 && heads > 0, heads + " found, " + missing + " missing, " + sig.lenses.Count + " lenses");
        }

        // ------------------------------------------------------------------------------------------------ materials
        /// <summary>The instanced copy of a figure's material (IW_People_*, Tools/world/people): the player's bike and the rental scooter wear the same arms and legs.</summary>
        public static Material FigureMaterial(string clean)
        {
            if (matCache == null) matCache = new Dictionary<string, Material>();             // the assembler in a fresh Editor: no world build ran before it
            return TlMat(clean);
        }
        public const string FigurePrefix = "IW_People_";

        static Material TlMat(string clean)
        {
            string path = TrafficMatDir + "/TL_" + clean + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            var src = RegistryMaterial(clean);
            if (m == null)
            {
                if (src != null) m = new Material(src);
                else
                {
                    m = new Material(Shader.Find("Standard"));
                    Color c; m.color = ExtraColours.TryGetValue(clean, out c) ? c : Color.grey;
                    m.SetFloat("_Glossiness", clean.Contains("Helmet") || clean.Contains("Scooter") ? 0.75f : clean.Contains("Metal") ? 0.7f : 0.2f);
                    m.SetFloat("_Metallic", clean.Contains("Metal") ? 0.8f : 0f);
                }
                m.enableInstancing = true;
                AssetDatabase.CreateAsset(m, path);
            }
            else if (src != null)
            {
                // shader first: a change of shader resets the render queue and drops the RenderType tag, so the copy has to come after it (FR-250)
                m.shader = src.shader; m.CopyPropertiesFromMaterial(src); m.shaderKeywords = src.shaderKeywords; m.enableInstancing = true;
                EditorUtility.SetDirty(m);
            }
            return m;
        }

        static Material ColourMat(string name, Color c, float smooth, float metal)
        {
            string path = TrafficMatDir + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
            m.color = c; m.SetFloat("_Glossiness", smooth); m.SetFloat("_Metallic", metal); m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>Lamp material lit: the lamp texture as emission map times `emission` (HDR, blooms above 1, report §4.1).</summary>
        const string LampMap = "Assets/Iwatsuki/Art/Textures/Streets_CarLamps/Streets_CarLamps_Emission.png";

        /// <summary>A lit lamp. mix = share of the running light, of the brake light of the lamp map and of the light on the rear number plate (FR-333); zero = the picture of the lamp itself glows.</summary>
        static Material LampMat(string clean, string suffix, Color emission, Vector3 mix = default)
        {
            string path = TrafficMatDir + "/TL_" + clean + "_" + suffix + ".mat";
            var src = TlMat(clean);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(src); AssetDatabase.CreateAsset(m, path); }
            else { m.shader = src.shader; m.CopyPropertiesFromMaterial(src); }        // shader first (TlMat)
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", emission);
            var tex = src.GetTexture("_MainTex");
            if (tex != null) m.SetTexture("_EmissionMap", tex);
            var lit = mix == Vector3.zero || !m.HasProperty("_LampMix") ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(LampMap);
            if (lit != null) { m.SetTexture("_EmissionMap", lit); m.EnableKeyword("IW_LAMP"); m.SetFloat("_Lamp", 1f); m.SetVector("_LampMix", mix); }
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;          // not EmissiveIsBlack: the Standard shader GUI reads that as "emission off" (TL M4 fix)
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        // ------------------------------------------------------------------------------------------------ vehicle prefabs
        static Vector3 JV3(object o) { var l = J.A(o); return l == null ? Vector3.zero : new Vector3(J.F(l[0]), J.F(l[1]), J.F(l[2])); }

        static void BuildVehiclePrefabs(Result res)
        {
            var info = J.O(J.O(J.Parse(File.ReadAllText(TrafficArtDir + "/Vehicles.json"))), "vehicles");
            var kit = VehicleKit();
            for (int t = 0; t < VehicleFbx.Length; t++)
            {
                string name = VehicleFbx[t];
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(TrafficArtDir + "/" + name + ".fbx");
                var vi = t == (int)IwTrafficSim.VType.Bus && File.Exists(BusJsonPath) ? J.O(J.Parse(File.ReadAllText(BusJsonPath))) : J.O(info, name);   // the bus: Bus.json
                if (model == null || vi == null) { Check(res, "traffic: model " + name, false, "missing FBX or Vehicles.json / Bus.json entry"); continue; }
                if (t == (int)IwTrafficSim.VType.Taxi) BuildTaxi(res, kit, t, name, model, vi);
                else if (t == (int)IwTrafficSim.VType.Bus) BuildBus(res, kit, t, name, model, vi);
                else BuildVehicle(res, kit, t, name, model, vi, null);
            }
            BuildRideBody(res, kit);
            AssetDatabase.SaveAssets();
        }

        /// <summary>Shared lamp, indicator and night-fx materials and meshes of every vehicle prefab.</summary>
        sealed class VehKit { public Material headOn, tailOn, brake, headOff, tailOff, plateOff, plateOn, ind, glowMat; public Mesh glowMesh, tailGlowMesh, indMesh; }

        static VehKit VehicleKit()
        {
            var k = new VehKit();
            k.headOn = LampMat("IW_Car_Headlamp", "On", new Color(4.6f, 4.3f, 3.6f), new Vector3(1f, 0f, 0f));
            k.tailOn = LampMat("IW_Car_TailLamp", "On", new Color(2.4f, 0.12f, 0.07f), new Vector3(1f, 0f, 0f));
            k.brake = LampMat("IW_Car_TailLamp", "Brake", new Color(4.2f, 0.26f, 0.14f), new Vector3(0.35f, 1f, 0f));
            k.headOff = TlMat("IW_Car_Headlamp"); k.tailOff = TlMat("IW_Car_TailLamp");
            k.plateOff = TlMat("IW_Car_Detail"); k.plateOn = LampMat("IW_Car_Detail", "On", new Color(0.52f, 0.50f, 0.43f), new Vector3(0f, 0f, 1f));
            k.ind = ColourMat("TL_Indicator", Color.black, 0.5f, 0f);
            k.ind.EnableKeyword("_EMISSION"); k.ind.SetColor("_EmissionColor", new Color(2.0f, 1.0f, 0.08f)); k.ind.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            k.glowMat = RoadLightMat("TL_RoadGlow");
            k.glowMesh = RoadLightMesh("TL_RoadLightHead", 3.2f, 0.4f, 15f); k.tailGlowMesh = RoadLightMesh("TL_RoadLightTail", 1.5f, -2.1f, 0f); GlowMesh(); k.indMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            return k;
        }

        /// <summary>One vehicle prefab (type t, model, its Vehicles.json entry) saved to TrafficGenDir/name.prefab. `extra` runs just before
        /// the LOD group is made (the ride body adds its cabin there: renderers it appends to lod0 are LOD0 only). Returns the prefab.</summary>
        static GameObject BuildVehicle(Result res, VehKit kit, int t, string name, GameObject model, Dictionary<string, object> vi,
            Action<GameObject, IwVehicleRig, Transform, Func<string, Transform>, List<Renderer>, List<Renderer>> extra)
        {
            var headOn = kit.headOn; var tailOn = kit.tailOn; var brake = kit.brake; var headOff = kit.headOff; var tailOff = kit.tailOff;
            var ind = kit.ind; var glowMat = kit.glowMat; var glowMesh = kit.glowMesh; var indMesh = kit.indMesh;
            {
                bool two = t == 6 || t == 7;   // 8 taxi, 9 bus are four-wheelers
                var root = new GameObject(name);
                try
                {
                root.layer = VehicleLayer();      // review M5: vehicles on their own layer (BUILD_PROMPT 7.2)
                var rig = root.AddComponent<IwVehicleRig>();
                rig.type = t;
                rig.length = J.F(vi, "length"); rig.width = J.F(vi, "width"); rig.wheelbase = J.F(vi, "wheelbase"); rig.wheelRadius = J.F(vi, "wheelRadius");
                var body = new GameObject("Body").transform; body.SetParent(root.transform, false);
                rig.body = two ? null : body;
                var inst = (GameObject)UnityEngine.Object.Instantiate(model);
                inst.name = "Model";
                inst.transform.SetParent(body, false);
                foreach (var lg in inst.GetComponentsInChildren<LODGroup>(true)) UnityEngine.Object.DestroyImmediate(lg);
                // orientation check: the front-left wheel object must sit where Vehicles.json says (vehicle space: +z forward, +x right)
                var wheelsJ = J.A(vi, "wheels").Select(J.O).ToList();
                var flJ = wheelsJ.FirstOrDefault(w => J.B(w, "front") && (J.S(w, "side") == "L" || J.S(w, "name") == "WheelF_LOD0"));
                var flObj = inst.transform.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == (two ? "WheelF_LOD0" : "WheelL_LOD0"));
                float err = flObj != null && flJ != null ? Vector3.Distance(root.transform.InverseTransformPoint(flObj.position), JV3(J.Get(flJ, "pos"))) : 99f;
                if (err > 0.05f)
                {
                    inst.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
                    float err2 = flObj != null ? Vector3.Distance(root.transform.InverseTransformPoint(flObj.position), JV3(J.Get(flJ, "pos"))) : 99f;
                    if (err2 < err) err = err2; else inst.transform.localRotation = Quaternion.identity;
                }
                Check(res, "traffic: " + name + " orientation (front-left wheel where Vehicles.json puts it)", err < 0.05f, err.ToString("0.000", CultureInfo.InvariantCulture) + " m");
                // materials
                foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
                {
                    var mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++) if (mats[i] != null) mats[i] = TlMat(IwMaterialBuilder.CleanName(mats[i].name));
                    r.sharedMaterials = mats;
                    r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
                    r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
                    r.shadowCastingMode = r.name.Contains("LOD0") ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
                    r.receiveShadows = true;
                    r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, 0);
                }
                var all = inst.GetComponentsInChildren<Transform>(true).ToDictionary(x => x.name, x => x);
                var wheelPivots = new List<Transform>(); var front = new List<bool>();
                var lod0 = new List<Renderer>(); var lod1 = new List<Renderer>(); var lod2 = new List<Renderer>();
                Func<string, Transform> find = n => { Transform x; return all.TryGetValue(n, out x) ? x : null; };
                if (!two)
                {
                    foreach (var w in wheelsJ)
                    {
                        string side = J.S(w, "side"); bool fr = J.B(w, "front");
                        var piv = new GameObject("Wheel" + (fr ? "F" : "R") + side).transform; piv.SetParent(body, false);
                        piv.localPosition = JV3(J.Get(w, "pos"));
                        foreach (int lod in new[] { 0, 1 })
                        {
                            var src = find("Wheel" + side + "_LOD" + lod);
                            if (src == null) continue;
                            var c = UnityEngine.Object.Instantiate(src.gameObject, piv);
                            c.name = src.name;
                            c.transform.position = piv.position; c.transform.rotation = src.rotation;
                            (lod == 0 ? lod0 : lod1).Add(c.GetComponent<Renderer>());
                        }
                        wheelPivots.Add(piv); front.Add(fr);
                    }
                    foreach (var n in new[] { "WheelL_LOD0", "WheelR_LOD0", "WheelL_LOD1", "WheelR_LOD1" }) { var x = find(n); if (x != null) UnityEngine.Object.DestroyImmediate(x.gameObject); }
                    foreach (var n in new[] { "Body_LOD0", "Driver_LOD0" }) { var x = find(n); if (x != null) lod0.Add(x.GetComponent<Renderer>()); }
                    var b1 = find("Body_LOD1"); if (b1 != null) lod1.Add(b1.GetComponent<Renderer>());
                    var b2 = find("Body_LOD2"); if (b2 != null) lod2.Add(b2.GetComponent<Renderer>());
                }
                else
                {
                    foreach (var w in wheelsJ)
                    {
                        var src = find(J.S(w, "name"));
                        if (src == null) continue;
                        var piv = new GameObject(src.name.Replace("_LOD0", "")).transform; piv.SetParent(body, false);
                        piv.position = src.position; piv.localRotation = Quaternion.identity;
                        src.SetParent(piv, true);
                        wheelPivots.Add(piv); front.Add(J.B(w, "front"));
                    }
                    var crank = find("Crank_LOD0");
                    if (crank != null)
                    {
                        var piv = new GameObject("Crank").transform; piv.SetParent(body, false); piv.position = crank.position; piv.localRotation = Quaternion.identity;
                        crank.SetParent(piv, true); rig.crank = piv;
                        var cj = J.O(vi, "crank"); rig.crankLen = J.F(cj, "length", 0.17f);
                        rig.thighLen = J.F(vi, "thigh", 0.44f); rig.shinLen = J.F(vi, "shin", 0.46f);
                        var th = new List<Transform>(); var sh = new List<Transform>(); var px = new List<float>();
                        foreach (var side in new[] { "L", "R" })
                        {
                            var a = find("Rider_Thigh" + side + "_LOD0"); var b = find("Rider_Shin" + side + "_LOD0");
                            if (a == null || b == null) continue;
                            var pa = new GameObject("Thigh" + side).transform; pa.SetParent(root.transform, false); pa.position = a.position; pa.localRotation = Quaternion.identity; a.SetParent(pa, true);
                            var pb = new GameObject("Shin" + side).transform; pb.SetParent(root.transform, false); pb.position = b.position; pb.localRotation = Quaternion.identity; b.SetParent(pb, true);
                            th.Add(pa); sh.Add(pb);
                            px.Add(J.F(J.O(J.O(vi, "legs"), side), "pedalX"));
                        }
                        rig.thigh = th.ToArray(); rig.shin = sh.ToArray(); rig.pedalX = px.ToArray();
                    }
                    foreach (var r in root.GetComponentsInChildren<Renderer>(true)) lod0.Add(r);
                    rig.riderRenderers = root.GetComponentsInChildren<Renderer>(true).Where(r => r.name.StartsWith("Rider_", StringComparison.Ordinal)).ToArray();
                }
                rig.wheels = wheelPivots.ToArray(); rig.wheelFront = front.ToArray();
                extra?.Invoke(root, rig, body, find, lod0, lod1);
                // LOD group on the root
                var lodg = root.AddComponent<LODGroup>();
                var lods = new List<LOD>();
                if (!two)
                {
                    lods.Add(new LOD(0.22f, lod0.Where(r => r != null).ToArray()));
                    lods.Add(new LOD(0.06f, lod1.Where(r => r != null).ToArray()));
                    lods.Add(new LOD(0.012f, lod2.Where(r => r != null).ToArray()));
                }
                else lods.Add(new LOD(0.015f, lod0.Where(r => r != null).ToArray()));
                lodg.SetLODs(lods.ToArray()); lodg.RecalculateBounds();
                // lamps and paint
                string paintName = t <= 5 ? "IW_Car_Body" : t == 7 ? "IW_Veh_ScooterBody" : "IW_Veh_BikeFrame";
                var lampSets = new List<IwVehicleRig.LampSet>(); var paint = new List<IwVehicleRig.PaintSlot>(); var tops = new List<IwVehicleRig.PaintSlot>();
                var bodyTl = TlMat(paintName);
                foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                {
                    var mats = r.sharedMaterials;
                    bool lamp = false; var ps = new List<int>();
                    for (int i = 0; i < mats.Length; i++)
                    {
                        if (mats[i] == headOff || mats[i] == tailOff) lamp = true;
                        if (mats[i] == bodyTl) { ps.Add(i); paint.Add(new IwVehicleRig.PaintSlot { renderer = r, index = i }); }
                        if (mats[i] != null && r.name.StartsWith("Rider_", StringComparison.Ordinal) && mats[i].HasProperty("_TopColor")) tops.Add(new IwVehicleRig.PaintSlot { renderer = r, index = i });
                    }
                    if (!lamp) continue;
                    Func<bool, int, Material[]> state = (head, tail) => mats.Select(m => m == headOff ? (head ? headOn : headOff) : m == tailOff ? (tail == 0 ? tailOff : tail == 1 ? tailOn : brake) : m == kit.plateOff && head ? kit.plateOn : m).ToArray();
                    lampSets.Add(new IwVehicleRig.LampSet { renderer = r, s0 = state(false, 0), s1 = state(true, 1), s2 = state(false, 2), s3 = state(true, 2), paintSlots = ps.ToArray() });
                }
                rig.lamps = lampSets.ToArray(); rig.paint = paint.ToArray(); rig.riderTop = tops.ToArray();
                // indicators
                var il = new List<Renderer>(); var ir = new List<Renderer>();
                var indJ = J.A(vi, "indicators");
                if (indJ != null)
                    foreach (var o in indJ)
                    {
                        var d = J.O(o); bool fr = J.B(d, "front"); string side = J.S(d, "side");
                        var q = new GameObject("Ind" + (fr ? "F" : "R") + side);
                        q.transform.SetParent(body, false);
                        var p = JV3(J.Get(d, "pos"));
                        float sx = side == "L" ? -1f : 1f;
                        q.transform.localPosition = p + new Vector3(sx * 0.02f, 0f, fr ? 0.03f : -0.03f);
                        q.transform.localRotation = Quaternion.LookRotation(fr ? Vector3.back : Vector3.forward, Vector3.up);   // the quad's front faces outward
                        q.transform.localScale = two ? new Vector3(0.05f, 0.03f, 1f) : new Vector3(0.09f, 0.06f, 1f);
                        q.AddComponent<MeshFilter>().sharedMesh = indMesh;
                        var mr = q.AddComponent<MeshRenderer>(); mr.sharedMaterial = ind; mr.enabled = false;
                        mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false; mr.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
                        (side == "L" ? il : ir).Add(mr);
                    }
                rig.indicatorsLeft = il.ToArray(); rig.indicatorsRight = ir.ToArray();
                // the lamps' light on the road (cars and scooters). No light cone in the air: there is no fog in this look, and the old one was a solid white box (GR-14)
                if (t != 6)
                {
                    var fx = new GameObject("NightFx"); fx.transform.SetParent(body, false);
                    var gl = new GameObject("RoadGlow"); gl.transform.SetParent(fx.transform, false);
                    float zf = rig.length * 0.5f;
                    gl.transform.localPosition = new Vector3(0f, 0.03f, zf);
                    gl.transform.localScale = two ? new Vector3(0.6f, 1f, 0.7f) : Vector3.one;
                    gl.AddComponent<MeshFilter>().sharedMesh = glowMesh;
                    var gr = gl.AddComponent<MeshRenderer>(); gr.sharedMaterial = glowMat; FxRenderer(gr);
                    var tg = new GameObject("TailGlow"); tg.transform.SetParent(fx.transform, false);      // GR-14: red light on the road behind the tail lamps
                    tg.transform.localPosition = new Vector3(0f, 0.03f, -zf); tg.transform.localScale = two ? new Vector3(0.6f, 1f, 0.7f) : Vector3.one;
                    tg.AddComponent<MeshFilter>().sharedMesh = kit.tailGlowMesh;
                    var tr0 = tg.AddComponent<MeshRenderer>(); tr0.sharedMaterial = glowMat; FxRenderer(tr0);
                    fx.SetActive(false);
                    rig.nightFx = fx;
                }
                // collider: the player cannot walk through a vehicle (kinematic, moved by the system)
                var bc = root.AddComponent<BoxCollider>();
                float hgt = t == (int)IwTrafficSim.VType.Bus ? J.F(vi, "height", 3.05f) : Mathf.Min(J.F(vi, "height", 1.6f), 1.9f);   // the bus: its full height (seated eyes up to 2.1 m stay inside)
                bc.center = new Vector3(0f, hgt * 0.5f + 0.1f, 0f); bc.size = new Vector3(rig.width, hgt - 0.2f, rig.length);
                var rb = root.AddComponent<Rigidbody>(); rb.isKinematic = true; rb.useGravity = false; rb.interpolation = RigidbodyInterpolation.None;
                if (rig.taxi != null) rig.taxi.bodyCollider = bc;
                if (rig.bus != null) rig.bus.bodyCollider = bc;
                AddContactQuad(root, name, rig.width, rig.length, !two, wheelPivots.Select(w => root.transform.InverseTransformPoint(w.position)).ToList());   // LI-12: stands on the road
                // one light sample for the whole vehicle: a wheel or a driver that asked the probes on its own glowed in the light of a house front
                var probe = new GameObject("ProbeAnchor").transform; probe.SetParent(root.transform, false); probe.localPosition = new Vector3(0f, 1.1f, 0f);
                foreach (var r in root.GetComponentsInChildren<Renderer>(true)) if (r.lightProbeUsage != UnityEngine.Rendering.LightProbeUsage.Off) r.probeAnchor = probe;
                foreach (var tr in root.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(tr.gameObject, 0);
                var prefab = PrefabUtility.SaveAsPrefabAsset(root, TrafficGenDir + "/" + name + ".prefab");
                Check(res, "traffic: prefab " + name, prefab != null, rig.wheels.Length + " wheels, " + lampSets.Count + " lamp renderers, " + (il.Count + ir.Count) + " indicators");
                return prefab;
                }
                finally { UnityEngine.Object.DestroyImmediate(root); }      // never leave the temporary object in the open scene
            }
        }

        // ------------------------------------------------------------------------------------------------ ride body (Design/CarRides 6.6)
        public const string RideBodyName = "Veh_KeiTall_Ride";
        public static string RideBodyPrefabPath { get { return TrafficGenDir + "/" + RideBodyName + ".prefab"; } }
        static readonly string[] RideParts = { "Cabin_LOD0", "Driver_Seated", "Glass_FL", "Visor_FL", "GloveLid", "DashLights", "RoofLamp" };
        static readonly string[] RideHotspots = { "Hotspot_DoorOutside", "Hotspot_DoorInside", "Hotspot_Belt", "Hotspot_Window", "Hotspot_Radio", "Hotspot_GloveBox", "Hotspot_Visor" };

        /// <summary>The ride body (Design/CarRides/RIDE_BODY_CONTRACT.md): Veh_KeiTall built as usual plus the first-person cabin, the seated
        /// driver, the moving parts on pivots, the dash and roof lamp (emissive Off / On pairs, no Light), seats, hotspots and the cabin
        /// sound zone. FAIL check when Tools/world/car/ride_body_build.py has not written the model yet.</summary>
        static void BuildRideBody(Result res, VehKit kit)
        {
            string fbx = TrafficArtDir + "/" + RideBodyName + ".fbx", jsonPath = TrafficArtDir + "/" + RideBodyName + ".json";
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
            bool hasJson = File.Exists(jsonPath);
            Check(res, "traffic: ride body model + json (Tools/world/car/ride_body_build.py)", model != null && hasJson, (model != null ? "fbx ok" : "fbx missing: " + fbx) + ", " + (hasJson ? "json ok" : "json missing: " + jsonPath));
            if (model == null || !hasJson) return;
            var vi = J.O(J.Parse(File.ReadAllText(jsonPath)));
            var cab = J.O(vi, "cabin");
            Check(res, "traffic: ride body json has a cabin block", cab != null, jsonPath);
            if (cab == null) return;
            var dashOff = TlMat("IW_Car_DashLight"); var dashOn = LampMat("IW_Car_DashLight", "On", new Color(0.9f, 0.55f, 0.2f));
            var roofOff = TlMat("IW_Car_RoofLamp"); var roofOn = LampMat("IW_Car_RoofLamp", "On", new Color(1.4f, 1.25f, 0.95f));
            int seats = 0, hotspots = 0, parts = 0; bool frontLeft = false;
            var prefab = BuildVehicle(res, kit, (int)IwTrafficSim.VType.KeiTall, RideBodyName, model, vi, (root, rig, body, find, lod0, lod1) =>
            {
                var cabin = root.AddComponent<IwCabin>();
                // parts: LOD0 only; the moving ones on pivots with the vehicle's axes (the FBX import may rotate the meshes)
                foreach (var n in RideParts)
                {
                    var x = find(n);
                    if (x == null) continue;
                    parts++;
                    foreach (var r in x.GetComponentsInChildren<Renderer>(true)) lod0.Add(r);
                }
                var pv = J.O(cab, "pivots");
                Func<string, Transform> pivot = n =>
                {
                    var x = find(n);
                    if (x == null) return null;
                    var p = new GameObject("Pivot_" + n).transform; p.SetParent(body, false);
                    var at = J.Has(pv, n) ? JV3(J.Get(pv, n)) : body.InverseTransformPoint(x.position);
                    p.localPosition = at; p.localRotation = Quaternion.identity;
                    x.SetParent(p, true);
                    return p;
                };
                cabin.windowGlass = pivot("Glass_FL");
                cabin.windowDrop = J.F(cab, "windowDrop", 0.42f);
                cabin.visor = pivot("Visor_FL");
                cabin.visorAngle = J.F(cab, "visorAngle", -80f);      // panel up against the headliner toward the back: down = negative about +x
                cabin.gloveLid = pivot("GloveLid");
                cabin.gloveAngle = J.F(cab, "gloveAngle", -55f);      // lid hinged at its lower edge: its top tips back toward the passenger
                var dash = find("DashLights");
                if (dash != null) { cabin.dash = dash.GetComponentsInChildren<Renderer>(true); foreach (var r in cabin.dash) r.sharedMaterial = dashOff; }
                cabin.dashOff = dashOff; cabin.dashOn = dashOn;
                var roof = find("RoofLamp");
                if (roof != null) { cabin.roofLamp = roof.GetComponentInChildren<Renderer>(true); if (cabin.roofLamp != null) cabin.roofLamp.sharedMaterial = roofOff; }
                cabin.roofOff = roofOff; cabin.roofOn = roofOn;
                // seats (eye points under Body, so they pitch with it)
                var list = new List<IwSeatAnchor>();
                var sj = J.O(cab, "seats");
                if (sj != null)
                    foreach (var kv in sj)
                    {
                        var d = J.O(kv.Value); if (d == null) continue;
                        var go = new GameObject("Seat_" + kv.Key); go.transform.SetParent(body, false);
                        go.transform.localPosition = JV3(J.Get(d, "eye"));
                        go.transform.localRotation = Quaternion.Euler(0f, J.F(d, "yaw", 0f), 0f);
                        var a = go.AddComponent<IwSeatAnchor>();
                        a.id = kv.Key;
                        a.yawLimit = J.F(d, "yawLimit", kv.Key.StartsWith("rear", StringComparison.Ordinal) ? 120f : 110f);
                        a.pitchUp = J.F(d, "pitchUp", 40f); a.pitchDown = J.F(d, "pitchDown", 50f);
                        a.doorSide = J.S(d, "door", kv.Key.EndsWith("left", StringComparison.Ordinal) ? "L" : "R") == "L" ? IwSeatSide.Left : IwSeatSide.Right;
                        a.phoneAllowed = J.B(d, "phone", kv.Key != "driver");
                        if (J.Has(d, "exit")) a.exitLocal = JV3(J.Get(d, "exit"));
                        list.Add(a);
                        if (kv.Key == "front_left") frontLeft = true;
                    }
                cabin.seats = list.ToArray(); seats = list.Count;
                // hotspots: trigger boxes on the Default layer (the game adds CarCabinControl at scene start)
                var hj = J.O(cab, "hotspots");
                foreach (var n in RideHotspots)
                {
                    var d = J.O(hj, n); if (d == null) continue;
                    var go = new GameObject(n); go.transform.SetParent(body, false);
                    go.layer = 0;
                    go.transform.localPosition = JV3(J.Get(d, "pos"));
                    var bc = go.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = JV3(J.Get(d, "size"));
                    if (n == "Hotspot_DoorOutside") foreach (var a in list) if (a.id == "front_left") a.doorHandle = go.transform;
                    hotspots++;
                }
                // cabin sound zone (inactive until a player sits inside: IwCabin.SetOccupied)
                var zj = J.O(cab, "zone");
                var zgo = new GameObject("CabinZone"); zgo.transform.SetParent(body, false);
                zgo.transform.localPosition = zj != null ? JV3(J.Get(zj, "pos")) : new Vector3(0f, 0.05f, -0.1f);
                var zone = zgo.AddComponent<IwIndoorZone>();
                zone.size = zj != null ? JV3(J.Get(zj, "size")) : new Vector3(1.3f, 1.2f, 2.4f);
                zgo.SetActive(false);
                cabin.zone = zone;
            });
            Check(res, "traffic: ride body prefab " + RideBodyName, prefab != null, RideBodyPrefabPath);
            Check(res, "traffic: ride body cabin (parts, seats with front_left, 7 hotspots)", parts >= 5 && seats >= 1 && frontLeft && hotspots == RideHotspots.Length,
                parts + " parts of " + RideParts.Length + ", " + seats + " seats, front_left " + frontLeft + ", " + hotspots + " hotspots");
            if (prefab != null)
                Check(res, "traffic: ride body has no Light component (no flashlight rule, §10.3 step 13)", prefab.GetComponentsInChildren<Light>(true).Length == 0, "ok");
        }

        static void FxRenderer(MeshRenderer r)
        {
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
        }

        /// <summary>The headlights' pool of light on the road: a 7 x 5 grid quad from 1 to 13 m ahead, 3.6 m wide at the far end,
        /// brightest 3-5 m out, fading to 0 at every edge (vertex alpha, additive). For the lamps of the player's bicycle and share scooter (Assets/Game).</summary>
        static Mesh GlowMesh()
        {
            string path = TrafficGenDir + "/TL_GlowMesh.asset";
            var m = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (m == null) { m = new Mesh(); AssetDatabase.CreateAsset(m, path); }
            m.Clear();
            int nx = 5, nz = 7;
            var v = new List<Vector3>(); var c = new List<Color>(); var tri = new List<int>();
            for (int iz = 0; iz < nz; iz++)
                for (int ix = 0; ix < nx; ix++)
                {
                    float tz = iz / (float)(nz - 1), tx = ix / (float)(nx - 1);
                    float z = Mathf.Lerp(1f, 13f, tz), half = Mathf.Lerp(0.9f, 3.6f, tz) * 0.5f * 1.4f;
                    float x = Mathf.Lerp(-half, half, tx);
                    float ax = 1f - Mathf.Abs(tx * 2f - 1f);
                    float az = tz < 0.3f ? tz / 0.3f : 1f - (tz - 0.3f) / 0.7f;
                    float a = ix == 0 || ix == nx - 1 || iz == 0 || iz == nz - 1 ? 0f : Mathf.Clamp01(ax * 1.3f) * Mathf.Clamp01(az);
                    v.Add(new Vector3(x, 0f, z)); c.Add(new Color(1, 1, 1, a));
                }
            for (int iz = 0; iz < nz - 1; iz++)
                for (int ix = 0; ix < nx - 1; ix++)
                {
                    int a = iz * nx + ix, b = a + 1, d = a + nx, e = d + 1;
                    tri.AddRange(new[] { a, d, e, a, e, b });
                }
            m.SetVertices(v); m.SetColors(c); m.SetTriangles(tri, 0); m.RecalculateNormals(); m.RecalculateBounds();
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>A flat quad for the lamps' light on the road, `half` metres to each side, z0 to z1 metres from the bumper; uv = the same metres
        /// (the light itself is drawn by Iwatsuki/Road Glow).</summary>
        static Mesh RoadLightMesh(string name, float half, float z0, float z1)
        {
            string path = TrafficGenDir + "/" + name + ".asset";
            var m = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (m == null) { m = new Mesh(); AssetDatabase.CreateAsset(m, path); }
            m.Clear();
            m.SetVertices(new List<Vector3> { new Vector3(-half, 0f, z0), new Vector3(-half, 0f, z1), new Vector3(half, 0f, z1), new Vector3(half, 0f, z0) });
            m.SetUVs(0, new List<Vector2> { new Vector2(-half, z0), new Vector2(-half, z1), new Vector2(half, z1), new Vector2(half, z0) });
            m.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0); m.RecalculateNormals(); m.RecalculateBounds();
            EditorUtility.SetDirty(m);
            return m;
        }

        static Material RoadLightMat(string name)
        {
            string path = TrafficMatDir + "/" + name + ".mat";
            var sh = Shader.Find("Iwatsuki/Road Glow");
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; m.enableInstancing = true; m.renderQueue = -1;
            EditorUtility.SetDirty(m);
            return m;
        }
    }
}
