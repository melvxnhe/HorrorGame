// FtfLookExtras.cs  -  types shared by FtfRecipeLook, FtfLookPreset and FtfLookCamera:
//  - FtfLayers       : per-layer debug switches (an "off" layer removes only that layer; pass A's row resampling stays, see FtfRecipeLook.OnRenderImage)
//  - FtfDeathSettings: parameters of the death/jumpscare stack (§4.2 last row, §5, §10.5). Visual only.
// The death stack and the menu noise layers are FtfLook's own designs; the report names them but gives no maths.
using System;
using UnityEngine;

/// <summary>Debug switches for individual look layers. ANDed with the preset; never changes preset values.</summary>
[Flags]
public enum FtfLayers
{
    None          = 0,
    Bleed         = 1 << 0,   // pass B (skipped -> exact copy of the 8-bit RT)
    Grain         = 1 << 1,   // VHS grain amount -> 0
    Jitter        = 1 << 2,   // alternate-row jitter -> 0 px
    Tears         = 1 << 3,   // stretch bands -> none
    CornerCA      = 1 << 4,   // pass 3 skipped
    Gain          = 1 << 5,   // brightness -> x1.0 (gamma still applies)
    BlurHole      = 1 << 6,   // pass 4 skipped
    Dream         = 1 << 7,   // pass 5 skipped (state dream only; the death stack has its own switch)
    TapeNoise     = 1 << 8,   // menu noise layers (Menu preset only)
    LineNoise     = 1 << 9,
    SignalNoise   = 1 << 10,
    FloatingLines = 1 << 11,
    All           = ~0
}

/// <summary>Death / jumpscare stack (§4.2 last row): grain -> VHS -> ghost -> anomaly -> focus -> dream 1.0
/// -> 382 x 576 tracking-noise pass -> gain x2.0. Own implementation, values chosen to read like figure 6.</summary>
[Serializable]
public class FtfDeathSettings
{
    [Tooltip("Dark-weighted film grain on the camera image, before the VHS stage.")]
    public bool filmGrain = true;
    [Range(0f, 0.5f)] public float filmGrainAmount = 0.12f;

    [Tooltip("Depth-masked red ghost of near objects (needs the camera depth texture).")]
    public bool ghost = true;
    [Range(0f, 3f)] public float ghostAmount = 0.9f;
    [Tooltip("Ghost displacement in UV (fraction of the screen).")]
    [Range(0f, 0.1f)] public float ghostOffset = 0.08f;
    public Color ghostTint = new Color(1f, 0.12f, 0.05f, 1f);
    [Tooltip("Eye depth (m) up to which an object counts as fully near (ghosted).")]
    public float ghostNear = 1.0f;
    [Tooltip("Eye depth (m) at which the near mask has faded to zero. Keep it below the room's walls/floor/ceiling distance:\n" +
             "the ghost is meant for a figure close to the camera, not for the room (fig 6: red haze only beside the figure).")]
    public float ghostFar = 1.7f;

    [Tooltip("Depth-masked horizontal wobble of near objects.")]
    public bool anomaly = true;
    [Range(0f, 0.05f)] public float anomalyAmount = 0.01f;
    public float anomalyNear = 1.0f;
    public float anomalyFar = 1.7f;

    [Tooltip("Radial zoom blur, sharp centre.")]
    public bool focus = true;
    [Range(0f, 0.5f)] public float focusAmount = 0.08f;
    [Tooltip("Radius of the sharp centre in screen heights.")]
    [Range(0f, 1f)] public float focusRadius = 0.12f;

    [Tooltip("Dream warp at this strength (report: 1.0).")]
    public bool dream = true;
    public float dreamStrength = 1f;

    [Tooltip("Low-resolution tape pass: downsample to lowResSize, stretch back with tracking noise.")]
    public bool lowResVhs = true;
    public Vector2Int lowResSize = new Vector2Int(382, 576);
    [Tooltip("Chroma columns across the screen (coarse chroma grid).")]
    public float chromaColumns = 96f;
    [Range(0f, 2f)] public float trackingNoise = 1f;
    [Range(0f, 2f)] public float trackingBand = 1f;

    [Tooltip("Gain while the death stack is on (report: x2.0, the Scene 1 Dark gain).")]
    public float gain = 2f;

    public bool NeedsDepth => ghost || anomaly;
}
