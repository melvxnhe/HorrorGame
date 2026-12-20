// SharePort.cs  -  one のりば share port in the world (Design/Scooter/BUILD_PROMPT.md 6.6): the slot poses (a child per slot, on the
// ground, facing the way docked scooters face), a lock LED per slot (green = free to return into, off = a scooter is docked, red =
// blocked) and the sign. Built by GameAssembler.Share from share.json; ShareSystem docks scooters at the slot poses and asks which
// slot a parked scooter stands in. LEDs change only when the model changes (no per-frame work).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class SharePort : MonoBehaviour
    {
        public string portId = "";
        public Transform[] slots = new Transform[0];
        public Renderer[] slotLeds = new Renderer[0];
        public Material ledOff, ledGreen, ledRed;

        public int SlotCount { get { return slots != null ? slots.Length : 0; } }

        /// <summary>The slot whose pose is within radius (m) of the point and whose yaw is within tolerance (deg), or -1.</summary>
        public int SlotAt(Vector3 world, float yaw, float radius, float yawTolerance)
        {
            int best = -1; float bd = radius * radius;
            for (int i = 0; i < SlotCount; i++)
            {
                var s = slots[i]; if (s == null) continue;
                Vector3 d = s.position - world; d.y = 0f;
                float dd = d.sqrMagnitude;
                if (dd > bd) continue;
                if (Mathf.Abs(Mathf.DeltaAngle(s.eulerAngles.y, yaw)) > yawTolerance) continue;
                bd = dd; best = i;
            }
            return best;
        }

        public void Refresh(ShareModel m)
        {
            if (m == null) return;
            for (int i = 0; i < slotLeds.Length; i++)
            {
                var r = slotLeds[i]; if (r == null) continue;
                r.sharedMaterial = m.SlotBlocked(portId, i) ? ledRed : m.Docked(portId, i) != null ? ledOff : ledGreen;
            }
        }
    }
}
