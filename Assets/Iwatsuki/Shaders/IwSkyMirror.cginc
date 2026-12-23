// IwSkyMirror.cginc  -  the sky (and a dark row of houses with a few lit windows) mirrored by glass, car paint and polished metal. Graphics
// loop round 1 (GR-7, ST-8, LI-10; DECISIONS FR-162). The scenes keep reflectionIntensity 0 in the evening and at night (FR-86: anything else
// lifts the blacks of asphalt, plaster and leaves); only the shaders that include this file mirror something. IwSky.cs sets the globals from the
// scene's sky material: a small cube (Tools/world/sky/make_skies.py) with the roughness in its mips. By day the scene's own probes do the work
// and _IwSkyMirror.x is small.
// Occlusion: what is mirrored in a place without light would be dark as well, so the strength follows the baked light on the surface
// (lightmap or probes). A car under a carport or a pane in a narrow gap stays black.
#ifndef IW_SKY_MIRROR_INCLUDED
#define IW_SKY_MIRROR_INCLUDED
#include "UnityPBSLighting.cginc"

UNITY_DECLARE_TEXCUBE(_IwSkyCube);
half4 _IwSkyMirror;      // x strength (0 = no sky set), y baked light (Gamma luma) at which the mirror is at full strength, z mip count - 1, w 1 = the sky of the night
float4 _IwSkyTurn;       // x sin, y cos of the turn of the sky in this scene (the rail scenes are not laid out to the north)

half _MirrorFront, _MirrorEdge, _MirrorPower;

inline half3 IwSkyTexel(half3 dir, half smoothness)
{
    dir.xz = half2(dir.x * _IwSkyTurn.y - dir.z * _IwSkyTurn.x, dir.x * _IwSkyTurn.x + dir.z * _IwSkyTurn.y);
    half r = 1 - smoothness;
    return UNITY_SAMPLE_TEXCUBE_LOD(_IwSkyCube, dir, r * (1.7 - 0.7 * r) * _IwSkyMirror.z).rgb;
}

// share of the mirror at this angle: _MirrorFront head on, _MirrorEdge along the surface
inline half IwMirrorShare(half nv) { return _MirrorFront + (_MirrorEdge - _MirrorFront) * pow(1 - nv, _MirrorPower); }

inline half IwMirrorOcclusion(half3 baked) { return saturate(dot(baked, half3(0.299, 0.587, 0.114)) / max(_IwSkyMirror.y, 1e-3)); }

// Standard lighting plus the mirror (first pass only)
struct SurfaceOutputIwMirror
{
    fixed3 Albedo; float3 Normal; half3 Emission; half Metallic; half Smoothness; half Occlusion; fixed Alpha;
    half Mirror;         // 0-1: how much of the mirror this texel has (frames, dirt, curtains against the pane)
};

inline SurfaceOutputStandard IwStd(SurfaceOutputIwMirror s)
{
    SurfaceOutputStandard o;
    o.Albedo = s.Albedo; o.Normal = s.Normal; o.Emission = s.Emission; o.Metallic = s.Metallic; o.Smoothness = s.Smoothness; o.Occlusion = s.Occlusion; o.Alpha = s.Alpha;
    return o;
}

inline half4 LightingIwMirror(SurfaceOutputIwMirror s, half3 viewDir, UnityGI gi)
{
    half4 c = LightingStandard(IwStd(s), viewDir, gi);
#ifdef UNITY_PASS_FORWARDBASE
    half nv = saturate(dot(s.Normal, viewDir));
    half3 r = reflect(-viewDir, s.Normal);
    half share = IwMirrorShare(nv) * s.Mirror;
    half3 m = IwSkyTexel(r, s.Smoothness) * (_IwSkyMirror.x * IwMirrorOcclusion(gi.indirect.diffuse));
    #ifdef IW_METAL
    m *= s.Albedo;                                                   // metal colours what it mirrors
    #endif
    #if !defined(LIGHTMAP_ON) && defined(IW_LAMP_STREAK)
    // the nearest baked lamps as one broad highlight: the main direction of the light probes (cars, bicycles)
    half3 domi = unity_SHAr.xyz * 0.3 + unity_SHAg.xyz * 0.59 + unity_SHAb.xyz * 0.11;
    half3 around = half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w);
    half len = length(domi);
    domi /= max(len, 1e-4);
    m += around * (pow(saturate(dot(r, domi)), 28) * saturate(len * 6) * _LampStreak);
    #endif
    #ifdef _ALPHAPREMULTIPLY_ON
    c.a = 1 - (1 - c.a) * (1 - share);
    #endif
    c.rgb = c.rgb * (1 - share * 0.5) + m * share;
    #if !defined(LIGHTMAP_ON) && defined(IW_LAMP_LINE)                // IwPaint only, together with IW_LAMP_STREAK
    // the row of street lamps drawn along shoulder and roof edge (FR-465): a line where the surface mirrors the height of the lamps, the longer the row the
    // less the bearing matters; not on lying surfaces (bonnet, roof), and little of it by day (the mirror's strength)
    half up = r.y - clamp(domi.y, 0.1, 0.45); up *= up;
    half edge = (exp(-70 * up) + 0.2 * exp(-7 * up)) * (1 - s.Normal.y * s.Normal.y) * saturate(0.55 + 0.45 * dot(normalize(r.xz + 1e-3), normalize(domi.xz + 1e-3)));
    c.rgb += around * (edge * _LampLine * len / max(dot(around, half3(0.299, 0.587, 0.114)), 1e-3) * saturate(_IwSkyMirror.x * 0.5) * (0.3 + share) * s.Mirror);
    #endif
#endif
    return c;
}

inline void LightingIwMirror_GI(SurfaceOutputIwMirror s, UnityGIInput data, inout UnityGI gi) { LightingStandard_GI(IwStd(s), data, gi); }
#endif
