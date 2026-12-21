// IwRide.cs  -  the shared seated-ride core (Design/CarRides/BUILD_PROMPT.md 6.3): a request for a ride, its stops as data, and the live
// ride handle the game (car lifts, the taxi and bus thread's taxi and bus) holds. IwTrafficSystem makes rides (RequestRide, PinVehicle)
// and drives them: the vehicle is a pinned traffic-sim vehicle on a planned route; the ride polls the sim after every step and raises
// its events (no allocation: the events are fields, the stop list is copied once at the request).
// Story-neutral: who drives, where to and what is said belong to the game data and the story, not here.
using System;
using UnityEngine;

namespace Iwatsuki
{
    /// <summary>One stop of a ride as data (world point; the system snaps it to the lane).</summary>
    [Serializable]
    public struct IwRideStopDef
    {
        public Vector3 point;
        [Tooltip("Pull to the kerb (left) with hazards.")] public bool kerb;
        [Tooltip("Seconds standing before it may leave.")] public float dwell;
        [Tooltip("Stay until the game calls Release (pick-up, drop-off, a bus stop with someone getting on).")] public bool hold;
        [Tooltip("A mark only: the vehicle never stops; ExitPassed fires when it drives past (off-map exits, beats).")] public bool exit;
        public string id;
    }

    /// <summary>What the game asks for.</summary>
    public sealed class IwRideRequest
    {
        public IwTrafficSim.VType type = IwTrafficSim.VType.KeiTall;
        [Tooltip("A body with IwVehicleRig + IwCabin; null = the type's pooled body (no interior).")] public GameObject bodyPrefab;
        [Tooltip("Spawn out of view near here (RequestRide); zero = near the first stop.")] public Vector3 spawnNear;
        public bool hasSpawnNear;
        [Tooltip("RequestRide: spawn at least this far from the camera (m); 0 = IwTrafficSystem.RideSpawnMin. The bus uses 60 (Design/Transit), the called taxi 25 (FR-41).")] public float spawnMin;
        [Tooltip("The owner removes the vehicle itself after the last stop (the community bus, Design/Transit; a called taxi left there, FR-40): RequestRide may spawn it on " +
                 "a lane a free full-size car could not leave (IwTrafficSim car trap, TL-31), e.g. the eastbound corridor that ends at the kei-only bd_east.")]
        public bool ownerRemoves;
        [Tooltip("RequestRide: only spawn out of view and at least spawnMin from the camera; no fallback pass that drops those rules (the bus " +
                 "and the called taxi: a request that finds no such place fails and is tried again later; transit review R1 #9).")]
        public bool strictSpawn;
        public IwRideStopDef[] stops = new IwRideStopDef[0];
        public bool cabinListener;
        public string id;
    }

    public enum IwRideState { Driving = 0, AtStop = 1, Ended = 2 }

    public sealed class IwRide
    {
        public IwRideState State { get; internal set; }
        public IwTrafficSim.Veh Veh { get; internal set; }
        public IwVehicleRig Rig { get; internal set; }
        public IwCabin Cabin { get; internal set; }
        public IwRideRequest Request { get; internal set; }
        /// <summary>The stop the vehicle is at or heading for (index into Request.stops).</summary>
        public int CurrentStop { get; internal set; }
        public float RouteMetres { get { return Veh != null && Veh.pinned ? Veh.RouteMetres : lastMetres; } }
        public float RouteLength { get; internal set; }
        public bool AtStop { get { return State == IwRideState.AtStop; } }
        public float Speed { get { return Veh != null && Veh.active ? Veh.v : 0f; } }
        /// <summary>Stuck: no progress for StuckAfter s while driving and not at a red light (CR-9); the game fades and calls SkipToStop.</summary>
        public bool Stuck { get; internal set; }

        public event Action<IwRide, int> StopReached, StopLeft, ExitPassed;
        public event Action<IwRide> Ended, StuckChanged;

        internal IwTrafficSystem sys;
        internal int lastStopIdx, slot = -1;
        internal bool lastAtStop;
        internal float lastMetres, stuckRef, stuckT;

        bool cabinListener;
        /// <summary>The player sits inside: this vehicle's outside engine, road and horn voices are muted (the cabin plays its own).</summary>
        public bool CabinListener { get { return cabinListener; } set { cabinListener = value; if (sys != null) sys.SetMuted(this, value); } }

        /// <summary>Lets the vehicle leave the stop it holds at (after the dwell).</summary>
        public void Release() { if (Veh != null && Veh.pinned) Veh.holdAtStop = false; }
        /// <summary>Keeps the vehicle at the stop it stands at (or the next one it reaches).</summary>
        public void Hold()
        {
            if (Veh == null || !Veh.pinned) return;
            if (Veh.atStop) { Veh.holdAtStop = true; return; }
            int j = sys != null && sys.Sim != null ? sys.Sim.NextRealStop(Veh) : -1;   // not an exit mark (test agent #4)
            if (j >= 0) Veh.stops[j].hold = true;
        }
        /// <summary>Puts the vehicle at request stop i now (a fade covers it, CR-9).</summary>
        public bool SkipToStop(int i) { return sys != null && sys.SkipRide(this, i); }
        /// <summary>Ends the ride: the vehicle drives on as ordinary traffic.</summary>
        public void End() { if (sys != null) sys.EndRide(this); }

        internal void RaiseStopReached(int i) { var h = StopReached; if (h != null) h(this, i); }
        internal void RaiseStopLeft(int i) { var h = StopLeft; if (h != null) h(this, i); }
        internal void RaiseExit(int i) { var h = ExitPassed; if (h != null) h(this, i); }
        internal void RaiseEnded() { var h = Ended; if (h != null) h(this); }
        internal void RaiseStuck() { var h = StuckChanged; if (h != null) h(this); }
    }
}
