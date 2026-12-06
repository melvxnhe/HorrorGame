// FtfAudioRenderCapture.cs  -  render of the whole audio output to a 32-bit float WAV at the output rate (48 kHz, S§9.1), two modes:
//   AudioRenderer (S§11.1, risk R13): Time.captureFramerate = 50, AudioRenderer.Render() every frame, offline and frame-locked.
//     Delivers no samples in the cloud container (GetSampleCountForCaptureFrame() stays 0; DECISIONS A2).
//   ListenerTap (S§14 R3 b): FtfAudioListenerTap copies the final mix in OnAudioFilterRead; the game runs in real time at
//     Application.targetFrameRate = 50 and the clock is the tap's block-stamped clock (FtfAudioListenerTap.Clock: frames at the last
//     DSP block end / rate + wall time since, capped at one block; AM0 sign-off condition 5), not quantised to 1024-sample blocks.
//     The mode every render in this container uses. Guards (condition 6): at Finish() the capture computes |frames written / rate -
//     DSP elapsed|, the mean and max frame time and the count of frames longer than 30 ms; GuardsPass() judges them.
// Also opens FtfAudioEventLog next to the WAV (same name, .csv) on the render clock (review B-18).
// Use: add the component, set outputPath (and optional seconds), it starts on enable; Finish() or reaching `seconds` closes the files.
using System;
using Unity.Collections;
using UnityEngine;

public enum FtfAudioCaptureMode
{
    /// <summary>AudioRenderer, frame-locked, offline (S§11.1). Delivers no samples in the cloud container (DECISIONS A-rows).</summary>
    AudioRenderer,
    /// <summary>Real-time tap of the final mix on the AudioListener (S§14 R3 b); the game runs at targetFrameRate in real time and
    /// the clock is the DSP clock (AudioSettings.dspTime since the start).</summary>
    ListenerTap,
}

[DisallowMultipleComponent]
[DefaultExecutionOrder(-10000)]          // Render() in the frame's first Update, before anything starts new sounds this frame
public class FtfAudioRenderCapture : MonoBehaviour
{
    [Tooltip("WAV path (absolute, or relative to the project / player working directory).")]
    public string outputPath = "Captures/audio/render.wav";
    [Tooltip("Stop after this many rendered seconds (<= 0: run until Finish()).")]
    public float seconds = 0f;
    [Tooltip("S§11.1: 50 frames per second (= the bob's 20 ms step).")]
    public int captureFramerate = 50;
    [Tooltip("AudioRenderer = offline frame-locked; ListenerTap = real-time tap on the AudioListener (container fallback, R3 b).")]
    public FtfAudioCaptureMode mode = FtfAudioCaptureMode.AudioRenderer;
    [Tooltip("Also write the cue event log next to the WAV (.csv).")]
    public bool writeEventLog = true;
    [Tooltip("Begin when the component is enabled. Off: call Begin() yourself (set outputPath first).")]
    public bool startOnEnable = true;
    [Tooltip("Log one FTF-AUDIO line for the first 5 frames and every 250 frames (sample counts, clock).")]
    public bool verbose = true;
    [Tooltip("If AudioRenderer reports 0 samples for a frame, render outputSampleRate / captureFramerate samples anyway (Step 0 finding).")]
    public bool renderFixedCount = true;

    FtfWavWriter wav;
    NativeArray<float> buf;
    float[] managed = new float[0];
    int channels;
    bool running, done;
    int prevCaptureFramerate;

    public bool IsRunning { get { return running; } }
    public bool IsDone { get { return done; } }
    public int Channels { get { return channels; } }
    public int SampleRate { get { return AudioSettings.outputSampleRate; } }
    /// <summary>Rendered sample frames so far (the WAV clock).</summary>
    public long FramesRendered { get { return mode == FtfAudioCaptureMode.ListenerTap ? (tap != null ? tap.FramesWritten : 0) : (wav != null ? wav.FramesWritten : 0); } }
    /// <summary>Render clock in seconds: rendered frames / output rate (review B-18); in ListenerTap mode the DSP clock since Begin().</summary>
    public double Clock
    {
        get
        {
            if (mode == FtfAudioCaptureMode.ListenerTap) return running || done ? (done ? tapEnd : (tap != null ? tap.Clock : 0.0)) : 0.0;
            int sr = SampleRate; return sr > 0 ? (double)FramesRendered / sr : 0.0;
        }
    }
    FtfAudioListenerTap tap; double dspStart, tapEnd;
    /// <summary>Seconds added to (DSP time - tap DSP start) to get the WAV time of a scheduled start; measured on the renders (AM3d), 0 = none.</summary>
    public double dspClockOffset = 0.0;

