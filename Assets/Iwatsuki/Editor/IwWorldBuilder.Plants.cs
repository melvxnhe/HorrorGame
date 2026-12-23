// IwWorldBuilder.Plants.cs  -  light of the plants that are modelled into the world chunks (graphics loop GR-5; DECISIONS FR-191).
// The trees of the mound and the weeds are thousands of small cards. As lightmapped surfaces every card had a few texels of its own (noise, dark
// rims, and half of the lightmap pages of these chunks went into leaves). They now take light probes like the trees of the kit, but one probe value
// for a 60 m cell would be flat: a LightProbeProxyVolume per cell interpolates the probes on a grid of about 2 m, so weeds are bright under a lamp
// and dark between two, and a crown is brighter on the side of the lamp. Shadow and occlusion flags are not touched.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>Chunks that consist of leaf cards.</summary>
        static readonly string[] PlantChunks = { "Nature_MoundTrees", "Nature_Weeds", "Nature_WeedsVerge", "Nature_WeedsBorder" };

        /// <summary>The shrine on the mound (FR-340): `Nature_Shrine` is lightmapped, `Nature_Shrine_detail` (rope, paper, lattice, twigs) has probes.</summary>
        const string ShrineChunk = "Nature_Shrine", ShrineDetail = "Nature_Shrine_detail", ShrineProbeGroup = "ShrineProbes";

        /// <summary>Probe light for one chunk instance, if it is a plant chunk. Called for every chunk by BuildChunks.</summary>
        static void SetPlantLight(string chunk, GameObject inst)
        {
            bool shrine = chunk == ShrineChunk;
            if (!shrine && Array.IndexOf(PlantChunks, chunk) < 0) return;
            foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (shrine && !r.name.StartsWith(ShrineDetail, StringComparison.Ordinal)) continue;
                if (IsFarPart(r.name))                                                   // the far version (IwWorldBuilder.Far.cs) reads the volume of the near one
                {
                    r.lightProbeUsage = LightProbeUsage.UseProxyVolume; r.lightProbeProxyVolumeOverride = r.transform.parent.gameObject; Record(r); continue;
                }
                r.receiveGI = ReceiveGI.LightProbes;                                     // still ContributeGI: it shades the ground in the bake
                if (shrine)                                                              // the light of the paper lantern (lamp_g2_shrine_hall) sits inside its paper, which the baker takes for a wall: with it in the bake the hall stayed dark
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & ~StaticEditorFlags.ContributeGI);
                r.lightProbeUsage = LightProbeUsage.UseProxyVolume;
                var v = r.GetComponent<LightProbeProxyVolume>();
                if (v == null) v = r.gameObject.AddComponent<LightProbeProxyVolume>();   // no "??": Unity fake-null
                v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld;
                v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
                int n = chunk == "Nature_MoundTrees" ? 16 : 32;                          // 1.9 m either way: the trees' cells are 30 m wide, the weeds' 60 m (FR-236)
                int up = chunk == "Nature_MoundTrees" ? 8 : 4;                           // wood on the mound: 20 m from the foot to the tops, the lanterns light the lowest 3
                if (shrine) { n = 16; up = 16; }                                         // 12 m of steps and hall with lamps between them: under a metre
                v.gridResolutionX = n; v.gridResolutionY = up; v.gridResolutionZ = n;
                if (chunk.StartsWith("Nature_Weeds", StringComparison.Ordinal)) LiftVolume(r, v, 0.15f, 2.55f);
                v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter;
                v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;             // nothing per frame: probes do not change
                Record(r); Record(v);
            }
        }

        /// <summary>The volume of the weeds samples at 0.45, 1.05, 1.65 and 2.25 m, whatever the height of the mesh (FR-342). Fitted to the mesh, the volume of
        /// knee-high weeds lay below 0.4 m, where the only probes are a few beside props, 0.1 m over the ground and many metres apart: the value between two
        /// of them knows nothing of the lamp above, and grass in the brightest pool of light was black. The town is flat here (the mound has its own chunk);
        /// what is lower than the box takes its lowest layer.</summary>
        static void LiftVolume(MeshRenderer r, LightProbeProxyVolume v, float from, float to)
        {
            var b = r.bounds; b.SetMinMax(new Vector3(b.min.x - 0.1f, from, b.min.z - 0.1f), new Vector3(b.max.x + 0.1f, to, b.max.z + 0.1f));
            var t = r.transform; var local = new Bounds(t.InverseTransformPoint(b.center), Vector3.zero);
            for (int i = 0; i < 8; i++) local.Encapsulate(t.InverseTransformPoint(new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z)));
            v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.Custom; v.originCustom = local.center; v.sizeCustom = local.size;
        }

        /// <summary>Probes over the steps, the forecourt and the ground beside them, in a group of its own. The road grid ends at the foot of the mound, so the
        /// rope, the paper and the ferns up there took the light of the lane. Places come from the colliders: every 1.1 m where the shrine or the mound
        /// lies under open air, three heights. Called at the end of PlaceLightProbes, so a relight does it too.</summary>
        static void PlaceShrineProbes(Transform root)
        {
            var old = root.Find(ShrineProbeGroup); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var chunk = chunksRoot != null ? chunksRoot.Find(ShrineChunk) : null; if (chunk == null) return;
            var rs = chunk.GetComponentsInChildren<MeshRenderer>(true); if (rs.Length == 0) return;
            var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
            Physics.SyncTransforms();
            const float step = 1.1f; int nx = Mathf.CeilToInt(b.size.x / step), nz = Mathf.CeilToInt(b.size.z / step);
            var on = new bool[nx + 1, nz + 1]; var ground = new float[nx + 1, nz + 1];
            for (int i = 0; i <= nx; i++)
                for (int k = 0; k <= nz; k++)
                {
                    RaycastHit h; ground[i, k] = float.NaN;
                    if (!Physics.Raycast(new Vector3(b.min.x + i * step, b.max.y + 1f, b.min.z + k * step), Vector3.down, out h, b.size.y + 3f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    ground[i, k] = h.point.y; on[i, k] = h.collider.transform.IsChildOf(chunk) && h.point.y < b.min.y + 5.6f;     // not the roof
                }
            var pts = new System.Collections.Generic.List<Vector3>();
            for (int i = 0; i <= nx; i++)
                for (int k = 0; k <= nz; k++)
                {
                    bool near = false; for (int a = -2; a <= 2 && !near; a++) for (int c = -2; c <= 2 && !near; c++) near = i + a >= 0 && i + a <= nx && k + c >= 0 && k + c <= nz && on[i + a, k + c];
                    if (!near || float.IsNaN(ground[i, k])) continue;
                    foreach (float up in new[] { 0.3f, 1.2f, 2.6f })
                    {
                        var p = new Vector3(b.min.x + i * step, ground[i, k] + up, b.min.z + k * step);
                        if (!Physics.CheckSphere(p, 0.12f, ~0, QueryTriggerInteraction.Ignore)) pts.Add(p);
                    }
                }
            var g = new GameObject(ShrineProbeGroup).AddComponent<LightProbeGroup>(); g.transform.SetParent(root, false); g.probePositions = pts.ToArray();
            Debug.Log("FTF-BUILD shrine probes: " + pts.Count);
        }
    }
}
