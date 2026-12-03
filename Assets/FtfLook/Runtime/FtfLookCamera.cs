// FtfLookCamera.cs  -  small helper on a look camera.
//  - applies a preset (asset or built-in Episode 1 state) to FtfRecipeLook
//  - enables/disables the PPv2 Post-process Layer to match the preset (the menu camera has no PPv2, §4.2, §10.5 step 5)
//    and keeps "Directly to Camera Target" off on it (§10.5 step 2)
//  - owns the AO and bloom debug toggles and forwards the per-layer and death toggles of FtfRecipeLook.
// AO/bloom toggles: while both are on, the volume renders its shared profile untouched. When one is switched off, the
// volume gets a private, unsaved copy of its profile (PPv2's PostProcessVolume.profile) with that effect disabled; the
// profile asset is never modified. Works in play mode and in edit mode (batch captures).
// The volume is found automatically when not assigned: the highest-priority global PostProcessVolume on a layer in the
// Post-process Layer's volume mask (the same volumes PPv2 itself would blend for this camera).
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
    [Tooltip("Volume whose AO and bloom the debug toggles switch. Empty = the highest-priority global volume on the layer's volume mask.")]
    public PostProcessVolume postVolume;
#endif

    [Header("Debug toggles (PPv2)")]
    [Tooltip("Master switch for the PPv2 layer; ANDed with the preset's usesPostProcessing.")]
    [SerializeField] bool postProcessing = true;
    [SerializeField] bool ambientOcclusion = true;
    [SerializeField] bool bloom = true;

#if FTF_HAS_PPV2
    PostProcessProfile ownCopy;          // private profile copy, only while a toggle is off
    PostProcessProfile copiedFrom;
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

    void OnDisable()
    {
#if FTF_HAS_PPV2
        ReleaseCopy();
#endif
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

#if FTF_HAS_PPV2
    /// <summary>The volume the toggles act on (assigned, or found on the layer's volume mask).</summary>
    public PostProcessVolume ResolveVolume()
    {
        if (postVolume != null) return postVolume;
        if (postLayer == null) return null;
        // A miss is cached: FindObjectsByType is not run again for one second (call ResetVolumeSearch() after adding a volume).
        if (Time.realtimeSinceStartup < nextVolumeSearch) return null;
        int mask = postLayer.volumeLayer.value;
        PostProcessVolume best = null;
        foreach (var v in FindObjectsByType<PostProcessVolume>(FindObjectsSortMode.None))
        {
            if (!v.isActiveAndEnabled || !v.isGlobal || (mask & (1 << v.gameObject.layer)) == 0) continue;
            if (best == null || v.priority > best.priority) best = v;
        }
        postVolume = best;
        if (best == null) nextVolumeSearch = Time.realtimeSinceStartup + 1f;
        return best;
    }

    float nextVolumeSearch;
    /// <summary>Forget a cached "no volume found" so the next ResolveVolume() searches again.</summary>
    public void ResetVolumeSearch() { nextVolumeSearch = 0f; }

    void ReleaseCopy()
    {
        if (ownCopy == null) return;
        if (postVolume != null && postVolume.HasInstantiatedProfile()) postVolume.profile = null;   // back to sharedProfile
        foreach (var s in ownCopy.settings) if (s != null) DestroyImmediate(s);
        DestroyImmediate(ownCopy);
        ownCopy = null; copiedFrom = null;
    }
#endif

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
        var vol = ResolveVolume();
        if (vol == null || vol.sharedProfile == null) return;
        if (ambientOcclusion && bloom) { ReleaseCopy(); return; }                 // shared profile, untouched
        if (ownCopy == null || copiedFrom != vol.sharedProfile)
        {
            ReleaseCopy();
            ownCopy = ScriptableObject.CreateInstance<PostProcessProfile>();
            ownCopy.name = vol.sharedProfile.name + " (FtfLookCamera toggles)";
            ownCopy.hideFlags = HideFlags.HideAndDontSave;
            foreach (var s in vol.sharedProfile.settings)
            {
                var c = Instantiate(s); c.hideFlags = HideFlags.HideAndDontSave; c.name = s.name;
                ownCopy.settings.Add(c);
            }
            copiedFrom = vol.sharedProfile;
            vol.profile = ownCopy;
        }
        AmbientOcclusion ao; Bloom bl; AmbientOcclusion aoSrc; Bloom blSrc;
        if (ownCopy.TryGetSettings(out ao) && vol.sharedProfile.TryGetSettings(out aoSrc)) ao.enabled.Override(aoSrc.enabled.value && ambientOcclusion);
        if (ownCopy.TryGetSettings(out bl) && vol.sharedProfile.TryGetSettings(out blSrc)) bl.enabled.Override(blSrc.enabled.value && bloom);
#endif
    }
}
