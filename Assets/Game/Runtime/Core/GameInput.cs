// GameInput.cs  -  the game's input (PLAN 1 #4/#5, RESEARCH_PHONE_INTERACTION R1): one InputActionAsset
// (Assets/Game/Resources/GameControls.inputactions, written by Tools/game/make_inputactions.py) so every action can be rebound in
// Options; overrides are stored in GameSettings.bindingOverrides. Systems read the actions through GameInput.* and check the
// GameRoot gates (LookAllowed, MoveAllowed, ...) themselves. Debug keys of the Look Lab / world are separate (device polling).
using UnityEngine;
using UnityEngine.InputSystem;

namespace Game
{
    public static class GameInput
    {
        static InputActionAsset asset;
        public static InputActionAsset Asset { get { Ensure(); return asset; } }

        public static InputAction Move, Look, Sprint, Crouch, Interact, Phone, App1, App2, App3, App4, Pockets, Read, Back, Pause, Zoom, Drag;
        /// <summary>Gamepad shoulders: previous / next phone app (review C1-A #3). May be null with an older asset.</summary>
        public static InputAction AppPrev, AppNext;
        /// <summary>Town life M1: the phone in hand. Wheel / pad d-pad scroll, left mouse / Enter / pad A select, hold right mouse / pad
        /// LT for Focus. May be null with an older asset.</summary>
        public static InputAction PhoneScroll, PhoneSelect, PhoneFocus;
        /// <summary>The Ride map (Design/Bike, BK-10): read by BikeRider only while the player is on the bike.</summary>
        public static InputAction RidePedal, RideBrake, RideSteer, RidePedalHard, RideBell, RideDismount, RideMode;
        public static InputActionMap PlayerMap, UiMap, RideMap;

        public static void Ensure()
        {
            if (asset != null) return;
            var src = Resources.Load<InputActionAsset>("GameControls");
            if (src == null) { Debug.LogError("GameInput: Resources/GameControls.inputactions missing"); asset = ScriptableObject.CreateInstance<InputActionAsset>(); return; }
            asset = Object.Instantiate(src);                     // runtime copy: overrides never touch the project asset
            var ov = GameSettings.Current.bindingOverrides;
            if (!string.IsNullOrEmpty(ov)) { try { asset.LoadBindingOverridesFromJson(ov); } catch (System.Exception e) { Debug.LogWarning("GameInput: bad binding overrides ignored: " + e.Message); } }
            PlayerMap = asset.FindActionMap("Player", true); UiMap = asset.FindActionMap("UI", true);
            Move = PlayerMap["Move"]; Look = PlayerMap["Look"]; Sprint = PlayerMap["Sprint"]; Crouch = PlayerMap["Crouch"];
            Interact = PlayerMap["Interact"]; Phone = PlayerMap["Phone"]; App1 = PlayerMap["App1"]; App2 = PlayerMap["App2"]; App3 = PlayerMap["App3"]; App4 = PlayerMap.FindAction("App4");
            Pockets = PlayerMap["Pockets"]; Read = PlayerMap["Read"]; Back = PlayerMap["Back"]; Pause = PlayerMap["Pause"];
            Zoom = PlayerMap["Zoom"]; Drag = PlayerMap["Drag"];
            AppPrev = PlayerMap.FindAction("AppPrev"); AppNext = PlayerMap.FindAction("AppNext");
            PhoneScroll = PlayerMap.FindAction("PhoneScroll"); PhoneSelect = PlayerMap.FindAction("PhoneSelect"); PhoneFocus = PlayerMap.FindAction("PhoneFocus");
            RideMap = asset.FindActionMap("Ride", false);
            if (RideMap != null)
            {
                RidePedal = RideMap.FindAction("Pedal"); RideBrake = RideMap.FindAction("Brake"); RideSteer = RideMap.FindAction("Steer");
                RidePedalHard = RideMap.FindAction("PedalHard"); RideBell = RideMap.FindAction("Bell"); RideDismount = RideMap.FindAction("Dismount"); RideMode = RideMap.FindAction("Mode");
            }
            asset.Enable();
        }

        /// <summary>An action of the Player map, else of the Ride map (the Controls page lists both), or null.</summary>
        public static InputAction FindAction(string name)
        {
            Ensure();
            var a = PlayerMap != null ? PlayerMap.FindAction(name) : null;
            if (a == null && RideMap != null) a = RideMap.FindAction(name);
            return a;
        }

