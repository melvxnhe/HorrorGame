// IwPaint.shader  -  car paint, lamps, wheels, chrome and other polished things: Standard lighting plus the mirrored sky (IwSkyMirror.cginc), dirt towards
// the road, street lamps along the shoulder. GR-7, LI-10; DECISIONS FR-162, FR-465. IW_LAMP: lit lamps by an amount map (FR-333).
Shader "Iwatsuki/Paint"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal scale", Float) = 1
        _Glossiness ("Smoothness", Range(0, 1)) = 0.75
        _Metallic ("Metallic", Range(0, 1)) = 0
        _EmissionColor ("Emission", Color) = (0, 0, 0)
        _EmissionMap ("Emission map", 2D) = "white" {}
        [Toggle(IW_LAMP)] _Lamp ("Lamp: the map holds light amounts (R running, G brake)", Float) = 0
        _LampMix ("Share of running light, brake light, plate lamp", Vector) = (1, 0, 0, 0)
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.06
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.7
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 4
        _LampStreak ("Highlight of the baked lamps", Range(0, 4)) = 1
        _LampLine ("Lamps drawn along shoulder and roof edge", Range(0, 12)) = 0
        _DirtHeight ("Road dirt up to (m above y 0)", Range(0, 2)) = 0.55
        _Dirt ("Road dirt strength", Range(0, 1)) = 0
        [Toggle(IW_METAL)] _Metal ("Metal (colours the mirror)", Float) = 0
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
        #pragma surface surf IwMirror fullforwardshadows
        #pragma target 3.0
        #pragma multi_compile_instancing
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local IW_METAL
        #pragma shader_feature_local IW_LAMP
        #define IW_LAMP_STREAK
        #define IW_LAMP_LINE
        half _LampStreak, _LampLine;
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _BumpMap, _EmissionMap;
        fixed4 _Color; half4 _EmissionColor, _LampMix; half _Glossiness, _Metallic, _BumpScale, _DirtHeight, _Dirt;
        struct Input { float2 uv_MainTex; float3 worldPos; };
        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            fixed4 a = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            half d = 0;
            UNITY_BRANCH if (_Dirt > 0)                                    // dust and dried splash: full at the sill, less with the height, its upper edge broken along the car (FR-465)
            {
                float2 p = IN.uv_MainTex * float2(4, 2) + dot(_Color.rgb, half3(13, 7, 29));          // metres on the paint (streets_cars.py), another pattern per colour
                half n = 0.5 + 0.25 * sin(p.x * 6.1 + 2 * sin(p.y * 5.3)) + 0.25 * sin(p.x * 15.7 + 1.7 * sin(p.x * 2.9 + p.y * 4));
                half t = 1 - max(IN.worldPos.y, 0) / max(_DirtHeight, 0.01);
                d = _Dirt * saturate(1.6 * t - 0.6 * n * (1 - t));
            }
            o.Albedo = lerp(a.rgb, half3(0.235, 0.21, 0.175), d);
            #ifdef _NORMALMAP
            o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            o.Metallic = _Metallic * (1 - d); o.Smoothness = lerp(_Glossiness, 0.25, d); o.Occlusion = 1; o.Alpha = 1;
            o.Mirror = 1 - 0.85 * d;
            half3 e = tex2D(_EmissionMap, IN.uv_MainTex).rgb;
            #ifdef IW_LAMP
            e = dot(e.rg, _LampMix.xy)                                    // lit lamp behind its lens: core, bowl, light line (FR-333)
              + a.rgb * (_LampMix.z * step(1, IN.uv_MainTex.x) * (0.35 + 0.65 * frac(IN.uv_MainTex.y * 8)));      // rear number plate (u + 1) under its small lamp
            #endif
            o.Emission = e * _EmissionColor.rgb;
        }
        ENDCG
    }
    FallBack "Standard"
}
