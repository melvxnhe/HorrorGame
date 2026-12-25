// IwWallMark.shader  -  soot, rust, lime, old signs and repairs that lie on a wall (graphics loop round 8, FR-731 and FR-755).
// Standard lighting (baked lightmap, shadowmask, probes, sun and lamps with shadows), blended over the wall by the alpha of the picture, drawn as the
// last of the solid things (queue 2500): the Built-in pipeline gives no shadow to anything drawn later, so a mark in the shade of a tree stood there in
// full sun. Unity's own Standard shader cannot do this: its editor puts the queue of a blended material back to 3000 at every import, without a word
// in the scene. This shader has no CustomEditor on purpose, so nobody checks the queue. It writes no depth and casts no shadow: the wall behind does both.
// Properties have the names of Standard, so IwMaterialBuilder and the light baker (which sees it as see-through: IwMaterialBuilder.MarksForBake) need nothing new.
Shader "Iwatsuki/WallMark"
{
    Properties
    {
        _Color ("Colour (alpha: strength)", Color) = (1, 1, 1, 1)
        _MainTex ("Picture (alpha: cover)", 2D) = "white" {}
        _Glossiness ("Smoothness", Range(0, 1)) = 0.08
        [Gamma] _Metallic ("Metallic", Range(0, 1)) = 0
        [HideInInspector] [Normal] _BumpMap ("", 2D) = "bump" {}
        [HideInInspector] _BumpScale ("", Float) = 1
        [HideInInspector] _EmissionColor ("", Color) = (0, 0, 0)
        [HideInInspector] _EmissionMap ("", 2D) = "white" {}
        [HideInInspector] _Mode ("", Float) = 2
        [HideInInspector] _SrcBlend ("", Float) = 5
        [HideInInspector] _DstBlend ("", Float) = 10
        [HideInInspector] _ZWrite ("", Float) = 0
        [HideInInspector] _GlossyReflections ("", Float) = 1
        [HideInInspector] _Cutoff ("", Float) = 0.5
    }
    SubShader
    {
        Tags { "Queue" = "AlphaTest+50" "RenderType" = "Transparent" "IgnoreProjector" = "True" "ForceNoShadowCasting" = "True" }
        LOD 200
        ZWrite Off
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows decal:blend nofog nodynlightmap noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        sampler2D _MainTex;
        fixed4 _Color;
        half _Glossiness, _Metallic;

        struct Input { float2 uv_MainTex; fixed4 color : COLOR; };      // colour of the corners: tint and strength of one stain (bldg/wall_stains.py); a mesh without them gives white = the picture as it is

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color * IN.color;
            o.Albedo = c.rgb;
            o.Alpha = c.a;
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness;
        }
        ENDCG
    }
}
