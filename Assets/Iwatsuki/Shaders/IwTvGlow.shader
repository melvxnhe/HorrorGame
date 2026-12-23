// IwTvGlow.shader ("Iwatsuki/TvGlow")  -  the light of a television on a drawn curtain, seen from the street (graphics loop r2, P10; DECISIONS FR-387).
// A quad 1 cm in front of a dark window, added to it. A new shot every 2-7 seconds, mostly blue-white, no two houses in step; nothing flashes faster.
// The light sits low (the set stands on a board) and dies out towards the sides, the folds of the curtain show in it.
//   uv0 = metres on the window from its middle    uv1 = half width, half height (m), seed, brightness
Shader "Iwatsuki/TvGlow"
{
    Properties { _Bright ("Brightness", Range(0, 2)) = 0.5 _FadeFar ("Ends (m)", Float) = 60 }
    SubShader
    {
        Tags { "Queue" = "AlphaTest+35" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Blend One One
            ZWrite Off
            Offset -1, -1
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "IwSmallLife.cginc"
            half _Bright; float _FadeFar;
            struct appdata { float4 vertex : POSITION; float2 p : TEXCOORD0; float4 par : TEXCOORD1; };
            struct v2f { float4 pos : SV_POSITION; float2 p : TEXCOORD0; float4 par : TEXCOORD1; half4 shot : TEXCOORD2; };
            half3 Shot (float k, float s)
            {
                float a = Hash1(k + s * 17), b = Hash1(k * 1.3 + s * 5 + 2);
                half3 c = a < 0.62 ? half3(0.48, 0.70, 1) : a < 0.84 ? half3(0.66, 0.84, 1) : half3(0.90, 0.88, 0.84);
                return c * (0.35 + 0.65 * b);
            }
            v2f vert (appdata v)
            {
                v2f o; float3 w = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)).xyz; o.pos = mul(UNITY_MATRIX_VP, float4(w, 1)); o.p = v.p; o.par = v.par;
                float s = v.par.z, t = LifeTime() + s * 100, c = t / 4.1 + 0.18 * sin(t * 0.61 + s) + 0.06 * sin(t * 1.7), k = floor(c);      // never runs back: the slope stays above 0
                half3 l = lerp(Shot(k - 1, s), Shot(k, s), saturate((c - k) * 30));
                l *= 0.93 + 0.05 * sin(t * 3.3 + s * 9) + 0.03 * sin(t * 7.9);           // people move in the picture
                o.shot = half4(l * (v.par.w * _Bright * saturate((_FadeFar - distance(w, _WorldSpaceCameraPos) / LifeReach()) * 0.1)), 0.35 * sin(k * 2.4 + s));
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float2 q = i.p / i.par.xy;                                                // -1..1
                half fold = 0.5 + 0.5 * sin(i.p.x * 41 + 1.6 * sin(i.p.x * 11 + i.par.z * 40)); fold = 0.55 + 0.45 * fold * fold;
                half gap = 1 - 0.55 * smoothstep(0.02, 0.0, abs(i.p.x + 0.008 * sin(i.p.y * 5)));      // the two halves meet in the middle
                float2 g = float2(q.x * 0.9 - i.shot.w, (q.y + 0.75) * 0.75);
                half m = exp(-1.5 * dot(g, g)) * saturate((1 - abs(q.x)) * 14) * saturate((1 - abs(q.y)) * 14);
                return fixed4(i.shot.rgb * (m * fold * gap), 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
