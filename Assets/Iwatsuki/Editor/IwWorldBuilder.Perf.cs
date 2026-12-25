// IwWorldBuilder.Perf.cs  -  what the renderer may skip (phase FR, findings 12-3, 12-4, 12-7, 12-11; DECISIONS FR-83..FR-86):
//   flat chunks (road paint, decals, gratings) cast no shadow; small kit pieces without LODs sit on the layer SmallProp (IwDrawDistance);
//   every static renderer can be occluded, the opaque parts of houses, walls, café and mound occlude (FR-270); no reflection probes where their intensity is 0.
// Build() sets all of it in new scenes and prefabs. Existing scenes and prefabs get it from PatchPerfBatch: that keeps every object ID and so
// the light bake (a rebuild would lose it). OcclusionBatch computes the occlusion data of the three town scenes: run it last, after the bakes
// and after PatchPerfBatch; a rebuilt scene has none (IwWorldValidate FAILs then).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public static void PatchPerfBatch() { RunBatch(PatchPerf); }
        public static void OcclusionBatch() { RunBatch(Occlusion); }

        // ------------------------------------------------------------------ rules (used by Build, the patch and IwWorldValidate)

        /// <summary>A chunk renderer that lies flat on the ground and casts no shadow (IwWorldConfig.FlatTokens).</summary>
        public static bool IsFlat(string chunk, string renderer)
        {
            return IwEditorUtil.NameHasAny(chunk, IwWorldConfig.FlatTokens) || IwEditorUtil.NameHasAny(renderer, IwWorldConfig.FlatTokens) || IsFrontPart(renderer) ||
                   renderer.StartsWith(IwWorldConfig.FlatRoadPrefix, StringComparison.Ordinal) && renderer.IndexOf(IwWorldConfig.FlatRoadToken, StringComparison.Ordinal) >= 0;
        }

        /// <summary>May this chunk renderer hide what is behind it? Only buildings and walls whose materials are all opaque: one merged mesh with a
        /// chain-link fence or a window pane in it would hide the street behind the fence.</summary>
        static bool IsOccluder(string chunk, Renderer r)
        {
            if (!IwWorldConfig.OccluderPrefixes.Any(p => chunk.StartsWith(p, StringComparison.Ordinal))) return false;
            var mats = r.sharedMaterials;
            if (mats.Length == 0) return false;
            return mats.All(IsOpaque);
        }
        internal static bool IsOpaque(Material m) { return m != null && m.renderQueue < (int)RenderQueue.AlphaTest && m.GetTag("RenderType", false, "Opaque") == "Opaque"; }

        /// <summary>Shadow and occlusion flags of one chunk instance. Returns whether anything changed.</summary>
        static bool SetChunkPerf(string chunk, GameObject inst)
        {
            bool changed = false;
            foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (r == null || IsFarPart(r.name)) continue;                             // made from the others: SetFar
                var cast = IsFlat(chunk, r.name) ? ShadowCastingMode.Off : ShadowCastingMode.On;
                if (r.shadowCastingMode != cast) { r.shadowCastingMode = cast; Record(r); changed = true; }
                if (SetFrontLight(r)) { Record(r); changed = true; }
                var old = GameObjectUtility.GetStaticEditorFlags(r.gameObject);
                var now = (old | StaticEditorFlags.OccludeeStatic) & ~StaticEditorFlags.OccluderStatic;
                if (IsOccluder(chunk, r) && !IsLowLevel(r.name)) now |= StaticEditorFlags.OccluderStatic;
                if (now != old) { GameObjectUtility.SetStaticEditorFlags(r.gameObject, now); Record(r.gameObject); changed = true; }
                if (LodLevel(r.name) >= 0) continue;                                      // SetChunkLods ends it
                if (EndsNear.Any(p => r.name.StartsWith(p, StringComparison.Ordinal))) changed |= EndAt(r.gameObject, EndsNearMetres);
                changed |= SetFar(r);                                                     // IwWorldBuilder.Far.cs
            }
            return changed | SetChunkLods(chunk, inst);                                   // IwWorldBuilder.Lods.cs
        }

        /// <summary>Cells of thin pieces on the ground (edges, strips, contact shadows): beyond this distance from the middle of a cell they are less than
        /// a third of a pixel deep, or faded out (IwContactShadow.shader). One LODGroup with one level ends them there (FR-234).</summary>
        const float EndsNearMetres = 110f, ContactEndMetres = 95f;
        static readonly string[] EndsNear = { "Streets_Edges", "Streets_Ground_Lots_strip", "Nature_WeedsLow" };      // knee-high tufts: 3 pixels at 110 m (FR-342)

        static bool EndAt(GameObject go, float metres)
        {
            var g = go.GetComponent<LODGroup>(); bool fresh = g == null;
            if (fresh) g = go.AddComponent<LODGroup>();
            var r = new Renderer[] { go.GetComponent<MeshRenderer>() };
            if (fresh) { g.SetLODs(new[] { new LOD(0.5f, r) }); g.RecalculateBounds(); }
            float h = HeightAt(g, metres);
            if (!fresh && Mathf.Abs(g.GetLODs()[0].screenRelativeTransitionHeight - h) < 0.001f) return false;
            g.SetLODs(new[] { new LOD(h, r) }); Record(g); return true;
        }

        /// <summary>Chunks and kit models are FBX instances: a changed value has to become an override of the instance, or the save drops it.</summary>
        static void Record(UnityEngine.Object o)
        {
            EditorUtility.SetDirty(o);
            if (PrefabUtility.IsPartOfPrefabInstance(o)) PrefabUtility.RecordPrefabInstancePropertyModifications(o);
        }

        /// <summary>Bounds of the meshes below `root` in root space, from the mesh assets: the same for a prefab asset, its contents and an instance.</summary>
        static Bounds MeshBounds(GameObject root)
        {
            var b = new Bounds(); bool any = false;
            var toRoot = root.transform.worldToLocalMatrix;
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
            {
                if (mf.sharedMesh == null) continue;
                var m = toRoot * mf.transform.localToWorldMatrix;
                foreach (var c in Corners(mf.sharedMesh.bounds))
                {
                    var p = m.MultiplyPoint3x4(c);
                    if (!any) { b = new Bounds(p, Vector3.zero); any = true; } else b.Encapsulate(p);
                }
            }
            return b;
        }

        /// <summary>The layer of a kit piece's renderers (IwDrawDistance): LowProp for what is under IwWorldConfig.LowPropHeight, SmallProp for what is under
        /// SmallPropMaxSize (plants: high, whatever they cover), else 0. A piece with a LODGroup ends by itself, and one that glows (a vending machine or an entrance lamp)
        /// stays visible down the whole street.</summary>
        public static int KitLayer(GameObject root)
        {
            var b = MeshBounds(root).size; float wide = Mathf.Max(b.x, b.z);
            bool plant = root.name.StartsWith("Tree_", StringComparison.Ordinal);
            if (b.sqrMagnitude < 1e-6f || b.y >= IwWorldConfig.SmallPropMaxSize || wide >= (plant || b.y < IwWorldConfig.LowPropHeight ? IwWorldConfig.SmallPropMaxWidth : IwWorldConfig.SmallPropMaxSize)) return 0;
            if (root.GetComponentInChildren<LODGroup>(true) != null) return 0;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                foreach (var m in r.sharedMaterials)
                    if (m != null && (m.IsKeywordEnabled("_EMISSION") || AssetDatabase.LoadAssetAtPath<Material>(IwMaterialBuilder.MaterialPath(IwMaterialBuilder.CleanName(m.name) + "_Night")) != null)) return 0;
            return b.y < IwWorldConfig.LowPropHeight ? IwDrawDistance.LowPropLayer : IwDrawDistance.SmallPropLayer;
        }

        /// <summary>Puts the renderers of a kit prefab on the right layer; objects with a collider stay on Default, so walking and the
        /// interaction ray see no difference. Returns whether anything changed.</summary>
        static bool SetKitLayer(GameObject root)
        {
            int layer = KitLayer(root);
            bool changed = false;
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                int l = r.GetComponent<Collider>() != null ? 0 : layer;
                if (r.gameObject.layer != l) { r.gameObject.layer = l; Record(r.gameObject); changed = true; }
            }
            return changed;
        }

        // ------------------------------------------------------------------ patch of existing prefabs and scenes (object IDs and bake kept)

        static bool PatchPerf()
        {
            var res = new Result();
            Check(res, "layer " + IwDrawDistance.SmallPropLayer + " = " + IwDrawDistance.SmallPropLayerName, LayerMask.LayerToName(IwDrawDistance.SmallPropLayer) == IwDrawDistance.SmallPropLayerName, LayerMask.LayerToName(IwDrawDistance.SmallPropLayer));
            Check(res, "layer " + IwDrawDistance.LowPropLayer + " = " + IwDrawDistance.LowPropLayerName, LayerMask.LayerToName(IwDrawDistance.LowPropLayer) == IwDrawDistance.LowPropLayerName, LayerMask.LayerToName(IwDrawDistance.LowPropLayer));
            int prefabs = 0, small = 0, low = 0;
            foreach (var path in KitPrefabFiles())
            {
                var root = PrefabUtility.LoadPrefabContents(path);
                try
                {
                    int layer = KitLayer(root); if (layer == IwDrawDistance.SmallPropLayer) small++; else if (layer == IwDrawDistance.LowPropLayer) low++;
                    bool changed = SetKitLayer(root);
                    foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    {
                        var old = GameObjectUtility.GetStaticEditorFlags(t.gameObject);
                        if (old == 0 || (old & StaticEditorFlags.OccludeeStatic) != 0) continue;
                        GameObjectUtility.SetStaticEditorFlags(t.gameObject, old | StaticEditorFlags.OccludeeStatic); Record(t.gameObject); changed = true;
                    }
                    if (changed) { PrefabUtility.SaveAsPrefabAsset(root, path); prefabs++; }
                }
                finally { PrefabUtility.UnloadPrefabContents(root); }
            }
            Debug.Log("FTF-BUILD perf patch: " + prefabs + " kit prefabs changed, " + small + " on the layer " + IwDrawDistance.SmallPropLayerName + ", " + low + " on " + IwDrawDistance.LowPropLayerName);
            foreach (var ts in IwWorldConfig.All)
            {
                string path = IwWorldConfig.ScenePath(ts);
                if (!File.Exists(path)) { Check(res, ts.name + " scene exists", false, path); continue; }
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                IwEditorUtil.BindLightingNow();
                int before = IwWorldValidate.UnbakedLights().Count, chunks = 0, probes = 0;
                foreach (Transform chunk in ChunksOf(scene))
                {
                    bool changed = SetChunkPerf(chunk.name, chunk.gameObject);
                    if (chunk.GetComponentsInChildren<MeshRenderer>(true).Any(r => PlantLightProblem(r) != null)) { SetPlantLight(chunk.name, chunk.gameObject); changed = true; }
                    if (changed) chunks++;
                }
                foreach (var g in scene.GetRootGameObjects()) if (g.name == WorldRootName) { Physics.SyncTransforms(); chunks += SetMachineLights(g.transform) + SetTreeLights(g.transform); }     // IwWorldBuilder.Plants.cs
                if (ts.reflectionIntensity <= 0f)
                    foreach (var p in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                        if (p.transform.parent != null && p.transform.parent.name == ProbesRootName && p.transform.root == p.transform.parent && p.intensity <= 0f) { UnityEngine.Object.DestroyImmediate(p.gameObject); probes++; }
                if (chunks + probes > 0) { EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene); }
                IwEditorUtil.BindLightingNow();
                int after = IwWorldValidate.UnbakedLights().Count;
                Check(res, ts.name + " perf patch keeps the bake", after <= before, after + " baked lights / probes without bake output, " + before + " before");
                Debug.Log("FTF-BUILD perf patch " + ts.name + ": " + chunks + " chunks changed, " + probes + " reflection probes with intensity 0 removed");
            }
            AssetDatabase.SaveAssets();
            return res.fails == 0;
        }

        public static IEnumerable<string> KitPrefabFiles()
        {
            return Directory.GetFiles(IwWorldConfig.KitPrefabDir, "*.prefab").Select(p => p.Replace('\\', '/')).OrderBy(p => p, StringComparer.Ordinal);
        }

        /// <summary>World/Chunks of an open world scene (empty when the scene has none).</summary>
        public static IEnumerable<Transform> ChunksOf(UnityEngine.SceneManagement.Scene scene)
        {
            var world = scene.GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName);
            var root = world != null ? world.transform.Find("Chunks") : null;
            return root != null ? root.Cast<Transform>().ToArray() : new Transform[0];
        }

        // ------------------------------------------------------------------ occlusion

        /// <summary>Unity takes only whole renderers as occluders, and most houses have a pane, a fence or a curtain in their mesh: they hid nothing. For the computation
        /// their opaque submeshes stand there as objects of their own; the caller removes them again, the scene never keeps one.</summary>
        static List<GameObject> Solids(UnityEngine.SceneManagement.Scene scene, out int triangles)
        {
            var l = new List<GameObject>(); triangles = 0;
            foreach (var chunk in ChunksOf(scene))
            {
                if (!IwWorldConfig.SolidPrefixes.Any(p => chunk.name.StartsWith(p, StringComparison.Ordinal)) && Array.IndexOf(IwWorldConfig.SolidChunks, chunk.name) < 0) continue;
                foreach (var r in chunk.GetComponentsInChildren<MeshRenderer>())
                {
                    if (!r.enabled || (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.OccluderStatic) != 0 || IsFarPart(r.name) || IsLowLevel(r.name) || IsFrontPart(r.name)) continue;
                    var src = r.GetComponent<MeshFilter>().sharedMesh; var mats = r.sharedMaterials; var ix = new List<int>(); Material solid = null;
                    for (int s = 0; src != null && s < src.subMeshCount && s < mats.Length; s++) if (IsOpaque(mats[s])) { ix.AddRange(src.GetIndices(s)); solid = mats[s]; }
                    if (solid == null) continue;
                    var m = new Mesh { indexFormat = IndexFormat.UInt32 }; m.vertices = src.vertices; m.SetTriangles(ix, 0);
                    var go = new GameObject("Occluder_" + r.name); go.transform.SetParent(r.transform, false);
                    go.AddComponent<MeshFilter>().sharedMesh = m; go.AddComponent<MeshRenderer>().sharedMaterial = solid;
                    GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.OccluderStatic); l.Add(go); triangles += ix.Count / 3;
                }
            }
            return l;
        }

        static bool Occlusion()
        {
            var res = new Result();
            foreach (var ts in IwWorldConfig.All)
            {
                string path = IwWorldConfig.ScenePath(ts);
                if (!File.Exists(path)) { Check(res, ts.name + " scene exists", false, path); continue; }
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                int occluders = 0, occludees = 0;
                foreach (var r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
                {
                    var f = GameObjectUtility.GetStaticEditorFlags(r.gameObject);
                    if ((f & StaticEditorFlags.OccluderStatic) != 0) occluders++;
                    if ((f & StaticEditorFlags.OccludeeStatic) != 0) occludees++;
                }
                Check(res, ts.name + " occluders and occludees in the scene", occluders > 0 && occludees > 0, occluders + " / " + occludees + (occluders == 0 ? " (run PatchPerfBatch first)" : ""));
                StaticOcclusionCulling.smallestOccluder = IwWorldConfig.SmallestOccluder;
                StaticOcclusionCulling.smallestHole = IwWorldConfig.SmallestHole;
                StaticOcclusionCulling.backfaceThreshold = 100f;                   // keep the data for views from the back of a face
                var sw = Stopwatch.StartNew(); int triangles; bool ok;
                var solids = Solids(scene, out triangles);
                try { ok = StaticOcclusionCulling.Compute(); }
                finally { foreach (var g in solids) { UnityEngine.Object.DestroyImmediate(g.GetComponent<MeshFilter>().sharedMesh); UnityEngine.Object.DestroyImmediate(g); } }
                Check(res, ts.name + " opaque parts of mixed meshes as occluders", solids.Count > 50, solids.Count + " with " + triangles + " triangles");
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                AssetDatabase.SaveAssets();
                var data = new FileInfo(Path.ChangeExtension(path, null) + "/OcclusionCullingData.asset");
                // StaticOcclusionCulling.umbraDataSize stays 0 in a batch run, so the written file is judged: an empty result is a few KB, a town about 5 MB of text
                Check(res, ts.name + " occlusion data", ok && data.Exists && data.Length > 500 * 1024, "computed " + ok + ", asset " + (data.Exists ? data.Length / 1024 : 0) + " KB in " + F((float)sw.Elapsed.TotalSeconds) + " s");
            }
            return res.fails == 0;
        }
    }
}
