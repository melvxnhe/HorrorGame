// IwPlantBuildStep.cs  -  what the plants of a player have more than those of a scene file (asset quality update, plants).
//   soft changes   every LODGroup of a plant changes from one level to the next in half a second, leaf after leaf: IW/Foliage takes the number of the leaf (vertex colour A) as the
//                  threshold, no dither pattern (report 10.11). LODGroup.animateCrossFading, by time and not by distance: a band of distance (fadeTransitionWidth) leaves a plant that
//                  happens to stand in it half changed while the player stands still, and draws both levels there all the time. The Standard shader (bark, pots) has no such change:
//                  it draws both levels for that half second.
//                  Also in play mode of the Editor. Not in a scene file: a picture taken by a batch jumps from view to view within one frame and would show the level of
//                  the view before.
//   casters        a near mesh of more than CasterFrom triangles casts none itself: the mesh of the next level does it for it, shadows only (each lamp with shadows draws it six
//                  times, the sun up to four times). Same outline (BRIEF.md: the levels of a piece have one silhouette), and the shadow on the ground does not change when the level
//                  does. Only in a player: a renderer without shadow casting would be left out of the shadows of the next light bake.
//   small corners  a mesh with small corners (IwPlantMesh.cs) leaves the static batches of every scene, also of the stations, which place kit pieces by their own rules: what the batcher
//                  makes of signed bytes is not written anywhere. Also in play mode, where Unity batches too.
// IwPlantStage -iwPlayer does the second one in the open scene, to compare pictures.
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    [BuildCallbackVersion(2)]
    public sealed class IwPlantBuildStep : IProcessSceneWithReport
    {
        public const string Suffix = "_caster";                                                   // not IwShadowMerge.Suffix: its records count those
        public const int CasterFrom = 3000;
        public int callbackOrder { get { return 5; } }                                            // after IwShadowMerge (0); static batching comes after all of them

        /// <summary>report is null when the Editor enters play mode.</summary>
        public void OnProcessScene(Scene scene, BuildReport report)
        {
            int loose = Unbatch(scene); if (loose > 0) Debug.Log("FTF-BUILD plants of " + scene.name + ": " + loose + " renderers with small corners taken out of the static batches");
            var world = scene.GetRootGameObjects().FirstOrDefault(g => g.name == IwWorldBuilder.WorldRootName); if (world == null) return;
            int soft = Soften(world.transform), saved; int casters = report != null ? Casters(world.transform, out saved) : (saved = 0);
            if (soft > 0) Debug.Log("FTF-BUILD plants of " + scene.name + ": " + soft + " groups fade between their levels, " + casters + " simple casters for near meshes, " + saved + " triangles less in each shadow map that holds them all");
        }

        /// <summary>Takes the plants with small corners out of the static batches. Those of the town are out already (IwWorldBuilder.PlantLods.cs).</summary>
        public static int Unbatch(Scene scene)
        {
            int n = 0;
            foreach (var r in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true)))
            {
                var f = GameObjectUtility.GetStaticEditorFlags(r.gameObject); if ((f & StaticEditorFlags.BatchingStatic) == 0 || !IwPlantMesh.Is(r)) continue;
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, f & ~StaticEditorFlags.BatchingStatic); n++;
            }
            return n;
        }

        public static int Soften(Transform world)
        {
            var all = IwWorldBuilder.PlantGroups(world); foreach (var g in all) { g.fadeMode = LODFadeMode.CrossFade; g.animateCrossFading = true; } return all.Count;
        }

        /// <summary>Returns the number of casters made.</summary>
        public static int Casters(Transform world, out int saved)
        {
            int made = 0; saved = 0;
            foreach (var g in IwWorldBuilder.PlantGroups(world))
            {
                var l = g.GetLODs(); if (l.Length < 2 || l[0].renderers.Any(r => r != null && r.name.EndsWith(Suffix, System.StringComparison.Ordinal))) continue;
                var near = l[0].renderers.OfType<MeshRenderer>().Where(r => r.shadowCastingMode == ShadowCastingMode.On).ToArray(); var next = l[1].renderers.OfType<MeshRenderer>().ToArray();
                int full = IwWorldBuilder.Triangles(near), simple = IwWorldBuilder.Triangles(next);
                if (full <= CasterFrom || simple * 2 > full || next.Length == 0 || next.Any(r => r.shadowCastingMode != ShadowCastingMode.On)) continue;
                var casters = new List<Renderer>();
                foreach (var r in next)
                {
                    var go = new GameObject(r.name + Suffix) { layer = r.gameObject.layer }; var t = go.transform; t.SetParent(r.transform.parent, false);
                    t.localPosition = r.transform.localPosition; t.localRotation = r.transform.localRotation; t.localScale = r.transform.localScale;
                    go.AddComponent<MeshFilter>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh;
                    var o = go.AddComponent<MeshRenderer>(); o.sharedMaterials = r.sharedMaterials; o.shadowCastingMode = ShadowCastingMode.ShadowsOnly; o.receiveShadows = false;
                    o.lightProbeUsage = LightProbeUsage.Off; o.reflectionProbeUsage = ReflectionProbeUsage.Off; o.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                    GameObjectUtility.SetStaticEditorFlags(go, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & (StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic));
                    casters.Add(o); made++;
                }
                foreach (var r in near) r.shadowCastingMode = ShadowCastingMode.Off;
                l[0].renderers = l[0].renderers.Concat(casters).ToArray(); g.SetLODs(l); saved += full - simple;
            }
            return made;
        }
    }
}
