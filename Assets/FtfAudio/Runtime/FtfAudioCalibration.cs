// FtfAudioCalibration.cs  -  the Step 0 calibration sequence of S§11.1 (gate for every other Phase B measurement), reusable in any
// project that uses FtfAudio: it plays generated test signals on the S§3 source settings while an FtfAudioRenderCapture records,
// and marks each segment in FtfAudioEventLog. Segments (render clock, seconds):
//   A  0.5-10.5  1 kHz sine, STEREO dual-mono PCM clip, sample peak -20.00 dBFS, 2D (Bed2D values), volume 1, no mixer group
//              -> expect peak -20.0 +-0.1, RMS -23.0 +-0.1 on both channels (S§11.1 Step 0)
//   B 11.0-21.0  the same sine as a MONO clip, 2D -> A-PAN: per-channel level vs A (Ep 1's Unity 2018.4 read -2.95 dB, R§1)
//   C 21.5-31.5  stereo sine through the mixer leaf Ambience/Beds (all at 0 dB) -> must equal A (mixer adds nothing, S§2)
//   D 32.0-46.0  mono pink noise, 3D (Prop3D: log rolloff, min 1 m, max 500 m, Doppler 0) at 1, 2, 4, 8 m, 3.5 s each -> A-ROLL
//   E 46.5-49.5  stereo sine through Beds with the exposed AmbienceVol = -6 dB -> expect -26.0 peak (exposed parameter works)
//   F 50.0-54.0  stereo sine through Beds; at 52.0 snapshot PreScare (0.02 s) -> Beds silent after 52.0 (snapshots work);
//              Play restored at 54.0
// The capture's frame rate (50) and Time.unscaledDeltaTime are logged per frame for the first 20 frames and as a mean (review B-18).
using System.Collections;
using System.Globalization;
using UnityEngine;
using UnityEngine.Audio;

[DisallowMultipleComponent]
public class FtfAudioCalibration : MonoBehaviour
{
    public FtfAudioRenderCapture capture;
    [Tooltip("Mixer with leaf 'Beds', exposed 'AmbienceVol', snapshots 'Play' and 'PreScare' (FtfAudioMixer). Empty: segments C, E, F skipped.")]
    public AudioMixer mixer;
    public const float SinePeakDbfs = -20f;
    public const float SineHz = 1000f;
    public const float SegmentEnd = 54.5f;

    public bool Done { get; private set; }
    public string Report { get; private set; }

    int frames; double sumUnscaled, sumDelta;
    readonly System.Text.StringBuilder log = new System.Text.StringBuilder();

    static string F(double v) { return v.ToString("0.######", CultureInfo.InvariantCulture); }

    public static AudioClip MakeSine(string name, int rate, int channels, float seconds, float hz, float peakDbfs)
    {
        int n = Mathf.RoundToInt(seconds * rate);
        var data = new float[n * channels];
        float a = FtfAudioMath.DbToLin(peakDbfs);
        for (int i = 0; i < n; i++)
        {
            float v = a * Mathf.Sin(2f * Mathf.PI * hz * i / rate);
            for (int c = 0; c < channels; c++) data[i * channels + c] = v;
        }
        var clip = AudioClip.Create(name, n, channels, rate, false);
        clip.SetData(data, 0);
        return clip;
    }

    /// <summary>Mono pink noise (Voss-McCartney, 16 rows), seeded, scaled to the given RMS in dBFS.</summary>
    public static AudioClip MakePink(string name, int rate, float seconds, float rmsDbfs, int seed)
    {
        int n = Mathf.RoundToInt(seconds * rate);
        var data = new float[n];
        var rng = new System.Random(seed);
        const int rows = 16;
        var r = new double[rows]; double sum = 0;
        for (int k = 0; k < rows; k++) { r[k] = rng.NextDouble() * 2 - 1; sum += r[k]; }
        double ss = 0;
        for (int i = 0; i < n; i++)
        {
            int ctz = 0, x = i + 1; while ((x & 1) == 0 && ctz < rows - 1) { x >>= 1; ctz++; }
            sum -= r[ctz]; r[ctz] = rng.NextDouble() * 2 - 1; sum += r[ctz];
            double v = sum + (rng.NextDouble() * 2 - 1);
            data[i] = (float)v; ss += v * v;
        }
        double rms = System.Math.Sqrt(ss / n), target = FtfAudioMath.DbToLin(rmsDbfs);
        for (int i = 0; i < n; i++) data[i] = (float)(data[i] * target / rms);
        var clip = AudioClip.Create(name, n, 1, rate, false);
        clip.SetData(data, 0);
        return clip;
    }

    AudioSource Source2D(string name, AudioClip clip, AudioMixerGroup group)
    {
        var go = new GameObject(name); go.transform.SetParent(transform, false);
        var s = go.AddComponent<AudioSource>();
        s.playOnAwake = false; s.loop = false; s.clip = clip; s.volume = 1f; s.pitch = 1f;
        s.spatialBlend = 0f; s.dopplerLevel = 0f; s.spread = 0f; s.priority = 32; s.outputAudioMixerGroup = group;
        return s;
    }

    IEnumerator WaitUntilClock(double t) { while (capture != null && capture.Clock < t) yield return null; }

