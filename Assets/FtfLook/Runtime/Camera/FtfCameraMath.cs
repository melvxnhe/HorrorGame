// FtfCameraMath.cs  -  the pure maths behind the camera feel (§8.1, §8.2, §10.4). No UnityEngine types on purpose:
// Tools/unity/tests/camera_feel compiles THIS file standalone and unit-tests it outside the Editor; the components
// (FtfHeadBob, FtfFovKick, FtfViewpointRig, FtfRigSwitcher) are thin wrappers that feed it.
// All numbers are the report's; the places where the report is silent are marked "FtfLook choice".
using System;

/// <summary>Update rate of the bob and the FOV kick (§8.1 "Update rate": the original runs both in the 50 Hz physics step
/// [C]; that it is visible is [S]).</summary>
public enum FtfStepMode
{
    /// <summary>Like the original: a private 50 Hz accumulator (not Unity's FixedUpdate, so independent of Time.fixedDeltaTime).
    /// The camera offset changes only every 20 ms, which at frame rates above 50 Hz repeats the same value on some frames.</summary>
    FixedStep50Hz,
    /// <summary>One step per rendered frame with the frame's delta time (smooth at any frame rate).</summary>
    EveryFrame,
}

/// <summary>Constant-step accumulator for <see cref="FtfStepMode.FixedStep50Hz"/>.</summary>
public struct FtfFixedStepper
{
    public const float Step = 0.02f;           // 50 Hz, §8.1 "Update rate"
    public const int MaxStepsPerFrame = 8;     // hitch guard: never replay more than 0.16 s in one frame
    float acc;

    /// <summary>Adds frameDt and returns how many whole 20 ms steps are due (0..MaxStepsPerFrame).</summary>
    public int Consume(float frameDt)
    {
        acc += frameDt;
        int n = 0;
        while (acc >= Step - 1e-6f && n < MaxStepsPerFrame) { acc -= Step; n++; }
        if (n == MaxStepsPerFrame) acc = 0f;       // dropped time after a hitch
        else if (acc < 0f) acc = 0f;
        return n;
    }
    public void Reset() { acc = 0f; }
}

/// <summary>Result of the bob function: local offset in metres and roll in degrees.</summary>
public struct FtfBobSample
{
    public float x, y, rollDeg;
    public static FtfBobSample Zero { get { return default(FtfBobSample); } }
}

/// <summary>Bob parameters (metres, degrees, seconds). Defaults = §8.1 / §10.4 at 1.5 m/s walking.</summary>
public struct FtfBobConfig
{
    public float verticalAmp, lateralAmp, rollAmpDeg;
    public float easeTime;                 // seconds to fade the bob in/out; FtfLook choice (the report gives none)
    public float minSpeed;                 // below this horizontal speed the bob counts as "standing"; FtfLook choice

    public static FtfBobConfig Default
    {
        get
        {
            return new FtfBobConfig { verticalAmp = 0.036f, lateralAmp = 0.05f, rollAmpDeg = 0.25f, easeTime = 0.25f, minSpeed = 0.05f };
        }
    }
}

/// <summary>Head bob maths, §8.1 / §10.4.
/// FREQUENCY. Report: walking 1.5 m/s -> vertical 1.38 Hz (once per step) and lateral/roll 0.69 Hz (half of it);
/// sprint 2 m/s -> 1.67 Hz / 0.83 Hz. The sprint number is NOT 1.38 * 2/1.5 = 1.84 Hz, so the frequency is not a pure
/// function of one fixed stride length. FtfLook reading: the original has a walk and a sprint bob rate; we anchor
/// the two reported pairs and interpolate between them: below walking speed the stride length is constant
/// (1.5 m/s / 1.38 Hz = 1.087 m per step, so f = 1.38 * v / 1.5), between 1.5 and 2 m/s f is linear from 1.38 to 1.67,
/// above 2 m/s it stays at 1.67. Lateral/roll = vertical / 2 (0.69 Hz; 0.835 Hz at sprint, the report rounds to 0.83).
/// AMPLITUDE. "3.6 cm bounce", "5 cm sway", "0.25 deg roll" are read as PEAK (zero-to-peak) values:
/// y = 3.6 cm * sin(...), so the total vertical excursion is 7.2 cm, lateral 10 cm, roll +-0.25 deg.
/// Amplitudes do not change with speed (the report gives values only at 1.5 m/s; sprint amplitudes are not stated).
/// NO idle sway, no noise: at standstill the amplitude weight eases to 0 and the sample is then exactly zero.</summary>
public static class FtfHeadBobMath
{
    public const float WalkSpeed = 1.5f, SprintSpeed = 2.0f;                 // §8.1
    public const float WalkVerticalHz = 1.38f, SprintVerticalHz = 1.67f;     // §8.1
    public const float StrideLength = WalkSpeed / WalkVerticalHz;            // 1.0870 m per vertical cycle at walking speed

