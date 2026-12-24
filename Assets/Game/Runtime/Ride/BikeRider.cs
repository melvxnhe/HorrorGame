// BikeRider.cs  -  the player on the bike (Design/Bike/PLAN.md "Riding model", "Camera", "Mounting"; BUILD_PROMPT 6.3; DECISIONS BK-1..BK-7).
// Lives on the player next to GamePlayer. States: OnFoot -> Mounting (0.5 s) -> Riding -> Dismounting (0.5 s) -> OnFoot. While Active,
// GamePlayer.Tick hands its frame to Tick(): speed, steering and lean come from RideMath, the CharacterController moves the rider
// (radius 0.32, step offset 0.17 m: kerbs of 0.15 m climb, a 0.30 m step stops the bike; slope limit 22 deg), a front-wheel probe
// (sphere 0.25 m, 0.95 m ahead, 0.5 m up) stops the bike at walls the capsule at the saddle would not reach yet, and the bike object
// follows (PlayerBike.Follow: heading, lean, wheels and crank).
// Camera: eye 1.60 -> 1.52 m; the head looks ±110 deg around the heading and -60..+70 deg in pitch; it drifts back to the road after
// 1.5 s without look input above 2 m/s (option); roll = 30 % of the lean (cap 5 deg) and the FOV opens by up to 4 deg at speed (one
// option); a kerb, up or down (RideKerb), drops the eye 2 cm over 0.15 s (scaled by the head bob setting). The head bob is held at
// speed 0, so no footsteps play (audio rule 4, BK-2).
// Phone (BK-5): pocketed while the bike moves or the player gets on / off; Tab while moving brakes to a stop, then the phone comes up
// in hand; pedalling with the phone up puts it away. The Interactor and the pockets are off while on the bike (E gets off).
// Zones (BK-7): riding into a no-ride zone (or an indoor zone) brakes to 0 over 0.3 s, gets the player off and parks the bike just
// outside. Getting off needs <= 1.5 m/s, a valid parking spot (RideParking, nearest within 3 m) and a free side (left, right, behind)
// on the same ground: never the top of the next scooter, a wall or a planter (04-1, 04-3).
// Traffic (BK-6): the rider's position and velocity go to Iwatsuki.IwTrafficSystem every frame (a moving leader, not a stopped one).
// No per-frame allocation.
using System;
using UnityEngine;

namespace Game
{
    public enum RideState { OnFoot = 0, Mounting = 1, Riding = 2, Dismounting = 3 }
    /// <summary>What made a near miss (BK-17): the front wheel stopped against a car, or a car honked at the rider.</summary>
    public enum NearMissKind { CarAhead = 0, Horn = 1 }

    [DisallowMultipleComponent]
    [RequireComponent(typeof(GamePlayer))]
    public sealed class BikeRider : MonoBehaviour
    {
        [Header("Wiring (found when empty)")]
        public GamePlayer player;
        public Interactor interactor;

        [Header("Tests / scripted rides")]
        [Tooltip("When set, the scripted values are used instead of the Ride map (still gated by MoveAllowed).")]
        public bool useScripted;
        [Range(0f, 1f)] public float scriptedPedal, scriptedBrake;
        [Range(-1f, 1f)] public float scriptedSteer;
        public bool scriptedHard;

        RideState state;
        RideVehicle bike;
        RideProfile prof;
        float v, steer, heading, lean, lookYaw, pitch, lookIdle, joltT = 99f, slopeSin, still, trans, promptT;
        bool zoneStop, phoneWanted, pedalling, forced, hardLatched;
        string promptText, zoneReason, nextText, backOutLine;
        float nextSecs, blockedT, mouseSteer, mouseIdle, bellT;
        Vector2 lookPending;
        readonly RideKerb kerb = new RideKerb();
        Vector3 fromFeet, toFeet, parkOrigin, dismountFrom;
        float fromEye, toEye, fromYaw, toYaw, fromLook, fromPitch;
        static readonly Collider[] overlap = new Collider[16];
        static readonly RaycastHit[] probeHits = new RaycastHit[16];

        public RideState State { get { return state; } }
        public bool Active { get { return state != RideState.OnFoot; } }
        public bool Riding { get { return state == RideState.Riding; } }
        public RideVehicle Bike { get { return bike; } }
        /// <summary>The ridden vehicle when it is the player's own bike, else null.</summary>
        public PlayerBike OwnBike { get { return bike as PlayerBike; } }
        /// <summary>Signed speed along the heading (m/s).</summary>
        public float Speed { get { return v; } }
        public float Heading { get { return heading; } }
        public float Lean { get { return lean; } }
        public float Steer { get { return steer; } }
        public float LookYaw { get { return lookYaw; } }
        /// <summary>The line in the prompt slot while it lasts (null = none), for the tests.</summary>
        public string PromptLine { get { return promptT > 0f ? promptText : null; } }
        public bool FootDown { get { return state == RideState.Riding && still >= 3f; } }
        /// <summary>The rider pedals this frame (chain sound, crank).</summary>
        public bool Pedalling { get { return state == RideState.Riding && pedalling; } }
        /// <summary>Brake input of this frame, 0..1 (brake sounds).</summary>
        public float BrakeInput { get; private set; }
        public RideProfile Profile { get { return prof; } }
        /// <summary>The bike's origin (between the wheels) for the current rider position.</summary>
        public Vector3 ParkedOrigin { get { return transform.position + HeadingDir * (prof != null ? prof.seatBack : 0.15f); } }
        Vector3 HeadingDir { get { return Quaternion.Euler(0f, heading, 0f) * Vector3.forward; } }

