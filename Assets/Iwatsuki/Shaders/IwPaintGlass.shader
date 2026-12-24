// IwPaintGlass.shader  -  see-through glass (car windows, booths, shelters): dark tint, premultiplied, the sky mirrored at full strength. GR-7; FR-162.
Shader "Iwatsuki/Clear Glass"
{
    Properties
    {
        _Color ("Colour, alpha = tint", Color) = (0.1, 0.1, 0.1, 0.4)
        _MainTex ("Albedo", 2D) = "white" {}
        _BumpMap ("", 2D) = "bump" {}
        _BumpScale ("", Float) = 1
        _Glossiness ("Smoothness", Range(0, 1)) = 0.95
        _Metallic ("Metallic", Range(0, 1)) = 0
        _EmissionColor ("Emission", Color) = (0, 0, 0)
        _EmissionMap ("", 2D) = "white" {}
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.1
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.85
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 3.5
        _LampStreak ("Highlight of the baked lamps", Range(0, 4)) = 1
        [HideInInspector] _Mode ("", Float) = 3
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 10
        [HideInInspector] _ZWrite ("", Float) = 0
        [HideInInspector] _GlossyReflections ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" }
        LOD 200
        CGPROGRAM
        #pragma surface surf IwMirror alpha:premul
        #pragma target 3.0
        #pragma multi_compile_instancing
        #define IW_LAMP_STREAK
        half _LampStreak;
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex;
        fixed4 _Color; half _Glossiness, _Metallic; half4 _EmissionColor;
        struct Input { float2 uv_MainTex; };
        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            fixed4 a = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = a.rgb; o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Occlusion = 1; o.Alpha = a.a; o.Mirror = 1; o.Emission = _EmissionColor.rgb;
        }
        ENDCG
    }
    FallBack "Standard"
}
