// PickupItem.cs  -  a takeable key item (Phase C, PLAN C2; RP R5.7, R6). E takes it: with inspectFirst the inspect view opens and
// E there keeps it; otherwise it goes straight to the pockets with a "Took: <name>" toast. At most 6 items (GameState.PocketLimit):
// a full pocket shows "Your pockets are full" and the item stays. A taken item hides its renderers and colliders but stays in the
// scene, so its state ("taken") is captured and restored like any other IGameStateful. Item texts: items.json (ItemDatabase).
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class PickupItem : Interactable, IGameStateful
    {
        [Tooltip("Item id in Assets/Game/Content/items.json.")] public string itemId = "";
        [Tooltip("Open the inspect view first (E there keeps it); false = straight to the pockets.")] public bool inspectFirst = true;

        bool taken;
        static readonly Dictionary<string, PickupItem> registry = new Dictionary<string, PickupItem>();

        public bool Taken { get { return taken; } }
        protected override string DefaultVerb { get { return "Take"; } }
        public override bool CanInteract { get { return base.CanInteract && !taken; } }

        /// <summary>The scene object of an item id (used by the pockets to show a taken item in the inspect view), or null.</summary>
        public static PickupItem Find(string id) { PickupItem p; return id != null && registry.TryGetValue(id, out p) && p != null ? p : null; }

        void OnEnable() { if (!string.IsNullOrEmpty(itemId)) registry[itemId] = this; GameState.Reset += SyncWithPockets; }
        void OnDisable() { PickupItem p; if (itemId != null && registry.TryGetValue(itemId, out p) && p == this) registry.Remove(itemId); GameState.Reset -= SyncWithPockets; }
        void Start() { SyncWithPockets(); }

        /// <summary>Two-way sync with the pockets (review C2-A #1): an item already in the pockets (taken in another scene of the same
        /// day, or restored) is not shown again, and an item that is not in the pockets any more after a state reset (New Game, a load)
        /// shows again. On a load SaveSystem calls RestoreState after the reset, so the saved state of this object still wins.</summary>
        void SyncWithPockets() { bool has = GameState.HasItem(itemId); if (has != taken) SetTaken(has, false); }

        public override void Interact(Interactor who)
        {
            if (taken) return;
            if (GameState.PocketsFull && !GameState.HasItem(itemId)) { if (GameHud.I != null) GameHud.I.Toast("Your pockets are full"); Raise("full"); return; }
            var def = ItemDatabase.Get(itemId);
            if (inspectFirst && InspectView.I != null)
            {
                string title = def != null ? (string.IsNullOrEmpty(def.nameJa) ? def.name : def.name + "  " + def.nameJa) : itemId;
                InspectView.I.Open(transform, title, def != null ? def.transcript : "", true, Take, PutBack, who != null ? who.Eye : null, itemId);
                Raise("inspect");
                return;
            }
            Take();
        }

        void PutBack() { Raise("putback"); }

        /// <summary>Puts the item in the pockets and hides it. False when the pockets are full.</summary>
        public bool Take()
        {
            if (taken) return true;
            if (!GameState.HasItem(itemId) && !GameState.AddItem(itemId)) { if (GameHud.I != null) GameHud.I.Toast("Your pockets are full"); return false; }
            SetTaken(true, true);
            if (GameHud.I != null) GameHud.I.Toast("Took: " + ItemDatabase.NameOf(itemId));
            return true;
        }

        void SetTaken(bool value, bool raise)
        {
            taken = value;
            InteractionUtil.SetVisible(gameObject, !value);
            if (raise) Raise(value ? "take" : "putback");
        }

        public string CaptureState() { return taken ? "taken" : "here"; }
        public void RestoreState(string state) { SetTaken(state == "taken" || GameState.HasItem(itemId), false); }
    }
}
