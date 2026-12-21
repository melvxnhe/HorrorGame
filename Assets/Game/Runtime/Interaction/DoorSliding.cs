// DoorSliding.cs  -  sliding door (引き戸 / 襖, toilet doors) (Phase C, PLAN C2; RP R5.4: press to toggle, 0.5 s). The leaf moves
// from its closed local position by openOffset (in the leaf's parent space). Waits instead of pushing the player and
// goes on when they step back (RP R5.4, 01-3).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class DoorSliding : Interactable, IGameStateful
    {
        [Tooltip("The moving part. Empty = this transform.")] public Transform leaf;
        [Tooltip("Local offset (leaf parent space) of the open pose.")] public Vector3 openOffset = new Vector3(0.8f, 0f, 0f);
        [Tooltip("Seconds for the full slide (RP R5.4: 0.5).")] public float duration = 0.5f;
        public bool locked;
        [Tooltip("Pocket item that unlocks this door on use.")] public string keyItemId = "";

        bool inited, open, moving, blocked;
        Vector3 closedPos;
        Collider[] cols;
        float t, from, to, u, rattle;        // t: 0 closed .. 1 open
        GamePlayer lastPlayer;

        public bool IsOpen { get { return open; } }
        public bool IsMoving { get { return moving; } }
        public float OpenAmount { get { return t; } }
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
            if (inited) return; inited = true;
            if (leaf == null) leaf = transform;
            closedPos = leaf.localPosition;
            cols = InteractionUtil.SolidColliders(leaf);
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
                else { rattle = 0.25f; Raise("locked"); return; }
            }
            SetOpen(!open, true);
        }

        public void SetOpen(bool value, bool animate)
        {
            Init();
            open = value; Raise(open ? "open" : "close");
            float target = open ? 1f : 0f;
            if (!animate || duration <= 0f) { t = target; moving = false; Apply(t, 0f); return; }
            from = t; to = target; u = 0f; blocked = false; moving = !Mathf.Approximately(from, to);
        }

        void Apply(float k, float shake) { leaf.localPosition = closedPos + openOffset * k + (shake != 0f ? openOffset.normalized * shake : Vector3.zero); }

        public void Step(float dt)
        {
            if (rattle > 0f)
            {
                rattle -= dt;
                if (!moving) Apply(t, rattle > 0f ? Mathf.Sin(rattle * 90f) * 0.004f : 0f);
            }
            if (!moving) return;
            float span = Mathf.Max(1e-3f, Mathf.Abs(to - from) * duration);
            float prevU = u, prev = t;
            u = Mathf.Min(1f, u + dt / span);
            t = Mathf.Lerp(from, to, InteractionUtil.EaseOut(u));
            Apply(t, 0f);
            var p = lastPlayer != null ? lastPlayer : InteractionUtil.Player();
            if (InteractionUtil.OverlapsPlayer(p, cols)) { t = prev; u = prevU; Apply(t, 0f); if (!blocked) { blocked = true; Raise("blocked"); } return; }
            if (u >= 1f) moving = false;
        }

        void Update() { if (moving || rattle > 0f) Step(Time.deltaTime); }

        public string CaptureState() { return "o=" + InteractionUtil.B(open) + ";l=" + InteractionUtil.B(locked); }
        public void RestoreState(string state)
        {
            Init();
            locked = InteractionUtil.GetBool(state, "l", locked);
            open = InteractionUtil.GetBool(state, "o", open);
            t = open ? 1f : 0f; moving = false; rattle = 0f; Apply(t, 0f);
        }
    }
}
