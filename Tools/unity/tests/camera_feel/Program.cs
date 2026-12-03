// Standalone unit tests of the pure camera-feel maths (Assets/FtfLook/Runtime/Camera/FtfCameraMath.cs), no Unity needed.
// Each Check prints "CHECK name: PASS|FAIL actual". Exit code 0 = all pass.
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
    static string F(double v, string f = "0.####") { return v.ToString(f, CultureInfo.InvariantCulture); }
    static bool Within(double v, double target, double rel) { return Math.Abs(v - target) <= Math.Abs(target) * rel; }

    // mean frequency from upward zero crossings (linear interpolation)
    static double Freq(List<double> s, double dt)
    {
        var c = new List<double>();
        for (int i = 1; i < s.Count; i++) if (s[i - 1] < 0 && s[i] >= 0) c.Add((i - 1 + (0 - s[i - 1]) / (s[i] - s[i - 1])) * dt);
        return c.Count < 3 ? 0 : (c.Count - 1) / (c[c.Count - 1] - c[0]);
    }
    static double Peak(List<double> s) { double m = 0; foreach (var v in s) m = Math.Max(m, Math.Abs(v)); return m; }
    // least-squares sine fit at frequency f (amplitude of the f component), robust against sampling of the peak
    static double FitAmp(List<double> s, double dt, double f)
    {
        double a = 0, b = 0; int n = s.Count;
        for (int i = 0; i < n; i++) { double w = 2 * Math.PI * f * i * dt; a += s[i] * Math.Sin(w); b += s[i] * Math.Cos(w); }
        return 2.0 * Math.Sqrt(a * a + b * b) / n;
    }

    class Rec { public List<double> x = new List<double>(), y = new List<double>(), r = new List<double>(); }

    // simulate seconds at constant speed with the same code the component runs; record after skip seconds
    static Rec Sim(FtfBobConfig cfg, float speed, float frameDt, float seconds, float skip, FtfStepMode mode)
    {
        var st = new FtfBobState(); var stepper = new FtfFixedStepper(); var rec = new Rec();
        FtfBobSample sample = FtfBobSample.Zero;
        int frames = (int)Math.Round(seconds / frameDt), skipN = (int)Math.Round(skip / frameDt);
        for (int i = 0; i < frames; i++)
        {
            if (mode == FtfStepMode.FixedStep50Hz)
            {
                int n = stepper.Consume(frameDt);
                for (int k = 0; k < n; k++) st.Step(cfg, speed, FtfFixedStepper.Step);
                if (n > 0) sample = st.Sample(cfg);
            }
            else { st.Step(cfg, speed, frameDt); sample = st.Sample(cfg); }
            if (i >= skipN) { rec.x.Add(sample.x); rec.y.Add(sample.y); rec.r.Add(sample.rollDeg); }
        }
        return rec;
    }

    static int Main()
    {
        var cfg = FtfBobConfig.Default;
        Console.WriteLine("stride length (1.5 m/s / 1.38 Hz) = " + F(FtfHeadBobMath.StrideLength, "0.0000") + " m; VerticalHz(1.5)=" + F(FtfHeadBobMath.VerticalHz(1.5f)) + " VerticalHz(2.0)=" + F(FtfHeadBobMath.VerticalHz(2f)) + " (linear stride law would give " + F(1.38 * 2 / 1.5) + ")");

        // ---- walking 1.5 m/s, 10 s of 50 Hz steps (after a 1 s ease-in), measured by zero crossings + fitted amplitude
        var w = Sim(cfg, 1.5f, 0.02f, 11f, 1f, FtfStepMode.FixedStep50Hz);
        double fy = Freq(w.y, 0.02), fx = Freq(w.x, 0.02), fr = Freq(w.r, 0.02);
        Check("walk 1.5 m/s: vertical freq 1.38 Hz +-2%", Within(fy, 1.38, 0.02), F(fy) + " Hz");
        Check("walk: vertical peak 3.6 cm +-2%", Within(Peak(w.y), 0.036, 0.02), F(Peak(w.y) * 100) + " cm (fit " + F(FitAmp(w.y, 0.02, fy) * 100) + ")");
        Check("walk: lateral freq 0.69 Hz +-2%", Within(fx, 0.69, 0.02), F(fx) + " Hz");
        Check("walk: lateral peak 5 cm +-2%", Within(Peak(w.x), 0.05, 0.02), F(Peak(w.x) * 100) + " cm (fit " + F(FitAmp(w.x, 0.02, fx) * 100) + ")");
        Check("walk: roll freq 0.69 Hz +-2%", Within(fr, 0.69, 0.02), F(fr) + " Hz");
        Check("walk: roll peak 0.25 deg +-2%", Within(Peak(w.r), 0.25, 0.02), F(Peak(w.r)) + " deg");
        Check("walk: lateral = half the vertical frequency", Within(fx * 2, fy, 0.01), F(fx * 2) + " vs " + F(fy));

        var nc = cfg; nc.lateralAmp = 0.03f;
        var n = Sim(nc, 1.5f, 0.02f, 11f, 1f, FtfStepMode.FixedStep50Hz);
        Check("night: lateral peak 3 cm +-2%, vertical still 3.6 cm", Within(Peak(n.x), 0.03, 0.02) && Within(Peak(n.y), 0.036, 0.02), F(Peak(n.x) * 100) + " / " + F(Peak(n.y) * 100) + " cm");

        // ---- sprint 2 m/s
        var s = Sim(cfg, 2f, 0.02f, 11f, 1f, FtfStepMode.FixedStep50Hz);
        double sy = Freq(s.y, 0.02), sx = Freq(s.x, 0.02);
        Check("sprint 2 m/s: vertical freq 1.67 Hz +-2%", Within(sy, 1.67, 0.02), F(sy) + " Hz");
        Check("sprint: lateral freq 0.83 Hz +-2% (law gives 0.835, report rounds to 0.83)", Within(sx, 0.83, 0.02), F(sx) + " Hz");
        Check("sprint: amplitudes unchanged (3.6 / 5 cm / 0.25 deg)", Within(Peak(s.y), 0.036, 0.02) && Within(Peak(s.x), 0.05, 0.02) && Within(Peak(s.r), 0.25, 0.02), F(Peak(s.y) * 100) + "/" + F(Peak(s.x) * 100) + "/" + F(Peak(s.r)));

        // ---- step modes
        var e = Sim(cfg, 1.5f, 1f / 60f, 11f, 1f, FtfStepMode.EveryFrame);
        Check("EveryFrame 60 fps: 1.38 Hz / 3.6 cm", Within(Freq(e.y, 1.0 / 60), 1.38, 0.02) && Within(Peak(e.y), 0.036, 0.02), F(Freq(e.y, 1.0 / 60)) + " Hz " + F(Peak(e.y) * 100) + " cm");
        var f144 = Sim(cfg, 1.5f, 1f / 144f, 11f, 1f, FtfStepMode.FixedStep50Hz);
        Check("FixedStep50Hz with 144 fps frames: 1.38 Hz (stepper decouples from frame rate)", Within(Freq(f144.y, 1.0 / 144), 1.38, 0.02), F(Freq(f144.y, 1.0 / 144)) + " Hz");
        // offset only changes every 20 ms in fixed mode: at 144 fps the number of distinct y values over 1 s is about 50
        var distinct = new HashSet<double>(); for (int i = 0; i < 144; i++) distinct.Add(f144.y[i + 288]);
        Check("FixedStep50Hz at 144 fps: offset changes about 50 times per second", distinct.Count >= 48 && distinct.Count <= 52, distinct.Count + " distinct values / s");
        var st0 = new FtfFixedStepper(); int total = 0; for (int i = 0; i < 1000; i++) total += st0.Consume(1f / 144f);
        Check("stepper: 1000 frames of 1/144 s = 6.944 s -> 347 steps (+-1)", Math.Abs(total - 347) <= 1, total + " steps");
        var st1 = new FtfFixedStepper();
        Check("stepper: a 1 s hitch is capped at 8 steps", st1.Consume(1f) == FtfFixedStepper.MaxStepsPerFrame, "capped");

        // ---- standing still
        var still = Sim(cfg, 0f, 0.02f, 5f, 0f, FtfStepMode.FixedStep50Hz);
        double ms = Math.Max(Peak(still.x), Math.Max(Peak(still.y), Peak(still.r)));
        Check("standing from rest: offset exactly 0 for 5 s", ms == 0.0, ms.ToString("R"));
        {
            var stt = new FtfBobState(); for (int i = 0; i < 100; i++) stt.Step(cfg, 1.5f, 0.02f);
            var before = stt.Sample(cfg); int zeroAt = -1; bool stay = true; bool first = false;
            for (int i = 0; i < 150; i++)
            {
                stt.Step(cfg, 0f, 0.02f); var sm = stt.Sample(cfg);
                bool z = sm.x == 0f && sm.y == 0f && sm.rollDeg == 0f;
                if (i == 0) first = !z;
                if (z && zeroAt < 0) zeroAt = i; if (zeroAt >= 0 && !z) stay = false;
            }
            Check("stop: still non-zero on the first step after stopping (eases)", first, "ok");
            Check("stop: exactly 0 after 0.26 s (easeTime 0.25 s) and stays 0", zeroAt >= 0 && (zeroAt + 1) * 0.02 <= 0.3 && stay, "zero after " + F((zeroAt + 1) * 0.02) + " s");
            Check("pure function: weight 0 returns exactly zero at any phase", FtfHeadBobMath.Evaluate(0.37f, cfg, 0f).y == 0f && FtfHeadBobMath.Evaluate(1.2f, cfg, 0f).x == 0f, "ok");
        }
        // frequency law anchors and continuity
        bool mono = true; float prev = 0; for (float v = 0.1f; v <= 3f; v += 0.1f) { float h = FtfHeadBobMath.VerticalHz(v); if (h < prev - 1e-6f) mono = false; prev = h; }
        Check("frequency law is monotonic and continuous at 1.5 / 2.0 m/s", mono && Math.Abs(FtfHeadBobMath.VerticalHz(1.5001f) - 1.38f) < 0.001f && Math.Abs(FtfHeadBobMath.VerticalHz(1.9999f) - 1.67f) < 0.001f, "ok");

        // ---- FOV kick
        {
            var k = new FtfFovKickState(); int steps = 0; double t = 0; double at074 = 0, at076 = 0;
            for (int i = 1; i <= 38; i++) { k.Step(true, 0.75f, 0.02f); double fov = 60 + k.Offset(5f); if (i == 37) at074 = fov; if (i == 38) at076 = fov; steps = i; t = i * 0.02; }
            Check("kick: 60 -> 65 reached by 0.76 s (0.74 s: 64.997)", at074 < 65 && at074 > 64.9 && Math.Abs(at076 - 65) < 1e-6, F(at074, "0.0000") + " / " + F(at076, "0.0000"));
            var k2 = new FtfFovKickState(); k2.Step(true, 0.75f, 0.02f * 10); double a02 = k2.Offset(5f); double lin = 5.0 * (0.2 / 0.75);
            Check("kick: smoothstep ease (0.2 s: below the linear 1.333)", a02 < lin - 0.2, F(a02) + " vs linear " + F(lin));
            for (int i = 1; i <= 38; i++) k.Step(false, 0.75f, 0.02f);
            Check("kick: back to 60 in 0.75 s", Math.Abs(k.Offset(5f)) < 1e-6, F(k.Offset(5f)));
            var k3 = new FtfFovKickState(); for (int i = 0; i < 20; i++) k3.Step(true, 0.75f, 0.02f); double mid = k3.Offset(5f); for (int i = 0; i < 5; i++) k3.Step(false, 0.75f, 0.02f);
            Check("kick: reversal mid-ramp is continuous and monotone", k3.Offset(5f) < mid && mid - k3.Offset(5f) < 1.0, F(mid) + " -> " + F(k3.Offset(5f)));
            var k4 = new FtfFovKickState(); int nfr = 0; while (k4.Offset(5f) < 5f - 1e-9) { k4.Step(true, 0.75f, 1f / 60f); nfr++; }
            Check("kick EveryFrame 60 fps: reaches 65 at 0.75 s (45 frames)", nfr == 45, nfr + " frames");
        }

        // ---- zoom Lerp(fov, target, 5 dt)
        {
            float fov = 60f, target = 40f; double refF = 60.0;
            bool same = true;
            for (int i = 0; i < 300; i++)
            {
                fov = FtfZoomMath.Step(fov, target, 1f / 60f);
                double t = Math.Min(1.0, Math.Max(0.0, 5.0 * (1.0 / 60.0))); refF = refF + (target - refF) * t;
                if (Math.Abs(fov - refF) > 1e-3) same = false;
            }
            Check("zoom: iterating Step equals Lerp(fov, target, 5*dt) for 300 frames, ends at 40", same && Math.Abs(fov - 40) < 1e-3, F(fov, "0.0000"));
            Check("zoom: first frame at 60 fps = 60 + (40-60)*5/60 = 58.3333", Math.Abs(FtfZoomMath.Step(60f, 40f, 1f / 60f) - 58.33333f) < 1e-4, F(FtfZoomMath.Step(60f, 40f, 1f / 60f), "0.00000"));
            Check("zoom: dt >= 0.2 s clamps t to 1 (Mathf.Lerp semantics)", FtfZoomMath.Step(60f, 40f, 0.5f) == 40f, "ok");
            float back = 40f; int frames = 0; while (Math.Abs(back - 60f) > 0.05f) { back = FtfZoomMath.Step(back, 60f, 1f / 60f); frames++; }
            Check("zoom: release returns to base FOV with the same Lerp (within 0.05 deg after ~1.6 s)", frames > 60 && frames < 150, frames + " frames");
        }
        Check("look: 0.1 * 80 / 60 = 0.13333 deg per count", Math.Abs(FtfLookMath.DegreesPerCount - 0.133333f) < 1e-5f, F(FtfLookMath.DegreesPerCount, "0.00000"));

        // ---- fade timeline 1 / 0.5 / 1
        {
            var q = new FtfFadeSequencer(); bool swap; double t = 0; const float dt = 1f / 60f; double swapT = -1, endT = -1;
            var alphas = new Dictionary<int, double>();
            Check("fade: BeginSwitch accepted", q.BeginSwitch(), "ok");
            Check("fade: re-entrant BeginSwitch / BeginFadeInFromBlack ignored while busy", !q.BeginSwitch() && !q.BeginFadeInFromBlack(), "ignored");
            for (int i = 1; i <= 300; i++)
            {
                bool run = q.Tick(dt, out swap); t = i * dt;
                if (swap && swapT < 0) swapT = t;
                if (i == 30 || i == 60 || i == 75 || i == 90 || i == 120 || i == 150) alphas[i] = q.Alpha;
                if (!run && endT < 0) endT = t;
            }
            Check("fade: alpha 0.5 at 0.5 s, 1.0 at 1.0 s (linear out)", Math.Abs(alphas[30] - 0.5) < 0.02 && Math.Abs(alphas[60] - 1.0) < 0.02, F(alphas[30]) + "/" + F(alphas[60]));
            Check("fade: alpha 1.0 through the hold (1.25 s)", alphas[75] == 1.0, F(alphas[75]));
            Check("fade: swap fires once, at 1.5 s (end of hold) +- 1 frame", swapT >= 1.5 - 1e-6 && swapT <= 1.5 + dt + 1e-6, F(swapT, "0.0000") + " s");
            Check("fade: alpha 0.5 at 2.0 s (linear in), 0 at 2.5 s", Math.Abs(alphas[120] - 0.5) < 0.02 && endT >= 2.5 - 1e-6 && endT <= 2.5 + dt + 1e-6, F(alphas[120]) + " / ends " + F(endT, "0.0000"));
            Check("fade: idle again, alpha 0", !q.Busy && q.Alpha == 0f, "ok");
            // swap count
            var q2 = new FtfFadeSequencer(); q2.BeginSwitch(); int swaps = 0; for (int i = 0; i < 400; i++) { bool sw; q2.Tick(0.01f, out sw); if (sw) swaps++; }
            Check("fade: exactly one swap per switch (0.01 s ticks)", swaps == 1, swaps.ToString());
            // intro
            var q3 = new FtfFadeSequencer(); q3.BeginFadeInFromBlack(3f); double a0 = q3.Alpha; int swaps3 = 0; double a15 = 0, end3 = -1; double tt = 0;
            for (int i = 1; i <= 400; i++) { bool sw; bool run = q3.Tick(0.01f, out sw); tt = i * 0.01; if (sw) swaps3++; if (i == 150) a15 = q3.Alpha; if (!run && end3 < 0) end3 = tt; }
            Check("intro: starts black, 0.5 at 1.5 s, clear at 3.0 s, no swap", a0 == 1.0 && Math.Abs(a15 - 0.5) < 0.02 && end3 >= 2.99 && end3 <= 3.02 && swaps3 == 0, F(a0) + "/" + F(a15) + "/end " + F(end3));
            // frame-rate independence of the end time
            double[] ends = new double[2]; float[] dts = { 1f / 30f, 1f / 144f };
            for (int j = 0; j < 2; j++) { var qq = new FtfFadeSequencer(); qq.BeginSwitch(); double tq = 0; for (int i = 1; i < 2000 && qq.Busy; i++) { bool sw; qq.Tick(dts[j], out sw); tq = i * dts[j]; } ends[j] = tq; }
            Check("fade: total length 2.5 s at 30 and 144 fps (+- 1 frame)", Math.Abs(ends[0] - 2.5) <= 1f / 30f + 1e-6 && Math.Abs(ends[1] - 2.5) <= 1f / 144f + 1e-6, F(ends[0], "0.000") + " / " + F(ends[1], "0.000"));
            var q4 = new FtfFadeSequencer(); q4.BeginSwitch(0f, 0f, 0f); bool sw0; q4.Tick(0.016f, out sw0);
            Check("fade: zero durations still swap once and finish", sw0 && !q4.Busy, "ok");
        }

        Console.WriteLine("RESULT " + (fails == 0 ? "PASS" : "FAIL") + " (" + checks + " checks, " + fails + " failed)");
        return fails == 0 ? 0 : 1;
    }
}
