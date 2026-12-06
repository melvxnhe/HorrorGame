// FtfMicCore.cs  -  the microphone logic of S§8 without UnityEngine, so Tools/unity/tests/mic compiles and unit-tests it outside Unity (A-MIC, S§11.3).
// FtfMicInput (MonoBehaviour) is a thin wrapper: it owns one FtfMicCore and an IFtfMicDevice that calls UnityEngine.Microphone.
//   * Ep 1 maths kept (S§8.1, M§3-M§5): peak = max |x| of the inspected samples; "game dB" = 2 x peak dBFS (read-only parity property);
//     trigger strictly peak > -10 dBFS, one frame is enough, no hold, no hysteresis; meter = clamp01(1 + dBFS / 35), slew 1.5 units/s up and down;
//     stop recording on focus loss, restart on focus gain. The maths itself lives in FtfAudioMath (MicTriggers, MeterTarget, MeterStep, RingPeak).
//   * Fixes of S§8.2 [ours, M§7, M§9]:
//     1. one stored device name (null = system default) used for Start, GetPosition, IsRecording and End;
//     2. every new sample since the last frame is scanned (ring wrap read in two parts); a frame hitch > 0.5 s (unscaled) or a focus gain skips the scan
//        and only stores the position (re-sync, review B-20); optional `MinBlocks` (default 1): the peak must lie in >= MinBlocks consecutive 10 ms blocks;
//     3. a 1 s looping buffer at the output rate clamped to the device caps; ONE preallocated float buffer (the ring mirror), no per-frame allocation;
//     4. no device / Start fails / not recording -> state Unavailable, logged once, peak -inf, meter clamped to [0, 1], never throws; retried on focus gain;
//     5. opened only on request (Open / Close), closed by default;
//     6. sensitivity offset in dB added to the peak before the threshold; debug injection Inject(peakDbfs) for exactly one frame (the container has no mic, M§9.9).
//   * AM4 (Lead AM3 condition 3, DECISIONS A86 proposal) [ours]: a device delivers samples in chunks (Microphone.GetPosition moves in steps of about 10-43 ms),
//     so at 90-144 fps most frames see no new sample. Such a frame HOLDS the last scanned peak for the meter and PeakDbfs (not -inf, which pulled the meter
//     mean to 0.138 at 90 fps and 0.003 at 144 fps on a constant -5 dBFS signal, Lead AM3), for at most HoldSeconds; the trigger is unchanged: LoudPeak is
//     judged on newly scanned samples only, so a held peak never fires twice. A re-sync, a restart, Close and Unavailable drop the hold.
// API names follow S§8.3. FtfMicTriggerCore is the one-shot trigger of S§8.3 (Ep 1: fires once per armed event, M§3).
using System;

/// <summary>S§8.3 microphone state.</summary>
public enum FtfMicState { Off, Starting, Recording, Unavailable }

/// <summary>The device calls the core needs (UnityEngine.Microphone in the game, a fake in the unit tests). Every call takes the ONE stored device name (S§8.2 #1).</summary>
public interface IFtfMicDevice
{
    /// <summary>Number of recording devices (Microphone.devices.Length). Read on Open only: the Unity property allocates.</summary>
    int DeviceCount { get; }
    /// <summary>Output rate clamped to the device caps (Microphone.GetDeviceCaps; 0, 0 = any) (S§8.2 #3).</summary>
    int ClampFrequency(string device, int wanted);
    /// <summary>Microphone.Start(device, loop: true, lengthSec, frequency). False when Unity returned no clip. ringFrames / channels describe the clip.</summary>
    bool Start(string device, int lengthSec, int frequency, out int ringFrames, out int channels);
    bool IsRecording(string device);
    /// <summary>Write position in frames (Microphone.GetPosition).</summary>
    int GetPosition(string device);
    /// <summary>Copies `frames` frames of the recording starting at frame `startFrame` (no wrap inside one call) into `dest` at sample index startFrame x channels.</summary>
    bool Read(float[] dest, int startFrame, int frames);
    void End(string device);
}

