// IwPropPatch.cs  -  the material swaps of Prop_Instances.json on the props of an already built scene (I-C1: two bicycles at the café had no
// colour of their own because the file was older than the layout). A world build does the same in BuildKit; kit props are not lightmap static,
// so nothing has to be baked again. Props that wear a swap of an older file are put right too (FR-252).
// Not named IwWorldBuilder.*: it adds nothing to a built scene, the world stamp (FR-134) stays as it is.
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
            var variants = SwapVariants(overrides);
            foreach (var go in before)
            {
                PropOverride ov; overrides.TryGetValue(go.name, out ov);
                foreach (var r in go.GetComponentsInChildren<Renderer>(true))
                {
                    var wrong = WrongSlots(r, ov, variants); if (wrong.Count == 0) continue;
                    var mats = r.sharedMaterials;
                    foreach (var w in wrong) { var m = RegistryMaterial(w.Value); if (m != null) mats[w.Key] = m; else res.missingMaterials.Add(w.Value); }
                    r.sharedMaterials = mats; Record(r);
                }
            }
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

        /// <summary>Props of the open scene that wear another swap material than Prop_Instances.json gives them: the model's own where the file replaces it, or
        /// one from an older file (FR-252: a banner of another shop). Materials the file never names (night twins) are left alone. Null = no World/Kit in the scene.</summary>
        public static List<GameObject> PropsWithoutSwaps()
        {
            var world = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName);
            var kit = world != null ? world.transform.Find("Kit") : null;
            if (kit == null) return null;
            var overrides = LoadPropInstances(new Result()); var variants = SwapVariants(overrides); var list = new List<GameObject>();
            foreach (Transform t in kit)
            {
                PropOverride ov; overrides.TryGetValue(t.name, out ov);
                if (t.GetComponentsInChildren<Renderer>(true).Any(r => WrongSlots(r, ov, variants).Count > 0)) list.Add(t.gameObject);
            }
            return list;
        }

        /// <summary>Slot material of a model -> every material the file puts there on any prop, and itself.</summary>
        static Dictionary<string, HashSet<string>> SwapVariants(Dictionary<string, PropOverride> overrides)
        {
            var all = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
            foreach (var kv in overrides.Values.SelectMany(o => o.materials))
            {
                HashSet<string> set; if (!all.TryGetValue(kv.Key, out set)) all[kv.Key] = set = new HashSet<string>(StringComparer.Ordinal) { kv.Key };
                set.Add(kv.Value);
            }
            return all;
        }

        /// <summary>Slots of one renderer with the wrong variant -> the name of the right one. What the slot was is read from the kit prefab.</summary>
        static Dictionary<int, string> WrongSlots(Renderer r, PropOverride ov, Dictionary<string, HashSet<string>> variants)
        {
            var wrong = new Dictionary<int, string>(); var source = PrefabUtility.GetCorrespondingObjectFromSource(r);
            var have = r.sharedMaterials; var own = source != null ? source.sharedMaterials : have;
            for (int i = 0; i < have.Length && i < own.Length; i++)
            {
                if (have[i] == null || own[i] == null) continue;
                string slot = IwMaterialBuilder.CleanName(own[i].name), now = IwMaterialBuilder.CleanName(have[i].name), want = null; HashSet<string> known;
                if (!variants.TryGetValue(slot, out known) || !known.Contains(now)) continue;
                if (ov == null || !ov.materials.TryGetValue(slot, out want)) want = slot;
                if (now != want) wrong[i] = want;
            }
            return wrong;
        }
    }
}
