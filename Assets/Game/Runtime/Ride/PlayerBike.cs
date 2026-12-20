// PlayerBike.cs  -  the player's own city bike in the world (Design/Bike/PLAN.md "Mounting, parking, locking, saving", BUILD_PROMPT 6.5).
// An Interactable: "E  Ride" on a parked, unlocked bike; a locked bike asks for a hold ("Unlock and ride", the ring-lock key turns,
// 0.6 s) while the player has the key, and refuses ("Locked") without it. Getting off locks it again when lockOnPark is on (the
// Japanese habit; the plan's default). Built by GameAssembler.Bike around the AI traffic mesh Veh_Bicycle (the stand-in until B3):
// the rig's own rider is hidden when parked; while ridden the thighs and shins stay visible and pedal (the rider's own legs below the
// camera), the rider's body and head are hidden (the camera sits there).
// Conditions (story hooks, all off by default; BK-7): Ok, Flat (push only, 1.2 m/s), ChainOff (no pedalling), Missing (hidden),
// Moved (stands at movedTo), Removed (hidden; the city took it).
// Saving: SaveData.bike through SaveSystem.Capturing / Restored; New Game puts it at its home spot. No per-frame allocation.
using UnityEngine;

namespace Game
{
    public enum BikeCondition { Ok = 0, Flat = 1, ChainOff = 2, Missing = 3, Moved = 4, Removed = 5 }

    [DisallowMultipleComponent]
    public sealed class PlayerBike : Interactable
    {
        [Header("Wiring (filled by GameAssembler.Bike)")]
        [Tooltip("The AI bicycle rig of the stand-in mesh (wheels, crank, legs); optional.")] public Iwatsuki.IwVehicleRig rig;
        [Tooltip("Renderers of the stand-in rider's body and head (hidden always: the player is the rider).")] public Renderer[] riderBody = new Renderer[0];
        [Tooltip("Renderers of the rider's legs and forearms (shown only while the player rides).")] public Renderer[] riderLegs = new Renderer[0];
        [Tooltip("Solid colliders while parked (interaction ray, blocking); off while ridden.")] public Collider[] solid = new Collider[0];
        [Tooltip("bike.json (profiles, spots, zones, prompts).")] public TextAsset contentJson;

        [Header("State")]
        public string homeSpot = "home";
        public string profileId = "mamachari";
        public bool locked = true;
        public bool lockOnPark = true;
        [Tooltip("Item id of the lock key; empty = the player always has it. A story can take the item to make the lock refuse.")] public string keyItemId = "";
        public BikeCondition condition = BikeCondition.Ok;
        [Tooltip("Where a Moved bike stands (world x, z; yaw in w).")] public Vector4 movedTo;

        BikeRider rider;
        bool inited;

        public static PlayerBike Main { get; private set; }
        public bool Ridden { get { return rider != null; } }
        /// <summary>The player walks it (flat tyre / chain off, BK-16).</summary>
        public bool Pushed { get { return pusher != null; } }
        /// <summary>Ground speed of the bike from its last moves (m/s; riding or pushing), smoothed.</summary>
        public float RollSpeed { get; private set; }
        public BikeRider Rider { get { return rider; } }
        public RideProfile Profile { get { return Content.Profile(profileId); } }
        public BikeContent Content { get { Init(); return BikeContent.Current; } }
        public bool Hidden { get { return condition == BikeCondition.Missing || condition == BikeCondition.Removed; } }
        public bool HasKey { get { return string.IsNullOrEmpty(keyItemId) || GameState.HasItem(keyItemId); } }
        /// <summary>Where the rider's feet go when mounted (the saddle is behind the bike's origin, which sits between the wheels).</summary>
        public Vector3 SeatFeet { get { return transform.position - Forward * Profile.seatBack; } }
        public Vector3 Forward { get { var f = transform.forward; f.y = 0f; return f.sqrMagnitude > 1e-6f ? f.normalized : Vector3.forward; } }
        public float Yaw { get { return transform.eulerAngles.y; } }

        protected override string DefaultVerb { get { return Content.promptRide; } }

        public override bool CanInteract { get { return base.CanInteract && !Ridden && !Pushed && !Hidden; } }
        /// <summary>Flat tyre or chain off: getting on means pushing it instead (BK-16).</summary>
        public bool NeedsPush { get { return condition == BikeCondition.Flat || condition == BikeCondition.ChainOff; } }
        public override bool Locked { get { return locked && !HasKey; } }
        public override string Prompt
        {
            get
            {
                var c = Content;
                if (locked) return HasKey ? (NeedsPush ? unlockPushPrompt : unlockRidePrompt) : c.promptLocked;
                if (condition == BikeCondition.Flat) return c.promptFlat;
                if (condition == BikeCondition.ChainOff) return c.promptChainOff;
                return Verb;
            }
        }

        SaveSystem hooked;

