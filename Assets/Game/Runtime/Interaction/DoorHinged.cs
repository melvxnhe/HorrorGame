// DoorHinged.cs  -  hinged door / locker door / fridge door (Phase C, PLAN C2; RP R5.4: press to toggle, 90 degrees in 0.6 s,
// ease-out; locked doors rattle and show "Locked"; a key in the pockets unlocks on use, RP R6 "context use").
// The leaf rotates about its own up axis from its closed pose (the pose it has in the built scene). openAngle's sign gives the
// swing direction; with swingBothWays the sign is chosen at each opening so the leaf swings AWAY from the player.
// Never pushes the player (RP R5.4): after every step the leaf's colliders are tested against the player's capsule; if they
// overlap, the step is undone and the leaf waits there; it goes on when the player steps back, and the next press reverses it (01-3).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class DoorHinged : Interactable, IGameStateful
    {
        [Tooltip("The moving part; its pivot is the hinge. Empty = this transform.")] public Transform leaf;
        [Tooltip("Open angle in degrees about the leaf's up axis; the sign is the swing direction.")] public float openAngle = 90f;
        [Tooltip("Seconds for a full swing (RP R5.4: 0.6).")] public float duration = 0.6f;
        public bool locked;
        [Tooltip("Pocket item that unlocks this door when the player uses it (kept in the pockets).")] public string keyItemId = "";
        [Tooltip("Swing doors: choose the direction away from the player at each opening.")] public bool swingBothWays;

        bool inited, open, moving, blocked;
        Quaternion closedRot;
        Collider[] cols;
        Vector3 widthLocal;                 // hinge -> free edge, in the leaf's closed local frame
        float angle, from, to, u, sign = 1f, rattle;
        GamePlayer lastPlayer;

        public bool IsOpen { get { return open; } }
        public bool IsMoving { get { return moving; } }
        public float Angle { get { return angle; } }
        public override bool Locked { get { return locked; } }
        protected override string DefaultVerb { get { return "Open"; } }
        public override string Prompt
        {
            get
            {
                if (locked) return !string.IsNullOrEmpty(keyItemId) && GameState.HasItem(keyItemId) ? "Unlock" : lockedPrompt;
                return open ? "Close" : Verb;
            }
        }

        void Awake() { Init(); }

        public void Init()
        {
            if (inited) return;
            inited = true;
            if (leaf == null) leaf = transform;
            closedRot = leaf.localRotation;
            cols = InteractionUtil.SolidColliders(leaf);
            // free-edge direction from the leaf's renderer bounds (hinge = leaf pivot)
            Bounds b = new Bounds(leaf.position, Vector3.zero); bool any = false;
            foreach (var r in leaf.GetComponentsInChildren<Renderer>(true)) { if (!any) { b = r.bounds; any = true; } else b.Encapsulate(r.bounds); }
            if (!any) foreach (var c in cols) { if (!any) { b = c.bounds; any = true; } else b.Encapsulate(c.bounds); }
            Vector3 w = b.center - leaf.position; w -= Vector3.Project(w, leaf.up);
            if (w.sqrMagnitude < 1e-6f) w = leaf.right * 0.4f;
            widthLocal = Quaternion.Inverse(leaf.rotation) * w;
        }

        public override void Interact(Interactor who)
        {
            Init();
            lastPlayer = InteractionUtil.Player(who);
            if (locked)
            {
                if (!string.IsNullOrEmpty(keyItemId) && GameState.HasItem(keyItemId))
                {
                    locked = false; Raise("unlock");
                    if (GameHud.I != null) GameHud.I.Toast("Used: " + ItemDatabase.NameOf(keyItemId));
                }
                else { rattle = 0.3f; Raise("locked"); return; }
            }
            SetOpen(!open, true);
        }

        /// <summary>Requests open/closed. animate = false snaps (restore, tests).</summary>
        public void SetOpen(bool value, bool animate)
        {
            Init();
            if (value && !open && swingBothWays) sign = ChooseSign();
            else if (value && !open) sign = Mathf.Sign(openAngle) == 0f ? 1f : Mathf.Sign(openAngle);
            open = value;
            float target = open ? sign * Mathf.Abs(openAngle) : 0f;
            Raise(open ? "open" : "close");
            if (!animate || duration <= 0f) { angle = target; moving = false; Apply(angle); return; }
            from = angle; to = target; u = 0f; blocked = false; moving = !Mathf.Approximately(from, to);
        }

        float ChooseSign()
        {
            var p = lastPlayer != null ? lastPlayer : InteractionUtil.Player();
            if (p == null) return Mathf.Sign(openAngle) == 0f ? 1f : Mathf.Sign(openAngle);
            Quaternion closedWorld = (leaf.parent != null ? leaf.parent.rotation : Quaternion.identity) * closedRot;
            Vector3 up = closedWorld * Vector3.up;
            Vector3 w = closedWorld * widthLocal;
            Vector3 moveDir = Vector3.Cross(up, w);                 // where the free edge goes for a positive angle
            Vector3 toPlayer = p.transform.position - leaf.position;
            float s = Vector3.Dot(moveDir, toPlayer) > 0f ? -1f : 1f;  // swing away from the player
            return s * Mathf.Sign(openAngle == 0f ? 1f : openAngle);
        }

        void Apply(float a) { leaf.localRotation = closedRot * Quaternion.Euler(0f, a, 0f); }

        /// <summary>Advances the swing and the locked rattle by dt seconds (Update calls it; tests call it directly).</summary>
        public void Step(float dt)
        {
            if (rattle > 0f)
            {
                rattle -= dt;
                float r = rattle > 0f ? Mathf.Sin(rattle * 80f) * 1.2f * (rattle / 0.3f) : 0f;   // 1.2 degree shake, 0.3 s
                if (!moving) Apply(angle + r);
            }
            if (!moving) return;
            float span = Mathf.Max(1e-3f, Mathf.Abs(to - from) / Mathf.Max(1e-3f, Mathf.Abs(openAngle)) * duration);
            float prevU = u, prev = angle;
            u = Mathf.Min(1f, u + dt / span);
            angle = Mathf.Lerp(from, to, InteractionUtil.EaseOut(u));
            Apply(angle);
            var p = lastPlayer != null ? lastPlayer : InteractionUtil.Player();
            if (InteractionUtil.OverlapsPlayer(p, cols))
            {
                angle = prev; u = prevU; Apply(angle);               // wait, never push the player (RP R5.4); tried again next frame
                if (!blocked) { blocked = true; Raise("blocked"); }   // once per swing
                return;
            }
            if (u >= 1f) moving = false;
        }

        void Update() { if (moving || rattle > 0f) Step(Time.deltaTime); }

        // ---- IGameStateful: o = open, l = locked, s = swing sign
        public string CaptureState() { return "o=" + InteractionUtil.B(open) + ";l=" + InteractionUtil.B(locked) + ";s=" + InteractionUtil.F(sign); }
        public void RestoreState(string state)
        {
            Init();
            locked = InteractionUtil.GetBool(state, "l", locked);
            sign = InteractionUtil.GetFloat(state, "s", sign);
            open = InteractionUtil.GetBool(state, "o", open);
            angle = open ? sign * Mathf.Abs(openAngle) : 0f; moving = false; rattle = 0f;
            Apply(angle);
        }
    }
}
