// IwShopPane.shader  -  the glass of a shop window with a real room behind it: clear, a trace of dust, the sky mirrored. ST-9; FR-200.
// _EmissionColor is NOT drawn: it is the light the lit room throws on the pavement, read by IwWorldBuilder.LightSources (the material names
// begin with IW_Bldg_ShopGlassLit). At night the material is swapped for a closed shutter (<name>_Night, IwNightEmissives).
Shader "Iwatsuki/Shop Pane"
{
    Properties
    {
        _Color ("Dust colour, alpha = share", Color) = (0.05, 0.055, 0.055, 0.06)
        _MainTex ("Albedo", 2D) = "white" {}
        _BumpMap ("", 2D) = "bump" {}
        _BumpScale ("", Float) = 1
        _Glossiness ("Smoothness", Range(0, 1)) = 0.96
        _Metallic ("Metallic", Range(0, 1)) = 0
        _EmissionColor ("Light on the street (not drawn)", Color) = (0, 0, 0)
        _EmissionMap ("", 2D) = "white" {}
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.07
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.8
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 3.5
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
        #include "IwSkyMirror.cginc"
        fixed4 _Color; half _Glossiness, _Metallic;
        struct Input { float3 worldPos; };
        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            o.Albedo = _Color.rgb; o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Occlusion = 1; o.Alpha = _Color.a; o.Mirror = 1; o.Emission = 0;
        }
        ENDCG
    }
    FallBack "Standard"
}
