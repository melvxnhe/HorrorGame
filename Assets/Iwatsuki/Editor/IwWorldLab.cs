// IwWorldLab.cs  -  the light of a few places of the town in some minutes (graphics loop r2, P1). A bake of the whole town takes 4 minutes quick and
// 11 to 20 in full, needs 6 GB, and most of what it computes is not in the picture. The lab is a copy of the built scene cut down to some places;
// a run places lamps, sources, probes and ground effects again (IwWorldRelight.cs), lets only what stands in the named areas take part in the bake,
// bakes at the real density with few samples and takes pictures. The scenes themselves are not touched; Scenes/Lab is not in git.
//   Entry: Iwatsuki.EditorTools.IwWorldBuilder.LabBatch -iwLabFile <runs.json> -iwBakeQuick -iwOneState + the arguments of IwWorldCapture. The file:
//     { "labs": { "W": "x,z,r;x,z,r" }, "runs": [ { "name": "n1", "lab": "W", "time": "Night", "only": "pv_W_", "balance": { "skyIntensity": 0.2 } } ] }
//   A copy that is not there yet is made first (delete Scenes/Lab after a world build). The pictures of a run go to <-iwOut>/<name>; "only" = -iwOnly.
//   A run without "lab" is the whole town itself (its scene is saved, marked as a quick bake or a trial, and no player is built from it: FR-500):
//   evening and night with their walk sets in one Editor.
//   "balance" = fields of IwTimeSet (numbers, or "r/g/b") or of IwWorldConfig, for this run alone. "keep": true = no bake, only pictures of the last light.
// What lies outside the areas has no baked light in these pictures (it stands in the light of the probes): judge the areas only, never a walk mean.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        const string LabDir = IwWorldConfig.SceneDir + "/Lab";
        static string LabScene(IwTimeSet ts) { return LabDir + "/IwLab_" + labName + "_" + ts.name + ".unity"; }
        static string labName;
        const float LabView = 45f;                                            // what stands this far outside the areas stays in the copy as the picture's background
        const float LabLightReach = 14f, LabWide = 70f;                       // lamps this far outside an area still shine into it; wider renderers (backdrop, cells) get few texels
        static List<Vector3> labAreas;                                        // x, z, radius; null = no lab

        static List<Vector3> LabAreas(string spec) { return spec.Split(';').Select(a => a.Split(',').Select(v => float.Parse(v, CultureInfo.InvariantCulture)).ToArray()).Select(v => new Vector3(v[0], v[1], v[2])).ToList(); }

        public static void LabBatch() { EditorApplication.Exit(Labs()); }

        static int Labs()
        {
            ResetGeneratedAssetFlags(); int code = 0; string outDir = CmdArg("-iwOut") ?? IwWorldConfig.CaptureDir;
            try
            {
                var doc = IwJson.O(IwJson.Parse(File.ReadAllText(CmdArg("-iwLabFile")))); var labs = IwJson.O(IwJson.Get(doc, "labs"));
                foreach (var o in IwJson.A(doc, "runs"))
                {
                    var run = IwJson.O(o); string name = IwJson.S(run, "name"); labName = IwJson.S(run, "lab");
                    var ts = IwWorldConfig.All.First(t => string.Equals(t.name, IwJson.S(run, "time"), StringComparison.OrdinalIgnoreCase));
                    var sky = new Vector2(IwWorldConfig.SkyDuskExposure, IwWorldConfig.SkyNightExposure);
                    var back = new List<Action>(); var sw = System.Diagnostics.Stopwatch.StartNew();
                    try
                    {
                        foreach (var kv in IwJson.O(IwJson.Get(run, "balance")) ?? new Dictionary<string, object>()) back.Add(LabValue(ts, kv.Key, Convert.ToString(kv.Value, CultureInfo.InvariantCulture)));
                        if (IwWorldConfig.SkyDuskExposure != sky.x || IwWorldConfig.SkyNightExposure != sky.y) { EnsureSkies(new Result()); back.Add(() => EnsureSkies(new Result())); }     // the materials take it, no bake
                        bool town = string.IsNullOrEmpty(labName); triedValues = back.Count > 0;
                        if (!town) { labAreas = LabAreas(IwJson.S(labs, labName)); if (!File.Exists(LabScene(ts))) MakeLab(ts); }
                        if (!IwJson.B(run, "keep") && !Relight(ts, true)) Debug.LogError("FTF-BUILD lab " + name + ": not clean, pictures are taken all the same");
                        labAreas = null; IwWorldCapture.SceneOverride = town ? null : LabScene(ts); IwWorldCapture.TimeOverride = ts.name; IwWorldCapture.OutOverride = outDir + "/" + name; IwWorldCapture.OnlyOverride = IwJson.S(run, "only");
                        if (!IwWorldCapture.Execute()) code = 1;
                    }
                    catch (Exception e) { Debug.LogError("FTF-BUILD exception in lab " + name + ": " + e); code = 1; }
                    finally { labAreas = null; triedValues = false; foreach (var a in back) a(); }
                    Debug.Log("FTF-BUILD lab run " + name + " done in " + sw.Elapsed.TotalMinutes.ToString("F1", CultureInfo.InvariantCulture) + " min");
                }
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); code = 1; }
            return code;
        }

        /// <summary>Sets one value of the light balance and returns what puts the old one back.</summary>
        static Action LabValue(IwTimeSet ts, string name, string value)
        {
            var f = typeof(IwTimeSet).GetField(name); object owner = ts; if (f == null) { f = typeof(IwWorldConfig).GetField(name); owner = null; }
            if (f == null || f.IsLiteral) throw new ArgumentException("no balance value " + name);
            object old = f.GetValue(owner); var v = value.Split('/').Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray();
            f.SetValue(owner, f.FieldType == typeof(Color) ? new Color(v[0], v[1], v[2]) : (object)v[0]);
            return () => f.SetValue(owner, old);
        }

        static void MakeLab(IwTimeSet ts)
        {
            IwEditorUtil.EnsureFolder(LabDir);
            var scene = EditorSceneManager.OpenScene(IwWorldConfig.ScenePath(ts), OpenSceneMode.Single);
            EditorSceneManager.SaveScene(scene, LabScene(ts)); scene = EditorSceneManager.OpenScene(LabScene(ts), OpenSceneMode.Single);
            Lightmapping.lightingDataAsset = null;                                               // FR-615: the copy still held the light data of the real scene, and the cut below wrote into that file
            CutDown(); EditorSceneManager.SaveScene(scene);
        }

        /// <summary>Takes out of the open copy what stands far from every area (the skyline stays): the Editor needs a third of the memory for it.</summary>
        static void CutDown()
        {
            int gone = 0, all = 0; var roots = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();
            foreach (var root in roots) foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t != null && PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject)) PrefabUtility.UnpackPrefabInstance(t.gameObject, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (r == null) continue; all++; if (r.name == VolumeEnd || IwEditorUtil.PathOf(r.transform).Contains("Backdrop") || InLab(r.bounds, LabView)) continue;
                var c = r.GetComponent<Collider>(); if (c != null) UnityEngine.Object.DestroyImmediate(c);
                var f = r.GetComponent<MeshFilter>(); UnityEngine.Object.DestroyImmediate(r); if (f != null) UnityEngine.Object.DestroyImmediate(f); gone++;
            }
            Debug.Log("FTF-BUILD lab: " + gone + " of " + all + " renderers taken out");
        }

        static bool InLab(Bounds b, float more)
        {
            foreach (var a in labAreas)
            {
                float dx = Mathf.Max(b.min.x - a.x, 0f, a.x - b.max.x), dz = Mathf.Max(b.min.z - a.y, 0f, a.y - b.max.z);
                if (dx * dx + dz * dz < (a.z + more) * (a.z + more)) return true;
            }
            return false;
        }

        /// <summary>Takes everything outside the areas out of the bake: renderers, lamps, probes.</summary>
        static void KeepLab()
        {
            int kept = 0, all = 0, lights = 0;
            foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var flags = GameObjectUtility.GetStaticEditorFlags(mr.gameObject); if ((flags & StaticEditorFlags.ContributeGI) == 0) continue;
                all++;
                bool far = mr.name.Contains("LOD1") || mr.name.Contains("LOD2");
                if (far || !InLab(mr.bounds, 0f)) { GameObjectUtility.SetStaticEditorFlags(mr.gameObject, flags & ~StaticEditorFlags.ContributeGI); if (mr.receiveGI == ReceiveGI.Lightmaps) mr.receiveGI = ReceiveGI.LightProbes; continue; }
                kept++;
                if (mr.receiveGI == ReceiveGI.Lightmaps && Mathf.Max(mr.bounds.size.x, mr.bounds.size.z) > LabWide) mr.scaleInLightmap *= 0.15f;
            }
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                if (l.type != LightType.Directional && !InLab(new Bounds(l.transform.position, Vector3.one * 0.1f), LabLightReach)) { l.enabled = false; lights++; }
            int probes = 0;
            foreach (var g in UnityEngine.Object.FindObjectsByType<LightProbeGroup>(FindObjectsSortMode.None))
            {
                g.probePositions = g.probePositions.Where(p => InLab(new Bounds(g.transform.TransformPoint(p), Vector3.one * 0.1f), 6f)).ToArray();
                probes += g.probePositions.Length; if (g.probePositions.Length == 0) UnityEngine.Object.DestroyImmediate(g.gameObject);
            }
            foreach (var p in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None)) if (!InLab(p.bounds, 0f)) p.enabled = false;
            Debug.Log("FTF-BUILD lab: " + kept + " of " + all + " renderers in the bake, " + lights + " lamps outside switched off, " + probes + " light probes");
        }
    }
}
