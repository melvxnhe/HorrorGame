// IwAsset.shader  -  things with a texture set of their own (asset quality, phase AQ): baked from a high-poly and painted by Tools/world/blender/assetlib.py.
// Standard metallic lighting plus the mirrored sky (IwSkyMirror.cginc) steered by the pictures instead of one number per material:
//   _MainTex  colour (sRGB; alpha = cut-out)          _BumpMap  normal (OpenGL, MikkTSpace)          _EmissionMap  light of its own
//   _MaskMap  linear: R metallic, G corners (occlusion), B where loose dirt gathers, A smoothness. _Metallic and _Glossiness multiply it (1 = as painted).
// Optional, each behind a keyword of its own, so nobody pays for what he does not use:
//   IW_DETAIL       _DetailMap for the last half metre: R colour, G normal y, B smoothness, A normal x, all around 0.5 (so its mips fade it out with distance)
//   IW_DIRT_WORLD   more dirt where the mask has some, by the place in the world: two cabinets of one kind are not equally dirty. Only for things that stand still
//   IW_TWOSIDED     both sides of a sheet are drawn (set _Cull 0 with it)          _ALPHATEST_ON  holes from the alpha of the colour picture
// Metal: the evening and night scenes have no light from reflection probes (FR-86), so a metal would be black there. It gets the light that falls on the place
// (rough) or the mirrored sky (polished), in its own colour; by day the probes do it. Highlights are widened where the normal turns fast within a pixel
// (Tokuyoshi, Kaplanyan 2019), else thin edges sparkle in the grain. Texture reads: 3, with each option one more, and the sky.
Shader "Iwatsuki/Asset"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Colour picture", 2D) = "white" {}
        [Normal][NoScaleOffset] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal scale", Float) = 1
        [NoScaleOffset] _MaskMap ("Mask (R metal, G corners, B dirt, A smooth)", 2D) = "white" {}
        _Glossiness ("Smoothness x", Range(0, 2)) = 1
        _Metallic ("Metallic x", Range(0, 1)) = 1
        _Ao ("Strength of the corners", Range(0, 1)) = 1
        _EmissionColor ("Emission", Color) = (0, 0, 0)
        [NoScaleOffset] _EmissionMap ("Emission map", 2D) = "white" {}
        _Mirror ("Mirrored sky x", Range(0, 2)) = 1
        _LampStreak ("Highlight of the baked lamps", Range(0, 4)) = 0.6
        [Toggle(IW_DETAIL)] _Detail ("Detail map", Float) = 0
        [NoScaleOffset] _DetailMap ("Detail (R colour, G normal y, B smooth, A normal x)", 2D) = "gray" {}
        _DetailTiling ("Detail repeats per picture", Float) = 16
        _DetailNormal ("Detail normal", Range(0, 2)) = 1
        _DetailSmooth ("Detail smoothness", Range(0, 1)) = 0.35
        _DetailColour ("Detail colour", Range(0, 1)) = 0.2
        [Toggle(IW_DIRT_WORLD)] _DirtWorld ("Dirt by place (things that stand still)", Float) = 0
        [NoScaleOffset] _TownNoise ("Noise", 2D) = "gray" {}
        _DirtColor ("Dirt", Color) = (0.36, 0.33, 0.27, 1)
        _DirtVary ("Most extra dirt", Range(0, 1)) = 0.35
        [Toggle(IW_TWOSIDED)] _TwoSided ("Both sides", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        [HideInInspector] _Cutoff ("", Float) = 0.5
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        Cull [_Cull]
        CGPROGRAM
        #pragma surface surf IwAsset fullforwardshadows nofog nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma multi_compile_instancing
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local IW_DETAIL
        #pragma shader_feature_local IW_DIRT_WORLD
        #pragma shader_feature_local IW_TWOSIDED
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _BumpMap, _MaskMap, _EmissionMap, _DetailMap, _TownNoise;
        fixed4 _Color, _DirtColor; half4 _EmissionColor;
        half _Glossiness, _Metallic, _BumpScale, _Ao, _Mirror, _LampStreak, _DetailNormal, _DetailSmooth, _DetailColour, _DirtVary, _Cutoff;
        float _DetailTiling;

        struct Input { float2 uv_MainTex; float3 worldPos; float facing : VFACE; };

        // ------------------------------------------------------------ light
        inline half IwCalm(half3 n, half smoothness)                                                    // wider highlight where the normal turns within the pixel
        {
            half3 dx = ddx(n), dy = ddy(n);
            half rough = (1 - smoothness) * (1 - smoothness);
            return 1 - sqrt(sqrt(saturate(rough * rough + min(0.318 * (dot(dx, dx) + dot(dy, dy)), 0.18))));
        }

        inline half4 LightingIwAsset(SurfaceOutputIwMirror s, half3 viewDir, UnityGI gi)
        {
            s.Smoothness = IwCalm(s.Normal, s.Smoothness);
            half4 c = LightingStandard(IwStd(s), viewDir, gi);
            #ifdef UNITY_PASS_FORWARDBASE
            half flat1 = 1 - saturate(dot(s.Normal, viewDir)), g = s.Smoothness, flat3 = flat1 * flat1 * flat1;
            half3 r = reflect(-viewDir, s.Normal);
            half3 sky = IwSkyTexel(r, g) * (_IwSkyMirror.x * IwMirrorOcclusion(gi.indirect.diffuse) * s.Occlusion);
            #if !defined(LIGHTMAP_ON)                                                                  // the nearest baked lamps as one broad highlight (as Iwatsuki/Prop), the sharper the smoother
            half3 domi = unity_SHAr.xyz * 0.3 + unity_SHAg.xyz * 0.59 + unity_SHAb.xyz * 0.11;
            half len = length(domi);
            sky += half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w) * (pow(saturate(dot(r, domi / max(len, 1e-4))), 6 + 60 * g * g) * saturate(len * 6) * _LampStreak * s.Occlusion);
            #endif
            half share = lerp(0.008 + 0.06 * g * g, 0.05 + 0.72 * g, flat3 * (1.3 - 0.3 * flat1)) * (1 - s.Metallic) * s.Mirror;       // paint, plastic, stone: as Prop at 0.4, as Paint at 0.75
            c.rgb = c.rgb * (1 - 0.5 * share) + sky * share;
            half3 bare = lerp(gi.indirect.diffuse, sky, saturate(1.3 * g - 0.15)) * lerp(s.Albedo, 1, flat3 * flat1 * g * 0.6);           // metal: see the head
            c.rgb += bare * (s.Metallic * saturate(2 * _IwSkyMirror.x - 1) * s.Mirror);
            #endif
            return c;
        }

        inline void LightingIwAsset_GI(SurfaceOutputIwMirror s, UnityGIInput data, inout UnityGI gi)
        {
            s.Smoothness = IwCalm(s.Normal, s.Smoothness);
            LightingStandard_GI(IwStd(s), data, gi);
        }

        // ------------------------------------------------------------ surface
        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            #ifdef _ALPHATEST_ON
            clip(c.a - _Cutoff);
            #endif
            half4 m = tex2D(_MaskMap, IN.uv_MainTex);
            half smoothness = m.a * _Glossiness, side = 1;
            half2 fine = 0;
            #ifdef IW_DETAIL
            half4 d = tex2D(_DetailMap, IN.uv_MainTex * _DetailTiling) * 2 - 1;
            fine = d.ag * _DetailNormal;
            smoothness += d.b * _DetailSmooth * (0.3 + m.a);
            c.rgb *= 1 + d.r * _DetailColour;
            #endif
            #ifdef IW_DIRT_WORLD
            half n = tex2D(_TownNoise, float2(IN.worldPos.x + IN.worldPos.z * 0.83, IN.worldPos.y * 0.7) * 0.31).g;
            half dirt = m.b * _DirtVary * saturate(n * 3 - 0.9);
            c.rgb = lerp(c.rgb, _DirtColor.rgb * (0.7 + 0.6 * n), dirt);
            smoothness *= 1 - 0.7 * dirt; m.r *= 1 - dirt;
            #endif
            #ifdef IW_TWOSIDED
            side = IN.facing > 0 ? 1 : -1;
            #endif
            #ifdef _NORMALMAP
            half3 nn = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            nn.xy += fine * nn.z;
            nn.z *= side;
            o.Normal = normalize(nn);
            #endif
            o.Albedo = c.rgb; o.Alpha = 1;
            o.Metallic = m.r * _Metallic; o.Smoothness = saturate(smoothness);
            o.Occlusion = lerp(1, m.g, _Ao); o.Mirror = _Mirror;
            #ifdef _EMISSION
            o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
            #endif
        }
        ENDCG
    }
    FallBack "Standard"
}
