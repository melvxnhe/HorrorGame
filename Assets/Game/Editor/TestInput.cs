// TestInput.cs  -  a keyboard, a mouse and a gamepad for the edit-mode suites: a real key press goes through the Input System and GameInput's actions
// (bindings, overrides, several keys on one action), not past them. Every call is one frame of input. The Editor gives actions no input outside
// play mode; the package's own switch for its tests turns that on, only while this object lives.
//   using (var hands = new TestInput()) { hands.Mouse(MouseButton.Left); hands.Keys(Key.E); iv.Tick(0.02f); }
using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace Game.EditorTools
{
    public sealed class TestInput : IDisposable
    {
        const string Flag = "RUN_PLAYER_UPDATES_IN_EDIT_MODE";
        readonly Keyboard keys; readonly Mouse mouse; readonly Gamepad pad;

        public TestInput()
        {
            InputSystem.settings.SetInternalFeatureFlag(Flag, true);
            keys = InputSystem.AddDevice<Keyboard>("TestKeyboard"); mouse = InputSystem.AddDevice<Mouse>("TestMouse"); pad = InputSystem.AddDevice<Gamepad>("TestPad");
            GameInput.Ensure(); Frame();
        }

        /// <summary>The keys that are down now; none = all let go.</summary>
        public void Keys(params Key[] down) { InputSystem.QueueStateEvent(keys, new KeyboardState(down)); Frame(); }

        public void Mouse(params MouseButton[] down)
        {
            var s = new MouseState(); foreach (var b in down) s = s.WithButton(b);
            InputSystem.QueueStateEvent(mouse, s); Frame();
        }

        public void Stick(Vector2 left) { InputSystem.QueueStateEvent(pad, new GamepadState { leftStick = left }); Frame(); }

        /// <summary>The next frame: what is down is held.</summary>
        public void Frame() { InputSystem.Update(); }

        public void Dispose()
        {
            InputSystem.RemoveDevice(keys); InputSystem.RemoveDevice(mouse); InputSystem.RemoveDevice(pad);
            InputSystem.settings.SetInternalFeatureFlag(Flag, false);
            GameInput.SetPadForTests(false);
        }
    }
}
