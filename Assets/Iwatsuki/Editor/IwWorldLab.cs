// IwWorldLab.cs  -  the light of a few places of the town in some minutes (graphics loop r2, P1). A bake of the whole town takes 4 minutes quick and
// 11 to 20 in full, needs 6 GB, and most of what it computes is not in the picture. The lab is a copy of the built scene cut down to some places;
// a run places lamps, sources, probes and ground effects again (IwWorldRelight.cs), lets only what stands in the named areas take part in the bake,
// bakes at the real density with few samples and takes pictures. The scenes themselves are not touched; Scenes/Lab is never committed.
//   1. Iwatsuki.EditorTools.IwWorldBuilder.LabMakeBatch -iwLab "x,z,r;x,z,r"       the cut-down copies of the evening and the night (one run, no bake)
//   2. Iwatsuki.EditorTools.IwWorldBuilder.LabBatch -iwScene Evening|Night -iwLab "x,z,r;x,z,r" [-iwBalance ...] + the arguments of IwWorldCapture
//          -iwLabKeep: no bake, only the pictures of the run before (another sky, another material)
// What lies outside the areas has no baked light in these pictures (it stands in the light of the probes): judge the areas only, never a walk mean.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        const string LabDir = IwWorldConfig.SceneDir + "/Lab";
        static string LabScene(IwTimeSet ts) { return LabDir + "/IwLab_" + ts.name + ".unity"; }
        const float LabView = 95f;                                            // what stands this far outside the areas stays in the copy as the picture's background
        const float LabLightReach = 14f, LabWide = 70f;                       // lamps this far outside an area still shine into it; wider renderers (backdrop, cells) get few texels
        static List<Vector3> labAreas;                                        // x, z, radius; null = no lab

        static List<Vector3> LabArg() { return (CmdArg("-iwLab") ?? "").Split(';').Select(a => a.Split(',').Select(v => float.Parse(v, CultureInfo.InvariantCulture)).ToArray()).Select(v => new Vector3(v[0], v[1], v[2])).ToList(); }

        public static void LabMakeBatch()
        {
            int code = 1;
            try
            {
                labAreas = LabArg(); AssetDatabase.DeleteAsset(LabDir); IwEditorUtil.EnsureFolder(LabDir);
                foreach (var ts in new[] { IwWorldConfig.Evening, IwWorldConfig.Night })
                {
                    var scene = EditorSceneManager.OpenScene(IwWorldConfig.ScenePath(ts), OpenSceneMode.Single);
                    EditorSceneManager.SaveScene(scene, LabScene(ts)); scene = EditorSceneManager.OpenScene(LabScene(ts), OpenSceneMode.Single);
                    CutDown(); EditorSceneManager.SaveScene(scene);
                }
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            finally { labAreas = null; }
            EditorApplication.Exit(code);
        }

        public static void LabBatch()
        {
            ResetGeneratedAssetFlags(); var at = (CmdArg("-iwScene") ?? "Evening") == "Night" ? IwWorldConfig.Night : IwWorldConfig.Evening;
            try
            {
                if (!CmdFlag("-iwLabKeep")) { labAreas = LabArg(); if (!RelightArgs()) Debug.LogError("FTF-BUILD lab: not clean, pictures are taken all the same"); }
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            finally { labAreas = null; }
            IwWorldCapture.SceneOverride = LabScene(at);
            IwWorldCapture.CaptureBatch();                                    // exits the Editor
        }

        /// <summary>Takes out of the open copy what stands far from every area (the skyline stays): the Editor needs a third of the memory for it.</summary>
        static void CutDown()
        {
            int gone = 0, all = 0; var roots = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();
            foreach (var root in roots) foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t != null && PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject)) PrefabUtility.UnpackPrefabInstance(t.gameObject, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (r == null) continue; all++; if (IwEditorUtil.PathOf(r.transform).Contains("Backdrop") || InLab(r.bounds, LabView)) continue;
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
