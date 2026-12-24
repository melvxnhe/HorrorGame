// IwInsects.shader ("Iwatsuki/Insects")  -  midges and moths round a street lamp, a row of vending machines, a phone box (graphics loop r2, P10; DECISIONS
// FR-382). One mesh of quads per place, every path is computed here from a seed and the game clock: no script, nothing per frame on the CPU, one draw.
// An insect is lit by the lamp it circles only: bright close to it, gone in the dark a metre and a half further out. Tiny things keep at least the size
// of a pixel and lose cover instead (no sparkle); between _FadeNear and _FadeFar the place empties, and its LODGroup ends it there.
//   POSITION = middle of the cloud, world or object    uv0 = corner -1..1, lamp above the middle (m), light reach (m)
//   uv1 = seed, size (m), kind 0 midge / 1 moth, speed     uv2 = radius x, y, z of its range, turn of the picture cell (0..3)
Shader "Iwatsuki/Insects"
{
    Properties
    {
        _MainTex ("Creatures", 2D) = "white" {}
        _LampColor ("Light of the lamp", Color) = (0.85, 0.95, 1, 1)
        _Bright ("Brightness", Range(0, 4)) = 1.4
        _Dip ("Dip of an old tube (IwSmallLife)", Range(0, 1)) = 0
        _FadeNear ("Fade starts (m)", Float) = 28
        _FadeFar ("Fade ends (m)", Float) = 42
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+20" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "IwSmallLife.cginc"
            sampler2D _MainTex;
            fixed4 _LampColor; half _Bright, _Dip; float _FadeNear, _FadeFar;
            inline float LifeFade (float d) { return saturate((_FadeFar - d / LifeReach()) / max(_FadeFar - _FadeNear, 0.01)); }
            struct appdata { float4 vertex : POSITION; float4 corner : TEXCOORD0; float4 seed : TEXCOORD1; float4 range : TEXCOORD2; };
            struct v2f { float4 pos : SV_POSITION; float3 uv : TEXCOORD0; half4 col : COLOR; };

            float3 Midge (float t, float s, float3 r)
            {
                float3 a = sin(t * float3(1.31, 1.03, 1.17) + s * float3(17, 29, 41)), b = sin(t * float3(3.4, 4.1, 3.7) + s * float3(53, 61, 71)), c = sin(t * float3(9.1, 11.3, 10.2) + s * float3(83, 97, 89));
                float own = 0.35 + 0.65 * Hash1(s + 3.3);                               // most of the cloud keeps near the middle
                return r * own * (a * 0.62 + b * 0.27 + c * 0.11);
            }

            float3 Moth (float t, float s, float3 r, out float near)
            {
                float turn = Hash1(s) > 0.5 ? 1 : -1;                                   // a wide cloud turns slower: a moth flies 1 to 4 metres a second, not 8
                float slow = min(1, 0.85 / max(r.x, r.z)), a = slow * (turn * t * 2.6 + 1.4 * sin(t * 0.83 + s * 9) + 0.6 * sin(t * 2.9 + s * 5)) + s * 31;
                float k = 0.22 + 0.78 * abs(sin(t * 0.47 + s * 13));                     // comes in, knocks at the lamp, is thrown out again
                near = 1 - k;
                return float3(cos(a) * r.x * k, r.y * (sin(t * 1.7 + s * 23) * k + 0.75 * near) + 0.05 * sin(t * 13 + s), sin(a) * r.z * k);
            }

            v2f vert (appdata v)
            {
                v2f o;
                float3 home = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)).xyz;
                float s = v.seed.x, t = LifeTime() * v.seed.w + s * 100, near = 0;
                bool moth = v.seed.z > 0.5;
                float3 p, q;
                if (moth) { p = Moth(t, s, v.range.xyz, near); float n2; q = Moth(t + 0.02, s, v.range.xyz, n2); }
                else { p = Midge(t, s, v.range.xyz); q = p + float3(0, 1, 0); }
                p += float3(LifeWindDir().x, 0, LifeWindDir().y) * (LifeWind() * 0.10);   // the breeze moves the whole cloud a little off the lamp
                float3 w = home + p;
                float d = distance(w, _WorldSpaceCameraPos);
                float size = v.seed.y, ppm = PixelsPerMetre(d), px = 2 * size * ppm, least = moth ? 2.6 : 1.8;
                float grow = max(1, least / max(px, 1e-4));
                float cover = 1 / pow(grow, 0.85) * LifeFade(d);
                float3 vp = mul(UNITY_MATRIX_V, float4(w, 1)).xyz, vq = mul(UNITY_MATRIX_V, float4(home + q, 1)).xyz;
                float2 up = vq.xy - vp.xy; up /= max(length(up), 1e-5);
                float2 c = v.corner.xy;
                float flap = moth ? lerp(0.22, 1, abs(sin(t * 26))) : 1;
                float2 e = (float2(up.y, -up.x) * (c.x * flap) + up * c.y) * (size * grow);
                vp.xy += e;
                o.pos = mul(UNITY_MATRIX_P, float4(vp, 1));
                o.uv = float3(c, moth ? 1 + v.range.w : 0);
                float lamp = length(p - float3(0, v.corner.z, 0)) / max(v.corner.w, 0.05);   // how far from the lamp, in reaches
                half light = _Bright * (moth ? 0.30 : 1) * (1 - 0.9 * _Dip) / (1 + 3.5 * lamp * lamp) * saturate(1.7 - lamp);
                o.col = half4(_LampColor.rgb * light + LifeProbe(float3(0, 1, 0)) * 0.5, cover * saturate(light * 2.5 + 0.1));
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                half4 c = i.col;
                if (i.uv.z < 0.5) { c.a *= saturate(1.6 - 1.6 * dot(i.uv.xy, i.uv.xy)); c.rgb *= 0.8; }
                else
                {
                    fixed4 x = tex2D(_MainTex, float2((i.uv.x * 0.48 + 0.5 + 3) * 0.25, (i.uv.y * 0.48 + 0.5 + 1) * 0.5));      // cell 3 of the upper row: a moth from above
                    c.rgb *= x.rgb; c.a *= x.a;
                }
                return c;
            }
            ENDCG
        }
    }
    Fallback Off
}