        /// <summary>The bell was rung (Ride map Bell): position. B3 plays the sound; pedestrians and the story may listen.</summary>
        public static event Action<Vector3> BellRung;
        /// <summary>The player got on (true) or off (false).</summary>
        public static event Action<bool> RideChanged;
        /// <summary>A kerb climb or a knock (the camera jolt started): basket rattle, story.</summary>
        public static event Action Jolted;
        /// <summary>A hard stop against something at speed (> 2.5 m/s): a near miss or a crash for audio and the story (B4).</summary>
        public static event Action<Vector3, float> HardStop;
        /// <summary>A near miss with traffic while riding (BK-17): position, speed, kind. Story and audio hook; nothing listens by default.</summary>
        public static event Action<Vector3, float, NearMissKind> NearMiss;
        /// <summary>The player started (true) or stopped (false) pushing the bike (BK-16).</summary>
        public static event Action<bool> PushChanged;

        void Awake() { Init(); }
        void Init()
        {
            if (player == null) player = GetComponent<GamePlayer>();
            if (interactor == null) interactor = GetComponent<Interactor>();
        }

        void OnEnable() { Iwatsuki.IwTrafficSystem.PlayerHonked += OnHonked; }
        void OnDisable()
        {
            Iwatsuki.IwTrafficSystem.PlayerHonked -= OnHonked;
            if (Active) ForceDismount(null, true);
            if (Pushing) StopPush();
        }

        void OnHonked(Vector3 car)
        {
            if (state != RideState.Riding) return;
            var h = NearMiss; if (h != null) h(car, Mathf.Abs(v), NearMissKind.Horn);
        }

        // ================================================================== getting on

        /// <summary>Null when the player can get on the bike now, else the reason (a feedback word, not a prompt).</summary>
        public string CanMount(RideVehicle b)
        {
            Init();
            if (b == null || b.Hidden) return "no bike";
            if (Active || Pushing) return "busy";
            if (b.Ridden) return "ridden";
            if (player.Crouched) return "crouched";
            var r = GameRoot.I;
            if (r != null && r.PhoneMode != PhoneState.Down) return "phone";
            var p = b.Profile;
            bool motorWas = NoRideZone.Motor; NoRideZone.Motor = p.Throttle;          // motor-only zones count for a scooter (SC-6)
            bool inZone = NoRideZone.NoRideAt(b.transform.position + Vector3.up * 0.5f);
            NoRideZone.Motor = motorWas;
            if (inZone) return "zone";
            if (!StandFree(b.SeatFeet, p.radius, b.transform)) return "no room";
            return null;
        }

        /// <summary>Gets on: 0.5 s from the player's spot to the saddle (instant = at once, for loads and tests).</summary>
        public void Mount(RideVehicle b, bool instant)
        {
            Init();
            if (b == null || Active || Pushing) return;
            bike = b; prof = b.Profile;
            ResetInput();
            nextText = null; if (promptT > 0f) { promptT = 0f; if (interactor != null) interactor.SetRidePrompt(null, false); }   // a line of the last ride ("the meter keeps running") is over
            bike.SetRidden(this);
            heading = b.Yaw; v = 0f; steer = 0f; lean = 0f; still = 0f; slopeSin = 0f; joltT = 99f; zoneStop = false; phoneWanted = false; forced = false;
            float bodyYaw = player.Yaw;
            fromFeet = transform.position; toFeet = b.SeatFeet;
            fromEye = player.EyeHeightNow; toEye = prof.eyeHeight;
            fromYaw = bodyYaw; toYaw = heading;
            fromLook = Mathf.DeltaAngle(heading, bodyYaw); fromPitch = player.Pitch;
            lookYaw = Mathf.Clamp(fromLook, -prof.lookYawLimit, prof.lookYawLimit); pitch = Mathf.Clamp(player.Pitch, -prof.pitchUp, prof.pitchDown);
            player.SetRideController(prof);
            NoRideZone.Motor = prof.Throttle;
            var r = GameRoot.I;
            if (r != null) { r.Riding = true; r.RidePocketsPhone = true; if (r.PhoneMode != PhoneState.Down) r.SetPhone(PhoneState.Down); }
            state = RideState.Mounting; trans = 0f;
            if (instant) { trans = 1f; FinishMount(); }
            var h = RideChanged; if (h != null) h(true);
        }

        // what the inputs and the kerb detector remember; cleared when the bike is not where it was a frame ago
        void ResetInput()
        {
            hardLatched = false; blockedT = 0f; mouseSteer = 0f; mouseIdle = 0f; lookPending = Vector2.zero;
            kerb.Reset();
        }

        void FinishMount()
        {
            SetFeet(toFeet);
            state = RideState.Riding;
            ApplyPose(0f);
        }

