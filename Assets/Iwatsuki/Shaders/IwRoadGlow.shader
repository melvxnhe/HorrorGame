// IwRoadGlow.shader  -  what the lamps of a driving car do to the road, without a Light component (GR-14; DECISIONS FR-165). A flat quad 3 cm over the
// road; uv = metres (x across, y along, from the bumper). It multiplies what is already there (Blend DstColor One), so the grain of the asphalt and
// the white markings light up and nothing grey floats over a dark road. y > 0: two low beams that overlap; y < 0: the red light behind the car.
Shader "Iwatsuki/Road Glow"
{
    Properties
    {
        _Color ("Head lamp colour", Color) = (1, 0.93, 0.8, 1)
        _Gain ("Head lamp strength (times the road at dusk)", Range(0, 20)) = 1.7
        _Tail ("Tail lamp colour", Color) = (1, 0.07, 0.04, 1)
        _TailGain ("Tail lamp strength", Range(0, 20)) = 3.5
        _HalfTrack ("Half the distance between the lamps (m)", Float) = 0.55
        _Reach ("Reach of the beams (m)", Float) = 12
        _Cap ("Largest value at dusk", Range(0, 20)) = 3
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-20" "IgnoreProjector" = "True" }
        Pass
        {
            Blend DstColor One
            ZWrite Off
            Cull Off
            Offset -1, -1
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            half4 _Color, _Tail; half _Gain, _TailGain, _HalfTrack, _Reach, _Cap;
            struct a2v { float4 vertex : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float2 m : TEXCOORD0; };
            v2f vert (a2v v) { v2f o; UNITY_SETUP_INSTANCE_ID(v); o.pos = UnityObjectToClipPos(v.vertex); o.m = v.uv; return o; }
            half Beam(half x, half z)                                                  // one low beam: narrow at the car, wide and soft further out; a little longer on the left kerb side
            {
                half w = 0.38 + 0.13 * z, t = saturate(z / (_Reach * (1 + 0.25 * saturate(-x * 0.5))));
                return exp(-x * x / (w * w)) * smoothstep(0.5, 3.2, z) * (1 - t) * (1 - t) * (1 + 1.2 * exp(-(z - 4) * (z - 4) * 0.16));
            }
            half4 frag (v2f i) : SV_Target
            {
                half x = i.m.x, z = i.m.y; half3 c;
                if (z >= 0) c = _Color.rgb * (_Gain * (Beam(x + _HalfTrack, z) + Beam(x - _HalfTrack, z)));
                else { half r = -z / 2.1; half s = saturate(1 - r); c = _Tail.rgb * (_TailGain * exp(-x * x * 1.1) * s * s * smoothstep(0, 0.12, r)); }
                half dark = clamp(0.16 / max(dot(UNITY_LIGHTMODEL_AMBIENT.rgb, half3(0.299, 0.587, 0.114)), 0.01), 0.4, 6);
                return half4(min(c, _Cap) * dark, 0);
            }
            ENDCG
        }
    }
}