        public static void SaveOverrides()
        {
            if (asset == null) return;
            GameSettings.Current.bindingOverrides = asset.SaveBindingOverridesAsJson();
            GameSettings.Save();
        }

        public static void ResetOverrides()
        {
            if (asset == null) return;
            asset.RemoveAllBindingOverrides();
            SaveOverrides();
        }

        /// <summary>Display string of the first binding of an action for the active scheme, e.g. "E" (prompt line, RP R5).</summary>
        public static string KeyLabel(InputAction a)
        {
            if (a == null) return "?";
            string s = a.GetBindingDisplayString(0, InputBinding.DisplayStringOptions.DontIncludeInteractions);
            return string.IsNullOrEmpty(s) ? a.name : s;
        }

        // ---- last used device (review C1-A #3, C2-A #5 / #6): the phone shows a selection frame and selects buttons only for a pad
        // player or a keyboard player who navigates with the arrow keys
        static int trackedFrame = -1;
        static bool padActive, keyNav;

        /// <summary>Samples the devices once per frame (no allocation). PhoneController calls it every frame, unconditionally, so a
        /// short pad press (the North tap that raises the phone) is seen even while the phone is still rising (review C2-A #5).</summary>
        public static void PollDevices()
        {
            if (trackedFrame == Time.frameCount) return;
            trackedFrame = Time.frameCount;
            var gp = Gamepad.current;
            if (gp != null && (gp.leftStick.ReadValue().sqrMagnitude > 0.16f || gp.rightStick.ReadValue().sqrMagnitude > 0.16f || gp.dpad.ReadValue().sqrMagnitude > 0.25f
                || gp.buttonSouth.isPressed || gp.buttonEast.isPressed || gp.buttonWest.isPressed || gp.buttonNorth.isPressed
                || gp.leftShoulder.isPressed || gp.rightShoulder.isPressed || gp.leftTrigger.ReadValue() > 0.3f || gp.rightTrigger.ReadValue() > 0.3f
                || gp.startButton.isPressed || gp.selectButton.isPressed)) { padActive = true; keyNav = false; return; }
            var m = Mouse.current; var k = Keyboard.current;
            if (m != null && (m.delta.ReadValue().sqrMagnitude > 9f || m.leftButton.wasPressedThisFrame || m.rightButton.wasPressedThisFrame || m.scroll.ReadValue().sqrMagnitude > 0.01f))
            { padActive = false; keyNav = false; return; }
            if (k != null && k.anyKey.wasPressedThisFrame)
            {
                padActive = false;
                // C2-A #6: the arrow keys (UI Navigate) turn on keyboard focus; other keys (Enter / Space submit, 1-3, Tab) leave it as it is
                if (k.upArrowKey.wasPressedThisFrame || k.downArrowKey.wasPressedThisFrame || k.leftArrowKey.wasPressedThisFrame || k.rightArrowKey.wasPressedThisFrame) keyNav = true;
            }
        }

        /// <summary>True when the gamepad was the last device used (a stick, the d-pad or a button); a mouse move or click, or any
        /// key, sets it back to false. Polled once per frame, no allocation.</summary>
        public static bool PadActive { get { PollDevices(); return padActive; } }

        /// <summary>True when the last navigation input was an arrow key (keyboard-only play, review C2-A #6) and no mouse or pad input
        /// came after it.</summary>
        public static bool KeyNavActive { get { PollDevices(); return keyNav; } }

        /// <summary>A pad or the arrow keys drive the UI selection: the phone keeps a selected button with a focus frame.</summary>
        public static bool NavFocus { get { PollDevices(); return padActive || keyNav; } }

        /// <summary>True when `a` is driven by a gamepad control right now.</summary>
        public static bool FromPad(InputAction a) { return a != null && a.activeControl != null && a.activeControl.device is Gamepad; }

        /// <summary>Mouse-look delta in degrees this frame (sensitivity, invert from settings; §8.1 unsmoothed by default).</summary>
        public static Vector2 LookDegrees()
        {
            Ensure();
            var d = Look.ReadValue<Vector2>();
            var s = GameSettings.Current;
            float k = FtfLookMath.DegreesPerCount * s.mouseSensitivity;
            if (Look.activeControl != null && Look.activeControl.device is Gamepad) k = 180f * Time.unscaledDeltaTime * s.mouseSensitivity;   // stick: deg/s
            return new Vector2(d.x * k * (s.invertX ? -1f : 1f), d.y * k * (s.invertY ? -1f : 1f));
        }
    }
}
