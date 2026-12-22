// IwLightPool.shader  -  light from a changing lamp on the street around it (graphics loop r1, LI-15: signals and the level-crossing lamps; they
// change at run time, so the lightmap cannot hold them, and a realtime light per head is not in the budget, report §10.3 step 6). The mesh is
// a copy of the road, kerb and pavement triangles round the lamp (IwWorldBuilder.LightPools.cs), so the pool bends over the kerb and
// nothing swims. Blend DstColor One: result = what is there x (1 + pool), i.e. the paint and asphalt that are there get brighter; black
// stays black (§7, true blacks). Fades out between _FadeNear and _FadeFar metres.
//   uv0 = metres from the pool's centre (x, z); uv1 = 1 / radius, strength; _PoolColor is set per renderer (IwLightBreath)
Shader "Iwatsuki/LightPool"
{
    Properties
    {
        _PoolColor ("Colour", Color) = (1, 1, 1, 1)
        _FadeNear ("Fade starts (m)", Float) = 60
        _FadeFar ("Fade ends (m)", Float) = 80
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
            fixed4 _PoolColor;
            float _FadeNear, _FadeFar;
            struct appdata { float4 vertex : POSITION; float2 local : TEXCOORD0; float2 par : TEXCOORD1; };
            struct v2f { float4 pos : SV_POSITION; float3 local : TEXCOORD0; float2 par : TEXCOORD1; };
            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                float d = distance(mul(unity_ObjectToWorld, v.vertex).xyz, _WorldSpaceCameraPos);
                o.local = float3(v.local, saturate((_FadeFar - d) / max(_FadeFar - _FadeNear, 0.01)));
                o.par = v.par;
                return o;
            }
            fixed4 frag(v2f i) : SV_Target
            {
                float r = length(i.local.xy) * i.par.x;                       // 1 = the pool's radius
                float m = exp(-2.2 * r * r) * saturate((1.25 - r) * 3);       // bell with a clean end at 1.25 radii (edge of the mesh)
                return fixed4(_PoolColor.rgb * (m * i.par.y * i.local.z), 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
