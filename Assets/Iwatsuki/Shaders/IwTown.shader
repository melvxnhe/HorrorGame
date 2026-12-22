// IwTown.shader  -  asphalt, paving, soil, road paint and walls of the town with the large-scale wear of an old place (graphics loop r1,
// ST-7 / GR-10; DECISIONS FR-180). Surface shader on Unity's Standard lighting (Built-in, Forward): baked directional lightmap, shadowmask,
// probes, Meta pass; the shadow pass comes from the fallback. Nothing here is a colour grade: only albedo and smoothness change.
//   Ground (default): _TownMap = Town_WearMap, the painted map of the whole town (Tools/world/textures/town_wear.py), read by world
//     position, so roads, paint, patches, lids and kerbs share one light and one dirt and no chunk border shows.
//     R tone (x2), G drifted soil and dust, B moss, A polished / oily.
//   _TOWN_WALL: _TownMap = Town_PlotMap: one value per building or wall: R tone (x2), G splash dirt, B moss, A rain streaks.
//   _TownNoise (tileable): R clouds, G blotches, B vertical run-off, A cracks.
// Cost: 4 (ground) or 5 (wall) texture reads beside the material's own albedo and normal.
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
        _Crack ("Ground: cracks on old asphalt", Range(0,1)) = 0
        _FadeColor ("Ground: what worn paint shows", Color) = (0.30, 0.30, 0.305, 1)
        _Fade ("Ground: worn-off paint", Range(0,1)) = 0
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
        #pragma surface surf Standard fullforwardshadows vertex:vert nodynlightmap nofog noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma shader_feature_local _TOWN_WALL
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _GLOSSYREFLECTIONS_OFF

        sampler2D _MainTex, _BumpMap, _EmissionMap, _TownMap, _TownNoise;
        fixed4 _Color, _DustColor, _MossColor, _FadeColor;
        half4 _EmissionColor;
        float4 _TownRect;
        half _BumpScale, _Glossiness, _Metallic, _Cutoff, _Tone, _Mottle, _Dust, _Moss, _Crack, _Fade, _Gloss, _Streak, _SplashHeight;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float3 townNormal;
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.townNormal = UnityObjectToWorldNormal(v.normal);
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            #ifdef _ALPHATEST_ON
                clip(c.a - _Cutoff);
            #endif
            float3 wp = IN.worldPos;
            half gloss = _Glossiness;

            #ifdef _TOWN_WALL
                float3 n = IN.townNormal;
                float2 flat2 = n.xz / max(length(n.xz), 0.001);
                float along = dot(wp.xz, float2(-flat2.y, flat2.x));
                half4 plot = tex2D(_TownMap, (wp.xz - flat2 * 0.35 - _TownRect.xy) / _TownRect.zw);
                half4 a = tex2D(_TownNoise, float2(along, wp.y) * 0.31);
                half cloud = tex2D(_TownNoise, float2(along, wp.y) * 0.071 + plot.ga).r;
                half run = tex2D(_TownNoise, float2(along * 0.16 + plot.r * 7.0, wp.y * 0.115 + plot.a)).b;
                half upright = saturate(1.6 - 2.0 * abs(n.y));
                // rain dirt runs down from sills and copings: soft dark bands, a little lighter ones between them
                c.rgb *= lerp(1.0h, plot.r * 2.0h, _Tone) * (1.0h + _Mottle * (0.6h * (a.r - 0.5h) + 0.8h * (cloud - 0.5h)));
                c.rgb *= 1.0h - _Streak * plot.a * upright * (run - 0.14h);
                // splash and damp from the ground up, with a ragged upper edge
                half top = _SplashHeight * (0.35h + 1.1h * a.r);
                half splash = saturate(1.0h - wp.y / top);
                splash = splash * splash * (0.55h + 0.9h * a.g) * upright * (0.35h + 0.65h * plot.g);
                c.rgb = lerp(c.rgb, c.rgb * _DustColor.rgb * 0.95h, saturate(splash * _Dust * 1.05h));
                half damp = saturate((plot.b + 0.5h * a.g + 0.4h * a.r + 1.7h * (cloud - 0.5h) - 1.0h - min(wp.y / (_SplashHeight * 0.9h), 1.35h)) * 1.7h) * upright;   // in patches metres apart
                c.rgb = lerp(c.rgb, _MossColor.rgb * (0.75h + 0.5h * a.g), damp * _Moss);
            #else
                half4 w = tex2D(_TownMap, (wp.xz - _TownRect.xy) / _TownRect.zw);
                half4 a = tex2D(_TownNoise, wp.xz * 0.37);
                half4 far4 = tex2D(_TownNoise, wp.zx * 0.059 + 0.37);
                half cloud = far4.r;
                half tone = w.r * 2.0h - 1.0h;
                c.rgb *= max(1.0h + _Tone * tone, 0.3h) * (1.0h + _Mottle * (0.55h * (a.r - 0.5h) + 0.45h * (a.g - 0.5h) + 0.8h * (cloud - 0.5h)));
                // where the surface is old (= bleached: tone above 1): a net of fine cracks, and metres apart the 5 cm lines of tar that once sealed some
                c.rgb *= 1.0h - _Crack * max(a.a * saturate(w.r * 6.0h - 3.15h + cloud * 0.6h), 0.75h * far4.a * saturate(w.r * 5.0h - 2.2h));
                // paint: gone first where the wheels run and in patches metres apart, whole between them; the road's own tone shows there
                half worn = saturate((0.55h * a.g + 0.9h * w.a + 0.75h * cloud + 0.35h * a.r - 1.02h) * 3.2h);
                c.rgb = lerp(c.rgb, _FadeColor.rgb * max(1.0h + 1.6h * tone, 0.3h), _Fade * worn);
                // moss and drifted soil break up along the noise instead of fading out evenly
                half moss = saturate((w.b * 1.25h + 0.6h * a.g + 0.4h * a.r - 0.86h) * 2.6h) * _Moss;
                c.rgb = lerp(c.rgb, _MossColor.rgb * (0.65h + 0.7h * a.g), moss);
                half dust = saturate((w.g * 1.35h + 0.65h * a.g + 0.35h * a.r - 0.95h) * 2.8h) * _Dust;
                c.rgb = lerp(c.rgb, _DustColor.rgb * (0.72h + 0.42h * a.g + 0.14h * cloud), dust);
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
