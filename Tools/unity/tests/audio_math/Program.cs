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


        // ---- AM1 ambience maths (S§4.2, S§4.4, S§10.2)
        var r = new FtfAudioMath.DbRamp(-7.1f);
        Check("DbRamp starts at its snap level", Near(r.Db, -7.1, 1e-6) && !r.Running, F(r.Db));
        r.RetargetFromCurrent(-19.1f, 0.75f);
        Check("DbRamp retarget starts running at the current level", r.Running && Near(r.Db, -7.1, 1e-6), F(r.Db));
        r.Step(0.375f);
        Check("DbRamp half way = -13.1 dB (linear in dB)", Near(r.Db, -13.1, 1e-4), F(r.Db));
        r.RetargetFromCurrent(-7.1f, 0.75f);      // zone left again during the ramp: continue from the CURRENT level, not from -19.1
        Check("DbRamp re-aim during a ramp starts from the current level", Near(r.Db, -13.1, 1e-4) && Near(r.Target, -7.1, 1e-6), F(r.Db));
        r.Step(0.375f);
        Check("DbRamp re-aimed half way = -10.1 dB", Near(r.Db, -10.1, 1e-4), F(r.Db));
        r.Step(1f);
        Check("DbRamp ends exactly on the target", r.Db == -7.1f && !r.Running, F(r.Db));
        r.RetargetFromCurrent(-7.1f, 0.75f);
        Check("DbRamp re-aim at the same target is a no-op", !r.Running, "");
        // AM4 (Lead AM3 condition 6): T1 / T2 levels follow the option AND the state every frame; keys 9 / 0 at any moment bring the beds back to 0 dB
        {
            const float fdt = 0.02f;
            var tf = new FtfAudioMath.OptionRamp();
            for (int i = 0; i < 60; i++) tf.Tick(true, true, -18f, 1f, fdt);              // T1 on, title card showing 1.2 s: at -18
            Check("T1 title fade: card shown with T1 on -> -18 dB after 1 s", tf.Db == -18f, F(tf.Db));
            int n = 0; while (tf.Db != 0f && n < 500) { tf.Tick(false, true, -18f, 1f, fdt); n++; }   // key 9 while the card still shows
            Check("T1 turned off while the title card shows -> back to 0 dB in 1 s", tf.Db == 0f && n >= 49 && n <= 51, n + " frames, " + F(tf.Db));
            for (int i = 0; i < 10; i++) tf.Tick(true, true, -18f, 1f, fdt);              // key 9 again mid-card: fades down from 0
            for (int i = 0; i < 25; i++) tf.Tick(false, true, -18f, 1f, fdt);             // off again: ramps back from -3.6 dB (1 s ramp, half way at 0.5 s)
            Check("T1 toggled on then off mid-card: ramping back, half way at 0.5 s", Near(tf.Db, -1.8, 1e-3), F(tf.Db));
            for (int i = 0; i < 26; i++) tf.Tick(false, true, -18f, 1f, fdt);
            Check("T1 toggled on then off mid-card ends at 0 dB", tf.Db == 0f, F(tf.Db));
            for (int i = 0; i < 100; i++) tf.Tick(false, true, -18f, 1f, fdt);
            Check("T1 off: the card showing does not move the beds", tf.Db == 0f, F(tf.Db));
            var du = new FtfAudioMath.OptionRamp();
            for (int i = 0; i < 60; i++) du.Tick(true, true, -12f, 1f, fdt);              // T2 on, switch fading out / holding
            Check("T2 duck: switch running with T2 on -> -12 dB", du.Db == -12f, F(du.Db));
            n = 0; while (du.Db != 0f && n < 500) { du.Tick(false, true, -12f, 1f, fdt); n++; }      // key 0 during the hold
            Check("T2 turned off during the hold -> back to 0 dB in 1 s (was stuck at -12 before AM4)", du.Db == 0f && n >= 49 && n <= 51, n + " frames, " + F(du.Db));
            var d2 = new FtfAudioMath.OptionRamp();
            for (int i = 0; i < 30; i++) d2.Tick(true, true, -12f, 1f, fdt);              // T2 on, half way down
            for (int i = 0; i < 100; i++) d2.Tick(true, false, -12f, 1f, fdt);            // the fade-in phase: state off, back to 0
            Check("T2 on: duck released when the switch fades in", d2.Db == 0f, F(d2.Db));
            Check("OptionRamp.TargetDb truth table", FtfAudioMath.OptionRamp.TargetDb(true, true, -12f) == -12f && FtfAudioMath.OptionRamp.TargetDb(false, true, -12f) == 0f
                  && FtfAudioMath.OptionRamp.TargetDb(true, false, -12f) == 0f && FtfAudioMath.OptionRamp.TargetDb(false, false, -12f) == 0f, "");
        }
        // A106 / H13: a fresh FtfUiAudio starts from these defaults: T1 on (message sound + title-card bed fade), T2 duck 0 dB (off)
        Check("UI option defaults: T1 on (message sound, title-card fade), T2 0 dB", FtfAudioMath.DefaultT1MessageSound && FtfAudioMath.DefaultT1TitleCardFade && FtfAudioMath.DefaultT2DuckDb == 0f, "");
        {
            // with the defaults, T1 on: a title card fades the beds to -18 dB in 1 s and key 9 (T1 off) always returns them to 0 dB
            var td = new FtfAudioMath.OptionRamp();
            for (int i = 0; i < 60; i++) td.Tick(FtfAudioMath.DefaultT1TitleCardFade, true, -18f, 1f, 0.02f);
            Check("default T1: the title card fades the beds to -18 dB", td.Db == -18f, F(td.Db));
        }
        var r2 = new FtfAudioMath.DbRamp(0f); r2.RetargetFromCurrent(-12f, 0.75f);
        float tsum = 0; int steps2 = 0; while (r2.Running && steps2 < 100) { r2.Step(0.02f); tsum += 0.02f; steps2++; }
        Check("DbRamp -12 dB at 50 fps takes 0.75 s (38 frames)", steps2 >= 37 && steps2 <= 38 && r2.Db == -12f, steps2 + " frames, " + F(r2.Db));
        Check("QuietOffsets -12 / -14", FtfAudioMath.QuietOffsetEveningDb == -12f && FtfAudioMath.QuietOffsetNightDb == -14f, "");
        Check("BedGainLin before start = 0", FtfAudioMath.BedGainLin(-7.1f, 3f, -0.5f) == 0f, "");
        Check("BedGainLin at t=0 is level - 40 dB", Near(FtfAudioMath.LinToDb(FtfAudioMath.BedGainLin(-7.1f, 3f, 0f)), -47.1, 1e-3), F(FtfAudioMath.LinToDb(FtfAudioMath.BedGainLin(-7.1f, 3f, 0f))));
        Check("BedGainLin mid fade = level - 20 dB", Near(FtfAudioMath.LinToDb(FtfAudioMath.BedGainLin(-7.1f, 3f, 1.5f)), -27.1, 1e-3), "");
        Check("BedGainLin after fade = level", Near(FtfAudioMath.LinToDb(FtfAudioMath.BedGainLin(-7.1f, 3f, 5f)), -7.1, 1e-3), "");
        Check("AlarmGain t=0 is silent", FtfAudioMath.AlarmGain(1f, 15f, 0f) == 0f, "");
        Check("AlarmGain is linear in AMPLITUDE (7.5 s = half)", Near(FtfAudioMath.AlarmGain(1f, 15f, 7.5f), 0.5, 1e-6), F(FtfAudioMath.AlarmGain(1f, 15f, 7.5f)));
        Check("AlarmGain 0.75 target at 15 s (Ep 1 0.005 x 150)", Near(FtfAudioMath.AlarmGain(0.75f, 15f, 15f), 0.75, 1e-6) && Near(FtfAudioMath.AlarmGain(0.75f, 15f, 30f), 0.75, 1e-6), "");
        Check("CarWaitSeconds 10..60", FtfAudioMath.CarWaitSeconds(0.0) == 10f && Near(FtfAudioMath.CarWaitSeconds(0.5), 35.0, 1e-5) && Near(FtfAudioMath.CarWaitSeconds(1.0), 60.0, 1e-4), "");
        Check("CarSpeed 4..15", FtfAudioMath.CarSpeed(0.0) == 4f && Near(FtfAudioMath.CarSpeed(1.0), 15.0, 1e-4), "");
        Check("CarTravelSeconds 140 m at 14 m/s = 10 s", Near(FtfAudioMath.CarTravelSeconds(140f, 14f), 10.0, 1e-6), "");
        // the car schedule is a pure function of the seed: two System.Random with one seed give the same waits, speeds and directions
        var ra = new Random(4401); var rb = new Random(4401); bool same = true; double total = 0; int cars = 0;
        for (int i = 0; i < 20; i++)
        {
            float wa = FtfAudioMath.CarWaitSeconds(ra.NextDouble()), wb = FtfAudioMath.CarWaitSeconds(rb.NextDouble());
            float sa = FtfAudioMath.CarSpeed(ra.NextDouble()), sb = FtfAudioMath.CarSpeed(rb.NextDouble());
            bool da = ra.NextDouble() < 0.5, db = rb.NextDouble() < 0.5;
            same &= wa == wb && sa == sb && da == db; total += wa; cars++;
        }
        Check("car schedule repeats for one seed", same, "");
        Check("20 waits average between 10 and 60 s (S§4.4 ~35 s per spawner)", total / cars > 20 && total / cars < 50, F(total / cars));
        Check("JumpExceeds 0.5 m threshold", !FtfAudioMath.JumpExceeds(0.3f, 0.3f, 0f, 0.5f) && FtfAudioMath.JumpExceeds(0.5f, 0.5f, 0f, 0.5f) && !FtfAudioMath.JumpExceeds(0.01f, 0f, 0.02f, FtfAudioMath.TeleportMeters), "");
        Check("JumpExceeds rig swap (4 m)", FtfAudioMath.JumpExceeds(4f, 0f, 0f, FtfAudioMath.TeleportMeters), "");
        string why;
        Check("RenderGuards: good run passes", FtfAudioMath.RenderGuardsPass(60.00, 60.02, 0.0200, 3000, 5, out why) && why == "", why);
        Check("RenderGuards: frames vs dsp 0.06 s fails", !FtfAudioMath.RenderGuardsPass(60.00, 60.06, 0.0200, 3000, 5, out why) && why.Contains("frames-dsp"), why);
        Check("RenderGuards: mean dt 0.0215 fails", !FtfAudioMath.RenderGuardsPass(60.0, 60.0, 0.0215, 3000, 5, out why) && why.Contains("mean dt"), why);
        Check("RenderGuards: mean dt 0.0190 fails", !FtfAudioMath.RenderGuardsPass(60.0, 60.0, 0.0190, 3000, 5, out why), why);
        Check("RenderGuards: 1.1 % slow frames fails", !FtfAudioMath.RenderGuardsPass(60.0, 60.0, 0.0200, 3000, 33, out why) && why.Contains("slow-frame"), why);
        Check("RenderGuards: exactly 1 % slow passes", FtfAudioMath.RenderGuardsPass(60.0, 60.0, 0.0200, 3000, 30, out why), why);
        Check("RenderGuards: no frames fails", !FtfAudioMath.RenderGuardsPass(0.0, 0.0, 0.0, 0, 0, out why), why);

        // ---- footstep draw (S§5.4, S§5.5; AM2)
        {
            var rs = new Random(7); int lastS = -1; bool noRepS = true, pitchOk = true, gainOk = true, inRng = true; var seen = new HashSet<int>();
            float pMin = 9, pMax = 0, gMin = 9, gMax = -9;
            for (int i = 0; i < 20000; i++)
            {
                var d = FtfAudioMath.DrawStep(8, lastS, rs.NextDouble(), rs.NextDouble(), rs.NextDouble(), false);
                noRepS &= d.index != lastS; inRng &= d.index >= 0 && d.index < 8; seen.Add(d.index);
                pitchOk &= d.pitch >= 0.97f && d.pitch <= 1.03f; gainOk &= d.gainOffsetDb >= -1f && d.gainOffsetDb <= 1f;
                pMin = Math.Min(pMin, d.pitch); pMax = Math.Max(pMax, d.pitch); gMin = Math.Min(gMin, d.gainOffsetDb); gMax = Math.Max(gMax, d.gainOffsetDb);
                lastS = d.index;
            }
            Check("DrawStep: never the last clip (20000 draws of 8)", noRepS && inRng, "");
            Check("DrawStep: every clip is used", seen.Count == 8, seen.Count.ToString());
            Check("DrawStep: pitch within 0.97-1.03, gain within +-1 dB, ranges are used", pitchOk && gainOk && pMin < 0.971f && pMax > 1.029f && gMin < -0.99f && gMax > 0.99f, F(pMin) + ".." + F(pMax) + " " + F(gMin) + ".." + F(gMax));
            var e1 = FtfAudioMath.DrawStep(8, 3, 0.37, 0.9, 0.1, true);
            Check("DrawStep ep1Exact: pitch 1, gain 0", e1.pitch == 1f && e1.gainOffsetDb == 0f, F(e1.pitch) + " " + F(e1.gainOffsetDb));
            int rep = 0; var rx = new Random(11); int l2 = -1;
            for (int i = 0; i < 5000; i++) { var d = FtfAudioMath.DrawStep(5, l2, rx.NextDouble(), 0.5, 0.5, true); if (d.index == l2) rep++; l2 = d.index; }
            Check("DrawStep ep1Exact: repeats occur (Ep 1 Random.Range, about 1 in 5)", rep > 700 && rep < 1300, rep.ToString());
            var ra2 = new Random(99); var rb2 = new Random(99); bool same2 = true; int la = -1, lb = -1;
            for (int i = 0; i < 200; i++)
            {
                var a = FtfAudioMath.DrawStep(8, la, ra2.NextDouble(), ra2.NextDouble(), ra2.NextDouble(), false);
                var b = FtfAudioMath.DrawStep(8, lb, rb2.NextDouble(), rb2.NextDouble(), rb2.NextDouble(), false);
                same2 &= a.index == b.index && a.pitch == b.pitch && a.gainOffsetDb == b.gainOffsetDb; la = a.index; lb = b.index;
            }
            Check("DrawStep: one seed gives one sequence (renders repeat)", same2, "");
            Check("DrawStep: u = 1.0 stays in range", FtfAudioMath.DrawStep(8, 7, 1.0, 1.0, 1.0, false).index >= 0 && FtfAudioMath.DrawStep(8, 7, 1.0, 1.0, 1.0, false).index < 8, "");
            Check("StepLevelDb adds base + profile + jitter; night is -10.4 dB below evening", Near(FtfAudioMath.StepLevelDb(-12f, FtfAudioMath.NightStepGainDb, 0.5f) - FtfAudioMath.StepLevelDb(-12f, 0f, 0.5f), -10.4, 1e-5), "");
        }

        Console.WriteLine("SUMMARY " + (checks - fails) + "/" + checks + (fails == 0 ? " PASS" : " FAIL"));
        return fails == 0 ? 0 : 1;
    }
}
