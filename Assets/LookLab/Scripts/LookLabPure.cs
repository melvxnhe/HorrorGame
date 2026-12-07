// LookLabPure.cs  -  demo only. The parts of the Look Lab tooling that need no Unity types, so that Tools/unity/tests/looklab/
// compiles and unit-tests them outside the Editor: the debug key map (and a uniqueness check against the keys that other Look Lab
// scripts already use), the capture/screenshot file names, the command-line argument parsing of the player capture, the frame-time
// statistics of the debug overlay and the sidecar JSON writer (same schema as LookCapture.Sidecar / Tools/README.md).
// Key names are the names of UnityEngine.InputSystem.Key members (parsed with Enum.TryParse by the overlay).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace LookLab
{
    // ------------------------------------------------------------------ key map

    public enum LookLabAction
    {
        TogglePanel, PresetPrev, PresetNext, PresetReset,
        ToggleNight, GoGreyBox,
        LayerBleed, LayerGrain, LayerJitter, LayerTears, LayerCornerCA, LayerGain, LayerAllLook,
        ToggleAO, ToggleBloom, ToggleDeath,
        UiHud, UiSubtitle, UiNotification, UiTitleCard, UiTexting, UiMenu, UiHideAll,
        Res1080, Res1440, ResNative,
        FreezeClock, StepClock, Screenshot,
        // handled by other scripts (listed so the key map can show and check them)
        RigWalking, RigSofa, RigDesk, RigBed, RigMenu,
        ViewerToggleFly, ViewerForward, ViewerLeft, ViewerBack, ViewerRight, ViewerDown, ViewerUp, ViewerSprint, ViewerReleaseCursor,
        // audio keys (Phase B, S§10.3), handled by LookLabAudioKeys
        AudioAlarm, AudioCar, AudioForceLevel, AudioEp1Exact,
        AudioBigSting, AudioSoftSting, AudioLocated, AudioOptionT1, AudioOptionT2,           // AM3d: K, Y, U, 9, 0 (S§10.3)
        AudioMicMeter, AudioMicInject,                                                       // AM3e: V, I (S§8.4, S§10.3)
        AudioNextVoice,                                                                      // AM4c RB-9: - (Minus) plays the next voice line (S§7)
    }

    public struct LookLabBinding
    {
        public LookLabAction Action; public string Key; public string KeyLabel; public string Label; public string Owner;
        public LookLabBinding(LookLabAction a, string key, string keyLabel, string label, string owner)
        { Action = a; Key = key; KeyLabel = keyLabel; Label = label; Owner = owner; }
    }

    public static class LookLabKeyMap
    {
        const string O = "overlay", R = "rig input", V = "viewer", A = "audio keys";

        /// <summary>Keys the overlay binds itself (Input System Key names).</summary>
        public static readonly LookLabBinding[] Overlay =
        {
            new LookLabBinding(LookLabAction.TogglePanel,    "F1",         "F1",  "show / hide this panel (keys work while hidden)", O),
            new LookLabBinding(LookLabAction.PresetPrev,     "Comma",      ",",   "look preset: previous (8 presets, same rig)", O),
            new LookLabBinding(LookLabAction.PresetNext,     "Period",     ".",   "look preset: next", O),
            new LookLabBinding(LookLabAction.PresetReset,    "Slash",      "/",   "look preset: back to the rig's own", O),
            new LookLabBinding(LookLabAction.ToggleNight,    "N",          "N",   "evening <-> night scene", O),
            new LookLabBinding(LookLabAction.GoGreyBox,      "M",          "M",   "grey-box scene", O),
            new LookLabBinding(LookLabAction.LayerBleed,     "B",          "B",   "layer: colour bleed", O),
            new LookLabBinding(LookLabAction.LayerGrain,     "G",          "G",   "layer: grain", O),
            new LookLabBinding(LookLabAction.LayerJitter,    "J",          "J",   "layer: row jitter", O),
            new LookLabBinding(LookLabAction.LayerTears,     "T",          "T",   "layer: stretch tears", O),
            new LookLabBinding(LookLabAction.LayerCornerCA,  "C",          "C",   "layer: corner chromatic aberration", O),
            new LookLabBinding(LookLabAction.LayerGain,      "H",          "H",   "layer: gain", O),
            new LookLabBinding(LookLabAction.LayerAllLook,   "L",          "L",   "all look layers off (PPv2 picture, row resampling only) / on", O),
            new LookLabBinding(LookLabAction.ToggleAO,       "O",          "O",   "PPv2 ambient occlusion", O),
            new LookLabBinding(LookLabAction.ToggleBloom,    "P",          "P",   "PPv2 bloom", O),
            new LookLabBinding(LookLabAction.ToggleDeath,    "X",          "X",   "death effect stack + its audio", O),
            new LookLabBinding(LookLabAction.UiHud,          "F2",         "F2",  "UI: HUD (crosshair + prompt)", O),
            new LookLabBinding(LookLabAction.UiSubtitle,     "F3",         "F3",  "UI: subtitle sample (3 s)", O),
            new LookLabBinding(LookLabAction.UiNotification, "F4",         "F4",  "UI: notification (1 / 5 / 1 s)", O),
            new LookLabBinding(LookLabAction.UiTitleCard,    "F5",         "F5",  "UI: typed title card -> time caption -> off", O),
            new LookLabBinding(LookLabAction.UiTexting,      "F6",         "F6",  "UI: texting window", O),
            new LookLabBinding(LookLabAction.UiMenu,         "F7",         "F7",  "UI: menu canvas (menu rig)", O),
            new LookLabBinding(LookLabAction.UiHideAll,      "F8",         "F8",  "UI: hide all", O),
            new LookLabBinding(LookLabAction.Res1080,        "F9",         "F9",  "window 1920 x 1080", O),
            new LookLabBinding(LookLabAction.Res1440,        "F10",        "F10", "window 2560 x 1440", O),
            new LookLabBinding(LookLabAction.ResNative,      "F11",        "F11", "native fullscreen window", O),
            new LookLabBinding(LookLabAction.Screenshot,     "F12",        "F12", "screenshot (final frame, no panel)", O),
            new LookLabBinding(LookLabAction.FreezeClock,    "F",          "F",   "freeze / run the fixed clock (compare stills)", O),
            new LookLabBinding(LookLabAction.StepClock,      "Z",          "Z",   "step the frozen clock one frame", O),
        };

        /// <summary>Keys other Look Lab scripts read (LookLabRigInput, LookLabViewer), for display and for the uniqueness check.</summary>
        public static readonly LookLabBinding[] External =
        {
            new LookLabBinding(LookLabAction.RigWalking,  "Digit1",    "1",     "rig: Walking", R),
            new LookLabBinding(LookLabAction.RigSofa,     "Digit2",    "2",     "rig: Sofa", R),
            new LookLabBinding(LookLabAction.RigDesk,     "Digit3",    "3",     "rig: Desk", R),
            new LookLabBinding(LookLabAction.RigBed,      "Digit4",    "4",     "rig: Bed", R),
            new LookLabBinding(LookLabAction.RigMenu,     "Digit5",    "5",     "rig: Menu", R),
            new LookLabBinding(LookLabAction.ViewerToggleFly, "Tab",   "Tab",   "walk <-> fly (Walking rig)", V),
            new LookLabBinding(LookLabAction.ViewerForward, "W",       "W",     "move forward", V),
            new LookLabBinding(LookLabAction.ViewerLeft,  "A",         "A",     "move left", V),
            new LookLabBinding(LookLabAction.ViewerBack,  "S",         "S",     "move back", V),
            new LookLabBinding(LookLabAction.ViewerRight, "D",         "D",     "move right", V),
            new LookLabBinding(LookLabAction.ViewerDown,  "Q",         "Q",     "fly down", V),
            new LookLabBinding(LookLabAction.ViewerUp,    "E",         "E",     "fly up", V),
            new LookLabBinding(LookLabAction.ViewerSprint, "LeftShift", "Shift", "sprint / fly fast", V),
            new LookLabBinding(LookLabAction.ViewerReleaseCursor, "Escape", "Esc", "release the mouse (click locks it)", V),
            new LookLabBinding(LookLabAction.AudioAlarm,  "R",         "R",     "audio: alarm clock start (15 s fade) / stop + click", A),
            new LookLabBinding(LookLabAction.AudioCar,    "Digit6",    "6",     "audio: spawn one car now (evening)", A),
            new LookLabBinding(LookLabAction.AudioForceLevel, "Digit7", "7",    "audio: force the other bed level (0.75 s ramp)", A),
            new LookLabBinding(LookLabAction.AudioEp1Exact, "Digit8",   "8",     "audio: footsteps Ep 1 exact (repeats, no jitter) on / off", A),
            new LookLabBinding(LookLabAction.AudioBigSting, "K",        "K",     "audio: big sting with pre-dip (PreScare now, sting +4.5 s, restore); again = restore", A),
            new LookLabBinding(LookLabAction.AudioSoftSting, "Y",       "Y",     "audio: soft sting (evening swell / night low hit)", A),
            new LookLabBinding(LookLabAction.AudioLocated, "U",         "U",     "audio: located 3D event outside the hall window (evening dog / night knock + glass)", A),
            new LookLabBinding(LookLabAction.AudioOptionT1, "Digit9",   "9",     "audio option T1 on / off: F6 message sound + F5 bed fade (default on, DECISIONS A106)", A),
            new LookLabBinding(LookLabAction.AudioOptionT2, "Digit0",   "0",     "audio option T2: rig-switch duck -12 dB / 0 dB (default 0 = off)", A),
            new LookLabBinding(LookLabAction.AudioMicMeter, "V",        "V",     "audio: mic level meter show / hide (opens / closes the microphone)", A),
            new LookLabBinding(LookLabAction.AudioMicInject, "I",       "I",     "audio: inject a -5 dBFS mic frame (meter jump + loud peak)", A),
            new LookLabBinding(LookLabAction.AudioNextVoice, "Minus",   "-",     "audio: play the next voice line in order (4 narration, 2 phone, 3 body; subtitles; wraps)", A),
        };

        /// <summary>Overlay then external bindings.</summary>
        public static List<LookLabBinding> All()
        {
            var l = new List<LookLabBinding>(Overlay); l.AddRange(External); return l;
        }

        /// <summary>Returns one message per key that is bound more than once, or per action listed twice (empty = fine).</summary>
        public static List<string> FindConflicts() { return FindConflicts(All()); }

        /// <summary>Same check on any list of bindings (the unit test feeds it a deliberately clashing list).</summary>
        public static List<string> FindConflicts(IEnumerable<LookLabBinding> bindings)
        {
            var res = new List<string>();
            var byKey = new Dictionary<string, LookLabBinding>(StringComparer.Ordinal);
            var actions = new HashSet<LookLabAction>();
            foreach (var b in bindings)
            {
                LookLabBinding other;
                if (byKey.TryGetValue(b.Key, out other))
                    res.Add("key " + b.Key + " bound twice: " + other.Action + " (" + other.Owner + ") and " + b.Action + " (" + b.Owner + ")");
                else byKey[b.Key] = b;
                if (!actions.Add(b.Action)) res.Add("action " + b.Action + " listed twice");
            }
            return res;
        }

        public static LookLabBinding? Find(LookLabAction a)
        {
            foreach (var b in Overlay) if (b.Action == a) return b;
            foreach (var b in External) if (b.Action == a) return b;
            return null;
        }
    }

    // ------------------------------------------------------------------ names

    public static class LookLabNaming
    {
        /// <summary>Keeps letters, digits, '-', '_' and '.'; everything else becomes '-'. Never empty.</summary>
        public static string Token(string s)
        {
            if (string.IsNullOrEmpty(s)) return "none";
            var sb = new StringBuilder(s.Length);
            foreach (char c in s)
                sb.Append(char.IsLetterOrDigit(c) && c < 128 || c == '-' || c == '_' || c == '.' ? c : '-');
            return sb.ToString();
        }

        /// <summary>Screenshot file name of the overlay's screenshot key: LookLabShot_yyyyMMdd_HHmmss_scene_rig_WxH.png (local time).</summary>
        public static string ScreenshotFileName(DateTime when, string scene, string rig, int w, int h)
        {
            return "LookLabShot_" + when.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture) + "_" + Token(scene) + "_" + Token(rig) + "_" +
                   w.ToString(CultureInfo.InvariantCulture) + "x" + h.ToString(CultureInfo.InvariantCulture) + ".png";
        }

        /// <summary>The file base of a capture, the same pattern as LookCapture.CaptureEntry.FileBase:
        /// scene_timeOfDay_state_pose[-variant]_WxH (no extension).</summary>
        public static string CaptureFileBase(string scene, string timeOfDay, string state, string pose, string variant, int w, int h)
        {
            string p = string.IsNullOrEmpty(variant) ? pose : pose + "-" + variant;
            return Token(scene) + "_" + Token(timeOfDay) + "_" + Token(state) + "_" + Token(p) + "_" +
                   w.ToString(CultureInfo.InvariantCulture) + "x" + h.ToString(CultureInfo.InvariantCulture);
        }

        /// <summary>"LookLab_Evening" -> ("LookLab", "evening"); "LookLab_Night" -> ("LookLab", "night"); "GreyBox" -> ("GreyBox", "").</summary>
        public static void SplitSceneName(string sceneName, out string scene, out string timeOfDay)
        {
            scene = sceneName; timeOfDay = "";
            if (sceneName == null) { scene = ""; return; }
            const string ev = "_Evening", ni = "_Night";
            if (sceneName.EndsWith(ev, StringComparison.Ordinal)) { scene = sceneName.Substring(0, sceneName.Length - ev.Length); timeOfDay = "evening"; }
            else if (sceneName.EndsWith(ni, StringComparison.Ordinal)) { scene = sceneName.Substring(0, sceneName.Length - ni.Length); timeOfDay = "night"; }
        }

        public static string OtherTimeOfDayScene(string sceneName)
        {
            if (sceneName == null) return null;
            if (sceneName.EndsWith("_Evening", StringComparison.Ordinal)) return sceneName.Substring(0, sceneName.Length - 8) + "_Night";
            if (sceneName.EndsWith("_Night", StringComparison.Ordinal)) return sceneName.Substring(0, sceneName.Length - 6) + "_Evening";
            return null;
        }
    }

    // ------------------------------------------------------------------ arguments

    public static class LookLabArgs
    {
        public static bool Has(string[] args, string name)
        {
            if (args == null) return false;
            foreach (var a in args) if (string.Equals(a, name, StringComparison.Ordinal)) return true;
            return false;
        }

        /// <summary>The argument after `name`, or null (also null when `name` is last).</summary>
        public static string Value(string[] args, string name)
        {
            if (args == null) return null;
            for (int i = 0; i < args.Length - 1; i++) if (string.Equals(args[i], name, StringComparison.Ordinal)) return args[i + 1];
            return null;
        }

        /// <summary>Parses "1920x1080,2560x1440" (also 'X' or '*' as separator, spaces ignored). Returns false and an error text on any bad item, on sizes
        /// outside 320..16384 and on an empty list. Duplicates are dropped, order kept.</summary>
        public static bool TryParseResolutions(string text, out List<int[]> result, out string error)
        {
            result = new List<int[]>(); error = null;
            if (string.IsNullOrWhiteSpace(text)) { error = "empty resolution list"; return false; }
            var seen = new HashSet<string>();
            foreach (var raw in text.Split(','))
            {
                string item = raw.Trim().Replace(" ", "");
                if (item.Length == 0) { error = "empty item in '" + text + "'"; return false; }
                var parts = item.Split(new[] { 'x', 'X', '*' });
                int w, h;
                if (parts.Length != 2 || !int.TryParse(parts[0], NumberStyles.None, CultureInfo.InvariantCulture, out w) ||
                    !int.TryParse(parts[1], NumberStyles.None, CultureInfo.InvariantCulture, out h))
                { error = "cannot parse '" + item + "' (want WIDTHxHEIGHT)"; return false; }
                if (w < 320 || h < 200 || w > 16384 || h > 16384) { error = "size out of range: " + item; return false; }
                if (seen.Add(w + "x" + h)) result.Add(new[] { w, h });
            }
            return true;
        }
    }

    // ------------------------------------------------------------------ frame statistics

    /// <summary>Frame-time statistics of the overlay: average over the last 0.5 s, min/max frame time over the last 5 s.
    /// Pure (time is passed in), so it can be tested without Unity.</summary>
    public sealed class LookLabFrameStats
    {
        public double AverageWindow = 0.5, ExtremeWindow = 5.0;
        readonly Queue<double> times = new Queue<double>(), dts = new Queue<double>();

        public void Add(double now, double dt)
        {
            if (dt < 0) dt = 0;
            times.Enqueue(now); dts.Enqueue(dt);
            while (times.Count > 0 && now - times.Peek() > ExtremeWindow) { times.Dequeue(); dts.Dequeue(); }
        }

        public int Count { get { return times.Count; } }

        /// <summary>Average frame time (s) over the last AverageWindow seconds before `now` (0 when there is no sample).</summary>
        public double AverageDt(double now)
        {
            double sum = 0; int n = 0;
            var t = times.ToArray(); var d = dts.ToArray();
            for (int i = 0; i < t.Length; i++) if (now - t[i] <= AverageWindow) { sum += d[i]; n++; }
            return n == 0 ? 0 : sum / n;
        }

        public double AverageFps(double now) { double a = AverageDt(now); return a > 0 ? 1.0 / a : 0; }
        public double MinDt { get { double m = double.MaxValue; foreach (var d in dts) if (d < m) m = d; return dts.Count == 0 ? 0 : m; } }
        public double MaxDt { get { double m = 0; foreach (var d in dts) if (d > m) m = d; return m; } }
    }

    // ------------------------------------------------------------------ sidecar

    /// <summary>One capture's sidecar data. Same schema as LookCapture.Sidecar and Tools/README.md; pixel rects are [x, y, w, h], origin top left.</summary>
    public class LookLabSidecarData
    {
        public string Scene = "", TimeOfDay = "", CameraState = "";
        public int Width, Height;
        public double? ExpectLuma0, ExpectLuma1;
        public string GitCommit = "", CapturedUtc = "";
        public List<int[]> DarkFlat = new List<int[]>(), VerticalEdge = new List<int[]>(), HorizontalEdge = new List<int[]>(),
                           UiOverlay = new List<int[]>(), UiMenu = new List<int[]>();
        public bool FlatField;
        public string[] Skip = new string[0];
        public string Notes = "";
    }

    public static class LookLabSidecar
    {
        static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }

        public static string Escape(string s)
        {
            if (s == null) return "";
            var sb = new StringBuilder(s.Length + 8);
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default: if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture)); else sb.Append(c); break;
                }
            }
            return sb.ToString();
        }

        public static string Rects(List<int[]> rects)
        {
            var parts = new List<string>();
            foreach (var r in rects) parts.Add("[" + r[0] + ", " + r[1] + ", " + r[2] + ", " + r[3] + "]");
            return "[" + string.Join(", ", parts.ToArray()) + "]";
        }

        public static string Build(LookLabSidecarData d)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");
            sb.Append("  \"scene\": \"" + Escape(d.Scene) + "\", \"timeOfDay\": \"" + Escape(d.TimeOfDay) + "\", \"cameraState\": \"" + Escape(d.CameraState) + "\",\n");
            sb.Append("  \"resolution\": [" + d.Width + ", " + d.Height + "],\n");
            if (d.ExpectLuma0.HasValue && d.ExpectLuma1.HasValue) sb.Append("  \"expectLuma\": [" + F(d.ExpectLuma0.Value) + ", " + F(d.ExpectLuma1.Value) + "],\n");
            sb.Append("  \"gitCommit\": \"" + Escape(d.GitCommit) + "\", \"capturedUtc\": \"" + Escape(d.CapturedUtc) + "\",\n");
            sb.Append("  \"rois\": {\n");
            sb.Append("    \"darkFlat\": " + Rects(d.DarkFlat) + ",\n");
            sb.Append("    \"verticalEdge\": " + Rects(d.VerticalEdge) + ",\n");
            sb.Append("    \"horizontalEdge\": " + Rects(d.HorizontalEdge) + ",\n");
            sb.Append("    \"uiOverlay\": " + Rects(d.UiOverlay) + ",\n");
            sb.Append("    \"uiMenu\": " + Rects(d.UiMenu) + ",\n");
            sb.Append("    \"flatField\": " + (d.FlatField ? "true" : "false") + "\n  },\n");
            var skips = new List<string>();
            foreach (var s in d.Skip) skips.Add("\"" + Escape(s) + "\"");
            sb.Append("  \"skip\": [" + string.Join(", ", skips.ToArray()) + "],\n");
            sb.Append("  \"notes\": \"" + Escape(d.Notes) + "\"\n}\n");
            return sb.ToString();
        }

        /// <summary>Screen pixel rect from corners given in screen space with the origin at the BOTTOM left (Unity screen space) ->
        /// [x, y, w, h] with the origin top left, clamped to the screen; null when it is empty or mostly off screen.</summary>
        public static int[] ScreenRectTopLeft(float x0, float y0, float x1, float y1, int W, int H, float minVisibleFraction = 0.7f)
        {
            if (x1 < x0) { float t = x0; x0 = x1; x1 = t; }
            if (y1 < y0) { float t = y0; y0 = y1; y1 = t; }
            float full = (x1 - x0) * (y1 - y0);
            float cx0 = Math.Max(0, Math.Min(W, x0)), cx1 = Math.Max(0, Math.Min(W, x1));
            float cy0 = Math.Max(0, Math.Min(H, y0)), cy1 = Math.Max(0, Math.Min(H, y1));
            if (cx1 - cx0 < 4 || cy1 - cy0 < 4 || full <= 0 || (cx1 - cx0) * (cy1 - cy0) < minVisibleFraction * full) return null;
            return new[] { (int)Math.Round(cx0), (int)Math.Round(H - cy1), (int)Math.Round(cx1 - cx0), (int)Math.Round(cy1 - cy0) };
        }
    }
}
