// IwWalker.cs  -  the first-person walker of the Iwatsuki street world (phase W). Story-neutral: walk, sprint, look. Nothing else.
//   WASD + mouse look (unsmoothed, §8.1 "Mouse look"), Shift = sprint, walk 1.5 m/s and sprint 2.0 m/s (the speeds the §8.1 head-bob
//   values are given for), eye height 1.6 m, gravity. Left click locks the cursor, Esc releases it.
//   Feeds the walking rig's FtfHeadBob.SetMoveState(speed, sprinting) and FtfFovKick.SetSprinting every frame (§8.1, §10.4); FtfFootsteps
//   (on this object) plays one step per FtfHeadBob.Stepped (CLAUDE.md audio rule 4, S§5.1). No zoom while walking (§8.1).
// Hierarchy (built by Iwatsuki.EditorTools.IwWorldBuilder): this object (yaw, CharacterController, feet) -> Head (pitch, at eye height)
//   -> FtfRig_Walking prefab instance (camera, FtfViewpointRig, FtfHeadBob, FtfFovKick). The bob moves only the rig node.
// Input: Input System package, devices polled directly (Keyboard.current / Mouse.current) like the Look Lab viewer (DECISIONS D7);
//   no actions asset. Game code lives in Assets/Iwatsuki (assembly Iwatsuki), never references LookLab (proposed DECISIONS row).
using UnityEngine;
using UnityEngine.InputSystem;

namespace Iwatsuki
{
    [RequireComponent(typeof(CharacterController))]
    [DisallowMultipleComponent]
    public class IwWalker : MonoBehaviour
    {
        [Header("Wiring (filled by the world builder; found in children when empty)")]
        [Tooltip("Pitch node at eye height.")] public Transform head;
        [Tooltip("The walking rig (FtfViewpointRig + FtfHeadBob + FtfFovKick).")] public FtfViewpointRig walkingRig;

        [Header("Walk (§8.1)")]
        public float walkSpeed = 1.5f;
        public float sprintSpeed = 2.0f;
        public float eyeHeight = 1.6f;
        public float gravity = -9.81f;

        [Header("Mouse look (unsmoothed, §8.1)")]
        [Tooltip("Degrees per mouse count (same feel as the Look Lab rigs, 0.1333).")]
        public float degreesPerCount = FtfLookMath.DegreesPerCount;
        public float pitchLimit = 85f;

        [Tooltip("False = no movement and no look (e.g. while a game shows a menu). The bob eases to rest.")]
        public bool inputEnabled = true;

        [Header("Debug (dev console, W33)")]
        [Tooltip("Multiplies walk and sprint speed (console `speed`). 1 = the §8.1 speeds.")] public float speedScale = 1f;
        [Tooltip("Free flight without gravity or collision (console `fly`): WASD along the view, Space up, Ctrl down, Shift x3. No head bob.")]
        public bool fly;
        public const float FlySpeed = 6f;

        CharacterController cc;
        FtfHeadBob bob;
        FtfFovKick kick;
        float yaw, pitch, verticalVelocity;

        public float Yaw { get { return yaw; } }
        public float Pitch { get { return pitch; } }
        /// <summary>Horizontal speed of the last frame in m/s (0 when standing or airborne).</summary>
        public float HorizontalSpeed { get; private set; }

        void Awake()
        {
            cc = GetComponent<CharacterController>();
            cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0f, 0.9f, 0f); cc.stepOffset = 0.3f; cc.slopeLimit = 45f;
            if (head == null)
            {
                var t = transform.Find("Head");
                if (t == null) { t = new GameObject("Head").transform; t.SetParent(transform, false); }
                head = t;
            }
            head.localPosition = new Vector3(0f, eyeHeight, 0f);
            if (walkingRig == null) walkingRig = GetComponentInChildren<FtfViewpointRig>(true);
            if (walkingRig != null)
            {
                bob = walkingRig.GetComponent<FtfHeadBob>();
                kick = walkingRig.GetComponent<FtfFovKick>();
                if (bob != null) bob.CaptureRest();
            }
            yaw = transform.eulerAngles.y;
            float p0 = head.localEulerAngles.x; pitch = p0 > 180f ? p0 - 360f : p0;     // keep the built start pitch
        }

