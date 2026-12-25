// IwPlantStage.cs  -  the new plants in the finished town, without a world build and without a bake (asset quality update, plants). Opens a town scene, changes it in memory, never
// saves it, and hands the views to IwWorldCapture: camera, post stack and filter are those of every other picture, so old and new compare pixel by pixel.
//   Iwatsuki.EditorTools.IwPlantStage.CaptureBatch + the arguments of IwWorldCapture (-iwRes, -iwOnly, -iwNoWalk, -iwOut, -iwNoCull ...)
//     -iwScene Evening[,Night,Day]     one Editor run for several times of day (default: all three)
//     -iwViews a.json[,b.json]         views {name, pos [x, y, z], yaw, pitch [, set, at]}, e.g. Design/FullReview/graphics/views/*.json: only these (and the walk without -iwNoWalk), not the spawns
//     -iwSpawns                        the spawn views as well
//     -iwSwap veg,places,chunks        what is renewed: World/Vegetation from the layout and the present kit prefabs (sizes, kinds), World/Plants from Layout/plants/*.json, the Nature_*
//                                      chunks with leaves from their FBX (chunks:Nature_Weeds+Nature_WeedsVerge = only these). "none" = the scene as it was built (default: all three)
//     -iwPieces p.json                 single pieces and views of them, see below
//     -iwLod n                         every plant shows level n (0 ..), whatever the distance
//     -iwPlayer                        with the simple casters of the player build (IwPlantBuildStep)
//     -iwAA 1|2                        samples for each pixel; default 2, as the game draws (Quality Settings). 1 = as every other capture tool, to compare with the committed pictures
//     -iwMake                          materials and kit prefabs of the plants first (IwWorldBuilder.PlantPrefabsBatch)
//   -iwPieces: { "pieces": [ { "piece": "Plant_X", "at": [[x, y or null, z, yaw, scale], ...] },                 the format of Layout/plants
//                            { "piece": "Tree_StreetTree_B", "instead": ["v_street_tree_003"], "scale": 1 } ],   at the place and with the bearing of a thing of World/Vegetation, Plants or Kit, which goes away
//                "remove": ["v_weeds_01"],                                                                       names or beginnings of names
//                "looks":  [ { "name": "zelkova_3m", "at": [x, z] or "of": "v_street_tree_003", "away": 3, "bearing": 200, "eye": 1.56, "up": 1.2 } ] }
//                a view from `away` metres in the direction `bearing` (compass, seen from the plant), eye metres over the ground, towards the point `up` metres over its foot
// The light is that of the last bake: plants take light probes, so they are right; the shade of a new crown on the ground and on walls is missing until the next bake, and that of a
// removed one is still there. Evening and night have baked lamps and moon, the day has a sun with real shadows.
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
    public static class IwPlantStage
    {
        static string Arg(string name) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, name); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }
        static bool Flag(string name) { return Environment.GetCommandLineArgs().Contains(name); }
        static string F(float v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }
        const string ViewFile = "Temp/IwPlantStageViews.json";
        static bool failed;

        public static void CaptureBatch()
        {
            int code = 1;
            try { code = Run() && !failed ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CAPTURE exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool Run()
        {
            failed = false; AssetDatabase.Refresh();
            if (Flag("-iwMake") && !IwWorldBuilder.StageMake()) failed = true;                       // said in the log; the pictures are taken all the same
            string views = Views(); if (views == null) return false;
            Environment.SetEnvironmentVariable("IW_EXTRA_SHOTS", ViewFile);
            var times = (Arg("-iwScene") ?? "Evening,Night,Day").Split(',').Select(t => t.Trim()).Where(t => t.Length > 0).ToList();
            foreach (var t in times) if (!IwWorldConfig.All.Any(x => string.Equals(x.name, t, StringComparison.OrdinalIgnoreCase))) { Debug.LogError("FTF-CAPTURE no time of day " + t); return false; }
            int samples; if (!int.TryParse(Arg("-iwAA") ?? "2", out samples) || samples != 1 && samples != 2) { Debug.LogError("FTF-CAPTURE -iwAA " + Arg("-iwAA") + ": 1 or 2"); return false; }
            Action<IwTimeSet> dress = ts => Dress(ts, views);
            IwWorldCapture.BeforeCapture += dress;                                                    // after the start state of the game (GameCaptureHooks registers when the Editor starts)
            bool ok = true;
            var aa = new Samples(samples);
            try { foreach (var t in times) { IwWorldCapture.TimeOverride = t; ok &= IwWorldCapture.Execute(); } }
            finally { IwWorldCapture.BeforeCapture -= dress; IwWorldCapture.TimeOverride = null; aa.End(); }
            return ok && aa.Said();
        }

        /// <summary>IwWorldCapture draws into a picture with one sample. That file is shared, so the picture is changed from outside: when it has been made, and before the first view is
        /// drawn, IwCaptureMemory writes its line "scene open"; at that moment the picture is made again with the samples wanted. Every render is checked, a run with the wrong number fails.</summary>
        sealed class Samples
        {
            const string Target = "IwCaptureRT", Moment = "FTF-CAPTURE memory scene open";
            readonly int want; int renders, wrong, drawn = -1; string error = "";
            public Samples(int samples) { want = samples; if (want > 1) Application.logMessageReceived += Listen; Camera.onPostRender += Look; }
            public void End() { Application.logMessageReceived -= Listen; Camera.onPostRender -= Look; }

            void Listen(string text, string stack, LogType type)                                     // no log line in here: it would call itself
            {
                if (!text.StartsWith(Moment, StringComparison.Ordinal)) return;
                try { foreach (var rt in Resources.FindObjectsOfTypeAll<RenderTexture>().Where(r => r.name == Target && r.antiAliasing != want)) { rt.Release(); rt.antiAliasing = want; if (!rt.Create()) error = "the picture could not be made with " + want + " samples"; } }
                catch (Exception e) { error = e.Message; }
            }
            void Look(Camera c)
            {
                if (c.targetTexture == null || c.targetTexture.name != Target) return; renders++; if (c.targetTexture.antiAliasing != want) wrong++;
                var now = RenderTexture.active; if (now != null) drawn = now.antiAliasing;               // what the camera has just drawn into, before the post stack
            }
            public bool Said()
            {
                bool ok = wrong == 0 && error.Length == 0; string line = "FTF-CAPTURE samples: " + want + " wanted, " + renders + " renders, " + wrong + " into a picture with another number; the camera drew into one with " + (drawn < 0 ? "?" : drawn.ToString()) + (error.Length > 0 ? "; " + error : "");
                if (ok && (drawn < 0 || drawn == want)) Debug.Log(line); else if (ok) Debug.LogWarning(line + ": edges may be as hard as with 1 sample, compare with -iwAA 1"); else Debug.LogError(line + " (-iwAA 1 draws without this)");
                return ok;
            }
        }

        /// <summary>The view lists as one text without its brackets; null = a list cannot be read.</summary>
        static string Views()
        {
            var l = new List<string>();
            foreach (var f in (Arg("-iwViews") ?? "").Split(',').Select(x => x.Trim()).Where(x => x.Length > 0))
            {
                if (!File.Exists(f) || J.A(IwJson.Parse(File.ReadAllText(f))) == null) { Debug.LogError("FTF-CAPTURE no list of views: " + f); return null; }
                string t = File.ReadAllText(f).Trim(); t = t.Substring(1, t.Length - 2).Trim(); if (t.Length > 0) l.Add(t);
            }
            return string.Join(",\n", l.ToArray());
        }

        /// <summary>The scene is open (IwWorldCapture): plants in, views out.</summary>
        static void Dress(IwTimeSet ts, string views)
        {
            var looks = new List<string>(); if (views.Length > 0) looks.Add(views);
            if (!IwWorldBuilder.StageDress(ts, Arg("-iwSwap") ?? "veg,places,chunks", Arg("-iwPieces"), looks)) failed = true;
            string lod = Arg("-iwLod"); int n; var world = GameObject.Find("/" + IwWorldBuilder.WorldRootName).transform;
            if (Flag("-iwPlayer")) { int saved, made = IwPlantBuildStep.Casters(world, out saved); Debug.Log("FTF-CAPTURE " + made + " simple casters, " + saved + " triangles less"); }
            if (lod != null && int.TryParse(lod, out n)) Debug.Log("FTF-CAPTURE level " + n + " on " + Force(world, n) + " plants");
            if (!Flag("-iwSpawns")) foreach (var s in UnityEngine.Object.FindObjectsByType<IwSpawnPoint>(FindObjectsInactive.Include, FindObjectsSortMode.None)) UnityEngine.Object.DestroyImmediate(s);      // IwWorldCapture takes a picture from each
            Directory.CreateDirectory("Temp"); File.WriteAllText(ViewFile, "[" + string.Join(",\n", looks.ToArray()) + "]");
            Physics.SyncTransforms();
        }

        /// <summary>Shows one level of every plant at every distance: the group goes to sleep, the other levels are switched off.</summary>
        static int Force(Transform world, int level)
        {
            var all = IwWorldBuilder.PlantGroups(world);
            foreach (var g in all)
            {
                var l = g.GetLODs(); int k = Mathf.Clamp(level, 0, l.Length - 1); var keep = new HashSet<Renderer>(l[k].renderers); g.enabled = false;
                foreach (var r in l.SelectMany(x => x.renderers)) if (r != null) r.enabled = keep.Contains(r);
            }
            return all.Count;
        }
    }

    /// <summary>The part that needs the inside of the builder. Not in a file named IwWorldBuilder.*: it adds nothing to a built scene, the world stamp (FR-134) stays as it is.</summary>
    public static partial class IwWorldBuilder
    {
        internal static bool StageMake() { var res = new Result(); if (!IwMaterialBuilder.Build()) res.fails++; BuildPlantPrefabs(res); return res.fails == 0; }

        /// <summary>The kit pieces as BuildVegetation wants them, from the prefabs on disk.</summary>
        static Dictionary<string, KitInfo> PlantKits()
        {
            var info = new Dictionary<string, KitInfo>(StringComparer.Ordinal);
            foreach (var p in KitPrefabFiles())
            {
                string kit = Path.GetFileNameWithoutExtension(p); if (!IsPlantPiece(kit)) continue; var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(p);
                if (prefab != null) info[kit] = new KitInfo { name = kit, prefab = prefab, bounds = MeshBounds(prefab) };
            }
            return info;
        }

        internal static bool StageDress(IwTimeSet ts, string swap, string piecesFile, List<string> looks)
        {
            var res = new Result(); registry = IwMaterialBuilder.LoadRegistry(); matCache = new Dictionary<string, Material>();
            var world = GameObject.Find("/" + WorldRootName).transform; chunksRoot = world.Find("Chunks"); var L = IwLayout.Load(); var kits = PlantKits(); Physics.SyncTransforms();
            string before = PlantMemory(world); var what = swap.Split(',').Select(s => s.Trim()).ToList();
            if (what.Contains("veg")) { Drop(world.Find("Vegetation")); BuildVegetation(res, world, L, kits); }
            if (what.Contains("places")) { Drop(world.Find(PlantsRootName)); BuildPlants(res, world, L, kits, ts.name); }
            foreach (var c in what.Where(s => s.StartsWith("chunks", StringComparison.Ordinal)))
            {
                var names = c.IndexOf(':') >= 0 ? c.Substring(c.IndexOf(':') + 1).Split('+').ToList() : PlantChunkFiles();
                foreach (var n in names) if (!RenewPlantChunk(res, n)) Check(res, "chunk " + n, false, "no such FBX");
            }
            if (!string.IsNullOrEmpty(piecesFile)) StagePieces(res, world, kits, piecesFile, looks);
            Physics.SyncTransforms(); int trees = SetTreeLights(world); string n2; var bad = PlantSceneProblems(out n2);
            Debug.Log("FTF-CAPTURE stage " + ts.name + ": " + n2 + ", " + trees + " trees over a low light; memory of the pieces " + PlantMemory(world) + " (before: " + before + ")");
            foreach (var b in bad.Take(12)) Debug.LogWarning("FTF-CHECK stage " + ts.name + ": " + b);          // a stage with other pieces than the files name is no error
            return res.fails == 0;
        }
        static void Drop(Transform t) { if (t != null) UnityEngine.Object.DestroyImmediate(t.gameObject); }

        /// <summary>The chunks of leaves that have an FBX: those of PlantChunks and those with an entry with levels.</summary>
        static List<string> PlantChunkFiles()
        {
            return Fbxs(IwWorldConfig.WorldArtDir).Select(Path.GetFileNameWithoutExtension).Where(n => { PlantSpec s; return Array.IndexOf(PlantChunks, n) >= 0 || PlantSpecs().TryGetValue(n, out s) && s.chunk; }).ToList();
        }

        /// <summary>Takes one chunk of leaves out and puts it back from its FBX, as BuildChunks does. No colliders: leaves have none.</summary>
        static bool RenewPlantChunk(Result res, string name)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldConfig.WorldArtDir + "/" + name + ".fbx"); if (model == null) return false;
            var old = chunksRoot.Find(name); int at = old != null ? old.GetSiblingIndex() : -1; Drop(old);
            var wrap = Wrapper(name, chunksRoot); if (at >= 0) wrap.SetSiblingIndex(at);
            var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap); AssignMaterials(res, inst); SetStatic(inst, true, 1f); SetChunkPerf(name, inst); SetPlantLight(name, inst); return true;
        }

        static void StagePieces(Result res, Transform world, Dictionary<string, KitInfo> kits, string file, List<string> looks)
        {
            var d = J.O(IwJson.Parse(File.ReadAllText(file))); int n = 0, gone = 0;
            var root = Group("stage", world.Find(PlantsRootName) ?? Group(PlantsRootName, world));       // below World/Plants, so that the levels, casters and checks find them
            Func<string, Transform> find = id => new[] { "Vegetation", "Kit", PlantsRootName }.Select(g => world.Find(g)).Where(g => g != null).SelectMany(g => g.GetComponentsInChildren<Transform>(true)).FirstOrDefault(t => t.name == id);
            var specs = PlantSpecs(); var taken = new Dictionary<string, Vector3>(StringComparer.Ordinal);          // where the things stood that made room
            foreach (var p in (J.A(d, "pieces") ?? new List<object>()).Select(o => J.O(o)))
            {
                string piece = J.S(p, "piece", ""); KitInfo k; if (!kits.TryGetValue(piece, out k)) { Check(res, "stage piece " + piece, false, "no kit prefab (-iwMake)"); continue; }
                Action<Vector3, float, float> put = (at, yaw, scale) => { var go = Place(k, root, piece + "_stage_" + n++, at, yaw, Vector3.one * scale); PlantSpec s; if (specs.TryGetValue(piece, out s)) AddPlantCollider(go, s, k, scale); };
                foreach (var at in ReadPlaces("{\"family\":\"stage\",\"pieces\":[" + Text(p) + "]}", "stage")) { int st; put(at.onGround ? new Vector3(at.pos.x, PlantGround(at.pos.x, at.pos.z, out st), at.pos.z) : at.pos, at.yaw, at.scale); }
                foreach (var id in (J.A(p, "instead") ?? new List<object>()).OfType<string>())
                {
                    var t = find(id); if (t == null) { Check(res, "stage: " + id, false, "nothing of this name in the scene"); continue; }
                    var pos = t.position; float yaw = t.eulerAngles.y + 180f, scale = J.Has(p, "scale") ? J.F(p, "scale", 1f) : t.lossyScale.y; taken[id] = pos; UnityEngine.Object.DestroyImmediate(t.gameObject); put(pos, yaw, scale); gone++;
                }
            }
            foreach (var id in (J.A(d, "remove") ?? new List<object>()).OfType<string>())
                foreach (var g in new[] { "Vegetation", PlantsRootName, "Kit" }.Select(g => world.Find(g)).Where(g => g != null))
                    foreach (var t in g.GetComponentsInChildren<Transform>(true).Where(t => t != null && t != g && t.name.StartsWith(id, StringComparison.Ordinal)).ToArray()) if (t != null) { taken[t.name] = t.position; UnityEngine.Object.DestroyImmediate(t.gameObject); gone++; }
            Physics.SyncTransforms();
            foreach (var o in (J.A(d, "looks") ?? new List<object>()).Select(o => J.O(o)))
            {
                string name = J.S(o, "name", "look_" + looks.Count), of = J.S(o, "of"); Vector3 foot; int st; var xz = J.V2(J.Get(o, "at"));
                if (xz.HasValue) foot = new Vector3(xz.Value.x, PlantGround(xz.Value.x, xz.Value.y, out st), xz.Value.y);
                else { var t = of != null ? find(of) : null; if (t != null) foot = t.position; else if (of == null || !taken.TryGetValue(of, out foot)) { Check(res, "stage look " + name, false, "needs \"at\": [x, z] or \"of\": a name of the scene"); continue; } }
                float a = J.F(o, "bearing") * Mathf.Deg2Rad, away = J.F(o, "away", 3f); var eye = foot + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * away; eye.y = PlantGround(eye.x, eye.z, out st) + J.F(o, "eye", 1.56f);
                var to = foot + Vector3.up * J.F(o, "up", 1f) - eye; float yaw = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, pitch = -Mathf.Atan2(to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg;
                looks.Add("{\"set\":\"stage\",\"name\":\"" + name + "\",\"pos\":[" + Num(eye.x) + "," + Num(eye.y) + "," + Num(eye.z) + "],\"yaw\":" + Num(yaw) + ",\"pitch\":" + Num(pitch) + "}");
            }
            Debug.Log("FTF-CAPTURE stage pieces: " + n + " placed, " + gone + " things taken away, " + looks.Count + " lists and views");
        }
        static string Num(float v) { return v.ToString("0.####", System.Globalization.CultureInfo.InvariantCulture); }
        /// <summary>{"piece", "at"} of one entry as JSON again, for ReadPlaces.</summary>
        static string Text(Dictionary<string, object> p)
        {
            var rows = (J.A(p, "at") ?? new List<object>()).Select(o => J.A(o)).Where(r => r != null).Select(r => "[" + string.Join(",", r.Select(v => v == null ? "null" : Num(J.F(v))).ToArray()) + "]");
            return "{\"piece\":\"" + J.S(p, "piece") + "\",\"at\":[" + string.Join(",", rows.ToArray()) + "]}";
        }
    }
}
