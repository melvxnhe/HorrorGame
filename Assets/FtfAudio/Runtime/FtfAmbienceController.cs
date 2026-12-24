// FtfAmbienceController.cs  -  the ambience of one scene (S§4.2-S§4.4), driven by an FtfAmbienceProfile:
//   * 2D bed (Bed2D, Beds leaf, loop): loud / quiet level by the LISTENER position against the FtfAudioZone boxes (S§4.3), level change
//     = linear-in-dB ramp 0.75 s from the current level (FtfAudioMath.DbRamp); ForceOtherLevel() flips the level (key 7, S§10.3).
//     Evening: starts at scene load with a 3.0 s fade-in (linear in dB from -40 dB, silent before the start); night: starts at
//     t = 5.5 s with the same fade-in (S§4.2, KS§4.3). Time base of the start delay: Time.unscaledTime since the ambience began (Time.deltaTime is clamped to 0.333 s after a long first frame, AM2); the fade-in runs on Time.timeSinceLevelLoad (real time in the tap renders, DECISIONS A5).
//   * night opening drone (Underscore preset, once, no loop) at t = 0 (S§4.2);
//   * room hum (RoomHum3D, loop) at the assigned anchor; alarm clock (Prop3D, loop) at its anchor, AlarmToggle() = key R (S§10.3):
//     start = amplitude fade 0 -> max over 15 s (S§4.2), stop = immediate Stop + the "alarm off" click cue;
//   * cars: FtfVehicleSpawner components (evening only), SetCarsEnabled(bool) = the render flag "cars off" (S§11.1).
// The press of a key is NOT handled here: the demo calls the public methods.
// Events logged (FtfAudioEventLog): bed / drone / hum plays, zone and level changes (+ target dB), alarm start/stop.
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.Audio;

[DisallowMultipleComponent]
public class FtfAmbienceController : MonoBehaviour
{
    [Header("Wiring")]
    public FtfAmbienceProfile profile;
    [Tooltip("Preset assets (S§3): Bed2D, Underscore, RoomHum3D, Prop3D, Vehicle3D.")]
    public FtfAudioSourcePreset bedPreset, underscorePreset, humPreset, propPreset, vehiclePreset;
    public Transform humAnchor, alarmAnchor;
    [Tooltip("AM4c RB-5: where the night drone plays (S§4.2). Empty = the profile's dronePosition (the Look Lab value), so nothing changes there; a game puts the drone on its own object.")]
    public Transform droneAnchor;
    public FtfVehicleSpawner[] spawners = new FtfVehicleSpawner[0];
    [Tooltip("Plays the alarm-off click; FtfAudioPlayer.Current when empty.")]
    public FtfAudioPlayer player;
    [Tooltip("true: the ambience (drone, hum, bed clock) starts in Start, as in the game. false: nothing plays until BeginAmbience() " +
             "(the n-open render starts its capture first, so the drone onset and the bed start are both on the WAV, AM1 condition 2).")]
    public bool autoStart = true;
    /// <summary>Overrides `autoStart` for every controller of the next scene loads (set before the scene loads; the audio capture does it for
    /// the n-open render so its tap is running before the drone plays). Default false: nothing changes in a game.</summary>
    public static bool deferAutoStart;

    public enum AlarmPhase { Off, Ramping, Full }

    AudioSource bedSrc, droneSrc, humSrc, alarmSrc;
    FtfAudioMath.DbRamp ramp;
    bool forced, bedStarted, alarmOn, carsOn = true;
    float alarmT, bedStartTime, quietOffset, ambienceT0;
    bool begun;
    FtfAudioZone zone;
    bool inQuiet;
    AudioListener listenerCache;

    // ---- read-only state for the F1 panel
    public bool InQuietZone { get { return inQuiet; } }
    public string ZoneName { get { return zone != null ? zone.name : "Loud (default)"; } }
    public float BedDb { get { return ramp != null ? ramp.Db : FtfAudioMath.SilentDb; } }
    public float BedTargetDb { get { return ramp != null ? ramp.Target : FtfAudioMath.SilentDb; } }
    public bool Forced { get { return forced; } }
    public bool Begun { get { return begun; } }
    public bool BedPlaying { get { return bedSrc != null && bedSrc.isPlaying; } }
    public AlarmPhase Alarm { get { return !alarmOn ? AlarmPhase.Off : (alarmT >= (profile != null ? profile.alarmFadeSeconds : 15f) ? AlarmPhase.Full : AlarmPhase.Ramping); } }
    public bool CarsEnabled { get { return carsOn; } }
    public int CarsActive { get { int n = 0; foreach (var s in spawners) if (s != null) n += s.ActiveCars; return n; } }
    public AudioSource BedSource { get { return bedSrc; } }

    static string F(float v) { return v.ToString("0.##", CultureInfo.InvariantCulture); }

    AudioMixerGroup G(string name) { var r = FtfAudioRoot.Current; return r != null ? r.Group(name) : null; }

