// LookLabViewer.cs  -  demo only. A minimal viewing camera for the Look Lab sets (§8.1 "Mouse look", "Head bob", "FOV").
//   WASD + mouse look (effectively unsmoothed, §8.1), Shift = sprint (2 m/s vs 1.5 m/s walk, §8.1),
//   Tab toggles WALK (CharacterController, gravity, eye height 1.6 m) / FLY (no collision, Q/E down/up, Shift faster),
//   left click locks the cursor, Esc releases it. No zoom on the walking camera (§8.1).
// Walk mode feeds FtfHeadBob and FtfFovKick (SetMoveState / SetSprinting); fly mode switches the bob off and the kick back to 60.
// Hierarchy: this object (yaw, CharacterController, feet position) -> Head (pitch, at eye height) -> walking rig camera
// (FtfViewpointRig + FtfHeadBob + FtfFovKick). The bob moves only the innermost camera node; the look never touches it.
// The viewer builds "Head" and re-parents the walking rig under it when needed.
// Input System package only (DECISIONS D7). Rig changes are driven by LookLabRigInput, which sets inputEnabled = false while a
// fixed rig is active (cursor lock still works).
using UnityEngine;
using UnityEngine.InputSystem;

namespace LookLab
{
    [RequireComponent(typeof(CharacterController))]
    public class LookLabViewer : MonoBehaviour
    {
        public enum ViewMode { Walk, Fly }

        [Header("Wiring (auto-filled)")]
        [Tooltip("Pitch node at eye height. Created as child 'Head' when empty.")]
        public Transform head;
        [Tooltip("The walking rig (FtfViewpointRig + FtfHeadBob + FtfFovKick). Found in children when empty.")]
        public FtfViewpointRig walkingRig;

        [Header("Walk (§8.1)")]
        public float walkSpeed = 1.5f;
        public float sprintSpeed = 2.0f;
        public float eyeHeight = 1.6f;
        public float gravity = -9.81f;
        [Header("Fly")]
        public float flySpeed = 3f;
        public float flySprintFactor = 4f;
        [Header("Mouse look (walking: effectively unsmoothed, §8.1)")]
        [Tooltip("Degrees per mouse count; same feel as the seated rigs (0.1333).")]
        public float degreesPerCount = FtfLookMath.DegreesPerCount;
        public float pitchLimit = 89f;

        [Tooltip("False while a fixed rig is the active camera (set by LookLabRigInput).")]
        public bool inputEnabled = true;

        public ViewMode Mode { get; private set; }

        CharacterController cc;
        FtfHeadBob bob;
        FtfFovKick kick;
        float yaw, pitch, verticalVelocity;

