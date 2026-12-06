// FtfMicTrigger.cs  -  the one-shot microphone trigger of S§8.3: Arm(), Disarm(), a gate (`Gate` delegate and/or the serialized `requireOpenMic`), UnityEvent
// onTriggered. It fires once on the first FtfMicInput.LoudPeak while armed and the gate is open, then disarms (Ep 1 one-shot per armed event, M§3).
// The logic is FtfMicTriggerCore (pure, unit-tested by Tools/unity/tests/mic). No gameplay gate exists in the Look Lab: S§8.4 exercises it in the unit checks only.
using System;
using UnityEngine;
using UnityEngine.Events;

[DisallowMultipleComponent]
public class FtfMicTrigger : MonoBehaviour
{
    public FtfMicInput mic;
    [Tooltip("Arm in OnEnable.")]
    public bool armOnEnable = false;
    [Tooltip("Serialized gate: fire only while the mic is Recording (an injected peak on a closed mic is then ignored).")]
    public bool requireOpenMic = false;
    public UnityEvent onTriggered = new UnityEvent();

    readonly FtfMicTriggerCore core = new FtfMicTriggerCore();
    FtfMicInput subscribed;

    /// <summary>Code gate (null = open); combined with `requireOpenMic`.</summary>
    public Func<bool> Gate;
    public bool Armed { get { return core.Armed; } }
    public int Fired { get { return core.Fired; } }

    public void Arm() { core.Arm(); }
    public void Disarm() { core.Disarm(); }

    void Awake() { core.Gate = GateOpen; }
    bool GateOpen() { return (!requireOpenMic || (mic != null && mic.State == FtfMicState.Recording)) && (Gate == null || Gate()); }

    void OnEnable()
    {
        if (mic == null) mic = FtfMicInput.Current;
        if (mic != null) { mic.LoudPeak += OnLoudPeak; subscribed = mic; }
        if (armOnEnable) core.Arm();
    }

    void OnDisable() { if (subscribed != null) subscribed.LoudPeak -= OnLoudPeak; subscribed = null; }

    void OnLoudPeak(float peakDbfs)
    {
        if (!core.OnLoudPeak(peakDbfs)) return;
        FtfAudioEventLog.Mark("mic", "trigger fired at " + peakDbfs.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " dBFS (disarmed)");
        onTriggered.Invoke();
    }
}
