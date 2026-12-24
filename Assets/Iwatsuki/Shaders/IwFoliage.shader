// IwFoliage.shader ("IW/Foliage")  -  every leaf, blade and vine card of the town (graphics loop GR-4; DECISIONS FR-190).
// One card is one quad: Cull Off, and both sides use the same vertex normal, because the generators bend the normals outwards from the crown
// (Tools/world/blender/nature_trees.py soften()): the crown shades like a soft body, not like loose paper.
// Light: wrapped diffuse + light that comes THROUGH the leaf (sun glow, lamps: strongest when the eye looks towards the light; light probes:
// the light that arrives on the far side, taken from the same probe sample). No specular, no reflections, no normal map: cheaper per pixel than
// Standard, and half the pixels of the old double cards.
// Vertex colour: R = openness (1 rim / free, 0 deep in the crown), G = 1 - wind weight, B = 1 - yellowing. White (no vertex colours) = safe default.
// Wind: global _IwWind (xy direction, z strength, w seconds) from Scripts/IwWind.cs. Never set in the editor or in the capture tool = no wind.
// Alpha: the mips keep their coverage (import setting of the leaf atlases) and the edge is sharpened to one pixel, so far crowns neither thin out nor sparkle.
Shader "IW/Foliage"
{
    Properties
    {
        _Color ("Colour", Color) = (1,1,1,1)
        _MainTex ("Leaves (RGB) coverage (A)", 2D) = "white" {}
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
        _Trans ("Light through the leaf", Range(0,2)) = 0.7
        _TransTint ("Colour of that light", Color) = (0.95,1.0,0.60,1)
        _Wrap ("Wrap of the diffuse light", Range(0,1)) = 0.4
        _Inside ("Brightness deep in the crown", Range(0,1)) = 0.35
        _Variation ("Colour variation over the town", Range(0,1)) = 0.5
        _Sway ("Wind sway (m)", Range(0,0.2)) = 0.04
        _Flutter ("Wind flutter (m)", Range(0,0.05)) = 0.012
        [HideInInspector] _Glossiness ("", Float) = 0
        [HideInInspector] _Metallic ("", Float) = 0
        [HideInInspector] _Mode ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" "IgnoreProjector"="True" }
        LOD 200
        Cull Off
        AlphaToMask On

        CGPROGRAM
        #pragma surface surf IwFoliage vertex:vert addshadow fullforwardshadows keepalpha nofog nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #include "UnityPBSLighting.cginc"

        sampler2D _MainTex;
        float4 _MainTex_TexelSize;
        fixed4 _Color, _TransTint;
        half _Cutoff, _Trans, _Wrap, _Inside, _Variation;
        float _Sway, _Flutter;
        float4 _IwWind;

        struct Input
        {
            float2 uv_MainTex;
            half4 leaf;                       // rgb = tint of this plant, a = openness
        };

        struct SurfaceOutputIwFoliage
        {
            fixed3 Albedo;
            half3 Normal;
            fixed3 Emission;
            fixed Alpha;
            half Open;
        };

        // Offset in metres. The phase comes from the world position, so a crown moves as one body and neighbours not in step.
        float3 IwWindOffset (float3 wp, half weight, float flutterFade)
        {
            float t = _IwWind.w;
            float ph = dot(wp.xz, float2(0.21, 0.17));
            float sway = sin(t * 2.1 + ph) * 0.65 + sin(t * 1.27 + ph * 1.9 + 1.3) * 0.35;      // about 0.33 and 0.2 Hz
            float3 o = float3(_IwWind.x, 0, _IwWind.y) * (sway + 0.45) * _Sway;
            float f = sin(t * 8.6 + dot(wp, float3(3.1, 2.3, 2.7)));                             // about 1.4 Hz, leaf size
            o += float3(f * 0.6, f, -f * 0.5) * (_Flutter * flutterFade);
            return o * (_IwWind.z * weight);
        }

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
            half weight = 1 - v.color.g;
        #if defined(UNITY_PASS_META)
            weight = 0;
        #endif
        #if defined(UNITY_PASS_SHADOWCASTER)
            float fade = 0;                                                                      // a centimetre does not show in the shadow
        #else
            float fade = saturate(1.2 - distance(wp, _WorldSpaceCameraPos) * 0.05);              // no sub-pixel flutter beyond 24 m
        #endif
            v.vertex.xyz += mul((float3x3)unity_WorldToObject, IwWindOffset(wp, weight, fade));

            // slow change of hue and value over the town (8-30 m): two trees of one mesh do not have one green
            float n = sin(wp.x * 0.23 + sin(wp.z * 0.11) * 2.0) + sin(wp.z * 0.29 + sin(wp.x * 0.13) * 2.0);      // -2..2
            half3 tint = 1 + _Variation * half3(0.11, 0.05, -0.10) * n;
            tint *= lerp(half3(1.22, 1.02, 0.55), half3(1, 1, 1), v.color.b);
            o.leaf = half4(tint, v.color.r);
        }

        void surf (Input IN, inout SurfaceOutputIwFoliage o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
        #if defined(UNITY_PASS_SHADOWCASTER) || defined(UNITY_PASS_META)
            clip(c.a - _Cutoff);
            o.Alpha = c.a;
        #else
            half a = saturate((c.a - _Cutoff) / max(fwidth(c.a), 0.004) + 0.5);
            clip(a - 0.3);
            o.Alpha = a;
        #endif
            o.Albedo = c.rgb * IN.leaf.rgb;
            o.Open = IN.leaf.a;
        }

        half4 LightingIwFoliage (SurfaceOutputIwFoliage s, half3 viewDir, UnityGI gi)
        {
            half3 l = gi.light.dir;
            half nl = saturate((dot(s.Normal, l) + _Wrap) / (1 + _Wrap));
            half ao = lerp(_Inside, 1, s.Open);
            half through = saturate(dot(viewDir, -normalize(l + s.Normal * 0.3)));
            through *= through * _Trans * s.Open;
            half3 c = s.Albedo * gi.light.color * (nl * ao + through * _TransTint.rgb);
        #ifdef DIRECTIONAL
            c *= 1.3;                                                            // leaves in the August sun (FR-660); only the day has a sun at run time, dusk and night are baked
        #endif
        #ifdef UNITY_LIGHT_FUNCTION_APPLY_INDIRECT
            c += s.Albedo * gi.indirect.diffuse;
        #endif
            return half4(c, s.Alpha);
        }

        // Probe light on the near side (N) and through the leaf from the far side (-N), from ONE set of coefficients; linear until the end (Gamma project).
        void LightingIwFoliage_GI (SurfaceOutputIwFoliage s, UnityGIInput data, inout UnityGI gi)
        {
            half ao = lerp(_Inside, 1, s.Open);
            half3 n = normalize(s.Normal);
        #if UNITY_SHOULD_SAMPLE_SH && !defined(LIGHTMAP_ON)
            ResetUnityGI(gi);
            gi.light = data.light;
            gi.light.color *= data.atten;
            half3 l0, l1;
            half3 rest = data.ambient;                                                            // L2 and vertex lights, linear
            #if UNITY_LIGHT_PROBE_PROXY_VOLUME
            if (unity_ProbeVolumeParams.x == 1.0)
            {
                half3 f = SHEvalLinearL0L1_SampleProbeVolume(half4(n, 1), data.worldPos);
                half3 b = SHEvalLinearL0L1_SampleProbeVolume(half4(-n, 1), data.worldPos);
                l0 = (f + b) * 0.5; l1 = (f - b) * 0.5; rest = 0;
            }
            else
            #endif
            {
                l0 = half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w);
                l1 = half3(dot(unity_SHAr.xyz, n), dot(unity_SHAg.xyz, n), dot(unity_SHAb.xyz, n));
            }
            half3 front = max(0, l0 + l1 + rest), back = max(0, l0 - l1 + rest);
            half3 e = front * ao + back * _TransTint.rgb * (_Trans * 0.5 * s.Open);
            #ifdef UNITY_COLORSPACE_GAMMA
            e = LinearToGammaSpace(e);
            #endif
            gi.indirect.diffuse = e;
        #else
            gi = UnityGI_Base(data, ao, n);
        #endif
        }
        ENDCG
    }
    FallBack "Legacy Shaders/Transparent/Cutout/VertexLit"
}
