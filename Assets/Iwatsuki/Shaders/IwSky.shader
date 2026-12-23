// IwSky.shader  -  the sky of the town and rail scenes: a cube picture painted by Tools/world/sky/make_skies.py (or a photograph for the day), as Unity's
// Skybox/Cubemap, plus two things: _ReflTex, the small cube that glass and car paint mirror (IwSky.cs hands it to the shaders), and _IwSkyTurn, which
// turns the sky with the scene's directional light where a scene is not laid out to the north (rail scenes). §10.3 step 12.
Shader "Iwatsuki/Sky"
{
    Properties
    {
        _Tint ("Tint (0.5 = none)", Color) = (0.5, 0.5, 0.5, 0.5)
        _Exposure ("Exposure", Range(0, 8)) = 1
        _Rotation ("Rotation", Range(0, 360)) = 0
        [NoScaleOffset] _Tex ("Sky", Cube) = "black" {}
        [NoScaleOffset] _ReflTex ("What glass and paint mirror", Cube) = "black" {}
        _ReflStrength ("Mirror strength", Range(0, 4)) = 1
        _ReflFullAt ("Baked light for the full mirror", Range(0.01, 1)) = 0.1
        _LightAzimuth ("Bearing of the directional light this sky was made for", Range(0, 360)) = 0
        [Toggle] _Night ("Sky of the night (public halls have half of their lamps off, IwWindow.shader)", Float) = 0
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 2.0
            #include "UnityCG.cginc"
            samplerCUBE _Tex; half4 _Tex_HDR; half4 _Tint; half _Exposure; float _Rotation; float4 _IwSkyTurn;
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert (float4 vertex : POSITION)
            {
                v2f o; UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(vertex);
                float s, c; sincos(_Rotation * UNITY_PI / 180, s, c);
                float3 d = vertex.xyz;
                d.xz = float2(d.x * c - d.z * s, d.x * s + d.z * c);
                float2 t = _IwSkyTurn.xy; if (dot(t, t) < 0.5) t = float2(0, 1);          // nobody set the global (a material preview)
                d.xz = float2(d.x * t.y - d.z * t.x, d.x * t.x + d.z * t.y);
                o.dir = d; return o;
            }
            half4 frag (v2f i) : SV_Target
            {
                half3 c = DecodeHDR(texCUBE(_Tex, i.dir), _Tex_HDR);
                return half4(c * _Tint.rgb * unity_ColorSpaceDouble.rgb * _Exposure, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