    void Mark(string name, string note) { FtfAudioEventLog.Mark(name, note); log.AppendLine("t=" + F(capture.Clock) + " " + name + " " + note); }

    void Update()
    {
        if (frames < 20) log.AppendLine("frame " + Time.frameCount + " deltaTime " + F(Time.deltaTime) + " unscaledDeltaTime " + F(Time.unscaledDeltaTime) + " captureFramerate " + Time.captureFramerate);
        frames++; sumUnscaled += Time.unscaledDeltaTime; sumDelta += Time.deltaTime;
    }

    IEnumerator Start()
    {
        if (capture == null) capture = FindFirstObjectByType<FtfAudioRenderCapture>();
        int rate = AudioSettings.outputSampleRate;
        var cfg = AudioSettings.GetConfiguration();
        log.AppendLine("outputSampleRate " + rate + "; config sampleRate " + cfg.sampleRate + " dspBuffer " + cfg.dspBufferSize + " speakerMode " + cfg.speakerMode +
                       " realVoices " + cfg.numRealVoices + " virtualVoices " + cfg.numVirtualVoices + "; driverCaps " + AudioSettings.driverCapabilities);
        var sineSt = MakeSine("ftf_sine_1k_stereo_m20", rate, 2, 10f, SineHz, SinePeakDbfs);
        var sineMo = MakeSine("ftf_sine_1k_mono_m20", rate, 1, 10f, SineHz, SinePeakDbfs);
        var sineShort = MakeSine("ftf_sine_1k_stereo_m20_4s", rate, 2, 4f, SineHz, SinePeakDbfs);
        var pink = MakePink("ftf_pink_mono_m20", rate, 3.0f, -20f, 1234);
        AudioMixerGroup beds = null;
        if (mixer != null) { var g = mixer.FindMatchingGroups("Beds"); if (g != null && g.Length > 0) beds = g[0]; }
        log.AppendLine("mixer " + (mixer != null ? mixer.name : "none") + " beds group " + (beds != null ? beds.name : "none"));

        var a = Source2D("A_sine_stereo", sineSt, null);
        var b = Source2D("B_sine_mono", sineMo, null);
        var c = Source2D("C_sine_stereo_beds", sineSt, beds);
        var e = Source2D("E_sine_stereo_beds_m6", sineShort, beds);
        var f = Source2D("F_sine_stereo_beds_prescare", sineShort, beds);

        yield return WaitUntilClock(0.5); a.Play(); Mark("A", "stereo sine 2D direct");
        yield return WaitUntilClock(11.0); b.Play(); Mark("B", "mono sine 2D direct");
        if (beds != null) { yield return WaitUntilClock(21.5); c.Play(); Mark("C", "stereo sine via Beds"); }

        // D: pink at 1, 2, 4, 8 m on a Prop3D-like source (S§3); the listener is the scene's AudioListener at its own position
        var listener = FindFirstObjectByType<AudioListener>();
        Vector3 lp = listener != null ? listener.transform.position : Vector3.zero;
        var dgo = new GameObject("D_pink_3d"); dgo.transform.SetParent(transform, false);
        var d = dgo.AddComponent<AudioSource>();
        d.playOnAwake = false; d.clip = pink; d.spatialBlend = 1f; d.rolloffMode = AudioRolloffMode.Logarithmic; d.minDistance = 1f; d.maxDistance = 500f;
        d.dopplerLevel = 0f; d.spread = 0f; d.priority = 128; d.volume = 1f;
        float[] dist = { 1f, 2f, 4f, 8f };
        for (int i = 0; i < dist.Length; i++)
        {
            yield return WaitUntilClock(32.0 + 3.5 * i);
            dgo.transform.position = lp + Vector3.forward * dist[i];
            d.Play(); Mark("D" + (i + 1), "pink 3D at " + F(dist[i]) + " m");
        }

        if (beds != null)
        {
            yield return WaitUntilClock(46.5);
            bool setOk = mixer.SetFloat("AmbienceVol", -6f); float got; mixer.GetFloat("AmbienceVol", out got);
            e.Play(); Mark("E", "stereo sine via Beds, AmbienceVol=-6 set " + setOk + " read " + F(got));
            yield return WaitUntilClock(50.0);
            mixer.ClearFloat("AmbienceVol");
            f.Play(); Mark("F", "stereo sine via Beds, PreScare at 52.0");
            yield return WaitUntilClock(52.0);
            var pre = mixer.FindSnapshot("PreScare"); var play = mixer.FindSnapshot("Play");
            if (pre != null) pre.TransitionTo(0.02f);
            Mark("F_prescare", "snapshot PreScare found " + (pre != null) + " Play found " + (play != null));
            yield return WaitUntilClock(54.0);
            if (play != null) play.TransitionTo(0f);
            Mark("F_play", "snapshot Play");
        }
        yield return WaitUntilClock(SegmentEnd);
        log.AppendLine("frames " + frames + " mean deltaTime " + F(sumDelta / Mathf.Max(1, frames)) + " mean unscaledDeltaTime " + F(sumUnscaled / Mathf.Max(1, frames)));
        log.AppendLine("render clock " + F(capture.Clock) + " s; rendered frames " + capture.FramesRendered + "; error " + (capture.LastError ?? "none"));
        capture.Finish();
        Report = log.ToString();
        Done = true;
    }
}
