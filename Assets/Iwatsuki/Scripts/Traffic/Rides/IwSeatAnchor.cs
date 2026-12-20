// IwSeatAnchor.cs  -  one seat of a ride body (Design/CarRides/BUILD_PROMPT.md 6.4): where a seated player's eye sits, which way they
// face at rest and how far they may look. Placed by generator code (IwWorldBuilder.Traffic ride bodies, the taxi / bus bodies of the
// taxi thread). The transform IS the eye point; its forward is the rest direction (local to the vehicle). Data only: the game's
// CarPassenger reads it. Yaw limits: front passenger 110 deg, rear 120 deg either side; pitch 40 deg up / 50 deg down.
using UnityEngine;

namespace Iwatsuki
{
    public enum IwSeatSide { Left = 0, Right = 1 }

    [DisallowMultipleComponent]
    public sealed class IwSeatAnchor : MonoBehaviour
    {
        [Tooltip("front_left, driver, rear_left, rear_right, bus_<n>")] public string id = "front_left";
        [Tooltip("Look limit either side of the rest direction (deg).")] public float yawLimit = 110f;
        public float pitchUp = 40f, pitchDown = 50f;
        [Tooltip("The door the player uses for this seat.")] public IwSeatSide doorSide = IwSeatSide.Left;
        [Tooltip("The phone may be used in this seat (passenger: yes).")] public bool phoneAllowed = true;
        [Tooltip("Where the player stands after getting out on the door side (vehicle space; the game checks the capsule).")]
        public Vector3 exitLocal = new Vector3(-1.35f, 0f, 0.1f);
        [Tooltip("The door handle collider of this seat (outside), optional.")] public Transform doorHandle;

        public Vector3 Eye { get { return transform.position; } }
        public Quaternion Rest { get { return transform.rotation; } }

#if UNITY_EDITOR
        void OnDrawGizmos()
        {
            Gizmos.color = new Color(0.9f, 0.8f, 0.2f);
            Gizmos.DrawWireSphere(transform.position, 0.08f);
            Gizmos.DrawLine(transform.position, transform.position + transform.forward * 0.4f);
        }
#endif
    }
}