        /// <summary>Moves the walker (feet position) and sets yaw and pitch (degrees, positive = look down as in Unity).</summary>
        public void TeleportTo(Vector3 feet, float yawDegrees, float pitchDegrees = 0f)
        {
            bool was = cc.enabled; cc.enabled = false;
            transform.position = feet; yaw = yawDegrees; pitch = Mathf.Clamp(pitchDegrees, -pitchLimit, pitchLimit); verticalVelocity = 0f;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f); head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            cc.enabled = was;
        }

        void Update()
        {
            var kb = Keyboard.current; var mouse = Mouse.current;
            float dt = Time.deltaTime;
            bool live = false;
            if (kb != null && mouse != null)
            {
                if (inputEnabled && Cursor.lockState != CursorLockMode.Locked && mouse.leftButton.wasPressedThisFrame) { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
                if (inputEnabled && kb.escapeKey.wasPressedThisFrame) { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
                live = inputEnabled && Cursor.lockState == CursorLockMode.Locked;
            }

            float ax = 0f, az = 0f; bool shift = false;
            if (live)
            {
                Vector2 d = mouse.delta.ReadValue();
                yaw += d.x * degreesPerCount;
                pitch = Mathf.Clamp(pitch - d.y * degreesPerCount, -pitchLimit, pitchLimit);
                transform.rotation = Quaternion.Euler(0f, yaw, 0f);
                head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
                if (kb.dKey.isPressed) ax += 1f;
                if (kb.aKey.isPressed) ax -= 1f;
                if (kb.wKey.isPressed) az += 1f;
                if (kb.sKey.isPressed) az -= 1f;
                shift = kb.leftShiftKey.isPressed || kb.rightShiftKey.isPressed;
            }
            if (fly) { Fly(ax, az, live && kb.spaceKey.isPressed, live && (kb.leftCtrlKey.isPressed || kb.rightCtrlKey.isPressed), shift, dt); return; }
            if (!cc.enabled) cc.enabled = true;
            Walk(ax, az, shift, dt);
        }

        void Walk(float ax, float az, bool shift, float dt)
        {
            Vector3 dir = transform.right * ax + transform.forward * az;
            if (dir.sqrMagnitude > 1f) dir.Normalize();
            bool wantsMove = dir.sqrMagnitude > 1e-4f;
            float speed = (shift && wantsMove ? sprintSpeed : walkSpeed) * Mathf.Max(0.01f, speedScale);
            if (cc.isGrounded && verticalVelocity < 0f) verticalVelocity = -1f; else verticalVelocity += gravity * dt;
            cc.Move((dir * speed + Vector3.up * verticalVelocity) * dt);

            var v = cc.velocity; float horizontal = new Vector2(v.x, v.z).magnitude;      // real speed: stops at walls
            bool moving = horizontal > 0.05f && cc.isGrounded;
            HorizontalSpeed = moving ? horizontal : 0f;
            bool sprinting = shift && moving;
            if (bob != null) bob.SetMoveState(HorizontalSpeed, sprinting);
            if (kick != null) kick.SetSprinting(sprinting);
        }

        void Fly(float ax, float az, bool up, bool down, bool shift, float dt)
        {
            if (cc.enabled) cc.enabled = false;
            verticalVelocity = 0f;
            Vector3 dir = head.right * ax + head.forward * az + Vector3.up * ((up ? 1f : 0f) - (down ? 1f : 0f));
            if (dir.sqrMagnitude > 1f) dir.Normalize();
            transform.position += dir * FlySpeed * (shift ? 3f : 1f) * Mathf.Max(0.01f, speedScale) * dt;
            HorizontalSpeed = 0f;
            if (bob != null) bob.SetMoveState(0f, false);
            if (kick != null) kick.SetSprinting(false);
        }
    }
}
