// IwPerson.shader  -  the figures in and on the vehicles (Tools/world/people, DECISIONS FR-330): Standard lighting, one material per figure with the
// hair cut out of the same picture. Vertex colour: r = how open the place is (folds, lap, under the cap: darkens the light of the probes),
// g = where _TopColor tints (the riders' shirts), b = light of the lamps of the cabin they sit in (baked by cabin_light.py, see IwCabin.shader).
Shader "Iwatsuki/Person"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Albedo", 2D) = "white" {}
        [NoScaleOffset] _PackMap ("Normal x, y; cut-out in alpha", 2D) = "white" {}
        _BumpScale ("Normal scale", Float) = 1
        _TopColor ("Colour of the shirt (vertex g)", Color) = (1, 1, 1, 1)
        _Glossiness ("Smoothness", Range(0, 1)) = 0.22
        [HideInInspector] _Metallic ("", Float) = 0
        _CabinLight ("Light of the cabin lamps (vertex b)", Color) = (0, 0, 0, 0)
        _Cutoff ("Cut-out", Range(0, 1)) = 0.45
        [HideInInspector] _EmissionColor ("", Color) = (0, 0, 0)
        [HideInInspector] _Mode ("", Float) = 1
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" }
        LOD 200
        Cull Off
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows addshadow
        #pragma target 3.0
        #pragma multi_compile_instancing
        sampler2D _MainTex, _PackMap;
        fixed4 _Color; half _Glossiness, _BumpScale, _Cutoff; half4 _CabinLight;
        UNITY_INSTANCING_BUFFER_START(Props)
            UNITY_DEFINE_INSTANCED_PROP(fixed4, _TopColor)
        UNITY_INSTANCING_BUFFER_END(Props)
        struct Input { float2 uv_MainTex; fixed4 color : COLOR; fixed facing : VFACE; };
        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 p = tex2D(_PackMap, IN.uv_MainTex);
            clip(p.a - _Cutoff);
            half3 n; n.xy = (p.rg * 2 - 1) * _BumpScale; n.z = sqrt(1 - saturate(dot(n.xy, n.xy)));
            n.z *= IN.facing > 0 ? 1 : -1;                                            // the back of a hair strand
            fixed3 c = tex2D(_MainTex, IN.uv_MainTex).rgb * _Color.rgb;
            c *= lerp(fixed3(1, 1, 1), UNITY_ACCESS_INSTANCED_PROP(Props, _TopColor).rgb, IN.color.g);
            half open = IN.color.r;
            o.Albedo = c * (0.55 + 0.45 * open);                                      // contact darkness also under the lamps
            o.Normal = n; o.Smoothness = _Glossiness; o.Metallic = 0; o.Occlusion = open;
            o.Emission = c * _CabinLight.rgb * IN.color.b;
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Transparent/Cutout/VertexLit"
}
