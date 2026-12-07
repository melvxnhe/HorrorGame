// FtfAudioListenerTap.cs  -  real-time tap of the final mix: OnAudioFilterRead on the AudioListener's GameObject copies every DSP block
// into a queue; the main thread writes it to a 32-bit float WAV (risk S§14 R3 (b), the fallback when AudioRenderer gives no samples).
// Clock (AM0 sign-off condition 5): the audio thread stamps every block with the running frame total (at the block's end) and a
// Stopwatch timestamp; Clock (main thread) = framesAtLastBlockEnd / rate + min(wall time since that block, one block duration), so the
// event clock is no longer quantised to 1024-sample blocks. AudioSettings.dspTime stays a cross-check only.
// Real time: the WAV runs on the DSP clock of the output device, not on the game's frame clock, so scenario timing must also run in
// real time (see DECISIONS A-rows). Off unless enabled; costs one array copy per DSP block.
using System.Collections.Concurrent;
using Stopwatch = System.Diagnostics.Stopwatch;
using UnityEngine;

[DisallowMultipleComponent]
[RequireComponent(typeof(AudioListener))]
public class FtfAudioListenerTap : MonoBehaviour
{
    public string outputPath = "Captures/audio/tap.wav";
    readonly ConcurrentQueue<float[]> q = new ConcurrentQueue<float[]>();
    FtfWavWriter wav;
    volatile int channels;
    volatile bool recording;
    long blocks, framesTotal; double dspStart;
    public long Blocks { get { return blocks; } }
    public long FramesWritten { get { return wav != null ? wav.FramesWritten : 0; } }
    /// <summary>Seconds of audio written to the WAV so far (lags the clock by the queue).</summary>
    public double WrittenSeconds { get { return wav != null && wav.SampleRate > 0 ? (double)wav.FramesWritten / wav.SampleRate : 0.0; } }

    /// <summary>One audio block's stamp, published by the audio thread as one immutable object (no torn frames/ticks pair).</summary>
    sealed class Stamp { public long frames, blockFrames, ticks; }
    Stamp stamp;
    int rate;
    /// <summary>Render clock in seconds (main thread): frames at the last block end / rate + min(wall time since it, one block).</summary>
    public double Clock
    {
        get
        {
            var s = System.Threading.Volatile.Read(ref stamp);
            int r = rate; if (s == null || r <= 0) return 0.0;
            double since = (Stopwatch.GetTimestamp() - s.ticks) / (double)Stopwatch.Frequency;
            double block = (double)s.blockFrames / r;
            if (since < 0) since = 0; if (since > block) since = block;
            return (double)s.frames / r + since;
        }
    }
    /// <summary>Seconds of audio the audio thread has produced since Begin() (whole blocks).</summary>
    public double ProducedSeconds { get { var s = System.Threading.Volatile.Read(ref stamp); int r = rate; return s == null || r <= 0 ? 0.0 : (double)s.frames / r; } }
    public double DspStart { get { return dspStart; } }

    public void Begin()
    {
        if (recording) return;
        dspStart = AudioSettings.dspTime;
        rate = AudioSettings.outputSampleRate;
        framesTotal = 0; stamp = null;
        recording = true;
        Debug.Log("FTF-AUDIO tap start " + outputPath + " dspTime " + dspStart.ToString("0.000"));
    }

    void OnAudioFilterRead(float[] data, int ch)
    {
        if (!recording) return;
        channels = ch;
        int blockFrames = ch > 0 ? data.Length / ch : 0;
        framesTotal += blockFrames;                      // audio thread only
        System.Threading.Volatile.Write(ref stamp, new Stamp { frames = framesTotal, blockFrames = blockFrames, ticks = Stopwatch.GetTimestamp() });
        var copy = new float[data.Length];
        System.Array.Copy(data, copy, data.Length);
        q.Enqueue(copy);
        System.Threading.Interlocked.Increment(ref blocks);
    }

    void Drain()
    {
        float[] b;
        while (q.TryDequeue(out b))
        {
            if (wav == null) wav = new FtfWavWriter(outputPath, AudioSettings.outputSampleRate, channels > 0 ? channels : 2);
            wav.Write(b, b.Length);
        }
    }

    void Update() { if (recording) Drain(); }

    public void Finish()
    {
        if (!recording) return;
        recording = false;
        Drain();
        if (wav != null) wav.Close();
        Debug.Log("FTF-AUDIO tap done " + outputPath + " " + WrittenSeconds.ToString("0.000") + " s, " + blocks + " blocks");
    }

    void OnDisable() { Finish(); }
}
