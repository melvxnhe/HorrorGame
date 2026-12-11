// IwDevConsole.cs  -  a small developer console for the world player (DECISIONS W33). Debug tooling, story-neutral, no game logic.
//   Open / close: the key left of 1 (` on US, ^ on German keyboards; the Input System reads the key position) or F1. Esc closes.
//   Commands: help, time <day|evening|night>, spawn [id], pos, speed <x>, fly, clear, quit. Up / Down recall earlier lines.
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
                case "clear": log.Clear(); break;
                case "quit": case "exit": Application.Quit(); break;
                default: Print("unknown command '" + verb + "'. Type 'help'."); break;
            }
        }
    }
}
