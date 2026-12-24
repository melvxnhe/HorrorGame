// GameAssembler.CafeMirror.cs  -  no thing of the town mirrors the café's lit room (FR-266 for the night, FR-294 for the evening and the day; graphics
// loop r2, P1). A renderer takes every reflection probe whose box its bounds touch, and a cell of the ground or the merged houses of the backdrop
// (338 m wide) reach into the café's three. The probe of the lit room gave all of such an object a warm tint, houses 150 m away too.
//   Evening and night: the town mirrors nothing (IwTimeSet.reflectionIntensity 0), so these things take no probe and look like their neighbours.
//   Day: the town has probes of its own along the walk. A thing with a lightmap is looked up at the nearest of them (an anchor at its place; the
//     anchors are the café's, a relight of the town may build the probes again); one that is lit by light probes would move its light with it: no probe.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        const string CafeTownAnchor = "TownMirror_";

        static ReflectionProbe[] CafeRoomProbes(Transform cafe) { return cafe.GetComponentsInChildren<ReflectionProbe>(true); }

        /// <summary>The café is all under one object: its reflection boxes, with the blend range.</summary>
        static Bounds[] CafeMirrorBoxes(Transform cafe) { return CafeRoomProbes(cafe).Select(p => { var b = p.bounds; b.Expand(p.blendDistance * 2f); return b; }).ToArray(); }

        /// <summary>Fixed things of the town that take the café's reflection pictures.</summary>
        public static List<MeshRenderer> CafeMirroredOutside(Transform cafe)
        {
            var boxes = CafeMirrorBoxes(cafe);
            return UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                .Where(r => r.reflectionProbeUsage != ReflectionProbeUsage.Off && !r.transform.IsChildOf(cafe) && !r.name.StartsWith("Cafe_", StringComparison.Ordinal) &&
                            (r.transform.parent == null || !r.transform.parent.name.StartsWith("Cafe_", StringComparison.Ordinal)) &&
                            GameObjectUtility.AreStaticEditorFlagsSet(r.gameObject, StaticEditorFlags.BatchingStatic) &&
                            boxes.Any(b => r.probeAnchor != null ? b.Contains(r.probeAnchor.position) : b.Intersects(r.bounds)))
                .OrderBy(r => IwEditorUtil.PathOf(r.transform), StringComparer.Ordinal).ToList();
        }

        static void CafeKeepsItsMirror(Ctx c, Transform cafe)
        {
            var outside = CafeMirroredOutside(cafe); var boxes = CafeMirrorBoxes(cafe);
            var town = UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                .Where(p => p.enabled && p.intensity > 0f && !p.transform.IsChildOf(cafe) && !boxes.Any(b => b.Contains(p.transform.position))).OrderBy(p => p.name, StringComparer.Ordinal).ToList();
            var anchors = new Dictionary<ReflectionProbe, Transform>(); int off = 0;
            foreach (var r in outside)
            {
                bool own = town.Count > 0 && (r.receiveGI == ReceiveGI.Lightmaps || r.lightProbeUsage == LightProbeUsage.Off);
                if (own)
                {
                    var p = town.OrderBy(q => r.bounds.SqrDistance(q.transform.position)).ThenBy(q => (r.bounds.center - q.transform.position).sqrMagnitude).First(); Transform a;
                    if (!anchors.TryGetValue(p, out a)) { a = CafeGroup(cafe, CafeTownAnchor + p.name); a.position = p.transform.position; anchors[p] = a; }
                    r.probeAnchor = a;
                }
                else { r.reflectionProbeUsage = ReflectionProbeUsage.Off; off++; }
                if (PrefabUtility.IsPartOfPrefabInstance(r)) PrefabUtility.RecordPrefabInstancePropertyModifications(r);
            }
            c.Check("cafe: nothing outside takes the reflection of the lit room (FR-266, FR-294)", CafeMirroredOutside(cafe).Count == 0, outside.Count + " ground cells and houses changed: " + off + " mirror nothing, " +
                    (outside.Count - off) + " mirror the town from " + anchors.Count + " places" + (outside.Count > 0 ? ": " + string.Join(", ", outside.Take(4).Select(r => r.name).ToArray()) : ""));
        }

        /// <summary>Batch: only this repair in the built town scenes (the assembler does it on every run). Exit 0 when no FAIL line.</summary>
        public static void PatchCafeMirrorBatch()
        {
            int code = 1;
            try { code = PatchCafeMirror() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static bool PatchCafeMirror()
        {
            bool ok = true;
            foreach (var path in ScenePaths.Where(File.Exists))
            {
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                var c = new Ctx { scene = scene, sceneKey = KeyOf(path) };
                c.root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
                var cafe = c.root != null ? c.root.transform.Find(CafeRootName) : null;
                c.Check("cafe mirror patch " + c.sceneKey + ": " + RootName + "/" + CafeRootName + " present", cafe != null, scene.name);
                if (cafe != null) CafeKeepsItsMirror(c, cafe);
                ok &= c.fails == 0 && EditorSceneManager.SaveScene(scene);
            }
            return ok;
        }
    }
}
