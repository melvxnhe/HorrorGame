// Minimal UnityEngine / FtfAudio stand-in so Assets/Iwatsuki/Scripts/IwTownClock.cs, IwTownSoundProfile.cs and IwTownSoundscape.cs
// compile and RUN outside the Editor (Tools/unity/tests/town_audio). Only the members those files touch. AudioSource is a simulated
// playhead (Advance(dt)): Play / Stop / time / timeSamples / loop, so the scheduler, the voice cap and the stop-at-zero rule can be
// tested. Not used by any Unity build.
using System;
using System.Collections.Generic;

namespace UnityEngine
{
    public class Object
    {
        public string name = "";
        public static T FindFirstObjectByType<T>() where T : Object { return null; }
    }
    public class Component : Object
    {
        internal GameObject go;
        public GameObject gameObject { get { return go; } }
        public Transform transform { get { return go.transform; } }
    }
    public class Behaviour : Component { public bool enabled = true; }
    public class MonoBehaviour : Behaviour { }
    public class ScriptableObject : Object { public static T CreateInstance<T>() where T : ScriptableObject, new() { return new T(); } }
    public sealed class GameObject : Object
    {
        public readonly Transform transform;
        public readonly List<Component> components = new List<Component>();
        public static readonly List<GameObject> All = new List<GameObject>();     // test: every object made (sources to advance)
        public GameObject(string n) { name = n; transform = new Transform(); transform.go = this; components.Add(transform); All.Add(this); }
        public T AddComponent<T>() where T : Component, new()
        {
            var c = new T(); c.go = this; components.Add(c);
            var m = typeof(T).GetMethod("OnEnable", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);
            if (m != null) m.Invoke(c, null);                                          // Unity calls OnEnable on AddComponent
            return c;
        }
        public T GetComponent<T>() where T : Component { foreach (var c in components) if (c is T) return (T)c; return null; }
    }
    public class Transform : Component
    {
        public Vector3 position;
        public float yaw;                                                              // test: rotation about y only (degrees)
        public Transform parent;
        public Vector3 InverseTransformPoint(Vector3 w)
        {
            float dx = w.x - position.x, dz = w.z - position.z, r = -yaw * (float)Math.PI / 180f, c = (float)Math.Cos(r), sn = (float)Math.Sin(r);
            return new Vector3(dx * c + dz * sn, w.y - position.y, -dx * sn + dz * c);
        }
        public void SetParent(Transform p, bool worldPositionStays) { parent = p; }
    }
    public class AudioListener : Behaviour { public static bool pause; }
    public enum AudioRolloffMode { Logarithmic, Linear, Custom }

    public class AudioClip : Object
    {
        public float length; public int samples; public int frequency = 48000;
        public static AudioClip Make(string n, float seconds) { return new AudioClip { name = n, length = seconds, samples = (int)(seconds * 48000) }; }
    }

    public class AudioSource : Behaviour
    {
        public AudioClip clip; public bool loop, playOnAwake, spatialize, bypassEffects, bypassListenerEffects, bypassReverbZones, ignoreListenerPause;
        public float spatialBlend, minDistance = 1f, maxDistance = 500f, spread, dopplerLevel = 1f, reverbZoneMix = 1f, pitch = 1f, panStereo;
        public int priority = 128;
        public AudioRolloffMode rolloffMode;
        public Audio.AudioMixerGroup outputAudioMixerGroup;
        float vol = 1f;
        public float volume { get { return vol; } set { vol = value < 0f ? 0f : value > 1f ? 1f : value; } }
        public bool isPlaying { get; private set; }
        public float time { get; set; }
        public int timeSamples
        {
            get { return clip == null || clip.length <= 0f ? 0 : (int)(time / clip.length * clip.samples); }
            set { time = clip == null || clip.samples <= 0 ? 0f : (float)value / clip.samples * clip.length; }
        }
        public int plays;                                   // test counter
        public void Play() { if (clip == null) return; isPlaying = true; plays++; }
        public void Stop() { isPlaying = false; time = 0f; }
        /// <summary>Test driver: moves the playhead like the audio thread would.</summary>
        public void Advance(float dt)
        {
            if (!isPlaying || clip == null) return;
            time += dt;
            if (time >= clip.length) { if (loop) time %= clip.length; else { isPlaying = false; time = 0f; } }
        }
    }

