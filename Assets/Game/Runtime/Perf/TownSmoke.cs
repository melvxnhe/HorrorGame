// TownSmoke.cs  -  a scripted evening in the town in the game player, from the main menu on (findings FR 15-2, 13-18; the town's counterpart of
// RailSmoke). Started by the command-line flag -townSmoke, only in a build with the dev tools (-ftfDev) or the Editor; never part of a scene.
// It plays through a virtual keyboard and mouse: every use, ride, menu, app and save goes the way a player's key press goes. Only the way
// between two places is a teleport, and the view is turned towards what is used next. Steps, in this order (-townSmokeSteps picks some):
//   menu      first-launch cards, title, New Game, loading card, play            (TownSmoke.Foot.cs)
//   start     17:58 in the evening town, money, first autosave; mouse look, walk, sprint, crouch
//   phone     message read and answered, a clip liked, destination and route on the map, walking with the phone in hand
//   bus       the last one, 18:17 from the museum (so before the slow steps): get on, card, stop button, get off at 本町三丁目, fare (TownSmoke.Ride.cs)
//   bike      unlock, ride along the lane, bell, phone / pockets / pause while riding, get off, parked
//   taxi      called from the map, get in, choose, ride (phone, pockets, pause in the seat), pay, get out, receipt
//   cafe      in through the automatic doors, staff doors, the locker, a notice read and kept, the apron, the pockets list
//   hand      the phone in the hand at a door: the line names the door, one E puts the phone away and uses it (also in the bus and taxi steps)
//   save      the staff-room bench, slot 1
//   pause     Esc, a setting changed and stored, resume; clock and sounds stand still meanwhile
//   leave     "Return to title" says that it saves, does, and Continue goes on at the same place and minute
//   scooter   sign-up with the quiz, rent, ride, back into a slot, photo, receipt
//   skip      a skip past 19:20 (the scene stays), slot 2
//   load      slot 2 from the pause menu -> the night town, slot 1 -> the evening town; what was saved is what is there
//   station   into the station by the town's edge, and back
//   chime     17:00 on the clock: the town chime sounds
//   midnight  23:59 -> 00:00: the day counts on
// After every step: free play, no fade, no pause, no overlay left, all key maps on, ride loops silent, the clock moved by its own rule only, no
// exception, the player can walk. A step that fails or takes too long is left for a safe state, so one run reports everything.
//   FTF-SMOKE PASS|FAIL <step>: <what> ...      FTF-SMOKE total n PASS, m FAIL      exit code 0 (all pass) / 1 / 2 (never got into the game)
// Saves and settings go to a folder of their own (never the player's). Flags (optional):
//   -townSmokeSteps a,b,c   -townSmokeSpeed k (Time.timeScale, default 3)   -townSmokeOut <dir> (default: the temp folder)
//   -townSmokeLimit k (all time limits x k; default 1 without a picture, 8 with one)
// Run: Tools/game/town_smoke.sh (Linux player, -batchmode -nographics).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using Kb = UnityEngine.InputSystem.Key;

namespace Game
{
    public sealed partial class TownSmoke : MonoBehaviour
    {
        public const string Flag = "-townSmoke";

        sealed class Step { public string name; public Func<IEnumerator> run; public float limit; }

        int pass, fail, stepFails;
        float speed = 3f, limitScale = 1f;
        string step = "boot", doing = "";
        string only;
        readonly List<string> failed = new List<string>();
        SaveData checkpoint;                          // the state after the last step: what a failed step falls back to
        Keyboard keys; Mouse mouse;                   // virtual devices: the game reads its real actions
        bool got;                                     // result of the last wait
        int exceptions; string firstException;
        float skipped;                                // game minutes skipped in this step (GameState.Skipped)
        bool clockSet;                                // the step set or loaded the clock: its rule is not checked
        bool audible;                                 // sounds run in this player (a machine without any sound output may not play them)

