// FtfFovKick.cs  -  sprint FOV kick of the walking camera (§8.1 "Field of view", §10.4): base 60 degrees, +5 while sprinting
// (65), eased over 0.75 s in both directions. Advances in the 50 Hz step like the original (§8.1 "Update rate") unless
// stepMode is EveryFrame.
// It exposes Offset (0..sprintBonus). If the same GameObject has an FtfViewpointRig, the rig adds Offset to its own FOV and
// writes the camera; without a rig this component writes camera.fieldOfView = baseFov + Offset itself.
using UnityEngine;

[RequireComponent(typeof(Camera))]
[DisallowMultipleComponent]
public class FtfFovKick : MonoBehaviour
{
    [Tooltip("Walking FOV, degrees (§8.1: 60). Used only when no FtfViewpointRig is on this object.")]
    public float baseFov = 60f;
    [Tooltip("Added while sprinting (§8.1: +5 -> 65).")]
    public float sprintBonus = 5f;
    [Tooltip("Seconds for the full change in either direction (§8.1: 0.75).")]
    public float easeSeconds = 0.75f;
    public FtfStepMode stepMode = FtfStepMode.FixedStep50Hz;

    FtfFovKickState state;
    FtfFixedStepper stepper;
    bool sprinting;
    float offset;
    Camera cam;
    FtfViewpointRig rig;

    public bool Sprinting { get { return sprinting; } }
    /// <summary>Current FOV added to the base, 0..sprintBonus.</summary>
    public float Offset { get { return offset; } }

    public void SetSprinting(bool value) { sprinting = value; }
    public void ResetKick() { state = default(FtfFovKickState); stepper.Reset(); offset = 0f; sprinting = false; }

    /// <summary>One frame of frameDt seconds; applies to the camera when no rig owns it.</summary>
    public void Advance(float frameDt)
    {
        if (stepMode == FtfStepMode.FixedStep50Hz)
        {
            int n = stepper.Consume(frameDt);
            for (int i = 0; i < n; i++) state.Step(sprinting, easeSeconds, FtfFixedStepper.Step);
            if (n > 0) offset = state.Offset(sprintBonus);
        }
        else
        {
            state.Step(sprinting, easeSeconds, frameDt);
            offset = state.Offset(sprintBonus);
        }
        if (cam == null) cam = GetComponent<Camera>();
        if (rig == null) rig = GetComponent<FtfViewpointRig>();
        if (rig == null && cam != null) cam.fieldOfView = baseFov + offset;
    }

    void OnDisable() { ResetKick(); }
    // LateUpdate so that it runs after the owner has set the sprint flag in Update; the rig (if any) reads Offset in its own LateUpdate
    // (script order: the rig is [DefaultExecutionOrder(10)]).
    void LateUpdate() { Advance(Time.deltaTime); }
}
