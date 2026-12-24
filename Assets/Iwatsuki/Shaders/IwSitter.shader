// IwSitter.shader ("Iwatsuki/Sitter")  -  what sits on a lit pane at night in August: moths, a lacewing, a gecko that waits and darts a hand's breadth
// (graphics loop r2, P10; DECISIONS FR-383). Flat pictures 3 mm in front of a glass, all movement here from a seed and the game clock.
// Against the lit pane they are dark: they get the light of the street (light probes) and a little of the pane through legs and wings.
//   POSITION = middle of its place on the pane, NORMAL = out of the pane, TANGENT = to the right on it
//   uv0 = metres in the creature's own frame (x to its head, y to its left)    uv1 = picture (atlas)
//   uv2 = seed, kind 0 moth / 1 gecko, moth: heading (rad) / gecko: half width of its beat (m), gecko: half height (m)
Shader "Iwatsuki/Sitter"
{
    Properties
    {
        _MainTex ("Creatures", 2D) = "white" {}
        _Through ("Light of the pane through it", Color) = (0.16, 0.17, 0.18, 1)
        _FadeNear ("Fade starts (m)", Float) = 14
        _FadeFar ("Fade ends (m)", Float) = 20
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+15" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            Offset -1, -1
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "IwSmallLife.cginc"
            sampler2D _MainTex; fixed4 _Through; float _FadeNear, _FadeFar;
            inline float LifeFade (float d) { return saturate((_FadeFar - d / LifeReach()) / max(_FadeFar - _FadeNear, 0.01)); }
            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float4 tangent : TANGENT; float2 own : TEXCOORD0; float2 uv : TEXCOORD1; float4 par : TEXCOORD2; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half4 light : TEXCOORD1; };

            // How far along its beat the gecko is: it stands still for some seconds, runs for a third of a second, stands still again.
            float Beat (float t, float s, out float run)
            {
                float c = t / 9.0 + s * 7, k = floor(c), f = c - k, second = 0.25 + 0.5 * Hash1(k + s);
                float a = saturate(f / 0.04), b = saturate((f - second) / 0.03);
                run = max(4 * a * (1 - a), 4 * b * (1 - b));
                return k * 1.55 + smoothstep(0, 1, a) + 0.55 * smoothstep(0, 1, b);
            }
            float2 Place (float g, float s, float2 r) { return float2(cos(g * 0.55 + 1.6 * sin(g * 0.23 + s)) * r.x, sin(g * 0.43 + s * 11) * r.y); }

            v2f vert (appdata v)
            {
                v2f o;
                float t = LifeTime(), s = v.par.x; float2 e = v.own, at = 0; float ang = v.par.z;
                if (v.par.y > 0.5)
                {
                    float run, g = Beat(t, s, run); at = Place(g, s, v.par.zw); float2 to = Place(g + 0.03, s, v.par.zw) - at;
                    ang = atan2(to.y, to.x);
                    e.y += (0.010 * run * sin(e.x * 62 - g * 40) + 0.004 * sin(e.x * 34 + floor(g) * 2.1)) * saturate(0.6 - e.x * 9);      // the spine snakes when it runs, the tail keeps a bend
                }
                else e.y *= 1 - 0.10 * abs(sin(t * 47)) * step(0.86, frac(t * 0.071 + s * 5));       // wings tremble now and then
                float2 q = at + float2(e.x * cos(ang) - e.y * sin(ang), e.x * sin(ang) + e.y * cos(ang));
                float3 T = normalize(mul((float3x3)unity_ObjectToWorld, v.tangent.xyz)), N = normalize(mul((float3x3)unity_ObjectToWorld, v.normal)), B = cross(T, N);
                B *= sign(B.y + 1e-4);
                float3 w = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)).xyz + T * q.x + B * q.y;
                o.pos = mul(UNITY_MATRIX_VP, float4(w, 1)); o.uv = v.uv;
                o.light = half4(LifeProbe(N) + _Through.rgb, LifeFade(distance(w, _WorldSpaceCameraPos)));
                return o;
            }
            fixed4 frag (v2f i) : SV_Target { fixed4 c = tex2D(_MainTex, i.uv); return fixed4(c.rgb * i.light.rgb, c.a * i.light.a); }
            ENDCG
        }
    }
    Fallback Off
}
