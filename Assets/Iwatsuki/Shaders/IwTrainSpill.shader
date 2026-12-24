// IwTrainSpill.shader  -  the light a train throws through its windows and open doors onto the platform (FR-692). A train comes and goes, so the
// lightmap cannot hold it, and 24 door lights per train are not in the budget (report §10.3 step 6). One flat piece per car lies 12 mm over the platform
// (CarriageBuilder.PlatformLight.cs); its picture is calculated from the lamps and the openings of the car (Tools/world/station/train_spill.py).
// The same pass draws the light of the head and tail lamps on the track (CarBeam.png, FR-696).
//   _MainTex   R = windows and closed doors, G = what open doors add; square roots, so that BC7 keeps the dark part
//   _Gain      light on the car's own floor / light on the platform
//   _Door      0 closed .. 1 open, _Clip = x range of the platform (world, m): set per train by PlatformTrain
// Blend DstColor One as IwLightPool: result = what is there x (1 + light), so white line, yellow blocks and dirt get brighter and black stays black (§7).
Shader "Iwatsuki/Train Spill"
{
    Properties
    {
        [NoScaleOffset] _MainTex ("Light through windows (R) and doors (G)", 2D) = "black" {}
        _Color ("Colour", Color) = (0.94, 1, 0.96, 1)
        _Gain ("Car floor / platform", Float) = 10
        _Door ("Doors open", Range(0, 1)) = 0
        _Clip ("Platform from x to x", Vector) = (-100000, 100000, 0, 0)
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
            sampler2D _MainTex; fixed4 _Color; float _Gain, _Door; float4 _Clip;
            struct v2f { float4 pos : SV_POSITION; float3 uvx : TEXCOORD0; };
            v2f vert(appdata_img v)
            {
                v2f o; o.pos = UnityObjectToClipPos(v.vertex);
                o.uvx = float3(v.texcoord, mul(unity_ObjectToWorld, v.vertex).x);
                return o;
            }
            fixed4 frag(v2f i) : SV_Target
            {
                float2 l = tex2D(_MainTex, i.uvx.xy).rg; l *= l;
                float k = pow(1 + _Gain * (l.r + _Door * l.g), 0.4545) - 1;                      // gamma colours (rule 1): light adds before the root
                k *= step(_Clip.x, i.uvx.z) * step(i.uvx.z, _Clip.y);
                return fixed4(_Color.rgb * k, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
