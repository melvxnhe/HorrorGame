// IwContactShadow.shader  -  soft contact shadow under things that stand on the ground (graphics loop r1, LI-12 / GR-3; the report has none, §7
// lists only lightmaps, one sun shadow and the 0.25 m screen-space occlusion: DECISIONS FR-174). One merged mesh of flat quads per part of the
// town and one quad under every moving vehicle. The mask is computed, no texture: a rounded box from the metres in the vertices, so the soft
// edge is equally wide round a bollard and round a bus. Multiplies what is there (Blend DstColor Zero), so black stays black and lamp light on
// the road is darkened as well. Fades out between _FadeNear and _FadeFar metres. No light mode: drawn once, after all opaque passes.
//   uv0 = metres from the quad's centre; uv1 = half size x, half size y (both incl. the soft edge), soft edge width, darkness
Shader "Iwatsuki/ContactShadow"
{
    Properties
    {
        _Strength ("Strength", Range(0, 1.5)) = 1
        _FadeNear ("Fade starts (m)", Float) = 45
        _FadeFar ("Fade ends (m)", Float) = 60
    }
    SubShader
    {
        Tags { "Queue" = "AlphaTest+20" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Blend DstColor Zero
            ZWrite Off
            Cull Off
            Offset -1, -1
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float _Strength, _FadeNear, _FadeFar;
            struct appdata { float4 vertex : POSITION; float2 local : TEXCOORD0; float4 box : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float3 local : TEXCOORD0; float4 box : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                float d = distance(mul(unity_ObjectToWorld, v.vertex).xyz, _WorldSpaceCameraPos);
                o.local = float3(v.local, saturate((_FadeFar - d) / max(_FadeFar - _FadeNear, 0.01)));
                o.box = v.box;
                return o;
            }
            fixed4 frag(v2f i) : SV_Target
            {
                float soft = max(i.box.z, 0.01);
                float2 q = abs(i.local.xy) - i.box.xy + soft;                 // rounded box, corner radius = soft edge
                float d = length(max(q, 0)) + min(max(q.x, q.y), 0) - soft;   // 0 on the outer edge, negative inside
                float m = smoothstep(0, soft, -d);
                float k = saturate(i.box.w * _Strength * m * i.local.z);
                return fixed4((1 - k).xxx, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
