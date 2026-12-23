// IwDrip.shader ("Iwatsuki/Drip")  -  the drain hose of an air conditioner: a drop that swells, falls and breaks, and the wet spot it has made on the ground
// (graphics loop r2, P10; DECISIONS FR-385). One mesh, one draw. The spot is a copy of the ground (it follows kerbs and joints like the contact shadows):
// it darkens what is there and mirrors the sky and the nearest lamp; every drop sends a ring over it.
//   spot:  POSITION, NORMAL   uv0 = metres from the point the drops hit   uv1 = 1, seconds between two drops, seed, seconds of the fall   uv2 = direction it runs off to (x, z), its length, radius
//   drop:  POSITION = end of the hose     uv0 = corner -1..1               uv1 = 0, the same three                                          uv2 = height of the fall
Shader "Iwatsuki/Drip"
{
    Properties
    {
        _Dark ("How dark wet ground is", Range(0, 1)) = 0.58
        _Mirror ("Mirror", Range(0, 2)) = 1
        _FadeNear ("Fade starts (m)", Float) = 20
        _FadeFar ("Fade ends (m)", Float) = 30
    }
    SubShader
    {
        Tags { "Queue" = "AlphaTest+25" "RenderType" = "Transparent" "IgnoreProjector" = "True" "DisableBatching" = "True" }
        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            Offset -1, -1
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "IwSmallLife.cginc"
            #include "IwSkyMirror.cginc"
            half _Dark, _Mirror; float _FadeNear, _FadeFar;
            inline float LifeFade (float d) { return saturate((_FadeFar - d / LifeReach()) / max(_FadeFar - _FadeNear, 0.01)); }
            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float2 local : TEXCOORD0; float4 par : TEXCOORD1; float4 run : TEXCOORD2; };
            struct v2f { float4 pos : SV_POSITION; float4 local : TEXCOORD0; float4 run : TEXCOORD1; float3 rel : TEXCOORD2; half3 light : TEXCOORD3; float since : TEXCOORD4; };

            v2f vert (appdata v)
            {
                v2f o; UNITY_INITIALIZE_OUTPUT(v2f, o);
                float P = v.par.y, fall = v.par.w, c = LifeTime() / P + v.par.z, now = frac(c) * P;       // 0 = the drop lets go
                float3 w = mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)).xyz;
                o.light = LifeProbe(float3(0, 1, 0)); o.run = v.run;
                if (v.par.x > 0.5)
                {
                    o.since = now >= fall ? now - fall : now + P - fall;                                 // seconds since the last drop broke
                    o.rel = w - _WorldSpaceCameraPos;
                    o.local = float4(v.local, 1, LifeFade(length(o.rel)));
                    o.pos = mul(UNITY_MATRIX_VP, float4(w, 1));
                    return o;
                }
                bool falling = now < fall; float y = falling ? -4.9 * now * now : 0, len = falling ? 0.004 + 9.8 * now * 0.012 : 0.003, wide = 0.0028, grown = falling ? 1 : smoothstep(0, 1, (now - fall) / (P - fall));
                w.y += y;
                float d = distance(w, _WorldSpaceCameraPos), ppm = PixelsPerMetre(d);
                float thin = max(1, 1.5 / (2 * wide * ppm));
                float3 vp = mul(UNITY_MATRIX_V, float4(w, 1)).xyz, up = mul((float3x3)UNITY_MATRIX_V, float3(0, 1, 0));
                float2 u2 = up.xy / max(length(up.xy), 0.05);
                vp.xy += float2(u2.y, -u2.x) * (v.local.x * wide * thin * grown) + u2 * (v.local.y * max(len, 1.0 / ppm) * grown);
                o.pos = mul(UNITY_MATRIX_P, float4(vp, 1));
                o.local = float4(v.local, 0, LifeFade(d) / thin);
                return o;
            }

            float Lump (float2 p) { return sin(p.x * 9.1 + 1.3 * sin(p.y * 7.7)) * 0.5 + sin(p.y * 13.3 + 1.7 * sin(p.x * 11.9) + 2.0) * 0.3 + sin((p.x + p.y) * 31) * 0.2; }

            fixed4 frag (v2f i) : SV_Target
            {
                if (i.local.z < 0.5)
                {
                    half a = saturate(1.4 - 1.4 * dot(i.local.xy, i.local.xy)) * i.local.w;
                    return fixed4((i.light * 1.6 + 0.03) * a, a * 0.5);
                }
                float2 p = i.local.xy; float R = i.run.w;
                float along = dot(p, i.run.xy), off = abs(dot(p, float2(i.run.y, -i.run.x)));
                float lump = Lump(p);
                float spot = length(p) / R + 0.16 * lump;
                float l = saturate(along / max(i.run.z, 0.01));
                float trail = off / (R * lerp(0.55, 0.20, l) * (1 + 0.35 * lump)) + (along < 0 ? 9 : 0) + saturate((along - i.run.z) * 8) * 9;
                half wet = max(smoothstep(1.05, 0.70, spot), smoothstep(1.1, 0.6, trail) * (1 - 0.45 * l));
                half pool = max(smoothstep(0.62, 0.45, spot), smoothstep(0.55, 0.3, trail) * (1 - l));            // water that stands
                // the ring of the last drop, and a small one after it
                float r = length(p), front = i.since * 0.34; float ring = 0;
                float2 dir = p / max(r, 1e-3);
                ring += sin((r - front) * 190) * exp(-abs(r - front) * 38) * exp(-i.since * 2.2);
                float crown = exp(-r * 60) * exp(-i.since * 14);
                float3 n = normalize(float3(dir.x * ring * 0.5 + 0.012 * lump, 1, dir.y * ring * 0.5 - 0.012 * lump));
                float3 view = normalize(-i.rel), refl = reflect(-view, n);
                half nv = saturate(dot(view, n)), fres = 0.03 + 0.97 * pow(1 - nv, 5);
                half3 sky = IwSkyTexel(refl, 0.9) * max(_IwSkyMirror.x, 0.5);
                half3 dom = unity_SHAr.xyz * 0.3 + unity_SHAg.xyz * 0.59 + unity_SHAb.xyz * 0.11; half len = length(dom);      // the nearest lamp, from the light probes
                half3 lamp = i.light * (pow(saturate(dot(refl, dom / max(len, 1e-4))), 180) * saturate(len * 8) * 2);
                half3 c = (sky * fres * 1.6 + lamp * (0.25 + fres)) * (pool * _Mirror) + i.light * (0.35 * abs(ring) * pool + crown);
                half k = i.local.w;
                return fixed4(c * k, saturate(wet * _Dark + 0.22 * pool) * k);
            }
            ENDCG
        }
    }
    Fallback Off
}