        void Awake()
        {
            cc = GetComponent<CharacterController>();
            cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0f, 0.9f, 0f); cc.stepOffset = 0.3f;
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
                if (walkingRig.transform.parent != head)
                {
                    walkingRig.transform.SetParent(head, false);
                    walkingRig.transform.localPosition = Vector3.zero;
                    walkingRig.transform.localRotation = Quaternion.identity;
                }
                bob = walkingRig.GetComponent<FtfHeadBob>();
                kick = walkingRig.GetComponent<FtfFovKick>();
                if (bob != null) bob.CaptureRest();
            }
            yaw = transform.eulerAngles.y;
            float p0 = head.localEulerAngles.x; pitch = p0 > 180f ? p0 - 360f : p0;     // keep the assembled start pitch when the mouse is first used
        }

        /// <summary>Moves the viewer (feet position) and sets its yaw; works in both modes.</summary>
        public void TeleportTo(Vector3 feet, float yawDegrees)
        {
            bool was = cc.enabled; cc.enabled = false;
            transform.position = feet; yaw = yawDegrees; pitch = 0f; verticalVelocity = 0f;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f); head.localRotation = Quaternion.identity;
            cc.enabled = was;
        }

        public void SetMode(ViewMode mode)
        {
            Mode = mode;
            cc.enabled = mode == ViewMode.Walk;
            verticalVelocity = 0f;
            if (mode == ViewMode.Fly)
            {
                if (bob != null) { bob.ResetBob(); bob.bobEnabled = false; }      // fly mode: bob off (§8.1 bob belongs to walking)
                if (kick != null) kick.ResetKick();
            }
            else if (bob != null) bob.bobEnabled = true;
        }

        // ---- scripted input (S§11.1 "Walk driver", review B-06): the audio capture walks the viewer through the same Walk() as the keys do
        bool scripted; Vector2 scriptedAxis; bool scriptedSprint; float scriptedYaw;
        public bool ScriptedInputActive { get { return scripted; } }

        /// <summary>Drives the walk from code: axis.x = strafe right, axis.y = forward (both -1..1), sprint, and the yaw of the body in degrees.
        /// Bypasses the cursor-lock test and the keyboard; used by the audio capture only. Pitch is kept. Walk mode only.</summary>
        public void SetScriptedInput(Vector2 axis, bool sprint, float yawDeg)
        {
            scripted = true; scriptedAxis = axis; scriptedSprint = sprint; scriptedYaw = yawDeg;
        }

        /// <summary>Back to keyboard and mouse.</summary>
        public void ClearScriptedInput() { scripted = false; scriptedAxis = Vector2.zero; scriptedSprint = false; }

        void UpdateScripted()
        {
            yaw = scriptedYaw;
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            float dt = Time.deltaTime;
            Vector2 a = inputEnabled ? scriptedAxis : Vector2.zero;
            bool sprint = inputEnabled && scriptedSprint;
            if (Mode == ViewMode.Walk) Walk(a.x, a.y, sprint, dt);
            else Fly(a.x, a.y, false, false, sprint, dt);
        }

        void Update()
        {
            if (scripted) { UpdateScripted(); return; }
            var kb = Keyboard.current; var mouse = Mouse.current;
            if (kb == null || mouse == null) return;

            // cursor: click locks, Esc releases (works even while a fixed rig is active)
            if (Cursor.lockState != CursorLockMode.Locked && mouse.leftButton.wasPressedThisFrame) { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
            if (LookLabKeys.Pressed(kb, LookLabAction.ViewerReleaseCursor)) { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }

            bool live = inputEnabled && Cursor.lockState == CursorLockMode.Locked;
            if (inputEnabled && LookLabKeys.Pressed(kb, LookLabAction.ViewerToggleFly)) SetMode(Mode == ViewMode.Walk ? ViewMode.Fly : ViewMode.Walk);

            if (live)
            {
                Vector2 d = mouse.delta.ReadValue();
                yaw += d.x * degreesPerCount;
                pitch = Mathf.Clamp(pitch - d.y * degreesPerCount, -pitchLimit, pitchLimit);
                transform.rotation = Quaternion.Euler(0f, yaw, 0f);
                head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            }

            float ax = 0f, az = 0f;
            if (live)
            {
                if (LookLabKeys.Held(kb, LookLabAction.ViewerRight)) ax += 1f; if (LookLabKeys.Held(kb, LookLabAction.ViewerLeft)) ax -= 1f;
                if (LookLabKeys.Held(kb, LookLabAction.ViewerForward)) az += 1f; if (LookLabKeys.Held(kb, LookLabAction.ViewerBack)) az -= 1f;
            }
            bool shift = live && LookLabKeys.Held(kb, LookLabAction.ViewerSprint);
            float dt = Time.deltaTime;

            if (Mode == ViewMode.Walk) Walk(ax, az, shift, dt);
            else Fly(ax, az, live && LookLabKeys.Held(kb, LookLabAction.ViewerUp), live && LookLabKeys.Held(kb, LookLabAction.ViewerDown), shift, dt);
        }

        void Walk(float ax, float az, bool shift, float dt)
        {
            Vector3 dir = transform.right * ax + transform.forward * az;
            if (dir.sqrMagnitude > 1f) dir.Normalize();
            float speed = shift ? sprintSpeed : walkSpeed;
            if (cc.isGrounded && verticalVelocity < 0f) verticalVelocity = -1f; else verticalVelocity += gravity * dt;
            cc.Move((dir * speed + Vector3.up * verticalVelocity) * dt);

            var v = cc.velocity; float horizontal = new Vector2(v.x, v.z).magnitude;     // real speed: stops at walls
            bool moving = horizontal > 0.05f && cc.isGrounded;
            if (bob != null) bob.SetMoveState(moving ? horizontal : 0f, shift && moving);
            if (kick != null) kick.SetSprinting(shift && moving);
        }

        void Fly(float ax, float az, bool up, bool down, bool shift, float dt)
        {
            Vector3 dir = head.right * ax + head.forward * az + Vector3.up * ((up ? 1f : 0f) - (down ? 1f : 0f));
            if (dir.sqrMagnitude > 1f) dir.Normalize();
            transform.position += dir * (flySpeed * (shift ? flySprintFactor : 1f) * dt);
        }
    }
}
