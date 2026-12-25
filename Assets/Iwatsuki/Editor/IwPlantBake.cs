// IwPlantBake.cs  -  the light bake of a town scene sees simpler plants (asset quality update, plants).
// The baker would take level 0 of every plant, up to about 8 million triangles for 1,772 plants and the cells of the chunks; it needs 4 to 7 GB for the present half million. What it takes from
// a plant is the shade on ground, walls and probes, and that comes from the outline, which all levels share (BRIEF.md "Meshes"). So while a bake runs
//   a piece of more than BakeWhole triangles in level 0 is replaced by its level 1,
//   a cell of a chunk (Nature_*_near) by its _mid mesh.
// The stand-ins are objects of their own beside the level 0, in no LODGroup: of a group the baker counts level 0 only for the light of its neighbours, so a level 1 with the flag of the bake would
// throw no shade. They take no light (light probes), are in no reflection picture (that flag is off) and are gone before the scene is saved. Of the plants themselves only the flag ContributeGI
// is taken off and put back. After the bake the plants are compared with a note taken before it: a difference is an error and the scene is not saved.
// Called by BakeOpenScene (IwWorldBuilder.Lighting.cs), so by every bake of a town scene, also with -iwBakeQuick (which has taken the low plants out before). -iwBakeWhole = bake with level 0
// as it is, to compare the shade. Not named IwWorldBuilder.*: it adds nothing to a scene, the world stamp (FR-134) stays as it is.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const int BakeWhole = 1500;                                                // triangles of level 0 up to which a plant bakes as it is
        const string StandInSuffix = "_bake";

        /// <summary>Runs `bake` with simple plants. Returns what it returned; false when the plants are not the same afterwards. An exception of the bake goes on after the plants are back.</summary>
        static bool BakeWithSimplePlants(Scene scene, Func<bool> bake)
        {
            var world = scene.GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName); if (world == null || CmdFlag("-iwBakeWhole")) return bake();
            var was = new List<KeyValuePair<GameObject, StaticEditorFlags>>(); var made = new List<GameObject>(); string before = PlantNote(world.transform); bool ok = false;
            try { StandIn(world.transform, was, made); ok = bake(); }
            finally
            {
                foreach (var g in made) if (g != null) UnityEngine.Object.DestroyImmediate(g);
                foreach (var kv in was) if (kv.Key != null) GameObjectUtility.SetStaticEditorFlags(kv.Key, kv.Value);
            }
            if (PlantNote(world.transform) == before)
            {
                if (ok) { Physics.SyncTransforms(); chunksRoot = world.transform.Find("Chunks"); SetTreeLights(world.transform); }             // the new probes say which plants need a volume (IwWorldBuilder.PlantLight.cs); saved with the bake
                return ok;
            }
            Debug.LogError("FTF-BAKE the plants are not as they were before the bake: the scene is not saved, bake again"); return false;
        }

        static void StandIn(Transform world, List<KeyValuePair<GameObject, StaticEditorFlags>> was, List<GameObject> made)
        {
            long full = 0, simple = 0; int pieces = 0, cells = 0;
            foreach (var g in PlantGroups(world))
            {
                var l = g.GetLODs(); if (l.Length < 2) continue; bool cell = IsPlantLevel(g.name);
                var near = l[0].renderers.OfType<MeshRenderer>().Where(r => (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.ContributeGI) != 0).ToArray();
                var next = l[1].renderers.OfType<MeshRenderer>().Where(r => r.GetComponent<MeshFilter>() != null && r.GetComponent<MeshFilter>().sharedMesh != null).ToArray();
                int a = Triangles(near), b = Triangles(next); if (near.Length == 0 || b == 0 || b >= a || !cell && a <= BakeWhole) continue;
                foreach (var r in next)
                {
                    var go = new GameObject(near[0].name + StandInSuffix); made.Add(go); var t = go.transform; t.SetParent(r.transform.parent, false);          // named after level 0
                    t.localPosition = r.transform.localPosition; t.localRotation = r.transform.localRotation; t.localScale = r.transform.localScale;
                    go.AddComponent<MeshFilter>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh; var o = go.AddComponent<MeshRenderer>(); o.sharedMaterials = r.sharedMaterials;
                    o.shadowCastingMode = near[0].shadowCastingMode; o.receiveGI = ReceiveGI.LightProbes; o.lightProbeUsage = LightProbeUsage.BlendProbes; o.reflectionProbeUsage = ReflectionProbeUsage.Off;
                    GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.ContributeGI);
                }
                foreach (var r in near)
                {
                    var f = GameObjectUtility.GetStaticEditorFlags(r.gameObject); was.Add(new KeyValuePair<GameObject, StaticEditorFlags>(r.gameObject, f));
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, f & ~StaticEditorFlags.ContributeGI);
                }
                full += a; simple += b; if (cell) cells++; else pieces++;
            }
            Debug.Log("FTF-BAKE plants: " + pieces + " pieces of more than " + BakeWhole + " triangles and " + cells + " cells of chunks bake with their next level: " + simple / 1000 + " thousand triangles instead of " + full / 1000);
        }

        /// <summary>Everything a bake with stand-ins could leave changed at the plants with levels, as one text: objects below them, flags, meshes, shadows, switches.</summary>
        static string PlantNote(Transform world)
        {
            var s = new StringBuilder();
            foreach (var g in PlantGroups(world))
            {
                var top = g.transform.parent != null ? g.transform.parent : g.transform; s.Append(g.name).Append(' ').Append(top.childCount).Append(' ').Append(g.enabled).Append(' ').Append(g.lodCount).Append('\n');
                foreach (var r in g.GetLODs().SelectMany(x => x.renderers).OfType<MeshRenderer>())
                {
                    var f = r.GetComponent<MeshFilter>();
                    s.Append(r.GetInstanceID()).Append(' ').Append((int)GameObjectUtility.GetStaticEditorFlags(r.gameObject)).Append(' ').Append(f != null && f.sharedMesh != null ? f.sharedMesh.GetInstanceID() : 0).Append(' ').Append((int)r.shadowCastingMode)
                     .Append(' ').Append(r.enabled).Append(' ').Append((int)r.receiveGI).Append(' ').Append(r.transform.parent != null ? r.transform.parent.childCount : 0).Append('\n');
                }
            }
            return s.ToString();
        }
    }
}
