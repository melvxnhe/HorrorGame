// Unit tests of the pure UI maths outside Unity: FtfUiMath (typewriter, subtitle, notification timelines, CanvasScaler maths) and
// FtfUiSpriteDraw (procedural sprite shapes). Exit 0 = all pass. Optional arg: output dir, receives raw RGBA dumps of the sprites.
using System;
using System.IO;
using FtfLook.EditorTools;

static class Program
{
    static int fails, checks;
    static void Check(string name, bool ok, string detail = "")
    {
        checks++; if (!ok) fails++;
        Console.WriteLine((ok ? "PASS " : "FAIL ") + name + (detail.Length > 0 ? "  [" + detail + "]" : ""));
    }
    static bool Near(float a, float b, float tol = 1e-4f) { return Math.Abs(a - b) <= tol; }

    static int Main(string[] args)
    {
        // ---- typewriter ------------------------------------------------------------------------------------------------
        foreach (float spc in new[] { 0.05f, 0.2f })
        {
            int total = 10;
            Check("typewriter " + spc + ": 0 chars at t=0", FtfUiMath.TypewriterVisibleCount(0f, spc, total) == 0);
            Check("typewriter " + spc + ": 0 chars just before first", FtfUiMath.TypewriterVisibleCount(spc * 0.99f, spc, total) == 0);
            Check("typewriter " + spc + ": 1 char at one interval", FtfUiMath.TypewriterVisibleCount(spc, spc, total) == 1);
            Check("typewriter " + spc + ": 3 chars at 3 intervals (float epsilon)", FtfUiMath.TypewriterVisibleCount(3 * spc, spc, total) == 3);
            Check("typewriter " + spc + ": 7 chars at 7.5 intervals", FtfUiMath.TypewriterVisibleCount(7.5f * spc, spc, total) == 7);
            Check("typewriter " + spc + ": complete at N intervals", FtfUiMath.TypewriterVisibleCount(total * spc, spc, total) == total);
            Check("typewriter " + spc + ": clamps after the end", FtfUiMath.TypewriterVisibleCount(100f, spc, total) == total);
            Check("typewriter " + spc + ": duration = N * spc", Near(FtfUiMath.TypewriterDuration(total, spc), total * spc));
        }
        Check("typewriter: 12-char title at 0.05 s/char takes 0.6 s", Near(FtfUiMath.TypewriterDuration(12, 0.05f), 0.6f));
        Check("typewriter: 6-char caption at 0.2 s/char takes 1.2 s", Near(FtfUiMath.TypewriterDuration(6, 0.2f), 1.2f));
        Check("typewriter: spc <= 0 shows all", FtfUiMath.TypewriterVisibleCount(0f, 0f, 5) == 5);
        Check("typewriter: empty text", FtfUiMath.TypewriterVisibleCount(5f, 0.05f, 0) == 0);
        int prev = 0; bool mono = true;
        for (int i = 0; i < 400; i++) { int v = FtfUiMath.TypewriterVisibleCount(i * 0.01f, 0.05f, 30); mono &= v >= prev && v - prev <= 1; prev = v; }
        Check("typewriter: monotone, never skips a character at 100 Hz sampling", mono);

        // ---- subtitle ----------------------------------------------------------------------------------------------------
        Check("subtitle: visible at 0 s (instant, no fade)", FtfUiMath.SubtitleVisible(0f, 3f));
        Check("subtitle: visible at 2.99 s", FtfUiMath.SubtitleVisible(2.99f, 3f));
        Check("subtitle: hidden at 3.0 s", !FtfUiMath.SubtitleVisible(3f, 3f));
        Check("subtitle: hidden before show", !FtfUiMath.SubtitleVisible(-0.1f, 3f));

        // ---- notification 1 / 5 / 1 ---------------------------------------------------------------------------------------
        Check("notification: Idle before start", FtfUiMath.NotificationPhaseAt(-1f, 1, 5, 1) == FtfUiMath.NotificationPhase.Idle);
        Check("notification: SlideIn at 0 and 0.999", FtfUiMath.NotificationPhaseAt(0f, 1, 5, 1) == FtfUiMath.NotificationPhase.SlideIn && FtfUiMath.NotificationPhaseAt(0.999f, 1, 5, 1) == FtfUiMath.NotificationPhase.SlideIn);
        Check("notification: Hold from 1.0 to 5.999", FtfUiMath.NotificationPhaseAt(1f, 1, 5, 1) == FtfUiMath.NotificationPhase.Hold && FtfUiMath.NotificationPhaseAt(5.999f, 1, 5, 1) == FtfUiMath.NotificationPhase.Hold);
        Check("notification: SlideOut from 6.0 to 6.999", FtfUiMath.NotificationPhaseAt(6f, 1, 5, 1) == FtfUiMath.NotificationPhase.SlideOut && FtfUiMath.NotificationPhaseAt(6.999f, 1, 5, 1) == FtfUiMath.NotificationPhase.SlideOut);
        Check("notification: Done at 7.0 (total 7 s)", FtfUiMath.NotificationPhaseAt(7f, 1, 5, 1) == FtfUiMath.NotificationPhase.Done && Near(FtfUiMath.NotificationTotal(1, 5, 1), 7f));
        Check("notification: shown 0 at start, 0.5 at 0.5 s, 1 at 1 s", Near(FtfUiMath.NotificationShown(0f, 1, 5, 1), 0f) && Near(FtfUiMath.NotificationShown(0.5f, 1, 5, 1), 0.5f) && Near(FtfUiMath.NotificationShown(1f, 1, 5, 1), 1f));
        Check("notification: shown 1 throughout the hold", Near(FtfUiMath.NotificationShown(3f, 1, 5, 1), 1f) && Near(FtfUiMath.NotificationShown(5.99f, 1, 5, 1), 1f));
        Check("notification: shown 0.5 at 6.5 s, 0 at 7 s", Near(FtfUiMath.NotificationShown(6.5f, 1, 5, 1), 0.5f) && Near(FtfUiMath.NotificationShown(7f, 1, 5, 1), 0f));
        bool smooth = true; float p = 0;
        for (float t = 0; t < 7f; t += 0.01f) { float s = FtfUiMath.NotificationShown(t, 1, 5, 1); smooth &= s >= 0f && s <= 1f && Math.Abs(s - p) < 0.05f; p = s; }
        Check("notification: continuous, within [0,1]", smooth);

        // ---- Canvas Scaler maths -----------------------------------------------------------------------------------------
        Check("scaler 800x600 match 0 at 1920x1080 = 2.4", Near(FtfUiMath.ScaleMatch(800, 600, 0f, 1920, 1080), 2.4f));
        Check("scaler 800x600 match 0 at 2560x1440 = 3.2", Near(FtfUiMath.ScaleMatch(800, 600, 0f, 2560, 1440), 3.2f));
        Check("crosshair ring 10 units = 24 px at 1920 and 32 px at 2560", Near(10f * FtfUiMath.ScaleMatch(800, 600, 0f, 1920, 1080), 24f) && Near(10f * FtfUiMath.ScaleMatch(800, 600, 0f, 2560, 1440), 32f));
        Check("subtitle 33/2.4 units = 33 px at 1920 (DECISIONS U3)", Near(33f / 2.4f * FtfUiMath.ScaleMatch(800, 600, 0f, 1920, 1080), 33f, 1e-3f));
        float ph = FtfUiMath.ScaleMatch(1024, 768, 0.956f, 1920, 1080);
        Check("scaler 1024x768 match 0.956 at 1920x1080 ~ 1.424", Near(ph, 1.424f, 2e-3f), ph.ToString("0.0000"));
        Check("scaler 1024x768 match 1 = height ratio", Near(FtfUiMath.ScaleMatch(1024, 768, 1f, 1920, 1080), 1080f / 768f));
        Check("scaler Expand 1024x768 at 1920x1080 = 1.40625", Near(FtfUiMath.ScaleExpand(1024, 768, 1920, 1080), 1.40625f));
        Check("scaler Expand at 4:3 screen 1600x1200 = 1.5625", Near(FtfUiMath.ScaleExpand(1024, 768, 1600, 1200), 1.5625f));

        // ---- sprites -----------------------------------------------------------------------------------------------------
        var ring = FtfUiSpriteDraw.Ring(128, 0.075f);
        Check("ring: centre transparent, edge-of-ring opaque", A(ring, 64, 64) == 0 && A(ring, 64, 4) > 200 && A(ring, 0, 0) == 0, "centre " + A(ring, 64, 64) + " ring " + A(ring, 64, 4));
        var dot = FtfUiSpriteDraw.Dot(32);
        Check("dot: centre opaque, corner transparent", A(dot, 16, 16) == 255 && A(dot, 0, 0) == 0);
        var panel = FtfUiSpriteDraw.RoundedRect(64, 14f);
        Check("panel: corner transparent, edge middle opaque, centre opaque", A(panel, 0, 0) == 0 && A(panel, 32, 0) == 255 && A(panel, 32, 32) == 255);
        var sh = FtfUiSpriteDraw.SoftShadow(128, 40f, 12f, 14f);
        Check("shadow: opaque centre, transparent rim, soft in between", A(sh, 64, 64) == 255 && A(sh, 0, 64) == 0 && A(sh, 36, 64) > 0 && A(sh, 36, 64) < 255, "alpha at 36: " + A(sh, 36, 64));
        bool border56 = A(sh, 56, 64) >= 250;
        Check("shadow: alpha at the 9-slice border (56 px) is already ~1", border56, "alpha " + A(sh, 56, 64));
        var icon = FtfUiSpriteDraw.MessageIcon(0.243f, 0.486f, 0.427f);
        int opaque = 0; for (int y = 0; y < 14; y++) for (int x = 0; x < 14; x++) if (A(icon, x, y) == 255) opaque++;
        Check("icon: 14x14, corners transparent, mostly opaque, rows well-formed", icon.w == 14 && icon.h == 14 && A(icon, 0, 0) == 0 && A(icon, 13, 13) == 0 && opaque > 150 && opaque < 196, "opaque " + opaque);
        bool rows = FtfUiSpriteDraw.MessageIconRows.Length == 14; foreach (var r in FtfUiSpriteDraw.MessageIconRows) rows &= r.Length == 14;
        Check("icon: 14 rows of 14 characters", rows);
        bool sym = true;
        for (int y = 0; y < 14; y++) for (int x = 0; x < 7; x++) sym &= A(icon, x, y) == A(icon, 13 - x, y);
        Check("icon: left-right symmetric", sym);
        var av = FtfUiSpriteDraw.Avatar(64);
        Check("avatar: transparent corner, opaque centre disc", A(av, 0, 0) == 0 && A(av, 32, 32) == 255);

        if (args.Length > 0)
        {
            Directory.CreateDirectory(args[0]);
            Dump(args[0], "ring", ring); Dump(args[0], "dot", dot); Dump(args[0], "panel", panel); Dump(args[0], "shadow", sh);
            Dump(args[0], "icon", icon); Dump(args[0], "avatar", av);
        }
        Console.WriteLine(fails == 0 ? "ALL " + checks + " CHECKS PASS" : fails + " of " + checks + " CHECKS FAILED");
        return fails == 0 ? 0 : 1;
    }

    static int A(FtfUiSpriteDraw.Image im, int x, int y) { return im.rgba[(y * im.w + x) * 4 + 3]; }
    static void Dump(string dir, string name, FtfUiSpriteDraw.Image im) { File.WriteAllBytes(Path.Combine(dir, name + "_" + im.w + "x" + im.h + ".rgba"), im.rgba); }
}
