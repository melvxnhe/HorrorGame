// CarRideDirector.cs  -  runs a car lift (Design/CarRides/BUILD_PROMPT.md 6.5; DECISIONS CR-2..CR-9). One per game scene, under
// GameRuntime/Car (GameAssembler.Car). A ride from Assets/Game/Content/rides.json (placeholders, disabled; the dev console starts them):
//   request   IwTrafficSystem.RequestRide: a ride body (kei tall with a cabin) spawns out of view and drives to the pick-up;
//   pick-up   it pulls to the kerb with hazards and waits (held); "Get in" on the outside door handle;
//   boarding  fade (§8.1 grammar: 1 s out, 0.5 s hold with the door sounds, 1 s in), the player sits in the front passenger seat
//             (CarPassenger), outside the traffic sim; "Buckle up" on the belt; the car leaves 1 s after the click (CR-4);
//   riding    the route through real traffic; beats by route metre (events only, no content); a navi chime before a level crossing
//             and near the drop-off (no voice, CR-6); window, radio, glove box, sun visor work; the phone works (seat rule);
//   arrival   at a stop the car pulls to the kerb, hazards on; "Get out" (only while it stands); fade, the player is put down on the
//             kerb side (then behind, then the far side; capsule check), the ride's done flag is set, autosave, the car drives on;
//   skip      a ride finished before: hold Use 1.5 s while riding skips to the last stop in a fade (CR-7);
//   stuck     no progress for 20 s (60 s in a queue): fade, the car is put at its next stop (CR-9).
// Story hooks: Beat(rideId, beatId) and Changed(rideId, what). No story content here. No per-frame allocation.
using System;
using System.Collections;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public enum CarRidePhase { Idle = 0, Approaching = 1, WaitingAtPickup = 2, Boarding = 3, Buckling = 4, Departing = 5, Riding = 6, AtStop = 7, Alighting = 8 }

    [DisallowMultipleComponent]
    public sealed class CarRideDirector : MonoBehaviour
    {
        public static CarRideDirector Current { get; private set; }

        [Header("Wiring (GameAssembler.Car)")]
        [Tooltip("Assets/Game/Content/rides.json")] public TextAsset ridesJson;
        public CarCabinAudio cabinAudio;

        [Header("Timing (§8.1 fade grammar, CR-3 / CR-4 / CR-7)")]
        public float fadeOutSeconds = 1f, holdSeconds = 0.5f, fadeInSeconds = 1f;
        [Tooltip("Shortest wait at a real stop before the last one, so the player can get out (review CR-R1 #4).")] public float minStopDwell = 4f;
        public float departAfterBelt = 1f, skipHoldSeconds = 1.5f;
        [Tooltip("A car waiting at the pick-up drives off after this many seconds without the player (it blocks its lane meanwhile).")] public float pickupTimeout = 180f;
        float pickupT;
        [Tooltip("Navi chime this many route metres before a level crossing and before the last stop (CR-6).")]
        public float chimeCrossing = 40f, chimeArrival = 80f;
        [Tooltip("Seconds the window motor takes for a full travel.")] public float windowSeconds = 2.5f;

        /// <summary>A beat of the current ride passed (ride id, beat id): story hook, nothing listens by default.</summary>
        public static event Action<string, string> Beat;
        /// <summary>Ride state changes for the story and tests: requested, at_pickup, boarded, buckled, departed, stop:&lt;id&gt;, alighted,
        /// skipped, stuck, ended, failed.</summary>
        public static event Action<string, string> Changed;

        CarRideContent content;
        CarRideDef def;
        IwRide ride;
        IwSeatAnchor seat;
        CarPassenger passenger;
        FtfScreenFade fade;
        CarRidePhase phase;
        float window, windowTarget, visor, visorTarget, glove, gloveTarget, door;
        bool radioOn, finishedBefore, chimedArrival, busy;
        float beltT = -1f, skipT;
        int beatIdx, crossIdx, crossCount;
        readonly float[] crossAt = new float[8];
        string lastStopId = "";
        bool controlsAdded;

        public CarRidePhase Phase { get { return phase; } }
        public IwRide Ride { get { return ride; } }
        public CarRideDef Def { get { return def; } }
        public CarRideContent Content { get { EnsureContent(); return content; } }
        public bool WindowOpen { get { return windowTarget > 0.5f; } }
        public bool RadioOn { get { return radioOn; } }
        public bool Seated { get { return passenger != null && passenger.Active; } }

        void Awake()
        {
            Current = this;
            EnsureContent();
            fade = gameObject.AddComponent<FtfScreenFade>();
            if (cabinAudio == null) cabinAudio = GetComponent<CarCabinAudio>();
        }

        void OnDestroy() { if (Current == this) Current = null; }
        void OnEnable() { CarPassenger.ForcedOut += OnForcedOut; }
        void OnDisable() { CarPassenger.ForcedOut -= OnForcedOut; }

        void Start() { AddControls(); }

        void EnsureContent() { if (content == null) content = CarRideContent.Load(ridesJson != null ? ridesJson.text : null); }

        /// <summary>Puts a CarCabinControl on every hotspot of the pre-warmed ride bodies (once; the bodies are built by the Iwatsuki side).</summary>
        public int AddControls()
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null || controlsAdded) return 0;
            controlsAdded = true;
            int n = 0;
            foreach (var cab in sys.GetComponentsInChildren<IwCabin>(true)) n += AddControls(cab);
            return n;
        }

        /// <summary>Adds the cabin controls to one body (public for the tests). Returns how many hotspots got one.</summary>
        public static int AddControls(IwCabin cab)
        {
            int n = 0;
            var all = cab.GetComponentsInChildren<Transform>(true);
            for (int k = 0; k < CarCabinControl.HotspotNames.Length; k++)
                for (int i = 0; i < all.Length; i++)
                {
                    if (all[i].name != CarCabinControl.HotspotNames[k]) continue;
                    var c = all[i].GetComponent<CarCabinControl>();
                    if (c == null) c = all[i].gameObject.AddComponent<CarCabinControl>();
                    c.kind = (CarControlKind)k; c.cabin = cab;
                    n++;
                }
            return n;
        }

        CarPassenger Passenger()
        {
            if (passenger == null && GameRoot.I != null && GameRoot.I.Player != null) passenger = GameRoot.I.Player.GetComponent<CarPassenger>();
            return passenger;
        }

        void Say(string what) { var h = Changed; if (h != null) h(def != null ? def.id : "", what); }

        // ================================================================== starting a ride

        /// <summary>Starts ride `id` from rides.json. force: also a disabled one (dev console). Returns null when it started, else why not.</summary>
        public string StartRide(string id, bool force)
        {
            EnsureContent();
            var d = content.Ride(id);
            if (d == null) return "no ride " + id;
            if (!d.enabled && !force) return "ride " + id + " is disabled";
            return StartRide(d);
        }

        public string StartRide(CarRideDef d)
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null) return "no traffic system in this scene";
            if (ride != null || busy) return "a ride is already running";
            var p = Passenger(); var gp = p != null ? p.player : null;
            if (gp != null && gp.OnBike) return "on the bike";
            if (d.stops == null || d.stops.Length == 0) return "ride has no stops";
            if (d.stops.Length + 1 > IwTrafficSim.MaxStops) return "ride has more than " + (IwTrafficSim.MaxStops - 1) + " stops";
            if (d.stops[d.stops.Length - 1].exit) return "the last stop of a ride must be a real stop, not an exit mark";
            var body = FindBody(sys, d.body);
            if (body == null) return "no ride body named '" + d.body + "' in the traffic system";
            AddControls();
            var req = new IwRideRequest { type = d.VType, id = d.id, cabinListener = false };
            req.bodyPrefab = body;
            var stops = new IwRideStopDef[1 + d.stops.Length];
            stops[0] = new IwRideStopDef { point = new Vector3(d.pickup.x, 0f, d.pickup.z), kerb = true, dwell = 0f, hold = true, id = string.IsNullOrEmpty(d.pickup.id) ? "pickup" : d.pickup.id };
            for (int i = 0; i < d.stops.Length; i++)
            {
                var s = d.stops[i];
                // a real stop before the last one stays long enough to get out (review CR-R1 #4); the last one waits for the player anyway
                float dwell = !s.exit && i < d.stops.Length - 1 ? Mathf.Max(s.dwell, minStopDwell) : s.dwell;
                stops[i + 1] = new IwRideStopDef { point = new Vector3(s.x, 0f, s.z), kerb = s.kerb, dwell = dwell, hold = false, exit = s.exit, id = s.id };
            }
            req.stops = stops;
            var r = sys.RequestRide(req);
            if (r == null) { Say("failed"); return "the traffic system could not start the ride (no route or no free place)"; }
            var st = r.Cabin != null ? r.Cabin.Seat(string.IsNullOrEmpty(d.seat) ? "front_left" : d.seat) : null;
            if (st == null) { r.End(); Say("failed"); return "the ride body has no seat '" + (string.IsNullOrEmpty(d.seat) ? "front_left" : d.seat) + "'"; }
            def = d; ride = r; seat = st;
            r.StopReached += OnStopReached; r.StopLeft += OnStopLeft; r.ExitPassed += OnExit; r.Ended += OnEnded; r.StuckChanged += OnStuck;
            phase = CarRidePhase.Approaching;
            finishedBefore = GameState.Flag(DoneFlag(d.id)) > 0;
            window = windowTarget = 0f; visor = visorTarget = 0f; glove = gloveTarget = 0f; door = 0f; radioOn = d.radio; beltT = -1f; skipT = 0f;
            beatIdx = 0; chimedArrival = false; lastStopId = "";
            FindCrossings();
            if (r.Cabin != null) r.Cabin.Pose(0f, 0f, 0f, 0f);
            Say("requested");
            return null;
        }

        static GameObject FindBody(IwTrafficSystem sys, string name)
        {
            if (string.IsNullOrEmpty(name) || sys.rideBodyPrefabs == null) return null;
            for (int i = 0; i < sys.rideBodyPrefabs.Length; i++) if (sys.rideBodyPrefabs[i] != null && sys.rideBodyPrefabs[i].name == name) return sys.rideBodyPrefabs[i];
            return null;
        }

        public static string DoneFlag(string rideId) { return "ride_done_" + rideId; }

        /// <summary>A lift from the lane next to the player to the nearest lot at least 120 m away (dev console `ride here`).</summary>
        public string StartHere()
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.graph == null) return "no traffic system in this scene";
            var pl = GameRoot.I != null ? GameRoot.I.Player : null;
            Vector3 at = pl != null ? pl.transform.position : Vector3.zero;
            var g = sys.graph;
            int bestP = -1; float bestD = float.MaxValue;
            for (int i = 0; i < g.portals.Length; i++)
            {
                if (g.portals[i].kind != TlPortalKind.Lot) continue;
                int h = 0; Vector3 pos, dir;
                g.Eval(g.portals[i].seg, g.portals[i].s, ref h, out pos, out dir);
                float d = Vector3.Distance(new Vector3(pos.x, 0f, pos.z), new Vector3(at.x, 0f, at.z));
                if (d >= 120f && d < bestD) { bestD = d; bestP = i; }
            }
            if (bestP < 0) return "no lot 120 m or more away";
            int hh = 0; Vector3 lp, ld;
            g.Eval(g.portals[bestP].seg, g.portals[bestP].s, ref hh, out lp, out ld);
            var d0 = new CarRideDef { id = "dev_here", enabled = true, label = "dev lift", pickup = new CarRidePoint { x = at.x, z = at.z, id = "pickup" },
                stops = new[] { new CarRidePoint { x = lp.x, z = lp.z, kerb = true, id = g.portals[bestP].lot } } };
            return StartRide(d0);
        }

        void FindCrossings()
        {
            crossCount = 0; crossIdx = 0;
            var f = ride != null ? ride.Veh : null;
            var sys = IwTrafficSystem.Current;
            if (f == null || sys == null) return;
            for (int i = 0; i < f.routeLen && crossCount < crossAt.Length; i++)
            {
                var sg = sys.graph.segs[f.route[i]];
                for (int j = 0; j < sg.stops.Length && crossCount < crossAt.Length; j++)
                    if (sg.stops[j].kind == TlStopKind.Rail) crossAt[crossCount++] = f.routeCum[i] + sg.stops[j].s - f.routeStartS;
            }
        }

        // ================================================================== ride events

        void OnStopReached(IwRide r, int i)
        {
            if (r != ride) return;
            var st = r.Request.stops[i];
            lastStopId = st.id ?? "";
            if (i == 0 && !Seated) { phase = CarRidePhase.WaitingAtPickup; Say("at_pickup"); return; }
            if (Seated) { phase = CarRidePhase.AtStop; Say("stop:" + lastStopId); }
        }

        void OnStopLeft(IwRide r, int i)
        {
            if (r != ride) return;
            if (Seated && (phase == CarRidePhase.AtStop || phase == CarRidePhase.Departing)) phase = CarRidePhase.Riding;
            if (i == 0) Say("departed");
        }

        void OnExit(IwRide r, int i) { if (r == ride) Say("exit:" + (r.Request.stops[i].id ?? "")); }

        void OnStuck(IwRide r)
        {
            if (r != ride || !r.Stuck || busy) return;
            Say("stuck");
            int next = Mathf.Clamp(r.CurrentStop, 0, r.Request.stops.Length - 1);
            // not seated yet (the car is still on its way to the pick-up): move it without a fade or a mode change (review CR-R1 #1)
            if (!Seated) { r.SkipToStop(next); Say("unstuck"); return; }
            StartCoroutine(SkipRoutine(next, false));
        }

        void OnEnded(IwRide r)
        {
            if (r != ride) return;
            Unhook();
            if (Seated && passenger != null)
            {
                // the vehicle went away under the player (should not happen): put them down beside where it was
                var p = passenger.player.transform.position;
                passenger.Alight(p, passenger.player.Yaw);
            }
            Clear();
            Say("ended");
        }

        void OnForcedOut(CarPassenger p)
        {
            if (ride == null) return;
            var r = ride;
            Unhook(); Clear();
            r.End();
            Say("ended");
        }

        void Unhook()
        {
            if (ride == null) return;
            ride.StopReached -= OnStopReached; ride.StopLeft -= OnStopLeft; ride.ExitPassed -= OnExit; ride.Ended -= OnEnded; ride.StuckChanged -= OnStuck;
        }

        void Clear()
        {
            var ip = passenger != null ? passenger.interactor : null;
            if (ip != null) ip.SetRidePrompt(null, false);
            ride = null; seat = null; phase = CarRidePhase.Idle; beltT = -1f; skipT = 0f;
            var r = GameRoot.I; if (r != null) r.CarTransition = false;
            if (cabinAudio != null) cabinAudio.Stop();
        }

        /// <summary>Ends the current ride now (dev console `ride end`): the player is put down at the best exit if seated.</summary>
        public void EndNow()
        {
            if (ride == null) return;
            StopAllCoroutines(); busy = false;
            if (fade != null) fade.Alpha = 0f;
            var r = ride;
            if (Seated) PutDown();
            BeginScripted(false);
            Unhook(); Clear();
            r.End();
            Say("ended");
        }

        // ================================================================== interaction

        /// <summary>May this control be used now?</summary>
        public bool Allows(CarCabinControl c)
        {
            if (ride == null || busy || c == null || c.cabin == null || ride.Cabin != c.cabin) return false;
            switch (c.kind)
            {
                case CarControlKind.DoorOutside: return phase == CarRidePhase.WaitingAtPickup && !Seated && ride.AtStop && seat != null;
                case CarControlKind.DoorInside: return Seated && ride.AtStop && phase == CarRidePhase.AtStop;
                case CarControlKind.Belt: return Seated && phase == CarRidePhase.Buckling;
                default: return Seated;
            }
        }

        public void Use(CarCabinControl c)
        {
            switch (c.kind)
            {
                case CarControlKind.DoorOutside: StartCoroutine(BoardRoutine()); break;
                case CarControlKind.DoorInside: StartCoroutine(AlightRoutine()); break;
                case CarControlKind.Belt:
                    phase = CarRidePhase.Departing; beltT = 0f;
                    if (cabinAudio != null) cabinAudio.Shot(CarSound.BeltClick, c.transform.position);
                    Say("buckled");
                    break;
                case CarControlKind.Window:
                    windowTarget = windowTarget > 0.5f ? 0f : 1f;
                    break;
                case CarControlKind.Radio:
                    radioOn = !radioOn;
                    if (cabinAudio != null) cabinAudio.Shot(CarSound.RadioClick, c.transform.position);
                    break;
                case CarControlKind.GloveBox:
                    gloveTarget = gloveTarget > 0.5f ? 0f : 1f;
                    if (cabinAudio != null) cabinAudio.Shot(CarSound.GloveBox, c.transform.position);
                    break;
                case CarControlKind.Visor:
                    visorTarget = visorTarget > 0.5f ? 0f : 1f;
                    if (cabinAudio != null) cabinAudio.Shot(CarSound.Visor, c.transform.position);
                    break;
            }
        }

        IEnumerator FadeTo(float target, float seconds)
        {
            float a0 = fade.Alpha;
            for (float t = 0f; t < seconds; t += Mathf.Min(Time.unscaledDeltaTime, 0.1f)) { fade.Alpha = Mathf.Lerp(a0, target, t / seconds); yield return null; }
            fade.Alpha = target;
        }

        /// <summary>Scripted mode for a fade; gives back only what it took (review CR-R1 #1: never ends someone else's Scripted mode,
        /// e.g. the death card or the save ritual).</summary>
        void BeginScripted(bool on)
        {
            var root = GameRoot.I;
            if (root == null) return;
            root.CarTransition = on;
            if (on)
            {
                if (root.PhoneMode != PhoneState.Down) root.SetPhone(PhoneState.Down);
                if (root.Mode == GameMode.Playing) { root.SetMode(GameMode.Scripted); tookScripted = true; }
            }
            else
            {
                if (tookScripted && root.Mode == GameMode.Scripted) root.SetMode(GameMode.Playing);
                tookScripted = false;
            }
        }
        bool tookScripted;

        IEnumerator BoardRoutine()
        {
            busy = true;
            BeginScripted(true);
            yield return FadeTo(1f, fadeOutSeconds);
            var p = Passenger();
            Vector3 doorAt = seat != null ? seat.transform.position : transform.position;
            if (cabinAudio != null) cabinAudio.Shot(CarSound.DoorOpen, doorAt);
            door = 1f; PoseCabin();
            yield return WaitUnscaled(holdSeconds * 0.5f);
            bool ok = ride != null && p != null && p.Board(ride, seat);
            if (cabinAudio != null) cabinAudio.Shot(CarSound.DoorClose, doorAt);
            door = 0f; PoseCabin();
            yield return WaitUnscaled(holdSeconds * 0.5f);
            if (ok) { phase = CarRidePhase.Buckling; if (cabinAudio != null) cabinAudio.Begin(ride, this); }
            BeginScripted(false);
            yield return FadeTo(0f, fadeInSeconds);
            busy = false;
            Say(ok ? "boarded" : "failed");
        }

        IEnumerator AlightRoutine()
        {
            busy = true;
            if (ride != null) ride.Hold();
            BeginScripted(true);
            yield return FadeTo(1f, fadeOutSeconds);
            Vector3 doorAt = seat != null ? seat.transform.position : transform.position;
            if (cabinAudio != null) cabinAudio.Shot(CarSound.BeltRelease, doorAt);
            if (cabinAudio != null) cabinAudio.Shot(CarSound.DoorOpen, doorAt);
            door = 1f; PoseCabin();
            yield return WaitUnscaled(holdSeconds * 0.5f);
            PutDown();
            if (cabinAudio != null) { cabinAudio.Stop(); cabinAudio.Shot(CarSound.DoorClose, doorAt); }
            door = 0f; PoseCabin();
            yield return WaitUnscaled(holdSeconds * 0.5f);
            var r = ride; var d = def;
            if (d != null && d.id != "dev_here") GameState.SetFlag(DoneFlag(d.id), 1);
            Unhook(); Clear();
            BeginScripted(false);
            if (r != null) { r.Release(); r.End(); }
            yield return FadeTo(0f, fadeInSeconds);
            busy = false;
            def = d; Say("alighted");
            var saves = GameRoot.I != null ? GameRoot.I.Saves as SaveSystem : null;
            if (saves != null) saves.RequestAutosave(string.IsNullOrEmpty(lastStopId) ? "Drop-off" : lastStopId);
        }

        IEnumerator SkipRoutine(int stop, bool byPlayer)
        {
            if (ride == null) yield break;
            busy = true;
            BeginScripted(true);
            yield return FadeTo(1f, fadeOutSeconds);
            if (ride != null) ride.SkipToStop(stop);
            yield return WaitUnscaled(holdSeconds);
            BeginScripted(false);
            yield return FadeTo(0f, fadeInSeconds);
            busy = false;
            Say(byPlayer ? "skipped" : "unstuck");
        }

        static IEnumerator WaitUnscaled(float s) { for (float t = 0f; t < s; t += Mathf.Min(Time.unscaledDeltaTime, 0.1f)) yield return null; }

        /// <summary>Puts the seated player down at the best free exit: seat side, behind, far side, in front (capsule check, ground ray).</summary>
        void PutDown()
        {
            var p = Passenger();
            if (p == null || !p.Active) return;
            var car = ride != null && ride.Rig != null ? ride.Rig.transform : null;
            Vector3 feet = p.player.transform.position; float yaw = p.player.Yaw;
            if (car != null && seat != null)
            {
                int n = CarMath.ExitCandidates(seat.exitLocal, ride.Rig.length, exits);
                bool found = false;
                for (int i = 0; i < n && !found; i++)
                {
                    var w = car.TransformPoint(exits[i]);
                    var g = Ground(w);
                    if (Free(g, car, p.transform)) { feet = g; found = true; }
                }
                if (!found) feet = Ground(car.TransformPoint(exits[0]));
                yaw = car.eulerAngles.y;
            }
            p.Alight(feet, yaw);
        }
        readonly Vector3[] exits = new Vector3[4];
        static readonly Collider[] overlap = new Collider[16];
        static readonly RaycastHit[] downHits = new RaycastHit[8];

        static Vector3 Ground(Vector3 w)
        {
            int veh = LayerMask.NameToLayer("Vehicle");
            int mask = ~((1 << 2) | (veh >= 0 ? 1 << veh : 0));
            int n = Physics.RaycastNonAlloc(w + Vector3.up * 1.5f, Vector3.down, downHits, 4f, mask, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue; Vector3 at = w;
            for (int i = 0; i < n; i++) if (downHits[i].distance < best) { best = downHits[i].distance; at = downHits[i].point; }
            return at;
        }

        static bool Free(Vector3 feet, Transform car, Transform self)
        {
            const float r = 0.3f;
            int n = Physics.OverlapCapsuleNonAlloc(feet + Vector3.up * (r + 0.05f), feet + Vector3.up * (1.8f - r), r, overlap, ~(1 << 2), QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = overlap[i];
                if (c.transform.IsChildOf(car) || c.transform.IsChildOf(self)) continue;
                return false;
            }
            return true;
        }

        // ================================================================== frame

        void Update()
        {
            if (ride == null) return;
            float dt = Time.deltaTime;
            // a car held at the pick-up blocks its lane: after pickupTimeout s without the player it drives off (review CR-R1 #3)
            if (phase == CarRidePhase.WaitingAtPickup && !busy)
            {
                pickupT += dt;
                if (pickupT >= pickupTimeout) { var r = ride; Unhook(); Clear(); r.Release(); r.End(); Say("gave_up"); return; }
            }
            else pickupT = 0f;
            // belt: the car leaves departAfterBelt s after the click (CR-4)
            if (phase == CarRidePhase.Departing && beltT >= 0f)
            {
                beltT += dt;
                if (beltT >= departAfterBelt) { beltT = -1f; ride.Release(); phase = CarRidePhase.Riding; }
            }
            // moving parts
            float wStep = dt / Mathf.Max(0.1f, windowSeconds);
            float wPrev = window;
            window = Mathf.MoveTowards(window, windowTarget, wStep);
            visor = Mathf.MoveTowards(visor, visorTarget, dt * 4f);
            glove = Mathf.MoveTowards(glove, gloveTarget, dt * 3f);
            if (cabinAudio != null) cabinAudio.WindowMotor(window != wPrev);
            PoseCabin();
            if (!Seated) return;
            var cab = ride.Cabin;
            var sys = IwTrafficSystem.Current;
            if (cab != null && sys != null && ride.Veh != null && ride.Veh.active) cab.SetDash(sys.LampsOn(ride.Veh, IwTownClock.MinuteOfDay));
            float m = ride.RouteMetres;
            // beats by route metre (story hooks only)
            while (def != null && beatIdx < def.beats.Length && m >= def.beats[beatIdx].metres)
            {
                var h = Beat; var id = def.beats[beatIdx].id; beatIdx++;
                if (h != null) h(def.id, id);
            }
            // navi chime (CR-6): before a level crossing, and once near the last stop
            while (crossIdx < crossCount && m >= crossAt[crossIdx] - chimeCrossing)
            {
                if (m < crossAt[crossIdx] && cabinAudio != null) cabinAudio.Shot(CarSound.NaviChime, cabinAudio.transform.position);
                crossIdx++;
            }
            if (!chimedArrival && ride.RouteLength - m < chimeArrival && ride.RouteLength > chimeArrival * 1.5f && phase == CarRidePhase.Riding)
            {
                chimedArrival = true;
                if (cabinAudio != null) cabinAudio.Shot(CarSound.NaviChime, cabinAudio.transform.position);
            }
            // skip (CR-7): hold Use 1.5 s with nothing targeted, on a ride finished before
            var ip = passenger != null ? passenger.interactor : null;
            bool canSkip = finishedBefore && phase == CarRidePhase.Riding && !busy && ride.Request.stops.Length > 1;
            if (ip != null) ip.SetRidePrompt(canSkip ? SkipText : null, true);
            if (canSkip && ip != null && ip.Current == null && GameInput.Interact != null && GameInput.Interact.IsPressed() && (GameRoot.I == null || GameRoot.I.InteractAllowed))
            {
                skipT += dt;
                if (skipT >= skipHoldSeconds) { skipT = 0f; StartCoroutine(SkipRoutine(ride.Request.stops.Length - 1, true)); }
            }
            else skipT = 0f;
        }
        const string SkipText = "Hold to skip the ride";

        void PoseCabin() { if (ride != null && ride.Cabin != null) ride.Cabin.Pose(window, visor, glove, door); }

        /// <summary>Skips the running ride to its last stop in a fade (dev console `ride skip`). Null when it started, else why not.</summary>
        public string SkipToLast()
        {
            if (ride == null) return "no ride running";
            if (busy) return "busy (a fade is running)";
            StartCoroutine(SkipRoutine(ride.Request.stops.Length - 1, true));
            return null;
        }

        /// <summary>Skip progress 0..1 (tests, HUD).</summary>
        public float SkipProgress { get { return Mathf.Clamp01(skipT / Mathf.Max(0.01f, skipHoldSeconds)); } }

        /// <summary>Tests: put the player in now without the fade (needs the car at the pick-up).</summary>
        public bool BoardNowForTests()
        {
            var p = Passenger();
            if (ride == null || p == null || seat == null) return false;
            if (!p.Board(ride, seat)) return false;
            phase = CarRidePhase.Buckling;
            return true;
        }

        /// <summary>Tests: the belt click without the Interactor.</summary>
        public void BuckleForTests() { phase = CarRidePhase.Departing; beltT = 0f; }

        /// <summary>Tests: get out now without the fade.</summary>
        public void AlightNowForTests()
        {
            var r = ride; var d = def;
            PutDown();
            if (d != null) GameState.SetFlag(DoneFlag(d.id), 1);
            Unhook(); Clear();
            if (r != null) { r.Release(); r.End(); }
        }
    }
}
