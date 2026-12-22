// IwTown.shader  -  asphalt, paving, soil, road paint and walls of the town with the large-scale wear of an old place (graphics loop r1,
// ST-7 / GR-10; DECISIONS FR-180). Surface shader on Unity's Standard lighting (Built-in, Forward): baked directional lightmap, shadowmask,
// probes, Meta pass; the shadow pass comes from the fallback. Nothing here is a colour grade: only albedo and smoothness change.
//   Ground (default; _TOWN_ASPHALT adds the cracks, _TOWN_PAINT the worn-off paint): _TownMap = Town_WearMap, the painted map of the whole town (Tools/world/textures/town_wear.py), read by world
//     position, so roads, paint, patches, lids and kerbs share one light and one dirt and no chunk border shows.
//     R tone (x2), G drifted soil and dust, B moss, A polished / oily.
//   _TOWN_WALL: _TownMap = Town_PlotMap: one value per building or wall: R tone (x2), G splash dirt, B moss, A rain streaks.
//   _TownNoise (tileable): R clouds, G blotches, B vertical run-off, A how deep a crack is.
// Cost (FR-255): 3 (ground) or 4 (wall) texture reads beside the material's own albedo and normal. Everything that is the same all over a
// triangle comes from the vertices; the reflection probe is read only where a scene has one (evening and night: intensity 0, none).
Shader "IW/Town"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal strength", Float) = 1
        _Glossiness ("Smoothness", Range(0,1)) = 0.1
        [Gamma] _Metallic ("Metallic", Range(0,1)) = 0
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
        [HDR] _EmissionColor ("Emission", Color) = (0,0,0,1)
        _EmissionMap ("Emission map", 2D) = "white" {}
        [Header(Town)]
        [NoScaleOffset] _TownMap ("Wear map (ground) or plot map (wall)", 2D) = "gray" {}
        [NoScaleOffset] _TownNoise ("Noise", 2D) = "gray" {}
        _TownRect ("World rectangle x, z, width, depth (m)", Vector) = (-90, -95, 512, 256)
        _Tone ("Strength of the painted tone", Range(0,2.5)) = 1
        _Mottle ("Mottling 2-17 m", Range(0,1)) = 0.2
        _DustColor ("Dust / soil / splash colour", Color) = (0.40, 0.355, 0.28, 1)
        _Dust ("Ground: dust, wall: splash", Range(0,1)) = 0.8
        _MossColor ("Moss colour", Color) = (0.15, 0.17, 0.085, 1)
        _Moss ("Moss", Range(0,1)) = 0.8
        _Crack ("_TOWN_ASPHALT: cracks", Range(0,1)) = 0
        _FadeColor ("_TOWN_PAINT: what worn paint shows", Color) = (0.30, 0.30, 0.305, 1)
        _Fade ("_TOWN_PAINT: worn-off paint", Range(0,1)) = 0
        _Gloss ("Gain of the polish channel", Range(0,1)) = 0.4
        _Streak ("Wall: rain streaks", Range(0,1)) = 0.24
        _SplashHeight ("Wall: splash height (m)", Float) = 0.75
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
        #pragma surface surf Town fullforwardshadows vertex:vert nodynlightmap nofog noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma shader_feature_local _ _TOWN_WALL _TOWN_ASPHALT _TOWN_PAINT
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _GLOSSYREFLECTIONS_OFF
        #include "UnityPBSLighting.cginc"

        sampler2D _MainTex, _BumpMap, _EmissionMap, _TownMap, _TownNoise;
        fixed4 _Color, _DustColor, _MossColor, _FadeColor;
        half4 _EmissionColor;
        float4 _TownRect;
        half _BumpScale, _Glossiness, _Metallic, _Cutoff, _Tone, _Mottle, _Dust, _Moss, _Crack, _Fade, _Gloss, _Streak, _SplashHeight;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float4 town;            // ground: xy wear map, zw noise. Wall: x metres along the wall, yz plot map, w 1 on an upright face
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
            #ifdef _TOWN_WALL
                float3 n = UnityObjectToWorldNormal(v.normal);
                float2 flat2 = n.xz / max(length(n.xz), 0.001);
                o.town = float4(dot(wp.xz, float2(-flat2.y, flat2.x)), (wp.xz - flat2 * 0.35 - _TownRect.xy) / _TownRect.zw, saturate(1.6 - 2.0 * abs(n.y)));
            #else
                o.town = float4((wp.xz - _TownRect.xy) / _TownRect.zw, wp.xz * 0.37);
            #endif
        }

        // Standard, but no probe is read where its intensity is 0: the same picture, a cube map and some forty instructions less
        half4 LightingTown (SurfaceOutputStandard s, float3 viewDir, UnityGI gi) { return LightingStandard(s, viewDir, gi); }

        void LightingTown_GI (SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
        {
            gi = UnityGI_Base(data, s.Occlusion, s.Normal);
            #ifdef _GLOSSYREFLECTIONS_OFF
                gi.indirect.specular = unity_IndirectSpecColor.rgb * s.Occlusion;
            #else
                UNITY_BRANCH
                if (max(unity_SpecCube0_HDR.x, unity_SpecCube1_HDR.x) > 0)
                {
                    UNITY_GLOSSY_ENV_FROM_SURFACE(g, s, data);
                    gi.indirect.specular = UnityGI_IndirectSpecular(data, s.Occlusion, g);
                }
            #endif
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            #ifdef _ALPHATEST_ON
                clip(c.a - _Cutoff);
            #endif
            half gloss = _Glossiness;

            #ifdef _TOWN_WALL
                float2 q = float2(IN.town.x, IN.worldPos.y);
                half4 plot = tex2D(_TownMap, IN.town.yz);
                half4 a = tex2D(_TownNoise, q * 0.31);
                half cloud = tex2D(_TownNoise, q * 0.071 + plot.ga).r;
                half run = tex2D(_TownNoise, q * float2(0.16, 0.115) + float2(plot.r * 7.0, plot.a)).b;
                half upright = IN.town.w;
                // rain dirt runs down from sills and copings: soft dark bands, a little lighter ones between them
                c.rgb *= (1.0h + _Tone * (plot.r * 2.0h - 1.0h)) * (1.0h + _Mottle * (0.6h * a.r + 0.8h * cloud - 0.7h)) * (1.0h - _Streak * plot.a * upright * (run - 0.14h));
                // splash and damp from the ground up, with a ragged upper edge
                half high = IN.worldPos.y / _SplashHeight;
                half splash = saturate(1.0h - high / (0.35h + 1.1h * a.r));
                splash = splash * splash * (0.55h + 0.9h * a.g) * upright * (0.35h + 0.65h * plot.g);
                c.rgb *= lerp(1.0h, _DustColor.rgb * 0.95h, saturate(splash * _Dust * 1.05h));
                half damp = saturate(dot(half4(plot.b, a.rg, cloud), half4(1.7h, 0.68h, 0.85h, 2.89h)) - 3.145h - min(high * 1.889h, 2.295h)) * upright;   // in patches metres apart
                c.rgb = lerp(c.rgb, _MossColor.rgb * (0.75h + 0.5h * a.g), damp * _Moss);
            #else
                half4 w = tex2D(_TownMap, IN.town.xy);
                half3 n = tex2D(_TownNoise, IN.town.wz * (0.059 / 0.37) + 0.37).rgb;      // r = clouds of 17 m, g and b come from the near read
                half4 a = tex2D(_TownNoise, IN.town.zw);
                n.gb = a.rg;
                half tone = w.r * 2.0h - 1.0h;
                c.rgb *= max(1.0h + _Tone * tone, 0.3h) * (1.0h + _Mottle * (dot(n, half3(0.8h, 0.55h, 0.45h)) - 0.9h));
                #ifdef _TOWN_ASPHALT
                    // thin broken cracks where the asphalt is old (= bleached: tone above 1) and frayed beside a seam, hardly any elsewhere (FR-256)
                    c.rgb *= 1.0h - _Crack * saturate(a.a * 1.6h * saturate(w.r * 6.0h - 2.95h + n.r * 0.6h));
                #endif
                #ifdef _TOWN_PAINT
                    // paint: gone first where the wheels run and in patches metres apart, whole between them; the road's own tone shows there
                    half worn = saturate(dot(half4(n, w.a), half4(2.4h, 1.12h, 1.76h, 2.88h)) - 3.264h);
                    c.rgb = lerp(c.rgb, _FadeColor.rgb * max(1.0h + 1.6h * tone, 0.3h), _Fade * worn);
                #endif
                // moss and drifted soil break up along the noise instead of fading out evenly
                half moss = saturate(dot(half3(w.b, n.gb), half3(3.25h, 1.04h, 1.56h)) - 2.236h) * _Moss;
                c.rgb = lerp(c.rgb, _MossColor.rgb * (0.65h + 0.7h * n.b), moss);
                half dust = saturate(dot(half3(w.g, n.gb), half3(3.78h, 0.98h, 1.82h)) - 2.66h) * _Dust;
                c.rgb = lerp(c.rgb, _DustColor.rgb * (dot(n.rb, half2(0.14h, 0.42h)) + 0.72h), dust);
                gloss = saturate(gloss + _Gloss * w.a - 0.08h * dust);
            #endif

            o.Albedo = min(c.rgb, 0.92h);
            o.Metallic = _Metallic;
            o.Smoothness = gloss;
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