        // ================================================================== getting off

        /// <summary>Gets off when slow enough, with a valid parking spot and a free side. Returns null on success, else the prompt text.</summary>
        public string TryDismount() { return Dismount(false, null, false); }

        /// <summary>Story API / zones / loads: gets the player off now. The bike parks at the nearest valid spot (or where it stands when
        /// there is none); reason is shown as the prompt line for 2 s (null = none). Instant skips the 0.5 s move.</summary>
        public void ForceDismount(string reason, bool instant)
        {
            if (!Active) return;
            if (state == RideState.Mounting) { trans = 1f; FinishMount(); }
            if (state == RideState.Dismounting) { if (instant) FinishDismount(); return; }
            Dismount(true, reason, instant);
        }

        string Dismount(bool force, string reason, bool instant)
        {
            Init();
            if (state != RideState.Riding) return "busy";
            var c = BikeContent.Current;
            if (!force && Mathf.Abs(v) > prof.dismountMaxSpeed) return c.promptSlowDown;
            Transform ignoreB = bike != null ? bike.transform : null;
            Vector3 origin = ParkedOrigin;
            Vector3 hfwd = HeadingDir;
            if (zoneStop || NoRideZone.NoRideAt(origin + Vector3.up * 0.5f))
            {
                var z = NoRideZone.At(origin, RideZoneKind.NoRide);
                if (z == null) z = NoRideZone.At(origin + hfwd * 0.9f, RideZoneKind.NoRide);
                if (z != null && z.Contains(origin + Vector3.up * 0.5f)) origin = z.NearestOutside(origin, 1.2f);
            }
            // park with the front-wheel probe outside every no-ride zone, so the next ride does not stop at once (review R1 #2)
            float park = heading;                                              // the bike turns to it only once the player really gets off (04-5)
            bool parked = bike != null && bike.SnapParking(ref origin, ref park);          // a free port slot (rental scooter, SC-5)
            if (!parked)
            {
                park = heading;
                origin = PushBack(origin, hfwd, ignoreB);
                parked = RideParking.Find(ref origin, heading, transform, ignoreB);
                origin = PushBack(origin, hfwd, ignoreB);
            }
            if (!parked && !force) return c.promptCantPark;
            Vector3 fwd = Quaternion.Euler(0f, park, 0f) * Vector3.forward, right = Quaternion.Euler(0f, park, 0f) * Vector3.right;
            Vector3 seat = origin - fwd * prof.seatBack;
            // left first (the pavement side in left-hand traffic), then right, then behind the rear wheel, then (forced only) ahead
            Vector3 foot = Vector3.zero; bool found = false;
            for (int k = 0; k < (force ? 4 : 3) && !found; k++)
            {
                Vector3 cand = k == 0 ? seat - right * 0.65f : k == 1 ? seat + right * 0.65f : origin + fwd * (k == 2 ? -1.3f : 1.3f);
                float gy;                                                       // the ground the bike stands on, not the top of something beside it
                if (!RideParking.Ground(cand, transform, ignoreB, out gy, SideStep) || gy < cand.y - SideDrop) continue;
                cand.y = gy;
                if (StandFree(cand, player.radius, ignoreB) && RideParking.Clear(transform.position, cand, transform, ignoreB)) { foot = cand; found = true; }
            }
            if (!found)
            {
                if (!force) return c.promptNoRoom;
                foot = transform.position;                                       // forced: the one spot that is surely free is the rider's own
            }
            // the view keeps its direction in the world while the bike turns into its slot (04-5)
            float view = heading + lookYaw;
            fromYaw = heading; toYaw = park;
            heading = park; lookYaw = Mathf.DeltaAngle(heading, view);
            parkOrigin = origin;
            dismountFrom = bike != null ? bike.transform.position : origin;
            if (bike != null) bike.SetRiderPartsVisible(false);                // legs and forearms off before the bike slides to its spot (R2 #3)
            v = 0f; steer = 0f; lean = 0f;
            fromFeet = transform.position; toFeet = foot;
            fromEye = player.EyeHeightNow; toEye = player.eyeHeight;
            fromPitch = pitch;
            forced = force; hardLatched = false;
            state = RideState.Dismounting; trans = 0f;
            if (!string.IsNullOrEmpty(reason)) ShowPrompt(reason, false, 2f);
            if (instant) FinishDismount();
            return null;
        }

        const float SideStep = 0.4f, SideDrop = 0.6f;       // m: ground this much higher / lower than the bike's is no place to step onto

        void FinishDismount()
        {
            var b = bike;
            SetFeet(toFeet);
            state = RideState.OnFoot;
            bike = null;
            if (b != null) { b.Park(parkOrigin, heading); b.SetRidden(null); }
            player.SetRideEye(player.eyeHeight);
            player.EndRide(heading + lookYaw);
            NoRideZone.Motor = false;
            var r = GameRoot.I;
            if (r != null) { r.Riding = false; r.RidePocketsPhone = false; }
            if (interactor != null && promptT <= 0f) interactor.SetRidePrompt(null, false);
            Iwatsuki.IwTrafficSystem.SetPlayerMotion(transform.position, Vector3.zero, Iwatsuki.TlPlayerMode.Walking);
            lookYaw = 0f;
            var h = RideChanged; if (h != null) h(false);
        }

