// Standalone tests of FtfHeadBob (Assets/FtfLook/Runtime/Camera/FtfHeadBob.cs) outside Unity, with UnityStub.cs.
//   1. Golden test (recreation_spec S§5.1, PLAN AM2, risk R10): the bob samples of a fixed scenario (10 s walking at 1.5 m/s,
//      a sprint segment, stop/start, night, uneven frame times and hitches, EveryFrame mode, a speed ramp, fly mode, reset)
//      must be BIT-identical to golden_bob.txt, which was written with the FtfHeadBob code from BEFORE the step event existed.
//      Run once without and once with a Stepped subscriber attached.
//   2. Step tests (S§5.1, S§11.3 A-INT, A-2PC, A-STILL at the maths level); compiled only with -define:STEP_EVENT.
// Usage: Program --write <golden>   (write the golden file from the code being compiled)
//        Program --compare <golden> (golden test, plus the step tests when built with STEP_EVENT)
// Each check prints "CHECK name: PASS|FAIL actual". Exit code 0 = all pass.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

static class Program
{
    static int fails, checks;
    static void Check(string name, bool pass, string actual)
    {
        checks++; if (!pass) fails++;
        Console.WriteLine("CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + actual);
    }
    static string F(double v, string f = "0.####") { return v.ToString(f, CultureInfo.InvariantCulture); }
    static string Hex(float v) { return BitConverter.SingleToInt32Bits(v).ToString("x8"); }

    // ------------------------------------------------------------------ golden scenario
    // Uses only the API that exists both before and after the change (SetMoveState, Advance, Sample, ResetBob, fields).
    static List<string> Scenario(Action<FtfHeadBob> attach)
    {
        var lines = new List<string>();
        var bob = new FtfHeadBob();
        if (attach != null) attach(bob);
        int i = 0;
        void Run(string seg, float speed, bool sprint, float seconds, params float[] dts)
        {
            float t = 0f; int j = 0;
            while (t < seconds - 1e-6f)
            {
                float dt = dts[j++ % dts.Length];
                bob.SetMoveState(speed, sprint);
                bob.Advance(dt);
                t += dt;
                var s = bob.Sample;
                lines.Add(i++ + " " + seg + " " + Hex(s.x) + " " + Hex(s.y) + " " + Hex(s.rollDeg));
            }
        }
        const float f60 = 1f / 60f;
        bob.stepMode = FtfStepMode.FixedStep50Hz; bob.night = false; bob.bobEnabled = true;
        Run("walk10s", 1.5f, false, 10f, f60);                                  // the 10 s walk of S§5.1
        Run("sprint", 2.0f, true, 4f, f60);                                     // sprint segment
        Run("walk", 1.5f, false, 2f, f60);
        Run("stop", 0f, false, 1.5f, f60);                                      // ease-out to exact zero
        Run("walk", 1.5f, false, 1f, f60);
        Run("slow", 0.04f, false, 0.5f, f60);                                   // below minSpeed = standing
        bob.night = true;
        Run("night", 1.5f, false, 2f, f60);
        bob.night = false;
        Run("unevenframes", 1.5f, false, 3f, 1f / 144f, 1f / 30f, 0.05f, 0.013f, 0.25f);   // includes a 0.25 s hitch
        Run("speedramp0", 0.75f, false, 1f, f60);
        Run("speedramp1", 1.75f, false, 1f, f60);
        Run("speedramp2", 2.4f, true, 1f, f60);
        bob.stepMode = FtfStepMode.EveryFrame;
        Run("ef_walk", 1.5f, false, 10f, f60);
        Run("ef_sprint", 2.0f, true, 3f, f60);
        Run("ef_uneven", 1.5f, false, 2f, 1f / 144f, 1f / 30f, 0.05f, 0.5f);
        Run("ef_stop", 0f, false, 1f, f60);
        bob.stepMode = FtfStepMode.FixedStep50Hz;
        bob.bobEnabled = false;
        Run("fly", 1.5f, false, 1f, f60);
        bob.bobEnabled = true;
        Run("afterfly", 1.5f, false, 2f, f60);
        bob.ResetBob();
        Run("afterreset", 1.5f, false, 1f, f60);
        return lines;
    }

    static string Sha(List<string> lines)
    {
        using (var h = SHA256.Create())
        {
            var b = h.ComputeHash(Encoding.UTF8.GetBytes(string.Join("\n", lines)));
            var sb = new StringBuilder(); foreach (var x in b) sb.Append(x.ToString("x2")); return sb.ToString();
        }
    }

    static void CompareGolden(string path, string label, Action<FtfHeadBob> attach)
    {
        var want = new List<string>();
        foreach (var l in File.ReadAllLines(path)) if (l.Length > 0 && l[0] != '#') want.Add(l);
        var got = Scenario(attach);
        int firstDiff = -1;
        for (int k = 0; k < Math.Max(want.Count, got.Count); k++)
        {
            string a = k < want.Count ? want[k] : "(missing)", b = k < got.Count ? got[k] : "(missing)";
            if (a != b) { firstDiff = k; Console.WriteLine("  first difference at line " + k + ": golden '" + a + "' now '" + b + "'"); break; }
        }
        Check("golden " + label + ": bob samples bit-identical to golden_bob.txt", firstDiff < 0 && want.Count == got.Count,
              got.Count + " samples, sha256 " + Sha(got).Substring(0, 16) + (firstDiff >= 0 ? ", first diff at " + firstDiff : ""));
    }

#if STEP_EVENT
    // ------------------------------------------------------------------ step tests
    class Log
    {
        public List<FtfStepEvent> ev = new List<FtfStepEvent>();
        public List<double> t = new List<double>();
        public List<FtfBobSample> s = new List<FtfBobSample>();   // sample after the Advance that raised the event
    }

    // Drives a fresh bob for `seconds` with frames of frameDt; events are timestamped with the time at the end of their frame.
    static Log Drive(FtfStepMode mode, float speed, bool sprint, float frameDt, float seconds, FtfHeadBob bob = null, List<FtfBobSample> all = null)
    {
        if (bob == null) bob = new FtfHeadBob { stepMode = mode };
        var log = new Log(); double now = 0; int pending = 0;
        Action<FtfStepEvent> h = e => { log.ev.Add(e); log.t.Add(-1); pending++; };
        bob.Stepped += h;
        int frames = (int)Math.Round(seconds / frameDt);
        for (int i = 0; i < frames; i++)
        {
            bob.SetMoveState(speed, sprint);
            bob.Advance(frameDt);
            now += frameDt;
            for (; pending > 0; pending--) { log.t[log.t.Count - pending] = now; log.s.Add(bob.Sample); }
            if (all != null) all.Add(bob.Sample);
        }
        bob.Stepped -= h;
        return log;
    }

    static void Intervals(Log g, double skip, out double mean, out double sd, out double min, out double max, out int n)
    {
        var d = new List<double>();
        for (int i = 1; i < g.t.Count; i++) if (g.t[i - 1] >= skip) d.Add(g.t[i] - g.t[i - 1]);
        n = d.Count; mean = 0; foreach (var x in d) mean += x; mean /= Math.Max(1, n);
        double v = 0; foreach (var x in d) v += (x - mean) * (x - mean); sd = Math.Sqrt(v / Math.Max(1, n));
        min = double.MaxValue; max = 0; foreach (var x in d) { min = Math.Min(min, x); max = Math.Max(max, x); }
    }

    static void IntervalCheck(string name, Log g, double target, bool exactAlternation, double a, double b)
    {
        Intervals(g, 1.0, out double mean, out double sd, out double min, out double max, out int n);
        Check(name + ": mean interval " + F(target, "0.000") + " +-0.02 s, SD <= 0.03 s (A-INT)", Math.Abs(mean - target) <= 0.02 && sd <= 0.03 && n >= 10,
              "mean " + F(mean, "0.0000") + " s, SD " + F(sd, "0.0000") + " s, min " + F(min, "0.000") + " max " + F(max, "0.000") + ", n=" + n);
        if (exactAlternation)
            Check(name + ": every interval is " + F(a, "0.00") + " or " + F(b, "0.00") + " s (whole 20 ms steps)", Math.Abs(min - Math.Min(a, b)) < 1e-6 && Math.Abs(max - Math.Max(a, b)) < 1e-6,
                  "min " + F(min, "0.000000") + " max " + F(max, "0.000000"));
    }

    // A-2PC: lateral cycles are delimited by the upward zero crossings of sample.x (phase wrap at 2); count steps in each.
    static void TwoPerCycle(string name, FtfStepMode mode, float speed, bool sprint, float frameDt)
    {
        var bob = new FtfHeadBob { stepMode = mode };
        var stepsAtFrame = new List<int>(); int pending = 0;
        bob.Stepped += e => pending++;
        var xs = new List<float>();
        int frames = (int)Math.Round(20.0 / frameDt);
        for (int i = 0; i < frames; i++)
        {
            bob.SetMoveState(speed, sprint); bob.Advance(frameDt);
            xs.Add(bob.Sample.x); stepsAtFrame.Add(pending); pending = 0;
        }
        var counts = new List<int>(); int cur = -1;
        for (int i = (int)(1.0 / frameDt); i < frames; i++)           // after the 0.25 s ease-in
        {
            if (xs[i - 1] < 0f && xs[i] >= 0f) { if (cur >= 0) counts.Add(cur); cur = 0; }
            if (cur >= 0) cur += stepsAtFrame[i];
        }
        bool ok = counts.Count >= 10; foreach (var c in counts) if (c != 2) ok = false;
        Check(name + ": exactly 2 steps per lateral bob cycle (A-2PC)", ok, counts.Count + " cycles, steps per cycle min " + (counts.Count > 0 ? counts.Min() : -1) + " max " + (counts.Count > 0 ? counts.Max() : -1));
    }

    static void StepTests()
    {
        // ---- A-INT intervals
        var w = Drive(FtfStepMode.FixedStep50Hz, 1.5f, false, 0.02f, 31f);
        IntervalCheck("walk 1.5 m/s FixedStep50Hz, 50 fps", w, 0.725, true, 0.72, 0.74);
        var s = Drive(FtfStepMode.FixedStep50Hz, 2.0f, true, 0.02f, 31f);
        IntervalCheck("sprint 2.0 m/s FixedStep50Hz, 50 fps", s, 0.599, true, 0.58, 0.60);
        IntervalCheck("walk FixedStep50Hz, 60 fps frames", Drive(FtfStepMode.FixedStep50Hz, 1.5f, false, 1f / 60f, 31f), 0.725, false, 0, 0);
        IntervalCheck("walk FixedStep50Hz, 144 fps frames", Drive(FtfStepMode.FixedStep50Hz, 1.5f, false, 1f / 144f, 31f), 0.725, false, 0, 0);
        IntervalCheck("sprint FixedStep50Hz, 60 fps frames", Drive(FtfStepMode.FixedStep50Hz, 2.0f, true, 1f / 60f, 31f), 0.599, false, 0, 0);
        IntervalCheck("walk EveryFrame, 60 fps", Drive(FtfStepMode.EveryFrame, 1.5f, false, 1f / 60f, 31f), 0.725, false, 0, 0);
        IntervalCheck("sprint EveryFrame, 60 fps", Drive(FtfStepMode.EveryFrame, 2.0f, true, 1f / 60f, 31f), 0.599, false, 0, 0);

        // ---- event fields
        bool alt = true, idx = true, fields = true, trough = true, side = true;
        for (int i = 0; i < w.ev.Count; i++)
        {
            var e = w.ev[i];
            if (i > 0 && e.foot == w.ev[i - 1].foot) alt = false;
            if (i > 0 && e.index != w.ev[i - 1].index + 1) idx = false;
            if (e.speed != 1.5f || e.sprinting || (e.foot != 0 && e.foot != 1)) fields = false;
            if (w.t[i] >= 1.0)
            {
                if (!(w.s[i].y <= -0.98f * 0.036f)) trough = false;                 // stepPhase 0.75 = trough of the bounce
                if ((e.foot == 0) != (w.s[i].x > 0f)) side = false;                 // foot 0 = first half of the 0..2 phase (x > 0)
            }
        }
        Check("walk: first event foot 0 (phase 0.75 of the first half), index 0", w.ev.Count > 0 && w.ev[0].foot == 0 && w.ev[0].index == 0, w.ev.Count > 0 ? "foot " + w.ev[0].foot + " index " + w.ev[0].index : "no events");
        Check("walk: feet alternate 0,1,0,1", alt, w.ev.Count + " events");
        Check("walk: index counts up by 1", idx, "last index " + (w.ev.Count > 0 ? w.ev[w.ev.Count - 1].index : -1));
        Check("walk: speed 1.5 and sprinting=false in every event", fields, "ok=" + fields);
        bool sfields = true; foreach (var e in s.ev) if (e.speed != 2.0f || !e.sprinting) sfields = false;
        Check("sprint: speed 2.0 and sprinting=true in every event (flag stored by SetMoveState)", sfields && s.ev.Count > 0, s.ev.Count + " events");
        Check("walk: every step at the trough of the vertical bounce (y <= -0.98 * 3.6 cm right after the step)", trough, "ok=" + trough);
        Check("walk: foot 0 in the first half of the phase (sway x > 0), foot 1 in the second", side, "ok=" + side);
        Check("walk 1.5 m/s first step after 0.75 / 1.38 = 0.543 s (+- one 20 ms step)", w.t.Count > 0 && Math.Abs(w.t[0] - 0.75 / 1.38) <= 0.021, w.t.Count > 0 ? F(w.t[0], "0.000") + " s" : "none");

        // ---- A-2PC
        TwoPerCycle("walk FixedStep50Hz 50 fps", FtfStepMode.FixedStep50Hz, 1.5f, false, 0.02f);
        TwoPerCycle("sprint FixedStep50Hz 60 fps", FtfStepMode.FixedStep50Hz, 2.0f, true, 1f / 60f);
        TwoPerCycle("walk EveryFrame 60 fps", FtfStepMode.EveryFrame, 1.5f, false, 1f / 60f);

        // ---- A-STILL
        Check("standing (0 m/s) 10 s: zero steps (A-STILL)", Drive(FtfStepMode.FixedStep50Hz, 0f, false, 1f / 60f, 10f).ev.Count == 0, "0 expected");
        Check("0.05 m/s (= minSpeed, counts as standing) 10 s: zero steps", Drive(FtfStepMode.FixedStep50Hz, 0.05f, false, 1f / 60f, 10f).ev.Count == 0, "0 expected");
        Check("standing EveryFrame 10 s: zero steps", Drive(FtfStepMode.EveryFrame, 0f, false, 1f / 60f, 10f).ev.Count == 0, "0 expected");
        {
            var b = new FtfHeadBob { bobEnabled = false };
            int n1 = Drive(FtfStepMode.FixedStep50Hz, 1.5f, false, 1f / 60f, 10f, b).ev.Count;
            b.stepMode = FtfStepMode.EveryFrame;
            int n2 = Drive(FtfStepMode.EveryFrame, 2.0f, true, 1f / 60f, 10f, b).ev.Count;
            Check("fly mode (bobEnabled=false) walking/sprinting 10 s: zero steps (A-STILL)", n1 == 0 && n2 == 0, n1 + " / " + n2);
        }
        {
            // walk, stop: no step during the ease-out or after; the stop is immediate even right before a step phase
            var b = new FtfHeadBob();
            int walked = Drive(FtfStepMode.FixedStep50Hz, 1.5f, false, 0.02f, 5f, b).ev.Count;
            int after = Drive(FtfStepMode.FixedStep50Hz, 0f, false, 0.02f, 10f, b).ev.Count;
            Check("walk 5 s then stand 10 s: steps while walking, zero after the stop (incl. ease-out)", walked >= 6 && after == 0, walked + " then " + after);
            var c = new FtfHeadBob(); int seen = 0; c.Stepped += e => seen++;
            float before = 0f; int k = 0;
            // walk until one 20 ms step before the 2nd step phase (1.75): 1.75 / (1.38 * 0.02) = 63.4 steps -> stop after 63
            for (k = 0; k < 63; k++) { c.SetMoveState(1.5f, false); c.Advance(0.02f); }
            before = seen;
            c.SetMoveState(0f, false); for (k = 0; k < 50; k++) c.Advance(0.02f);
            Check("stop one 20 ms step before a step phase: no step after the stop", before == 1 && seen == 1, "steps before stop " + before + ", after " + (seen - before));
        }

        // ---- no step lost with long frames; step count = crossings of k + 0.75 of the total phase
        {
            int n50 = Drive(FtfStepMode.FixedStep50Hz, 1.5f, false, 0.02f, 10f).ev.Count;
            int nBig = Drive(FtfStepMode.EveryFrame, 1.5f, false, 1.0f, 10f).ev.Count;     // 1.38 cycles per frame, one wrap at most
            int nHalf = Drive(FtfStepMode.EveryFrame, 1.5f, false, 0.5f, 10f).ev.Count;
            Check("10 s walk: 14 steps (phase 13.8 -> 0.75 .. 13.75) at 50 Hz, 2 fps and 1 fps EveryFrame", n50 == 14 && nBig == 14 && nHalf == 14, n50 + " / " + nHalf + " / " + nBig);
        }

        // ---- subscribers do not change the bob
        CompareGoldenWithSubscriber();
    }

    static string goldenPath;
    static void CompareGoldenWithSubscriber()
    {
        int seen = 0;
        CompareGolden(goldenPath, "with a Stepped subscriber", b => b.Stepped += e => seen++);
        Check("golden scenario raised steps (subscriber was called)", seen > 0, seen + " steps");
    }
#endif

    static int Main(string[] args)
    {
        if (args.Length == 2 && args[0] == "--write")
        {
            var lines = Scenario(null);
            var head = new List<string> {
                "# FtfHeadBob golden bob samples (Tools/unity/tests/step_event, recreation_spec S§5.1). Columns: frame segment x y rollDeg,",
                "# float bits as hex. Written with the FtfHeadBob code from BEFORE the Stepped event. sha256 " + Sha(lines) };
            head.AddRange(lines);
            File.WriteAllLines(args[1], head);
            Console.WriteLine("wrote " + lines.Count + " samples to " + args[1] + " sha256 " + Sha(lines));
            return 0;
        }
        if (args.Length != 2 || args[0] != "--compare") { Console.WriteLine("usage: --write|--compare <golden>"); return 2; }
        CompareGolden(args[1], "without subscriber", null);
#if STEP_EVENT
        goldenPath = args[1];
        StepTests();
#else
        Console.WriteLine("(built without STEP_EVENT: golden test only)");
#endif
        Console.WriteLine("RESULT " + (fails == 0 ? "PASS" : "FAIL") + " (" + checks + " checks, " + fails + " failed)");
        return fails == 0 ? 0 : 1;
    }
}