    /// <summary>Vertical bob frequency in Hz for a horizontal speed (m/s), see class comment.</summary>
    public static float VerticalHz(float speed)
    {
        if (speed <= 0f) return 0f;
        if (speed <= WalkSpeed) return WalkVerticalHz * speed / WalkSpeed;
        if (speed >= SprintSpeed) return SprintVerticalHz;
        float t = (speed - WalkSpeed) / (SprintSpeed - WalkSpeed);
        return WalkVerticalHz + (SprintVerticalHz - WalkVerticalHz) * t;
    }

    /// <summary>Pure bob function. phaseCycles counts VERTICAL cycles (one per step); lateral and roll complete one cycle
    /// per two steps. weight 0..1 scales all amplitudes; weight &lt;= 0 returns exactly zero.
    /// rollDeg is positive = right ear down (apply as localRotation Euler z = -rollDeg); it follows the sway to the
    /// side the head moves to (FtfLook choice: the report gives amplitude and frequency, not the phase).</summary>
    public static FtfBobSample Evaluate(float phaseCycles, in FtfBobConfig c, float weight)
    {
        if (weight <= 0f) return FtfBobSample.Zero;
        double v = 2.0 * Math.PI * phaseCycles;            // vertical angle
        double l = Math.PI * phaseCycles;                  // half angle: lateral and roll at half the frequency
        FtfBobSample s;
        s.y = (float)(c.verticalAmp * Math.Sin(v) * weight);
        s.x = (float)(c.lateralAmp * Math.Sin(l) * weight);
        s.rollDeg = (float)(c.rollAmpDeg * Math.Sin(l) * weight);
        return s;
    }
}

/// <summary>Runtime state of the bob: phase (vertical cycles, wrapped at 2 so lateral stays continuous) and fade weight.</summary>
public struct FtfBobState
{
    public float phase;        // vertical cycles, 0..2
    public float ramp;         // 0..1 linear; the applied weight is smoothstep(ramp)

    public float Weight { get { return ramp * ramp * (3f - 2f * ramp); } }

    /// <summary>One step. speed = horizontal speed in m/s (0 when standing or airborne).</summary>
    public void Step(in FtfBobConfig c, float speed, float dt)
    {
        bool moving = speed > c.minSpeed;
        float rate = c.easeTime > 1e-4f ? dt / c.easeTime : 1f;
        ramp = moving ? Math.Min(1f, ramp + rate) : Math.Max(0f, ramp - rate);
        if (moving)
        {
            phase += FtfHeadBobMath.VerticalHz(speed) * dt;
            phase -= (float)Math.Floor(phase / 2f) * 2f;
        }
        // standing: the phase is kept; while the weight is easing out the offset shrinks smoothly, at weight 0 it is exactly 0
    }

    public FtfBobSample Sample(in FtfBobConfig c) { return FtfHeadBobMath.Evaluate(phase, c, Weight); }
    public void Reset() { phase = 0f; ramp = 0f; }
}

/// <summary>One footstep, raised by FtfHeadBob.Stepped (audio recreation_spec S§5.1): a plain event with no audio type in it.
/// A step falls on every vertical bob cycle at phase k + <see cref="StepPhase"/> (two steps per lateral cycle).</summary>
public struct FtfStepEvent
{
    /// <summary>S§5.1 stepPhase: 0.75 vertical cycles = the trough of the vertical bounce (y = -A), where heel strike is felt.</summary>
    public const float StepPhase = 0.75f;

    /// <summary>Running count of steps raised by this FtfHeadBob (0, 1, 2, ...).</summary>
    public int index;
    /// <summary>0 = left, 1 = right: which half of the 0..2 bob phase the step falls in (0.75 -> 0, 1.75 -> 1). In the first half
    /// the lateral sway is past its right peak and heading left, so the foot that lands is the left one.</summary>
    public int foot;
    /// <summary>Horizontal speed in m/s given to SetMoveState for that step.</summary>
    public float speed;
    /// <summary>Sprint flag given to SetMoveState for that step.</summary>
    public bool sprinting;
}

/// <summary>FOV kick of the walking camera, §8.1: +5 degrees while sprinting, eased over 0.75 s in both directions.
/// A normalised ramp 0..1 moves linearly toward the target in exactly `duration` seconds; the offset is smoothstep(ramp) * bonus,
/// so a reversal in mid-ramp is continuous and each direction takes at most 0.75 s (FtfLook choice for the "eased" shape).</summary>
public struct FtfFovKickState
{
    public float ramp;
    public float Offset(float bonus) { return bonus * (ramp * ramp * (3f - 2f * ramp)); }
    public void Step(bool sprinting, float duration, float dt)
    {
        float d = duration > 1e-4f ? dt / duration : 1f;
        ramp = sprinting ? Math.Min(1f, ramp + d) : Math.Max(0f, ramp - d);
    }
}

