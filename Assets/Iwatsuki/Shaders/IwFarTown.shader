// IwFarTown.shader  -  every house of the far town in one material: walls, roofs, windows and doors from one picture (Bldg_FacadeTown; Tools/world/blender/backdrop_cells.py).
// The mesh says the rest in its vertex colour (Tools/world/blender/bldg/backdrop.py):
//   rgb    the paint: wall, roof, frame of the window, door. The alpha of the picture says where it goes on: 1 = painted, 1/2 = the thing has its own colour, 0 = glass
//   alpha  0-127: light of a street lamp on this corner of the wall (evening and night only)
//          128 + 32 x (1 lit in the evening + 2 lit at night) + a number 0-31: lit = hue (0-7) + 8 x strength (0-3); dark = how much of the sky the pane takes and how it hangs
// So a window has its own lamp, its own curtain and its own pane without a material of its own. By day IwWorldBuilder sets the emission colour to black (DayNoEmissionPrefixes).
// No light from here in the bake (Meta pass): the houses are bake objects of 0.4 texels per metre, a window is one texel or none.
Shader "Iwatsuki/Far Town"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Picture (alpha: paint, own colour, glass)", 2D) = "white" {}
        _EmissionMap ("The same windows with the lamp on", 2D) = "black" {}
        _EmissionColor ("Lamps (black by day)", Color) = (0, 0, 0)
        _LampGain ("Strength of the lit windows", Range(0, 60)) = 30
        _StreetGain ("Strength of the street lamps on the walls", Range(0, 60)) = 12
        _Glossiness ("Smoothness of walls and roofs", Range(0, 1)) = 0.14
        _GlassGloss ("Smoothness of the panes", Range(0, 1)) = 0.9
        _Metallic ("Metallic", Range(0, 1)) = 0
        _TownNoise ("Clouds, blots, water marks (Town_Noise)", 2D) = "grey" {}
        _Mottle ("Clouds on walls and roofs", Range(0, 1)) = 0.22
        _Streak ("Water marks on walls", Range(0, 1)) = 0.25
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.12
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.9
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 3
        _Across ("What stands opposite: metres to its roofs", Range(5, 60)) = 12
        _Night ("Night (0 = evening)", Range(0, 1)) = 0
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
        [HideInInspector] _Cutoff ("", Float) = 0.5
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf IwMirror fullforwardshadows vertex:vert
        #pragma target 3.0
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _EmissionMap, _TownNoise; fixed4 _Color; half4 _EmissionColor;
        half _LampGain, _StreetGain, _Glossiness, _GlassGloss, _Metallic, _Mottle, _Streak, _Across, _Night;
        struct Input { float2 uv_MainTex; float3 worldPos; float3 worldNormal; float4 paint : COLOR; };

        // the number of a window: 0-31
        inline float Number(float code) { return code - 32 * floor(code / 32); }
        // hue of the lamp behind the curtain: warm white, bulb, dim bulb, tube, daylight tube, television, red cloth, green cloth
        inline half3 Hue(float k)
        {
            half3 h = k < 0.5 ? half3(1.0, 0.86, 0.62) : k < 1.5 ? half3(1.0, 0.76, 0.46) : k < 2.5 ? half3(0.92, 0.60, 0.32) : half3(1.0, 0.97, 0.88);
            half3 g = k < 4.5 ? half3(0.86, 0.95, 1.0) : k < 5.5 ? half3(0.34, 0.46, 0.80) : k < 6.5 ? half3(1.0, 0.60, 0.46) : half3(0.80, 0.92, 0.55); return k < 3.5 ? h : g;
        }

        void vert (inout appdata_full v)
        {
            float code = floor(v.color.a * 255 + 0.5);                                               // every pane hangs a little differently and mirrors another piece of the sky
            if (code > 127.5) { float r = Number(code); v.normal = normalize(v.normal + 0.022 * float3(sin(r * 2.4), sin(r * 4.1 + 1), sin(r * 5.3 + 2))); }
        }

        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            float2 uv = IN.uv_MainTex; half4 c = tex2D(_MainTex, uv); half paint = saturate(c.a * 2 - 1), glass = saturate(1 - c.a * 2);
            half3 alb = c.rgb * lerp(half3(1, 1, 1), IN.paint.rgb, paint) * _Color.rgb;
            float code = floor(IN.paint.a * 255 + 0.5); bool window = code > 127.5; float3 n = IN.worldNormal; half3 light = 0; half mirror = 0;
            if (window)
            {
                float k = code - 128, state = floor(k / 32), num = Number(k); bool on = _Night > 0.5 ? state > 1.5 : state - 2 * floor(state / 2) > 0.5;
                float step8 = floor(num / 8); half strength = 0.16 + 0.10 * step8 * (1 + step8);                                                 // 0.16, 0.36, 0.76, 1.36: one to eight
                if (on) light = tex2D(_EmissionMap, uv).rgb * Hue(num - 8 * step8) * (strength * _LampGain);
                float3 v = normalize(IN.worldPos - _WorldSpaceCameraPos), r = reflect(v, n); float3 opp = IN.worldPos + r * (_Across / max(dot(r, n), 0.08));
                float2 hs = opp.xz / 8.7, hk = floor(hs); half h = frac(sin(dot(hk, float2(12.9898, 78.233))) * 437.585);
                half roof = 5.0 + 3.2 * h + (frac(h * 7.3) > 0.45 ? 1.5 * (1 - abs(2 * (hs.x - hk.x) - 1)) : 0), open = smoothstep(-0.03 * _Across, 0.03 * _Across, opp.y - roof);
                half share = 0.45 + 0.75 * frac(num * 0.379) + (num > 28.5 ? 0.9 : 0);
                mirror = glass * min(share * lerp(0.35, 1, open), 1 / max(IwMirrorShare(saturate(-dot(v, n))), 0.01));
            }
            else
            {
                half flatness = step(0.35, abs(n.y)); float2 q = lerp(float2(uv.x * 64 + dot(IN.worldPos.xz, float2(0.13, 0.17)), IN.worldPos.y), IN.worldPos.xz, flatness);
                half3 a = tex2D(_TownNoise, q * 0.071).rgb; half b = tex2D(_TownNoise, q * 0.31 + 0.37).r; half run = tex2D(_TownNoise, q * float2(0.16, 0.10)).b * (1 - flatness);
                alb *= (1 + _Mottle * (1.2 * a.r + 0.8 * b - 1)) * (1 - _Streak * (run - 0.14));
                half lamp = IN.paint.a * 2.008; light = alb * half3(1.0, 0.93, 0.78) * (lamp * lamp * _StreetGain);
            }
            o.Albedo = alb; o.Metallic = _Metallic; o.Smoothness = window ? lerp(0.22, _GlassGloss, glass) : _Glossiness; o.Occlusion = 1; o.Alpha = 1; o.Mirror = mirror;
            #ifdef UNITY_PASS_META
            o.Emission = 0;
            #else
            o.Emission = light * _EmissionColor.rgb;
            #endif
        }
        ENDCG
    }
    FallBack "Standard"
}
