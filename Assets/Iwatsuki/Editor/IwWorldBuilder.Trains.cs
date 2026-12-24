// IwWorldBuilder.Trains.cs  -  the train layer of a world scene (Living Iwatsuki M4, Design/TownLife/BUILD_PROMPT.md 8):
//   Assets/Iwatsuki/Generated/Trains/Train_<T>_<kind>.prefab   the cars (Assets/Iwatsuki/Art/Trains/*.fbx + Trains.json from
//                                                              Tools/world/trains/trains_build.py): bogies and wheelsets placed, wheelset
//                                                              pivots, LODGroup, cab lamp states, kinematic box collider, IwTrainCar
//   Assets/Iwatsuki/Generated/Trains/Materials/TR_*.mat        train materials from Trains.json (GPU instancing on; glass transparent;
//                                                              interior faintly self-lit so the cars read as lit at dusk and night)
//   IwatsukiRuntime/Trains                                     IwTrainSystem (timetable, line, rail heights, sound) + Crossing
//                                                              (IwLevelCrossing: the lamp sets, the two barrier arms, the arrows, the bell)
// The barrier arm of the kit prop is not separate, so each pr_crossingbarrier_* gets the split model Crossing_Barrier.fbx in the same
// frame and its old model is switched off (DECISIONS TL-19: its baked shadow may linger until the next full bake). The lamp props get
// the missing train-direction arrows (Crossing_Arrows.fbx). Generator code only, idempotent. PatchTrainsBatch replaces only the Trains
// object (and the TL_ children of the four crossing props) in the three baked scenes, no re-bake (like T-11); the full world build calls
// BuildTrains too. Trains are dynamic: no lightmap UVs, light probes on, shadows from LOD0 only.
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
        public const string TrainArtDir = "Assets/Iwatsuki/Art/Trains";
        public const string TrainGenDir = "Assets/Iwatsuki/Generated/Trains";
        public const string TrainMatDir = TrainGenDir + "/Materials";
        public const string TrainAudioDir = "Assets/Iwatsuki/Audio/Trains";
        public const string TrainTimetablePath = "Assets/Iwatsuki/Layout/iwatsuki_trains.json";
        public const string TrainsObjectName = "Trains";
        public static readonly string[] TrainCarKinds = { "Cab", "Mid", "MidP" };
        static readonly string[] CrossingBarrierIds = { "pr_crossingbarrier_001", "pr_crossingbarrier_002" };
        static readonly string[] CrossingLightIds = { "pr_crossinglights_001", "pr_crossinglights_002" };
        const string StationBuildingId = "b_station_p12";
        public const float CrossingBellVolume = 0.6f;
        const float TrainTrackOffset = 1.9f, TrainGauge = 1.067f, RailTopDefault = 0.30f, TrainRailStep = 5f, ArmUpAngle = 85f;

        public static void PatchTrainsBatch() { RunBatch(() => IwWorldConfig.All.Select(PatchTrains).ToList().All(ok => ok)); }

        static bool trainAssetsDone;

        static bool PatchTrains(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN trains patch: scene missing, skipped: " + path); return true; }
            var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
            var res = new Result();
            var rt = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RuntimeRootName);
            Check(res, "trains patch " + ts.name + ": IwatsukiRuntime present", rt != null, scene.name);
            if (rt == null) return false;
            var audio = rt.transform.Find("Audio"); var al = rt.transform.Find("AudioListener");
            var audioRoot = audio != null ? audio.GetComponent<FtfAudioRoot>() : null;
            BuildTrains(res, rt.transform, ts, audioRoot, al);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD trains patch " + ts.name + ": done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        static void BuildTrains(Result res, Transform runtimeRoot, IwTimeSet ts, FtfAudioRoot audioRoot, Transform listener)
        {
            for (int i = runtimeRoot.childCount - 1; i >= 0; i--) if (runtimeRoot.GetChild(i).name == TrainsObjectName) UnityEngine.Object.DestroyImmediate(runtimeRoot.GetChild(i).gameObject);
            EnsureFolder(TrainGenDir); EnsureFolder(TrainMatDir);
            if (matCache == null) matCache = new Dictionary<string, Material>();
            if (!trainAssetsDone)
            {
                BuildTrainMaterials(res);
                BuildTrainPrefabs(res);
                trainAssetsDone = true;
            }
            Physics.SyncTransforms();
            var layout = J.O(J.Parse(File.ReadAllText(IwWorldConfig.LayoutPath)));
            var go = new GameObject(TrainsObjectName); go.transform.SetParent(runtimeRoot, false);
            var sys = go.AddComponent<IwTrainSystem>();
            // the world line: the layout's railway polyline (one straight piece, W§5a bearing 47)
            var poly = J.Polyline(J.Get(J.O(layout, "railway"), "polyline"));
            Check(res, "trains: railway polyline", poly != null && poly.Count >= 2, poly == null ? "missing" : poly.Count + " points");
            if (poly == null || poly.Count < 2) return;
            var a = poly[0]; var b = poly[poly.Count - 1];
            sys.lineA = a; sys.lineLength = (b - a).magnitude; sys.lineU = (b - a) / sys.lineLength;
            sys.trackOffset = TrainTrackOffset; sys.railStep = TrainRailStep;
            Func<Vector2, float> S = p => Vector2.Dot(p - a, sys.lineU);
            // the platform: the station building that straddles the tracks
            var st = J.A(layout, "buildings").Select(J.O).FirstOrDefault(d => J.S(d, "id") == StationBuildingId);
            var stc = st != null ? J.V2(J.Get(st, "center")) : null;
            Check(res, "trains: station " + StationBuildingId, stc != null, stc != null ? "found" : "missing");
            sys.sPlatform = stc != null ? S(stc.Value) : 106f;
            // the level crossing: the middle of the two barriers
            var props = J.A(layout, "props").Select(J.O).ToList();
            var bars = CrossingBarrierIds.Select(id => props.FirstOrDefault(d => J.S(d, "id") == id)).Where(d => d != null).Select(d => J.V3(J.Get(d, "pos")).Value).ToList();
            Check(res, "trains: crossing barriers in the layout", bars.Count == 2, bars.Count + " of 2");
            sys.sCrossing = bars.Count > 0 ? bars.Average(p => S(new Vector2(p.x, p.z))) : 474f;
            // rail heights along both tracks: streets_world.py lays the rail heads at RAIL_TOP = 0.30 m on a flat bed (absolute height), and
            // the chunk colliders stop at the sleepers / ballast / crossing deck; check that the bed is where it should be, then use 0.30
            int nS = Mathf.CeilToInt(sys.lineLength / TrainRailStep) + 1, odd = 0;
            float yMin = float.MaxValue, yMax = float.MinValue;
            sys.railY0 = new float[nS]; sys.railY1 = new float[nS];
            for (int dir = 0; dir < 2; dir++)
            {
                var arr = dir == 0 ? sys.railY0 : sys.railY1;
                float off = dir == 0 ? TrainTrackOffset : -TrainTrackOffset;
                var n = new Vector2(-sys.lineU.y, sys.lineU.x);
                for (int i = 0; i < nS; i++)
                {
                    float s = Mathf.Clamp(i * TrainRailStep, 0.05f, sys.lineLength - 0.05f);      // the ends lie exactly on the outer edge of the ground
                    float y = RailHit(a + sys.lineU * s + n * off);
                    if (!(y > -0.1f && y < RailTopDefault + 0.02f)) odd++;
                    else { yMin = Mathf.Min(yMin, y); yMax = Mathf.Max(yMax, y); }
                    arr[i] = RailTopDefault;
                }
            }
            Check(res, "trains: track bed under both tracks (ground / ballast / sleeper / deck between -0.1 and 0.32 m)", odd == 0, odd + " odd of " + (2 * nS) + " samples, bed " + F(yMin) + ".." + F(yMax) + " m");
            sys.timetable = AssetDatabase.LoadAssetAtPath<TextAsset>(TrainTimetablePath);
            Check(res, "trains: timetable " + TrainTimetablePath, sys.timetable != null, sys.timetable != null ? "found" : "missing");
            sys.carsA = TrainCarKinds.Select(k => AssetDatabase.LoadAssetAtPath<GameObject>(TrainGenDir + "/Train_A_" + k + ".prefab")).ToArray();
            sys.carsB = TrainCarKinds.Select(k => AssetDatabase.LoadAssetAtPath<GameObject>(TrainGenDir + "/Train_B_" + k + ".prefab")).ToArray();
            Check(res, "trains: car prefabs", sys.carsA.All(x => x != null) && sys.carsB.All(x => x != null), sys.carsA.Count(x => x != null) + sys.carsB.Count(x => x != null) + " of 6");
            // sound
            sys.listener = listener;
            sys.group = audioRoot != null ? audioRoot.Group("Positional") : null;
            Check(res, "trains: mixer group Positional", sys.group != null, sys.group != null ? "found" : "missing");
            sys.preset = SrcPreset(res, "Vehicle3D");
            Func<string, AudioClip> clip = n => AssetDatabase.LoadAssetAtPath<AudioClip>(TrainAudioDir + "/" + n + ".wav");
            sys.roll = clip("Train_Roll"); sys.motor = clip("Train_Motor"); sys.clack = clip("Train_Clack"); sys.squeal = clip("Train_Squeal"); sys.horn = clip("Train_Horn");
            var clips = new[] { sys.roll, sys.motor, sys.clack, sys.squeal, sys.horn };
            Check(res, "trains: clips", clips.All(c => c != null), clips.Count(c => c != null) + " of 5");
            sys.crossing = BuildCrossing(res, go.transform, layout, sys, audioRoot);
            Debug.Log("FTF-BUILD trains: " + ts.name + ", line " + F(sys.lineLength) + " m, platform s " + F(sys.sPlatform) + ", crossing s " + F(sys.sCrossing) +
                      ", rail y " + F(sys.railY0.Min()) + ".." + F(sys.railY0.Max()) + " / " + F(sys.railY1.Min()) + ".." + F(sys.railY1.Max()));
        }

        /// <summary>Highest upward chunk surface under (x, z) below 3 m (the catenary is higher; the station deck is far higher).</summary>
        static float RailHit(Vector2 p)
        {
            float best = float.NegativeInfinity;
            foreach (var h in Physics.RaycastAll(new Vector3(p.x, 3f, p.y), Vector3.down, 6f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (h.normal.y < 0.5f || h.collider is CharacterController) continue;
                var t = h.collider.transform; bool chunk = false;
                while (t != null) { if (t.name == "Chunks") { chunk = true; break; } t = t.parent; }
                if (chunk && h.point.y > best) best = h.point.y;
            }
            return best;
        }

        // ------------------------------------------------------------------------------------------------ the crossing
        static IwLevelCrossing BuildCrossing(Result res, Transform parent, Dictionary<string, object> layout, IwTrainSystem sys, FtfAudioRoot audioRoot)
        {
            var go = new GameObject("Crossing"); go.transform.SetParent(parent, false);
            var lc = go.AddComponent<IwLevelCrossing>();
            var world = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(r => r.name == WorldRootName);
            var kit = world != null ? world.transform.Find("Kit") : null;
            Check(res, "trains: World/Kit", kit != null, kit != null ? "found" : "missing");
            if (kit == null) return lc;
            // lamps (IwCrossingSignal from the kit build) and arrows
            var lamps = new List<IwCrossingSignal>(); var arrows = new List<IwLevelCrossing.Arrow>();
            var arrowModel = AssetDatabase.LoadAssetAtPath<GameObject>(TrainArtDir + "/Crossing_Arrows.fbx");
            var arrowOn = TrMat("TR_Arrow_On"); var arrowOff = TrMat("TR_Arrow_Off");
            var u3 = new Vector3(sys.lineU.x, 0f, sys.lineU.y);
            foreach (var id in CrossingLightIds)
            {
                var t = kit.Find(id);
                if (t == null) { Check(res, "trains: crossing lights " + id, false, "missing in World/Kit"); continue; }
                var sig = t.GetComponent<IwCrossingSignal>(); if (sig != null) lamps.Add(sig);
                var inst = TlChild(t, "TL_Arrows", arrowModel);
                if (inst == null) { Check(res, "trains: Crossing_Arrows.fbx", false, "missing"); continue; }
                var all = inst.GetComponentsInChildren<Transform>(true).ToDictionary(x => x.name, x => x);
                foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
                {
                    if (!r.name.StartsWith("Arrow", StringComparison.Ordinal) || r.name.StartsWith("ArrowBox", StringComparison.Ordinal)) continue;
                    Transform tip, tail;
                    if (!all.TryGetValue(r.name + "_Tip", out tip) || !all.TryGetValue(r.name + "_Tail", out tail)) { Warn(res, "trains: arrow " + r.name + " has no tip / tail marker"); continue; }
                    var mats = r.sharedMaterials; mats[0] = arrowOff; r.sharedMaterials = mats;
                    arrows.Add(new IwLevelCrossing.Arrow { renderer = r, index = 0, east = Vector3.Dot(tip.position - tail.position, u3) > 0f, on = arrowOn, off = arrowOff });
                }
            }
            lc.lamps = lamps.ToArray(); lc.arrows = arrows.ToArray();
            Check(res, "trains: crossing lamp sets", lamps.Count == 2, lamps.Count + " of 2");
            Check(res, "trains: crossing arrows (2 props x 2 faces x 2 directions, half of them east)", arrows.Count == 8 && arrows.Count(x => x.east) == 4, arrows.Count + " arrows, " + arrows.Count(x => x.east) + " east");
            // barrier arms
            var armModel = AssetDatabase.LoadAssetAtPath<GameObject>(TrainArtDir + "/Crossing_Barrier.fbx");
            var arms = new List<IwLevelCrossing.Arm>();
            foreach (var id in CrossingBarrierIds)
            {
                var t = kit.Find(id);
                if (t == null) { Check(res, "trains: crossing barrier " + id, false, "missing in World/Kit"); continue; }
                var inst = TlChild(t, "TL_Barrier", armModel);
                if (inst == null) { Check(res, "trains: Crossing_Barrier.fbx", false, "missing"); continue; }
                // the split model comes out mirrored against the kit's Model wrapper (its arm pointed away from the road): turn it about
                // the post; the check below proves the arm now reaches towards the middle of the crossing
                var tlw = inst.transform.parent; tlw.localRotation = Quaternion.Euler(0f, 180f, 0f) * tlw.localRotation;
                var old = t.Find("Model"); if (old != null) old.gameObject.SetActive(false);
                var arm = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Arm_LOD0");
                var tip = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Arm_Tip");
                if (arm == null || tip == null) { Check(res, "trains: barrier arm objects", false, "Arm_LOD0 / Arm_Tip missing"); continue; }
                var pivot = new GameObject("ArmPivot").transform; pivot.SetParent(inst.transform.parent, false);
                pivot.position = arm.position; pivot.localRotation = Quaternion.identity;
                arm.SetParent(pivot, true); tip.SetParent(pivot, true);
                var dir = pivot.InverseTransformDirection(tip.position - pivot.position);
                float len = dir.magnitude; dir /= Mathf.Max(1e-4f, len);
                var axis = Vector3.Cross(Vector3.up, dir).normalized;
                float up = (Quaternion.AngleAxis(ArmUpAngle, axis) * dir).y > 0f ? ArmUpAngle : -ArmUpAngle;
                // the arm must lie where the kit's own (now hidden) arm lies: along the line from the post to the old model's centre
                var oldR = old != null ? old.GetComponentsInChildren<Renderer>(true) : new Renderer[0];
                if (oldR.Length > 0 && oldR[0].bounds.size.sqrMagnitude > 0.01f)
                {
                    var oc = oldR[0].bounds.center - t.position; oc.y = 0f;
                    var ad = tip.position - pivot.position; ad.y = 0f;
                    float cos = Vector3.Dot(oc.normalized, ad.normalized);
                    Check(res, "trains: " + id + " arm lies where the kit's arm was (same direction from the post)", cos > 0.95f, "cos " + cos.ToString("0.000", CultureInfo.InvariantCulture));
                }
                else Warn(res, "trains: " + id + " old model bounds unknown, arm direction not checked");
                Check(res, "trains: " + id + " arm lies flat (its tip at hinge height)", Mathf.Abs(dir.y) < 0.02f, "dir.y " + dir.y.ToString("0.000", CultureInfo.InvariantCulture) + ", length " + F(len));
                // the blocker: a box from the ground to just above the arm, along it (enabled while the arm is down)
                var bl = new GameObject("Blocker"); bl.transform.SetParent(pivot, false);
                bl.transform.localRotation = Quaternion.LookRotation(dir, Vector3.up);
                var bc = bl.AddComponent<BoxCollider>();
                float hingeY = pivot.position.y - t.position.y;
                bc.center = new Vector3(0f, (0.1f - hingeY) * 0.5f, len * 0.5f); bc.size = new Vector3(0.3f, hingeY + 0.1f, len);
                bc.enabled = false;
                pivot.localRotation = Quaternion.AngleAxis(up, axis);
                arms.Add(new IwLevelCrossing.Arm { pivot = pivot, axis = axis, upAngle = up, blocker = bc });
            }
            lc.arms = arms.ToArray();
            Check(res, "trains: crossing arms", arms.Count == 2, arms.Count + " of 2");
            // the bell at em_crossing (its level: FR-57, see IwTrainSystem.rollGain)
            var em = J.A(layout, "emitters").Select(J.O).FirstOrDefault(d => J.S(d, "kind") == "crossing_bell");
            var ep = em != null ? J.V3(J.Get(em, "pos")) : null;
            Check(res, "trains: crossing_bell emitter", ep != null, ep != null ? J.S(em, "id") : "missing");
            var bg = new GameObject("Bell"); bg.transform.SetParent(go.transform, false);
            bg.transform.position = ep ?? new Vector3(33.5f, 3f, 136.9f);
            var src = bg.AddComponent<AudioSource>();
            var pre = SrcPreset(res, "Vehicle3D"); if (pre != null) pre.Apply(src);
            src.clip = AssetDatabase.LoadAssetAtPath<AudioClip>(TrainAudioDir + "/Crossing_Bell.wav");
            src.outputAudioMixerGroup = audioRoot != null ? audioRoot.Group("Positional") : null;
            src.loop = true; src.playOnAwake = false; src.spatialBlend = 1f; src.dopplerLevel = 0f;
            src.rolloffMode = AudioRolloffMode.Logarithmic; src.minDistance = 6f; src.maxDistance = 300f; src.volume = CrossingBellVolume;
            lc.bell = src;
            Check(res, "trains: crossing bell clip", src.clip != null, src.clip != null ? src.clip.name : "missing");
            BuildCrossingWorks(res, go.transform, sys);
            return lc;
        }

        /// <summary>Review M5 / TL-23: the crossing is closed to road users (TL-14, bnd_crossing is the edge of the world), but its arms now
        /// rise between trains, so the closure has to be visible: a row of three works barriers (steady warning lamps) on each side of the tracks,
        /// just outside the arms and in front of the boundary line, and a 通行止め stand on the road side of the near row. Kit prefabs, not static (they were
        /// not in the bake; light probes light them), rebuilt with the Trains object.</summary>
        static void BuildCrossingWorks(Result res, Transform parent, IwTrainSystem sys)
        {
            var w = new GameObject("WorksClosure").transform; w.SetParent(parent, false);
            Func<string, GameObject> kit = n => AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldConfig.KitPrefabDir + "/" + n + ".prefab");
            var barrier = kit("Prop_RoadworksBarrier"); var sign = kit("Prop_RoadworksSign");
            Check(res, "trains: works closure kit prefabs (Prop_RoadworksBarrier, Prop_RoadworksSign)", barrier != null && sign != null, (barrier != null) + "/" + (sign != null));
            if (barrier == null || sign == null) return;
            var n = new Vector2(-sys.lineU.y, sys.lineU.x);              // +n: the far (north-west) side, -n: the core side
            int placed = 0;
            Action<GameObject, string, float, float, int> put = (pf, id, ds, lat, side) =>
            {
                var p2 = sys.lineA + sys.lineU * (sys.sCrossing + ds) + n * lat;
                float y = GroundHit(p2);
                var face = side < 0 ? -n : n;                              // the front looks away from the tracks
                float facing = Mathf.Atan2(face.x, face.y) * Mathf.Rad2Deg;
                var g = (GameObject)PrefabUtility.InstantiatePrefab(pf, w);
                PrefabUtility.UnpackPrefabInstance(g, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                g.name = id;
                g.transform.SetPositionAndRotation(new Vector3(p2.x, float.IsInfinity(y) ? 0f : y, p2.y), Quaternion.Euler(0f, IwWorldConfig.KitRootYaw(facing), 0f));
                foreach (var t in g.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
                foreach (var r in g.GetComponentsInChildren<Renderer>(true)) { r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes; }
                placed++;
            };
            for (int side = -1; side <= 1; side += 2)
                for (int i = -1; i <= 1; i++) put(barrier, "TL_WorksBarrier_" + (side < 0 ? "near" : "far") + "_" + (i + 1), i * 2.35f, side * 5.2f, side);
            put(sign, "TL_WorksSign_near", 0f, -7.2f, -1);            // in front of the near row, facing the road (review M5 R2-F3)
            Check(res, "trains: works closure at the crossing (6 barriers, 1 sign)", placed == 7, placed + " placed");
        }

        /// <summary>Highest upward chunk surface under (x, z) below 2 m (road, pavement, crossing deck), or -infinity.</summary>
        static float GroundHit(Vector2 p)
        {
            float best = float.NegativeInfinity;
            foreach (var h in Physics.RaycastAll(new Vector3(p.x, 2f, p.y), Vector3.down, 5f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (h.normal.y < 0.5f || h.collider is CharacterController) continue;
                var t = h.collider.transform; bool chunk = false;
                while (t != null) { if (t.name == "Chunks") { chunk = true; break; } t = t.parent; }
                if (chunk && h.point.y > best) best = h.point.y;
            }
            return best;
        }

        /// <summary>Replaces child `name` of a kit instance by a fresh, unpacked copy of `model` in the frame of the instance's "Model"
        /// wrapper (the kit's axis wrapper), probe-lit and not static (it was not in the bake).</summary>
        static GameObject TlChild(Transform t, string name, GameObject model)
        {
            for (int i = t.childCount - 1; i >= 0; i--)
            {
                var c = t.GetChild(i);
                if (c.name == name || c.name == "ArmPivot") UnityEngine.Object.DestroyImmediate(c.gameObject);
            }
            if (model == null) return null;
            var wrapperFrame = t.Find("Model");
            var wrap = new GameObject(name).transform; wrap.SetParent(t, false);
            if (wrapperFrame != null) { wrap.localPosition = wrapperFrame.localPosition; wrap.localRotation = wrapperFrame.localRotation; wrap.localScale = wrapperFrame.localScale; }
            else wrap.localRotation = Quaternion.Euler(IwWorldConfig.AxisWrapperEuler);
            var inst = (GameObject)UnityEngine.Object.Instantiate(model, wrap);
            inst.name = model.name;
            var dummy = new Result();
            AssignMaterials(dummy, inst);
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true)) DynamicRenderer(r, true);
            foreach (var x in wrap.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(x.gameObject, 0);
            return inst;
        }

        static void DynamicRenderer(Renderer r, bool shadows, bool reflections = false)
        {
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
            // stainless cars and glass need the baked reflection probes, or the metal reads black (capture check 2026-12-14)
            r.reflectionProbeUsage = reflections ? UnityEngine.Rendering.ReflectionProbeUsage.BlendProbes : UnityEngine.Rendering.ReflectionProbeUsage.Off;
            r.shadowCastingMode = shadows ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = true;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            GameObjectUtility.SetStaticEditorFlags(r.gameObject, 0);
        }

        // ------------------------------------------------------------------------------------------------ materials
        static string TrName(string clean) { return clean.StartsWith("IW_Train_", StringComparison.Ordinal) ? "TR_" + clean.Substring("IW_Train_".Length) : clean == "IW_Crossing_Arrow_Off" ? "TR_Arrow_Off" : null; }

        static Material TrMat(string name) { return AssetDatabase.LoadAssetAtPath<Material>(TrainMatDir + "/" + name + ".mat"); }

        static Material TrMake(string name, Color c, float smooth, float metal, Color? emission = null, bool glass = false)
        {
            string path = TrainMatDir + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
            m.shader = Shader.Find("Standard");
            m.color = c; m.SetFloat("_Glossiness", smooth); m.SetFloat("_Metallic", metal);
            if (emission != null)
            {
                m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", emission.Value);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;          // not EmissiveIsBlack: the Standard shader GUI reads that as "emission off" and drops _EMISSION on re-validation
            }
            else { m.DisableKeyword("_EMISSION"); m.SetColor("_EmissionColor", Color.black); }
            if (glass)
            {
                // Standard "Transparent" mode: reflections stay, the body shows through
                m.SetFloat("_Mode", 3f);
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One);
                m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                m.SetInt("_ZWrite", 0);
                m.DisableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
                m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            }
            else
            {
                m.SetFloat("_Mode", 0f);
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One);
                m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.Zero);
                m.SetInt("_ZWrite", 1);
                m.DisableKeyword("_ALPHAPREMULTIPLY_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.DisableKeyword("_ALPHATEST_ON");
                m.renderQueue = -1;
            }
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>TR_*.mat from the "materials" table of Trains.json. The interior is faintly self-lit (LED strips bright) because the cars
        /// carry no real lights (0 realtime lights, budget); lamps get _On copies; the far LOD's window band glows like a lit interior.</summary>
        static void BuildTrainMaterials(Result res)
        {
            var info = J.O(J.O(J.Parse(File.ReadAllText(TrainArtDir + "/Trains.json"))), "materials");
            Check(res, "trains: Trains.json materials", info != null && info.Count > 0, info != null ? info.Count + " materials" : "missing");
            if (info == null) return;
            // capture check 2026-12-14: at 0.3-0.45 the windows read as dark at dusk; a lit commuter car glows white through the glass
            var self = new Dictionary<string, float> { { "IW_Train_Wall", 0.75f }, { "IW_Train_Ceiling", 1.1f }, { "IW_Train_Floor", 0.35f }, { "IW_Train_Seat", 0.55f },
                                                       { "IW_Train_Strap", 0.5f }, { "IW_Train_Pole", 0.3f }, { "IW_Train_LED", 2.4f }, { "IW_Train_WindowBand", 0f } };
            foreach (var kv in info)
            {
                var d = J.O(kv.Value);
                var c = J.Col(J.Get(d, "color")) ?? Color.grey;
                string name = TrName(kv.Key); if (name == null) continue;
                float sm = J.F(d, "smoothness", 0.3f), me = J.F(d, "metallic", 0f);
                Color? em = null; float k;
                if (self.TryGetValue(kv.Key, out k)) em = kv.Key == "IW_Train_WindowBand" ? new Color(0.85f, 0.86f, 0.8f) : c * k;
                if (kv.Key == "IW_Train_Dest") em = new Color(1.1f, 0.62f, 0.12f);
                bool glass = kv.Key == "IW_Train_Glass";
                if (glass) c.a = 0.2f;
                TrMake(name, c, sm, me, em, glass);
            }
            TrMake("TR_HeadLamp_On", new Color(0.95f, 0.95f, 0.9f), 0.9f, 0f, new Color(2.6f, 2.5f, 2.2f));
            TrMake("TR_TailLamp_On", new Color(0.8f, 0.05f, 0.04f), 0.9f, 0f, new Color(1.6f, 0.06f, 0.04f));
            TrMake("TR_Arrow_On", new Color(1f, 0.45f, 0.08f), 0.6f, 0f, new Color(1.9f, 0.62f, 0.06f));
            AssetDatabase.SaveAssets();
        }

        // ------------------------------------------------------------------------------------------------ car prefabs
        static void BuildTrainPrefabs(Result res)
        {
            var cars = J.O(J.O(J.Parse(File.ReadAllText(TrainArtDir + "/Trains.json"))), "cars");
            var headOff = TrMat("TR_HeadLamp"); var tailOff = TrMat("TR_TailLamp"); var headOn = TrMat("TR_HeadLamp_On"); var tailOn = TrMat("TR_TailLamp_On");
            foreach (var typ in new[] { "A", "B" })
                foreach (var kind in TrainCarKinds)
                {
                    string name = "Train_" + typ + "_" + kind;
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(TrainArtDir + "/" + name + ".fbx");
                    var ci = J.O(cars, name);
                    if (model == null || ci == null) { Check(res, "trains: model " + name, false, "missing FBX or Trains.json entry"); continue; }
                    var root = new GameObject(name);
                    try
                    {
                    root.layer = VehicleLayer();      // review M5: vehicles on their own layer (BUILD_PROMPT 7.2)
                    var rig = root.AddComponent<IwTrainCar>();
                    rig.cab = J.B(ci, "cab"); rig.wheelRadius = J.F(ci, "wheelRadius", 0.43f);
                    var wrap = new GameObject("Model").transform; wrap.SetParent(root.transform, false);
                    var inst = (GameObject)UnityEngine.Object.Instantiate(model, wrap);
                    inst.name = name;
                    foreach (var lg in inst.GetComponentsInChildren<LODGroup>(true)) UnityEngine.Object.DestroyImmediate(lg);
                    // orientation: FrontMarker must land at vehicle z = +bodyLength/2, y = 1.0 (front = +z)
                    float hb = J.F(ci, "bodyLength", 19.5f) * 0.5f;
                    var fm = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "FrontMarker");
                    Func<float> err = () => fm == null ? 99f : Vector3.Distance(root.transform.InverseTransformPoint(fm.position), new Vector3(0f, 1f, hb));
                    if (err() > 0.05f) { wrap.localRotation = Quaternion.Euler(0f, 180f, 0f); if (err() > 0.05f) wrap.localRotation = Quaternion.identity; }
                    Check(res, "trains: " + name + " orientation (front marker at +z)", err() < 0.05f, err().ToString("0.000", CultureInfo.InvariantCulture) + " m");
                    if (fm != null) UnityEngine.Object.DestroyImmediate(fm.gameObject);
                    foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
                    {
                        var mats = r.sharedMaterials;
                        for (int i = 0; i < mats.Length; i++)
                        {
                            if (mats[i] == null) continue;
                            string tn = TrName(IwMaterialBuilder.CleanName(mats[i].name));
                            var m = tn != null ? TrMat(tn) : RegistryMaterial(IwMaterialBuilder.CleanName(mats[i].name));
                            if (m != null) mats[i] = m; else Warn(res, "trains: " + name + " material " + mats[i].name + " not found");
                        }
                        r.sharedMaterials = mats;
                        DynamicRenderer(r, r.name.StartsWith("Body_LOD0", StringComparison.Ordinal) || r.name.StartsWith("Bogie", StringComparison.Ordinal),
                                        r.name.StartsWith("Body_", StringComparison.Ordinal) || r.name.StartsWith("Glass_", StringComparison.Ordinal));
                    }
                    var all = inst.GetComponentsInChildren<Transform>(true).ToDictionary(x => x.name, x => x);
                    Func<string, Transform> find = n => { Transform x; return all.TryGetValue(n, out x) ? x : null; };
                    var lod0 = new List<Renderer>(); var lod1 = new List<Renderer>(); var lod2 = new List<Renderer>();
                    foreach (var n in new[] { "Body_LOD0", "Glass_LOD0", "Interior_LOD0" }) { var x = find(n); if (x != null) lod0.Add(x.GetComponent<Renderer>()); }
                    var b1 = find("Body_LOD1"); if (b1 != null) lod1.Add(b1.GetComponent<Renderer>());
                    var b2 = find("Body_LOD2"); if (b2 != null) lod2.Add(b2.GetComponent<Renderer>());
                    // bogies and wheelsets
                    var bogieZ = J.A(ci, "bogies").Select(o => J.F(o)).ToArray();
                    float ax = J.F(ci, "axleOffset", 1.05f);
                    var bogie = find("Bogie_LOD0"); var ws = find("Wheelset_LOD0");
                    var wsLocal = ws != null ? root.transform.InverseTransformPoint(ws.position) : Vector3.zero;
                    Check(res, "trains: " + name + " wheelset origin on the axle", ws != null && Vector3.Distance(wsLocal, new Vector3(0f, rig.wheelRadius, 0f)) < 0.02f,
                          ws == null ? "missing" : wsLocal.ToString("F3"));
                    var pivots = new List<Transform>();
                    foreach (float bz in bogieZ)
                    {
                        if (bogie != null)
                        {
                            var c = UnityEngine.Object.Instantiate(bogie.gameObject, bogie.parent);
                            c.name = "Bogie" + (bz > 0 ? "F" : "R");
                            c.transform.SetPositionAndRotation(root.transform.TransformPoint(new Vector3(0f, 0f, bz)), bogie.rotation);
                            var r = c.GetComponent<Renderer>(); lod0.Add(r); lod1.Add(r);
                        }
                        foreach (float dz in new[] { -ax, ax })
                        {
                            var piv = new GameObject("Wheelset" + pivots.Count).transform; piv.SetParent(root.transform, false);
                            piv.localPosition = new Vector3(0f, rig.wheelRadius, bz + dz);
                            if (ws != null)
                            {
                                var c = UnityEngine.Object.Instantiate(ws.gameObject, piv);
                                c.name = "Wheelset_LOD0";
                                c.transform.SetPositionAndRotation(piv.position, ws.rotation);
                                lod0.Add(c.GetComponent<Renderer>());
                            }
                            pivots.Add(piv);
                        }
                    }
                    if (bogie != null) UnityEngine.Object.DestroyImmediate(bogie.gameObject);
                    if (ws != null) UnityEngine.Object.DestroyImmediate(ws.gameObject);
                    rig.wheelsets = pivots.ToArray(); rig.bogieZ = bogieZ;
                    var lodg = root.AddComponent<LODGroup>();
                    lodg.SetLODs(new[]
                    {
                        new LOD(0.25f, lod0.Where(r => r != null).ToArray()),
                        new LOD(0.07f, lod1.Where(r => r != null).ToArray()),
                        new LOD(0.01f, lod2.Where(r => r != null).ToArray()),
                    });
                    lodg.RecalculateBounds();
                    // cab lamps: dark / leading (head lamps lit) / trailing (tail lamps lit)
                    var sets = new List<IwTrainCar.LampSet>();
                    foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                    {
                        var mats = r.sharedMaterials;
                        if (!mats.Any(m => m == headOff || m == tailOff)) continue;
                        sets.Add(new IwTrainCar.LampSet
                        {
                            renderer = r, dark = mats.ToArray(),
                            head = mats.Select(m => m == headOff ? headOn : m).ToArray(),
                            tail = mats.Select(m => m == tailOff ? tailOn : m).ToArray(),
                        });
                    }
                    rig.lamps = sets.ToArray();
                    // collider: the player cannot walk through a car (kinematic, moved by the system)
                    var bc = root.AddComponent<BoxCollider>();
                    float h = J.F(ci, "height", 3.72f);
                    bc.center = new Vector3(0f, (0.35f + h) * 0.5f, 0f); bc.size = new Vector3(J.F(ci, "width", 2.8f), h - 0.35f, 2f * hb);
                    var rb = root.AddComponent<Rigidbody>(); rb.isKinematic = true; rb.useGravity = false; rb.interpolation = RigidbodyInterpolation.None;
                    foreach (var tr in root.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(tr.gameObject, 0);
                    var prefab = PrefabUtility.SaveAsPrefabAsset(root, TrainGenDir + "/" + name + ".prefab");
                    Check(res, "trains: prefab " + name, prefab != null && (!rig.cab || sets.Count > 0), pivots.Count + " wheelsets, " + sets.Count + " lamp renderers");
                    }
                    finally { UnityEngine.Object.DestroyImmediate(root); }      // never leave the temporary object in the open scene
                }
            AssetDatabase.SaveAssets();
        }
    }
}