/// <summary>The S§8 microphone state machine and per-frame scan, free of UnityEngine (A-MIC unit tests).</summary>
public sealed class FtfMicCore
{
    /// <summary>S§8.2 #3: ring length in seconds (Ep 1 used 999 s, about 88-176 MB, M§3).</summary>
    public const int LengthSec = 1;
    /// <summary>S§8.2 #2 (review B-20): an unscaled frame time above this re-syncs the read position instead of scanning (a hitch of >= 1 s aliases the 1 s ring).</summary>
    public const float ResyncSeconds = 0.5f;
    /// <summary>[ours] a recording whose write position has not moved this long after Start is Unavailable ("no samples").</summary>
    public const float StartTimeoutSeconds = 2f;
    /// <summary>AM4 [ours]: a frame without new samples holds the last scanned peak (meter, PeakDbfs) for at most this long; longer than any device chunk
    /// (10-43 ms seen), shorter than a re-sync, so a stalled device still lets the meter fall.</summary>
    public const float HoldSeconds = 0.25f;

    readonly IFtfMicDevice dev;
    float[] ring = new float[0];
    int ringFrames, channels = 1, lastPos, frequency;
    bool wanted, needResync, unavailableLogged;
    float startWait;
    float injectDbfs = float.NaN;
    // MinBlocks state (S§8.2 #2): the 10 ms block being filled and the run of loud blocks, carried across frames
    int blockIndex = -1, loudRun; float blockPeak;
    // AM4 hold: the last scanned peak (dBFS, -inf = none) and the time since it was scanned
    float heldDbfs = float.NegativeInfinity, heldAge;

    public FtfMicCore(IFtfMicDevice device) { dev = device; PeakDbfs = float.NegativeInfinity; }

    public FtfMicState State { get; private set; }
    /// <summary>The ONE device name (null or empty = system default; S§8.2 #1).</summary>
    public string DeviceName { get; private set; }
    /// <summary>Peak of this frame in dBFS: the new samples' peak, or the held last peak on a frame without new samples (AM4, at most HoldSeconds);
    /// -inf when nothing is held, closed or unavailable.</summary>
    public float PeakDbfs { get; private set; }
    /// <summary>Ep 1's "game dB" = 20 log10(peak^2) = 2 x PeakDbfs, read-only for parity (S§8.1).</summary>
    public float GameDb { get { return FtfAudioMath.GameDb(PeakDbfs); } }
    /// <summary>Meter 0..1 after the 1.5 units/s slew (S§8.1), always clamped (S§8.2 #4).</summary>
    public float Meter01 { get; private set; }
    /// <summary>S§8.2 #6: added to the peak before the threshold (dB, default 0).</summary>
    public float SensitivityDb { get; set; }
    /// <summary>S§8.2 #2 option: consecutive 10 ms blocks above the threshold needed to fire (default 1 = one frame peak, Ep 1).</summary>
    public int MinBlocks { get; set; } = 1;
    /// <summary>Rate the device records at (0 until started).</summary>
    public int Frequency { get { return frequency; } }
    /// <summary>Why the state is Unavailable (empty otherwise).</summary>
    public string UnavailableReason { get; private set; } = "";
    /// <summary>True while Open() was requested and Close() not yet called (the mic is reopened on focus gain).</summary>
    public bool Wanted { get { return wanted; } }
    /// <summary>Frames whose scan was skipped for a re-sync (hitch or focus gain).</summary>
    public int Resyncs { get; private set; }
    /// <summary>Frames that raised LoudPeak.</summary>
    public int LoudPeaks { get; private set; }
    /// <summary>Raised once per frame whose peak (+ sensitivity) is above -10 dBFS, with the peak in dBFS (S§8.3 LoudPeak).</summary>
    public event Action<float> LoudPeak;
    /// <summary>Messages for the log (Unavailable is reported once per open attempt series, S§8.2 #4).</summary>
    public event Action<string> Log;

    /// <summary>Stores the device (null = default); a running recording is restarted on the new device (S§8.2 #1).</summary>
    public void SetDevice(string name)
    {
        string n = string.IsNullOrEmpty(name) ? null : name;
        if (n == DeviceName) return;
        bool run = State == FtfMicState.Starting || State == FtfMicState.Recording;
        if (run) Stop(FtfMicState.Off);
        DeviceName = n;
        if (wanted && !suspended) { unavailableLogged = false; TryStart(); }
    }

    /// <summary>S§8.2 #5: opens the mic (no-op when it already runs). The default state is Off.</summary>
    public void Open(int outputRate)
    {
        frequency = outputRate;
        wanted = true;
        if (suspended || State == FtfMicState.Starting || State == FtfMicState.Recording) return;
        unavailableLogged = false;
        TryStart();
    }

