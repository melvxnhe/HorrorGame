// IwPaint.shader  -  car paint, lamps, wheels, chrome and other polished things: Standard lighting plus the mirrored sky (IwSkyMirror.cginc), dirt towards
// the road. GR-7, LI-10; DECISIONS FR-162.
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
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.06
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.7
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 4
        _LampStreak ("Highlight of the baked lamps", Range(0, 4)) = 1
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
        #define IW_LAMP_STREAK
        half _LampStreak;
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _BumpMap, _EmissionMap;
        fixed4 _Color; half4 _EmissionColor; half _Glossiness, _Metallic, _BumpScale, _DirtHeight, _Dirt;
        struct Input { float2 uv_MainTex; float3 worldPos; };
        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            fixed4 a = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            half d = _Dirt * saturate(1 - max(IN.worldPos.y, 0) / max(_DirtHeight, 0.01)); d *= d * (1.5 - 0.5 * _Dirt);
            o.Albedo = lerp(a.rgb, a.rgb * 0.45 + half3(0.035, 0.03, 0.025), saturate(d));
            #ifdef _NORMALMAP
            o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            o.Metallic = _Metallic; o.Smoothness = lerp(_Glossiness, 0.25, saturate(d)); o.Occlusion = 1; o.Alpha = 1;
            o.Mirror = 1 - 0.85 * saturate(d);
            o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
        }
        ENDCG
    }
    FallBack "Standard"
}
