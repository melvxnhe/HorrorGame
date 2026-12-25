// IwDepthNormals.shader ("Hidden/IW/DepthNormals")  -  the depth-normals picture of the camera (Project Settings > Graphics > Built-in shaders > Depth Normals; asset quality
// update, craft.md 4.11). The contact shadows of the look (PPv2 Scalable Ambient Obscurance, report 4.1) take their normals from it.
// A copy of Unity's own Internal-DepthNormalsTexture.shader (6000.3.29f1, built-in shaders, MIT licence, (c) Unity Technologies; CREDITS_PLANTS.md). Every SubShader does the same
// as Unity's, for every material of the project, with one addition in "TransparentCutout": a material of IW/Foliage (it alone has _IwLeaf = 1) moves with the wind and
// gives way to the player as its colour pass does (IwFoliageMove.cginc), is drawn from both sides, changes level leaf by leaf, and writes the face of the leaf instead of the
// normal that is bent outwards from the plant. Bent normals lay false dark spots on crowns; still leaves left their dark outline standing while the grass gave way.
// The tag stays TransparentCutout: the light baker, IwMaterialBuilder.CutsOut and others know leaves by it.
// _IwLeafCull: Unity gives a replacement shader its own defaults where the material lacks a property (its original relies on it for _Color): 2 = back faces off, as before.
Shader "Hidden/IW/DepthNormals"
{
    Properties
    {
        _MainTex ("", 2D) = "white" {}
        _Cutoff ("", Float) = 0.5
        _Color ("", Color) = (1,1,1,1)
        [HideInInspector] _IwLeaf ("", Float) = 0
        [HideInInspector] _IwLeafCull ("", Float) = 2
    }

    SubShader
    {
        Tags { "RenderType"="Opaque" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            struct v2f {
                float4 pos : SV_POSITION;
                float4 nz : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            v2f vert( appdata_base v ) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            fixed4 frag(v2f i) : SV_Target {
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    // ---------------------------------------------------------------- cutouts, and our leaves
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" }
        Pass
        {
            Cull [_IwLeafCull]
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_instancing
            #pragma multi_compile _ LOD_FADE_CROSSFADE
            #include "UnityCG.cginc"
            #include "IwFoliageMove.cginc"
            struct appdata {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 texcoord : TEXCOORD0;
                fixed4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct v2f {
                float4 pos : SV_POSITION;
                float3 uv : TEXCOORD0;              // z = number of the leaf 0..1
                float4 nz : TEXCOORD1;
                float3 view : TEXCOORD2;            // place in the axes of the camera
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };
            uniform float4 _MainTex_ST;
            float _IwLeaf;
            v2f vert( appdata v ) {
                v2f o;
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                if (_IwLeaf > 0.5)
                {
                    float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz;
                    half weight = 1 - v.color.g;
                    float f;
                    float3 move = IwWindOffset(wp, weight, v.color.a, IwFlutterFade(wp), f) + IwPushOffset(wp, weight);
                    v.vertex.xyz += mul((float3x3)unity_WorldToObject, move);
                }
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv.xy = TRANSFORM_TEX(v.texcoord, _MainTex);
                o.uv.z = frac(v.color.a * 15.94);
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                o.view = UnityObjectToViewPos(v.vertex.xyz);
                return o;
            }
            uniform sampler2D _MainTex;
            uniform fixed _Cutoff;
            uniform fixed4 _Color;
            fixed4 frag(v2f i) : SV_Target {
                UNITY_SETUP_INSTANCE_ID(i);
                fixed4 texcol = tex2D( _MainTex, i.uv.xy );
                float3 n = cross(ddx(i.view), ddy(i.view));
                clip( texcol.a*_Color.a - _Cutoff );
                if (_IwLeaf > 0.5)
                {
                #ifdef LOD_FADE_CROSSFADE
                    clip(unity_LODFade.x > 0 ? unity_LODFade.x - i.uv.z : unity_LODFade.x + i.uv.z);     // as in IwFoliage.shader
                #endif
                    n *= rsqrt(max(dot(n, n), 1e-30));
                    float fv = dot(n, i.view) * rsqrt(max(dot(i.view, i.view), 1e-20));                  // the camera looks along -z from 0
                    clip(abs(fv) - 0.11 * (1 - IwSolid(i.uv.x)));                                        // a card seen from its edge is not in the picture
                    i.nz.xyz = fv > 0 ? -n : n;                                                          // the face, turned to the eye
                }
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    // ---------------------------------------------------------------- Unity's own, unchanged
    SubShader
    {
        Tags { "RenderType"="TreeBark" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "Lighting.cginc"
            #include "UnityBuiltin3xTreeLibrary.cginc"
            struct v2f {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            v2f vert( appdata_full v ) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TreeVertBark(v);

                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy;
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            fixed4 frag( v2f i ) : SV_Target {
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    SubShader
    {
        Tags { "RenderType"="TreeLeaf" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "Lighting.cginc"
            #include "UnityBuiltin3xTreeLibrary.cginc"
            struct v2f {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            v2f vert( appdata_full v ) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TreeVertLeaf(v);

                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy;
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            uniform sampler2D _MainTex;
            uniform fixed _Cutoff;
            fixed4 frag( v2f i ) : SV_Target {
                half alpha = tex2D(_MainTex, i.uv).a;

                clip (alpha - _Cutoff);
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    SubShader
    {
        Tags { "RenderType"="TreeOpaque" "DisableBatching"="True" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "TerrainEngine.cginc"
            struct v2f {
                float4 pos : SV_POSITION;
                float4 nz : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            struct appdata {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                fixed4 color : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            v2f vert( appdata v ) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TerrainAnimateTree(v.vertex, v.color.w);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            fixed4 frag(v2f i) : SV_Target {
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    SubShader
    {
        Tags { "RenderType"="TreeTransparentCutout" "DisableBatching"="True" }
        Pass
        {
            Cull Back
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "TerrainEngine.cginc"

            struct v2f {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            struct appdata {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                fixed4 color : COLOR;
                float4 texcoord : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            v2f vert( appdata v ) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TerrainAnimateTree(v.vertex, v.color.w);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy;
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            uniform sampler2D _MainTex;
            uniform fixed _Cutoff;
            fixed4 frag(v2f i) : SV_Target {
                half alpha = tex2D(_MainTex, i.uv).a;

                clip (alpha - _Cutoff);
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
        Pass
        {
            Cull Front
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "TerrainEngine.cginc"

            struct v2f {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            struct appdata {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                fixed4 color : COLOR;
                float4 texcoord : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            v2f vert( appdata v ) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TerrainAnimateTree(v.vertex, v.color.w);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy;
                o.nz.xyz = -COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            uniform sampler2D _MainTex;
            uniform fixed _Cutoff;
            fixed4 frag(v2f i) : SV_Target {
                fixed4 texcol = tex2D( _MainTex, i.uv );
                clip( texcol.a - _Cutoff );
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    SubShader
    {
        Tags { "RenderType"="TreeBillboard" }
        Pass
        {
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "TerrainEngine.cginc"
            struct v2f {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            v2f vert (appdata_tree_billboard v) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                TerrainBillboardTree(v.vertex, v.texcoord1.xy, v.texcoord.y);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv.x = v.texcoord.x;
                o.uv.y = v.texcoord.y > 0;
                o.nz.xyz = float3(0,0,1);
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            uniform sampler2D _MainTex;
            fixed4 frag(v2f i) : SV_Target {
                fixed4 texcol = tex2D( _MainTex, i.uv );
                clip( texcol.a - 0.001 );
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    SubShader
    {
        Tags { "RenderType"="GrassBillboard" }
        Pass
        {
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "TerrainEngine.cginc"

            struct v2f {
                float4 pos : SV_POSITION;
                fixed4 color : COLOR;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert (appdata_full v) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                WavingGrassBillboardVert (v);
                o.color = v.color;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy;
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            uniform sampler2D _MainTex;
            uniform fixed _Cutoff;
            fixed4 frag(v2f i) : SV_Target {
                fixed4 texcol = tex2D( _MainTex, i.uv );
                fixed alpha = texcol.a * i.color.a;
                clip( alpha - _Cutoff );
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }

    SubShader
    {
        Tags { "RenderType"="Grass" }
        Pass
        {
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "TerrainEngine.cginc"
            struct v2f {
                float4 pos : SV_POSITION;
                fixed4 color : COLOR;
                float2 uv : TEXCOORD0;
                float4 nz : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            v2f vert (appdata_full v) {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                WavingGrassVert (v);
                o.color = v.color;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord;
                o.nz.xyz = COMPUTE_VIEW_NORMAL;
                o.nz.w = COMPUTE_DEPTH_01;
                return o;
            }
            uniform sampler2D _MainTex;
            uniform fixed _Cutoff;
            fixed4 frag(v2f i) : SV_Target {
                fixed4 texcol = tex2D( _MainTex, i.uv );
                fixed alpha = texcol.a * i.color.a;
                clip( alpha - _Cutoff );
                return EncodeDepthNormal (i.nz.w, i.nz.xyz);
            }
            ENDCG
        }
    }
    Fallback Off
}
