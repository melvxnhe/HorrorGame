// GamePlayer.cs  -  the game's first-person controller (Phase C, PLAN C1; RESEARCH_PHONE_INTERACTION R1). Replaces IwWalker in the
// game scenes (GameAssembler.Player); same hierarchy and numbers as IwWalker: this object (yaw, CharacterController 1.8 m, feet)
// -> Head (pitch, eye 1.6 m) -> walking rig (FtfViewpointRig + FtfHeadBob + FtfFovKick); walk 1.5 / sprint 2.0 m/s (the speeds
// the §8.1 bob values are given for), gravity. FtfHeadBob.SetMoveState and FtfFovKick.SetSprinting every frame (§8.1, §10.4);
// FtfFootsteps (on this object, built by the world builder) keeps playing one step per FtfHeadBob.Stepped (audio rule 4).
// Additions over IwWalker:
//   input through GameInput actions (rebindable), only when the GameRoot gates allow (LookAllowed / MoveAllowed);
//   mouse sensitivity / invert from GameInput.LookDegrees, optional smoothing (settings 0 off, 1 low 30 ms, 2 high 70 ms);
//   sprint hold or toggle (settings); crouch (C, toggle or hold): eye 1.6 -> 1.05 m over 0.25 s, controller height 1.8 -> 1.2,
//   speed x0.6, no sprint, cannot stand up under a ceiling (RP R1); phone in hand: normal speed, no sprint (Town life TL-8);
//   FOV setting = the walking rig's base FOV (55-80, §8.1 default 60), sprint kick (+5, §8.1) only if the sprintFov option is on;
//   head-bob scale (FtfHeadBob.amplitudeScale: Full 1 / Reduced 0.5 / Off 0; steps keep firing, DECISIONS C-3);
//   Teleport, and save capture / restore (position, yaw, pitch, crouched) for the SaveSystem.
//   the bike (Design/Bike, BK-1): with a BikeRider on this object and the player on the bike, Tick hands the frame to BikeRider.Tick
//   instead of Walk(); the rider drives the controller through RideMove (head bob held at speed 0, so no steps fire: audio rule 4,
//   BK-2), the pose through RidePose / SetRideEye and the controller shape through SetRideController.
// No zoom while walking (§8.1). No per-frame allocation.
using UnityEngine;

namespace Game
{
    [RequireComponent(typeof(CharacterController))]
    [DisallowMultipleComponent]
    public sealed class GamePlayer : MonoBehaviour
    {
        [Header("Wiring (filled by GameAssembler.Player; found in children when empty)")]
        [Tooltip("Pitch node at eye height.")] public Transform head;
        [Tooltip("The walking rig (FtfViewpointRig + FtfHeadBob + FtfFovKick).")] public FtfViewpointRig walkingRig;
        [Tooltip("The bike rider on this object (Design/Bike); found when empty, optional.")] public BikeRider rider;
        [Tooltip("The car passenger on this object (Design/CarRides); found when empty, optional.")] public CarPassenger passenger;

        [Header("Walk (§8.1, RP R1)")]
        public float walkSpeed = 1.5f;
        /// <summary>Speed cap on foot (m/s; 0 = none) and no sprint: set by BikeRider while the player pushes the bike (BK-16).</summary>
        [System.NonSerialized] public float moveCap;
        public float sprintSpeed = 2.0f;
        public float gravity = -9.81f;
        public float eyeHeight = 1.6f;
        public float standHeight = 1.8f;
        public float radius = 0.3f;

        [Header("Crouch (RP R1)")]
        public float crouchEyeHeight = 1.05f;
        public float crouchHeight = 1.2f;
        [Tooltip("Seconds for the eye to move between standing and crouched.")] public float crouchSeconds = 0.25f;
        public float crouchSpeedFactor = 0.6f;
        [Tooltip("Speed factor while the phone is in hand (Town life M1, DECISIONS TL-8: the owner chose the normal walking speed). Sprint is off while the phone is in hand.")]
        public float inHandSpeedFactor = 1f;

