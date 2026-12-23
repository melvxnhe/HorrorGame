// IwRotor.shader ("Iwatsuki/Rotor")  -  blades of a ventilator that turn, in front of a lit kitchen (graphics loop r2, P10; DECISIONS FR-386). The mesh turns
// round its own z axis in the vertex shader; an old one with a worn bearing: the speed breathes a little. Lit like the rest by lamps and light probes.
Shader "Iwatsuki/Rotor"
{
    Properties
    {
        _Color ("Colour", Color) = (0.32, 0.31, 0.29, 1)
        _Turns ("Turns per second", Float) = 1.6
        _Uneven ("Unevenness", Range(0, 0.9)) = 0.25
        _Back ("Light of the kitchen on the edges", Color) = (0, 0, 0, 1)
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "DisableBatching" = "True" }
        Cull Off
        CGPROGRAM
        #pragma surface surf Lambert vertex:vert noshadow nofog nolightmap nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #include "IwSmallLife.cginc"
        fixed4 _Color, _Back; float _Turns, _Uneven;
        struct Input { fixed facing : VFACE; float rim; };
        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float t = LifeTime(), a = 6.2831853 * _Turns * (t + _Uneven * 0.35 * sin(t * 1.9)), s, c; a = fmod(a, 6.2831853); sincos(a, s, c);
            v.vertex.xy = float2(v.vertex.x * c - v.vertex.y * s, v.vertex.x * s + v.vertex.y * c);
            v.normal.xy = float2(v.normal.x * c - v.normal.y * s, v.normal.x * s + v.normal.y * c);
            o.rim = v.color.r;
        }
        void surf (Input IN, inout SurfaceOutput o)
        {
            o.Albedo = _Color.rgb; o.Alpha = 1; o.Normal = half3(0, 0, IN.facing > 0 ? 1 : -1); o.Emission = _Back.rgb * IN.rim;
        }
        ENDCG
    }
    Fallback Off
}
