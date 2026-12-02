// FtfLookPreset.cs  -  preset asset for FtfRecipeLook + the built-in Episode 1 camera-state table (§4.2, §10.5).
// FtfLookSettings holds every tunable of FtfRecipeLook (field names and defaults are the report's FtfRecipeLook
// fields, plus FtfLook's menu-noise layers and the "uses PPv2" flag). FtfLookPreset is the ScriptableObject that
// stores one FtfLookSettings. FtfLookSettings.ApplyState() is the report's ApplyPreset() switch, verbatim.
using System;
using UnityEngine;

[Serializable]
public class FtfLookSettings
{
    [Header("VHS")]
    [Range(0, 0.1f)] public float grain = 0.016f;           // Ep1: 0.016 gameplay, 0.020 lit-scene walking, 0.033 menu
    public int noiseLines = 240;                             // grain grid rows per screen height
    [Range(0, 2)] public float jitterPx = 0.5f;               // alternate-row shimmer amplitude (px)
    public bool tears = true;                                // thin 5-8 row repeated-line bands
    [Range(0, 6)] public float bleedPx = 2.0f;                // tap spacing in screen px (Ep1 2.0, menu 2.5)
    public bool scaleBleedWithResolution = false;            // false = pixel-fixed like the original (§10.7)
    [Header("Grade")]
    public float brightness = 1.3f;                          // Ep1: 1.3 lit, 2.0 dark scene, 1.36 menu, 1.0 = none
    [Range(0.5f, 2f)] public float gamma = 1f;                // optional player gamma after the gain (Ep1: none = 1)
    [Header("Seated / bed extras")]
    public bool cornerCA = false; public float caOffset = 0.005f, caSize = 0.8f, caSmooth = 0.26f;
    public bool blurHole = false; public float blurStride = 16f, blurRadius = 0.32f, blurSpot = 1.48f, blurAlpha = 1f, blurInside = 0.39f;
    public bool dreamWarp = false; public float dream = 1.5f;
    [Header("Menu-only noise layers (FtfLook design, §4.1 row 8)")]
    public bool tapeNoise = false;     [Range(0, 2)] public float tapeNoiseAmount = 1f;
    public bool lineNoise = false;     [Range(0, 2)] public float lineNoiseAmount = 1f;
    public bool signalNoise = false;   [Range(0, 2)] public float signalNoiseAmount = 1f;
    public bool floatingLines = false; [Range(0, 2)] public float floatingLinesAmount = 1f;
    [Header("Post Processing v2 (AO + bloom); off for the menu camera, §4.2 / §10.5 step 5")]
    public bool usesPostProcessing = true;

    public FtfLookSettings Clone() { return (FtfLookSettings)MemberwiseClone(); }

    /// <summary>The report's ApplyPreset() body (Appendix A, FtfRecipeLook.cs), values unchanged, plus FtfLook's
    /// menu-noise switches and the PPv2 flag. Like the original it only touches the fields it names; CA offset and
    /// smoothing, the blur parameters, noise lines, bleed scaling and the noise amounts keep their current values.</summary>
    public void ApplyState(FtfRecipeLook.CameraState state)
    {
        if (state == FtfRecipeLook.CameraState.Custom) return;
        grain = 0.016f; bleedPx = 2f; brightness = 1.3f; jitterPx = 0.5f; tears = true; gamma = 1f;
        cornerCA = false; blurHole = false; dreamWarp = false; caSize = 0.8f; dream = 1.5f;
        switch (state)
        {
            case FtfRecipeLook.CameraState.WalkingLit:       grain = 0.020f; break;
            case FtfRecipeLook.CameraState.WalkingDark:      brightness = 2f; break;
            case FtfRecipeLook.CameraState.SeatedLit:        cornerCA = true; break;
            case FtfRecipeLook.CameraState.SeatedDarkNoGain: cornerCA = true; brightness = 1f; break;            // Ep1 night sofa/desk: no gain
            case FtfRecipeLook.CameraState.DrowsyBedLit:     cornerCA = true; blurHole = true; dreamWarp = true; caSize = 0.658f; break;
            case FtfRecipeLook.CameraState.DrowsyBedDark:    cornerCA = true; blurHole = true; dreamWarp = true; caSize = 0.658f; brightness = 2f; break;
            case FtfRecipeLook.CameraState.AwakeBed:         break;                                              // bed view with the extras off
            case FtfRecipeLook.CameraState.Menu:             grain = 0.033f; bleedPx = 2.5f; brightness = 1.36f; break;
        }
        // FtfLook additions: menu noise layers and "no PPv2" only for the menu camera (§4.2 "Main menu", §10.5).
        bool menu = state == FtfRecipeLook.CameraState.Menu;
        tapeNoise = lineNoise = signalNoise = floatingLines = menu;
        usesPostProcessing = !menu;
    }

    /// <summary>Complete built-in values for a camera state: field defaults + ApplyState.</summary>
    public static FtfLookSettings ForState(FtfRecipeLook.CameraState state)
    {
        var s = new FtfLookSettings();
        s.ApplyState(state);
        return s;
    }
}

[CreateAssetMenu(menuName = "FtfLook/Look Preset", fileName = "FtfLookPreset")]
public class FtfLookPreset : ScriptableObject
{
    [Tooltip("The Episode 1 camera state these values came from (information only; Custom = hand-made).")]
    public FtfRecipeLook.CameraState sourceState = FtfRecipeLook.CameraState.Custom;
    public FtfLookSettings settings = new FtfLookSettings();

    /// <summary>The eight Episode 1 camera states that have built-in values (everything except Custom).</summary>
    public static readonly FtfRecipeLook.CameraState[] BuiltInStates =
    {
        FtfRecipeLook.CameraState.WalkingLit, FtfRecipeLook.CameraState.WalkingDark,
        FtfRecipeLook.CameraState.SeatedLit, FtfRecipeLook.CameraState.SeatedDarkNoGain,
        FtfRecipeLook.CameraState.DrowsyBedLit, FtfRecipeLook.CameraState.DrowsyBedDark,
        FtfRecipeLook.CameraState.AwakeBed, FtfRecipeLook.CameraState.Menu,
    };

    /// <summary>Built-in values for one state (a new object every call).</summary>
    public static FtfLookSettings BuiltInSettings(FtfRecipeLook.CameraState state)
    {
        return FtfLookSettings.ForState(state);
    }

    /// <summary>A new, unsaved preset holding the built-in values of a state (for the preset generator:
    /// AssetDatabase.CreateAsset(FtfLookPreset.CreateBuiltIn(s), path)).</summary>
    public static FtfLookPreset CreateBuiltIn(FtfRecipeLook.CameraState state)
    {
        var p = CreateInstance<FtfLookPreset>();
        p.name = "FtfLook_" + state;
        p.sourceState = state;
        p.settings = FtfLookSettings.ForState(state);
        return p;
    }
}
