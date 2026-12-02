// FtfRecipeCommon.hlsl  -  pipeline-independent maths of the "Fears to Fathom"-style VHS look (recipe.md, section 4).
// Original code written for the research recipe. Constants: transposed-YIQ basis and bleed taps extracted from the
// Episode 1 (itch v1.1.2) shaders by emulation (evidence/frames/analysis/recipe/tap_weights.csv). No asset code copied.
// Numerically validated against the emulated original by recipe_vhs.py / validate_recipe.py (same maths in numpy).
#ifndef FTF_RECIPE_COMMON_INCLUDED
#define FTF_RECIPE_COMMON_INCLUDED

// Rows: Y' (the channel treated as luma), I', Q'.  NOTE: this is the NTSC matrix TRANSPOSED, as in the original.
static const float3x3 FTF_RGB2YIQ = float3x3(
    0.2989,  0.5959,  0.2115,
    0.5870, -0.2744, -0.5229,
    0.1140, -0.3216,  0.3114);
// Exact inverse of the matrix above.
static const float3x3 FTF_YIQ2RGB = float3x3(
    1.000196,  1.000073,  0.999989,
    0.955984, -0.271989, -1.106017,
    0.621137, -0.647014,  1.702974);
// Adding g to Y' is the same as adding g * FTF_GRAIN_TINT to RGB (warm, yellowish grain).
static const float3 FTF_GRAIN_TINT = float3(1.000196, 0.955984, 0.621137);

// 22 one-sided taps; tap k sits (k + 0.5) * bleed pixels to the LEFT of the output pixel. Unit DC gain.
static const float FTF_LUMA_W[22] = {
    0.15869, 0.48605, 0.33810, 0.15869, 0.01121, -0.06666, -0.07528, -0.04335, -0.00587, 0.01512, 0.01671,
    0.00850, 0.00116, -0.00083, 0.00061, 0.00171, 0.00077, -0.00116, -0.00222, -0.00173, -0.00051, 0.00030 };
static const float FTF_CHROMA_W[22] = {
    0.10098, 0.09722, 0.09259, 0.08723, 0.08129, 0.07494, 0.06833, 0.06164, 0.05500, 0.04855, 0.04239,
    0.03661, 0.03128, 0.02645, 0.02211, 0.01829, 0.01496, 0.01211, 0.00969, 0.00768, 0.00601, 0.00466 };

// PCG3D integer hash (Jarzynski & Olano 2020, public). Needs shader model 3.5+ (uint ops).
uint3 FtfPcg3d(uint3 v)
{
    v = v * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> 16u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    return v;
}
float FtfHash01(uint3 p) { return (float)(FtfPcg3d(p).x >> 8) * (1.0 / 16777216.0); }

// Tear bands are chosen on the CPU once per frame (see the C# script): x = first row, y = row count,
// z = source row that the band repeats, w = 1 if active. Rows are counted from the bottom (v = 0).
float FtfTearRow(float row, float4 t0, float4 t1, float4 t2)
{
    if (t0.w > 0.5 && row >= t0.x && row < t0.x + t0.y) row = t0.z;
    if (t1.w > 0.5 && row >= t1.x && row < t1.x + t1.y) row = t1.z;
    if (t2.w > 0.5 && row >= t2.x && row < t2.x + t2.y) row = t2.z;
    return row;
}

// Pass A geometry: returns the UV to read the camera image at, and (out) the grain cell coordinates' UV.
// screen = (width, height). jitterPx = per-frame signed value in [-jitter, +jitter] pixels.
float2 FtfPassAUV(float2 uv, float2 screen, float jitterPx, float4 t0, float4 t1, float4 t2)
{
    float row = floor(uv.y * screen.y);
    row = FtfTearRow(row, t0, t1, t2);
    float v = (row + 1.0) / screen.y;                 // ceil(v*H)/H: read on the row boundary -> 2-row average (bilinear)
    float u = uv.x;
    if (fmod(row, 2.0) > 0.5) u += jitterPx / screen.x; // every other line: half-pixel horizontal shimmer
    return float2(u, v);
}

// Brighten-only grain on a (noiseLines x noiseLines*aspect) screen grid, new pattern every frame.
float3 FtfGrain(float2 uvA, float2 screen, float noiseLines, float amount, uint frame)
{
    float nl = min(noiseLines, screen.y);
    float nx = nl * screen.x / screen.y;
    uint2 cell = uint2((uint)max(floor(uvA.x * nx), 0.0), (uint)max(floor(uvA.y * nl), 0.0));
    float h = FtfHash01(uint3(cell, frame));
    return amount * h * h * h * FTF_GRAIN_TINT;
}

#endif
