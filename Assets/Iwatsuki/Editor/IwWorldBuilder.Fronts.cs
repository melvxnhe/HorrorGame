// IwWorldBuilder.Fronts.cs  -  light and shadow of the shop rooms and the roof parts (graphics loop r1, ST-9 / ST-11; DECISIONS FR-201, FR-204).
// Called for every chunk renderer by SetChunkPerf (IwWorldBuilder.Perf.cs), at a build and by PatchPerfBatch.
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>Objects of Tools/world/blender/buildings.py: "&lt;building&gt;_shop_detail" = room and goods behind a shop window, "&lt;chunk&gt;_roofkit_detail" =
        /// aerials, railings and balcony parts of the backdrop.</summary>
        const string ShopRoomSuffix = "_shop_detail", RoofKitSuffix = "_roofkit_detail";
        /// <summary>"&lt;chunk&gt;_glow_decal" = the light of lit windows on the wall round them (window_rims.py, shader Iwatsuki/Window Rim).</summary>
        public const string WindowRimSuffix = "_glow_decal";

        /// <summary>No shadow caster: the rooms carry their light in the vertex colours, the roof parts are rods of 25-40 mm.</summary>
        static bool IsFrontPart(string renderer)
        {
            return renderer.IndexOf(ShopRoomSuffix, StringComparison.Ordinal) >= 0 || renderer.IndexOf(RoofKitSuffix, StringComparison.Ordinal) >= 0;     // also their far versions and cells (IwWorldBuilder.Far.cs)
        }

        /// <summary>No lightmap texels for either, nor for the window rims (they add to what the wall has). The roof kit of a chunk is hundreds of metres long: one light probe from its middle would be chance, so
        /// it takes the ambient colour and the sun. The rooms' shader reads neither. Returns whether anything changed.</summary>
        static bool SetFrontLight(MeshRenderer r)
        {
            bool rim = r.name.EndsWith(WindowRimSuffix, StringComparison.Ordinal), changed = false;
            if (!rim && !IsFrontPart(r.name)) return false;
            var flags = GameObjectUtility.GetStaticEditorFlags(r.gameObject);
            if (rim && (flags & StaticEditorFlags.ContributeGI) != 0)                       // 5 mm before the wall: in a bake it would keep the light off it
            {
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags & ~StaticEditorFlags.ContributeGI); Record(r.gameObject); changed = true;
            }
            if (r.receiveGI != ReceiveGI.LightProbes) { r.receiveGI = ReceiveGI.LightProbes; changed = true; }
            if (r.lightProbeUsage != LightProbeUsage.Off) { r.lightProbeUsage = LightProbeUsage.Off; changed = true; }
            return changed;
        }
    }
}
