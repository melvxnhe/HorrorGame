// Inspectable.cs  -  something to look at closely: readables (notice boards, the shift board, the closing list) and inspect-only
// props (newspaper, menu) (Phase C, PLAN C2; RP R5.8; CAFE_DESIGN §7). E opens the inspect view; R shows the English transcript
// crisp on the overlay (so nobody has to read Japanese handwriting through the camcorder smear); with canKeep and an itemId, E in
// the inspect view puts it in the pockets (then it hides like a taken pickup and stays hidden after a load).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class Inspectable : Interactable, IGameStateful
    {
        [Tooltip("Title line of the inspect view (Japanese and/or English).")] public string title = "";
        [TextArea(2, 8)] [Tooltip("English transcript shown on R. Empty = nothing to read.")] public string transcript = "";
        [Tooltip("E in the inspect view keeps it (needs itemId).")] public bool canKeep;
        [Tooltip("Pocket item id when kept (items.json).")] public string itemId = "";

        bool kept;
        public bool Kept { get { return kept; } }
        protected override string DefaultVerb { get { return string.IsNullOrEmpty(transcript) ? "Look" : "Read"; } }
        public override bool CanInteract { get { return base.CanInteract && !kept; } }

        void OnEnable() { GameState.Reset += SyncWithPockets; }
        void OnDisable() { GameState.Reset -= SyncWithPockets; }
        void Start() { SyncWithPockets(); }

        /// <summary>Like PickupItem: what is in the pockets does not lie here too (kept in another scene of the same day), and after New Game
        /// or a load without it, it lies here again. A saved state of this object still wins (RestoreState runs after the reset).</summary>
        void SyncWithPockets()
        {
            if (!canKeep || string.IsNullOrEmpty(itemId)) return;
            bool has = GameState.HasItem(itemId);
            if (has != kept) SetKept(has);
        }

        public override void Interact(Interactor who)
        {
            if (kept) return;
            var d = GameState.Data;
            string key = !string.IsNullOrEmpty(itemId) ? itemId : name;
            if (!d.inspectedItems.Contains(key)) d.inspectedItems.Add(key);
            bool keepable = canKeep && !string.IsNullOrEmpty(itemId);
            if (InspectView.I != null) InspectView.I.Open(transform, title, transcript, keepable, keepable ? (System.Func<bool>)Keep : null, keepable ? (System.Action)PutBack : null, who != null ? who.Eye : null);
            Raise("inspect");
        }

        void PutBack() { Raise("putback"); }

        /// <summary>Into the pockets (inspect view "Keep"). False when the pockets are full.</summary>
        public bool Keep()
        {
            if (kept || string.IsNullOrEmpty(itemId)) return false;
            if (!GameState.HasItem(itemId) && !GameState.AddItem(itemId)) { if (GameHud.I != null) GameHud.I.Toast("Your pockets are full"); return false; }
            SetKept(true);
            if (GameHud.I != null) GameHud.I.Toast("Took: " + ItemDatabase.NameOf(itemId));
            Raise("keep");
            return true;
        }

        void SetKept(bool v) { kept = v; InteractionUtil.SetVisible(gameObject, !v); }

        public string CaptureState() { return canKeep ? (kept ? "kept" : "here") : null; }
        public void RestoreState(string state) { if (canKeep) SetKept(state == "kept" || (!string.IsNullOrEmpty(itemId) && GameState.HasItem(itemId))); }
    }
}
