// IwTrafficSystem.cs  -  Living Iwatsuki traffic (Design/TownLife/BUILD_PROMPT.md 7): spawns, simulates and draws the cars, kei vans,
// scooters and bicycles of the town on the lane graph, and gives them sound. Story-neutral. One per world scene, under
// IwatsukiRuntime/Traffic (IwWorldBuilder.Traffic). The simulation itself is IwTrafficSim; this shell does:
//   * density: target count = cap(quality) x density(clock) x 0.85 (Obon), cap Low 12 / Medium 26 / High 36 (TL-15, TL-31); density over the game
//     clock: high 17:00-19:30, medium to 21:00, low to 23:30, sparse to 01:00, near zero to 05:00, then the day curve;
//   * spawning in a bubble round the player: only out of the camera frustum and farther than 60 m (35 m in a parking lot, 25 m in the
//     first seconds), never farther than 200 m; despawning out of view beyond 230 m, at trip ends (lots, TL-7) and dead ends;
//   * pools per vehicle type, pre-warmed in Awake (no Instantiate during play), a random paint each time a pooled car is spawned;
//   * drawing: transform, wheel spin, brake pitch, lamps (each driver switches on between 18:20 and 18:38, sunset is 18:31 on 15 Aug in
//     Saitama, and off between 05:00 and 05:15; review M5), indicators at 1.5 Hz, bicycle legs, beams + road glow at night within 90 m,
//     riders hidden beyond 60 m on Low; beyond 260 m a vehicle is simulated only and its GameObject is off (back on within 250 m);
//   * sound: 3 engine loop voices (the nearest vehicles within 70 m win; pitch and level from speed; a third of the ordinary cars are
//     hybrids, nearly silent below 20 km/h) + 1 road voice (tyre roll of the nearest vehicle that is moving faster than 3 m/s) + 1
//     one-shot voice (horn, bell; one per frame, no Doppler), preset Vehicle3D (Doppler 1, min 7 m) on the Positional group; a voice
//     that moves to another vehicle, and every voice after a listener jump, plays at Doppler 0 for 2 frames (S§10.2); while a train
//     is near only 1 engine loop + the one-shot voice (TL-20);
//   * the CPU time sits in IwPerf slot Traffic (budget 0.6 ms), no allocation per frame.
// Iwatsuki never references Game: the game pushes the player (Player), the quality (Quality) and Suppressed in through statics.
using System;
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwTrafficSystem : MonoBehaviour
    {
        public static readonly int[] CapByQuality = { 12, 26, 36 };   // TL-31: was 8 / 16 / 24, too few to see
        public const float ObonFactor = 0.85f, SpawnMin = 60f, SpawnMinLot = 35f, SpawnMinStart = 25f, SpawnMax = 140f, DespawnFar = 170f;   // TL-31: kept near the player (was 200 / 230)
        public const float HeadlightsFrom = 18 * 60 + 20, HeadlightsSpread = 18f, HeadlightsOffFrom = 5 * 60, HeadlightsOffSpread = 15f;
        public const float FxRange = 90f, RiderRangeLow = 60f, VoiceRange = 70f, DrawRange = 260f, DrawBack = 250f;
        public const float HybridShare = 0.35f, HybridQuietBelow = 5.5f, RoadFrom = 3f, RoadFull = 11f, RoadRange = 45f;
        public const int LoopVoices = 3;

        /// <summary>Town life quality from the game's options (0 Low, 1 Medium, 2 High; default Medium).</summary>
        public static int Quality = 1;
        /// <summary>The player's feet (set by the game); null = the listener / camera position.</summary>
        public static Transform Player;
        public static float PlayerRadius = 0.35f;
        /// <summary>Set by the game every frame while the player rides (Design/Bike BK-6): the bike's centre, velocity and mode; Walking
        /// (the default) uses Player's position and PlayerRadius as before.</summary>
        public static Vector3 PlayerMotionPos, PlayerMotionVel, PlayerMotionFwd;
        /// <summary>A car sounded its horn at the player (it stood blocked by them for HornAfter): the car's position. The game's bike
        /// turns it into a near-miss event (BK-17).</summary>
        public static event Action<Vector3> PlayerHonked;
        public static TlPlayerMode PlayerMode;
        public const float RideHalfWidth = 0.32f, RideHalfLength = 0.9f;

        /// <summary>The game's player motion (Walking resets to the feet / stopped-leader behaviour).</summary>
        public static void SetPlayerMotion(Vector3 position, Vector3 velocity, TlPlayerMode mode) { SetPlayerMotion(position, velocity, mode, Vector3.zero); }

        /// <summary>As above, with the vehicle's heading (flat unit vector): the sim then treats the player as a bike-long footprint
        /// (RideHalfLength either side of `position`) instead of a circle (review R1 #8).</summary>
        public static void SetPlayerMotion(Vector3 position, Vector3 velocity, TlPlayerMode mode, Vector3 forward)
        {
            PlayerMotionPos = position; PlayerMotionVel = velocity; PlayerMode = mode; PlayerMotionFwd = forward;
        }
        /// <summary>True stops spawning and hides nothing (the game sets it outside play); vehicles keep driving.</summary>
        public static bool Suppressed;
        public static IwTrafficSystem Current { get; private set; }

        [Serializable]
        public class TypeEntry
        {
            public string name;
            public GameObject prefab;
            public int pool = 4;
            public Material[] paints = new Material[0];       // body colours (cars, scooters)
            public float[] paintWeights = new float[0];
            public AudioClip loop;
            public float loopGain = 1f, pitchIdle = 0.8f, pitchFast = 1.3f;
        }

        public IwLaneGraph graph;
        public TypeEntry[] types = new TypeEntry[IwTrafficSim.TypeCount];
        public Material[] riderTops = new Material[0];
        public IwSignalController signals;
        public Transform listener;
        public AudioMixerGroup group;
        public FtfAudioSourcePreset vehiclePreset;
        public AudioClip horn, bell;
        [Tooltip("Tyre roll on asphalt (own synthesis), played by the road voice at the nearest moving vehicle.")] public AudioClip road;
        public float roadGain = 1f;
        public uint seed = 20260815;
        [Tooltip("Tests: no spawning by the system (they spawn by hand).")] public bool manualSpawn;

        public IwTrafficSim Sim { get; private set; }
        public int Target { get; private set; }

        IwVehicleRig[] objOf;                 // sim vehicle index -> its GameObject
        IwVehicleRig[][] pool;                // per type, free instances
        int[] poolFree;
        Camera cam;
        readonly Plane[] planes = new Plane[6];
        float spawnTimer, camTimer, voiceTimer, startTime;
        Vector3 viewPos;
        AudioSource[] voices;
        int[] voiceVeh;
        float[] voiceGain;
        AudioSource oneShot, roadVoice;
        int roadVeh = -1;
        float roadGainNow;
        IwDopplerGuard guard;                 // loop voices 0..LoopVoices-1, then the road voice
        float[] lastS;
        int[] lastSeg;
        float[] lampOn, lampOff;              // per sim vehicle: when this driver switches the lamps on / off (minute of day)
        bool[] hybrid;

        void Awake()
        {
            Current = this;
            if (graph == null) { enabled = false; return; }
            Sim = new IwTrafficSim(graph);
            Sim.Seed(seed);
            if (signals != null) Sim.Light = signals.Light;
            objOf = new IwVehicleRig[IwTrafficSim.MaxVehicles];
            lastS = new float[IwTrafficSim.MaxVehicles]; lastSeg = new int[IwTrafficSim.MaxVehicles];
            lampOn = new float[IwTrafficSim.MaxVehicles]; lampOff = new float[IwTrafficSim.MaxVehicles]; hybrid = new bool[IwTrafficSim.MaxVehicles];
            var rnd = new System.Random((int)seed);
            pool = new IwVehicleRig[IwTrafficSim.TypeCount][];
            poolFree = new int[IwTrafficSim.TypeCount];
            for (int t = 0; t < IwTrafficSim.TypeCount; t++)
            {
                var e = t < types.Length ? types[t] : null;
                if (e == null || e.prefab == null) { pool[t] = new IwVehicleRig[0]; continue; }
                pool[t] = new IwVehicleRig[e.pool];
                for (int i = 0; i < e.pool; i++)
                {
                    var go = Instantiate(e.prefab, transform);
                    go.name = e.prefab.name + "_" + i;
                    var rig = go.GetComponent<IwVehicleRig>();
                    rig.Init();
                    rig.poolType = t;
                    if (e.paints.Length > 0) rig.ApplyPaint(e.paints[Pick(rnd, e.paintWeights, e.paints.Length)]);
                    if (riderTops.Length > 0) rig.ApplyRiderTop(riderTops[rnd.Next(riderTops.Length)]);
                    rig.SetLamps(0); rig.SetIndicator(0, false); rig.SetFx(false);
                    go.SetActive(false);
                    pool[t][i] = rig;
                }
                poolFree[t] = e.pool;
                var r0 = pool[t].Length > 0 ? pool[t][0] : null;
                if (r0 != null) Sim.SetSpec((IwTrafficSim.VType)t, r0.length, r0.width * 0.5f, r0.wheelbase);
            }
            BuildVoices();
            startTime = Time.time;
        }

        void OnDestroy() { if (Current == this) Current = null; }
        void OnEnable() { FtfListenerFollower.ListenerTeleported += OnTeleport; }
        void OnDisable() { FtfListenerFollower.ListenerTeleported -= OnTeleport; }
        void OnTeleport() { if (guard != null) guard.JumpAll(); }

        static int Pick(System.Random r, float[] w, int n)
        {
            if (w == null || w.Length != n) return r.Next(n);
            float sum = 0f; for (int i = 0; i < n; i++) sum += w[i];
            float x = (float)r.NextDouble() * sum;
            for (int i = 0; i < n; i++) { if (x < w[i]) return i; x -= w[i]; }
            return n - 1;
        }

        void BuildVoices()
        {
            voices = new AudioSource[LoopVoices]; voiceVeh = new int[LoopVoices]; voiceGain = new float[LoopVoices];
            for (int i = 0; i < LoopVoices; i++)
            {
                var go = new GameObject("TrafficVoice" + i); go.transform.SetParent(transform, false);
                var s = go.AddComponent<AudioSource>();
                if (vehiclePreset != null) vehiclePreset.Apply(s); else { s.spatialBlend = 1f; s.minDistance = 7f; s.maxDistance = 500f; s.dopplerLevel = 1f; }
                s.outputAudioMixerGroup = group; s.loop = true; s.playOnAwake = false; s.volume = 0f;
                voices[i] = s; voiceVeh[i] = -1;
            }
            var o = new GameObject("TrafficOneShot"); o.transform.SetParent(transform, false);
            oneShot = o.AddComponent<AudioSource>();
            if (vehiclePreset != null) vehiclePreset.Apply(oneShot); else { oneShot.spatialBlend = 1f; oneShot.minDistance = 7f; }
            oneShot.outputAudioMixerGroup = group; oneShot.playOnAwake = false; oneShot.loop = false;
            oneShot.dopplerLevel = 0f;          // it hops to whichever vehicle sounds its horn; horn taps come from vehicles that stand
            var rg = new GameObject("TrafficRoad"); rg.transform.SetParent(transform, false);
            roadVoice = rg.AddComponent<AudioSource>();
            if (vehiclePreset != null) vehiclePreset.Apply(roadVoice); else { roadVoice.spatialBlend = 1f; roadVoice.minDistance = 7f; roadVoice.maxDistance = 500f; roadVoice.dopplerLevel = 1f; }
            roadVoice.outputAudioMixerGroup = group; roadVoice.playOnAwake = false; roadVoice.loop = true; roadVoice.volume = 0f; roadVoice.clip = road;
            var all = new AudioSource[LoopVoices + 1];
            for (int i = 0; i < LoopVoices; i++) all[i] = voices[i];
            all[LoopVoices] = roadVoice;
            guard = new IwDopplerGuard(all);
        }

        // ------------------------------------------------------------------------------------------------ density
        /// <summary>Share of the cap wanted at a minute of the day (0..1).</summary>
        public static float Density(float minuteOfDay)
        {
            float h = IwTownClock.Wrap(minuteOfDay) / 60f;
            if (h < 1f) return 0.2f;               // 00-01 sparse
            if (h < 5f) return 0.05f;              // 01-05 near zero
            if (h < 7f) return Mathf.Lerp(0.05f, 0.65f, (h - 5f) / 2f);
            if (h < 9f) return 1f;                 // morning
            if (h < 17f) return 0.65f;             // day
            if (h < 19.5f) return 1f;              // evening high
            if (h < 21f) return 0.65f;             // medium
            if (h < 23.5f) return 0.4f;            // low
            return 0.2f;                           // sparse
        }

        public static int TargetCount(float minuteOfDay, int quality)
        {
            int cap = CapByQuality[Mathf.Clamp(quality, 0, 2)];
            return Mathf.RoundToInt(cap * Density(minuteOfDay) * ObonFactor);
        }

        /// <summary>Share of two-wheelers among new vehicles (bicycles, scooters) by hour.</summary>
        static void TwoWheelerShare(float minuteOfDay, out float bikes, out float scooters)
        {
            float h = IwTownClock.Wrap(minuteOfDay) / 60f;
            if (h >= 6f && h < 21f) { bikes = 0.22f; scooters = 0.08f; }
            else if (h >= 21f && h < 23.5f) { bikes = 0.12f; scooters = 0.06f; }
            else { bikes = 0.05f; scooters = 0.05f; }
        }

        // ------------------------------------------------------------------------------------------------ frame
        void Update()
        {
            if (Sim == null) return;
            using (IwPerf.Scope(IwPerf.Slot.Traffic))
            {
                float dt = Mathf.Min(Time.deltaTime, 0.1f);
                UpdateView();
                if (!manualSpawn) Manage(dt);
                if (dt > 0f) Sim.Step(dt);
                Draw(dt);
                Sound(dt);
            }
        }

        void UpdateView()
        {
            camTimer -= Time.unscaledDeltaTime;
            if (cam == null || camTimer <= 0f) { cam = Camera.main; camTimer = 1f; }
            if (cam != null) { GeometryUtility.CalculateFrustumPlanes(cam, planes); viewPos = cam.transform.position; }
            else if (listener != null) viewPos = listener.position;
            var p = Player != null ? Player.position : (listener != null ? listener.position : viewPos);
            bool moving = Player != null && PlayerMode != TlPlayerMode.Walking;
            if (moving) p = PlayerMotionPos;
            Sim.player = p; Sim.hasPlayer = Player != null || listener != null || cam != null;
            Sim.playerRadius = moving ? RideHalfWidth : PlayerRadius;
            Sim.playerVel = moving ? PlayerMotionVel : Vector3.zero; Sim.playerMode = moving ? PlayerMode : TlPlayerMode.Walking;
            Sim.playerHalfLength = moving ? RideHalfLength : 0f;
            Sim.playerFwd = moving ? PlayerMotionFwd : Vector3.zero;
        }

        /// <summary>A building or wall stands between the camera and p (one ray; vehicles and triggers ignored). Only asked for
        /// vehicles that want to leave, a few per frame at most.</summary>
        public bool Hidden(Vector3 p)
        {
            if (cam == null) return false;
            if (losMask == 0) losMask = ~((1 << Mathf.Max(0, LayerMask.NameToLayer("Vehicle"))) | (1 << 2));   // not vehicles, not Ignore Raycast
            return Physics.Linecast(viewPos, p + Vector3.up * 1.2f, losMask, QueryTriggerInteraction.Ignore);
        }
        int losMask;

        public bool Visible(Vector3 p, float radius)
        {
            if (cam == null) return false;
            var c = p + Vector3.up * 1f;
            for (int i = 0; i < 6; i++) if (planes[i].GetDistanceToPoint(c) < -radius) return false;
            return (c - viewPos).sqrMagnitude < 400f * 400f;
        }

        void Manage(float dt)
        {
            Target = Suppressed ? Sim.ActiveCount : TargetCount(IwTownClock.MinuteOfDay, Quality);
            // despawn
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
            {
                var f = Sim.V[i];
                if (!f.active) continue;
                float d = Flat(f.pos - viewPos);
                bool vis = Visible(f.pos, 3f);
                bool gone = false;
                if (!vis && d > DespawnFar) gone = true;
                else if (f.wantsDespawn)
                {
                    if ((!vis || Hidden(f.pos)) && d > 25f) gone = true;     // behind a building counts as out of sight (TL-31)
                    else if (!f.atDeadEnd) { f.wantsDespawn = false; f.parkS = -1f; }   // seen: keep driving
                }
                else if (!vis && d > 80f && Sim.ActiveCount > Target + 1) gone = true;
                else if (!vis && f.v < 0.1f && f.age > 120f && d > 40f) gone = true;   // stuck guard
                if (gone) Release(f);
            }
            // spawn
            spawnTimer -= dt;
            if (spawnTimer > 0f || Sim.ActiveCount >= Target) return;
            spawnTimer = Time.time - startTime < 3f ? 0.02f : 0.4f;
            for (int tries = 0; tries < 6; tries++) if (TrySpawn()) break;
        }

        static float Flat(Vector3 d) { d.y = 0f; return d.magnitude; }

        bool TrySpawn()
        {
            bool start = Time.time - startTime < 3f;
            int seg; float s; bool lot = false;
            if (graph.portals.Length > 0 && Sim.Rand01() < 0.4f)
            {
                var p = graph.portals[(int)(Sim.NextRand() % (uint)graph.portals.Length)];
                if (p.kind == TlPortalKind.Sink) return false;
                seg = p.seg; s = p.s; lot = p.kind == TlPortalKind.Lot;
            }
            else
            {
                seg = (int)(Sim.NextRand() % (uint)graph.SegCount);
                var g0 = graph.segs[seg];
                if (g0.connector) return false;
                s = Sim.Rand01() * g0.length;
            }
            var g = graph.segs[seg];
            int h = 0; Vector3 pos, dir;
            graph.Eval(seg, s, ref h, out pos, out dir);
            float d = Flat(pos - viewPos);
            float min = start ? SpawnMinStart : lot ? SpawnMinLot : SpawnMin;
            if (d < min || d > SpawnMax || Visible(pos, 4f)) return false;
            var t = PickType(g.box);
            if (t < 0 || Sim.BadStart(seg, (IwTrafficSim.VType)t)) return false;
            var f = Sim.Spawn((IwTrafficSim.VType)t, seg, s, lot ? 0f : Mathf.Min(g.speed, IwTrafficSim.DefaultSpec((IwTrafficSim.VType)t).v0Max) * 0.8f, 14f);
            if (f == null) return false;
            Bind(f);
            return true;
        }

        int PickType(TlBox box)
        {
            float bikes, scooters;
            TwoWheelerShare(IwTownClock.MinuteOfDay, out bikes, out scooters);
            float r = Sim.Rand01();
            int t;
            if (r < bikes) t = (int)IwTrafficSim.VType.Bicycle;
            else if (r < bikes + scooters) t = (int)IwTrafficSim.VType.Scooter;
            else
            {
                // cars: on the wide roads about 4 in 10 are kei class (Saitama has fewer kei cars than the national mix, review M5),
                // the rest minivans and hatchbacks; the narrow kei-only lanes (TL-5) only take kei bodies
                float c = Sim.Rand01();
                if (box == TlBox.Kei) t = c < 0.4f ? 0 : c < 0.75f ? 1 : c < 0.9f ? 2 : 3;
                else t = c < 0.18f ? 0 : c < 0.30f ? 1 : c < 0.35f ? 2 : c < 0.39f ? 3 : c < 0.72f ? 4 : 5;
            }
            if (poolFree[t] > 0) return t;
            for (int i = 0; i < 6; i++) if (poolFree[i] > 0 && IwTrafficSim.Fits((IwTrafficSim.VType)i, box)) return i;
            return -1;
        }

        /// <summary>Gives a pooled GameObject to a vehicle the simulation just spawned (tests call it after Sim.Spawn too).</summary>
        public bool Bind(IwTrafficSim.Veh f)
        {
            int t = (int)f.type;
            if (poolFree[t] <= 0) { Sim.Despawn(f); return false; }
            var rig = pool[t][--poolFree[t]];
            pool[t][poolFree[t]] = null;
            objOf[f.index] = rig;
            rig.lampState = -1; rig.indState = -2;
            // a fresh paint each time the pooled body is used (no allocation: the rig keeps its material arrays), the driver's habits
            var e = types[t];
            if (e != null && e.paints.Length > 0) rig.ApplyPaint(e.paints[PickW(e.paintWeights, e.paints.Length)]);
            lampOn[f.index] = HeadlightsFrom + Sim.Rand01() * HeadlightsSpread;
            lampOff[f.index] = HeadlightsOffFrom + Sim.Rand01() * HeadlightsOffSpread;
            hybrid[f.index] = (f.type == IwTrafficSim.VType.Minivan || f.type == IwTrafficSim.VType.Hatch) && Sim.Rand01() < HybridShare;
            rig.transform.SetPositionAndRotation(f.pos, Quaternion.LookRotation(f.fwd, Vector3.up));
            rig.gameObject.SetActive(true);
            lastS[f.index] = f.s; lastSeg[f.index] = f.seg;
            return true;
        }

        public void Release(IwTrafficSim.Veh f)
        {
            var rig = objOf[f.index];
            objOf[f.index] = null;
            if (rig != null)
            {
                rig.gameObject.SetActive(false);
                int t = rig.poolType;
                pool[t][poolFree[t]++] = rig;
            }
            for (int i = 0; i < LoopVoices; i++) if (voiceVeh[i] == f.index) { voiceVeh[i] = -1; voices[i].Stop(); voiceGain[i] = 0f; }
            if (roadVeh == f.index) { roadVeh = -1; roadGainNow = 0f; roadVoice.volume = 0f; }
            Sim.Despawn(f);
        }

        public IwVehicleRig RigOf(IwTrafficSim.Veh f) { return objOf[f.index]; }

        int PickW(float[] w, int n)
        {
            if (w == null || w.Length != n) return (int)(Sim.NextRand() % (uint)n);
            float sum = 0f; for (int i = 0; i < n; i++) sum += w[i];
            float x = Sim.Rand01() * sum;
            for (int i = 0; i < n; i++) { if (x < w[i]) return i; x -= w[i]; }
            return n - 1;
        }

        /// <summary>The vehicle's lamps are on at this minute of the day (its own switch-on time at dusk, off after dawn).</summary>
        public bool LampsOn(IwTrafficSim.Veh f, float minuteOfDay) { return minuteOfDay >= lampOn[f.index] || minuteOfDay < lampOff[f.index]; }

        // ------------------------------------------------------------------------------------------------ drawing
        void Draw(float dt)
        {
            float m = IwTownClock.MinuteOfDay;
            bool blink = (Time.time * 1.5f) % 1f < 0.5f;
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
            {
                var f = Sim.V[i];
                var rig = objOf[i];
                if (!f.active || rig == null) continue;
                float d = Flat(f.pos - viewPos);
                // travelled distance (segment changes: the new s plus what was left of the old)
                float ds = f.seg == lastSeg[i] ? f.s - lastS[i] : Mathf.Max(0f, f.v * dt);
                lastS[i] = f.s; lastSeg[i] = f.seg;
                // far: simulated only, the GameObject off (a car that drove away in view must not freeze there); back on within 250 m
                bool shown = rig.gameObject.activeSelf;
                if (shown && d > DrawRange) { rig.gameObject.SetActive(false); continue; }
                if (!shown) { if (d > DrawBack) continue; rig.gameObject.SetActive(true); rig.lampState = -1; rig.indState = -2; }
                bool lightsOn = LampsOn(f, m);
                var rot = Quaternion.LookRotation(f.fwd, Vector3.up);
                if (rig.body != null)
                {
                    float target = Mathf.Clamp(-f.a * 0.35f, -1.2f, 2f);   // nose dips up to 2 degrees under braking
                    rig.pitch = Mathf.MoveTowards(rig.pitch, target, 6f * dt);
                    rig.body.localRotation = Quaternion.Euler(rig.pitch, 0f, 0f);
                }
                rig.transform.SetPositionAndRotation(f.pos, rot);
                if (d < 120f || dt <= 0f) rig.Spin(Mathf.Max(0f, ds), f.a > -0.3f && f.v > 0.3f, dt);
                bool braking = f.a < -1f || f.v < 0.2f;
                bool isBike = f.type == IwTrafficSim.VType.Bicycle;
                int lamp = isBike ? (lightsOn ? 1 : 0) : (lightsOn ? (braking ? 3 : 1) : (braking ? 2 : 0));
                rig.SetLamps(lamp);
                rig.SetIndicator(isBike ? 0 : Sim.Indicator(f), blink);
                rig.SetFx(lightsOn && d < FxRange && !isBike);
                rig.SetRiders(Quality > 0 || d < RiderRangeLow);
            }
        }

        // ------------------------------------------------------------------------------------------------ sound
        void Sound(float dt)
        {
            if (voices == null) return;
            voiceTimer -= dt;
            if (voiceTimer <= 0f)
            {
                voiceTimer = 0.25f;
                // the LoopVoices nearest vehicles within VoiceRange keep or get a voice (only 1 while a train is near: voice budget, TL-20)
                int active = IwTrainSystem.TrainNear ? 1 : LoopVoices;
                for (int k = 0; k < LoopVoices; k++)
                {
                    if (k >= active) { want[k] = -1; continue; }
                    int best = -1; float bd = VoiceRange * VoiceRange;
                    for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
                    {
                        var f = Sim.V[i];
                        if (!f.active || types[(int)f.type] == null || types[(int)f.type].loop == null) continue;
                        bool taken = false;
                        for (int j = 0; j < k; j++) if (want[j] == i) taken = true;
                        if (taken) continue;
                        var dd = f.pos - viewPos; dd.y = 0f;
                        float q = dd.sqrMagnitude;
                        if (q < bd) { bd = q; best = i; }
                    }
                    want[k] = best;
                }
                for (int k = 0; k < LoopVoices; k++)
                {
                    int vi = voiceVeh[k];
                    bool keep = false;
                    for (int j = 0; j < LoopVoices; j++) if (want[j] == vi && vi >= 0) keep = true;
                    if (keep) continue;
                    if (vi >= 0 && voiceGain[k] > 0.02f) continue;            // fading out first
                    voiceVeh[k] = -1;
                    for (int j = 0; j < LoopVoices; j++)
                    {
                        int cand = want[j];
                        if (cand < 0) continue;
                        bool has = false;
                        for (int q = 0; q < LoopVoices; q++) if (voiceVeh[q] == cand) has = true;
                        if (has) continue;
                        var cf = Sim.V[cand];
                        var e = types[(int)cf.type];
                        voiceVeh[k] = cand; voiceGain[k] = 0f;
                        guard.Jump(k);                                          // the voice hops to another vehicle: no Doppler sweep
                        voices[k].transform.position = cf.pos + Vector3.up * 0.6f;
                        voices[k].clip = e.loop; voices[k].volume = 0f;
                        voices[k].time = (cand * 1.37f) % Mathf.Max(0.1f, e.loop.length);
                        voices[k].Play();
                        break;
                    }
                }
                // the road voice: tyre roll of the nearest vehicle moving faster than RoadFrom within RoadRange (off while a train is near)
                int rbest = -1; float rbd = RoadRange * RoadRange;
                if (road != null && !IwTrainSystem.TrainNear)
                    for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
                    {
                        var f = Sim.V[i];
                        if (!f.active || f.spec.twoWheeler || f.v < RoadFrom) continue;
                        var dd = f.pos - viewPos; dd.y = 0f;
                        float q = dd.sqrMagnitude;
                        if (q < rbd) { rbd = q; rbest = i; }
                    }
                if (rbest != roadVeh && (roadVeh < 0 || roadGainNow < 0.02f || rbest < 0))
                {
                    if (rbest >= 0 && roadVeh != rbest)
                    {
                        guard.Jump(LoopVoices);
                        roadVoice.transform.position = Sim.V[rbest].pos + Vector3.up * 0.3f;
                        if (!roadVoice.isPlaying) { roadVoice.time = (rbest * 2.11f) % Mathf.Max(0.1f, road.length); roadVoice.Play(); }
                    }
                    roadVeh = rbest;
                }
            }
            guard.Tick();
            for (int k = 0; k < LoopVoices; k++)
            {
                int vi = voiceVeh[k];
                var src = voices[k];
                if (vi < 0) { if (src.isPlaying && voiceGain[k] <= 0f) src.Stop(); continue; }
                var f = Sim.V[vi];
                if (!f.active) { voiceVeh[k] = -1; src.Stop(); continue; }
                bool wanted = false;
                for (int j = 0; j < LoopVoices; j++) if (want[j] == vi) wanted = true;
                voiceGain[k] = Mathf.MoveTowards(voiceGain[k], wanted ? 1f : 0f, 2f * dt);
                var e = types[(int)f.type];
                float sp = Mathf.Clamp01(f.v / 12f);
                float level = f.type == IwTrafficSim.VType.Bicycle ? (f.a <= 0.05f && f.v > 1f ? 1f : 0f) : 0.35f + 0.65f * sp;
                if (hybrid[vi]) level *= f.v < HybridQuietBelow ? 0.2f : 0.6f;     // hybrids: electric at town speed, the engine cuts in above
                src.volume = e.loopGain * level * voiceGain[k];
                src.pitch = Mathf.Lerp(e.pitchIdle, e.pitchFast, sp);
                src.transform.position = f.pos + Vector3.up * 0.6f;
                if (voiceGain[k] <= 0f && !wanted) { voiceVeh[k] = -1; src.Stop(); }
            }
            // road voice level: tyre roll grows with speed (none below RoadFrom, full from RoadFull), fades in / out over 0.5 s
            float rTarget = 0f;
            if (roadVeh >= 0)
            {
                var f = Sim.V[roadVeh];
                if (!f.active) roadVeh = -1;
                else
                {
                    rTarget = Mathf.Clamp01((f.v - RoadFrom) / (RoadFull - RoadFrom));
                    roadVoice.transform.position = f.pos + Vector3.up * 0.3f;
                    roadVoice.pitch = 0.85f + 0.3f * Mathf.Clamp01(f.v / 14f);
                }
            }
            roadGainNow = Mathf.MoveTowards(roadGainNow, rTarget, 2f * dt);
            roadVoice.volume = roadGain * roadGainNow;
            if (roadGainNow <= 0f && roadVoice.isPlaying && roadVeh < 0) roadVoice.Stop();
            // a car honks at the player (blocked by them): tell the game (near-miss event of the bike, BK-17); no allocation
            var honk = PlayerHonked;
            if (honk != null)
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { var f = Sim.V[i]; if (f.active && f.hornNow && !f.spec.twoWheeler) honk(f.pos); }
            // horn taps and bells: one at a time on the one-shot voice (a tap while another still sounds is dropped: review M5 R2-C2)
            for (int i = 0; i < IwTrafficSim.MaxVehicles && !oneShot.isPlaying; i++)
            {
                var f = Sim.V[i];
                if (!f.active || !f.hornNow) continue;
                var clip = f.spec.twoWheeler && f.type == IwTrafficSim.VType.Bicycle ? bell : horn;
                if (clip == null) continue;
                oneShot.transform.position = f.pos + Vector3.up * 0.8f;
                oneShot.clip = clip; oneShot.volume = 1f; oneShot.Play();
                HornCount++;
                break;
            }
        }

        readonly int[] want = new int[LoopVoices];
        /// <summary>Horn taps played so far (tests).</summary>
        public int HornCount { get; private set; }
    }
}
