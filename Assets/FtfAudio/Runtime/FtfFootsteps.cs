// FtfFootsteps.cs  -  footsteps (S§5): plays one step per FtfHeadBob.Stepped event (S§5.1: two per lateral bob cycle, none while standing
// or flying).
//   * surface (S§5.2): RaycastAll down from the feet object + 0.9 m (capsule centre), max 1.5 m, QueryTriggerInteraction.Collide, sorted by
//     distance; the first hit whose collider.sharedMaterial is in the FtfSurfaceMap decides; no mapped hit = map.defaultSet (Wood), never silent.
//   * clip, pitch, gain (S§5.4): FtfAudioMath.DrawStep from ONE seeded System.Random (three draws per step, always): uniform clip excluding the
//     last clip of that surface, pitch uniform 0.97-1.03, gain uniform +-1.0 dB. `ep1Exact` (key 8): repeats allowed, pitch 1, gain 0.
//   * playback (S§5.4): pooled AudioSources, Play() (not PlayOneShot), Body2D preset (S§3), leaf "Footsteps" (S§2.1).
//   * level (S§5.5): volume = 10^((stepBaseDb + stepGainDb + jitter) / 20), stepBaseDb = the calibrated level of the step set against the
//     S§0 anchor (AM2 render), stepGainDb = evening 0 / night -10.4 (profile), sprint uses the same gain.
// Every step is logged (FtfAudioEventLog, cue "step"): gainDb = the jitter offset in dB (A-JIT reads it as such, S§11.3), pitch = the pitch
// actually set, position = the feet, surface, note = "foot, speed, minspd, sprint, idx, level dB, volume". minspd = the lowest horizontal speed seen
// since the previous step (AM2 Lead condition 5: A-INT selects "constant speed" intervals by this measurement, not by a time window).
// Stem renders (AM2 Lead condition 2): a step starts muted when FtfAudioStem says its group is not the audible stem.
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.Audio;

[DisallowMultipleComponent]
public class FtfFootsteps : MonoBehaviour
{
    [Header("Wiring")]
    [Tooltip("The walking rig's FtfHeadBob: its Stepped event drives the steps (S§5.1).")]
    public FtfHeadBob headBob;
    [Tooltip("The object whose position is the feet (the viewer). This transform when empty.")]
    public Transform feet;
    public FtfSurfaceMap map;
    [Tooltip("Body2D (S§3).")]
    public FtfAudioSourcePreset preset;
    [Tooltip("Gives stepBaseDb / stepGainDb (S§5.5).")]
    public FtfAmbienceProfile profile;
    [Tooltip("Mixer leaf (S§2.1).")]
    public string group = "Footsteps";
    [Tooltip("AM4c RB-5: layers the surface raycast (S§5.2) may hit. Default Everything = the former ~0, so the Look Lab behaves as before; a game narrows it to its floor layers.")]
    public LayerMask surfaceMask = ~0;
    AudioMixerGroup cachedGroup; FtfAudioRoot cachedRoot; string cachedGroupName;

    [Header("Behaviour")]
    [Tooltip("S§5.4 / key 8: Ep 1 behaviour: repeats allowed, no pitch or gain jitter.")]
    public bool ep1Exact = false;
    [Tooltip("Seed of the step RNG (renders repeat, S§5.4).")]
    public int seed = 2401;
    public int poolSize = 4;
    [Tooltip("S§5.2: ray origin height above the feet object (capsule centre) and range.")]
    public float rayHeight = 0.9f, rayRange = 1.5f;

    public string LastSurface { get; private set; }
    public string LastClip { get; private set; }
    public int Steps { get; private set; }
    public int LastIndex { get; private set; }

    readonly List<AudioSource> pool = new List<AudioSource>();
    readonly Dictionary<FtfFootstepSet, int> lastClip = new Dictionary<FtfFootstepSet, int>();
    System.Random rng;
    FtfHeadBob subscribed;
    float minSpeedSince = float.PositiveInfinity;
    static readonly RaycastHit[] hitBuf = new RaycastHit[32];

    Transform Feet { get { return feet != null ? feet : transform; } }

    /// <summary>Re-seeds the RNG and forgets the last clip of every surface (renders call it at t = 0).</summary>
    public void SetSeed(int s) { seed = s; rng = new System.Random(s); lastClip.Clear(); }

    /// <summary>Key 8 (S§10.3): toggles ep1Exact; returns the new value.</summary>
    public bool ToggleEp1Exact() { ep1Exact = !ep1Exact; FtfAudioEventLog.Mark("ep1Exact", ep1Exact ? "on" : "off"); return ep1Exact; }

    void Awake()
    {
        if (rng == null) rng = new System.Random(seed);
        for (int i = 0; i < poolSize; i++) NewSource();
    }

    void OnEnable()
    {
        minSpeedSince = float.PositiveInfinity;
        if (headBob != null) { headBob.Stepped += OnStepped; subscribed = headBob; }
        else Debug.LogWarning("FtfFootsteps: no FtfHeadBob assigned, no steps");
        FtfAudioEventLog.Speed = () => subscribed != null ? subscribed.Speed : 0f;
    }

