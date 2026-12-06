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
        public bool IsValid { get { return source != null && owner != null && owner.Serial(source) == serial; } }
        public bool IsPlaying { get { return IsValid && source.isPlaying; } }
        public AudioSource Source { get { return IsValid ? source : null; } }
        public void Stop() { if (IsValid) source.Stop(); }
    }

    readonly List<AudioSource> pool = new List<AudioSource>();
    readonly Dictionary<AudioSource, int> serials = new Dictionary<AudioSource, int>();
    readonly Dictionary<FtfAudioCue, int> last = new Dictionary<FtfAudioCue, int>();
    System.Random rng;
    int plays;

    public int Plays { get { return plays; } }
    public int PoolCount { get { return pool.Count; } }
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

    AudioSource Acquire()
    {
        foreach (var s in pool) if (!s.isPlaying) return s;
        return NewSource();
    }

    /// <summary>Plays `cue`; position null = 2D at the player's transform. Returns an invalid handle if the cue has no clip.</summary>
    public Handle PlayCue(FtfAudioCue cue, Vector3? position = null, string note = null)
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
        s.Play();
        plays++;
        FtfAudioEventLog.Log(cue.name, s.clip.name, gainDb, pitch, position, cue.group != null ? cue.group.name : "", "", note);
        return new Handle { source = s, serial = serials[s], owner = this };
    }
}
