// IwWindow.shader  -  house windows, shop fronts and the glass walls of the hall: opaque panes that mirror the sky (IwSkyMirror.cginc), each pane hung a
// little differently, and lit rooms with depth behind them. ST-8, ST-14; DECISIONS FR-162, FR-163.
//   IW_ROOM  a lit dwelling window: the upper two rows of the 4 x 4 window atlas (plain glass and curtains) show a room of its own size behind the pane:
//            walls, floor, a round ceiling lamp, a door or a cupboard, side curtains and sometimes lace in front. Colour and brightness come from the
//            mean of the atlas cell, so the atlas stays in charge of both. Blinds, paper screens and frosted panes keep the atlas picture.
//            On most sills something stands or hangs 6 cm behind the glass (FR-313): 16 silhouettes in the alpha channel of the colour atlas (textures/win_things.py).
//   IW_SHOP  a lit shop or convenience store front: shelves 3.4 m and 1.5 m behind the glass (the goods of the emission picture), ceiling with strip lamps, floor.
//   IW_HALL  a glass wall with UVs in metres (CivicGlassLit): a deep hall with rows of ceiling lamps.
// The light bake sees the flat emission picture (Meta pass), so window spill and night swaps stay as they were.
Shader "Iwatsuki/Window"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("", 2D) = "bump" {}
        _BumpScale ("", Float) = 1
        _Glossiness ("Smoothness", Range(0, 1)) = 0.88
        _Metallic ("Metallic", Range(0, 1)) = 0
        _EmissionColor ("Emission", Color) = (0, 0, 0)
        _EmissionMap ("Emission map", 2D) = "white" {}
        _MirrorFront ("Mirror, head on", Range(0, 1)) = 0.12
        _MirrorEdge ("Mirror, along the surface", Range(0, 1)) = 0.9
        _MirrorPower ("Mirror, falloff", Range(1, 8)) = 3
        _Panes ("Panes per texture (x, y), windows per texture (z, w)", Vector) = (8, 4, 4, 4)
        _Tilt ("Largest tilt of a pane (degrees)", Range(0, 4)) = 1.2
        [Toggle(IW_ROOM)] _Room ("Rooms behind the window atlas", Float) = 0
        [Toggle(IW_SHOP)] _Shop ("Shop behind the front", Float) = 0
        _ShopPic ("Goods in the picture of one front (x0, width, y0, height)", Vector) = (0.04, 0.42, 0.04, 0.9)
        [Toggle(IW_HALL)] _Hall ("Hall behind a glass wall", Float) = 0
        _RoomGain ("Room brightness", Range(0, 4)) = 1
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
        #pragma surface surf IwMirror fullforwardshadows vertex:vert
        #pragma target 3.0
        #pragma shader_feature_local _ IW_ROOM IW_SHOP IW_HALL
        #include "IwSkyMirror.cginc"
        sampler2D _MainTex, _EmissionMap; float4 _EmissionMap_TexelSize, _Panes, _ShopPic;
        fixed4 _Color; half4 _EmissionColor; half _Glossiness, _Metallic, _Tilt, _RoomGain;
        struct Input { float2 uv_MainTex; float3 rel; };

        // the position from the camera: small numbers, so the differences between neighbouring pixels stay exact 400 m from the origin
        void vert (inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input, o); o.rel = mul(unity_ObjectToWorld, v.vertex).xyz - _WorldSpaceCameraPos; }

        // 0-1 from the place of a window; a slow wave instead of a hash, so rounding cannot make a window flicker between two rooms
        inline half Wave(float3 c, float3 k, half ph) { return 0.5 + 0.5 * sin(dot(c, k) + ph); }

        half3 Curtain(float x, float y, half hue, half folds)
        {
            half f = 0.72 + 0.28 * sin(x * folds + 0.5 * sin(y * 3.1)); f *= f;
            half3 cloth = lerp(half3(1.0, 0.82, 0.60), half3(0.80, 0.92, 0.66), smoothstep(0.62, 0.8, hue)); cloth = lerp(cloth, half3(1.0, 0.68, 0.58), smoothstep(0.86, 0.95, hue));
            return cloth * f * (0.62 + 0.30 * saturate(y));
        }

        // o: where the eye's ray enters the room (metres), d: its direction, R: the room (width, height, depth), L: the lamp under the ceiling
        half3 Room(float3 o, float3 d, float3 R, float3 L, half h1, half h2)
        {
            float3 inv = 1 / (abs(d) + 1e-4) * (d < 0 ? -1 : 1);
            float3 t3 = ((d > 0 ? R : 0) - o) * inv;
            float t = min(t3.x, min(t3.y, t3.z));
            float3 p = o + d * t;
            half3 alb = half3(0.78, 0.74, 0.66); float3 n; half amb = 0.24;
            if (t == t3.z)                                                   // back wall: a door, a cupboard
            {
                n = float3(0, 0, -1);
                float dx = p.x - R.x * (0.12 + 0.5 * h1);
                half door = step(abs(dx - 0.4), 0.4) * step(p.y, 1.95); alb = lerp(alb, half3(0.42, 0.29, 0.18) * (abs(dx - 0.4) > 0.36 ? 1.35 : 1), door * step(0.35, h2));
                float cx = p.x - R.x * (0.95 - 0.45 * h1);
                half cup = step(abs(cx), 0.62) * step(p.y, 0.85 + 0.9 * step(0.6, h1)); alb = lerp(alb, half3(0.30, 0.23, 0.17) * (frac(p.y * 2.2) < 0.06 ? 0.5 : 1), cup);
            }
            else if (t == t3.y)
            {
                if (d.y > 0)                                                 // ceiling with the round lamp
                {
                    float r = length(p.xz - L.xz);
                    return half3(0.60, 0.57, 0.52) * (0.45 + 0.9 * exp(-r * 2.2)) + half3(1.5, 1.42, 1.25) * (1 - smoothstep(0.24, 0.29, r));
                }
                n = float3(0, 1, 0); alb = half3(0.44, 0.33, 0.21) * (0.85 + 0.15 * step(0.05, frac(p.x * 1.1)));
            }
            else { n = float3(d.x > 0 ? -1 : 1, 0, 0); alb *= 0.92; }
            float3 v = L - p; float q = dot(v, v);
            return alb * (amb + 2.1 * saturate(dot(n, v) / sqrt(q)) / (0.8 + q));
        }

        // the goods of a shop picture: x in metres along the shelf (one picture every 1.15 m), y 0-1 over the shelf
        half3 Goods(float2 cell, float x, float y, float2 gx, float2 gy)
        {
            float2 k = float2(_ShopPic.y / 1.15, _ShopPic.w) / _Panes.zw;
            float2 u = (cell + float2(_ShopPic.x + _ShopPic.y * frac(x / 1.15), _ShopPic.z + _ShopPic.w * saturate(y))) / _Panes.zw;
            half3 g = tex2Dgrad(_EmissionMap, u, gx * k, gy * k).rgb; return g * (0.3 + 0.8 * g);
        }

        void surf (Input IN, inout SurfaceOutputIwMirror o)
        {
            float2 uv = IN.uv_MainTex;
            o.Albedo = tex2D(_MainTex, uv).rgb * _Color.rgb; o.Metallic = _Metallic; o.Smoothness = _Glossiness; o.Occlusion = 1; o.Alpha = 1; o.Mirror = 1;
            half3 flatEm = tex2D(_EmissionMap, uv).rgb;
            o.Normal = half3(0, 0, 1);
            #if !defined(UNITY_PASS_META) && !defined(UNITY_PASS_SHADOWCASTER)
            // metres per texture unit from the pixel's neighbours: every pane knows its own size and centre
            float2 ax = ddx(uv), ay = ddy(uv); float3 px = ddx(IN.rel), py = ddy(IN.rel);
            float det = ax.x * ay.y - ax.y * ay.x; det = abs(det) < 1e-12 ? 1e-12 : det;
            float3 T = (px * ay.y - py * ax.y) / det, B = (py * ax.x - px * ay.x) / det;
            float2 pane = floor(uv * _Panes.xy), pc = (pane + 0.5) / _Panes.xy;
            float3 c = IN.rel + _WorldSpaceCameraPos + T * (pc.x - uv.x) + B * (pc.y - uv.y);
            half near = saturate(2 - 40 * length(max(abs(ax), abs(ay)) * _Panes.xy));                 // far away the panes hang straight: no sparkle
            o.Normal = normalize(half3(tan(radians(_Tilt)) * near * sin(float2(dot(c, float3(2.1, 5.3, 1.7)), dot(c, float3(1.3, -3.7, 2.9)))), 1));
            #if defined(IW_ROOM) || defined(IW_SHOP) || defined(IW_HALL)
            float lt = length(T), lb = length(B); float3 t1 = T / max(lt, 1e-5), b1 = B / max(lb, 1e-5), n1 = normalize(cross(t1, b1));
            float3 v = normalize(IN.rel); if (dot(v, n1) < 0) n1 = -n1;
            float3 d = float3(dot(v, t1), dot(v, b1), max(dot(v, n1), 0.02));
            #endif
            #ifdef IW_ROOM
            float2 cell = floor(uv * 4), q = uv * 4 - cell; float2 S = float2(lt, lb) * 0.25;         // window size in metres
            if (cell.y > 1.5)
            {
                float2 wc = (cell + 0.5) * 0.25 - uv; c = IN.rel + _WorldSpaceCameraPos + T * wc.x + B * wc.y;      // both sashes look into one room
                half h1 = Wave(c, float3(0.61, 0.83, 0.47), cell.x * 2.1), h2 = Wave(c, float3(-0.37, 1.31, 0.71), cell.x + cell.y * 3.0), h3 = Wave(c, float3(0.53, -0.67, 0.29), cell.y);
                half3 mean = tex2Dlod(_EmissionMap, float4((cell + 0.5) * 0.25, 0, log2(max(_EmissionMap_TexelSize.z, 4)) - 2)).rgb;
                float sill = S.y > 1.55 ? 0.05 : 0.95;
                float3 R = float3(S.x + 0.7 + 1.1 * h1, max(2.45, sill + S.y + 0.2), 2.4 + 1.3 * h2);
                float3 org = float3(q.x * S.x + (R.x - S.x) * (0.2 + 0.6 * h2), q.y * S.y + sill, 0);
                half3 room = Room(org, d, R, float3(R.x * 0.5, R.y - 0.09, R.z * 0.52), h1, h2);
                // curtains 9 cm behind the pane: drawn aside, sometimes nearly closed; lace in the lower atlas row
                float2 k = q + d.xy / d.z * 0.09 / max(S, 0.05);
                bool drawn = cell.y > 2.5 && cell.x < 0.5;
                half wl = drawn ? 0.42 + 0.1 * h1 : 0.10 + 0.16 * h1, wr = drawn ? 0.40 + 0.1 * h3 : 0.08 + 0.18 * h3;
                half cover = saturate(max(smoothstep(wl + 0.012, wl - 0.012, k.x), smoothstep(1 - wr - 0.012, 1 - wr + 0.012, k.x)));
                half lace = cell.y > 2.5 ? 0 : (0.42 + 0.25 * h2) * (0.86 + 0.14 * sin(k.x * S.x * 90));
                half3 cur = Curtain(k.x * S.x * 1.0, k.y, frac(h1 * 1.7 + h3), 42);
                room = lerp(room, half3(0.60, 0.56, 0.50) * (0.7 + 0.3 * k.y), lace * (1 - cover));
                room = lerp(room, cur, cover * 0.94);
                half far = saturate((max(length(ddx(q * S)), length(ddy(q * S))) - 0.07) * 12);
                // the things on the sill: one of 12 (low window) or 4 (sash down to the floor); near the border between two choices they fade out, so nothing flickers
                float2 g = q + d.xy / d.z * 0.06 / max(S, 0.05); g.x *= S.x / (sill < 0.5 ? 1.7 : 1.6);
                half pk = frac(h1 * 2.9 + h3 * 2.3 + cell.x * 0.37) * (sill < 0.5 ? 4 : 12), pf = frac(pk); pk = floor(pk) + (sill < 0.5 ? 12 : 0);
                float2 tc = float2(fmod(pk, 4), 3 - floor(pk * 0.25)); float2 gx = ddx(uv), gy = ddy(uv);
                half thing = 1 - tex2Dgrad(_MainTex, (tc + clamp(g, 0.012, 0.988)) * 0.25, gx, gy).a;
                thing *= step(0.8, S.y) * step(g.x, 0.99) * step(0.01, g.x) * saturate(min(pf, 1 - pf) * 20);
                room *= 1 - 0.86 * thing;
                half pane01 = saturate(max(flatEm.r, flatEm.g) * 30);                                    // the sash itself is black in the emission picture
                o.Albedo *= lerp(1, 0.12, pane01 * (1 - far));
                flatEm = lerp(room * mean * (1.75 * _RoomGain * pane01), flatEm, far);
            }
            #endif
            #ifdef IW_SHOP
            float2 cell = floor(uv * _Panes.zw), q = uv * _Panes.zw - cell; float2 S = float2(lt, lb) / _Panes.zw;
            if (S.y > 1.2)                                                                              // not the small light over a door
            {
                float3 org = float3(q.x * S.x, q.y * S.y + 0.25, 0); float H = max(2.6, S.y + 0.35), D = 3.4;
                float tz = D / d.z, ty = ((d.y > 0 ? H : 0) - org.y) / (abs(d.y) < 1e-3 ? 1e-3 : d.y), t = min(tz, ty);
                float3 p = org + d * t, g = org + d * (1.5 / d.z); half3 h;
                float2 dx = ddx(q * S), dy = ddy(q * S); dx.y /= 2; dy.y /= 2;
                float ux = abs(frac(p.x / S.x) - 0.5) * S.x;                                             // metres from the middle of a front: lamps and shelf ends repeat with it
                if (t == tz) h = p.y < 2.05 ? Goods(cell, p.x, p.y / 2.05, dx, dy) * (0.74 + 0.18 * p.y) : half3(0.62, 0.61, 0.58);
                else if (d.y > 0) h = half3(0.56, 0.56, 0.54) * (0.8 + 0.7 * exp(-ux * 3)) + half3(1.1, 1.1, 1.05) * step(ux, 0.075) * step(frac(p.z / 1.35), 0.88);
                else h = half3(0.40, 0.38, 0.35) * (0.75 + 0.5 * exp(-ux * 2.5));
                bool shelf = abs(frac(g.x / S.x) - 0.5) < 0.36 && g.y < 1.28 && g.y > 0 && t > 1.5 / d.z;
                if (shelf) h = g.y > 1.22 ? half3(0.5, 0.5, 0.48) : Goods(cell, g.x + 0.6, g.y / 1.9, dx, dy) * (0.50 + 0.22 * g.y);
                half pane01 = saturate(max(flatEm.r, flatEm.g) * 30), far = saturate((max(length(ddx(q * S)), length(ddy(q * S))) - 0.08) * 12);
                o.Albedo *= lerp(1, 0.12, pane01 * (1 - far));
                flatEm = lerp(h * (_RoomGain * pane01), flatEm, far);
            }
            #endif
            #ifdef IW_HALL
            {
                float2 m = uv * float2(lt, lb);                                                         // metres along the wall and up
                float3 R = float3(1e4, 3.5, 6.5); float y = m.y - floor(m.y / R.y) * R.y;
                float3 inv = 1 / (abs(d) + 1e-4) * (d < 0 ? -1 : 1);
                float ty = ((d.y > 0 ? R.y : 0) - y) * inv.y, tz = R.z * inv.z, t = min(ty, tz);
                float3 p = float3(m.x, y, 0) + d * t; half3 h;
                float2 g = float2(frac(p.x / 3) * 3 - 1.5, frac(p.z / 2.1) * 2.1 - 1.05);
                if (t == tz)
                {
                    half3 a = frac(p.x / 6) < 0.16 && p.y < 2.1 ? half3(0.30, 0.22, 0.16) : half3(0.72, 0.67, 0.58);
                    a = abs(frac(p.x / 6 + 0.45) - 0.5) < 0.10 && abs(p.y - 1.6) < 0.45 ? half3(0.34, 0.40, 0.38) : a;
                    h = a * (0.34 + 0.16 * p.y / R.y + 0.14 * exp(-g.x * g.x * 1.5) * saturate(p.y / R.y * 2 - 1));
                }
                else if (d.y > 0) h = half3(0.42, 0.40, 0.36) * (0.55 + 0.5 * exp(-dot(g, g) * 2.5)) + half3(1.7, 1.55, 1.3) * (1 - smoothstep(0.12, 0.17, length(g)));
                else h = half3(0.34, 0.30, 0.25) * (0.30 + 0.55 * exp(-dot(g, g) * 1.6));
                h *= exp(-t * 0.035);
                half far = saturate((max(length(ddx(m)), length(ddy(m))) - 0.10) * 8);
                half frame = step(min(frac(uv.x * 2), 1 - frac(uv.x * 2)), 0.012);                       // the mullions of the picture, 1.5 m apart
                o.Albedo *= lerp(0.25, 1, frame);
                flatEm = lerp(h * _RoomGain, half3(0.32, 0.30, 0.26) * _RoomGain, far) * (1 - frame);
            }
            #endif
            #endif
            o.Emission = flatEm * _EmissionColor.rgb;
        }
        ENDCG
    }
    FallBack "Standard"
}
