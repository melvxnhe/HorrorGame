// IwWorldBuilder.Transit.cs  -  the transit layer of a world scene (Design/Transit/BUILD_PROMPT.md B1; DECISIONS TX-3, TX-4):
//   Assets/Iwatsuki/Generated/Transit/Transit_BusStop_<stop>_<dir>.prefab   the pole kits (Assets/Iwatsuki/Art/Transit/*.fbx from
//                                                                           Tools/world/transit/transit_build.py): axis wrapper,
//                                                                           registry materials (Tools/world/materials/transit.json),
//                                                                           LODs, box colliders from iwatsuki_transit.json
//   IwatsukiRuntime/Transit/Stops/busstop_<stop>_<dir>                      the poles, snapped to the pavement, each with IwBusStop
//   IwatsukiRuntime/Transit (IwBusSystem)                                   the community bus on the timetable (B2): timetable, the poles,
//                                                                           the scene's IwTrafficSystem (IwatsukiRuntime/Traffic), the bus
//                                                                           clips of Assets/Iwatsuki/Audio/Transit on the Positional group
// Generator code only, idempotent. PatchTransitBatch replaces only the Transit object in the three baked scenes, no re-bake (like T-11 and
// the trains patch): the poles are not lightmap static, they are lit by the light probes (DECISIONS TX-4); the full world build calls
// BuildTransit too.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string TransitArtDir = "Assets/Iwatsuki/Art/Transit";
        public const string TransitGenDir = "Assets/Iwatsuki/Generated/Transit";
        public const string TransitLayoutPath = "Assets/Iwatsuki/Layout/iwatsuki_transit.json";
        public const string BusTimetablePath = "Assets/Iwatsuki/Layout/iwatsuki_buses.json";
        public const string TransitObjectName = "Transit";

        public static void PatchTransitBatch() { RunBatch(() => IwWorldConfig.All.Select(PatchTransit).ToList().All(ok => ok)); }

        static bool transitAssetsDone;

        static bool PatchTransit(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN transit patch: scene missing, skipped: " + path); return true; }
            var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
            var res = new Result();
            var rt = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RuntimeRootName);
            Check(res, "transit patch " + ts.name + ": IwatsukiRuntime present", rt != null, scene.name);
            if (rt == null) return false;
            var world = scene.GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName);
            chunksRoot = world != null ? world.transform.Find("Chunks") : null;
            Check(res, "transit patch " + ts.name + ": World/Chunks present (ground snap)", chunksRoot != null, chunksRoot != null ? "found" : "missing");
            BuildTransit(res, rt.transform, ts);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD transit patch " + ts.name + ": done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        static void BuildTransit(Result res, Transform runtimeRoot, IwTimeSet ts)
        {
            for (int i = runtimeRoot.childCount - 1; i >= 0; i--) if (runtimeRoot.GetChild(i).name == TransitObjectName) UnityEngine.Object.DestroyImmediate(runtimeRoot.GetChild(i).gameObject);
            if (!File.Exists(TransitLayoutPath)) { Check(res, "transit: " + TransitLayoutPath, false, "missing (run Tools/world/transit/transit_build.py)"); return; }
            var tl = J.O(J.Parse(File.ReadAllText(TransitLayoutPath)));
            var poles = J.A(tl, "poles").Select(J.O).ToList();
            if (!transitAssetsDone)
            {
                if (registry == null) { if (!IwMaterialBuilder.Build()) res.fails++; registry = IwMaterialBuilder.LoadRegistry(); }
                if (matCache == null) matCache = new Dictionary<string, Material>();
                BuildTransitPrefabs(res, poles);
                transitAssetsDone = true;
            }
            Physics.SyncTransforms();
            var go = new GameObject(TransitObjectName); go.transform.SetParent(runtimeRoot, false);
            var stops = Group("Stops", go.transform);
            int placed = 0, snapped = 0;
            foreach (var p in poles)
            {
                string id = J.S(p, "id"), kit = J.S(p, "kit");
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(TransitGenDir + "/" + kit + ".prefab");
                if (prefab == null) { Check(res, "transit: prefab " + kit, false, "missing"); continue; }
                var pos = J.V3(J.Get(p, "pos")).Value;
                int state; pos.y = SnapY(pos, out state); if (state == 0) snapped++;
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, stops);
                inst.name = id;
                inst.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, IwWorldConfig.KitRootYaw(J.F(p, "facing")), 0f));
                var bs = inst.AddComponent<IwBusStop>();
                bs.stopId = J.S(p, "stop"); bs.dir = (int)J.F(p, "dir"); bs.busHeading = J.F(p, "busHeading");
                var sp = J.V3(J.Get(p, "stopPoint")).Value; sp.y = pos.y; bs.stopPoint = sp;
                bs.bench = J.B(p, "bench");
                var bp = J.V3(J.Get(p, "benchPos")); if (bp != null) bs.benchPoint = new Vector3(bp.Value.x, pos.y, bp.Value.z);
                placed++;
            }
            var stopRows = J.A(tl, "stops").Select(J.O).ToList();
            foreach (var bs in go.GetComponentsInChildren<IwBusStop>(true))
            {
                var row = stopRows.FirstOrDefault(r => J.S(r, "id") == bs.stopId);
                if (row != null) bs.stopNo = (int)J.F(row, "no");
            }
            Check(res, "transit: bus-stop poles placed and snapped to the pavement", placed == poles.Count && placed > 0 && snapped == placed, placed + " of " + poles.Count + " placed, " + snapped + " snapped");
            // clearance: no pole within 1.2 m of a layout prop or lamp (the transit_build.py scan, repeated on the built scene)
            int close = TransitClearance(go.transform);
            Check(res, "transit: poles clear of other props (1.2 m)", close == 0, close + " pole(s) too close");
            BuildBusSystem(res, runtimeRoot, go);
            Debug.Log("FTF-BUILD transit: " + ts.name + ", " + placed + " bus-stop poles");
        }

        /// <summary>The community bus (Design/Transit/BUILD_PROMPT.md 11, RUNTIME_CONTRACT.md IwBusSystem) on the Transit object. The traffic
        /// system is the scene's IwatsukiRuntime/Traffic (patch traffic before transit); at run time a missing one falls back to
        /// IwTrafficSystem.Current.</summary>
        static void BuildBusSystem(Result res, Transform runtimeRoot, GameObject transit)
        {
            var bs = transit.AddComponent<IwBusSystem>();
            bs.timetable = AssetDatabase.LoadAssetAtPath<TextAsset>(BusTimetablePath);
            bs.poles = transit.GetComponentsInChildren<IwBusStop>(true);
            var tr = runtimeRoot.Find(TrafficObjectName);
            bs.traffic = tr != null ? tr.GetComponent<IwTrafficSystem>() : null;
            var audio = runtimeRoot.Find("Audio");
            var audioRoot = audio != null ? audio.GetComponent<FtfAudioRoot>() : null;
            bs.group = audioRoot != null ? audioRoot.Group("Positional") : null;
            bs.preset = SrcPreset(res, "Vehicle3D");
            Func<string, AudioClip> clip = n => AssetDatabase.LoadAssetAtPath<AudioClip>(TransitAudioDir + "/" + n + ".wav");
            bs.airBrake = clip("Bus_AirBrake"); bs.kneelClip = clip("Bus_Kneel"); bs.doorOpen = clip("Bus_Door_Open"); bs.doorClose = clip("Bus_Door_Close");
            bs.doorChime = clip("Bus_Door_Chime"); bs.stopChime = clip("Bus_Stop_Chime"); bs.pullAway = clip("Bus_PullAway"); bs.idleLoop = clip("Bus_Idle_Loop");
            bs.indicator = clip("Bus_Indicator");
            Check(res, "transit: bus system timetable + 4 poles", bs.timetable != null && bs.poles.Length == 4, (bs.timetable != null ? "timetable" : "no timetable") + ", " + bs.poles.Length + " poles");
            Check(res, "transit: bus system traffic (IwatsukiRuntime/Traffic)", bs.traffic != null, bs.traffic != null ? "found" : "missing");
            Check(res, "transit: bus system mixer group Positional", bs.group != null, bs.group != null ? "found" : "missing");
            var clips = new[] { bs.airBrake, bs.kneelClip, bs.doorOpen, bs.doorClose, bs.doorChime, bs.stopChime, bs.pullAway, bs.idleLoop, bs.indicator };
            Check(res, "transit: bus clips (Assets/Iwatsuki/Audio/Transit)", clips.All(c => c != null), clips.Count(c => c != null) + " of " + clips.Length);
        }

        static void BuildTransitPrefabs(Result res, List<Dictionary<string, object>> poles)
        {
            EnsureFolder(TransitGenDir);
            int made = 0;
            foreach (var p in poles)
            {
                string kit = J.S(p, "kit");
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(TransitArtDir + "/" + kit + ".fbx");
                if (model == null) { Check(res, "transit: model " + kit + ".fbx", false, "missing (run Tools/world/transit/transit_build.py)"); continue; }
                var root = new GameObject(kit);
                var wrap = Wrapper("Model", root.transform);
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap);
                AssignMaterials(res, inst);
                SetStatic(root, false, 1f);
                // not lightmap static (patched into baked scenes, DECISIONS TX-4): keep batching / occlusion flags, drop Contribute GI
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    GameObjectUtility.SetStaticEditorFlags(t.gameObject, GameObjectUtility.GetStaticEditorFlags(t.gameObject) & ~StaticEditorFlags.ContributeGI);
                SetKitLods(inst);
                foreach (var c in J.A(p, "colliders").Select(J.O))
                {
                    var bc = root.AddComponent<BoxCollider>();
                    bc.center = J.V3(J.Get(c, "center")).Value; bc.size = J.V3(J.Get(c, "size")).Value;
                }
                var prefab = PrefabUtility.SaveAsPrefabAsset(root, TransitGenDir + "/" + kit + ".prefab");
                UnityEngine.Object.DestroyImmediate(root);
                if (prefab != null) made++;
            }
            Check(res, "transit: pole prefabs", made == poles.Count, made + " of " + poles.Count);
        }

        static int TransitClearance(Transform transit)
        {
            var layout = J.O(J.Parse(File.ReadAllText(IwWorldConfig.LayoutPath)));
            var pts = new List<Vector2>();
            foreach (var key in new[] { "props", "lamps" })
                foreach (var d in J.A(layout, key).Select(J.O))
                {
                    var v = J.V3(J.Get(d, "pos")); if (v != null) pts.Add(new Vector2(v.Value.x, v.Value.z));
                }
            int close = 0;
            foreach (var bs in transit.GetComponentsInChildren<IwBusStop>(true))
            {
                var q = new Vector2(bs.transform.position.x, bs.transform.position.z);
                foreach (var p in pts) if ((p - q).sqrMagnitude < 1.2f * 1.2f) { close++; Debug.LogWarning("FTF-CHECK WARN transit: " + bs.name + " is " + (p - q).magnitude.ToString("0.00") + " m from a layout object at " + p); break; }
            }
            return close;
        }
    }
}
