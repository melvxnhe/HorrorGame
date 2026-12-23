// IwCloth.shader ("Iwatsuki/Cloth")  -  cloth that hangs in the wind of the leaves: shop banners, laundry, curtains over doors, scaffold sheets, a
// tarpaulin over a heap (graphics loop r2, P10; DECISIONS FR-381). Vertex shader only. How a point moves is written in the mesh by
// IwWorldBuilder.SmallLife.cs; a mesh without these data (all zero) stands still and is lit like any other cloth.
//   uv3 (TEXCOORD3): x = distance from the seam that holds it, metres (kinds 1, 2) or how loose the place is, 0..1 (kinds 3, 4)
//                    y = place along the seam, metres     z = kind: 0 fixed, 1 hangs from above, 2 flag on a pole (y = distance below the arm),
//                    3 sheet tied at its edges, 4 tarpaulin on a heap     w = phase of this piece
//   tangent.xyz      = the direction the cloth swings in (the same on its front and its back face); .w = side on which the flag's free edge lies
// Light: wrapped diffuse and light THROUGH the cloth, from lamps, sun and light probes, as IW/Foliage does it for leaves (GR-4). No specular but a
// weak sheen for plastic. Cloth moves, so it takes light probes, not a lightmap; the lightmap path is there for pieces that stay in a chunk.
Shader "Iwatsuki/Cloth"
{
    Properties
    {
        _Color ("Colour", Color) = (1,1,1,1)
        _MainTex ("Cloth (RGB) holes (A)", 2D) = "white" {}
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
        _Trans ("Light through the cloth", Range(0,1.5)) = 0.55
        _Wrap ("Wrap of the diffuse light", Range(0,1)) = 0.3
        _Swing ("Swing", Range(0,3)) = 1
        _Ripple ("Ripples", Range(0,3)) = 1
        _Sheen ("Sheen of plastic", Range(0,1)) = 0
        _Weave ("Threads and creases", Range(0,1)) = 0.5
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        [HideInInspector] _Glossiness ("", Float) = 0
        [HideInInspector] _Metallic ("", Float) = 0
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200
        Cull [_Cull]

        CGPROGRAM
        #pragma surface surf IwCloth vertex:vert addshadow fullforwardshadows nofog nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma shader_feature_local _ALPHATEST_ON
        #include "UnityPBSLighting.cginc"
        #include "IwSmallLife.cginc"

        sampler2D _MainTex;
        fixed4 _Color;
        half _Cutoff, _Trans, _Wrap, _Sheen, _Weave;
        float _Swing, _Ripple;

        struct Input
        {
            float2 uv_MainTex;
            float3 cloth;                     // metres on the cloth (x along, y from the seam), z = how much it is creased now
            fixed4 color : COLOR;             // several colours of laundry in one material; white in every other mesh
            fixed facing : VFACE;
        };

        struct SurfaceOutputIwCloth
        {
            fixed3 Albedo;
            half3 Normal;
            fixed3 Emission;
            fixed Alpha;
            half Side;                        // 1 = seen from the front of the surface, -1 = from its back
        };

        // Offset along the swing direction for a point h, s of the cloth. push = share of the wind on its face, -1..1.
        float ClothOut (float h, float s, float kind, float ph, float t, float w, float push)
        {
            if (kind < 0.5) return 0;
            if (kind < 1.5)                                                              // hangs: a pendulum that never comes to rest, ripples run down
            {
                float a = w * (push * 0.24 + 0.16 * sin(t * 1.75 + ph) + 0.09 * sin(t * 2.9 + ph * 1.7 + s * 2.6)) * _Swing;
                return a * h + w * _Ripple * 0.011 * saturate(h * 3) * sin(h * 13 - t * 4.6 + s * 7 + ph * 2);
            }
            if (kind < 2.5)                                                              // flag: turns with the wind, waves run from the pole to the free edge
            {
                float low = 1 - exp(-s * 2.2);                                          // the arm holds the top edge
                float a = w * (push * 0.34 + 0.20 * sin(t * 1.15 + ph + s * 0.5) + 0.07 * sin(t * 2.7 + s * 1.9 + ph)) * _Swing;
                return low * (a * h + w * _Ripple * 0.075 * h * sin(h * 10.5 - t * 6.2 + s * 2.4 + ph));
            }
            if (kind < 3.5)                                                              // sheet tied at its edges: breathes in and out
                return h * w * _Swing * (push * 0.10 + 0.13 * sin(t * 0.83 + ph) + 0.05 * sin(t * 1.9 + s * 1.3 + ph * 2) + 0.018 * _Ripple * sin(t * 5.3 + s * 5.1 + h * 4));
            return h * w * _Swing * (0.035 + 0.035 * sin(t * 0.9 + ph) + 0.012 * _Ripple * sin(t * 6.1 + s * 9 + ph));     // tarpaulin: lifts and settles
        }

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float4 c = v.texcoord3;
            o.cloth = float3(c.y, c.x, 0);
        #if !defined(UNITY_PASS_META)
            if (c.z > 0.5)
            {
                float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
                float3 n = normalize(mul((float3x3)unity_ObjectToWorld, v.tangent.xyz));
                float t = LifeTime(), w = LifeWind(), ph = c.w + dot(wp.xz, float2(0.31, 0.23));
                float push = dot(LifeWindDir(), n.xz);
                const float e = 0.03;
                float d = ClothOut(c.x, c.y, c.z, ph, t, w, push);
                float dh = (ClothOut(c.x + e, c.y, c.z, ph, t, w, push) - d) / e, ds = (ClothOut(c.x, c.y + e, c.z, ph, t, w, push) - d) / e;
                wp += n * d;
                float3 N = normalize(mul((float3x3)unity_ObjectToWorld, v.normal)); float3 across = cross(n, float3(0, 1, 0)); across /= max(length(across), 0.2);
                float side = dot(N, n) < 0 ? -1 : 1;
                float3 H = float3(0, -1, 0), S = across;                                 // directions of h and s
                if (c.z > 1.5 && c.z < 2.5) { H = across * v.tangent.w; S = float3(0, -1, 0); }
                if (c.z < 2.5) { wp -= H * (abs(dh) * abs(d) * 0.5); N = normalize(N - side * (H * dh + S * ds)); }      // cloth does not stretch: what swings out is missing in length
                else if (c.z < 3.5) N = normalize(N - side * (S * (cos(c.y * 1.7 + ph) * d * 2.0) + H * d * 1.4));
                v.vertex.xyz = mul(unity_WorldToObject, float4(wp, 1)).xyz;
                v.normal = mul((float3x3)unity_WorldToObject, N);
                o.cloth.z = saturate(abs(dh) * 3 + abs(ds) * 3);
            }
        #endif
        }

        void surf (Input IN, inout SurfaceOutputIwCloth o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color; c.rgb *= IN.color.rgb;
        #ifdef _ALPHATEST_ON
            clip(c.a - _Cutoff);
        #endif
            // soft creases that stay on the cloth, faint: a towel is not a card
            float2 p = IN.cloth.xy;
            half crease = sin(p.x * 23 + 1.7 * sin(p.y * 6.1)) * 0.5 + sin(p.y * 17 + 2.3 * sin(p.x * 9.7) + 1.1) * 0.3 + sin(p.x * 61 + p.y * 13) * 0.2;
            o.Albedo = c.rgb * (1 + _Weave * 0.085 * crease);
            o.Alpha = 1;
            o.Side = IN.facing > 0 ? 1 : -1;
            o.Normal = half3(0, 0, o.Side);
        }

        half4 LightingIwCloth (SurfaceOutputIwCloth s, half3 viewDir, UnityGI gi)
        {
            half3 l = gi.light.dir;
            half nl = dot(s.Normal, l);
            half front = saturate((nl + _Wrap) / (1 + _Wrap)), back = saturate(-nl) * _Trans;
            half3 c = s.Albedo * gi.light.color * (front + back);
        #ifdef UNITY_LIGHT_FUNCTION_APPLY_INDIRECT
            c += s.Albedo * gi.indirect.diffuse;
            half f = 1 - saturate(dot(viewDir, s.Normal)); f *= f;
            c += gi.indirect.diffuse * (_Sheen * (0.10 + 0.55 * f * f));                 // plastic: a weak mirror of the light around it
        #endif
            half3 hv = normalize(l + viewDir);
            c += gi.light.color * (_Sheen * 0.5 * pow(saturate(dot(s.Normal, hv)), 24));
            return half4(c, 1);
        }

        // probe light on this side and through the cloth from the other one (one probe sample), as in IW/Foliage
        void LightingIwCloth_GI (SurfaceOutputIwCloth s, UnityGIInput data, inout UnityGI gi)
        {
        #if UNITY_SHOULD_SAMPLE_SH && !defined(LIGHTMAP_ON)
            ResetUnityGI(gi);
            gi.light = data.light;
            gi.light.color *= data.atten;
            half3 n = normalize(s.Normal);
            half3 l0 = half3(unity_SHAr.w, unity_SHAg.w, unity_SHAb.w), l1 = half3(dot(unity_SHAr.xyz, n), dot(unity_SHAg.xyz, n), dot(unity_SHAb.xyz, n));
            half3 rest = data.ambient;
            half3 e = (max(0, l0 + l1 + rest) + max(0, l0 - l1 + rest) * _Trans) / (1 + 0.5 * _Trans);
            #ifdef UNITY_COLORSPACE_GAMMA
            e = LinearToGammaSpace(e);
            #endif
            gi.indirect.diffuse = e;
        #else
            gi = UnityGI_Base(data, 1, s.Normal * s.Side);                               // the lightmap belongs to the front; from behind its light comes through the cloth
            gi.indirect.diffuse *= s.Side > 0 ? 1 : _Trans;
        #endif
        }
        ENDCG
    }
    FallBack "Legacy Shaders/VertexLit"
}