        [Header("Look")]
        public float pitchLimit = 85f;

        [Header("Tests / scripted moves")]
        [Tooltip("When set, used instead of the Move action (x strafe, y forward), still gated by MoveAllowed.")]
        public bool useScriptedMove;
        public Vector2 scriptedMove;
        public bool scriptedSprint;

        CharacterController cc;
        FtfHeadBob bob;
        FtfFovKick kick;
        float yaw, pitch, verticalVelocity, eye;
        bool crouched, sprintLatched, inited;
        Vector2 lookPending;
        static readonly Collider[] overlap = new Collider[16];

        public float Yaw { get { return yaw; } }
        /// <summary>The walking rig's head bob (phone step sway, Town life M1); null before the rig is found.</summary>
        public FtfHeadBob Bob { get { return bob; } }
        public float Pitch { get { return pitch; } }
        public bool Crouched { get { return crouched; } }
        public bool Sprinting { get; private set; }
        /// <summary>Horizontal speed of the last frame in m/s (0 when standing or airborne).</summary>
        public float HorizontalSpeed { get; private set; }
        public float EyeHeightNow { get { return eye; } }
        public CharacterController Controller { get { Init(); return cc; } }
        public Transform Eye { get { return walkingRig != null ? walkingRig.transform : head; } }
        /// <summary>The player is on the bike (getting on, riding or getting off).</summary>
        public bool OnBike { get { return rider != null && rider.Active; } }
        /// <summary>The player sits in a car (Design/CarRides).</summary>
        public bool InCar { get { return passenger != null && passenger.Active; } }

        void Awake()
        {
            Init();
            var r = GameRoot.I; if (r != null && r.Player == null) r.Player = this;
            Iwatsuki.IwTrafficSystem.Player = transform;                    // Living Iwatsuki M3: vehicles brake for the player's feet
            Iwatsuki.IwTrafficSystem.PlayerRadius = radius;
            Iwatsuki.IwTrafficSystem.SetPlayerMotion(transform.position, Vector3.zero, Iwatsuki.TlPlayerMode.Walking);   // Design/Bike BK-6
        }

        void OnDestroy() { if (Iwatsuki.IwTrafficSystem.Player == transform) Iwatsuki.IwTrafficSystem.Player = null; }

        void OnEnable() { GameSettings.Changed += ApplySettings; ApplySettings(); }
        void OnDisable() { GameSettings.Changed -= ApplySettings; }

        public void Init()
        {
            if (inited) return;
            inited = true;
            cc = GetComponent<CharacterController>();
            SetControllerHeight(standHeight);
            cc.radius = radius; cc.stepOffset = 0.3f; cc.slopeLimit = 45f;
            cc.minMoveDistance = 0f;                        // the default 1 mm drops every step at very high frame rates (batch mode, uncapped menus)
            if (head == null)
            {
                var t = transform.Find("Head");
                if (t == null) { t = new GameObject("Head").transform; t.SetParent(transform, false); }
                head = t;
            }
            eye = eyeHeight;
            head.localPosition = new Vector3(0f, eye, 0f);
            if (walkingRig == null) walkingRig = GetComponentInChildren<FtfViewpointRig>(true);
            if (rider == null) rider = GetComponent<BikeRider>();
            if (passenger == null) passenger = GetComponent<CarPassenger>();
            if (walkingRig != null)
            {
                bob = walkingRig.GetComponent<FtfHeadBob>();
                kick = walkingRig.GetComponent<FtfFovKick>();
                if (bob != null) bob.CaptureRest();
            }
            yaw = transform.eulerAngles.y;
            float p0 = head.localEulerAngles.x; pitch = p0 > 180f ? p0 - 360f : p0;     // keep the built start pitch
        }

