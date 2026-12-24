// IwWorldBakeLights.cs  -  how the light baker sees the street lamps (graphics loop r2, P1; DECISIONS FR-291). For a scene of the built-in pipeline the
// Editor hands spot lights over with the falloff table of the realtime light, which knows no inner angle: a lamp was a disc of even light with a rim one
// could draw round. Through the public hook of the light baker the cones of the street lamps go in with their inner angle and a smooth fall to the outer
// one, as a lamp with a diffuser lights a road. Everything else (rooms, windows, stations) is handed over exactly as Unity does it.
using Unity.Collections;
using UnityEngine;
using UnityEngine.Experimental.GlobalIllumination;
using UnityEngine.Rendering;
using Baker = UnityEngine.Experimental.GlobalIllumination.Lightmapping;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>A street lamp's cone: the lights straight under Lighting/Lamps, and the second cone of a lamp (FR-702) below it.</summary>
        static bool SoftCone(Light l) { var p = l.transform.parent; if (p != null && l.name == ThrowName) p = p.parent; return l.type == UnityEngine.LightType.Spot && p != null && p.name == LampsRootName && p.parent != null && p.parent.name == LightsRootName; }

        static void HandOver(Light[] lights, NativeArray<LightDataGI> data)
        {
            for (int i = 0; i < lights.Length; i++)
            {
                var l = lights[i]; var d = new LightDataGI(); Cookie cookie; LightmapperUtils.Extract(l, out cookie);
                switch (l.type)
                {
                    case UnityEngine.LightType.Directional: { var x = new DirectionalLight(); LightmapperUtils.Extract(l, ref x); d.Init(ref x, ref cookie); break; }
                    case UnityEngine.LightType.Point: { var x = new PointLight(); LightmapperUtils.Extract(l, ref x); d.Init(ref x, ref cookie); break; }
                    case UnityEngine.LightType.Spot:
                    {
                        var x = new SpotLight(); LightmapperUtils.Extract(l, ref x);
                        if (SoftCone(l)) { x.angularFalloff = AngularFalloffType.AnalyticAndInnerAngle; x.innerConeAngle = l.innerSpotAngle * Mathf.Deg2Rad; cookie = Cookie.Defaults(); }      // without LampCookie: this cone is already soft
                        d.Init(ref x, ref cookie); break;
                    }
                    case UnityEngine.LightType.Rectangle: { var x = new RectangleLight(); LightmapperUtils.Extract(l, ref x); d.Init(ref x, ref cookie); break; }
                    case UnityEngine.LightType.Disc: { var x = new DiscLight(); LightmapperUtils.Extract(l, ref x); d.Init(ref x, ref cookie); break; }
                    default: d.InitNoBake(l.GetEntityId()); break;
                }
                data[i] = d;
            }
        }
    }
}
