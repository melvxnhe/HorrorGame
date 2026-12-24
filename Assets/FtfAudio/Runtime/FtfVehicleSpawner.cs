// FtfVehicleSpawner.cs  -  cars passing on a line (S§4.4, Ep 1 KS§3). Each spawner waits Random.Range(10, 60) s (uniform), spawns
// ONE car GameObject with a Vehicle3D AudioSource playing a steady mono drive loop (no baked pass-by: the approach comes from rolloff and
// Doppler), at a random speed 4-15 m/s in a random direction along the line (default x -60..+80 at z -14, y 0.5), and destroys it at
// the line end. Seeded System.Random (seed from the profile) so renders repeat. Doppler guard (S§10.2, S§14 R6): on
// FtfListenerFollower.ListenerTeleported the moving sources set dopplerLevel 0 for two frames, then back to the preset value.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Audio;

[DisallowMultipleComponent]
public class FtfVehicleSpawner : MonoBehaviour
{
    [Header("Line (S§4.4, world metres)")]
    public Vector3 lineStart = new Vector3(-60f, 0.5f, -14f);
    public Vector3 lineEnd = new Vector3(80f, 0.5f, -14f);
    [Header("Sound (filled from the profile by FtfAmbienceController)")]
    public AudioClip clip;
    public AudioMixerGroup group;
    public FtfAudioSourcePreset preset;
    public float levelDb = -0.6f;
    public int seed = 4401;
    public bool spawningEnabled = true;

    public class Car { public GameObject go; public AudioSource src; public Vector3 dir; public float speed; public float travelled, length; public int dopplerOffFrames; public float dopplerLevel; }
    readonly List<Car> cars = new List<Car>();
    System.Random rng;
    float wait = -1f;
    int spawned;
    public int ActiveCars { get { return cars.Count; } }
    public int Spawned { get { return spawned; } }
    public float SecondsToNext { get { return wait; } }

    void OnEnable() { FtfListenerFollower.ListenerTeleported += OnTeleport; }
    void OnDisable() { FtfListenerFollower.ListenerTeleported -= OnTeleport; }

    /// <summary>Re-seeds and restarts the wait (the controller calls it after filling the fields).</summary>
    public void Restart(int newSeed) { seed = newSeed; rng = new System.Random(seed); wait = FtfAudioMath.CarWaitSeconds(rng.NextDouble()); }

    void Start() { if (rng == null) Restart(seed); }

    void OnTeleport()
    {
        int n = 0;
        foreach (var c in cars) { if (c.src == null) continue; c.src.dopplerLevel = 0f; c.dopplerOffFrames = 2; n++; }
        GuardTriggers++; GuardedSources += n;
        FtfAudioEventLog.Mark("doppler", "guard: listener teleported, " + n + " moving source(s) at dopplerLevel 0 for 2 frames (S§10.2, R6)");
    }

    /// <summary>How many listener jumps the Doppler guard handled and how many moving sources it zeroed (F1 panel, AR-RIG-opt report).</summary>
    public int GuardTriggers { get; private set; }
    public int GuardedSources { get; private set; }

    public void ClearCars()
    {
        foreach (var c in cars) if (c.go != null) Destroy(c.go);
        cars.Clear();
    }

    void Update()
    {
        if (rng == null) Restart(seed);
        float dt = Time.deltaTime;
        if (spawningEnabled)
        {
            wait -= dt;
            if (wait <= 0f) { SpawnNow(); wait = FtfAudioMath.CarWaitSeconds(rng.NextDouble()); }
        }
        for (int i = cars.Count - 1; i >= 0; i--)
        {
            var c = cars[i];
            if (c.go == null) { cars.RemoveAt(i); continue; }
            float step = c.speed * dt;
            c.go.transform.position += c.dir * step;
            c.travelled += step;
            if (c.dopplerOffFrames > 0 && --c.dopplerOffFrames == 0 && c.src != null) c.src.dopplerLevel = c.dopplerLevel;
            if (c.travelled >= c.length) { Destroy(c.go); cars.RemoveAt(i); }
        }
    }

    /// <summary>Spawns one car now (key 6). Uses the seeded RNG for speed and direction.</summary>
    public Car SpawnNow()
    {
        if (rng == null) Restart(seed);
        if (clip == null) return null;
        float speed = FtfAudioMath.CarSpeed(rng.NextDouble());
        bool forward = rng.NextDouble() < 0.5;
        Vector3 a = forward ? lineStart : lineEnd, b = forward ? lineEnd : lineStart;
        var go = new GameObject("Car_" + spawned); go.transform.SetParent(transform, false);
        go.transform.position = a;
        var s = go.AddComponent<AudioSource>();
        if (preset != null) preset.Apply(s);
        s.outputAudioMixerGroup = group; s.clip = clip; s.loop = true;
        s.volume = Mathf.Min(1f, FtfAudioMath.DbToLin(levelDb));
        s.Play(); FtfAudioDevice.Keep(s);
        var car = new Car { go = go, src = s, dir = (b - a).normalized, speed = speed, length = (b - a).magnitude, dopplerLevel = preset != null ? preset.dopplerLevel : 1f };
        cars.Add(car); spawned++;
        if (FtfAudioEventLog.Active)      // AM4c RB-6: the note string is built only when the event log is on
        FtfAudioEventLog.Log("car", clip.name, levelDb, 1f, a, group != null ? group.name : "", "",
            "spawn " + (forward ? "+x" : "-x") + " speed " + speed.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " travel " +
            FtfAudioMath.CarTravelSeconds(car.length, speed).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " s");
        return car;
    }
}
