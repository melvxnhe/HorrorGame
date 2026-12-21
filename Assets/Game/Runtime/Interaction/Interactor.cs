// Interactor.cs  -  the player's "hands" (Phase C, PLAN C2; RESEARCH_PHONE_INTERACTION R5). Every frame while
// GameRoot.InteractAllowed: a sphere cast (radius 0.05 m, reach 2.0 m) from the walking camera picks the nearest Interactable whose
// CanInteract is true; a solid non-interactable collider in front stops the cast (no use through walls). Drives FtfCrosshair's
// grey dot and one prompt line "E  Open" (GameInput.KeyLabel of Interact + the object's Prompt; a prompt without a use, such as
// "Locked", has no key). Press = Interact(this); holdToUse objects need a 0.6 s hold with a fill ring unless GameSettings.holdToPress
// (RP R5.3) and say so: "Hold E  Rent" (04-14). The prompt string is rebuilt only when the target, its prompt or the device changes (no
// per-frame allocation).
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class Interactor : MonoBehaviour
    {
        [Header("Wiring (GameAssembler.Interaction)")]
        public GamePlayer player;
        [Tooltip("Ray origin and direction: the walking rig camera. Empty = the player's walking rig.")] public Transform eye;
        public GameHud hud;
        public InspectView inspect;
        public PocketsView pockets;
        [Tooltip("Assets/Game/Content/items.json")] public TextAsset itemsJson;

        [Header("Ray (RP R5.1)")]
        public float reach = 2.0f;
        public float radius = 0.05f;
        public LayerMask mask = ~(1 << 2);           // everything but Ignore Raycast
        [Header("Hold (RP R5.3)")]
        public float holdSeconds = 0.6f;
        /// <summary>When set, only interactables under this transform count (the car cabin while seated, Design/CarRides 6.5).</summary>
        [System.NonSerialized] public Transform restrictTo;

        static readonly RaycastHit[] hits = new RaycastHit[24];
        readonly Dictionary<Collider, Interactable> lookup = new Dictionary<Collider, Interactable>();
        Interactable current;
        string currentPrompt, promptLine, keyLabel;
        bool currentLocked, currentHold, currentKey, holding;
        float holdT;

        /// <summary>Fill of the hold ring while a ride owns the hold (0..1; "Hold E  Skip the ride" in a car). The owner sets it every frame
        /// of the hold and back to 0 at the end (02-15).</summary>
        [System.NonSerialized] public float RideHold;

        public Interactable Current { get { return current; } }
        public Transform Eye { get { return eye != null ? eye : (player != null ? player.Eye : transform); } }
        /// <summary>The prompt line as shown (for tests).</summary>
        public string PromptLine { get { return promptLine; } }
        /// <summary>A prompt the bike shows while the player rides ("E  Get off", "Slow down to get off"; Design/Bike): shown when nothing
        /// is targeted. withKey = prefix the Ride map's Dismount key. Null = none.</summary>
        public void SetRidePrompt(string text, bool withKey)
        {
            if (ReferenceEquals(text, ridePrompt) && withKey == rideWithKey) return;
            ridePrompt = text; rideWithKey = withKey; rideLine = null; rideKey = null;
        }
        string ridePrompt, rideLine, rideKey; bool rideWithKey;
        /// <summary>The ride prompt set now (null: none). A director clears the slot only while it still holds its own prompt.</summary>
        public string RidePrompt { get { return ridePrompt; } }

        void Awake()
        {
            if (player == null) player = GetComponent<GamePlayer>();
            ItemDatabase.EnsureLoaded(itemsJson);
            var r = GameRoot.I; if (r != null && r.Interactor == null) r.Interactor = this;
        }
        void OnEnable() { GameSettings.Changed += OnSettings; GameInput.DeviceChanged += OnSettings; OnSettings(); }
        void OnDisable() { GameSettings.Changed -= OnSettings; GameInput.DeviceChanged -= OnSettings; }
        void OnSettings() { keyLabel = null; currentPrompt = null; rideKey = null; rideLine = null; }      // rebinding, prompt option or device changed: rebuild the line

        string KeyLabel()
        {
            if (keyLabel == null) { GameInput.Ensure(); keyLabel = GameInput.KeyLabel(GameInput.Interact); }
            return keyLabel;
        }

        /// <summary>The Interactable the view ray picks now (null: nothing, out of reach or behind something solid).</summary>
        public Interactable Probe()
        {
            var e = Eye; if (e == null) return null;
            int n = Physics.SphereCastNonAlloc(e.position, radius, e.forward, hits, reach, mask, QueryTriggerInteraction.Collide);
            // insertion sort by distance (n is small)
            for (int i = 1; i < n; i++) { var h = hits[i]; int j = i - 1; while (j >= 0 && hits[j].distance > h.distance) { hits[j + 1] = hits[j]; j--; } hits[j + 1] = h; }
            Transform self = player != null ? player.transform : transform;
            for (int i = 0; i < n; i++)
            {
                var c = hits[i].collider;
                if (c == null || c.transform == self || c.transform.IsChildOf(self)) continue;
                var it = Lookup(c);
                if (it != null && restrictTo != null && !it.transform.IsChildOf(restrictTo)) it = null;
                if (it != null && it.CanInteract) return it;
                if (!c.isTrigger) return null;                          // something solid in front
            }
            return null;
        }

        /// <summary>Interactables were added at run time to colliders that may already be cached as "nothing" (the taxi and bus
        /// hotspots on pooled traffic bodies, Design/Transit RUNTIME_CONTRACT "Game side"): every Interactor drops its cache once.</summary>
        public static void InvalidateLookups() { lookupRevision++; }
        static int lookupRevision;
        int seenRevision;

        Interactable Lookup(Collider c)
        {
            Interactable it;
            if (seenRevision != lookupRevision) { seenRevision = lookupRevision; lookup.Clear(); }
            if (!lookup.TryGetValue(c, out it)) { it = c.GetComponentInParent<Interactable>(); lookup[c] = it; }
            return it;
        }

        /// <summary>Uses an interactable now (tests, scripted beats).</summary>
        public void Use(Interactable it)
        {
            if (it == null || !it.CanInteract) return;
            it.Interact(this);
        }

        void Update()
        {
            var r = GameRoot.I;
            bool allowed = r == null || r.InteractAllowed;
            GameInput.PollDevices();                                                      // keyboard or pad in hand: the key names follow (01-10)
            var t = allowed ? Probe() : null;
            if (t != current) { current = t; holding = false; holdT = 0f; currentPrompt = null; }
            UpdatePrompt(allowed || r.Riding);
            if (hud != null) hud.SetHold(holding ? Mathf.Clamp01(holdT / holdSeconds) : Mathf.Clamp01(RideHold));
            if (t == null || !allowed || GameInput.Interact == null) return;
            if (GameRoot.InputConsumedThisFrame) { holding = false; holdT = 0f; return; }   // C2-A #2: pad A on "Resume" is not also a use

            if (!NeedsHold(t))
            {
                if (GameInput.Interact.WasPressedThisFrame()) Use(t);
                return;
            }
            if (GameInput.Interact.WasPressedThisFrame()) { holding = true; holdT = 0f; }
            if (holding && GameInput.Interact.IsPressed())
            {
                holdT += Time.deltaTime;
                if (holdT >= holdSeconds) { holding = false; holdT = 0f; Use(t); }
            }
            else holding = false;
        }

        /// <summary>The use of `t` is a 0.6 s hold now (not with "Long actions: Single press", not while it is locked).</summary>
        static bool NeedsHold(Interactable t) { return t.holdToUse && !GameSettings.Current.holdToPress && !t.Locked; }

        /// <summary>keyWorks: a ride prompt with a key shows only while a press counts (not with a paper, the pockets or the phone up, 02-6);
        /// a plain statement ("The bike stays outside") always shows.</summary>
        void UpdatePrompt(bool keyWorks)
        {
            if (current == null && ridePrompt != null && (keyWorks || !rideWithKey))
            {
                if (rideLine == null)
                {
                    if (rideWithKey && rideKey == null) { GameInput.Ensure(); rideKey = GameInput.KeyLabel(GameRoot.I != null && GameRoot.I.Riding && GameInput.RideDismount != null ? GameInput.RideDismount : GameInput.Interact); }   // riding: Dismount; pushing: Use
                    rideLine = rideWithKey ? rideKey + "  " + ridePrompt : ridePrompt;
                }
                promptLine = rideLine;
                if (hud != null) hud.SetTarget(true, promptLine);
                return;
            }
            if (current == null)
            {
                promptLine = null;
                if (hud != null) hud.SetTarget(false, null);
                return;
            }
            string p = current.Prompt;
            bool locked = current.Locked, hold = NeedsHold(current);
            bool key = current.PromptHasKey && !(locked && p == current.lockedPrompt);     // "Unlock" keeps its key, "Locked" and "In use" have none
            if (!ReferenceEquals(p, currentPrompt) || locked != currentLocked || hold != currentHold || key != currentKey || promptLine == null)
            {
                currentPrompt = p; currentLocked = locked; currentHold = hold; currentKey = key;
                promptLine = !key ? p : (hold ? "Hold " : "") + KeyLabel() + "  " + p;
            }
            if (hud != null) hud.SetTarget(true, promptLine);
        }
    }
}
