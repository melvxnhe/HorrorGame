// IwScenery.shader  -  the strips behind the train's windows (Tools/world/station/scenery.py; built by CarriageBuilder.Cruise.cs, moved by
// SceneryStrip.cs). The pictures are finished renders: no light, no fog, no shadow, only the picture times _EmissionColor (the names are those of
// the Standard shader, because SceneryStrip sets _MainTex, _EmissionMap, _MainTex_ST and _EmissionColor through one property block).
// Blended instead of cut out: a cut edge shows the texture's pixels as steps along roofs and wires (art critic, graphics round 3, point 2).
// Render queue, set on the materials: far 2900, mid 2910, near 2920: after the sky, before the panes (3000).
Shader "Iwatsuki/Scenery"
{
    Properties
    {
        _MainTex ("Picture (alpha: sky is open)", 2D) = "black" {}
        [NoScaleOffset] _EmissionMap ("Same picture (set by SceneryStrip, not read)", 2D) = "black" {}
        _EmissionColor ("Brightness", Color) = (1, 1, 1, 1)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent-100" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Back
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex; float4 _MainTex_ST; fixed4 _EmissionColor;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
            v2f vert(appdata_img v) { v2f o; o.pos = UnityObjectToClipPos(v.vertex); o.uv = TRANSFORM_TEX(v.texcoord, _MainTex); return o; }
            fixed4 frag(v2f i) : SV_Target { fixed4 c = tex2D(_MainTex, i.uv); return fixed4(c.rgb * _EmissionColor.rgb, c.a); }
            ENDCG
        }
    }
}
