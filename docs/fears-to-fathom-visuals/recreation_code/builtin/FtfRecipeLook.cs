// FtfRecipeLook.cs  -  Built-in render pipeline driver for Hidden/FtfRecipe/Look.
// Put it on the camera BELOW a Post-process Layer in the inspector (PPv2 Bloom + Scalable AO run first via command
// buffers, as in Episode 1; "Directly to Camera Target" must be off on that layer).
// Order per camera state (Ep1 itch v1.1.2): VHS-A -> 8-bit point RT -> VHS-B -> [BlurHole] -> [corner CA] -> [Dream] -> gain.
// Original code for the research recipe. Not compiled here (no Unity available).
// Revised after review: shader is a serialized reference (Shader.Find returns null in player builds for an
// unreferenced Hidden shader), presets cover every Episode 1 camera state and no longer fight manual edits,
// no C# 7 local function, clamp addressing pinned on every source.
using UnityEngine;

[RequireComponent(typeof(Camera))]
[ImageEffectAllowedInSceneView]
public class FtfRecipeLook : MonoBehaviour
{
    // Episode 1 camera states. "Custom" leaves every field as set in the inspector.
    public enum CameraState { WalkingLit, WalkingDark, SeatedLit, SeatedDarkNoGain, DrowsyBedLit, DrowsyBedDark, AwakeBed, Menu, Custom }

    [Tooltip("Assign Hidden/FtfRecipe/Look. Reset() fills it in the editor.")]
    [SerializeField] Shader shader;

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

    Material mat;
    RenderTexture rtA;                                       // the 8-bit, point-filtered intermediate (texPass12 equivalent)
    static readonly float[] TearProb = { 0.88f, 0.06f, 0.02f };
    static readonly int idFrame = Shader.PropertyToID("_FtfFrame"), idJit = Shader.PropertyToID("_FtfJitterPx"),
        idGrain = Shader.PropertyToID("_FtfGrain"), idLines = Shader.PropertyToID("_FtfNoiseLines"),
        idBleed = Shader.PropertyToID("_FtfBleed"), idBright = Shader.PropertyToID("_FtfBrightness"),
        idGamma = Shader.PropertyToID("_FtfGamma"), idTime = Shader.PropertyToID("_FtfTime");
    static readonly int[] idTear = { Shader.PropertyToID("_FtfTear0"), Shader.PropertyToID("_FtfTear1"), Shader.PropertyToID("_FtfTear2") };

    void Reset() { shader = Shader.Find("Hidden/FtfRecipe/Look"); }   // editor-time convenience only

    void OnValidate() { ApplyPreset(); }

    public void ApplyPreset()
    {
        if (state == CameraState.Custom) return;
        grain = 0.016f; bleedPx = 2f; brightness = 1.3f; jitterPx = 0.5f; tears = true; gamma = 1f;
        cornerCA = false; blurHole = false; dreamWarp = false; caSize = 0.8f; dream = 1.5f;
        switch (state)
        {
            case CameraState.WalkingLit:       grain = 0.020f; break;
            case CameraState.WalkingDark:      brightness = 2f; break;
            case CameraState.SeatedLit:        cornerCA = true; break;
            case CameraState.SeatedDarkNoGain: cornerCA = true; brightness = 1f; break;            // Ep1 night sofa/desk: no gain
            case CameraState.DrowsyBedLit:     cornerCA = true; blurHole = true; dreamWarp = true; caSize = 0.658f; break;
            case CameraState.DrowsyBedDark:    cornerCA = true; blurHole = true; dreamWarp = true; caSize = 0.658f; brightness = 2f; break;
            case CameraState.AwakeBed:         break;                                              // bed view with the extras off
            case CameraState.Menu:             grain = 0.033f; bleedPx = 2.5f; brightness = 1.36f; break;
        }
    }

    void OnDisable()
    {
        if (rtA) { rtA.Release(); DestroyImmediate(rtA); }
        if (mat) DestroyImmediate(mat);
    }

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
        for (int j = 0; j < 3; j++)
        {
            Vector4 t = Vector4.zero;
            if (tears && H01(frame, 7919 * (j + 1)) < TearProb[j])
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

    RenderTexture Step(RenderTexture cur, int pass, int w, int h, RenderTextureFormat fmt)
    {
        var nxt = Temp(w, h, fmt);
        Graphics.Blit(cur, nxt, mat, pass);
        RenderTexture.ReleaseTemporary(cur);
        return nxt;
    }

    void OnRenderImage(RenderTexture src, RenderTexture dst)
    {
        if (shader == null || !shader.isSupported) { Graphics.Blit(src, dst); return; }
        if (!mat) mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        int w = src.width, h = src.height, frame = Time.frameCount;
        if (!rtA || rtA.width != w || rtA.height != h)
        {
            if (rtA) { rtA.Release(); DestroyImmediate(rtA); }
            rtA = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            rtA.filterMode = FilterMode.Point; rtA.wrapMode = TextureWrapMode.Clamp;
            rtA.Create();
        }
        float bleed = scaleBleedWithResolution ? bleedPx * h / 1080f : bleedPx;
        mat.SetFloat(idFrame, frame);
        // per-frame value with the same arcsine distribution as the original's sin(13000*t)
        mat.SetFloat(idJit, jitterPx * Mathf.Sin(6.2831853f * H01(frame, 1)));
        mat.SetFloat(idGrain, grain); mat.SetFloat(idLines, noiseLines); mat.SetFloat(idBleed, bleed);
        mat.SetFloat(idBright, brightness); mat.SetFloat(idGamma, gamma); mat.SetFloat(idTime, Time.time);
        mat.SetFloat("_FtfCAOffset", caOffset); mat.SetFloat("_FtfCASize", caSize); mat.SetFloat("_FtfCASmooth", caSmooth);
        mat.SetFloat("_FtfBlurStride", blurStride); mat.SetFloat("_FtfBlurRadius", blurRadius); mat.SetFloat("_FtfBlurSpot", blurSpot);
        mat.SetFloat("_FtfBlurAlpha", blurAlpha); mat.SetFloat("_FtfBlurInside", blurInside); mat.SetFloat("_FtfDream", dream);
        SetTears(frame, h);

        src.filterMode = FilterMode.Bilinear;                   // 2-row average at the snapped row boundary
        src.wrapMode = TextureWrapMode.Clamp;                   // the top row is read at v = 1.0 exactly
        Graphics.Blit(src, rtA, mat, 0);                         // VHS-A -> 8-bit point RT (clamp + quantise here)

        RenderTexture cur = Temp(w, h, src.format);
        Graphics.Blit(rtA, cur, mat, 1);                         // VHS-B bleed (reads the point-filtered rtA)
        if (blurHole)  cur = Step(cur, 4, w, h, src.format);
        if (cornerCA)  cur = Step(cur, 3, w, h, src.format);
        if (dreamWarp) cur = Step(cur, 5, w, h, src.format);
        Graphics.Blit(cur, dst, mat, 2);                         // brightness gain (+ optional gamma), last
        RenderTexture.ReleaseTemporary(cur);
    }
}
