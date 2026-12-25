// IwFoliage.shader ("IW/Foliage")  -  every leaf, blade, petal and vine of the town (graphics loop GR-4, FR-190; second version: asset quality update, AQ-B2).
// One face is drawn from both sides (Cull Off) with the same vertex normal, because the generators bend the normals outwards from the body of the plant
// (Tools/world/blender/nature_trees.py soften()): a crown shades like a soft body, not like loose paper. The relief of the single leaf lies on top of it,
// from _SurfTex: R, G = normal (x right, y up), B = light through the leaf (0.5 = an ordinary leaf, 0 = wood), A = gloss. Its frame comes from the change of
// position and UV over the pixel: the mesh needs only one normal and one UV per corner (IwMeshTrim).
// Light: wrapped diffuse + light that comes THROUGH the leaf (sun, lamps: strongest when the eye looks towards the light; probes: the light on the far
// side, from the same probe sample) + a sheen: a highlight per lamp, and for baked lamps the probe light read along the mirrored view.
// Vertex colour: R = openness (1 free, 0 deep in the plant), G = 1 - wind weight, B = 1 - dryness, A = phase of the branch. White = safe default.
// Wind: global _IwWind (xy direction, z strength, w seconds) and _IwPush (feet of the player: xyz, w = strength) from Scripts/IwWind.cs. Both stay 0 in
// the editor and in the capture tool = no movement. Three scales: gusts that travel over the town, the swing of a branch, the flutter of a leaf.
// Alpha: the mips keep their coverage (import setting) and the edge is sharpened to one pixel, so far crowns neither thin out nor sparkle.
// The bench (Tools/world/plants/bench.py) carries a copy of this maths in GLSL: change both.
Shader "IW/Foliage"
{
    Properties
    {
        _Color ("Colour", Color) = (1,1,1,1)
        _MainTex ("Leaves (RGB) coverage (A)", 2D) = "white" {}
        _SurfTex ("Relief (RG), light through (B), gloss (A)", 2D) = "grey" {}
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
        _Bump ("Relief", Range(0,2)) = 0
        _Gloss ("Gloss of the waxy side", Range(0,1)) = 0
        _Trans ("Light through the leaf", Range(0,2)) = 0.7
        _TransTint ("Colour of that light", Color) = (0.95,1.0,0.60,1)
        _Under ("Paler underside", Range(0,1)) = 0
        _UnderTint ("Colour of the underside", Color) = (0.55,0.60,0.48,1)
        _Dust ("Dust of the road", Range(0,1)) = 0
        _Wrap ("Wrap of the diffuse light", Range(0,1)) = 0.4
        _Inside ("Brightness deep in the crown", Range(0,1)) = 0.35
        _Variation ("Colour variation over the town", Range(0,1)) = 0.5
        _Sway ("Wind sway (m)", Range(0,0.2)) = 0.04
        _Flutter ("Wind flutter (m)", Range(0,0.05)) = 0.012
        _Give ("How far it gives way to the player (m)", Range(0,0.5)) = 0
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
        #pragma surface surf IwFoliage vertex:vert addshadow fullforwardshadows keepalpha nofog nodynlightmap dithercrossfade exclude_path:deferred exclude_path:prepass
        #pragma target 3.5
        #include "UnityPBSLighting.cginc"

        sampler2D _MainTex, _SurfTex;
        float4 _MainTex_TexelSize;
        fixed4 _Color, _TransTint, _UnderTint;
        half _Cutoff, _Trans, _Wrap, _Inside, _Variation, _Bump, _Gloss, _Under, _Dust;
        float _Sway, _Flutter, _Give;
        float4 _IwWind, _IwPush;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float3 worldNormal;
            fixed facing : VFACE;
            half4 leaf;                       // rgb = tint of this plant, a = openness
        };

        struct SurfaceOutputIwFoliage
        {
            fixed3 Albedo;
            half3 Normal;                     // the bent normal of the vertex
            fixed3 Emission;
            fixed Alpha;
            half3 Leaf;                       // with the relief of the leaf
            half Open;                        // one member per line: the source parser of the surface shader generator is an old one
            half Through;
            half Gloss;
        };

        // Offset in metres. A gust is a wide wave that travels with the wind (one passes in about 6 s, 25 m wide): a field of grass shows it, a crown leans as
        // one body. The branch swings in its own phase, the leaf flutters at about 1.4 Hz and more in a gust.
        float3 IwWindOffset (float3 wp, half weight, half phase, float flutterFade)
        {
            float t = _IwWind.w;
            float2 dir = _IwWind.xy;
            float along = dot(wp.xz, dir), across = dot(wp.xz, float2(-dir.y, dir.x));
            float g = sin(along * 0.25 - t * 1.05 + sin(across * 0.13) * 1.7) * 0.5 + 0.5;
            float gust = g * g * 0.8 + 0.2;                                                                // 0.2 .. 1
            float ph = dot(wp.xz, float2(0.21, 0.17)) + phase * 6.283;
            float sway = sin(t * 2.1 + ph) * 0.65 + sin(t * 1.27 + ph * 1.9 + 1.3) * 0.35;                 // about 0.33 and 0.2 Hz
            float side = sin(t * 1.7 + ph * 1.3 + 2.1);
            float3 o = float3(dir.x, 0, dir.y) * ((sway * 0.8 + 0.7) * gust) + float3(-dir.y, 0, dir.x) * (side * 0.3 * gust);
            o *= _Sway;
            o.y -= dot(o.xz, o.xz) * 2.0;                                                                  // what leans gets lower
            float f = sin(t * 8.6 + dot(wp, float3(3.1, 2.3, 2.7)) + phase * 17.0);
            o += float3(f * 0.6, f, -f * 0.5) * (_Flutter * flutterFade * (0.4 + gust));
            return o * (_IwWind.z * weight);
        }

        // Low plants lean away from the legs of the player: none beyond 0.75 m, all of _Give at the shin.
        float3 IwPushOffset (float3 wp, half weight)
        {
            float2 d = wp.xz - _IwPush.xz;
            float r = max(length(d), 0.02), h = wp.y - _IwPush.y;
            float k = saturate(1 - r / 0.75); k *= k * (3 - 2 * k);
            k *= _IwPush.w * weight * saturate(1.6 - h) * step(-0.4, h);
            return float3(d.x / r, -0.55, d.y / r) * (k * _Give);
        }

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
            half weight = 1 - v.color.g;
        #if defined(UNITY_PASS_META)
            weight = 0;
        #endif
            float fade = saturate(1.2 - distance(wp, _WorldSpaceCameraPos) * 0.05);              // no sub-pixel flutter beyond 24 m
        #if defined(UNITY_PASS_SHADOWCASTER)
            if (any(unity_LightShadowBias)) fade = 0;                                            // a centimetre does not show in a shadow; without a bias this pass writes the
        #endif                                                                                   // depth picture of the camera (sun shadows, AO), which must match the colour
            float3 move = IwWindOffset(wp, weight, v.color.a, fade) + IwPushOffset(wp, weight);
            v.vertex.xyz += mul((float3x3)unity_WorldToObject, move);

            // slow change of hue and value over the town (8-30 m): two trees of one mesh do not have one green; and a little from branch to branch
            float n = sin(wp.x * 0.23 + sin(wp.z * 0.11) * 2.0) + sin(wp.z * 0.29 + sin(wp.x * 0.13) * 2.0);      // -2..2
            n += (frac(v.color.a * 7.31 + 0.31) - 0.5) * 1.2 * step(v.color.a, 0.998);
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
            half4 s = tex2D(_SurfTex, IN.uv_MainTex);
            half back = saturate(-IN.facing);
            half3 col = c.rgb * IN.leaf.rgb;
            half grey = dot(col, half3(0.3, 0.59, 0.11));
            col = lerp(col, _UnderTint.rgb * (0.4 + grey), back * _Under);
            // dust lies on what looks up, on the upper side, more on the low plants
            half up = saturate(IN.worldNormal.y * 0.8 + 0.2) * (1 - back) * saturate(1.5 - IN.worldPos.y * 0.5) * _Dust;
            col = lerp(col, half3(0.44, 0.41, 0.35) * (0.5 + grey), up * (0.35 + 0.65 * s.a));
            o.Albedo = col;
            o.Open = IN.leaf.a;
            o.Through = s.b * 2 * (1 - 0.5 * up);
            o.Gloss = s.a * _Gloss * (1 - 0.7 * up) * (1 - 0.6 * back);

            half3 N = normalize(IN.worldNormal);
            half2 bump = (s.rg * 2 - 1.004) * _Bump * IN.facing;                                  // from behind a rib is a groove
            float3 dpx = ddx(IN.worldPos), dpy = ddy(IN.worldPos);
            float2 dux = ddx(IN.uv_MainTex), duy = ddy(IN.uv_MainTex);
            float side = dux.x * duy.y - dux.y * duy.x < 0 ? -1 : 1;
            float3 T = (dpx * duy.y - dpy * dux.y) * side, B = (dpy * dux.x - dpx * duy.x) * side;  // directions of rising u and v over the leaf
            float inv = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
            o.Leaf = normalize(N + (T * inv) * bump.x + (B * inv) * bump.y);
        }

        half Sheen (half3 n, half3 h, half gloss)
        {
            half e = exp2(3 + 4.5 * gloss);                                                       // 8 .. 180
            return pow(saturate(dot(n, h)), e) * (e + 8) * 0.04 * gloss;
        }

        half4 LightingIwFoliage (SurfaceOutputIwFoliage s, half3 viewDir, UnityGI gi)
        {
            half3 l = gi.light.dir;
            half nl = saturate((dot(s.Leaf, l) + _Wrap) / (1 + _Wrap));
            half ao = lerp(_Inside, 1, s.Open);
            half through = saturate(dot(viewDir, -normalize(l + s.Leaf * 0.3)));
            through *= through * _Trans * s.Open * s.Through;
            half3 c = s.Albedo * gi.light.color * (nl * ao + through * _TransTint.rgb);
        #ifdef DIRECTIONAL
            c *= 1.3;                                                            // leaves in the August sun (FR-660); only the day has a sun at run time, dusk and night are baked
        #endif
            c += gi.light.color * (Sheen(s.Leaf, normalize(l + viewDir), s.Gloss) * ao * saturate(dot(s.Leaf, l) * 4));
        #ifdef UNITY_LIGHT_FUNCTION_APPLY_INDIRECT
            c += s.Albedo * gi.indirect.diffuse + gi.indirect.specular;
        #endif
            return half4(c, s.Alpha);
        }

        // Probe light on the near side (N) and through the leaf from the far side (-N), and along the mirrored view for the sheen, from ONE set of
        // coefficients; linear until the end (Gamma project).
        void LightingIwFoliage_GI (SurfaceOutputIwFoliage s, UnityGIInput data, inout UnityGI gi)
        {
            half ao = lerp(_Inside, 1, s.Open);
            half3 view = normalize(UnityWorldSpaceViewDir(data.worldPos));                        // own one: not every version of the generator fills data.worldViewDir
            half3 n = s.Leaf, r = reflect(-view, s.Leaf);
        #if UNITY_SHOULD_SAMPLE_SH && !defined(LIGHTMAP_ON)
            ResetUnityGI(gi);
            gi.light = data.light;
            gi.light.color *= data.atten;
            half3 l0, l1, lr;
            half3 rest = data.ambient;                                                            // L2 and vertex lights, linear
            #if UNITY_LIGHT_PROBE_PROXY_VOLUME
            if (unity_ProbeVolumeParams.x == 1.0)
            {
                half3 f = SHEvalLinearL0L1_SampleProbeVolume(half4(n, 1), data.worldPos);
                half3 b = SHEvalLinearL0L1_SampleProbeVolume(half4(-n, 1), data.worldPos);
                l0 = (f + b) * 0.5; l1 = (f - b) * 0.5; rest = 0;
                lr = _Gloss > 0 ? SHEvalLinearL0L1_SampleProbeVolume(half4(r, 1), data.worldPos) - l0 : 0;
            }
            else
            #endif
            {
                l0 = half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w);
                l1 = half3(dot(unity_SHAr.xyz, n), dot(unity_SHAg.xyz, n), dot(unity_SHAb.xyz, n));
                lr = half3(dot(unity_SHAr.xyz, r), dot(unity_SHAg.xyz, r), dot(unity_SHAb.xyz, r));
            }
            half3 front = max(0, l0 + l1 + rest), back = max(0, l0 - l1 + rest);
            half3 e = front * ao + back * _TransTint.rgb * (_Trans * 0.5 * s.Open * s.Through);
            // a waxy leaf shows the side the light comes from: only what is brighter there than all round, more at a flat angle
            half rim = 1 - saturate(dot(view, n)); rim *= rim;
            half3 sheen = max(0, lr) * (s.Gloss * ao * (0.10 + 0.5 * rim * rim));
            #ifdef UNITY_COLORSPACE_GAMMA
            e = LinearToGammaSpace(e);
            sheen = LinearToGammaSpace(sheen) * saturate(s.Gloss * 4);
            #endif
            gi.indirect.diffuse = e;
            gi.indirect.specular = sheen * 0.6;
        #else
            gi = UnityGI_Base(data, ao, n);
        #endif
        }
        ENDCG
    }
    FallBack "Legacy Shaders/Transparent/Cutout/VertexLit"
}
