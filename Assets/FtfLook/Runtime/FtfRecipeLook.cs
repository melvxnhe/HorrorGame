// FtfRecipeLook.cs  -  Built-in render pipeline driver for Hidden/FtfRecipe/Look.
// Put it on the camera BELOW a Post-process Layer in the inspector (PPv2 Bloom + Scalable AO run first via command
// buffers, as in Episode 1; "Directly to Camera Target" must be off on that layer).
// Order per camera state (Ep1 itch v1.1.2): VHS-A -> 8-bit point RT -> VHS-B -> [BlurHole] -> [corner CA] -> [Dream] -> gain.
// Original code for the research recipe (report Appendix A, §10.1 route B, §10.5).
// Revised after review: shader is a serialized reference (Shader.Find returns null in player builds for an
// unreferenced Hidden shader), presets cover every Episode 1 camera state and no longer fight manual edits,
// no C# 7 local function, clamp addressing pinned on every source.
//
// FtfLook additions (all listed in DECISIONS.md; the report's maths and pass order are unchanged):
//  - preset assets (FtfLookPreset / FtfLookSettings), Apply(...), CaptureSettings()
//  - per-layer debug switches (debugLayers, FtfLayers); an "off" layer removes only that layer (the row resampling of pass A stays)
//  - fixed clock for reproducible captures (useFixedClock / fixedFrame / fixedTime, StepFixedClock)
//  - menu-only noise layers: extra pass between the 8-bit RT of pass A and pass B (Hidden/FtfRecipe/Extras pass 0)
//  - death/jumpscare stack (DeathActive), visual only
using UnityEngine;

[RequireComponent(typeof(Camera))]
[ImageEffectAllowedInSceneView]
[ExecuteAlways]
public class FtfRecipeLook : MonoBehaviour
{
    // Episode 1 camera states. "Custom" leaves every field as set in the inspector.
    /// <summary>Player brightness option (Phase C, DECISIONS C-2): multiplies the gain of every camera, 0.8-1.5 in the game's
    /// Options, default 1 = the §4.1 gains unchanged. A multiplier keeps true blacks and the bleed / grain maths (§10.12).</summary>
    public static float UserBrightness = 1f;
    /// <summary>Player option "Reduce screen effects" (Phase C, DECISIONS C-4, photosensitivity): when true, stretch tears and the
    /// menu tape / line / signal / floating-line noise are off on every camera. Bleed, grain, jitter and gain stay (§4.1).</summary>
    public static bool ReduceScreenEffects;

    public enum CameraState { WalkingLit, WalkingDark, SeatedLit, SeatedDarkNoGain, DrowsyBedLit, DrowsyBedDark, AwakeBed, Menu, Custom }

    [Tooltip("Assign Hidden/FtfRecipe/Look. Reset() fills it in the editor.")]
    [SerializeField] Shader shader;
    [Tooltip("Assign Hidden/FtfRecipe/Extras (menu noise + death stack). Reset() fills it in the editor.")]
    [SerializeField] Shader extrasShader;

    [Header("Camera state preset (Episode 1 values); choose Custom to edit freely")]
    public CameraState state = CameraState.WalkingLit;

    [Header("VHS")]
    [Range(0, 0.1f)] public float grain = 0.016f;           // Ep1: 0.016 gameplay, 0.020 lit-scene walking, 0.033 menu
    public int noiseLines = 240;                             // grain grid rows per screen height
    [Range(0, 2)] public float jitterPx = 0.5f;               // alternate-row shimmer amplitude (px)
    public bool tears = true;                                // thin 5-8 row repeated-line bands
    [Range(0, 6)] public float bleedPx = 2.0f;                // tap spacing in screen px (Ep1 2.0, menu 2.5)
    public bool scaleBleedWithResolution = false;            // false = pixel-fixed like the original
    [Header("Grade")]
    public float brightness = 1.3f;                          // Ep1: 1.3 lit, 2.0 dark scene, 1.36 menu, 1.0 = none
    [Range(0.5f, 2f)] public float gamma = 1f;                // optional player gamma after the gain (Ep1: none = 1)
    [Header("Seated / bed extras")]
    public bool cornerCA = false; public float caOffset = 0.005f, caSize = 0.8f, caSmooth = 0.26f;
    public bool blurHole = false; public float blurStride = 16f, blurRadius = 0.32f, blurSpot = 1.48f, blurAlpha = 1f, blurInside = 0.39f;
    public bool dreamWarp = false; public float dream = 1.5f;