        /// <summary>GamePlayer.Teleport while on the bike: the bike comes along, standing still, facing the new yaw.</summary>
        public void OnTeleported(float yawDegrees)
        {
            if (state == RideState.Mounting || state == RideState.Dismounting) { if (state == RideState.Mounting) { state = RideState.Riding; } else { toFeet = transform.position; heading = yawDegrees; lookYaw = 0f; FinishDismount(); return; } }
            heading = yawDegrees; v = 0f; steer = 0f; lean = 0f; lookYaw = 0f; zoneStop = false;
            ResetInput();
            if (prof != null) pitch = Mathf.Clamp(player.Pitch, -prof.pitchUp, prof.pitchDown);
            ApplyPose(0f);
        }

        // ================================================================== pushing (BK-16)
        // Flat tyre or chain off: Use on the bike walks it instead of riding. The player walks normally (footsteps, head bob, phone) at
        // no more than pushSpeed (1.2 m/s, no sprint); the bike rolls at their right side, a little ahead, turning with them; its
        // colliders are off (it is not a wall for the player). Use with nothing targeted lets go: the bike parks at the nearest valid
        // spot within 3 m, or where it stands. Getting on the bike, the save and the story see a parked bike between pushes.

        PlayerBike pushed;
        float pushYaw;
        Vector3 pushFrom;                                   // where the player walked the bike last (a car or a taxi may have moved them since)
        public bool Pushing { get { return !ReferenceEquals(pushed, null); } }
        public PlayerBike Pushed { get { return pushed; } }

        /// <summary>Null when the player can start pushing the bike now, else the reason.</summary>
        public string CanPush(PlayerBike b)
        {
            Init();
            if (b == null || b.Hidden) return "no bike";
            if (Active || Pushing) return "busy";
            if (b.Ridden) return "ridden";
            return null;
        }

        public void StartPush(PlayerBike b)
        {
            Init();
            if (b == null || Active || Pushing) return;
            pushed = b; prof = b.Profile;
            pushYaw = player.Yaw; pushFrom = transform.position;
            b.SetPushed(this);
            player.moveCap = prof.pushSpeed;
            if (interactor != null) interactor.SetRidePrompt(BikeContent.Current.promptLetGo, true);
            var h = PushChanged; if (h != null) h(true);
        }

        /// <summary>Lets go: the bike parks at the nearest valid spot within 3 m (or where it stands).</summary>
        public void StopPush()
        {
            var b = pushed;
            pushed = null;
            if (player != null) player.moveCap = 0f;
            if (b == null)
            {
                if (interactor != null) interactor.SetRidePrompt(null, false);
                var h0 = PushChanged; if (h0 != null) h0(false);
                return;
            }
            Vector3 at = b.transform.position; float yaw = b.Yaw;
            if (!b.Hidden)
            {
                if (!RideParking.Clear(pushFrom, at, transform, b.transform)) at = PlayerSide(yaw, b.transform);     // held through a fence (04-12)
                RideParking.Find(ref at, yaw, transform, b.transform);
                b.Park(at, yaw);
            }
            b.SetPushed(null);
            if (interactor != null) interactor.SetRidePrompt(null, false);
            var h = PushChanged; if (h != null) h(false);
        }

        // the first spot beside the player that a pushed bike can reach and stand on (else where the player stands)
        Vector3 PlayerSide(float yaw, Transform b)
        {
            var q = Quaternion.Euler(0f, yaw, 0f);
            for (int k = 0; k < 4; k++)
            {
                Vector3 p = pushFrom + q * (k == 0 ? new Vector3(0.5f, 0f, 0f) : k == 1 ? new Vector3(-0.65f, 0f, 0f) : new Vector3(0f, 0f, k == 2 ? -1.3f : 1.3f));
                if (RideParking.Clear(pushFrom, p, transform, b) && RideParking.Check(p, yaw, transform, b) == null) return p;
            }
            return pushFrom;
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (!Active && promptT > 0f)
            {
                promptT -= dt;
                if (promptT <= 0f && !NextLine() && interactor != null && !Pushing) interactor.SetRidePrompt(null, false);
            }
            if (Pushing && player != null && player.InCar) { StopPush(); return; }              // got into a car, a taxi or the bus: the bike stays (04-12)
            if (pushed == null) { if (!ReferenceEquals(pushed, null)) StopPush(); return; }   // the bike was destroyed (R2 #9)
            if ((interactor == null || interactor.Current == null) && Interactor.UsePressed()) { StopPush(); return; }
            TickPush(dt);
        }