        void Awake() { Init(); Main = this; }
        void OnDestroy() { if (Main == this) Main = null; }
        void OnEnable() { HookReset(); HookSaves(); }
        void OnDisable() { UnhookReset(); UnhookSaves(); }

        bool resetHooked;
        /// <summary>GameState.Reset (New Game: the bike goes home). Public for edit-mode tests, where OnEnable does not run.</summary>
        public void HookReset() { if (resetHooked) return; resetHooked = true; GameState.Reset += OnGameReset; }
        public void UnhookReset() { if (!resetHooked) return; resetHooked = false; GameState.Reset -= OnGameReset; }
        void Start() { HookSaves(); }

        /// <summary>SaveSystem.Capturing / Restored (like the phone's section). Public for edit-mode tests.</summary>
        public void HookSaves()
        {
            var s = GameRoot.I != null && GameRoot.I.Saves is SaveSystem rs ? rs : SaveSystem.Instance;
            if (s == hooked) return;
            UnhookSaves();
            hooked = s;
            if (hooked == null) return;
            hooked.Capturing += OnCapturing;
            hooked.Restored += OnRestored;
        }

        void UnhookSaves()
        {
            if (hooked == null) return;
            hooked.Capturing -= OnCapturing;
            hooked.Restored -= OnRestored;
            hooked = null;
        }

        void OnCapturing(SaveData d) { if (d != null) { if (d.bike == null) d.bike = new BikeSave(); CaptureInto(d.bike); } }

        void OnRestored(SaveData d)
        {
            if (d == null) return;
            bool wasOn = Ridden;
            RestoreFrom(d.bike);
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            if (d.bike != null && d.bike.placed && d.bike.riding)
            {
                var r = p != null ? p.GetComponent<BikeRider>() : null;
                if (r != null && !Hidden) { locked = false; holdToUse = false; r.Mount(this, true); }
            }
            else if (wasOn && p != null) { p.Teleport(d.playerPos, d.playerYaw, d.playerPitch); if (d.crouched) p.SetCrouched(true, true); }   // the forced dismount moved the player: back to the saved spot (R1 #3)
        }

        public void Init()
        {
            if (inited) return;
            inited = true;
            if (contentJson != null) BikeContent.Load(contentJson.text);
            lockedPrompt = BikeContent.Current.promptLocked;
            var cc = BikeContent.Current;
            unlockRidePrompt = cc.promptUnlock + " and " + cc.promptRide.ToLowerInvariant();     // built once: Prompt is read every frame (R1 #6)
            unlockPushPrompt = cc.promptUnlock + " and " + cc.promptPush.ToLowerInvariant();
            if (rig != null) { rig.Init(); rig.SetFx(false); rig.SetLamps(0); }
            SetRiderVisible(false);
            holdToUse = locked;
        }

        // ---- interaction
        public override void Interact(Interactor who)
        {
            Init();
            if (locked && !HasKey) { Raise("locked"); return; }
            var p = InteractionUtil.Player(who);
            var r = p != null ? p.GetComponent<BikeRider>() : null;
            if (r == null) { Raise("no rider"); return; }
            if (NeedsPush)
            {
                string whyP = r.CanPush(this);
                if (whyP != null) { Raise(whyP); return; }
                locked = false; holdToUse = false;
                r.StartPush(this);
                return;
            }
            string why = r.CanMount(this);
            if (why != null) { Raise(why); return; }
            locked = false; holdToUse = false;
            r.Mount(this, false);
        }

        // ---- states
        /// <summary>Called by BikeRider when the player gets on (true) or off (false).</summary>
        public void SetRidden(BikeRider by)
        {
            Init();
            rider = by;
            bool riding = by != null;
            for (int i = 0; i < solid.Length; i++) if (solid[i] != null) solid[i].enabled = !riding && !Hidden;
            SetRiderVisible(riding);
            if (!riding && lockOnPark) locked = true;
            holdToUse = locked;
        }

        BikeRider pusher;
        string unlockRidePrompt = "Unlock and ride", unlockPushPrompt = "Unlock and push";
        /// <summary>Called by BikeRider when the player starts (by) or stops (null) pushing: colliders off while pushed, lock on park.</summary>
        public void SetPushed(BikeRider by)
        {
            Init();
            pusher = by;
            bool p = by != null;
            for (int i = 0; i < solid.Length; i++) if (solid[i] != null) solid[i].enabled = !p && !Hidden && !Ridden;
            if (!p) { RollSpeed = 0f; if (lockOnPark) locked = true; holdToUse = locked; }
        }

        /// <summary>Legs and forearms on / off (hidden at the start of getting off, so they never pass through the camera).</summary>
        public void SetRiderPartsVisible(bool on) { SetRiderVisible(on); }

        void SetRiderVisible(bool riding)
        {
            for (int i = 0; i < riderBody.Length; i++) if (riderBody[i] != null) riderBody[i].enabled = false;
            for (int i = 0; i < riderLegs.Length; i++) if (riderLegs[i] != null) riderLegs[i].enabled = riding;
        }

