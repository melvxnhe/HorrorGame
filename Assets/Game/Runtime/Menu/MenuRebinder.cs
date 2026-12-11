// MenuRebinder.cs  -  key rebinding for Options > Controls (RESEARCH_MENUS C.5; PLAN 1 #4: one actions asset so every key can be
// rebound). Rebinds the PRIMARY keyboard / mouse binding of a player action (for the Move composite: one part, up / down / left / right)
// with InputActionRebindingExtensions.PerformInteractiveRebinding on GameInput's run-time copy of the asset; the result is stored with
// GameInput.SaveOverrides (GameSettings.bindingOverrides). Escape cancels; mouse movement and the pointer position never bind.
// The rebind starts only after the Submit key / mouse button that chose the row has been released, so that press is not captured.
using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Game
{
    public sealed class MenuRebinder
    {
        InputActionRebindingExtensions.RebindingOperation op;
        InputAction action;
        int bindingIndex = -1;
        bool waitingRelease;
        Action done;

        public bool Active { get { return op != null || waitingRelease; } }
        public string ActiveId { get; private set; }

        /// <summary>Index of the primary Keyboard&Mouse binding of `action` (for a composite: the part named `part`), or -1.</summary>
        public static int PrimaryIndex(InputAction a, string part)
        {
            if (a == null) return -1;
            var b = a.bindings;
            for (int i = 0; i < b.Count; i++)
            {
                if (b[i].isComposite) continue;
                if (!string.IsNullOrEmpty(part)) { if (!b[i].isPartOfComposite || !string.Equals(b[i].name, part, StringComparison.OrdinalIgnoreCase)) continue; }
                else if (b[i].isPartOfComposite) continue;
                string g = b[i].groups ?? "";
                if (g.Contains("Keyboard") || g.Contains("Mouse") || (string.IsNullOrEmpty(g) && (b[i].effectivePath ?? "").StartsWith("<Keyboard>"))) return i;
            }
            return -1;
        }

        /// <summary>"E", "Left Shift", "W" ... of the primary binding (what the Controls row shows).</summary>
        public static string Label(MenuSettingsTable.RebindDef d)
        {
            GameInput.Ensure();
            var a = GameInput.PlayerMap != null ? GameInput.PlayerMap.FindAction(d.action) : null;
            int i = PrimaryIndex(a, d.part);
            if (i < 0) return "-";
            string s = a.GetBindingDisplayString(i, InputBinding.DisplayStringOptions.DontIncludeInteractions);
            return string.IsNullOrEmpty(s) ? "-" : s;
        }

        /// <summary>Queues the rebind of `d`; it starts once no button is held. `onDone` runs after completion or cancel.</summary>
        public bool Begin(MenuSettingsTable.RebindDef d, Action onDone)
        {
            if (Active) return false;
            GameInput.Ensure();
            action = GameInput.PlayerMap != null ? GameInput.PlayerMap.FindAction(d.action) : null;
            bindingIndex = PrimaryIndex(action, d.part);
            if (action == null || bindingIndex < 0) { Debug.LogWarning("MenuRebinder: no keyboard binding for " + d.action + " " + d.part); return false; }
            ActiveId = d.id; done = onDone; waitingRelease = true;
            return true;
        }

        static bool AnyHeld()
        {
            var k = Keyboard.current; var m = Mouse.current; var p = Gamepad.current;
            if (k != null && k.anyKey.isPressed) return true;
            if (m != null && (m.leftButton.isPressed || m.rightButton.isPressed || m.middleButton.isPressed)) return true;
            if (p != null && (p.buttonSouth.isPressed || p.startButton.isPressed)) return true;
            return false;
        }

        /// <summary>Call every frame while Active (MenuController.Update).</summary>
        public void Tick()
        {
            if (!waitingRelease || op != null) return;
            if (AnyHeld()) return;
            waitingRelease = false;
            bool wasEnabled = action.enabled;
            action.Disable();
            op = action.PerformInteractiveRebinding(bindingIndex)
                .WithControlsExcluding("<Mouse>/position")
                .WithControlsExcluding("<Mouse>/delta")
                .WithControlsExcluding("<Pointer>/position")
                .WithControlsExcluding("<Pointer>/delta")
                .WithControlsExcluding("<Gamepad>")
                .WithCancelingThrough("<Keyboard>/escape")
                .OnMatchWaitForAnother(0.1f)
                .OnComplete(o => Finish(wasEnabled, true))
                .OnCancel(o => Finish(wasEnabled, false))
                .Start();
        }

        void Finish(bool reEnable, bool changed)
        {
            if (op != null) { op.Dispose(); op = null; }
            if (reEnable && action != null) action.Enable();
            if (changed) GameInput.SaveOverrides();
            ActiveId = null;
            var h = done; done = null; if (h != null) h();
        }

        /// <summary>Stops a pending or running rebind without changing anything.</summary>
        public void Cancel()
        {
            if (op != null) { op.Cancel(); return; }
            if (waitingRelease) { waitingRelease = false; ActiveId = null; var h = done; done = null; if (h != null) h(); }
        }
    }
}
