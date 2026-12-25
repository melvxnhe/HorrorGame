// InputSystem.Stubs.cs  -  SIGNATURES ONLY of com.unity.inputsystem 1.x (UnityEngine.InputSystem) as used by LookLab and Iwatsuki (device
// polling: Keyboard.current / Mouse.current), for the offline compile check (Tools/world/unity/compile_check.sh). Never part of the Unity
// project. Bodies are dummies. Key values follow the Input System's Key enum order.
using System;
using UnityEngine;

namespace UnityEngine.InputSystem.Utilities { }
namespace UnityEngine.InputSystem.LowLevel
{
    public interface IInputStateTypeInfo { }
    public struct KeyboardState : IInputStateTypeInfo
    {
        public KeyboardState(params Key[] pressedKeys) { }
        public KeyboardState(IMEMode mode, params Key[] pressedKeys) { }
        public void Set(Key key, bool state) { }
        public void Press(Key key) { }
        public void Release(Key key) { }
    }
    public enum GamepadButton { DpadUp, DpadDown, DpadLeft, DpadRight, North, East, South, West, LeftStick, RightStick, LeftShoulder, RightShoulder, Start, Select, LeftTrigger = 32, RightTrigger = 33 }
    public struct GamepadState : IInputStateTypeInfo { public uint buttons; public Vector2 leftStick, rightStick; public float leftTrigger, rightTrigger; public GamepadState(params GamepadButton[] buttons) : this() { } public GamepadState WithButton(GamepadButton button, bool value = true) { return this; } }
    public enum MouseButton { Left, Right, Middle, Forward, Back }
    public struct MouseState : IInputStateTypeInfo { public Vector2 position; public Vector2 delta; public Vector2 scroll; public ushort buttons; public MouseState WithButton(MouseButton button, bool state = true) { return this; } }
}

namespace UnityEngine.InputSystem.Controls
{
    public class AxisControl : InputControl<float> { }
    public class ButtonControl : AxisControl
    {
        public bool isPressed { get { return false; } }
        public bool wasPressedThisFrame { get { return false; } }
        public bool wasReleasedThisFrame { get { return false; } }
        public float pressPoint;
    }
    public class KeyControl : ButtonControl { public Key keyCode { get { return Key.None; } } public int scanCode { get { return 0; } } }
    public class AnyKeyControl : ButtonControl { }
    public class Vector2Control : InputControl<Vector2> { public AxisControl x { get { return null; } } public AxisControl y { get { return null; } } }
    public class DeltaControl : Vector2Control { }
    public class StickControl : Vector2Control { }
    public class DpadControl : Vector2Control { public ButtonControl up, down, left, right; }
}

namespace UnityEngine.InputSystem
{
    using UnityEngine.InputSystem.Controls;
    using UnityEngine.InputSystem.LowLevel;

    public abstract class InputControl { public string name { get { return null; } } public string displayName { get { return null; } } public string path { get { return null; } } public InputDevice device { get { return null; } } public InputControl parent { get { return null; } } }
    public abstract class InputControl<TValue> : InputControl where TValue : struct { public TValue ReadValue() { return default(TValue); } public TValue ReadDefaultValue() { return default(TValue); } }
    public enum InputDeviceChange { Added, Removed, Disconnected, Reconnected, Enabled, Disabled, UsageChanged, ConfigurationChanged, SoftReset, HardReset }
    public enum IMEMode { Default, On, Off }

    public enum Key
    {
        None, Space, Enter, Tab, Backquote, Quote, Semicolon, Comma, Period, Slash, Backslash, LeftBracket, RightBracket, Minus, Equals,
        A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z,
        Digit1, Digit2, Digit3, Digit4, Digit5, Digit6, Digit7, Digit8, Digit9, Digit0,
        LeftShift, RightShift, LeftAlt, RightAlt, LeftCtrl, RightCtrl, LeftMeta, RightMeta, ContextMenu, Escape,
        LeftArrow, RightArrow, UpArrow, DownArrow, Backspace, PageDown, PageUp, Home, End, Insert, Delete, CapsLock, NumLock, PrintScreen,
        ScrollLock, Pause, NumpadEnter, NumpadDivide, NumpadMultiply, NumpadPlus, NumpadMinus, NumpadPeriod, NumpadEquals,
        Numpad0, Numpad1, Numpad2, Numpad3, Numpad4, Numpad5, Numpad6, Numpad7, Numpad8, Numpad9,
        F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12, OEM1, OEM2, OEM3, OEM4, OEM5, IMESelected,
        LeftWindows = LeftMeta, LeftApple = LeftMeta, LeftCommand = LeftMeta, RightWindows = RightMeta, RightApple = RightMeta, RightCommand = RightMeta, AltGr = RightAlt,
    }

