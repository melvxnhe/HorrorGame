// GameInspectDim.shader  -  the flat black 60 % backdrop of the inspect view (Phase C, PLAN C2; RP R5.8, TEAM_BRIEF: "background
// dimmed with a flat black overlay at 60 %"). A camera-facing quad behind the inspected copy: drawn after all world geometry
// (queue 3990), ZTest Always so nothing in the world shows through undimmed, ZWrite On so the copy (queue 4000, normal depth test)
// always lands in front of it even when a wall is closer than the copy. No blur (§10.11: no extra screen effects in gameplay).
Shader "Game/InspectDim"
{
    Properties { _Color ("Color", Color) = (0, 0, 0, 0.6) }
    SubShader
    {
        Tags { "Queue" = "Transparent+990" "RenderType" = "Transparent" "IgnoreProjector" = "True" "PreviewType" = "Plane" }
        Pass
        {
            ZTest Always ZWrite On Cull Off
            Blend SrcAlpha OneMinusSrcAlpha
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color;
            float4 vert (float4 v : POSITION) : SV_POSITION { return UnityObjectToClipPos(v); }
            fixed4 frag () : SV_Target { return _Color; }
            ENDCG
        }
    }
    Fallback Off
}