    [Header("Menu-only noise layers (FtfLook design, §4.1 row 8; inside the VHS stage, before the bleed)")]
    public bool tapeNoise = false;     [Range(0, 2)] public float tapeNoiseAmount = 1f;
    public bool lineNoise = false;     [Range(0, 2)] public float lineNoiseAmount = 1f;
    public bool signalNoise = false;   [Range(0, 2)] public float signalNoiseAmount = 1f;
    public bool floatingLines = false; [Range(0, 2)] public float floatingLinesAmount = 1f;
    [Tooltip("Read by FtfLookCamera: enables the PPv2 layer (AO + bloom). Off for the menu camera (§4.2).")]
    public bool usesPostProcessing = true;

    [Header("Death / jumpscare stack (visual only)")]
    [SerializeField] bool deathActive = false;
    public FtfDeathSettings death = new FtfDeathSettings();

    [Header("Debug")]
    [Tooltip("Layers switched off here are skipped (or set to their identity value) without touching the preset.")]
    public FtfLayers debugLayers = FtfLayers.All;
    [Tooltip("Reproducible captures: use fixedFrame / fixedTime instead of Time.frameCount / Time.time.")]
    public bool useFixedClock = false;
    public int fixedFrame = 0;
    public float fixedTime = 0f;

    Material mat, xmat;
    RenderTexture rtA;                                       // the 8-bit, point-filtered intermediate (texPass12 equivalent)
    RenderTexture rtN;                                       // same format, menu noise added (only while a noise layer is on)
    bool addedDepthMode;                                     // we switched DepthTextureMode.Depth on (death stack)
    static readonly float[] TearProb = { 0.88f, 0.06f, 0.02f };
    static readonly int idFrame = Shader.PropertyToID("_FtfFrame"), idJit = Shader.PropertyToID("_FtfJitterPx"),
        idGrain = Shader.PropertyToID("_FtfGrain"), idLines = Shader.PropertyToID("_FtfNoiseLines"),
        idBleed = Shader.PropertyToID("_FtfBleed"), idBright = Shader.PropertyToID("_FtfBrightness"),
        idGamma = Shader.PropertyToID("_FtfGamma"), idTime = Shader.PropertyToID("_FtfTime");
    static readonly int[] idTear = { Shader.PropertyToID("_FtfTear0"), Shader.PropertyToID("_FtfTear1"), Shader.PropertyToID("_FtfTear2") };
    static readonly int idCAOffset = Shader.PropertyToID("_FtfCAOffset"), idCASize = Shader.PropertyToID("_FtfCASize"),
        idCASmooth = Shader.PropertyToID("_FtfCASmooth"), idBlurStride = Shader.PropertyToID("_FtfBlurStride"),
        idBlurRadius = Shader.PropertyToID("_FtfBlurRadius"), idBlurSpot = Shader.PropertyToID("_FtfBlurSpot"),
        idBlurAlpha = Shader.PropertyToID("_FtfBlurAlpha"), idBlurInside = Shader.PropertyToID("_FtfBlurInside"),
        idDream = Shader.PropertyToID("_FtfDream");
    static readonly int idTape = Shader.PropertyToID("_FtfTapeNoise"), idLine = Shader.PropertyToID("_FtfLineNoise"),
        idSignal = Shader.PropertyToID("_FtfSignalNoise"), idFloat = Shader.PropertyToID("_FtfFloatLines"),
        idDepthTex = Shader.PropertyToID("_FtfDepthTex"), idDeathGrain = Shader.PropertyToID("_FtfDeathGrain"),
        idGhostTint = Shader.PropertyToID("_FtfGhostTint"), idGhostAmount = Shader.PropertyToID("_FtfGhostAmount"),
        idGhostOffset = Shader.PropertyToID("_FtfGhostOffset"), idGhostDepth = Shader.PropertyToID("_FtfGhostDepth"),
        idAnomalyAmount = Shader.PropertyToID("_FtfAnomalyAmount"), idAnomalyDepth = Shader.PropertyToID("_FtfAnomalyDepth"),
        idFocusAmount = Shader.PropertyToID("_FtfFocusAmount"), idFocusRadius = Shader.PropertyToID("_FtfFocusRadius"),
        idLowRes = Shader.PropertyToID("_FtfLowRes"), idChromaCols = Shader.PropertyToID("_FtfChromaColumns"),
        idTrackNoise = Shader.PropertyToID("_FtfTrackNoise"), idTrackBand = Shader.PropertyToID("_FtfTrackBand");