        /// <summary>One frame of pushing: the bike to the player's right side (public for the tests).</summary>
        public void TickPush(float dt)
        {
            if (pushed == null) return;
            pushFrom = transform.position;
            pushYaw = Mathf.MoveTowardsAngle(pushYaw, player.Yaw, 240f * dt);
            var q = Quaternion.Euler(0f, pushYaw, 0f);
            Vector3 target = transform.position + q * new Vector3(prof.pushSide, 0f, prof.pushAhead);
            target = PlayerBike.GroundAt(target);
            Vector3 was = pushed.transform.position;
            if ((target - was).sqrMagnitude > 9f) was = target;                  // teleported: no spin across the jump
            if (NoRideZone.NoRideAt(target + Vector3.up * 0.5f))
            {
                // stairs, the café, indoors: the bike stays outside (parked where it stood), the player walks on
                var z = NoRideZone.At(target, RideZoneKind.NoRide);
                StopPush();
                ShowPrompt(z != null && !string.IsNullOrEmpty(z.reason) ? z.reason : BikeContent.Current.promptCantPark, false, 2f);
                return;
            }
            float ds = Vector3.Dot(target - was, q * Vector3.forward);
            pushed.Follow(target, pushYaw, 0f, ds, false, dt);
            if (interactor != null && promptT <= 0f) interactor.SetRidePrompt(BikeContent.Current.promptLetGo, true);
        }

        // ================================================================== frame

        /// <summary>One frame on the bike (GamePlayer.Tick calls it while Active).</summary>
        public void Tick(float dt, bool lookOk, bool moveOk)
        {
            Init();
            if (promptT > 0f) { promptT -= dt; if (promptT <= 0f) NextLine(); }
            if (bellT > 0f) bellT -= dt;
            switch (state)
            {
                case RideState.Mounting: Transition(dt, true); return;
                case RideState.Dismounting: Transition(dt, false); return;
                case RideState.Riding: Ride(dt, lookOk, moveOk); return;
            }
        }

        void Transition(float dt, bool mounting)
        {
            float secs = prof != null ? prof.mountSeconds : 0.5f;
            trans = Mathf.Min(1f, trans + dt / Mathf.Max(0.01f, secs));
            float u = Mathf.SmoothStep(0f, 1f, trans);
            SetFeet(Vector3.Lerp(fromFeet, toFeet, u));
            float e = Mathf.Lerp(fromEye, toEye, u);
            player.SetRideEye(e);
            if (mounting)
            {
                float body = Mathf.LerpAngle(fromYaw, toYaw, u);
                float view = Mathf.LerpAngle(fromYaw, toYaw + lookYaw, u);           // the view turns from the walking yaw to the clamped look
                player.RidePose(body, Mathf.DeltaAngle(body, view), Mathf.Lerp(fromPitch, pitch, u), 0f);
                if (trans >= 1f) FinishMount();
            }
            else
            {
                float body = Mathf.LerpAngle(fromYaw, toYaw, u);
                player.RidePose(body, Mathf.DeltaAngle(body, heading + lookYaw), fromPitch, 0f);
                if (bike != null) bike.Park(Vector3.Lerp(dismountFrom, parkOrigin, u), body);   // the bike rolls to its spot with the rider (R2 #3)
                if (trans >= 1f) FinishDismount();
            }
            player.RideMove(Vector3.zero, 0f);
            Iwatsuki.IwTrafficSystem.SetPlayerMotion(mounting && bike != null ? bike.transform.position : parkOrigin, Vector3.zero, Iwatsuki.TlPlayerMode.Riding, HeadingDir);   // standing while getting on / off (R1 #9)
        }

