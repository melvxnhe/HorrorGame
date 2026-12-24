// IwCabin.shader  -  the inside of a vehicle with its own lamps on (bus, taxi; DECISIONS FR-331): Standard lighting plus the light of the ceiling lamps, baked per
// corner into vertex blue by Tools/world/blender/cabin_light.py (distance, angle and shadow of the seats, poles and people). No Light component
// (section 10.3 step 13): a moving Light would cost a pass over the street and could throw a cone. A mesh without vertex colours reads white: keep
// _CabinLight black there.
Shader "Iwatsuki/Cabin"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal scale", Float) = 1
        _Glossiness ("Smoothness", Range(0, 1)) = 0.3
        _Metallic ("Metallic", Range(0, 1)) = 0
        _CabinLight ("Light of the cabin lamps (vertex b)", Color) = (0, 0, 0, 0)
        _EmissionColor ("Emission", Color) = (0, 0, 0)
        _EmissionMap ("Emission map", 2D) = "white" {}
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
        #pragma surface surf Standard fullforwardshadows
        #pragma target 3.0
        #pragma multi_compile_instancing
        #pragma shader_feature_local _NORMALMAP
        sampler2D _MainTex, _BumpMap, _EmissionMap;
        fixed4 _Color; half _Glossiness, _Metallic, _BumpScale; half4 _CabinLight, _EmissionColor;
        struct Input { float2 uv_MainTex; fixed4 color : COLOR; };
        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed3 c = tex2D(_MainTex, IN.uv_MainTex).rgb * _Color.rgb;
            o.Albedo = c;
            #ifdef _NORMALMAP
            o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Occlusion = IN.color.r; o.Alpha = 1;
            o.Emission = c * _CabinLight.rgb * IN.color.b + tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
        }
        ENDCG
    }
    FallBack "Standard"
}