        // ================================================================== start
#if GAME_DEV || DEVELOPMENT_BUILD || UNITY_EDITOR
        /// <summary>Before anything reads a setting or a save: both live in a folder of this run.</summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterAssembliesLoaded)]
        static void OwnFolder()
        {
            var a = Environment.GetCommandLineArgs();
            if (Array.IndexOf(a, Flag) < 0) return;
            string dir = Path.Combine(PerfWalk.Arg(a, "-townSmokeOut") ?? Path.GetTempPath(), "town_smoke_run");
            if (Directory.Exists(dir)) Directory.Delete(dir, true);
            Directory.CreateDirectory(Path.Combine(dir, "saves"));
            SaveSystem.DirectoryOverride = Path.Combine(dir, "saves");
            GameSettings.PathOverride = Path.Combine(dir, "settings.json");
            string steps = PerfWalk.Arg(a, "-townSmokeSteps");
            if (!string.IsNullOrEmpty(steps) && !Wants(steps, "menu"))      // without the menu step nobody clicks through the first-launch cards
                File.WriteAllText(GameSettings.PathOverride, JsonUtility.ToJson(new GameSettings { firstLaunchDone = true }));
            Debug.Log("FTF-SMOKE INFO boot: saves and settings in " + dir);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = Environment.GetCommandLineArgs();
            if (Array.IndexOf(a, Flag) < 0 || FindFirstObjectByType<TownSmoke>() != null) return;
            var go = new GameObject("TownSmoke");
            DontDestroyOnLoad(go);
            var s = go.AddComponent<TownSmoke>();
            s.only = PerfWalk.Arg(a, "-townSmokeSteps");
            float k;
            if (Number(PerfWalk.Arg(a, "-townSmokeSpeed"), out k)) s.speed = k;
            s.limitScale = Number(PerfWalk.Arg(a, "-townSmokeLimit"), out k) ? k : SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null ? 1f : 8f;
        }
#endif
        static bool Number(string s, out float k) { return float.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out k) && k > 0f; }
        static bool Wants(string list, string name) { return string.IsNullOrEmpty(list) || Array.IndexOf(list.Split(','), name) >= 0; }

        void Start() { StartCoroutine(Run()); }
        void OnEnable() { Application.logMessageReceived += OnLog; GameState.Skipped += OnSkipped; BikeRider.BellRung += OnBell; }
        void OnDisable() { Application.logMessageReceived -= OnLog; GameState.Skipped -= OnSkipped; BikeRider.BellRung -= OnBell; }
        void OnSkipped(float minutes) { skipped += minutes; }
        void OnLog(string text, string stack, LogType type)
        {
            if (type != LogType.Exception && type != LogType.Assert) return;
            exceptions++;
            if (firstException == null) { int nl = string.IsNullOrEmpty(stack) ? -1 : stack.IndexOf('\n'); firstException = text + " < " + (nl > 0 ? stack.Substring(0, nl) : stack); }
        }

        // ================================================================== report
        static string F(float v, string f = "0.0") { return v.ToString(f, CultureInfo.InvariantCulture); }
        static string P(Vector3 v) { return "(" + F(v.x) + ", " + F(v.y) + ", " + F(v.z) + ")"; }
        void Say(string kind, string s) { Debug.Log("FTF-SMOKE " + kind + " " + step + ": " + s); }
        void Note(string s) { Say("INFO", s); }
        bool Check(string what, bool ok, string detail = "")
        {
            if (ok) pass++; else { fail++; stepFails++; failed.Add(step + ": " + what); }
            Say(ok ? "PASS" : "FAIL", what + (string.IsNullOrEmpty(detail) ? "" : " [" + detail + "]") + (ok ? "" : "  <<  " + Where()));
            return ok;
        }

