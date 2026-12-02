// FtfLookCamera.cs  -  small helper on a look camera.
//  - applies a preset (asset or built-in Episode 1 state) to FtfRecipeLook
//  - enables/disables the PPv2 Post-process Layer to match the preset (the menu camera has no PPv2, §4.2, §10.5 step 5)
//    and keeps "Directly to Camera Target" off on it (§10.5 step 2)
//  - owns the AO and bloom debug toggles (switches the effects in the runtime copy of the volume's profile; the
//    profile asset itself is never modified) and forwards the per-layer and death toggles of FtfRecipeLook.
// Runs in play mode (volume toggles need a runtime profile copy). In edit mode call SyncNow() explicitly.
// The PPv2 parts compile only when com.unity.postprocessing is installed (FTF_HAS_PPV2, set by FtfLook.asmdef).
using UnityEngine;
#if FTF_HAS_PPV2
using UnityEngine.Rendering.PostProcessing;
#endif

[RequireComponent(typeof(Camera))]
[DisallowMultipleComponent]
public class FtfLookCamera : MonoBehaviour
{
    [Tooltip("The look driver on this camera (filled from this GameObject if empty).")]
    public FtfRecipeLook look;
    [Tooltip("Optional preset asset applied in OnEnable.")]
    public FtfLookPreset startPreset;

#if FTF_HAS_PPV2
    [Tooltip("Post-process Layer of this camera (filled from this GameObject if empty).")]
    public PostProcessLayer postLayer;
    [Tooltip("Volume whose AO and bloom the debug toggles switch (usually the global FtfPostVolume).")]
    public PostProcessVolume postVolume;
#endif

    [Header("Debug toggles (PPv2)")]
    [Tooltip("Master switch for the PPv2 layer; ANDed with the preset's usesPostProcessing.")]
    [SerializeField] bool postProcessing = true;
    [SerializeField] bool ambientOcclusion = true;
    [SerializeField] bool bloom = true;

#if FTF_HAS_PPV2
    PostProcessProfile runtimeProfile;
    bool profileAoOriginal, profileBloomOriginal, haveAo, haveBloom;
    int appliedAo = -1, appliedBloom = -1;
#endif

    public bool PostProcessingEnabled { get { return postProcessing; } set { postProcessing = value; SyncNow(); } }
    public bool AmbientOcclusionEnabled { get { return ambientOcclusion; } set { ambientOcclusion = value; SyncNow(); } }
    public bool BloomEnabled { get { return bloom; } set { bloom = value; SyncNow(); } }

    /// <summary>True when the PPv2 layer is wanted for the current preset and the master toggle is on.</summary>
    public bool PostProcessingWanted { get { return postProcessing && (look == null || look.usesPostProcessing); } }

    void Reset()
    {
        look = GetComponent<FtfRecipeLook>();
#if FTF_HAS_PPV2
        postLayer = GetComponent<PostProcessLayer>();
#endif
    }

    void OnEnable()
    {
        if (look == null) look = GetComponent<FtfRecipeLook>();
#if FTF_HAS_PPV2
        if (postLayer == null) postLayer = GetComponent<PostProcessLayer>();
#endif
        if (startPreset != null && look != null) look.Apply(startPreset);
        SyncNow();
    }

    void LateUpdate() { SyncNow(); }

    // ------------------------------------------------------------------ presets

    public void Apply(FtfLookPreset preset) { if (look != null) look.Apply(preset); SyncNow(); }
    public void Apply(FtfLookSettings settings) { if (look != null) look.Apply(settings); SyncNow(); }
    public void ApplyState(FtfRecipeLook.CameraState state) { if (look != null) look.ApplyState(state); SyncNow(); }

    // ------------------------------------------------------------------ forwarded toggles

    public void SetLayer(FtfLayers layer, bool on) { if (look != null) look.SetLayer(layer, on); }
    public bool IsLayerOn(FtfLayers layer) { return look != null && look.IsLayerOn(layer); }
    public void ToggleLayer(FtfLayers layer) { if (look != null) look.ToggleLayer(layer); }
    public void SetDeath(bool on) { if (look != null) look.DeathActive = on; }
    public void ToggleDeath() { if (look != null) look.ToggleDeath(); }

    // ------------------------------------------------------------------ PPv2 sync

    /// <summary>Pushes the preset's PPv2 flag and the AO/bloom toggles to the layer and the volume.</summary>
    public void SyncNow()
    {
#if FTF_HAS_PPV2
        if (postLayer != null)
        {
            bool want = PostProcessingWanted;
            if (postLayer.enabled != want) postLayer.enabled = want;
            if (postLayer.finalBlitToCameraTarget) postLayer.finalBlitToCameraTarget = false;   // §10.5 step 2
        }
        if (!Application.isPlaying || postVolume == null) return;
        if (runtimeProfile == null)
        {
            runtimeProfile = postVolume.profile;      // PPv2 makes a private copy of sharedProfile on first access
            AmbientOcclusion ao; Bloom bl;
            haveAo = runtimeProfile.TryGetSettings(out ao);
            if (haveAo) profileAoOriginal = ao.enabled.value;
            haveBloom = runtimeProfile.TryGetSettings(out bl);
            if (haveBloom) profileBloomOriginal = bl.enabled.value;
        }
        int aoNow = ambientOcclusion ? 1 : 0, bloomNow = bloom ? 1 : 0;
        if (haveAo && aoNow != appliedAo)
        {
            AmbientOcclusion ao;
            if (runtimeProfile.TryGetSettings(out ao)) ao.enabled.Override(profileAoOriginal && ambientOcclusion);
            appliedAo = aoNow;
        }
        if (haveBloom && bloomNow != appliedBloom)
        {
            Bloom bl;
            if (runtimeProfile.TryGetSettings(out bl)) bl.enabled.Override(profileBloomOriginal && bloom);
            appliedBloom = bloomNow;
        }
#endif
    }
}
