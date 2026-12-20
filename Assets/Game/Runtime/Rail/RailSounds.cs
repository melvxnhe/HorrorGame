// RailSounds.cs  -  plays the station and train sounds (Assets/Iwatsuki/Station/Audio, ids of sounds.json; Tools/world/station/rail_audio.py)
// through the FtfAudio mixer (audio rule: no new mixer, no effects; Design/Train/SOUNDS.md). One per station scene, wired by RailWiring.
//   one-shots   a small pool of 3D AudioSources (default 8) reused round-robin; gate and machine sounds go to Foley/Props, speaker sounds
//               (chimes, melody) and train sounds to Ambience/Positional.
//   loops       Loop() hands out a dedicated AudioSource (the trains' rolling and motor layers, room tones); the owner moves it.
// Levels are first guesses (not calibrated on a render yet; HUMAN_TODO listening row). True peak of every clip <= -3.6 dBTP at source.
// No allocation per play: clips are looked up in arrays filled once.
using UnityEngine;
using UnityEngine.Audio;

namespace Game
{
    public enum RailGroup { Props, Positional }

    [DisallowMultipleComponent]
    public sealed class RailSounds : MonoBehaviour
    {
        public static RailSounds I { get; private set; }

        [Tooltip("sounds.json ids, same order as clips.")] public string[] ids = new string[0];
        public AudioClip[] clips = new AudioClip[0];
        [Tooltip("Gain per id (linear), same order; empty = 1.")] public float[] gains = new float[0];
        public int poolSize = 8;
        [Tooltip("Global trim of everything here (linear).")] public float master = 1f;

        AudioSource[] pool;
        int next;
        AudioMixerGroup props, positional;

        void Awake()
        {
            I = this;
            pool = new AudioSource[Mathf.Max(1, poolSize)];
            for (int i = 0; i < pool.Length; i++)
            {
                var go = new GameObject("Voice" + i); go.transform.SetParent(transform, false);
                var s = go.AddComponent<AudioSource>();
                s.playOnAwake = false; s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic;
                s.minDistance = 2f; s.maxDistance = 200f; s.dopplerLevel = 0f; s.priority = 140;
                pool[i] = s;
            }
        }
        void OnDestroy() { if (I == this) I = null; }

        AudioMixerGroup Group(RailGroup g)
        {
            var root = FtfAudioRoot.Current;
            if (root == null) return null;
            if (g == RailGroup.Props) { if (props == null) props = root.Group("Props"); return props; }
            if (positional == null) positional = root.Group("Positional");
            return positional;
        }

        public int IndexOf(string id)
        {
            for (int i = 0; i < ids.Length; i++) if (ids[i] == id) return i;
            return -1;
        }
        public AudioClip Clip(string id) { int i = IndexOf(id); return i >= 0 && i < clips.Length ? clips[i] : null; }
        float Gain(int i) { return (i >= 0 && i < gains.Length ? gains[i] : 1f) * master; }

        /// <summary>One-shot at a world position. minDistance: metres of full level (speakers ~4, gates ~1).</summary>
        public AudioSource PlayAt(string id, Vector3 pos, RailGroup group = RailGroup.Positional, float volume = 1f, float minDistance = 2f, float pitch = 1f)
        {
            int i = IndexOf(id);
            if (i < 0 || i >= clips.Length || clips[i] == null || pool == null) return null;
            var s = pool[next]; next = (next + 1) % pool.Length;
            s.Stop();
            s.transform.position = pos;
            s.clip = clips[i]; s.loop = false; s.pitch = pitch;
            s.volume = Mathf.Clamp01(volume * Gain(i));
            s.minDistance = minDistance; s.maxDistance = Mathf.Max(minDistance * 40f, 60f);
            s.outputAudioMixerGroup = Group(group);
            s.Play();
            return s;
        }

        /// <summary>A dedicated looping source under `parent` (not from the pool). Starts silent; the owner sets volume and position.</summary>
        public AudioSource Loop(string id, Transform parent, RailGroup group = RailGroup.Positional, float minDistance = 4f)
        {
            int i = IndexOf(id);
            var go = new GameObject("Loop_" + id); go.transform.SetParent(parent != null ? parent : transform, false);
            var s = go.AddComponent<AudioSource>();
            s.playOnAwake = false; s.loop = true; s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic;
            s.minDistance = minDistance; s.maxDistance = Mathf.Max(minDistance * 50f, 120f); s.dopplerLevel = 0f;
            s.clip = i >= 0 && i < clips.Length ? clips[i] : null;
            s.volume = 0f; s.outputAudioMixerGroup = Group(group);
            if (s.clip != null) s.Play();
            return s;
        }
        /// <summary>Linear gain of an id (for loop owners that scale their own volume).</summary>
        public float GainOf(string id) { return Gain(IndexOf(id)); }
    }
}
