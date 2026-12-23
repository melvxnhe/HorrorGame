// IwWindowRim.shader  -  the light of a lit window on the wall round it (graphics loop r3, FR-436; critic point 1: a lit window beside a black wall reads as a sticker). The mesh is
// a copy of the wall round the window (Tools/world/blender/window_rims.py), 5 mm in front of it. Pattern of IwLightPool.shader: Blend DstColor One, result = what is there
// x (1 + light), so plaster, tiles and dirt come out and black stays black (§7). It fades out between _FadeNear and _FadeFar metres.
//   uv0 = 0 at the window's frame, 1 where the light ends; colour rgb = light of the room, a = when it burns: 1 evening, 0.5 evening and night, 0 night
//   _EmissionColor: the day scene sets it to black like that of every IW_Window_Lit* material (IwWorldBuilder.ApplyDayMaterials), and the rims are gone
Shader "Iwatsuki/Window Rim"
{
    Properties
    {
        _Color ("", Color) = (1, 1, 1, 1)
        _EmissionColor ("Colour (black = off)", Color) = (1, 1, 1, 1)
        _Strength ("Strength", Range(0, 40)) = 24
        _Night ("Night scene", Range(0, 1)) = 0
        _FadeNear ("Fade starts (m)", Float) = 45
        _FadeFar ("Fade ends (m)", Float) = 70
    }
    SubShader
    {
        Tags { "Queue" = "AlphaTest+30" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Blend DstColor One
            ZWrite Off
            Cull Back
            Offset -1, -1
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            half4 _EmissionColor; half _Strength, _Night; float _FadeNear, _FadeFar;
            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; fixed4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half3 light : TEXCOORD1; };
            v2f vert(appdata v)
            {
                v2f o; o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.uv;
                float d = distance(mul(unity_ObjectToWorld, v.vertex).xyz, _WorldSpaceCameraPos);
                half on = _Night > 0.5 ? step(v.color.a, 0.75) : step(0.25, v.color.a);
                o.light = v.color.rgb * _EmissionColor.rgb * (_Strength * saturate((_FadeFar - d) / max(_FadeFar - _FadeNear, 0.01)));
                if (on * dot(_EmissionColor.rgb, 1) < 0.001) o.pos = float4(2, 2, 2, 1);     // off (all corners of a piece alike): no pixel is drawn
                return o;
            }
            half4 frag(v2f i) : SV_Target
            {
                half r = saturate(length(i.uv)), k = 1 - r;
                half m = 0.55 * k * k * exp(-1.2 * r) + 0.45 * (1 - r * r) * (1 - r * r);    // bright at the sill, a long soft tail: no line where it ends
                return half4(i.light * m, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