    public class InputDevice : InputControl
    {
        public bool enabled { get { return false; } }
        public bool added { get { return false; } }
        public int deviceId { get { return 0; } }
        public virtual void MakeCurrent() { }
    }
    public class Pointer : InputDevice { public Vector2Control position { get { return null; } } public DeltaControl delta { get { return null; } } public ButtonControl press { get { return null; } } }
    public class Mouse : Pointer
    {
        public static Mouse current { get { return null; } }
        public DeltaControl scroll { get { return null; } }
        public ButtonControl leftButton { get { return null; } }
        public ButtonControl rightButton { get { return null; } }
        public ButtonControl middleButton { get { return null; } }
        public ButtonControl forwardButton { get { return null; } }
        public ButtonControl backButton { get { return null; } }
        public void WarpCursorPosition(Vector2 position) { }
    }
    public class Keyboard : InputDevice
    {
        public static Keyboard current { get { return null; } }
        public KeyControl this[Key key] { get { return null; } }
        public AnyKeyControl anyKey { get { return null; } }
        public KeyControl spaceKey, enterKey, tabKey, escapeKey, backspaceKey, deleteKey, backquoteKey;
        public KeyControl aKey, bKey, cKey, dKey, eKey, fKey, gKey, hKey, iKey, jKey, kKey, lKey, mKey, nKey, oKey, pKey, qKey, rKey, sKey, tKey, uKey, vKey, wKey, xKey, yKey, zKey;
        public KeyControl leftShiftKey, rightShiftKey, leftAltKey, rightAltKey, leftCtrlKey, rightCtrlKey;
        public ButtonControl shiftKey, altKey, ctrlKey;
        public KeyControl upArrowKey, downArrowKey, leftArrowKey, rightArrowKey;
        public KeyControl numpadEnterKey, pageUpKey, pageDownKey, homeKey, endKey;
        public KeyControl f1Key, f2Key, f3Key, f4Key, f5Key, f6Key, f7Key, f8Key, f9Key, f10Key, f11Key, f12Key;
        public KeyControl digit0Key, digit1Key, digit2Key, digit3Key, digit4Key, digit5Key, digit6Key, digit7Key, digit8Key, digit9Key;
    }
    public class Gamepad : InputDevice
    {
        public static Gamepad current { get { return null; } }
        public StickControl leftStick { get { return null; } }
        public StickControl rightStick { get { return null; } }
        public DpadControl dpad { get { return null; } }
        public ButtonControl buttonSouth, buttonEast, buttonWest, buttonNorth, leftShoulder, rightShoulder, leftTrigger, rightTrigger;
        public ButtonControl startButton, selectButton, leftStickButton, rightStickButton;
    }

    public class InputSettings : ScriptableObject
    {
        public enum BackgroundBehavior { ResetAndDisableNonBackgroundDevices, ResetAndDisableAllDevices, IgnoreFocus }
        public enum EditorInputBehaviorInPlayMode { PointersAndKeyboardsRespectGameViewFocus, AllDevicesRespectGameViewFocus, AllDeviceInputAlwaysGoesToGameView }
        public void SetInternalFeatureFlag(string featureName, bool enabled) { }
        public BackgroundBehavior backgroundBehavior { get; set; }
        public EditorInputBehaviorInPlayMode editorInputBehaviorInPlayMode { get; set; }
    }

    public static class InputSystem
    {
        public static InputSettings settings { get; set; }
        public static event Action<InputDevice, InputDeviceChange> onDeviceChange { add { } remove { } }
        public static TDevice AddDevice<TDevice>(string name = null) where TDevice : InputDevice { return null; }
        public static void RemoveDevice(InputDevice device) { }
        public static void EnableDevice(InputDevice device) { }
        public static void DisableDevice(InputDevice device, bool keepSendingEvents = false) { }
        public static void QueueStateEvent<TState>(InputDevice device, TState state, double time = -1) where TState : struct, IInputStateTypeInfo { }
        public static void Update() { }
    }
}
