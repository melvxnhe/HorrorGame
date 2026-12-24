// PlatformTrain.cs  -  the timetabled trains of ONE platform track in a station scene (Design/Train/BUILD_PROMPT.md R4).
// Every train of the shared timetable that stops on this track comes in, stops centred at x = 0 (doors at the car marks), opens the
// platform-side doors for the dwell, plays the departure melody and the door chime, closes (re-opening once if the player stands in a
// doorway) and leaves. Motion from the game clock: brake RailLayout.Brake into the stop, RailLayout.Accel out of it, capped at
// RailLayout.VMax (IwTrainPlan values), so a bench wait, a load or the dev console moves the trains consistently (a jump re-spawns).
// The clock (float minutes) is smoothed: frame dt pulled towards the clock with a 0.5 s time constant (the town trains do the same).
// The train is one instance built by CarriageBuilder.BuildTrain (6 cars, root unrotated: car 1 always at the Omiya end, -x); a 5-car
// set (consist 1) hides car 5 and closes up. Door schedule after the stop (DECISIONS R-14): doors open at +1.5 s, melody 14 s before
// leaving, door chime + close 4.5 s before leaving. Announcements: approach chime + subtitle 60 s before the arrival, "doors closing"
// at the close (Japanese + English text only; real standard station wording, no story).
// For the ride (RideController): Departing, PlayerAboard, Car, CurrentRun, Track, Dir, Speed, ArriveWithPlayer, SetPaused.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class PlatformTrain : MonoBehaviour
    {
        public enum Phase { None, Approaching, Stopped, Leaving }

        [Header("Wiring (RailWiring)")]
        public int track = 1;
        public GameObject train;                 // BuildTrain root (children Car0..Car5)
        public Collider edgeFull;                // the platform-edge wall along this track
        public GameObject gaps6, gaps5;          // edge walls with door gaps for a 6-car / 5-car train
        public Transform[] speakers = new Transform[0];
        public bool announce = true;

        [Header("Door timing (s, relative to the stop)")]
        public float openAfter = 1.5f, melodyBefore = 14f, closeBefore = 4.5f, doorSeconds = 1.8f, approachBefore = 60f;

        public const float InRange = 400f;                       // trains appear / vanish this far from the stop (RailLayout.LineX1)

        /// <summary>Raised once per run when its doors have closed and it starts to move.</summary>
        public static event Action<PlatformTrain> Departing;
        public static readonly List<PlatformTrain> All = new List<PlatformTrain>(4);

        // ---- state
        struct StopRef { public int run; public double arr, dep; public int dir, consist; public string type, dest; }
        readonly List<StopRef> stops = new List<StopRef>(160);
        Transform[] cars = new Transform[0];
        Collider[] insides;
        Transform[][] leavesA, leavesB;           // [car][door] platform-side leaves (set per run: side depends on track only)
        Vector3[][] baseA, baseB;
        Collider[][] blocks;
        Renderer[] lamps; bool[] lampHead, lampPos;
        AudioSource roll, motor;
        Transform listener;
        LightProbeProxyVolume[] volumes = new LightProbeProxyVolume[0]; float litAt = float.MaxValue;      // light of the platform on the cars (FR-690)
        Renderer[] spill = new Renderer[0]; MaterialPropertyBlock spillBlock; float spillDoor = -1f;        // light of the cars on the platform (FR-692)

        bool inited, timeInit, paused, reopened, wasJump;
        double tLocal;                            // smoothed service seconds
        int cur = -1;                             // index into stops
        double delay;                             // seconds this run runs late (re-open, forced arrival, pause)
        int forced = -1; double forcedDelay;
        double prevTe = double.NaN;
        float door;                               // 0 closed .. 1 open
        float clackT; int nextAnnounce;
        float speed, xc;

        public int Track { get { return track; } }
        public int CurrentRun { get { return cur >= 0 ? stops[cur].run : -1; } }
        public int Dir { get { return cur >= 0 ? stops[cur].dir : (track == 1 ? 1 : 0); } }
        public float Speed { get { return speed; } }
        public float DoorOpen { get { return door; } }
        public bool Visible { get { return train != null && train.activeSelf; } }
        public Phase State { get; private set; }
        public int CarCount { get { return cur >= 0 && stops[cur].consist == 1 ? 5 : 6; } }
        /// <summary>Seconds until this run leaves (negative after it left; NaN without a run).</summary>
        public double SecondsToDeparture { get { return cur >= 0 ? stops[cur].dep - Te : double.NaN; } }
        double Te { get { return tLocal - delay; } }
        RailStation St { get { return RailStation.Current; } }

        void OnEnable() { if (!All.Contains(this)) All.Add(this); }
        void OnDisable() { All.Remove(this); }

        public void Init()
        {
            if (inited) return; inited = true;
            CollectStops();
            if (train == null) return;
            var list = new List<Transform>();
            for (int i = 0; i < 12; i++) { var c = train.transform.Find("Car" + i); if (c == null) break; list.Add(c); }
            cars = list.ToArray();
            int side = St != null ? St.PlatformSide(track) : RailLayout.PlatformSide(track);
            string s = side > 0 ? "L" : "R";
            int nd = RailLayout.DoorX.Length;
            insides = new Collider[cars.Length]; leavesA = new Transform[cars.Length][]; leavesB = new Transform[cars.Length][];
            baseA = new Vector3[cars.Length][]; baseB = new Vector3[cars.Length][]; blocks = new Collider[cars.Length][];
            var lampList = new List<Renderer>(); var head = new List<bool>(); var pos = new List<bool>();
            for (int c = 0; c < cars.Length; c++)
            {
                var ins = cars[c].Find("Inside"); insides[c] = ins != null ? ins.GetComponent<Collider>() : null;
                leavesA[c] = new Transform[nd]; leavesB[c] = new Transform[nd]; baseA[c] = new Vector3[nd]; baseB[c] = new Vector3[nd]; blocks[c] = new Collider[nd];
                for (int i = 0; i < nd; i++)
                {
                    leavesA[c][i] = cars[c].Find("Doors/" + s + i + "a"); leavesB[c][i] = cars[c].Find("Doors/" + s + i + "b");
                    if (leavesA[c][i] != null) baseA[c][i] = leavesA[c][i].localPosition;
                    if (leavesB[c][i] != null) baseB[c][i] = leavesB[c][i].localPosition;
                    var b = cars[c].Find("Doors/" + s + i + "Block"); blocks[c][i] = b != null ? b.GetComponent<Collider>() : null;
                }
                var lp = cars[c].Find("Lamps");
                if (lp != null)
                    foreach (Transform t in lp)
                    {
                        var r = t.GetComponent<Renderer>(); if (r == null) continue;
                        lampList.Add(r); head.Add(t.name.StartsWith("Head", StringComparison.Ordinal)); pos.Add(t.name.EndsWith("P", StringComparison.Ordinal));
                    }
            }
            lamps = lampList.ToArray(); lampHead = head.ToArray(); lampPos = pos.ToArray();
            volumes = train.GetComponentsInChildren<LightProbeProxyVolume>(true); var sp = new List<Renderer>();
            foreach (var c in cars) { var t = c.Find("Spill"); var r = t != null ? t.GetComponent<Renderer>() : null; if (r != null) sp.Add(r); }
            spill = sp.ToArray();
            var snd = RailSounds.I;
            if (snd != null) { roll = snd.Loop("cabin_roll", transform, RailGroup.Positional, 6f); motor = snd.Loop("cabin_motor", transform, RailGroup.Positional, 5f); }
            var al = FindFirstObjectByType<AudioListener>(); listener = al != null ? al.transform : null;
            train.SetActive(false);
            SetEdge(false);
        }

        void CollectStops()
        {
            stops.Clear();
            var st = St; if (st == null) return;
            var tt = st.Timetable; if (tt == null) return;
            for (int i = 0; i < tt.Runs.Count; i++)
            {
                var e = tt.Runs[i];
                if (st.TrackOfRun(e) != track) continue;
                var s = tt.At(i, st.stationId);
                if (!s.valid) continue;
                stops.Add(new StopRef { run = i, arr = s.arr, dep = s.dep, dir = e.dir, consist = e.consist, type = e.type, dest = e.dest });
            }
            stops.Sort((a, b) => a.arr.CompareTo(b.arr));
        }

        void Start() { Init(); }

        // ------------------------------------------------------------------ ride API
        /// <summary>Is the player inside a car of this train? localPos / localYaw relative to that car.</summary>
        public bool PlayerAboard(out int car, out Vector3 localPos, out float localYaw)
        {
            car = -1; localPos = Vector3.zero; localYaw = 0f;
            var p = InteractionUtil.Player();
            if (p == null || !Visible || insides == null) return false;
            Vector3 q = p.transform.position + Vector3.up * 0.9f;
            for (int c = 0; c < cars.Length; c++)
            {
                if (cars[c] == null || !cars[c].gameObject.activeSelf || insides[c] == null) continue;
                if (!insides[c].bounds.Contains(q)) continue;
                car = c; localPos = cars[c].InverseTransformPoint(p.transform.position);
                localYaw = Mathf.DeltaAngle(cars[c].eulerAngles.y, p.Yaw);
                return true;
            }
            return false;
        }
        public Transform Car(int i) { return i >= 0 && i < cars.Length ? cars[i] : null; }

        /// <summary>Shows timetable run `run` already braking so that it stops in `secondsToStop` (the destination half of a ride).</summary>
        public bool ArriveWithPlayer(int run, float secondsToStop)
        {
            Init();
            int k = -1;
            for (int i = 0; i < stops.Count; i++) if (stops[i].run == run) { k = i; break; }
            if (k < 0) { Debug.LogWarning("PlatformTrain track " + track + ": run " + run + " does not stop here"); return false; }
            if (!timeInit) { tLocal = RailStation.Now; timeInit = true; }
            forced = k; forcedDelay = tLocal + secondsToStop - stops[k].arr;
            Select(true);
            Step(0f);
            return cur == k;
        }

        /// <summary>Paused trains hold still (their timetable slips by the pause).</summary>
        public void SetPaused(bool value) { paused = value; }

        // ------------------------------------------------------------------ per frame
        void Update() { Init(); Step(Time.deltaTime); }

        void Step(float dt)
        {
            double now = RailStation.Now;
            if (!timeInit) { tLocal = now; timeInit = true; wasJump = true; }
            double diff = now - tLocal;
            // the 04:00 wrap of service time: the smoothed clock goes over with it, else no train of the new day would ever be due (R3F-5). Everything
            // that is counted from it moves as well, so a train that stands here then stays as it is.
            double wrap = diff > Day * 0.5 ? Day : diff < -Day * 0.5 ? -Day : 0.0;
            if (wrap != 0.0) { tLocal += wrap; delay += wrap; forcedDelay += wrap; diff -= wrap; }
            if (Math.Abs(diff) > 1.0) { tLocal = now; wasJump = Math.Abs(diff) > 5.0; }
            else { tLocal += dt; tLocal += (diff - dt) * (1.0 - Math.Exp(-dt / 0.5)); }   // diff is wrapped (review R1 code #13)
            if (paused && cur >= 0) AddDelay(dt);

            Select(wasJump);
            Announcements();
            if (cur < 0) { State = Phase.None; speed = 0f; Loops(0f, 0f, float.MaxValue); prevTe = double.NaN; wasJump = false; return; }

            var s = stops[cur];
            double te = Te;
            int sign = s.dir == 0 ? 1 : -1;
            float x, v, a;
            Kinematics(te, s.arr, s.dep, out x, out v, out a);
            xc = sign * x; speed = v;
            train.transform.localPosition = new Vector3(xc, RailLayout.RailTopY, St != null ? St.TrackZ(track) : RailLayout.TrackZ(track));
            State = te < s.arr ? Phase.Approaching : te < s.dep ? Phase.Stopped : Phase.Leaving;
            RefillLight();

            // door schedule and its sounds
            double openAt = s.arr + openAfter, closeAt = s.dep - closeBefore, melodyAt = s.dep - melodyBefore;
            bool jump = wasJump || double.IsNaN(prevTe);
            if (!jump)
            {
                if (Crossed(s.arr)) RailHooks.RaiseTrainArrived(St != null ? St.stationId : "", track, s.run);
                if (Crossed(openAt)) { DoorSound("door_open"); DoorSound("door_chime"); }
                if (Crossed(melodyAt) && s.dep - s.arr > melodyBefore + 4f) SpeakerSound("depart_melody", 0.6f);
                if (Crossed(closeAt))
                {
                    if (!reopened && PlayerInDoorway()) { reopened = true; AddDelay(4.0); te = Te; }
                    else
                    {
                        DoorSound("door_chime"); DoorSound("door_close");
                        if (announce && PlayerOnPlatforms()) Subtitle("ドアが閉まります。ご注意ください。", "The doors are closing. Please be careful.", 3.5f);
                    }
                }
                if (Crossed(s.dep))
                {
                    RailHooks.RaiseTrainDeparted(St != null ? St.stationId : "", track, s.run);
                    var h = Departing; if (h != null) h(this);
                }
                if (prevTe < s.arr - 2.0 && te >= s.arr - 2.0 && v > 0.5f) TrainSound("brake_squeal", 0.4f);
            }
            float want = te >= openAt && te < closeAt ? 1f : 0f;
            if (jump) door = want; else door = Mathf.MoveTowards(door, want, dt / Mathf.Max(0.1f, doorSeconds));
            ApplyDoors();

            // joints: two clacks per car length at speed (one per bogie pair), at the nearest car
            if (v > 2f) { clackT -= dt * v; if (clackT <= 0f) { clackT += RailLayout.CarLength * 0.5f; JointSound(Mathf.Clamp01(v / 15f) * 0.6f); } }
            Loops(v, a, jump ? float.MaxValue : dt);
            prevTe = te; wasJump = false;
        }

        void AddDelay(double sec) { delay += sec; if (cur >= 0 && cur == forced) forcedDelay += sec; }

        const double Day = 86400.0;
        bool Crossed(double at) { return prevTe < at && Te >= at; }

        /// <summary>Distance from the stop (m, >= 0), speed and acceleration magnitude for effective time te.</summary>
        static void Kinematics(double te, double arr, double dep, out float x, out float v, out float a)
        {
            float vmax = RailLayout.VMax, b = RailLayout.Brake, ac = RailLayout.Accel;
            if (te < arr)
            {
                double tau = arr - te, tb = vmax / b;
                if (tau <= tb) { x = (float)(0.5 * b * tau * tau); v = (float)(b * tau); a = b; }
                else { x = (float)(vmax * vmax / (2 * b) + vmax * (tau - tb)); v = vmax; a = 0f; }
                x = -x;                                    // before the stop: behind it (sign applied by the caller)
                return;
            }
            if (te < dep) { x = 0f; v = 0f; a = 0f; return; }
            double t = te - dep, ta = vmax / ac;
            if (t <= ta) { x = (float)(0.5 * ac * t * t); v = (float)(ac * t); a = ac; }
            else { x = (float)(vmax * vmax / (2 * ac) + vmax * (t - ta)); v = vmax; a = 0f; }
        }

        /// <summary>Seconds a train is visible before its stop / after leaving (InRange metres).</summary>
        static double ApproachSeconds() { float vmax = RailLayout.VMax, b = RailLayout.Brake; double db = vmax * vmax / (2 * b); return InRange <= db ? Math.Sqrt(2 * InRange / b) : vmax / b + (InRange - db) / vmax; }
        static double LeaveSeconds() { float vmax = RailLayout.VMax, a = RailLayout.Accel; double da = vmax * vmax / (2 * a); return InRange <= da ? Math.Sqrt(2 * InRange / a) : vmax / a + (InRange - da) / vmax; }

        void Select(bool jump)
        {
            double tin = ApproachSeconds(), tout = LeaveSeconds();
            int pick = -1; double pickDelay = 0;
            if (forced >= 0)
            {
                double te = tLocal - forcedDelay; var f = stops[forced];
                if (te >= f.arr - tin - 1 && te <= f.dep + tout) { pick = forced; pickDelay = forcedDelay; }
                else forced = -1;
            }
            if (pick < 0 && cur >= 0 && cur != forced)
            {
                double te = tLocal - delay; var c = stops[cur];
                if (!jump && te >= c.arr - tin && te <= c.dep + tout) { pick = cur; pickDelay = delay; }
            }
            if (pick < 0)
            {
                for (int i = 0; i < stops.Count; i++)
                {
                    var c = stops[i];
                    if (tLocal >= c.arr - tin && tLocal <= c.dep + tout) { pick = i; pickDelay = 0; break; }
                }
            }
            if (pick == cur) { if (pick >= 0 && pick == forced) delay = forcedDelay; return; }
            cur = pick; delay = pickDelay; reopened = false; prevTe = double.NaN;
            if (cur < 0) { if (train != null) train.SetActive(false); SetEdge(false); door = 0f; return; }
            Spawn(stops[cur]);
        }

        void Spawn(StopRef s)
        {
            if (train == null) return;
            train.SetActive(true);
            int n = s.consist == 1 ? 5 : 6;
            for (int c = 0; c < cars.Length; c++)
            {
                bool on = n == 6 || c != 4;
                cars[c].gameObject.SetActive(on);
                if (!on) continue;
                int slot = n == 6 ? c : (c < 4 ? c : 4);
                cars[c].localPosition = new Vector3(RailLayout.CarCenterX(slot, n), 0f, 0f);
            }
            int moving = s.dir == 0 ? 1 : -1;                 // head lamps at the end the train moves towards
            for (int i = 0; i < lamps.Length; i++) { bool front = (moving > 0) == lampPos[i]; lamps[i].enabled = lampHead[i] ? front : !front; }
            door = 0f; ApplyDoors(); clackT = 0f; litAt = float.MaxValue;
        }

        /// <summary>The volumes hold the light of the place where they were filled: again after every 0.3 m, at speed twenty times a second (128 points a car, no light, no shadow).</summary>
        void RefillLight()
        {
            if (Mathf.Abs(xc - litAt) <= Mathf.Max(0.3f, speed * 0.05f)) return; litAt = xc;
            foreach (var v in volumes) if (v != null && v.isActiveAndEnabled) v.Update();
        }

        /// <summary>Open doors (0..1) let more light out; beyond the ends of the platform there is no ground for it to lie on.</summary>
        void SpillLight(float open)
        {
            if (spill.Length == 0 || Mathf.Abs(open - spillDoor) < 0.004f) return; spillDoor = open;
            bool hi = St != null && St.IsHigashi; if (spillBlock == null) spillBlock = new MaterialPropertyBlock();
            spillBlock.SetFloat("_Door", open);
            spillBlock.SetVector("_Clip", hi ? new Vector4(RailLayout.Higashi.PlatformX0, RailLayout.Higashi.PlatformX1, 0f, 0f) : new Vector4(RailLayout.PlatformX0, RailLayout.PlatformX1, 0f, 0f));
            foreach (var r in spill) r.SetPropertyBlock(spillBlock);
        }

        void ApplyDoors()
        {
            if (leavesA == null) return;
            float k = InteractionUtil.EaseOut(door) * 0.5f + door * 0.5f;
            for (int c = 0; c < cars.Length; c++)
                for (int i = 0; i < leavesA[c].Length; i++)
                {
                    if (leavesA[c][i] != null) leavesA[c][i].localPosition = baseA[c][i] + new Vector3(-0.65f * k, 0f, 0f);
                    if (leavesB[c][i] != null) leavesB[c][i].localPosition = baseB[c][i] + new Vector3(0.65f * k, 0f, 0f);
                    if (blocks[c][i] != null) blocks[c][i].enabled = door < 0.6f;
                }
            SetEdge(door > 0.01f && cur >= 0);
            SpillLight(k);
        }

        bool edgeOpen = true;
        void SetEdge(bool open)
        {
            if (open == edgeOpen) return; edgeOpen = open;
            bool five = cur >= 0 && stops[cur].consist == 1;
            if (edgeFull != null) edgeFull.enabled = !open;
            if (gaps6 != null) gaps6.SetActive(open && !five);
            if (gaps5 != null) gaps5.SetActive(open && five);
        }

        bool PlayerInDoorway()
        {
            var p = InteractionUtil.Player(); if (p == null || cur < 0) return false;
            Vector3 q = p.transform.position;
            float side = St != null ? St.PlatformSide(track) : RailLayout.PlatformSide(track);
            float zSide = (St != null ? St.TrackZ(track) : RailLayout.TrackZ(track)) + side * RailLayout.CarWidth * 0.5f;
            if (Mathf.Abs(q.z - zSide) > 0.65f || q.y < RailLayout.PlatformTopY - 0.5f || q.y > RailLayout.PlatformTopY + 1.0f) return false;
            for (int c = 0; c < cars.Length; c++)
            {
                if (!cars[c].gameObject.activeSelf) continue;
                float cx = cars[c].position.x;
                for (int i = 0; i < RailLayout.DoorX.Length; i++) if (Mathf.Abs(q.x - (cx + RailLayout.DoorX[i])) < RailLayout.DoorWidth * 0.5f + 0.1f) return true;
            }
            return false;
        }

        static bool PlayerOnPlatforms()
        {
            var p = InteractionUtil.Player();
            return p != null && p.transform.position.y < RailLayout.ConcourseY - 2f;
        }

        // ------------------------------------------------------------------ announcements (approach)
        void Announcements()
        {
            if (!announce || stops.Count == 0) return;
            double now = tLocal;
            if (wasJump || nextAnnounce >= stops.Count || nextAnnounce < 0)
            {
                nextAnnounce = 0;
                while (nextAnnounce < stops.Count && AnnounceMissed(stops[nextAnnounce].arr, approachBefore, now)) nextAnnounce++;
                return;
            }
            var s = stops[nextAnnounce];
            if (now >= s.arr - approachBefore)
            {
                nextAnnounce++;
                if (AnnounceMissed(s.arr, approachBefore, now)) return;       // came too late (e.g. after a pause)
                LastAnnouncedRun = s.run;
                SpeakerSound("approach_chime", 0.6f);
                if (PlayerOnPlatforms())
                {
                    string ja = "まもなく、" + track + "番線に、" + RailNames.TypeAnnounceJa(s.type) + "、" + RailNames.DestJa(s.dest) + "行きが参ります。危ないですから黄色い線の内側までお下がりください。";
                    string en = "The " + RailNames.TypeEn(s.type).ToLowerInvariant() + " train for " + RailNames.DestEn(s.dest) + " will soon arrive at track " + track + ". Please stand behind the yellow line.";
                    Subtitle(ja, en, 7f);
                }
            }
        }

        /// <summary>Too late to announce a train: more than 5 s after its moment. The grace also counts after a jump of the clock: the bench
        /// skip lands on that very moment, and rounding decided whether anybody heard the announcement (finding 06-7).</summary>
        public static bool AnnounceMissed(double arr, double before, double now) { return now > arr - before + 5.0; }
        /// <summary>Timetable run of the last approach announcement of this track, -1 = none yet (smoke run).</summary>
        public int LastAnnouncedRun { get; private set; } = -1;

        static void Subtitle(string ja, string en, float seconds) { if (RailSubtitle.I != null) RailSubtitle.I.Show(ja, en, seconds); }

        // ------------------------------------------------------------------ sounds
        Vector3 NearestOnTrain()
        {
            Vector3 l = listener != null ? listener.position : Vector3.zero;
            float half = CarCount * RailLayout.CarLength * 0.5f;
            float x = Mathf.Clamp(l.x, xc - half, xc + half);
            return new Vector3(x, RailLayout.RailTopY + 1.2f, St != null ? St.TrackZ(track) : RailLayout.TrackZ(track));
        }
        readonly RailJoints joints = new RailJoints(417);
        void JointSound(float vol) { var h = joints.Next(); var s = RailSounds.I; if (s != null) s.PlayJoint(h, NearestOnTrain(), vol, 5f); }      // each clack another bogie: no gaps
        void TrainSound(string id, float vol) { var s = RailSounds.I; if (s != null) s.PlayAt(id, NearestOnTrain(), RailGroup.Positional, vol, 5f); }
        void DoorSound(string id)
        {
            var s = RailSounds.I; if (s == null || cur < 0) return;
            Vector3 l = listener != null ? listener.position : Vector3.zero;
            // the nearest door on the platform side
            float side = St != null ? St.PlatformSide(track) : RailLayout.PlatformSide(track);
            float z = (St != null ? St.TrackZ(track) : RailLayout.TrackZ(track)) + side * RailLayout.CarWidth * 0.5f;
            float bx = 0f, bd = float.MaxValue;
            for (int c = 0; c < cars.Length; c++)
            {
                if (!cars[c].gameObject.activeSelf) continue;
                for (int i = 0; i < RailLayout.DoorX.Length; i++) { float dx = cars[c].position.x + RailLayout.DoorX[i]; float d = Mathf.Abs(dx - l.x); if (d < bd) { bd = d; bx = dx; } }
            }
            s.PlayAt(id, new Vector3(bx, RailLayout.CarFloorY + 1.8f, z), RailGroup.Positional, 0.7f, 2f);
        }
        void SpeakerSound(string id, float vol)
        {
            var s = RailSounds.I; if (s == null) return;
            Vector3 l = listener != null ? listener.position : Vector3.zero;
            Transform best = null; float bd = float.MaxValue;
            for (int i = 0; i < speakers.Length; i++) { if (speakers[i] == null) continue; float d = (speakers[i].position - l).sqrMagnitude; if (d < bd) { bd = d; best = speakers[i]; } }
            s.PlayAt(id, best != null ? best.position : transform.position, RailGroup.Positional, vol, 5f);
        }
        const float MotorFade = 1.5f;                              // 1/s: the motor fades in a third of a second when the train starts or stops (11-11)
        void Loops(float v, float a, float dt)
        {
            if (roll == null && motor == null) return;
            Vector3 p = NearestOnTrain();
            float on = Visible ? 1f : 0f;
            if (roll != null) { roll.transform.position = p; roll.volume = on * Mathf.Clamp01(v / 18f) * 0.9f * RailSounds.I.GainOf("cabin_roll"); roll.pitch = 0.8f + Mathf.Clamp01(v / 22f) * 0.4f; }
            if (motor != null) { motor.transform.position = p; motor.volume = Mathf.MoveTowards(motor.volume, on * (a > 0.01f && v > 0.3f ? 0.6f : 0.12f * Mathf.Clamp01(v / 5f)) * RailSounds.I.GainOf("cabin_motor"), MotorFade * dt); motor.pitch = 0.3f + Mathf.Clamp01(v / 22f) * 1.3f; }
        }
    }
}
