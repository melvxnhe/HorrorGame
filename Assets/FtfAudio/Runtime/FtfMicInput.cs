// FtfMicInput.cs  -  the microphone component of S§8 (API S§8.3). All logic is in FtfMicCore (pure, unit-tested by Tools/unity/tests/mic, A-MIC);
// this MonoBehaviour only feeds it UnityEngine.Microphone, the frame time and the focus events, and passes the meter on:
//   * `onMeter` (UnityEvent<float>, 0..1) is raised whenever the meter value changes and once after enabling; a UI meter (FtfLevelMeter.SetLevel in FtfLook.UI)
//     is wired to it as a PERSISTENT call by the generator, so neither assembly references the other (S§8.3, rule: FtfLook never references FtfAudio).
//   * `LoudPeak` (peak dBFS) is raised in each frame whose peak is above -10 dBFS (S§8.1); FtfMicTrigger listens to it.
//   * Closed by default (S§8.2 #5, S§8.4): the host calls Open() / Close(). While `menuRig` is the active rig of `switcher` the mic is suspended (S§8.2 #5 "closed
//     in menus"; Bluetooth headsets switch to the hands-free profile while a mic is open, P§1 [L], risk R7).
//   * The ring is 1 s at AudioSettings.outputSampleRate clamped to the device caps (S§8.2 #3); reads go through AudioClip.GetData(Span<float>, offset) into the
//     core's one preallocated buffer, so a frame allocates nothing (S§8.2 #3). Microphone.devices (which allocates) is read on Open only.
using System;
using UnityEngine;
using UnityEngine.Events;

[DisallowMultipleComponent]
public class FtfMicInput : MonoBehaviour
{
    [Tooltip("S§8.2 #1: the ONE device name used for Start, GetPosition, IsRecording and End; empty = system default.")]
    [SerializeField] string deviceName = "";
    [Tooltip("S§8.2 #6: added to the peak before the -10 dBFS threshold (dB).")]
    public float sensitivityDb = 0f;
    [Tooltip("S§8.2 #2 option: consecutive 10 ms blocks above the threshold needed to fire (1 = Ep 1: one frame peak).")]
    [Min(1)] public int minBlocks = 1;
    [Tooltip("Open the mic in OnEnable (default off: S§8.2 #5, S§8.4 closed by default).")]
    public bool openOnEnable = false;
    [Header("Closed in menus (S§8.2 #5)")]
    public FtfRigSwitcher switcher;
    public FtfViewpointRig menuRig;
    [Header("Meter for the UI (S§8.3, S§8.5): 0..1, wired as a persistent call")]
    public UnityEvent<float> onMeter = new UnityEvent<float>();

    /// <summary>Raised in each frame whose peak (+ sensitivity) is above -10 dBFS, with the peak in dBFS (S§8.3).</summary>
    public event Action<float> LoudPeak;

    public static FtfMicInput Current { get; private set; }

    FtfMicCore core;
    UnityMicDevice device;
    float lastMeter = -1f;
    bool disabledSuspend;

    FtfMicCore Core
    {
        get
        {
            if (core == null)
            {
                device = new UnityMicDevice();
                core = new FtfMicCore(device);
                core.SetDevice(deviceName);
                core.LoudPeak += p => { var h = LoudPeak; if (h != null) h(p); };
                core.Log += m => Debug.Log("FtfMicInput: " + m);
            }
            return core;
        }
    }

    public FtfMicState State { get { return Core.State; } }
    public string DeviceName { get { return Core.DeviceName; } }
    public float PeakDbfs { get { return Core.PeakDbfs; } }
    /// <summary>Ep 1 "game dB" = 2 x PeakDbfs (S§8.1, read-only parity).</summary>
    public float GameDb { get { return Core.GameDb; } }
    public float Meter01 { get { return Core.Meter01; } }
    public string UnavailableReason { get { return Core.UnavailableReason; } }
    public bool Wanted { get { return Core.Wanted; } }
    public bool Suspended { get { return Core.Suspended; } }
    public int LoudPeaks { get { return Core.LoudPeaks; } }
    public int Frequency { get { return Core.Frequency; } }

