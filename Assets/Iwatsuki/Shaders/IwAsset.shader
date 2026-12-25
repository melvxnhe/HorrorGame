// IwAsset.shader  -  things with a texture set of their own (asset quality, phase AQ): baked from a high-poly and painted by Tools/world/blender/assetlib.py.
// Standard metallic lighting plus the mirrored sky (IwSkyMirror.cginc) steered by the pictures instead of one number per material:
//   _MainTex  colour (sRGB)          _BumpMap  normal (OpenGL, MikkTSpace)          _EmissionMap  light of its own
//             its alpha: holes with _ALPHATEST_ON; else (assetlib writes it, "_ColorMark") 1 = plain, 0.5 = no detail map here (stickers, prints, chrome, glaze), 0 = that and
//             the print glows (IW_GLOW_PRINT) or the film throws light back (IW_RETRO). A picture without alpha is plain everywhere
//   _MaskMap  linear: R metallic, G corners (occlusion), B where loose dirt gathers, A smoothness. _Metallic and _Glossiness multiply it (1 = as painted).
// Optional, each behind a keyword of its own, so nobody pays for what he does not use:
//   IW_DETAIL       _DetailMap for the last half metre: R colour, G normal y, B smoothness, A normal x, all around 0.5 (so its mips fade it out with distance)
//   IW_DIRT_WORLD   more dirt where the mask has some, by the place in the world: two cabinets of one kind are not equally dirty. Works for instanced, batched and
//                   lightmapped things; ONLY for things that stand still (on a moving one the dirt would swim): assetlib vary=0 leaves the keyword away
//   IW_TWOSIDED     both sides of a sheet are drawn (set _Cull 0 with it)          _ALPHATEST_ON  holes from the alpha of the colour picture
//   IW_GLOW_PRINT   light = _EmissionColor x _EmissionMap (may stay empty) x colour picture where its alpha is 0: a lit panel or display needs no second picture of its print
//   IW_SHEEN        cloth and velvet: the pile lights up at flat angles. Only where the mask is rough (smoothness under 0.35) and no metal, so wood and brass of the same set stay
//   IW_ROOM         a thing in the cafe: the room's own reflection probe on the turned box of the room and the pictures of the lamps (as IW/Interior with _LAMPS,
//                   IwRoomLamps.cginc) instead of the sky. Room box and strengths: assetlib entry(room=True)
//   IW_RETRO        film of traffic signs: throws light back to where it came from, so it is bright when a lit vehicle (_IwHeadLamp, IwTrafficSystem), a street
//                   lamp in the bake or a real light stands behind the viewer
// Metal: the evening and night scenes have no light from reflection probes (FR-86), so a metal would be black there. It gets the light that falls on the place
// (rough) or the mirrored sky (polished), in its own colour; by day the probes do it. Highlights are widened where the normal turns fast within a pixel
// (Tokuyoshi, Kaplanyan 2019), else thin edges sparkle in the grain.
// Baked light: a lightmapped thing takes its main direction from the directional lightmap, a probe-lit one from the probes; both get the same highlight.
// Texture reads: 3, with each option one more, and the sky.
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
        [Toggle(IW_GLOW_PRINT)] _GlowPrint ("Emission x colour picture where its alpha is 0", Float) = 0
        _Mirror ("Mirrored sky (IW_ROOM: room) x", Range(0, 2)) = 1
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
        [Toggle(IW_SHEEN)] _SheenOn ("Cloth, velvet", Float) = 0
        _Sheen ("Sheen", Range(0, 2)) = 0.6
        _SheenColor ("Sheen colour", Color) = (1, 1, 1, 1)
        [Toggle(IW_RETRO)] _RetroOn ("Film of traffic signs", Float) = 0
        _Retro ("Light thrown back", Range(0, 8)) = 2
        [Toggle(IW_ROOM)] _Room ("In the cafe", Float) = 0
        _BakedSpec ("Room: highlight of baked light", Range(0, 4)) = 0.6
        _MirrorFullAt ("Room: baked light at which it mirrors fully", Range(0.01, 1)) = 0.25
        _Lamps ("Room: pictures of the lamps", Range(0, 2)) = 1
        _RoomCentre ("Room: centre", Vector) = (0, 0, 0, 0)
        _RoomHalf ("Room: half size, 0 = no box", Vector) = (0, 0, 0, 0)
        _RoomAxis ("Room: cosine and sine of the yaw", Vector) = (1, 0, 0, 0)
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
        #pragma target 3.5
        #pragma multi_compile_instancing
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local IW_DETAIL
        #pragma shader_feature_local IW_DIRT_WORLD
        #pragma shader_feature_local IW_TWOSIDED
        #pragma shader_feature_local IW_GLOW_PRINT
        #pragma shader_feature_local IW_SHEEN
        #pragma shader_feature_local IW_RETRO
        #pragma shader_feature_local IW_ROOM
        #include "IwSkyMirror.cginc"
        #ifdef IW_ROOM
        #include "IwRoomLamps.cginc"
        #endif
        sampler2D _MainTex, _BumpMap, _MaskMap, _EmissionMap, _DetailMap, _TownNoise;
        fixed4 _Color, _DirtColor, _SheenColor; half4 _EmissionColor;
        half _Glossiness, _Metallic, _BumpScale, _Ao, _Mirror, _LampStreak, _DetailNormal, _DetailSmooth, _DetailColour, _DirtVary, _Cutoff, _Sheen, _Retro, _BakedSpec, _MirrorFullAt, _Lamps;
        float _DetailTiling; float4 _RoomCentre, _RoomHalf, _RoomAxis;
        #ifdef IW_RETRO
        float4 _IwHeadLamp[2], _IwHeadAim[2];                                                            // lit vehicles nearest to the viewer: place, strength; direction (IwTrafficSystem, only when a sign wants it)
        #endif

        struct Input { float2 uv_MainTex; float3 worldPos; float facing : VFACE; };

        // ------------------------------------------------------------ light
        inline half IwCalm(half3 n, half smoothness)                                                    // wider highlight where the normal turns within the pixel
        {
            half3 dx = ddx(n), dy = ddy(n);
            half rough = (1 - smoothness) * (1 - smoothness);
            return 1 - sqrt(sqrt(saturate(rough * rough + min(0.318 * (dot(dx, dx) + dot(dy, dy)), 0.18))));
        }

        // the baked light of the place, filled by the GI function, read by the light function: colour (as the constant term of a probe), direction it mostly comes from,
        // strength of that direction (0 in the dark - 1), directed share (0 light from everywhere - 1 one lamp)
        static half3 iwBakedColour = 0, iwBakedDir = 0, iwBack = 0; static half iwBakedAim = 0, iwBakedFocus = 0;

        inline void IwBakedMain(UnityGIInput data)
        {
            half3 d = 0, grey = half3(0.3, 0.59, 0.11); half len;
            #if defined(LIGHTMAP_ON)
                #ifdef DIRLIGHTMAP_COMBINED
                iwBakedColour = DecodeLightmap(UNITY_SAMPLE_TEX2D(unity_Lightmap, data.lightmapUV.xy)) * 0.6;       // 0.6: on a surface that looks at the lamp, against the same lamp in a probe (IW/Interior)
                d = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy).xyz * 2 - 1;
                #endif
                len = length(d); iwBakedFocus = saturate(len); iwBakedAim = saturate(len * dot(iwBakedColour, grey) * 8);
            #else
                iwBakedColour = max(0, half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w));
                d = unity_SHAr.xyz * 0.3 + unity_SHAg.xyz * 0.59 + unity_SHAb.xyz * 0.11;
                len = length(d); iwBakedFocus = len / max(dot(iwBakedColour, grey) + len, 1e-3); iwBakedAim = saturate(len * 6);
            #endif
            iwBakedDir = d / max(len, 1e-4);
        }

        #ifdef IW_ROOM
        // where the ray from p along r leaves the turned box of the room, seen from the place of the probe (as IW/Interior)
        float3 IwRoomRay(float3 r, float3 p, float3 probe)
        {
            float3 d = p - _RoomCentre.xyz;
            float2 x = float2(_RoomAxis.x, -_RoomAxis.y), z = _RoomAxis.yx;
            float3 lp = clamp(float3(dot(d.xz, x), d.y, dot(d.xz, z)), -_RoomHalf.xyz, _RoomHalf.xyz);
            float3 away = 1 / (float3(dot(r.xz, x), r.y, dot(r.xz, z)) + 1e-5);
            float3 t = abs(away) * _RoomHalf.xyz - lp * away;
            return p + r * min(min(t.x, t.y), t.z) - probe;
        }

        inline half3 IwRoomSpecular(SurfaceOutputIwMirror s, UnityGIInput data, half3 baked)
        {
            half3 spec = 0;
            #ifdef UNITY_PASS_FORWARDBASE
            Unity_GlossyEnvironmentData g = UnityGlossyEnvironmentSetup(s.Smoothness, data.worldViewDir, s.Normal, 0.04);
            if (_RoomHalf.x > 0) g.reflUVW = IwRoomRay(g.reflUVW, data.worldPos, unity_SpecCube0_ProbePosition.xyz);
            half lit = saturate(dot(baked, half3(0.3, 0.59, 0.11)) / _MirrorFullAt);                    // no dark corner shines
            spec = Unity_GlossyEnvironment(UNITY_PASS_TEXCUBE(unity_SpecCube0), data.probeHDR[0], g) * (s.Mirror * lit * s.Occlusion);
            float3 h = normalize(iwBakedDir + data.worldViewDir);                                        // the less directed the baked light, the wider its highlight
            float rough = max(1 - s.Smoothness, 0.12); rough = lerp(saturate(rough + 0.35), rough, iwBakedFocus); rough *= rough;
            float nh = saturate(dot(s.Normal, h)), lh = saturate(dot(iwBakedDir, h));
            float lobe = rough * rsqrt(max(0.1, lh * lh) * (rough * 4 + 2)) / (nh * nh * (rough * rough - 1) + 1.00001);
            spec += iwBakedColour * (1.6 * _BakedSpec * min(lobe, 6) * saturate(dot(s.Normal, iwBakedDir)) * iwBakedFocus);
            spec += IwRoomLamps(data.worldPos, s.Normal, data.worldViewDir, s.Smoothness) * (_Lamps * (0.25 + 0.75 * lit) * s.Occlusion);
            #endif
            return spec;
        }
        #endif

        #ifdef IW_RETRO
        inline half3 IwThrownBack(UnityGIInput data)                                                     // light that comes from behind the viewer: street lamps in the bake, lit vehicles
        {
            half b = saturate(dot(iwBakedDir, data.worldViewDir)); b *= b; b *= b;
            half3 sum = iwBakedColour * (b * iwBakedAim);
            for (int i = 0; i < 2; i++)
            {
                float3 l = _IwHeadLamp[i].xyz - data.worldPos; float d2 = max(dot(l, l), 1); l *= rsqrt(d2);
                half near = pow(saturate(dot(l, data.worldViewDir)), 60);                                // real film: 2 degrees; wider here, or nobody would ever stand right
                half cone = saturate((dot(-l, _IwHeadAim[i].xyz) - 0.80) * 6);
                sum += half3(1.0, 0.95, 0.86) * (near * cone * _IwHeadLamp[i].w * saturate(150 / d2));
            }
            return sum;
        }
        #endif

        inline half4 LightingIwAsset(SurfaceOutputIwMirror s, half3 viewDir, UnityGI gi)
        {
            s.Smoothness = IwCalm(s.Normal, s.Smoothness);
            half4 c = LightingStandard(IwStd(s), viewDir, gi);
            half nv = saturate(dot(s.Normal, viewDir));
            #if defined(UNITY_PASS_FORWARDBASE) && !defined(IW_ROOM)
            half flat1 = 1 - nv, g = s.Smoothness, flat3 = flat1 * flat1 * flat1;
            half3 r = reflect(-viewDir, s.Normal);
            half3 sky = IwSkyTexel(r, g) * (_IwSkyMirror.x * IwMirrorOcclusion(gi.indirect.diffuse) * s.Occlusion);
            // the nearest baked lamps as one broad highlight (as Iwatsuki/Prop), the sharper the smoother
            sky += iwBakedColour * (pow(saturate(dot(r, iwBakedDir)), 6 + 60 * g * g) * iwBakedAim * _LampStreak * s.Occlusion);
            half share = lerp(0.008 + 0.06 * g * g, 0.05 + 0.72 * g, flat3 * (1.3 - 0.3 * flat1)) * (1 - s.Metallic) * s.Mirror;       // paint, plastic, stone: as Prop at 0.4, as Paint at 0.75
            c.rgb = c.rgb * (1 - 0.5 * share) + sky * share;
            half3 bare = lerp(gi.indirect.diffuse, sky, saturate(1.3 * g - 0.15)) * lerp(s.Albedo, 1, flat3 * flat1 * g * 0.6);           // metal: see the head
            c.rgb += bare * (s.Metallic * saturate(2 * _IwSkyMirror.x - 1) * s.Mirror);
            #endif
            #ifdef IW_SHEEN
            half pile = 1 - nv; pile *= pile * pile * (1 - s.Metallic) * saturate(1.5 - 4 * s.Smoothness);
            c.rgb += _Sheen * pile * _SheenColor.rgb * s.Albedo * (gi.indirect.diffuse + gi.light.color * saturate(dot(s.Normal, gi.light.dir)));
            #endif
            #ifdef IW_RETRO
            half3 back = gi.light.color * pow(saturate(dot(gi.light.dir, viewDir)), 24);
            #ifdef UNITY_PASS_FORWARDBASE
            back += iwBack;
            #endif
            c.rgb += s.Albedo * back * (_Retro * s.Alpha * saturate(2.5 * nv - 0.6));                    // nothing left from 75 degrees on, as real film
            #endif
            return c;
        }

        inline void LightingIwAsset_GI(SurfaceOutputIwMirror s, UnityGIInput data, inout UnityGI gi)
        {
            s.Smoothness = IwCalm(s.Normal, s.Smoothness);
            #ifdef UNITY_PASS_FORWARDBASE
            IwBakedMain(data);
            #ifdef IW_RETRO
            iwBack = IwThrownBack(data);
            #endif
            #endif
            #ifdef IW_ROOM
            gi = UnityGI_Base(data, s.Occlusion, s.Normal);
            gi.indirect.specular = IwRoomSpecular(s, data, gi.indirect.diffuse);
            #else
            LightingStandard_GI(IwStd(s), data, gi);
            #endif
        }

        // ------------------------------------------------------------ surface
        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex);
            half mark = 1, grain = 1;
            #ifdef _ALPHATEST_ON
            clip(c.a * _Color.a - _Cutoff);
            #else
            mark = saturate(1 - 2 * c.a); grain = saturate(2 * c.a - 1);
            #endif
            c.rgb *= _Color.rgb;
            half4 m = tex2D(_MaskMap, IN.uv_MainTex);
            half smoothness = m.a * _Glossiness, side = 1;
            half2 fine = 0;
            #ifdef IW_DETAIL
            half4 d = (tex2D(_DetailMap, IN.uv_MainTex * _DetailTiling) * 2 - 1) * grain;
            fine = d.ag * _DetailNormal;
            smoothness += d.b * _DetailSmooth * (0.3 + m.a);
            c.rgb *= 1 + d.r * _DetailColour;
            #endif
            #ifdef IW_DIRT_WORLD
            // walls: along the wall and up; level faces: z shears the second axis, else a flat roof would get stripes
            half n = tex2D(_TownNoise, float2(IN.worldPos.x + IN.worldPos.z * 0.83, IN.worldPos.y * 0.7 + IN.worldPos.z * 0.43) * 0.31).g;
            half dirt = m.b * _DirtVary * saturate(n * 3 - 0.9);
            c.rgb = lerp(c.rgb, _DirtColor.rgb * (0.7 + 0.6 * n), dirt);
            smoothness *= 1 - 0.7 * dirt; m.r *= 1 - dirt; mark *= 1 - 0.5 * dirt;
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
            o.Albedo = c.rgb; o.Alpha = mark;                                                              // opaque: nobody sees the alpha, IW_RETRO reads it
            o.Metallic = m.r * _Metallic; o.Smoothness = saturate(smoothness);
            o.Occlusion = lerp(1, m.g, _Ao); o.Mirror = _Mirror;
            #ifdef _EMISSION
            o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
            #ifdef IW_GLOW_PRINT
            o.Emission *= c.rgb * mark;
            #endif
            #endif
        }
        ENDCG
    }
    FallBack "Standard"
}
