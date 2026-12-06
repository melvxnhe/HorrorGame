// FtfAudioListenerTap.cs  -  real-time tap of the final mix: OnAudioFilterRead on the AudioListener's GameObject copies every DSP block
// into a queue; the main thread writes it to a 32-bit float WAV (risk S§14 R3 (b), the fallback when AudioRenderer gives no samples).
// Real time: the WAV runs on the DSP clock of the output device, not on the game's frame clock, so scenario timing must also run in
// real time (see DECISIONS A-rows). Off unless enabled; costs one array copy per DSP block.
using System.Collections.Concurrent;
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
    long blocks; double dspStart;
    public long Blocks { get { return blocks; } }
    public long FramesWritten { get { return wav != null ? wav.FramesWritten : 0; } }
    /// <summary>Seconds of audio written (DSP clock).</summary>
    public double Clock { get { return wav != null && wav.SampleRate > 0 ? (double)wav.FramesWritten / wav.SampleRate : 0.0; } }
    public double DspStart { get { return dspStart; } }

    public void Begin()
    {
        if (recording) return;
        dspStart = AudioSettings.dspTime;
        recording = true;
        Debug.Log("FTF-AUDIO tap start " + outputPath + " dspTime " + dspStart.ToString("0.000"));
    }

    void OnAudioFilterRead(float[] data, int ch)
    {
        if (!recording) return;
        channels = ch;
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
        Debug.Log("FTF-AUDIO tap done " + outputPath + " " + Clock.ToString("0.000") + " s, " + blocks + " blocks");
    }

    void OnDisable() { Finish(); }
}
