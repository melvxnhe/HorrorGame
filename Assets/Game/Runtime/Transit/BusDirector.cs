// BusDirector.cs  -  riding the community bus (Design/Transit/BUILD_PROMPT.md 12; RUNTIME_CONTRACT.md "Game side"; answers in force 7, 9).
// One per game scene, under GameRuntime/Transit (GameAssembler.Transit). The bus itself (timetable, driving, doors, kneel, its sounds) is the
// Iwatsuki side's IwBusSystem; this is the player's part, on the car-ride core's seated state (CarPassenger: look cone, seated FOV, no
// footsteps, phone allowed, no saving, the Interactor limited to the bus):
//   get on     at a bus standing at a pole with its doors open (IwBusSystem.BusAt): "Get on" on Hotspot_BusBoard -> HoldDoors(true) -> fade
//              (§8.1 grammar) -> a free bus_n seat no passenger figure uses (IwBusRig.SeatTaken; seats 4-6 first, 12.1) -> HoldDoors(false);
//   tap card   "Tap card" on Hotspot_BusIC, with the IC card in the pockets: Bus_IC_Beep, the boarding pole is recorded (12.1);
//   stop       a stop button "Press" -> IwBusSystem.RequestStop (lamps on and Bus_Stop_Chime on the Iwatsuki side, 12.2);
//   get off    at a pole with the doors open: "Get off" on Hotspot_BusExit -> 178 yen from the IC card if tapped and it holds that much, else 180 in
//              coins (Bus_Coins; real money, a player who is short gets off all the same, FR-44) -> fade -> put down on the pole's pavement ->
//              autosave "Bus" (12.2). Getting off where one got on before the bus left costs nothing.
//   last pole  at the last core pole of the run the player must get off (the bus leaves the town area, answer 7): the doors are held until
//              they do. Someone standing at such a bus reads "This bus ends here" (FR-44): it opens its doors there and takes nobody.
//   stuck      a bus that makes no progress while the player sits in it (IwRide.Stuck, CR-9; the Iwatsuki side only skips unseen buses) is
//              moved to its next pole behind a fade (review R1 #3): the player is never kept in a bus that cannot go on. Only in free play,
//              never under the pause menu, a modal UI or another fade (review R2 #2).
// Each hotspot also has a prompt fallback (E with nothing targeted) because a seated player cannot walk to the front of the bus.
// Story hooks: Changed(what). No story text, no announcements, no voices. No per-frame allocation.
using System;
using System.Collections;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public enum BusPhase { Idle = 0, Boarding = 1, Seated = 2, Alighting = 3 }

    [DisallowMultipleComponent]
    public sealed class BusDirector : MonoBehaviour
    {
        public static BusDirector Current { get; private set; }

        [Header("Wiring (GameAssembler.Transit)")]
        public TransitAudio sound;
        [Tooltip("Assets/Iwatsuki/Layout/iwatsuki_buses.json (fares, stop names).")] public TextAsset busTimetable;
        [Header("Prompt fallback")]
        [Tooltip("Standing this close to a waiting bus's middle door offers \"Get on\" without aiming at it (m).")] public float boardReach = 3f;

        /// <summary>boarded, tapped, stop_requested, must_get_off, paid, alighted, failed, ended. Story hook and tests.</summary>
        public static event Action<string> Changed;

        BusPhase phase;
        IwBusSystem.Bus bus;
        IwSeatAnchor seat;
        IwBusStop boardPole;
        CarPassenger passenger;
        FtfScreenFade fade;
        bool tapped, departed, mustGetOff, busy, ownPrompt;
        IwBusSystem.Bus boarding;                                              // the bus a boarding fade holds the doors of (a load mid-fade, R1 question 1)
        int lastFare;
        bool lastIc;
        readonly Vector3[] candidates = new Vector3[5];
        Action<IwBusSystem.Bus, IwBusStop> onArrived, onDeparting;
        Action<IwBusSystem.Bus> onLeftCore;
        Action<IwRide> onRideEnded;
        Action<CarPassenger> onForcedOut;
        Action onReset;

        public BusPhase Phase { get { return phase; } }
        public IwBusSystem.Bus Bus { get { return bus; } }
        public bool Tapped { get { return tapped; } }
        public bool MustGetOff { get { return mustGetOff; } }
        public int LastFare { get { return lastFare; } }
        public bool LastPaidIc { get { return lastIc; } }
        public IwBusStop BoardPole { get { return boardPole; } }
        public bool Departed { get { return departed; } }
        public bool Busy { get { return busy; } }
        public bool Seated { get { var p = Passenger(); return bus != null && p != null && p.Active && p.Ride == bus.Ride; } }
        public string PromptNow { get; private set; }

        public const string PGetOn = "Get on", PTap = "Tap card", PPress = "Press stop button", PGetOff = "Get off", PEnds = "This bus ends here";

        void Awake() { EnsureInit(); }

        /// <summary>Awake's work, idempotent (edit-mode tests call it: Awake does not run there).</summary>
        public void EnsureInit()
        {
            Current = this;
            if (onArrived != null) return;
            fade = gameObject.GetComponent<FtfScreenFade>();
            if (fade == null) fade = gameObject.AddComponent<FtfScreenFade>();
            if (sound == null) sound = GetComponent<TransitAudio>();
            onArrived = OnArrived; onDeparting = OnDeparting; onLeftCore = OnLeftCore; onRideEnded = OnRideEnded; onForcedOut = OnForcedOut; onReset = OnReset;
        }

        void OnDestroy() { if (Current == this) Current = null; }
        void OnEnable()
        {
            EnsureInit();
            IwBusSystem.Arrived += onArrived; IwBusSystem.Departing += onDeparting; IwBusSystem.LeftCore += onLeftCore;
            CarPassenger.ForcedOut += onForcedOut; GameState.Reset += onReset;
        }
        void OnDisable()
        {
            IwBusSystem.Arrived -= onArrived; IwBusSystem.Departing -= onDeparting; IwBusSystem.LeftCore -= onLeftCore;
            CarPassenger.ForcedOut -= onForcedOut; GameState.Reset -= onReset;
            ClearPrompt();
        }

        void Start() { AddHotspots(); }

        /// <summary>Puts the bus hotspots on every bus body there is (the bus system's and the traffic pool's), so "Get on" works on the
        /// first look (the Interactor caches what a collider carries). Scene start and every arrival; never per frame.</summary>
        public int AddHotspots()
        {
            int n = 0;
            var bs = IwBusSystem.Current;
            if (bs != null) foreach (var r in bs.GetComponentsInChildren<IwBusRig>(true)) n += TransitHotspot.AddBus(r);
            var ts = IwTrafficSystem.Current;
            if (ts != null) foreach (var r in ts.GetComponentsInChildren<IwBusRig>(true)) n += TransitHotspot.AddBus(r);
            return n;
        }

        CarPassenger Passenger() { if (passenger == null) passenger = TransitCommon.Passenger(); return passenger; }
        void Say(string what) { var h = Changed; if (h != null) h(what); }

        IwBusTimetable Timetable() { return busTimetable != null ? IwBusTimetable.FromAsset(busTimetable) : IwBusTimetable.Current; }

        /// <summary>The bus whose body is rig (null: none running).</summary>
        public static IwBusSystem.Bus BusOf(IwBusRig rig)
        {
            var sys = IwBusSystem.Current;
            if (sys == null || rig == null) return null;
            int n = sys.ActiveCount;
            for (int i = 0; i < n; i++) { var b = sys.ActiveBus(i); if (b != null && b.Rig == rig) return b; }
            return null;
        }

        static bool Waiting(IwBusSystem.Bus b) { return b != null && b.AtPole != null && b.DoorsOpen && b.Ride != null && b.Rig != null && b.AtPole != b.LastCorePole; }

        /// <summary>The seat a boarding player takes: bus_4..bus_6 first (12.1), then any; never one a shown passenger figure uses. -1: none.</summary>
        public static int PickSeat(IwBusRig rig)
        {
            if (rig == null || rig.Seats == null) return -1;
            var s = rig.Seats;
            for (int pass = 0; pass < 2; pass++)
                for (int i = 0; i < s.Length; i++)
                {
                    if (s[i] == null || rig.SeatTaken(i)) continue;
                    if (pass == 0 && s[i].id != "bus_4" && s[i].id != "bus_5" && s[i].id != "bus_6") continue;
                    return i;
                }
            return -1;
        }

        /// <summary>A stop's English name for the save (the timetable's romaji; the map's name as a fallback).</summary>
        public string StopName(IwBusStop pole)
        {
            if (pole == null) return "";
            var tt = Timetable();
            var row = tt != null ? tt.Stop(pole.stopId) : null;
            if (row != null && !string.IsNullOrEmpty(row.romaji)) return row.romaji;
            return TransitMath.PlaceShortName("bus_" + pole.stopId) ?? pole.stopId;
        }

        // ================================================================== bus events

        void OnArrived(IwBusSystem.Bus b, IwBusStop pole)
        {
            if (b != null && b.Rig != null && b.Rig.boardHotspot != null && b.Rig.boardHotspot.GetComponent<TransitHotspot>() == null) TransitHotspot.AddBus(b.Rig);
            if (b != bus || !Seated) return;
            if (pole != null && pole == b.LastCorePole)
            {
                mustGetOff = true;
                var sys = IwBusSystem.Current; if (sys != null) sys.HoldDoors(b, true);
                Say("must_get_off");
            }
        }

        void OnDeparting(IwBusSystem.Bus b, IwBusStop pole) { if (b == bus && Seated) departed = true; }

        void OnLeftCore(IwBusSystem.Bus b)
        {
            if (b != bus || !Seated || busy) return;
            StartCoroutine(AlightRoutine(b.LastCorePole, true));               // should not happen (doors held at the last pole); never ride off the map
        }

        void OnRideEnded(IwRide r)
        {
            if (bus == null || r != bus.Ride) return;
            r.Ended -= onRideEnded;
            if (Seated) { var pole = bus.AtPole != null ? bus.AtPole : bus.LastCorePole != null ? bus.LastCorePole : boardPole; PutDownAt(pole); }
            Clear();
            Say("ended");
        }

        void OnForcedOut(CarPassenger p)
        {
            if (bus == null) return;
            var sys = IwBusSystem.Current; if (sys != null) sys.HoldDoors(bus, false);
            Clear();
            Say("ended");
        }

        void OnReset()
        {
            bool wasBusy = busy;
            StopAllCoroutines(); busy = false;
            if (fade != null) fade.Alpha = 0f;
            TransitCommon.ForgetScripted();
            var sys = IwBusSystem.Current;
            if (boarding != null && sys != null) sys.HoldDoors(boarding, false);
            boarding = null;
            if (bus != null) { if (sys != null) sys.HoldDoors(bus, false); Clear(); }
            else if (wasBusy) { var root = GameRoot.I; if (root != null) root.CarTransition = false; }   // a load during the boarding fade (R1 question 1)
            phase = BusPhase.Idle;
        }

        void Clear()
        {
            if (bus != null && bus.Ride != null) bus.Ride.Ended -= onRideEnded;
            if (bus != null && bus.Rig != null) bus.Rig.SetBodySolid(true);
            if (bus != null && sound != null) sound.StopBus();
            bus = null; seat = null; boardPole = null; tapped = false; departed = false; mustGetOff = false;
            phase = BusPhase.Idle; busy = false;
            var root = GameRoot.I; if (root != null) root.CarTransition = false;
            ClearPrompt();
        }

        // ================================================================== interaction

        bool PlayerOnBike() { var p = Passenger(); return p != null && p.player != null && p.player.OnBike; }

        public bool Allows(TransitHotspot h)
        {
            if (h == null || busy || h.bus == null) return false;
            switch (h.kind)
            {
                case TransitHotspotKind.BusBoard:
                {
                    if (phase != BusPhase.Idle || PlayerOnBike()) return false;
                    var p = Passenger(); if (p == null || p.Active) return false;
                    var b = BusOf(h.bus);
                    return Waiting(b) && PickSeat(b.Rig) >= 0;
                }
                case TransitHotspotKind.BusIc: return Seated && h.bus == bus.Rig && !tapped && IcCard.HasCard;
                case TransitHotspotKind.BusButton: return Seated && h.bus == bus.Rig && !bus.StopRequested && bus.AtPole == null;
                case TransitHotspotKind.BusExit: return Seated && h.bus == bus.Rig && bus.AtPole != null && bus.DoorsOpen;
                default: return false;
            }
        }

        public void Use(TransitHotspot h)
        {
            switch (h.kind)
            {
                case TransitHotspotKind.BusBoard: StartCoroutine(BoardRoutine(BusOf(h.bus))); break;
                case TransitHotspotKind.BusIc: Tap(); break;
                case TransitHotspotKind.BusButton: PressStop(); break;
                case TransitHotspotKind.BusExit: GetOff(); break;
            }
        }

        IEnumerator BoardRoutine(IwBusSystem.Bus b)
        {
            var sys = IwBusSystem.Current;
            if (b == null || sys == null) yield break;
            busy = true; phase = BusPhase.Boarding; boarding = b;
            sys.HoldDoors(b, true);
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            bool ok = BoardNow(b);
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            sys.HoldDoors(b, false);
            boarding = null;
            busy = false;
            if (!ok) { phase = BusPhase.Idle; Say("failed"); }
        }

        /// <summary>Sits the player on a free seat of bus b now (inside the fade; tests call it directly).</summary>
        public bool BoardNow(IwBusSystem.Bus b)
        {
            var p = Passenger();
            if (b == null || b.Ride == null || b.Rig == null || p == null || p.Active) return false;
            int i = PickSeat(b.Rig);
            if (i < 0) return false;
            var s = b.Rig.Seats[i];
            if (!p.Board(b.Ride, s)) return false;
            TransitHotspot.AddBus(b.Rig);
            b.Rig.SetBodySolid(false);                                             // the view ray reaches the IC reader and the buttons (IwBusRig.bodyCollider)
            bus = b; seat = s; boardPole = b.AtPole; tapped = false; departed = false; mustGetOff = false;
            phase = BusPhase.Seated;
            b.Ride.Ended += onRideEnded;
            if (sound != null) sound.BeginBus(b.Ride);
            Say("boarded");
            return true;
        }

        /// <summary>Taps the IC card on the reader (Bus_IC_Beep; the boarding pole is already recorded).</summary>
        public bool Tap()
        {
            if (!Seated || tapped || !IcCard.HasCard) return false;
            tapped = true;
            if (sound != null) sound.Shot(TransitSound.BusIcBeep, bus.Rig.icHotspot != null ? bus.Rig.icHotspot.transform.position : bus.Rig.transform.position);
            Say("tapped");
            return true;
        }

        /// <summary>Presses a stop button: the bus system lights とまります and chimes (Iwatsuki side, contract).</summary>
        public bool PressStop()
        {
            var sys = IwBusSystem.Current;
            if (!Seated || sys == null || bus.StopRequested) return false;
            sys.RequestStop(bus);
            Say("stop_requested");
            return true;
        }

        /// <summary>Gets off at the pole the bus stands at (pays, then the fade). False when the bus is not at a pole with open doors.</summary>
        public bool GetOff()
        {
            if (!Seated || busy || bus.AtPole == null || !bus.DoorsOpen) return false;
            StartCoroutine(AlightRoutine(bus.AtPole, false));
            return true;
        }

        /// <summary>Pays the fare for getting off at pole (12.2): 0 when the bus never left the boarding pole, else from the IC card or in coins
        /// (TransitMath.TakeBusFare). Returns the yen paid; TellFare says it.</summary>
        public int PayNow(IwBusStop pole)
        {
            bool rode = departed || pole != boardPole, ic = false;
            int fare = rode ? TransitMath.TakeBusFare(tapped, Timetable(), out ic) : 0;
            lastFare = fare; lastIc = ic;
            fareLine = rode ? TransitMath.FareLine(fare, ic, tapped, Timetable()) : null;
            if (fare > 0)
            {
                TransitMath.RecordBusPayment(fare, ic, StopName(boardPole), StopName(pole), IwCalendar.DayIndex, IwTownClock.MinuteOfDay);
                if (sound != null && bus != null && bus.Rig != null)
                {
                    var at = bus.Rig.exitHotspot != null ? bus.Rig.exitHotspot.transform.position : bus.Rig.transform.position;
                    sound.Shot(ic ? TransitSound.BusIcBeep : TransitSound.BusCoins, at);
                }
                Say("paid");
            }
            return fare;
        }

        string fareLine;
        /// <summary>The toast about the fare, once the picture is back.</summary>
        void TellFare() { if (fareLine != null) TransitCommon.Tell(fareLine); fareLine = null; }

        IEnumerator AlightRoutine(IwBusStop pole, bool forced)
        {
            var sys = IwBusSystem.Current;
            var b = bus;
            busy = true; phase = BusPhase.Alighting;
            if (sys != null && b != null) sys.HoldDoors(b, true);
            if (!forced) PayNow(pole);
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            PutDownAt(pole);
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            if (sys != null && b != null) sys.HoldDoors(b, false);
            Clear();
            busy = true;
            TransitCommon.BeginScripted(false);
            TellFare();
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            Say("alighted");
            var saves = SaveSystem.Instance;
            if (saves != null) saves.RequestAutosave("Bus");
        }

        /// <summary>The bus the player sits in made no progress (IwRide.Stuck): fade, the bus jumps to its next pole (IwRide.SkipToStop; it
        /// kneels and opens there as usual), fade in. After the last core pole, or when the jump is refused, the player gets off where the bus
        /// stands, at no charge (review R1 #3).</summary>
        IEnumerator StuckRoutine()
        {
            var b = bus;
            if (b == null || b.Ride == null) yield break;
            busy = true;
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            bool forcedOut = !SkipNow();
            Say(forcedOut ? "stuck_out" : "unstuck");
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            if (forcedOut) { var sys = IwBusSystem.Current; if (sys != null && b != null) sys.HoldDoors(b, false); Clear(); }
            busy = true;
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            if (forcedOut) { var saves = SaveSystem.Instance; if (saves != null) saves.RequestAutosave("Bus"); }
        }

        /// <summary>The stuck bus's jump (inside the fade; tests call it directly): to the next core pole, else the player is put down at the
        /// bus's exit. True when the bus jumped.</summary>
        public bool SkipNow()
        {
            if (!Seated) return false;
            var b = bus;
            if (b.PoleIndex < b.PoleCount && b.Ride.SkipToStop(b.PoleIndex)) return true;
            PutDownAt(null);
            return false;
        }

        /// <summary>Tests: pay and get off now without the fade.</summary>
        public int AlightNowForTests()
        {
            if (!Seated || bus.AtPole == null) return -1;
            var pole = bus.AtPole; var b = bus;
            int fare = PayNow(pole);
            PutDownAt(pole);
            var sys = IwBusSystem.Current; if (sys != null) sys.HoldDoors(b, false);
            Clear();
            TellFare();
            return fare;
        }

        /// <summary>Puts the seated player down on the pole's pavement: beside the pole away from the road, then along the kerb, then the
        /// bus's exit point (ground ray, capsule check), facing along the bus's heading.</summary>
        void PutDownAt(IwBusStop pole)
        {
            var p = Passenger();
            if (p == null || !p.Active) return;
            Transform veh = bus != null && bus.Rig != null ? bus.Rig.transform : null;
            int n = 0;
            float yaw = veh != null ? veh.eulerAngles.y : p.player.Yaw;
            if (pole != null)
            {
                Vector3 h = pole.HeadingVector, at = pole.transform.position;
                Vector3 away = at - pole.stopPoint; away.y = 0f; away -= h * Vector3.Dot(away, h);
                if (away.sqrMagnitude < 0.01f) away = new Vector3(-h.z, 0f, h.x);       // left-hand traffic: the pavement is on the bus's left
                away.Normalize();
                candidates[n++] = at + away * 0.8f + h * 0.9f;
                candidates[n++] = at + away * 0.8f - h * 0.9f;
                candidates[n++] = at + away * 1.6f;
                yaw = TransitCommon.YawOf(h);
            }
            if (bus != null && bus.Rig != null && bus.Rig.exitPoint != null) candidates[n++] = bus.Rig.exitPoint.position;
            else if (bus != null && bus.Rig != null && pole == null) candidates[n++] = veh.TransformPoint(new Vector3(-2.2f, 0f, 1.5f));   // beside the front door, kerb side
            if (n == 0 && veh != null && seat != null) candidates[n++] = veh.TransformPoint(seat.exitLocal);
            if (n == 0) { p.Alight(p.player.transform.position, yaw); return; }
            TransitCommon.PutDown(p, candidates, n, veh, yaw);
        }

        // ================================================================== frame

        /// <summary>Takes this director's ride prompt down, only when the Interactor still shows it (review R1 #5).</summary>
        void ClearPrompt()
        {
            if (!ownPrompt) return;
            var mine = PromptNow;
            ownPrompt = false; PromptNow = null;
            var p = Passenger(); var ip = p != null ? p.interactor : null;
            if (ip != null && ReferenceEquals(ip.RidePrompt, mine)) ip.SetRidePrompt(null, false);
        }

        void Update() { Tick(Time.deltaTime); }

        /// <summary>One frame (Update; tests call it). No allocation.</summary>
        public void Tick(float dt)
        {
            var sys = IwBusSystem.Current;
            var p = Passenger();
            var ip = p != null ? p.interactor : null;
            string prompt = null;
            if (!busy && sys != null && ip != null && ip.Current == null)
            {
                var taxi = TaxiDirector.Current;
                bool taxiPrompt = taxi != null && taxi.PromptNow != null;                   // one ride prompt at a time: the taxi's hail wins
                if (phase == BusPhase.Idle && !taxiPrompt && !p.Active && !PlayerOnBike() && TransitCommon.PromptAllowed)
                {
                    bool ends;
                    var b = NearWaitingBus(p.transform.position, out ends);
                    if (b != null)
                    {
                        prompt = PGetOn;
                        if (TransitCommon.PromptPressed(ip)) StartCoroutine(BoardRoutine(b));
                    }
                    else if (ends) prompt = PEnds;
                }
                else if (phase == BusPhase.Seated && Seated)
                {
                    // R1 #13: just on, at the boarding pole, the card comes first (board in the middle, tap on boarding); "Get off" after it
                    bool card = !tapped && IcCard.HasCard;
                    if (card && !departed && bus.AtPole == boardPole) { prompt = PTap; if (TransitCommon.PromptPressed(ip)) Tap(); }
                    else if (bus.AtPole != null && bus.DoorsOpen) { prompt = PGetOff; if (TransitCommon.PromptPressed(ip)) GetOff(); }
                    else if (card) { prompt = PTap; if (TransitCommon.PromptPressed(ip)) Tap(); }
                    else if (!bus.StopRequested && bus.AtPole == null) { prompt = PPress; if (TransitCommon.PromptPressed(ip)) PressStop(); }
                }
            }
            if (mustGetOff && Seated && sys != null) sys.HoldDoors(bus, true);          // the last core pole: the doors stay open until they get off
            // R1 #3: a stuck bus with the player on board goes on to its next pole behind a fade; only in free play with no other fade,
            // menu or modal UI (review R2 #2: TransitCommon.EscapeAllowed); otherwise the next frame asks again
            if (!busy && phase == BusPhase.Seated && Seated && bus.Ride.Stuck && TransitCommon.EscapeAllowed(fade)) StartCoroutine(StuckRoutine());
            // re-sent every frame (SetRidePrompt does nothing when unchanged): the taxi or the bike may have taken the slot (R1 #5)
            if (prompt != null)
            {
                if (ip != null) ip.SetRidePrompt(prompt, !ReferenceEquals(prompt, PEnds));                // a line without a key
                ownPrompt = true; PromptNow = prompt;
            }
            else ClearPrompt();
        }

        /// <summary>A bus waiting at a pole whose middle door (board hotspot, board point) is within boardReach of the player. ends: none, but
        /// one stands there with open doors at its last pole (13-8).</summary>
        IwBusSystem.Bus NearWaitingBus(Vector3 at, out bool ends)
        {
            ends = false;
            var sys = IwBusSystem.Current;
            if (sys == null) return null;
            int n = sys.ActiveCount;
            for (int i = 0; i < n; i++)
            {
                var b = sys.ActiveBus(i);
                bool last = b.AtPole != null && b.DoorsOpen && b.Rig != null && b.AtPole == b.LastCorePole;
                if (!last && (!Waiting(b) || PickSeat(b.Rig) < 0)) continue;
                Vector3 door = b.Rig.boardHotspot != null ? b.Rig.boardHotspot.transform.position : b.Rig.boardPoint != null ? b.Rig.boardPoint.position : b.Rig.transform.position;
                float dx = door.x - at.x, dz = door.z - at.z;
                if (dx * dx + dz * dz > boardReach * boardReach) continue;
                if (!last) return b;
                ends = true;
            }
            return null;
        }
    }
}