        /// <summary>FOV, sprint kick and head-bob scale from GameSettings (also on GameSettings.Changed).</summary>
        public void ApplySettings()
        {
            Init();
            var s = GameSettings.Current;
            if (walkingRig != null) walkingRig.fieldOfView = s.fov;            // the rig lerps its current FOV to it (§8.1 zoom formula)
            // C2-A #10: under the pause (timeScale 0) the rig's Lerp does not move, so the FOV slider in the pause menu showed nothing.
            // One Tick with dt 1 s snaps it (Lerp factor 5 * dt clamps to 1); the walking rig has no look cone, so Tick only sets the FOV.
            var r = GameRoot.I;
            if (walkingRig != null && r != null && r.Mode == GameMode.Paused && walkingRig.enabled && walkingRig.gameObject.activeInHierarchy) walkingRig.Tick(1f);
            if (kick != null) kick.baseFov = s.fov;
            if (bob != null) bob.amplitudeScale = s.HeadBobScale;             // DECISIONS C-3
            if (!s.sprintToggle) sprintLatched = false;
        }

        void SetControllerHeight(float h)
        {
            cc.height = h; cc.center = new Vector3(0f, h * 0.5f, 0f);
        }

        /// <summary>World capsule of the controller (bottom and top sphere centres, radius) for door / drawer blocking tests.</summary>
        public void GetCapsule(out Vector3 bottom, out Vector3 top, out float r)
        {
            Init();
            r = cc.radius;
            float h = Mathf.Max(cc.height, 2f * r);
            Vector3 c = transform.TransformPoint(cc.center);
            bottom = c - Vector3.up * (h * 0.5f - r);
            top = c + Vector3.up * (h * 0.5f - r);
        }

        /// <summary>True when there is room to stand up (no solid collider in the standing capsule above the crouched one).</summary>
        public bool CanStand()
        {
            Init();
            float r = cc.radius * 0.9f;
            Vector3 feet = transform.position;
            Vector3 a = feet + Vector3.up * (crouchHeight - r);              // top of the crouched capsule
            Vector3 b = feet + Vector3.up * (standHeight - r + 0.02f);       // top of the standing capsule
            int n = Physics.OverlapCapsuleNonAlloc(a, b, r, overlap, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = overlap[i];
                if (c == cc || c.transform.IsChildOf(transform)) continue;
                return false;
            }
            return true;
        }

        /// <summary>Crouch on/off. Standing up fails (returns false) under a ceiling.</summary>
        public bool SetCrouched(bool value, bool instant = false)
        {
            Init();
            if (!value && crouched && !CanStand()) return false;
            crouched = value;
            if (crouched) SetControllerHeight(crouchHeight);
            else SetControllerHeight(standHeight);
            if (instant) { eye = crouched ? crouchEyeHeight : eyeHeight; head.localPosition = new Vector3(0f, eye, 0f); }
            return true;
        }

        /// <summary>Moves the player (feet position) and sets yaw and pitch (degrees, positive pitch = look down as in Unity).</summary>
        public void Teleport(Vector3 feet, float yawDegrees, float pitchDegrees = 0f)
        {
            Init();
            bool was = cc.enabled; cc.enabled = false;
            transform.position = feet; yaw = yawDegrees; pitch = Mathf.Clamp(pitchDegrees, -pitchLimit, pitchLimit); verticalVelocity = 0f;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f); head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            lookPending = Vector2.zero;
            cc.enabled = was;
            Physics.SyncTransforms();
            if (bob != null) bob.ResetBob();
            if (rider != null && rider.Active) rider.OnTeleported(yaw);
            if (passenger != null && passenger.Active && !seatMove) passenger.OnTeleported();
        }
        bool seatMove;

        /// <summary>Sets yaw and pitch without moving (tools that steer the player, e.g. the perf walk).</summary>
        public void SetLook(float yawDegrees, float pitchDegrees)
        {
            Init();
            yaw = yawDegrees; pitch = Mathf.Clamp(pitchDegrees, -pitchLimit, pitchLimit);
            transform.rotation = Quaternion.Euler(0f, yaw, 0f); head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }

        // ---- save (called by SaveSystem)
        public void CaptureInto(SaveData d)
        {
            Init();
            d.playerPos = transform.position; d.playerYaw = yaw; d.playerPitch = pitch; d.crouched = crouched;
        }

        public void RestoreFrom(SaveData d)
        {
            Init();
            Teleport(d.playerPos, d.playerYaw, d.playerPitch);
            crouched = false; SetControllerHeight(standHeight);
            if (d.crouched) SetCrouched(true, true); else { eye = eyeHeight; head.localPosition = new Vector3(0f, eye, 0f); }
            sprintLatched = false;
        }

        static readonly float[] clearRings = { 0.3f, 0.5f, 0.8f, 1.2f, 1.6f, 2.1f };
        /// <summary>After a load: a place that was free when the game was saved can be taken now (a door that stands closed in the night town,
        /// a chair, a cart). Moves the player to the nearest free ground on the same side of every wall, at most 2.1 m away (FR-2, FR-71).
        /// True when the player stands free.</summary>
        public bool ClearSpot()
        {
            Init();
            if (!cc.enabled || OnBike || InCar) return true;                    // seated or riding: the vehicle owns the place
            Physics.SyncTransforms();
            Vector3 feet = transform.position;
            if (SpotFree(feet)) return true;
            for (int ring = 0; ring < clearRings.Length; ring++)
                for (int k = 0; k < 12; k++)
                {
                    float a = (yaw + k * 30f) * Mathf.Deg2Rad;
                    Vector3 p = feet + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * clearRings[ring];
                    RaycastHit hit;
                    if (!Physics.Raycast(p + Vector3.up, Vector3.down, out hit, 1.4f, ~0, QueryTriggerInteraction.Ignore) || Mathf.Abs(hit.point.y - feet.y) > 0.4f) continue;
                    p.y = hit.point.y + 0.02f;
                    if (Physics.Linecast(feet + Vector3.up, p + Vector3.up, ~0, QueryTriggerInteraction.Ignore) || !SpotFree(p)) continue;
                    Teleport(p, yaw, pitch);
                    return true;
                }
            Debug.LogWarning("GamePlayer: no free place near " + feet + " after the load");
            return false;
        }