    bool suspended;
    /// <summary>True while the host holds the mic closed (S§8.2 #5: "closed in menus"), Open() requests are kept for later.</summary>
    public bool Suspended { get { return suspended; } }
    /// <summary>S§8.2 #5: suspend (stop the device, keep the request) e.g. while a menu is shown; resume reopens a requested mic.</summary>
    public void Suspend(bool on)
    {
        if (on == suspended) return;
        suspended = on;
        if (on) { if (State == FtfMicState.Starting || State == FtfMicState.Recording) Stop(FtfMicState.Off); else if (State == FtfMicState.Unavailable) State = FtfMicState.Off; }
        else if (wanted) { unavailableLogged = false; TryStart(); }
    }

    /// <summary>Closes the mic; peak -inf, the meter falls with its slew.</summary>
    public void Close()
    {
        wanted = false;
        if (State == FtfMicState.Starting || State == FtfMicState.Recording) Stop(FtfMicState.Off);
        else State = FtfMicState.Off;
        UnavailableReason = "";
    }

    /// <summary>S§8.2 #6: the next Tick sees a peak of `peakDbfs` for exactly one frame (meter jump + LoudPeak), whatever the device state.</summary>
    public void Inject(float peakDbfs) { injectDbfs = peakDbfs; }

    /// <summary>S§8.1 focus: stop on focus loss, restart on focus gain (and retry an Unavailable mic, S§8.2 #4); the first frame after a restart re-syncs.</summary>
    public void OnFocus(bool focused)
    {
        if (!focused)
        {
            if (State == FtfMicState.Starting || State == FtfMicState.Recording) Stop(FtfMicState.Off);
            return;
        }
        needResync = true;
        if (wanted && !suspended && State != FtfMicState.Starting && State != FtfMicState.Recording) { unavailableLogged = false; TryStart(); }
    }

    void TryStart()
    {
        if (dev == null || dev.DeviceCount <= 0) { Unavailable("no recording device"); return; }
        int f = dev.ClampFrequency(DeviceName, frequency > 0 ? frequency : 48000);
        int frames, ch;
        if (!dev.Start(DeviceName, LengthSec, f, out frames, out ch) || frames <= 0) { Unavailable("Microphone.Start returned no clip"); return; }
        frequency = f; ringFrames = frames; channels = Math.Max(1, ch);
        int need = ringFrames * channels;
        if (ring.Length != need) ring = new float[need];          // allocated on (re)open only, never per frame (S§8.2 #3)
        else Array.Clear(ring, 0, ring.Length);
        lastPos = 0; startWait = 0f; needResync = true; blockIndex = -1; loudRun = 0; blockPeak = 0f; heldDbfs = float.NegativeInfinity;
        State = FtfMicState.Starting; UnavailableReason = "";
        Say("mic started: device " + (DeviceName ?? "(default)") + ", " + f + " Hz, " + ringFrames + " frames x " + channels + " ch");
    }

    void Stop(FtfMicState next)
    {
        try { if (dev != null) dev.End(DeviceName); } catch (Exception e) { Say("mic End threw: " + e.Message); }
        State = next;
    }

    void Unavailable(string why)
    {
        if (State == FtfMicState.Starting || State == FtfMicState.Recording) { try { dev.End(DeviceName); } catch (Exception) { } }
        State = FtfMicState.Unavailable; UnavailableReason = why;
        if (!unavailableLogged) { unavailableLogged = true; Say("mic unavailable: " + why + " (S§8.2 #4: peak -inf, no exception; retried on focus gain)"); }
    }

    void Say(string s) { var l = Log; if (l != null) l(s); }

