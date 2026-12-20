// IwBusSystem.cs  -  the community bus on the timetable (Design/Transit/RUNTIME_CONTRACT.md, BUILD_PROMPT.md 11). Owner: Iwatsuki engineer.
// One bus per run through the core on service days: requested out of view before its first core pole, stops at each core pole of its
// direction by the timetable minute, kneels and opens its doors, leaves after the dwell, is removed out of view after the last core pole.
using System;
using UnityEngine;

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
            internal bool holdDoors;
        }

        [Header("Wiring (IwWorldBuilder.Transit)")]
        public TextAsset timetable;
        public IwBusStop[] poles = new IwBusStop[0];
        public IwTrafficSystem traffic;

        public static event Action<Bus, IwBusStop> Arrived, Departing;
        public static event Action<Bus> LeftCore;

        void Awake() { Current = this; }
        void OnDestroy() { if (Current == this) Current = null; }

        public Bus BusAt(IwBusStop pole) { return null; }
        public Bus ActiveBus(int i) { return null; }
        public int ActiveCount { get { return 0; } }
        public void HoldDoors(Bus b, bool hold) { if (b != null) b.holdDoors = hold; }
        public void RequestStop(Bus b) { if (b != null) b.StopRequested = true; }
        public void PlayChime(Bus b) { }
        public bool ForceRunForTests(int dir, float minuteOfDay) { return false; }
        public void StepForTests(float dt) { }

        internal static void RaiseArrived(Bus b, IwBusStop p) { var h = Arrived; if (h != null) h(b, p); }
        internal static void RaiseDeparting(Bus b, IwBusStop p) { var h = Departing; if (h != null) h(b, p); }
        internal static void RaiseLeftCore(Bus b) { var h = LeftCore; if (h != null) h(b); }
    }
}