    // ---- guards (AM0 sign-off condition 6): frame-time statistics over the run (the first frame is skipped) and the frames-vs-DSP error
    public const float SlowFrameSeconds = 0.030f;
    long guardFrames, guardSlow; double guardSumDt, guardMaxDt, guardFirstDt; bool guardFirst = true;
    /// <summary>Length of the first frame after Begin(), which the guards skip (AM1 condition 2); written into every report.</summary>
    public double GuardFirstDt { get { return guardFirstDt; } }
    public long GuardFrames { get { return guardFrames; } }
    public long GuardSlowFrames { get { return guardSlow; } }
    public double GuardMeanDt { get { return guardFrames > 0 ? guardSumDt / guardFrames : 0.0; } }
    public double GuardMaxDt { get { return guardMaxDt; } }
    /// <summary>Seconds of audio written to the WAV (frames / rate) and the DSP time elapsed between Begin() and Finish().</summary>
    public double GuardFramesSeconds { get; private set; }
    public double GuardDspSeconds { get; private set; }
    public double GuardFramesVsDsp { get { return System.Math.Abs(GuardFramesSeconds - GuardDspSeconds); } }

    /// <summary>True if the run is trustworthy: |frames - dsp| &lt;= 0.05 s, mean dt 0.0195-0.0210 s, at most 1 % of frames over 30 ms.
    /// `why` lists every violated guard. Only meaningful in ListenerTap mode after Finish().</summary>
    public bool GuardsPass(out string why)
    {
        return FtfAudioMath.RenderGuardsPass(GuardFramesSeconds, GuardDspSeconds, GuardMeanDt, guardFrames, guardSlow, out why);
    }

    /// <summary>Human-readable guard values (for the .txt report).</summary>
    public string GuardReport()
    {
        string why; bool ok = GuardsPass(out why);
        var c = System.Globalization.CultureInfo.InvariantCulture;
        return "guards: frames " + GuardFramesSeconds.ToString("0.000", c) + " s, dsp " + GuardDspSeconds.ToString("0.000", c) + " s, |frames-dsp| " + GuardFramesVsDsp.ToString("0.0000", c) +
               " s; frame dt mean " + GuardMeanDt.ToString("0.00000", c) + " s, max " + GuardMaxDt.ToString("0.0000", c) + " s; frames > " + (SlowFrameSeconds * 1000f).ToString("0", c) +
               " ms: " + guardSlow + " of " + guardFrames + " (" + (guardFrames > 0 ? 100.0 * guardSlow / guardFrames : 0.0).ToString("0.00", c) + " %); first frame (skipped by the guards) " + guardFirstDt.ToString("0.0000", c) + " s; " + (ok ? "PASS" : "FAIL " + why);
    }
    int prevTargetFrameRate;
    public string LastError { get; private set; }

    public static int ChannelsOf(AudioSpeakerMode m)
    {
        switch (m)
        {
            case AudioSpeakerMode.Mono: return 1;
            case AudioSpeakerMode.Stereo: return 2;
            case AudioSpeakerMode.Quad: return 4;
            case AudioSpeakerMode.Surround: return 5;
            case AudioSpeakerMode.Mode5point1: return 6;
            case AudioSpeakerMode.Mode7point1: return 8;
            case AudioSpeakerMode.Prologic: return 2;
            default: return 2;
        }
    }

    void OnEnable() { if (startOnEnable) Begin(); }

    int updates, emptyFrames, renderFailures;
    public int RenderFailures { get { return renderFailures; } }
    /// <summary>Frames in which AudioRenderer delivered no samples (risk R1: no audio output in this process).</summary>
    public int EmptyFrames { get { return emptyFrames; } }
    public int Updates { get { return updates; } }

    public void Begin()
    {
        if (running) return;
        done = false; LastError = null;
        channels = ChannelsOf(AudioSettings.speakerMode);
        if (mode == FtfAudioCaptureMode.ListenerTap) { BeginTap(); return; }
        prevCaptureFramerate = Time.captureFramerate;
        Time.captureFramerate = captureFramerate;
        if (!AudioRenderer.Start()) { LastError = "AudioRenderer.Start() returned false"; Debug.LogError("FTF-AUDIO " + LastError); }
        wav = new FtfWavWriter(outputPath, AudioSettings.outputSampleRate, channels);
        if (writeEventLog)
        {
            FtfAudioEventLog.Begin(System.IO.Path.ChangeExtension(outputPath, ".csv"));
            FtfAudioEventLog.Clock = () => Clock;
        }
        running = true;
        Debug.Log("FTF-AUDIO render start " + outputPath + " rate " + AudioSettings.outputSampleRate + " ch " + channels + " fps " + captureFramerate);
    }

