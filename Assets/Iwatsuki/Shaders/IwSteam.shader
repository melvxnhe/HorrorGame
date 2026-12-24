// IwSteam.shader ("Iwatsuki/Steam")  -  a little steam from a kitchen vent or a pot (graphics loop r2, P10; DECISIONS FR-386). Seven soft quads that rise,
// spread and vanish within two metres, lit by the lamp beside the vent. Not fog (CLAUDE.md): it exists only in front of its vent.
//   POSITION = mouth of the vent    uv0 = corner -1..1    uv1 = seed, place in the row 0..1, seconds of a puff, height it climbs (m)    uv2 = direction it blows out (x, z), first size, last size (m)
Shader "Iwatsuki/Steam"
{
    Properties
    {
        _LampColor ("Light on it", Color) = (0.9, 0.7, 0.5, 1)
        _Cover ("Cover", Range(0, 1)) = 0.16
        _FadeNear ("Fade starts (m)", Float) = 26
        _FadeFar ("Fade ends (m)", Float) = 38
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+18" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "IwSmallLife.cginc"
            fixed4 _LampColor; half _Cover; float _FadeNear, _FadeFar;
            inline float LifeFade (float d) { return saturate((_FadeFar - d / LifeReach()) / max(_FadeFar - _FadeNear, 0.01)); }
            struct appdata { float4 vertex : POSITION; float2 corner : TEXCOORD0; float4 seed : TEXCOORD1; float4 blow : TEXCOORD2; };
            struct v2f { float4 pos : SV_POSITION; float4 uv : TEXCOORD0; half4 col : COLOR; };
            v2f vert (appdata v)
            {
                v2f o; float c = LifeTime() / v.seed.z + v.seed.y, k = floor(c), u = c - k, s = Hash1(k + v.seed.x * 57), s2 = Hash1(k * 1.7 + v.seed.x * 91);
                float3 home = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)).xyz; float2 wd = LifeWindDir() * LifeWind();
                float out1 = 0.34 * (1 - exp(-u * 5));
                float3 w = home + float3(v.blow.x, 0, v.blow.y) * out1 + float3(0, v.seed.w * (u * u * 0.55 + u * 0.45), 0) + float3(wd.x, 0, wd.y) * (0.9 * u * u) + float3(s - 0.5, 0, s2 - 0.5) * (0.35 * u);
                float d = distance(w, _WorldSpaceCameraPos), size = lerp(v.blow.z, v.blow.w, sqrt(u)) * (0.8 + 0.4 * s);
                float3 vp = mul(UNITY_MATRIX_V, float4(w, 1)).xyz; vp.xy += v.corner * size;
                o.pos = mul(UNITY_MATRIX_P, float4(vp, 1)); o.uv = float4(v.corner, s * 30, u);
                half a = _Cover * saturate(u * 7) * (1 - u) * (1 - u) * LifeFade(d) * saturate((d - 0.6) * 1.5) * (0.55 + 0.9 * s2);
                o.col = half4(_LampColor.rgb * (1 - 0.6 * u) + LifeProbe(float3(0, 1, 0)), a);
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float2 p = i.uv.xy; float r = dot(p, p), t = i.uv.z + i.uv.w * 2.2;
                float2 q = p * 2.1 + float2(t, -t * 1.7);                                 // rolling lumps
                half n = 0.5 + 0.28 * sin(q.x * 1.9 + 1.6 * sin(q.y * 1.7 + t)) + 0.22 * sin(q.y * 3.1 + 1.9 * sin(q.x * 2.3 - t));
                half a = i.col.a * saturate(1 - r) * saturate(1 - r) * saturate(n * 1.5);
                return fixed4(i.col.rgb * a, a);
            }
            ENDCG
        }
    }
    Fallback Off
}
