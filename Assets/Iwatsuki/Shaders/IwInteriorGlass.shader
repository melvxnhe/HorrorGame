// IwInteriorGlass.shader  -  clear window glass of a lit room (graphics loop r2, FR-351): Unity's Standard, transparent (premultiplied), and on the side
// that looks into the room the room itself: its reflection probe drawn onto the turned box of the room (as IwInterior.shader does it) and the
// lamps, each at its place (IwRoomLamps.cginc). After dark the panes of a lit café show its lamps hanging over the street; by day the light
// outside is stronger and hides them. The street side of the pane stays as it was.
Shader "IW/InteriorGlass"
{
    Properties
    {
        _Color ("Colour, alpha = how much it hides", Color) = (0.55, 0.62, 0.64, 0.08)
        _MainTex ("Albedo", 2D) = "white" {}
        _Glossiness ("Smoothness", Range(0,1)) = 0.95
        [Gamma] _Metallic ("Metallic", Range(0,1)) = 0
        _Mirror ("Room mirrored", Range(0,2)) = 1
        _Lamps ("Lamps mirrored", Range(0,4)) = 1
        _RoomCentre ("Room box: centre", Vector) = (0,0,0,0)
        _RoomHalf ("Half size, 0 = no box", Vector) = (0,0,0,0)
        _RoomAxis ("Cosine and sine of the yaw", Vector) = (1,0,0,0)
        [HideInInspector] _BumpMap ("", 2D) = "bump" {}
        [HideInInspector] _BumpScale ("", Float) = 1
        [HideInInspector] _EmissionColor ("", Color) = (0,0,0)
        [HideInInspector] _EmissionMap ("", 2D) = "white" {}
        [HideInInspector] _Mode ("", Float) = 3
        [HideInInspector] _SrcBlend ("", Float) = 1
        [HideInInspector] _DstBlend ("", Float) = 10
        [HideInInspector] _ZWrite ("", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" }
        LOD 300

        CGPROGRAM
        #pragma surface surf Pane alpha:premul nodynlightmap nofog noinstancing exclude_path:deferred exclude_path:prepass
        #pragma target 3.5
        #include "UnityPBSLighting.cginc"
        #include "IwRoomLamps.cginc"

        sampler2D _MainTex; fixed4 _Color;
        half _Glossiness, _Metallic, _Mirror, _Lamps;
        float4 _RoomCentre, _RoomHalf, _RoomAxis;
        struct Input { float2 uv_MainTex; };

        half4 LightingPane (SurfaceOutputStandard s, float3 viewDir, UnityGI gi) { return LightingStandard(s, viewDir, gi); }

        float3 InRoom (float3 p)
        {
            float3 d = p - _RoomCentre.xyz;
            return float3(d.x * _RoomAxis.x - d.z * _RoomAxis.y, d.y, d.x * _RoomAxis.y + d.z * _RoomAxis.x);
        }
        float3 RoomRay (float3 r, float3 p, float3 probe)                    // see IwInterior.shader
        {
            float2 x = float2(_RoomAxis.x, -_RoomAxis.y), z = _RoomAxis.yx;
            float3 lp = clamp(InRoom(p), -_RoomHalf.xyz, _RoomHalf.xyz);
            float3 away = 1 / (float3(dot(r.xz, x), r.y, dot(r.xz, z)) + 1e-5);
            float3 t = abs(away) * _RoomHalf.xyz - lp * away;
            return p + r * min(min(t.x, t.y), t.z) - probe;
        }

        void LightingPane_GI (SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
        {
            gi = UnityGI_Base(data, s.Occlusion, s.Normal);
            #if defined(UNITY_PASS_FORWARDBASE)
                UNITY_GLOSSY_ENV_FROM_SURFACE(g, s, data);
                bool inside = all(abs(InRoom(data.worldPos + s.Normal * 0.15)) < _RoomHalf.xyz);          // the side that looks into the room
                if (inside) g.reflUVW = RoomRay(g.reflUVW, data.worldPos, unity_SpecCube0_ProbePosition.xyz);
                gi.indirect.specular = Unity_GlossyEnvironment(UNITY_PASS_TEXCUBE(unity_SpecCube0), data.probeHDR[0], g) * (inside ? _Mirror : 1);
                if (inside) gi.indirect.specular += _Lamps * IwRoomLamps(data.worldPos, s.Normal, data.worldViewDir, s.Smoothness);
            #endif
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = c.rgb; o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Alpha = c.a;
        }
        ENDCG
    }
    FallBack "Transparent/Diffuse"
}