        /// <summary>Nothing solid in the body above step height (0.35 m) at `feet`; the player's own colliders do not count.</summary>
        bool SpotFree(Vector3 feet)
        {
            float r = cc.radius * 0.9f;
            int n = Physics.OverlapCapsuleNonAlloc(feet + Vector3.up * (0.35f + r), feet + Vector3.up * Mathf.Max(0.35f + r, cc.height - r), r, overlap, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (overlap[i] != cc && !overlap[i].transform.IsChildOf(transform)) return false;
            return true;
        }

        // ---- the bike (BikeRider only)
        /// <summary>Body yaw = the bike's heading; the head turns by lookYaw (relative), pitches and rolls (degrees).</summary>
        public void RidePose(float bodyYaw, float lookYaw, float pitchDegrees, float rollDegrees)
        {
            Init();
            yaw = bodyYaw; pitch = pitchDegrees;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            head.localRotation = Quaternion.Euler(pitch, lookYaw, rollDegrees);
        }

        /// <summary>Eye height above the feet while on the bike (the rider's saddle eye plus the kerb jolt).</summary>
        public void SetRideEye(float e) { Init(); eye = e; head.localPosition = new Vector3(0f, e, 0f); }

        /// <summary>The controller's shape on the bike (profile radius, step offset, slope limit) or back to walking (0.3 / 0.3 / 45).</summary>
        public void SetRideController(RideProfile p)
        {
            Init();
            if (crouched) { crouched = false; SetControllerHeight(standHeight); }
            if (p != null) { cc.radius = p.radius; cc.stepOffset = p.stepOffset; cc.slopeLimit = p.slopeLimit; }
            else { cc.radius = radius; cc.stepOffset = 0.3f; cc.slopeLimit = 45f; }
        }

        /// <summary>One controller move on the bike: horizontal velocity plus gravity. Holds the head bob at speed 0 (no steps fire, audio
        /// rule 4 / BK-2) and the sprint kick off; HorizontalSpeed is the real speed (phone "walking" messages count riding as moving).</summary>
        public void RideMove(Vector3 horizontalVelocity, float dt)
        {
            Init();
            if (cc.enabled)
            {
                if (cc.isGrounded && verticalVelocity < 0f) verticalVelocity = -1f; else verticalVelocity += gravity * dt;
                cc.Move((horizontalVelocity + Vector3.up * verticalVelocity) * dt);
            }
            var v = cc.velocity; float horizontal = new Vector2(v.x, v.z).magnitude;
            HorizontalSpeed = horizontal > 0.05f ? horizontal : 0f;
            Sprinting = false;
            if (bob != null) bob.SetMoveState(0f, false);
            if (kick != null) kick.SetSprinting(false);
        }

        /// <summary>Back on foot after the bike: yaw (degrees) = the old heading plus the head's look yaw; eye and pitch kept.</summary>
        public void EndRide(float newYaw)
        {
            Init();
            yaw = newYaw;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            verticalVelocity = 0f;
            SetRideController(null);
            ApplySettings();
            if (bob != null) bob.ResetBob();
        }

        // ---- the car (CarPassenger only, Design/CarRides 6.5)
        /// <summary>Seated in a car: feet and body yaw from the seat, the head turns by lookYaw (relative) and pitches; eye height above
        /// the feet. The controller is off (the car carries the player), the head bob is held at speed 0 (no steps: audio rule 4) and
        /// HorizontalSpeed is 0 (a passenger is not walking).</summary>
        public void SeatPose(Vector3 feet, float bodyYaw, float lookYaw, float pitchDegrees, float eyeHeight)
        {
            Init();
            if (cc.enabled) cc.enabled = false;
            if (crouched) { crouched = false; SetControllerHeight(standHeight); }
            transform.position = feet;
            yaw = bodyYaw; pitch = pitchDegrees; eye = eyeHeight;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            head.localPosition = new Vector3(0f, eye, 0f);
            head.localRotation = Quaternion.Euler(pitch, lookYaw, 0f);
            verticalVelocity = 0f; HorizontalSpeed = 0f; Sprinting = false;
            if (bob != null) bob.SetMoveState(0f, false);
            if (kick != null) kick.SetSprinting(false);
        }

        /// <summary>Out of the car: standing at feet facing yaw, controller back on, settings (FOV) re-applied.</summary>
        public void EndSeat(Vector3 feet, float newYaw)
        {
            Init();
            eye = eyeHeight; head.localPosition = new Vector3(0f, eye, 0f);
            cc.enabled = true;
            seatMove = true;
            try { Teleport(feet, newYaw, 0f); } finally { seatMove = false; }
            ApplySettings();
        }

        void Update() { Tick(Time.deltaTime); }

        /// <summary>One frame (Update calls it; tests can call it with a fixed dt).</summary>
        public void Tick(float dt)
        {
            Init();
            var root = GameRoot.I;
            var s = GameSettings.Current;
            bool lookOk = root == null || root.LookAllowed;
            bool moveOk = root == null || root.MoveAllowed;
            bool inHand = root != null && root.PhoneMode == PhoneState.InHand;
            GameInput.Ensure();
            if (rider != null && rider.Active) { lookPending = Vector2.zero; sprintLatched = false; rider.Tick(dt, lookOk, moveOk); return; }
            if (passenger != null && passenger.Active) { lookPending = Vector2.zero; sprintLatched = false; passenger.Tick(dt, lookOk); return; }

            // ---- look (GameInput.SmoothedLook: sensitivity + invert; optional smoothing keeps the total rotation)
            if (lookOk && GameInput.Look != null)
            {
                Vector2 d = GameInput.SmoothedLook(ref lookPending, dt);
                yaw += d.x;
                pitch = Mathf.Clamp(pitch - d.y, -pitchLimit, pitchLimit);
                transform.rotation = Quaternion.Euler(0f, yaw, 0f);
                head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            }
            else lookPending = Vector2.zero;

            // ---- crouch (toggle or hold)
            if (moveOk && GameInput.Crouch != null)
            {
                if (s.crouchHold)
                {
                    bool want = GameInput.Crouch.IsPressed();
                    if (want != crouched) SetCrouched(want);                // stays down under a ceiling until there is room
                }
                else if (GameInput.Crouch.WasPressedThisFrame()) SetCrouched(!crouched);
            }
            else if (s.crouchHold && crouched && !moveOk) { /* keep the pose while a menu or the phone owns the input */ }
            float target = crouched ? crouchEyeHeight : eyeHeight;
            if (!Mathf.Approximately(eye, target))
            {
                float rate = Mathf.Abs(eyeHeight - crouchEyeHeight) / Mathf.Max(1e-3f, crouchSeconds);
                eye = Mathf.MoveTowards(eye, target, rate * dt);
                head.localPosition = new Vector3(0f, eye, 0f);
            }

            // ---- move
            Vector2 mv = Vector2.zero; bool sprintKey = false;
            if (moveOk)
            {
                if (useScriptedMove) { mv = scriptedMove; sprintKey = scriptedSprint; }
                else if (GameInput.Move != null)
                {
                    mv = GameInput.Move.ReadValue<Vector2>();
                    if (s.sprintToggle) { if (GameInput.Sprint.WasPressedThisFrame()) sprintLatched = !sprintLatched; sprintKey = sprintLatched; }
                    else sprintKey = GameInput.Sprint.IsPressed();
                }
            }
            Walk(mv.x, mv.y, sprintKey, inHand, dt);
        }

        void Walk(float ax, float az, bool sprintKey, bool inHand, float dt)
        {
            Vector3 dir = transform.right * ax + transform.forward * az;
            if (dir.sqrMagnitude > 1f) dir.Normalize();
            bool wantsMove = dir.sqrMagnitude > 1e-4f;
            if (!wantsMove) sprintLatched = false;                          // toggle sprint ends when the player stops
            bool sprintAllowed = sprintKey && wantsMove && !crouched && !inHand && moveCap <= 0f;
            float speed = sprintAllowed ? sprintSpeed : walkSpeed;
            if (moveCap > 0f) speed = Mathf.Min(speed, moveCap);
            if (crouched) speed *= crouchSpeedFactor;
            if (inHand) speed *= inHandSpeedFactor;
            if (cc.enabled)
            {
                // on the ground the downward part must cover the drop of a slope at this speed, else the controller leaves the ground on every
                // second frame downhill and the speed, the bob and the steps stutter (01-6; stairs and ramps up to the slope limit)
                if (cc.isGrounded && verticalVelocity < 0f) verticalVelocity = -Mathf.Max(1f, dir.magnitude * speed * Mathf.Tan(cc.slopeLimit * Mathf.Deg2Rad));
                else verticalVelocity += gravity * dt;
                cc.Move((dir * speed + Vector3.up * verticalVelocity) * dt);
            }
            var v = cc.velocity; float horizontal = new Vector2(v.x, v.z).magnitude;      // real speed: stops at walls
            bool moving = horizontal > 0.05f && cc.isGrounded;
            HorizontalSpeed = moving ? horizontal : 0f;
            Sprinting = sprintAllowed && moving;
            if (bob != null) bob.SetMoveState(HorizontalSpeed, Sprinting);
            if (kick != null) kick.SetSprinting(Sprinting && GameSettings.Current.sprintFov);
        }
    }
}