        void Ride(float dt, bool lookOk, bool moveOk)
        {
            var root = GameRoot.I;
            var s = GameSettings.Current;
            var c = BikeContent.Current;
            GameInput.Ensure();
            bool phoneUp = root != null && root.PhoneMode != PhoneState.Down;

            // ---- input
            float pedal = 0f, brake = 0f, steerIn = 0f; bool hard = false;
            if (moveOk)
            {
                if (useScripted) { pedal = scriptedPedal; brake = scriptedBrake; steerIn = scriptedSteer; hard = scriptedHard; }
                else
                {
                    if (GameInput.RidePedal != null) pedal = Mathf.Clamp01(GameInput.RidePedal.ReadValue<float>());
                    if (phoneUp && pedal > 0f && PhoneController.ScrollKey(GameInput.RidePedal.activeControl)) pedal = 0f;     // arrow up scrolls the phone in the hand (FR-146)
                    if (GameInput.RideBrake != null) brake = Mathf.Clamp01(GameInput.RideBrake.ReadValue<float>());
                    if (GameInput.RideStick != null)
                    {
                        float st = GameInput.RideStick.ReadValue<float>();              // the stick that walks also rides (R2P-5); the triggers keep working
                        pedal = Mathf.Max(pedal, RideMath.StickShare(st)); brake = Mathf.Max(brake, RideMath.StickShare(-st));
                    }
                    if (GameInput.RideSteer != null) steerIn = Mathf.Clamp(GameInput.RideSteer.ReadValue<float>(), -1f, 1f);
                    if (GameInput.RidePedalHard != null)
                    {
                        hardLatched = s.sprintToggle && RideMath.HardLatch(hardLatched, GameInput.RidePedalHard.WasPressedThisFrame(), pedal, brake);
                        hard = s.sprintToggle ? hardLatched : GameInput.RidePedalHard.IsPressed();
                    }
                    if (GameInput.RideBell != null && GameInput.RideBell.WasPressedThisFrame() && !(phoneUp && GameInput.FromPad(GameInput.RideBell))) RingBell();     // the pad's shoulder is "next app" then
                }
            }
            if (!moveOk) { pedal = 0f; brake = 1f; }                             // movement blocked (console, a modal): brake to a stop (R2 #8)
            if (bike != null && !bike.CanDrive) pedal = 0f;                      // empty battery: no drive, rolling and brakes still work (SC-4)
            if (moveOk && !useScripted && !phoneUp && bike != null && GameInput.RideMode != null && GameInput.RideMode.WasPressedThisFrame())
                bike.ToggleMode(Mathf.Abs(v) < 0.05f);                           // scooter pavement mode, only while stopped (SC-3)
            if (prof.Throttle) hard = false;
            if (phoneUp && pedal > 0.1f && root != null) { root.SetPhone(PhoneState.Down); phoneUp = false; }     // pedalling puts the phone away
            if (phoneUp) { pedal = 0f; brake = Mathf.Max(brake, 1f); }                                           // phone in hand: standing still

            // ---- look (relative to the heading); mouse steering option: the horizontal mouse steers, the view follows the bike
            Vector2 d = LookStep(dt, lookOk);
            if (s.bikeMouseSteer)
            {
                mouseSteer = RideMath.MouseSteer(mouseSteer, d.x, ref mouseIdle, dt);
                if (moveOk) steerIn = Mathf.Clamp(steerIn + mouseSteer, -1f, 1f);
                d.x = 0f;
            }
            else mouseSteer = 0f;
            lookYaw = Mathf.Clamp(lookYaw + d.x, -prof.lookYawLimit, prof.lookYawLimit);
            pitch = Mathf.Clamp(pitch - d.y, -prof.pitchUp, prof.pitchDown);
            lookIdle = d.sqrMagnitude > 1e-6f ? 0f : lookIdle + dt;
            lookYaw = RideMath.Recentre(prof, lookYaw, lookIdle, v, dt, s.bikeLookRecentre);

            // ---- phone request (Tab while moving: brake to a stop, then the phone comes up)
            if (root != null && !phoneUp && GameInput.Phone != null && GameInput.Phone.WasPressedThisFrame() && !GameInput.WindowsKey && Mathf.Abs(v) > 0.05f && root.Live) phoneWanted = true;
            if (phoneRequested) { phoneRequested = false; if (Mathf.Abs(v) > 0.05f) phoneWanted = true; }
            if (phoneWanted) { pedal = 0f; brake = 1f; }

            // ---- zones: brake to 0 over 0.3 s, then off
            Vector3 fwd = HeadingDir;
            if (!zoneStop && v > 0.05f && NoRideZone.NoRideAt(transform.position + fwd * (prof.seatBack + 0.9f) + Vector3.up * 0.5f))
            {
                zoneStop = true;
                var z = NoRideZone.At(transform.position + fwd * (prof.seatBack + 0.9f), RideZoneKind.NoRide);
                zoneReason = z != null && !string.IsNullOrEmpty(z.reason) ? z.reason : c.promptNoRide;
            }

            // ---- speed and steering
            var cond = bike != null ? bike.RideCondition : BikeCondition.Ok;
            bool chainOn = cond != BikeCondition.ChainOff;
            float v0 = v;
            if (zoneStop) v = Mathf.MoveTowards(v, 0f, Mathf.Max(Mathf.Abs(v0) / 0.3f, 2f) * dt);
            else v = RideMath.StepSpeed(prof, v, pedal, hard, brake, slopeSin, dt, chainOn);
            if (cond == BikeCondition.Flat && v > prof.flatMaxSpeed) v = prof.flatMaxSpeed;
            if (bike != null)
            {
                float capV = bike.SpeedCap;                                        // battery, pavement mode (SC-3, SC-4)
                if (capV > 0f && v > capV) v = Mathf.Max(capV, v - Mathf.Max(prof.brakeDecel, 2f) * dt);
            }
            if ((phoneUp || phoneWanted || !moveOk) && v < 0f) v = 0f;                     // braking for the phone never walks the bike back (review R1 #1)
            steer = RideMath.StepSteer(prof, steer, steerIn, v, dt);
            float yawRate = RideMath.YawRate(prof, v, steer);
            heading = Mathf.Repeat(heading + yawRate * dt, 360f);
            fwd = HeadingDir;

            // ---- front wheel: a wall or a car ahead stops the bike (from the first millimetre: no creeping into it, 04-6)
            Collider hitBy = null;
            bool ahead = v > 0f && Blocked(fwd, prof.probeAhead + prof.probeRadius, out hitBy);
            if (ahead)
            {
                if (v > 1.5f) Jolt();
                if (v > 2.5f) RaiseHardStop(v);
                if (v > 1.0f && hitBy != null && hitBy.gameObject.layer == VehicleLayer) { var nm = NearMiss; if (nm != null) nm(transform.position, v, NearMissKind.CarAhead); }
                v = 0f;
            }
            else if (v < 0f && Blocked(-fwd, prof.probeBack, out hitBy)) v = 0f;                 // the rear wheel, walking back
            // pedalling at a wall or in a slot: say how to get out (04-2). The line is built once per try, then held while the pedal is down
            if (ahead && pedal > 0.5f && Mathf.Abs(v0) < 0.05f)
            {
                if (blockedT <= 0f) backOutLine = null;
                blockedT += dt;
                if (blockedT >= 0.3f && promptT <= 0f)
                {
                    if (backOutLine == null) backOutLine = GameInput.KeyLabel(GameInput.RideBrake) + "  " + c.promptBackOut;
                    ShowPrompt(backOutLine, false, 2f);
                }
            }
            else blockedT = 0f;

            // ---- move
            Vector3 before = transform.position;
            player.RideMove(fwd * v, dt);
            Vector3 moved = transform.position - before;
            Vector3 flat = new Vector3(moved.x, 0f, moved.z);
            float along = Vector3.Dot(flat, fwd);
            if (dt > 0f && Mathf.Abs(v) > 0.3f && Mathf.Abs(along) < Mathf.Abs(v) * dt * 0.35f)
            {
                if (Mathf.Abs(v) > 1.5f) Jolt();                              // ran into something: stop with a jolt
                if (Mathf.Abs(v) > 2.5f) RaiseHardStop(Mathf.Abs(v));
                v = along / dt;
            }
            float ds = flat.magnitude;
            int edge = kerb.Step(moved.y, ds, dt);
            if (edge != 0) Jolt();
            if (edge > 0) { if (prof.kerbSpeed > 0f && v > prof.kerbSpeed) v = prof.kerbSpeed; }   // climbed a kerb (small wheels lose speed, SC-2)
            else if (ds > 0.005f) slopeSin = RideMath.Smooth(slopeSin, Mathf.Clamp(moved.y / ds, -0.4f, 0.4f), 0.3f, dt);
            pedalling = pedal > 0.05f && chainOn && v > 0.05f;
            BrakeInput = zoneStop ? 1f : brake;

            // ---- lean, camera, bike
            lean = RideMath.Smooth(lean, RideMath.LeanTarget(prof, v, yawRate), prof.leanTau, dt);
            joltT += dt;
            ApplyPose(dt);
            if (bike != null) bike.Follow(ParkedOrigin, heading, lean, along, pedalling, dt);
            still = Mathf.Abs(v) < 0.3f ? still + dt : 0f;

            // ---- traffic (BK-6): a moving leader
            Iwatsuki.IwTrafficSystem.SetPlayerMotion(ParkedOrigin, fwd * v, Iwatsuki.TlPlayerMode.Riding, fwd);

            // ---- phone gate
            bool moving = Mathf.Abs(v) > 0.05f || zoneStop;
            if (root != null) root.RidePocketsPhone = moving;
            if (phoneWanted && !moving && root != null)
            {
                phoneWanted = false; root.RidePocketsPhone = false;
                if (root.PhoneAllowed) root.SetPhone(GameSettings.Current.phoneTabAlwaysUse ? PhoneState.Use : PhoneState.InHand);
            }

            // ---- zone stop finished: off, bike parked outside
            if (zoneStop && Mathf.Abs(v) < 0.01f) { ForceDismount(zoneReason, false); zoneStop = false; return; }

            // ---- getting off and the prompt line
            bool inHand = root != null && root.PhoneMode == PhoneState.InHand;                 // getting off puts the phone away (FR-240)
            bool offPressed = moveOk && !GameRoot.InputConsumedThisFrame && GameInput.RideDismount != null
                && (inHand ? GameInput.PressedBesidePhone(GameInput.RideDismount) : !phoneUp && GameInput.RideDismount.WasPressedThisFrame());
            if (offPressed)
            {
                if (inHand) root.SetPhone(PhoneState.Down);
                string why = TryDismount();
                if (why != null) ShowPrompt(why, false, 2f);
                return;
            }
            if (promptT <= 0f && interactor != null)
            {
                if (phoneUp && !inHand) interactor.SetRidePrompt(null, false);
                else if (Mathf.Abs(v) <= prof.dismountMaxSpeed && !FirstHints.RideLine) interactor.SetRidePrompt(c.promptGetOff, true);     // the keys of a first ride come before it (R2P-5)
                else interactor.SetRidePrompt(null, false);
            }
        }

