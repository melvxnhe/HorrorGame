// FtfBackdropBlur.shader  -  own Built-in UI shader: blurs and darkens whatever is already on screen behind a UI Image
// (the texting window, §5 / §8.2: "3 GrabPass blur passes + tint 0.557"). Written from scratch, no third-party code.
//
// How it works: three passes, each preceded by its own GrabPass. Every pass blends with the SPRITE alpha (so a rounded-corner
// sprite only changes pixels inside its rounded shape):
//   pass 0  horizontal Gaussian blur of the grabbed screen
//   pass 1  vertical   Gaussian blur of what pass 0 left on screen
//   pass 2  small 4-tap blur + darkening tint (_Tint, 0.557 = the report's value) x _TintColor, x vertex alpha for the final fade
// Works on Screen Space - Overlay (grabs the back buffer) and Screen Space - Camera canvases.
// Direct3D: ComputeGrabScreenPos flips v where UNITY_UV_STARTS_AT_TOP is set, so the grabbed texture is read the right way up.
// UI plumbing as the stock UI shader: stencil properties (works under a Mask), _ClipRect (RectMask2D), _ColorMask, UI alpha clip.
Shader "FtfLook/UI/BackdropBlur"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite (alpha = shape)", 2D) = "white" {}
        _Color ("Vertex tint (rgb unused, alpha = overall opacity)", Color) = (1,1,1,1)
        _BlurRadius ("Blur radius (screen px)", Range(0, 24)) = 10
        _Tint ("Darkening (report 0.557)", Range(0, 1)) = 0.557
        _TintColor ("Tint colour", Color) = (1,1,1,1)

        _StencilComp ("Stencil Comparison", Float) = 8
        _Stencil ("Stencil ID", Float) = 0
        _StencilOp ("Stencil Operation", Float) = 0
        _StencilWriteMask ("Stencil Write Mask", Float) = 255
        _StencilReadMask ("Stencil Read Mask", Float) = 255
        _ColorMask ("Color Mask", Float) = 15
        [Toggle(UNITY_UI_ALPHACLIP)] _UseUIAlphaClip ("Use Alpha Clip", Float) = 0
    }

    CGINCLUDE
    #include "UnityCG.cginc"
    #include "UnityUI.cginc"

    struct appdata_t
    {
        float4 vertex   : POSITION;
        float4 color    : COLOR;
        float2 texcoord : TEXCOORD0;
        UNITY_VERTEX_INPUT_INSTANCE_ID
    };

    struct v2f
    {
        float4 vertex   : SV_POSITION;
        fixed4 color    : COLOR;
        float2 texcoord : TEXCOORD0;
        float4 worldPosition : TEXCOORD1;
        float4 grabPos  : TEXCOORD2;
        UNITY_VERTEX_OUTPUT_STEREO
    };

    sampler2D _MainTex;
    sampler2D _GrabTexture;
    float4 _GrabTexture_TexelSize;     // set by Unity for GrabPass textures
    fixed4 _Color;
    fixed4 _TextureSampleAdd;
    float4 _ClipRect;
    float4 _MainTex_ST;
    float _BlurRadius;
    float _Tint;
    fixed4 _TintColor;

    v2f vert (appdata_t v)
    {
        v2f o;
        UNITY_SETUP_INSTANCE_ID(v);
        UNITY_INITIALIZE_OUTPUT(v2f, o);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        o.worldPosition = v.vertex;
        o.vertex = UnityObjectToClipPos(v.vertex);
        o.texcoord = TRANSFORM_TEX(v.texcoord, _MainTex);
        o.color = v.color * _Color;
        o.grabPos = ComputeGrabScreenPos(o.vertex);     // handles the Direct3D vertical flip of the grabbed texture
        return o;
    }

    // Sprite alpha (shape) with UI clipping applied. Returns the coverage this pixel is allowed to change.
    float Coverage (v2f IN)
    {
        float a = (tex2D(_MainTex, IN.texcoord) + _TextureSampleAdd).a;
        #ifdef UNITY_UI_CLIP_RECT
        a *= UnityGet2DClipping(IN.worldPosition.xy, _ClipRect);
        #endif
        #ifdef UNITY_UI_ALPHACLIP
        clip(a - 0.001);
        #endif
        return a;
    }

    // 9-tap Gaussian along `dir` (in grab-texture pixels); the taps span +-_BlurRadius.
    fixed3 Blur9 (v2f IN, float2 dir)
    {
        float2 uv = IN.grabPos.xy / IN.grabPos.w;
        float2 stepUv = dir * _GrabTexture_TexelSize.xy * (_BlurRadius * 0.25);
        fixed3 sum = fixed3(0, 0, 0);
        float wsum = 0;
        [unroll] for (int k = -4; k <= 4; k++)
        {
            float w = exp(-0.5 * (k * k) / 6.25);       // sigma = 2.5 taps -> nearly a full Gaussian over +-4 taps
            sum += tex2D(_GrabTexture, uv + stepUv * k).rgb * w;
            wsum += w;
        }
        return sum / wsum;
    }
    ENDCG

    SubShader
    {
        Tags
        {
            "Queue" = "Transparent"
            "IgnoreProjector" = "True"
            "RenderType" = "Transparent"
            "PreviewType" = "Plane"
            "CanUseSpriteAtlas" = "True"
        }

        Stencil
        {
            Ref [_Stencil]
            Comp [_StencilComp]
            Pass [_StencilOp]
            ReadMask [_StencilReadMask]
            WriteMask [_StencilWriteMask]
        }

        Cull Off
        Lighting Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha
        ColorMask [_ColorMask]

        // ---- pass 0: horizontal blur -------------------------------------------------------------------------------------
        GrabPass { }
        Pass
        {
            Name "BlurH"
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragH
            #pragma target 3.0
            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #pragma multi_compile_local _ UNITY_UI_ALPHACLIP
            fixed4 fragH (v2f IN) : SV_Target
            {
                return fixed4(Blur9(IN, float2(1, 0)), Coverage(IN));
            }
            ENDCG
        }

        // ---- pass 1: vertical blur of pass 0's result -----------------------------------------------------------------------
        GrabPass { }
        Pass
        {
            Name "BlurV"
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragV
            #pragma target 3.0
            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #pragma multi_compile_local _ UNITY_UI_ALPHACLIP
            fixed4 fragV (v2f IN) : SV_Target
            {
                return fixed4(Blur9(IN, float2(0, 1)), Coverage(IN));
            }
            ENDCG
        }

        // ---- pass 2: small final blur + darkening tint ----------------------------------------------------------------------
        GrabPass { }
        Pass
        {
            Name "TintFinal"
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragT
            #pragma target 3.0
            #pragma multi_compile_local _ UNITY_UI_CLIP_RECT
            #pragma multi_compile_local _ UNITY_UI_ALPHACLIP
            fixed4 fragT (v2f IN) : SV_Target
            {
                float2 uv = IN.grabPos.xy / IN.grabPos.w;
                float2 o = _GrabTexture_TexelSize.xy * (_BlurRadius * 0.125);
                fixed3 c = tex2D(_GrabTexture, uv + float2( o.x,  o.y)).rgb
                         + tex2D(_GrabTexture, uv + float2(-o.x,  o.y)).rgb
                         + tex2D(_GrabTexture, uv + float2( o.x, -o.y)).rgb
                         + tex2D(_GrabTexture, uv + float2(-o.x, -o.y)).rgb;
                c *= 0.25 * _Tint * _TintColor.rgb;
                // The screen behind already holds the blurred picture (passes 0 and 1); blending at coverage x opacity
                // replaces it with the darkened version. Vertex alpha < 1 mixes back towards the blurred image.
                return fixed4(c, Coverage(IN) * IN.color.a);
            }
            ENDCG
        }
    }
    Fallback "UI/Default"
}
