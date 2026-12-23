// IwLampDip.shader ("Iwatsuki/LampDip")  -  an old tube that stutters (graphics loop r2, P10; DECISIONS FR-388). The light of the street lamps is baked, so
// a lamp cannot go out; but it can be taken away for a moment: a box round the lamp multiplies everything in it, the glowing head, the road, walls, weeds and
// whoever walks there, by (1 - dip x share of the lamp at that place). The place of every pixel comes from the camera's depth picture. IwSmallLife.cs switches
// the renderer on only while the tube stutters: no cost otherwise.
Shader "Iwatsuki/LampDip"
{
    Properties
    {
        _Reach ("Reach (m)", Float) = 7
        _Share ("Share of the lamp in the light below it", Range(0, 1)) = 0.86
        _Dip ("Dip now", Range(0, 1)) = 0
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+30" "RenderType" = "Transparent" "IgnoreProjector" = "True" "DisableBatching" = "True" }
        Pass
        {
            Blend DstColor Zero
            ZWrite Off
            ZTest Always
            Cull Front
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"
            UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
            float _Reach, _Share, _Dip;
            struct v2f { float4 pos : SV_POSITION; float4 screen : TEXCOORD0; float3 ray : TEXCOORD1; float3 lamp : TEXCOORD2; };
            v2f vert (appdata_base v)
            {
                v2f o; float3 w = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = mul(UNITY_MATRIX_VP, float4(w, 1)); o.screen = ComputeScreenPos(o.pos); o.ray = w - _WorldSpaceCameraPos;
                o.lamp = mul(unity_ObjectToWorld, float4(0, 0, 0, 1)).xyz - _WorldSpaceCameraPos;
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float z = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_PROJ(_CameraDepthTexture, UNITY_PROJ_COORD(i.screen)));
                float3 p = i.ray * (z / dot(i.ray, -UNITY_MATRIX_V[2].xyz));             // from the camera to what this pixel shows
                float3 q = p - i.lamp; float d = length(q);
                float below = saturate(0.35 - q.y / max(d, 1e-3) * 0.9);                  // above the shade it is dark anyway
                float m = saturate(1 - d / _Reach); m = m * m * (3 - 2 * m);
                float k = max(m * lerp(0.35, 1, below), saturate(1.3 - d * 2.2));          // the head itself goes out
                return fixed4((1 - _Dip * _Share * k).xxx, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
