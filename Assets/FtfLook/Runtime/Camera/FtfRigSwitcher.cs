// FtfRigSwitcher.cs  -  keeps exactly ONE FtfViewpointRig active and switches between them behind a black fade (§4.2, §8.2, §10.4):
// fade to black 1 s (linear alpha), hold 0.5 s, swap the active rig, fade in 1 s. FadeInFromBlack(3) is the scene-start fade
// (§8.2). One rig = one camera GameObject with its own effect components; the others are SetActive(false) (§10.4 [C]).
// Why one camera per rig and not one shared look camera: the original does it (§10.4 [C]), each rig then carries its own
// Post-process Layer / FtfRecipeLook state with no re-parenting or per-switch reconfiguration, and the prefab is the unit of
// reuse. Checked against the code: no concrete problem (per-camera RenderTextures are created lazily by FtfRecipeLook, the PPv2
// layer is per camera, only one camera is enabled at a time so there is no extra render cost). The only cost is the first
// frame of a rig after a swap (RT allocation), which happens under the black hold.
// Time: UNSCALED by default (a paused game, Time.timeScale = 0, must still finish its fade); useUnscaledTime = false uses Time.deltaTime.
// A frame hitch is clamped to maxFrameDelta so a scene-load frame cannot skip the 3 s fade-in.
// Swap moment: at the END of the 0.5 s hold (t = 1.5 s of the 2.5 s sequence), in the tick that reaches it, as the report orders it
// ("fade out, hold, swap, fade in"); the new rig's first rendered frame therefore has alpha ~ 1 - dt.
// Re-entrant SwitchTo / FadeInFromBlack calls during a running sequence are ignored (return false).
using System;
using System.Collections.Generic;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfRigSwitcher : MonoBehaviour
{
    [Tooltip("All rigs. Index = switch index. They must not be children of this object's deactivated parents.")]
    public List<FtfViewpointRig> rigs = new List<FtfViewpointRig>();
    [Tooltip("Rig active at start (index into rigs); -1 = none (keep what the scene has).")]
    public int startIndex = 0;
    [Tooltip("Fade drawing component; created on this object if empty.")]
    public FtfScreenFade fade;
    [Header("§8.2 / §10.4 timing")]
    public float fadeOut = 1f, hold = 0.5f, fadeIn = 1f, sceneStartFade = 3f;
    public bool useUnscaledTime = true;
    [Tooltip("Largest delta time one frame may add (guards against load hitches).")]
    public float maxFrameDelta = 0.1f;

    readonly FtfFadeSequencer seq = new FtfFadeSequencer();
    FtfViewpointRig active, pending;
    bool inited;

    public FtfViewpointRig Active { get { return active; } }
    public bool IsSwitching { get { return seq.Busy; } }
    public float FadeAlpha { get { return seq.Alpha; } }
    public FtfFadeSequencer.Phase Phase { get { return seq.Current; } }
    /// <summary>The rig a running switch will swap to at the end of the hold (null when none). Read-only: lets a listener act while the screen is
    /// already black (the audio package applies the menu snapshot at the start of the hold).</summary>
    public FtfViewpointRig Pending { get { return pending; } }
    /// <summary>Raised when a rig has become active (previous, next); previous may be null.</summary>
    public event Action<FtfViewpointRig, FtfViewpointRig> RigChanged;

    public int IndexOf(FtfViewpointRig rig) { return rigs.IndexOf(rig); }

    /// <summary>Makes `start` (or rigs[startIndex]) the only active rig. Called from Start; also callable in edit mode.</summary>
    public void Initialize()
    {
        if (fade == null) { fade = GetComponent<FtfScreenFade>(); if (fade == null) fade = gameObject.AddComponent<FtfScreenFade>(); }
        inited = true;
        FtfViewpointRig first = startIndex >= 0 && startIndex < rigs.Count ? rigs[startIndex] : null;
        foreach (var r in rigs) if (r != null && r != first && r.gameObject.activeSelf) r.gameObject.SetActive(false);
        if (first != null) Swap(first);
    }

    void Start() { if (!inited) Initialize(); }

    /// <summary>Fade out, hold, swap, fade in. False (nothing happens) if busy, rig is null, or it is already active.</summary>
    public bool SwitchTo(FtfViewpointRig rig)
    {
        if (!inited) Initialize();
        if (rig == null || rig == active || seq.Busy) return false;
        pending = rig;
        return seq.BeginSwitch(fadeOut, hold, fadeIn) && Push();
    }

    public bool SwitchTo(int index)
    {
        return index >= 0 && index < rigs.Count && SwitchTo(rigs[index]);
    }

    /// <summary>Instant swap, no fade (capture tool, edit mode). Cancels any running sequence.</summary>
    public void SwitchImmediate(FtfViewpointRig rig)
    {
        if (!inited) Initialize();
        seq.Cancel(); pending = null; Push();
        if (rig != null) Swap(rig);
    }

    public void SwitchImmediate(int index) { if (index >= 0 && index < rigs.Count) SwitchImmediate(rigs[index]); }

    /// <summary>Scene start: black at once, linear to clear over `seconds` (default sceneStartFade = 3 s, §8.2).</summary>
    public bool FadeInFromBlack(float seconds = -1f)
    {
        if (!inited) Initialize();
        if (seq.Busy) return false;
        bool ok = seq.BeginFadeInFromBlack(seconds < 0f ? sceneStartFade : seconds);
        Push();
        return ok;
    }

    /// <summary>Advances the sequence by dt seconds. Update calls it; edit-mode checks call it directly with a fixed dt.</summary>
    public void Tick(float dt)
    {
        if (!inited) Initialize();
        bool swap;
        seq.Tick(dt, out swap);
        if (swap && pending != null) { var p = pending; pending = null; Swap(p); }
        Push();
    }

    bool Push() { if (fade != null) fade.Alpha = seq.Alpha; return true; }

    void Swap(FtfViewpointRig next)
    {
        var prev = active;
        if (prev == next && next != null && next.gameObject.activeSelf) { return; }
        if (prev != null && prev != next) prev.gameObject.SetActive(false);
        active = next;
        if (next != null)
        {
            bool wasActive = next.gameObject.activeSelf;
            next.gameObject.SetActive(true);
            if (wasActive || !Application.isPlaying) next.Activate();    // OnEnable already ran Activate when it was inactive (play mode)
        }
        if (RigChanged != null) RigChanged(prev, next);
    }

    void Update()
    {
        float dt = useUnscaledTime ? Time.unscaledDeltaTime : Time.deltaTime;
        Tick(Mathf.Min(dt, maxFrameDelta));
    }
}
