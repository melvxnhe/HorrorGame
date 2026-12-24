// IwBusRig.cs  -  the moving parts and signs of the community bus body (Design/Transit/RUNTIME_CONTRACT.md; model by
// Tools/world/transit/bus_build.py, Bus.json; prefab by IwWorldBuilder.Traffic). Owner: Iwatsuki engineer.
// Rows of Transit_BusDest/bus_atlas.json: 0 府内一丁目, 1 慈恩寺観音, 2 回送, 3-6 つぎは 岩槻人形博物館 / 本町三丁目 / 岩槻区役所入口 / 岩槻駅, 7 とまります.
//   Doors    front: swings out about its hinge (pivot in vehicle axes, Bus.json doors.front); middle: plug-slide, steps out to the kerb
//            side for the first midOutShare of the travel, then slides forward (doors.mid.openPath).
//   Signs    a row of the LED atlas is shown by a MaterialPropertyBlock _MainTex_ST offset (0, (authoredRow - row) * rowPitch): no material
//            copies; the Standard shader samples the emission map with the same UV, so the lit text follows. Row -1 hides the sign.
//   Lamps    the stop buttons swap between the unlit and the lit material (emissive only, no Light: §10.3 step 13).
//   Kneel    the body drops kneelDrop on its pivot; the wheel pivots (children of the body) rise by the same amount so they stay on the road.
// No per-frame allocation: the material arrays and the property block are made once (Init), every setter returns early when nothing changed.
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
        [Tooltip("Share of the middle door's travel spent stepping out (0.5 s of 2.0 s).")] public float midOutShare = 0.25f;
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
        [Tooltip("Wheel pivots under the body: they rise while the body kneels, so they stay on the road.")] public Transform[] wheels = new Transform[0];
        public float kneelDrop = 0.07f;
        [Header("Cabin")]
        public IwSeatAnchor[] seats = new IwSeatAnchor[0];
        [Tooltip("Seat index each passenger figure sits on (-1 none).")] public int[] passengerSeat = new int[0];
        public Collider boardHotspot, exitHotspot, icHotspot;
        public Collider[] buttonHotspots = new Collider[0];
        public Transform boardPoint, exitPoint;
        public IwCabin cabin;
        [Tooltip("The body's solid box collider (the game may switch it off while the player sits inside, so the view ray reaches the cabin hotspots).")]
        public Collider bodyCollider;

        public float Front01 { get; private set; }
        public float Mid01 { get; private set; }
        public int Destination { get; private set; } = -1;
        public int NextStopRow { get; private set; } = -1;
        public bool StopLamps { get; private set; }
        public int Passengers { get; private set; } = -1;
        public float Kneel01 { get; private set; }
        public IwSeatAnchor[] Seats { get { return seats; } }
        public Collider BoardHotspot { get { return boardHotspot; } }
        public Collider ExitHotspot { get { return exitHotspot; } }
        public Collider ICHotspot { get { return icHotspot; } }
        public Collider[] ButtonHotspots { get { return buttonHotspots; } }

        MaterialPropertyBlock mpb;
        bool init;
        Quaternion front0; Vector3 mid0, body0;
        Vector3[] wheel0;
        Material[][] btnOff, btnOn;
        int lampState = -1;
        static readonly int StId = Shader.PropertyToID("_MainTex_ST");

        void Init()
        {
            if (init) return;
            init = true;
            mpb = new MaterialPropertyBlock();
            if (doorFront != null) front0 = doorFront.localRotation;
            if (doorMid != null) mid0 = doorMid.localPosition;
            if (body != null) body0 = body.localPosition;
            wheel0 = new Vector3[wheels.Length];
            for (int i = 0; i < wheels.Length; i++) if (wheels[i] != null) wheel0[i] = wheels[i].localPosition;
            btnOff = new Material[stopButtons.Length][]; btnOn = new Material[stopButtons.Length][];
            for (int i = 0; i < stopButtons.Length; i++)
            {
                var r = stopButtons[i]; if (r == null) continue;
                var off = r.sharedMaterials; var on = r.sharedMaterials;
                for (int k = 0; k < off.Length; k++)
                {
                    if (off[k] == buttonOn) off[k] = buttonOff;          // a prefab saved lit
                    if (on[k] == buttonOff && buttonOn != null) on[k] = buttonOn;
                }
                btnOff[i] = off; btnOn[i] = on;
            }
        }

        /// <summary>Doors closed, standing up, lamps off, signs on their authored rows (a pooled body taken again).</summary>
        public void ResetPose()
        {
            SetDoors(0f, 0f); SetKneel(0f); SetStopLamps(false);
        }

        /// <summary>0 closed .. 1 open for the front (swing) and middle (plug-slide) door.</summary>
        public void SetDoors(float front01, float mid01)
        {
            Init();
            front01 = Mathf.Clamp01(front01); mid01 = Mathf.Clamp01(mid01);
            if (front01 != Front01 || !posed)
            {
                Front01 = front01;
                if (doorFront != null) doorFront.localRotation = front0 * Quaternion.AngleAxis(frontOpenAngle * front01, frontHingeAxis);
            }
            if (mid01 != Mid01 || !posed)
            {
                Mid01 = mid01;
                if (doorMid != null)
                {
                    float sh = Mathf.Clamp(midOutShare, 0.01f, 0.99f);
                    float a = Mathf.Clamp01(mid01 / sh), b = Mathf.Clamp01((mid01 - sh) / (1f - sh));
                    doorMid.localPosition = mid0 + midOut * a + midSlide * b;
                }
            }
            posed = true;
            if (cabin != null) cabin.SetOuterDoor(Mathf.Max(Front01, Mid01));
        }
        bool posed;

        /// <summary>Destination row on the front, side and rear signs (0 府内一丁目, 1 慈恩寺観音, 2 回送; -1 dark).</summary>
        public void SetDestination(int row)
        {
            if (row == Destination) return;
            Init();
            Destination = row;
            for (int i = 0; i < destSigns.Length; i++) ShowRow(destSigns[i], destAuthoredRow, row);
        }

        /// <summary>Next-stop display row (3-6 つぎは ..., 7 とまります; -1 dark).</summary>
        public void SetNextStop(int row)
        {
            if (row == NextStopRow) return;
            Init();
            NextStopRow = row;
            ShowRow(nextStop, nextAuthoredRow, row);
        }

        void ShowRow(Renderer r, int authored, int row)
        {
            if (r == null) return;
            bool on = row >= 0;
            if (r.enabled != on) r.enabled = on;
            if (!on) return;
            r.GetPropertyBlock(mpb);
            mpb.SetVector(StId, new Vector4(1f, 1f, 0f, (authored - row) * rowPitch));
            r.SetPropertyBlock(mpb);
        }

        /// <summary>The stop buttons' lamps (とまります: someone pressed one).</summary>
        public void SetStopLamps(bool on)
        {
            Init();
            StopLamps = on;
            int st = on ? 1 : 0;
            if (st == lampState) return;
            lampState = st;
            for (int i = 0; i < stopButtons.Length; i++)
            {
                var r = stopButtons[i]; var arr = on ? btnOn[i] : btnOff[i];
                if (r != null && arr != null) r.sharedMaterials = arr;
            }
        }

        /// <summary>Shows the first n passenger figures (0-3).</summary>
        public void SetPassengers(int n)
        {
            if (n == Passengers) return;
            Passengers = n;
            for (int i = 0; i < passengers.Length; i++)
            {
                var p = passengers[i]; if (p == null) continue;
                bool on = i < n;
                if (p.activeSelf != on) p.SetActive(on);
            }
        }

        /// <summary>0 standing .. 1 kneeling (the body down by kneelDrop, the wheels left on the road).</summary>
        public void SetKneel(float t01)
        {
            Init();
            t01 = Mathf.Clamp01(t01);
            if (t01 == Kneel01 && kneelPosed) return;
            Kneel01 = t01; kneelPosed = true;
            float d = kneelDrop * t01;
            if (body != null) body.localPosition = body0 + Vector3.down * d;
            for (int i = 0; i < wheels.Length; i++) if (wheels[i] != null) wheels[i].localPosition = wheel0[i] + Vector3.up * d;
        }
        bool kneelPosed;

        /// <summary>Switches the body's solid box collider (see bodyCollider).</summary>
        public void SetBodySolid(bool solid) { if (bodyCollider != null && bodyCollider.enabled != solid) bodyCollider.enabled = solid; }

        /// <summary>Is seat i taken by a passenger figure that is shown?</summary>
        public bool SeatTaken(int i) { for (int k = 0; k < passengerSeat.Length && k < Mathf.Max(0, Passengers); k++) if (passengerSeat[k] == i) return true; return false; }

        /// <summary>The bus_n seat with this id (null when unknown).</summary>
        public IwSeatAnchor Seat(string id)
        {
            for (int i = 0; i < seats.Length; i++) if (seats[i] != null && seats[i].id == id) return seats[i];
            return null;
        }

        /// <summary>The first seat (in Bus.json order) no shown passenger figure uses, or null.</summary>
        public IwSeatAnchor FreeSeat()
        {
            for (int i = 0; i < seats.Length; i++) if (seats[i] != null && !SeatTaken(i)) return seats[i];
            return null;
        }
    }
}
