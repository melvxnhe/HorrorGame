// IwDevConsole.cs  -  a small developer console for the world player (DECISIONS W33). Debug tooling, story-neutral, no game logic.
//   Open / close: the key left of 1 (` on US, ^ on German keyboards; the Input System reads the key position) or F1. Esc closes.
//   Commands: help, time <day|evening|night>, spawn [id], pos, speed <x>, fly, clock [HH:MM], bell, chime, cicadas on|off, town,
//   clear, quit. Up / Down recall earlier lines. The town commands (phase T) drive IwTownClock / IwTownSoundscape (debug only, no story).
// Drawn with IMGUI as an overlay: crisp, not part of the FtfLook picture (§10.6 overlay rule; it is not game UI). While it is open the
// walker gets no input and the cursor is free; closing locks the cursor again. Exists only in the Editor, development builds and
// GAME_DEV builds (IwSceneKeys.Boot). In the game, Game.GameRoot treats IsOpen as a UI modal (gates closed, its own cursor rule).
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Iwatsuki
{
    public sealed class IwDevConsole : MonoBehaviour
    {
        public static bool IsOpen { get; private set; }

        /// <summary>Commands added by other assemblies (the game's "bike" set, Design/Bike BUILD_PROMPT 9.2): (verb, rest of the line) ->
        /// lines to print, or null when the verb is not theirs. Iwatsuki never references the game; the game adds its handler here.</summary>
        public static readonly List<System.Func<string, string, string[]>> Extra = new List<System.Func<string, string, string[]>>();
        /// <summary>Help lines of the added commands.</summary>
        public static readonly List<string> ExtraHelp = new List<string>();

        readonly List<string> log = new List<string>();
        readonly List<string> history = new List<string>();
        int historyAt;
        string input = "";
        bool focusField;
        Vector2 scroll;
        GUIStyle logStyle, fieldStyle;
        Texture2D bg;

        void Awake()
        {
            Print("Dev console. Type 'help' for commands.");
        }

        void Update()
        {
            var kb = Keyboard.current;
            if (kb == null) return;
            if (kb.backquoteKey.wasPressedThisFrame || kb.f1Key.wasPressedThisFrame) SetOpen(!IsOpen);
            else if (IsOpen && kb.escapeKey.wasPressedThisFrame) SetOpen(false);
            if (IsOpen) { var w = FindFirstObjectByType<IwWalker>(); if (w != null) w.inputEnabled = false; }
        }

        void SetOpen(bool open)
        {
            IsOpen = open;
            var w = FindFirstObjectByType<IwWalker>();
            if (w != null) w.inputEnabled = !open;
            if (open) { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; focusField = true; input = ""; }
            else { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
        }

        void Print(string line) { log.Add(line); if (log.Count > 200) log.RemoveAt(0); scroll.y = float.MaxValue; }

        void OnGUI()
        {
            if (!IsOpen) return;
            if (bg == null) { bg = new Texture2D(1, 1); bg.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.78f)); bg.Apply(); }
            if (logStyle == null)
            {
                int fs = Mathf.Max(14, Screen.height / 60);
                logStyle = new GUIStyle(GUI.skin.label) { fontSize = fs, wordWrap = true, richText = false };
                logStyle.normal.textColor = new Color(0.85f, 0.85f, 0.85f);
                fieldStyle = new GUIStyle(GUI.skin.textField) { fontSize = fs };
            }
            float h = Screen.height * 0.4f, line = fieldStyle.fontSize + 12;
            GUI.DrawTexture(new Rect(0, 0, Screen.width, h), bg);

            var e = Event.current;
            if (e.type == EventType.KeyDown)
            {
                if (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.KeypadEnter) { Submit(); e.Use(); }
                else if (e.keyCode == KeyCode.UpArrow && history.Count > 0) { historyAt = Mathf.Max(0, historyAt - 1); input = history[historyAt]; e.Use(); }
                else if (e.keyCode == KeyCode.DownArrow && history.Count > 0) { historyAt = Mathf.Min(history.Count, historyAt + 1); input = historyAt < history.Count ? history[historyAt] : ""; e.Use(); }
                else if (e.character == '`' || e.character == '^' || e.character == '°' || e.keyCode == KeyCode.F1) e.Use();   // the toggle key types nothing
            }

            GUILayout.BeginArea(new Rect(10, 8, Screen.width - 20, h - line - 16));
            scroll = GUILayout.BeginScrollView(scroll);
            foreach (var l in log) GUILayout.Label(l, logStyle);
            GUILayout.EndScrollView();
            GUILayout.EndArea();

            GUI.SetNextControlName("IwConsoleInput");
            input = GUI.TextField(new Rect(10, h - line - 6, Screen.width - 20, line), input, fieldStyle);
            if (focusField) { GUI.FocusControl("IwConsoleInput"); focusField = false; }
        }

        void Submit()
        {
            string cmd = input.Trim(); input = "";
            if (cmd.Length == 0) return;
            history.Add(cmd); historyAt = history.Count;
            Print("> " + cmd);
            var parts = cmd.Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
            string verb = parts[0].ToLowerInvariant(), arg = parts.Length > 1 ? parts[1].ToLowerInvariant() : null;
            var w = FindFirstObjectByType<IwWalker>();
            switch (verb)
            {
                case "help": case "?":
                    Print("time <day|evening|night>   switch the time of day (same place; key N cycles)");
                    Print("spawn [id]                 list the spawn points, or go to one");
                    Print("pos                        show position and facing");
                    Print("speed <x>                  walk speed multiplier (1 = normal)");
                    Print("fly                        free flight on/off (Space up, Ctrl down, Shift faster)");
                    Print("clock [HH:MM]              show the town clock, or set the time of day (bell / chime / cicadas follow)");
                    Print("bell | chime               ring the bell / play the evening chime now");
                    Print("cicadas on|off             cicadas back / faded out (2 s)");
                    Print("town                       town sound state: clock, voices, gains");
                    Print("hush                       the crickets stop once, to listen to it (switched off in the game)");
                    Print("beats [off|on]             place beats: list with cooldowns, or turn them off / on");
                    Print("beat <id>                  play a place beat now (no zone, window or cooldown test)");
                    Print("trains                     trains in the world, crossing state, the next bells");
                    Print("train east|west [5]        send a train through now (5 = a 5-car set)");
                    foreach (var h in ExtraHelp) Print(h);
                    Print("clear                      clear this log");
                    Print("quit                       close the game");
                    break;
                case "time": case "scene":
                    if (arg == "dusk" || arg == "sunset") arg = "evening";
                    if (arg == "noon" || arg == "afternoon") arg = "day";
                    if (arg == null || !IwSceneKeys.Times.Contains(arg)) { Print("now: " + (IwSceneKeys.CurrentTime() ?? "?") + ". Use: time day | evening | night"); break; }
                    if (arg == IwSceneKeys.CurrentTime()) { Print("already " + arg); break; }
                    if (IwSceneKeys.Load(arg)) { Print("loading " + arg + " ..."); SetOpen(false); }
                    else Print(IwSceneKeys.Suppressed ? "time switching is off in the game (load a save instead)" : arg + " is not in this build");
                    break;
                case "spawn": case "tp":
                    var sps = FindObjectsByType<IwSpawnPoint>(FindObjectsSortMode.None).OrderBy(s => s.id).ToArray();
                    if (arg == null) { Print("spawns: " + string.Join(", ", sps.Select(s => s.id).ToArray())); break; }
                    var sp = sps.FirstOrDefault(s => s.id.ToLowerInvariant() == arg) ?? sps.FirstOrDefault(s => s.id.ToLowerInvariant().StartsWith(arg));
                    if (sp == null || w == null) { Print("no spawn '" + arg + "'"); break; }
                    w.TeleportTo(sp.Feet + Vector3.up * 0.05f, sp.facing, -sp.pitch);
                    Print("at " + sp.id + (string.IsNullOrEmpty(sp.note) ? "" : " (" + sp.note + ")"));
                    break;
                case "pos":
                    if (w == null) { Print("no player"); break; }
                    var p = w.transform.position;
                    Print(string.Format(CultureInfo.InvariantCulture, "x {0:F1}  y {1:F1}  z {2:F1}  (m east / up / north of the origin), facing {3:F0} deg", p.x, p.y, p.z, Mathf.Repeat(w.Yaw, 360f)));
                    break;
                case "speed":
                    float f;
                    if (w == null) { Print("no player"); break; }
                    if (arg == null || !float.TryParse(arg.Replace(',', '.'), NumberStyles.Float, CultureInfo.InvariantCulture, out f) || f <= 0f) { Print("speed is x" + w.speedScale.ToString("0.##", CultureInfo.InvariantCulture) + ". Use: speed 3"); break; }
                    w.speedScale = Mathf.Clamp(f, 0.1f, 20f); Print("speed x" + w.speedScale.ToString("0.##", CultureInfo.InvariantCulture));
                    break;
                case "fly": case "noclip":
                    if (w == null) { Print("no player"); break; }
                    w.fly = arg == "on" ? true : arg == "off" ? false : !w.fly; Print("fly " + (w.fly ? "on (Space up, Ctrl down)" : "off"));
                    break;
                case "clock":
                    float cm;
                    if (arg == null) { Print("clock " + IwTownClock.Format(IwTownClock.Minutes) + " (" + IwTownClock.SourceName + ", day " + Mathf.FloorToInt(IwTownClock.Minutes / IwTownClock.DayMinutes) + "). Use: clock 17:59"); break; }
                    if (!IwTownClock.TryParse(arg, out cm)) { Print("bad time '" + arg + "'. Use: clock HH:MM"); break; }
                    IwTownClock.SetTimeOfDay(cm); Print("clock " + IwTownClock.Format(IwTownClock.Minutes));
                    break;
                case "bell": case "chime":
                    var tsc = IwTownSoundscape.Current;
                    if (tsc == null) { Print("no town soundscape in this scene"); break; }
                    bool played = verb == "bell" ? tsc.PlayBell() : tsc.PlayChime();
                    Print(played ? verb + " playing" : "no " + verb + " clip (or no bell anchor)");
                    break;
                case "cicadas":
                    var csc = IwTownSoundscape.Current;
                    if (csc == null) { Print("no town soundscape in this scene"); break; }
                    if (arg != "on" && arg != "off") { Print("cicadas are " + (csc.CicadasSuppressed ? "off" : "on") + ". Use: cicadas on | off"); break; }
                    csc.SetCicadasSuppressed(arg == "off", 2f); Print("cicadas " + arg);
                    break;
                case "hush":
                    var hsc = IwTownSoundscape.Current;
                    Print(hsc != null && hsc.Hush() ? "the crickets stop (off in the game: town_sound.json, hush)" : "no crickets now");
                    break;
                case "town":
                    var town = IwTownSoundscape.Current;
                    if (town == null) { Print("no town soundscape in this scene (clock " + IwTownClock.Format(IwTownClock.Minutes) + ")"); break; }
                    foreach (var tl in town.Describe().Split('\n')) Print(tl);
                    break;
                case "beats": case "beat":
                    var bd = IwBeatDirector.Current;
                    if (bd == null) { Print("no place beats in this scene"); break; }
                    if (verb == "beats" && (arg == "off" || arg == "on")) { bd.active = arg == "on"; Print("place beats " + arg); break; }
                    if (verb == "beat")
                    {
                        int bi = arg != null ? bd.IndexOf(parts[1]) : -1;
                        if (bi < 0) { Print("no beat '" + (arg ?? "") + "'. Type 'beats' for the list."); break; }
                        Print(bd.Fire(bi) ? "playing " + parts[1] : "no free voice or clip for " + parts[1]);
                        break;
                    }
                    Print("place beats " + (bd.active ? "on" : "off") + (IwBeatDirector.Suppressed ? " (quiet: story / menu)" : "") + ", clock " + IwTownClock.Format(IwTownClock.Minutes));
                    for (int bi = 0; bi < bd.Count; bi++)
                    {
                        var bdef = bd.Def(bi);
                        Print(string.Format(CultureInfo.InvariantCulture, "{0,-16} {1,-8} {2}-{3}  cooldown {4:F0} s{5}", bdef.id, bdef.category,
                            bdef.window.Length > 0 ? bdef.window[0] : "", bdef.window.Length > 1 ? bdef.window[1] : "", bd.CooldownLeft(bi), bd.Playing(bi) ? "  playing" : ""));
                    }
                    break;
                case "trains": case "train":
                    var tsys = IwTrainSystem.Current;
                    if (tsys == null) { Print("no trains in this scene"); break; }
                    if (verb == "train")
                    {
                        if (arg != "east" && arg != "west") { Print("Use: train east | west [5]"); break; }
                        bool five = parts.Length > 2 && parts[2] == "5";
                        tsys.ForceTrain(arg == "east" ? 0 : 1, five ? 1 : 0, false);
                        Print((five ? "5-car " : "6-car ") + arg + "bound train coming (enters the line in 2 s)");
                        break;
                    }
                    foreach (var tl in tsys.Describe().Split('\n')) Print(tl);
                    break;
                case "clear": log.Clear(); break;
                case "quit": case "exit": Application.Quit(); break;
                default:
                    {
                        string rest = cmd.Length > parts[0].Length ? cmd.Substring(parts[0].Length).Trim() : "";
                        string[] lines = null;
                        for (int i = 0; i < Extra.Count && lines == null; i++) lines = Extra[i](verb, rest);
                        if (lines != null) foreach (var l in lines) Print(l);
                        else Print("unknown command '" + verb + "'. Type 'help'.");
                    }
                    break;
            }
        }
    }
}
