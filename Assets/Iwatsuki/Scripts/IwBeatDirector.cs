// IwBeatDirector.cs  -  ambient place beats (Living Iwatsuki M2, Design/TownLife/BUILD_PROMPT.md 6.2): neighbours behind a wall, a family
// at dinner, a TV through a window, a dog behind a gate, a wind chime, a shutter, a scooter, a bicycle bell. Story-neutral: the data
// (Assets/Iwatsuki/Audio/Beats/beats.json, written by Tools/town_life/place_beats.py) is flagged placeholder and carries no story.
// One director per world scene (built by IwWorldBuilder.Beats). It checks the listener against each beat's zone at checkHz (no physics),
// keeps per-beat cooldowns, at most one new beat per minGap..maxGap seconds, never the same category twice in a row, the least
// recently used variation, and a small pool of 3D sources on the Positional mixer group (no occlusion: the clips are already filtered).
// Quiet rules: nothing starts while the town bell / chime plays, while the mixer is not in its Play snapshot (PreScare, Death, Menu), or
// while Suppressed is set (the game pushes it during story scenes). A looping beat (TV, voices) plays minSeconds..maxSeconds and fades.
// TV beats with visual "tv_flicker" drive a flicker quad (IwBeatFlicker) at dusk and night. Zero allocations after Awake.
// Dev console: beats, beat <id>, beats off|on (IwDevConsole).
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    [Serializable] public class BeatFile { public int version; public bool placeholder; public string note; public BeatGlobal global = new BeatGlobal(); public BeatDef[] beats = new BeatDef[0]; }
    [Serializable] public class BeatGlobal { public float minGapSeconds = 20f, maxGapSeconds = 40f, checkHz = 5f; public int voices = 3; public float minDistance = 2f, maxDistance = 30f; }
    [Serializable] public class BeatZone { public float x, z, radius = 15f; }
    [Serializable] public class BeatVar { public string clip; public float db; }
    [Serializable]
    public class BeatDef
    {
        public string id, category, building, flag, visual, note;
        public bool placeholder;
        [Tooltip("The building's facing (degrees, 0 = north): the TV quad looks out of the window that way.")] public float facing;
        public float[] emitter = new float[3];
        public BeatZone zone = new BeatZone();
        public string[] window = new string[0];
        public string[] scenes = new string[0];
        public float chance = 1f, cooldownSeconds = 300f;
        public BeatVar[] variations = new BeatVar[0];
        public bool loop;
        public float minSeconds, maxSeconds;
    }

    public sealed class IwBeatDirector : MonoBehaviour
    {
        public static IwBeatDirector Current { get; private set; }
        /// <summary>Set by the game during story scenes: no new beat starts (running ones fade out).</summary>
        public static bool Suppressed;
        /// <summary>(beatId, flag) when a beat starts; the game sets the flag when it is not empty.</summary>
        public static event Action<string, string> BeatFired;

        [Header("Data (IwWorldBuilder.Beats)")]
        public TextAsset beatsJson;
        [Tooltip("Clips by file name (without extension), as beats.json names them.")] public AudioClip[] clips = new AudioClip[0];
        public Transform listener;
        public AudioMixerGroup group;
        [Tooltip("evening | night | day")] public string sceneKey = "evening";
        public IwBeatFlicker[] flickers = new IwBeatFlicker[0];
        public int seed = 7;
        [Tooltip("Off: nothing starts (dev console `beats off`).")] public bool active = true;

        public BeatFile File { get; private set; }
        public int Count { get { return defs.Length; } }

        BeatDef[] defs = new BeatDef[0];
        float[] lastFired, winStart, winEnd, gainOf;
        int[] lastVar;
        AudioClip[][] varClips; float[][] varGain;
        bool[] inScene, wasInside;
        Vector3[] emitterPos;
        IwBeatFlicker[] flickerOf;
        Voice[] voices = new Voice[0];
        float checkT, nextAllowed, now;
        string lastCategory = "";
        System.Random rng;

        sealed class Voice { public AudioSource src; public int beat = -1; public float endAt, fade = 1f; public bool stopping; }

        void Awake()
        {
            Current = this;
            Init();
        }

        /// <summary>Reads beats.json and builds the voice pool (Awake; edit-mode tests call it directly).</summary>
        public void Init()
        {
            rng = new System.Random(seed);
            for (int i = transform.childCount - 1; i >= 0; i--) if (transform.GetChild(i).name.StartsWith("BeatVoice", StringComparison.Ordinal)) DestroyImmediate(transform.GetChild(i).gameObject);
            Load();
        }

        /// <summary>Test hook: forget the pacing (gap and last category) so the next eligible entry may fire at once.</summary>
        public void ResetPacing() { nextAllowed = now; lastCategory = ""; }

        /// <summary>Stops every voice now (tests, scene changes).</summary>
        public void StopAll() { foreach (var v in voices) { if (v.src != null) v.src.Stop(); End(v); } }

        void OnDestroy() { if (Current == this) Current = null; }

        void Load()
        {
            File = beatsJson != null ? JsonUtility.FromJson<BeatFile>(beatsJson.text) : new BeatFile();
            if (File == null) File = new BeatFile();
            if (File.global == null) File.global = new BeatGlobal();
            defs = File.beats ?? new BeatDef[0];
            int n = defs.Length;
            lastFired = new float[n]; winStart = new float[n]; winEnd = new float[n]; gainOf = new float[n]; lastVar = new int[n];
            varClips = new AudioClip[n][]; varGain = new float[n][]; inScene = new bool[n]; wasInside = new bool[n]; emitterPos = new Vector3[n];
            flickerOf = new IwBeatFlicker[n];
            var byName = new Dictionary<string, AudioClip>();
            foreach (var c in clips) if (c != null) byName[c.name] = c;
            for (int i = 0; i < n; i++)
            {
                var d = defs[i];
                lastFired[i] = -1e9f; lastVar[i] = -1;
                float a, b;
                winStart[i] = d.window != null && d.window.Length > 0 && IwTownClock.TryParse(d.window[0], out a) ? a : 0f;
                winEnd[i] = d.window != null && d.window.Length > 1 && IwTownClock.TryParse(d.window[1], out b) ? b : 24f * 60f;
                inScene[i] = d.scenes == null || d.scenes.Length == 0 || Array.IndexOf(d.scenes, sceneKey) >= 0;
                var e = d.emitter; emitterPos[i] = e != null && e.Length >= 3 ? new Vector3(e[0], e[1], e[2]) : Vector3.zero;
                int vn = d.variations != null ? d.variations.Length : 0;
                varClips[i] = new AudioClip[vn]; varGain[i] = new float[vn];
                for (int k = 0; k < vn; k++) { AudioClip c; byName.TryGetValue(d.variations[k].clip ?? "", out c); varClips[i][k] = c; varGain[i][k] = Mathf.Pow(10f, d.variations[k].db / 20f); }
                foreach (var f in flickers) if (f != null && f.beatId == d.id) flickerOf[i] = f;
            }
            int vc = Mathf.Clamp(File.global.voices, 1, 4);
            voices = new Voice[vc];
            for (int k = 0; k < vc; k++)
            {
                var go = new GameObject("BeatVoice" + k); go.transform.SetParent(transform, false);
                var s = go.AddComponent<AudioSource>();
                s.playOnAwake = false; s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic; s.dopplerLevel = 0f;
                s.minDistance = File.global.minDistance; s.maxDistance = File.global.maxDistance; s.outputAudioMixerGroup = group;
                voices[k] = new Voice { src = s };
            }
            nextAllowed = 5f;
        }

        /// <summary>True when the beat's clock window contains the minute of day (windows may cross midnight).</summary>
        public static bool InWindow(float m, float a, float b) { return a <= b ? m >= a && m < b : m >= a || m < b; }

        bool Quiet()
        {
            if (!active || Suppressed) return true;
            var ts = IwTownSoundscape.Current; if (ts != null && ts.EventPlaying) return true;
            var lc = IwLevelCrossing.Current; if (lc != null && lc.BellOn) return true;   // M4: no beat over the crossing bell (voice budget)
            var ar = FtfAudioRoot.Current; if (ar != null && !string.IsNullOrEmpty(ar.ActiveSnapshot) && ar.ActiveSnapshot != "Play") return true;
            return false;
        }

        void Update()
        {
            using (IwPerf.Scope(IwPerf.Slot.Beats))
            {
                float dt = Time.deltaTime; now += dt;
                TickVoices(dt);
                checkT += dt;
                float hz = Mathf.Max(1f, File.global.checkHz);
                if (checkT < 1f / hz) return;
                checkT = 0f;
                if (listener == null) return;
                Check(listener.position, IwTownClock.MinuteOfDay, Quiet());
            }
        }

        /// <summary>One zone check (tests call it with their own position / clock).</summary>
        public int Check(Vector3 pos, float minuteOfDay, bool quiet)
        {
            int fired = -1;
            for (int i = 0; i < defs.Length; i++)
            {
                var z = defs[i].zone; if (z == null) continue;
                float dx = pos.x - z.x, dz = pos.z - z.z;
                bool inside = dx * dx + dz * dz <= z.radius * z.radius;
                bool entered = inside && !wasInside[i];
                wasInside[i] = inside;
                if (!entered || fired >= 0 || quiet || now < nextAllowed) continue;
                if (!Eligible(i, minuteOfDay)) continue;
                if (rng.NextDouble() > defs[i].chance) { lastFired[i] = now - defs[i].cooldownSeconds * 0.5f; continue; }   // a miss rests half a cooldown
                if (Fire(i)) fired = i;
            }
            return fired;
        }

        public bool Eligible(int i, float minuteOfDay)
        {
            return i >= 0 && i < defs.Length && inScene[i] && InWindow(minuteOfDay, winStart[i], winEnd[i])
                && now - lastFired[i] >= defs[i].cooldownSeconds && defs[i].category != lastCategory && varClips[i].Length > 0;
        }

        /// <summary>Starts beat i now (no zone, window or cooldown test: the dev console's `beat id`). False without a clip or a voice.</summary>
        public bool Fire(int i)
        {
            if (i < 0 || i >= defs.Length) return false;
            int vn = varClips[i].Length; if (vn == 0) return false;
            int k = vn == 1 ? 0 : (lastVar[i] + 1 + rng.Next(vn - 1)) % vn;       // never the last one again (LRU for 2-3 variations)
            var clip = varClips[i][k]; if (clip == null) return false;
            var v = FreeVoice(); if (v == null) return false;
            v.src.transform.position = emitterPos[i];
            v.src.clip = clip; v.src.loop = defs[i].loop; v.src.volume = varGain[i][k]; v.fade = 1f; v.stopping = false; v.beat = i;
            float len = defs[i].loop ? Mathf.Lerp(defs[i].minSeconds, Mathf.Max(defs[i].minSeconds, defs[i].maxSeconds), (float)rng.NextDouble()) : clip.length;
            v.endAt = now + Mathf.Max(1f, len);
            if (defs[i].loop) v.src.time = (float)rng.NextDouble() * Mathf.Max(0f, clip.length - 1f);
            v.src.Play();
            lastVar[i] = k; lastFired[i] = now; lastCategory = defs[i].category ?? "";
            nextAllowed = now + Mathf.Lerp(File.global.minGapSeconds, File.global.maxGapSeconds, (float)rng.NextDouble());
            if (flickerOf[i] != null) flickerOf[i].SetOn(true);
            var h = BeatFired; if (h != null) h(defs[i].id, defs[i].flag ?? "");
            return true;
        }

        public int IndexOf(string id) { for (int i = 0; i < defs.Length; i++) if (defs[i].id == id) return i; return -1; }
        public BeatDef Def(int i) { return defs[i]; }
        public float CooldownLeft(int i) { return Mathf.Max(0f, defs[i].cooldownSeconds - (now - lastFired[i])); }
        public bool Playing(int i) { foreach (var v in voices) if (v.beat == i && v.src.isPlaying) return true; return false; }
        /// <summary>Test hook: advance the director's own clock (seconds) without playing audio frames.</summary>
        public void Advance(float seconds) { now += seconds; TickVoices(0f); }

        Voice FreeVoice()
        {
            foreach (var v in voices) if (!v.src.isPlaying) return v;
            return null;
        }

        void TickVoices(float dt)
        {
            bool quiet = Quiet();
            for (int f = 0; f < flickers.Length; f++) if (flickers[f] != null && flickers[f].On) flickers[f].Tick(dt);
            foreach (var v in voices)
            {
                if (v.beat < 0) continue;
                if (!v.src.isPlaying && !v.stopping && !defs[v.beat].loop) { End(v); continue; }
                if (!v.stopping && (now >= v.endAt || (quiet && defs[v.beat].loop))) v.stopping = true;
                if (v.stopping)
                {
                    v.fade -= dt / 1.5f;                                              // 1.5 s fade-out
                    if (v.fade <= 0f || !v.src.isPlaying) { v.src.Stop(); End(v); continue; }
                    int i = v.beat; int k = Mathf.Max(0, lastVar[i]);
                    v.src.volume = varGain[i][Mathf.Min(k, varGain[i].Length - 1)] * v.fade;
                }
            }
        }

        void End(Voice v)
        {
            if (v.beat >= 0 && flickerOf[v.beat] != null) flickerOf[v.beat].SetOn(false);
            v.beat = -1; v.stopping = false;
        }
    }
}