    /// <summary>S§8.2 #1: stores the device (empty = default) and restarts a running recording on it.</summary>
    public void SetDevice(string name) { deviceName = name ?? ""; Core.SetDevice(deviceName); }
    /// <summary>S§8.2 #5: opens the mic (state Starting, Recording or Unavailable; never throws).</summary>
    public void Open() { Core.Open(AudioSettings.outputSampleRate); FtfAudioEventLog.Mark("mic", "open: " + Core.State + Reason()); }
    public void Close() { Core.Close(); FtfAudioEventLog.Mark("mic", "close"); }
    /// <summary>S§8.2 #6 debug injection: the next frame sees a peak of `peakDbfs` (meter jump + LoudPeak), once.</summary>
    public void Inject(float peakDbfs) { Core.Inject(peakDbfs); FtfAudioEventLog.Mark("mic", "inject " + peakDbfs.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " dBFS"); }

    string Reason() { return Core.State == FtfMicState.Unavailable ? " (" + Core.UnavailableReason + ")" : ""; }

    void OnEnable()
    {
        Current = this;
        if (switcher != null) switcher.RigChanged += OnRigChanged;
        lastMeter = -1f;
        if (disabledSuspend) { disabledSuspend = false; Core.Suspend(switcher != null && menuRig != null && switcher.Active == menuRig); }
        if (openOnEnable) Open();
    }

    void OnDisable()
    {
        if (switcher != null) switcher.RigChanged -= OnRigChanged;
        if (core != null && !core.Suspended) { core.Suspend(true); disabledSuspend = true; }   // never leave the device open while disabled
        if (Current == this) Current = null;
    }

    void Start() { if (switcher != null && menuRig != null) Core.Suspend(switcher.Active == menuRig); }

    void OnRigChanged(FtfViewpointRig prev, FtfViewpointRig next)
    {
        if (menuRig == null) return;
        bool inMenu = next == menuRig;
        if (inMenu != Core.Suspended) { Core.Suspend(inMenu); FtfAudioEventLog.Mark("mic", (inMenu ? "suspended (menu)" : "resumed") + ": " + Core.State); }
    }

    void Update()
    {
        var c = Core;
        c.SensitivityDb = sensitivityDb; c.MinBlocks = Mathf.Max(1, minBlocks);
        c.Tick(Time.unscaledDeltaTime);
        float m = c.Meter01;
        if (m != lastMeter) { lastMeter = m; onMeter.Invoke(m); }
    }

    void OnApplicationFocus(bool focused) { if (core != null) core.OnFocus(focused); }

    void OnDestroy() { if (core != null && (core.State == FtfMicState.Starting || core.State == FtfMicState.Recording)) core.Close(); }

    /// <summary>UnityEngine.Microphone behind the core's device interface (S§8.2 #1: every call takes the one stored name).</summary>
    sealed class UnityMicDevice : IFtfMicDevice
    {
        AudioClip clip;
        public int DeviceCount { get { return Microphone.devices.Length; } }
        public int ClampFrequency(string device, int wanted)
        {
            int lo, hi; Microphone.GetDeviceCaps(device, out lo, out hi);
            if (lo == 0 && hi == 0) return wanted;                     // S§8.2 #3: 0, 0 = any rate
            return Mathf.Clamp(wanted, lo, hi);
        }
        public bool Start(string device, int lengthSec, int frequency, out int ringFrames, out int channels)
        {
            clip = Microphone.Start(device, true, lengthSec, frequency);
            ringFrames = clip != null ? clip.samples : 0; channels = clip != null ? clip.channels : 1;
            return clip != null;
        }
        public bool IsRecording(string device) { return Microphone.IsRecording(device); }
        public int GetPosition(string device) { return Microphone.GetPosition(device); }
        public bool Read(float[] dest, int startFrame, int frames)
        {
            if (clip == null || frames <= 0) return false;
            int ch = clip.channels;
            return clip.GetData(new Span<float>(dest, startFrame * ch, frames * ch), startFrame);
        }
        public void End(string device) { Microphone.End(device); clip = null; }
    }
}