        /// <summary>Everything that explains a failure, in one line.</summary>
        string Where()
        {
            var g = GameRoot.I; var p = Player;
            if (g == null || p == null) return "no game root or player, doing '" + doing + "'";
            var m = MenuController.Current; var t = TaxiDirector.Current; var b = BusDirector.Current;
            return "doing '" + doing + "', " + g.sceneKey + " " + GameState.ClockText() + ", mode " + g.Mode + ", at " + P(p.transform.position) + " yaw " + F(p.Yaw, "0")
                 + ", phone " + g.PhoneMode + (g.Inspecting ? ", inspecting" : "") + (g.PocketsOpen ? ", pockets open" : "") + (g.UiModal ? ", modal" : "") + (g.Riding ? ", riding" : "")
                 + (g.InCar ? ", in a car" : "") + (g.CarTransition ? ", car fade" : "") + ", prompt '" + Line + "'" + (m != null && m.Top != null ? ", menu page " + m.Top.pageId : "")
                 + (t != null && t.Phase != TaxiPhase.Idle ? ", taxi " + t.Phase : "") + (b != null && b.Phase != BusPhase.Idle ? ", bus " + b.Phase : "")
                 + ", cash " + IcCard.Cash + ", card " + IcCard.Balance + ", timeScale " + F(Time.timeScale);
        }

        // ================================================================== the game as the steps see it
        static GameRoot G { get { return GameRoot.I; } }
        static string Key { get { return GameRoot.I != null ? GameRoot.I.sceneKey : ""; } }
        static GamePlayer Player { get { return InteractionUtil.Player(); } }
        static Interactor Hands { get { return GameRoot.I != null ? GameRoot.I.Get<Interactor>() : null; } }
        static string Line { get { var h = Hands; return h != null && h.PromptLine != null ? h.PromptLine : ""; } }
        static float Clock { get { return GameState.Data.clockMinutes; } }
        const string PhoneAway = "   (puts the phone away)";                          // the end of a line while the phone is in the hand (FR-240)
        static bool Free { get { var g = GameRoot.I; return g != null && g.Mode == GameMode.Playing && Player != null && g.MoveAllowed && g.InteractAllowed; } }
        static bool SafeTrue(Func<bool> f) { try { return f(); } catch (Exception) { return false; } }

        // ================================================================== waiting. `yield return` of these; the result is in `got`
        /// <summary>Until the condition holds, at most so many seconds of game time (real time while the game is paused or in a menu).</summary>
        IEnumerator Until(string what, Func<bool> f, float seconds)
        {
            doing = what; float t = 0f; got = false;
            while (!SafeTrue(f))
            {
                if (t > seconds) yield break;
                t += Time.timeScale > 0f ? Time.deltaTime : Capped;
                yield return null;
            }
            got = true;
        }
        /// <summary>The same in the time of the game's fades and cards: real seconds, at most 0.1 s per frame.</summary>
        IEnumerator UntilReal(string what, Func<bool> f, float seconds)
        {
            doing = what; float t = 0f; got = false;
            while (!SafeTrue(f)) { if (t > seconds) yield break; t += Capped; yield return null; }
            got = true;
        }
        static float Capped { get { return Mathf.Min(Time.unscaledDeltaTime, 0.1f); } }
        IEnumerator Wait(float seconds) { float t = 0f; while (t < seconds) { t += Time.timeScale > 0f ? Time.deltaTime : Capped; yield return null; } }
        IEnumerator Frames(int n) { for (int i = 0; i < n; i++) yield return null; }

        // ================================================================== keys and mouse
        readonly List<Kb> held = new List<Kb>();
        void Send() { InputSystem.QueueStateEvent(keys, new KeyboardState(held.ToArray())); }
        void Hold(Kb k, bool down) { if (held.Contains(k) == down) return; if (down) held.Add(k); else held.Remove(k); Send(); }
        void Release() { held.Clear(); if (keys != null) Send(); }
        IEnumerator Press(Kb k) { Hold(k, true); yield return null; yield return null; Hold(k, false); yield return null; yield return null; }
        IEnumerator MoveMouse(Vector2 counts) { InputSystem.QueueStateEvent(mouse, new MouseState { delta = counts }); yield return null; yield return null; yield return null; }

