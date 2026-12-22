// IwShopRoom.shader  -  the rooms behind the shop windows (Tools/world/blender/shop_rooms.py). The light of the shop's own lamps is in the vertex
// colours (rgb: open, alpha: the one lamp left on at night) and is drawn as emission; no lightmap texel, no run-time lamp. ST-9; FR-200.
// The street gets its light from the pane in front (IwShopPane.shader), so the Meta pass gives nothing.
Shader "Iwatsuki/Shop Room"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Goods (atlas)", 2D) = "white" {}
        _Light ("Lamps, evening (vertex rgb x this)", Range(0, 4)) = 2
        _LampLeft ("Lamp left on (vertex alpha x this)", Color) = (0, 0, 0, 1)
        _Glossiness ("Smoothness", Range(0, 1)) = 0.2
        _Metallic ("Metallic", Range(0, 1)) = 0
        [HideInInspector] _BumpMap ("", 2D) = "bump" {}
        [HideInInspector] _BumpScale ("", Float) = 1
        [HideInInspector] _EmissionColor ("", Color) = (0, 0, 0)
        [HideInInspector] _EmissionMap ("", 2D) = "white" {}
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows nolightmap noambient
        #pragma target 3.0
        sampler2D _MainTex;
        fixed4 _Color; half _Glossiness, _Metallic, _Light; half4 _LampLeft;
        struct Input { float2 uv_MainTex; fixed4 color : COLOR; };
        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 a = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = a.rgb; o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Alpha = 1;
            #ifndef UNITY_PASS_META
            o.Emission = a.rgb * (IN.color.rgb * _Light + IN.color.a * _LampLeft.rgb);
            #endif
        }
        ENDCG
    }
    FallBack "Standard"
}
