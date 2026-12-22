// IwPropPatch.cs  -  the material swaps of Prop_Instances.json on the props of an already built scene (I-C1: two bicycles at the café had no
// colour of their own because the file was older than the layout). A world build does the same in BuildKit; kit props are not lightmap static,
// so nothing has to be baked again. Not named IwWorldBuilder.*: it adds nothing to a built scene, the world stamp (FR-134) stays as it is.
// Entry: Iwatsuki.EditorTools.IwWorldBuilder.PatchPropsBatch
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public static void PatchPropsBatch() { RunBatch(() => IwWorldConfig.All.Select(PatchProps).ToList().All(ok => ok)); }

        static bool PatchProps(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN props patch: scene missing, skipped: " + path); return true; }
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var res = new Result();
            matCache = new Dictionary<string, Material>();
            var before = PropsWithoutSwaps();
            Check(res, "props patch " + ts.name + ": " + WorldRootName + "/Kit present", before != null, scene.name);
            if (before == null) return false;
            var overrides = LoadPropInstances(res);
            foreach (var go in before) SwapMaterials(res, go, overrides[go.name].materials, new HashSet<string>());
            Check(res, "props patch " + ts.name + ": every prop wears its materials", PropsWithoutSwaps().Count == 0,
                  "changed " + before.Count + ": " + string.Join(", ", before.Take(12).Select(g => g.name).ToArray()) + (res.missingMaterials.Count > 0 ? "; no material " + string.Join(", ", res.missingMaterials.ToArray()) : ""));
            if (before.Count > 0)
            {
                EditorSceneManager.MarkSceneDirty(scene);
                Check(res, "props patch " + ts.name + ": saved", EditorSceneManager.SaveScene(scene), path);
            }
            Debug.Log("FTF-BUILD props patch " + ts.name + ": done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        /// <summary>Props of the open scene that still wear a material Prop_Instances.json replaces. Null = no World/Kit in the scene.</summary>
        public static List<GameObject> PropsWithoutSwaps()
        {
            var world = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName);
            var kit = world != null ? world.transform.Find("Kit") : null;
            if (kit == null) return null;
            var overrides = LoadPropInstances(new Result()); var list = new List<GameObject>();
            foreach (Transform t in kit)
            {
                PropOverride ov;
                if (!overrides.TryGetValue(t.name, out ov) || ov.materials.Count == 0) continue;
                if (t.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Any(m => m != null && ov.materials.ContainsKey(IwMaterialBuilder.CleanName(m.name)))) list.Add(t.gameObject);
            }
            return list;
        }
    }
}