        /// <summary>Waits for a prompt that says this, then presses its key: what the line says is what the press must do (13-11).</summary>
        IEnumerator PressAt(string prompt, float seconds)
        {
            yield return Until("the prompt \"" + prompt + "\"", () => Line.Contains(prompt), seconds);
            bool shown = got; string line = Line;
            if (!Check("the prompt says \"" + prompt + "\"", shown && line.StartsWith("E"), line)) { got = false; yield break; }
            yield return Press(Kb.E);
            got = true;
        }

        // ================================================================== moving
        static float YawTo(Vector3 from, Vector3 to) { var d = to - from; return Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; }
        static float Flat(Vector3 a, Vector3 b) { a.y = b.y = 0f; return Vector3.Distance(a, b); }

        void Stand(Vector3 feet, float yaw)
        {
            RaycastHit h;                               // the traffic layer is no ground
            if (Physics.Raycast(feet + Vector3.up * 1.2f, Vector3.down, out h, 4f, ~(1 << BikeRider.VehicleLayer), QueryTriggerInteraction.Ignore)) feet.y = h.point.y + 0.02f;
            Player.Teleport(feet, yaw, 0f);
        }

        static readonly Collider[] around = new Collider[24];
        /// <summary>The whole player fits there, above what he steps over: with less room he stands wedged and cannot walk away.</summary>
        static bool Room(Vector3 feet)
        {
            var p = Player; float r = p.radius + p.Controller.skinWidth;
            int n = Physics.OverlapCapsuleNonAlloc(feet + Vector3.up * (p.Controller.stepOffset + r), feet + Vector3.up * (p.standHeight - r), r, around, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (!around[i].transform.IsChildOf(p.transform)) return false;
            return true;
        }
        static Vector3 CentreOf(Component c)
        {
            var col = c.GetComponent<Collider>(); if (col == null || !col.enabled) foreach (var k in c.GetComponentsInChildren<Collider>()) if (k.enabled) { col = k; break; }
            return col != null ? col.bounds.center : c.transform.position;
        }

        /// <summary>Stands the player somewhere free around a thing, on the floor at floorY, so that his own view ray picks it (the Interactor's
        /// answer, not ours), and looks at it. got = it is the target now.</summary>
        IEnumerator FaceTarget(Interactable it, float floorY)
        {
            doing = "stand before " + (it != null ? it.name : "nothing"); got = false;
            if (it == null) yield break;
            Vector3 c = CentreOf(it); float yaw0 = it.transform.eulerAngles.y;
            foreach (float d in new[] { 0.9f, 1.25f, 1.6f, 0.65f })
                for (int k = 0; k < 12; k++)
                {
                    float a = yaw0 + ((k + 1) / 2) * 30f * (k % 2 == 0 ? 1f : -1f);
                    Vector3 feet = c + Quaternion.Euler(0f, a, 0f) * Vector3.forward * d; feet.y = floorY;
                    RaycastHit h;
                    if (!Physics.Raycast(feet + Vector3.up * 0.9f, Vector3.down, out h, 1.4f, ~0, QueryTriggerInteraction.Ignore) || Mathf.Abs(h.point.y - floorY) > 0.25f) continue;
                    feet.y = h.point.y + 0.02f;
                    if (!Room(feet)) continue;
                    var p = Player;
                    p.Teleport(feet, YawTo(feet, c), 0f);
                    yield return null;
                    var e = p.Eye.position; float run = Flat(e, c);
                    p.SetLook(YawTo(e, c), -Mathf.Atan2(c.y - e.y, Mathf.Max(0.05f, run)) * Mathf.Rad2Deg);
                    yield return null; yield return null;
                    if (Hands.Current == it) { got = true; yield break; }
                }
        }
        static T ById<T>(string id) where T : Component
        {
            foreach (var pid in FindObjectsByType<GamePersistentId>(FindObjectsSortMode.None)) if (pid.id == id) { var c = pid.GetComponent<T>(); if (c != null) return c; }
            return null;
        }
        /// <summary>Finds a thing by its save id, stands before it and presses E.</summary>
        IEnumerator UseById(string id, float floorY)
        {
            var it = ById<Interactable>(id);
            yield return FaceTarget(it, floorY);
            if (!Check("the view finds '" + id + "'", got, it == null ? "not in the scene" : P(it.transform.position) + ", in view: " + (Hands.Current != null ? Hands.Current.name : "nothing"))) { got = false; yield break; }
            yield return Press(Kb.E);
            got = true;
        }

        // ================================================================== the run
        List<Step> Steps()
        {
            return new List<Step>
            {
                new Step { name = "menu", run = MenuStep, limit = 90f }, new Step { name = "start", run = StartStep, limit = 60f },
                new Step { name = "phone", run = PhoneStep, limit = 90f }, new Step { name = "bus", run = BusStep, limit = 300f },
                new Step { name = "bike", run = BikeStep, limit = 90f }, new Step { name = "taxi", run = TaxiStep, limit = 300f },
                new Step { name = "cafe", run = CafeStep, limit = 90f }, new Step { name = "hand", run = HandStep, limit = 30f }, new Step { name = "save", run = () => SaveStep(1), limit = 45f },
                new Step { name = "pause", run = PauseStep, limit = 60f }, new Step { name = "leave", run = LeaveStep, limit = 120f }, new Step { name = "scooter", run = ScooterStep, limit = 120f },
                new Step { name = "skip", run = SkipStep, limit = 60f }, new Step { name = "load", run = LoadStep, limit = 120f },
                new Step { name = "station", run = StationStep, limit = 120f }, new Step { name = "chime", run = ChimeStep, limit = 45f },
                new Step { name = "midnight", run = MidnightStep, limit = 60f },
            };
        }

        IEnumerator Run()
        {
            float t0 = Time.realtimeSinceStartup;
            Application.runInBackground = true;
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) Application.targetFrameRate = 60;      // game time as on a PC
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            keys = InputSystem.AddDevice<Keyboard>("TownSmokeKeyboard"); mouse = InputSystem.AddDevice<Mouse>("TownSmokeMouse");
            var steps = Steps();
            if (!string.IsNullOrEmpty(only))
            {
                foreach (var n in only.Split(',')) if (!steps.Exists(s => s.name == n)) { Say("FAIL", "no step '" + n + "'; there are " + string.Join(",", steps.ConvertAll(s => s.name))); Quit(2); yield break; }
                steps.RemoveAll(s => !Wants(only, s.name));
            }
            yield return Until("the game to boot into the title", () => G != null && Player != null && MenuController.Current != null && G.Mode == GameMode.Menu, 120f * limitScale);
            if (!got) { Check("the game boots into its menu", false); Quit(2); yield break; }
            GameSettings.Current.pauseOnFocusLoss = false;                                 // a virtual screen may never give the window its focus
            yield return ProbeAudio();
            Note("speed x" + F(speed) + ", limits x" + F(limitScale) + ", " + SystemInfo.graphicsDeviceType + ", sound " + (audible ? "on" : "off (its checks are left out)") + ", " + steps.Count + " steps, build " + BuildInfo.Label);

            if (steps[0].name != "menu") { NewGameByTool(); yield return Frames(10); checkpoint = SaveSystem.Instance.Capture(SaveKind.Manual, 3, "smoke"); }
            for (int i = 0; i < steps.Count; i++) yield return RunStep(steps[i], i + 1, steps.Count);

            step = "total";
            foreach (var f in failed) Debug.Log("FTF-SMOKE FAILED " + f);
            Debug.Log("FTF-SMOKE total " + pass + " PASS, " + fail + " FAIL in " + steps.Count + " steps, " + F((Time.realtimeSinceStartup - t0) / 60f) + " min");
            Quit(fail == 0 ? 0 : 1);
        }