        void Jolt() { if (joltT > 0.1f) { joltT = 0f; var h = Jolted; if (h != null) h(); } }
        void RaiseHardStop(float speed) { var h = HardStop; if (h != null) h(transform.position, speed); }

        bool phoneRequested;
        /// <summary>The phone key while riding (tests and scripts): brakes to a stop first when moving, then the phone comes up.</summary>
        public void RequestPhone() { if (Riding) phoneRequested = true; }

        /// <summary>Rings the bell, at most once per 0.6 s (one ring lasts that long, 04-16).</summary>
        public void RingBell()
        {
            if (bellT > 0f) return;
            bellT = 0.6f;
            var h = BellRung; if (h != null) h(transform.position);
        }

        // the look input of this frame (degrees) with the "mouse smoothing" option, the same as on foot (GamePlayer.Tick, 02-15)
        Vector2 LookStep(float dt, bool lookOk)
        {
            if (!lookOk) { lookPending = Vector2.zero; return Vector2.zero; }
            return GameInput.SmoothedLook(ref lookPending, dt);
        }

        /// <summary>Shows a short line in the prompt slot for `seconds` (on foot or riding): the rental scooter's messages (SC-5). A line
        /// that is still up (a zone's reason, "Slow down") is read to its end first (04-13). Constant strings only (no per-frame building).</summary>
        public void ShowLine(string text, float seconds)
        {
            if (string.IsNullOrEmpty(text)) return;
            if (promptT > 0f && promptText != text && promptText != backOutLine) { nextText = text; nextSecs = seconds; }
            else ShowPrompt(text, false, seconds);
        }

