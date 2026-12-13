// InputSystem.Actions.Stubs.cs  -  SIGNATURES ONLY of the com.unity.inputsystem 1.x action API (InputActionAsset, InputActionMap,
// InputAction, InputBinding, rebinding, InputSystemUIInputModule) as used by the Game runtime (Assets/Game/Runtime), for the offline
// compile check (Tools/world/unity/compile_check.sh, Game step added 2026-12-13 for the town-audio clock hook). Written from the calls
// the code makes, not from the package; bodies are dummies. Never part of the Unity project.
using System;
using UnityEngine;

namespace UnityEngine.InputSystem.Utilities
{
    public struct ReadOnlyArray<TValue> : System.Collections.Generic.IEnumerable<TValue>
    {
        public int Count { get { return 0; } }
        public TValue this[int index] { get { return default(TValue); } }
        public System.Collections.Generic.IEnumerator<TValue> GetEnumerator() { return null; }
        System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() { return null; }
    }
}

namespace UnityEngine.InputSystem
{
    using UnityEngine.InputSystem.Controls;
    using UnityEngine.InputSystem.Utilities;

    public enum InputActionType { Value, Button, PassThrough }
    public enum InputActionPhase { Disabled, Waiting, Started, Performed, Canceled }

    public struct InputBinding
    {
        [Flags] public enum DisplayStringOptions { DontUseShortDisplayNames = 1, DontOmitDevice = 2, DontIncludeInteractions = 4, IgnoreBindingOverrides = 8 }
        public string name { get; set; }
        public string id { get; set; }
        public string path { get; set; }
        public string overridePath { get; set; }
        public string effectivePath { get { return null; } }
        public string interactions { get; set; }
        public string processors { get; set; }
        public string groups { get; set; }
        public string action { get; set; }
        public bool isComposite { get { return false; } }
        public bool isPartOfComposite { get { return false; } }
        public bool isEmpty { get { return false; } }
        public string ToDisplayString(DisplayStringOptions options = default(DisplayStringOptions), InputControl control = null) { return null; }
    }

    public sealed class InputAction : IDisposable
    {
        public struct CallbackContext
        {
            public InputAction action { get { return null; } }
            public InputActionPhase phase { get { return InputActionPhase.Disabled; } }
            public InputControl control { get { return null; } }
            public bool started { get { return false; } }
            public bool performed { get { return false; } }
            public bool canceled { get { return false; } }
            public double time { get { return 0; } }
            public TValue ReadValue<TValue>() where TValue : struct { return default(TValue); }
            public bool ReadValueAsButton() { return false; }
        }
        public InputAction(string name = null, InputActionType type = default(InputActionType), string binding = null, string interactions = null, string processors = null, string expectedControlType = null) { }
        public string name { get { return null; } }
        public Guid id { get { return Guid.Empty; } }
        public InputActionType type { get { return InputActionType.Value; } }
        public string expectedControlType { get; set; }
        public InputActionMap actionMap { get { return null; } }
        public ReadOnlyArray<InputBinding> bindings { get { return default(ReadOnlyArray<InputBinding>); } }
        public ReadOnlyArray<InputControl> controls { get { return default(ReadOnlyArray<InputControl>); } }
        public InputControl activeControl { get { return null; } }
        public InputActionPhase phase { get { return InputActionPhase.Disabled; } }
        public bool enabled { get { return false; } }
        public bool triggered { get { return false; } }
        public bool inProgress { get { return false; } }
        public event Action<CallbackContext> started, performed, canceled;
        public void Enable() { }
        public void Disable() { }
        public void Dispose() { }
        public TValue ReadValue<TValue>() where TValue : struct { return default(TValue); }
        public object ReadValueAsObject() { return null; }
        public bool IsPressed() { return false; }
        public bool IsInProgress() { return false; }
        public bool WasPressedThisFrame() { return false; }
        public bool WasReleasedThisFrame() { return false; }
        public bool WasPerformedThisFrame() { return false; }
        public bool WasCompletedThisFrame() { return false; }
        public float GetControlMagnitude() { return 0f; }
    }

    public sealed class InputActionMap : IDisposable, System.Collections.Generic.IEnumerable<InputAction>
    {
        public string name { get { return null; } }
        public InputActionAsset asset { get { return null; } }
        public bool enabled { get { return false; } }
        public ReadOnlyArray<InputAction> actions { get { return default(ReadOnlyArray<InputAction>); } }
        public ReadOnlyArray<InputBinding> bindings { get { return default(ReadOnlyArray<InputBinding>); } }
        public InputAction this[string actionNameOrId] { get { return null; } }
        public InputAction FindAction(string actionNameOrId, bool throwIfNotFound = false) { return null; }
        public void Enable() { }
        public void Disable() { }
        public void Dispose() { }
        public System.Collections.Generic.IEnumerator<InputAction> GetEnumerator() { return null; }
        System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() { return null; }
    }

