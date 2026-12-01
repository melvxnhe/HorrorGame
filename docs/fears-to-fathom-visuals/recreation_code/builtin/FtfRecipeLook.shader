// FtfRecipeLook.shader  -  Built-in render pipeline (Unity 2018.4 .. 2022.3, also Unity 6 Built-in).
// Pass 0 VHS-A (row snap, tears, jitter, grain)   Pass 1 VHS-B (one-sided 22-tap bleed in transposed YIQ)
// Pass 2 brightness gain   Pass 3 corner chromatic aberration   Pass 4 peripheral grid blur   Pass 5 dream warp
// Driven by FtfRecipeLook.cs (OnRenderImage). Original code for the research recipe; not compiled here (no Unity).
// Revised after review: #pragma target 3.5 on every pass (the shared include uses uint maths), optional gamma.
Shader "Hidden/FtfRecipe/Look"
{
    Properties { _MainTex ("Source", 2D) = "white" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always

        CGINCLUDE
        #include "UnityCG.cginc"
        #include "../FtfRecipeCommon.hlsl"
        sampler2D _MainTex;
        float4 _MainTex_TexelSize;          // (1/w, 1/h, w, h)
        float  _FtfFrame, _FtfJitterPx, _FtfGrain, _FtfNoiseLines, _FtfBleed, _FtfBrightness, _FtfTime;
        float4 _FtfTear0, _FtfTear1, _FtfTear2;
        float  _FtfCAOffset, _FtfCASize, _FtfCASmooth;
        float  _FtfBlurStride, _FtfBlurRadius, _FtfBlurSpot, _FtfBlurAlpha, _FtfBlurInside;
        float  _FtfDream;
        float  _FtfGamma;                   // optional player gamma applied after the gain (1 = off, as in Episode 1)
        ENDCG

        Pass // 0  VHS-A: geometry + grain. Source must be BILINEAR (2-row average at the row boundary).
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float2 screen = _MainTex_TexelSize.zw;
                float2 uvA = FtfPassAUV(i.uv, screen, _FtfJitterPx, _FtfTear0, _FtfTear1, _FtfTear2);
                float3 c = saturate(tex2Dlod(_MainTex, float4(uvA, 0, 0)).rgb);     // HDR -> [0,1] here
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = LinearToGammaSpace(c);       // Ep1 ran in Gamma space: do the whole look on gamma-encoded values
                #endif
                c += FtfGrain(uvA, screen, _FtfNoiseLines, _FtfGrain, (uint)_FtfFrame);
                return float4(c, 1);                                               // written to an 8-bit RT
            }
            ENDCG
        }

        Pass // 1  VHS-B: one-sided horizontal bleed. Source must be POINT filtered (comb on fine detail).
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float dx = _FtfBleed * _MainTex_TexelSize.x;        // bleed is in SCREEN PIXELS, like the original
                float3 acc = 0;
                [unroll] for (int k = 0; k < 22; k++)
                {
                    float2 p = float2(i.uv.x - (k + 0.5) * dx, i.uv.y);
                    float3 yiq = mul(FTF_RGB2YIQ, tex2Dlod(_MainTex, float4(p, 0, 0)).rgb);
                    acc += yiq * float3(FTF_LUMA_W[k], FTF_CHROMA_W[k], FTF_CHROMA_W[k]);
                }
                return float4(mul(FTF_YIQ2RGB, acc), 1);
            }
            ENDCG
        }

        Pass // 2  brightness gain (the only "grade"): x1.3 lit scene, x2.0 dark scene, x1.36 menu
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float3 c = saturate(tex2D(_MainTex, i.uv).rgb * _FtfBrightness);   // values above 1/gain clip to white
                c = pow(c, 1.0 / max(_FtfGamma, 0.001));                          // 1.0 = unchanged
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = GammaToLinearSpace(c);       // back to linear for the (sRGB) back buffer
                #endif
                return float4(c, 1);
            }
            ENDCG
        }

        Pass // 3  corner chromatic aberration (seated / bed cameras only)
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float3 c = tex2D(_MainTex, i.uv).rgb;
                float3 s = float3(tex2D(_MainTex, i.uv + float2(_FtfCAOffset, 0)).r, c.g,
                                  tex2D(_MainTex, i.uv + float2(0, _FtfCAOffset)).b);
                float m = 1 - smoothstep(0, 1, (_FtfCASize - length(i.uv - 0.5)) / _FtfCASmooth); // UV space: elliptical
                return float4(lerp(c, s, m), 1);
            }
            ENDCG
        }

        Pass // 4  drowsy peripheral blur: 5x5 equal taps, stride in pixels, clear-ish centre
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float3 acc = 0;
                [unroll] for (int y = -2; y <= 2; y++)
                [unroll] for (int x = -2; x <= 2; x++)
                    acc += tex2D(_MainTex, i.uv + float2(x, y) * _FtfBlurStride * _MainTex_TexelSize.xy).rgb;
                float3 blur = acc / 25.0;
                float3 c = tex2D(_MainTex, i.uv).rgb;
                float t = smoothstep(0, 1, saturate((length(i.uv - 0.5) - _FtfBlurRadius) / (_FtfBlurSpot * 0.15)));
                float3 inside = lerp(c, blur, _FtfBlurInside);
                return float4(lerp(inside, blur, t * _FtfBlurAlpha), 1);
            }
            ENDCG
        }

        Pass // 5  dream warp: horizontal shift driven by the picture's own red channel (slowly circling zoomed view)
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #pragma target 3.5
            float4 frag (v2f_img i) : SV_Target
            {
                float2 p = (i.uv + float2(sin(0.75 * _FtfTime), cos(0.75 * _FtfTime))) * _FtfDream * 0.15;
                float off = tex2D(_MainTex, p).r * _FtfDream * 0.05;
                return float4(tex2D(_MainTex, i.uv + float2(off, 0)).rgb, 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
