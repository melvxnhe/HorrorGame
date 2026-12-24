// IwCabin.cs  -  the inside of a ride body (Design/CarRides/BUILD_PROMPT.md 6.4): seats, the parts that move (passenger window glass,
// sun visor, glove box lid, doors), the dash lights (emissive, on at night), the roof lamp (emissive only while a door is open), the
// cabin sound zone (an IwIndoorZone child that lowers the town layer and the street while the player sits inside; off while the window
// or a door is open) and the mirror pictures. No Light components (no flashlight rule, §10.3 step 13; dash and roof lamp are emissive materials only).
// Data and simple poses only: the game (Game.CarCabinControls) owns the interaction and calls the setters. No per-frame allocation.
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public sealed class IwCabin : MonoBehaviour
    {
        public IwSeatAnchor[] seats = new IwSeatAnchor[0];
        [Header("Moving parts (pivots)")]
        public Transform windowGlass;              // passenger (front left) glass: slides down along local -y
        public float windowDrop = 0.42f;
        public Transform visor;                    // passenger sun visor: turns down about local x
        public float visorAngle = -75f;   // negative about +x = down (vehicle axes)
        public Transform gloveLid;                 // glove box lid: turns open about local x
        public float gloveAngle = -60f;
        public Transform doorFrontLeft;            // front left door: swings open about local y (get in / out happens in a fade)
        public float doorAngle = -62f;
        [Header("Lights (emissive only)")]
        public Renderer[] dash = new Renderer[0];
        public Material dashOff, dashOn;
        public Renderer roofLamp;
        public Material roofOff, roofOn;
        [Header("Sound")]
        public IwIndoorZone zone;
        [Tooltip("Street bed, traffic, trains and beats in the closed cabin (dB; the café has -12, the railway carriage -10).")] public float closedDb = -10f;

        [System.NonSerialized] public float window, visorT, gloveT, doorT;   // 0 closed .. 1 open (current pose)
        float outerDoor;                                                     // the sliding or folding doors that a taxi or bus rig poses
        Vector3 glass0; Quaternion visor0, glove0, door0; bool init; int dashState = -1, roofState = -1;

        void Init()
        {
            if (init) return; init = true;
            if (windowGlass != null) glass0 = windowGlass.localPosition;
            if (visor != null) visor0 = visor.localRotation;
            if (gloveLid != null) glove0 = gloveLid.localRotation;
            if (doorFrontLeft != null) door0 = doorFrontLeft.localRotation;
        }

        public IwSeatAnchor Seat(string id)
        {
            for (int i = 0; i < seats.Length; i++) if (seats[i] != null && seats[i].id == id) return seats[i];
            return null;
        }

        /// <summary>Poses the moving parts (0..1 each) and the lamps. The zone is off while the window or a door is more than a quarter open.</summary>
        public void Pose(float windowOpen, float visorDown, float gloveOpen, float doorOpen)
        {
            Init();
            window = Mathf.Clamp01(windowOpen); visorT = Mathf.Clamp01(visorDown); gloveT = Mathf.Clamp01(gloveOpen); doorT = Mathf.Clamp01(doorOpen);
            if (windowGlass != null) windowGlass.localPosition = glass0 + Vector3.down * (windowDrop * window);
            if (visor != null) visor.localRotation = visor0 * Quaternion.Euler(visorAngle * visorT, 0f, 0f);
            if (gloveLid != null) gloveLid.localRotation = glove0 * Quaternion.Euler(gloveAngle * gloveT, 0f, 0f);
            if (doorFrontLeft != null) doorFrontLeft.localRotation = door0 * Quaternion.Euler(0f, doorAngle * doorT, 0f);
            ZoneState();
            SetRoof(doorT > 0.02f);
        }

        /// <summary>The widest open door of the taxi or bus around this cabin (its rig, every pose): with it the street comes in.</summary>
        public void SetOuterDoor(float open01) { if (open01 == outerDoor) return; outerDoor = open01; ZoneState(); }

        void ZoneState()
        {
            if (zone == null) return;
            bool z = window < 0.25f && doorT < 0.25f && outerDoor < 0.25f;
            if (zone.enabled != z) zone.enabled = z;
        }

        public void SetDash(bool on)
        {
            int st = on ? 1 : 0;
            if (st == dashState) return;
            dashState = st;
            var m = on ? dashOn : dashOff;
            if (m == null) return;
            for (int i = 0; i < dash.Length; i++) if (dash[i] != null) dash[i].sharedMaterial = m;
        }

        public void SetRoof(bool on)
        {
            int st = on ? 1 : 0;
            if (st == roofState || roofLamp == null) return;
            roofState = st;
            var m = on ? roofOn : roofOff;
            if (m != null) roofLamp.sharedMaterial = m;
        }

        /// <summary>The cabin zone counts for the town sound layer and the street only while a player sits inside (the game switches it).
        /// The cut is set here, so the vehicle prefabs keep their zones as they are (FR-411).</summary>
        public void SetOccupied(bool occupied)
        {
            if (zone == null) return;
            zone.bedOffsetDb = closedDb;
            zone.gameObject.SetActive(occupied);
        }
    }
}