        /// <summary>Places the parked bike (feet on the ground, upright).</summary>
        public void Park(Vector3 pos, float yaw)
        {
            transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
            if (rig != null) rig.Spin(0f, false, 0f);
        }

        /// <summary>Called every frame by the rider: origin between the wheels, heading, lean (deg, + = right), distance moved, pedalling.</summary>
        public void Follow(Vector3 origin, float yaw, float lean, float ds, bool pedalling, float dt)
        {
            transform.SetPositionAndRotation(origin, Quaternion.Euler(0f, yaw, -lean));
            if (rig != null) rig.Spin(ds, pedalling, dt);
            if (dt > 0f) RollSpeed = Mathf.Lerp(RollSpeed, Mathf.Abs(ds) / dt, Mathf.Clamp01(dt / 0.15f));
        }

        public void SetCondition(BikeCondition c)
        {
            Init();
            condition = c;
            bool hide = Hidden;
            foreach (var r in GetComponentsInChildren<Renderer>(true)) if (!IsRider(r)) r.enabled = !hide;
            for (int i = 0; i < solid.Length; i++) if (solid[i] != null) solid[i].enabled = !hide && !Ridden;
            if (c == BikeCondition.Moved) { if (pusher != null) pusher.StopPush(); if (Ridden) rider.ForceDismount(null, true); Park(GroundAt(new Vector3(movedTo.x, movedTo.y, movedTo.z)), movedTo.w); }
            if (hide && Ridden) rider.ForceDismount(null, true);
            if (hide && pusher != null) pusher.StopPush();
            if (c == BikeCondition.Ok && pusher != null) pusher.StopPush();
        }

        bool IsRider(Renderer r)
        {
            for (int i = 0; i < riderBody.Length; i++) if (riderBody[i] == r) return true;
            for (int i = 0; i < riderLegs.Length; i++) if (riderLegs[i] == r) return true;
            return false;
        }

        /// <summary>Story API: gets the player off now (reason shown as the prompt line; null = none). Instant skips the 0.5 s move.</summary>
        public void ForceDismount(string reason, bool instant = false) { if (rider != null) rider.ForceDismount(reason, instant); }

        public void PlaceAtSpot(string spotId)
        {
            var s = Content.Spot(spotId);
            if (s == null) return;
            Park(GroundAt(new Vector3(s.x, transform.position.y, s.z)), s.yaw);
        }

        /// <summary>Ground height under a point (ray from 3 m above, solid colliders only, not the bike or the player).</summary>
        public static Vector3 GroundAt(Vector3 p)
        {
            var hits = groundHits;
            int n = Physics.RaycastNonAlloc(p + Vector3.up * 3f, Vector3.down, hits, 8f, ~0, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue; float y = p.y;
            for (int i = 0; i < n; i++)
            {
                var c = hits[i].collider;
                if (c == null || c is CharacterController || c.GetComponentInParent<PlayerBike>() != null) continue;
                if (hits[i].distance < best) { best = hits[i].distance; y = hits[i].point.y; }
            }
            p.y = y; return p;
        }
        static readonly RaycastHit[] groundHits = new RaycastHit[8];

        // ---- saving
        void OnGameReset()
        {
            if (GameState.Data == null || GameState.Data.bike == null || !GameState.Data.bike.placed)
            {
                if (Ridden) rider.ForceDismount(null, true);
                PlaceAtSpot(homeSpot);
                locked = true; holdToUse = true; condition = BikeCondition.Ok; SetCondition(BikeCondition.Ok);
            }
        }

        public void CaptureInto(BikeSave b)
        {
            Init();
            b.placed = true;
            bool riding = Ridden && rider.Riding;                       // getting on / off: saved as parked where it stands (R1 #10)
            b.riding = riding;
            b.pos = riding ? rider.ParkedOrigin : transform.position;
            b.yaw = riding ? rider.Heading : Yaw;
            b.locked = locked; b.condition = (int)condition; b.profile = profileId;
            b.spotId = "";
        }

        public void RestoreFrom(BikeSave b)
        {
            Init();
            if (pusher != null) pusher.StopPush();                      // loading while pushing: the bike goes to its saved spot (R1 #3)
            if (b == null || !b.placed) { if (Ridden) rider.ForceDismount(null, true); PlaceAtSpot(homeSpot); locked = true; SetCondition(BikeCondition.Ok); holdToUse = locked; return; }
            if (!string.IsNullOrEmpty(b.profile)) profileId = b.profile;
            if (Ridden && !b.riding) rider.ForceDismount(null, true);
            locked = b.locked; holdToUse = locked;
            SetCondition((BikeCondition)Mathf.Clamp(b.condition, 0, 5));
            Park(b.pos, b.yaw);                                          // after SetCondition: Moved would park at movedTo (R2 #1)
        }
    }
}