        IEnumerator ProbeAudio()
        {
            var src = gameObject.AddComponent<AudioSource>(); var clip = AudioClip.Create("probe", 48000, 1, 48000, false);
            src.clip = clip; src.volume = 0f; src.loop = true; src.Play();
            for (float t = 0f; t < 1f && !audible; t += Capped) { yield return null; audible = src.isPlaying && src.timeSamples > 0; }
            Destroy(src); Destroy(clip);
        }

        /// <summary>One step inside its time limit. The step runs on a stack of its own, so that a step that hangs or throws can be dropped with
        /// everything it had started.</summary>
        IEnumerator RunStep(Step s, int n, int of)
        {
            step = s.name; stepFails = 0; exceptions = 0; firstException = null; skipped = 0f; clockSet = false; doing = "begin";
            int pass0 = pass; float r0 = Time.realtimeSinceStartup, g0 = Time.time, c0 = Clock;
            Debug.Log("FTF-SMOKE STEP " + n + "/" + of + " " + s.name + ": " + Where());
            var stack = new Stack<IEnumerator>(); stack.Push(s.run());
            bool dropped = false;
            while (stack.Count > 0)
            {
                bool more; string thrown = null;
                try { more = stack.Peek().MoveNext(); } catch (Exception e) { more = false; thrown = e.GetType().Name + ": " + e.Message + " < " + FirstLine(e.StackTrace); }
                if (thrown != null) { Check("the step runs to its end", false, thrown); dropped = true; break; }
                if (!more) { stack.Pop(); continue; }
                var inner = stack.Peek().Current as IEnumerator;
                if (inner != null) { stack.Push(inner); continue; }
                if (Time.realtimeSinceStartup - r0 > s.limit * limitScale) { Check("the step ends within " + F(s.limit * limitScale, "0") + " s", false); dropped = true; break; }
                yield return null;
            }
            Release();
            if (!dropped) yield return After(g0, c0);
            if (exceptions > 0) Check("no exception in the log", false, exceptions + ", first: " + firstException);
            if (dropped || !Clean) yield return Safe();
            checkpoint = Free ? SaveSystem.Instance.Capture(SaveKind.Manual, 3, "smoke") : checkpoint;
            Debug.Log("FTF-SMOKE DONE " + s.name + ": " + (pass - pass0) + " PASS, " + stepFails + " FAIL, " + F(Time.realtimeSinceStartup - r0, "0") + " s, clock " + GameState.ClockText());
        }
        static string FirstLine(string s) { if (string.IsNullOrEmpty(s)) return ""; int i = s.IndexOf('\n'); return (i > 0 ? s.Substring(0, i) : s).Trim(); }

