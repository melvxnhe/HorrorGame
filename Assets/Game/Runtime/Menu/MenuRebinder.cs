// MenuRebinder.cs  -  key rebinding for Options > Controls (RESEARCH_MENUS C.5; PLAN 1 #4: one actions asset so every key can be
// rebound). Rebinds the PRIMARY keyboard / mouse binding of a player action (for the Move composite: one part, up / down / left / right)
// with InputActionRebindingExtensions.PerformInteractiveRebinding on GameInput's run-time copy of the asset; the result is stored with
// GameInput.SaveOverrides (GameSettings.bindingOverrides). Escape cancels; mouse movement and the pointer position never bind.
// The rebind starts only after the Submit key / mouse button that chose the row has been released, so that press is not captured.
// Review C1-A #11: the mouse wheel never binds; a key that another Controls row already uses is swapped (that row gets the old key);
// a key held by a binding that has no row (right mouse = Put back, middle mouse = Phone, left mouse = Interact / Drag) is refused and
// the old key kept. The outcome is a one-line Notice the menu shows in its hint line. PrimaryIndex prefers <Keyboard> over <Mouse>,
// judged by the asset's default paths, so a row keeps the same binding after any rebind (C2-A #8). Review C2-A #3: the pad's B or
// Start cancels a rebind, and so does a 10 s timeout.
using System;
using System.Collections.Generic;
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
        string oldPath, activeLabel;
        float startedAt;

        /// <summary>Seconds a rebind waits for a key before it cancels itself (review C2-A #3: a cheap guard against a dead menu).</summary>
        public const float TimeoutSeconds = 10f;

        public bool Active { get { return op != null || waitingRelease; } }
        public string ActiveId { get; private set; }
        /// <summary>What the last rebind did when it was not a plain change (swap or refusal); "" otherwise.</summary>
        public string Notice { get; private set; } = "";
        public void ClearNotice() { Notice = ""; }

        /// <summary>Index of the primary Keyboard&Mouse binding of `action` (for a composite: the part named `part`), or -1.</summary>
        public static int PrimaryIndex(InputAction a, string part)
        {
            if (a == null) return -1;
            var b = a.bindings;
            // two passes: a keyboard binding first ("Put back" is Q, not the right mouse button listed before it; C1-A #11), then a mouse one
            for (int pass = 0; pass < 2; pass++)
                for (int i = 0; i < b.Count; i++)
                {
                    if (b[i].isComposite) continue;
                    if (!string.IsNullOrEmpty(part)) { if (!b[i].isPartOfComposite || !string.Equals(b[i].name, part, StringComparison.OrdinalIgnoreCase)) continue; }
                    else if (b[i].isPartOfComposite) continue;
                    if (!IsKeyboardMouse(b[i])) continue;
                    // C2-A #8: decided by the asset's default path, not the override, so a row keeps its binding when it is rebound to
                    // a mouse button ("Put back" -> a side button stays index 1 and is not taken for the right mouse button at index 0)
                    bool kb = (b[i].path ?? "").StartsWith("<Keyboard>", StringComparison.OrdinalIgnoreCase);
                    if (pass == 0 ? kb : !kb) return i;
                }
            return -1;
        }

        static bool IsKeyboardMouse(InputBinding b)
        {
            string g = b.groups ?? "", path = b.path ?? "";                            // the default path (C2-A #8)
            if (g.Contains("Keyboard") || g.Contains("Mouse")) return true;
            return string.IsNullOrEmpty(g) && (path.StartsWith("<Keyboard>", StringComparison.OrdinalIgnoreCase) || path.StartsWith("<Mouse>", StringComparison.OrdinalIgnoreCase));
        }

        /// <summary>The Controls row (label) whose primary binding is binding `index` of `a`, or null.</summary>
        static string RowOf(InputAction a, int index)
        {
            foreach (var d in MenuSettingsTable.Rebinds)
                if (d.action == a.name && PrimaryIndex(a, d.part) == index) return d.label;
            return null;
        }

        /// <summary>After a rebind of binding `index` of `action` from `previous`: swaps with another row on the same key, or refuses the key
        /// when a binding without a row holds it. Returns the notice ("" = plain change). Public for the edit-mode test.</summary>
        public static string ResolveConflicts(InputAction action, int index, string previous, string label)
        {
            if (action == null || index < 0 || string.IsNullOrEmpty(previous)) return "";
            string now = action.bindings[index].effectivePath ?? "";
            if (string.Equals(now, previous, StringComparison.OrdinalIgnoreCase)) return "";
            var map = action.actionMap; if (map == null) return "";
            string blocker = null; string swapped = null;
            var swaps = new List<KeyValuePair<InputAction, int>>();
            foreach (var a in map.actions)
            {
                var bs = a.bindings;
                for (int i = 0; i < bs.Count; i++)
                {
                    if (bs[i].isComposite || (a == action && i == index)) continue;
                    if (a == action && !bs[i].isPartOfComposite) continue;          // a second binding of the same action: harmless
                    if (!IsKeyboardMouse(bs[i]) || !string.Equals(bs[i].effectivePath ?? "", now, StringComparison.OrdinalIgnoreCase)) continue;
                    string row = RowOf(a, i);
                    if (row == null) { blocker = a.name; break; }
                    swaps.Add(new KeyValuePair<InputAction, int>(a, i)); swapped = row;
                }
                if (blocker != null) break;
            }
            string key = action.GetBindingDisplayString(index, InputBinding.DisplayStringOptions.DontIncludeInteractions);
            if (blocker != null)
            {
                action.ApplyBindingOverride(index, previous);
                return key + " is kept for " + blocker + ". " + label + " is unchanged.";
            }
            foreach (var kv in swaps) kv.Key.ApplyBindingOverride(kv.Value, previous);
            return swaps.Count > 0 ? key + " was used by " + swapped + ": the two keys were swapped." : "";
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
            ActiveId = d.id; done = onDone; waitingRelease = true; activeLabel = d.label; Notice = ""; startedAt = Time.unscaledTime;
            oldPath = action.bindings[bindingIndex].effectivePath;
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
            if (!Active) return;
            // C2-A #3: the operation excludes the pad and cancels through Escape only, so a pad-only player who pressed A on a key row
            // had no way out. The pad's B or Start cancels; so does a timeout.
            var gp = Gamepad.current;
            if (gp != null && (gp.buttonEast.wasPressedThisFrame || gp.startButton.wasPressedThisFrame)) { Cancel(); return; }
            if (Time.unscaledTime - startedAt > TimeoutSeconds) { Cancel(); return; }
            if (!waitingRelease || op != null) return;
            if (AnyHeld()) return;
            waitingRelease = false; startedAt = Time.unscaledTime;
            bool wasEnabled = action.enabled;
            action.Disable();
            op = action.PerformInteractiveRebinding(bindingIndex)
                .WithControlsExcluding("<Mouse>/position")
                .WithControlsExcluding("<Mouse>/delta")
                .WithControlsExcluding("<Pointer>/position")
                .WithControlsExcluding("<Pointer>/delta")
                .WithControlsExcluding("<Gamepad>")
                .WithControlsExcluding("<Mouse>/scroll")                                  // the wheel never binds (C1-A #11)
                .WithControlsExcluding("<Mouse>/scroll/*")
                .WithCancelingThrough("<Keyboard>/escape")
                .OnMatchWaitForAnother(0.1f)
                .OnComplete(o => Finish(wasEnabled, true))
                .OnCancel(o => Finish(wasEnabled, false))
                .Start();
        }

        void Finish(bool reEnable, bool changed)
        {
            if (op != null) { op.Dispose(); op = null; }
            if (changed) Notice = ResolveConflicts(action, bindingIndex, oldPath, activeLabel);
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