    public static class Time { public static float time, unscaledDeltaTime = 0.02f; }
    public static class Debug { public static int warnings; public static void Log(object o) { } public static void LogWarning(object o) { warnings++; } }

    public static class Mathf
    {
        public static float Abs(float v) { return Math.Abs(v); }
        public static float Max(float a, float b) { return a > b ? a : b; }
        public static int Max(int a, int b) { return a > b ? a : b; }
        public static float Min(float a, float b) { return a < b ? a : b; }
        public static int Min(int a, int b) { return a < b ? a : b; }
        public static float Clamp(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }
        public static int Clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
        public static float Clamp01(float v) { return Clamp(v, 0f, 1f); }
        public static float Lerp(float a, float b, float t) { return a + (b - a) * Clamp01(t); }
        public static float MoveTowards(float c, float t, float d) { return Math.Abs(t - c) <= d ? t : c + Math.Sign(t - c) * d; }
        public static float Repeat(float t, float len) { return Clamp(t - (float)Math.Floor(t / len) * len, 0f, len); }
        public static float Floor(float f) { return (float)Math.Floor(f); }
        public static int FloorToInt(float f) { return (int)Math.Floor(f); }
    }

    public struct Vector2 { public float x, y; public Vector2(float x, float y) { this.x = x; this.y = y; } }
    public struct Vector3
    {
        public float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
        public static float Distance(Vector3 a, Vector3 b) { float dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z; return (float)Math.Sqrt(dx * dx + dy * dy + dz * dz); }
    }

    [AttributeUsage(AttributeTargets.All)] public class TooltipAttribute : Attribute { public TooltipAttribute(string s) { } }
    [AttributeUsage(AttributeTargets.All)] public class HeaderAttribute : Attribute { public HeaderAttribute(string s) { } }
    [AttributeUsage(AttributeTargets.All)] public class RangeAttribute : Attribute { public RangeAttribute(float a, float b) { } }
    [AttributeUsage(AttributeTargets.All)] public class TextAreaAttribute : Attribute { }
    [AttributeUsage(AttributeTargets.Class)] public class DisallowMultipleComponentAttribute : Attribute { }
    [AttributeUsage(AttributeTargets.Class)] public class DefaultExecutionOrder : Attribute { public DefaultExecutionOrder(int order) { } }
}

namespace UnityEngine.Audio { public class AudioMixerGroup : UnityEngine.Object { } }

// ---- FtfAudio stand-ins (the real ones need the whole FtfAudio / FtfLook assemblies)
public class FtfAudioRoot : UnityEngine.MonoBehaviour
{
    public static FtfAudioRoot Current;
    public readonly Dictionary<string, UnityEngine.Audio.AudioMixerGroup> groups = new Dictionary<string, UnityEngine.Audio.AudioMixerGroup>();
    public UnityEngine.Audio.AudioMixerGroup Group(string n) { UnityEngine.Audio.AudioMixerGroup g; return groups.TryGetValue(n, out g) ? g : null; }
}
public class FtfAudioSourcePreset : UnityEngine.ScriptableObject
{
    public void Apply(UnityEngine.AudioSource s) { s.spatialBlend = 0f; s.priority = 32; s.volume = 1f; s.spatialize = false; s.playOnAwake = false; }
}
public class FtfAmbienceController : UnityEngine.MonoBehaviour { public float bedOffset; public int bedOffsetSets; public void SetBedOffset(float db) { bedOffset = db; bedOffsetSets++; } }   // FR E: the bed cut indoors
public static class FtfAudioDevice
{
    public static UnityEngine.AudioSource Keep(UnityEngine.AudioSource s) { return s; }
}

public static class FtfAudioEventLog
{
    public static bool Active;
    public static int rows;
    public static void Log(string cue, string clip, float gainDb, float pitch, UnityEngine.Vector3? position, string group, string surface, string note = null) { rows++; }
    public static void Mark(string what, string note) { rows++; }
}

namespace Iwatsuki
{
    /// <summary>Stand-in of IwTimeOfDay (the real one needs FtfViewpointRig): only Name.</summary>
    public class IwTimeOfDay : UnityEngine.MonoBehaviour { public string timeName = "evening"; public string Name { get { return timeName; } } }
}
