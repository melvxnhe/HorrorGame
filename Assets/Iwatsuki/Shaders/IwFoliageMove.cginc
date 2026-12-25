// IwFoliageMove.cginc  -  how a leaf moves (asset quality update, AQ-B2). One place for the pictures that must agree: the colour, depth and shadow passes of IW/Foliage and
// the depth-normals picture of the contact shadows (IwDepthNormals.shader). Included in the CGPROGRAM after UnityCG or UnityPBSLighting.
#ifndef IW_FOLIAGE_MOVE_INCLUDED
#define IW_FOLIAGE_MOVE_INCLUDED

float _Sway, _Flutter, _Give;
float4 _IwWind, _IwPush;                  // Scripts/IwWind.cs; both 0 in the editor and in the capture tool = no movement

// Offset in metres. A gust is a wide wave that travels with the wind (one passes in about 6 s, 25 m wide): a field of grass shows it, a crown leans as
// one body. The branch swings in its own phase, the leaf flutters at about 1.4 Hz and more in a gust.
float3 IwWindOffset (float3 wp, half weight, float phase, float flutterFade, out float f)
{
    float t = _IwWind.w;
    float2 dir = _IwWind.xy;
    float along = dot(wp.xz, dir), across = dot(wp.xz, float2(-dir.y, dir.x));
    float g = sin(along * 0.25 - t * 1.05 + sin(across * 0.13) * 1.7) * 0.5 + 0.5;
    float gust = g * g * 0.95 + 0.05;                                                              // 0.05 .. 1: still air between the breaths
    float ph = dot(wp.xz, float2(0.21, 0.17)) + phase * 6.283;
    float sway = sin(t * 2.1 + ph) * 0.65 + sin(t * 1.27 + ph * 1.9 + 1.3) * 0.35;                 // about 0.33 and 0.2 Hz
    float side = sin(t * 1.7 + ph * 1.3 + 2.1);
    float3 o = float3(dir.x, 0, dir.y) * ((sway * 0.8 + 0.7) * gust) + float3(-dir.y, 0, dir.x) * (side * 0.3 * gust);
    o *= _Sway;
    o.y -= dot(o.xz, o.xz) * 2.0;                                                                  // what leans gets lower
    // single leaves twitch: slots of 4.3 s, shifted per leaf and along the wind; 1 leaf in 10 in still air, 3 of 4 in a breath; 3.0 - 5.6 Hz, gone after 1.5 s
    float leaf = frac(phase * 15.94), slot = t * 0.23 + leaf * 13.0 - along * 0.06, id = floor(slot), q = slot - id;
    float on = step(frac(sin(id * 12.99 + leaf * 78.2) * 43758.5), 0.10 + 0.65 * gust);
    f = sin(t * (19.0 + 16.0 * leaf)) * on * q * 32.6 * exp2(-17.3 * q) * flutterFade;
    o += float3(f * 0.6, f, -f * 0.5) * (_Flutter * 1.6);
    return o * (_IwWind.z * weight);
}

// Low plants lean away from the legs of the player: none beyond 0.75 m, all of _Give at the shin.
float3 IwPushOffset (float3 wp, half weight)
{
    float2 d = wp.xz - _IwPush.xz;
    float r = max(length(d), 0.02), h = wp.y - _IwPush.y;
    float k = saturate(1 - r / 0.75); k *= k * (3 - 2 * k);
    k *= _IwPush.w * weight * saturate(1.6 - h) * step(-0.4, h);
    return float3(d.x / r, -0.55, d.y / r) * (k * _Give);
}

// How much single leaves twitch at this distance: no sub-pixel flutter beyond 24 m.
float IwFlutterFade (float3 wp) { return saturate(1.2 - distance(wp, _WorldSpaceCameraPos) * 0.05); }

// 1 on real geometry, 0 on a card. The generators write u + 1 on geometry; the importer makes u - 1 of it, which fits into 16 bits (Editor/IwPlantMesh.cs). Cards lie in 0 .. 1 with
// their ends, so the borders lie a little outside.
half IwSolid (float u) { return abs(u - 0.5) > 0.5001 ? 1 : 0; }

// normalize() of a vector that may be nothing: 0 stays 0 instead of NaN, which the picture shows as a black pixel (Stop NaN).
float3 IwDir (float3 v) { return v * rsqrt(max(dot(v, v), 1e-20)); }

#endif
