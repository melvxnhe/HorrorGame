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
        public static InputAction RidePedal, RideBrake, RideSteer, RidePedalHard, RideBell, RideDismount, RideMode, RideStick;
        public static InputActionMap PlayerMap, UiMap, RideMap;
        static InputAction[] phoneActions = new InputAction[0];      // what the phone in the hand reads (PressedBesidePhone)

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
            phoneActions = new[] { Phone, Back, App1, App2, App3, App4, AppPrev, AppNext, PhoneScroll, PhoneSelect, PhoneFocus };
            RideMap = asset.FindActionMap("Ride", false);
            if (RideMap != null)
            {
                RidePedal = RideMap.FindAction("Pedal"); RideBrake = RideMap.FindAction("Brake"); RideSteer = RideMap.FindAction("Steer");
                RidePedalHard = RideMap.FindAction("PedalHard"); RideBell = RideMap.FindAction("Bell"); RideDismount = RideMap.FindAction("Dismount"); RideMode = RideMap.FindAction("Mode");
                RideStick = RideMap.FindAction("Stick");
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

        /// <summary>Label of an action for the device in use (01-10): the keyboard / mouse binding ("E"), or with a gamepad in hand the
        /// pad button ("A"). An action without a pad binding keeps its key. Rebuilt texts listen to DeviceChanged and GameSettings.Changed.</summary>
        public static string KeyLabel(InputAction a) { return KeyLabel(a, PadActive); }
        public static string KeyLabel(InputAction a, bool pad)
        {
            if (a == null) return "?";
            if (pad)
            {
                var b = a.bindings;
                for (int i = 0; i < b.Count; i++)
                {
                    if (b[i].isComposite || b[i].isPartOfComposite || b[i].groups == null || b[i].groups.IndexOf("Gamepad", System.StringComparison.Ordinal) < 0) continue;
                    string g = PadGlyph(b[i].effectivePath);
                    if (string.IsNullOrEmpty(g)) g = a.GetBindingDisplayString(i, InputBinding.DisplayStringOptions.DontIncludeInteractions);
                    if (!string.IsNullOrEmpty(g)) return g;
                }
            }
            string s = a.GetBindingDisplayString(OwnKey(a), InputBinding.DisplayStringOptions.DontIncludeInteractions);
            return string.IsNullOrEmpty(s) ? a.name : s;
        }

        static readonly string[] shortKeys = { "Context Menu", "Menu", "Print Screen", "PrtSc", "Scroll Lock", "ScrLk", "Numpad ", "Num ", "Page ", "Pg ", "Pause/Break", "Pause", " Arrow", "", "Control", "Ctrl", "Right ", "R ", "Left ", "L " };
        /// <summary>A key name as it is printed on the key, for a place too narrow for the whole word ("Numpad Enter" -> "Num Enter"). Names it does not know stay.</summary>
        public static string ShortKey(string name)
        {
            for (int i = 0; i + 1 < shortKeys.Length; i += 2) name = name.Replace(shortKeys[i], shortKeys[i + 1]);
            return name;
        }

        /// <summary>The binding that names `a`: the key the player bound himself, else the first one. "Put back" and "Use the phone" have two, and the Controls
        /// page binds the second (Q, V); their mouse button stays, but the lines have to say the key he chose (FR-599).</summary>
        static int OwnKey(InputAction a)
        {
            var b = a.bindings;
            for (int i = 0; i < b.Count; i++)
                if (!b[i].isComposite && !b[i].isPartOfComposite && !IsPadBinding(b[i]) && !string.IsNullOrEmpty(b[i].effectivePath)
                    && !string.Equals(b[i].effectivePath, b[i].path, System.StringComparison.OrdinalIgnoreCase)) return i;
            return 0;
        }

        // ---- one key of an action, while another action holds one of its other keys
        /// <summary>`a` was pressed this frame with a key that `other` does not use: E or a side button of the mouse for Interact, not the left button that
        /// turns the item (`other` = Drag). It asks the keys, not the action: an action whose one key is held down does not report a second one (R3F-1).
        /// No allocation.</summary>
        public static bool PressedBeside(InputAction a, InputAction other)
        {
            if (a == null || !a.enabled) return false;
            var cs = a.controls;
            for (int i = 0; i < cs.Count; i++)
            {
                var b = cs[i] as UnityEngine.InputSystem.Controls.ButtonControl;
                if (b != null && b.wasPressedThisFrame && !Uses(other, b)) return true;
            }
            return false;
        }

        // ---- the phone in the hand (FR-240): its own keys keep their meaning, every other key of an action still works
        /// <summary>`a` was pressed this frame with a key the phone in the hand does not use (E, not the left mouse or the pad's A: those
        /// select on the phone). No allocation.</summary>
        public static bool PressedBesidePhone(InputAction a)
        {
            if (a == null || !a.enabled) return false;
            var cs = a.controls;
            for (int i = 0; i < cs.Count; i++)
            {
                var b = cs[i] as UnityEngine.InputSystem.Controls.ButtonControl;
                if (b != null && b.wasPressedThisFrame && !PhoneUses(b)) return true;
            }
            return false;
        }

        static bool PhoneUses(InputControl c)
        {
            for (int i = 0; i < phoneActions.Length; i++) if (Uses(phoneActions[i], c)) return true;
            return false;
        }

        static bool Uses(InputAction a, InputControl c)
        {
            if (a == null) return false;
            var cs = a.controls;
            for (int k = 0; k < cs.Count; k++)
                if (cs[k] == c || cs[k].parent == c || cs[k] == c.parent || (cs[k].parent == c.parent && c.parent is UnityEngine.InputSystem.Controls.DpadControl)) return true;
            return false;
        }

        /// <summary>Tab, Enter or Space went down with Alt held: the player switches windows, full screen or opens the window's menu, he does not raise the
        /// phone or choose a row (R3F-8). Asked where Phone or Submit acts on a press.</summary>
        public static bool WindowsKey
        {
            get
            {
                var k = Keyboard.current;
                return k != null && (k.leftAltKey.isPressed || k.rightAltKey.isPressed)
                    && (k.tabKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame || k.numpadEnterKey.wasPressedThisFrame || k.spaceKey.wasPressedThisFrame);
            }
        }

        /// <summary>The label of the first key of `a` that works beside the phone in the hand, for the device in use; null when the phone
        /// uses them all (the pad's A). For lines that are built on a change, not per frame.</summary>
        public static string KeyBesidePhone(InputAction a) { return KeyBesidePhone(a, PadActive); }
        public static string KeyBesidePhone(InputAction a, bool pad)
        {
            if (a == null) return null;
            var b = a.bindings;
            for (int i = 0; i < b.Count; i++)
            {
                if (b[i].isComposite || b[i].isPartOfComposite || string.IsNullOrEmpty(b[i].effectivePath) || IsPadBinding(b[i]) != pad || PhoneUses(b[i].effectivePath)) continue;
                string g = pad ? PadGlyph(b[i].effectivePath) : "";
                if (string.IsNullOrEmpty(g)) g = a.GetBindingDisplayString(i, InputBinding.DisplayStringOptions.DontIncludeInteractions);
                if (!string.IsNullOrEmpty(g)) return g;
            }
            return null;
        }

        static bool IsPadBinding(InputBinding b) { return b.groups != null && b.groups.IndexOf("Gamepad", System.StringComparison.Ordinal) >= 0; }

        static bool PhoneUses(string path)
        {
            const string dpad = "<Gamepad>/dpad";
            for (int i = 0; i < phoneActions.Length; i++)
            {
                if (phoneActions[i] == null) continue;
                var b = phoneActions[i].bindings;
                for (int k = 0; k < b.Count; k++)
                {
                    string p = b[k].effectivePath;
                    if (b[k].isComposite || string.IsNullOrEmpty(p)) continue;
                    if (string.Equals(p, path, System.StringComparison.OrdinalIgnoreCase)) return true;
                    if (p.StartsWith(dpad, System.StringComparison.OrdinalIgnoreCase) && path.StartsWith(dpad, System.StringComparison.OrdinalIgnoreCase)) return true;
                }
            }
            return false;
        }

        /// <summary>Short name of a gamepad control as it is printed on an Xbox pad (the layout Windows reports for most pads).</summary>
        public static string PadGlyph(string path)
        {
            if (string.IsNullOrEmpty(path)) return "";
            int cut = path.IndexOf('/');
            switch (cut >= 0 ? path.Substring(cut + 1) : path)
            {
                case "buttonSouth": return "A";
                case "buttonEast": return "B";
                case "buttonWest": return "X";
                case "buttonNorth": return "Y";
                case "leftShoulder": return "LB";
                case "rightShoulder": return "RB";
                case "leftTrigger": return "LT";
                case "rightTrigger": return "RT";
                case "leftStickPress": return "L3";
                case "rightStickPress": return "R3";
                case "start": return "Menu";
                case "select": return "View";
                case "leftStick": return "Left stick";
                case "rightStick": return "Right stick";
                case "dpad": case "dpad/y": case "dpad/x": return "D-pad";
                case "dpad/up": return "D-pad up";
                case "dpad/down": return "D-pad down";
                case "dpad/left": return "D-pad left";
                case "dpad/right": return "D-pad right";
                default: return "";
            }
        }

        // ---- last used device (review C1-A #3, C2-A #5 / #6): the phone shows a selection frame and selects buttons only for a pad
        // player or a keyboard player who navigates with the arrow keys
        static int trackedFrame = -1;
        static bool padActive, keyNav;
        /// <summary>Raised on the frame the player changes between keyboard / mouse and gamepad: written key names are built again (01-10).</summary>
        public static event System.Action DeviceChanged;
        static void SetPad(bool on)
        {
            if (padActive == on) return;
            padActive = on;
            var h = DeviceChanged; if (h != null) h();
        }
        /// <summary>A gamepad was unplugged or its battery is empty: true when it was the device in use; the hints go back to the keyboard (FR-665).</summary>
        public static bool PadLost() { bool was = padActive; SetPad(false); return was; }
#if UNITY_EDITOR
        /// <summary>Tests only: play as if this device had been used last. Holds until a real device is used.</summary>
        public static void SetPadForTests(bool on) { trackedFrame = Time.frameCount; SetPad(on); }
#endif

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
                || gp.startButton.isPressed || gp.selectButton.isPressed)) { keyNav = false; SetPad(true); return; }
            var m = Mouse.current; var k = Keyboard.current;
            if (m != null && (m.delta.ReadValue().sqrMagnitude > 9f || m.leftButton.wasPressedThisFrame || m.rightButton.wasPressedThisFrame || m.scroll.ReadValue().sqrMagnitude > 0.01f))
            { keyNav = false; SetPad(false); return; }
            if (k != null && k.anyKey.wasPressedThisFrame)
            {
                // C2-A #6: the arrow keys (UI Navigate) turn on keyboard focus; other keys (Enter / Space submit, 1-3, Tab) leave it as it is
                if (k.upArrowKey.wasPressedThisFrame || k.downArrowKey.wasPressedThisFrame || k.leftArrowKey.wasPressedThisFrame || k.rightArrowKey.wasPressedThisFrame) keyNav = true;
                SetPad(false);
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

        /// <summary>Whole notches of the wheel. A touchpad and a fine wheel send many small parts of a notch: they are added up, and forgotten
        /// after 0.3 s or when the direction turns (FR-664). Step returns -1, 0 or 1 for one frame.</summary>
        public struct Wheel
        {
            float sum, last;
            public int Step(float notches, float now)
            {
                if (Mathf.Abs(notches) < 0.01f) return 0;
                if (now - last > 0.3f || notches * sum < 0f) sum = 0f;
                last = now; sum += notches;
                if (Mathf.Abs(sum) < 0.99f) return 0;
                int s = sum > 0f ? 1 : -1;
                sum = Mathf.Abs(sum) < 1f ? 0f : sum % 1f;
                return s;
            }
        }

        /// <summary>The wheel of a UI event in notches (the input module multiplies them for scroll rects).</summary>
        public static float WheelNotches(UnityEngine.EventSystems.PointerEventData e)
        {
            var es = UnityEngine.EventSystems.EventSystem.current; var m = es != null ? es.currentInputModule : null;
            return m != null ? m.ConvertPointerEventScrollDeltaToTicks(e.scrollDelta).y : e.scrollDelta.y;
        }

        /// <summary>True when `a` is driven by a gamepad control right now.</summary>
        public static bool FromPad(InputAction a) { return a != null && a.activeControl != null && a.activeControl.device is Gamepad; }

        /// <summary>The look step of this frame after the "Mouse smoothing" setting (0 off, 1 low 30 ms, 2 high 70 ms). `pending` holds the
        /// rotation that is still to come, so the total stays the same; one helper for walking, car seats and the bike (02-15).</summary>
        public static Vector2 SmoothedLook(ref Vector2 pending, float dt) { return SmoothLook(ref pending, LookDegrees(), GameSettings.Current.mouseSmoothing, dt); }
        public static Vector2 SmoothLook(ref Vector2 pending, Vector2 d, int smoothing, float dt)
        {
            if (smoothing <= 0) { pending = Vector2.zero; return d; }
            pending += d;
            float tau = smoothing == 1 ? 0.03f : 0.07f;
            float k = dt > 0f ? 1f - Mathf.Exp(-dt / tau) : 0f;
            Vector2 step = pending * k; pending -= step;
            return step;
        }

        /// <summary>Look delta in degrees this frame (§8.1 unsmoothed by default); the mouse and the pad's stick have their own sensitivity and
        /// invert settings (02-19).</summary>
        public static Vector2 LookDegrees()
        {
            Ensure();
            var d = Look.ReadValue<Vector2>();
            var s = GameSettings.Current;
            bool pad = Look.activeControl != null && Look.activeControl.device is Gamepad;
            float k = pad ? 180f * Time.unscaledDeltaTime * s.stickSensitivity : FtfLookMath.DegreesPerCount * s.mouseSensitivity;            // stick: deg/s
            return new Vector2(d.x * k * (s.invertX ? -1f : 1f), d.y * k * ((pad ? s.stickInvertY : s.invertY) ? -1f : 1f));
        }
    }
}
