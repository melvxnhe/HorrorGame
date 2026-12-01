// FtfRecipeLookURP.shader  -  URP (Unity 6 / URP 17.x) version of the two VHS passes + gain.
// Used by FtfRecipeLookFeature.cs through RenderGraph blit passes (Blitter / Blit.hlsl full-screen triangle).
// Pass 0 VHS-A   Pass 1 VHS-B   Pass 2 gain.  (Corner CA / blur / dream: port passes 3-5 of the Built-in shader the same way.)
// Original code for the research recipe. Not compiled here (no Unity available) - see recipe.md "unsure" list.
Shader "Hidden/FtfRecipe/LookURP"
{
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always Blend Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        // Blit.hlsl provides Vert, Varyings (texcoord), _BlitTexture, _BlitScaleBias and the
        // sampler_PointClamp / sampler_LinearClamp samplers.
        #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
        #include "../FtfRecipeCommon.hlsl"
        float4 _FtfScreen;                  // (w, h, 1/w, 1/h) of the camera colour target, set from C#
        float  _FtfFrame, _FtfJitterPx, _FtfGrain, _FtfNoiseLines, _FtfBleed, _FtfBrightness;
        float4 _FtfTear0, _FtfTear1, _FtfTear2;
        ENDHLSL

        Pass
        {
            Name "FtF VHS A"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            float4 Frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 uvA = FtfPassAUV(i.texcoord, _FtfScreen.xy, _FtfJitterPx, _FtfTear0, _FtfTear1, _FtfTear2);
                float3 c = saturate(SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_LinearClamp, uvA, 0).rgb);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = LinearToSRGB(c);             // URP projects are Linear; Ep1 did all of this on gamma values
                #endif
                c += FtfGrain(uvA, _FtfScreen.xy, _FtfNoiseLines, _FtfGrain, (uint)_FtfFrame);
                return float4(c, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "FtF VHS B"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            float4 Frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float dx = _FtfBleed * _FtfScreen.z;
                float3 acc = 0;
                [unroll] for (int k = 0; k < 22; k++)
                {
                    float2 p = float2(i.texcoord.x - (k + 0.5) * dx, i.texcoord.y);
                    float3 yiq = mul(FTF_RGB2YIQ, SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_PointClamp, p, 0).rgb);
                    acc += yiq * float3(FTF_LUMA_W[k], FTF_CHROMA_W[k], FTF_CHROMA_W[k]);
                }
                return float4(mul(FTF_YIQ2RGB, acc), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "FtF Gain"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            float4 Frag (Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 c = saturate(SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_PointClamp, i.texcoord, 0).rgb * _FtfBrightness);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                c = SRGBToLinear(c);             // the final URP blit re-encodes to sRGB
                #endif
                return float4(c, 1);
            }
            ENDHLSL
        }
    }
}
