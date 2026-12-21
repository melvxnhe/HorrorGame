// Drawer.cs  -  drawer / till drawer (Phase C, PLAN C2; RP R5.5: press to toggle, 0.35 s slide; contents are separate
// interactables). Waits instead of pushing the player and goes on when they step back (RP R5.4, 01-3).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class Drawer : Interactable, IGameStateful
    {
        [Tooltip("The moving body. Empty = this transform.")] public Transform body;
        [Tooltip("Local offset (body parent space) of the open pose.")] public Vector3 openOffset = new Vector3(0f, 0f, 0.3f);
        public float duration = 0.35f;
        [Tooltip("Open when the scene starts (café night dressing: the empty till, CD§6). A saved state overrides it.")] public bool startOpen;

        bool inited, open, moving, blocked;
        Vector3 closedPos;
        Collider[] cols;
        float t, from, to, u;
        GamePlayer lastPlayer;

        public bool IsOpen { get { return open; } }
        public bool IsMoving { get { return moving; } }
        public float OpenAmount { get { return t; } }
        protected override string DefaultVerb { get { return "Open"; } }
        public override string Prompt { get { return open ? "Close" : Verb; } }

        void Awake() { Init(); }
        public void Init()
        {
            if (inited) return; inited = true;
            if (body == null) body = transform;
            closedPos = body.localPosition;
            cols = InteractionUtil.SolidColliders(body);
            if (startOpen) { open = true; t = 1f; Apply(); }
        }

        public override void Interact(Interactor who) { Init(); lastPlayer = InteractionUtil.Player(who); SetOpen(!open, true); }

        public void SetOpen(bool value, bool animate)
        {
            Init();
            open = value; Raise(open ? "open" : "close");
            float target = open ? 1f : 0f;
            if (!animate || duration <= 0f) { t = target; moving = false; Apply(); return; }
            from = t; to = target; u = 0f; blocked = false; moving = !Mathf.Approximately(from, to);
        }

        void Apply() { body.localPosition = closedPos + openOffset * t; }

        public void Step(float dt)
        {
            if (!moving) return;
            float span = Mathf.Max(1e-3f, Mathf.Abs(to - from) * duration);
            float prevU = u, prev = t;
            u = Mathf.Min(1f, u + dt / span);
            t = Mathf.Lerp(from, to, InteractionUtil.EaseOut(u));
            Apply();
            if (open && InteractionUtil.OverlapsPlayer(lastPlayer != null ? lastPlayer : InteractionUtil.Player(), cols)) { t = prev; u = prevU; Apply(); if (!blocked) { blocked = true; Raise("blocked"); } return; }
            if (u >= 1f) moving = false;
        }

        void Update() { if (moving) Step(Time.deltaTime); }

        public string CaptureState() { return "o=" + InteractionUtil.B(open); }
        public void RestoreState(string state) { Init(); open = InteractionUtil.GetBool(state, "o", open); t = open ? 1f : 0f; moving = false; Apply(); }
    }
}
