// FtfAudioMath.cs  -  pure audio maths of the FtfAudio package (no UnityEngine dependency: compiled and unit-tested outside Unity by
// Tools/unity/tests/audio_math). Every value is cited to the audio report (A§n) or its recreation spec (S§n,
// docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md).
//   dB <-> linear, linear-in-dB ramps (S§4.2 bed ramp 0.75 s, bed fade-in from -40 dB),
//   the microphone law kept from Ep 1 (S§8.1: trigger peak > -10 dBFS, meter = clamp01(1 + dBFS/35), slew 1.5/s),
//   no-immediate-repeat pick with pitch/gain jitter (S§5.4), and the step crossings of the head-bob phase (S§5.1).
using System;
using System.Collections.Generic;

public static class FtfAudioMath
{
    /// <summary>Silence floor used for "-80 dB" snapshot leaves and for log(0) (S§2.2).</summary>
    public const float SilentDb = -80f;

    public static float DbToLin(float db) { return db <= SilentDb ? 0f : (float)Math.Pow(10.0, db / 20.0); }
    public static float LinToDb(float lin) { return lin <= 1e-4f ? SilentDb : (float)(20.0 * Math.Log10(lin)); }

    /// <summary>Linear-in-dB ramp from `fromDb` to `toDb` over `seconds`: value at time t (clamped). S§4.2: bed level changes ramp
    /// 0.75 s linear in dB; the fade-in runs from -40 dB to 0 dB and is silent below -40 (callers map FadeFloorDb to 0 gain).</summary>
    public static float RampDb(float fromDb, float toDb, float seconds, float t)
    {
        if (seconds <= 1e-6f || t >= seconds) return toDb;
        if (t <= 0f) return fromDb;
        return fromDb + (toDb - fromDb) * (t / seconds);
    }

    /// <summary>S§4.2 bed fade-in floor: the fade runs linear in dB from here to 0 dB; below it the source is silent.</summary>
    public const float FadeFloorDb = -40f;

    /// <summary>Gain of a fade-in at time t (S§4.2): 0 before the start, -40 dB -> 0 dB linear in dB over `seconds`.</summary>
    public static float FadeInGain(float seconds, float t)
    {
        if (t < 0f) return 0f;
        return DbToLin(RampDb(FadeFloorDb, 0f, seconds, t));
    }

    /// <summary>Moves `current` toward `target` by at most `maxDelta` (Mathf.MoveTowards without UnityEngine).</summary>
    public static float MoveTowards(float current, float target, float maxDelta)
    {
        if (Math.Abs(target - current) <= maxDelta) return target;
        return current + Math.Sign(target - current) * maxDelta;
    }

    // ------------------------------------------------------------------ ambience (S§4.2, S§4.4, S§10.2, AM1)

    /// <summary>S§4.2: bed level changes ramp 0.75 s, linear in dB.</summary>
    public const float BedRampSeconds = 0.75f;
    /// <summary>S§4.2 quiet-zone offsets of the bed: evening -12.0 dB, night -14.0 dB (Ep 1 0.05/0.2 and 0.02/0.1, KS§4.2).</summary>
    public const float QuietOffsetEveningDb = -12f, QuietOffsetNightDb = -14f;
    /// <summary>S§4.2 alarm clock: amplitude fade 0 -> max over at least 15 s (Ep 1: 0 -> 0.75, +0.005 per 0.1 s).</summary>
    public const float AlarmFadeSeconds = 15f;
    /// <summary>S§10.2: a copied listener position that moves further than this in one frame is a teleport (rig swap).</summary>
    public const float TeleportMeters = 0.5f;

    /// <summary>A linear-in-dB level ramp that can be re-aimed from wherever it currently is (S§4.2: a zone change that happens
    /// during a running ramp continues from the current level, not from the old target).</summary>
    public sealed class DbRamp
    {
        float from, to, dur, t;
        /// <summary>Current level in dB.</summary>
        public float Db { get; private set; }
        public float Target { get { return to; } }
        public bool Running { get { return t < dur; } }
        public DbRamp(float db) { Snap(db); }
        /// <summary>Jumps to `db` with no ramp.</summary>
        public void Snap(float db) { from = to = Db = db; dur = 0f; t = 0f; }
        /// <summary>Starts a ramp from the CURRENT level to `toDb` over `seconds` (no-op when already aimed there).</summary>
        public void RetargetFromCurrent(float toDb, float seconds)
        {
            if (Math.Abs(toDb - to) < 1e-6f && Math.Abs(Db - toDb) < 1e-6f) return;
            if (Math.Abs(toDb - to) < 1e-6f && Running) return;     // already ramping there
            from = Db; to = toDb; dur = seconds; t = 0f;
            if (seconds <= 1e-6f) { Db = toDb; }
        }
        /// <summary>Advances by dt seconds and returns the new level.</summary>
        public float Step(float dt)
        {
            if (dur <= 1e-6f || t >= dur) { Db = to; return Db; }
            t += dt;
            Db = RampDb(from, to, dur, t);
            return Db;
        }
    }

