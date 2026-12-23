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
//   * rides (Design/CarRides 6.3, IwRide): RequestRide spawns a vehicle out of view and pins it to a planned route through the ride's
//     stops; PinVehicle takes over a vehicle already driving (a hailed taxi); at most MaxRides at a time. Ride bodies (IwVehicleRig +
//     IwCabin, rideBodyPrefabs) are pre-warmed like the pools. A pinned vehicle is never removed; after End it is ordinary traffic.
//     PlayerInSim false (a seated passenger) takes the player out of the simulation, so the ride car does not brake for its own
//     passenger; CabinListener mutes the ride car's outside voices.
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
        /// <summary>Fast fill after a start (07-8), a hold of the traffic this long or longer starts one again; seconds without a break a vehicle must be out of
        /// sight before it goes (07-3): behind a building, and out of the picture (FR-130: a look to the side and back takes no car off the street).</summary>
        public const float FillSeconds = 3f, FillAfterHold = 5f, HiddenHold = 0.5f, AwayHold = 3f;
        /// <summary>A vehicle that has not moved for this long is stuck for good (a red light holds one for 45 s at most) and goes unseen.</summary>
        public const float StuckStand = 120f;
        public const float HeadlightsFrom = 18 * 60 + 20, HeadlightsSpread = 18f, HeadlightsOffFrom = 5 * 60, HeadlightsOffSpread = 15f;
        public const float FxRange = 90f, RiderRangeLow = 60f, VoiceRange = 70f, DrawRange = 260f, DrawBack = 250f;
        public const float HybridShare = 0.35f, HybridQuietBelow = 5.5f, RoadFrom = 3f, RoadFull = 11f, RoadRange = 45f;
        public const int LoopVoices = 3;
        /// <summary>A car parked at the end of its road switches lamps and engine off after this many seconds.</summary>
        public const float EngineOffAfter = 2.5f;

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
        /// <summary>False takes the player out of the simulation (a seated passenger, Design/CarRides 6.1): no vehicle brakes or honks
        /// for them and the bike's player mode is left as it is. Default true.</summary>
        public static bool PlayerInSim = true;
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
        [Tooltip("Ride bodies (IwVehicleRig + IwCabin, Design/CarRides 6.6), pre-warmed MaxRides each.")] public GameObject[] rideBodyPrefabs = new GameObject[0];
        [Tooltip("Body paints for ride bodies (the kei paints).")] public Material[] ridePaints = new Material[0];
        [Header("Transit (Design/Transit/RUNTIME_CONTRACT.md)")]
        [Tooltip("Share of free car spawns that become a taxi by day (05:00-22:00).")] public float taxiShareDay = 0.06f;
        [Tooltip("Share of free car spawns that become a taxi at night (22:00-05:00).")] public float taxiShareNight = 0.04f;

        public IwTrafficSim Sim { get; private set; }
        public int Target { get; private set; }

        IwVehicleRig[] objOf;                 // sim vehicle index -> its GameObject
        IwVehicleRig[][] pool;                // per type, free instances
        int[] poolFree;
        Camera cam;
        readonly Plane[] planes = new Plane[6];
        float spawnTimer, camTimer, voiceTimer, fillLeft, heldFor;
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
        float[] hiddenFor, stoodFor;          // per sim vehicle: seconds out of sight without a break, seconds since it last moved

        void Awake() { Setup(); }

        /// <summary>Awake's work (edit-mode tests call it: Awake does not run there). Idempotent.</summary>
        public void Setup()
        {
            Current = this;
            if (Sim != null) return;
            if (graph == null) { enabled = false; return; }
            Sim = new IwTrafficSim(graph);
            Sim.Seed(seed);
            if (signals != null) Sim.Light = signals.Light;
            objOf = new IwVehicleRig[IwTrafficSim.MaxVehicles];
            lastS = new float[IwTrafficSim.MaxVehicles]; lastSeg = new int[IwTrafficSim.MaxVehicles];
            lampOn = new float[IwTrafficSim.MaxVehicles]; lampOff = new float[IwTrafficSim.MaxVehicles]; hybrid = new bool[IwTrafficSim.MaxVehicles]; hiddenFor = new float[IwTrafficSim.MaxVehicles]; stoodFor = new float[IwTrafficSim.MaxVehicles];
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
            BuildRides();
            fillLeft = FillSeconds;
        }

        void OnDestroy() { if (Current == this) { Current = null; PlayerInSim = true; } }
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

        /// <summary>Share of free car spawns that become a taxi at this minute (taxiShareNight from 22:00 to 05:00, else taxiShareDay; the
        /// estimates of Design/Transit/BUILD_PROMPT.md 10.1). The bus is never a free spawn.</summary>
        public float TaxiShare(float minuteOfDay)
        {
            float m = IwTownClock.Wrap(minuteOfDay);
            return m >= 22f * 60f || m < 5f * 60f ? taxiShareNight : taxiShareDay;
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
                RideTick(dt);
                Draw(dt);
                Sound(dt);
            }
        }

        /// <summary>One frame without spawning or drawing (edit-mode tests of rides); with `manage` the system also spawns and removes as in play.</summary>
        public void StepForTests(float dt, bool manage = false)
        {
            if (Sim == null) return;
            UpdateView();
            if (manage) Manage(dt);
            if (dt > 0f) Sim.Step(dt);
            RideTick(dt);
        }

        void UpdateView()
        {
            camTimer -= Time.unscaledDeltaTime;
            if (cam == null || camTimer <= 0f) { cam = Camera.main; camTimer = 1f; }
            if (cam != null) { GeometryUtility.CalculateFrustumPlanes(cam, planes); viewPos = cam.transform.position; }
            else if (listener != null) viewPos = listener.position;
            if (!PlayerInSim) { Sim.hasPlayer = false; return; }      // a seated passenger: no player code; the bike's mode stays as it is
            var p = Player != null ? Player.position : (listener != null ? listener.position : viewPos);
            bool moving = Player != null && PlayerMode != TlPlayerMode.Walking;
            if (moving) p = PlayerMotionPos;
            Sim.player = p; Sim.hasPlayer = Player != null || listener != null || cam != null;
            Sim.playerRadius = moving ? RideHalfWidth : PlayerRadius;
            Sim.playerVel = moving ? PlayerMotionVel : Vector3.zero; Sim.playerMode = moving ? PlayerMode : TlPlayerMode.Walking;
            Sim.playerHalfLength = moving ? RideHalfLength : 0f;
            Sim.playerFwd = moving ? PlayerMotionFwd : Vector3.zero;
        }

        /// <summary>Both bumpers and the roof of a vehicle at p are behind a building or wall (three rays; one ray to the middle let a thin pole hide a
        /// whole car, 07-3). Only asked for vehicles that want to leave and for places to spawn at, a few per frame at most.</summary>
        public bool Hidden(Vector3 p, Vector3 fwd, float half)
        {
            var e = fwd * Mathf.Max(0f, half - 0.1f);
            return Blocked(p + e + Vector3.up * 0.8f) && Blocked(p - e + Vector3.up * 0.8f) && Blocked(p + Vector3.up * 1.5f);
        }

        /// <summary>The player does not see this vehicle now: it is out of the picture or behind something. Whoever takes a vehicle away waits until
        /// this has held for AwayHold without a break (FR-130).</summary>
        public bool OutOfSight(IwTrafficSim.Veh f) { return !Visible(f.pos, 4f) || Hidden(f.pos, f.fwd, f.Half); }

        bool Blocked(Vector3 p)
        {
            if (cam == null) return false;
            if (losMask == 0) losMask = ~((1 << Mathf.Max(0, LayerMask.NameToLayer("Vehicle"))) | (1 << 2));   // not vehicles, not Ignore Raycast
            var from = viewPos; var d = p - from; float m = d.magnitude;
            if (m < 0.01f) return false;
            d /= m;
            // what does not hide (a fence, the café window, an invisible box) is looked through: on from 2 cm behind it
            for (int i = 0; i < 24 && m > 0.02f; i++)
            {
                RaycastHit h;
                if (!Physics.Raycast(from, d, out h, m, losMask, QueryTriggerInteraction.Ignore)) return false;
                if (Hides(h)) return true;
                float step = h.distance + 0.02f; from += d * step; m -= step;
            }
            return false;
        }

        /// <summary>Does the thing this ray hit hide what is behind it (FR-131)? Only the opaque parts of the world meshes, whose colliders sit on their
        /// renderers. Not a chain-link or bar fence, not the café window (cutout and transparent materials; one wall chunk holds both kinds, so the
        /// triangle's sub-mesh decides); not a collider nothing is drawn on: the boxes under World/Boundaries, and the box round a small kit piece (a
        /// bicycle shelter, a clothes rack), which is larger than what one sees of it. No allocation.</summary>
        bool Hides(RaycastHit h)
        {
            MeshRenderer r;
            if (!h.collider.TryGetComponent(out r)) return false;
            r.GetSharedMaterials(losMats);
            var mc = h.collider as MeshCollider;
            var mesh = mc != null ? mc.sharedMesh : null;
            if (mesh != null && h.triangleIndex >= 0)
            {
                long at = h.triangleIndex * 3L;
                for (int i = 0; i < mesh.subMeshCount && i < losMats.Count; i++) { long n = mesh.GetIndexCount(i); if (at < n) return Opaque(losMats[i]); at -= n; }
            }
            for (int i = 0; i < losMats.Count; i++) if (!Opaque(losMats[i])) return false;
            return losMats.Count > 0;
        }

        static bool Opaque(Material m) { return m != null && m.renderQueue < (int)UnityEngine.Rendering.RenderQueue.AlphaTest; }
        int losMask;
        readonly System.Collections.Generic.List<Material> losMats = new System.Collections.Generic.List<Material>(16);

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
            // the game held the traffic (menu, loading card, New Game): fill the street again while the screen is still black (07-8). The
            // first fill ran out behind the menu; a short hold (a door, a card) keeps the cars that are there.
            if (Suppressed) heldFor += dt;
            else { if (heldFor > FillAfterHold || (heldFor > 0f && Sim.ActiveCount == 0)) fillLeft = FillSeconds; heldFor = 0f; }
            // despawn
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
            {
                var f = Sim.V[i];
                if (!f.active || f.pinned) continue;               // rides are never removed (Design/CarRides 6.1)
                float d = Flat(f.pos - viewPos);
                bool vis = Visible(f.pos, 3f);
                // out of the picture or behind something without a break (07-3); out of the picture may be a glance, so that takes longer (FR-130)
                hiddenFor[i] = !vis || (f.wantsDespawn && Hidden(f.pos, f.fwd, f.Half)) ? hiddenFor[i] + dt : 0f;
                stoodFor[i] = f.v < 0.1f ? stoodFor[i] + dt : 0f;
                bool gone = false, away = !vis && hiddenFor[i] > AwayHold;
                if (away && d > DespawnFar) gone = true;
                // a trip that ended in view drives on and stays marked: it goes at the next unseen moment (FR-52)
                else if (f.wantsDespawn) gone = (away || (vis && hiddenFor[i] > HiddenHold)) && d > 25f;     // behind a building counts as out of sight (TL-31)
                else if (away && d > 80f && Sim.ActiveCount > Target + 1) gone = true;
                else if (away && stoodFor[i] > StuckStand && d > 40f) gone = true;      // stuck guard
                if (gone) Release(f);
            }
            // spawn
            if (fillLeft > 0f && !Suppressed) fillLeft -= dt;
            spawnTimer -= dt; deadEndTimer -= dt;
            if (spawnTimer > 0f || Sim.ActiveCount >= Target) return;
            spawnTimer = fillLeft > 0f ? 0.02f : 0.4f;
            for (int tries = fillLeft > 0f ? 30 : 6; tries > 0; tries--) if (TrySpawn()) break;
        }

        /// <summary>At most one vehicle in this many seconds starts on the road to the closed crossing: with little else around the player the
        /// spawner would send one car after the other up there, only to turn round (FR-50).</summary>
        public const float DeadEndEvery = 20f;
        float deadEndTimer;

        static float Flat(Vector3 d) { d.y = 0f; return d.magnitude; }

        bool TrySpawn()
        {
            bool start = fillLeft > 0f;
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
                if (g0.connector || Sim.Rand01() >= Sim.StartWeight(seg)) return false;
                s = Sim.Rand01() * g0.length;
            }
            if (Sim.deadEnd[seg] && (deadEndTimer > 0f || Sim.Jammed(seg))) return false;
            var g = graph.segs[seg];
            int h = 0; Vector3 pos, dir;
            graph.Eval(seg, s, ref h, out pos, out dir);
            float d = Flat(pos - viewPos);
            float min = start ? SpawnMinStart : lot ? SpawnMinLot : SpawnMin;
            if (d < min || d > SpawnMax) return false;
            bool vis = Visible(pos, 4f);
            if (vis && d < SpawnMin) return false;
            var t = PickType(g.box);
            if (t < 0 || !Sim.CanStart(seg, s, (IwTrafficSim.VType)t)) return false;
            var spec = IwTrafficSim.DefaultSpec((IwTrafficSim.VType)t);
            if (!spec.kei && !Sim.RoomForFull(seg)) return false;
            var f = Sim.Spawn((IwTrafficSim.VType)t, seg, s, lot ? 0f : Mathf.Min(g.speed, spec.v0Max) * 0.8f, 14f);
            if (f == null) return false;
            // in the picture only behind the houses, not right at a corner or a gap (a player looking over the town would otherwise empty it)
            for (float x = 0f; vis && x < 4.5f; x += 0.5f) if (!Hidden(f.pos + f.fwd * x, f.fwd, f.Half)) { Sim.Despawn(f); return false; }
            Bind(f);
            if (Sim.deadEnd[seg]) deadEndTimer = DeadEndEvery;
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
                // a share of the cars on car lanes are taxis (Design/Transit 10.1); the taxi never fits a kei-only lane
                const int taxi = (int)IwTrafficSim.VType.Taxi;
                if (box != TlBox.Kei && poolFree[taxi] > 0 && Sim.Rand01() < TaxiShare(IwTownClock.MinuteOfDay)) return taxi;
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
            // transit bodies start clean: a free taxi shows 空車 (never off duty), meter blank, door shut; the bus stands up, doors shut
            if (rig.taxi != null) { rig.taxi.SetSign(IwTaxiSign.Vacant); rig.taxi.SetFare(-1); rig.taxi.SetDoor(0f); }
            if (rig.bus != null) rig.bus.ResetPose();
            rig.transform.SetPositionAndRotation(f.pos, Quaternion.LookRotation(f.fwd, Vector3.up));
            rig.gameObject.SetActive(true);
            lastS[f.index] = f.s; lastSeg[f.index] = f.seg; hiddenFor[f.index] = 0f; stoodFor[f.index] = 0f;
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
                if (t >= 0) pool[t][poolFree[t]++] = rig;
                else ReleaseRideBody(rig);
            }
            muted[f.index] = false;
            for (int r = 0; r < MaxRides; r++) if (rides[r] != null && rides[r].Veh == f) EndRide(rides[r]);
            for (int i = 0; i < LoopVoices; i++) if (voiceVeh[i] == f.index) { voiceVeh[i] = -1; voices[i].Stop(); voiceGain[i] = 0f; }
            if (roadVeh == f.index) { roadVeh = -1; roadGainNow = 0f; roadVoice.volume = 0f; }
            Sim.Despawn(f);
        }

        public IwVehicleRig RigOf(IwTrafficSim.Veh f) { return objOf[f.index]; }
        /// <summary>The camera (or listener) position of the last frame: spawn and removal distances are measured from it.</summary>
        public Vector3 ViewPos { get { return viewPos; } }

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
                bool off = f.parked && f.parkedFor > EngineOffAfter;          // parked where its road ends: switched off
                bool lightsOn = LampsOn(f, m) && !off;
                var rot = Quaternion.LookRotation(f.fwd, Vector3.up);
                if (rig.body != null)
                {
                    float target = Mathf.Clamp(-f.a * 0.35f, -1.2f, 2f);   // nose dips up to 2 degrees under braking
                    rig.pitch = Mathf.MoveTowards(rig.pitch, target, 6f * dt);
                    rig.body.localRotation = Quaternion.Euler(rig.pitch, 0f, 0f);
                }
                rig.transform.SetPositionAndRotation(f.pos, rot);
                if (d < 120f || dt <= 0f) rig.Spin(Mathf.Max(0f, ds), f.a > -0.3f && f.v > 0.3f, dt);
                bool braking = !off && (f.a < -1f || f.v < 0.2f);
                bool isBike = f.type == IwTrafficSim.VType.Bicycle;
                int lamp = isBike ? (lightsOn ? 1 : 0) : (lightsOn ? (braking ? 3 : 1) : (braking ? 2 : 0));
                rig.SetLamps(lamp);
                rig.SetIndicator(isBike ? 0 : f.hazards ? 2 : Sim.Indicator(f), blink);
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
                        if (!f.active || muted[i] || types[(int)f.type] == null || types[(int)f.type].loop == null) continue;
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
                        if (!f.active || muted[i] || f.spec.twoWheeler || f.v < RoadFrom) continue;
                        var dd = f.pos - viewPos; dd.y = 0f;
                        float q = dd.sqrMagnitude;
                        if (q < rbd) { rbd = q; rbest = i; }
                    }
                IwTownSoundscape.StreetBusy = rbest >= 0 || IwTrainSystem.TrainNear;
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
            float outside = IwTownSoundscape.OutsideGain;                      // quieter while the listener is in a building (FR-58)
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
                if (f.parked && f.parkedFor > EngineOffAfter) level = 0f;
                if (hybrid[vi]) level *= f.v < HybridQuietBelow ? 0.2f : 0.6f;     // hybrids: electric at town speed, the engine cuts in above
                src.volume = e.loopGain * level * voiceGain[k] * outside;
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
            roadVoice.volume = roadGain * roadGainNow * outside;
            if (roadGainNow <= 0f && roadVoice.isPlaying && roadVeh < 0) roadVoice.Stop();
            // a car honks at the player (blocked by them): tell the game (near-miss event of the bike, BK-17); no allocation
            var honk = PlayerHonked;
            if (honk != null)
                for (int i = 0; i < IwTrafficSim.MaxVehicles; i++) { var f = Sim.V[i]; if (f.active && f.hornNow && !f.spec.twoWheeler) honk(f.pos); }
            // horn taps and bells: one at a time on the one-shot voice (a tap while another still sounds is dropped: review M5 R2-C2)
            for (int i = 0; i < IwTrafficSim.MaxVehicles && !oneShot.isPlaying; i++)
            {
                var f = Sim.V[i];
                if (!f.active || !f.hornNow || muted[i]) continue;
                var clip = f.spec.twoWheeler && f.type == IwTrafficSim.VType.Bicycle ? bell : horn;
                if (clip == null) continue;
                oneShot.transform.position = f.pos + Vector3.up * 0.8f;
                oneShot.clip = clip; oneShot.volume = outside; oneShot.Play();
                HornCount++;
                break;
            }
        }

        // ------------------------------------------------------------------------------------------------ rides (Design/CarRides 6.3)
        /// <summary>Rides at a time: 2 for the game's own rides (car lift, taxi) plus 2 for the community bus (one per direction; the
        /// runs at 9:55 and 9:57 overlap), so a bus never takes the slot a player's taxi needs (Design/Transit, TX row).</summary>
        public const int MaxRides = 4;
        /// <summary>Pre-warmed copies of each ride body prefab (the kei ride body: at most two lifts at once).</summary>
        public const int RideBodyCopies = 2;
        public const float StuckAfter = 20f, StuckQueued = 60f, RideSpawnMin = 50f, RideSpawnMax = 260f, RideApproach = 150f;
        readonly IwRide[] rides = new IwRide[MaxRides];
        bool[] muted;
        IwRoutePlanner planner;
        IwVehicleRig[] rideInst;          // pre-warmed ride bodies: MaxRides per prefab
        GameObject[] rideInstPrefab;
        bool[] rideInstUsed;
        int[] routeBuf, legBuf;
        IwTrafficSim.RideStop[] simStops;
        int[] stopSeg; float[] stopS;

        public IwRoutePlanner Planner { get { return planner; } }
        /// <summary>Rides now (slots may be null).</summary>
        public IwRide RideAt(int slot) { return slot >= 0 && slot < MaxRides ? rides[slot] : null; }
        public int RideCount { get { int n = 0; for (int i = 0; i < MaxRides; i++) if (rides[i] != null) n++; return n; } }

        void BuildRides()
        {
            muted = new bool[IwTrafficSim.MaxVehicles];
            planner = new IwRoutePlanner(graph);
            routeBuf = new int[IwTrafficSim.MaxRoute]; legBuf = new int[IwTrafficSim.MaxRoute];
            simStops = new IwTrafficSim.RideStop[IwTrafficSim.MaxStops];
            stopSeg = new int[IwTrafficSim.MaxStops]; stopS = new float[IwTrafficSim.MaxStops];
            int n = 0;
            for (int i = 0; i < rideBodyPrefabs.Length; i++) if (rideBodyPrefabs[i] != null) n += RideBodyCopies;
            rideInst = new IwVehicleRig[n]; rideInstPrefab = new GameObject[n]; rideInstUsed = new bool[n];
            int k = 0;
            for (int i = 0; i < rideBodyPrefabs.Length; i++)
            {
                var pf = rideBodyPrefabs[i];
                if (pf == null) continue;
                for (int j = 0; j < RideBodyCopies; j++, k++)
                {
                    var go = Instantiate(pf, transform);
                    go.name = pf.name + "_" + j;
                    var rig = go.GetComponent<IwVehicleRig>();
                    if (rig == null) { Destroy(go); continue; }
                    rig.Init();
                    rig.poolType = -1 - k;
                    rig.SetLamps(0); rig.SetIndicator(0, false); rig.SetFx(false);
                    var cab = go.GetComponent<IwCabin>(); if (cab != null) cab.SetOccupied(false);
                    go.SetActive(false);
                    rideInst[k] = rig; rideInstPrefab[k] = pf;
                }
            }
        }

        void ReleaseRideBody(IwVehicleRig rig)
        {
            int k = -1 - rig.poolType;
            if (k >= 0 && k < rideInstUsed.Length) rideInstUsed[k] = false;
            var cab = rig.GetComponent<IwCabin>(); if (cab != null) cab.SetOccupied(false);
        }

        /// <summary>A free pre-warmed ride body for `prefab`; when both are still out as ordinary traffic after their rides, the one not
        /// pinned is taken back (its vehicle removed). Null when the prefab is unknown.</summary>
        IwVehicleRig TakeRideBody(GameObject prefab)
        {
            for (int k = 0; k < rideInst.Length; k++) if (rideInstPrefab[k] == prefab && !rideInstUsed[k] && rideInst[k] != null) { rideInstUsed[k] = true; return rideInst[k]; }
            for (int i = 0; i < IwTrafficSim.MaxVehicles; i++)
            {
                var f = Sim.V[i]; var r = objOf[i];
                if (!f.active || f.pinned || r == null || r.poolType >= 0) continue;
                int k = -1 - r.poolType;
                if (k < 0 || k >= rideInst.Length || rideInstPrefab[k] != prefab) continue;
                if (Visible(f.pos, 4f) && !Hidden(f.pos, f.fwd, f.Half)) continue;            // never make a car vanish in view (review CR-R1 #8)
                Release(f);
                rideInstUsed[k] = true; return rideInst[k];
            }
            return null;
        }

        int FreeRideSlot() { for (int i = 0; i < MaxRides; i++) if (rides[i] == null) return i; return -1; }

        float StopSOnLane(int seg, float s, IwTrafficSim.VType t)
        {
            float L = graph.segs[seg].length, half = IwTrafficSim.DefaultSpec(t).length * 0.5f;
            float lo = Mathf.Min(L * 0.5f, half + 0.5f), hi = Mathf.Max(L * 0.5f, L - half - 2f);
            return Mathf.Clamp(s, lo, hi);
        }

        bool SnapStops(IwRideRequest req)
        {
            int n = Mathf.Min(req.stops.Length, IwTrafficSim.MaxStops);
            for (int i = 0; i < n; i++)
            {
                var d = req.stops[i];
                if (!planner.NearestLanePoint(d.point, req.type, d.kerb && !d.exit, out stopSeg[i], out stopS[i])) return false;
                if (!d.exit) stopS[i] = StopSOnLane(stopSeg[i], stopS[i], req.type);
            }
            return true;
        }

        /// <summary>Route from (seg, s) through the snapped stops into routeBuf / simStops (prefix: segments already driven onto).</summary>
        int BuildRoute(IwRideRequest req, int[] prefix, int prefixLen, int seg, float s, out float metres)
        {
            metres = 0f;
            int len = 0;
            for (int i = 0; i < prefixLen; i++) routeBuf[len++] = prefix[i];
            if (len == 0 || routeBuf[len - 1] != seg) routeBuf[len++] = seg;
            int n = Mathf.Min(req.stops.Length, IwTrafficSim.MaxStops);
            int cs = seg; float css = s;
            for (int i = 0; i < n; i++)
            {
                float m;
                int ln = planner.Plan(req.type, cs, css, stopSeg[i], stopS[i], legBuf, out m);
                if (ln == 0 || len + ln - 1 > routeBuf.Length) return 0;
                for (int j = 1; j < ln; j++) routeBuf[len++] = legBuf[j];
                var d = req.stops[i];
                simStops[i] = new IwTrafficSim.RideStop { routeIdx = len - 1, s = stopS[i], dwell = d.dwell, kerb = d.kerb, hold = d.hold, exit = d.exit };
                metres += m; cs = stopSeg[i]; css = stopS[i];
            }
            return len;
        }

        /// <summary>Spawns a vehicle out of view (req.spawnMin, else RideSpawnMin, .. RideSpawnMax m from the camera, about RideApproach route
        /// metres before the first stop; a strict request looks every 5 m, FR-41) and pins it to a route through the request's stops. Null: no
        /// free ride slot, a stop off the graph, no way to the stops, or no free place to spawn.</summary>
        public IwRide RequestRide(IwRideRequest req)
        {
            if (Sim == null || req == null || req.stops == null || req.stops.Length == 0) return null;
            if (req.stops.Length > IwTrafficSim.MaxStops) { Debug.LogWarning("[IwTraffic] ride " + req.id + ": more than " + IwTrafficSim.MaxStops + " stops"); return null; }   // review CR-R1 #5
            int slot = FreeRideSlot(); if (slot < 0) return null;
            if (!SnapStops(req)) return null;
            int bestSeg = -1; float bestS = 0f, bestScore = float.MaxValue;
            Vector3 near = req.hasSpawnNear ? req.spawnNear : viewPos;
            float dMin = req.spawnMin > 0f ? req.spawnMin : RideSpawnMin, step = req.strictSpawn ? 5f : 20f;
            for (int pass = 0; pass < (req.strictSpawn ? 1 : 2) && bestSeg < 0; pass++)
                for (int k = 0; k < graph.SegCount; k++)
                {
                    var g = graph.segs[k];
                    if (g.connector || !IwTrafficSim.Fits(req.type, g.box) || Sim.BadRideStart(k, req.type, req.ownerRemoves)) continue;
                    float planM = 0f, planS = -1f;               // one plan per lane: from any s on it the way is the same, only longer or shorter
                    for (float s = 4f; s < g.length - 4f; s += step)
                    {
                        int h = 0; Vector3 pos, dir;
                        graph.Eval(k, s, ref h, out pos, out dir);
                        float d = Flat(pos - viewPos);
                        if (pass == 0 && (d < dMin || d > RideSpawnMax || Visible(pos, 4f))) continue;
                        if (!Sim.PlaceFree(k, s, 12f)) continue;
                        if (planS < 0f || k == stopSeg[0])
                        {
                            if (planner.Plan(req.type, k, s, stopSeg[0], stopS[0], legBuf, out planM) == 0) { if (k == stopSeg[0]) continue; break; }
                            planS = s;
                        }
                        float m = planM - (s - planS);
                        if (m < 30f) continue;
                        float score = Mathf.Abs(m - RideApproach) + (req.hasSpawnNear ? Flat(pos - near) * 0.5f : 0f) + (pass == 1 ? -d : 0f);
                        if (score < bestScore) { bestScore = score; bestSeg = k; bestS = s; }
                    }
                }
            if (bestSeg < 0) return null;
            float metres;
            int len = BuildRoute(req, null, 0, bestSeg, bestS, out metres);
            if (len == 0) return null;
            var f = Sim.Spawn(req.type, bestSeg, bestS, 0f, 8f);
            if (f == null) return null;
            if (!Sim.Pin(f, routeBuf, len, simStops, Mathf.Min(req.stops.Length, IwTrafficSim.MaxStops))) { Sim.Despawn(f); return null; }
            if (!BindRideBody(f, req)) { Sim.Despawn(f); return null; }
            return MakeRide(slot, f, req);
        }

        /// <summary>Takes over a vehicle that is already driving (a hailed taxi): pins it to a route from where it is through the stops.
        /// Its body stays (the taxi thread's taxis carry their cabin). Null when it cannot.</summary>
        public IwRide PinVehicle(IwTrafficSim.Veh f, IwRideRequest req)
        {
            if (Sim == null || f == null || !f.active || f.pinned || req == null || req.stops == null || req.stops.Length == 0) return null;
            int slot = FreeRideSlot(); if (slot < 0) return null;
            req.type = f.type;
            int len = PinRoute(f, req, false);
            if (len == 0) return null;
            if (!Sim.Pin(f, routeBuf, len, simStops, Mathf.Min(req.stops.Length, IwTrafficSim.MaxStops))) return null;
            return MakeRide(slot, f, req);
        }
        readonly int[] legPrefix = new int[2];

        /// <summary>The route PinVehicle would give vehicle f for req, into routeBuf / simStops; its length, 0 when there is none.</summary>
        int PinRoute(IwTrafficSim.Veh f, IwRideRequest req, bool asUnpinned)
        {
            if (!SnapStops(req)) return 0;
            var g = graph.segs[f.seg];
            int plen = 0; int seg = f.seg; float s = f.s;
            if (g.connector) { legPrefix[plen++] = f.seg; seg = g.next[0]; s = 0f; }
            else if (!asUnpinned && f.committed && f.next >= 0) { legPrefix[plen++] = f.seg; legPrefix[plen++] = f.next; seg = graph.segs[f.next].next[0]; s = 0f; }
            float metres;
            return BuildRoute(req, legPrefix, plen, seg, s, out metres);
        }

        /// <summary>Would PinVehicle(f, req) find a route, were f free? A dry run that changes nothing (f may be pinned now: a taxi checks its
        /// new destination before it ends the ride it is on; transit review R1 #6). No allocation.</summary>
        public bool CanPin(IwTrafficSim.Veh f, IwRideRequest req)
        {
            if (Sim == null || f == null || !f.active || req == null || req.stops == null || req.stops.Length == 0 || req.stops.Length > IwTrafficSim.MaxStops) return false;
            var t = req.type; req.type = f.type;
            bool ok = PinRoute(f, req, f.pinned) > 0;        // a pinned vehicle is checked as it will be after Unpin (on a lane: not committed)
            req.type = t;
            return ok;
        }

        bool BindRideBody(IwTrafficSim.Veh f, IwRideRequest req)
        {
            if (req.bodyPrefab == null) return Bind(f);
            var rig = TakeRideBody(req.bodyPrefab);
            if (rig == null) return Bind(f);
            objOf[f.index] = rig;
            rig.lampState = -1; rig.indState = -2;
            if (ridePaints != null && ridePaints.Length > 0) rig.ApplyPaint(ridePaints[(int)(Sim.NextRand() % (uint)ridePaints.Length)]);
            lampOn[f.index] = HeadlightsFrom + Sim.Rand01() * HeadlightsSpread;
            lampOff[f.index] = HeadlightsOffFrom + Sim.Rand01() * HeadlightsOffSpread;
            hybrid[f.index] = false;
            Sim.SetSpec(f.type, f.spec.length, f.spec.halfWidth, f.spec.wheelbase);
            rig.transform.SetPositionAndRotation(f.pos, Quaternion.LookRotation(f.fwd, Vector3.up));
            rig.gameObject.SetActive(true);
            lastS[f.index] = f.s; lastSeg[f.index] = f.seg; hiddenFor[f.index] = 0f; stoodFor[f.index] = 0f;
            return true;
        }

        IwRide MakeRide(int slot, IwTrafficSim.Veh f, IwRideRequest req)
        {
            var r = new IwRide();
            r.sys = this; r.slot = slot; r.Veh = f; r.Request = req; r.Rig = objOf[f.index];
            r.Cabin = r.Rig != null ? r.Rig.GetComponent<IwCabin>() : null;
            r.State = IwRideState.Driving; r.CurrentStop = 0; r.RouteLength = Sim.RouteLength(f);
            r.lastStopIdx = 0; r.lastAtStop = false; r.stuckRef = 0f; r.stuckT = 0f;
            rides[slot] = r;
            r.CabinListener = req.cabinListener;
            return r;
        }

        internal void SetMuted(IwRide r, bool on)
        {
            if (r.Veh == null || !r.Veh.active) return;
            int i = r.Veh.index;
            muted[i] = on;
            if (!on) return;
            for (int k = 0; k < LoopVoices; k++) if (voiceVeh[k] == i) { voiceVeh[k] = -1; voices[k].Stop(); voiceGain[k] = 0f; }
            if (roadVeh == i) { roadVeh = -1; roadGainNow = 0f; roadVoice.volume = 0f; }
        }

        internal bool SkipRide(IwRide r, int i)
        {
            var f = r.Veh;
            if (f == null || !f.active || !f.pinned || i < 0 || i >= f.stopCount) return false;
            // make room at the stop: ordinary vehicles standing there are taken away (a fade covers the jump)
            var st = f.stops[i];
            int seg = f.route[st.routeIdx];
            for (int j = 0; j < IwTrafficSim.MaxVehicles; j++)
            {
                var w = Sim.V[j];
                if (w == f || !w.active || w.pinned || w.seg != seg) continue;
                if (Mathf.Abs(w.s - st.s) < f.Half + w.Half + 4f) Release(w);
            }
            if (!Sim.JumpToStop(f, i)) return false;
            // review CR-R1 #2: never put the car on the player standing at the stop; it rolls up behind them instead
            if (Sim.hasPlayer && PlayerInSim)
            {
                Vector3 dp = Sim.player - f.pos; dp.y = 0f;
                float along = Vector3.Dot(dp, f.fwd), side = Mathf.Abs(Vector3.Dot(dp, Vector3.Cross(Vector3.up, f.fwd)));
                if (side < f.spec.halfWidth + Sim.playerRadius + 0.3f && along > -(f.Half + Sim.playerRadius + 0.5f) && along < f.Half + Sim.playerRadius + 0.5f)
                    Sim.BackOff(f, along + f.Half + Sim.playerRadius + 2f);
            }
            r.lastStopIdx = f.stopIdx; r.lastAtStop = false; r.CurrentStop = f.stopIdx; r.State = IwRideState.Driving;
            r.stuckRef = f.RouteMetres; r.stuckT = 0f;
            if (r.Stuck) { r.Stuck = false; r.RaiseStuck(); }
            var rig = objOf[f.index];
            if (rig != null) { rig.transform.SetPositionAndRotation(f.pos, Quaternion.LookRotation(f.fwd, Vector3.up)); lastS[f.index] = f.s; lastSeg[f.index] = f.seg; }
            if (guard != null) guard.JumpAll();
            return true;
        }

        internal void EndRide(IwRide r)
        {
            if (r == null || r.State == IwRideState.Ended) return;
            var f = r.Veh;
            r.lastMetres = f != null && f.pinned ? f.RouteMetres : r.lastMetres;
            if (f != null && f.active) { muted[f.index] = false; Sim.Unpin(f); }
            r.State = IwRideState.Ended;
            if (r.slot >= 0 && r.slot < MaxRides && rides[r.slot] == r) rides[r.slot] = null;
            r.RaiseEnded();
        }

        /// <summary>After each sim step: turns the pinned vehicles' state into ride events (no allocation).</summary>
        void RideTick(float dt)
        {
            for (int ri = 0; ri < MaxRides; ri++)
            {
                var r = rides[ri];
                if (r == null) continue;
                var f = r.Veh;
                if (f == null || !f.active || !f.pinned) { EndRide(r); continue; }
                // stops passed or left since the last frame
                while (r.lastStopIdx < f.stopIdx)
                {
                    int j = r.lastStopIdx++;
                    if (f.stops[j].exit) r.RaiseExit(j); else r.RaiseStopLeft(j);
                    if (rides[ri] != r) break;                                  // a handler ended the ride
                }
                if (rides[ri] != r) continue;
                f.exitPassed = false;
                r.CurrentStop = f.stopIdx;
                if (f.atStop && !r.lastAtStop) { r.lastAtStop = true; r.State = IwRideState.AtStop; r.RaiseStopReached(f.stopIdx); if (rides[ri] != r) continue; }
                else if (!f.atStop && r.lastAtStop) { r.lastAtStop = false; r.State = IwRideState.Driving; }
                // stuck guard (CR-9): no progress while driving; a red light or a closed crossing does not count; a queue counts after StuckQueued
                if (f.atStop || f.stopIdx >= f.stopCount) { r.stuckT = 0f; r.stuckRef = f.RouteMetres; continue; }
                float m = f.RouteMetres;
                if (m - r.stuckRef > 0.5f)
                {
                    r.stuckRef = m; r.stuckT = 0f;
                    if (r.Stuck) { r.Stuck = false; r.RaiseStuck(); }
                    continue;
                }
                bool legit = f.holding && (f.blockCode == 1 || f.blockCode == 4) || CrossingClosedAhead(f);
                if (legit) { r.stuckT = 0f; continue; }
                r.stuckT += dt;
                float limit = f.holding ? StuckAfter : StuckQueued;
                if (r.stuckT > limit && !r.Stuck) { r.Stuck = true; r.RaiseStuck(); }
            }
        }

        /// <summary>A vehicle held at a closed level crossing on this ride's route, at most two segments ahead: the ride car queued
        /// behind it is not stuck (review CR-R1 #7; a long Tobu closure can pass several trains). No allocation.</summary>
        bool CrossingClosedAhead(IwTrafficSim.Veh f)
        {
            int last = Mathf.Min(f.routeIdx + 2, f.routeLen - 1);
            for (int j = 0; j < IwTrafficSim.MaxVehicles; j++)
            {
                var w = Sim.V[j];
                if (!w.active || !w.holding || w.blockCode != 4 || w == f) continue;
                for (int k = f.routeIdx; k <= last; k++) if (f.route[k] == w.seg) return true;
            }
            return false;
        }

        readonly int[] want = new int[LoopVoices];
        /// <summary>Horn taps played so far (tests).</summary>
        public int HornCount { get; private set; }
    }
}
