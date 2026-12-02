// FtfBuiltinBlit.cginc  -  full-screen blit vertex stage shared by the FtfLook Built-in shaders.
// Replaces UnityCG's vert_img / v2f_img for one reason: v2f_img carries the UV as half2. Under Unity 6's
// "Unified" shader precision model (and on mobile Vulkan/Metal) half becomes min16float, which is too coarse for
// per-row maths (row snap, tear bands, 240-row grain grid) at 1080p and above. Here the UV is a full float2.
// The vertex maths is the same as vert_img (UnityObjectToClipPos, texcoord passed through unchanged).
#ifndef FTF_BUILTIN_BLIT_INCLUDED
#define FTF_BUILTIN_BLIT_INCLUDED

#include "UnityCG.cginc"

struct v2f_ftf
{
    float4 pos : SV_POSITION;
    float2 uv  : TEXCOORD0;
    UNITY_VERTEX_OUTPUT_STEREO
};

v2f_ftf vert_ftf(appdata_img v)
{
    v2f_ftf o;
    UNITY_SETUP_INSTANCE_ID(v);
    UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    o.pos = UnityObjectToClipPos(v.vertex);
    o.uv = v.texcoord.xy;
    return o;
}

#endif