    /// <summary>Package defaults of the UI options (DECISIONS A10, A106 / H13): T1 (F6 message sound, F5 bed fade) ON, T2 (rig-switch duck) 0 dB = off. FtfUiAudio's fields start from these.</summary>
    public const bool DefaultT1MessageSound = true, DefaultT1TitleCardFade = true;
    public const float DefaultT2DuckDb = 0f;

    /// <summary>
    /// AM4 (Lead AM3 condition 6, DECISIONS A10 T1 / T2): an option level that follows STATE, not edges. Every frame the target is `onDb` while the option is on
    /// AND its state holds (title card showing / rig switch fading out or holding), else 0 dB; the ramp re-aims from the current level whenever that target
    /// changes. So turning the option off at any moment (key 9 / 0 during a title card or a switch) brings the beds back to 0 dB over `seconds`.
    /// </summary>
    public sealed class OptionRamp
    {
        readonly DbRamp r = new DbRamp(0f);
        public float Db { get { return r.Db; } }
        public float Target { get { return r.Target; } }
        public static float TargetDb(bool optionOn, bool stateOn, float onDb) { return optionOn && stateOn ? onDb : 0f; }
        /// <summary>One frame: re-aim at TargetDb(optionOn, stateOn, onDb) if it changed, then advance by dt. Returns the level in dB.</summary>
        public float Tick(bool optionOn, bool stateOn, float onDb, float seconds, float dt)
        {
            r.RetargetFromCurrent(TargetDb(optionOn, stateOn, onDb), seconds);
            return r.Step(dt);
        }
    }

    /// <summary>Gain (linear) of the bed source: level (dB) times the S§4.2 fade-in since the bed started (silent before the start).</summary>
    public static float BedGainLin(float levelDb, float fadeSeconds, float sinceStart)
    {
        return DbToLin(levelDb) * FadeInGain(fadeSeconds, sinceStart);
    }

    /// <summary>S§4.2 alarm: linear-in-amplitude fade from 0 to `maxLin` over `fadeSeconds` (t = seconds since the start).</summary>
    public static float AlarmGain(float maxLin, float fadeSeconds, float t)
    {
        if (t <= 0f) return 0f;
        if (fadeSeconds <= 1e-6f || t >= fadeSeconds) return maxLin;
        return maxLin * (t / fadeSeconds);
    }

    /// <summary>S§4.4: seconds a car spawner waits: Random.Range(10, 60) from a uniform draw.</summary>
    public static float CarWaitSeconds(double u) { return Lerp(10f, 60f, u); }
    /// <summary>S§4.4: random car speed 4-15 m/s from a uniform draw.</summary>
    public static float CarSpeed(double u) { return Lerp(4f, 15f, u); }
    /// <summary>S§4.4: seconds a car needs to cross the line.</summary>
    public static float CarTravelSeconds(float lineLength, float speed) { return speed <= 1e-6f ? float.PositiveInfinity : lineLength / speed; }
    /// <summary>S§10.2: true if the displacement (dx, dy, dz) is longer than `threshold` metres.</summary>
    public static bool JumpExceeds(float dx, float dy, float dz, float threshold) { return dx * dx + dy * dy + dz * dz > threshold * threshold; }

