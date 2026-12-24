// CarCabinAudio.cs  -  the sound inside a ride car (Design/CarRides/BUILD_PROMPT.md 6.7; DECISIONS CR-8). On GameRuntime/Car next to
// CarRideDirector. While the player sits in a car: three engine loops of a 3-cylinder 660 cc kei engine (idle, low, mid; crossfaded and
// pitched by the car's speed, louder while it accelerates), the tyre and road noise as heard inside (by speed), the radio bed when the
// radio is on (louder with the window open: no run-time EQ, audio rule 8), the indicator / hazard ticks on every blink edge, the
// window motor while the glass moves. One-shots (doors, belt, radio click, glove box, visor, navi chime) play from a 3D source moved to
// the part. The car's outside voices are muted by IwRide.CabinListener, so the cabin replaces them. One-shots on Foley > Props, loops on
// Ambience > Positional (S§2.1, FR-49), made once in Awake; loops start and stop softly (TransitAudio.Run); no allocation per frame. Own synthesis clips (Tools/car_audio/car_audio.py); levels are dB on the clips, first
// values from arithmetic (cabin bed at cruise about R_E - 4 LU), calibrated by the ride render.
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public enum CarSound { DoorOpen = 0, DoorClose = 1, BeltClick = 2, BeltRelease = 3, RadioClick = 4, GloveBox = 5, Visor = 6, NaviChime = 7, IndicatorTick = 8, ReverseBeep = 9 }

    [DisallowMultipleComponent]
    public sealed class CarCabinAudio : MonoBehaviour
    {
        [Header("Wiring (filled by GameAssembler.Car)")]
        public FtfAudioSourcePreset preset;
        [Tooltip("Mixer group name of the one-shots (S§2.1: Foley > Props); the loops are on TransitAudio.LoopGroup.")] public string group = "Props";

        [Header("Clips (Assets/Game/Audio/Car, Tools/car_audio/car_audio.py)")]
        public AudioClip engineIdle, engineLow, engineMid, roadCabin, radioBed, windowMotor;
        public AudioClip doorOpen, doorClose, beltClick, beltRelease, radioClick, gloveBox, visor, naviChime, indicatorTick, reverseBeep;

        [Header("Levels (dB on the clip; first values, render-calibrated later)")]
        public float engineDb = -8f, roadDb = -10f, radioDb = -16f, windowRoadBoostDb = 4f, motorDb = -14f;
        public float doorDb = -6f, beltDb = -10f, clickDb = -14f, gloveDb = -10f, visorDb = -12f, chimeDb = -12f, tickDb = -16f;
        [Header("Engine (km/h-free: m/s of the car)")]
        public float lowFrom = 0.6f, midFrom = 6f, midFull = 11f;
        public float pitchIdle = 1f, pitchLowTop = 1.35f, pitchMidTop = 1.25f;

        AudioSource sIdle, sLow, sMid, sRoad, sRadio, sMotor, sShot, sTick;
        IwRide ride;
        CarRideDirector director;
        int lastInd;
        float smoothA;

        public int Missing()
        {
            int n = 0;
            foreach (var c in new[] { engineIdle, engineLow, engineMid, roadCabin, radioBed, windowMotor, doorOpen, doorClose, beltClick, beltRelease, radioClick, gloveBox, visor, naviChime, indicatorTick, reverseBeep })
                if (c == null) n++;
            return n;
        }

        public static string[] ClipNames = { "Car_Engine_Idle", "Car_Engine_Low", "Car_Engine_Mid", "Car_Road_Cabin", "Car_Radio_Bed", "Car_Window_Motor",
            "Car_Door_Open", "Car_Door_Close", "Car_Belt_Click", "Car_Belt_Release", "Car_Radio_Click", "Car_Glovebox", "Car_Visor", "Car_Navi_Chime", "Car_Indicator_Tick", "Car_Reverse_Beep" };

        /// <summary>Sets every clip slot from a loader by name (assembler, tests).</summary>
        public void SetClips(System.Func<string, AudioClip> load)
        {
            engineIdle = load(ClipNames[0]); engineLow = load(ClipNames[1]); engineMid = load(ClipNames[2]); roadCabin = load(ClipNames[3]);
            radioBed = load(ClipNames[4]); windowMotor = load(ClipNames[5]); doorOpen = load(ClipNames[6]); doorClose = load(ClipNames[7]);
            beltClick = load(ClipNames[8]); beltRelease = load(ClipNames[9]); radioClick = load(ClipNames[10]); gloveBox = load(ClipNames[11]);
            visor = load(ClipNames[12]); naviChime = load(ClipNames[13]); indicatorTick = load(ClipNames[14]); reverseBeep = load(ClipNames[15]);
        }

        static float Db(float db) { return db <= -79f ? 0f : Mathf.Pow(10f, db / 20f); }

        void Awake()
        {
            var root = FtfAudioRoot.Current;
            var g = root != null ? root.Group(group) : null; var lg = root != null ? root.Group(TransitAudio.LoopGroup) : null;
            sIdle = Loop("EngineIdle", engineIdle, lg, 0f); sLow = Loop("EngineLow", engineLow, lg, 0f); sMid = Loop("EngineMid", engineMid, lg, 0f);
            sRoad = Loop("Road", roadCabin, lg, 0f); sRadio = Loop("Radio", radioBed, lg, 0f); sMotor = Loop("WindowMotor", windowMotor, lg, 0f);
            sShot = Make("OneShot", g, 1f); sShot.loop = false;
            sTick = Make("Tick", g, 0f); sTick.loop = false;
        }

        AudioSource Make(string n, UnityEngine.Audio.AudioMixerGroup g, float spatial)
        {
            var go = new GameObject("Audio_" + n); go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>();
            if (preset != null) preset.Apply(s); else { s.minDistance = 1f; s.maxDistance = 30f; }
            s.playOnAwake = false;
            s.spatialBlend = spatial;              // the cabin beds sit around the listener (2D); one-shots come from the part (3D)
            s.dopplerLevel = 0f;                   // they move with the listener
            s.outputAudioMixerGroup = g;
            return s;
        }

        AudioSource Loop(string n, AudioClip c, UnityEngine.Audio.AudioMixerGroup g, float spatial)
        {
            var s = Make(n, g, spatial); s.clip = c; s.loop = true; s.volume = 0f;
            return s;
        }

        /// <summary>The player sat down in ride r: the cabin beds start.</summary>
        public void Begin(IwRide r, CarRideDirector d) { ride = r; director = d; lastInd = 0; smoothA = 0f; }

        /// <summary>Out of the car: every loop fades out (Update).</summary>
        public void Stop() { ride = null; motor = false; }

        /// <summary>The glass moves or stands still (the director, every frame of a ride).</summary>
        public void WindowMotor(bool moving) { motor = moving; }
        bool motor;

        public AudioClip Clip(CarSound s)
        {
            switch (s)
            {
                case CarSound.DoorOpen: return doorOpen;
                case CarSound.DoorClose: return doorClose;
                case CarSound.BeltClick: return beltClick;
                case CarSound.BeltRelease: return beltRelease;
                case CarSound.RadioClick: return radioClick;
                case CarSound.GloveBox: return gloveBox;
                case CarSound.Visor: return visor;
                case CarSound.NaviChime: return naviChime;
                case CarSound.IndicatorTick: return indicatorTick;
                default: return reverseBeep;
            }
        }

        float ShotDb(CarSound s)
        {
            switch (s)
            {
                case CarSound.DoorOpen: case CarSound.DoorClose: return doorDb;
                case CarSound.BeltClick: case CarSound.BeltRelease: return beltDb;
                case CarSound.RadioClick: return clickDb;
                case CarSound.GloveBox: return gloveDb;
                case CarSound.Visor: return visorDb;
                case CarSound.NaviChime: return chimeDb;
                default: return tickDb;
            }
        }

        /// <summary>A one-shot from a world point (the part).</summary>
        public void Shot(CarSound s, Vector3 at)
        {
            var c = Clip(s);
            if (c == null || sShot == null) return;
            sShot.transform.position = at;
            sShot.PlayOneShot(c, Db(ShotDb(s)));
        }

        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.05f);
            TransitAudio.Run(sMotor, motor ? Db(motorDb) : 0f, 1f, dt);
            var f = ride != null ? ride.Veh : null;
            if (f == null || !f.active)
            {
                Stop();
                TransitAudio.Run(sIdle, 0f, 1f, dt); TransitAudio.Run(sLow, 0f, 1f, dt); TransitAudio.Run(sMid, 0f, 1f, dt);
                TransitAudio.Run(sRoad, 0f, 1f, dt); TransitAudio.Run(sRadio, 0f, 1f, dt);
                return;
            }
            float v = f.v;
            smoothA = Mathf.MoveTowards(smoothA, Mathf.Clamp(f.a, -3f, 2f), 6f * Time.deltaTime);
            float throttle = Mathf.Clamp01(smoothA / 1.2f);
            // crossfade: idle below lowFrom, low up to midFrom, mid above (equal-power-ish linear blend over a 1.5 m/s band)
            float wIdle = 1f - Mathf.Clamp01(v / Mathf.Max(0.01f, lowFrom));
            float wMid = Mathf.Clamp01((v - midFrom) / 1.5f);
            float wLow = Mathf.Clamp01(1f - wIdle - wMid);
            float load = Db(engineDb) * (0.8f + 0.35f * throttle);
            float pLow = Mathf.Lerp(pitchIdle, pitchLowTop, Mathf.Clamp01(v / midFrom)) + 0.04f * throttle;
            float pMid = Mathf.Lerp(1f, pitchMidTop, Mathf.Clamp01((v - midFrom) / Mathf.Max(0.1f, midFull - midFrom))) + 0.03f * throttle;
            TransitAudio.Run(sIdle, load * wIdle, pitchIdle, dt);
            TransitAudio.Run(sLow, load * wLow, pLow, dt);
            TransitAudio.Run(sMid, load * wMid, pMid, dt);
            float u = Mathf.Clamp01(v / 11f);
            bool radio = director != null && director.RadioOn;
            bool windowOpen = director != null && director.WindowOpen;
            // road louder with the window open (the glass no longer between): level only, no filter (audio rule 8)
            float road = Db(roadDb) * Mathf.Pow(u, 0.9f) * (windowOpen ? Db(windowRoadBoostDb) : 1f);
            TransitAudio.Run(sRoad, v > 0.3f ? road : 0f, 0.85f + 0.3f * u, dt);
            TransitAudio.Run(sRadio, radio ? Db(radioDb) : 0f, 1f, dt);
            // indicator / hazard ticks: one tick on each blink edge of the ride car's indicator lamps
            int ind = ride.Rig != null ? ride.Rig.indState : 0;
            if (ind != lastInd && indicatorTick != null) sTick.PlayOneShot(indicatorTick, Db(tickDb));
            lastInd = ind;
        }
    }
}
