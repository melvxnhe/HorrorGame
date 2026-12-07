// FtfAudioPlayer.cs  -  pool of AudioSources for one-shot cues (S§1): PlayCue(cue, position?, note) -> handle. 2D when the position
// is null, else a source placed there. Picks the clip, pitch and gain jitter with ONE seeded System.Random, so a render repeats
// exactly (S§4.4/S§11.1). Every play is written to FtfAudioEventLog (cue, clip, gainDb, pitch, position, group, listener position).
using System;
using System.Collections.Generic;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfAudioPlayer : MonoBehaviour
{
    [Tooltip("Pooled sources created at start; the pool grows when all are busy.")]
    public int poolSize = 16;
    public int seed = 12345;

    public static FtfAudioPlayer Current { get; private set; }

    /// <summary>Handle of a played cue; Stop() ends it (no-op when the pooled source was reused meanwhile).</summary>
    public struct Handle
    {
        internal AudioSource source; internal int serial; internal FtfAudioPlayer owner;
        /// <summary>The DSP time the scheduled start was really handed to PlayScheduled (after the lead guard in Start; -1 for PlayCue).</summary>
        public double StartDsp { get; internal set; }
        public bool IsValid { get { return source != null && owner != null && owner.Serial(source) == serial; } }
        /// <summary>True while the sound plays or is scheduled and has not started yet.</summary>
        public bool IsPlaying { get { return IsValid && (source.isPlaying || owner.Pending(source)); } }
        public AudioSource Source { get { return IsValid ? source : null; } }
        public void Stop() { if (IsValid) { source.Stop(); owner.scheduledEnd.Remove(source); } }
    }

    readonly List<AudioSource> pool = new List<AudioSource>();
    readonly Dictionary<AudioSource, int> serials = new Dictionary<AudioSource, int>();
    readonly Dictionary<FtfAudioCue, int> last = new Dictionary<FtfAudioCue, int>();
    System.Random rng;
    int plays;

    public int Plays { get { return plays; } }
    public int PoolCount { get { return pool.Count; } }
    internal bool Pending(AudioSource s) { double until; return scheduledEnd.TryGetValue(s, out until) && until > AudioSettings.dspTime; }
    internal int Serial(AudioSource s) { int v; return serials.TryGetValue(s, out v) ? v : -1; }

    /// <summary>Re-seeds the RNG (clears the no-repeat memory).</summary>
    public void SetSeed(int s) { seed = s; rng = new System.Random(s); last.Clear(); }

    void Awake()
    {
        if (rng == null) rng = new System.Random(seed);
        for (int i = 0; i < poolSize; i++) NewSource();
    }
    void OnEnable() { Current = this; }
    void OnDisable() { if (Current == this) Current = null; }

    AudioSource NewSource()
    {
        var go = new GameObject("Pooled_" + pool.Count); go.transform.SetParent(transform, false);
        var s = go.AddComponent<AudioSource>(); s.playOnAwake = false;
        pool.Add(s); serials[s] = 0;
        return s;
    }

    readonly Dictionary<AudioSource, double> scheduledEnd = new Dictionary<AudioSource, double>();

    AudioSource Acquire()
    {
        double now = AudioSettings.dspTime;
        foreach (var s in pool)
        {
            double until;
            if (scheduledEnd.TryGetValue(s, out until) && until > now) continue;       // a scheduled start that has not played out yet
            if (!s.isPlaying) return s;
        }
        return NewSource();
    }

    /// <summary>Length in seconds of one DSP block (the smallest lead a scheduled start needs to land on an exact sample).</summary>
    public static double BlockSeconds
    {
        get { int len, n; AudioSettings.GetDSPBufferSize(out len, out n); int sr = AudioSettings.outputSampleRate; return sr > 0 ? (double)len / sr : 0.0213; }
    }

    /// <summary>Plays `cue`; position null = 2D at the player's transform. Returns an invalid handle if the cue has no clip.</summary>
    public Handle PlayCue(FtfAudioCue cue, Vector3? position = null, string note = null) { return Start(cue, position, note, -1.0); }

    /// <summary>Same as PlayCue, but the sound starts at the DSP time `dspTime` (AudioSource.PlayScheduled: sample accurate, S§11.3 A-X / A-NOTIF 20 ms,
    /// DECISIONS A15). The event row is stamped with that start time on the log clock (FtfAudioEventLog.ClockOfDsp) and carries the DSP time in its note.
    /// A `dspTime` less than 1.5 DSP blocks ahead at the call is moved later by whole blocks to 2 blocks ahead (AM4 lead guard); Handle.StartDsp is the
    /// time used. Handle.Stop() also cancels a start that has not happened yet.</summary>
    public Handle PlayCueScheduled(FtfAudioCue cue, double dspTime, Vector3? position = null, string note = null) { return Start(cue, position, note, dspTime); }

    Handle Start(FtfAudioCue cue, Vector3? position, string note, double dsp)
    {
        if (cue == null) return default(Handle);
        if (rng == null) rng = new System.Random(seed);
        int lastIdx; if (!last.TryGetValue(cue, out lastIdx)) lastIdx = -1;
        int idx = cue.Pick(lastIdx, rng.NextDouble());
        if (idx < 0 || cue.clips[idx] == null) return default(Handle);
        last[cue] = idx;
        float pitch = FtfAudioMath.Lerp(cue.pitchRange.x, cue.pitchRange.y, rng.NextDouble());
        float gainDb = cue.gainDb + FtfAudioMath.Lerp(cue.gainJitterDb.x, cue.gainJitterDb.y, rng.NextDouble());

        var s = Acquire();
        serials[s] = serials[s] + 1;
        if (cue.preset != null) cue.preset.Apply(s);
        s.outputAudioMixerGroup = cue.group;
        s.clip = cue.clips[idx];
        s.loop = false;
        float vol = FtfAudioMath.DbToLin(gainDb) * (cue.preset != null ? cue.preset.volume : 1f);
        s.volume = Mathf.Min(1f, vol);
        s.pitch = pitch;
        s.mute = FtfAudioStem.Muted(cue.group != null ? cue.group.name : null);       // stem renders: start muted (AM2 Lead condition 2)
        if (position.HasValue) { s.transform.position = position.Value; if (cue.preset == null) s.spatialBlend = 1f; }
        else { s.transform.localPosition = Vector3.zero; if (cue.preset == null) s.spatialBlend = 0f; }
        if (dsp >= 0.0)
        {
            // Lead guard (AM4, A61): the caller read dspTime earlier in the frame; if the DSP clock moved on since, so that less than 1.5 blocks
            // are left, the start could only land a block late while the row says otherwise (AM4 n-x: X pressed on a block boundary, the
            // heartbeat started 21.3 ms after its stamp). Move it later by whole blocks to >= 2 blocks ahead and stamp the moved time;
            // the sound starts in the same block it would have reached anyway. Callers stamp their own rows with Handle.StartDsp.
            double now = AudioSettings.dspTime, blk = BlockSeconds, asked = dsp;
            if (blk > 0.0 && dsp - now < 1.5 * blk) dsp += Math.Ceiling((now + 2.0 * blk - dsp) / blk - 1e-6) * blk;
            s.PlayScheduled(dsp);
            scheduledEnd[s] = Math.Max(dsp, now) + s.clip.length / Math.Max(0.01f, Mathf.Abs(pitch)) + 0.05;
            var ci = System.Globalization.CultureInfo.InvariantCulture;
            string n = "scheduled dsp " + dsp.ToString("0.0000", ci) + " (" + (dsp - now).ToString("0.0000", ci) + " s ahead"
                     + (dsp != asked ? "; asked dsp " + asked.ToString("0.0000", ci) + " had " + ((asked - now) * 1000.0).ToString("0.0", ci) + " ms left, moved " + Math.Round((dsp - asked) / blk) + " block(s) later" : "")
                     + ")" + (note != null ? "; " + note : "");
            plays++;
            FtfAudioEventLog.LogAt(FtfAudioEventLog.ClockOfDsp(dsp), cue.name, s.clip.name, gainDb, pitch, position, cue.group != null ? cue.group.name : "", "", n);
            return new Handle { source = s, serial = serials[s], owner = this, StartDsp = dsp };
        }
        scheduledEnd.Remove(s);
        s.Play();
        plays++;
        FtfAudioEventLog.Log(cue.name, s.clip.name, gainDb, pitch, position, cue.group != null ? cue.group.name : "", "", note);
        return new Handle { source = s, serial = serials[s], owner = this, StartDsp = -1.0 };
    }
}