public static class FtfZoomMath
{
    public const float Rate = 5f;       // §8.1: Lerp(fov, target, 5 * dt)
    /// <summary>The report's formula, verbatim: fov = Mathf.Lerp(fov, target, 5 * dt) (Lerp clamps t to 0..1).</summary>
    public static float Step(float fov, float target, float dt)
    {
        float t = Rate * dt; if (t < 0f) t = 0f; else if (t > 1f) t = 1f;
        return fov + (target - fov) * t;
    }
}

public static class FtfLookMath
{
    /// <summary>Report: seated/bed look is `axis * 80 * dt` per frame (frame-rate dependent, [C]). With the legacy mouse axis
    /// (raw counts * 0.1 sensitivity) at 60 fps that is counts * 0.1 * 80 / 60 degrees per count. FtfLook uses that constant
    /// per count and no dt, which equals the original at 60 fps and is frame-rate independent.</summary>
    public const float DegreesPerCount = 0.1f * 80f / 60f;     // 0.13333

    public static float Clamp(float v, float limit) { return v < -limit ? -limit : (v > limit ? limit : v); }
}

/// <summary>Timeline of a rig switch, §4.2 / §8.2 / §10.4: fade to black 1 s (linear alpha), hold 0.5 s, swap the rig, fade in 1 s.
/// Also the 3 s fade-in from black at scene start (§8.2 "Transitions"). Driven by Tick(dt); ignores Begin while busy.</summary>
public sealed class FtfFadeSequencer
{
    public enum Phase { Idle, FadeOut, Hold, FadeIn }
    public const float DefaultOut = 1f, DefaultHold = 0.5f, DefaultIn = 1f, SceneStartIn = 3f;

    public Phase Current { get; private set; }
    public float Alpha { get; private set; }
    public bool Busy { get { return Current != Phase.Idle; } }
    /// <summary>True during the scene-start fade-in (no swap).</summary>
    public bool IsIntro { get; private set; }

    float outDur, holdDur, inDur, t;

    /// <summary>Starts a switch. Returns false (and changes nothing) while another sequence runs.</summary>
    public bool BeginSwitch(float fadeOut = DefaultOut, float hold = DefaultHold, float fadeIn = DefaultIn)
    {
        if (Busy) return false;
        outDur = Math.Max(0f, fadeOut); holdDur = Math.Max(0f, hold); inDur = Math.Max(0f, fadeIn);
        t = 0f; IsIntro = false;
        Current = Phase.FadeOut; Alpha = 0f;
        Settle(0f, out pendingSwap);          // only non-zero when every duration is 0
        return true;
    }

    /// <summary>Starts the scene-start fade: alpha 1 at once, linear to 0 over `duration`.</summary>
    public bool BeginFadeInFromBlack(float duration = SceneStartIn)
    {
        if (Busy) return false;
        outDur = 0f; holdDur = 0f; inDur = Math.Max(0f, duration);
        t = 0f; IsIntro = true;
        Current = Phase.FadeIn; Alpha = 1f;
        Settle(0f, out pendingSwap);
        return true;
    }

    /// <summary>Drops any sequence: alpha 0, idle.</summary>
    public void Cancel() { Current = Phase.Idle; Alpha = 0f; IsIntro = false; t = 0f; }

    /// <summary>Advances time. swapNow becomes true on the tick that reaches the end of the hold (the rig must be swapped now,
    /// while the screen is black). Returns true while the sequence is still running after this tick.</summary>
    public bool Tick(float dt, out bool swapNow)
    {
        swapNow = pendingSwap; pendingSwap = false;
        if (!Busy) return false;
        t += Math.Max(0f, dt);
        bool s; Settle(t, out s);
        swapNow |= s;
        return Busy;
    }

    // phase boundaries: [0,out) FadeOut, [out,out+hold) Hold, [out+hold, out+hold+in) FadeIn, then Idle.
    bool swapped, pendingSwap;
    void Settle(float time, out bool swapNow)
    {
        swapNow = false;
        if (time == 0f) swapped = IsIntro;       // the intro has nothing to swap
        float tOut = outDur, tHold = outDur + holdDur, tEnd = tHold + inDur;
        if (time >= tEnd)
        {
            if (!swapped) { swapped = true; swapNow = true; }
            Current = Phase.Idle; Alpha = 0f; IsIntro = false; return;
        }
        if (time >= tHold)
        {
            if (!swapped) { swapped = true; swapNow = true; }
            Current = Phase.FadeIn; Alpha = 1f - (time - tHold) / inDur;
        }
        else if (time >= tOut) { Current = Phase.Hold; Alpha = 1f; }
        else { Current = Phase.FadeOut; Alpha = outDur > 0f ? time / outDur : 1f; }
    }
}
