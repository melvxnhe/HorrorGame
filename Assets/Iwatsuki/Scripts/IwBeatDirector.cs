// IwBeatDirector.cs  -  ambient place beats (Living Iwatsuki M2, Design/TownLife/BUILD_PROMPT.md 6.2): neighbours behind a wall, a family
// at dinner, a TV through a window, a dog behind a gate, a wind chime, a shutter, a scooter, a bicycle bell. Story-neutral: the data
// (Assets/Iwatsuki/Audio/Beats/beats.json, written by Tools/town_life/place_beats.py) is flagged placeholder and carries no story.
// One director per world scene (built by IwWorldBuilder.Beats). It checks the listener against each beat's zone at checkHz (no physics),
// keeps per-beat cooldowns, at most one new beat per minGap..maxGap seconds, the same category twice in a row only after
// categoryRestSeconds, the least recently used variation, and a small pool of 3D sources on the Positional mixer group (no occlusion: the
// clips are already filtered). A visit to a zone gives its beat one try (chance, cooldown); while the gap, a quiet rule or the voice cap
// holds it back the try is kept until the player leaves (FR-55).
// Quiet rules: nothing starts while the town bell / chime plays, while the mixer is not in its Play snapshot (PreScare, Death, Menu), or
// while Suppressed is set (the game pushes it during story scenes); running loops fade out then. The level-crossing bell only keeps new
// beats from starting while the listener is within bellQuietRange of the crossing, and stops nothing (review M5). Voice budget (TL-20):
// 3 beat voices, 2 while the crossing bell rings, 1 while a train is near; a voice over the cap fades out (the farthest first).
// A looping beat (TV, voices) starts loopLeadMeters before its zone with a loopFadeIn s fade-in (so it is already on when the player
// comes into earshot; the lead scales with the listener's speed up to 3x at 4.5 m/s on the bike, BK-15), plays minSeconds..maxSeconds, keeps going while the listener stays near (up to loopMaxSeconds), then fades.
// TV beats with visual "tv_flicker" drive a flicker quad (IwBeatFlicker) at dusk and night. Zero allocations after Awake.
// Dev console: beats, beat <id>, beats off|on (IwDevConsole).
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    [Serializable] public class BeatFile { public int version; public bool placeholder; public string note; public BeatGlobal global = new BeatGlobal(); public BeatDef[] beats = new BeatDef[0]; }
    [Serializable]
    public class BeatGlobal
    {
        public float minGapSeconds = 20f, maxGapSeconds = 40f, checkHz = 5f; public int voices = 3; public float minDistance = 2f, maxDistance = 30f;
        public float loopLeadMeters = 10f, loopFadeIn = 2.5f, loopMaxSeconds = 180f, bellQuietRange = 80f, categoryRestSeconds = 120f;
    }
    [Serializable] public class BeatZone { public float x, z, radius = 15f; }
    [Serializable] public class BeatVar { public string clip; public float db; }
    [Serializable]
    public class BeatDef
    {
        public string id, category, building, flag, visual, note;
        public bool placeholder;
        [Tooltip("The building's facing (degrees, 0 = north): the TV quad looks out of the window that way.")] public float facing;
        public float[] emitter = new float[3];
        [Tooltip("Visual \"tv_flicker\": where its light is seen: centre x, y, z, width, height (m).")] public float[] screen = new float[0];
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
        AudioClip[][] varClips; float[][] varGain, varUsed;
        Vector3 lastPos; bool hasPos;
        bool[] inScene, tried;                // tried: this visit to the zone has had its try
        bool wasSuppressed;
        Vector3[] emitterPos;
        IwBeatFlicker[] flickerOf;
        Voice[] voices = new Voice[0];
        float checkT, nextAllowed, now, categoryAt;
        string lastCategory = "";
        System.Random rng;

        sealed class Voice { public AudioSource src; public int beat = -1, variation; public float endAt, startedAt, fade = 1f; public bool stopping, fast; }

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
            varClips = new AudioClip[n][]; varGain = new float[n][]; varUsed = new float[n][]; inScene = new bool[n]; tried = new bool[n]; emitterPos = new Vector3[n];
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
                varClips[i] = new AudioClip[vn]; varGain[i] = new float[vn]; varUsed[i] = new float[vn];
                for (int k = 0; k < vn; k++) varUsed[i][k] = -1e9f;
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
                voices[k] = new Voice { src = FtfAudioDevice.Keep(s) };
            }
            nextAllowed = 5f;
        }

        /// <summary>True when the beat's clock window contains the minute of day (windows may cross midnight).</summary>
        public static bool InWindow(float m, float a, float b) { return a <= b ? m >= a && m < b : m >= a || m < b; }

        /// <summary>Hard quiet: nothing starts and running loops fade out (story scenes, the town bell / chime, a non-Play snapshot).</summary>
        bool Quiet()
        {
            if (!active || Suppressed) return true;
            var ts = IwTownSoundscape.Current; if (ts != null && ts.EventPlaying) return true;
            var ar = FtfAudioRoot.Current; if (ar != null && !string.IsNullOrEmpty(ar.ActiveSnapshot) && ar.ActiveSnapshot != "Play") return true;
            return false;
        }

        /// <summary>Soft quiet: the level-crossing bell rings near the listener; nothing new starts, nothing is stopped.</summary>
        bool BellNear(Vector3 pos)
        {
            var lc = IwLevelCrossing.Current;
            if (lc == null || !lc.BellOn) return false;
            var bp = lc.bell != null ? lc.bell.transform.position : lc.transform.position;
            float dx = pos.x - bp.x, dz = pos.z - bp.z, r = File.global.bellQuietRange;
            return dx * dx + dz * dz < r * r;
        }

        /// <summary>Beat voices allowed now (TL-20 voice budget: 3, 2 while the crossing bell rings, 1 while a train is near).</summary>
        public int VoiceCap()
        {
            if (IwTrainSystem.TrainNear) return 1;
            var lc = IwLevelCrossing.Current;
            return lc != null && lc.BellOn ? 2 : voices.Length;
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
                var lp = listener.position;
                Check(lp, IwTownClock.MinuteOfDay, Quiet() || BellNear(lp));
            }
        }

        /// <summary>One zone check (tests call it with their own position / clock).</summary>
        public int Check(Vector3 pos, float minuteOfDay, bool quiet)
        {
            int fired = -1;
            lastPos = pos; hasPos = true;
            bool full = Sounding() >= VoiceCap();        // fading voices still sound (review M5 R2-C5)
            // back from the menu, a loading card or a story scene: a new visit wherever the player stands now
            if (Suppressed) wasSuppressed = true; else if (wasSuppressed) { wasSuppressed = false; Array.Clear(tried, 0, tried.Length); }
            for (int i = 0; i < defs.Length; i++)
            {
                var z = defs[i].zone; if (z == null) continue;
                float dx = pos.x - z.x, dz = pos.z - z.z, r = ZoneRadius(i);
                if (dx * dx + dz * dz > r * r) { tried[i] = false; continue; }
                if (tried[i] || fired >= 0 || quiet || full || now < nextAllowed || !Open(i, minuteOfDay)) continue;
                tried[i] = true;
                if (now - lastFired[i] < defs[i].cooldownSeconds) continue;
                if (rng.NextDouble() > defs[i].chance) { lastFired[i] = now - defs[i].cooldownSeconds * 0.5f; continue; }   // a miss rests half a cooldown
                if (Fire(i)) fired = i;
            }
            return fired;
        }

        public bool Eligible(int i, float minuteOfDay)
        {
            return i >= 0 && i < defs.Length && Open(i, minuteOfDay) && now - lastFired[i] >= defs[i].cooldownSeconds;
        }

        /// <summary>Beat i may play in this scene at this hour, and its category is not the one that played last (FR-55: for
        /// categoryRestSeconds; without the limit the only kind left late at night played once and never again).</summary>
        bool Open(int i, float minuteOfDay)
        {
            return inScene[i] && InWindow(minuteOfDay, winStart[i], winEnd[i]) && varClips[i].Length > 0
                && (defs[i].category != lastCategory || now - categoryAt >= File.global.categoryRestSeconds);
        }

        /// <summary>Starts beat i now (no zone, window or cooldown test: the dev console's `beat id`). False without a clip or a voice.</summary>
        public bool Fire(int i)
        {
            if (i < 0 || i >= defs.Length) return false;
            int vn = varClips[i].Length; if (vn == 0) return false;
            // the least recently used variation (ties, e.g. never used yet: random among them)
            int k = 0; float oldest = float.MaxValue; int ties = 0;
            for (int q = 0; q < vn; q++)
            {
                float u = varUsed[i][q];
                if (u < oldest - 1e-3f) { oldest = u; k = q; ties = 1; }
                else if (Mathf.Abs(u - oldest) <= 1e-3f && rng.Next(++ties) == 0) k = q;
            }
            var clip = varClips[i][k]; if (clip == null) return false;
            var v = FreeVoice(); if (v == null) return false;
            v.src.transform.position = emitterPos[i];
            bool loop = defs[i].loop;
            v.fade = loop ? 0f : 1f;                                                   // loops fade in (review M5)
            v.src.clip = clip; v.src.loop = loop; v.src.volume = varGain[i][k] * v.fade * IwTownSoundscape.OutsideGain; v.stopping = false; v.beat = i; v.variation = k; v.startedAt = now;
            float len = defs[i].loop ? Mathf.Lerp(defs[i].minSeconds, Mathf.Max(defs[i].minSeconds, defs[i].maxSeconds), (float)rng.NextDouble()) : clip.length;
            v.endAt = now + Mathf.Max(1f, len);
            if (defs[i].loop) v.src.time = (float)rng.NextDouble() * Mathf.Max(0f, clip.length - 1f);
            v.src.Play();
            lastVar[i] = k; varUsed[i][k] = now; lastFired[i] = now; lastCategory = defs[i].category ?? ""; categoryAt = now;
            nextAllowed = now + Mathf.Lerp(File.global.minGapSeconds, File.global.maxGapSeconds, (float)rng.NextDouble());
            if (flickerOf[i] != null) flickerOf[i].SetOn(true);
            var h = BeatFired; if (h != null) h(defs[i].id, defs[i].flag ?? "");
            return true;
        }

        public int IndexOf(string id) { for (int i = 0; i < defs.Length; i++) if (defs[i].id == id) return i; return -1; }
        public BeatDef Def(int i) { return defs[i]; }
        public int LastVariation(int i) { return lastVar[i]; }
        public float CooldownLeft(int i) { return Mathf.Max(0f, defs[i].cooldownSeconds - (now - lastFired[i])); }
        public bool Playing(int i) { foreach (var v in voices) if (v.beat == i && v.src.isPlaying) return true; return false; }
        /// <summary>Test hook: advance the director's own clock (seconds) without playing audio frames.</summary>
        public void Advance(float seconds) { now += seconds; TickVoices(0f); }

        /// <summary>The zone radius that starts beat i: loops start loopLeadMeters early (they fade in), one-shots at the zone.</summary>
        float ZoneRadius(int i) { var z = defs[i].zone; return z.radius + (defs[i].loop ? LeadFor(File.global.loopLeadMeters, ListenerSpeed()) : 0f); }

        /// <summary>Loop lead grows with the listener's speed so a loop is still on when a rider reaches earshot (Design/Bike BUILD_PROMPT
        /// 9.1, BK-15): the base lead at walking pace (1.5 m/s and slower), three times it at 4.5 m/s (bike cruise), linear between.</summary>
        public static float LeadFor(float baseLead, float speed) { return baseLead * Mathf.Clamp(speed / 1.5f, 1f, 3f); }

        /// <summary>The listener's speed: the rider's speed while riding (IwTrafficSystem.SetPlayerMotion, fed by the game), walking pace
        /// otherwise. A static read: the director never references the game assembly.</summary>
        static float ListenerSpeed()
        {
            if (IwTrafficSystem.PlayerMode == TlPlayerMode.Walking) return 1.5f;
            var v = IwTrafficSystem.PlayerMotionVel; return Mathf.Sqrt(v.x * v.x + v.z * v.z);
        }

        int Playing() { int n = 0; foreach (var v in voices) if (v.beat >= 0 && !v.stopping) n++; return n; }
        int Sounding() { int n = 0; foreach (var v in voices) if (v.beat >= 0) n++; return n; }

        Voice FreeVoice()
        {
            foreach (var v in voices) if (!v.src.isPlaying) { if (v.beat >= 0) End(v); return v; }   // End: a TV flicker never stays on
            return null;
        }

        void TickVoices(float dt)
        {
            bool quiet = Quiet();
            for (int f = 0; f < flickers.Length; f++) if (flickers[f] != null && flickers[f].On) flickers[f].Tick(dt);
            // over the voice cap (a train came near, the crossing bell started): the farthest running beats fade out
            int over = Playing() - VoiceCap();
            while (over > 0)
            {
                Voice far = null; float fd = -1f;
                foreach (var v in voices)
                {
                    if (v.beat < 0 || v.stopping) continue;
                    float d = hasPos ? (v.src.transform.position - lastPos).sqrMagnitude : 0f;
                    if (d > fd) { fd = d; far = v; }
                }
                if (far == null) break;
                far.stopping = true; far.fast = true; over--;                    // 0.3 s: the cap holds within a few frames
            }
            foreach (var v in voices)
            {
                if (v.beat < 0) continue;
                int i = v.beat;
                if (!v.src.isPlaying && !v.stopping && !defs[i].loop) { End(v); continue; }
                if (!v.stopping && defs[i].loop && now >= v.endAt && Near(i) && now - v.startedAt < File.global.loopMaxSeconds)
                    v.endAt = now + 5f;                                               // the TV stays on while the listener is near
                if (!v.stopping && (now >= v.endAt || (quiet && defs[i].loop))) v.stopping = true;
                float g = varGain[i][Mathf.Clamp(v.variation, 0, varGain[i].Length - 1)] * IwTownSoundscape.OutsideGain;     // quieter while the listener is indoors
                if (v.stopping)
                {
                    v.fade -= dt / (v.fast ? 0.3f : 1.5f);                            // 1.5 s fade-out (0.3 s over the voice cap)
                    if (v.fade <= 0f || !v.src.isPlaying) { v.src.Stop(); End(v); continue; }
                }
                else if (v.fade < 1f) v.fade = Mathf.Min(1f, v.fade + dt / Mathf.Max(0.05f, File.global.loopFadeIn));
                v.src.volume = g * v.fade;
            }
        }

        bool Near(int i)
        {
            if (!hasPos) return false;
            var z = defs[i].zone; float r = ZoneRadius(i), dx = lastPos.x - z.x, dz = lastPos.z - z.z;
            return dx * dx + dz * dz <= r * r;
        }

        void End(Voice v)
        {
            if (v.beat >= 0 && flickerOf[v.beat] != null) flickerOf[v.beat].SetOn(false);
            v.beat = -1; v.stopping = false; v.fast = false;
        }
    }
}