    /// <summary>Render-clock guards (AM0 sign-off conditions 5/6): the run passes if the written frames match the DSP clock within
    /// `maxFrameErrSec`, the mean frame time lies in [meanLo, meanHi] and at most `maxSlowShare` of the frames took longer than slowDt.</summary>
    public static bool RenderGuardsPass(double framesSeconds, double dspSeconds, double meanDt, long frames, long slowFrames,
                                        out string why, double maxFrameErrSec = 0.05, double meanLo = 0.0195, double meanHi = 0.0210, double maxSlowShare = 0.01)
    {
        var sb = new System.Text.StringBuilder();
        if (Math.Abs(framesSeconds - dspSeconds) > maxFrameErrSec) sb.Append("|frames-dsp| ").Append(Math.Abs(framesSeconds - dspSeconds).ToString("0.000")).Append(" > ").Append(maxFrameErrSec).Append("; ");
        if (meanDt < meanLo || meanDt > meanHi) sb.Append("mean dt ").Append(meanDt.ToString("0.00000")).Append(" outside ").Append(meanLo).Append("-").Append(meanHi).Append("; ");
        double share = frames > 0 ? (double)slowFrames / frames : 1.0;
        if (share > maxSlowShare) sb.Append("slow-frame share ").Append(share.ToString("0.0000")).Append(" > ").Append(maxSlowShare).Append("; ");
        why = sb.ToString();
        return why.Length == 0;
    }

    // ------------------------------------------------------------------ microphone (S§8.1, kept from Ep 1, M§3-M§5)

    /// <summary>Trigger threshold in dBFS: strict "peak > -10 dBFS" (Ep 1 "game dB" > -20, S§8.1).</summary>
    public const float MicTriggerDbfs = -10f;
    /// <summary>Meter range: 0 at -35 dBFS, 1 at 0 dBFS (S§8.1).</summary>
    public const float MicMeterRangeDb = 35f;
    /// <summary>Meter slew in units per second, up and down (S§8.1).</summary>
    public const float MicMeterSlewPerSec = 1.5f;

    /// <summary>Peak absolute sample value (0..1+) -> dBFS; -inf for 0.</summary>
    public static float PeakToDbfs(float peak) { return peak <= 0f ? float.NegativeInfinity : (float)(20.0 * Math.Log10(peak)); }
    /// <summary>Ep 1's "game dB" = 20*log10(peak^2) = 2 x dBFS (kept read-only for parity, S§8.1).</summary>
    public static float GameDb(float peakDbfs) { return 2f * peakDbfs; }
    /// <summary>True if this frame's peak triggers (S§8.1: strictly above -10 dBFS, one frame is enough).</summary>
    public static bool MicTriggers(float peakDbfs, float sensitivityOffsetDb = 0f) { return peakDbfs + sensitivityOffsetDb > MicTriggerDbfs; }
    /// <summary>Meter target: clamp01(1 + dBFS/35) (S§8.1; Ep 1's meter was unclamped, fixed per S§8.2 #4).</summary>
    public static float MeterTarget(float peakDbfs)
    {
        if (float.IsNegativeInfinity(peakDbfs) || float.IsNaN(peakDbfs)) return 0f;
        float v = 1f + peakDbfs / MicMeterRangeDb;
        return v < 0f ? 0f : (v > 1f ? 1f : v);
    }
    /// <summary>One meter frame: MoveTowards(meter, target, 1.5*dt), result clamped to [0,1] (S§8.1).</summary>
    public static float MeterStep(float meter, float peakDbfs, float dt)
    {
        float m = MoveTowards(meter, MeterTarget(peakDbfs), MicMeterSlewPerSec * dt);
        return m < 0f ? 0f : (m > 1f ? 1f : m);
    }

    /// <summary>Peak |x| over the new samples of a looping ring buffer, from `lastPos` (exclusive of nothing: the sample at lastPos is
    /// the first new one) up to `pos` (exclusive), handling the wrap by reading two parts (S§8.2 #2). Returns 0 if no new samples.</summary>
    public static float RingPeak(float[] ring, int lastPos, int pos)
    {
        if (ring == null || ring.Length == 0 || lastPos == pos) return 0f;
        float peak = 0f;
        int n = ring.Length;
        if (pos > lastPos) { for (int i = lastPos; i < pos; i++) { float a = Math.Abs(ring[i]); if (a > peak) peak = a; } }
        else
        {
            for (int i = lastPos; i < n; i++) { float a = Math.Abs(ring[i]); if (a > peak) peak = a; }
            for (int i = 0; i < pos; i++) { float a = Math.Abs(ring[i]); if (a > peak) peak = a; }
        }
        return peak;
    }

    // ------------------------------------------------------------------ cue selection (S§5.4)