    /// <summary>One frame: scan the new samples (or re-sync), apply an injected peak, step the meter, raise LoudPeak. Returns true when LoudPeak fired.
    /// `unscaledDt` is Time.unscaledDeltaTime.</summary>
    public bool Tick(float unscaledDt)
    {
        float peakLin = 0f; bool scanned = false, hold = false; bool blocksFire = false;
        if (State == FtfMicState.Starting || State == FtfMicState.Recording)
        {
            bool rec; int pos;
            try { rec = dev.IsRecording(DeviceName); pos = rec ? dev.GetPosition(DeviceName) : 0; }
            catch (Exception e) { rec = false; pos = 0; Say("mic poll threw: " + e.Message); }
            if (!rec) Unavailable("IsRecording is false");
            else if (pos < 0 || pos >= ringFrames) Unavailable("write position " + pos + " outside the ring");
            else if (State == FtfMicState.Starting)
            {
                if (pos != 0) { State = FtfMicState.Recording; lastPos = pos; needResync = false; }      // first data: start reading from here
                else { startWait += Math.Max(0f, unscaledDt); if (startWait > StartTimeoutSeconds) Unavailable("no samples " + StartTimeoutSeconds + " s after Start"); }
            }
            else if (needResync || unscaledDt > ResyncSeconds)
            {
                lastPos = pos; needResync = false; Resyncs++; blockIndex = -1; loudRun = 0;   // S§8.2 #2: a hitch aliases the ring; store the position, scan nothing
                heldDbfs = float.NegativeInfinity;
            }
            else if (pos != lastPos)
            {
                if (pos > lastPos) dev.Read(ring, lastPos, pos - lastPos);
                else { dev.Read(ring, lastPos, ringFrames - lastPos); if (pos > 0) dev.Read(ring, 0, pos); }
                peakLin = FtfAudioMath.RingPeak(ring, lastPos * channels, pos * channels);
                if (MinBlocks > 1) blocksFire = ScanBlocks(lastPos, pos);
                lastPos = pos; scanned = true;
            }
            else hold = State == FtfMicState.Recording;                                     // AM4: recording, no new samples this frame (chunked device)
        }
        if (State != FtfMicState.Recording) heldDbfs = float.NegativeInfinity;
        float peak = scanned ? FtfAudioMath.PeakToDbfs(peakLin) : float.NegativeInfinity;
        if (scanned) { heldDbfs = peak; heldAge = 0f; }
        else if (hold) heldAge += Math.Max(0f, unscaledDt);
        // the trigger sees new samples only (Ep 1 / S§8.1 unchanged); the meter and PeakDbfs see the held peak on a frame without new samples (AM4)
        float shown = hold && heldAge <= HoldSeconds ? heldDbfs : peak;
        bool injected = !float.IsNaN(injectDbfs);
        if (injected) { if (!(peak >= injectDbfs)) peak = injectDbfs; if (!(shown >= injectDbfs)) shown = injectDbfs; injectDbfs = float.NaN; }
        PeakDbfs = shown;
        Meter01 = FtfAudioMath.MeterStep(Meter01, shown, Math.Max(0f, unscaledDt));
        bool fire = MinBlocks > 1 && !injected ? blocksFire : FtfAudioMath.MicTriggers(peak, SensitivityDb);
        if (fire) { LoudPeaks++; var h = LoudPeak; if (h != null) h(peak); }
        return fire;
    }

    /// <summary>S§8.2 #2 MinBlocks: walks the new frames in ring order, in 10 ms blocks aligned to the ring index, and returns true when a run of
    /// MinBlocks consecutive blocks whose peak (+ sensitivity) is above -10 dBFS completes in this frame. The open block and the run carry over to the next frame.</summary>
    bool ScanBlocks(int from, int to)
    {
        int blockLen = Math.Max(1, frequency / 100);
        bool fire = false;
        int i = from;
        while (i != to)
        {
            int b = i / blockLen;
            if (b != blockIndex)
            {
                if (blockIndex >= 0) fire |= CloseBlock();
                blockIndex = b; blockPeak = 0f;
            }
            for (int c = 0; c < channels; c++) { float a = Math.Abs(ring[i * channels + c]); if (a > blockPeak) blockPeak = a; }
            i++; if (i >= ringFrames) i = 0;
        }
        // a block that ends exactly at `to` is complete: close it now
        if (blockIndex >= 0 && (to % blockLen == 0 || to == 0)) { fire |= CloseBlock(); blockIndex = -1; }
        return fire;
    }

    bool CloseBlock()
    {
        bool loud = FtfAudioMath.MicTriggers(FtfAudioMath.PeakToDbfs(blockPeak), SensitivityDb);
        loudRun = loud ? loudRun + 1 : 0;
        if (loudRun >= MinBlocks) { loudRun = 0; return true; }
        return false;
    }
}

/// <summary>S§8.3 FtfMicTrigger logic: Arm(), Disarm(), a gate; fires once on the first LoudPeak while armed and the gate is open, then disarms (Ep 1 one-shot, M§3).</summary>
public sealed class FtfMicTriggerCore
{
    public bool Armed { get; private set; }
    /// <summary>Gate (null = always open).</summary>
    public Func<bool> Gate;
    public int Fired { get; private set; }
    public void Arm() { Armed = true; }
    public void Disarm() { Armed = false; }
    /// <summary>Feed every LoudPeak here; true when this peak fires the trigger (it disarms itself).</summary>
    public bool OnLoudPeak(float peakDbfs)
    {
        if (!Armed) return false;
        if (Gate != null && !Gate()) return false;
        Armed = false; Fired++;
        return true;
    }
}
