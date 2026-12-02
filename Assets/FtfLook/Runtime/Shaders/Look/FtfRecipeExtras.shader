// FtfRecipeExtras.shader  -  Built-in render pipeline. FtfLook's OWN effects around the report's VHS chain.
// Not in the report's code: the report names these effects (§4.1 row 8, §4.2 last row, §5, §10.5) but gives no maths
// ("Route B does not implement the menu noise layers", §10.5). Everything here is an original design "inspired by"
// those descriptions and by figures 5 and 6. Driven by FtfRecipeLook.cs. All values are gamma-encoded [0,1] except
// pass 1 (reads the camera image) and pass 2 (writes eye depth in metres).
//
// Pass 0 MENU NOISE      tape noise, line noise, signal noise, floating lines. Runs between pass A's 8-bit point RT
//                        and pass B (bleed), writing another 8-bit point RT, so the bleed smears the noise (§4.1 row 8).
// Pass 1 DEATH GRAIN     dark-weighted film grain BEFORE the VHS stage (§4.2 "Film Grain (32) -> VHS"); black stays black.
// Pass 2 DEPTH PREP      linear eye depth of _CameraDepthTexture, aligned with the chain (reads the camera source's
//                        texel-size sign, the Unity-documented way to match MSAA-flipped sources on Direct3D).
// Pass 3 GHOST           depth-masked, displaced, red-tinted ghost of near objects only (3D_Ghost, §5; near/far in metres).
// Pass 4 ANOMALY         depth-masked horizontal wobble/tear of near objects (3D_Anomaly, §5).
// Pass 5 FOCUS           radial zoom blur, sharp centre (Blur_Focus, §5).
// Pass 6 LOW-RES DOWN    box downsample of the picture into the 382 x 576 target (Real_VHS, §3 / §5).
// Pass 7 LOW-RES UP      stretch back to the screen with coarse chroma, per-row tracking jitter, tracking streaks
//                        and a tracking band at the bottom (fig 6).
// Picture-space convention: v = 0 is the bottom of the picture (true for every RT after the first blit).
Shader "Hidden/FtfRecipe/Extras"
{
    Properties { _MainTex ("Source", 2D) = "white" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always

        CGINCLUDE
        #include "UnityCG.cginc"
        #include "../FtfRecipeCommon.hlsl"
        #include "../FtfBuiltinBlit.cginc"
        sampler2D _MainTex;
        float4 _MainTex_TexelSize;          // (1/w, 1/h, w, h)
        float  _FtfFrame, _FtfTime;
        // menu noise amounts (0 = layer off)
        float  _FtfTapeNoise, _FtfLineNoise, _FtfSignalNoise, _FtfFloatLines;
        // death stack
        UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
        sampler2D _FtfDepthTex;             // pass 2 output: linear eye depth (m)
        float  _FtfDeathGrain;
        float4 _FtfGhostTint;
        float  _FtfGhostAmount, _FtfGhostOffset;
        float4 _FtfGhostDepth;              // x near (fully masked in), y far (mask 0), metres of eye depth
        float  _FtfAnomalyAmount;
        float4 _FtfAnomalyDepth;
        float  _FtfFocusAmount, _FtfFocusRadius;
        float4 _FtfLowRes;                  // (w, h, 1/w, 1/h) of the low-res target
        float  _FtfChromaColumns, _FtfTrackNoise, _FtfTrackBand;

        static const float3 FTF_LUMA709 = float3(0.299, 0.587, 0.114);   // plain NTSC luma weights (own use only)

        uint  FtfU(float x)                  { return (uint)max(x, 0.0); }
        // Independent random streams: the salt goes into the z word together with the frame index.
        float FtfRnd(float a, float b, uint salt) { return FtfHash01(uint3(FtfU(a), FtfU(b), (uint)_FtfFrame * 16u + salt)); }
        // Screen-relative size unit: 1 at 1080 rows, so the menu noise keeps its proportions at any resolution.
        float FtfScale()                     { return abs(_MainTex_TexelSize.w) / 1080.0; }
        // Near-object mask from eye depth: 1 up to range.x, fading to 0 at range.y.
        float FtfNearMask(float eyeDepth, float4 range) { return 1.0 - smoothstep(range.x, range.y, eyeDepth); }
        ENDCG

        Pass // 0  MENU NOISE (reads pass A's 8-bit point RT, writes an 8-bit point RT for pass B)
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float2 scr = _MainTex_TexelSize.zw;
                float2 px  = i.uv * scr;                         // pixel coordinates, picture space
                float  k   = FtfScale();
                float  lineH = max(1.0, round(2.0 * k));         // tape "lines" are 2 px tall at 1080p
                float  row   = floor(px.y / lineH);
                float  rows  = floor(scr.y / lineH);
                float2 uv  = i.uv;
                float  add = 0;                                  // brightening, gamma-encoded units

                // Floating lines: two soft horizontal bands (sigma 0.6 % of the height) drifting slowly upward,
                // wrapping around; inside a band the line is nudged right by up to 2 px and lifted by up to +4.6/255.
                if (_FtfFloatLines > 0)
                {
                    float b = 0;
                    [unroll] for (int j = 0; j < 2; j++)
                    {
                        float yc = frac(_FtfTime * (j == 0 ? 0.043 : 0.027) + (j == 0 ? 0.15 : 0.62));
                        float dy = abs(i.uv.y - yc); dy = min(dy, 1.0 - dy);
                        b += exp(-dy * dy / (2.0 * 0.006 * 0.006));
                    }
                    uv.x -= _FtfFloatLines * b * 2.0 * k / scr.x;
                    add  += _FtfFloatLines * b * 0.018;
                }

                // Line noise: up to three thin tape lines per frame (each with p = 0.35), partial width, bright and
                // displaced 4 px to the right. New positions every frame.
                if (_FtfLineNoise > 0)
                {
                    [unroll] for (int j = 0; j < 3; j++)
                    {
                        float on  = step(FtfRnd(j, 1, 1u), 0.35);
                        float r   = floor(FtfRnd(j, 2, 1u) * rows);
                        float x0  = FtfRnd(j, 3, 1u);
                        float len = 0.15 + 0.6 * FtfRnd(j, 4, 1u);
                        float hit = on * step(abs(row - r), 0.5) * step(x0, i.uv.x) * step(i.uv.x, x0 + len);
                        add  += hit * _FtfLineNoise * (0.10 + 0.08 * FtfRnd(floor(px.x / (8.0 * k)), r, 2u));
                        uv.x -= hit * _FtfLineNoise * 4.0 * k / scr.x;
                    }
                }

                float3 c = tex2Dlod(_MainTex, float4(uv, 0, 0)).rgb;    // point-filtered 8-bit source

                // Tape noise: sparse short white dropout streaks on the tape lines (cells 48 px wide at 1080p),
                // clustered in slowly changing density zones of 24 lines. About 80 streaks per frame at amount 1.
                if (_FtfTapeNoise > 0)
                {
                    float cellW = 48.0 * k;
                    float cx    = floor(px.x / cellW);
                    float zone  = FtfHash01(uint3(FtfU(floor(row / 24.0)), 5u, FtfU(floor(_FtfTime * 3.0)) * 16u + 2u));
                    float p     = _FtfTapeNoise * 0.003 * (0.25 + 3.0 * zone * zone);
                    if (FtfRnd(cx, row, 3u) < p)
                    {
                        float s = FtfRnd(cx, row, 4u);
                        float a = 0.6 * s;                                   // streak start inside the cell
                        float l = 0.25 + 0.5 * FtfRnd(cx, row, 5u);          // streak length (cell units)
                        float t = px.x / cellW - cx;
                        float u = (t - a) / l;
                        float shape = (u >= 0.0 && u <= 1.0) ? sin(u * 3.14159265) : 0.0;
                        add += shape * (0.25 + 0.35 * s);
                    }
                }

                // Signal noise: fine zero-mean analogue noise per pixel and frame, +-2/255 luma, +-1/255 chroma.
                if (_FtfSignalNoise > 0)
                {
                    float n1 = FtfRnd(px.x, px.y, 6u) - 0.5;
                    float n2 = FtfRnd(px.x, px.y, 7u) - 0.5;
                    c += _FtfSignalNoise * (n1 * 0.016 + float3(n2, -0.5 * n2, -n2) * 0.008);
                }

                return float4(saturate(c + add), 1);                 // the target is 8-bit anyway
            }
            ENDCG
        }

        Pass // 1  DEATH GRAIN: dark-weighted film grain on the camera image, before the VHS stage
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float3 c = max(tex2D(_MainTex, i.uv).rgb, 0);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = LinearToGammaSpace(c);
                #endif
                float  l = dot(saturate(c), FTF_LUMA709);
                // strongest in the dark, but never deeper than the pixel itself: amplitude <= luma, so true black stays
                // black and the zero-mean noise is not rectified by the clamp (fig 6 keeps its blacks)
                float  w = (1.0 - l) * (1.0 - l) * saturate(l / max(_FtfDeathGrain, 1e-4));
                float2 px = i.uv * abs(_MainTex_TexelSize.zw);
                float  n = FtfRnd(px.x, px.y, 8u) + FtfRnd(px.x, px.y, 9u) - 1.0;   // triangular, zero mean
                c = max(c + _FtfDeathGrain * w * n, 0);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = GammaToLinearSpace(c);
                #endif
                return float4(c, 1);
            }
            ENDCG
        }

        Pass // 2  DEPTH PREP: eye depth aligned with the chain (must be blitted FROM the camera source)
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float2 uv = i.uv;
                #if UNITY_UV_STARTS_AT_TOP
                if (_MainTex_TexelSize.y < 0) uv.y = 1.0 - uv.y;     // source flipped vs. depth texture (D3D + MSAA)
                #endif
                float d = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture, uv));
                return float4(d, d, d, 1);
            }
            ENDCG
        }

        Pass // 3  GHOST: near objects leave a displaced, soft, red screen-blended ghost
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float t = _FtfTime;
                float2 off = float2(_FtfGhostOffset * (0.75 + 0.25 * sin(1.7 * t)), _FtfGhostOffset * 0.2 * sin(1.1 * t));
                float2 g = i.uv - off;                                   // the ghost appears right of / above its source
                // soft copy: 16 taps on two rings (24 and 56 px at 1080 rows) around the displaced point, so the ghost is a
                // diffuse haze with soft edges, not a sharp double image
                float3 gs = 0; float ms = 0;
                float px = abs(_MainTex_TexelSize.w) / 1080.0;
                [unroll] for (int k = 0; k < 16; k++)
                {
                    float a = k * 0.392699 + (k & 1) * 0.2;
                    float rad = ((k & 1) ? 56.0 : 24.0) * px;
                    float2 o = g + float2(cos(a), sin(a)) * rad * abs(_MainTex_TexelSize.xy);
                    float m = FtfNearMask(tex2D(_FtfDepthTex, o).r, _FtfGhostDepth);
                    gs += tex2D(_MainTex, o).rgb * m; ms += m;
                }
                gs *= 0.0625; ms *= 0.0625;
                // only BESIDE the near object: where this pixel is itself near, the haze is suppressed (fig 6: red haze
                // next to the dark figure, the figure stays a dark silhouette)
                float here = FtfNearMask(tex2D(_FtfDepthTex, i.uv).r, _FtfGhostDepth);
                float3 haze = saturate(_FtfGhostAmount * _FtfGhostTint.rgb * (0.2 * ms + 0.8 * dot(gs, FTF_LUMA709)) * (1.0 - here));
                float3 c = saturate(tex2D(_MainTex, i.uv).rgb);
                return float4(1.0 - (1.0 - c) * (1.0 - haze), 1);        // screen blend
            }
            ENDCG
        }

        Pass // 4  ANOMALY: near objects wobble and tear horizontally (sine + per-band random jumps, 15 Hz)
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float t = _FtfTime;
                float m = FtfNearMask(tex2D(_FtfDepthTex, i.uv).r, _FtfAnomalyDepth);
                float band = floor(i.uv.y * 90.0);
                float jit  = FtfHash01(uint3(FtfU(band), 11u, FtfU(floor(t * 15.0)) * 16u + 10u)) - 0.5;
                float wave = 0.5 * sin(55.0 * i.uv.y + 7.0 * t) + 0.5 * sin(13.0 * i.uv.y - 3.1 * t);
                float dx = (0.6 * wave + jit) * _FtfAnomalyAmount * m;
                return float4(tex2D(_MainTex, i.uv + float2(dx, 0)).rgb, 1);
            }
            ENDCG
        }

        Pass // 5  FOCUS: radial zoom blur toward the centre, 10 equal taps, sharp inside _FtfFocusRadius
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float2 dir = i.uv - 0.5;
                float  aspect = _MainTex_TexelSize.z * _MainTex_TexelSize.y;           // w / h
                float  r = length(dir * float2(aspect, 1));                             // in screen heights
                float  w = smoothstep(_FtfFocusRadius, _FtfFocusRadius + 0.5, r);
                float3 acc = 0;
                [unroll] for (int k = 0; k < 10; k++)
                    acc += tex2D(_MainTex, 0.5 + dir * (1.0 - _FtfFocusAmount * w * (k / 9.0))).rgb;
                return float4(acc / 10.0, 1);
            }
            ENDCG
        }

        Pass // 6  LOW-RES DOWN: 4 x 2 taps across one low-res cell (bilinear source = box of about one cell)
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float3 acc = 0;
                [unroll] for (int y = 0; y < 2; y++)
                [unroll] for (int x = 0; x < 4; x++)
                {
                    float2 o = (float2(x, y) + 0.5) / float2(4.0, 2.0) - 0.5;
                    acc += tex2D(_MainTex, i.uv + o * _FtfLowRes.zw).rgb;
                }
                return float4(acc / 8.0, 1);
            }
            ENDCG
        }

        Pass // 7  LOW-RES UP: stretch to the screen + coarse chroma + tracking jitter, streaks and bottom band
        {
            CGPROGRAM
            #pragma vertex vert_ftf
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_ftf i) : SV_Target
            {
                float2 lr = _MainTex_TexelSize.zw;                       // low-res size (e.g. 382 x 576)
                float  y  = i.uv.y;
                float  rowL = floor(y * lr.y);
                // tracking band hugging the bottom of the picture, breathing in height, plus a faint rolling band
                float bandTop = _FtfTrackBand * (0.10 + 0.03 * sin(1.3 * _FtfTime));
                float wb = saturate(1.0 - y / max(bandTop, 1e-4)); wb *= wb;
                float yr = frac(-0.11 * _FtfTime);
                float dr = abs(y - yr); dr = min(dr, 1.0 - dr);
                float wr = 0.5 * _FtfTrackBand * exp(-dr * dr / (2.0 * 0.02 * 0.02));
                float w  = saturate(wb + wr);
                // per-row horizontal jitter, in low-res pixels; large inside the band
                float dx = (FtfRnd(rowL, 12, 11u) - 0.5) * (0.6 + 14.0 * w) * _FtfTrackNoise;
                float2 uv = float2(i.uv.x + dx / lr.x, y);
                // luma at the low-res grid, chroma from a coarser column grid, lagging to the right
                float  cols = max(_FtfChromaColumns, 1.0);
                float2 uvC = float2((floor(uv.x * cols) + 0.5) / cols - 0.6 / cols, y);
                float3 cL = tex2D(_MainTex, uv).rgb;
                float3 cC = tex2D(_MainTex, uvC).rgb;
                float  Y = dot(cL, FTF_LUMA709);
                float  I = dot(cC, float3(0.596, -0.274, -0.322));
                float  Q = dot(cC, float3(0.211, -0.523, 0.312));
                float3 c = float3(Y + 0.956 * I + 0.621 * Q, Y - 0.272 * I - 0.647 * Q, Y - 1.106 * I + 1.703 * Q);
                // tracking streaks: short bright dashes (4 low-res px cells), sparse everywhere, dense in the band
                float cellW = 4.0;
                float xc = uv.x * lr.x / cellW;
                float cx = floor(xc);
                float p  = _FtfTrackNoise * (0.03 + 0.45 * w);
                float s  = 0;
                if (FtfRnd(cx, rowL, 12u) < p)
                    s = sin(frac(xc) * 3.14159265) * (0.35 + 0.65 * FtfRnd(cx, rowL, 13u));
                c += 0.35 * s * float3(0.9, 0.95, 1.0);
                // inside the band the picture loses contrast into grey noise
                float g = FtfRnd(i.uv.x * lr.x, rowL, 14u);
                c = lerp(c, 0.6 * c + 0.08 * g, 0.5 * wb);
                return float4(max(c, 0), 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
