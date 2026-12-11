// FtfHeadBob.cs  -  walking head bob of the first-person camera (§8.1 "Head bob", §10.4).
// Values at 1.5 m/s: vertical bounce 3.6 cm at 1.38 Hz, lateral sway 5 cm (3 cm in the night scene) + 0.25 deg roll at
// 0.69 Hz; sprint 2 m/s -> 1.67 / 0.83 Hz. No idle sway, no noise: standing still eases to exactly zero.
// The maths (frequency law, peak amplitudes, weights) lives in FtfCameraMath.cs (FtfHeadBobMath, unit-tested outside Unity).
// Input stays OUT of this component: the owner calls SetMoveState(speed, sprinting) every frame (the Look Lab viewer reads
// the devices; a real game would pass its controller's horizontal speed).
// Where it acts: it writes localPosition / localRotation of `target` (default: this transform) as REST + bob. The rest
// pose is captured on enable, so the target should be a node that nothing else moves in local space (put the look pitch
// on its parent). §8.1 "Update rate": with stepMode FixedStep50Hz the bob advances in 20 ms steps like the original [C].
// Footsteps (audio recreation_spec S§5.1): the `Stepped` event fires once per vertical bob cycle at phase k + 0.75 (the trough
// of the bounce), so two steps per lateral cycle, only while the phase advances (moving and bobEnabled). It only reads the
// phase around each state.Step(): the bob values and the camera motion are unchanged (golden test Tools/unity/tests/step_event).
using System;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfHeadBob : MonoBehaviour
{
    [Tooltip("Node that receives the offset. Empty = this transform. Its local pose at enable is the rest pose.")]
    public Transform target;
    [Header("§8.1 values at 1.5 m/s (peak amplitudes, see FtfHeadBobMath)")]
    [Tooltip("Vertical bounce peak, metres: 3.6 cm.")] public float verticalAmplitude = 0.036f;
    [Tooltip("Lateral sway peak, metres: 5 cm (evening).")] public float lateralAmplitude = 0.05f;
    [Tooltip("Lateral sway peak in the night scene: 3 cm.")] public float nightLateralAmplitude = 0.03f;
    [Tooltip("Roll peak in degrees: 0.25.")] public float rollAmplitudeDeg = 0.25f;
    [Header("Behaviour (FtfLook choices, the report is silent)")]
    [Tooltip("Seconds to fade the bob in / out when starting / stopping (offset reaches exactly 0 at the end).")]
    public float easeTime = 0.25f;
    [Tooltip("Horizontal speeds below this count as standing (m/s).")]
    public float minSpeed = 0.05f;
    [Tooltip("FixedStep50Hz = like the original (§8.1 Update rate); EveryFrame = smooth at any frame rate.")]
    public FtfStepMode stepMode = FtfStepMode.FixedStep50Hz;
    [Tooltip("Night scene: use the 3 cm lateral amplitude (§8.1).")]
    public bool night;
    [Tooltip("Off = bob forced to zero (the Look Lab fly mode).")]
    public bool bobEnabled = true;
    [Tooltip("Comfort option (Phase C, DECISIONS C-3): scales only the applied offset and roll, 0-1. The phase, the step events " +
             "(footsteps, audio rule 4) and Sample are unchanged, so bob Off still plays footsteps. Default 1 = §8.1 values.")]
    public float amplitudeScale = 1f;

    float speed;
    bool sprinting;                // S§5.1: stored for FtfStepEvent; the bob itself does not use it
    int stepIndex;                 // S§5.1: running FtfStepEvent.index
    FtfBobState state;
    FtfFixedStepper stepper;
    FtfBobSample sample;
    Vector3 restPos; Quaternion restRot; bool haveRest;
    Transform T { get { return target != null ? target : transform; } }

    /// <summary>Last computed offset (metres) and roll (degrees).</summary>
    public FtfBobSample Sample { get { return sample; } }
    public float Speed { get { return speed; } }
    public float VerticalHz { get { return FtfHeadBobMath.VerticalHz(speed); } }
    /// <summary>Peak lateral amplitude in use (night or evening).</summary>
    public float LateralAmplitudeNow { get { return night ? nightLateralAmplitude : lateralAmplitude; } }

    /// <summary>S§5.1: raised for every step, i.e. each time the bob phase passes k + FtfStepEvent.StepPhase (the trough of the
    /// vertical bounce): two per lateral cycle, walk every 1/1.38 = 0.725 s, sprint 1/1.67 = 0.599 s. Never while standing
    /// (speed &lt;= minSpeed) or with bobEnabled off (fly mode). Raised from inside Advance(), at the 20 ms step it belongs to.</summary>
    public event Action<FtfStepEvent> Stepped;

    /// <summary>Horizontal speed in m/s (0 when standing or airborne). The bob frequency follows the speed only (1.5 m/s walking,
    /// 2 m/s sprint), see FtfHeadBobMath; `sprinting` is only passed on in FtfStepEvent (S§5.1).</summary>
    public void SetMoveState(float horizontalSpeed, bool sprinting)
    {
        speed = horizontalSpeed < 0f ? 0f : horizontalSpeed;
        this.sprinting = sprinting;
    }

    public void SetNight(bool value) { night = value; }

    /// <summary>Captures the current local pose of the target as the rest pose.</summary>
    public void CaptureRest()
    {
        restPos = T.localPosition; restRot = T.localRotation; haveRest = true;
    }

    public void ResetBob()
    {
        state.Reset(); stepper.Reset(); sample = FtfBobSample.Zero;     // `speed` is input, the owner keeps setting it
        if (haveRest) { T.localPosition = restPos; T.localRotation = restRot; }
    }

    void OnEnable() { if (!haveRest) CaptureRest(); }
    void OnDisable() { if (haveRest) { T.localPosition = restPos; T.localRotation = restRot; } }

    FtfBobConfig Config()
    {
        return new FtfBobConfig { verticalAmp = verticalAmplitude, lateralAmp = LateralAmplitudeNow, rollAmpDeg = rollAmplitudeDeg, easeTime = easeTime, minSpeed = minSpeed };
    }

    /// <summary>Advances the bob by one frame of frameDt seconds (one or more 20 ms steps in FixedStep50Hz mode) and applies
    /// the result to the target. LateUpdate calls this with Time.deltaTime; tests call it directly with a fixed dt.</summary>
    public void Advance(float frameDt)
    {
        if (!haveRest) CaptureRest();
        if (!bobEnabled)
        {
            state.Reset(); sample = FtfBobSample.Zero;
        }
        else
        {
            var c = Config();
            if (stepMode == FtfStepMode.FixedStep50Hz)
            {
                int n = stepper.Consume(frameDt);
                for (int i = 0; i < n; i++) StepAndRaise(c, FtfFixedStepper.Step);
                if (n > 0) sample = state.Sample(c);                     // the offset only changes on a physics step (§8.1)
            }
            else
            {
                StepAndRaise(c, frameDt);
                sample = state.Sample(c);
            }
        }
        Apply();
    }

    /// <summary>One state.Step plus the S§5.1 step detection: phase before, phase after unwrapped (+2 if it wrapped), and one
    /// Stepped event for every k + StepPhase (k integer) with before &lt; k + StepPhase &lt;= after. Reads the phase only.</summary>
    void StepAndRaise(in FtfBobConfig c, float dt)
    {
        float before = state.phase;
        state.Step(c, speed, dt);
        if (speed <= c.minSpeed) return;                       // standing: the phase does not advance, no step (S§5.1)
        float after = state.phase;
        if (after < before) after += 2f;                       // wrapped at 2 (once at most: < 2 cycles per step for dt < 1.2 s; Unity caps deltaTime at 0.33 s)
        for (int k = (int)Math.Floor(before - FtfStepEvent.StepPhase) + 1; k + FtfStepEvent.StepPhase <= after; k++)
        {
            var e = new FtfStepEvent { index = stepIndex++, foot = k & 1, speed = speed, sprinting = sprinting };
            var h = Stepped; if (h != null) h(e);
        }
    }

    void Apply()
    {
        var t = T;
        float k = amplitudeScale < 0f ? 0f : amplitudeScale > 1f ? 1f : amplitudeScale;
        t.localPosition = restPos + restRot * new Vector3(sample.x * k, sample.y * k, 0f);
        t.localRotation = restRot * Quaternion.Euler(0f, 0f, -sample.rollDeg * k);
    }

    void LateUpdate() { Advance(Time.deltaTime); }
}