        // ================================================================== after every step
        /// <summary>The state every step must leave behind (15-2). g0, c0: game time and clock when it began.</summary>
        IEnumerator After(float g0, float c0)
        {
            yield return UntilReal("free play after the step", () => Free && FadeLeft() == null && !G.Riding && !G.InCar && !G.CarTransition, 8f);
            Check("afterwards: free play, nothing open", Free && !G.Riding && !G.InCar && !G.CarTransition && !G.Frozen && !G.PhoneLocked && G.PhoneMode == PhoneState.Down);
            if (Player == null) yield break;
            string fade = FadeLeft();
            Check("afterwards: no fade left", fade == null, fade);
            Check("afterwards: not paused", Mathf.Abs(Time.timeScale - speed) < 0.01f && !AudioListener.pause, "timeScale " + F(Time.timeScale) + ", listener paused " + AudioListener.pause);
            Check("afterwards: all key maps on", GameInput.PlayerMap.enabled && GameInput.RideMap.enabled && GameInput.UiMap.enabled,
                  "Player " + GameInput.PlayerMap.enabled + ", Ride " + GameInput.RideMap.enabled + ", UI " + GameInput.UiMap.enabled);
            yield return Until("ride sounds to end", () => Loops() == "", 3f);
            Check("afterwards: no ride sound left", got, Loops());
            float moved = Clock - c0 - skipped, most = (Time.time - g0) / 60f;
            if (!clockSet) Check("the clock moved by its own rule", moved >= -0.01f && moved <= most + 0.1f, F(moved, "0.00") + " min in " + F(most, "0.00") + " min of play" + (skipped > 0f ? ", skipped " + F(skipped) : ""));
            // the player really walks: ahead or, before a wall, another way
            var p = Player; Vector3 at = p.transform.position; bool walks = false;
            foreach (var k in new[] { Kb.W, Kb.S, Kb.A, Kb.D })
            {
                Hold(k, true);
                yield return Until("walk with " + k, () => Flat(p.transform.position, at) > 0.25f, 1.5f);
                Hold(k, false); walks |= got; yield return Frames(3);
                if (walks) break;
            }
            Check("afterwards: the player can walk", walks, "from " + P(at) + " to " + P(p.transform.position) + ", controller " + p.Controller.enabled);
        }

