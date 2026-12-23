// IwBusSystem.cs  -  the community bus on the timetable (Design/Transit/RUNTIME_CONTRACT.md, BUILD_PROMPT.md 11). Owner: Iwatsuki engineer.
// One bus per run through the core on service days: requested out of view before its first core pole, stops at each core pole of its
// direction by the timetable minute, kneels and opens its doors, leaves after the dwell, is removed out of view after the last core pole.
//
//   Schedule   IwBusTimetable (iwatsuki_buses.json) on the town clock (IwTownClock), only on days IwCalendar.BusRuns. The core poles of a
//              direction are the IwBusStop poles of that dir, in timetable order (dir 0: 岩槻人形博物館 then 本町三丁目, dir 1 the reverse).
//              A run starts leadSeconds before its first pole minute (a refused start is tried again once a second, review R1 #8); a run that cannot reach its first pole by then is skipped (the bus has
//              gone by: a save loaded at 9:56:50 sees no 9:57 bus), and no run starts after the last bus. At most one bus per direction.
//              Someone waiting near the first pole (waitRange) sees or stands near all of the 77 m of road the bus can start on there. Then the
//              run is tried for from waitLeadSeconds on (the bus stands early, as a bus ahead of its time does), from leadSeconds on also
//              nearer than spawnMin (out of view), and in the last seconds in view at the far end of the road (FR-46).
//   Ride       IwTrafficSystem.RequestRide (type Bus, the pooled Veh_Bus body, spawned out of view at least spawnMin m from the camera about
//              RideApproach route metres before the first pole): a kerb stop that holds at every core pole (stop point = IwBusStop.stopPoint
//              minus half a bus, the front at the plate), then a plain end stop at the far end of the longest bus route past the last pole
//              (computed once on the lane graph: the only open edge, bd_east, is a kei-only lane, so the bus leaves into the road works).
//   At a pole  air brake, kneel (kneelSeconds), doors open (front 1.4 s, middle 2.0 s, door chime) -> Arrived; it stays until it has stood
//              minDwell s, the pole's minute has come and HoldDoors is off -> Departing, doors close (chime), it stands up, Release, pull-away.
//              HoldDoors while closing opens them again. RequestStop lights the stop lamps and chimes (the bus stops at every core pole
//              anyway); the lamps go off at the next pole.
//   Leaving    after the last core pole: removed (IwTrafficSystem.Release, LeftCore first) once it is more than leaveMetres route metres past
//              that pole, more than removeDistance from the camera and has been out of view (outside the frustum or behind a building) for
//              IwTrafficSystem.AwayHold: it may wait at the red light of P7 in plain view (FR-130).
//   Signs      destination row by direction (0 府内一丁目, 1 慈恩寺観音), next-stop row (つぎは ...; とまります while a stop is requested;
//              after the last core pole the next stop of the timetable, dark when it has no row), 0-3 passenger figures per run.
//   Sound      the engine loop is the traffic voice of the bus (IwWorldBuilder TrafficSound: Bus_Drive_Loop); here one 3D one-shot voice and
//              one idle loop (Bus_Idle_Loop while standing) per bus slot, Positional group, Doppler 0 (they ride with the bus; S§10.2),
//              quieter while the listener is in a building (IwTownSoundscape.OutsideGain, FR-58).
// No allocation per frame: buses, requests and stop arrays are made in Setup; the schedule is integer scans of the timetable arrays.
using System;
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public sealed class IwBusSystem : MonoBehaviour
    {
        public static IwBusSystem Current { get; private set; }

        public sealed class Bus
        {
            public IwRide Ride { get; internal set; }
            public IwBusRig Rig { get; internal set; }
            public int Dir { get; internal set; }
            public int RunIndex { get; internal set; }
            public IwBusStop NextPole { get; internal set; }
            public IwBusStop AtPole { get; internal set; }
            public bool DoorsOpen { get; internal set; }
            public bool StopRequested { get; internal set; }
            public IwBusStop LastCorePole { get; internal set; }
            /// <summary>Index of NextPole / AtPole among the core poles of this run (0, 1; = PoleCount after the last).</summary>
            public int PoleIndex { get { return poleIdx; } }
            /// <summary>Timetable minute (minute of the day) of core pole i of this run.</summary>
            public int PoleMinute(int i) { return i >= 0 && i < poleCount ? minutes[i] : -1; }
            public int PoleCount { get { return poleCount; } }
            /// <summary>Seconds the bus has stood at its current pole (0 while driving).</summary>
            public float StoodSeconds { get { return phase >= PhKneel && phase <= PhRise ? stood : 0f; } }
            internal bool holdDoors;
            internal bool active, arrivedHere;
            public bool Active { get { return active; } }
            internal int phase, poleIdx, poleCount, slot;
            internal float phaseT, stood, kneel, front, mid, lastPoleMetres, unseen;
            internal IwBusStop[] runPoles = new IwBusStop[MaxCorePoles];
            internal int[] minutes = new int[MaxCorePoles];
            internal IwRideRequest req;
            internal IwVehicleRig vrig;
        }

        [Header("Wiring (IwWorldBuilder.Transit)")]
        public TextAsset timetable;
        public IwBusStop[] poles = new IwBusStop[0];
        public IwTrafficSystem traffic;
        [Header("Sound (Assets/Iwatsuki/Audio/Transit)")]
        public AudioMixerGroup group;
        public FtfAudioSourcePreset preset;
        public AudioClip airBrake, kneelClip, doorOpen, doorClose, doorChime, stopChime, pullAway, idleLoop, indicator;
        [Tooltip("Gain of the brake, kneel, door and pull-away one-shots / of the door chime (its clip is 8 dB louder; FR-47).")] public float fxGain = 0.5f, chimeGain = 0.35f;
        public float idleGain = 0.8f;
        [Header("Timing")]
        [Tooltip("A run starts this long before its first pole minute: the bus needs about 15-30 s to its first pole (RideApproach route metres), so it arrives within 30 s of the minute and holds until it (dwell >= minDwell).")] public float leadSeconds = 45f;
        [Tooltip("A run is skipped when less than this is left to its first pole minute.")] public float lateSeconds = 15f;
        [Tooltip("The view (the player) this near a direction's first pole counts as waiting there (m).")] public float waitRange = 100f;
        [Tooltip("With someone waiting there a run is tried for from this long before its first pole minute.")] public float waitLeadSeconds = 150f;
        [Tooltip("... from leadSeconds on it may start this near, out of view (from the museum's front no start place is farther than 35 m).")] public float waitSpawnMin = 30f;
        [Tooltip("... and in the last seconds before lateSeconds it may appear in view, at least lastChanceMin m away.")] public float lastChanceSeconds = 10f, lastChanceMin = 55f;
        public float minDwell = 20f, kneelSeconds = 1.2f, frontDoorSeconds = 1.4f, midDoorSeconds = 2.0f;
        [Tooltip("Spawn at least this far from the camera (BUILD_PROMPT answer 7: more than 60 m).")] public float spawnMin = 60f;
        public float leaveMetres = 60f, removeDistance = 60f, maxLeaveRoute = 400f;
        [Tooltip("Off: no run starts by itself (tests start them with ForceRunForTests).")] public bool autoSchedule = true;

        public const int MaxBuses = 2, MaxCorePoles = 4;
        const int PhFree = 0, PhDrive = 1, PhKneel = 2, PhOpen = 3, PhStand = 4, PhClose = 5, PhRise = 6, PhLeave = 7;

        public static event Action<Bus, IwBusStop> Arrived, Departing;
        public static event Action<Bus> LeftCore;

        public IwBusTimetable Timetable { get; private set; }
        /// <summary>Runs per direction in the timetable (the shortest list of the direction's core poles).</summary>
        public int RunCount(int dir) { return dir >= 0 && dir < 2 ? runCount[dir] : 0; }
        /// <summary>Core poles of a direction in timetable order.</summary>
        public IwBusStop CorePole(int dir, int i) { return dir >= 0 && dir < 2 && i >= 0 && i < coreCount[dir] ? core[dir][i] : null; }
        public int CorePoleCount(int dir) { return dir >= 0 && dir < 2 ? coreCount[dir] : 0; }
        /// <summary>Where a run of this direction leaves the town (world point on the lane graph; zero before Setup).</summary>
        public Vector3 LeavePoint(int dir) { return dir >= 0 && dir < 2 ? leavePoint[dir] : Vector3.zero; }
        /// <summary>Route metres from the last core pole of a direction to its leave point (-1: none found).</summary>
        public float LeaveRouteMetres(int dir) { return dir >= 0 && dir < 2 ? leaveM[dir] : -1f; }

        readonly Bus[] buses = new Bus[MaxBuses];
        readonly IwBusStop[][] core = { new IwBusStop[MaxCorePoles], new IwBusStop[MaxCorePoles] };
        readonly IwBusTimetable.StopRow[][] coreRows = { new IwBusTimetable.StopRow[MaxCorePoles], new IwBusTimetable.StopRow[MaxCorePoles] };
        readonly int[] coreCount = new int[2], runCount = new int[2], nextRun = new int[2];
        readonly Vector3[] leavePoint = new Vector3[2];
        readonly bool[] leaveOk = new bool[2];
        readonly float[] leaveM = { -1f, -1f };
        /// <summary>Seconds until a direction may try to start its run again after RequestRide refused it (review R1 #8: not every frame).</summary>
        readonly float[] startRetry = new float[2];
        public const float StartRetrySeconds = 1f;
        AudioSource[] fx, idle;
        float[] idleLevel;
        bool setup, testMode;
        float testMinutes;
        int schedDay = int.MinValue, schedRev = -1;
        float schedMinute = -1f;

        void Awake() { Current = this; Setup(); }
        void OnDestroy() { if (Current == this) Current = null; }

        /// <summary>Awake's work (edit-mode tests call it). Idempotent.</summary>
        public void Setup()
        {
            Current = this;
            if (setup) return;
            setup = true;
            if (traffic == null) traffic = IwTrafficSystem.Current;
            Timetable = IwBusTimetable.FromAsset(timetable);
            for (int d = 0; d < 2; d++) { coreCount[d] = 0; runCount[d] = 0; }
            if (Timetable != null && Timetable.file != null && Timetable.file.stops != null)
            {
                // core poles per direction, in timetable order (by the first run's minute)
                for (int d = 0; d < 2; d++)
                {
                    for (int i = 0; i < poles.Length; i++)
                    {
                        var p = poles[i];
                        if (p == null || p.dir != d || coreCount[d] >= MaxCorePoles) continue;
                        var row = Timetable.Stop(p.stopId);
                        if (row == null || row.departures == null || d >= row.departures.Length || row.departures[d].minutes.Length == 0) continue;
                        core[d][coreCount[d]] = p; coreRows[d][coreCount[d]] = row; coreCount[d]++;
                    }
                    for (int a = 1; a < coreCount[d]; a++)          // insertion sort by first-run minute
                        for (int b = a; b > 0 && coreRows[d][b].departures[d].minutes[0] < coreRows[d][b - 1].departures[d].minutes[0]; b--)
                        {
                            var tp = core[d][b]; core[d][b] = core[d][b - 1]; core[d][b - 1] = tp;
                            var tr = coreRows[d][b]; coreRows[d][b] = coreRows[d][b - 1]; coreRows[d][b - 1] = tr;
                        }
                    int n = int.MaxValue;
                    for (int i = 0; i < coreCount[d]; i++) n = Mathf.Min(n, coreRows[d][i].departures[d].minutes.Length);
                    runCount[d] = coreCount[d] > 0 ? n : 0;
                }
            }
            for (int i = 0; i < MaxBuses; i++)
            {
                var b = new Bus { slot = i };
                b.req = new IwRideRequest { type = IwTrafficSim.VType.Bus, bodyPrefab = null, spawnMin = spawnMin, ownerRemoves = true, strictSpawn = true, id = "bus_" + i, stops = new IwRideStopDef[MaxCorePoles + 1] };
                buses[i] = b;
            }
            fx = new AudioSource[MaxBuses]; idle = new AudioSource[MaxBuses]; idleLevel = new float[MaxBuses];
            for (int i = 0; i < MaxBuses; i++)
            {
                fx[i] = MakeSource("BusFx" + i, false);
                idle[i] = MakeSource("BusIdle" + i, true);
                idle[i].clip = idleLoop;
            }
            ComputeLeavePoints();
        }

        AudioSource MakeSource(string n, bool loop)
        {
            var go = new GameObject(n); go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>();
            if (preset != null) preset.Apply(s); else { s.spatialBlend = 1f; s.minDistance = 7f; s.maxDistance = 500f; }
            s.outputAudioMixerGroup = group; s.playOnAwake = false; s.loop = loop; s.dopplerLevel = 0f; s.volume = loop ? 0f : 1f;
            return s;
        }

        /// <summary>For each direction: the lane end farthest along a bus route from the last core pole (at most maxLeaveRoute m).</summary>
        void ComputeLeavePoints()
        {
            if (traffic != null) traffic.Setup();
            if (traffic == null || traffic.Planner == null || traffic.graph == null) return;
            var g = traffic.graph; var pl = traffic.Planner;
            var buf = new int[IwTrafficSim.MaxRoute];
            for (int d = 0; d < 2; d++)
            {
                leaveOk[d] = false;
                if (coreCount[d] == 0) continue;
                var last = core[d][coreCount[d] - 1];
                int seg; float s;
                if (!pl.NearestLanePoint(Centre(last), IwTrafficSim.VType.Bus, true, out seg, out s)) continue;
                float best = -1f; int bk = -1;
                for (int k = 0; k < g.SegCount; k++)
                {
                    var sg = g.segs[k];
                    if (sg.connector || !IwTrafficSim.Fits(IwTrafficSim.VType.Bus, sg.box) || sg.length < 6f) continue;
                    float m;
                    if (pl.Plan(IwTrafficSim.VType.Bus, seg, s, k, sg.length - 2f, buf, out m) == 0 || m > maxLeaveRoute) continue;
                    if (m > best) { best = m; bk = k; }
                }
                if (bk < 0) continue;
                int h = 0; Vector3 pos, dir;
                g.Eval(bk, g.segs[bk].length - 2f, ref h, out pos, out dir);
                leavePoint[d] = pos; leaveM[d] = best; leaveOk[d] = best >= leaveMetres + 5f;
                if (!leaveOk[d]) Debug.LogWarning("FTF-CHECK WARN bus: dir " + d + " leaves only " + best.ToString("0") + " m past its last core pole");
            }
        }

        /// <summary>Where the bus centre stands at a pole: the plate's stop point (the bus front) minus half a bus along its heading.</summary>
        public static Vector3 Centre(IwBusStop p) { return p.stopPoint - p.HeadingVector * (IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Bus).length * 0.5f); }

        // ------------------------------------------------------------------------------------------------ public API (RUNTIME_CONTRACT.md)
        public Bus BusAt(IwBusStop pole)
        {
            if (pole == null) return null;
            for (int i = 0; i < MaxBuses; i++) { var b = buses[i]; if (b != null && b.active && b.DoorsOpen && b.AtPole == pole) return b; }
            return null;
        }

        public Bus ActiveBus(int i)
        {
            int n = 0;
            for (int k = 0; k < MaxBuses; k++) { var b = buses[k]; if (b != null && b.active) { if (n == i) return b; n++; } }
            return null;
        }

        public int ActiveCount { get { int n = 0; for (int k = 0; k < MaxBuses; k++) if (buses[k] != null && buses[k].active) n++; return n; } }

        public void HoldDoors(Bus b, bool hold) { if (b != null) b.holdDoors = hold; }

        public void RequestStop(Bus b)
        {
            if (b == null || !b.active) return;
            if (!b.StopRequested) PlayChime(b);
            b.StopRequested = true;
            if (b.Rig != null) { b.Rig.SetStopLamps(true); b.Rig.SetNextStop(IwBusRig.RowStopping); }   // とまります at once
        }

        public void PlayChime(Bus b) { if (b != null && b.active) Play(b, stopChime); }

        /// <summary>The run of `dir` whose start window contains minuteOfDay on day `dayIndex` (leadSeconds before its first pole minute up
        /// to lateSeconds before it), or -1: no service that day, between runs, or after the last bus. Pure, no allocation.</summary>
        public int DueRun(int dir, int dayIndex, float minuteOfDay)
        {
            if (Timetable == null || dir < 0 || dir > 1 || coreCount[dir] == 0 || !IwCalendar.BusRuns(Timetable, dayIndex)) return -1;
            var m = coreRows[dir][0].departures[dir].minutes;
            for (int r = 0; r < runCount[dir]; r++)
            {
                float m1 = m[r];
                if (minuteOfDay >= m1 - leadSeconds / 60f && minuteOfDay <= m1 - lateSeconds / 60f) return r;
            }
            return -1;
        }

        /// <summary>First run of `dir` that can still start at minuteOfDay (its first pole minute at least lateSeconds ahead), or RunCount.</summary>
        int FirstOpenRun(int dir, float minuteOfDay)
        {
            if (coreCount[dir] == 0) return 0;
            var m = coreRows[dir][0].departures[dir].minutes;
            for (int r = 0; r < runCount[dir]; r++) if (minuteOfDay <= m[r] - lateSeconds / 60f) return r;
            return runCount[dir];
        }

        /// <summary>Tests: the clock becomes a test clock at minuteOfDay (StepForTests advances it) and the next run of `dir` that has not
        /// reached its first pole (first pole minute after minuteOfDay) starts now. False: no service on the calendar day
        /// (IwCalendar.DayIndex), no run left today, no free bus or no ride (RequestRide refused).</summary>
        public bool ForceRunForTests(int dir, float minuteOfDay)
        {
            Setup();
            testMode = true; testMinutes = minuteOfDay;
            if (Timetable == null || dir < 0 || dir > 1 || coreCount[dir] == 0) return false;
            if (!IwCalendar.BusRuns(Timetable, IwCalendar.DayIndex)) return false;
            var m = coreRows[dir][0].departures[dir].minutes;
            int run = -1;
            for (int r = 0; r < runCount[dir]; r++) if (m[r] > minuteOfDay) { run = r; break; }
            if (run < 0) return false;
            nextRun[dir] = run + 1;
            return StartRun(dir, run);
        }

        /// <summary>Tests: one frame of dt seconds: the traffic system's step (StepForTests), then this system on the test clock.</summary>
        public void StepForTests(float dt)
        {
            Setup();
            testMode = true;
            if (traffic != null) traffic.StepForTests(dt);
            testMinutes += dt / 60f;
            Tick(dt);
        }

        /// <summary>Tests: switches to the test clock at minuteOfDay without starting a run (the scheduler then runs on it when autoSchedule).</summary>
        public void SetClockForTests(float minuteOfDay) { Setup(); testMode = true; testMinutes = minuteOfDay; schedRev = -1; }

        /// <summary>Tests: removes every bus now (no LeftCore event) and forgets the schedule.</summary>
        public void ClearForTests()
        {
            for (int i = 0; i < MaxBuses; i++)
            {
                var b = buses[i]; if (b == null || !b.active) continue;
                var f = b.Ride != null ? b.Ride.Veh : null;
                if (f != null && f.active && traffic != null && traffic.RigOf(f) == b.vrig) traffic.Release(f);
                Free(b);
            }
            schedRev = -1;
        }

        /// <summary>Minute of the day this system runs on (the test clock in tests).</summary>
        public float MinuteOfDay { get { return testMode ? IwTownClock.Wrap(testMinutes) : IwTownClock.MinuteOfDay; } }

        // ------------------------------------------------------------------------------------------------ frame
        void Update()
        {
            if (testMode || !setup) return;
            Tick(Mathf.Min(Time.deltaTime, 0.1f));
        }

        void Tick(float dt)
        {
            if (traffic == null) { traffic = IwTrafficSystem.Current; if (traffic == null) return; }
            if (traffic.Sim == null) return;
            for (int d = 0; d < 2; d++) if (startRetry[d] > 0f) startRetry[d] -= dt;
            if (autoSchedule && !IwTownClock.Held) Schedule();
            for (int i = 0; i < MaxBuses; i++) if (buses[i].active) Run(buses[i], dt);
        }

        void Schedule()
        {
            float mod = MinuteOfDay;
            int day = IwCalendar.DayIndex;
            // a new day or a clock jump (console, save loaded, time skip): runs that can no longer start are passed over
            if (day != schedDay || IwTownClock.Revision != schedRev || mod < schedMinute - 0.5f || mod > schedMinute + 5f)
            {
                schedDay = day; schedRev = IwTownClock.Revision;
                for (int d = 0; d < 2; d++) { nextRun[d] = FirstOpenRun(d, mod); startRetry[d] = 0f; }
            }
            schedMinute = mod;
            if (Timetable == null || !IwCalendar.BusRuns(Timetable, day)) return;
            for (int d = 0; d < 2; d++)
            {
                if (coreCount[d] == 0 || DirActive(d)) continue;
                var m = coreRows[d][0].departures[d].minutes;
                while (nextRun[d] < runCount[d] && mod > m[nextRun[d]] - lateSeconds / 60f) nextRun[d]++;   // too late for its first pole
                if (nextRun[d] >= runCount[d]) continue;                                                     // after the last bus
                float left = (m[nextRun[d]] - mod) * 60f;                                                    // seconds to its first pole minute
                bool waited = Waited(core[d][0]);
                if (left > (waited ? Mathf.Max(leadSeconds, waitLeadSeconds) : leadSeconds) || startRetry[d] > 0f) continue;
                if (StartRun(d, nextRun[d], waited ? left : float.MaxValue)) nextRun[d]++;
                else startRetry[d] = StartRetrySeconds;                                                      // a full graph scan: once a second at most
            }
        }

        /// <summary>Is the view (the player) near this pole?</summary>
        bool Waited(IwBusStop p)
        {
            var d = p.transform.position - traffic.ViewPos; d.y = 0f;
            return d.sqrMagnitude < waitRange * waitRange;
        }

        bool DirActive(int d) { for (int i = 0; i < MaxBuses; i++) if (buses[i].active && buses[i].Dir == d) return true; return false; }

        /// <summary>Starts run `run` of `dir`. waitLeft: seconds to its first pole minute when someone waits there (FR-46): near it a closer start
        /// place will do, at the very end one in view, the farthest there is, lastChanceMin m away at least. False: refused, try again.</summary>
        bool StartRun(int dir, int run, float waitLeft = float.MaxValue)
        {
            if (traffic == null || traffic.Sim == null || coreCount[dir] == 0) return false;
            Bus b = null;
            for (int i = 0; i < MaxBuses; i++) if (!buses[i].active) { b = buses[i]; break; }
            if (b == null) return false;
            int n = coreCount[dir];
            var req = b.req;
            if (req.stops.Length != n + (leaveOk[dir] ? 1 : 0)) req.stops = new IwRideStopDef[n + (leaveOk[dir] ? 1 : 0)];   // only when the pole set changed
            for (int i = 0; i < n; i++)
            {
                var p = core[dir][i];
                b.runPoles[i] = p; b.minutes[i] = coreRows[dir][i].departures[dir].minutes[run];
                req.stops[i] = new IwRideStopDef { point = Centre(p), kerb = true, hold = true, dwell = 0f, id = p.stopId };
            }
            if (leaveOk[dir]) req.stops[n] = new IwRideStopDef { point = leavePoint[dir], kerb = false, hold = false, dwell = 0f, id = "leave" };   // a real end stop, not an exit mark: since the car core's CR-R1 #4 an exit mark after the last pole made the bus wait there for good
            req.type = IwTrafficSim.VType.Bus; req.bodyPrefab = null; req.hasSpawnNear = false; req.spawnMin = waitLeft <= leadSeconds ? Mathf.Min(spawnMin, waitSpawnMin) : spawnMin; req.cabinListener = false;
            req.ownerRemoves = true;   // removed by Remove after the last pole: may start on the eastbound car-trap corridor (TL-31)
            req.strictSpawn = true;    // answer 7: it appears out of view, more than spawnMin away; no place now = tried again (review R1 #9)
            var ride = traffic.RequestRide(req);
            if (ride == null && waitLeft <= lateSeconds + lastChanceSeconds)
            {
                req.strictSpawn = false;
                ride = traffic.RequestRide(req);
                req.strictSpawn = true;
                if (ride != null)
                {
                    var off = ride.Veh.pos - traffic.ViewPos; off.y = 0f;
                    if (off.sqrMagnitude < lastChanceMin * lastChanceMin) { traffic.Release(ride.Veh); ride = null; }     // too near to appear there
                }
            }
            if (ride == null) return false;
            b.Ride = ride; b.vrig = ride.Rig; b.Rig = ride.Rig != null ? ride.Rig.bus : null;
            b.Dir = dir; b.RunIndex = run; b.poleCount = n; b.poleIdx = 0;
            b.NextPole = b.runPoles[0]; b.AtPole = null; b.LastCorePole = b.runPoles[n - 1];
            b.DoorsOpen = false; b.StopRequested = false; b.holdDoors = false; b.arrivedHere = false;
            b.phase = PhDrive; b.phaseT = 0f; b.stood = 0f; b.kneel = 0f; b.front = 0f; b.mid = 0f; b.lastPoleMetres = 0f; b.unseen = 0f;
            b.active = true;
            if (b.Rig != null)
            {
                b.Rig.ResetPose();
                b.Rig.SetDestination(dir == 0 ? IwBusRig.RowFunai : IwBusRig.RowJionji);
                b.Rig.SetNextStop(StopRowOf(b.runPoles[0].stopId));
                // 0-3 passengers, the same for a run every day (no random state)
                b.Rig.SetPassengers((run * 7 + dir * 3 + 1) % 4);
            }
            return true;
        }

        static int StopRowOf(string id)
        {
            switch (id)
            {
                case "museum": return IwBusRig.RowNextMuseum;
                case "honcho3": return IwBusRig.RowNextHoncho3;
                case "wards": return IwBusRig.RowNextWards;
                case "station": return IwBusRig.RowNextStation;
                default: return -1;
            }
        }

        /// <summary>The next stop of the timetable after the last core pole of this run (its row), -1 when none or it has no row.</summary>
        int RowAfterCore(Bus b)
        {
            var stops = Timetable.file.stops;
            int lastMin = b.minutes[b.poleCount - 1], best = int.MaxValue; string id = null;
            for (int i = 0; i < stops.Length; i++)
            {
                var dep = stops[i].departures;
                if (dep == null || b.Dir >= dep.Length || b.RunIndex >= dep[b.Dir].minutes.Length) continue;
                int mm = dep[b.Dir].minutes[b.RunIndex];
                if (mm > lastMin && mm < best) { best = mm; id = stops[i].id; }
            }
            return id != null ? StopRowOf(id) : -1;
        }

        void Run(Bus b, float dt)
        {
            var r = b.Ride;
            var f = r != null ? r.Veh : null;
            bool ended = r == null || r.State == IwRideState.Ended;
            if (ended)
            {
                // the ride was ended from outside: take the body back once it is out of sight, if the vehicle is still ours
                if (f != null && f.active && b.vrig != null && traffic.RigOf(f) == b.vrig) { if (CanRemove(b, f, dt)) Remove(b, f); }
                else Free(b);
                return;
            }
            float mod = MinuteOfDay;
            b.phaseT += dt;
            switch (b.phase)
            {
                case PhDrive:
                    if (b.Rig != null) b.Rig.SetNextStop(b.StopRequested ? IwBusRig.RowStopping : StopRowOf(b.runPoles[b.poleIdx].stopId));
                    if (r.AtStop && r.CurrentStop == b.poleIdx) { Enter(b, PhKneel); b.stood = 0f; Play(b, airBrake); Play(b, kneelClip); }
                    else if (r.Stuck && !traffic.Visible(f.pos, 5f) && !traffic.Visible(b.runPoles[b.poleIdx].stopPoint, 5f)) r.SkipToStop(b.poleIdx);   // CR-9, unseen
                    break;
                case PhKneel:
                    b.stood += dt;
                    b.kneel = Mathf.Min(1f, b.phaseT / kneelSeconds);
                    if (b.kneel >= 1f) { Enter(b, PhOpen); Play(b, doorOpen); Play(b, doorChime, chimeGain); }
                    break;
                case PhOpen:
                    b.stood += dt;
                    b.front = Mathf.Min(1f, b.front + dt / frontDoorSeconds); b.mid = Mathf.Min(1f, b.mid + dt / midDoorSeconds);
                    if (b.front >= 1f && b.mid >= 1f)
                    {
                        Enter(b, PhStand);
                        bool first = !b.arrivedHere;
                        b.arrivedHere = true;
                        b.DoorsOpen = true; b.AtPole = b.runPoles[b.poleIdx];
                        Pose(b);                                       // handlers of Arrived see the doors open and the bus kneeling
                        if (first)
                        {
                            b.StopRequested = false; if (b.Rig != null) b.Rig.SetStopLamps(false);
                            if (b.Rig != null) b.Rig.SetNextStop(StopRowOf(b.AtPole.stopId));
                            RaiseArrived(b, b.AtPole);
                        }
                    }
                    break;
                case PhStand:
                    b.stood += dt;
                    if (b.stood >= minDwell && mod >= b.minutes[b.poleIdx] && !b.holdDoors)
                    {
                        Enter(b, PhClose); f.leaving = true;            // nobody starts to pass it now (FR-132)
                        var p = b.AtPole;
                        b.DoorsOpen = false; b.AtPole = null;          // AtPole: standing there with the doors open (contract)
                        Play(b, doorChime, chimeGain); Play(b, doorClose);
                        RaiseDeparting(b, p);
                        if (b.phase == PhClose && b.holdDoors) { Enter(b, PhOpen); f.leaving = false; }       // a handler held the doors at once
                    }
                    break;
                case PhClose:
                    b.stood += dt;
                    if (b.holdDoors) { Enter(b, PhOpen); f.leaving = false; Play(b, doorOpen); break; }
                    b.front = Mathf.Max(0f, b.front - dt / frontDoorSeconds); b.mid = Mathf.Max(0f, b.mid - dt / midDoorSeconds);
                    if (b.front <= 0f && b.mid <= 0f) { Enter(b, PhRise); Play(b, indicator); }
                    break;
                case PhRise:
                    b.stood += dt;
                    b.kneel = Mathf.Max(0f, 1f - b.phaseT / kneelSeconds);
                    if (b.kneel <= 0f && !traffic.Sim.BeingPassed(f))   // those beside it first
                    {
                        b.AtPole = null; b.arrivedHere = false;
                        b.lastPoleMetres = r.RouteMetres;
                        r.Release();
                        if (!Inside(b)) Play(b, pullAway);              // inside, the cabin's own engine revs up (Game.TransitAudio)
                        b.poleIdx++;
                        if (b.poleIdx < b.poleCount) { b.NextPole = b.runPoles[b.poleIdx]; Enter(b, PhDrive); }
                        else
                        {
                            b.NextPole = null; Enter(b, PhLeave);
                            if (b.Rig != null) b.Rig.SetNextStop(b.StopRequested ? IwBusRig.RowStopping : RowAfterCore(b));
                        }
                    }
                    break;
                case PhLeave:
                    if (b.Rig != null) b.Rig.SetNextStop(b.StopRequested ? IwBusRig.RowStopping : RowAfterCore(b));
                    if (r.RouteMetres - b.lastPoleMetres >= leaveMetres && CanRemove(b, f, dt)) { Remove(b, f); return; }
                    break;
            }
            Pose(b);
            Sound(b, f, dt);
        }

        void Pose(Bus b) { if (b.Rig != null) { b.Rig.SetDoors(b.front, b.mid); b.Rig.SetKneel(b.kneel); } }

        void Enter(Bus b, int phase) { b.phase = phase; b.phaseT = 0f; }

        bool CanRemove(Bus b, IwTrafficSim.Veh f, float dt)
        {
            var d = f.pos - traffic.ViewPos; d.y = 0f;
            b.unseen = d.sqrMagnitude > removeDistance * removeDistance && traffic.OutOfSight(f) ? b.unseen + dt : 0f;
            return b.unseen > IwTrafficSystem.AwayHold;
        }

        void Remove(Bus b, IwTrafficSim.Veh f)
        {
            RaiseLeftCore(b);
            if (f != null && f.active && traffic.RigOf(f) == b.vrig) traffic.Release(f);   // ends the ride too
            Free(b);
        }

        void Free(Bus b)
        {
            if (b.Rig != null) b.Rig.ResetPose();
            b.active = false; b.phase = PhFree; b.AtPole = null; b.NextPole = null; b.DoorsOpen = false; b.holdDoors = false; b.StopRequested = false;
            b.Ride = null; b.vrig = null;
            int i = b.slot;
            if (idle != null && idle[i] != null) { idle[i].Stop(); idle[i].volume = 0f; idleLevel[i] = 0f; }
        }

        void Play(Bus b, AudioClip c) { Play(b, c, fxGain); }

        void Play(Bus b, AudioClip c, float gain)
        {
            if (c == null || fx == null) return;
            var s = fx[b.slot]; if (s == null) return;
            var f = b.Ride != null ? b.Ride.Veh : null;
            if (f != null) s.transform.position = f.pos + Vector3.up * 1.2f;
            s.volume = OutsideGain(b);
            s.PlayOneShot(c, gain);
        }

        /// <summary>The player sits in this bus: its engine is the cabin's (Game.TransitAudio), its doors and chime are in the room with them.</summary>
        static bool Inside(Bus b) { return b.Ride != null && b.Ride.CabinListener; }
        static float OutsideGain(Bus b) { return Inside(b) ? 1f : IwTownSoundscape.OutsideGain; }

        void Sound(Bus b, IwTrafficSim.Veh f, float dt)
        {
            int i = b.slot;
            var s = idle[i]; if (s == null || f == null) return;
            var d = f.pos - traffic.ViewPos; d.y = 0f;
            bool want = idleLoop != null && !Inside(b) && f.v < 0.5f && d.sqrMagnitude < IwTrafficSystem.VoiceRange * IwTrafficSystem.VoiceRange;
            idleLevel[i] = Mathf.MoveTowards(idleLevel[i], want ? 1f : 0f, 1.5f * dt);
            s.transform.position = f.pos + Vector3.up * 0.8f;
            fx[i].transform.position = f.pos + Vector3.up * 1.2f; fx[i].volume = OutsideGain(b);
            if (idleLevel[i] > 0f && !s.isPlaying && s.clip != null) { s.time = 0f; s.Play(); }
            s.volume = idleGain * idleLevel[i] * IwTownSoundscape.OutsideGain;
            if (idleLevel[i] <= 0f && s.isPlaying) s.Stop();
        }

        internal static void RaiseArrived(Bus b, IwBusStop p) { var h = Arrived; if (h != null) h(b, p); }
        internal static void RaiseDeparting(Bus b, IwBusStop p) { var h = Departing; if (h != null) h(b, p); }
        internal static void RaiseLeftCore(Bus b) { var h = LeftCore; if (h != null) h(b); }
    }
}
