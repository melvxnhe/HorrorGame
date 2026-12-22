// IwInterior.shader  -  the materials of a room lit by baked lamps (graphics loop r1, IN-2 / IN-3 / IN-11; DECISIONS FR-211).
// Unity's Standard shader gives a baked lamp no highlight: brass, glaze, stone, steel and varnish all looked like the same matt card. This is
// Standard (same properties, metallic workflow, Built-in, Forward, Meta pass, shadow pass from the fallback) and adds, for light that is already
// in the bake only:
//   highlight   from the direction stored in the directional lightmap (or the main direction of the light probes), GGX, as strong as that light is
//               directed; nothing where light comes from everywhere
//   mirror      the reflection probe of the room drawn onto the turned box of the room (_RoomCentre, _RoomHalf, _RoomYaw: Unity's own box
//               projection knows no turned rooms), and only as bright as the place itself is lit (_MirrorFullAt), so no dark corner shines
//   _Sheen      velvet: the pile lights up at flat angles
//   vertex colour x albedo: grooves, worn edges, tinted things (1 = nothing)
// Not a grade, no light of its own: with _BakedSpec = _Mirror = _Sheen = 0 the picture is Standard's.
Shader "IW/Interior"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal strength", Float) = 1
        _Glossiness ("Smoothness", Range(0,1)) = 0.3
        [Gamma] _Metallic ("Metallic", Range(0,1)) = 0
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
        [HDR] _EmissionColor ("Emission", Color) = (0,0,0,1)
        _EmissionMap ("Emission map", 2D) = "white" {}
        [Header(Baked light)]
        _BakedSpec ("Highlight of baked light", Range(0,4)) = 1
        _Mirror ("Room mirrored (1 = as strong as in Standard; above 2 a haze of the room covers the stone)", Range(0,2)) = 1
        _MirrorFullAt ("Baked light at which it mirrors fully", Range(0.01,1)) = 0.25
        _Sheen ("Velvet sheen", Range(0,2)) = 0
        _SheenColor ("Sheen colour", Color) = (1,1,1,1)
        [Header(Room box in the world)]
        _RoomCentre ("Centre", Vector) = (0,0,0,0)
        _RoomHalf ("Half size, 0 = no box", Vector) = (0,0,0,0)
        _RoomYaw ("Yaw", Float) = 0
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 300

        CGPROGRAM
        #pragma surface surf Interior fullforwardshadows nodynlightmap nofog noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _GLOSSYREFLECTIONS_OFF
        #include "UnityPBSLighting.cginc"

        sampler2D _MainTex, _BumpMap, _EmissionMap;
        fixed4 _Color, _SheenColor;
        half4 _EmissionColor;
        half _BumpScale, _Glossiness, _Metallic, _Cutoff, _BakedSpec, _Mirror, _MirrorFullAt, _Sheen;
        float4 _RoomCentre, _RoomHalf;
        float _RoomYaw;

        struct Input
        {
            float2 uv_MainTex;
            fixed4 color : COLOR;
        };

        half4 LightingInterior (SurfaceOutputStandard s, float3 viewDir, UnityGI gi)
        {
            half4 c = LightingStandard(s, viewDir, gi);
            half nv = saturate(dot(s.Normal, viewDir));
            half rim = 1 - nv; rim = rim * rim * rim;
            c.rgb += _Sheen * rim * _SheenColor.rgb * s.Albedo * (gi.indirect.diffuse + gi.light.color * saturate(dot(s.Normal, gi.light.dir)));
            return c;
        }

        // where the ray from p along r leaves the turned box of the room, seen from the place of the probe
        float3 RoomRay (float3 r, float3 p, float3 probe)
        {
            float a = radians(_RoomYaw), sa = sin(a), ca = cos(a);
            float3 x = float3(ca, 0, -sa), z = float3(sa, 0, ca);
            float3 d = p - _RoomCentre.xyz;
            float3 lp = float3(dot(d, x), d.y, dot(d, z)), lr = float3(dot(r, x), r.y, dot(r, z));
            lp = clamp(lp, -_RoomHalf.xyz, _RoomHalf.xyz);
            float3 t = ((lr > 0 ? _RoomHalf.xyz : -_RoomHalf.xyz) - lp) / (abs(lr) < 1e-4 ? 1e-4 : lr);
            return p + r * min(min(t.x, t.y), t.z) - probe;
        }

        void LightingInterior_GI (SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
        {
            Unity_GlossyEnvironmentData g = UnityGlossyEnvironmentSetup(s.Smoothness, data.worldViewDir, s.Normal, lerp(unity_ColorSpaceDielectricSpec.rgb, s.Albedo, s.Metallic));
            float3 probe = data.worldPos;
            #if defined(UNITY_PASS_FORWARDBASE)
                if (_RoomHalf.x > 0) g.reflUVW = RoomRay(g.reflUVW, data.worldPos, unity_SpecCube0_ProbePosition.xyz);
            #endif
            gi = UnityGlobalIllumination(data, s.Occlusion, s.Normal, g);
            #if defined(UNITY_PASS_FORWARDBASE)
                half3 lit = gi.indirect.diffuse;
                gi.indirect.specular *= _Mirror * saturate(dot(lit, half3(0.3h, 0.59h, 0.11h)) / _MirrorFullAt);
                float3 dir = 0; half3 col = 0;
                #if defined(LIGHTMAP_ON) && defined(DIRLIGHTMAP_COMBINED)
                    dir = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy).xyz * 2 - 1;
                    col = DecodeLightmap(UNITY_SAMPLE_TEX2D(unity_Lightmap, data.lightmapUV.xy));
                #elif UNITY_SHOULD_SAMPLE_SH && !defined(LIGHTMAP_ON)
                    dir = unity_SHAr.xyz * 0.3 + unity_SHAg.xyz * 0.59 + unity_SHAb.xyz * 0.11;
                    col = max(0, half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w));
                    dir /= max(1e-3, dot(col, half3(0.3h, 0.59h, 0.11h)) + length(dir));
                    col *= 1.6h;
                #endif
                float focus = saturate(length(dir));
                if (focus > 0.05)
                {
                    float3 l = dir / focus, h = normalize(l + data.worldViewDir);
                    // a lamp is not a point: the less directed the light, the wider the highlight
                    float rough = max(1 - s.Smoothness, 0.12); rough = lerp(saturate(rough + 0.35), rough, focus); rough *= rough;
                    float nh = saturate(dot(s.Normal, h)), nl = saturate(dot(s.Normal, l)), lh = saturate(dot(l, h));
                    float a2 = rough * rough, dd = nh * nh * (a2 - 1) + 1.00001;
                    float spec = a2 / (dd * dd) / max(0.1, lh * lh) / (rough * 4 + 2);
                    spec = sqrt(max(1e-4, spec));                          // Gamma project, as BRDF1_Unity_PBS does it
                    // indirect.specular is multiplied with the Fresnel term of the surface afterwards
                    gi.indirect.specular += _BakedSpec * min(spec, 6) * nl * focus * col;
                }
            #endif
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            #ifdef _ALPHATEST_ON
                clip(c.a - _Cutoff);
            #endif
            o.Albedo = min(c.rgb * IN.color.rgb, 0.95h);
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness;
            #ifdef _NORMALMAP
                o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            #ifdef _EMISSION
                o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
            #endif
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
