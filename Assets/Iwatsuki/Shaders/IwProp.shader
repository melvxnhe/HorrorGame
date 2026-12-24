// IwProp.shader  -  the small things of the street: bins, posts, boxes, signs, benches, machines (graphics loop round 2, P4; DECISIONS FR-322).
// Standard lighting plus the mirrored sky (IwSkyMirror.cginc, as Iwatsuki/Paint) and what years outdoors do to a thing that stands still:
//   vertex colour (Tools/world/blender/streets_ao.py): R = how open the spot is (corners, undersides and gaps get less of the baked light), G = 1 minus
//     how much of an edge it is (chamfers wear through first). A mesh without colours is white = open, no edge.
//   _TownNoise = Town_Noise.png, the picture the walls and roads use: R clouds, G blotches, B run-off. Read by world position, so it needs no UVs and two
//     bins of one kind never carry the same dirt; for things that move use Iwatsuki/Paint.
// Only albedo, smoothness, mirror and occlusion change; no picture of its own, two texture reads beside the albedo.
Shader "Iwatsuki/Prop"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal scale", Float) = 1
        _Glossiness ("Smoothness", Range(0, 1)) = 0.4
        _Metallic ("Metallic", Range(0, 1)) = 0
        _EmissionColor ("Emission", Color) = (0, 0, 0)
        _EmissionMap ("Emission map", 2D) = "white" {}
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.02
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.3
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 3
        _LampStreak ("Highlight of the baked lamps", Range(0, 4)) = 0.6
        [NoScaleOffset] _TownNoise ("Noise", 2D) = "gray" {}
        _Wear ("Blotches, run-off", Range(0, 1)) = 0.5
        _Foot ("Splashed dirt up to (m)", Range(0.01, 1)) = 0.3
        _DustColor ("Dust, splash colour", Color) = (0.34, 0.31, 0.26, 1)
        _Dust ("Dust on level faces, dirt at the foot", Range(0, 1)) = 0.5
        _ChipColor ("Under the paint", Color) = (0.30, 0.20, 0.14, 1)
        _Chip ("Worn edges", Range(0, 1)) = 0.5
        _Rust ("Rust in patches", Range(0, 1)) = 0
        _Ao ("Strength of the baked corners", Range(0, 1)) = 1
        [Toggle(IW_METAL)] _Metal ("Metal (colours the mirror)", Float) = 0
        [HideInInspector] _Mode ("", Float) = 0
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 0
        [HideInInspector] _ZWrite ("", Float) = 1
        [HideInInspector] _GlossyReflections ("", Float) = 1
        [HideInInspector] _Cutoff ("", Float) = 0.5
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf IwMirror fullforwardshadows vertex:vert nofog nodynlightmap exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #pragma multi_compile_instancing
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local IW_METAL
        #define IW_LAMP_STREAK
        half _LampStreak;
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _BumpMap, _EmissionMap, _TownNoise;
        fixed4 _Color, _DustColor, _ChipColor; half4 _EmissionColor;
        half _Glossiness, _Metallic, _BumpScale, _Wear, _Foot, _Dust, _Chip, _Rust, _Ao;

        struct Input { float2 uv_MainTex; float3 worldPos; half3 wear; };        // wear: open, edge, level face

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.wear = half3(lerp(1.0h, v.color.r, _Ao), 1.0h - v.color.g, UnityObjectToWorldNormal(v.normal).y);
        }

        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            half3 c = tex2D(_MainTex, IN.uv_MainTex).rgb * _Color.rgb;
            float2 q = float2(IN.worldPos.x + IN.worldPos.z * 0.83, IN.worldPos.y);
            half4 a = tex2D(_TownNoise, q * 0.83), b = tex2D(_TownNoise, float2(q.x * 0.61 + 0.37, q.y * 0.27));
            half open = IN.wear.x, edge = IN.wear.y, up = IN.wear.z, level = saturate(up * 1.6h - 0.5h), side = saturate(1.2h - 1.6h * abs(up));

            c *= 1.0h + _Wear * (0.7h * a.g + 0.5h * b.r - 0.62h);                                             // blotches, bleached and dull places
            c *= 1.0h - _Wear * 0.75h * side * saturate(b.b * 1.5h - 0.35h);                                   // run-off
            half rust = saturate((a.r * 0.6h + b.g * 0.6h + (1.0h - open) * 0.35h + edge * 0.35h - 1.15h + _Rust * 0.6h) * 5.0h) * step(0.001h, _Rust);
            half chip = saturate((edge + a.g * 0.9h - 1.7h + _Chip * 0.45h) * 5.0h) * saturate(edge * 3.0h) * step(0.001h, _Chip);
            c = lerp(c, _ChipColor.rgb * (0.6h + 0.9h * a.r), max(rust, chip));
            half foot = saturate(1.0h - max(IN.worldPos.y, 0.0) / (_Foot * (0.45h + 1.1h * a.r))); foot *= foot;
            half dirt = saturate(max(foot * 0.85h, level * (0.18h + 0.6h * b.r)) + (1.0h - open) * 0.35h) * _Dust;
            c = lerp(c, _DustColor.rgb * (0.55h + 0.6h * a.g), dirt * 0.8h);
            o.Albedo = max(c * lerp(1.0h, open, 0.3h), 0.0h);
            #ifdef _NORMALMAP
            o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _BumpScale);
            #endif
            half dull = saturate(max(max(rust, chip), dirt));
            o.Metallic = _Metallic * (1.0h - dull); o.Smoothness = _Glossiness * (1.0h - 0.7h * dull) * (0.8h + 0.3h * a.g);
            o.Occlusion = open; o.Alpha = 1; o.Mirror = open * (1.0h - 0.85h * dull);
            o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
        }
        ENDCG
    }
    FallBack "Standard"
}
