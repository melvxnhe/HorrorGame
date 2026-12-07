// Unit tests of the pure Look Lab helpers (Assets/LookLab/Scripts/LookLabPure.cs): key map, names, argument parsing, frame stats, sidecar.
using System;
using System.Collections.Generic;
using LookLab;

static class Program
{
    static int fails, count;
    static void Check(string name, bool ok, string detail = "")
    {
        count++; if (!ok) fails++;
        Console.WriteLine((ok ? "PASS " : "FAIL ") + name + (detail.Length > 0 ? "  " + detail : ""));
    }

    static int Main()
    {
        // ---- key map
        var conflicts = LookLabKeyMap.FindConflicts();
        Check("key map: no key or action bound twice (overlay + rig input + viewer)", conflicts.Count == 0, string.Join("; ", conflicts));
        Check("key map: overlay has 29 bindings", LookLabKeyMap.Overlay.Length == 29, LookLabKeyMap.Overlay.Length.ToString());
        var reserved = new[] { "W", "A", "S", "D", "Q", "E", "LeftShift", "Space", "Escape", "Tab" };
        bool clash = false;
        foreach (var b in LookLabKeyMap.Overlay) if (Array.IndexOf(reserved, b.Key) >= 0 || b.Key.StartsWith("Digit")) clash = true;
        Check("key map: overlay avoids WASD/QE/Shift/Space/Esc/Tab and 1-5", !clash);
        Check("key map: F1 is the panel key", LookLabKeyMap.Find(LookLabAction.TogglePanel).Value.Key == "F1");
        foreach (LookLabAction a in Enum.GetValues(typeof(LookLabAction)))
            if (!LookLabKeyMap.Find(a).HasValue) Check("key map: action listed " + a, false);
        Check("key map: every action has a binding", true);
        Check("key map: AM4c RB-9 key - (Minus) plays the next voice line, bound once", LookLabKeyMap.Find(LookLabAction.AudioNextVoice).HasValue && LookLabKeyMap.Find(LookLabAction.AudioNextVoice).Value.Key == "Minus" && LookLabKeyMap.Find(LookLabAction.AudioNextVoice).Value.KeyLabel == "-" && LookLabKeyMap.FindConflicts().Count == 0);
        // a deliberate clash must be detected: simulate by building a list with a duplicate
        var dupTest = new List<LookLabBinding>(LookLabKeyMap.All()); dupTest.Add(new LookLabBinding(LookLabAction.LayerBleed, "W", "W", "x", "test"));
        var negative = LookLabKeyMap.FindConflicts(dupTest);
        Check("key map: FindConflicts reports two actions on one key (negative control, W for LayerBleed)", negative.Count >= 1 && negative[0].Contains("key W bound twice"), string.Join("; ", negative));
        // single source: no script reads a Key / keyboard property literally; they use LookLabKeys.Of/Pressed/Held (keys come from the table)
        string root = Environment.GetEnvironmentVariable("FTF_ROOT");
        if (string.IsNullOrEmpty(root)) Check("key map: source scan needs FTF_ROOT", false);
        else
        {
            var literal = new System.Text.RegularExpressions.Regex(@"\bKey\.[A-Z]\w*|\b(?:kb|k|keyboard)\.\w+Key\b|Keyboard\.current\.\w+Key\b");
            var skip = new[] { "LookLabPure.cs", "LookLabKeys.cs", "LookLabPlayerTour.cs" };   // the tour feeds virtual key presses into the real input path
            var hits = new List<string>();
            foreach (var f in System.IO.Directory.GetFiles(System.IO.Path.Combine(root, "Assets", "LookLab", "Scripts"), "*.cs"))
            {
                if (Array.IndexOf(skip, System.IO.Path.GetFileName(f)) >= 0) continue;
                int n = 0;
                foreach (var line in System.IO.File.ReadAllLines(f)) { n++; if (line.TrimStart().StartsWith("//")) continue; if (literal.IsMatch(line)) hits.Add(System.IO.Path.GetFileName(f) + ":" + n); }
            }
            Check("key map: no script hard-codes a key (all read LookLabKeyMap through LookLabKeys)", hits.Count == 0, string.Join(", ", hits));
        }

        // ---- names
        string sn = LookLabNaming.ScreenshotFileName(new DateTime(2026, 12, 2, 13, 4, 5), "LookLab_Night", "Sofa", 2560, 1440);
        Check("screenshot name", sn == "LookLabShot_20261202_130405_LookLab_Night_Sofa_2560x1440.png", sn);
        string fb = LookLabNaming.CaptureFileBase("LookLab", "evening", "WalkingLit", "WalkLiving", "", 1920, 1080);
        Check("capture file base", fb == "LookLab_evening_WalkingLit_WalkLiving_1920x1080", fb);
        fb = LookLabNaming.CaptureFileBase("LookLab", "menu", "Menu", "Menu", "uiMenu", 2560, 1440);
        Check("capture file base with variant", fb == "LookLab_menu_Menu_Menu-uiMenu_2560x1440", fb);
        Check("token sanitises", LookLabNaming.Token("a b/c") == "a-b-c" && LookLabNaming.Token("") == "none");
        string sc, tod; LookLabNaming.SplitSceneName("LookLab_Night", out sc, out tod);
        Check("split scene name", sc == "LookLab" && tod == "night");
        LookLabNaming.SplitSceneName("GreyBox", out sc, out tod);
        Check("split grey-box", sc == "GreyBox" && tod == "");
        Check("other time-of-day scene", LookLabNaming.OtherTimeOfDayScene("LookLab_Evening") == "LookLab_Night" && LookLabNaming.OtherTimeOfDayScene("LookLab_Night") == "LookLab_Evening" && LookLabNaming.OtherTimeOfDayScene("GreyBox") == null);

        // ---- args
        List<int[]> r; string err;
        Check("res: two sizes", LookLabArgs.TryParseResolutions("1920x1080,2560x1440", out r, out err) && r.Count == 2 && r[1][0] == 2560 && r[1][1] == 1440);
        Check("res: spaces, X, duplicates", LookLabArgs.TryParseResolutions(" 1920 X 1080 , 1920x1080", out r, out err) && r.Count == 1 && r[0][0] == 1920);
        Check("res: garbage rejected", !LookLabArgs.TryParseResolutions("1920", out r, out err) && err.Length > 0);
        Check("res: negative rejected", !LookLabArgs.TryParseResolutions("-5x10", out r, out err));
        Check("res: too small rejected", !LookLabArgs.TryParseResolutions("100x100", out r, out err));
        Check("res: empty rejected", !LookLabArgs.TryParseResolutions("", out r, out err) && !LookLabArgs.TryParseResolutions("1920x1080,", out r, out err));
        var args = new[] { "exe", "-ftfCapture", "out dir", "-ftfCaptureRes", "1920x1080", "-flag" };
        Check("args: value", LookLabArgs.Value(args, "-ftfCapture") == "out dir" && LookLabArgs.Value(args, "-flag") == null && LookLabArgs.Value(args, "-nope") == null);
        Check("args: has", LookLabArgs.Has(args, "-flag") && !LookLabArgs.Has(args, "-ftfDev") && !LookLabArgs.Has(null, "-x"));

        // ---- frame stats
        var fs = new LookLabFrameStats();
        for (int i = 0; i < 700; i++) fs.Add(i * 0.01, i == 300 ? 0.05 : 0.01);      // 7 s at 100 fps with one 50 ms hitch at t = 3.0 s
        double now = 6.99;
        Check("stats: avg fps over 0.5 s is 100", Math.Abs(fs.AverageFps(now) - 100) < 1e-6, fs.AverageFps(now).ToString());
        Check("stats: 50 ms hitch at t=3.0 still inside the 5 s window at t=6.99", Math.Abs(fs.MaxDt - 0.05) < 1e-9, fs.MaxDt.ToString());
        fs.Add(8.5, 0.01);
        Check("stats: hitch dropped after 5 s", Math.Abs(fs.MaxDt - 0.01) < 1e-9, fs.MaxDt.ToString());
        Check("stats: min dt", Math.Abs(fs.MinDt - 0.01) < 1e-9);
        Check("stats: empty is zero", new LookLabFrameStats().AverageFps(1) == 0 && new LookLabFrameStats().MaxDt == 0);

        // ---- sidecar
        var d = new LookLabSidecarData { Scene = "LookLab", TimeOfDay = "evening", CameraState = "WalkingLit", Width = 1920, Height = 1080, ExpectLuma0 = 19.975, ExpectLuma1 = 27.025,
            GitCommit = "abc1234", CapturedUtc = "2026-12-02T10:00:00Z", Skip = new[] { "luma" }, Notes = "he said \"hi\"\nline2 \\ end" };
        d.UiOverlay.Add(new[] { 560, 900, 800, 120 }); d.VerticalEdge.Add(new[] { 1, 2, 3, 4 });
        string json = LookLabSidecar.Build(d);
        Check("sidecar: schema keys", json.Contains("\"scene\": \"LookLab\"") && json.Contains("\"resolution\": [1920, 1080]") && json.Contains("\"expectLuma\": [19.975, 27.025]") &&
              json.Contains("\"uiOverlay\": [[560, 900, 800, 120]]") && json.Contains("\"verticalEdge\": [[1, 2, 3, 4]]") && json.Contains("\"darkFlat\": []") &&
              json.Contains("\"flatField\": false") && json.Contains("\"skip\": [\"luma\"]"), json);
        Check("sidecar: notes escaped", json.Contains("he said \\\"hi\\\"\\nline2 \\\\ end"));
        d.ExpectLuma0 = null; Check("sidecar: no expectLuma when unset", !LookLabSidecar.Build(d).Contains("expectLuma"));
        // balanced braces/brackets (cheap JSON sanity)
        int depth = 0; bool inStr = false, esc = false, okJson = true;
        foreach (char c in json) { if (esc) { esc = false; continue; } if (c == '\\') { esc = true; continue; } if (c == '"') inStr = !inStr; if (inStr) continue; if (c == '{' || c == '[') depth++; if (c == '}' || c == ']') depth--; if (depth < 0) okJson = false; }
        Check("sidecar: brackets balanced", okJson && depth == 0 && !inStr);

        // ---- screen rect (bottom-left origin -> top-left origin)
        var rect = LookLabSidecar.ScreenRectTopLeft(100, 100, 300, 160, 1920, 1080);
        Check("rect: y flipped", rect != null && rect[0] == 100 && rect[1] == 1080 - 160 && rect[2] == 200 && rect[3] == 60, rect == null ? "null" : string.Join(",", rect));
        Check("rect: off screen -> null", LookLabSidecar.ScreenRectTopLeft(-500, 100, -10, 160, 1920, 1080) == null);
        var clamp = LookLabSidecar.ScreenRectTopLeft(-20, 0, 200, 100, 1920, 1080);
        Check("rect: slightly clipped is clamped", clamp != null && clamp[0] == 0 && clamp[2] == 200);

        Console.WriteLine("\n" + (count - fails) + "/" + count + " passed");
        return fails == 0 ? 0 : 1;
    }
}
