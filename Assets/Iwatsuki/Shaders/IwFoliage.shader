// IwFoliage.shader ("IW/Foliage")  -  every leaf, blade, petal and vine of the town (graphics loop GR-4, FR-190; second and third version: asset quality update, AQ-B2, AQ-B3).
// One face is drawn from both sides (Cull Off) with the same vertex normal, because the generators bend the normals outwards from the body of the plant: a crown shades
// like a body, not like loose paper. On top of it lie the relief of the leaf from _SurfTex (R, G = normal, x right, y up; B = light through the leaf, 0.5 = an ordinary
// leaf, 0 = wood; A = gloss) and, on real geometry near the eye, the face of the leaf itself (_Facet). The frame of the relief comes from the change of position and UV
// over the pixel: the mesh needs only one normal and one UV per corner (IwMeshTrim).
// Real geometry or card: the generators write u + 1 on real geometry, the importer makes u - 1 of it (the textures repeat, so the same texel is read); cards keep u in 0..1. A card seen from its edge melts away.
// Light by day: the sun, wrapped, with light through the leaf and a highlight. Dusk and night have no light at run time, only light probes: the shader reads one lamp out of the
// probe (its direction and share, craft.md 4.2) and lights relief, gloss, the inside of the plant and the thin leaf with it. Without a lamp nearby it is the plain probe light.
// Vertex colour: R = openness (1 free, 0 deep in the plant), G = 1 - wind weight, B = 1 - dryness, A = (branch 0..15 * 16 + leaf 0..15) / 255. White = safe default.
// Wind: global _IwWind (xy direction, z strength, w seconds) and _IwPush (feet of the player: xyz, w = strength) from Scripts/IwWind.cs. Both stay 0 in the editor and in the
// capture tool = no movement. Three scales: gusts that travel over the town, the swing of a branch, single leaves that twitch. _IwProbe: Scripts/IwPlantLight.cs.
// LOD: whole leaves change one after another (the number of the leaf is the threshold), no dither pattern (report 10.11).
// Alpha: the mips keep their coverage (import setting) and the edge is sharpened to one pixel, so far crowns neither thin out nor sparkle.
// Shadows and the depth picture of the camera: a pass of its own at the end, because AlphaToMask must be off there. The pass that Unity makes (addshadow) inherits AlphaToMask On and returns
// alpha 0; Direct3D 11 then throws every pixel away: no shadow of any leaf, no leaf in the depth picture (Unity issue 848959, "Won't Fix"; OpenGL does not show it).
// Contact shadows: the depth-normals picture comes from IwDepthNormals.shader (Graphics Settings); _IwLeaf tells it that this is a leaf, IwFoliageMove.cginc moves it the same way.
// The bench (Tools/world/plants/bench_gl.py) carries a copy of this maths in GLSL: change both.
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
        _Facet ("Own face of each leaf (geometry only)", Range(0,1)) = 0.5
        _Wrap ("Wrap of the diffuse light", Range(0,1)) = 0.4
        _Inside ("Brightness deep in the crown", Range(0,1)) = 0.35
        _Variation ("Colour variation over the town", Range(0,1)) = 0.5
        _Sway ("Wind sway (m)", Range(0,0.2)) = 0.04
        _Flutter ("Wind flutter (m)", Range(0,0.05)) = 0.012
        _Give ("How far it gives way to the player (m)", Range(0,0.5)) = 0
        [HideInInspector] _Glossiness ("", Float) = 0
        [HideInInspector] _Metallic ("", Float) = 0
        [HideInInspector] _Mode ("", Float) = 1
        [HideInInspector] _IwLeaf ("", Float) = 1
        [HideInInspector] _IwLeafCull ("", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" "IgnoreProjector"="True" }
        LOD 200
        Cull Off
        AlphaToMask On

        CGPROGRAM
        #pragma surface surf IwFoliage vertex:vert fullforwardshadows keepalpha nofog nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.5
        #pragma multi_compile _ LOD_FADE_CROSSFADE
        #include "UnityPBSLighting.cginc"
        #include "IwFoliageMove.cginc"

        sampler2D _MainTex, _SurfTex;
        float4 _MainTex_TexelSize;
        fixed4 _Color, _TransTint, _UnderTint;
        half _Cutoff, _Trans, _Wrap, _Inside, _Variation, _Bump, _Gloss, _Under, _Dust, _Facet;
        float4 _IwProbe;                      // IwPlantLight.cs. x, y = what the bake left of band 1 and 2 (0.59, 0.136 with Remove Ringing; 1, 1 without), z = 1 / light of the open sky of the scene (evening 190, night 900, day 0.001 = no lamps); all 0 = not set

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float3 worldNormal;
            fixed facing : VFACE;
            half4 leaf;                       // x = tint of this plant, y = 1 - dryness, z = number of the leaf 0..1, w = openness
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

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
            half weight = 1 - v.color.g;
        #if defined(UNITY_PASS_META)
            weight = 0;
        #endif
            float f;
            float3 move = IwWindOffset(wp, weight, v.color.a, IwFlutterFade(wp), f) + IwPushOffset(wp, weight);
            v.vertex.xyz += mul((float3x3)unity_WorldToObject, move);
            v.normal = IwDir(v.normal + float3(0, 1e-5, 0) + mul((float3x3)unity_WorldToObject, float3(f, 0, -f)) * (0.35 * _IwWind.z * weight));      // the leaf turns: under a lamp it blinks

            // slow change of hue and value over the town (8-30 m): two trees of one mesh do not have one green; and a little from branch to branch
            float n = sin(wp.x * 0.23 + sin(wp.z * 0.11) * 2.0) + sin(wp.z * 0.29 + sin(wp.x * 0.13) * 2.0);      // -2..2
            n += (frac(v.color.a * 7.31 + 0.31) - 0.5) * 1.2 * step(v.color.a, 0.998);
            o.leaf = half4(n, v.color.b, frac(v.color.a * 15.94), v.color.r);
        }

        void surf (Input IN, inout SurfaceOutputIwFoliage o)
        {
            float3 dpx = ddx(IN.worldPos), dpy = ddy(IN.worldPos), eye = _WorldSpaceCameraPos - IN.worldPos;
            half solid = IwSolid(IN.uv_MainTex.x);                                                // real geometry lies outside of 0..1
        #ifdef LOD_FADE_CROSSFADE
            clip(unity_LODFade.x > 0 ? unity_LODFade.x - IN.leaf.z : unity_LODFade.x + IN.leaf.z);  // whole leaves change, one after another
        #endif
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
        #if defined(UNITY_PASS_META)
            clip(c.a - _Cutoff);
            o.Alpha = c.a;
        #else
            half3 V = normalize(eye), F = IwDir(cross(dpy, dpx) * 1e4);                            // the cross product of two pixels is small: 1e-8 m2 at 10 cm
            half fv = dot(F, V); F *= fv < 0 ? -1 : 1; fv = abs(fv);
            half a = saturate((c.a - _Cutoff) / max(fwidth(c.a), 0.004) + 0.5);
            a *= lerp(saturate((fv - 0.06) * 6), 1, solid);                                       // a card seen from its edge melts away
            clip(a - 0.3);
            o.Alpha = a;
        #endif
            half4 s = tex2D(_SurfTex, IN.uv_MainTex);
            half back = saturate(-IN.facing);
            half3 col = c.rgb * (1 + _Variation * half3(0.11, 0.05, -0.10) * IN.leaf.x) * lerp(half3(1.22, 1.02, 0.55), half3(1, 1, 1), IN.leaf.y);
            half grey = dot(col, half3(0.3, 0.59, 0.11));
            col = lerp(col, _UnderTint.rgb * (0.4 + grey), back * _Under);
            // dust lies on what looks up, on the upper side, more on the low plants
            half up = saturate(IN.worldNormal.y * 0.8 + 0.2) * (1 - back) * saturate(1.5 - IN.worldPos.y * 0.5) * _Dust;
            col = lerp(col, grey * half3(1.15, 1.07, 0.92) + 0.02, up * (0.35 + 0.65 * s.a));                 // dust takes the colour, not the darkness
            o.Albedo = col;
            o.Open = IN.leaf.w;
            o.Through = s.b * 2 * (1 - 0.5 * up);
            o.Gloss = s.a * _Gloss * (1 - 0.7 * up) * (1 - 0.6 * back);

            half3 N = IwDir(IN.worldNormal);
            half2 bump = (s.rg * 2 - 1.004) * _Bump * IN.facing;                                  // from behind a rib is a groove
            float2 dux = ddx(IN.uv_MainTex), duy = ddy(IN.uv_MainTex);
            float side = dux.x * duy.y - dux.y * duy.x < 0 ? -1 : 1;
            float3 T = (dpx * duy.y - dpy * dux.y) * side, B = (dpy * dux.x - dpx * duy.x) * side;  // directions of rising u and v over the leaf
            float inv = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
        #if !defined(UNITY_PASS_META)
            half close = saturate(1.6 - length(eye) * 0.12);                                      // all to 5 m, none beyond 13 m
            bump *= lerp(0.35, 1, close);
            // seen from behind, N and F look opposite ways and half of each is almost nothing: its length is made 1 before the relief is added, else the relief is all that is left
            o.Leaf = IwDir(IwDir(lerp(N, F, _Facet * close * solid)) + (T * inv) * bump.x + (B * inv) * bump.y);
        #else
            o.Leaf = N;
        #endif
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
            half through = saturate(dot(viewDir, -IwDir(l + s.Leaf * 0.3)));
            through *= through * _Trans * s.Open * s.Through;
            half3 c = s.Albedo * gi.light.color * (nl * ao + through * _TransTint.rgb);
        #ifdef DIRECTIONAL
            c *= 1.3;                                                            // leaves in the August sun (FR-660); only the day has a sun at run time, dusk and night are baked
        #endif
            c += gi.light.color * (Sheen(s.Leaf, IwDir(l + viewDir), s.Gloss) * ao * saturate(dot(s.Leaf, l) * 4));
        #ifdef UNITY_LIGHT_FUNCTION_APPLY_INDIRECT
            c += s.Albedo * gi.indirect.diffuse + gi.indirect.specular;
        #endif
            return half4(c, s.Alpha);
        }

        // The probe, read once (three 3D reads for a plant with a light volume). l2 = 1 where the probe also has its second band (a kit piece).
        half IwProbe (float3 wp, out half4 r, out half4 g, out half4 b)
        {
            r = unity_SHAr; g = unity_SHAg; b = unity_SHAb;
        #if UNITY_LIGHT_PROBE_PROXY_VOLUME
            if (unity_ProbeVolumeParams.x == 1.0)
            {
                float3 p = unity_ProbeVolumeParams.y == 1.0 ? mul(unity_ProbeVolumeWorldToObject, float4(wp, 1)).xyz : wp;
                float3 c = (p - unity_ProbeVolumeMin.xyz) * unity_ProbeVolumeSizeInv.xyz;
                float h = 0.5 * unity_ProbeVolumeParams.z; c.x = clamp(c.x * 0.25, h, 0.25 - h);
                r = UNITY_SAMPLE_TEX3D_SAMPLER(unity_ProbeVolumeSH, unity_ProbeVolumeSH, c); c.x += 0.25;
                g = UNITY_SAMPLE_TEX3D_SAMPLER(unity_ProbeVolumeSH, unity_ProbeVolumeSH, c); c.x += 0.25;
                b = UNITY_SAMPLE_TEX3D_SAMPLER(unity_ProbeVolumeSH, unity_ProbeVolumeSH, c);
                return 0;
            }
        #endif
            return 1;
        }

        // One virtual lamp out of the probe. The linear light stays as it is; under a lamp (focus above 0.35) the lamp's blurred share is taken out and put
        // back as light from one direction: relief, gloss, shade inside the plant and light through the leaf get a side.
        void LightingIwFoliage_GI (SurfaceOutputIwFoliage s, UnityGIInput data, inout UnityGI gi)
        {
            half ao = lerp(_Inside, 1, s.Open);
            half3 view = normalize(UnityWorldSpaceViewDir(data.worldPos));                        // own one: not every version of the generator fills data.worldViewDir
            half3 n = s.Leaf, r = reflect(-view, n), N = IwDir(s.Normal);
        #if UNITY_SHOULD_SAMPLE_SH && !defined(LIGHTMAP_ON)
            ResetUnityGI(gi);
            gi.light = data.light;
            gi.light.color *= data.atten;
            half4 pr, pg, pb;
            half l2 = IwProbe(data.worldPos, pr, pg, pb);
            half3 mean = half3(pr.w, pg.w, pb.w) + half3(unity_SHBr.z, unity_SHBg.z, unity_SHBb.z) * (l2 / 3);
            float3 v = pr.xyz * 0.30 + pg.xyz * 0.59 + pb.xyz * 0.11;
            float m = max(length(v), 1e-5);
            half3 dir = v / m;
            float w1 = _IwProbe.x > 0 ? _IwProbe.x : 0.59, w2 = _IwProbe.x > 0 ? _IwProbe.y : 0.136, my = max(dot(mean, half3(0.30, 0.59, 0.11)), 1e-5);
            half focus = min(0.5 * m / (w1 * my), 0.92);                                          // 1 = one lamp and nothing else, 0.5 = open sky
            half k = smoothstep(0.35, 0.60, focus) * smoothstep(1.5, 5, my * (_IwProbe.x > 0 ? _IwProbe.z : 190));      // a lamp is what is much brighter than the sky of the scene
            half3 lamp = max(0, half3(dot(pr.xyz, dir), dot(pg.xyz, dir), dot(pb.xyz, dir))) * (4 * focus * my / m * k);
            half x = dot(n, dir), X = dot(N, dir);

            half3 lin = half3(pr.w, pg.w, pb.w) + half3(dot(pr.xyz, n), dot(pg.xyz, n), dot(pb.xyz, n)) + data.ambient * l2;    // data.ambient = L2 and vertex lights at the bent normal
            half3 ambient = max(0, lin - lamp * (0.25 + 0.5 * w1 * x + l2 * w2 * 0.15625 * (3 * X * X - 1)));
            half open2 = s.Open * s.Open;
            half shade = saturate(lerp(0.45 + 0.9 * X, 1, open2));                                // bright towards the lamp, black behind; 1 at the outline
            half back = saturate(-x), seen = saturate(dot(view, -IwDir(dir + n * 0.3))); seen *= seen;
            half3 through = lamp * (_Trans * s.Through * open2 * (0.35 * back + 0.65 * seen)) + (mean * 0.5) * (_Trans * 0.3 * open2 * s.Through * (1 - k));
            half3 leafColour = sqrt(s.Albedo / max(max(s.Albedo.r, s.Albedo.g), 0.05)) * _TransTint.rgb;      // light that crossed the leaf is more saturated
            half3 e = ambient * ao + lamp * (saturate(x) * shade * lerp(1, 1.2, 1 - ao)) + through * leafColour;
            // The red of a warm lamp is long-wave light, which a green leaf swallows; three colour channels do not know that and turn every leaf beside a lantern into autumn gold.
            e.r *= lerp(1, pow(max(e.r / max(e.g, 1e-5), 1), -0.75), saturate((s.Albedo.g - s.Albedo.r) / max(s.Albedo.r, 0.02) * 6));

            half g = s.Gloss * lerp(0.6, 1, sqrt(focus));                                         // a wide source gives a wide highlight
            half hidden = saturate(lerp(0.55 + dot(r, N), 1, s.Open));                            // a mirrored ray that goes into the plant meets leaves
            half rim = 1 - saturate(dot(n, view)); rim *= rim; rim *= rim;
            half3 sky = max(0, mean + half3(dot(pr.xyz, r), dot(pg.xyz, r), dot(pb.xyz, r)));
            half3 sheen = lamp * (Sheen(n, IwDir(dir + view), g) * 0.4 * shade * hidden * saturate(x * 4)) + sky * ((1 - 0.7 * k) * g * hidden * (0.06 + 0.75 * rim * g));
            #ifdef UNITY_COLORSPACE_GAMMA
            e = LinearToGammaSpace(e);
            sheen = LinearToGammaSpace(sheen) * saturate(g * 4);
            #endif
            gi.indirect.diffuse = e;
            gi.indirect.specular = min(sheen, 0.6);
        #else
            gi = UnityGI_Base(data, ao, n);
        #endif
        }
        ENDCG

        // ------------------------------------------------------------ shadow maps, and the depth picture of the camera (sun shadows on the screen, contact shadows)
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            AlphaToMask Off
            ZWrite On
            ZTest LEqual

            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile_shadowcaster
            #pragma multi_compile_instancing
            #pragma multi_compile _ LOD_FADE_CROSSFADE
            #include "UnityCG.cginc"
            #include "IwFoliageMove.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST;
            fixed4 _Color;
            half _Cutoff;

            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 texcoord : TEXCOORD0;
                fixed4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct v2f
            {
                V2F_SHADOW_CASTER;
                float3 uv : TEXCOORD1;            // z = number of the leaf 0..1
                float3 eye : TEXCOORD2;           // from the leaf to the camera
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert (appdata v)
            {
                v2f o;
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
                half weight = 1 - v.color.g;
                // a centimetre does not show in a shadow; without a bias this pass writes the depth picture, which must match the colour
                float fade = any(unity_LightShadowBias) ? 0 : IwFlutterFade(wp), f;
                float3 move = IwWindOffset(wp, weight, v.color.a, fade, f) + IwPushOffset(wp, weight);
                v.vertex.xyz += mul((float3x3)unity_WorldToObject, move);
                v.normal.y += 1e-5;                                                              // a corner without a normal would lose its place (normal bias)
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                o.uv = float3(TRANSFORM_TEX(v.texcoord, _MainTex), frac(v.color.a * 15.94));
                o.eye = _WorldSpaceCameraPos - wp - move;
                return o;
            }

            float4 frag (v2f i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                float3 n = cross(ddx(i.eye), ddy(i.eye)) * 1e4;
            #ifdef LOD_FADE_CROSSFADE
                clip(unity_LODFade.x > 0 ? unity_LODFade.x - i.uv.z : unity_LODFade.x + i.uv.z);  // as above
            #endif
                clip(tex2D(_MainTex, i.uv.xy).a * _Color.a - _Cutoff);
            #if defined(SHADOWS_CUBE) && !defined(SHADOWS_CUBE_IN_DEPTH_TEX)
                SHADOW_CASTER_FRAGMENT(i)
            #else
                if (!any(unity_LightShadowBias)) clip(abs(dot(IwDir(n), IwDir(i.eye))) - 0.11 * (1 - IwSolid(i.uv.x)));      // a card seen from its edge has melted away
                return 1;                                                                        // not 0: see the head of this file
            #endif
            }
            ENDCG
        }
    }
    FallBack "Legacy Shaders/Transparent/Cutout/VertexLit"
}
