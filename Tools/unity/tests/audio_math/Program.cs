// Standalone unit tests of the pure audio maths (Assets/FtfAudio/Runtime/FtfAudioMath.cs), no Unity needed.
// Each Check prints "CHECK name: PASS|FAIL actual". Exit code 0 = all pass. Values cited to the spec (S§n).
using System;
using System.Collections.Generic;
using System.Globalization;

static class Program
{
    static int fails, checks;
    static void Check(string name, bool pass, string actual)
    {
        checks++; if (!pass) fails++;
        Console.WriteLine("CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + actual);
    }
    static string F(double v) { return v.ToString("0.######", CultureInfo.InvariantCulture); }
    static bool Near(double a, double b, double tol) { return Math.Abs(a - b) <= tol; }

    static int Main()
    {
        // dB <-> linear (S§2.2 -80 dB floor)
        Check("DbToLin(0)=1", Near(FtfAudioMath.DbToLin(0f), 1.0, 1e-6), F(FtfAudioMath.DbToLin(0f)));
        Check("DbToLin(-6.0206)=0.5", Near(FtfAudioMath.DbToLin(-6.0206f), 0.5, 1e-4), F(FtfAudioMath.DbToLin(-6.0206f)));
        Check("DbToLin(-80)=0 (silent floor)", FtfAudioMath.DbToLin(-80f) == 0f, F(FtfAudioMath.DbToLin(-80f)));
        Check("LinToDb(0)=-80", FtfAudioMath.LinToDb(0f) == -80f, F(FtfAudioMath.LinToDb(0f)));
        Check("LinToDb(0.1)=-20", Near(FtfAudioMath.LinToDb(0.1f), -20.0, 1e-4), F(FtfAudioMath.LinToDb(0.1f)));
        bool round = true; for (float db = -79f; db <= 6f; db += 0.5f) round &= Near(FtfAudioMath.LinToDb(FtfAudioMath.DbToLin(db)), db, 1e-3);
        Check("dB round trip -79..+6", round, round ? "ok" : "mismatch");

        // ramps (S§4.2: 0.75 s linear in dB; fade-in from -40 dB)
        Check("RampDb start", FtfAudioMath.RampDb(-12f, 0f, 0.75f, 0f) == -12f, "");
        Check("RampDb half", Near(FtfAudioMath.RampDb(-12f, 0f, 0.75f, 0.375f), -6.0, 1e-5), F(FtfAudioMath.RampDb(-12f, 0f, 0.75f, 0.375f)));
        Check("RampDb end + clamp", FtfAudioMath.RampDb(-12f, 0f, 0.75f, 2f) == 0f, "");
        Check("RampDb zero length = target", FtfAudioMath.RampDb(-12f, 3f, 0f, 0f) == 3f, "");
        Check("FadeInGain before start = 0", FtfAudioMath.FadeInGain(2f, -0.1f) == 0f, "");
        Check("FadeInGain t=0 = -40 dB", Near(FtfAudioMath.FadeInGain(2f, 0f), 0.01, 1e-6), F(FtfAudioMath.FadeInGain(2f, 0f)));
        Check("FadeInGain mid = -20 dB", Near(FtfAudioMath.FadeInGain(2f, 1f), 0.1, 1e-6), F(FtfAudioMath.FadeInGain(2f, 1f)));
        Check("FadeInGain end = 1", FtfAudioMath.FadeInGain(2f, 2f) == 1f, "");
        Check("MoveTowards up", FtfAudioMath.MoveTowards(0f, 1f, 0.25f) == 0.25f, "");
        Check("MoveTowards snap", FtfAudioMath.MoveTowards(0.9f, 1f, 0.25f) == 1f, "");
        Check("MoveTowards down", Near(FtfAudioMath.MoveTowards(1f, 0f, 0.3f), 0.7, 1e-6), "");

        // microphone law (S§8.1)
        Check("PeakToDbfs(1)=0", FtfAudioMath.PeakToDbfs(1f) == 0f, "");
        Check("PeakToDbfs(0)=-inf", float.IsNegativeInfinity(FtfAudioMath.PeakToDbfs(0f)), "");
        Check("GameDb = 2 x dBFS", FtfAudioMath.GameDb(-10f) == -20f, "");
        Check("trigger strictly above -10 dBFS", !FtfAudioMath.MicTriggers(-10f) && FtfAudioMath.MicTriggers(-9.99f), "");
        Check("trigger with +3 dB sensitivity offset", FtfAudioMath.MicTriggers(-12f, 3f) && !FtfAudioMath.MicTriggers(-13f, 3f), "");
        Check("MeterTarget(-35)=0", FtfAudioMath.MeterTarget(-35f) == 0f, "");
        Check("MeterTarget(-17.5)=0.5", Near(FtfAudioMath.MeterTarget(-17.5f), 0.5, 1e-6), "");
        Check("MeterTarget(+6) clamped 1", FtfAudioMath.MeterTarget(6f) == 1f, "");
        Check("MeterTarget(-60) clamped 0", FtfAudioMath.MeterTarget(-60f) == 0f, "");
        Check("MeterTarget(-inf)=0", FtfAudioMath.MeterTarget(float.NegativeInfinity) == 0f, "");
        float m = 0f; int frames = 0; while (m < 1f && frames < 1000) { m = FtfAudioMath.MeterStep(m, 0f, 0.02f); frames++; }
        Check("meter 0->1 at 1.5/s takes 0.667 s (34 frames of 20 ms)", frames == 34, frames + " frames");
        Check("MeterStep stays in [0,1]", FtfAudioMath.MeterStep(0f, -80f, 1f) == 0f && FtfAudioMath.MeterStep(1f, 10f, 1f) == 1f, "");

        // ring buffer peak with wrap (S§8.2 #2)
        var ring = new float[10]; ring[8] = -0.7f; ring[1] = 0.4f; ring[5] = 0.9f;
        Check("RingPeak no new samples", FtfAudioMath.RingPeak(ring, 3, 3) == 0f, "");
        Check("RingPeak plain 2..6", FtfAudioMath.RingPeak(ring, 2, 6) == 0.9f, "");
        Check("RingPeak plain end exclusive", FtfAudioMath.RingPeak(ring, 2, 5) == 0f, "");
        Check("RingPeak wrap 7..3", FtfAudioMath.RingPeak(ring, 7, 3) == 0.7f, F(FtfAudioMath.RingPeak(ring, 7, 3)));
        Check("RingPeak wrap 9..2", FtfAudioMath.RingPeak(ring, 9, 2) == 0.4f, F(FtfAudioMath.RingPeak(ring, 9, 2)));

        // no-repeat pick (S§5.4)
        bool noRep = true, inRange = true; var hist = new int[8]; int last = -1; var rng = new Random(7);
        for (int i = 0; i < 80000; i++)
        {
            int k = FtfAudioMath.PickNoRepeat(8, last, rng.NextDouble(), false);
            inRange &= k >= 0 && k < 8; noRep &= k != last; hist[k]++; last = k;
        }
        Check("PickNoRepeat never repeats (80000 picks of 8)", noRep, "");
        Check("PickNoRepeat in range", inRange, "");
        int mn = int.MaxValue, mx = 0; foreach (var h in hist) { mn = Math.Min(mn, h); mx = Math.Max(mx, h); }
        Check("PickNoRepeat uniform (each 10000 +- 3%)", mn > 9700 && mx < 10300, mn + ".." + mx);
        Check("PickNoRepeat n=1 -> 0", FtfAudioMath.PickNoRepeat(1, 0, 0.5, false) == 0, "");
        Check("PickNoRepeat n=0 -> -1", FtfAudioMath.PickNoRepeat(0, -1, 0.5, false) == -1, "");
        Check("PickNoRepeat u=1 clamps", FtfAudioMath.PickNoRepeat(4, -1, 1.0, true) == 3, "");
        Check("PickNoRepeat allowRepeat can repeat", FtfAudioMath.PickNoRepeat(4, 2, 0.6, true) == 2, "");
        Check("Lerp pitch jitter 0.97..1.03", Near(FtfAudioMath.Lerp(0.97f, 1.03f, 0.5), 1.0, 1e-6), "");

        // step crossings (S§5.1: steps at phase 0.75 and 1.75 of the 0..2 cycle)
        var s = new List<float>();
        Check("no crossing 0.0->0.7", FtfAudioMath.StepCrossings(0f, 0.7f, FtfAudioMath.StepPhase, s) == 0, "");
        s.Clear(); int c1 = FtfAudioMath.StepCrossings(0.7f, 0.8f, 0.75f, s);
        Check("crossing 0.7->0.8 at 0.75", c1 == 1 && Near(s[0], 0.75, 1e-6), c1 + "");
        s.Clear(); int c2 = FtfAudioMath.StepCrossings(0.75f, 0.8f, 0.75f, s);
        Check("start exactly on 0.75 is not counted again", c2 == 0, c2 + "");
        s.Clear(); int c3 = FtfAudioMath.StepCrossings(0.7f, 0.75f, 0.75f, s);
        Check("end exactly on 0.75 counts", c3 == 1, c3 + "");
        s.Clear(); float after = FtfAudioMath.Unwrap(1.9f, 0.8f);
        int c4 = FtfAudioMath.StepCrossings(1.9f, after, 0.75f, s);
        Check("Unwrap 1.9->0.8 = 2.8", Near(after, 2.8, 1e-6), F(after));
        Check("wrap crossing gives 0.75 (foot 0)", c4 == 1 && Near(s[0], 0.75, 1e-6), c4 + " " + (s.Count > 0 ? F(s[0]) : ""));
        s.Clear(); int c5 = FtfAudioMath.StepCrossings(1.7f, 1.8f, 0.75f, s);
        Check("crossing 1.75 (foot 1)", c5 == 1 && Near(s[0], 1.75, 1e-6), "");
        s.Clear(); int c6 = FtfAudioMath.StepCrossings(0.5f, 2.5f, 0.75f, s);
        Check("big dt 0.5->2.5 gives two steps", c6 == 2 && Near(s[0], 0.75, 1e-6) && Near(s[1], 1.75, 1e-6), c6 + "");
        Check("non-advancing phase gives none", FtfAudioMath.StepCrossings(1f, 1f, 0.75f, null) == 0, "");
        // 1.38 Hz bob at 50 fps for 10 s: one step per half cycle -> 2 x 1.38 x 10 = 27.6 steps
        float ph = 0f; int steps = 0; float dt = 0.02f, f = 1.38f;
        for (int i = 0; i < 500; i++) { float nb = ph + 2f * f * dt; steps += FtfAudioMath.StepCrossings(ph, nb, 0.75f, null); ph = nb >= 2f ? nb - 2f : nb; }
        Check("10 s at 1.38 Hz -> 27-28 steps", steps == 27 || steps == 28, steps + "");

        Console.WriteLine("SUMMARY " + (checks - fails) + "/" + checks + (fails == 0 ? " PASS" : " FAIL"));
        return fails == 0 ? 0 : 1;
    }
}
