// IwHousePart.shader  -  all small parts of the houses in one material: window frames, gutters, pipes, rails, steps, boxes, pots, cloth (asset quality round 1, P0).
// Every face says in the mesh what it is (written by Tools/world/blender/bldg/shade.py, read there for the exact meaning):
//   vertex colour  R how open the corner is, G number of the piece, B wear, A number of the paint
//   UV 0, UV 2     metres from the left and lower, right and upper side of the face (UV 1 is the lightmap's). d = a free edge, -(d + 2 mm) = the side touches something, d + 1 = neither;
//                  900 as the last one = a facet of something round: the second number runs on round the piece
// and the paint finds in _MainTex its colour, in _PartsTable (core.write_parts) metal, gloss, finish, size, bevel, wear. The finish picks a square of two picture arrays that repeat in metres:
//   _FinishRelief  R, G slope, B height, A gloss        _FinishTone  RGB tone, A the order in which the places of the surface wear
// From these: edges that catch the light as if they had a radius, relief, chips and rust that start at edges, dirt in contacts, dust on level faces, drip lines and run-off on upright ones.
// The normal is bent in world space from the slopes of the metres on the screen, so the mesh needs no tangents (IwMeshTrim takes them away) and o.Normal is never written.
// What is smaller than a pixel fades out: edges are drawn at least 3/4 pixel wide and as much weaker; pictures by their own small versions; worn places turn into their mean.
// Light: Unity's Standard (lightmap with direction, shadowmask, probes) plus the mirrored sky of IwSkyMirror.cginc and a highlight of the baked lamps (as IW/Town), so metal is metal at night too.
Shader "Iwatsuki/House Part"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        [NoScaleOffset] _MainTex ("Paints, 16 x 16", 2D) = "white" {}
        [NoScaleOffset] _PartsTable ("What the paints are", 2D) = "gray" {}
        [NoScaleOffset] _FinishRelief ("Finishes: slope, height, gloss", 2DArray) = "" {}
        [NoScaleOffset] _FinishTone ("Finishes: tone, order of wear", 2DArray) = "" {}
        [NoScaleOffset] _TownNoise ("Noise", 2D) = "gray" {}
        _Glossiness ("Smoothness, times the paint's", Range(0, 2)) = 1
        _Metallic ("Metallic, times the paint's", Range(0, 1)) = 1
        _DustColor ("Dust", Color) = (0.40, 0.37, 0.31, 1)
        _GrimeColor ("Dirt in corners, run-off (multiplies)", Color) = (0.40, 0.36, 0.30, 1)
        _Dirt ("Strength of all dirt", Range(0, 2)) = 1
        _Relief ("Strength of the relief", Range(0, 3)) = 1
        _Edge ("Strength of the light on edges", Range(0, 2)) = 1
        _Ao ("Strength of the corner shade", Range(0, 1.5)) = 1
        _LampStreak ("Highlight of the baked lamps", Range(0, 4)) = 1
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
        [HideInInspector] _Cutoff ("", Float) = 0.5
        [HideInInspector] _EmissionColor ("", Color) = (0, 0, 0)
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Part fullforwardshadows vertex:vert nofog nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.5
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _PartsTable, _TownNoise;
        UNITY_DECLARE_TEX2DARRAY(_FinishRelief); UNITY_DECLARE_TEX2DARRAY(_FinishTone);
        fixed4 _Color, _DustColor, _GrimeColor;
        half _Glossiness, _Metallic, _Dirt, _Relief, _Edge, _Ao, _LampStreak;

        // paint: colour, open. look: metal, finish, gloss below, gloss. form: size / 2 m, bevel / 16 mm, relief / 2, sharp. under: colour below, readiness x wear. dirt: piece, dust, bleed, wear
        struct Input { float4 side; float3 rel; float3 worldPos; float3 worldNormal; half4 paint, look, form, under, dirt; };

        struct SurfaceOutputPart
        {
            fixed3 Albedo; float3 Normal; half3 Emission; half Metallic; half Smoothness; half Occlusion; fixed Alpha;
            float3 Bent;         // the normal of the light: relief and round edges
            half Mirror;         // how much of the surroundings this place can mirror
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float n = floor(v.color.a * 255.0 + 0.5), row = floor(n / 16.0); float2 cell = (float2(n - row * 16.0, row) + 0.5) / 16.0, q = cell * 0.5;
            half4 c = tex2Dlod(_MainTex, float4(cell.x, 1.0 - cell.y, 0, 0)), z = tex2Dlod(_PartsTable, float4(q.x + 0.5, 0.5 - q.y, 0, 0));
            o.look = tex2Dlod(_PartsTable, float4(q.x, 1.0 - q.y, 0, 0)); o.form = tex2Dlod(_PartsTable, float4(q.x + 0.5, 1.0 - q.y, 0, 0)); o.under = tex2Dlod(_PartsTable, float4(q.x, 0.5 - q.y, 0, 0));
            o.under.a *= v.color.b; o.dirt = half4(v.color.g, z.g, z.b, v.color.b); o.paint = half4(c.rgb * _Color.rgb * (1.0h + 0.25h * z.r * (v.color.g * 2.0h - 1.0h)), v.color.r);
            o.side = float4(v.texcoord.xy, v.texcoord2.xy); o.rel = mul(unity_ObjectToWorld, v.vertex).xyz - _WorldSpaceCameraPos;
        }

        // the highlight of Unity's BRDF2 in Gamma space (as in IW/Town), without its peak: thin parts would sparkle
        half PartLobe (float3 n, float3 l, float3 v, half r)
        {
            float3 h = normalize(l + v); float nh = saturate(dot(n, h));
            return min(r / (max(0.32h, saturate(dot(l, h))) * (1.5h + r) * (nh * nh * (r * r - 1.0) + 1.00001)), 4.0h);
        }

        void surf (Input IN, inout SurfaceOutputPart o)
        {
            float4 s = IN.side, d = abs(s); half size = IN.form.r * 2.0h, bevel = max(IN.form.g * 0.016h, 0.0001h), sharp = IN.form.a, open = saturate(1.0h - _Ao * (1.0h - IN.paint.a)), age = IN.dirt.a, piece = IN.dirt.r;
            float3 n = normalize(IN.worldNormal);
            // ---- metres per pixel along the face and across it, and the two directions in the world
            float2 ax = ddx(s.xy), ay = ddy(s.xy); float3 px = ddx(IN.rel), py = ddy(IN.rel); float det = ax.x * ay.y - ax.y * ay.x; det = abs(det) < 1e-12 ? 0.0 : 1.0 / det;       // 0: a face without metres (an old mesh) stays smooth
            float3 T = (px * ay.y - py * ax.y) * det, B = (py * ax.x - px * ay.x) * det; T -= n * dot(n, T); B -= n * dot(n, B); T /= max(length(T), 1e-6); B /= max(length(B), 1e-6);
            half2 foot = min(abs(ax) + abs(ay), 0.5); half far_ = saturate(max(foot.x, foot.y) * 128.0h / size - 0.25h);
            // ---- pictures
            float3 at = float3(s.xy / size + piece * float2(7.31, 3.77), floor(IN.look.g * 16.0h));
            half4 relief = UNITY_SAMPLE_TEX2DARRAY(_FinishRelief, at), tone = UNITY_SAMPLE_TEX2DARRAY(_FinishTone, at);
            half up = n.y, level = saturate(up * 1.6h - 0.5h), side = saturate(1.2h - 1.6h * abs(up));
            float2 q = level > 0.0h ? IN.worldPos.xz : float2(abs(n.x) > abs(n.z) ? IN.worldPos.z : IN.worldPos.x, IN.worldPos.y);
            if (s.w > 500.0) q = float2(d.x * saturate(1.1 - 1.2 * T.y * T.y), IN.worldPos.y);             // round: along the piece, so that nothing breaks where the axes of the world change
            q.x += piece * 13.7;
            half4 a = tex2D(_TownNoise, q * 0.83), b = tex2D(_TownNoise, float2(q.x * 0.41 + 0.37, q.y * 0.17));
            // ---- sides: x left, y lower, z right, w upper; near a free edge, near something it touches
            half4 wide = half4(foot, foot) * 0.75h, r = max(bevel, wide), free_ = step(0.0, s), k = saturate(1.0 - d / r) * free_ * saturate(bevel / r) * _Edge;
            half4 rub = saturate(1.0 - d / max(0.012h, wide * 2.0h)) * free_, seam = max(0.006h, wide * 2.0h), corner = saturate(1.0 - (d - 0.002) / seam) * (0.006h / seam) * (1.0h - free_), damp = saturate(1.0 - d / 0.05) * (1.0h - free_);
            half edge = max(max(rub.x, rub.z), max(rub.y, rub.w)), joint = max(max(corner.x, corner.z), max(corner.y, corner.w)), wet = max(max(damp.x, damp.z), max(damp.y, damp.w));
            // ---- worn places: more of them where the piece is old, at its edges, low down, where water stands; the picture says in which order the spots go
            half v = IN.under.a, much = 0.2h + lerp(1.6h, 3.2h * a.r, sharp) * b.r, worn = saturate(v * v * lerp(0.55h, 0.12h, sharp) * much + v * v * level * (0.35h - 0.25h * sharp) + v * edge * edge * (0.10h + 0.40h * a.g) * lerp(0.5h + 0.5h * much, min(much * much, 1.6h), sharp) + v * wet * 0.22h * (0.2h + a.r) + v * rub.y * side * 0.18h);
            half soft_ = lerp(0.60h, 0.045h, sharp) + 0.25h * far_, gone = lerp(saturate((worn * (1.0h + soft_) - tone.a) / soft_), worn, far_);
            half3 c = IN.paint.rgb * lerp(tone.rgb * 2.0h, 1.0h, far_ * 0.5h); half gloss = IN.look.a, metal = IN.look.r;
            half halo = saturate((worn * (1.0h + soft_) + 0.10h - tone.a) * 10.0h) * sharp * IN.dirt.b * saturate(v * 2.0h) * (1.0h - far_);          // rust creeps under the paint round a chip
            c = lerp(c, c * 0.45h + IN.under.rgb * 0.55h, halo * 0.6h);
            c = lerp(c, IN.under.rgb * (tone.rgb * (2.0h - 2.0h * sharp) + (0.6h + 0.8h * a.g) * (0.55h + 0.9h * relief.b) * sharp), gone);                 // what only ages keeps its grain, what chips shows something else
            gloss = lerp(gloss * min(relief.a * 2.0h, 1.5h), IN.look.b, gone); metal *= 1.0h - gone;
            c *= 1.0h + edge * (1.0h - gone) * 0.10h * _Edge;                                                                        // rubbed: a little lighter
            // ---- dirt: run-off on upright faces, what is below runs down with it, corners, the drop line at the lower edge, dust on level faces
            half run = side * saturate(b.b * 1.8h - 0.35h), drip = side * saturate(1.0 - d.y / max(0.010h, wide.y * 2.0h)) * free_.y * saturate(0.010h / max(wide.y * 2.0h, 0.010h));
            c = lerp(c, IN.under.rgb * 1.15h, saturate(IN.dirt.b * v * run * (0.25h + 0.5h * a.g)));
            half grime = saturate((run * age * 0.30h + drip * (0.15h + 0.55h * age) + joint * (0.35h + 0.45h * age) + wet * wet * 0.35h * age * (0.4h + a.r) + (1.0h - open) * (0.12h + 0.40h * age) * (0.5h + 0.9h * a.g)) * _Dirt);
            half dust = saturate(level * IN.dirt.g * (0.10h + 0.75h * age) * saturate(0.25h + 0.9h * a.r + 0.5h * (0.5h - relief.b) + 0.4h * wet) * _Dirt);
            c *= lerp(half3(1.0h, 1.0h, 1.0h), _GrimeColor.rgb, grime); c = lerp(c, _DustColor.rgb * (0.75h + 0.5h * a.g), dust);
            half dull = saturate(grime * 0.8h + dust); gloss *= 1.0h - 0.65h * dull; metal *= 1.0h - 0.8h * dull;
            // ---- the normal: slopes of the picture and round free edges
            float2 bend = (relief.rg * 2.0 - 1.0) * (IN.form.b * 2.0h * _Relief * (1.0h - 0.6h * dust)) + float2(sign(s.x) * (k.z - k.x), sign(s.y) * (k.w - k.y)) * 0.8;
            o.Bent = normalize(n + T * bend.x + B * bend.y);
            o.Albedo = saturate(c * lerp(1.0h, open, 0.25h)); o.Metallic = metal * _Metallic; o.Smoothness = saturate(gloss * _Glossiness * (1.0h - 0.12h * far_)); o.Occlusion = open; o.Mirror = open * open * (1.0h - 0.6h * dull); o.Emission = 0.0h; o.Alpha = 1.0h;
        }

        SurfaceOutputStandard PartStd (SurfaceOutputPart s)
        {
            SurfaceOutputStandard std; UNITY_INITIALIZE_OUTPUT(SurfaceOutputStandard, std);
            std.Albedo = s.Albedo; std.Normal = s.Bent; std.Metallic = s.Metallic; std.Smoothness = s.Smoothness; std.Occlusion = s.Occlusion; std.Alpha = s.Alpha;
            return std;
        }

        half4 LightingPart (SurfaceOutputPart s, half3 viewDir, UnityGI gi) { return LightingStandard(PartStd(s), viewDir, gi); }

        // What a surface mirrors, for Standard to weigh by metal, gloss and angle: the scene's probes (by day), the sky of IwSkyMirror.cginc and the main direction of the baked lamps
        void LightingPart_GI (SurfaceOutputPart s, UnityGIInput data, inout UnityGI gi)
        {
            gi = UnityGI_Base(data, s.Occlusion, s.Bent);
            #ifdef UNITY_PASS_FORWARDBASE
                half rough = 1.0h - s.Smoothness, probes = max(unity_SpecCube0_HDR.x, unity_SpecCube1_HDR.x);
                // by day the probes show the sky already: only metal gets both. The 22 % of paint in Gamma space would lay a veil on dark railings at night: about a third of it
                half3 mirror = (probes > 0 ? s.Metallic : 0.07h + 0.65h * s.Metallic) * IwSkyTexel(reflect(-data.worldViewDir, s.Bent), s.Smoothness) * (_IwSkyMirror.x * IwMirrorOcclusion(gi.indirect.diffuse) * s.Mirror);
                UNITY_BRANCH
                if (probes > 0)
                {
                    Unity_GlossyEnvironmentData g = UnityGlossyEnvironmentSetup(s.Smoothness, data.worldViewDir, s.Bent, half3(0, 0, 0));
                    mirror += UnityGI_IndirectSpecular(data, s.Mirror, g);
                }
                #if defined(LIGHTMAP_ON) && defined(DIRLIGHTMAP_COMBINED)
                    half4 dir = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy); half3 to = dir.xyz - 0.5h;      // the same read as in UnityGI_Base
                    half directed = saturate(dot(s.Bent, to) / max(dir.w, 1e-4h));
                #else
                    half3 to = unity_SHAr.xyz * 0.3h + unity_SHAg.xyz * 0.59h + unity_SHAb.xyz * 0.11h; half directed = saturate(dot(s.Bent, to) / max(dot(half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w), half3(0.3h, 0.59h, 0.11h)), 1e-3h));
                #endif
                mirror += gi.indirect.diffuse * (_LampStreak * (0.35h + 0.65h * s.Metallic) * directed * PartLobe(s.Bent, normalize(to + 1e-4h), data.worldViewDir, rough * rough));
                gi.indirect.specular = mirror;
            #endif
        }
        ENDCG
    }
    FallBack "Diffuse"
}
