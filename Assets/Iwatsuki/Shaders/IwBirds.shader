// IwBirds.shader ("Iwatsuki/Birds")  -  bats that hunt over the street at dusk and crows on the way to their roost (graphics loop r2, P10; DECISIONS FR-384).
// Dark shapes against the sky, a few triangles each, one mesh and one draw per flock; path and wing beat from a seed and the game clock.
//   POSITION = middle of the hunting ground (bats) / start of the way (crows)    uv0 = shape, span -1..1 and length -1..1 (head +1)
//   uv1 = seed, kind 0 bat / 1 crow, half span (m), speed      uv2 = bats: radius x, height, radius z, -    crows: way x, climb y, way z (m), seconds between two flights
Shader "Iwatsuki/Birds"
{
    Properties { _Color ("Colour against the sky", Color) = (0.035, 0.03, 0.035, 1) }
    SubShader
    {
        Tags { "Queue" = "AlphaTest+40" "RenderType" = "Opaque" "IgnoreProjector" = "True" }
        Pass
        {
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "IwSmallLife.cginc"
            fixed4 _Color;
            struct appdata { float4 vertex : POSITION; float2 shape : TEXCOORD0; float4 seed : TEXCOORD1; float4 way : TEXCOORD2; };

            float3 Bat (float t, float s, float3 r)
            {
                float a = t + s * 50;                                                    // loops with sudden turns, never the same twice
                return float3(r.x * (sin(a) * 0.7 + 0.3 * sin(a * 2.3 + s * 7)), r.y * (0.6 * sin(a * 1.7 + s * 3) + 0.4 * sin(a * 3.9 + s)), r.z * (cos(a * 0.81 + s * 11) * 0.7 + 0.3 * sin(a * 2.9 + s * 5)));
            }
            float3 Crow (float t, float s, float4 way, out float on)
            {
                float u = frac(t / way.w + 0.02 * s), k = u * way.w * 11 / max(length(way.xyz), 1);     // 11 m/s, then a pause until the next flight
                on = k < 1 ? 1 : 0;
                float3 along = normalize(way.xyz), side = normalize(cross(along, float3(0, 1, 0)));
                return way.xyz * k + side * ((Hash1(s * 7) - 0.5) * 26 + 2 * sin(t * 0.4 + s * 9)) + along * ((Hash1(s * 3) - 0.5) * 34) + float3(0, (Hash1(s * 5) - 0.5) * 9 + 1.2 * sin(t * 0.5 + s * 4), 0);
            }

            float4 vert (appdata v) : SV_POSITION
            {
                float s = v.seed.x, t = LifeTime(), on = 1; bool crow = v.seed.y > 0.5;
                float3 p, q;
                if (crow) { p = Crow(t, s, v.way, on); float o2; q = Crow(t + 0.05, s, v.way, o2); }
                else { p = Bat(t * v.seed.w, s, v.way.xyz); q = Bat((t + 0.05) * v.seed.w, s, v.way.xyz); }
                float3 f = q - p; f /= max(length(f), 1e-4);
                float3 r = cross(float3(0, 1, 0), f); r /= max(length(r), 1e-3); float3 u = cross(f, r);
                float beat = crow ? sin(t * 17 + s * 40) * (0.35 + 0.65 * step(0.3, frac(t * 0.13 + s))) * 0.55 : sin(t * 58 + s * 40) * 0.8;     // crows row and glide, bats never stop
                float x = v.shape.x, y = v.shape.y, h = v.seed.z;
                float3 w = r * (x * cos(beat * abs(x)) * h) + u * (sin(beat * abs(x) * 1.2) * abs(x) * h) + f * (y * h - (crow ? 0 : 0.25 * h * abs(x) * beat));
                float3 home = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)).xyz;
                return on > 0.5 ? mul(UNITY_MATRIX_VP, float4(home + p + w, 1)) : float4(0, 0, 0, 0);
            }
            fixed4 frag () : SV_Target { return _Color; }
            ENDCG
        }
    }
    Fallback Off
}
