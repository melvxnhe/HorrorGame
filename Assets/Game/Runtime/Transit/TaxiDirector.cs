// TaxiDirector.cs  -  hailing, calling and riding a taxi (Design/Transit/BUILD_PROMPT.md 10; RUNTIME_CONTRACT.md "Game side"; answers in
// force 2, 3, 5, 6, 10, 11). One per game scene, under GameRuntime/Transit (GameAssembler.Transit). Built on the car-ride core (Design/CarRides
// 6.3 / 6.5): the taxi is a traffic-sim vehicle pinned to a route (IwTrafficSystem.PinVehicle / RequestRide), the player sits in its rear seat
// through CarPassenger (look cone, seated FOV, no footsteps, phone allowed, no saving, the Interactor limited to the taxi).
//   hail      looking at a free taxi (type Taxi, sign 空車, not pinned) within 25 m: "Hail" -> PinVehicle with one kerb stop 25-60 m ahead of
//             it on its way, nearest the player, never within 5 m of a junction or a zebra (TransitMath.SpotAhead), held there (10.2);
//   call      Call(placeId) from Michishirube: after 1-2 game minutes (FR-41) RequestRide(Taxi) to a kerb spot near the player from which
//             it can drive to that place (TransitMath.PickupSpots, FR-40), sign 迎車, the 500 yen pick-up fee goes on the meter when the
//             player gets in (10.3); the map shows the pick-up and the way there (MapApp.TickTaxi); CancelCall() from the same button;
//   pick-up   at the stop the rear-left door slides open over 2 s (Taxi_Door_Motor); "Get in" on Hotspot_TaxiDoor -> fade (§8.1 grammar)
//             -> CarPassenger.Board(ride, rig.RearSeat) -> the destination list (TransitMenu: Home, Café, Shrine, Museum, Konbini, the map
//             pin; Station only when its scene exists; only places the taxi can drive to from where it stands, FR-40) (10.4);
//   riding    re-pin through ride.End() + PinVehicle to a kerb spot at the destination (hold); the meter (IwTaxiMeter via TaxiMeterRun) runs
//             on the ride's route metres, seconds and speed, SetFare + Taxi_Meter_Beep on every step; sign 賃走 (割増 22:00-05:00);
//             "Stop here" re-pins to the next legal kerb spot ahead, or waits for one (10.4, FR-43);
//   arrival   the meter stops; "Pay" (Hotspot_TaxiPay or the prompt) stores fare / time / from / to in the save and adds the receipt item
//             taxi_receipt (Taxi_Pay_Beep), the door opens; "Get out" -> fade -> put down kerb side (CarMath.ExitCandidates order, capsule
//             check) -> ride.End() (the taxi drives on as traffic, sign 空車) -> autosave "Taxi" (10.5); a ride to the station ends inside
//             it (RailTravel, FR-42).
//   stuck     a ride that makes no progress (IwRide.Stuck, CR-9): with the player seated in it, a fade and a jump to its stop (in free play
//             only, never under a menu or another fade); a called / hailed taxi still on its way jumps to the pick-up silently, only
//             while neither it nor the pick-up is in view, never with a fade (review R2 #2).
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
        [Tooltip("The station destination (answer 11): only when the station scene exists. The ride ends inside it (FR-42).")] public bool stationEnabled;

        [Header("Hail (BUILD_PROMPT 10.2)")]
        public float hailRange = 25f;
        [Tooltip("How close the view ray must pass to the taxi's centre (m).")] public float hailAim = 1.8f;
        public float hailMinAhead = 25f, hailMaxAhead = 60f;
        [Header("Call (10.3)")]
        public float callMinMinutes = 1f, callMaxMinutes = 2f;
        public float pickupSearch = 40f;
        [Tooltip("The called / hailed taxi gives up when the player is this far from the pick-up (m; more when the pick-up itself is far).")] public float leaveDistance = 120f;
        [Tooltip("Seconds a taxi waits at the pick-up (more when the walk there is long). The count stands still while the player is by the door (PickupMost at most).")] public float pickupPatience = 90f;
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
        // taxis left on the car-trap corridor: removed out of view (R1 #2). More than one: a second ride can end before the first taxi is out of view
        struct Stranded { public IwTrafficSim.Veh veh; public IwVehicleRig rig; public float age, unseen; }
        readonly Stranded[] stranded = new Stranded[4];
        float callWait, callElapsed, lastClock, retryT, pickupT, standT, pickupWait, leaveAt, door, doorTarget;
        bool stopWish; float wishT;                                              // "Stop here" pressed where no legal place was ahead (FR-43)
        int retries;
        Vector3 pickupPoint;
        string mapPin = "", destId = "", destName = "", fromName = "";
        readonly int[] chain = new int[8];
        readonly int[] spotSeg = new int[8];
        // pick-up choice (R1 #2): per destination the lanes of its kerb spots (once per lane graph), the reach of a candidate lane
        int[][] destLanes; IwLaneGraph destFor;
        bool[] reached; int[] reachQueue;
        readonly int[] auxSeg = new int[8];
        readonly float[] auxS = new float[8], auxScore = new float[8];
        /// <summary>Metres added to a pick-up candidate per destination that cannot be reached from its lane.</summary>
        public const float UnreachablePenalty = 40f;

        void EnsureDestLanes(IwLaneGraph g)
        {
            if (destLanes != null && destFor == g) return;
            destFor = g;
            destLanes = new int[Fixed.Length][];
            float half = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f;
            for (int i = 0; i < Fixed.Length; i++)
            {
                var p = FindPlace(Fixed[i]);
                int n = p == null ? 0 : TransitMath.SpotsNear(g, new Vector3(p.routeX, 0f, p.routeZ), destSearch * 2f, half, noStopZones, noStopRadius, noStopZones.Length, auxSeg, auxS, auxScore);
                destLanes[i] = new int[n];
                Array.Copy(auxSeg, destLanes[i], n);
            }
            reached = new bool[g.SegCount]; reachQueue = new int[g.SegCount];
        }

        /// <summary>How many of the five places (and the map pin) a taxi standing on lane seg can drive to (any kerb lane of theirs reached).</summary>
        public int PlacesReachable(IwLaneGraph g, int seg, out int of)
        {
            EnsureDestLanes(g);
            TransitMath.Reach(g, IwTrafficSim.VType.Taxi, seg, reached, reachQueue);
            int got = 0; of = 0;
            for (int i = 0; i < destLanes.Length; i++)
            {
                if (destLanes[i].Length == 0) continue;
                of++;
                for (int j = 0; j < destLanes[i].Length; j++) if (reached[destLanes[i][j]]) { got++; break; }
            }
            var pin = FindPlace(mapPin);
            if (pin != null && Array.IndexOf(Fixed, pin.id) < 0)
            {
                float half = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f;
                int n = TransitMath.SpotsNear(g, new Vector3(pin.routeX, 0f, pin.routeZ), destSearch * 2f, half, noStopZones, noStopRadius, noStopZones.Length, auxSeg, auxS, auxScore);
                if (n > 0) { of++; for (int j = 0; j < n; j++) if (reached[auxSeg[j]]) { got++; break; } }
            }
            return got;
        }
        readonly float[] spotS = new float[8], spotScore = new float[8];
        readonly TransitMath.KerbWork kerb = new TransitMath.KerbWork();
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
        /// <summary>Short UI lines (GameHud toast) when something cannot be done (review R1 #7).</summary>
        public const string TNoRoute = "No route there", TNoTaxi = "No taxi available", TCantCall = "Can't call a taxi now", TNoTaxis = "No taxis here",
                            TNoStop = "No place to stop here", TClose = "It's close enough to walk", TLeft = "The taxi has left", TCancelled = "Taxi cancelled",
                            TComing = "Taxi on its way: the green pin on your map", THere = "Your taxi is here", TNextSpot = "Stopping at the next good spot", TCantStop = "Can't stop here";

        /// <summary>Hail's failure reasons that get a toast (review R2 #5: only these, each with its own line).</summary>
        public const string RNoStopAhead = "no place to stop ahead", RNoPin = "the traffic system could not take the taxi";

        static void Tell(string line) { TransitCommon.Tell(line); }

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
                // R1 #10: not through walls; R2 #6: every candidate better aimed than the best so far is tested (a hidden one does not
                // hide a visible one behind it), by two rays (body centre and roof), so a lamp post or sign pole does not make it flicker
                var tt = t != null ? t.transform : null;
                if (!InSight(eye, f.pos + Vector3.up * 0.9f, tt) && !InSight(eye, f.pos + Vector3.up * RoofRay, tt)) continue;
                best = f; bestPerp = perp; taxi = t;
            }
            return best;
        }

        /// <summary>Height of the second line-of-sight ray (the taxi's roof, m above the road).</summary>
        public const float RoofRay = 1.45f;

        static readonly RaycastHit[] sightHits = new RaycastHit[8];

        /// <summary>Nothing solid but the taxi itself (and vehicles, triggers, Ignore Raycast) between the eye and the taxi. No allocation.</summary>
        static bool InSight(Vector3 eye, Vector3 target, Transform taxi)
        {
            Vector3 d = target - eye; float len = d.magnitude;
            if (len < 0.01f) return true;
            int veh = LayerMask.NameToLayer("Vehicle");
            int mask = ~((1 << 2) | (veh >= 0 ? 1 << veh : 0));
            int n = Physics.RaycastNonAlloc(eye, d / len, sightHits, len, mask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = sightHits[i].collider;
                if (c == null || (taxi != null && c.transform.IsChildOf(taxi))) continue;
                var pl = GameRoot.I != null ? GameRoot.I.Player : null;
                if (pl != null && c.transform.IsChildOf(pl.transform)) continue;
                return false;
            }
            return true;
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
            if (!TransitMath.SpotAhead(g, chain, n, f.s, hailMinAhead, hailMaxAhead, playerPos, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s, sys.Sim)
                && !TransitMath.SpotAhead(g, chain, n, f.s, hailMinAhead, hailMaxAhead + 40f, playerPos, half, noStopZones, noStopRadius, noStopZones.Length, out seg, out s, sys.Sim))
                return RNoStopAhead;
            var req = MakeRequest("taxi_hail", TransitMath.StopPoint(g, seg, s), "pickup", false, false, false);
            var r = sys.PinVehicle(f, req);
            if (r == null) return RNoPin;
            Begin(r, t, false);
            pickupPoint = TransitMath.StopPoint(g, seg, s);
            Say("hailed");
            return null;
        }

        /// <summary>A taxi ride with one held kerb stop. strict: spawn only out of view (the called taxi, R1 #9). ownerRemoves: may also start
        /// on the eastbound corridor (only the called taxi, FR-40: from there it reaches the places in the east); a taxi that is still on it
        /// when the ride ends is taken away out of view (StrandIfTrapped), any other stays ordinary traffic.</summary>
        static IwRideRequest MakeRequest(string id, Vector3 point, string stopId, bool cabin, bool strict, bool ownerRemoves)
        {
            return new IwRideRequest
            {
                type = IwTrafficSim.VType.Taxi, id = id, cabinListener = cabin, strictSpawn = strict, ownerRemoves = ownerRemoves,
                stops = new[] { new IwRideStopDef { point = point, kerb = true, dwell = 0f, hold = true, id = stopId } },
            };
        }

        // ================================================================== call (10.3)

        /// <summary>Does a taxi drive to place `placeId`? The one rule for the map's "Call a taxi" button and the destination list (FR-42): the five
        /// places, the station when its scene exists, any other place with a walking route or a bus stop. Not a bare map point or the bell.</summary>
        public bool Offers(string placeId)
        {
            var p = FindPlace(placeId);
            if (p == null) return false;
            if (p.id == StationId) return stationEnabled;
            return Array.IndexOf(Fixed, p.id) >= 0 || p.routable || p.symbol == "bus";
        }
        const string StationId = "station";

        /// <summary>Calls a taxi to the player (Michishirube "Call a taxi"); placeId = the map's destination (the pick-up is chosen for it,
        /// offered first in the list) or null. It is requested after 1-2 game minutes. Null when called, else why not.</summary>
        public string Call(string placeId)
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null) { Tell(TNoTaxis); return "no taxis here"; }
            if (phase != TaxiPhase.Idle || busy) return "a taxi is already coming";
            var p = Passenger();
            if (p != null && (p.Active || (p.player != null && p.player.OnBike))) { Tell(TCantCall); return "not now"; }
            var to = FindPlace(placeId);
            var me = p != null ? p.transform : TransitCommon.PlayerTransform();
            if (to != null && me != null && sys.graph != null && Pickups(sys, me.position, placeId) == 0)      // said at once, not after a minute of waiting (FR-40)
            {
                bool close = Flat(Target(to) - me.position) < CloseBy;
                Tell(close ? TClose : TNoTaxi);
                return close ? "close enough to walk" : "no taxi can drive there from here";
            }
            mapPin = placeId ?? "";
            phase = TaxiPhase.Called; called = true;
            callWait = UnityEngine.Random.Range(callMinMinutes, callMaxMinutes); callElapsed = 0f;
            lastClock = IwTownClock.Minutes; retryT = 0f; retries = 0;
            Say("called");
            return null;
        }

        /// <summary>A place nearer than this with no taxi ride worth taking is "close enough to walk" (m, straight line).</summary>
        public const float CloseBy = 100f;

        /// <summary>The player calls the taxi off (the map button while it is on its way). False when there is nothing to call off.</summary>
        public bool CancelCall()
        {
            if (busy || (phase != TaxiPhase.Called && phase != TaxiPhase.Approaching)) return false;
            Cancel();
            Tell(TCancelled);
            return true;
        }

        /// <summary>Where the taxi that is on its way or waiting stops for the player (false: none, or not known yet).</summary>
        public bool PickupAt(out Vector3 point)
        {
            point = pickupPoint;
            return ride != null && (phase == TaxiPhase.Approaching || phase == TaxiPhase.AtPickup);
        }

        static Vector3 Target(PlaceDef p) { return new Vector3(p.routeX, 0f, p.routeZ); }

        /// <summary>Fills spotSeg / spotS / spotScore with the kerb spots a called taxi may stop at for a player at `from`, best first: for a
        /// place those it can drive there from (TransitMath.PickupSpots). Without a place the distance plus UnreachablePenalty per place that
        /// cannot be reached (review R1 #2). Returns the count.</summary>
        int Pickups(IwTrafficSystem sys, Vector3 from, string placeId)
        {
            float half = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f, search = pickupSearch * 4f;
            var to = FindPlace(placeId);
            if (to != null)
                return TransitMath.PickupSpots(sys.graph, sys.Planner, sys.Sim, from, search, Target(to), to.id == StationId, destSearch, half,
                                               noStopZones, noStopRadius, noStopZones.Length, spotSeg, spotS, spotScore, kerb);
            int n = TransitMath.SpotsNear(sys.graph, from, search, half, noStopZones, noStopRadius, noStopZones.Length, spotSeg, spotS, spotScore);
            for (int i = 0; i < n; i++)
            {
                int of, got = PlacesReachable(sys.graph, spotSeg[i], out of), at = i, seg = spotSeg[i];
                float sc = spotScore[i] + UnreachablePenalty * (of - got), s = spotS[i];
                while (at > 0 && spotScore[at - 1] > sc) { spotSeg[at] = spotSeg[at - 1]; spotS[at] = spotS[at - 1]; spotScore[at] = spotScore[at - 1]; at--; }
                spotSeg[at] = seg; spotS[at] = s; spotScore[at] = sc;
            }
            return n;
        }

        /// <summary>The lane of the last called taxi's kerb pick-up (tests; -1 before one).</summary>
        public int PickupSeg { get; private set; } = -1;

        /// <summary>Game minutes left until a called taxi is sent (0 when not waiting).</summary>
        public float CallMinutesLeft { get { return phase == TaxiPhase.Called ? Mathf.Max(0f, callWait - callElapsed) : 0f; } }

        /// <summary>Tests: the call's wait is over now.</summary>
        public void SkipCallWaitForTests() { if (phase == TaxiPhase.Called) callElapsed = callWait; }

        /// <summary>Metres from the player's eye a called taxi appears at the nearest, always out of view (FR-41: near the museum and at home
        /// the roads leave no place farther off).</summary>
        public const float CallSpawnMin = 25f;
        /// <summary>Extra metres of walking a farther pick-up may cost, per failed try: the nearest one gets a few tries first.</summary>
        public const float WidenPerTry = 15f;

        /// <summary>Requests the called taxi now (a kerb spot near the player from which it can drive to the place asked for). True when it is on
        /// its way; false when no place out of view was free to start from (the call tries again).</summary>
        public bool RequestCalled(Vector3 playerPos)
        {
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.graph == null) return false;
            int n = Pickups(sys, playerPos, mapPin);
            for (int i = 0; i < n; i++)
            {
                if (spotScore[i] > spotScore[0] + WidenPerTry * retries) break;           // sorted: every later one is farther still
                var pt = TransitMath.StopPoint(sys.graph, spotSeg[i], spotS[i]);
                PickupSeg = spotSeg[i];
                var req = MakeRequest("taxi_call", pt, "pickup", false, true, true);
                req.spawnMin = CallSpawnMin;
                var r = sys.RequestRide(req);
                if (r == null) continue;
                var t = r.Rig == null ? null : (r.Rig.taxi != null ? r.Rig.taxi : r.Rig.GetComponent<IwTaxiRig>());
                Begin(r, t, true);
                pickupPoint = pt;
                float walk = Flat(playerPos - pt);
                leaveAt = Mathf.Max(leaveDistance, walk + 60f);
                pickupWait = Mathf.Max(pickupPatience, walk + 30f);                        // about 1.4 x the straight way at walking speed (1.5 m/s)
                Tell(TComing);
                Say("requested");
                return true;
            }
            return false;
        }

        void Begin(IwRide r, IwTaxiRig t, bool calledTaxi)
        {
            ride = r; rig = t; called = calledTaxi;
            if (doorRig != null && doorRig != t) { doorRig.SetDoor(0f); }
            doorRig = t; door = doorTarget = 0f;
            seat = t != null && t.RearSeat != null ? t.RearSeat : (r.Cabin != null ? r.Cabin.Seat("rear_left") : null);
            phase = TaxiPhase.Approaching; pickupT = standT = 0f; pickupWait = pickupPatience; leaveAt = leaveDistance;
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
                phase = TaxiPhase.AtPickup; pickupT = standT = 0f;
                SetDoorTarget(1f);
                if (called) Tell(THere);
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
            StrandIfTrapped(r);
            Clear();
            Say("ended");
        }

        void OnStuck(IwRide r) { if (r == ride) TryUnstick(IwTrafficSystem.Current); }

        /// <summary>The ride is stuck (IwRide.Stuck, CR-9). Seated in it (choosing, riding, arrived, paid): fade and jump to its stop, only in
        /// free play with no fade running (TransitCommon.EscapeAllowed). On its way to the pick-up with the player not in it: a silent jump,
        /// only while the taxi and the pick-up are both out of view (the IwBusSystem CR-9 rule), never a fade (review R2 #2). Otherwise
        /// nothing: the next frame asks again. True when something was done.</summary>
        public bool TryUnstick(IwTrafficSystem sys)
        {
            var r = ride;
            if (r == null || !r.Stuck || busy || r.Request == null || r.Request.stops.Length == 0) return false;
            if (!TransitCommon.EscapeAllowed(fade)) return false;
            int stop = Mathf.Clamp(r.CurrentStop, 0, r.Request.stops.Length - 1);
            if (Seated)
            {
                if (phase < TaxiPhase.Choosing || phase == TaxiPhase.Alighting) return false;
                StartCoroutine(SkipRoutine(stop));
                return true;
            }
            if (phase != TaxiPhase.Approaching || sys == null) return false;
            var f = r.Veh;
            if (f == null || sys.Visible(f.pos, 5f) || sys.Visible(pickupPoint, 5f)) return false;
            if (!r.SkipToStop(stop)) return false;
            Say("unstuck");
            return true;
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
            TransitCommon.ForgetScripted();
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
                StrandIfTrapped(r);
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

        /// <summary>A taxi will be taken away out of view (it was left on the car-trap corridor; tests).</summary>
        public bool RemovesTaxiLater { get { for (int i = 0; i < stranded.Length; i++) if (stranded[i].veh != null) return true; return false; } }

        /// <summary>When the ride ends: a taxi standing on the corridor (dropped off there, or given up there) cannot drive on, so the
        /// director takes it away once it has been out of view for a while (IwBusSystem.CanRemove rule) instead of letting it queue at the kei-only exit.</summary>
        void StrandIfTrapped(IwRide r)
        {
            var sys = IwTrafficSystem.Current;
            var f = r != null ? r.Veh : null;
            if (sys == null || sys.Sim == null || f == null || !f.active) return;
            if (!sys.Sim.Unleavable(f.seg, IwTrafficSim.VType.Taxi)) return;
            int at = 0;
            for (int i = 0; i < stranded.Length; i++) { if (stranded[i].veh == f) { at = i; break; } if (stranded[at].veh != null && stranded[i].veh == null) at = i; }
            stranded[at] = new Stranded { veh = f, rig = sys.RigOf(f), age = f.age };
        }

        void TickStranded(IwTrafficSystem sys, float dt)
        {
            for (int i = 0; i < stranded.Length; i++)
            {
                var f = stranded[i].veh;
                if (f == null) continue;
                // R2 #7: the pools are LIFO, so a new taxi in the same slot usually has the same body: its age (reset at every spawn) tells
                if (sys == null || !f.active || f.pinned || sys.RigOf(f) != stranded[i].rig || f.age + 1e-3f < stranded[i].age) { stranded[i] = default(Stranded); continue; }
                stranded[i].age = f.age;
                var d = f.pos - sys.ViewPos; d.y = 0f;
                stranded[i].unseen = d.sqrMagnitude > 60f * 60f && sys.OutOfSight(f) ? stranded[i].unseen + dt : 0f;
                if (stranded[i].unseen > IwTrafficSystem.AwayHold) { sys.Release(f); stranded[i] = default(Stranded); }
            }
        }

        void Clear()
        {
            ride = null; rig = null; seat = null; hooked = false;
            phase = TaxiPhase.Idle; called = false; mapPin = "";
            busy = false; stopWish = false;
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

        /// <summary>Fills the destination rows (ids and texts); returns the count. The map pin first when it is another place. Seated in a taxi
        /// only the places it can drive to from where it stands (FR-40: a row that would answer "No route there" is not shown).</summary>
        public int BuildOptions(string[] ids, string[] texts)
        {
            int n = 0;
            string pin = !string.IsNullOrEmpty(mapPin) ? mapPin : GameState.Data.phone.destinationId;
            var pp = FindPlace(pin);
            if (pp != null && pp.id != StationId && Array.IndexOf(Fixed, pp.id) < 0 && Offers(pp.id) && DrivesTo(pp)) { ids[n] = pp.id; texts[n] = "Map pin: " + NameOf(pp); n++; }
            for (int i = 0; i < Fixed.Length && n < ids.Length - 2; i++)
            {
                var p = FindPlace(Fixed[i]);
                if (p == null || !DrivesTo(p)) continue;
                ids[n] = p.id; texts[n] = pin == p.id ? NameOf(p) + PinMark : NameOf(p); n++;
            }
            var st = Offers(StationId) ? FindPlace(StationId) : null;
            if (st != null && n < ids.Length - 1 && DrivesTo(st)) { ids[n] = StationId; texts[n] = pin == StationId ? "Station" + PinMark : "Station"; n++; }
            ids[n] = ""; texts[n] = OptGetOut; n++;
            return n;
        }
        const string PinMark = "  (map pin)";

        /// <summary>Can the taxi the player sits in drive to place p from where it stands, closer than it is now? True without a ride (tests).</summary>
        bool DrivesTo(PlaceDef p)
        {
            var sys = IwTrafficSystem.Current;
            var f = ride != null ? ride.Veh : null;
            if (f == null || sys == null || sys.graph == null || sys.Planner == null) return true;
            TransitMath.DestSpots(sys.graph, sys.Sim, Target(p), destSearch, Half(f), noStopZones, noStopRadius, noStopZones.Length, kerb);
            float metres, left;
            if (!TransitMath.RideTo(sys.Planner, f.seg, f.s, kerb, out metres, out left)) return false;
            // half of MinRide: the taxi stands a little off the spot its pick-up was chosen for
            return metres >= TransitMath.MinRide * 0.5f && (p.id == StationId || left <= TransitMath.WorthShare * Flat(Target(p) - f.pos));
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
            if (string.IsNullOrEmpty(optId[i]))
            {
                if (meter.Running) return;
                if (called) PayPickupFee();                                    // R1 #16: a called taxi costs its pick-up fee even when left at once
                StartCoroutine(AlightRoutine(false));
                return;
            }
            // R1 #7: say why the list comes back; not when the ride was lost meanwhile (LostRoutine fades out on its own, R2 #5)
            if (SetDestination(optId[i]) != null && !busy && Seated) Tell(TNoRoute);
        }

        /// <summary>Getting out of a called taxi before choosing a destination: the 500 yen pick-up fee is paid (receipt, save, Taxi_Pay_Beep),
        /// as a booked taxi that came is paid for (BUILD_PROMPT 10.3). Returns the fee.</summary>
        public int PayPickupFee()
        {
            if (!Seated || meter.Running || !called) return 0;
            int fee = meter.meter.table.pickupYen;
            if (fee <= 0) return 0;
            TransitMath.RecordTaxiPayment(fee, fromName, fromName, IwCalendar.DayIndex, IwTownClock.MinuteOfDay);
            if (sound != null) sound.Shot(TransitSound.TaxiPayBeep, rig != null && rig.payHotspot != null ? rig.payHotspot.transform.position : MeterAt());
            Say("paid");
            return fee;
        }

        /// <summary>Drives to place `placeId` (its walking target, snapped to a kerb spot). Null when on the way, else why not.</summary>
        public string SetDestination(string placeId)
        {
            var p = FindPlace(placeId);
            if (p == null) return "unknown place " + placeId;
            return SetDestinationPoint(Target(p), p.id, NameOf(p));
        }

        /// <summary>Drives to a kerb spot near target (tests and SetDestination). Null when on the way, else why not.</summary>
        public string SetDestinationPoint(Vector3 target, string id, string name)
        {
            if (!Seated || (phase != TaxiPhase.Choosing && phase != TaxiPhase.Riding)) return "not seated in the taxi";
            var sys = IwTrafficSystem.Current;
            if (sys == null || sys.graph == null) return "no traffic system";
            float half = Half(ride.Veh);
            // the best kerb spot the taxi can reach (one per lane, best first, each checked by IwTrafficSystem.CanPin): on a lane it can
            // leave first (R1 #2), else on any lane. East of the corridor entrance only the eastbound car-trap lanes reach a place (the
            // museum): the westbound kerb there cannot be reached by a full-size car. A taxi left on the corridor is taken away out of
            // view after the ride (StrandIfTrapped). Once per choice, not per frame.
            int found = 0;
            for (int pass = 0; pass < 4; pass++)
            {
                float rad = (pass % 2 == 0) ? destSearch : destSearch * 2f;
                int n = TransitMath.SpotsNear(sys.graph, target, rad, half, noStopZones, noStopRadius, noStopZones.Length, spotSeg, spotS, spotScore, pass < 2 ? sys.Sim : null);
                found += n;
                for (int i = 0; i < n; i++)
                {
                    if (Repin(TransitMath.StopPoint(sys.graph, spotSeg[i], spotS[i]), "destination")) { pass = 4; found = -1; break; }
                    if (busy || !Seated) return "no route";                        // the ride was lost (LostRoutine): stop trying
                }
            }
            if (found >= 0) return found == 0 ? "no kerb near the destination" : "no route";
            destId = id ?? ""; destName = name ?? ""; stopWish = false;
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

        /// <summary>Re-pins the seated player's taxi to one held kerb stop (contract: ride.End() + PinVehicle on the same vehicle). The new
        /// route is checked first (IwTrafficSystem.CanPin): with no way there the ride it is on stays as it is (review R1 #6).</summary>
        bool Repin(Vector3 point, string stopId)
        {
            var sys = IwTrafficSystem.Current;
            var old = ride;
            var f = old != null ? old.Veh : null;
            if (sys == null || f == null || !f.active) return false;
            var req = MakeRequest("taxi", point, stopId, true, false, false);
            if (!sys.CanPin(f, req)) return false;
            repinning = true;
            Unhook(old);
            old.End();
            var r = f.pinned ? null : sys.PinVehicle(f, req);
            if (r == null && !f.pinned) r = sys.PinVehicle(f, old.Request);       // should not happen after CanPin: back to the stop it had
            repinning = false;
            if (r == null) { ride = old; StartCoroutine(LostRoutine()); return false; }
            ride = r;
            Hook(r);
            var p = Passenger(); if (p != null) p.Rebind(r);
            if (sound != null) sound.BeginTaxi(r);
            meter.Rebase(r.RouteMetres);
            return r.Request == req;
        }

        /// <summary>Metres "Stop here" needs before the destination: the braking distance (at least stopHereMin) plus 10. The prompt and StopHere
        /// use the same rule, so the prompt is never shown where it could only answer "almost there" (FR-43).</summary>
        float StopRoom(IwTrafficSim.Veh f) { return Mathf.Max(stopHereMin, f.v * f.v / (2f * 2f) + 8f) + 10f; }

        /// <summary>The "Stop here" press: stops at the next legal place, or says that it will and keeps looking while the taxi drives on (FR-43).</summary>
        void AskStop()
        {
            string why = StopHere();
            if (why == null || busy) return;                                        // busy: the ride was lost, LostRoutine fades
            if (ReferenceEquals(why, RNoStopAhead)) { stopWish = true; wishT = StopRetry; Tell(TNextSpot); }
            else Tell(TCantStop);
        }
        const float StopRetry = 0.5f;
        /// <summary>"Stop here" was pressed and the taxi looks for the next legal place (tests).</summary>
        public bool WantsStop { get { return stopWish; } }

        /// <summary>"Stop here": the next legal kerb spot ahead on the way (at least the braking distance). Null when it re-pinned, else why not.</summary>
        public string StopHere()
        {
            if (!Seated || phase != TaxiPhase.Riding || busy) return "not riding";
            var sys = IwTrafficSystem.Current; var f = ride.Veh;
            if (sys == null || f == null || !f.pinned) return "no ride";
            int n = 0;
            for (int i = f.routeIdx; i < f.routeLen && n < chain.Length; i++) chain[n++] = f.route[i];
            float room = StopRoom(f), minA = room - 10f;
            float toDest = ride.RouteLength - ride.RouteMetres;
            if (toDest < room) return "almost there";
            int seg; float s;
            float maxA = Mathf.Min(stopHereMax, toDest - 5f);
            bool ok = TransitMath.SpotAhead(sys.graph, chain, n, f.s, minA, maxA, f.pos, Half(f), noStopZones, noStopRadius, noStopZones.Length, out seg, out s, sys.Sim);
            // already on the car-trap corridor (a museum ride): a stop ahead on it is no worse than the destination it replaces
            if (!ok && sys.Sim != null && sys.Sim.Unleavable(f.seg, IwTrafficSim.VType.Taxi))
                ok = TransitMath.SpotAhead(sys.graph, chain, n, f.s, minA, maxA, f.pos, Half(f), noStopZones, noStopRadius, noStopZones.Length, out seg, out s);
            if (!ok) return RNoStopAhead;
            if (!Repin(TransitMath.StopPoint(sys.graph, seg, s), "stop_here")) return "no route";
            destId = ""; destName = ""; stopWish = false;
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
            TransitMath.RecordTaxiPayment(fare, fromName, destName, IwCalendar.DayIndex, IwTownClock.MinuteOfDay);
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
            bool station = paid && destId == StationId;
            AlightNow();
            if (station && EnterStation()) yield break;                            // the load takes over under the black (no autosave on the road)
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            Say("alighted");
            var saves = SaveSystem.Instance;
            if (saves != null) saves.RequestAutosave("Taxi");
        }

        /// <summary>Minutes from the last kerb of the town to the station front (the part of the way no road of the town leads along).</summary>
        public const float StationMinutes = 2f;

        /// <summary>A ride to the station ends inside it, on the plaza, as if the player had walked in at the town's edge (StationEdge; FR-42).
        /// False when no load could start: then the player stands at the kerb and walks the last bit.</summary>
        bool EnterStation()
        {
            return RailTravel.Go(StationScene(GameState.Data.clockMinutes + StationMinutes), StationSpawn, null, StationMinutes);      // phone and scooter hear the two minutes (03-9)
        }
        /// <summary>The station scene a taxi arrives in at a clock value (the light follows the clock at every load, FR-2) and the RailSpawn there.</summary>
        public static string StationScene(float clockMinutes) { return GameScenes.Station(RailNames.Iwatsuki, GameScenes.TimeForClock(clockMinutes)); }
        public const string StationSpawn = "fromtown";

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
            StrandIfTrapped(r);                                                    // after End: Unpin resets the vehicle's age (R2 #7)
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

        /// <summary>The ride was lost and could not be pinned again (should not happen after CanPin): the meter stops, nothing is charged,
        /// the player gets out behind a fade (never put down from a moving car without one; review R1 #6).</summary>
        IEnumerator LostRoutine()
        {
            busy = true; phase = TaxiPhase.Alighting;
            meter.Stop();
            TransitCommon.BeginScripted(true);
            yield return TransitCommon.FadeTo(fade, 1f, TransitCommon.FadeOut);
            PutDownNow();
            ResetTaxiLook();
            yield return TransitCommon.WaitUnscaled(TransitCommon.Hold);
            Clear();
            busy = true;
            TransitCommon.BeginScripted(false);
            yield return TransitCommon.FadeTo(fade, 0f, TransitCommon.FadeIn);
            busy = false;
            Say("failed");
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

        /// <summary>Takes this director's ride prompt down, only when the Interactor still shows it (the bus or the bike may own the slot now;
        /// review R1 #5).</summary>
        void ClearPrompt()
        {
            if (!ownPrompt) return;
            var mine = PromptNow;
            ownPrompt = false; PromptNow = null;
            var p = Passenger(); var ip = p != null ? p.interactor : null;
            if (ip != null && ReferenceEquals(ip.RidePrompt, mine)) ip.SetRidePrompt(null, false);
        }

        void Update() { Tick(Time.deltaTime); }

        /// <summary>One frame (Update; tests call it with their own dt). No allocation.</summary>
        public void Tick(float dt)
        {
            var sys = IwTrafficSystem.Current;
            TickStranded(sys, dt);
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
                            if (TransitCommon.PromptPressed(ip))
                            {
                                string why = Hail(hailVeh, pt != null ? pt.position : e.position);      // R1 #7, R2 #5: a toast only for these two
                                if (ReferenceEquals(why, RNoStopAhead)) Tell(TNoStop);
                                else if (ReferenceEquals(why, RNoPin)) Tell(TNoTaxi);
                            }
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
                            if (!RequestCalled(pt != null ? pt.position : Vector3.zero) && ++retries > 20) { Clear(); Tell(TNoTaxi); Say("failed"); }
                        }
                    }
                    break;
                }

                case TaxiPhase.Approaching:
                case TaxiPhase.AtPickup:
                {
                    float far = pt != null ? Flat(pt.position - pickupPoint) : 0f;
                    if (!busy && far > leaveAt) { Cancel(); Tell(TLeft); break; }
                    if (phase == TaxiPhase.AtPickup)
                    {
                        // it does not block the lane for ever (FR-41): the count stands still while the player is by the rear door, for PickupMost at most (FR-133)
                        standT += dt;
                        if (pt == null || Flat(pt.position - DoorAt()) > DoorNear) pickupT += dt;
                        if (!busy && (pickupT > pickupWait || standT > PickupMost)) { Cancel(); Tell(TLeft); break; }
                        // fallback when the door hotspot is not under the view ray: standing by the door
                        if (!busy && ip != null && ip.Current == null && door >= 0.9f && seat != null && pt != null && rig != null
                            && Flat(pt.position - DoorAt()) < 2.2f && !PlayerOnBike() && p != null && !p.Active)            // R1 #5: not from the bus seat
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
                        bool room = !busy && ride.Veh != null && ride.RouteLength - ride.RouteMetres >= StopRoom(ride.Veh);
                        if (stopWish)
                        {
                            // no legal place was ahead when it was asked for: looked for again as the taxi drives on, until the destination is near
                            wishT -= dt;
                            if (!room) stopWish = false;
                            else if (wishT <= 0f)
                            {
                                wishT = StopRetry;
                                string why = StopHere();
                                if (!ReferenceEquals(why, RNoStopAhead)) { stopWish = false; if (why != null && !busy) Tell(TCantStop); }
                            }
                        }
                        else if (room)
                        {
                            prompt = PStop;
                            if (TransitCommon.PromptPressed(ip)) AskStop();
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

            // a ride that got stuck while it could not be helped (a fade, a menu, in view) is helped once it can (CR-9, review R2 #2)
            if (ride != null && ride.Stuck && !busy) TryUnstick(sys);

            // re-sent every frame (SetRidePrompt does nothing when unchanged): another owner may have taken the slot meanwhile (R1 #5)
            if (prompt != null)
            {
                if (ip != null) ip.SetRidePrompt(prompt, true);
                ownPrompt = true; PromptNow = prompt;
            }
            else ClearPrompt();
        }

        /// <summary>The player counts as getting in when this near the rear door (m).</summary>
        public const float DoorNear = 4f;
        /// <summary>The longest a taxi stands at the pick-up, also with the player by its door and not getting in (s).</summary>
        public const float PickupMost = 300f;

        static float Flat(Vector3 v) { return Mathf.Sqrt(v.x * v.x + v.z * v.z); }
    }
}
