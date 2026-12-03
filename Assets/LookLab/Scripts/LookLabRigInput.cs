// LookLabRigInput.cs  -  demo only. Device side of the camera rigs (§4.2, §8.1): on a fixed rig it feeds the mouse delta and
// "right mouse held" into FtfViewpointRig (look cone, hold-to-zoom); keys 1-5 call FtfRigSwitcher.SwitchTo(i)
// (default order Walking, Sofa, Desk, Bed, Menu). The debug overlay can call SwitchToIndex(int) instead of the keys.
// While a non-walking rig is active the viewer's own input is switched off (rigs have their own mouse look).
using UnityEngine;
using UnityEngine.InputSystem;

namespace LookLab
{
    public class LookLabRigInput : MonoBehaviour
    {
        public FtfRigSwitcher switcher;
        public LookLabViewer viewer;
        [Tooltip("The rig that belongs to the viewer (viewer input is on only while this rig is active).")]
        public FtfViewpointRig walkingRig;
        [Tooltip("Feed the mouse delta only while the cursor is locked.")]
        public bool requireCursorLock = true;

        public bool SwitchToIndex(int index) { return switcher != null && switcher.SwitchTo(index); }

        void Update()
        {
            if (switcher == null) return;
            var kb = Keyboard.current; var mouse = Mouse.current;
            if (kb != null)
                for (int i = 0; i < LookLabKeys.RigActions.Length; i++) if (LookLabKeys.Pressed(kb, LookLabKeys.RigActions[i])) SwitchToIndex(i);   // keys from LookLabKeyMap

            var active = switcher.Active;
            if (viewer != null) viewer.inputEnabled = active == null || active == walkingRig;

            if (active == null || active == walkingRig || mouse == null) return;
            bool live = !switcher.IsSwitching && (!requireCursorLock || Cursor.lockState == CursorLockMode.Locked);
            active.ZoomHeld = live && mouse.rightButton.isPressed;
            if (live) active.LookDelta(mouse.delta.ReadValue());
        }
    }
}
