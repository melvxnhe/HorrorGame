// AutoDoor.cs  -  automatic sliding door (the café entrance, CAFE_DESIGN §7: cafe_door_outer / cafe_door_inner) (Phase C, PLAN C2;
// RP R5.4). Opens while the player is within `radius` of this transform, unless locked (night: 準備中). Not an Interactable.
// A closing leaf that would touch the player stops (RP R5.4). One distance test per frame; leaves move only while needed.
// A locked door still lets out a player who stands between it and another locked automatic door (the café's wind lobby, when an evening
// save made there loads into the closed night café, FR-2).
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class AutoDoor : MonoBehaviour, IGameStateful
    {
        public Transform[] leaves = new Transform[0];
        [Tooltip("Open offset per leaf (parent space), same length as leaves.")] public Vector3[] openOffsets = new Vector3[0];
        [Tooltip("Sensor radius in metres around this transform.")] public float radius = 1.6f;
        [Tooltip("Seconds for a full open or close.")] public float duration = 0.8f;
        public bool locked;
        [Tooltip("Optional; empty = the GameRoot's player.")] public GamePlayer player;

        bool inited;
        Vector3[] closed;
        Collider[] cols;
        float t;                 // 0 closed .. 1 open
        int dir;                 // 1 opening, -1 closing, 0 at rest

        /// <summary>A leaf starts to move: (door, opening). InteractionAudio plays the motor; a restore is silent.</summary>
        public static event System.Action<AutoDoor, bool> Moving;
        static readonly List<AutoDoor> all = new List<AutoDoor>();

        public float OpenAmount { get { return t; } }
        public bool IsOpen { get { return t > 0.999f; } }

        void Awake() { Init(); }
        void OnEnable() { if (!all.Contains(this)) all.Add(this); }
        void OnDisable() { all.Remove(this); }
        public void Init()
        {
            if (inited) return; inited = true;
            if (leaves == null) leaves = new Transform[0];
            closed = new Vector3[leaves.Length];
            var all = new System.Collections.Generic.List<Collider>();
            for (int i = 0; i < leaves.Length; i++)
                if (leaves[i] != null) { closed[i] = leaves[i].localPosition; all.AddRange(InteractionUtil.SolidColliders(leaves[i])); }
            cols = all.ToArray();
        }

        /// <summary>True when the sensor sees the player (horizontal distance, 2.5 m vertical window).</summary>
        public bool Senses()
        {
            var p = player != null ? player : InteractionUtil.Player();
            if (p == null || (locked && !Caught(p.transform.position))) return false;
            Vector3 d = p.transform.position - transform.position;
            if (Mathf.Abs(d.y) > 2.5f) return false;
            d.y = 0f;
            return d.sqrMagnitude <= radius * radius;
        }

        /// <summary>`p` is shut in between this door and another locked automatic door, and this one is the way out (its far side is not
        /// indoors). No allocation; asked only while this door is locked.</summary>
        bool Caught(Vector3 p)
        {
            Vector3 here = transform.position;
            for (int i = 0; i < all.Count; i++)
            {
                var o = all[i];
                if (o == null || o == this || !o.locked) continue;
                Vector3 d = o.transform.position - here;
                if (Mathf.Abs(d.y) > 1f) continue;
                d.y = 0f;
                float len = d.magnitude;
                if (len < 0.5f || len > 4f) continue;
                d /= len;
                Vector3 l = p - here; l.y = 0f;
                float along = Vector3.Dot(l, d);
                if (along <= 0f || along >= len || (l - d * along).sqrMagnitude > 4f) continue;
                if (!Iwatsuki.IwIndoorZone.Inside(here - d * 1.5f)) return true;
            }
            return false;
        }

        public void Step(float dt)
        {
            Init();
            float target = Senses() ? 1f : 0f;
            if (Mathf.Approximately(t, target)) { dir = 0; return; }
            int way = target > t ? 1 : -1;
            if (way != dir) { dir = way; var h = Moving; if (h != null) h(this, way > 0); }
            float prev = t;
            t = Mathf.MoveTowards(t, target, dt / Mathf.Max(1e-3f, duration));
            Apply();
            if (target < prev && InteractionUtil.OverlapsPlayer(player != null ? player : InteractionUtil.Player(), cols)) { t = prev; Apply(); }
        }

        void Apply()
        {
            float k = InteractionUtil.EaseOut(t) * 0.5f + t * 0.5f;    // soft start, near-linear travel
            for (int i = 0; i < leaves.Length; i++)
                if (leaves[i] != null) leaves[i].localPosition = closed[i] + (i < openOffsets.Length ? openOffsets[i] : Vector3.zero) * k;
        }

        void Update() { Step(Time.deltaTime); }

        public void SetLocked(bool value) { locked = value; }

        public string CaptureState() { return "l=" + InteractionUtil.B(locked); }
        public void RestoreState(string state) { Init(); locked = InteractionUtil.GetBool(state, "l", locked); t = 0f; dir = 0; Apply(); }
    }
}