    AudioSource MakeSource(GameObject go, FtfAudioSourcePreset preset, string group, AudioClip clip, bool loop)
    {
        var s = go.GetComponent<AudioSource>(); if (s == null) s = go.AddComponent<AudioSource>();
        if (preset != null) preset.Apply(s);
        s.outputAudioMixerGroup = G(group);
        s.clip = clip; s.loop = loop; s.playOnAwake = false; s.volume = 0f;
        return FtfAudioDevice.Keep(s);
    }

    GameObject Child(string name, Vector3? worldPos)
    {
        var go = new GameObject(name); go.transform.SetParent(transform, false);
        if (worldPos.HasValue) go.transform.position = worldPos.Value;
        return go;
    }

    void Start()
    {
        if (profile == null) { Debug.LogWarning("FtfAmbienceController: no profile"); enabled = false; return; }
        quietOffset = profile.quietOffsetDb;
        var p = profile;
        // bed
        bedSrc = MakeSource(Child("Bed", null), bedPreset, p.bedsGroup, p.bed, true);
        UpdateZone(false);
        ramp = new FtfAudioMath.DbRamp(TargetDb());
        bedStartTime = p.bedStartDelay;
        // alarm clock (silent until AlarmToggle)
        if (p.alarmClip != null && alarmAnchor != null) alarmSrc = MakeSource(alarmAnchor.gameObject, propPreset, p.propsGroup, p.alarmClip, true);
        // cars
        for (int i = 0; i < spawners.Length; i++)
        {
            var sp = spawners[i]; if (sp == null) continue;
            sp.clip = p.carClip; sp.group = G(p.positionalGroup); sp.preset = vehiclePreset; sp.levelDb = p.carDb;
            sp.Restart(p.carSeed + i);
            sp.spawningEnabled = p.carsEnabled && carsOn;
        }
        if (!p.carsEnabled) carsOn = false;
        if (autoStart && !deferAutoStart) DoBegin(Time.unscaledTime);          // time base: real time since the start (see Update)
        ApplyBedVolume();
    }

    /// <summary>Starts the ambience when `autoStart` was off (S§4.2): the drone at t = 0, the room hum, and the bed after `bedStartDelay`
    /// seconds counted from this call. No-op when it has begun already.</summary>
    public void BeginAmbience() { DoBegin(Time.unscaledTime); }

    /// <summary>Seconds since the ambience began, on real (unscaled) time: Time.deltaTime is clamped to maximumDeltaTime (0.333 s), so after a long first
    /// frame (the scene load hitch, 0.7 s in the n-open render) the game clock lags the audio clock and a 5.5 s bed delay would end 5.86 s after the drone on the WAV.</summary>
    float SinceBegin { get { return Time.unscaledTime - ambienceT0; } }

    void DoBegin(float t0)
    {
        if (begun || profile == null) return;
        begun = true; ambienceT0 = t0;
        var p = profile;
        // drone (night only: clip present), plays once at t = 0
        if (p.drone != null)
        {
            Vector3 dronePos = droneAnchor != null ? droneAnchor.position : p.dronePosition;
            droneSrc = MakeSource(Child("Drone", dronePos), underscorePreset, p.underscoreGroup, p.drone, false);
            droneSrc.volume = Mathf.Min(1f, FtfAudioMath.DbToLin(p.droneDb));
            droneSrc.Play();
            FtfAudioEventLog.Log("drone", p.drone.name, p.droneDb, 1f, dronePos, p.underscoreGroup, "", "play t=" + F(SinceBegin));
        }
        // room hum
        if (p.hum != null && humAnchor != null)
        {
            humSrc = MakeSource(humAnchor.gameObject, humPreset, p.positionalGroup, p.hum, true);
            humSrc.volume = Mathf.Min(1f, FtfAudioMath.DbToLin(p.humDb));
            humSrc.Play();
            FtfAudioEventLog.Log("hum", p.hum.name, p.humDb, 1f, humAnchor.position, p.positionalGroup, "", "play loop");
        }
        if (p.bedStartDelay <= 0f) StartBed();
    }

    void StartBed()
    {
        if (bedStarted || bedSrc == null || bedSrc.clip == null) return;
        bedSrc.volume = 0f;
        bedSrc.Play(); bedStarted = true; bedStartTime = Time.timeSinceLevelLoad;
        FtfAudioEventLog.Log("bed", bedSrc.clip.name, ramp.Db, 1f, null, profile.bedsGroup, "", "play t=" + F(SinceBegin) + " fadeIn " + F(profile.fadeInSeconds) + " s");
    }

    float TargetDb() { return (inQuiet != forced ? profile.bedLoudDb + quietOffset : profile.bedLoudDb) + bedOffset; }

