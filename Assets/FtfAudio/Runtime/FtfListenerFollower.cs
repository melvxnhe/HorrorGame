// FtfListenerFollower.cs  -  the ONE AudioListener follows the active rig (S§10.2). Lives on the listener object, which is never
// reparented. Runs after FtfHeadBob has written the bob ([DefaultExecutionOrder(1000)]) and copies the world pose of
// FtfRigSwitcher.Active every LateUpdate, in Start, and inside RigChanged (the event can fire in FtfRigSwitcher.Start before this
// component subscribed). When the copied position jumps by more than 0.5 m in one frame it raises ListenerTeleported (moving
// Doppler sources zero their Doppler for two frames, S§14 R6). Logs `rig` and `teleport` marks to FtfAudioEventLog.
using System;
using UnityEngine;

[DisallowMultipleComponent]
[DefaultExecutionOrder(1000)]
[RequireComponent(typeof(AudioListener))]
public class FtfListenerFollower : MonoBehaviour
{
    [Tooltip("The switcher whose Active rig the listener copies.")]
    public FtfRigSwitcher switcher;

    /// <summary>Raised when the copied position jumped more than FtfAudioMath.TeleportMeters in one frame (static: sources subscribe once).</summary>
    public static event Action ListenerTeleported;
    /// <summary>Instance form of the same event.</summary>
    public event Action Teleported;

    public static FtfListenerFollower Current { get; private set; }
    public Vector3 Position { get { return transform.position; } }
    public string RigName { get; private set; }
    public int TeleportCount { get; private set; }
    bool havePos; Vector3 lastPos;

    void OnEnable()
    {
        Current = this;
        FtfAudioEventLog.ListenerPosition = () => transform.position;
        if (switcher != null) switcher.RigChanged += OnRigChanged;
    }

    void OnDisable()
    {
        if (switcher != null) switcher.RigChanged -= OnRigChanged;
        if (Current == this) { Current = null; FtfAudioEventLog.ListenerPosition = null; }
    }

    void Start() { Copy(); }
    void LateUpdate() { Copy(); }

    bool logListener;

    void OnRigChanged(FtfViewpointRig prev, FtfViewpointRig next)
    {
        Copy();
        // A-RIG (S§11.3): a "rig" row at the new camera's position, then a "listener" row with the listener's position on the next copy.
        FtfAudioEventLog.Log("rig", next != null ? next.rigName : "none", 0f, 1f, next != null ? next.transform.position : (Vector3?)null, "", "", "swap");
        logListener = true;
    }

    void Copy()
    {
        var rig = switcher != null ? switcher.Active : null;
        if (rig == null) return;
        var t = rig.transform;
        Vector3 p = t.position;
        RigName = rig.rigName;
        if (havePos && FtfAudioMath.JumpExceeds(p.x - lastPos.x, p.y - lastPos.y, p.z - lastPos.z, FtfAudioMath.TeleportMeters))
        {
            TeleportCount++;
            FtfAudioEventLog.Mark("teleport", (p - lastPos).magnitude.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture) + " m to " + RigName);
            if (ListenerTeleported != null) ListenerTeleported();
            if (Teleported != null) Teleported();
        }
        transform.SetPositionAndRotation(p, t.rotation);
        lastPos = p; havePos = true;
        if (logListener) { logListener = false; FtfAudioEventLog.Log("listener", RigName, 0f, 1f, transform.position, "", "", "after swap"); }
    }
}