        static string FadeLeft()
        {
            foreach (var f in FindObjectsByType<FtfScreenFade>(FindObjectsSortMode.None)) if (f.isActiveAndEnabled && f.Alpha > 0.02f) return f.name + " " + F(f.Alpha, "0.00");
            return null;
        }
        /// <summary>The loops of the player's own rides that can be heard: silent once nobody rides.</summary>
        static string Loops()
        {
            string s = "";
            foreach (var t in new[] { typeof(BikeAudio), typeof(ShareAudio), typeof(TransitAudio), typeof(CarCabinAudio) })
                foreach (var c in FindObjectsByType(t, FindObjectsSortMode.None))
                    foreach (var a in ((Component)c).GetComponentsInChildren<AudioSource>()) if (a.loop && a.isPlaying && a.volume > 0.01f) s += (s == "" ? "" : ", ") + t.Name + "/" + a.name + " " + F(a.volume, "0.00");
            return s;
        }

        // ================================================================== the safe state after a failure
        /// <summary>Free play with nothing of the step still going on: the next step can start from here.</summary>
        bool Clean
        {
            get
            {
                var t = TaxiDirector.Current; var b = BusDirector.Current;
                return Free && FadeLeft() == null && Mathf.Abs(Time.timeScale - speed) < 0.01f && !AudioListener.pause && !G.Riding && !G.InCar && !G.CarTransition
                    && (t == null || t.Phase == TaxiPhase.Idle) && (b == null || b.Phase == BusPhase.Idle);
            }
        }

        void NewGameByTool()
        {
            GameState.NewGame("evening", SaveData.StartClock);
            MenuController.Current.ToolEnterPlay();
            Time.timeScale = speed;
        }

        IEnumerator Safe()
        {
            Release();
            yield return UntilReal("a running load to end", () => G != null && Player != null && !GameSession.IsLoading && G.Mode != GameMode.Loading && G.Mode != GameMode.Boot, 60f);
            if (G == null || Player == null) { Check("a safe state after the failure", false); yield break; }
            if (Player.OnBike) Player.rider.ForceDismount(null, true);
            var taxi = TaxiDirector.Current; if (taxi != null && taxi.Phase != TaxiPhase.Idle) taxi.Cancel();
            AudioListener.pause = false;
            var m = MenuController.Current; if (m != null) m.ToolEnterPlay();
            G.SetUiModal(false);
            if (checkpoint != null) SaveSystem.Instance.Load(checkpoint); else if (Key == "evening") NewGameByTool();
            yield return UntilReal("the safe state", () => G != null && Player != null && !GameSession.IsLoading && G.Mode == GameMode.Playing, 60f);
            foreach (var f in FindObjectsByType<FtfScreenFade>(FindObjectsSortMode.None)) f.Alpha = 0f;
            Time.timeScale = speed;
            yield return Frames(5);
            Note("safe state: " + Where());
        }

        void Quit(int code)
        {
            Debug.Log("FTF-SMOKE quit " + code);
            Application.Quit(code);
        }
    }
}