    /// <summary>Uniform pick of an index in [0, n) that is not `last` (unless n == 1 or allowRepeat). `u` is a uniform 0..1 draw
    /// (callers pass their seeded RNG value so renders repeat). S§5.4: never the same clip twice in a row; ep1Exact = repeats allowed.</summary>
    public static int PickNoRepeat(int n, int last, double u, bool allowRepeat)
    {
        if (n <= 0) return -1;
        if (n == 1) return 0;
        if (u < 0) u = 0; if (u >= 1) u = 0.999999999;
        if (allowRepeat || last < 0 || last >= n) return (int)(u * n);
        int k = (int)(u * (n - 1));            // one of the n-1 others
        return k >= last ? k + 1 : k;
    }

    /// <summary>Linear map of a uniform 0..1 draw to [lo, hi] (S§5.4 jitter: pitch 0.97-1.03, gain -1..+1 dB).</summary>
    public static float Lerp(float lo, float hi, double u) { return (float)(lo + (hi - lo) * u); }

    // ------------------------------------------------------------------ footstep draw (S§5.4, S§5.5)

    /// <summary>S§5.4 pitch jitter range of a step: uniform 0.97-1.03.</summary>
    public const float StepPitchMin = 0.97f, StepPitchMax = 1.03f;
    /// <summary>S§5.4 gain jitter of a step: uniform +-1.0 dB.</summary>
    public const float StepGainJitterDb = 1f;
    /// <summary>S§5.5 night step gain: -10.4 dB vs evening (Ep 1 0.9 vs 0.272, KS§2.2; recordings -10.37 / -10.41 dB, R§1).</summary>
    public const float NightStepGainDb = -10.4f;

    /// <summary>One footstep draw: clip index, pitch, gain offset in dB.</summary>
    public struct StepDraw
    {
        public int index; public float pitch; public float gainOffsetDb;
    }

    /// <summary>S§5.4 draw of one step from three uniform 0..1 values (callers always take all three from their seeded RNG, in this order,
    /// so the stream does not depend on `ep1Exact` or on the set size): clip = uniform over the others of `n` clips (never `last`),
    /// pitch uniform 0.97-1.03, gain uniform +-1.0 dB. `ep1Exact` (key 8): repeats allowed, pitch 1, gain 0 (Ep 1, KS§2.1).</summary>
    public static StepDraw DrawStep(int n, int last, double uClip, double uPitch, double uGain, bool ep1Exact)
    {
        var d = new StepDraw();
        d.index = PickNoRepeat(n, last, uClip, ep1Exact);
        d.pitch = ep1Exact ? 1f : Lerp(StepPitchMin, StepPitchMax, uPitch);
        d.gainOffsetDb = ep1Exact ? 0f : Lerp(-StepGainJitterDb, StepGainJitterDb, uGain);
        return d;
    }

    /// <summary>S§5.5 level of a step in dB: calibrated base level + profile `stepGainDb` (evening 0, night -10.4) + the jitter offset.</summary>
    public static float StepLevelDb(float baseDb, float profileGainDb, float jitterDb) { return baseDb + profileGainDb + jitterDb; }

    // ------------------------------------------------------------------ step crossings of the bob phase (S§5.1)

    /// <summary>S§5.1: the step phase inside one vertical bob cycle: 0.75 = the trough of the vertical bounce (y = -A).</summary>
    public const float StepPhase = 0.75f;

    /// <summary>Adds to `steps` every crossing k + stepPhase (k integer) with before &lt; k + stepPhase &lt;= after, where `after` is the
    /// UNWRAPPED phase (after + 2 if the 0..2 phase wrapped). Each entry is the crossing phase wrapped to [0, 2); its foot is
    /// floor(crossing) (0 = first half of the 0..2 cycle, 1 = second half). Returns the number added.</summary>
    public static int StepCrossings(float before, float afterUnwrapped, float stepPhase, List<float> steps)
    {
        if (afterUnwrapped <= before) return 0;
        int added = 0;
        double k = Math.Ceiling(before - stepPhase);
        if (k + stepPhase <= before) k += 1;
        for (; k + stepPhase <= afterUnwrapped + 1e-7; k += 1)
        {
            double c = k + stepPhase;
            double w = c - Math.Floor(c / 2.0) * 2.0;
            if (steps != null) steps.Add((float)w);
            added++;
            if (added > 64) break;               // guard against absurd dt
        }
        return added;
    }

    /// <summary>Unwraps a 0..2 phase: if after &lt; before the phase wrapped once, so add 2.</summary>
    public static float Unwrap(float before, float after) { return after < before ? after + 2f : after; }
}
