// IwTrainSystem.cs  -  the Tobu trains of Living Iwatsuki M4 (Design/TownLife/BUILD_PROMPT.md 8.2, 8.3): reads the real weekday timetable
// (Assets/Iwatsuki/Layout/iwatsuki_trains.json, Tools/world/trains/timetable.py), moves at most one train per direction along the double
// track of the world line by the speed profile of IwTrainPlan, drives the level crossing at P6 (IwLevelCrossing) and plays the train
// sound. Story-neutral; the story gets events and two calls (BUILD_PROMPT 8.2):
//   TrainApproaching(dir) the crossing bell starts for that train (from the plan: also for a westbound train that is not in the world
//                         yet, its bell leads it by 35 s)        TrainPassing(dir) its front reaches the crossing
//   TrainCleared(dir)     its rear has left the crossing           HoldNext(dir) the next train of that direction that has not entered
//                         and whose bell has not started does not run (no bell, no closure for it)
//   ForceTrain(dir, consist, empty) a train enters the world line in about 2 s (westbound about 15 s, so its bell still leads by 35 s),
//                                   queued behind the trains of that direction (empty: flag only, the cars have no passengers yet)
// Time: the schedule runs on the town clock (the crossing reads the same clock); the trains move on a smoothed copy of it (frame dt,
// pulled towards the clock with a 0.5 s time constant), so the float clock's 7 ms steps do not shake them (review M5).
// Left-hand running: eastbound (dir 0, towards Kasukabe, +s) on the track left of the line's direction, westbound on the other.
// The player is never hit: a train that finds the player on its track ahead (within SightRange) brakes (emergency 1.25 m/s^2, harder
// only if it has to), gives one long blast, taps the horn at most HornTaps times while it waits; when the player has left it waits
// RestartWait s and creeps until its rear has passed the spot (review M5 R2-F2); the crossing stays closed while a held train is near it.
// One per world scene, under IwatsukiRuntime/Trains (IwWorldBuilder.Trains). Pools: two 6-car and two 5-car consists, pre-built in Awake
// (two slots, so a train always gets its own type). Voices (TL-20): roll + motor at the nearest near train, one squeal / horn voice and one
// clatter voice, the crossing bell. A train is near while it is within NearRange (2D) and audible (moving, held or braking in); then
// traffic keeps 1 engine loop + its one-shot and place beats 1 (TrainNear): 4 + 1 + 2 + 1 = 8 voices. A train standing at the
// platform is silent. Moving sources play at Doppler 0 for 2 frames after a listener jump or when they hop to another train (S§10.2);
// the one-shot voices have no Doppler.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwTrainSystem : MonoBehaviour
    {
        [Serializable] public class TtEntry { public int dir; public int consist; public float @event; public string listed; }
        [Serializable] public class TtFile { public float dwellSeconds = 30f; public TtEntry[] trains; public string source; }

        [Header("Data (set by IwWorldBuilder.Trains)")]
        public TextAsset timetable;
        public GameObject[] carsA = new GameObject[3];    // Cab, Mid, MidP
        public GameObject[] carsB = new GameObject[3];
        public Vector2 lineA, lineU;                        // world line start (x, z) and unit direction
        public float lineLength = 680f, sPlatform = 106f, sCrossing = 474f, trackOffset = 1.9f;
        public float railStep = 5f;
        public float[] railY0 = new float[0], railY1 = new float[0];   // rail-head height along s, eastbound / westbound track
        public IwLevelCrossing crossing;
        [Header("Sound")]
        public Transform listener;
        public AudioMixerGroup group;
        public FtfAudioSourcePreset preset;
        public AudioClip roll, motor, clack, squeal, horn;
        [Tooltip("Level per voice. At the barrier roll, motor, clatter and the bell sum: with these values at most -1.8 dBTP (FR-57; there is no limiter).")]
        public float rollGain = 0.6f, motorGain = 0.35f, clackGain = 0.5f;

        public const float SightRange = 260f, NearRange = 250f;
        // the driver and the player on the track (review M5 R2-F2): one long blast on sighting, after the stop a tap every HornEvery s,
        // at most HornTaps; once the player has left it waits RestartWait s and creeps at Creep m/s until the rear has passed the spot
        public const float HornEvery = 9f, RestartWait = 12f, Creep = 6.9f;
        public const int HornTaps = 3;
        public static readonly int[] ConsistA = { 0, 2, 1, 2, 1, 0 }, ConsistB = { 0, 2, 1, 2, 0 };   // car kinds: 0 Cab, 1 Mid, 2 MidP

        public event Action<int> TrainApproaching, TrainPassing, TrainCleared;
        public static IwTrainSystem Current { get; private set; }
        /// <summary>A train is within NearRange of the listener (traffic gives up two loop voices then).</summary>
        public static bool TrainNear { get; private set; }

        public IwTrainPlan Plan { get; private set; }

        class Consist { public int type; public Transform[] cars; public IwTrainCar[] rigs; public bool busy; }
        class Slot
        {
            public int train = -1, consist = -1;
            public double tEff;      // seconds of the day, smoothed: finer than a float can hold in the evening (FR-662)
            public float delay, v, d, dPrev, hornTimer, wait, clearD;
            public int taps;
            public bool holding, passRaised, clearRaised, squealed, blasted, stopped, near;
        }

        Consist[] consists;
        readonly Slot[] slots = { new Slot(), new Slot() };
        readonly List<Vector3> day = new List<Vector3>();
        AudioSource rollSrc, motorSrc, shotSrc, clackSrc;
        IwDopplerGuard guard;
        int soundTrain = -1;                                       // the train the roll / motor voices sit on (Doppler guard on a hop)
        float rollNow, motorNow;                                   // their levels before the indoor factor (IwTownSoundscape.OutsideGain)
        /// <summary>Most a level changes per second: the plan's acceleration ends, and a train comes into range, from one frame to the next (11-11).</summary>
        public const float VoiceSlew = 1.5f;

        // ------------------------------------------------------------------------------------------------ setup
        void Awake() { Init(); }

        /// <summary>Builds the plan and the consist pools (Awake; the edit-mode tests call it themselves).</summary>
        public void Init()
        {
            Current = this;
            if (consists != null) foreach (var c in consists) if (c != null && c.cars.Length > 0 && c.cars[0] != null) DestroyImmediate(c.cars[0].parent.gameObject);
            for (int i = 0; i < slots.Length; i++) slots[i] = new Slot();
            lastStep = -1e9f; lastDayIndex = int.MinValue;
            day.Clear();
            Plan = new IwTrainPlan { sPlatform = sPlatform, sCrossing = sCrossing, lineLength = lineLength };
            if (timetable != null)
            {
                var f = JsonUtility.FromJson<TtFile>(timetable.text);
                Plan.dwell = f.dwellSeconds;
                if (f.trains != null) foreach (var e in f.trains) day.Add(new Vector3(e.dir, e.consist, e.@event));
            }
            Plan.Build(day);
            consists = new Consist[4];
            for (int c = 0; c < consists.Length; c++)
            {
                int type = c < 2 ? 0 : 1;
                var kinds = type == 0 ? ConsistA : ConsistB;
                var set = type == 0 ? carsA : carsB;
                var cs = new Consist { type = type, cars = new Transform[kinds.Length], rigs = new IwTrainCar[kinds.Length] };
                var root = new GameObject("Consist" + c + (type == 0 ? "_6car" : "_5car")).transform; root.SetParent(transform, false);
                for (int k = 0; k < kinds.Length; k++)
                {
                    var pf = set != null && set.Length > kinds[k] ? set[kinds[k]] : null;
                    var go = pf != null ? Instantiate(pf, root) : new GameObject("Car");
                    go.name = "Car" + k;
                    cs.cars[k] = go.transform; cs.rigs[k] = go.GetComponent<IwTrainCar>();
                }
                root.gameObject.SetActive(false);
                consists[c] = cs;
            }
            if (rollSrc == null)
            {
                rollSrc = Voice("TrainRoll", true); motorSrc = Voice("TrainMotor", true);
                shotSrc = Voice("TrainShot", false); shotSrc.dopplerLevel = 0f;
                clackSrc = Voice("TrainClack", false); clackSrc.dopplerLevel = 0f;
                guard = new IwDopplerGuard(rollSrc, motorSrc);
            }
            soundTrain = -1; rollNow = motorNow = 0f;
        }

        void OnEnable() { FtfListenerFollower.ListenerTeleported += OnTeleport; }
        void OnDisable() { FtfListenerFollower.ListenerTeleported -= OnTeleport; }
        void OnTeleport() { if (guard != null) guard.JumpAll(); }

        AudioSource Voice(string name, bool loop)
        {
            var go = new GameObject(name); go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>();
            if (preset != null) preset.Apply(s); else { s.spatialBlend = 1f; s.dopplerLevel = 1f; }
            s.minDistance = 10f; s.maxDistance = 600f; s.rolloffMode = AudioRolloffMode.Logarithmic;
            s.outputAudioMixerGroup = group; s.loop = loop; s.playOnAwake = false; s.volume = 0f;
            if (loop) s.clip = name == "TrainRoll" ? roll : motor;
            return s;
        }

        void OnDestroy() { if (Current == this) { Current = null; TrainNear = false; } }

        // ------------------------------------------------------------------------------------------------ story API
        /// <summary>The next train of that direction that has not entered and whose bell has not started does not run. False if none.</summary>
        public bool HoldNext(int dir)
        {
            var keep = Keep();
            bool ok = !float.IsNaN(Plan.Cancel(Mathf.Clamp(dir, 0, 1), Clock()));
            Remap(keep, 0f);
            return ok;
        }

        /// <summary>A train of that direction (0 east, 1 west; consist 0 six cars, 1 five cars) enters soon, queued behind the trains of
        /// its direction. Returns the town time (s of day) at which it enters.</summary>
        public float ForceTrain(int dir, int consist, bool empty)
        {
            dir = Mathf.Clamp(dir, 0, 1);
            var keep = Keep();
            var sl = slots[dir];
            float busy = sl.train >= 0 ? Plan.trains[sl.train].tExit + sl.delay : float.MinValue;
            float tIn = Plan.Force(dir, Mathf.Clamp(consist, 0, 1), empty, Clock(), busy);
            Remap(keep, 0f);
            return tIn;
        }

        float Clock() { return lastStep > -1e8f ? lastStep : Now(); }    // the time of the last frame

        // the rebuild re-sorts the plan: find the trains already running again by direction, source and arrival
        IwTrainPlan.Train[] Keep()
        {
            var keep = new IwTrainPlan.Train[2];
            for (int k = 0; k < 2; k++) if (slots[k].train >= 0) keep[k] = Plan.trains[slots[k].train];
            return keep;
        }

        void Remap(IwTrainPlan.Train[] keep, float shift)
        {
            for (int k = 0; k < 2; k++)
            {
                if (slots[k].train < 0) continue;
                int found = Plan.Find(keep[k].dir, keep[k].source, keep[k].tA + shift);
                if (found >= 0) { slots[k].train = found; slots[k].tEff += shift; } else Release(slots[k]);
            }
        }

        /// <summary>Town clock in seconds of the day.</summary>
        public static float Now() { return IwTownClock.MinuteOfDay * 60f; }

        // ------------------------------------------------------------------------------------------------ frame
        void Update()
        {
            using (IwPerf.Scope(IwPerf.Slot.Trains)) Step(Now(), Time.deltaTime, Mathf.FloorToInt(IwTownClock.Minutes / IwTownClock.DayMinutes));
        }

        /// <summary>One frame at town time t (s of day). Public for the edit-mode tests (IwTrainTests), which call Init and step it.
        /// dayIndex: the town clock's day count (Update passes it): a change of day shifts the forced trains and cancels by whole days
        /// (review M5 R2-C3: a console jump from 00:01 to 23:59 of the same day is no wrap). Without it (tests) a jump of more than
        /// 86000 s between frames counts as midnight.</summary>
        public void Step(float t, float dt, int dayIndex = int.MinValue)
        {
            if (dayIndex != int.MinValue)
            {
                if (lastDayIndex != int.MinValue && dayIndex != lastDayIndex && lastStep > -1e8f) DayWrap(-86400f * (dayIndex - lastDayIndex));
                lastDayIndex = dayIndex;
            }
            else if (lastStep > -1e8f && t - lastStep < -86000f) { DayWrap(-86400f); }             // midnight: the same trains, one day on
            else if (lastStep > -1e8f && t - lastStep > 86000f) { DayWrap(86400f); }
            if (Mathf.Abs(t - lastStep) > 5f) { Release(slots[0]); Release(slots[1]); }     // a clock jump (sleep, dev console)
            else if (t > lastStep)
            {   // story event: the bell starts for a train (from the plan, so westbound trains, whose bell leads them into the world, get it too)
                Plan.BellsBetween(lastStep, t, out int b0, out int b1);
                for (int i = b0; i < b1; i++) { var h = TrainApproaching; if (h != null) h(Plan.BellTrain(i).dir); }
            }
            lastStep = t;
            bool near = false;
            for (int dir = 0; dir < 2; dir++) near |= Tick(slots[dir], dir, t, dt);
            CrossingState(t, dt);
            Sound(dt);
            // the voice budget (TL-20): TrainNear stays set while any train voice still sounds (fade-outs, the last shot)
            TrainNear = near || (rollSrc != null && (rollSrc.isPlaying || motorSrc.isPlaying || shotSrc.isPlaying || clackSrc.isPlaying));
        }

        float lastStep = -1e9f;
        int lastDayIndex = int.MinValue;

        void DayWrap(float shift)
        {
            var keep = Keep();
            Plan.ShiftDay(shift);
            Remap(keep, shift);
            lastStep += shift;
        }

        /// <summary>Horn soundings so far (tests).</summary>
        public int HornCount { get; private set; }

        bool Tick(Slot sl, int dir, float t, float dt)
        {
            // a clock jump (sleep, dev console) moves the schedule: drop the bound train if it no longer fits
            if (sl.train >= 0)
            {
                var cur = Plan.trains[sl.train];
                float te = t - sl.delay;
                if (te < cur.tEnter - 5f || te > cur.tExit + 5f) Release(sl);
            }
            if (sl.train < 0)
            {
                int k = Plan.Existing(dir, t);
                if (k < 0) return false;
                Bind(sl, k, dir, t);
                if (sl.train < 0) return false;
            }
            var tr = Plan.trains[sl.train];
            // on schedule: follow the speed profile exactly. Held (the player on the track ahead): drive by hand - brake to the player's
            // emergency curve, pull away at Accel, still stop at the platform - and rejoin the (now late) schedule at the platform stop
            // or once at full speed. The delay keeps the crossing closed while the train is near it (CrossingState).
            // on schedule the train time is the clock minus the delay, smoothed: frame dt, pulled towards the clock (time constant 0.5 s,
            // snapped after a 1 s difference), so the crossing (which reads the clock) and the train agree whatever the frame rate
            double tSched = t - sl.delay, tNext = sl.tEff + dt; float err = (float)(tSched - tNext);
            tNext = Mathf.Abs(err) > 1f ? tSched : tNext + err * Mathf.Min(1f, 2f * dt);
            bool obstacle = PlayerAhead(sl, tr, dir, out float ahead);
            float vCap = obstacle ? Mathf.Sqrt(2f * IwTrainPlan.Emergency * Mathf.Max(0f, ahead - 5f)) : float.MaxValue;
            if (obstacle)
            {
                sl.clearD = sl.d + ahead + tr.length;          // the centre d at which the rear has passed the player's spot
                if (sl.holding && sl.v < 0.1f) { sl.stopped = true; sl.wait = RestartWait; }
            }
            else if (sl.stopped)
            {   // the player has left a stopped train: wait, then creep until the rear has passed the spot
                if (sl.wait > 0f) { sl.wait -= dt; vCap = 0f; }
                else if (sl.d < sl.clearD) vCap = Creep;
                else sl.stopped = false;
            }
            if (!sl.holding)
            {
                float dS = IwTrainPlan.D(ref tr, tNext, out float vS, out _);
                if (vS <= vCap + 1e-3f) { sl.d = dS; sl.v = vS; sl.tEff = tNext; }
                else sl.holding = true;
            }
            if (sl.holding)
            {
                float vT = IwTrainPlan.VMax;
                if (sl.d < 0f) vT = Mathf.Min(vT, Mathf.Sqrt(2f * IwTrainPlan.Brake * -sl.d));     // it still stops at the platform
                vT = Mathf.Min(vT, vCap);
                sl.v = Mathf.Max(0f, Mathf.Min(sl.v + IwTrainPlan.Accel * dt, vT));
                float dOld = sl.d;
                sl.d += sl.v * dt;
                if (dOld < 0f && sl.d > -0.3f && !obstacle) { sl.d = 0f; sl.v = 0f; sl.tEff = tr.tA; sl.holding = false; }   // at the platform: dwell, late
                else if (sl.d > 0f && sl.v >= IwTrainPlan.VMax - 1e-3f) { sl.tEff = IwTrainPlan.TimeAt(ref tr, sl.d); sl.holding = false; }
                sl.delay = Mathf.Max(0f, (float)(t - sl.tEff));     // only a hold makes a train late; on schedule the delay stays as it is
            }
            if (obstacle && sl.holding)
            {
                if (!sl.blasted) { sl.blasted = true; sl.taps = 0; sl.hornTimer = HornEvery; HornCount++; PlayShot(horn, Front(sl, tr, dir), 1f, sl); }
                else if (sl.v < 0.1f && sl.taps < HornTaps)
                {
                    sl.hornTimer -= dt;
                    if (sl.hornTimer <= 0f) { sl.taps++; sl.hornTimer = HornEvery; HornCount++; PlayShot(horn, Front(sl, tr, dir), 0.7f, sl); }
                }
            }
            else if (!obstacle && sl.v > 1f) sl.blasted = false;     // moving again with the track clear: a new sighting blasts again
            Place(sl, tr, dir, dt);
            Events(sl, tr, dir);
            if (!sl.squealed && squeal != null && sl.d < 0f && sl.v > 0.5f && sl.v < 3.5f)
            {
                sl.squealed = true;
                PlayShot(squeal, Mid(sl, dir), 0.8f, sl);
            }
            sl.dPrev = sl.d;
            if (sl.tEff >= tr.tExit || sl.d > Plan.ExitD(ref tr)) { Release(sl); return false; }
            sl.near = false;
            if (listener == null) return true;
            // near (review M5 R2-F1 / R2-C1): the listener within NearRange of the train (2D distance to the nearest point of the consist)
            // and the train audible: moving, held for the player or braking into the platform. A train standing at the platform is
            // silent and leaves the town its voices; only near trains get the roll / motor voices (Sound)
            if (sl.v < 2f && !sl.holding && !(sl.d < 0f && sl.v > 0.3f)) return false;
            var lp = listener.position;
            float s = Plan.S(dir, sl.d), half = tr.length * 0.5f;
            var rel = new Vector2(lp.x, lp.z) - lineA;
            float ls = Vector2.Dot(rel, lineU), lat = Vector2.Dot(rel, new Vector2(-lineU.y, lineU.x)) - (dir == 0 ? trackOffset : -trackOffset);
            float along = ls - Mathf.Clamp(ls, s - half, s + half);
            sl.near = along * along + lat * lat < NearRange * NearRange;
            return sl.near;
        }

        void Bind(Slot sl, int k, int dir, float t)
        {
            var tr = Plan.trains[k];
            int want = tr.consist;
            int pick = -1;
            // two consists of each type and two slots: a train always gets a set of its own length (the plan, the crossing and the events
            // all use tr.length)
            for (int c = 0; c < consists.Length; c++) if (!consists[c].busy && consists[c].type == want) { pick = c; break; }
            if (pick < 0) return;
            var cs = consists[pick];
            cs.busy = true;
            sl.train = k; sl.consist = pick; sl.tEff = t; sl.delay = 0f; sl.holding = false; sl.hornTimer = 0f;
            sl.d = IwTrainPlan.D(ref tr, t, out sl.v, out _); sl.dPrev = sl.d;
            sl.passRaised = t > tr.tHit; sl.clearRaised = t > tr.tClear; sl.squealed = sl.d >= 0f;
            int n = cs.cars.Length;
            for (int i = 0; i < n; i++) if (cs.rigs[i] != null) cs.rigs[i].SetLamps(i == 0 ? 1 : i == n - 1 ? 2 : 0);
            cs.cars[0].parent.gameObject.SetActive(true);
        }

        void Release(Slot sl)
        {
            if (sl.consist >= 0) { var cs = consists[sl.consist]; cs.busy = false; cs.cars[0].parent.gameObject.SetActive(false); }
            sl.train = -1; sl.consist = -1; sl.delay = 0f; sl.holding = false;
        }

        // ------------------------------------------------------------------------------------------------ geometry
        Vector3 Point(float s, int dir, float lift)
        {
            var n = new Vector2(-lineU.y, lineU.x);
            float off = dir == 0 ? trackOffset : -trackOffset;
            var p = lineA + lineU * s + n * off;
            return new Vector3(p.x, RailY(dir, s) + lift, p.y);
        }

        public float RailY(int dir, float s)
        {
            var arr = dir == 0 ? railY0 : railY1;
            if (arr == null || arr.Length == 0) return 0.3f;
            float f = Mathf.Clamp(s / railStep, 0f, arr.Length - 1.001f);
            int i = (int)f;
            return Mathf.Lerp(arr[i], arr[Mathf.Min(i + 1, arr.Length - 1)], f - i);
        }

        Vector3 Front(Slot sl, IwTrainPlan.Train tr, int dir) { return Point(Plan.S(dir, sl.d + tr.length * 0.5f), dir, 1.5f); }
        Vector3 Mid(Slot sl, int dir) { return Point(Plan.S(dir, sl.d), dir, 1.5f); }

        void Place(Slot sl, IwTrainPlan.Train tr, int dir, float dt)
        {
            var cs = consists[sl.consist];
            int n = cs.cars.Length;
            var fwd2 = lineU * (dir == 0 ? 1f : -1f);
            var fwd = new Vector3(fwd2.x, 0f, fwd2.y);
            var rotF = Quaternion.LookRotation(fwd, Vector3.up);
            var rotB = Quaternion.LookRotation(-fwd, Vector3.up);
            for (int k = 0; k < n; k++)
            {
                float x = sl.d + tr.length * 0.5f - IwTrainPlan.CarLength * (k + 0.5f);
                float s = Plan.S(dir, x);
                var car = cs.cars[k];
                car.SetPositionAndRotation(Point(s, dir, 0f), k == n - 1 && n > 1 ? rotB : rotF);
                var rig = cs.rigs[k];
                if (rig != null)
                {
                    float ang = sl.d / Mathf.Max(0.1f, rig.wheelRadius) * Mathf.Rad2Deg;
                    rig.Spin(k == n - 1 ? -ang : ang);
                }
            }
        }

        bool PlayerAhead(Slot sl, IwTrainPlan.Train tr, int dir, out float ahead)
        {
            ahead = float.MaxValue;
            var pt = IwTrafficSystem.Player;
            if (pt == null) return false;
            var p = pt.position;
            var rel = new Vector2(p.x, p.z) - lineA;
            float s = Vector2.Dot(rel, lineU);
            float lat = Vector2.Dot(rel, new Vector2(-lineU.y, lineU.x));
            float off = dir == 0 ? trackOffset : -trackOffset;
            if (Mathf.Abs(lat - off) > 1.45f + IwTrafficSystem.PlayerRadius + 0.3f) return false;
            float x = (dir == 0 ? 1f : -1f) * (s - Plan.sPlatform);
            float front = sl.d + tr.length * 0.5f;
            ahead = x - front;
            if (ahead < -tr.length || ahead > SightRange) return false;
            if (ahead < 0f) ahead = 0f;
            return true;
        }

        // ------------------------------------------------------------------------------------------------ crossing and events
        void CrossingState(float t, float dt)
        {
            if (crossing == null) return;
            Plan.Crossing(t, out bool bell, out float down);
            Plan.Arrows(t, out bool east, out bool west);
            // a train held for the player (or otherwise late) keeps the crossing closed while it is near
            for (int dir = 0; dir < 2; dir++)
            {
                var sl = slots[dir];
                if (sl.train < 0 || sl.delay < 0.5f) continue;
                var tr = Plan.trains[sl.train];
                float xC = (dir == 0 ? 1f : -1f) * (Plan.sCrossing - Plan.sPlatform);
                float front = sl.d + tr.length * 0.5f, rear = sl.d - tr.length * 0.5f;
                if (front >= xC - IwTrainPlan.IslandHalf - 120f && rear <= xC + IwTrainPlan.IslandHalf)
                {
                    bell = true; down = 1f;
                    if (dir == 0) east = true; else west = true;
                }
            }
            crossing.Show(bell, down, east, west, false, dt);
        }

        void Events(Slot sl, IwTrainPlan.Train tr, int dir)
        {
            float xC = (dir == 0 ? 1f : -1f) * (Plan.sCrossing - Plan.sPlatform);
            float front = sl.d + tr.length * 0.5f, rear = sl.d - tr.length * 0.5f;
            if (!sl.passRaised && front >= xC - IwTrainPlan.IslandHalf) { sl.passRaised = true; TrainPassing?.Invoke(dir); }
            if (!sl.clearRaised && rear > xC + IwTrainPlan.IslandHalf) { sl.clearRaised = true; TrainCleared?.Invoke(dir); }
            // the clatter: every bogie that crossed the crossing's flangeways this frame
            if (clack != null && sl.d > sl.dPrev)
            {
                var cs = consists[sl.consist];
                for (int k = 0; k < cs.cars.Length; k++)
                {
                    float xc = tr.length * 0.5f - IwTrainPlan.CarLength * (k + 0.5f);
                    for (int b = -1; b <= 1; b += 2)
                    {
                        float o = xc + b * 6.9f;
                        if (sl.dPrev + o < xC && sl.d + o >= xC) Clack(Point(Plan.sCrossing, dir, 0.4f), Mathf.Clamp01(0.3f + sl.v / IwTrainPlan.VMax));
                    }
                }
            }
        }

        // ------------------------------------------------------------------------------------------------ sound
        // horn and squeal: one voice, a new shot replaces the old (no stacking); Doppler 0 on this voice
        void PlayShot(AudioClip c, Vector3 at, float vol, Slot from)
        {
            if (shotSrc == null || c == null || !from.near) return;     // a far train's shots are not heard (voice budget)
            shotSrc.transform.position = at;
            shotSrc.clip = c; shotSrc.volume = vol * IwTownSoundscape.OutsideGain; shotSrc.Play();
        }

        // the flangeway clatter: the bogies come 0.3-1 s apart, the clip is 0.5 s: one voice, a new bogie restarts it (its hit masks the
        // cut tail; review M5 R2-C1: the voice budget counts one clatter voice)
        void Clack(Vector3 at, float vol)
        {
            if (clackSrc == null || clack == null || !TrainNear) return;
            clackSrc.transform.position = at;
            clackSrc.clip = clack; clackSrc.volume = vol * clackGain * IwTownSoundscape.OutsideGain; clackSrc.Play();
        }

        void Sound(float dt)
        {
            if (rollSrc == null) return;
            guard.Tick();
            int best = -1; float bd = float.MaxValue; Vector3 bp = Vector3.zero;
            var lp = listener != null ? listener.position : Vector3.zero;
            for (int dir = 0; dir < 2; dir++)
            {
                var sl = slots[dir];
                if (sl.train < 0 || !sl.near) continue;
                var tr = Plan.trains[sl.train];
                float s = Plan.S(dir, sl.d), half = tr.length * 0.5f;
                float ls = Vector2.Dot(new Vector2(lp.x, lp.z) - lineA, lineU);
                float sc = Mathf.Clamp(ls, s - half, s + half);
                var p = Point(sc, dir, 1.0f);
                float dd = (p - lp).sqrMagnitude;
                if (dd < bd) { bd = dd; best = dir; bp = p; }
            }
            float outside = IwTownSoundscape.OutsideGain;
            if (best < 0) { FadeOut(rollSrc, ref rollNow, VoiceSlew * dt, outside); FadeOut(motorSrc, ref motorNow, VoiceSlew * dt, outside); soundTrain = -1; return; }
            var b = slots[best];
            int key = best * 100000 + b.train;
            bool hop = key != soundTrain && soundTrain >= 0;           // the voices hop to another train
            if (hop) guard.JumpAll();
            soundTrain = key;
            float sp = Mathf.Clamp01(b.v / IwTrainPlan.VMax);
            rollSrc.transform.position = bp; motorSrc.transform.position = bp;
            if (!rollSrc.isPlaying && roll != null) rollSrc.Play();
            if (!motorSrc.isPlaying && motor != null) motorSrc.Play();
            float rollTo = rollGain * Mathf.Clamp01(sp * 1.2f);
            rollNow = hop ? rollTo : Mathf.MoveTowards(rollNow, rollTo, VoiceSlew * dt);
            rollSrc.volume = rollNow * outside;
            rollSrc.pitch = 0.6f + 0.5f * sp;
            var tr2 = Plan.trains[b.train];
            IwTrainPlan.D(ref tr2, b.tEff, out _, out float acc);
            float effort = Mathf.Clamp01(Mathf.Abs(acc) / IwTrainPlan.Accel);
            float motorTo = motorGain * (b.v > 0.3f ? 0.25f + 0.75f * effort : 0f);
            motorNow = hop ? motorTo : Mathf.MoveTowards(motorNow, motorTo, VoiceSlew * dt);
            motorSrc.volume = motorNow * outside;
            motorSrc.pitch = 0.45f + 0.9f * sp;
        }

        static void FadeOut(AudioSource s, ref float now, float step, float outside)
        {
            now = Mathf.MoveTowards(now, 0f, step);
            s.volume = now * outside;
            if (now <= 0f && s.isPlaying) s.Stop();
        }

        /// <summary>Dev console "trains": the trains in the world and the next bells at the crossing (allocates; console only).</summary>
        public string Describe()
        {
            float t = Now();
            var sb = new System.Text.StringBuilder();
            sb.Append("clock ").Append(IwTownClock.Format(IwTownClock.Minutes)).Append(", crossing ")
              .Append(crossing != null && crossing.BellOn ? "ringing" : "quiet").Append(", arms ")
              .Append(crossing != null ? Mathf.RoundToInt(crossing.Down * 100f) + "% down" : "-");
            for (int dir = 0; dir < 2; dir++)
            {
                if (!Info(dir, out float s, out float v, out bool hold)) continue;
                var tr = Plan.trains[slots[dir].train];
                sb.Append('\n').Append(dir == 0 ? "eastbound " : "westbound ").Append(tr.consist == 1 ? "5-car" : "6-car")
                  .Append(" at s ").Append(Mathf.RoundToInt(s)).Append(" m, ").Append(Mathf.RoundToInt(v * 3.6f)).Append(" km/h")
                  .Append(hold ? ", held" : "").Append(slots[dir].delay > 0.5f ? ", " + Mathf.RoundToInt(slots[dir].delay) + " s late" : "");
            }
            int shown = 0;
            for (int i = 0; i < Plan.trains.Length && shown < 4; i++)
            {
                var tr = Plan.trains[i];
                if (tr.tBell < t) continue;
                shown++;
                sb.Append('\n').Append("next: ").Append(tr.dir == 0 ? "east " : "west ").Append(IwTownClock.Format(tr.tBell / 60f))
                  .Append(" bell, at the crossing ").Append(IwTownClock.Format(tr.tHit / 60f)).Append(tr.consist == 1 ? " (5 cars)" : "");
            }
            return sb.ToString();
        }

        /// <summary>Tests and the dev console: where a direction's train is (centre s on the world line, speed), or false.</summary>
        public bool Info(int dir, out float s, out float v, out bool holding)
        {
            var sl = slots[Mathf.Clamp(dir, 0, 1)];
            s = sl.train >= 0 ? Plan.S(dir, sl.d) : 0f; v = sl.v; holding = sl.holding;
            return sl.train >= 0;
        }
    }
}
