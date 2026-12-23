// IwHidden.shader ("Iwatsuki/Hidden")  -  a material slot that draws nothing: the cloth that was modelled into a lightmapped chunk and now hangs in front of it
// as a moving copy (IwWorldBuilder.SmallLife.cs, graphics loop r2, P10; DECISIONS FR-381). All corners fall on one point: no pixel, no shadow. For the light bake it
// is a cut-out whose alpha is 0 everywhere, so the copy in front of it is neither shaded nor doubled there.
Shader "Iwatsuki/Hidden"
{
    Properties
    {
        _Color ("Colour", Color) = (0,0,0,0)
        _MainTex ("Albedo (holes in A)", 2D) = "white" {}
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
    }
    SubShader
    {
        Tags { "Queue" = "AlphaTest" "RenderType" = "TransparentCutout" }
        Pass
        {
            ZWrite Off
            ColorMask 0
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            float4 vert (float4 v : POSITION) : SV_POSITION { return float4(0, 0, 0, 1); }
            fixed4 frag () : SV_Target { return 0; }
            ENDCG
        }
        UsePass "Standard/META"
    }
    Fallback Off
}
