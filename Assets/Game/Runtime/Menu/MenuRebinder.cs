// MenuRebinder.cs  -  key rebinding for Options > Controls (RESEARCH_MENUS C.5; PLAN 1 #4: one actions asset so every key can be
// rebound). Rebinds the PRIMARY keyboard / mouse binding of a player action (for the Move composite: one part, up / down / left / right)
// with InputActionRebindingExtensions.PerformInteractiveRebinding on GameInput's run-time copy of the asset; the result is stored with
// GameInput.SaveOverrides (GameSettings.bindingOverrides). Escape cancels; mouse movement and the pointer position never bind.
// The rebind starts only after the Submit key / mouse button that chose the row has been released, so that press is not captured.
// Review C1-A #11: the mouse wheel never binds; a key that another Controls row already uses is swapped (that row gets the old key);
// a key held by a binding that has no row (right mouse = Put back, middle mouse = Phone, left mouse = Interact / Drag) is refused and
// the old key kept. The outcome is a one-line Notice the menu shows in its hint line. PrimaryIndex prefers <Keyboard> over <Mouse>,
// judged by the asset's default paths, so a row keeps the same binding after any rebind (C2-A #8). Review C2-A #3: the pad's B or
// Start cancels a rebind, and so does a 10 s timeout. The phone and app keys are also checked against the riding keys and the other way
// round, because the rider reads both (02-10; FR-64); a binding's own default key can always be set again (02-11).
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
        string oldPath;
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

        /// <summary>Actions of the Player map that BikeRider also reads while riding: they must not share a key with the Ride map. Move, Sprint,
        /// Interact and Look share theirs with it on purpose (W pedals, Shift pedals hard, E gets off).</summary>
        static readonly string[] LiveWhileRiding = { "Phone", "Pause", "App1", "App2", "App3", "App4" };

        static bool LiveRiding(InputAction a) { return Array.IndexOf(LiveWhileRiding, a.name) >= 0; }

        /// <summary>Every action that is read at the same time as `a`: its own map, and across the maps the riding pairs (02-10).</summary>
        static List<InputAction> LiveWith(InputAction a)
        {
            var l = new List<InputAction>(); var map = a.actionMap; if (map == null) return l;
            l.AddRange(map.actions);
            var ride = map.asset != null ? map.asset.FindActionMap("Ride") : null; var player = map.asset != null ? map.asset.FindActionMap("Player") : null;
            if (ride == null || player == null) return l;
            if (map == ride) { foreach (var x in player.actions) if (LiveRiding(x)) l.Add(x); }
            else if (map == player && LiveRiding(a)) l.AddRange(ride.actions);
            return l;
        }

        static bool Uses(InputAction a, int i, string path)
        {
            var b = a.bindings[i];
            return !b.isComposite && IsKeyboardMouse(b) && string.Equals(b.effectivePath ?? "", path, StringComparison.OrdinalIgnoreCase);
        }

        /// <summary>The name of `a` on the Controls page ("Put back"), else the action's own name (Pause has no row).</summary>
        static string RowLabel(InputAction a)
        {
            foreach (var d in MenuSettingsTable.Rebinds) if (d.action == a.name) return d.label;
            return a.name;
        }

        /// <summary>After a rebind of binding `index` of `action` from `previous`: swaps with every other row on the same key, or refuses the
        /// key: a binding without a row holds it, or the old key would clash where the other row takes it. A key the asset itself gives this
        /// binding is never refused for a row-less one (the default layout shares the right mouse button, 02-11). Returns the notice ("" =
        /// plain change; one line of the hint under the panel, so it is short). Public for the edit-mode test.</summary>
        public static string ResolveConflicts(InputAction action, int index, string previous)
        {
            if (action == null || index < 0 || string.IsNullOrEmpty(previous)) return "";
            string now = action.bindings[index].effectivePath ?? "";
            if (string.Equals(now, previous, StringComparison.OrdinalIgnoreCase)) return "";
            bool ownDefault = string.Equals(now, action.bindings[index].path, StringComparison.OrdinalIgnoreCase);
            InputAction blocker = null; string swapped = null;
            var swaps = new List<KeyValuePair<InputAction, int>>();
            foreach (var a in LiveWith(action))
            {
                for (int i = 0; i < a.bindings.Count && blocker == null; i++)
                {
                    if ((a == action && i == index) || !Uses(a, i, now)) continue;
                    if (a == action && !a.bindings[i].isPartOfComposite) continue;  // a second binding of the same action: harmless
                    string row = RowOf(a, i);
                    if (row == null) { if (!ownDefault) blocker = a; continue; }
                    swaps.Add(new KeyValuePair<InputAction, int>(a, i)); swapped = swapped == null ? row : swapped + " and " + row;
                }
                if (blocker != null) break;
            }
            // the row that gives its key away gets the old one: that must be free among the actions live with IT (W of "pedal" is Move's too)
            for (int s = 0; s < swaps.Count && blocker == null; s++)
                foreach (var a in LiveWith(swaps[s].Key))
                {
                    if (a == action || a == swaps[s].Key) continue;
                    for (int i = 0; i < a.bindings.Count && blocker == null; i++) if (Uses(a, i, previous)) blocker = swaps[s].Key;
                }
            string key = action.GetBindingDisplayString(index, InputBinding.DisplayStringOptions.DontIncludeInteractions);
            if (blocker != null)
            {
                action.ApplyBindingOverride(index, previous);
                return key + " is used by " + RowLabel(blocker) + ". Nothing was changed.";
            }
            foreach (var kv in swaps) kv.Key.ApplyBindingOverride(kv.Value, previous);
            return swaps.Count > 0 ? key + " was used by " + swapped + ". The keys were swapped." : "";
        }

        /// <summary>"E", "Left Shift", "W" ... of the primary binding (what the Controls row shows).</summary>
        public static string Label(MenuSettingsTable.RebindDef d)
        {
            GameInput.Ensure();
            var a = GameInput.FindAction(d.action);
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
            action = GameInput.FindAction(d.action);
            bindingIndex = PrimaryIndex(action, d.part);
            if (action == null || bindingIndex < 0) { Debug.LogWarning("MenuRebinder: no keyboard binding for " + d.action + " " + d.part); return false; }
            ActiveId = d.id; done = onDone; waitingRelease = true; Notice = ""; startedAt = Time.unscaledTime;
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
            if (changed) Notice = ResolveConflicts(action, bindingIndex, oldPath);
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