    // Pass indices of Hidden/FtfRecipe/Look and Hidden/FtfRecipe/Extras.
    const int PassVhsA = 0, PassVhsB = 1, PassGain = 2, PassCornerCA = 3, PassBlurHole = 4, PassDream = 5;
    const int XPassMenuNoise = 0, XPassDeathGrain = 1, XPassDepth = 2, XPassGhost = 3, XPassAnomaly = 4,
        XPassFocus = 5, XPassLowDown = 6, XPassLowUp = 7;

    void Reset()                                                       // editor-time convenience only
    {
        shader = Shader.Find("Hidden/FtfRecipe/Look");
        extrasShader = Shader.Find("Hidden/FtfRecipe/Extras");
    }

    void OnValidate() { ApplyPreset(); UpdateDepthRequest(isActiveAndEnabled); }

    // ------------------------------------------------------------------ presets

    /// <summary>Applies the built-in values of <see cref="state"/> (report behaviour; Custom = no change).</summary>
    public void ApplyPreset()
    {
        if (state == CameraState.Custom) return;
        var s = CaptureSettings();
        s.ApplyState(state);
        Apply(s);
    }

    /// <summary>Sets <see cref="state"/> and applies its built-in values.</summary>
    public void ApplyState(CameraState newState) { state = newState; ApplyPreset(); }

    /// <summary>Copies a preset asset into this component. Sets state = Custom so the inspector does not
    /// overwrite the asset's values; the asset is remembered in <see cref="LastPreset"/>.</summary>
    public void Apply(FtfLookPreset preset)
    {
        if (preset == null) return;
        Apply(preset.settings);
        state = CameraState.Custom;
        LastPreset = preset;
    }

    /// <summary>The last preset asset passed to Apply(FtfLookPreset), or null.</summary>
    public FtfLookPreset LastPreset { get; private set; }

    /// <summary>Copies every tunable from s (does not change <see cref="state"/>).</summary>
    public void Apply(FtfLookSettings s)
    {
        if (s == null) return;
        grain = s.grain; noiseLines = s.noiseLines; jitterPx = s.jitterPx; tears = s.tears; bleedPx = s.bleedPx;
        scaleBleedWithResolution = s.scaleBleedWithResolution; brightness = s.brightness; gamma = s.gamma;
        cornerCA = s.cornerCA; caOffset = s.caOffset; caSize = s.caSize; caSmooth = s.caSmooth;
        blurHole = s.blurHole; blurStride = s.blurStride; blurRadius = s.blurRadius; blurSpot = s.blurSpot;
        blurAlpha = s.blurAlpha; blurInside = s.blurInside; dreamWarp = s.dreamWarp; dream = s.dream;
        tapeNoise = s.tapeNoise; tapeNoiseAmount = s.tapeNoiseAmount; lineNoise = s.lineNoise; lineNoiseAmount = s.lineNoiseAmount;
        signalNoise = s.signalNoise; signalNoiseAmount = s.signalNoiseAmount;
        floatingLines = s.floatingLines; floatingLinesAmount = s.floatingLinesAmount;
        usesPostProcessing = s.usesPostProcessing;
    }

