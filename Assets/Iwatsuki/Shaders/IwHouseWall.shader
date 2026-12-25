// IwHouseWall.shader  -  the walls of the houses: render, siding, metal, tiles, timber, concrete, foundations (asset update, buildings package F2).
// Surface shader on Unity's Standard lighting (Built-in, Forward): baked directional lightmap, shadowmask, probes, Meta pass; the shadow pass comes from the
// fallback. Nothing here is a colour grade: only albedo, normal and smoothness. Started from the wall part of IwTown.shader, which it replaces on houses.
//
// ONE MATERIAL PER FINISH, whatever the colour: what a wall is made of is the material, what it is painted in is a number in its vertex colour.
//   uv           metres on the wall: u along it, v up from the first board
//   colour R     how much rain reaches the place (0 under the eaves ... 1), G how damp it stays (north, shade, corners, foot), B age (0 new ... 1 neglected)
//   colour A     number of the tone, a column of _Tones: 0-124 the wall, +125 = its joint sealant (flat strip). 255, also what Unity gives a mesh without
//                colours, = no data: _Color, _Color2 and _Joint of the material, a middling wear
//   _Tones       rows from the top: colour, second colour, joints, sealant, (gloss / 2, chalking, difference from piece to piece / 2, -). Read in the vertex shader. Made by bldg_tex/wall_relief.py
//   _Relief      RG normal, B joints and pits, A tone between the second colour (0) and the colour (1)
//   _Grain       the same channels, 0.32 m: the skin that holds at an arm's length.     _Wave  5.3 m: what the lath left; A clouds
//   _Wear        4.2 m: R clouds, G ragged blotches, B runs of rain dirt, A hair cracks
//   _Cell        width, height, shift per row (parts of a width) of a tile, a sheet, a board; w = by how much of itself the picture jumps from one to the next
//                (metres, 0 = not): so a picture of 1.8 m does not repeat on a wall of 9 m
//   _Line        upright and level joints of large panels (ALC): period x, period y, half width in metres, how dark
// Light: the directional lightmap knows where most of the light of a texel comes from. Unity shades normals by it with half-Lambert, which leaves almost
// nothing of a relief of a millimetre in the light of a lamp beside the wall. Here that share gets its true n.l (_Rake) and a highlight, as the ground of
// IW/Town has one. A flat wall keeps its brightness exactly: the correction is 1 where the normal is the face's own.
// Cost: 4 texture reads in the pixel beside the lightmap (IW/Town's wall: 6).
Shader "Iwatsuki/House Wall"
{
    Properties
    {
        _Color ("Colour without vertex data", Color) = (0.8, 0.78, 0.72, 1)
        _Color2 ("Second colour without vertex data", Color) = (0.72, 0.69, 0.62, 1)
        _Joint ("Joints without vertex data", Color) = (0.45, 0.43, 0.40, 1)
        [NoScaleOffset] _Relief ("Relief: normal, joints, tone", 2D) = "gray" {}
        [NoScaleOffset] _Grain ("Grain (0.32 m)", 2D) = "gray" {}
        [NoScaleOffset] _Wave ("Waves and clouds (5.3 m)", 2D) = "gray" {}
        [NoScaleOffset] _Wear ("Clouds, blotches, runs, cracks (4.2 m)", 2D) = "gray" {}
        [NoScaleOffset] _Tones ("Tones", 2D) = "white" {}
        _Size ("Metres of the picture: width, height", Vector) = (1.28, 1.28, 0, 0)
        _Cell ("Piece: width, height, shift per row, jump of the picture (m)", Vector) = (100, 100, 0, 0)
        _CellTone ("Tone from piece to piece", Range(0, 0.6)) = 0
        _CellTilt ("Tilt from piece to piece", Range(0, 0.2)) = 0
        _Line ("Panel joints: period x, y, half width (m), dark", Vector) = (0, 0, 0, 0)
        _BumpScale ("Strength of the relief", Float) = 1
        _GrainScale ("Strength of the grain", Range(0, 2)) = 0.5
        _GrainTone ("Tone of the grain", Range(0, 1)) = 0.12
        _WaveScale ("Strength of the waves", Range(0, 4)) = 1
        _Cloud ("Clouds in the tone", Range(0, 1)) = 0.12
        _ToneGain ("Contrast between the two colours", Range(0, 2)) = 1
        _Pit ("Joints take their colour", Range(0, 1)) = 0.8
        _PitShade ("Joints lie in shade", Range(0, 1)) = 0.4
        _Glossiness ("Smoothness", Range(0, 1)) = 0.1
        [Gamma] _Metallic ("Metallic", Range(0, 1)) = 0
        _Soil ("Rain dirt", Range(0, 2)) = 1
        _Runs ("Runs of rain dirt", Range(0, 2)) = 1
        _Algae ("Algae", Range(0, 2)) = 1
        _Cracks ("Hair cracks", Range(0, 1)) = 0
        _SplashHeight ("Splash height (m)", Float) = 0.45
        _SoilColor ("Dirt (times the wall)", Color) = (0.66, 0.62, 0.55, 1)
        _AlgaeColor ("Algae", Color) = (0.35, 0.375, 0.17, 1)
        _Rake ("True n.l in the baked light", Range(0, 1)) = 0.9
        [HideInInspector] _MainTex ("", 2D) = "white" {}
        [HideInInspector] [Normal] _BumpMap ("", 2D) = "bump" {}
        [HideInInspector] _EmissionColor ("", Color) = (0, 0, 0, 1)
        [HideInInspector] _EmissionMap ("", 2D) = "white" {}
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
        LOD 300

        CGPROGRAM
        #pragma surface surf Wall fullforwardshadows vertex:vert nodynlightmap nofog noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.5
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _GLOSSYREFLECTIONS_OFF
        #include "UnityPBSLighting.cginc"

        sampler2D _Relief, _Grain, _Wave, _Wear, _Tones;
        half4 _Color, _Color2, _Joint, _SoilColor, _AlgaeColor;
        float4 _Size, _Cell, _Line;
        half _CellTone, _CellTilt, _BumpScale, _GrainScale, _GrainTone, _WaveScale, _Cloud, _ToneGain, _Pit, _PitShade, _Glossiness, _Metallic, _Soil, _Runs, _Algae, _Cracks, _SplashHeight, _Rake;

        struct Input
        {
            float3 worldPos;
            float4 wall;            // xy metres on the wall, z gloss, w 1 = a strip of sealant
            half4 c0;               // colour, rain
            half4 c1;               // second colour, damp
            half4 c2;               // joints, age
            half3 sun;              // x how much sun bleaches this face, y 1 on an upright face, z difference from piece to piece
        };

        struct SurfaceOutputWall
        {
            fixed3 Albedo; float3 Normal; half3 Emission; half Metallic; half Smoothness; half Occlusion; fixed Alpha;
        };

        half4 Tone (float number, float row)
        {
            return tex2Dlod(_Tones, float4((number + 0.5) / 128.0, 1.0 - (row + 0.5) / 8.0, 0, 0));
        }

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 n = UnityObjectToWorldNormal(v.normal);
            float number = floor(v.color.a * 255.0 + 0.5);
            o.wall = float4(v.texcoord.xy, _Glossiness, 0);
            o.sun = half3(0, saturate(1.6 - 2.0 * abs(n.y)), 1);
            if (number > 254.5)
            {
                o.c0 = half4(_Color.rgb, 0.35); o.c1 = half4(_Color2.rgb, 0.12); o.c2 = half4(_Joint.rgb, 0.35);
            }
            else
            {
                float strip = step(124.5, number), column = number - 125.0 * strip;
                half4 par = Tone(column, 4);
                o.c0 = half4(lerp(Tone(column, 0).rgb, Tone(column, 3).rgb, strip), v.color.r);
                o.c1 = half4(lerp(Tone(column, 1).rgb, Tone(column, 3).rgb, strip), v.color.g);
                o.c2 = half4(Tone(column, 2).rgb, v.color.b);
                o.wall.z = saturate(lerp(_Glossiness * par.r * 2.0, 0.22, strip)); o.wall.w = strip;
                o.sun.x = par.g * saturate(-0.8 * n.z - 0.45 * n.x + 0.25 * n.y + 0.1); o.sun.z = par.b * 2.0;      // south and west (x east, z north)
            }
        }

        float2 Hash (float2 p)
        {
            float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy);
        }

        SurfaceOutputStandard WallStd (SurfaceOutputWall s)
        {
            SurfaceOutputStandard o;
            o.Albedo = s.Albedo; o.Normal = s.Normal; o.Emission = s.Emission; o.Metallic = s.Metallic; o.Smoothness = s.Smoothness; o.Occlusion = s.Occlusion; o.Alpha = s.Alpha;
            return o;
        }

        half4 LightingWall (SurfaceOutputWall s, float3 viewDir, UnityGI gi)
        {
            return LightingStandard(WallStd(s), viewDir, gi);
        }

        // No probe is read where its intensity is 0 (evening, night)
        void LightingWall_GI (SurfaceOutputWall s, UnityGIInput data, inout UnityGI gi)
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
            #if defined(UNITY_PASS_FORWARDBASE) && defined(LIGHTMAP_ON) && defined(DIRLIGHTMAP_COMBINED)
                half4 dir = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy);      // the same read as in UnityGI_Base
                half3 to = dir.xyz * 2.0h - 1.0h;                       // its length: how much of the light has a direction
                half share = length(to); to /= max(share, 1e-3h);
                half flat = max(dir.w * 2.0h - 1.0h, 0.0h) / max(share, 1e-3h);           // n.l of the bare wall: w is its half-Lambert
                half nl = saturate(dot(s.Normal, to));
                half half0 = 0.5h + 0.5h * share * dot(s.Normal, to);
                half raked = sqrt(min(nl / max(flat, 0.18h), 3.0h)) * max(dir.w, 1e-2h) / max(half0, 1e-2h);          // sqrt: the lightmap is gamma encoded
                half f = saturate(share * 1.35h - 0.15h) * _Rake * smoothstep(0.0h, 0.18h, flat);
                gi.indirect.diffuse *= lerp(1.0h, raked, f);
                float3 h = normalize(to + data.worldViewDir);
                half rough = 1.0h - s.Smoothness, r = rough * rough;
                float nh = saturate(dot(s.Normal, h));
                half lobe = r / (max(0.32h, saturate(dot(to, h))) * (1.5h + r) * (nh * nh * (r * r - 1.0) + 1.00001));      // V * D * F of a GGX lobe in Gamma space (BRDF2)
                gi.indirect.specular += gi.indirect.diffuse * (0.75h * share * nl * min(lobe, 12.0h));
            #endif
        }

        void surf (Input IN, inout SurfaceOutputWall o)
        {
            float2 m = IN.wall.xy, high = float2(m.x, IN.worldPos.y);
            half strip = IN.wall.w, rain = IN.c0.a, damp = IN.c1.a, age = IN.c2.a, upright = IN.sun.y;

            // the piece this pixel is on; far away, where pieces are smaller than a pixel, it has no say
            float2 at = m / _Cell.xy, wide = fwidth(at);
            half near = saturate(1.7 - 1.7 * max(wide.x, wide.y));
            float row = floor(at.y); at.x += row * _Cell.z;
            float2 chance = Hash(float2(floor(at.x), row) + 17.0);
            float2 pm = m; pm.x += floor(chance.y * 12.0) * _Cell.w;

            half4 r = tex2Dgrad(_Relief, pm / _Size.xy, ddx(m) / _Size.xy, ddy(m) / _Size.xy);
            half4 g = tex2D(_Grain, m * 3.125);
            half4 w = tex2D(_Wave, high * 0.1887);
            half4 e = tex2D(_Wear, high * 0.2381);
            r = lerp(r, half4(0.5h, 0.5h, 0.0h, 0.5h), strip);

            // joints of large panels, drawn as wide as a pixel at least and lighter instead
            float2 per = max(_Line.xy, 1e-3), d = abs(frac(m / per + 0.5) - 0.5) * per, px = fwidth(m) * 0.5 + 1e-4, hw = max(_Line.zz, px);
            half2 l2 = saturate((hw + px - d) / (2.0 * px)) * (_Line.zz / hw) * step(1e-3, _Line.xy);
            half joint = max(r.b, max(l2.x, l2.y) * _Line.w * (1.0h - strip));

            half t = saturate(0.5h + (r.a - 0.5h) * _ToneGain + (w.a - 0.5h) * _Cloud);
            half3 c = lerp(IN.c1.rgb, IN.c0.rgb, t);
            c *= 1.0h + ((chance.x - 0.5h) - step(0.94h, chance.y) * 0.35h) * _CellTone * IN.sun.z * near * (1.0h - strip);
            c = lerp(c, IN.c2.rgb, joint * _Pit * (1.0h - strip));
            c *= 1.0h + (g.a - 0.5h) * _GrainTone;

            // --- wear, by cause. Rain carries dirt down where it reaches the wall; under the eaves the first colour stays
            half load = rain * saturate(0.35h + 0.9h * e.r) * age * _Soil;
            half runs = e.b * rain * saturate(age * 2.6h - 1.05h) * _Runs;
            half soil = saturate(load * 0.62h + runs * 0.75h) * upright;
            // the sun bleaches the binder on south and west faces: paler, greyer, dull
            half chalk = IN.sun.x * age * (0.5h + 0.7h * e.r);
            half lum = dot(c, half3(0.3h, 0.59h, 0.11h));
            c = lerp(c, lerp(lum.xxx, c, 0.45h) * 1.06h + 0.035h, saturate(chalk * 0.75h));
            c *= lerp(1.0h, _SoilColor.rgb, soil * (0.75h + 0.5h * joint));
            // splashes from the ground, strong to 0.25 m, gone at 0.6, with a ragged edge
            half splash = saturate(1.0h - IN.worldPos.y / (_SplashHeight * (0.55h + 1.1h * e.r)));
            splash *= splash * (0.45h + 0.9h * e.g) * upright * (0.45h + 0.55h * age);
            c *= lerp(1.0h, _SoilColor.rgb * 0.92h, saturate(splash));
            // algae: a film where it stays damp, thick in pits and joints, thin and mottled at its rim; none on a wall that dries
            half wet = saturate(damp * 2.1h + (e.r - 0.5h) * 1.0h + joint * 0.12h - 0.95h); wet *= 1.7h - 0.7h * wet;
            half green = saturate(wet * (0.35h + 1.3h * e.g) * (0.8h + 0.4h * joint)) * _Algae * (0.4h + 0.6h * age);
            c = lerp(c, _AlgaeColor.rgb * (0.55h + 0.45h * lum + 0.35h * (g.a - 0.5h)), saturate(green) * 0.66h);
            half crack = e.a * _Cracks * saturate(age * 2.2h - 0.75h) * (1.0h - strip);
            c *= 1.0h - 0.55h * crack;

            o.Albedo = min(c, 0.92h);
            o.Metallic = _Metallic * (1.0h - soil) * (1.0h - strip);
            o.Smoothness = saturate(IN.wall.z * (1.0h - 0.55h * joint) * (1.0h - 0.6h * saturate(chalk + soil + splash + green)) * (1.0h + 0.3h * (g.a - 0.5h)));
            o.Occlusion = 1.0h - _PitShade * joint;
            #ifdef _NORMALMAP
                half2 n = (r.rg * 2.0h - 1.0h) * _BumpScale + (g.rg * 2.0h - 1.0h) * _GrainScale + (w.rg * 2.0h - 1.0h) * _WaveScale + (chance.yx - 0.5h) * (_CellTilt * near);
                o.Normal = normalize(half3(n, sqrt(saturate(1.0h - dot(n, n))) + 1e-3h));
            #endif
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
