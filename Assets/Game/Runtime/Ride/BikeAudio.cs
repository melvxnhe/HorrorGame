// BikeAudio.cs  -  the player's bike sounds (Design/Bike/PLAN.md "Audio", BUILD_PROMPT 8.5, DECISIONS BK-9). On the bike object: 3D
// sources (FtfSource_Prop3D: min distance 1 m), made once in Awake; no allocation per frame. The loops are on Ambience > Positional
// like the traffic, so the silence before a scare (PreScare) and the death stack mute them too; one-shots are on Foley > Props
// (11-15, FR-34). A loop glides to its volume and stops only once it is silent (Run, 11-11).
// Loops follow the rider: tyres (asphalt or grass under the bike, checked 4 times a second through the player's FtfFootsteps surface
// map), chain while pedalling (pitch by cadence), freewheel ticking while coasting, wind above 3 m/s, brake rub while braking and the
// band-brake squeal under hard braking above 1.5 m/s, a flap for a flat tyre, a rattle with the chain off. One-shots: the centre stand
// (getting on / off), the ring lock, the basket over a kerb, the bell (Ride map Bell), one footstep when the rider puts a foot down after
// standing for 3 s (04-16). No other footsteps play while riding (BK-2).
// Levels are dB on the clips (loops -22 LUFS-I, quiet loops -26, one-shots -16 / -19; Tools/bike_audio/bike_audio.py): first values
// from arithmetic (riding bed at cruise R_E - 6 LU = -37 LUFS at the ear, about 1.2 m from the bike), calibrated by the e-ride render.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class BikeAudio : MonoBehaviour
    {
        [Header("Wiring (filled by GameAssembler.Bike)")]
        public PlayerBike bike;
        public FtfAudioSourcePreset preset;
        [Tooltip("Mixer group name of the one-shots (S§2.1: Foley > Props).")] public string group = "Props";
        /// <summary>Mixer group of the ride loops, bike and scooter (S§2.1: Ambience > Positional).</summary>
        public const string LoopGroup = "Positional";

        [Header("Clips")]
        public AudioClip tyreAsphalt, tyreGrass, chain, freewheel, wind, brakeSqueal, brakeRub, flatFlap, chainRattle;
        public AudioClip standUp, standDown, lockClick, basketRattle, bell;

        [Header("Levels (dB on the clip; first values, render-calibrated later)")]
        public float tyreDb = -18f, chainDb = -21f, freewheelDb = -15f, windDb = -12f, squealDb = -6f, rubDb = -12f, flapDb = -16f, rattleDb = -16f;
        public float standDb = -12f, lockDb = -10f, basketDb = -12f, bellDb = -6f, footDb = -18f;

        AudioSource sTyre, sChain, sFree, sWind, sSqueal, sRub, sFlap, sRattle, sShot;
        FtfFootsteps steps;
        float surfaceT; bool wasRidden, wasLocked, wasFoot;
        AudioClip tyreWant; int foot;

        /// <summary>How many clip slots are empty (the assembler's check wants 0).</summary>
        public int Missing()
        {
            int n = 0;
            foreach (var c in new[] { tyreAsphalt, tyreGrass, chain, freewheel, wind, brakeSqueal, brakeRub, flatFlap, chainRattle, standUp, standDown, lockClick, basketRattle, bell })
                if (c == null) n++;
            return n;
        }

        public static float Db(float db) { return db <= -79f ? 0f : Mathf.Pow(10f, db / 20f); }

        void Awake()
        {
            if (bike == null) bike = GetComponent<PlayerBike>();
            var root = FtfAudioRoot.Current;
            var g = root != null ? root.Group(LoopGroup) : null;
            sTyre = Loop("Tyre", tyreAsphalt, g); sChain = Loop("Chain", chain, g); sFree = Loop("Freewheel", freewheel, g); sWind = Loop("Wind", wind, g);
            sSqueal = Loop("Squeal", brakeSqueal, g); sRub = Loop("Rub", brakeRub, g); sFlap = Loop("Flap", flatFlap, g); sRattle = Loop("Rattle", chainRattle, g);
            sShot = Make("OneShot", root != null ? root.Group(group) : null); sShot.loop = false;
            tyreWant = tyreAsphalt;
            wasLocked = bike != null && bike.locked;
        }

        void OnEnable() { BikeRider.BellRung += OnBell; BikeRider.RideChanged += OnRide; BikeRider.Jolted += OnJolt; }
        void OnDisable() { BikeRider.BellRung -= OnBell; BikeRider.RideChanged -= OnRide; BikeRider.Jolted -= OnJolt; }

        AudioSource Make(string n, UnityEngine.Audio.AudioMixerGroup g)
        {
            var go = new GameObject("Audio_" + n); go.transform.SetParent(transform, false); go.transform.localPosition = new Vector3(0f, 0.5f, 0f);
            var s = go.AddComponent<AudioSource>();
            if (preset != null) preset.Apply(s); else { s.spatialBlend = 1f; s.minDistance = 1f; s.maxDistance = 60f; s.playOnAwake = false; }
            s.outputAudioMixerGroup = g;
            return s;
        }

        AudioSource Loop(string n, AudioClip c, UnityEngine.Audio.AudioMixerGroup g)
        {
            var s = Make(n, g); s.clip = c; s.loop = true; s.volume = 0f;
            return s;
        }

        /// <summary>One frame of a loop: it starts from silence, glides to the wanted volume (time constant 20 ms) and is stopped only once it
        /// is silent, so nothing clicks (11-11). Used by the scooter, car and transit loops too.</summary>
        internal static void Run(AudioSource s, float vol, float pitch, float dt)
        {
            if (s == null || s.clip == null) return;
            bool off = vol <= 1e-4f;
            if (!s.isPlaying)
            {
                if (off) return;
                s.volume = 0f; s.timeSamples = 0; s.Play();
            }
            float v = RideMath.Smooth(s.volume, off ? 0f : vol, 0.02f, dt);
            if (off && v < 0.002f) { s.volume = 0f; s.Stop(); return; }
            s.volume = v; s.pitch = pitch;
        }

        // one step of the surface's own footstep set (the player's FtfFootsteps), the clips in turn
        void FootDown()
        {
            var set = steps != null ? steps.FindSurface() : null;
            if (set != null && set.clips != null && set.clips.Length > 0) Shot(set.clips[foot++ % set.clips.Length], footDb);
        }

        void Shot(AudioClip c, float db) { if (c != null && sShot != null) sShot.PlayOneShot(c, Db(db)); }

        void OnBell(Vector3 at) { if (bike != null && bike.Ridden) Shot(bell, bellDb); }
        void OnRide(bool on) { if (bike != null && (bike.Ridden || wasRidden)) Shot(on ? standUp : standDown, standDb); }
        void OnJolt() { if (bike != null && bike.Ridden) Shot(basketRattle, basketDb); }

        void Update()
        {
            if (bike == null) return;
            var r = bike.Rider;
            bool ridden = r != null && r.Riding;
            bool rolling = ridden || bike.Pushed;                       // pushing (BK-16): tyre, freewheel ticks, flap, rattle
            float v = ridden ? Mathf.Abs(r.Speed) : bike.Pushed ? bike.RollSpeed : 0f;
            var cond = bike.condition;
            // surface under the bike, 4 times a second
            surfaceT -= Time.deltaTime;
            if (rolling && surfaceT <= 0f)
            {
                surfaceT = 0.25f;
                if (steps == null && GameRoot.I != null && GameRoot.I.Player != null) steps = GameRoot.I.Player.GetComponent<FtfFootsteps>();
                if (steps == null && r != null) steps = r.GetComponent<FtfFootsteps>();
                var set = steps != null ? steps.FindSurface() : null;
                bool grass = set != null && set.surface == "Grass";
                var c = grass ? tyreGrass : tyreAsphalt;
                if (c != null) tyreWant = c;
            }
            float dt = Time.deltaTime;
            bool swap = sTyre != null && sTyre.clip != tyreWant;             // another surface: the old loop fades out first
            if (swap && !sTyre.isPlaying) { sTyre.clip = tyreWant; swap = false; }
            float u = Mathf.Clamp01(v / 4.5f);
            bool pedal = ridden && r.Pedalling;
            float brake = ridden ? r.BrakeInput : 0f;
            Run(sTyre, rolling && v > 0.2f && !swap ? Db(tyreDb) * Mathf.Pow(u, 0.8f) : 0f, 0.8f + 0.35f * v / 5.8f, dt);
            Run(sChain, pedal ? Db(chainDb) * Mathf.Clamp01(v / 2f) : 0f, 0.6f + 0.45f * v / 4.5f, dt);
            Run(sFree, rolling && !pedal && v > 0.5f && cond != BikeCondition.ChainOff ? Db(freewheelDb) * Mathf.Clamp01(v / 3f) : 0f, 0.7f + 0.5f * v / 5.8f, dt);
            Run(sWind, ridden && v > 3f ? Db(windDb) * Mathf.Clamp01((v - 3f) / 2.8f) : 0f, 0.9f + 0.2f * u, dt);
            Run(sRub, ridden && brake > 0.05f && v > 0.3f ? Db(rubDb) * brake * Mathf.Clamp01(v / 2f) : 0f, 0.9f + 0.2f * u, dt);
            Run(sSqueal, ridden && brake > 0.6f && v > 1.5f ? Db(squealDb) * Mathf.Clamp01((v - 1.5f) / 2f) : 0f, 0.97f + 0.06f * u, dt);
            Run(sFlap, rolling && cond == BikeCondition.Flat && v > 0.2f ? Db(flapDb) : 0f, Mathf.Clamp(v / 1.0f, 0.3f, 2f), dt);
            Run(sRattle, rolling && cond == BikeCondition.ChainOff && v > 0.3f ? Db(rattleDb) * Mathf.Clamp01(v / 2f) : 0f, 0.9f + 0.2f * u, dt);
            bool down = ridden && r.FootDown;
            if (down && !wasFoot) FootDown();
            wasFoot = down;
            if (bike.locked != wasLocked) { wasLocked = bike.locked; Shot(lockClick, lockDb); }
            wasRidden = r != null && r.Active;                          // still true while getting off, so the stand-down plays (R1 #7)
        }
    }
}