    /// <summary>The current tunables as a new FtfLookSettings (e.g. to save a tuned Custom look as an asset).</summary>
    public FtfLookSettings CaptureSettings()
    {
        return new FtfLookSettings
        {
            grain = grain, noiseLines = noiseLines, jitterPx = jitterPx, tears = tears, bleedPx = bleedPx,
            scaleBleedWithResolution = scaleBleedWithResolution, brightness = brightness, gamma = gamma,
            cornerCA = cornerCA, caOffset = caOffset, caSize = caSize, caSmooth = caSmooth,
            blurHole = blurHole, blurStride = blurStride, blurRadius = blurRadius, blurSpot = blurSpot,
            blurAlpha = blurAlpha, blurInside = blurInside, dreamWarp = dreamWarp, dream = dream,
            tapeNoise = tapeNoise, tapeNoiseAmount = tapeNoiseAmount, lineNoise = lineNoise, lineNoiseAmount = lineNoiseAmount,
            signalNoise = signalNoise, signalNoiseAmount = signalNoiseAmount,
            floatingLines = floatingLines, floatingLinesAmount = floatingLinesAmount,
            usesPostProcessing = usesPostProcessing,
        };
    }

    // ------------------------------------------------------------------ debug layers, clock, death

    public bool IsLayerOn(FtfLayers layer) { return (debugLayers & layer) == layer; }
    public void SetLayer(FtfLayers layer, bool on) { debugLayers = on ? (debugLayers | layer) : (debugLayers & ~layer); }
    public void ToggleLayer(FtfLayers layer) { SetLayer(layer, !IsLayerOn(layer)); }

    /// <summary>Frame index driving grain, jitter, tears and noise (fixedFrame when useFixedClock).</summary>
    public int CurrentFrame { get { return useFixedClock ? fixedFrame : Time.frameCount; } }
    /// <summary>Time (s) driving the dream warp and the animated extras (fixedTime when useFixedClock).</summary>
    public float CurrentTime { get { return useFixedClock ? fixedTime : Time.time; } }

    /// <summary>Freezes the clock at (frame, time) for reproducible captures.</summary>
    public void SetFixedClock(int frame, float time) { useFixedClock = true; fixedFrame = frame; fixedTime = time; }
    /// <summary>Advances the fixed clock (switches it on if needed) by n frames of frameTime seconds.</summary>
    public void StepFixedClock(int frames = 1, float frameTime = 1f / 60f)
    {
        if (!useFixedClock) SetFixedClock(Time.frameCount, Time.time);
        fixedFrame += frames; fixedTime += frames * frameTime;
    }

    /// <summary>Death/jumpscare stack on/off (all its layers at once). Visual only.</summary>
    public bool DeathActive
    {
        get { return deathActive; }
        set { deathActive = value; UpdateDepthRequest(isActiveAndEnabled); }
    }
    public void SetDeath(bool on) { DeathActive = on; }
    public void ToggleDeath() { DeathActive = !deathActive; }

    // The ghost and anomaly passes need _CameraDepthTexture: request it only while they run, and only clear the
    // flag again if we were the one who set it (PPv2's AO also ORs Depth into the camera every frame).
    void UpdateDepthRequest(bool alive)
    {
        var cam = GetComponent<Camera>();
        if (cam == null) return;
        bool want = alive && deathActive && death != null && death.NeedsDepth;
        if (want && (cam.depthTextureMode & DepthTextureMode.Depth) == 0)
        {
            cam.depthTextureMode |= DepthTextureMode.Depth; addedDepthMode = true;
        }
        else if (!want && addedDepthMode)
        {
            cam.depthTextureMode &= ~DepthTextureMode.Depth; addedDepthMode = false;
        }
    }

    void OnEnable() { UpdateDepthRequest(true); }

    void OnPreCull()                                        // set before this camera renders (only ever adds the flag)
    {
        if (deathActive && death != null && death.NeedsDepth) UpdateDepthRequest(true);
    }

    void OnDisable()
    {
        UpdateDepthRequest(false);
        if (rtA) { rtA.Release(); DestroyImmediate(rtA); }
        if (rtN) { rtN.Release(); DestroyImmediate(rtN); }
        if (mat) DestroyImmediate(mat);
        if (xmat) DestroyImmediate(xmat);
    }

    // ------------------------------------------------------------------ report code (unchanged maths)

    static float H01(int a, int b)
    {
        unchecked
        {
            uint x = (uint)(a * 73856093 ^ b * 19349663);
            x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16;
            return (x >> 8) / 16777216f;
        }
    }

