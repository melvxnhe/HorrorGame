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
        static readonly string[] PlantChunks = { "Nature_MoundTrees", "Nature_Weeds", "Nature_WeedsVerge" };

        /// <summary>Probe light for one chunk instance, if it is a plant chunk. Called for every chunk by BuildChunks.</summary>
        static void SetPlantLight(string chunk, GameObject inst)
        {
            if (Array.IndexOf(PlantChunks, chunk) < 0) return;
            foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (IsFarPart(r.name))                                                   // the far version (IwWorldBuilder.Far.cs) reads the volume of the near one
                {
                    r.lightProbeUsage = LightProbeUsage.UseProxyVolume; r.lightProbeProxyVolumeOverride = r.transform.parent.gameObject; Record(r); continue;
                }
                r.receiveGI = ReceiveGI.LightProbes;                                     // still ContributeGI: it shades the ground in the bake
                r.lightProbeUsage = LightProbeUsage.UseProxyVolume;
                var v = r.GetComponent<LightProbeProxyVolume>();
                if (v == null) v = r.gameObject.AddComponent<LightProbeProxyVolume>();   // no "??": Unity fake-null
                v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld;
                v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
                int n = chunk == "Nature_MoundTrees" ? 16 : 32;                          // 1.9 m either way: the trees' cells are 30 m wide, the weeds' 60 m (FR-236)
                v.gridResolutionX = n; v.gridResolutionY = 4; v.gridResolutionZ = n;
                v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter;
                v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;             // nothing per frame: probes do not change
                Record(r); Record(v);
            }
        }
    }
}
