// IwInterior.shader  -  the materials of a room lit by baked lamps (graphics loop r1, IN-2 / IN-3 / IN-11; DECISIONS FR-211).
// Unity's Standard shader gives a baked lamp no highlight: brass, glaze, stone, steel and varnish all looked like the same matt card. This is
// Standard (same properties, metallic workflow, Built-in, Forward, Meta pass, shadow pass from the fallback) and adds, for light that is already
// in the bake only:
//   highlight   from the direction stored in the directional lightmap (or the main direction of the light probes), GGX, as strong as that light is
//               directed; nothing where light comes from everywhere
//   mirror      the reflection probe of the room drawn onto the turned box of the room (_RoomCentre, _RoomHalf, _RoomAxis: Unity's own box
//               projection knows no turned rooms and is left out here), and only as bright as the place itself is lit (_MirrorFullAt), so no dark corner shines
//   _LAMPS      the lamps of the room in polished things, each at its place (IwRoomLamps.cginc; graphics loop r2, FR-350)
//   _SHEEN      velvet: the pile lights up at flat angles
//   _GlossVary  joints, scratches and worn places of a texture shine less than the rest of it
//   vertex colour x albedo: grooves, worn edges, tinted things (1 = nothing)
//   _WEAR       one picture over the plan of the ground floor, laid on all its floors (r dirt that stays, g scuffed dull, b the coat worn through): the walk
//               from the door to the register and the tables, chairs, corners no mop reaches (asset quality, package P10; Tools/world/textures/cafe_shell.py)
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
        _GlossVary ("Smoothness follows the albedo's brightness", Range(0,3)) = 0
        _GlossMiddle ("Brightness that keeps the smoothness", Range(0,1)) = 0.5
        [Header(Baked light)]
        _BakedSpec ("Highlight of baked light", Range(0,4)) = 1
        _Mirror ("Room mirrored (1 = as strong as in Standard; above 2 a haze of the room covers the stone)", Range(0,2)) = 1
        _MirrorFullAt ("Baked light at which it mirrors fully", Range(0.01,1)) = 0.25
        _Sheen ("_SHEEN: velvet", Range(0,2)) = 0
        _SheenColor ("Sheen colour", Color) = (1,1,1,1)
        _Lamps ("_LAMPS: pictures of the lamps", Range(0,2)) = 1
        [Header(Wear of the floors)]
        [NoScaleOffset] _WearMap ("_WEAR: r dirt, g scuffed, b worn through", 2D) = "black" {}
        _WearRect ("Corner of the plan (world x, z), 1 / its width and depth", Vector) = (0,0,1,1)
        _WearHow ("How much: dirt, dull, paler", Vector) = (0.6,0.5,0.3,0)
        [Header(Room box in the world)]
        _RoomCentre ("Centre", Vector) = (0,0,0,0)
        _RoomHalf ("Half size, 0 = no box", Vector) = (0,0,0,0)
        _RoomAxis ("Cosine and sine of the yaw", Vector) = (1,0,0,0)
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
        #pragma target 3.5
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _SHEEN
        #pragma shader_feature_local _LAMPS
        #pragma shader_feature_local _WEAR
        #pragma shader_feature_local _GLOSSYREFLECTIONS_OFF
        #include "UnityPBSLighting.cginc"
        #include "IwRoomLamps.cginc"

        sampler2D _MainTex, _BumpMap, _EmissionMap, _WearMap;
        fixed4 _Color, _SheenColor;
        half4 _EmissionColor;
        half _BumpScale, _Glossiness, _Metallic, _Cutoff, _BakedSpec, _Mirror, _MirrorFullAt, _Sheen, _Lamps, _GlossVary, _GlossMiddle;
        float4 _RoomCentre, _RoomHalf, _RoomAxis, _WearRect, _WearHow;

        struct Input
        {
            float2 uv_MainTex;
            fixed4 color : COLOR;
            float3 worldPos;
        };

        half4 LightingInterior (SurfaceOutputStandard s, float3 viewDir, UnityGI gi)
        {
            half4 c = LightingStandard(s, viewDir, gi);
            #ifdef _SHEEN
                half rim = 1 - saturate(dot(s.Normal, viewDir)); rim = rim * rim * rim;
                c.rgb += _Sheen * rim * _SheenColor.rgb * s.Albedo * (gi.indirect.diffuse + gi.light.color * saturate(dot(s.Normal, gi.light.dir)));
            #endif
            return c;
        }

        // where the ray from p along r leaves the turned box of the room, seen from the place of the probe
        float3 RoomRay (float3 r, float3 p, float3 probe)
        {
            float3 d = p - _RoomCentre.xyz;
            float2 x = float2(_RoomAxis.x, -_RoomAxis.y), z = _RoomAxis.yx;
            float3 lp = clamp(float3(dot(d.xz, x), d.y, dot(d.xz, z)), -_RoomHalf.xyz, _RoomHalf.xyz);
            float3 away = 1 / (float3(dot(r.xz, x), r.y, dot(r.xz, z)) + 1e-5);
            float3 t = abs(away) * _RoomHalf.xyz - lp * away;
            return p + r * min(min(t.x, t.y), t.z) - probe;
        }

        void LightingInterior_GI (SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
        {
            gi = UnityGI_Base(data, s.Occlusion, s.Normal);
            #if defined(UNITY_PASS_FORWARDBASE)
                #ifdef _GLOSSYREFLECTIONS_OFF
                    gi.indirect.specular = unity_IndirectSpecColor.rgb;
                #else
                    UNITY_GLOSSY_ENV_FROM_SURFACE(g, s, data);
                    if (_RoomHalf.x > 0) g.reflUVW = RoomRay(g.reflUVW, data.worldPos, unity_SpecCube0_ProbePosition.xyz);
                    gi.indirect.specular = Unity_GlossyEnvironment(UNITY_PASS_TEXCUBE(unity_SpecCube0), data.probeHDR[0], g);
                    #ifdef UNITY_SPECCUBE_BLENDING
                        UNITY_BRANCH
                        if (data.boxMin[0].w < 0.99999)
                            gi.indirect.specular = lerp(Unity_GlossyEnvironment(UNITY_PASS_TEXCUBE_SAMPLER(unity_SpecCube1, unity_SpecCube0), data.probeHDR[1], g), gi.indirect.specular, data.boxMin[0].w);
                    #endif
                #endif
                half lit = saturate(dot(gi.indirect.diffuse, half3(0.3h, 0.59h, 0.11h)) / _MirrorFullAt);
                gi.indirect.specular *= _Mirror * lit;
                #if defined(LIGHTMAP_ON) && defined(DIRLIGHTMAP_COMBINED)
                    float3 dir = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy).xyz * 2 - 1;
                    half3 col = DecodeLightmap(UNITY_SAMPLE_TEX2D(unity_Lightmap, data.lightmapUV.xy));
                #elif UNITY_SHOULD_SAMPLE_SH && !defined(LIGHTMAP_ON)
                    float3 dir = unity_SHAr.xyz * 0.3 + unity_SHAg.xyz * 0.59 + unity_SHAb.xyz * 0.11;
                    half3 col = max(0, half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w));
                    dir /= max(1e-3, dot(col, half3(0.3h, 0.59h, 0.11h)) + length(dir));
                    col *= 1.6h;
                #else
                    float3 dir = 0; half3 col = 0;
                #endif
                float square = dot(dir, dir), unit = rsqrt(max(square, 1e-6)), focus = saturate(square * unit);
                float3 l = dir * unit, h = normalize(l + data.worldViewDir);
                // a lamp is not a point: the less directed the light, the wider the highlight
                float rough = max(1 - s.Smoothness, 0.12); rough = lerp(saturate(rough + 0.35), rough, focus); rough *= rough;
                float nh = saturate(dot(s.Normal, h)), lh = saturate(dot(l, h));
                // GGX and its visibility term, square root of both: Gamma project, as BRDF1_Unity_PBS does it
                float spec = rough * rsqrt(max(0.1, lh * lh) * (rough * 4 + 2)) / (nh * nh * (rough * rough - 1) + 1.00001);
                // indirect.specular is multiplied with the Fresnel term of the surface afterwards
                gi.indirect.specular += _BakedSpec * min(spec, 6) * saturate(dot(s.Normal, l)) * focus * col;
                #ifdef _LAMPS
                    // in the shade of a table there is no lamp to see
                    gi.indirect.specular += _Lamps * (0.25 + 0.75 * lit) * IwRoomLamps(data.worldPos, s.Normal, data.worldViewDir, s.Smoothness);
                #endif
            #endif
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 t = tex2D(_MainTex, IN.uv_MainTex), c = t * _Color;
            #ifdef _ALPHATEST_ON
                clip(c.a - _Cutoff);
            #endif
            o.Albedo = min(c.rgb * IN.color.rgb, 0.95h);
            o.Metallic = _Metallic;
            o.Smoothness = clamp(_Glossiness + _GlossVary * (dot(t.rgb, fixed3(0.3, 0.59, 0.11)) - _GlossMiddle), 0.05, 0.96);     // joints and scratches are dull
            o.Smoothness = _GlossVary > 0 ? o.Smoothness : _Glossiness;
            #ifdef _WEAR
                float2 at = IN.worldPos.xz - _WearRect.xy;                                                                    // the room's axes as in RoomRay: x along the front, y to the back
                fixed3 wear = tex2D(_WearMap, float2(dot(at, float2(_RoomAxis.x, -_RoomAxis.y)), -dot(at, _RoomAxis.yx)) * _WearRect.zw).rgb;
                o.Albedo = min(o.Albedo * (1 + wear.b * _WearHow.z), 0.95h) * lerp(fixed3(1, 1, 1), fixed3(0.36, 0.31, 0.25), wear.r * _WearHow.x);
                o.Smoothness *= 1 - saturate(wear.g * _WearHow.y + wear.r * 0.35h);
            #endif
            #ifdef _NORMALMAP
                o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            #ifdef _EMISSION
                o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb * IN.color.rgb;
            #endif
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