        // the shown line ended: the waiting one, if any
        bool NextLine()
        {
            string t = nextText; nextText = null; promptText = null;
            if (t == null) return false;
            ShowPrompt(t, false, nextSecs);
            return true;
        }

        void ShowPrompt(string text, bool withKey, float seconds)
        {
            promptText = text; promptT = seconds;
            if (interactor != null) interactor.SetRidePrompt(text, withKey);
        }

        void ApplyPose(float dt)
        {
            var s = GameSettings.Current;
            float roll = RideMath.CameraRoll(prof, lean, s.bikeCameraRoll);
            player.RidePose(heading, lookYaw, pitch, -roll);
            player.SetRideEye(prof.eyeHeight + RideMath.Jolt(prof, joltT) * s.HeadBobScale);
            if (player.walkingRig != null) player.walkingRig.fieldOfView = s.fov + RideMath.FovOffset(prof, Mathf.Max(0f, v), s.bikeCameraRoll);
        }

        void SetFeet(Vector3 feet)
        {
            var cc = player.Controller;
            bool was = cc.enabled; cc.enabled = false;
            transform.position = feet;
            cc.enabled = was;
            Physics.SyncTransforms();
        }

        /// <summary>Layer of the traffic vehicles (TL review M5: layer 8 "Vehicle").</summary>
        public const int VehicleLayer = 8;

        bool Blocked(Vector3 fwd, float reach, out Collider hit)
        {
            hit = null;
            // a thin heading-aligned box swept from the rider along fwd (the front wheel, or the rear wheel when walking back), from the
            // climbable step height (stepOffset) up to probeUp + probeRadius, probeRadius half-wide, over `reach`; a hit only blocks when its surface is
            // steeper than the slope limit (+3 deg), so rising ground ahead never stops the bike. The old sphere at probeUp passed
            // over a 0.30 m step once the controller's skin lifted the feet (Unity run 2026-12-20; review of that run: slopes)
            float lo = prof.stepOffset, hi = Mathf.Max(lo + 0.1f, prof.probeUp + prof.probeRadius);
            Vector3 c = transform.position + Vector3.up * ((lo + hi) * 0.5f);
            var half = new Vector3(prof.probeRadius, (hi - lo) * 0.5f, 0.05f);
            int n = Physics.BoxCastNonAlloc(c, half, fwd, probeHits, Quaternion.LookRotation(fwd, Vector3.up), reach, ~0, QueryTriggerInteraction.Ignore);
            float wallAngle = prof.slopeLimit + 3f;
            for (int i = 0; i < n; i++)
            {
                var col = probeHits[i].collider;
                if (col == null || col is CharacterController) continue;
                var t = col.transform;
                if (t == transform || t.IsChildOf(transform) || (bike != null && t.IsChildOf(bike.transform))) continue;
                if (probeHits[i].distance > 0f && Vector3.Angle(probeHits[i].normal, Vector3.up) <= wallAngle) continue;   // ground that rises: ride on
                hit = col;
                return true;
            }
            return false;
        }

        // steps the parking spot back until the front-wheel probe is outside every no-ride zone; each 0.25 m step must be free of
        // walls and cars, else it stops where it is (review R2 #6)
        Vector3 PushBack(Vector3 origin, Vector3 hfwd, Transform ignoreB)
        {
            for (int k = 0; k < 12 && NoRideZone.NoRideAt(origin + hfwd * (0.9f + prof.probeRadius) + Vector3.up * 0.5f); k++)
            {
                Vector3 next = origin - hfwd * 0.25f;
                if (!RideParking.Clear(origin, next, transform, ignoreB)) break;
                origin = next;
            }
            return origin;
        }

        /// <summary>True when a standing capsule (1.8 m, radius r) at feet touches no solid collider other than the player and `ignore`.</summary>
        bool StandFree(Vector3 feet, float r, Transform ignore)
        {
            Vector3 a = feet + Vector3.up * (r + 0.05f), b = feet + Vector3.up * (1.8f - r);
            int n = Physics.OverlapCapsuleNonAlloc(a, b, r, overlap, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var col = overlap[i];
                if (col == null || col is CharacterController) continue;
                var t = col.transform;
                if (t == transform || t.IsChildOf(transform) || (ignore != null && t.IsChildOf(ignore))) continue;
                return false;
            }
            return true;
        }

        /// <summary>Dev console / story: switch the ride profile (e.g. "mamachari_assist").</summary>
        public void SetProfile(string id)
        {
            var p = BikeContent.Current.Profile(id);
            var ob = OwnBike; if (ob != null) ob.profileId = p.id;
            if (Active) { prof = p; player.SetRideController(prof); NoRideZone.Motor = prof.Throttle; }
        }
    }
}
