// MenuSettingsTable.cs  -  every player option of RESEARCH_MENUS C.5 as data (Phase C menus, PLAN 1 #11): id, page, label, kind, range,
// choices and how the value is read from / written to GameSettings. MenuBuilder makes one row per entry, MenuController binds the rows,
// "Reset to defaults" copies the values of a fresh GameSettings for one page, MenuTests round-trips every entry through settings.json.
// Defaults are GameSettings' field initialisers (the measured look and audio of CLAUDE.md); nothing here changes them.
// Our own wording for every label (rule 5).
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Game
{
    public sealed class MenuSettingDef
    {
        public string id, page, label;
        public MenuRowKind kind;
        public float min, max = 1f, step = 1f;
        public string[] choices;
        public Func<GameSettings, float> get;
        public Action<GameSettings, float> set;
        public Func<float, string> format;
        /// <summary>Choices filled at run time (resolutions, microphones); not round-tripped by index in the tests.</summary>
        public bool dynamic;
        /// <summary>A value different from the default, for the round-trip test.</summary>
        public float testValue;
    }

    public static class MenuSettingsTable
    {
        public const string Display = "opt_display", Camera = "opt_camera", Controls = "opt_controls", Audio = "opt_audio", Subtitles = "opt_subtitles", Mic = "opt_mic";
        public static readonly string[] Pages = { Display, Camera, Controls, Audio, Subtitles, Mic };
        public static readonly string[] PageTitles = { "Display", "Camera & comfort", "Controls", "Audio", "Subtitles & text", "Microphone" };

        /// <summary>False until something in the game listens to the microphone (FR-65, finding 02-8): the first-launch question and the Options
        /// row stay away and the microphone stays closed. Pages, rows and settings are still built, so the first scene that listens only
        /// flips this.</summary>
        public static readonly bool MicInUse = false;

        static readonly string[] OffOn = { "Off", "On" };
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        public static readonly int[] FrameCaps = { 30, 60, 120, 144, 0 };
        /// <summary>Timed autosave choices in minutes (0 = off; review C1-A #9, default 10).</summary>
        public static readonly int[] AutosaveMinutes = { 0, 5, 10, 15, 30 };

        /// <summary>Subtitle sizes in canvas units of the 800-wide HUD canvas: 33 / 46 / 60 px at 1080p (RM C.5, U3).</summary>
        public static readonly float[] SubtitleSizes = { FtfUiStyle.SubtitleSize, 46f / FtfUiStyle.ReferenceScaleAt1920, 60f / FtfUiStyle.ReferenceScaleAt1920 };
        /// <summary>Title-card seconds per character: Normal 0.05 (§10.6), Fast 0.02, Instant 0.</summary>
        public static readonly float[] TitleCardSpeeds = { FtfUiStyle.TitleSecondsPerChar, 0.02f, 0f };

        // ---- run-time lists (filled by MenuSettingsApplier / MenuController) --------------------------------------------------------
        /// <summary>Resolutions offered (index 0 = native, stored as 0 x 0).</summary>
        public static readonly List<Vector2Int> Resolutions = new List<Vector2Int> { Vector2Int.zero };
        public static readonly List<string> ResolutionNames = new List<string> { "Native" };
        /// <summary>Microphones offered (index 0 = system default, stored as "").</summary>
        public static readonly List<string> MicDevices = new List<string> { "" };
        public static readonly List<string> MicNames = new List<string> { "System default" };

        static float B(bool v) { return v ? 1f : 0f; }
        static bool On(float v) { return v > 0.5f; }
        static int I(float v) { return Mathf.RoundToInt(v); }
        static string Pct(float v) { return Mathf.RoundToInt(v * 100f).ToString(IC) + " %"; }

        static MenuSettingDef Toggle(string page, string id, string label, Func<GameSettings, bool> g, Action<GameSettings, bool> s)
        {
            return new MenuSettingDef { page = page, id = id, label = label, kind = MenuRowKind.Choice, choices = OffOn, min = 0, max = 1, step = 1,
                get = x => B(g(x)), set = (x, v) => s(x, On(v)), testValue = float.NaN };
        }
        static MenuSettingDef Choice(string page, string id, string label, string[] c, Func<GameSettings, int> g, Action<GameSettings, int> s)
        {
            return new MenuSettingDef { page = page, id = id, label = label, kind = MenuRowKind.Choice, choices = c, min = 0, max = c.Length - 1, step = 1,
                get = x => g(x), set = (x, v) => s(x, Mathf.Clamp(I(v), 0, c.Length - 1)), testValue = float.NaN };
        }
        static MenuSettingDef Slider(string page, string id, string label, float min, float max, float step, Func<float, string> fmt, Func<GameSettings, float> g, Action<GameSettings, float> s, float test)
        {
            return new MenuSettingDef { page = page, id = id, label = label, kind = MenuRowKind.Slider, min = min, max = max, step = step, format = fmt, get = g, set = s, testValue = test };
        }

        static List<MenuSettingDef> all;
        public static List<MenuSettingDef> All { get { if (all == null) all = Build(); return all; } }

        public static List<MenuSettingDef> ForPage(string page)
        {
            var l = new List<MenuSettingDef>();
            foreach (var d in All) if (d.page == page) l.Add(d);
            return l;
        }

        public static MenuSettingDef Find(string id) { foreach (var d in All) if (d.id == id) return d; return null; }

        static List<MenuSettingDef> Build()
        {
            var l = new List<MenuSettingDef>();
            // ---- Display (RM C.5) ----------------------------------------------------------------------------------------------------
            var res = new MenuSettingDef { page = Display, id = "resolution", label = "Resolution", kind = MenuRowKind.Choice, dynamic = true, min = 0, max = 0, step = 1, testValue = float.NaN };
            res.get = x => { int i = Resolutions.IndexOf(new Vector2Int(x.resolutionWidth, x.resolutionHeight)); return i < 0 ? 0 : i; };
            res.set = (x, v) => { int i = Mathf.Clamp(I(v), 0, Resolutions.Count - 1); x.resolutionWidth = Resolutions[i].x; x.resolutionHeight = Resolutions[i].y; };
            l.Add(res);
            l.Add(Choice(Display, "windowMode", "Window mode", new[] { "Fullscreen window", "Exclusive fullscreen", "Windowed" }, x => x.windowMode, (x, v) => x.windowMode = v));
            l.Add(Toggle(Display, "vSync", "V-Sync", x => x.vSync, (x, v) => x.vSync = v));
            l.Add(Choice(Display, "frameCap", "Frame-rate limit", new[] { "30", "60", "120", "144", "Unlimited" },
                x => Mathf.Max(0, Array.IndexOf(FrameCaps, x.frameCap)), (x, v) => x.frameCap = FrameCaps[v]));
            l.Add(Choice(Display, "quality", "Quality", new[] { "Low", "Medium", "High" }, x => x.quality, (x, v) => x.quality = v));
            l.Add(Choice(Display, "townLife", "Town traffic", new[] { "Low", "Medium", "High" }, x => x.townLife, (x, v) => x.townLife = v));
            l.Add(Slider(Display, "brightness", "Brightness", 0.8f, 1.5f, 0.05f, v => v.ToString("0.00", IC), x => x.brightness, (x, v) => x.brightness = v, 1.25f));

            // ---- Camera and comfort --------------------------------------------------------------------------------------------------
            l.Add(Slider(Camera, "fov", "Field of view", 55f, 80f, 1f, v => Mathf.RoundToInt(v).ToString(IC), x => x.fov, (x, v) => x.fov = v, 72f));
            l.Add(Choice(Camera, "headBob", "Head bob", new[] { "Full", "Reduced", "Off" }, x => (int)x.headBob, (x, v) => x.headBob = (HeadBobSetting)v));
            l.Add(Toggle(Camera, "sprintFov", "Sprint widens the view", x => x.sprintFov, (x, v) => x.sprintFov = v));
            l.Add(Toggle(Camera, "reduceScreenEffects", "Reduce screen effects", x => x.reduceScreenEffects, (x, v) => x.reduceScreenEffects = v));
            l.Add(Toggle(Camera, "bikeCameraRoll", "Bike: lean and speed in the view", x => x.bikeCameraRoll, (x, v) => x.bikeCameraRoll = v));
            l.Add(Toggle(Camera, "bikeLookRecentre", "Bike: view drifts back to the road", x => x.bikeLookRecentre, (x, v) => x.bikeLookRecentre = v));
            l.Add(Toggle(Camera, "pauseOnFocusLoss", "Pause when the window loses focus", x => x.pauseOnFocusLoss, (x, v) => x.pauseOnFocusLoss = v));
            l.Add(Choice(Camera, "autosaveMinutes", "Autosave while playing", new[] { "Off", "Every 5 min", "Every 10 min", "Every 15 min", "Every 30 min" },
                x => { int i = Array.IndexOf(AutosaveMinutes, x.autosaveMinutes); return i < 0 ? 2 : i; }, (x, v) => x.autosaveMinutes = AutosaveMinutes[v]));

            // ---- Controls (key bindings are separate rows, see Rebinds) --------------------------------------------------------------
            l.Add(Slider(Controls, "mouseSensitivity", "Mouse sensitivity", 0.1f, 3f, 0.05f, v => v.ToString("0.00", IC), x => x.mouseSensitivity, (x, v) => x.mouseSensitivity = v, 1.85f));
            l.Add(Toggle(Controls, "invertY", "Invert vertical look", x => x.invertY, (x, v) => x.invertY = v));
            l.Add(Toggle(Controls, "invertX", "Invert horizontal look", x => x.invertX, (x, v) => x.invertX = v));
            l.Add(Choice(Controls, "mouseSmoothing", "Mouse smoothing", new[] { "Off", "Low", "High" }, x => x.mouseSmoothing, (x, v) => x.mouseSmoothing = v));
            l.Add(Slider(Controls, "stickSensitivity", "Stick sensitivity", 0.3f, 2f, 0.05f, v => v.ToString("0.00", IC), x => x.stickSensitivity, (x, v) => x.stickSensitivity = v, 1.4f));
            l.Add(Toggle(Controls, "stickInvertY", "Invert stick vertical", x => x.stickInvertY, (x, v) => x.stickInvertY = v));
            l.Add(Choice(Controls, "sprintToggle", "Sprint", new[] { "Hold", "Toggle" }, x => x.sprintToggle ? 1 : 0, (x, v) => x.sprintToggle = v == 1));
            l.Add(Choice(Controls, "crouchHold", "Crouch", new[] { "Toggle", "Hold" }, x => x.crouchHold ? 1 : 0, (x, v) => x.crouchHold = v == 1));
            l.Add(Choice(Controls, "holdToPress", "Long actions", new[] { "Hold the key", "Single press" }, x => x.holdToPress ? 1 : 0, (x, v) => x.holdToPress = v == 1));
            l.Add(Toggle(Controls, "interactionPrompts", "Interaction prompts", x => x.interactionPrompts, (x, v) => x.interactionPrompts = v));
            l.Add(Choice(Controls, "crosshair", "Crosshair", new[] { "Ring and dot", "Dot only", "Off" }, x => (int)x.crosshair, (x, v) => x.crosshair = (CrosshairSetting)v));
            l.Add(Choice(Controls, "bikeMouseSteer", "Bike steering", new[] { "Keys steer, mouse looks", "Mouse steers" }, x => x.bikeMouseSteer ? 1 : 0, (x, v) => x.bikeMouseSteer = v == 1));
            l.Add(Choice(Controls, "shareQuiz", "Scooter rental rules quiz", new[] { "Ask before the first ride", "Skip" }, x => x.shareQuiz ? 0 : 1, (x, v) => x.shareQuiz = v == 0));
            l.Add(Choice(Controls, "phoneTabAlwaysUse", "Phone key", new[] { "Phone in hand first", "Always focus" }, x => x.phoneTabAlwaysUse ? 1 : 0, (x, v) => x.phoneTabAlwaysUse = v == 1));

            // ---- Audio: 0-100 % on the exposed mixer parents (S§2.1), dB = 20 log10(v), 0 % = -80 dB ---------------------------------
            l.Add(Slider(Audio, "volMaster", "Master", 0f, 1f, 0.05f, Pct, x => x.volMaster, (x, v) => x.volMaster = v, 0.5f));
            l.Add(Slider(Audio, "volAmbience", "Ambience", 0f, 1f, 0.05f, Pct, x => x.volAmbience, (x, v) => x.volAmbience = v, 0.75f));
            l.Add(Slider(Audio, "volFoley", "Footsteps and effects", 0f, 1f, 0.05f, Pct, x => x.volFoley, (x, v) => x.volFoley = v, 0.6f));
            l.Add(Slider(Audio, "volVoice", "Voices", 0f, 1f, 0.05f, Pct, x => x.volVoice, (x, v) => x.volVoice = v, 0.85f));
            l.Add(Slider(Audio, "volStingers", "Scares", 0f, 1f, 0.05f, Pct, x => x.volStingers, (x, v) => x.volStingers = v, 0.25f));
            l.Add(Slider(Audio, "volMusic", "Music", 0f, 1f, 0.05f, Pct, x => x.volMusic, (x, v) => x.volMusic = v, 0f));
            l.Add(Slider(Audio, "volUI", "Interface", 0f, 1f, 0.05f, Pct, x => x.volUI, (x, v) => x.volUI = v, 0.4f));
            l.Add(Toggle(Audio, "messageSound", "Sound for new messages", x => x.messageSound, (x, v) => x.messageSound = v));
            l.Add(Toggle(Audio, "titleCardBedFade", "Lower ambience during title cards", x => x.titleCardBedFade, (x, v) => x.titleCardBedFade = v));
            l.Add(Toggle(Audio, "rigSwitchDuck", "Lower ambience on view changes", x => x.rigSwitchDuck, (x, v) => x.rigSwitchDuck = v));
            l.Add(Toggle(Audio, "monoAudio", "Mono audio", x => x.monoAudio, (x, v) => x.monoAudio = v));
            l.Add(Toggle(Audio, "muteWhenUnfocused", "Mute when the window is not focused", x => x.muteWhenUnfocused, (x, v) => x.muteWhenUnfocused = v));

            // ---- Subtitles and text --------------------------------------------------------------------------------------------------
            l.Add(Toggle(Subtitles, "subtitles", "Subtitles", x => x.subtitles, (x, v) => x.subtitles = v));
            l.Add(Choice(Subtitles, "subtitleSize", "Size", new[] { "Original", "Large", "Extra large" }, x => (int)x.subtitleSize, (x, v) => x.subtitleSize = (SubtitleSize)v));
            l.Add(Choice(Subtitles, "subtitleBox", "Background", new[] { "None", "Box" }, x => x.subtitleBox ? 1 : 0, (x, v) => x.subtitleBox = v == 1));
            l.Add(Slider(Subtitles, "subtitleBoxOpacity", "Box opacity", 0.25f, 1f, 0.05f, Pct, x => x.subtitleBoxOpacity, (x, v) => x.subtitleBoxOpacity = v, 0.9f));
            l.Add(Choice(Subtitles, "subtitleSans", "Font", new[] { "Serif", "Sans" }, x => x.subtitleSans ? 1 : 0, (x, v) => x.subtitleSans = v == 1));
            l.Add(Choice(Subtitles, "subtitleWhite", "Colour", new[] { "Yellow", "White" }, x => x.subtitleWhite ? 1 : 0, (x, v) => x.subtitleWhite = v == 1));
            l.Add(Toggle(Subtitles, "speakerNames", "Speaker names", x => x.speakerNames, (x, v) => x.speakerNames = v));
            l.Add(Toggle(Subtitles, "soundCaptions", "Sound captions", x => x.soundCaptions, (x, v) => x.soundCaptions = v));
            l.Add(Choice(Subtitles, "titleCardSpeed", "Title-card text", new[] { "Normal", "Fast", "Instant" }, x => x.titleCardSpeed, (x, v) => x.titleCardSpeed = v));

            // ---- Microphone (S§8; closed unless the player opts in, RM C.1 step 5) ---------------------------------------------------
            l.Add(Toggle(Mic, "micEnabled", "Use microphone", x => x.micEnabled, (x, v) => x.micEnabled = v));
            var dev = new MenuSettingDef { page = Mic, id = "micDevice", label = "Input device", kind = MenuRowKind.Choice, dynamic = true, min = 0, max = 0, step = 1, testValue = float.NaN };
            dev.get = x => { int i = MicDevices.IndexOf(x.micDevice ?? ""); return i < 0 ? 0 : i; };
            dev.set = (x, v) => { int i = Mathf.Clamp(I(v), 0, MicDevices.Count - 1); x.micDevice = MicDevices[i]; };
            l.Add(dev);
            l.Add(Slider(Mic, "micThresholdDb", "Trigger level", -30f, -3f, 1f, v => Mathf.RoundToInt(v).ToString(IC) + " dBFS", x => x.micThresholdDb, (x, v) => x.micThresholdDb = v, -18f));

            // test values of choices: the next choice after the default (wraps)
            var d0 = new GameSettings();
            foreach (var d in l)
                if (float.IsNaN(d.testValue) && !d.dynamic && d.choices != null && d.choices.Length > 1)
                    d.testValue = (I(d.get(d0)) + 1) % d.choices.Length;
            return l;
        }

        /// <summary>Sets every entry of `page` to its default (a fresh GameSettings). Controls: key bindings are reset separately.</summary>
        public static void ResetPage(GameSettings s, string page)
        {
            var d = new GameSettings();
            foreach (var def in All) if (def.page == page) def.set(s, def.get(d));
        }

        // ---- key bindings (Controls page): the PRIMARY keyboard / mouse binding of each player action (RM C.5) -----------------------
        public sealed class RebindDef { public string id, label, action, part; }
        public static readonly RebindDef[] Rebinds =
        {
            new RebindDef { id = "rebind_Move_up", label = "Move forward", action = "Move", part = "up" },
            new RebindDef { id = "rebind_Move_down", label = "Move back", action = "Move", part = "down" },
            new RebindDef { id = "rebind_Move_left", label = "Move left", action = "Move", part = "left" },
            new RebindDef { id = "rebind_Move_right", label = "Move right", action = "Move", part = "right" },
            new RebindDef { id = "rebind_Sprint", label = "Sprint", action = "Sprint" },
            new RebindDef { id = "rebind_Crouch", label = "Crouch", action = "Crouch" },
            new RebindDef { id = "rebind_Interact", label = "Interact", action = "Interact" },
            new RebindDef { id = "rebind_Phone", label = "Phone", action = "Phone" },
            new RebindDef { id = "rebind_PhoneSelect", label = "Phone select", action = "PhoneSelect" },
            new RebindDef { id = "rebind_PhoneFocus", label = "Phone focus (hold)", action = "PhoneFocus" },
            new RebindDef { id = "rebind_App1", label = "Phone app 1", action = "App1" },
            new RebindDef { id = "rebind_App2", label = "Phone app 2", action = "App2" },
            new RebindDef { id = "rebind_App3", label = "Phone app 3", action = "App3" },
            new RebindDef { id = "rebind_App4", label = "Phone app 4", action = "App4" },
            new RebindDef { id = "rebind_Pockets", label = "Pockets", action = "Pockets" },
            new RebindDef { id = "rebind_Read", label = "Read", action = "Read" },
            new RebindDef { id = "rebind_Back", label = "Put back", action = "Back" },
            // the bike (Ride map, Design/Bike BK-10)
            new RebindDef { id = "rebind_RidePedal", label = "Bike: pedal", action = "Pedal" },
            new RebindDef { id = "rebind_RideBrake", label = "Bike: brake", action = "Brake" },
            new RebindDef { id = "rebind_RideSteer_left", label = "Bike: steer left", action = "Steer", part = "negative" },
            new RebindDef { id = "rebind_RideSteer_right", label = "Bike: steer right", action = "Steer", part = "positive" },
            new RebindDef { id = "rebind_RidePedalHard", label = "Bike: pedal hard", action = "PedalHard" },
            new RebindDef { id = "rebind_RideBell", label = "Bike: bell", action = "Bell" },
            new RebindDef { id = "rebind_RideDismount", label = "Bike: get off", action = "Dismount" },
            new RebindDef { id = "rebind_RideMode", label = "Scooter: pavement mode", action = "Mode" },
        };
    }
}
