// TaxiDirector.cs  -  hailing, calling and riding a taxi (Design/Transit/BUILD_PROMPT.md 10; RUNTIME_CONTRACT.md "Game side"; answers in
// force 2, 3, 5, 6, 10, 11). One per game scene, under GameRuntime/Transit (GameAssembler.Transit). Built on the car-ride core (Design/CarRides
// 6.3 / 6.5): the taxi is a traffic-sim vehicle pinned to a route (IwTrafficSystem.PinVehicle / RequestRide), the player sits in its rear seat
// through CarPassenger (look cone, seated FOV, no footsteps, phone allowed, no saving, the Interactor limited to the taxi).
//   hail      looking at a free taxi (type Taxi, sign 空車, not pinned) within 25 m: "Hail" -> PinVehicle with one kerb stop 25-60 m ahead of
//             it on its way, nearest the player, never within 5 m of a junction or a zebra (TransitMath.SpotAhead), held there (10.2);
//   call      Call(placeId) from Michishirube: after 3-8 game minutes RequestRide(Taxi) to a kerb spot near the player, sign 迎車, the
//             500 yen pick-up fee goes on the meter when the player gets in (10.3);
//   pick-up   at the stop the rear-left door slides open over 2 s (Taxi_Door_Motor); "Get in" on Hotspot_TaxiDoor -> fade (§8.1 grammar)
//             -> CarPassenger.Board(ride, rig.RearSeat) -> the destination list (TransitMenu: Home, Café, Shrine, Museum, Konbini, the map
//             pin; Station only when its scene exists) (10.4);
//   riding    re-pin through ride.End() + PinVehicle to a kerb spot at the destination (hold); the meter (IwTaxiMeter via TaxiMeterRun) runs
//             on the ride's route metres, seconds and speed, SetFare + Taxi_Meter_Beep on every step; sign 賃走 (割増 22:00-05:00);
//             "Stop here" re-pins to the next legal kerb spot ahead (10.4);
//   arrival   the meter stops; "Pay" (Hotspot_TaxiPay or the prompt) stores fare / time / from / to in the save and adds the receipt item
//             taxi_receipt (Taxi_Pay_Beep), the door opens; "Get out" -> fade -> put down kerb side (CarMath.ExitCandidates order, capsule
//             check) -> ride.End() (the taxi drives on as traffic, sign 空車) -> autosave "Taxi" (10.5).
// Story hooks: Changed(what). No story text, no voices (chimes and beeps only). No per-frame allocation (prompts are constant strings,
// the menu texts are built once per opening, the hail scan reads the sim's arrays).
using System;
using System.Collections;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public enum TaxiPhase { Idle = 0, Called = 1, Approaching = 2, AtPickup = 3, Boarding = 4, Choosing = 5, Riding = 6, Arrived = 7, Paid = 8, Alighting = 9 }

    [DisallowMultipleComponent]
    public sealed class TaxiDirector : MonoBehaviour
    {
        public static TaxiDirector Current { get; private set; }

        [Header("Wiring (GameAssembler.Transit)")]
        public TransitAudio sound;
        public TransitMenu menu;
        [Tooltip("Assets/Game/Content/places.json (destinations, place names on the receipt).")] public TextAsset placesJson;
        [Tooltip("No-stop zones from the layout: (ax, az, bx, bz) per zebra / junction (a point when a == b).")] public Vector4[] noStopZones = new Vector4[0];
        [Tooltip("Half size of each zone (zebra half width, junction box radius), m.")] public float[] noStopRadius = new float[0];
        [Tooltip("The station destination (answer 11): only when a station scene exists.")] public bool stationEnabled;

        [Header("Hail (BUILD_PROMPT 10.2)")]
        public float hailRange = 25f;
        [Tooltip("How close the view ray must pass to the taxi's centre (m).")] public float hailAim = 1.8f;
        public float hailMinAhead = 25f, hailMaxAhead = 60f;
        [Header("Call (10.3)")]
        public float callMinMinutes = 3f, callMaxMinutes = 8f;
        public float pickupSearch = 40f;
        [Tooltip("The called / hailed taxi gives up when the player is this far from the pick-up (m).")] public float leaveDistance = 120f;
        [Tooltip("Seconds a taxi waits at the pick-up while the player is not near.")] public float pickupPatience = 180f;
        [Header("Ride (10.4)")]
        public float doorSeconds = 2f;
        public float destSearch = 60f;
        public float stopHereMin = 20f, stopHereMax = 140f;

        /// <summary>called, requested, hailed, at_pickup, boarded, destination, departed, stop_here, arrived, paid, alighted, cancelled, failed,
        /// unstuck, ended. Story hook and tests; nothing listens by default.</summary>
        public static event Action<string> Changed;

        TaxiPhase phase;
        IwRide ride;
        IwTaxiRig rig, doorRig;
        IwSeatAnchor seat;
        CarPassenger passenger;
        FtfScreenFade fade;
        PlacesFile places;
        TaxiMeterRun meter = TaxiMeterRun.Create();
        bool called, busy, repinning, ownPrompt, hooked;
        float callWait, callElapsed, lastClock, retryT, pickupT, door, doorTarget;
        int retries;
        Vector3 pickupPoint;
        string mapPin = "", destId = "", destName = "", fromName = "";
        readonly int[] chain = new int[8];
        readonly IwVehicleRig[] seenRig = new IwVehicleRig[IwTrafficSim.MaxVehicles];
        readonly IwTaxiRig[] seenTaxi = new IwTaxiRig[IwTrafficSim.MaxVehicles];
        readonly string[] optText = new string[TransitMenu.MaxRows];
        readonly string[] optId = new string[TransitMenu.MaxRows];
        readonly Vector3[] exitsLocal = new Vector3[4];
        readonly Vector3[] exitsWorld = new Vector3[4];
        Action<int> onPick;
        Action<CarPassenger> onForcedOut;
        Action onReset;

        public TaxiPhase Phase { get { return phase; } }
        public IwRide Ride { get { return ride; } }
        public IwTaxiRig Rig { get { return rig; } }
        public bool Called { get { return called; } }
        public int Fare { get { return meter.TotalYen; } }
        public bool MeterRunning { get { return meter.Running; } }
        public string DestinationId { get { return destId; } }
        public string DestinationName { get { return destName; } }
        public string FromName { get { return fromName; } }
        public bool Busy { get { return busy; } }
        public bool Seated { get { var p = Passenger(); return ride != null && p != null && p.Active && p.Ride == ride; } }
        /// <summary>The taxi rig the hail prompt points at now (null: none).</summary>
        public IwTaxiRig HailCandidate { get; private set; }
        IwTrafficSim.Veh hailVeh;
        public string DoorPrompt { get { return "Get in"; } }
        public string PromptNow { get; private set; }

        public const string PHail = "Hail", PGetIn = "Get in", PWhere = "Where to?", PStop = "Stop here", PPay = "Pay", PGetOut = "Get out";
        const string MenuTitle = "Where to?", OptGetOut = "Get out here";

        void Awake() { EnsureInit(); }

        /// <summary>Awake's work, idempotent (edit-mode tests call it: Awake does not run there).</summary>
        public void EnsureInit()
        {
            Current = this;
            if (onPick != null) return;
            fade = gameObject.GetComponent<FtfScreenFade>();
            if (fade == null) fade = gameObject.AddComponent<FtfScreenFade>();
            if (sound == null) sound = GetComponent<TransitAudio>();
            onPick = OnPick; onForcedOut = OnForcedOut; onReset = OnReset;
            TransitMath.RegisterReceipt();
            EnsurePlaces();
        }

        void OnDestroy() { if (Current == this) Current = null; }
        void OnEnable() { EnsureInit(); CarPassenger.ForcedOut += onForcedOut; GameState.Reset += onReset; }
        void OnDisable() { CarPassenger.ForcedOut -= onForcedOut; GameState.Reset -= onReset; ClearPrompt(); }

        void Start() { AddHotspots(); }

        void EnsurePlaces() { if (places == null) places = placesJson != null ? PhoneContent.Parse<PlacesFile>(placesJson) : new PlacesFile(); }
        /// <summary>Tests: the destination list without the TextAsset.</summary>
        public void SetPlacesForTests(PlacesFile p) { places = p ?? new PlacesFile(); }

        CarPassenger Passenger()
        {
            if (passenger == null) passenger = TransitCommon.Passenger();
            return passenger;
        }

        void Say(string what) { var h = Changed; if (h != null) h(what); }

        /// <summary>Puts the taxi hotspots on every pooled taxi body of the traffic system (once per body).</summary>
        public int AddHotspots()
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null) return 0;
            int n = 0;
            foreach (var t in sys.GetComponentsInChildren<IwTaxiRig>(true)) n += TransitHotspot.AddTaxi(t);
            return n;
        }

        /// <summary>The IwTaxiRig of a sim vehicle (cached per vehicle slot; GetComponent only when the body changes).</summary>
        IwTaxiRig TaxiRigOf(IwTrafficSystem sys, IwTrafficSim.Veh f)
        {
            var r = sys.RigOf(f);
            int i = f.index;
            if (r != seenRig[i])
            {
                seenRig[i] = r;
                seenTaxi[i] = r == null ? null : (r.taxi != null ? r.taxi : r.GetComponent<IwTaxiRig>());
                if (seenTaxi[i] != null) TransitHotspot.AddTaxi(seenTaxi[i]);
            }
            return seenTaxi[i];
        }

        static bool Vacant(IwTaxiRig t) { return t != null && (t.Sign == IwTaxiSign.Vacant || (int)t.Sign < 0); }
        static float Half(IwTrafficSim.Veh f) { return f != null ? f.Half : IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f; }

        // ================================================================== hail (10.2)

        /// <summary>The free taxi the view ray points at within hailRange (null: none). No allocation.</summary>
        public IwTrafficSim.Veh FindHailTarget(Vector3 eye, Vector3 forward, out IwTaxiRig taxi)
        {
            taxi = null;
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.Sim == null) return null;
            IwTrafficSim.Veh best = null; float bestPerp = float.MaxValue;
            var V = sys.Sim.V;
            for (int i = 0; i < V.Length; i++)
            {
                var f = V[i];
                if (!f.active || f.pinned || f.type != IwTrafficSim.VType.Taxi) continue;
                Vector3 to = f.pos + Vector3.up * 0.9f - eye;
                float along = Vector3.Dot(to, forward);
                if (along <= 0f || to.sqrMagnitude > hailRange * hailRange) continue;
                float perp = (to - forward * along).magnitude;
                if (perp > hailAim || perp >= bestPerp) continue;
                var t = TaxiRigOf(sys, f);
                if (!Vacant(t)) continue;
                best = f; bestPerp = perp; taxi = t;
            }
            return best;
        }

        /// <summary>Hails free taxi f: pins it with one held kerb stop ahead, nearest the player. Null when it worked, else why not.</summary>
        public string Hail(IwTrafficSim.Veh f, Vector3 playerPos)
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.Sim == null || sys.graph == null) return "no traffic system";
            if (phase != TaxiPhase.Idle || busy) return "a taxi is already coming";
            if (f == null || !f.active || f.pinned || f.type != IwTrafficSim.VType.Taxi) return "not a free taxi";
            var t = TaxiRigOf(sys, f);
            if (!Vacant(t)) return "the taxi is not vacant";
            var g = sys.graph;
            int n = TransitMath.ChainAhead(g, f.seg, f.committed ? f.next : -1, chain);
            int seg; float s;
            float half = Half(f);
            if (!TransitMath.SpotAhead(g, chain, n, f.s, hailMinAhead, hailMaxAhead, playerPos, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s)
                && !TransitMath.SpotAhead(g, chain, n, f.s, hailMinAhead, hailMaxAhead + 40f, playerPos, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s))
                return "no place to stop ahead";
            var req = MakeRequest("taxi_hail", TransitMath.StopPoint(g, seg, s), "pickup", false);
            var r = sys.PinVehicle(f, req);
            if (r == null) return "the traffic system could not take the taxi";
            Begin(r, t, false);
            pickupPoint = TransitMath.StopPoint(g, seg, s);
            Say("hailed");
            return null;
        }

        static IwRideRequest MakeRequest(string id, Vector3 point, string stopId, bool cabin)
        {
            return new IwRideRequest
            {
                type = IwTrafficSim.VType.Taxi, id = id, cabinListener = cabin,
                // the director ends every taxi ride itself; without this a full-size taxi could never be sent to a pick-up on the eastbound
                // car-trap corridor (TL-31: every lane there only leads to the kei-only bd_east exit), and the call failed after 20 retries
                ownerRemoves = true,
                stops = new[] { new IwRideStopDef { point = point, kerb = true, dwell = 0f, hold = true, id = stopId } },
            };
        }

        // ================================================================== call (10.3)

        /// <summary>Calls a taxi to the player (Michishirube "Call a taxi"); placeId = the map's destination (offered first in the list) or
        /// null. It is requested after 3-8 game minutes. Null when called, else why not.</summary>
        public string Call(string placeId)
        {
            if (IwTrafficSystem.Current == null) return "no taxis here";
            if (phase != TaxiPhase.Idle || busy) return "a taxi is already coming";
            var p = Passenger();
            if (p != null && (p.Active || (p.player != null && p.player.OnBike))) return "not now";
            mapPin = placeId ?? "";
            phase = TaxiPhase.Called; called = true;
            callWait = UnityEngine.Random.Range(callMinMinutes, callMaxMinutes); callElapsed = 0f;
            lastClock = IwTownClock.Minutes; retryT = 0f; retries = 0;
            Say("called");
            return null;
        }

        /// <summary>Game minutes left until a called taxi is sent (0 when not waiting).</summary>
        public float CallMinutesLeft { get { return phase == TaxiPhase.Called ? Mathf.Max(0f, callWait - callElapsed) : 0f; } }

        /// <summary>Tests: the call's wait is over now.</summary>
        public void SkipCallWaitForTests() { if (phase == TaxiPhase.Called) callElapsed = callWait; }

        /// <summary>Requests the called taxi now (a kerb spot near the player). True when it is on its way.</summary>
        public bool RequestCalled(Vector3 playerPos)
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.graph == null) return false;
            float half = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f;
            int seg; float s;
            if (!TransitMath.SpotNear(sys.graph, playerPos, pickupSearch, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s)
                && !TransitMath.SpotNear(sys.graph, playerPos, pickupSearch * 2f, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s))
                return false;
            var pt = TransitMath.StopPoint(sys.graph, seg, s);
            var r = sys.RequestRide(MakeRequest("taxi_call", pt, "pickup", false));
            if (r == null) return false;
            var t = r.Rig == null ? null : (r.Rig.taxi != null ? r.Rig.taxi : r.Rig.GetComponent<IwTaxiRig>());
            Begin(r, t, true);
            pickupPoint = pt;
            Say("requested");
            return true;
        }

        void Begin(IwRide r, IwTaxiRig t, bool calledTaxi)
        {
            ride = r; rig = t; called = calledTaxi;
            if (doorRig != null && doorRig != t) { doorRig.SetDoor(0f); }
            doorRig = t; door = doorTarget = 0f;
            seat = t != null && t.RearSeat != null ? t.RearSeat : (r.Cabin != null ? r.Cabin.Seat("rear_left") : null);
            phase = TaxiPhase.Approaching; pickupT = 0f;
            destId = ""; destName = ""; fromName = "";
            meter = TaxiMeterRun.Create();
            if (t != null) { TransitHotspot.AddTaxi(t); t.SetSign(calledTaxi ? IwTaxiSign.PickUp : IwTaxiSign.Vacant); t.SetFare(-1); t.SetDoor(0f); }
            Hook(r);
        }

        void Hook(IwRide r)
        {
            if (r == null || hooked) return;
            r.StopReached += OnStopReached; r.Ended += OnEnded; r.StuckChanged += OnStuck;
            hooked = true;
        }

        void Unhook(IwRide r)
        {
            if (r == null || !hooked) return;
            r.StopReached -= OnStopReached; r.Ended -= OnEnded; r.StuckChanged -= OnStuck;
            hooked = false;
        }

        // ================================================================== ride events

        void OnStopReached(IwRide r, int i)
        {
            if (r != ride) return;
            if (phase == TaxiPhase.Approaching)
            {
                phase = TaxiPhase.AtPickup; pickupT = 0f;
                SetDoorTarget(1f);
                Say("at_pickup");
            }
            else if (phase == TaxiPhase.Riding)
            {
                meter.Stop();
                if (rig != null) rig.SetFare(meter.TotalYen);
                phase = TaxiPhase.Arrived;
                Say("arrived");
            }
        }

        void OnEnded(IwRide r)
        {
            if (r != ride || repinning) return;
            Unhook(r);
            var p = Passenger();
            if (p != null && p.Active && p.Ride == r) PutDownNow();
            ResetTaxiLook();
            Clear();
            Say("ended");
        }

        void OnStuck(IwRide r)
        {
            if (r != ride || !r.Stuck || busy) return;
            StartCoroutine(SkipRoutine(Mathf.Clamp(r.CurrentStop, 0, r.Request.stops.Length - 1)));
        }

        void OnForcedOut(CarPassenger p)
        {
            if (ride == null || phase < TaxiPhase.Boarding) return;
            Cancel();
        }

        void OnReset()
        {
            StopAllCoroutines(); busy = false;
            if (fade != null) fade.Alpha = 0f;
            if (menu != null && menu.IsOpen) menu.Close();
            if (phase != TaxiPhase.Idle) Cancel();
        }

        /// <summary>Gives the taxi up (the player walked away, a load): it drives on as traffic, 空車 again.</summary>
        public void Cancel()
        {
            if (menu != null && menu.IsOpen) menu.Close();
            var r = ride;
            if (r != null)
            {
                Unhook(r);
                var p = Passenger();
                if (p != null && p.Active && p.Ride == r) PutDownNow();
                ResetTaxiLook();
                r.Release(); r.End();
            }
            Clear();
            Say("cancelled");
        }

        void ResetTaxiLook()
        {
            if (rig != null) { rig.SetSign(IwTaxiSign.Vacant); rig.SetFare(-1); rig.SetBodySolid(true); }
            if (sound != null) sound.StopTaxi();
            if (door > 0f) SetDoorTarget(0f);
        }

        void Clear()
        {
            ride = null; rig = null; seat = null; hooked = false;
            phase = TaxiPhase.Idle; called = false; mapPin = "";
            busy = false;
            var root = GameRoot.I; if (root != null) root.CarTransition = false;
            ClearPrompt();
        }

        // ================================================================== door (10.2 / 10.5: slides over 2 s with the motor)

        void SetDoorTarget(float t)
        {
            if (Mathf.Approximately(t, doorTarget)) return;
            doorTarget = t;
            if (sound != null && doorRig != null) sound.Shot(TransitSound.TaxiDoorMotor, DoorAt());
        }

        Vector3 DoorAt()
        {
            if (doorRig == null) return transform.position;
            if (doorRig.door != null) return doorRig.door.position;
            return doorRig.transform.position;
        }

        public float Door01 { get { return door; } }

        // ================================================================== interaction

        public bool Allows(TransitHotspot h)
        {
            if (h == null || busy || ride == null || h.taxi == null || h.taxi != rig) return false;
            switch (h.kind)
            {
                case TransitHotspotKind.TaxiDoor: return phase == TaxiPhase.AtPickup && ride.AtStop && door >= 0.9f && !Seated && seat != null && !PlayerOnBike();
                case TransitHotspotKind.TaxiPay: return phase == TaxiPhase.Arrived && Seated;
                default: return false;
            }
        }

        public void Use(TransitHotspot h)
        {
            if (h.kind == TransitHotspotKind.TaxiDoor) StartCoroutine(BoardRoutine());
            else if (h.kind == TransitHotspotKind.TaxiPay) Pay();
        }

        bool PlayerOnBike() { var p = Passenger(); return p != null && p.player != null && p.player.OnBike; }

        IEnumerator BoardRoutine()
        {
            busy = true; phase = TaxiPhase.Boarding;
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            bool ok = BoardNow();
            if (sound != null) { sound.Shot(TransitSound.TaxiDoorClose, DoorAt()); sound.Shot(TransitSound.TaxiBelt, seat != null ? seat.Eye : DoorAt()); }
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            if (ok) OpenMenu(); else { phase = ride != null ? TaxiPhase.AtPickup : TaxiPhase.Idle; Say("failed"); }
        }

        /// <summary>Sits the player in the rear seat now (inside the fade; tests call it directly). The door closes.</summary>
        public bool BoardNow()
        {
            var p = Passenger();
            bool ok = ride != null && seat != null && p != null && p.Board(ride, seat);
            door = doorTarget = 0f; if (doorRig != null) doorRig.SetDoor(0f);
            if (!ok) return false;
            phase = TaxiPhase.Choosing;
            if (rig != null) rig.SetBodySolid(false);                              // the view ray reaches the seat-back pay screen (IwTaxiRig.bodyCollider)
            fromName = PlaceNameNear(rig != null ? rig.transform.position : p.transform.position);
            if (sound != null) sound.BeginTaxi(ride);
            Say("boarded");
            return true;
        }

        // ================================================================== destinations (10.4)

        PlaceDef FindPlace(string id)
        {
            EnsurePlaces();
            if (string.IsNullOrEmpty(id) || places == null || places.places == null) return null;
            for (int i = 0; i < places.places.Length; i++) { var p = places.places[i]; if (p != null && p.id == id) return p; }
            return null;
        }

        static readonly string[] Fixed = { "home", "cafe", "shrine", "museum", "konbini" };

        /// <summary>Fills the destination rows (ids and texts); returns the count. The map pin first when it is another place.</summary>
        public int BuildOptions(string[] ids, string[] texts)
        {
            int n = 0;
            string pin = !string.IsNullOrEmpty(mapPin) ? mapPin : GameState.Data.phone.destinationId;
            var pp = FindPlace(pin);
            bool pinIsFixed = false;
            for (int i = 0; i < Fixed.Length; i++) if (pin == Fixed[i]) pinIsFixed = true;
            if (pp != null && !pinIsFixed && pp.id != "station" && (pp.routable || pp.symbol == "bus")) { ids[n] = pp.id; texts[n] = "Map pin: " + NameOf(pp); n++; }
            for (int i = 0; i < Fixed.Length && n < ids.Length - 2; i++)
            {
                var p = FindPlace(Fixed[i]);
                if (p == null) continue;
                ids[n] = p.id; texts[n] = pin == p.id ? NameOf(p) + "  (map pin)" : NameOf(p); n++;
            }
            if (stationEnabled && FindPlace("station") != null && n < ids.Length - 1) { ids[n] = "station"; texts[n] = "Station"; n++; }
            ids[n] = ""; texts[n] = OptGetOut; n++;
            return n;
        }

        /// <summary>English place name: places.json name_en, else the short names of TransitMath, else the gloss, else the label.</summary>
        public static string NameOf(PlaceDef p)
        {
            if (p == null) return "";
            if (!string.IsNullOrEmpty(p.name_en)) return p.name_en;
            return TransitMath.PlaceShortName(p.id) ?? (!string.IsNullOrEmpty(p.gloss) ? p.gloss : p.Label);
        }

        void OpenMenu()
        {
            if (menu == null) return;
            int n = BuildOptions(optId, optText);
            menu.Open(MenuTitle, optText, n, onPick);
        }

        void OnPick(int i)
        {
            if (i < 0 || i >= optId.Length) return;                            // closed: "Where to?" opens it again
            if (string.IsNullOrEmpty(optId[i])) { if (!meter.Running) StartCoroutine(AlightRoutine(false)); return; }
            SetDestination(optId[i]);
        }

        /// <summary>Drives to place `placeId` (its walking target, snapped to a kerb spot). Null when on the way, else why not.</summary>
        public string SetDestination(string placeId)
        {
            var p = FindPlace(placeId);
            if (p == null) return "unknown place " + placeId;
            return SetDestinationPoint(new Vector3(p.routeX, 0f, p.routeZ), p.id, NameOf(p));
        }

        /// <summary>Drives to a kerb spot near target (tests and SetDestination). Null when on the way, else why not.</summary>
        public string SetDestinationPoint(Vector3 target, string id, string name)
        {
            if (!Seated || (phase != TaxiPhase.Choosing && phase != TaxiPhase.Riding)) return "not seated in the taxi";
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.graph == null) return "no traffic system";
            float half = Half(ride.Veh);
            int seg; float s;
            if (!TransitMath.SpotNear(sys.graph, target, destSearch, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s)
                && !TransitMath.SpotNear(sys.graph, target, destSearch * 2f, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s))
                return "no kerb near the destination";
            if (!Repin(TransitMath.StopPoint(sys.graph, seg, s), "destination")) return "no route";
            destId = id ?? ""; destName = name ?? "";
            Depart();
            Say("destination");
            return null;
        }

        void Depart()
        {
            if (!meter.Running)
            {
                meter.Start(called, ride.RouteMetres);
                if (rig != null) rig.SetFare(meter.TotalYen);
                if (sound != null) sound.Shot(TransitSound.TaxiMeterStart, MeterAt());
                Say("departed");
            }
            phase = TaxiPhase.Riding;
            UpdateSign();
        }

        Vector3 MeterAt()
        {
            if (rig != null && rig.digits != null && rig.digits.Length > 0 && rig.digits[0] != null) return rig.digits[0].transform.position;
            return rig != null ? rig.transform.position : transform.position;
        }

        void UpdateSign()
        {
            if (rig == null) return;
            if (phase == TaxiPhase.Riding || phase == TaxiPhase.Arrived || phase == TaxiPhase.Paid)
                rig.SetSign(IwTaxiMeter.IsNight(meter.meter.table, IwTownClock.MinuteOfDay) ? IwTaxiSign.Night : IwTaxiSign.Hired);
        }

        /// <summary>Re-pins the seated player's taxi to one held kerb stop (contract: ride.End() + PinVehicle on the same vehicle).</summary>
        bool Repin(Vector3 point, string stopId)
        {
            var sys = IwTrafficSystem.Current;
            var old = ride;
            var f = old != null ? old.Veh : null;
            if (sys == null || f == null || !f.active) return false;
            var req = MakeRequest("taxi", point, stopId, true);
            repinning = true;
            Unhook(old);
            old.End();
            var r = f.pinned ? null : sys.PinVehicle(f, req);
            if (r == null && !f.pinned) r = sys.PinVehicle(f, old.Request);       // no way there: back to the stop it had
            repinning = false;
            if (r == null) { ride = old; OnEnded(old); return false; }
            ride = r;
            Hook(r);
            var p = Passenger(); if (p != null) p.Rebind(r);
            if (sound != null) sound.BeginTaxi(r);
            meter.Rebase(r.RouteMetres);
            return r.Request == req;
        }

        /// <summary>"Stop here": the next legal kerb spot ahead on the way (at least the braking distance). Null when it re-pinned, else why not.</summary>
        public string StopHere()
        {
            if (!Seated || phase != TaxiPhase.Riding || busy) return "not riding";
            var sys = IwTrafficSystem.Current; var f = ride.Veh;
            if (sys == null || f == null || !f.pinned) return "no ride";
            int n = 0;
            for (int i = f.routeIdx; i < f.routeLen && n < chain.Length; i++) chain[n++] = f.route[i];
            float minA = Mathf.Max(stopHereMin, f.v * f.v / (2f * 2f) + 8f);
            float toDest = ride.RouteLength - ride.RouteMetres;
            if (toDest < minA + 10f) return "almost there";
            int seg; float s;
            if (!TransitMath.SpotAhead(sys.graph, chain, n, f.s, minA, Mathf.Min(stopHereMax, toDest - 5f), f.pos, Half(f), noStopZones, noStopRadius, noStopZones.Length, out seg, out s))
                return "no place to stop ahead";
            if (!Repin(TransitMath.StopPoint(sys.graph, seg, s), "stop_here")) return "no route";
            destId = ""; destName = "";
            Say("stop_here");
            return null;
        }

        // ================================================================== arrival (10.5)

        /// <summary>Pays the fare now: the save keeps fare, time, from and to; the receipt goes in the pockets; the door opens.</summary>
        public bool Pay()
        {
            if (!Seated || phase != TaxiPhase.Arrived || busy) return false;
            int fare = meter.TotalYen;
            if (string.IsNullOrEmpty(destName)) destName = PlaceNameNear(rig != null ? rig.transform.position : transform.position);
            TransitMath.RecordTaxiPayment(fare, fromName, destName, GameState.Data.dayIndex, IwTownClock.MinuteOfDay);
            if (sound != null) sound.Shot(TransitSound.TaxiPayBeep, rig != null && rig.payHotspot != null ? rig.payHotspot.transform.position : MeterAt());
            phase = TaxiPhase.Paid;
            SetDoorTarget(1f);
            Say("paid");
            return true;
        }

        IEnumerator AlightRoutine(bool paid)
        {
            busy = true; phase = TaxiPhase.Alighting;
            if (ride != null) ride.Hold();
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            AlightNow();
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            Say("alighted");
            var saves = SaveSystem.Instance;
            if (saves != null) saves.RequestAutosave("Taxi");
        }

        /// <summary>Gets out now (inside the fade; tests call it directly): put down kerb side, the taxi drives on as 空車 traffic.</summary>
        public void AlightNow()
        {
            PutDownNow();
            if (sound != null) { sound.StopTaxi(); sound.Shot(TransitSound.TaxiDoorClose, DoorAt()); }
            door = doorTarget = 0f; if (doorRig != null) doorRig.SetDoor(0f);
            var r = ride;
            bool keepBusy = busy;                                                  // the fade-in still runs (AlightRoutine)
            Unhook(r);
            if (rig != null) { rig.SetSign(IwTaxiSign.Vacant); rig.SetFare(-1); rig.SetBodySolid(true); }
            Clear();
            busy = keepBusy;
            if (r != null) { r.Release(); r.End(); }
        }

        void PutDownNow()
        {
            var p = Passenger();
            if (p == null || !p.Active) return;
            var car = ride != null && ride.Rig != null ? ride.Rig.transform : null;
            if (car == null || seat == null) { p.Alight(p.player.transform.position, p.player.Yaw); return; }
            int n = CarMath.ExitCandidates(seat.exitLocal, ride.Rig.length, exitsLocal);
            for (int i = 0; i < n; i++) exitsWorld[i] = car.TransformPoint(exitsLocal[i]);
            TransitCommon.PutDown(p, exitsWorld, n, car, car.eulerAngles.y);
        }

        IEnumerator SkipRoutine(int stop)
        {
            if (ride == null) yield break;
            busy = true;
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            if (ride != null) ride.SkipToStop(stop);
            if (ride != null) meter.Rebase(ride.RouteMetres);
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            Say("unstuck");
        }

        /// <summary>The receipt name of the place nearest a point ("Café", "Near Konbini" farther than 60 m).</summary>
        public string PlaceNameNear(Vector3 at)
        {
            EnsurePlaces();
            PlaceDef best = null; float bd = float.MaxValue;
            if (places != null && places.places != null)
                for (int i = 0; i < places.places.Length; i++)
                {
                    var p = places.places[i];
                    if (p == null || !p.routable) continue;
                    float d = Mathf.Min(new Vector2(p.x - at.x, p.z - at.z).magnitude, new Vector2(p.routeX - at.x, p.routeZ - at.z).magnitude);
                    if (d < bd) { bd = d; best = p; }
                }
            if (best == null) return "Iwatsuki";
            return bd <= 60f ? NameOf(best) : "Near " + NameOf(best);
        }

        // ================================================================== frame

        void ClearPrompt()
        {
            if (!ownPrompt) return;
            ownPrompt = false; PromptNow = null;
            var p = Passenger(); var ip = p != null ? p.interactor : null;
            if (ip != null) ip.SetRidePrompt(null, false);
        }

        void Update() { Tick(Time.deltaTime); }

        /// <summary>One frame (Update; tests call it with their own dt). No allocation.</summary>
        public void Tick(float dt)
        {
            var sys = IwTrafficSystem.Current;
            // the door slides over doorSeconds (also after the ride, until shut)
            if (doorRig != null && door != doorTarget) { door = Mathf.MoveTowards(door, doorTarget, dt / Mathf.Max(0.1f, doorSeconds)); doorRig.SetDoor(door); }
            var p = Passenger();
            var ip = p != null ? p.interactor : null;
            Transform pt = p != null ? p.transform : TransitCommon.PlayerTransform();
            string prompt = null;

            switch (phase)
            {
                case TaxiPhase.Idle:
                    HailCandidate = null; hailVeh = null;
                    if (sys != null && ip != null && p != null && !p.Active && !PlayerOnBike() && GameRoot.I != null && GameRoot.I.InteractAllowed && ip.Current == null)
                    {
                        var e = ip.Eye;
                        IwTaxiRig t = null;
                        hailVeh = e != null ? FindHailTarget(e.position, e.forward, out t) : null;
                        HailCandidate = hailVeh != null ? t : null;
                        if (hailVeh != null)
                        {
                            prompt = PHail;
                            if (TransitCommon.PromptPressed(ip)) Hail(hailVeh, pt != null ? pt.position : e.position);
                        }
                    }
                    break;

                case TaxiPhase.Called:
                {
                    float now = IwTownClock.Minutes, d = now - lastClock; lastClock = now;
                    if (d < 0f) d += 1440f;
                    if (d > 120f) d = callWait;                                          // a jump (load, dev clock): the wait is over
                    callElapsed += d;
                    if (callElapsed >= callWait)
                    {
                        retryT -= dt;
                        if (retryT <= 0f)
                        {
                            retryT = 3f;
                            if (!RequestCalled(pt != null ? pt.position : Vector3.zero) && ++retries > 20) { Clear(); Say("failed"); }
                        }
                    }
                    break;
                }

                case TaxiPhase.Approaching:
                case TaxiPhase.AtPickup:
                {
                    float far = pt != null ? Flat(pt.position - pickupPoint) : 0f;
                    if (far > leaveDistance) { Cancel(); break; }
                    if (phase == TaxiPhase.AtPickup)
                    {
                        pickupT = far > 15f ? pickupT + dt : 0f;
                        if (pickupT > pickupPatience) { Cancel(); break; }
                        // fallback when the door hotspot is not under the view ray: standing by the door
                        if (!busy && ip != null && ip.Current == null && door >= 0.9f && seat != null && pt != null && rig != null
                            && Flat(pt.position - DoorAt()) < 2.2f && !PlayerOnBike())
                        {
                            prompt = PGetIn;
                            if (TransitCommon.PromptPressed(ip)) StartCoroutine(BoardRoutine());
                        }
                    }
                    break;
                }

                case TaxiPhase.Choosing:
                    if (!busy && Seated && (menu == null || !menu.IsOpen))
                    {
                        prompt = PWhere;
                        if (TransitCommon.PromptPressed(ip)) OpenMenu();
                    }
                    break;

                case TaxiPhase.Riding:
                    if (Seated)
                    {
                        if (meter.Step(ride.RouteMetres, dt, ride.Speed, IwTownClock.MinuteOfDay))
                        {
                            if (rig != null) rig.SetFare(meter.TotalYen);
                            if (sound != null) sound.Shot(TransitSound.TaxiMeterBeep, MeterAt());
                        }
                        UpdateSign();
                        if (!busy && ride.RouteLength - ride.RouteMetres > stopHereMin + 10f)
                        {
                            prompt = PStop;
                            if (TransitCommon.PromptPressed(ip)) StopHere();
                        }
                    }
                    break;

                case TaxiPhase.Arrived:
                    if (!busy && Seated)
                    {
                        prompt = PPay;
                        if (TransitCommon.PromptPressed(ip)) Pay();
                    }
                    break;

                case TaxiPhase.Paid:
                    if (!busy && Seated)
                    {
                        prompt = PGetOut;
                        if (TransitCommon.PromptPressed(ip)) StartCoroutine(AlightRoutine(true));
                    }
                    break;
            }

            if (prompt != null)
            {
                if (ip != null && (!ownPrompt || !ReferenceEquals(prompt, PromptNow))) ip.SetRidePrompt(prompt, true);
                ownPrompt = true; PromptNow = prompt;
            }
            else ClearPrompt();
        }

        static float Flat(Vector3 v) { return Mathf.Sqrt(v.x * v.x + v.z * v.z); }
    }
}
