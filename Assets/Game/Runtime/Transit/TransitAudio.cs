// TransitAudio.cs  -  the game side's taxi and bus sounds (Design/Transit/BUILD_PROMPT.md 13; RUNTIME_CONTRACT.md "Game side"). On
// GameRuntime/Transit next to TaxiDirector and BusDirector. Own-synthesis clips of Tools/transit_audio/ in Assets/Iwatsuki/Audio/Transit
// (no ElevenLabs, audio rule 5: chimes and foley are not voices).
//   taxi cabin  while the player sits in a taxi its outside voices are muted (IwRide.CabinListener), so the cabin plays its own: the hybrid
//               idle and the drive whine crossfaded by speed, the engine loop when the petrol engine joins (above about 8 m/s or under
//               load), the AC fan; the indicator relay on every blink edge of the taxi's indicators;
//   bus cabin   the same for the bus: engine at the back (pitched by a small gearbox, TransitMath.BusRev), tyres and floor, loose panels, the
//               ceiling air conditioner; standing, the outside idle clip as a cabin bed (FR-410);
//   one-shots   door motor and door close, meter start / meter step beep / pay beep, belt click (taxi); IC reader beep, fare-box coins,
//               stop chime (bus), each from a 3D source moved to the part.
// The bus's outside loops, brakes, kneel, doors and door chime are played by IwBusSystem on the bus (Iwatsuki side). One-shots on Foley > Props,
// loops on Ambience > Positional, which the PreScare and Death snapshots silence (S§2.1, S§2.2; FR-49). Sources are made once in Awake, no
// allocation per frame; loops start and stop over about 0.1 s (Run). Levels are dB on the clips, first values from arithmetic (cabin bed
// about R_E - 4 LU like the car cabin, CR-8; door, relay and fan raised to be heard next to it, FR-47), calibrated by the transit render.
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public enum TransitSound { TaxiDoorMotor = 0, TaxiDoorClose = 1, TaxiMeterStart = 2, TaxiMeterBeep = 3, TaxiPayBeep = 4, TaxiBelt = 5, BusIcBeep = 6, BusCoins = 7, BusStopChime = 8 }

    [DisallowMultipleComponent]
    public sealed class TransitAudio : MonoBehaviour
    {
        [Header("Wiring (filled by GameAssembler.Transit)")]
        public FtfAudioSourcePreset preset;
        [Tooltip("Mixer group name of the one-shots (S§2.1: Foley > Props).")] public string group = "Props";
        /// <summary>Mixer group of every loop of a ride (taxi, car cabin, bike, scooter): silent under a scare or the death stack (S§2.2, FR-49).</summary>
        public const string LoopGroup = "Positional";

        [Header("Clips (Assets/Iwatsuki/Audio/Transit, Tools/transit_audio/)")]
        public AudioClip taxiIdle, taxiDrive, taxiEngine, taxiAc, taxiIndicator;
        public AudioClip taxiDoorMotor, taxiDoorClose, taxiMeterStart, taxiMeterBeep, taxiPayBeep, taxiBelt;
        public AudioClip busIcBeep, busCoins, busStopChime;
        public AudioClip busIdle, busEngine, busRoad, busRattle, busVent;

        [Header("Levels (dB on the clip; first values, render-calibrated later)")]
        public float idleDb = -10f, driveDb = -10f, engineDb = -12f, acDb = -14f, indicatorDb = -8f;
        public float doorMotorDb = -8f, doorCloseDb = 0f, meterDb = -14f, payDb = -12f, beltDb = -10f, icDb = -10f, coinsDb = -8f, chimeDb = -10f;
        [Header("Taxi cabin (m/s of the taxi)")]
        public float driveFrom = 0.5f, driveFull = 6f, engineFrom = 8f, engineFull = 12f;
        [Header("Bus cabin (dB on the clip; together about R_E + 2 standing, R_E + 6 at town speed)")]
        public float busIdleDb = -11f, busEngineDb = -7f, busRoadDb = -8f, busRattleDb = -10f, busVentDb = -10f;

        public static readonly string[] ClipNames =
        {
            "Taxi_Idle_Loop", "Taxi_Drive_Loop", "Taxi_Engine_Loop", "Taxi_AC_Loop", "Taxi_Indicator",
            "Taxi_Door_Motor", "Taxi_Door_Close", "Taxi_Meter_Start", "Taxi_Meter_Beep", "Taxi_Pay_Beep", "Taxi_Belt_Click",
            "Bus_IC_Beep", "Bus_Coins", "Bus_Stop_Chime",
            "Bus_Idle_Loop", "Bus_Cabin_Engine", "Bus_Cabin_Road", "Bus_Cabin_Rattle", "Bus_Cabin_Vent",
        };

        AudioSource sIdle, sDrive, sEngine, sAc, sShot, sTick;
        AudioSource bIdle, bEngine, bRoad, bRattle, bVent;
        IwRide ride, busRide;
        int busGear, busShifts; float busPitch, busShift, busLoad;
        int lastInd;
        float smoothA;

        public void SetClips(System.Func<string, AudioClip> load)
        {
            taxiIdle = load(ClipNames[0]); taxiDrive = load(ClipNames[1]); taxiEngine = load(ClipNames[2]); taxiAc = load(ClipNames[3]); taxiIndicator = load(ClipNames[4]);
            taxiDoorMotor = load(ClipNames[5]); taxiDoorClose = load(ClipNames[6]); taxiMeterStart = load(ClipNames[7]); taxiMeterBeep = load(ClipNames[8]);
            taxiPayBeep = load(ClipNames[9]); taxiBelt = load(ClipNames[10]); busIcBeep = load(ClipNames[11]); busCoins = load(ClipNames[12]); busStopChime = load(ClipNames[13]);
            busIdle = load(ClipNames[14]); busEngine = load(ClipNames[15]); busRoad = load(ClipNames[16]); busRattle = load(ClipNames[17]); busVent = load(ClipNames[18]);
        }

        public int Missing()
        {
            int n = 0;
            foreach (var c in new[] { taxiIdle, taxiDrive, taxiEngine, taxiAc, taxiIndicator, taxiDoorMotor, taxiDoorClose, taxiMeterStart, taxiMeterBeep, taxiPayBeep, taxiBelt, busIcBeep, busCoins, busStopChime,
                                     busIdle, busEngine, busRoad, busRattle, busVent })
                if (c == null) n++;
            return n;
        }

        static float Db(float db) { return db <= -79f ? 0f : Mathf.Pow(10f, db / 20f); }

        void Awake()
        {
            var root = FtfAudioRoot.Current;
            var g = root != null ? root.Group(group) : null; var lg = root != null ? root.Group(LoopGroup) : null;
            sIdle = Loop("TaxiIdle", taxiIdle, lg); sDrive = Loop("TaxiDrive", taxiDrive, lg); sEngine = Loop("TaxiEngine", taxiEngine, lg); sAc = Loop("TaxiAc", taxiAc, lg);
            bIdle = Loop("BusIdle", busIdle, lg); bEngine = Loop("BusEngine", busEngine, lg); bRoad = Loop("BusRoad", busRoad, lg);
            bRattle = Loop("BusRattle", busRattle, lg); bVent = Loop("BusVent", busVent, lg);
            sShot = Make("OneShot", g, 1f); sShot.loop = false;
            sTick = Make("Tick", g, 0f); sTick.loop = false;
        }

        AudioSource Make(string n, UnityEngine.Audio.AudioMixerGroup g, float spatial)
        {
            var go = new GameObject("Audio_" + n); go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>();
            if (preset != null) preset.Apply(s); else { s.minDistance = 1f; s.maxDistance = 30f; }
            s.playOnAwake = false;
            s.spatialBlend = spatial;              // cabin beds around the listener (2D); one-shots from the part (3D)
            s.dopplerLevel = 0f;
            s.outputAudioMixerGroup = g;
            return s;
        }

        AudioSource Loop(string n, AudioClip c, UnityEngine.Audio.AudioMixerGroup g)
        {
            var s = Make(n, g, 0f); s.clip = c; s.loop = true; s.volume = 0f;
            return s;
        }

        /// <summary>One frame of a loop: its volume glides to vol (Fade), so it neither starts nor stops with a click; it starts at 0 and stops
        /// only once it is silent (11-11). Nothing in a frame without time: under the pause menu a source says it does not play.
        /// The one helper of all rides: car cabin, bike and scooter too (FR-121).</summary>
        public static void Run(AudioSource s, float vol, float pitch, float dt)
        {
            if (dt <= 0f || s == null || s.clip == null) return;
            bool on = vol > 1e-4f;
            if (!s.isPlaying)
            {
                if (!on) { s.volume = 0f; return; }
                s.volume = 0f; s.time = Random.value * Mathf.Max(0f, s.clip.length - 0.1f); s.Play();
            }
            s.volume = Fade(s.volume, on ? vol : 0f, dt);
            if (on) s.pitch = pitch;
            else if (s.volume <= 0f) s.Stop();
        }

        /// <summary>The volume v one frame later on its way to vol. A share of the way, not a fixed step per second: the loops play at 0.09 to 0.5,
        /// where such a step reached silence in a single frame (X-C1). So the fade is as long for a quiet loop as for a loud one, 80 to 110 ms,
        /// and never a single frame (a slow one counts 50 ms). Below -54 dB on the way out it is 0.</summary>
        public static float Fade(float v, float vol, float dt)
        {
            v = RideMath.Smooth(v, vol, LoopFade, Mathf.Min(dt, 0.05f));
            return vol <= 0f && v < 0.002f ? 0f : v;
        }
        /// <summary>Time constant of the fade (s).</summary>
        public const float LoopFade = 0.02f;

        /// <summary>The player sat down in taxi ride r (or the ride was re-pinned): the cabin beds follow it.</summary>
        public void BeginTaxi(IwRide r) { ride = r; lastInd = r != null && r.Rig != null ? r.Rig.indState : 0; }

        /// <summary>Out of the taxi: every loop fades out (Update).</summary>
        public void StopTaxi() { ride = null; }

        /// <summary>The player sat down in bus ride r: its cabin beds follow it.</summary>
        public void BeginBus(IwRide r) { busRide = r; busGear = 0; busPitch = TransitMath.BusSlow; busShift = 0f; busLoad = 0f; }

        /// <summary>Out of the bus: every loop fades out (Update).</summary>
        public void StopBus() { busRide = null; }

        public bool CabinPlaying { get { return ride != null || busRide != null; } }

        public AudioClip Clip(TransitSound s)
        {
            switch (s)
            {
                case TransitSound.TaxiDoorMotor: return taxiDoorMotor;
                case TransitSound.TaxiDoorClose: return taxiDoorClose;
                case TransitSound.TaxiMeterStart: return taxiMeterStart;
                case TransitSound.TaxiMeterBeep: return taxiMeterBeep;
                case TransitSound.TaxiPayBeep: return taxiPayBeep;
                case TransitSound.TaxiBelt: return taxiBelt;
                case TransitSound.BusIcBeep: return busIcBeep;
                case TransitSound.BusCoins: return busCoins;
                default: return busStopChime;
            }
        }

        float ShotDb(TransitSound s)
        {
            switch (s)
            {
                case TransitSound.TaxiDoorMotor: return doorMotorDb;
                case TransitSound.TaxiDoorClose: return doorCloseDb;
                case TransitSound.TaxiMeterStart: case TransitSound.TaxiMeterBeep: return meterDb;
                case TransitSound.TaxiPayBeep: return payDb;
                case TransitSound.TaxiBelt: return beltDb;
                case TransitSound.BusIcBeep: return icDb;
                case TransitSound.BusCoins: return coinsDb;
                default: return chimeDb;
            }
        }

        /// <summary>Counts every one-shot played (tests).</summary>
        public int ShotCount { get; private set; }
        public TransitSound LastShot { get; private set; }
        /// <summary>Counts the meter step beeps (tests: one per fare step, BUILD_PROMPT 10.4).</summary>
        public int MeterBeeps { get; private set; }
        /// <summary>Counts the pay beeps (tests: Pay plays it, then the door motor follows).</summary>
        public int PayBeeps { get; private set; }

        /// <summary>A one-shot from a world point (the part).</summary>
        public void Shot(TransitSound s, Vector3 at)
        {
            ShotCount++; LastShot = s;
            if (s == TransitSound.TaxiMeterBeep) MeterBeeps++;
            if (s == TransitSound.TaxiPayBeep) PayBeeps++;
            var c = Clip(s);
            if (c == null || sShot == null) return;
            sShot.transform.position = at;
            sShot.PlayOneShot(c, Db(ShotDb(s)));
        }

        void Update() { Step(Mathf.Min(Time.deltaTime, 0.05f)); }

        /// <summary>One frame of the cabin beds (tests call it).</summary>
        public void Step(float dt)
        {
            Taxi(dt);
            Bus(dt);
        }

        void Bus(float dt)
        {
            var f = busRide != null ? busRide.Veh : null;
            if (f == null || !f.active)
            {
                busRide = null;
                if (bIdle == null || !bIdle.isPlaying && !bEngine.isPlaying && !bRoad.isPlaying && !bRattle.isPlaying && !bVent.isPlaying) return;
                Run(bIdle, 0f, 1f, dt); Run(bEngine, 0f, busPitch, dt); Run(bRoad, 0f, 1f, dt); Run(bRattle, 0f, 1f, dt); Run(bVent, 0f, 1f, dt);
                return;
            }
            if (dt <= 0f) return;
            float v = f.v, u = Mathf.Clamp01(v / 12f), moving = Mathf.Clamp01((v - 0.3f) / 1.5f);
            busLoad = Mathf.MoveTowards(busLoad, Mathf.Clamp01(0.35f + f.a * 0.5f), 2f * dt);                 // rolling to a stop 0, cruising 0.35, pulling away 1
            int g0 = busGear; float rev = TransitMath.BusRev(v, ref busGear);
            if (busGear != g0) { busShift = 0.35f; busShifts++; }
            busShift = Mathf.Max(0f, busShift - dt);
            busPitch = RideMath.Smooth(busPitch, rev, busShift > 0f ? 0.12f : 0.25f, dt);
            float pull = busShift > 0f ? 0.5f : 0.7f + 0.3f * busLoad;                                        // off the throttle while it shifts
            Run(bIdle, Db(busIdleDb) * Mathf.Sqrt(1f - moving), 1f, dt);
            Run(bEngine, Db(busEngineDb) * Mathf.Sqrt(moving) * pull, busPitch, dt);
            Run(bRoad, Db(busRoadDb) * u, 0.8f + 0.3f * u, dt);
            Run(bRattle, Db(busRattleDb) * Mathf.Max(u * u, 0.35f * moving), 0.9f + 0.15f * u, dt);
            Run(bVent, Db(busVentDb), 1f, dt);
        }

        /// <summary>The five bus cabin sources and the shifts so far (tests; null before Awake).</summary>
        public AudioSource[] BusSources { get { return new[] { bIdle, bEngine, bRoad, bRattle, bVent }; } }
        public int BusShifts { get { return busShifts; } }

        void Taxi(float dt)
        {
            var f = ride != null ? ride.Veh : null;
            if (f == null || !f.active)
            {
                ride = null;
                Run(sIdle, 0f, 1f, dt); Run(sDrive, 0f, 1f, dt); Run(sEngine, 0f, 1f, dt); Run(sAc, 0f, 1f, dt);
                return;
            }
            float v = f.v;
            smoothA = Mathf.MoveTowards(smoothA, Mathf.Clamp(f.a, -3f, 2f), 6f * dt);
            float load = Mathf.Clamp01(smoothA / 1.2f);
            float wDrive = Mathf.Clamp01((v - driveFrom) / Mathf.Max(0.1f, driveFull - driveFrom));
            float wIdle = 1f - wDrive;
            float wEngine = Mathf.Max(Mathf.Clamp01((v - engineFrom) / Mathf.Max(0.1f, engineFull - engineFrom)), v > 3f ? load * 0.6f : 0f);
            Run(sIdle, Db(idleDb) * wIdle, 1f, dt);
            Run(sDrive, Db(driveDb) * wDrive, 0.85f + 0.3f * Mathf.Clamp01(v / 14f), dt);
            Run(sEngine, Db(engineDb) * wEngine, 0.9f + 0.25f * Mathf.Clamp01(v / 14f) + 0.04f * load, dt);
            Run(sAc, Db(acDb), 1f, dt);
            int ind = ride.Rig != null ? ride.Rig.indState : 0;
            if (ind != lastInd && taxiIndicator != null) sTick.PlayOneShot(taxiIndicator, Db(indicatorDb));
            lastInd = ind;
        }
    }
}
