// IwBusRig.cs  -  the moving parts and signs of the community bus body (Design/Transit/RUNTIME_CONTRACT.md; model by
// Tools/world/transit/bus_build.py, Bus.json; prefab by IwWorldBuilder.Traffic). Owner: Iwatsuki engineer (fills the bodies).
// Rows of Transit_BusDest/bus_atlas.json: 0 府内一丁目, 1 慈恩寺観音, 2 回送, 3-6 つぎは 岩槻人形博物館 / 本町三丁目 / 岩槻区役所入口 / 岩槻駅, 7 とまります.
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public sealed class IwBusRig : MonoBehaviour
    {
        public const int RowFunai = 0, RowJionji = 1, RowOutOfService = 2, RowNextMuseum = 3, RowNextHoncho3 = 4, RowNextWards = 5, RowNextStation = 6, RowStopping = 7;

        [Header("Doors (Bus.json doors)")]
        public Transform doorFront, doorMid;
        public Vector3 frontHingeAxis = Vector3.up; public float frontOpenAngle = 88f;
        public Vector3 midOut = new Vector3(-0.065f, 0f, 0f), midSlide = new Vector3(0f, 0f, 1.12f);
        [Header("Signs (8-row atlas, pitch 0.125)")]
        public Renderer[] destSigns = new Renderer[0];
        public int destAuthoredRow = 0;
        public Renderer nextStop;
        public int nextAuthoredRow = 3;
        public float rowPitch = 0.125f;
        [Header("Stop buttons")]
        public Renderer[] stopButtons = new Renderer[0];
        public Material buttonOff, buttonOn;
        [Header("Figures and body")]
        public GameObject[] passengers = new GameObject[0];
        public Transform body;
        public float kneelDrop = 0.07f;
        [Header("Cabin")]
        public IwSeatAnchor[] seats = new IwSeatAnchor[0];
        [Tooltip("Seat index each passenger figure sits on (-1 none).")] public int[] passengerSeat = new int[0];
        public Collider boardHotspot, exitHotspot, icHotspot;
        public Collider[] buttonHotspots = new Collider[0];
        public Transform boardPoint, exitPoint;

        public float Front01 { get; private set; }
        public float Mid01 { get; private set; }
        public int Destination { get; private set; } = -1;
        public int NextStopRow { get; private set; } = -1;
        public bool StopLamps { get; private set; }
        public int Passengers { get; private set; } = -1;
        public float Kneel01 { get; private set; }
        public IwSeatAnchor[] Seats { get { return seats; } }

        public void SetDoors(float front01, float mid01) { Front01 = Mathf.Clamp01(front01); Mid01 = Mathf.Clamp01(mid01); }
        public void SetDestination(int row) { Destination = row; }
        public void SetNextStop(int row) { NextStopRow = row; }
        public void SetStopLamps(bool on) { StopLamps = on; }
        public void SetPassengers(int n) { Passengers = n; }
        public void SetKneel(float t01) { Kneel01 = Mathf.Clamp01(t01); }
        /// <summary>Is seat i taken by a passenger figure that is shown?</summary>
        public bool SeatTaken(int i) { for (int k = 0; k < passengerSeat.Length && k < Mathf.Max(0, Passengers); k++) if (passengerSeat[k] == i) return true; return false; }
    }
}