    void SetTears(int frame, int h)
    {
        bool on = tears && IsLayerOn(FtfLayers.Tears) && !ReduceScreenEffects;
        for (int j = 0; j < 3; j++)
        {
            Vector4 t = Vector4.zero;
            if (on && H01(frame, 7919 * (j + 1)) < TearProb[j])
            {
                int len = 5 + (int)(H01(frame, 31 + j) * 4f);                // 5..8 rows
                int r0 = (int)(H01(frame, 57 + j) * (h - len));
                int drop = (int)(H01(frame, 97 + j) * 5f);                    // repeat a row 0..4 below the band
                t = new Vector4(r0, len, Mathf.Max(r0 - drop, 0), 1);
            }
            mat.SetVector(idTear[j], t);
        }
    }

    RenderTexture Temp(int w, int h, RenderTextureFormat fmt)
    {
        // raw storage of gamma-encoded values; clamp addressing (the dream warp samples outside [0,1])
        var rt = RenderTexture.GetTemporary(w, h, 0, fmt, RenderTextureReadWrite.Linear);
        rt.filterMode = FilterMode.Bilinear; rt.wrapMode = TextureWrapMode.Clamp;
        return rt;
    }

    RenderTexture Step(RenderTexture cur, Material m, int pass, int w, int h, RenderTextureFormat fmt)
    {
        var nxt = Temp(w, h, fmt);
        Graphics.Blit(cur, nxt, m, pass);
        RenderTexture.ReleaseTemporary(cur);
        return nxt;
    }

    // 8-bit, point-filtered, clamped, raw (no sRGB conversion): what pass B must read (§3 step 12).
    static void EnsurePointRT(ref RenderTexture rt, int w, int h)
    {
        if (rt && rt.width == w && rt.height == h) return;
        if (rt) { rt.Release(); DestroyImmediate(rt); }
        rt = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
        rt.hideFlags = HideFlags.HideAndDontSave;
        rt.filterMode = FilterMode.Point; rt.wrapMode = TextureWrapMode.Clamp;
        rt.Create();
    }