    void OnDisable()
    {
        if (subscribed != null) subscribed.Stepped -= OnStepped;
        subscribed = null;
        FtfAudioEventLog.Speed = null;
    }

    // The lowest speed since the previous step: sampled every frame after the walker has set it (LateUpdate), and at the step itself.
    void LateUpdate()
    {
        if (subscribed != null && subscribed.Speed < minSpeedSince) minSpeedSince = subscribed.Speed;
    }

    AudioSource NewSource()
    {
        var go = new GameObject("Step_" + pool.Count); go.transform.SetParent(transform, false);
        var s = go.AddComponent<AudioSource>(); s.playOnAwake = false;
        pool.Add(s);
        return s;
    }

    AudioSource Acquire()
    {
        foreach (var s in pool) if (!s.isPlaying) return s;
        return NewSource();
    }

    /// <summary>S§5.2: the footstep set under the feet (mapped PhysicMaterial, else the default set; null only when the map has no default).</summary>
    public FtfFootstepSet FindSurface()
    {
        if (map == null) return null;
        var origin = Feet.position + Vector3.up * rayHeight;
        int n = Physics.RaycastNonAlloc(origin, Vector3.down, hitBuf, rayRange, surfaceMask, QueryTriggerInteraction.Collide);
        // sorted by distance (S§5.2); the buffer is tiny, insertion sort
        for (int i = 1; i < n; i++) { var h = hitBuf[i]; int j = i - 1; while (j >= 0 && hitBuf[j].distance > h.distance) { hitBuf[j + 1] = hitBuf[j]; j--; } hitBuf[j + 1] = h; }
        for (int i = 0; i < n; i++)
        {
            var set = map.Find(hitBuf[i].collider.sharedMaterial);
            if (set != null) return set;
        }
        return map.defaultSet;
    }

    void OnStepped(FtfStepEvent e) { PlayStep(e); }

    /// <summary>One step now (the Stepped handler; tests and renders may call it too). Returns false when there was nothing to play.</summary>
    public bool PlayStep(FtfStepEvent e)
    {
        var set = FindSurface();
        if (set == null || set.clips == null || set.clips.Length == 0) return false;
        if (rng == null) rng = new System.Random(seed);
        int last; if (!lastClip.TryGetValue(set, out last)) last = -1;
        double u1 = rng.NextDouble(), u2 = rng.NextDouble(), u3 = rng.NextDouble();      // always three draws: the stream does not depend on ep1Exact
        var d = FtfAudioMath.DrawStep(set.clips.Length, last, u1, u2, u3, ep1Exact);
        if (d.index < 0 || set.clips[d.index] == null) return false;
        lastClip[set] = d.index;

        float baseDb = profile != null ? profile.stepBaseDb : 0f, profDb = profile != null ? profile.stepGainDb : 0f;
        float levelDb = FtfAudioMath.StepLevelDb(baseDb, profDb, d.gainOffsetDb);
        var s = Acquire();
        if (preset != null) preset.Apply(s);
        else { s.spatialBlend = 0f; s.priority = 64; }
        var root = FtfAudioRoot.Current;
        // AM4c RB-6: the mixer group is looked up once per (root, name), not with FindMatchingGroups (a new array) on every step
        if (root != cachedRoot || group != cachedGroupName) { cachedRoot = root; cachedGroupName = group; cachedGroup = root != null ? root.Group(group) : null; }
        s.outputAudioMixerGroup = cachedGroup;
        s.clip = set.clips[d.index]; s.loop = false; s.mute = FtfAudioStem.Muted(group);       // muted BEFORE Play(): no leak into other stems
        float vol = Mathf.Min(1f, FtfAudioMath.DbToLin(levelDb) * (preset != null ? preset.volume : 1f));
        s.volume = vol;
        s.pitch = d.pitch;
        s.Play();
        float minSpd = Mathf.Min(minSpeedSince, e.speed); minSpeedSince = float.PositiveInfinity;
        Steps++; LastSurface = set.surface; LastClip = s.clip.name; LastIndex = d.index;
        if (FtfAudioEventLog.Active)      // AM4c RB-6: the note string and the clip name are built only when the event log is on
        FtfAudioEventLog.Log("step", s.clip.name, d.gainOffsetDb, d.pitch, Feet.position, group, set.surface,
            "foot " + e.foot + " speed " + e.speed.ToString("0.##", CultureInfo.InvariantCulture) + " minspd " + minSpd.ToString("0.###", CultureInfo.InvariantCulture) + " sprint " + (e.sprinting ? 1 : 0) + " idx " + e.index +
            " level " + FtfAudioMath.LinToDb(vol).ToString("0.##", CultureInfo.InvariantCulture) + " dB vol " + vol.ToString("0.#####", CultureInfo.InvariantCulture) + (ep1Exact ? " ep1Exact" : ""));
        return true;
    }
}
