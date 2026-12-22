// Phase C (café fixes C1, request R1): a motion-sensor light, e.g. the café's staff corridor light (cafe_corr_sensor).
// Sits on the sensor's trigger box. When the player's feet are inside the box it switches its light on after a short
// delay (a cheap sensor feel), and off again some seconds after the player left. A light that is already on when the
// scene starts (the café is open in the evening) is left alone. Polls the box in its local space (C2-A #9), no physics callbacks:
// the player is a CharacterController without a Rigidbody.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class MotionLight : MonoBehaviour
    {
        public Light target;
        [Tooltip("Seconds from entering the zone to the light coming on.")] public float onDelay = 1.2f;
        [Tooltip("Seconds the light stays on after the player left the zone.")] public float holdSeconds = 20f;

        BoxCollider zone;
        bool managed;
        float inside, outside;

        void Start() { Restart(); }

        /// <summary>Takes the light as it is now for its start state (CafeHours: the café has opened or closed for the night, FR-261).</summary>
        public void Restart()
        {
            inside = outside = 0f;
            zone = GetComponent<BoxCollider>();
            managed = target != null && zone != null && !target.enabled;   // only lights that start off are sensor driven
        }

        void Update()
        {
            if (!managed) return;
            var root = GameRoot.I;
            var p = root != null ? root.Player as Component : null;
            if (p == null) return;
            bool isIn = Contains(zone, p.transform.position + Vector3.up * 0.1f);
            if (isIn) { outside = 0f; inside += Time.deltaTime; if (!target.enabled && inside >= onDelay) target.enabled = true; }
            else { inside = 0f; if (target.enabled) { outside += Time.deltaTime; if (outside >= holdSeconds) target.enabled = false; } }
        }

        /// <summary>True when the world point lies inside the box collider, tested in the box's local space (review C2-A #9: the
        /// corridor box is turned by yaw 145, and its world AABB reached about 0.8 m into the rooms beside the corridor).</summary>
        public static bool Contains(BoxCollider box, Vector3 world)
        {
            if (box == null) return false;
            Vector3 lp = box.transform.InverseTransformPoint(world) - box.center, h = box.size * 0.5f;
            return Mathf.Abs(lp.x) <= h.x && Mathf.Abs(lp.y) <= h.y && Mathf.Abs(lp.z) <= h.z;
        }
    }
}