    public class InputActionAsset : ScriptableObject, System.Collections.Generic.IEnumerable<InputAction>
    {
        public ReadOnlyArray<InputActionMap> actionMaps { get { return default(ReadOnlyArray<InputActionMap>); } }
        public bool enabled { get { return false; } }
        public InputAction this[string actionNameOrId] { get { return null; } }
        public InputActionMap FindActionMap(string nameOrId, bool throwIfNotFound = false) { return null; }
        public InputAction FindAction(string actionNameOrId, bool throwIfNotFound = false) { return null; }
        public void Enable() { }
        public void Disable() { }
        public string ToJson() { return null; }
        public void LoadFromJson(string json) { }
        public static InputActionAsset FromJson(string json) { return null; }
        public System.Collections.Generic.IEnumerator<InputAction> GetEnumerator() { return null; }
        System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() { return null; }
    }

    public class InputActionReference : ScriptableObject
    {
        public InputActionAsset asset { get { return null; } }
        public InputAction action { get { return null; } }
        public void Set(InputAction action) { }
        public static InputActionReference Create(InputAction action) { return null; }
    }

    public static class InputActionRebindingExtensions
    {
        public sealed class RebindingOperation : IDisposable
        {
            public InputAction action { get { return null; } }
            public InputControl selectedControl { get { return null; } }
            public bool started { get { return false; } }
            public bool completed { get { return false; } }
            public bool canceled { get { return false; } }
            public RebindingOperation WithControlsExcluding(string path) { return this; }
            public RebindingOperation WithControlsHavingToMatchPath(string path) { return this; }
            public RebindingOperation WithCancelingThrough(string binding) { return this; }
            public RebindingOperation WithCancelingThrough(InputControl control) { return this; }
            public RebindingOperation WithExpectedControlType(string layoutName) { return this; }
            public RebindingOperation WithBindingGroup(string group) { return this; }
            public RebindingOperation WithMatchingEventsBeingSuppressed(bool value = true) { return this; }
            public RebindingOperation WithTargetBinding(int bindingIndex) { return this; }
            public RebindingOperation WithTimeout(float timeInSeconds) { return this; }
            public RebindingOperation OnMatchWaitForAnother(float seconds) { return this; }
            public RebindingOperation OnComplete(Action<RebindingOperation> callback) { return this; }
            public RebindingOperation OnCancel(Action<RebindingOperation> callback) { return this; }
            public RebindingOperation OnApplyBinding(Action<RebindingOperation, string> callback) { return this; }
            public RebindingOperation OnPotentialMatch(Action<RebindingOperation> callback) { return this; }
            public RebindingOperation Start() { return this; }
            public void Cancel() { }
            public void Complete() { }
            public void Dispose() { }
        }
        public static RebindingOperation PerformInteractiveRebinding(this InputAction action, int bindingIndex = -1) { return null; }
        public static string GetBindingDisplayString(this InputAction action, int bindingIndex, InputBinding.DisplayStringOptions options = default(InputBinding.DisplayStringOptions)) { return null; }
        public static string GetBindingDisplayString(this InputAction action, InputBinding.DisplayStringOptions options = default(InputBinding.DisplayStringOptions), string group = null) { return null; }
        public static string GetBindingDisplayString(this InputAction action, int bindingIndex, out string deviceLayoutName, out string controlPath, InputBinding.DisplayStringOptions options = default(InputBinding.DisplayStringOptions)) { deviceLayoutName = null; controlPath = null; return null; }
        public static int GetBindingIndex(this InputAction action, string group = null, string path = null) { return -1; }
        public static void ApplyBindingOverride(this InputAction action, int bindingIndex, string path) { }
        public static void ApplyBindingOverride(this InputAction action, string newPath, string group = null, string path = null) { }
        public static void RemoveBindingOverride(this InputAction action, int bindingIndex) { }
        public static void RemoveAllBindingOverrides(this InputAction action) { }
        public static void RemoveAllBindingOverrides(this InputActionAsset asset) { }
        public static void RemoveAllBindingOverrides(this InputActionMap map) { }
        public static string SaveBindingOverridesAsJson(this InputActionAsset asset) { return null; }
        public static void LoadBindingOverridesFromJson(this InputActionAsset asset, string json, bool removeExisting = true) { }
    }
}

namespace UnityEngine.InputSystem.UI
{
    public class InputSystemUIInputModule : UnityEngine.EventSystems.BaseInputModule
    {
        public InputActionAsset actionsAsset { get; set; }
        public InputActionReference point { get; set; }
        public InputActionReference leftClick { get; set; }
        public InputActionReference rightClick { get; set; }
        public InputActionReference middleClick { get; set; }
        public InputActionReference scrollWheel { get; set; }
        public InputActionReference move { get; set; }
        public InputActionReference submit { get; set; }
        public InputActionReference cancel { get; set; }
        public InputActionReference trackedDevicePosition { get; set; }
        public InputActionReference trackedDeviceOrientation { get; set; }
        public float moveRepeatDelay { get; set; }
        public float moveRepeatRate { get; set; }
        public bool deselectOnBackgroundClick { get; set; }
    }
}