    /// <summary>Extra bed level in dB on top of the zone level (0 = unchanged, so every Look Lab render stays identical). The game's town
    /// layer passes the offset of the building the listener is in; the change ramps like a zone change (S§4.2, 0.75 s linear in dB).</summary>
    public void SetBedOffset(float db)
    {
        if (float.IsNaN(db) || Mathf.Approximately(db, bedOffset)) return;
        bedOffset = db;
        if (ramp == null || profile == null) return;                  // Start() reads TargetDb() with the offset in it
        ramp.RetargetFromCurrent(TargetDb(), profile.rampSeconds);
        FtfAudioEventLog.Mark("bedoffset", F(db) + " dB, target " + F(ramp.Target) + " dB");
    }
    public float BedOffset { get { return bedOffset; } }
    float bedOffset;

    /// <summary>Listener position the zones are tested against: the follower, else the single enabled AudioListener.</summary>
    public Vector3 ListenerPosition()
    {
        if (FtfListenerFollower.Current != null) return FtfListenerFollower.Current.transform.position;
        if (listenerCache == null) listenerCache = FindFirstObjectByType<AudioListener>();
        return listenerCache != null ? listenerCache.transform.position : Vector3.zero;
    }

    void UpdateZone(bool log)
    {
        var z = FtfAudioZone.FindQuiet(ListenerPosition());
        bool q = z != null;
        if (z != zone || q != inQuiet)
        {
            zone = z; inQuiet = q;
            if (log && ramp != null)
            {
                ramp.RetargetFromCurrent(TargetDb(), profile.rampSeconds);
                FtfAudioEventLog.Mark("zone", ZoneName + (q ? " quiet" : " loud") + " target " + F(ramp.Target) + " dB");
            }
        }
    }

    /// <summary>Key 7 (S§10.3): forces the other bed level (quiet &lt;-&gt; loud), ramp 0.75 s. Press again to undo.</summary>
    public void ForceOtherLevel()
    {
        forced = !forced;
        if (ramp != null) ramp.RetargetFromCurrent(TargetDb(), profile.rampSeconds);
        FtfAudioEventLog.Mark("level", (forced ? "forced " : "released ") + (inQuiet != forced ? "quiet" : "loud") + " target " + F(TargetDb()) + " dB");
    }

    /// <summary>Render flag "cars off" (S§11.1). Off also removes cars already on the road.</summary>
    public void SetCarsEnabled(bool on)
    {
        carsOn = on && profile != null && profile.carsEnabled;
        foreach (var s in spawners) { if (s == null) continue; s.spawningEnabled = carsOn; if (!carsOn) s.ClearCars(); }
    }

    /// <summary>Re-seeds every spawner from the profile seed (renders call it at t = 0 so the car schedule is relative to the capture start).</summary>
    public void RestartCars()
    {
        for (int i = 0; i < spawners.Length; i++) if (spawners[i] != null) { spawners[i].ClearCars(); spawners[i].Restart(profile.carSeed + i); }
    }

    /// <summary>Key 6: one car now (first spawner). Returns false when there are no spawners or cars are disabled.</summary>
    public bool SpawnCarNow()
    {
        if (!carsOn) return false;
        foreach (var s in spawners) if (s != null) return s.SpawnNow() != null;
        return false;
    }

    /// <summary>Key R (S§10.3): alarm start (amplitude fade 0 -> max over 15 s) or stop (+ the off click).</summary>
    public void AlarmToggle()
    {
        if (alarmSrc == null) return;
        var p = profile;
        if (!alarmOn)
        {
            alarmOn = true; alarmT = 0f;
            alarmSrc.volume = 0f; alarmSrc.Play();
            FtfAudioEventLog.Log("alarm", p.alarmClip.name, p.alarmMaxDb, 1f, alarmAnchor.position, p.propsGroup, "", "start fade " + F(p.alarmFadeSeconds) + " s");
        }
        else
        {
            alarmOn = false; alarmSrc.Stop(); alarmSrc.volume = 0f;
            FtfAudioEventLog.Mark("alarm", "stop at " + F(alarmT) + " s");
            var pl = player != null ? player : FtfAudioPlayer.Current;
            if (pl != null && p.alarmOffCue != null) pl.PlayCue(p.alarmOffCue, alarmAnchor.position, "alarm off");
        }
    }

    void ApplyBedVolume()
    {
        if (bedSrc == null) return;
        if (!bedStarted) { bedSrc.volume = 0f; return; }
        float since = Time.timeSinceLevelLoad - bedStartTime;
        float lin = FtfAudioMath.BedGainLin(ramp.Db, profile.fadeInSeconds, since);
        bedSrc.volume = Mathf.Min(1f, lin);
    }

    void Update()
    {
        if (profile == null) return;
        float dt = Time.deltaTime;
        UpdateZone(true);
        ramp.Step(dt);
        if (begun && !bedStarted && profile.bedStartDelay > 0f && SinceBegin >= profile.bedStartDelay) StartBed();
        ApplyBedVolume();
        if (alarmOn && alarmSrc != null)
        {
            alarmT += dt;
            alarmSrc.volume = Mathf.Min(1f, FtfAudioMath.AlarmGain(FtfAudioMath.DbToLin(profile.alarmMaxDb), profile.alarmFadeSeconds, alarmT));
        }
    }
}
