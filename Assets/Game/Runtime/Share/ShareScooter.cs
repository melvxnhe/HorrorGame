// ShareScooter.cs  -  one rental e-scooter of the のりば fleet in the world (Design/Scooter/BUILD_PROMPT.md 6.5; DECISIONS SC-1..SC-5).
// A RideVehicle, so BikeRider rides it with the bike's code and the share.json "escooter" profile (throttle, 20 km/h, kerbs drop to
// 1.0 m/s). Interact: "Rent" (hold 0.6 s: scan and unlock) on a free docked scooter once signed up; "Ride" on the player's own rented
// scooter (temporary stop or docked in a slot before the return); "In use" / "Battery empty" / "Sign up in のりば first" otherwise
// (locked lines, no key glyph). The Mode key switches the pavement mode (6 km/h, green speed lamp blinking) only while stopped.
// Battery: ShareModel; below 10 % the cap falls toward 1.0 m/s, at 0 % the motor gives nothing (SpeedCap, CanDrive).
// Lamps (answer 4, SC-7): emissive lens + the additive road-glow patch, no Light, on while rented between 18:20 and 05:00; speed lamp
// solid in road mode, blinking 1 Hz in pavement mode; 4 battery bars on the display; lock LED green (free), red (empty), off (rented).
// The state lives in ShareModel (ShareSystem owns it); this component shows it and reports getting on / off. No per-frame allocation.
using System;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class ShareScooter : RideVehicle
    {
        [Header("Wiring (filled by GameAssembler.Share)")]
        public string vehicleId = "";
        public ShareSystem system;
        [Tooltip("Solid colliders while parked (interaction ray, blocking); off while ridden.")] public Collider[] solid = new Collider[0];
        [Tooltip("Hands and arms of the rider (first-person parts), shown only while the player rides.")] public Renderer[] riderParts = new Renderer[0];
        [Tooltip("The same arms as joints: they follow the bar.")] public RideArms arms = new RideArms();
        public Transform wheelF, wheelR, steer;
        public float wheelRadius = 0.18f;
        public Vector3 steerAxis = Vector3.up;
        public Renderer lampLens; public Material lampOff, lampOn; public GameObject roadGlow;
        [Tooltip("Soft dark patch on the ground under the scooter: stays when the merged mesh stands in for the parts.")] public Renderer contact;
        public Renderer speedLamp; public Material speedOff, speedOn;
        public Renderer[] batteryBars = new Renderer[0]; public Material barOff, barOn;
        public Renderer lockLed; public Material ledOff, ledGreen, ledRed;
        [Tooltip("The number: its own picture, always shown.")] public Renderer plate;
        [Tooltip("The whole scooter as one mesh, shown instead of the parts while it stands far away (12-9). Empty = always the parts.")] public Renderer parked;

        bool pavement, lampState, speedState, inited;
        int shownBars = -1, shownLed = -1;
        float wheelAngle, steerShown;
        Quaternion steerRest = Quaternion.identity;

        /// <summary>Pavement mode switched (vehicle, on).</summary>
        public static event Action<ShareScooter, bool> ModeChanged;
        /// <summary>A rent attempt: (vehicle, result). The audio plays the unlock chime on Ok, an error beep otherwise.</summary>
        public static event Action<ShareScooter, ShareRentResult> RentTried;

        public bool Pavement { get { return pavement; } }
        public ShareModel Model { get { return system != null ? system.Model : null; } }
        public ShareVehicleSave Record { get { var m = Model; return m != null ? m.Vehicle(vehicleId) : null; } }
        public bool RentedByPlayer { get { var m = Model; return m != null && m.Data.rentalVehicle == vehicleId && !string.IsNullOrEmpty(vehicleId); } }
        public float Battery { get { var r = Record; return r != null ? r.battery : 1f; } }

        public override RideProfile Profile { get { var c = system != null ? system.Content : ShareContent.Current; return c.profile; } }
        public override bool Hidden { get { var r = Record; return r == null || r.offline; } }
        public override bool CanDrive { get { return Battery > 0f; } }
        public override float SpeedCap
        {
            get
            {
                var m = Model; var p = Profile;
                float cap = m != null ? m.BatteryCap(Battery, p.topSpeed > 0f ? p.topSpeed : p.cruiseSpeed) : 0f;
                if (pavement && p.pavementSpeed > 0f) cap = cap > 0f ? Mathf.Min(cap, p.pavementSpeed) : p.pavementSpeed;
                return cap;
            }
        }

        public override bool ToggleMode(bool stopped)
        {
            var p = Profile;
            if (p.pavementSpeed <= 0f) return false;
            var c = system != null ? system.Content : ShareContent.Current;
            if (!stopped) { if (rider != null) rider.ShowLine(c.promptStopFirst, 1.5f); return false; }
            SetPavement(!pavement);
            if (rider != null) rider.ShowLine(pavement ? c.promptPavementOn : c.promptPavementOff, 1.5f);
            return true;
        }

        public void SetPavement(bool on)
        {
            if (pavement == on) return;
            pavement = on;
            var h = ModeChanged; if (h != null) h(this, on);
        }

        // ---- interaction
        protected override string DefaultVerb { get { return Content.promptRent; } }
        ShareContent Content { get { return system != null ? system.Content : ShareContent.Current; } }

        public override bool CanInteract { get { return base.CanInteract && !Ridden && !Hidden; } }

        /// <summary>Not usable by the player now (the prompt shows why without a key: PromptHasKey, 04-14).</summary>
        public override bool Locked
        {
            get
            {
                var m = Model; if (m == null) return true;
                if (Flashing) return true;
                if (RentedByPlayer) return false;
                return m.CanRent(vehicleId) != ShareRentResult.Ok;
            }
        }

        public override bool PromptHasKey { get { return !Locked; } }

        string flashText; float flashUntil;
        /// <summary>Shows a refusal on the scooter's own prompt line for 2 s (the Interactor shows the target's prompt while the player
        /// looks at it, so a ride-prompt line would stay hidden; review R1 #4). Constant strings only.</summary>
        public void Flash(string text) { flashText = text; flashUntil = Time.unscaledTime + 2f; }
        bool Flashing { get { return flashText != null && Time.unscaledTime < flashUntil; } }

        public override bool SnapParking(ref Vector3 origin, ref float heading) { return system != null && system.SnapToSlot(this, ref origin, ref heading); }

        public override string Prompt
        {
            get
            {
                if (Flashing) return flashText;
                var c = Content; var m = Model;
                if (m == null) return c.promptInUse;
                if (RentedByPlayer) return c.promptRide;
                switch (m.CanRent(vehicleId))
                {
                    case ShareRentResult.Ok: return Verb;
                    case ShareRentResult.NotSignedUp: return c.promptSignUp;
                    case ShareRentResult.BatteryLow: return c.promptEmpty;
                    case ShareRentResult.Busy: return c.promptBusy;
                    default: return c.promptInUse;
                }
            }
        }

        public override void Interact(Interactor who)
        {
            if (system == null) { Raise("blocked"); return; }
            system.Use(this, who);
        }

        /// <summary>ShareSystem: a rent attempt finished (sound and story).</summary>
        public void NoteRent(ShareRentResult r) { var h = RentTried; if (h != null) h(this, r); Raise(r == ShareRentResult.Ok ? "unlock" : "locked"); }

        void Awake() { Init(); }

        public void Init()
        {
            if (inited) return;
            inited = true;
            if (steer != null) steerRest = steer.localRotation;
            SetRiderPartsVisible(false);
            if (roadGlow != null) roadGlow.SetActive(false);
            Refresh(true);
        }

        void OnEnable() { if (system != null && system.Model != null) { system.Model.Changed -= OnModelChanged; system.Model.Changed += OnModelChanged; } }   // review R1 #7
        void OnDisable() { if (system != null && system.Model != null) system.Model.Changed -= OnModelChanged; }
        /// <summary>ShareSystem calls this after it made the model (OnEnable may run before).</summary>
        public void Hook() { if (system != null && system.Model != null) { system.Model.Changed -= OnModelChanged; system.Model.Changed += OnModelChanged; } }
        void OnModelChanged() { Refresh(false); }

        // ---- states
        public override void SetRidden(BikeRider by)
        {
            Init();
            rider = by;
            bool riding = by != null;
            for (int i = 0; i < solid.Length; i++) if (solid[i] != null) solid[i].enabled = !riding && !Hidden;
            SetRiderPartsVisible(riding);
            if (!riding) RollSpeed = 0f;
            if (system != null) system.OnRidden(this, riding);
            Refresh(false);
        }

        public override void SetRiderPartsVisible(bool on)
        {
            for (int i = 0; i < riderParts.Length; i++) if (riderParts[i] != null) riderParts[i].enabled = on;
        }

        public override void Park(Vector3 pos, float yaw)
        {
            transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
            if (steer != null) steer.localRotation = steerRest;
            arms.Set(steer);
            steerShown = 0f;
        }

        public override void Follow(Vector3 origin, float yaw, float lean, float ds, bool driving, float dt)
        {
            transform.SetPositionAndRotation(origin, Quaternion.Euler(0f, yaw, -lean));
            if (dt > 0f) RollSpeed = Mathf.Lerp(RollSpeed, Mathf.Abs(ds) / dt, Mathf.Clamp01(dt / 0.15f));
            if (wheelRadius > 0.01f && (wheelF != null || wheelR != null))
            {
                wheelAngle = Mathf.Repeat(wheelAngle + ds / wheelRadius * Mathf.Rad2Deg, 360f);
                var q = Quaternion.Euler(wheelAngle, 0f, 0f);
                if (wheelF != null) wheelF.localRotation = q;
                if (wheelR != null) wheelR.localRotation = q;
            }
            if (steer != null && rider != null)
            {
                steerShown = Mathf.MoveTowards(steerShown, rider.Steer, 120f * dt);          // degrees, already limited to the speed (04-10)
                steer.localRotation = steerRest * Quaternion.AngleAxis(steerShown, steerAxis);
                arms.Set(steer);
            }
            if (system != null && Ridden && RentedByPlayer) system.Model.Drive(Mathf.Abs(ds));
        }

        // ---- display, lamps, LEDs
        void Update()
        {
            bool rented = RentedByPlayer;
            holdToUse = !rented;                                                             // the hold is for renting; riding the own rental is a press
            bool lamp = rented && ShareSystem.LampHours(GameState.Data.clockMinutes);
            if (lamp != lampState) SetLamp(lamp);
            bool speed = rented && (!pavement || Mathf.Repeat(Time.time, 1f) < 0.5f);       // road: solid; pavement: 1 Hz blink
            if (speed != speedState) { speedState = speed; if (speedLamp != null) speedLamp.sharedMaterial = speed ? speedOn : speedOff; }
        }

        void SetLamp(bool on)
        {
            lampState = on;
            if (lampLens != null && lampOn != null && lampOff != null) lampLens.sharedMaterial = on ? lampOn : lampOff;
            if (roadGlow != null) roadGlow.SetActive(on);
        }

        /// <summary>Display bars and lock LED from the model (on a change, not per frame).</summary>
        public void Refresh(bool force)
        {
            int bars = ShareModel.Bars(Battery);
            if (force || bars != shownBars)
            {
                shownBars = bars;
                for (int i = 0; i < batteryBars.Length; i++) if (batteryBars[i] != null) batteryBars[i].sharedMaterial = i < bars ? barOn : barOff;
            }
            var m = Model;
            int led = RentedByPlayer ? 0 : (m != null && m.CanRent(vehicleId) == ShareRentResult.BatteryLow) || Battery <= 0f ? 2 : 1;
            if (force || led != shownLed)
            {
                shownLed = led;
                if (lockLed != null) lockLed.sharedMaterial = led == 0 ? ledOff : led == 1 ? ledGreen : ledRed;
            }
            if (!RentedByPlayer && pavement) pavement = false;                              // a new rental starts in road mode (silently: no beep on loads, R1 #15)
        }

        Renderer[] bodyRenderers;                                                            // the parts that the merged mesh stands in for
        bool shownState = true, shownKnown, merged;

        /// <summary>Beyond the first distance the parked scooter is one mesh, within the second it is its parts again (m).</summary>
        public const float MergeFar = 6.5f, MergeNear = 6f;

        /// <summary>Shows or hides the whole scooter (offline fleet). Renderers are collected once, so Sync allocates nothing.</summary>
        public void SetShown(bool shown)
        {
            if (shownKnown && shown == shownState) return;
            shownKnown = true; shownState = shown;
            ShowBody();
            for (int i = 0; i < solid.Length; i++) if (solid[i] != null) solid[i].enabled = shown && !Ridden;
        }

        /// <summary>ShareSystem, per frame: the parts for a viewer close by and for the player's own rental (lamps, display, steering), the
        /// merged mesh for the others (12-9).</summary>
        public void ShowFor(Vector3 viewer)
        {
            if (parked == null) return;
            float lim = merged ? MergeNear : MergeFar;
            bool far = !Ridden && !RentedByPlayer && (viewer - transform.position).sqrMagnitude > lim * lim;
            if (far == merged) return;
            merged = far;
            ShowBody();
        }

        void ShowBody()
        {
            if (bodyRenderers == null)
            {
                var all = GetComponentsInChildren<Renderer>(true);
                int n = 0;
                for (int i = 0; i < all.Length; i++) if (IsBody(all[i])) n++;
                bodyRenderers = new Renderer[n]; n = 0;
                for (int i = 0; i < all.Length; i++) if (IsBody(all[i])) bodyRenderers[n++] = all[i];
            }
            for (int i = 0; i < bodyRenderers.Length; i++) if (bodyRenderers[i] != null) bodyRenderers[i].enabled = shownState && !merged;
            if (parked != null) parked.enabled = shownState && merged;
            if (lockLed != null) lockLed.enabled = shownState;
            if (plate != null) plate.enabled = shownState;
            if (contact != null) contact.enabled = shownState;
        }

        bool IsBody(Renderer r)
        {
            if (r == parked || r == lockLed || r == plate || r == contact || (roadGlow != null && r.gameObject == roadGlow)) return false;
            for (int i = 0; i < riderParts.Length; i++) if (riderParts[i] == r) return false;
            return true;
        }
    }
}