    void BeginTap()
    {
        var listener = FindFirstObjectByType<AudioListener>();
        if (listener == null) { LastError = "no AudioListener for the tap"; Debug.LogError("FTF-AUDIO " + LastError); return; }
        tap = listener.GetComponent<FtfAudioListenerTap>();
        if (tap == null) tap = listener.gameObject.AddComponent<FtfAudioListenerTap>();
        tap.outputPath = outputPath;
        prevTargetFrameRate = Application.targetFrameRate;
        Application.targetFrameRate = captureFramerate;      // real time at 50 fps: the bob's 20 ms step, one frame = one tolerance unit
        dspStart = AudioSettings.dspTime;
        guardFrames = 0; guardSlow = 0; guardSumDt = 0; guardMaxDt = 0; guardFirstDt = 0; guardFirst = true; GuardFramesSeconds = 0; GuardDspSeconds = 0;
        tap.Begin();
        if (writeEventLog)
        {
            FtfAudioEventLog.Begin(System.IO.Path.ChangeExtension(outputPath, ".csv"));
            FtfAudioEventLog.Clock = () => Clock;
            FtfAudioEventLog.DspToClock = d => d - tap.DspStart + dspClockOffset;      // sounds started with PlayScheduled are stamped on the DSP clock (AM3d)
        }
        running = true;
        Debug.Log("FTF-AUDIO tap capture start " + outputPath + " rate " + AudioSettings.outputSampleRate + " targetFrameRate " + captureFramerate);
    }

    void Update()
    {
        if (!running) return;
        if (mode == FtfAudioCaptureMode.ListenerTap)
        {
            updates++;
            if (guardFirst) { guardFirst = false; guardFirstDt = Time.unscaledDeltaTime; }
            else { double d = Time.unscaledDeltaTime; guardFrames++; guardSumDt += d; if (d > guardMaxDt) guardMaxDt = d; if (d > SlowFrameSeconds) guardSlow++; }
            if (verbose && (updates <= 5 || updates % 250 == 0))
                Debug.Log("FTF-AUDIO frame " + Time.frameCount + " update " + updates + " clock " + Clock.ToString("0.000") + " tapFrames " + FramesRendered +
                          " dt " + Time.deltaTime.ToString("0.0000") + " unscaledDt " + Time.unscaledDeltaTime.ToString("0.0000"));
            if (seconds > 0f && Clock >= seconds) Finish();
            return;
        }
        int n = AudioRenderer.GetSampleCountForCaptureFrame();
        updates++; if (n <= 0) emptyFrames++;
        // Step 0 finding (DECISIONS A-rows): in this container GetSampleCountForCaptureFrame() stays 0. With renderFixedCount the frame's
        // share of samples is computed from the capture frame rate instead (48000 / 50 = 960) and Render() is asked for exactly that.
        if (n <= 0 && renderFixedCount && captureFramerate > 0)
        {
            double want = (double)(updates) * SampleRate / captureFramerate;
            n = (int)(System.Math.Round(want) - FramesRendered);
        }
        if (verbose && (updates <= 5 || updates % 250 == 0))
            Debug.Log("FTF-AUDIO frame " + Time.frameCount + " update " + updates + " samples " + n + " empty " + emptyFrames + " renderFail " + renderFailures + " clock " + Clock.ToString("0.000") +
                      " dt " + Time.deltaTime.ToString("0.0000") + " unscaledDt " + Time.unscaledDeltaTime.ToString("0.0000"));
        if (n > 0)
        {
            int len = n * channels;
            if (!buf.IsCreated || buf.Length != len)
            {
                if (buf.IsCreated) buf.Dispose();
                buf = new NativeArray<float>(len, Allocator.Persistent);
            }
            bool ok = AudioRenderer.Render(buf);
            if (!ok) { renderFailures++; if (LastError == null) { LastError = "AudioRenderer.Render() returned false"; Debug.LogError("FTF-AUDIO " + LastError); } }
            if (managed.Length < len) managed = new float[len];
            NativeArray<float>.Copy(buf, managed, len);
            wav.Write(managed, len);
        }
        if (seconds > 0f && Clock >= seconds) Finish();
    }

    /// <summary>Stops the renderer and closes the WAV (and the event log).</summary>
    public void Finish()
    {
        if (!running) return;
        running = false; done = true;
        if (mode == FtfAudioCaptureMode.ListenerTap)
        {
            GuardDspSeconds = AudioSettings.dspTime - dspStart;
            if (tap != null) tap.Finish();
            GuardFramesSeconds = tap != null ? tap.WrittenSeconds : 0.0;
            tapEnd = GuardFramesSeconds;
            Application.targetFrameRate = prevTargetFrameRate;
            if (writeEventLog) { FtfAudioEventLog.End(); FtfAudioEventLog.Clock = null; FtfAudioEventLog.DspToClock = null; }
            Debug.Log("FTF-AUDIO tap capture done " + outputPath + " dsp " + GuardDspSeconds.ToString("0.000") + " s, written " + GuardFramesSeconds.ToString("0.000") + " s");
            Debug.Log("FTF-AUDIO " + GuardReport());
            return;
        }
        AudioRenderer.Stop();
        Time.captureFramerate = prevCaptureFramerate;
        if (wav != null) { wav.Close(); }
        if (writeEventLog) { FtfAudioEventLog.End(); FtfAudioEventLog.Clock = null; FtfAudioEventLog.DspToClock = null; }
        if (buf.IsCreated) buf.Dispose();
        Debug.Log("FTF-AUDIO render done " + outputPath + " " + Clock.ToString("0.000") + " s");
    }

    void OnDisable() { Finish(); }
}
