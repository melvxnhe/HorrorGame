// RailSounds.cs  -  plays the station and train sounds (Assets/Iwatsuki/Station/Audio, ids of sounds.json; Tools/world/station/rail_audio.py)
// through the FtfAudio mixer (audio rule: no new mixer, no effects; Design/Train/SOUNDS.md). One per station scene, wired by RailWiring.
//   one-shots   a small pool of 3D AudioSources (default 8): one that is silent, else the one that is nearest to its end; gate and machine sounds go to Foley/Props, speaker sounds
//               (chimes, melody) and train sounds to Ambience/Positional.
//   loops       Loop() hands out a dedicated AudioSource (the trains' rolling and motor layers, room tones); the owner moves it.
// Levels: the gate sounds are set from their measured loudness (DefaultGain, finding 11-2), the rest are first guesses (not calibrated on
// a render yet; HUMAN_TODO listening row). True peak of every clip <= -3.6 dBTP at source.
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
        [Tooltip("Gain per id (linear), same order; empty = the table in code (DefaultGain).")] public float[] gains = new float[0];
        [Tooltip("Insects of the station's plazas: the town's sound profile and its Bed2D source preset (StationRoom). Empty = none.")] public Iwatsuki.IwTownSoundProfile town;
        public FtfAudioSourcePreset townBed;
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
                pool[i] = FtfAudioDevice.Keep(s);
            }
        }
        void OnDestroy() { if (I == this) I = null; }

        void Start()
        {
            // the hall and platform tone belongs to the station scenes only; the carriage has its own beds (RideController)
            var g = GameRoot.I;
            if (g != null && GameScenes.IsStation(g.sceneKey)) new GameObject("StationRoom").AddComponent<StationRoom>().transform.SetParent(transform, false);
        }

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
        float Gain(int i) { return (i < 0 ? 1f : i < gains.Length ? gains[i] : DefaultGain(ids[i])) * master; }

        /// <summary>Gain of an id when the scene sets none. The three piezo beeps are at full scale in their files: at 1 the alarm of a gate
        /// was louder than the big sting (S§6.1, -8 LUFS M max). With these all three sit about 10-12 LU over the evening bed.</summary>
        public static float DefaultGain(string id)
        {
            return id == "gate_low" ? 0.22f : id == "gate_error" ? 0.35f : id == "gate_ok" ? 0.50f : 1f;
        }

        /// <summary>A source of the pool that is silent, in turn. When all sound, the one with the least left: the joints of the next train must not cut the
        /// departure melody (R4A-2; the turn alone did it in 42 of 293 melodies of the timetable).</summary>
        AudioSource Free()
        {
            int best = next; float least = float.MaxValue;
            for (int k = 0; k < pool.Length; k++)
            {
                int i = (next + k) % pool.Length; var s = pool[i];
                float left = s.isPlaying && s.clip != null ? (s.clip.length - s.time) / Mathf.Max(0.01f, Mathf.Abs(s.pitch)) : 0f;
                if (left >= least) continue;
                least = left; best = i; if (left <= 0f) break;
            }
            next = (best + 1) % pool.Length; return pool[best];
        }

        /// <summary>One-shot at a world position. minDistance: metres of full level (speakers ~4, gates ~1).</summary>
        public AudioSource PlayAt(string id, Vector3 pos, RailGroup group = RailGroup.Positional, float volume = 1f, float minDistance = 2f, float pitch = 1f)
        {
            int i = IndexOf(id);
            if (i < 0 || i >= clips.Length || clips[i] == null || pool == null) return null;
            var s = Free(); s.Stop();
            s.transform.position = pos;
            s.clip = clips[i]; s.loop = false; s.pitch = pitch;
            s.volume = Mathf.Clamp01(volume * Gain(i));
            s.minDistance = minDistance; s.maxDistance = Mathf.Max(minDistance * 40f, 60f);
            s.outputAudioMixerGroup = Group(group);
            s.Play();
            return s;
        }

        /// <summary>One bogie over a rail joint (RailJoints). A scene without the clip of the variant plays the plain one.</summary>
        public void PlayJoint(RailJoints.Hit h, Vector3 pos, float volume, float minDistance)
        {
            PlayAt(Clip(h.Id) != null ? h.Id : RailJoints.Ids[0], pos, RailGroup.Positional, volume * h.gain, minDistance, h.pitch);
        }

        /// <summary>A dedicated looping source under `parent` (not from the pool). Starts silent; the owner sets volume and position.
        /// spatial 0 = a 2D bed around the listener.</summary>
        public AudioSource Loop(string id, Transform parent, RailGroup group = RailGroup.Positional, float minDistance = 4f, float spatial = 1f)
        {
            int i = IndexOf(id);
            var go = new GameObject("Loop_" + id); go.transform.SetParent(parent != null ? parent : transform, false);
            var s = go.AddComponent<AudioSource>();
            s.playOnAwake = false; s.loop = true; s.spatialBlend = spatial; s.rolloffMode = AudioRolloffMode.Logarithmic;
            s.minDistance = minDistance; s.maxDistance = Mathf.Max(minDistance * 50f, 120f); s.dopplerLevel = 0f;
            s.clip = i >= 0 && i < clips.Length ? clips[i] : null;
            s.volume = 0f; s.outputAudioMixerGroup = Group(group);
            if (s.clip != null) s.Play();
            return FtfAudioDevice.Keep(s);
        }
        /// <summary>Linear gain of an id (for loop owners that scale their own volume).</summary>
        public float GainOf(string id) { return Gain(IndexOf(id)); }
    }
}
