// IwTaxiRig.cs  -  the moving parts and lit signs of a taxi body (Design/Transit/RUNTIME_CONTRACT.md; models by
// Tools/world/transit/taxi_build.py, prefab by IwWorldBuilder.Traffic). Dashboard sign rows (空車 / 賃走 / 割増 / 迎車), the meter digits,
// the rear-left sliding door. Rows and digits are switched by a MaterialPropertyBlock UV offset (no material copies, no allocation).
using UnityEngine;

namespace Iwatsuki
{
    public enum IwTaxiSign { Vacant = 0, Hired = 1, Night = 2, PickUp = 3, Off = 4 }   // 空車, 賃走, 割増, 迎車, dark

    [DisallowMultipleComponent]
    public sealed class IwTaxiRig : MonoBehaviour
    {
        [Header("Dashboard sign (4-row atlas, row 0 authored on the mesh)")]
        public Renderer dashSign;
        public float rowPitch = 0.25f;
        [Header("Meter digits (Meter_Digit0 = ones), 13-cell atlas '0123456789,¥ '")]
        public Renderer[] digits = new Renderer[0];
        public int cellCount = 13;
        [Header("Rear-left sliding door: out along axisOut, then back along axisBack (vehicle space)")]
        public Transform door;
        public Vector3 axisOut = new Vector3(-1f, 0f, 0f), axisBack = new Vector3(0f, 0f, -1f);
        public float openOut = 0.05f, openBack = 0.75f;
        [Header("Cabin")]
        public IwSeatAnchor rearSeat;
        public Collider doorHotspot, payHotspot;
        public Renderer roofSign;
        public IwCabin cabin;
        [Tooltip("The body's solid box collider (the game may switch it off while the player sits inside, so the view ray reaches the pay screen).")]
        public Collider bodyCollider;

        public IwTaxiSign Sign { get; private set; } = (IwTaxiSign)(-1);
        public float Door01 { get; private set; }
        public int Fare { get; private set; } = int.MinValue;
        public IwSeatAnchor RearSeat { get { return rearSeat; } }
        public Collider DoorHotspot { get { return doorHotspot; } }
        public Collider PayHotspot { get { return payHotspot; } }

        MaterialPropertyBlock mpb;
        Vector3 door0; bool doorInit;
        static readonly int StId = Shader.PropertyToID("_MainTex_ST");
        static readonly char[] Cells = "0123456789,¥ ".ToCharArray();

        public void SetSign(IwTaxiSign s)
        {
            if (s == Sign) return;
            Sign = s;
            if (dashSign == null) return;
            dashSign.enabled = s != IwTaxiSign.Off;
            if (s == IwTaxiSign.Off) return;
            if (mpb == null) mpb = new MaterialPropertyBlock();
            dashSign.GetPropertyBlock(mpb);
            mpb.SetVector(StId, new Vector4(1f, 1f, 0f, -rowPitch * (int)s));
            dashSign.SetPropertyBlock(mpb);
        }

        /// <summary>Shows the fare on the meter (right-aligned digits, -1 = blank). No allocation.</summary>
        public void SetFare(int yen)
        {
            if (yen == Fare) return;
            Fare = yen;
            if (mpb == null) mpb = new MaterialPropertyBlock();
            int v = yen;
            for (int i = 0; i < digits.Length; i++)
            {
                var r = digits[i]; if (r == null) continue;
                int cell;
                if (yen < 0) cell = 12;                                   // blank
                else if (i > 0 && v == 0) cell = 12;
                else { cell = v % 10; v /= 10; }
                r.GetPropertyBlock(mpb);
                mpb.SetVector(StId, new Vector4(1f, 1f, cell / (float)cellCount, 0f));
                r.SetPropertyBlock(mpb);
            }
        }

        /// <summary>0 closed .. 1 open: the first 15 % pops the door out, the rest slides it back.</summary>
        public void SetDoor(float open01)
        {
            Door01 = Mathf.Clamp01(open01);
            if (cabin != null) cabin.SetOuterDoor(Door01);
            if (door == null) return;
            if (!doorInit) { door0 = door.localPosition; doorInit = true; }
            float a = Mathf.Clamp01(Door01 / 0.15f), b = Mathf.Clamp01((Door01 - 0.15f) / 0.85f);
            door.localPosition = door0 + axisOut * (openOut * a) + axisBack * (openBack * b);
        }

        /// <summary>Switches the body's solid box collider (see bodyCollider).</summary>
        public void SetBodySolid(bool solid) { if (bodyCollider != null && bodyCollider.enabled != solid) bodyCollider.enabled = solid; }

        public static char Cell(int i) { return Cells[Mathf.Clamp(i, 0, Cells.Length - 1)]; }
    }
}
