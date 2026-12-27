// IwEarth.shader  -  ground that things grow in: soil, trodden yards, lawn, straw, moss, leaf litter, gravel (plants update, family EARTH; Design/AssetQuality/plants/results/earth.md).
// The light, the sky at a grazing angle and the painted wear map are those of IW/Town, so that no border shows where a yard meets a road. New is what soil needs:
//   two grounds in one material, laid into each other along their own crumbs: the alpha of a colour map is the height of the pixel, evenly spread over 0..1;
//   _ALPHATEST_ON: a thin layer (litter, crumbs, moss at the foot of a wall) ends at its own leaves and crumbs: a pixel stays where its height is above 1 - cover;
//   vertex colours, 1 = nothing special: R 1 - share of the second ground, G 1 - damp, B 1 - trodden (fines pressed flat, pale), A (1 + cover of a thin layer) / 2.5.
//   Surf map: R, G normal, B how open a pixel is, A smoothness.
//   _TownMap = Town_WearMap by world position: R tone (x2), G drifted soil and dust, B moss, A polished. _TownNoise (tileable): R clouds, G blotches.
// The pictures lie on the ground by world position (x right, z up; tiling = repeats per metre), so the mesh needs neither tangents nor exact texture coordinates (a player keeps those in
//   16 bits, IwMeshTrim), and no seam shows between two meshes. Not for walls.
// Cost: 5 texture reads, 7 with a second ground (IW/Town: 5 to 6). Forward only, no instancing, as IW/Town.
Shader "IW/Earth"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Colour, A height", 2D) = "gray" {}
        [NoScaleOffset] _SurfTex ("Normal, openness, smoothness", 2D) = "gray" {}
        _Relief ("Normal strength", Range(0,2)) = 1
        _Cavity ("Shade between the crumbs", Range(0,1)) = 0.7
        _Shine ("Gain of the smoothness", Range(0,2)) = 1
        [Header(Second ground)]
        [NoScaleOffset] _SecondTex ("Colour, A height", 2D) = "gray" {}
        [NoScaleOffset] _SecondSurf ("Normal, openness, smoothness", 2D) = "gray" {}
        _SecondColor ("Color", Color) = (1,1,1,1)
        _SecondScale ("Its tiling over that of the first", Float) = 1
        _Second ("Share of it everywhere", Range(0,1)) = 0
        _Patch ("How far clouds of 3 to 17 m move the share", Range(0,2)) = 0.6
        _Along ("How much the heights decide", Range(0,1)) = 0.75
        [Header(Town)]
        [NoScaleOffset] _TownMap ("Wear map", 2D) = "gray" {}
        [NoScaleOffset] _TownNoise ("Noise", 2D) = "gray" {}
        _TownRect ("World rectangle x, z, width, depth (m)", Vector) = (-90, -95, 512, 256)
        _Tone ("Strength of the painted tone", Range(0,2.5)) = 1
        _Mottle ("Mottling 2-17 m", Range(0,1)) = 0.2
        _DustColor ("Dust", Color) = (0.40, 0.355, 0.28, 1)
        _Dust ("Dust", Range(0,1)) = 0.5
        _MossColor ("Moss colour", Color) = (0.20, 0.20, 0.095, 1)
        _Moss ("Moss", Range(0,1)) = 0.8
        _WornColor ("Trodden fines", Color) = (0.47, 0.43, 0.365, 1)
        _Worn ("Strength of trodden", Range(0,1)) = 0.75
        _DampColor ("Damp: times this", Color) = (0.58, 0.58, 0.55, 1)
        _Fray ("Thin layer: how far noise moves its edge", Range(0,1)) = 0.35
        _SkySheen ("Sky mirrored at a grazing angle", Range(0,4)) = 1
        [HideInInspector] _Gloss ("Not used: looks/town.json sets it for every ground, IW/Town reads it", Range(0,1)) = 0
        [HideInInspector] _BumpMap ("", 2D) = "bump" {}
        [HideInInspector] _BumpScale ("", Float) = 1
        [HideInInspector] _Glossiness ("", Range(0,1)) = 0.05
        [HideInInspector] _Metallic ("", Range(0,1)) = 0
        [HideInInspector] _Cutoff ("", Range(0,1)) = 0.5
        [HideInInspector] _EmissionColor ("", Color) = (0,0,0,1)
        [HideInInspector] _EmissionMap ("", 2D) = "white" {}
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
        #pragma surface surf Earth fullforwardshadows vertex:vert nodynlightmap nofog noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma shader_feature_local _EARTH_SECOND
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local _GLOSSYREFLECTIONS_OFF
        #include "UnityPBSLighting.cginc"

        sampler2D _MainTex, _SurfTex, _SecondTex, _SecondSurf, _TownMap, _TownNoise;
        fixed4 _Color, _SecondColor, _DustColor, _MossColor, _WornColor, _DampColor;
        float4 _TownRect, _MainTex_ST;
        UNITY_DECLARE_TEXCUBE(_IwSkyCube);
        half4 _IwSkyMirror;     // see IwSkyMirror.cginc: x strength, y baked light at which it is full, z last useful mip
        float4 _IwSkyTurn;
        half _Relief, _Cavity, _Shine, _SecondScale, _Second, _Patch, _Along, _Tone, _Mottle, _Dust, _Moss, _Worn, _Fray, _SkySheen;

        struct Input
        {
            float3 worldPos;
            fixed4 color : COLOR;
            float4 town;            // xy wear map, zw noise
            half3 sky;              // what the surface mirrors at a grazing angle
        };

        struct SurfaceOutputEarth
        {
            fixed3 Albedo; float3 Normal; half3 Emission; half Metallic; half Smoothness; half Occlusion; fixed Alpha;
            half3 Sky;
            half2 Tilt;             // the normal map's x and z in the world; o.Normal stays that of the mesh
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
            o.town = float4((wp.xz - _TownRect.xy) / _TownRect.zw, wp.xz * 0.37);
            #ifdef UNITY_PASS_FORWARDBASE
                float3 d = wp - _WorldSpaceCameraPos;
                d.y = abs(d.y) + 0.06 * length(d.xz);
                d.xz = float2(d.x * _IwSkyTurn.y - d.z * _IwSkyTurn.x, d.x * _IwSkyTurn.x + d.z * _IwSkyTurn.y);
                o.sky = UNITY_SAMPLE_TEXCUBE_LOD(_IwSkyCube, d, 0.62 * _IwSkyMirror.z).rgb * (_IwSkyMirror.x * _SkySheen / max(_IwSkyMirror.y, 1e-3));
            #endif
        }

        float3 EarthNormal (SurfaceOutputEarth s)
        {
            return normalize(s.Normal * sqrt(saturate(1.0h - dot(s.Tilt, s.Tilt)) + 0.05h) + float3(s.Tilt.x, 0, s.Tilt.y));
        }

        // the highlight of Unity's BRDF2 in Gamma space, as in IW/Town
        half EarthLobe (float3 n, float3 l, float3 v, half r)
        {
            float3 h = normalize(l + v);
            float nh = saturate(dot(n, h));
            return r / (max(0.32h, saturate(dot(l, h))) * (1.5h + r) * (nh * nh * (r * r - 1.0) + 1.00001));
        }

        half4 LightingEarth (SurfaceOutputEarth s, float3 viewDir, UnityGI gi)
        {
            s.Normal = EarthNormal(s);
            half r = 1.0h - s.Smoothness;
            half3 diff = s.Albedo * unity_ColorSpaceDielectricSpec.a;
            half3 c = (diff + unity_ColorSpaceDielectricSpec.r * EarthLobe(s.Normal, gi.light.dir, viewDir, r * r)) * gi.light.color * saturate(dot(s.Normal, gi.light.dir));
            return half4(c + gi.indirect.diffuse * diff + gi.indirect.specular, s.Alpha);      // indirect.specular is finished in LightingEarth_GI
        }

        void LightingEarth_GI (SurfaceOutputEarth s, UnityGIInput data, inout UnityGI gi)
        {
            s.Normal = EarthNormal(s);
            gi = UnityGI_Base(data, s.Occlusion, s.Normal);
            #if defined(UNITY_PASS_FORWARDBASE)
                half nv = 1.0h - saturate(dot(s.Normal, data.worldViewDir)), rough = 1.0h - s.Smoothness;
                half graze = nv * nv; graze *= graze;
                gi.indirect.specular = s.Sky * (graze * min(gi.indirect.diffuse.g, _IwSkyMirror.y));
                #if defined(LIGHTMAP_ON) && defined(DIRLIGHTMAP_COMBINED)
                    half4 dir = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy);      // the same read as in UnityGI_Base
                    half3 to = dir.xyz - 0.5h;
                    half directed = saturate(dot(s.Normal, to) * 2.0h / max(dir.w, 1e-4h));
                    gi.indirect.specular += gi.indirect.diffuse * (0.166h * directed * EarthLobe(s.Normal, normalize(to), data.worldViewDir, rough * rough));
                    gi.indirect.diffuse *= 1.0h - 0.24h * directed;
                #endif
                #ifndef _GLOSSYREFLECTIONS_OFF
                    UNITY_BRANCH
                    if (max(unity_SpecCube0_HDR.x, unity_SpecCube1_HDR.x) > 0)
                    {
                        UNITY_GLOSSY_ENV_FROM_SURFACE(g, s, data);
                        gi.indirect.specular += UnityGI_IndirectSpecular(data, s.Occlusion, g) * ((1.0h - 0.28h * rough * rough * rough) * lerp(unity_ColorSpaceDielectricSpec.r, saturate(s.Smoothness + 0.22h), graze));
                    }
                #endif
            #endif
        }

        void surf (Input IN, inout SurfaceOutputEarth o)
        {
            // EARTH-BEGIN: bench_gl.py holds the same lines in GLSL
            half4 a = tex2D(_TownNoise, IN.town.zw), w = tex2D(_TownMap, IN.town.xy);
            half3 n = half3(tex2D(_TownNoise, IN.town.wz * (0.059 / 0.37) + 0.37).r, a.r, a.g);      // clouds of 17 m, clouds of 3 m, blotches
            // a bank of 11 cm or a hoed ridge: the picture is laid down the slope, not pulled through it from above (up to 0.3 m of height, more is a hill)
            float2 uv = (IN.worldPos.xz - o.Normal.xz * (clamp(IN.worldPos.y, -0.3, 0.3) / (1.0 + abs(o.Normal.y)))) * _MainTex_ST.xy;
            half4 c = tex2D(_MainTex, uv), s = tex2D(_SurfTex, uv);
            c.rgb *= _Color.rgb;
            half3 mark = 1.0h - IN.color.rgb;       // second ground, damp, trodden
            #ifdef _EARTH_SECOND
                float2 uv2 = uv.yx * float2(_SecondScale, -_SecondScale) + 0.31;       // a quarter turn: the two never repeat together
                half4 c2 = tex2D(_SecondTex, uv2), s2 = tex2D(_SecondSurf, uv2);
                c2.rgb *= _SecondColor.rgb;
                s2.rg = half2(1.0h - s2.g, s2.r);
                half share = saturate(_Second + mark.r + _Patch * (0.55h * n.r + 0.45h * n.g - 0.5h) * (1.0h - mark.r));
                half t = saturate((share * 2.0h - 1.0h + (c2.a - c.a) * _Along) * 3.0h + 0.5h);
                c = lerp(c, c2, t);
                s = lerp(s, s2, t);
            #endif
            half cover = 1.0h;
            #ifdef _ALPHATEST_ON
                cover = IN.color.a * 2.5h - 1.0h;       // from -1 (far outside) to 1.5: the edge runs where the plan says, not along the triangles
                half k = saturate(cover);
                cover += c.a - 1.0h + _Fray * (n.z + 0.4h * n.y - 0.7h) * (4.0h * k * (1.0h - k));
                clip(cover);
                cover = saturate(0.74h + cover * 3.0h);         // the lowest crumbs at its edge lie in the shade of the others
            #endif
            half tone = w.r * 2.0h - 1.0h;
            // fines that feet, wheels and brooms press between the stones: pale, flat, the low places first; the highest stones look out of them even where most people walk
            half worn = saturate(mark.b * 1.65h - c.a * 1.15h) * _Worn;
            c.rgb = lerp(c.rgb, _WornColor.rgb * (0.86h + 0.28h * n.z), worn);
            c.rgb *= max(1.0h + _Tone * tone, 0.3h) * (1.0h + _Mottle * (dot(n, half3(0.8h, 0.7h, 0.3h)) - 0.9h)) * cover;
            // moss and algae: where the map has them and where it stays damp, from the low places up
            half moss = saturate(dot(half4(w.b + 0.42h * mark.g, n.yz, 1.0h - c.a), half4(3.25h, 1.04h, 1.56h, 0.7h)) - 2.586h) * _Moss * (1.0h - worn);
            c.rgb = lerp(c.rgb, _MossColor.rgb * (0.5h + 0.5h * n.z + 0.5h * c.a), moss * 0.85h);
            half dust = saturate(dot(half3(w.g, n.yz), half3(3.78h, 0.98h, 1.82h)) - 2.66h) * _Dust * (1.4h - c.a);
            c.rgb = lerp(c.rgb, _DustColor.rgb * (dot(n.xz, half2(0.14h, 0.42h)) + 0.72h), saturate(dust));
            half damp = saturate(mark.g * 1.5h - 0.4h * n.z);
            c.rgb *= lerp(1.0h, _DampColor.rgb, damp);
            half gloss = saturate(s.a * _Shine + 0.13h * damp - 0.05h * dust);
            // EARTH-END
            o.Tilt = (s.rg * 2.0h - 1.0h) * (_Relief * (1.0h - 0.75h * worn));
            o.Albedo = min(c.rgb, 0.92h);
            o.Occlusion = 1.0h - _Cavity * (1.0h - s.b) * (1.0h - worn);
            o.Metallic = 0;
            o.Smoothness = gloss;
            o.Sky = IN.sky * (0.03h + 0.24h * gloss);
            o.Emission = 0;
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