    // Format of the intermediates after pass B. The report uses src.format; Unity's optional R11G11B10 HDR mode
    // would quantise the gamma-encoded values more coarsely than 8 bits, so that one case is replaced by FP16
    // (the Episode 1 camera format).
    static RenderTextureFormat ChainFormat(RenderTextureFormat srcFormat)
    {
        if (srcFormat == RenderTextureFormat.RGB111110Float && SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBHalf))
            return RenderTextureFormat.ARGBHalf;
        return srcFormat;
    }

    float NoiseAmount(bool on, FtfLayers layer, float amount) { return on && IsLayerOn(layer) ? Mathf.Max(amount, 0f) : 0f; }

    bool warnedLookShader, warnedExtrasShader;   // one log per component instance, not per frame

    void OnRenderImage(RenderTexture src, RenderTexture dst)
    {
        if (shader == null || !shader.isSupported)
        {
            if (!warnedLookShader)
            {
                warnedLookShader = true;
                Debug.LogError("FtfRecipeLook on '" + name + "': look shader " + (shader == null ? "is not assigned (assign 'Hidden/FtfRecipe/Look' to the Shader field)" : "'" + shader.name + "' is not supported on this GPU/API") +
                               "; the look is OFF and the picture is passed through unchanged.", this);
            }
            Graphics.Blit(src, dst); return;
        }
        if (!mat) mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        int w = src.width, h = src.height, frame = CurrentFrame;
        float time = CurrentTime;
        EnsurePointRT(ref rtA, w, h);
        RenderTextureFormat fmt = ChainFormat(src.format);

        // Extras (own shader): menu noise and death stack. Skipped silently if the shader is missing.
        bool extrasOk = extrasShader != null && extrasShader.isSupported;
        bool rse = ReduceScreenEffects;
        float tape = NoiseAmount(tapeNoise && !rse, FtfLayers.TapeNoise, tapeNoiseAmount);
        float line = NoiseAmount(lineNoise && !rse, FtfLayers.LineNoise, lineNoiseAmount);
        float signal = NoiseAmount(signalNoise && !rse, FtfLayers.SignalNoise, signalNoiseAmount);
        float floatL = NoiseAmount(floatingLines && !rse, FtfLayers.FloatingLines, floatingLinesAmount);
        bool extrasWanted = tape > 0f || line > 0f || signal > 0f || floatL > 0f || (deathActive && death != null);
        if (extrasWanted && !extrasOk && !warnedExtrasShader)
        {
            warnedExtrasShader = true;
            Debug.LogWarning("FtfRecipeLook on '" + name + "': extras shader " + (extrasShader == null ? "is not assigned (assign 'Hidden/FtfRecipe/Extras' to the Extras Shader field)" : "'" + extrasShader.name + "' is not supported") +
                             "; menu noise and the death stack are disabled.", this);
        }
        bool noiseOn = extrasOk && (tape > 0f || line > 0f || signal > 0f || floatL > 0f);
        bool deathOn = extrasOk && deathActive && death != null;
        if ((noiseOn || deathOn) && !xmat) xmat = new Material(extrasShader) { hideFlags = HideFlags.HideAndDontSave };

        float bleed = scaleBleedWithResolution ? bleedPx * h / 1080f : bleedPx;
        float gain = (deathOn ? death.gain : brightness) * Mathf.Clamp(UserBrightness, 0.5f, 2f);
        mat.SetFloat(idFrame, frame);
        // per-frame value with the same arcsine distribution as the original's sin(13000*t)
        mat.SetFloat(idJit, IsLayerOn(FtfLayers.Jitter) ? jitterPx * Mathf.Sin(6.2831853f * H01(frame, 1)) : 0f);
        mat.SetFloat(idGrain, IsLayerOn(FtfLayers.Grain) ? grain : 0f); mat.SetFloat(idLines, noiseLines); mat.SetFloat(idBleed, bleed);
        mat.SetFloat(idBright, IsLayerOn(FtfLayers.Gain) ? gain : 1f); mat.SetFloat(idGamma, gamma); mat.SetFloat(idTime, time);
        mat.SetFloat(idCAOffset, caOffset); mat.SetFloat(idCASize, caSize); mat.SetFloat(idCASmooth, caSmooth);
        mat.SetFloat(idBlurStride, blurStride); mat.SetFloat(idBlurRadius, blurRadius); mat.SetFloat(idBlurSpot, blurSpot);
        mat.SetFloat(idBlurAlpha, blurAlpha); mat.SetFloat(idBlurInside, blurInside); mat.SetFloat(idDream, dream);
        SetTears(frame, h);
        if (xmat)
        {
            xmat.SetFloat(idFrame, frame); xmat.SetFloat(idTime, time);
            xmat.SetFloat(idTape, tape); xmat.SetFloat(idLine, line); xmat.SetFloat(idSignal, signal); xmat.SetFloat(idFloat, floatL);
            if (deathOn) SetDeathUniforms();
        }

        src.filterMode = FilterMode.Bilinear;                   // 2-row average at the snapped row boundary
        src.wrapMode = TextureWrapMode.Clamp;                   // the top row is read at v = 1.0 exactly

        // Death stack, part 1: depth (blitted FROM src so it is aligned with the chain) and the pre-VHS grain.
        RenderTexture depthRT = null, vhsIn = src, preGrain = null;
        if (deathOn && death.NeedsDepth)
        {
            var dfmt = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.RHalf) ? RenderTextureFormat.RHalf : RenderTextureFormat.ARGBHalf;
            depthRT = Temp(w, h, dfmt);
            Graphics.Blit(src, depthRT, xmat, XPassDepth);
            xmat.SetTexture(idDepthTex, depthRT);
        }
        if (deathOn && death.filmGrain)
        {
            preGrain = Temp(w, h, fmt);
            Graphics.Blit(src, preGrain, xmat, XPassDeathGrain);
            vhsIn = preGrain;
        }

        Graphics.Blit(vhsIn, rtA, mat, PassVhsA);                // VHS-A -> 8-bit point RT (clamp + quantise here)
        if (preGrain) RenderTexture.ReleaseTemporary(preGrain);

        RenderTexture vhsB = rtA;
        if (noiseOn)                                             // menu noise inside the VHS stage, before the bleed
        {
            EnsurePointRT(ref rtN, w, h);
            Graphics.Blit(rtA, rtN, xmat, XPassMenuNoise);
            vhsB = rtN;
        }

        RenderTexture cur = Temp(w, h, fmt);
        if (IsLayerOn(FtfLayers.Bleed)) Graphics.Blit(vhsB, cur, mat, PassVhsB);   // VHS-B bleed (reads the point-filtered RT)
        else Graphics.Blit(vhsB, cur);                           // bleed off: exact copy (point source, texel centres)
        if (blurHole && IsLayerOn(FtfLayers.BlurHole)) cur = Step(cur, mat, PassBlurHole, w, h, fmt);
        if (cornerCA && IsLayerOn(FtfLayers.CornerCA)) cur = Step(cur, mat, PassCornerCA, w, h, fmt);
        if (dreamWarp && IsLayerOn(FtfLayers.Dream)) cur = Step(cur, mat, PassDream, w, h, fmt);

        if (deathOn) cur = DeathStack(cur, w, h, fmt);           // death stack, part 2 (after VHS, before the gain)

        Graphics.Blit(cur, dst, mat, PassGain);                  // brightness gain (+ optional gamma), last
        RenderTexture.ReleaseTemporary(cur);
        if (depthRT) RenderTexture.ReleaseTemporary(depthRT);
    }

    // ------------------------------------------------------------------ death stack (FtfLook design)

    void SetDeathUniforms()
    {
        var d = death;
        xmat.SetFloat(idDeathGrain, d.filmGrainAmount);
        xmat.SetColor(idGhostTint, d.ghostTint); xmat.SetFloat(idGhostAmount, d.ghostAmount);
        xmat.SetFloat(idGhostOffset, d.ghostOffset);
        xmat.SetVector(idGhostDepth, new Vector4(Mathf.Max(d.ghostNear, 0f), Mathf.Max(d.ghostFar, d.ghostNear + 0.01f), 0, 0));
        xmat.SetFloat(idAnomalyAmount, d.anomalyAmount);
        xmat.SetVector(idAnomalyDepth, new Vector4(Mathf.Max(d.anomalyNear, 0f), Mathf.Max(d.anomalyFar, d.anomalyNear + 0.01f), 0, 0));
        xmat.SetFloat(idFocusAmount, d.focusAmount); xmat.SetFloat(idFocusRadius, d.focusRadius);
        int lw = Mathf.Max(d.lowResSize.x, 1), lh = Mathf.Max(d.lowResSize.y, 1);
        xmat.SetVector(idLowRes, new Vector4(lw, lh, 1f / lw, 1f / lh));
        xmat.SetFloat(idChromaCols, d.chromaColumns); xmat.SetFloat(idTrackNoise, d.trackingNoise); xmat.SetFloat(idTrackBand, d.trackingBand);
    }

    // VHS -> ghost -> anomaly -> focus -> dream 1.0 -> 382 x 576 tracking pass (§4.2 last row, fig 28).
    RenderTexture DeathStack(RenderTexture cur, int w, int h, RenderTextureFormat fmt)
    {
        var d = death;
        if (d.ghost) cur = Step(cur, xmat, XPassGhost, w, h, fmt);
        if (d.anomaly) cur = Step(cur, xmat, XPassAnomaly, w, h, fmt);
        if (d.focus) cur = Step(cur, xmat, XPassFocus, w, h, fmt);
        if (d.dream)
        {
            mat.SetFloat(idDream, d.dreamStrength);               // Graphics.Blit draws immediately, so this is safe
            cur = Step(cur, mat, PassDream, w, h, fmt);
            mat.SetFloat(idDream, dream);
        }
        if (d.lowResVhs)
        {
            var low = Temp(Mathf.Max(d.lowResSize.x, 1), Mathf.Max(d.lowResSize.y, 1), fmt);
            Graphics.Blit(cur, low, xmat, XPassLowDown);
            RenderTexture.ReleaseTemporary(cur);
            cur = Temp(w, h, fmt);
            Graphics.Blit(low, cur, xmat, XPassLowUp);           // bilinear stretch back to the screen
            RenderTexture.ReleaseTemporary(low);
        }
        return cur;
    }
}
