// IwWindow.shader  -  house windows, shop fronts and the glass walls of the hall: opaque panes that mirror the sky (IwSkyMirror.cginc), each pane hung a
// little differently, and lit rooms with depth behind them. ST-8, ST-14; DECISIONS FR-162, FR-163.
//   IW_ROOM  every window of a house, dark or lit: IwWindowRooms.cginc shows screen, glass, sill, curtains and a room behind them; what hangs there is written in the coordinates of the pane
//            (bldg/windows.py), the material only says whether the lamp burns (_EmissionColor) and in which two colours (_TintA, _TintB: one bit of the pane).
//            The mirror is that of real glass here (GlassShare: 0.4 of the sky head on, more along the pane) and is added as light, not as a Gamma number: over a bright curtain it hardly
//            shows, over a dark room it is what one sees. Every pane hangs a little differently and is a little bent, so no two mirror the same. At night the strongest lamp of the place
//            stands in the glass (main direction of the baked light).
//   IW_SHOP  a lit shop or convenience store front: shelves 3.4 m and 1.5 m behind the glass (the goods of the emission picture), ceiling with strip lamps, floor.
//   IW_HALL  a glass wall with UVs in metres (CivicGlassLit): a deep hall with rows of ceiling lamps, doors, boards, and what stands in it as cut-outs in two planes
//            (FR-442): benches, plants, a counter behind its closed screen, leaflets, columns, a glass case with a doll. At night half of the lamps are off.
//   Every pane (C5E-1, FR-618): what stands behind it, a curtain, a blind, paper, comes first; the sky is a hint that grows along the glass. The other side of the street
//            is mirrored too: a dark row of roofs (_Across, 10 m in a street, 28 m before the halls) that moves with the player, so a pane is sky above a roof line, or no sky at all. No two panes take the same
//            share of it, and one in seven hangs so that it catches the sky. _Within: one dark window in six has a little light from the hall behind its curtain.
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
        _Across ("What stands opposite: metres to its roofs", Range(5, 60)) = 10
        _Within ("Dark window: light from the hall behind, in one of six", Range(0, 0.3)) = 0
        [Toggle(IW_ROOM)] _Room ("A window of a house", Float) = 0
        _RoomTex ("Rooms", 2D) = "black" {}
        _ClothTex ("Curtains, screens", 2D) = "white" {}
        _ThingTex ("Things on the sill", 2D) = "black" {}
        _StreetTex ("The other side of the street, mirrored", 2D) = "black" {}
        _TintA ("Light of the lamp", Color) = (1, 1, 1, 1)
        _TintB ("Light of the other lamp", Color) = (1, 1, 1, 1)
        _Glass ("Light thrown back head on: 0.08 one pane, 0.15 two", Range(0, 0.4)) = 0.11
        _FlatGlow ("Mean light of a lit window (for the light bake)", Range(0, 1)) = 0.33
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
        #pragma surface surf IwPane fullforwardshadows vertex:vert
        #pragma target 3.0
        #pragma shader_feature_local _ IW_ROOM IW_SHOP IW_HALL
        #include "IwSkyMirror.cginc"
        #ifdef IW_ROOM
        #include "IwWindowRooms.cginc"
        half4 _TintA, _TintB; half _Glass, _FlatGlow;
        #endif
        sampler2D _MainTex, _EmissionMap; float4 _Panes, _ShopPic;
        fixed4 _Color; half4 _EmissionColor; half _Glossiness, _Metallic, _Tilt, _RoomGain, _Within, _Across;
        struct Input { float2 uv_MainTex; float3 rel; float4 win; };

        // rel: the position from the camera: small numbers, so the differences between neighbouring pixels stay exact 400 m from the origin.
        // win: place on the glass of the whole window (0-1) and the recipe of the window, taken apart here, where the numbers are still exact
        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o); o.rel = mul(unity_ObjectToWorld, v.vertex).xyz - _WorldSpaceCameraPos;
            float2 g = v.texcoord.xy * 32.0, i = floor(g); o.win = float4((g - i - 0.125) / 0.75, i);
        }

        struct SurfaceOutputIwPane
        {
            fixed3 Albedo; float3 Normal; half3 Emission; half Metallic; half Smoothness; half Occlusion; fixed Alpha; half Mirror;
            half3 Glow;          // IW_ROOM: light of the room; added in the lighting, because light and mirror are summed as light there
            half4 Facing;        // IW_ROOM: what the mirrored ray meets: rgb the houses opposite, a = open sky
        };
        inline SurfaceOutputIwMirror PaneMirror(SurfaceOutputIwPane s)
        {
            SurfaceOutputIwMirror o; o.Albedo = s.Albedo; o.Normal = s.Normal; o.Emission = s.Emission; o.Metallic = s.Metallic; o.Smoothness = s.Smoothness; o.Occlusion = s.Occlusion; o.Alpha = s.Alpha; o.Mirror = s.Mirror; return o;
        }

        // 1 by day, 0 at dusk and at night (the baked light at which a mirror is at full strength: 0.25, 0.06, 0.03)
        inline half ByDay() { return saturate(_IwSkyMirror.y * 20 - 2.5); }

        inline half4 LightingIwPane(SurfaceOutputIwPane s, half3 viewDir, UnityGI gi)
        {
            #ifdef IW_ROOM
                half3 lamp = gi.indirect.specular; gi.indirect.specular = 0;
                half4 c = LightingStandard(IwStd(PaneMirror(s)), viewDir, gi);
                #ifdef UNITY_PASS_FORWARDBASE
                half x = 1 - saturate(dot(s.Normal, viewDir)), f = GlassShare(x, _Glass);
                // the sky as bright as the camera draws it: the strength of the scene's mirror (_IwSkyMirror.x: 0.5, 2.05, 2) back to the exposure of its sky (0.8, 0.65, 0.55)
                half key = lerp(lerp(0.317, 0.275, _IwSkyMirror.w), 1.6, ByDay()), seen = IwMirrorOcclusion(gi.indirect.diffuse);
                half3 sky = IwSkyTexel(reflect(-viewDir, s.Normal), s.Smoothness) * (_IwSkyMirror.x * key);
                half3 m = lerp(s.Facing.rgb * (0.35 + 0.65 * seen), sky * sqrt(seen), s.Facing.a) * s.Mirror + lamp * s.Mirror;
                c.rgb = Pow3(Pow3((c.rgb + s.Glow) * (1 - 0.8 * f * f), 2.2) + Pow3(m * f, 2.2), 0.4545);
                #endif
                return c;
            #else
                return LightingIwMirror(PaneMirror(s), viewDir, gi);
            #endif
        }

        inline void LightingIwPane_GI(SurfaceOutputIwPane s, UnityGIInput data, inout UnityGI gi)
        {
            #ifdef IW_ROOM
                gi = UnityGI_Base(data, s.Occlusion, s.Normal);
                #if defined(UNITY_PASS_FORWARDBASE) && defined(LIGHTMAP_ON) && defined(DIRLIGHTMAP_COMBINED)
                    half3 to = UNITY_SAMPLE_TEX2D_SAMPLER(unity_LightmapInd, unity_Lightmap, data.lightmapUV.xy).xyz * 2 - 1;      // main direction of the baked light, its length = how much of the light comes from there
                    gi.indirect.specular = PaneLamp(gi.indirect.diffuse, to, reflect(-data.worldViewDir, s.Normal)) * (1 - ByDay());
                #endif
            #else
                LightingStandard_GI(IwStd(PaneMirror(s)), data, gi);
            #endif
        }

        // 0-1 from the place of a window; a slow wave instead of a hash, so rounding cannot make a window flicker between two rooms
        inline half Wave(float3 c, float3 k, half ph) { return 0.5 + 0.5 * sin(dot(c, k) + ph); }

        // the goods of a shop picture: x in metres along the shelf (one picture every 1.15 m), y 0-1 over the shelf
        half3 Goods(float2 cell, float x, float y, float2 gx, float2 gy)
        {
            float2 k = float2(_ShopPic.y / 1.15, _ShopPic.w) / _Panes.zw;
            float2 u = (cell + float2(_ShopPic.x + _ShopPic.y * frac(x / 1.15), _ShopPic.z + _ShopPic.w * saturate(y))) / _Panes.zw;
            half3 g = tex2Dgrad(_EmissionMap, u, gx * k, gy * k).rgb; return g * (0.3 + 0.8 * g);
        }

        #ifdef IW_HALL
        inline float Hall01(float n) { return frac(sin(n * 12.9898 + 4.1) * 437.585); }
        // is the lamp over this 3 m bay burning? row = 0, 1, 2 from the glass. All by day and in the evening, a little under half at night
        inline half HallLamp(float bay, float row) { return step(0.58 * _IwSkyMirror.w, Hall01(bay * 1.7 + row * 5.3 + 2)); }

        // 3.5 m behind the glass: round columns every 6 m; between them a counter behind its closed screen, a rack of leaflets, a glass case with a doll
        half3 HallFar(half3 h, float ax, float y, half amb)
        {
            float bay = floor(ax / 3), x = ax - bay * 3 - 1.5, q = Hall01(bay + 71), e = abs(x);
            half lum = amb * (0.7 + 0.3 * HallLamp(bay, 1));
            if (q < 0.16 && e < 1.42 && y < 2.5)
                h = (y < 1.0 ? half3(0.30, 0.21, 0.14) * (frac(x * 2.2) < 0.06 ? 0.75 : 1) : y < 1.06 ? half3(0.62, 0.56, 0.47) : half3(0.36, 0.36, 0.34) * (0.72 + 0.28 * frac(y * 9))) * (0.62 * lum);
            else if (q >= 0.16 && q < 0.40 && e < 0.52 && y < 1.62 && y > 0.12)
            {
                float2 k = floor(float2(x * 4.8, y * 2.6)), r = float2(x * 4.8, y * 2.6) - k; float c = Hall01(k.x * 5 + k.y * 3 + bay);
                bool leaf = abs(r.x - 0.5) < 0.42 && r.y < 0.74 && c > 0.15;
                h = (leaf ? half3(0.35 + 0.45 * c, 0.42 + 0.3 * frac(c * 5), 0.30 + 0.45 * frac(c * 9)) : half3(0.16, 0.15, 0.14)) * (0.5 * lum);
            }
            else if (q >= 0.40 && q < 0.52 && e < 0.46 && y < 1.72)
            {
                float v = y - 0.90, w = v < 0.10 ? 0.34 - v * 0.5 : v < 0.30 ? 0.27 - 0.35 * v : 0.36 - 0.68 * v; bool lord = Hall01(bay + 90) > 0.5;
                h = half3(0.44, 0.33, 0.17) * (0.45 + 0.55 * saturate(v * 1.5));                    // the case has a lamp of its own, it burns at night too
                if (v < 0.46 && e < w)
                {
                    bool gold = (e < 0.10 - v * 0.16 && v < 0.36) || (v > 0.24 && abs(e - (0.44 - v) * 0.30) < 0.012);
                    h = gold ? half3(0.46, 0.36, 0.20) : (lord ? half3(0.06, 0.07, 0.10) : half3(0.34, 0.05, 0.06)) * (frac(e * 9 + v * 4) < 0.22 ? 0.55 : 1);
                }
                float2 hd = float2(x * x, v - 0.505);
                if (hd.x * 1.15 + (v - 0.53) * (v - 0.53) < 0.0085 || (lord && e < 0.018 && v > 0.55 && v < 0.72)) h = 0.03;
                if (hd.x * 1.3 + hd.y * hd.y < 0.0046 && v < 0.55 - hd.x * 3) h = half3(0.74, 0.68, 0.60);
                if (e > 0.43 || v < 0 || abs(v - 0.79) < 0.03) h = half3(0.10, 0.07, 0.05);
            }
            float d = abs(ax - floor(ax / 6 + 0.5) * 6);
            if (d < 0.26) h = half3(0.60, 0.56, 0.50) * ((0.16 + 0.42 * sqrt(saturate(1 - d * d / 0.068))) * lum * (0.75 + 0.06 * y) * (y < 0.14 ? 0.35 : 1));
            return h;
        }

        // 1.9 m behind the glass: benches with their backs to the street, a pot plant, a yellow sign on a wet floor
        half3 HallNear(half3 h, float ax, float y, half amb)
        {
            float bay = floor(ax / 3), x = ax - bay * 3 - 1.5, q = Hall01(bay + 11), w = Hall01(bay + 53), e = abs(x + 0.3);
            half lum = amb * (0.65 + 0.35 * HallLamp(bay, 0));
            if (q < 0.62 && e < 1.05 && ((y > 0.36 && y < 0.47) || (y > 0.52 && y < 0.86 && abs(frac((x + 0.3) / 0.7 + 0.5) - 0.5) < 0.475) || (abs(e - 0.82) < 0.03 && y < 0.40)))
                h = (w > 0.5 ? half3(0.16, 0.27, 0.26) : half3(0.30, 0.17, 0.11)) * ((y > 0.83 || (y > 0.435 && y < 0.47) ? 1.28 : 0.56) * lum);
            if (q > 0.93 && y < 0.62 && abs(x + 0.5) < 0.03 + 0.17 * (1 - y / 0.62)) h = half3(0.72, 0.56, 0.06) * (0.8 * lum);
            if (w > 0.78)
            {
                float p = abs(x - 1.1), t = (y - 1.02) / 0.66;
                if (y < 0.40 && p < 0.15 + 0.05 * y) h = half3(0.24, 0.22, 0.20) * (0.6 * lum);
                if (y > 0.36 && p < 0.40 * sqrt(saturate(1 - t * t)) * (0.72 + 0.28 * sin(y * 41 + x * 23))) h = half3(0.07, 0.15, 0.06) * ((0.55 + 0.9 * saturate(y - 0.6)) * lum);
            }
            return h;
        }
        #endif

        #ifdef IW_ROOM
        void surf (Input IN, inout SurfaceOutputIwPane o)
        {
            float2 cell = floor(IN.win.zw + 0.5); half4 tint = (cell.x + 128 > 127.5 ? _TintB : _TintA) * _EmissionColor;
            o.Metallic = 0; o.Occlusion = 1; o.Alpha = 1; o.Mirror = 0; o.Normal = half3(0, 0, 1); o.Glow = 0; o.Facing = 0;
            #if defined(UNITY_PASS_META)
                o.Albedo = 0.3; o.Smoothness = 0.5; o.Emission = tint.rgb * (_FlatGlow * IW_FLAT[(int)fmod(cell.y + 128.5, 16.0)]);      // the light bake sees the mean of the window
            #elif defined(UNITY_PASS_SHADOWCASTER)
                o.Albedo = 0.3; o.Smoothness = 0.5; o.Emission = 0;
            #else
                float2 q = IN.win.xy, ax = ddx(q), ay = ddy(q); float3 px = ddx(IN.rel), py = ddy(IN.rel); float det = ax.x * ay.y - ax.y * ay.x; det = abs(det) < 1e-12 ? 1e-12 : det;
                float3 T = (px * ay.y - py * ax.y) / det, B = (py * ax.x - px * ay.x) / det;              // metres per window, along and up
                float2 S = floor(float2(length(T), length(B)) * 40 + 0.5) / 40;                           // windows are made in steps of 2.5 cm: exact again
                float3 t1 = normalize(T), b1 = normalize(B), n1 = normalize(cross(t1, b1)), v = normalize(IN.rel), c = IN.rel + _WorldSpaceCameraPos + T * (0.5 - q.x) + B * (0.5 - q.y);
                if (dot(v, n1) < 0) n1 = -n1;                                                              // n1 points into the house
                float3 d = float3(dot(v, t1), dot(v, b1), max(dot(v, n1), 0.02)); float2 gx = ax * S, gy = ay * S; float dist = length(IN.rel), fp = max(length(gx), length(gy));
                half lit = saturate(dot(_EmissionColor.rgb, half3(1, 1, 1)) * 4);
                IwLook w = LookIn(cell, q, S, d, c, gx, gy, dist, _IwSkyMirror.w, lit);
                float2 hang = PaneBend(q, S, c, t1, fp, _Tilt); o.Normal = normalize(half3(hang * w.sharp, 1)); float3 r = reflect(v, normalize(-n1 + t1 * hang.x + b1 * hang.y));
                o.Albedo = w.body; o.Smoothness = lerp(0.35, _Glossiness, w.sharp); o.Mirror = w.mirror; o.Emission = 0; o.Glow = w.glow * tint.rgb * _RoomGain;
                o.Facing = FacingRow(IN.rel + _WorldSpaceCameraPos, r, t1, n1, _Across, fp, dist, ByDay(), _IwSkyMirror.w); o.Facing.a = lerp(0.55, o.Facing.a, w.sharp);
                // one dark window in six has a little light from the hall behind its curtain
                float2 e = q - float2(0.5 + 0.35 * sin(dot(c, float3(0.7, 1.9, 1.1))), 0.55); o.Glow += w.body * half3(1.0, 0.74, 0.44) * (_Within * smoothstep(0.90, 0.96, Wave01(c, float3(1.7, 0.9, -1.3), 2.2)) * (1 - ByDay()) * (0.35 + 0.9 * exp(-5 * dot(e, e))));
            #endif
        }
        #else
        void surf (Input IN, inout SurfaceOutputIwPane o)
        {
            o.Glow = 0; o.Facing = 0;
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
            float2 hang = tan(radians(_Tilt)) * near * sin(float2(dot(c, float3(2.1, 5.3, 1.7)), dot(c, float3(1.3, -3.7, 2.9))));
            o.Normal = normalize(half3(hang, 1));
            float lt = length(T), lb = length(B); float3 t1 = T / max(lt, 1e-5), b1 = B / max(lb, 1e-5), n1 = normalize(cross(t1, b1));
            float3 v = normalize(IN.rel); if (dot(v, n1) < 0) n1 = -n1;                              // n1 points into the house
            float3 d = float3(dot(v, t1), dot(v, b1), max(dot(v, n1), 0.02));
            #ifdef UNITY_PASS_FORWARDBASE
            {
                float3 n2 = normalize(-n1 + t1 * hang.x + b1 * hang.y), r = reflect(v, n2);
                float3 opp = IN.rel + _WorldSpaceCameraPos + r * (_Across / max(-dot(r, n1), 0.08));     // where the mirrored ray meets the houses across the street
                float2 hs = opp.xz / 8.7, hk = floor(hs); half h = frac(sin(dot(hk, float2(12.9898, 78.233))) * 437.585);
                half roof = 4.6 + 4.4 * h + (frac(h * 7.3) > 0.45 ? 1.7 * (1 - abs(2 * (hs.x - hk.x) - 1)) : 0);
                half open = smoothstep(-0.03 * _Across, 0.03 * _Across, opp.y - roof);
                half share = lerp(0.55, 1.15, Wave(c, float3(2.3, 4.1, 1.9), 1.3)) + 0.9 * smoothstep(0.93, 0.97, Wave(c, float3(-1.1, 2.9, 3.3), 0.4));
                o.Mirror = min(share * lerp(0.4, 1, open), 1 / max(IwMirrorShare(saturate(-dot(v, n2))), 0.01));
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
                // metres along the wall and up. The differences of neighbouring pixels carry rounding: 0.3 % of 20 m is 6 cm, and the edges of what stands in the hall
                // frayed close by (R5G-3). A wall with a hall has 3 m per texture, so the nearest half metre takes the noise out down to 0.2 m from the glass at 2160 rows
                float2 m = uv * (round(float2(lt, lb) * 2) * 0.5);
                float3 R = float3(1e4, 4.3, 6.5); float y = m.y - floor(m.y / R.y) * R.y;
                float3 inv = 1 / (abs(d) + 1e-4) * (d < 0 ? -1 : 1);
                float ty = ((d.y > 0 ? R.y : 0) - y) * inv.y, tz = R.z * inv.z, t = min(ty, tz);
                float3 p = float3(m.x, y, 0) + d * t; half3 h;
                float2 g = float2(frac(p.x / 3) * 3 - 1.5, frac(p.z / 2.1) * 2.1 - 1.05);
                half amb = 1 - 0.42 * _IwSkyMirror.w, on = HallLamp(floor(p.x / 3), floor(min(p.z, 6.2) / 2.1));
                if (t == tz)                                                                             // back wall: panelling, every 6 m perhaps a double door, a board with sheets
                {
                    float k = floor(p.x / 6), r = Hall01(k), s = Hall01(k + 37), bx = p.x - k * 6, dx = bx - 0.7 - 1.2 * s, wx = bx - 3.6 - 1.3 * r;
                    half3 a = p.y < 0.92 ? half3(0.50, 0.43, 0.35) : p.y < 0.98 ? half3(0.30, 0.25, 0.20) : half3(0.72, 0.67, 0.58);
                    if (r > 0.42 && abs(dx) < 0.92 && p.y < 2.12) a = abs(abs(dx) - 0.46) < 0.44 ? half3(0.30, 0.22, 0.16) : half3(0.12, 0.10, 0.09);
                    if (s > 0.3 && abs(wx) < 0.45 + 0.5 * s && abs(p.y - 1.62) < 0.34 + 0.2 * r)
                    {
                        float2 c1 = floor(float2(wx * 3.1, p.y * 2.4)), c2 = float2(wx * 3.1, p.y * 2.4) - c1 - 0.5; float n = Hall01(c1.x + 7 * c1.y + k * 3);
                        a = n > 0.45 && abs(c2.x) < 0.36 && abs(c2.y) < 0.38 ? half3(0.80, 0.77, 0.68) * (0.6 + 0.5 * n) : half3(0.26, 0.33, 0.29);
                    }
                    h = a * (amb * (0.34 + 0.16 * p.y / R.y) + 0.16 * on * exp(-g.x * g.x * 1.5) * saturate(p.y / R.y * 2 - 1));
                    if (r > 0.7 && abs(dx) < 0.24 && abs(p.y - 2.42) < 0.095) h = abs(dx + 0.1) < 0.05 && abs(p.y - 2.42) < 0.06 ? half3(0.75, 0.95, 0.80) : half3(0.05, 0.62, 0.30);      // way out
                }
                else if (d.y > 0) h = half3(0.42, 0.40, 0.36) * (0.55 * amb + 0.5 * on * exp(-dot(g, g) * 2.5)) + lerp(half3(0.10, 0.10, 0.09), half3(1.7, 1.55, 1.3), on) * (1 - smoothstep(0.12, 0.17, length(g)));
                else
                {
                    float k = floor(p.x / 3);                                                             // with the shade under the benches
                    h = half3(0.34, 0.30, 0.25) * (0.30 * amb + 0.55 * on * exp(-dot(g, g) * 1.6)) * (1 - 0.55 * step(Hall01(k + 11), 0.62) * saturate(1.25 - abs(p.x - k * 3 - 1.2)) * saturate(1.5 - abs(p.z - 1.9) * 3));
                }
                h *= exp(-t * 0.02);
                float3 q2 = float3(m.x, y, 0) + d * (3.5 / d.z), q1 = float3(m.x, y, 0) + d * (1.9 / d.z);
                if (q2.y > 0 && q2.y < R.y) h = HallFar(h, q2.x, q2.y, amb);
                if (q1.y > 0 && q1.y < 1.72) h = HallNear(h, q1.x, q1.y, amb);
                half far = saturate((max(length(ddx(m)), length(ddy(m))) - 0.10) * 8);
                half frame = step(min(frac(uv.x * 2), 1 - frac(uv.x * 2)), 0.012);                       // the mullions of the picture, 1.5 m apart
                o.Albedo *= lerp(0.25, 1, frame);
                flatEm = lerp(h * _RoomGain, half3(0.32, 0.30, 0.26) * (_RoomGain * amb), far) * (1 - frame);
            }
            #endif
            #endif
            o.Emission = flatEm * _EmissionColor.rgb;
        }
        #endif
        ENDCG
    }
    FallBack "Standard"
}
