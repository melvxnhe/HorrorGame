// RailSmoke.cs  -  a scripted ride through every rail scene in the game player (Design/Train/BUILD_PROMPT.md R7 "playthrough flow").
// Started by the command-line flag -railSmoke (never part of a scene, like PerfWalk). It plays what a player does, with the real
// scene loads, the real platform trains and the real ride controller, only skipping the walking between spots by teleports:
//   1. 岩槻 station, evening: straight up from the town side to the hall, card in at a gate reader (step in, step back, go through), stand
//      on the island, board the next eastbound train when its doors are open;
//   2. pull-out -> the carriage scene (cruise: scenery moving, LCD text, free walking, a seat until the end) -> 東岩槻, pull-in, doors open
//      on time, the player stands and walks;
//   3. card out at 東岩槻 (157 yen), card in again, the bench (keys while the phone or the pockets are open, a load in place, the wait),
//      board the westbound train it waited for back to 岩槻, card out (157 yen);
//   4. walk into the station's town edge -> the town at "fromstation"; walk into the town's station edge -> the station at "fromtown";
//      the edge of a player who stands in it from the start; a called taxi from the museum ends in the station; at 20:00 the same ways
//      lead to the night scenes; an autosave follows a train trip and the station taxi;
//   5. the track-bed rescue, the taxi after the last train, and a load / the way to the title during a pull-out.
// The scenes expected follow the game clock (GameScenes.TimeForClock), as the game's own loads do.
// Every step prints "RAIL-SMOKE PASS|FAIL ..." to the player log, then "RAIL-SMOKE total n PASS, m FAIL" and the player quits with
// exit code 0 (all pass) or 1. Saves go to a folder of the run, never to the player's (SaveSystem.DirectoryOverride). Flags (optional):
//   -railSmokeClock HH:MM   start clock (default 18:50)     -railSmokeSpeed k   Time.timeScale for the run (default 3)
// Run: Tools/game/rail_smoke.sh (Linux player, -batchmode -nographics).
using System;
using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using Kb = UnityEngine.InputSystem.Key;

namespace Game
{
    public sealed class RailSmoke : MonoBehaviour
    {
        int pass, fail;
        float startClock = 18 * 60 + 50, speed = 3f;
        RailTimetable tt;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = Environment.GetCommandLineArgs();
            if (Array.IndexOf(a, "-railSmoke") < 0 || FindFirstObjectByType<RailSmoke>() != null) return;
            var go = new GameObject("RailSmoke");
            DontDestroyOnLoad(go);
            var s = go.AddComponent<RailSmoke>();
            var c = Arg(a, "-railSmokeClock");
            if (!string.IsNullOrEmpty(c)) { var p = c.Split(':'); int h, m; if (p.Length == 2 && int.TryParse(p[0], out h) && int.TryParse(p[1], out m)) s.startClock = h * 60 + m; }
            float k; if (float.TryParse(Arg(a, "-railSmokeSpeed"), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out k) && k > 0f) s.speed = k;
        }

        static string Arg(string[] a, string key) { int i = Array.IndexOf(a, key); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }

        void Start() { StartCoroutine(Run()); }

        void Log(string s) { Debug.Log("RAIL-SMOKE " + s); }
        bool Check(string what, bool ok, string detail = "")
        {
            if (ok) pass++; else fail++;
            Log((ok ? "PASS " : "FAIL ") + what + (string.IsNullOrEmpty(detail) ? "" : ": " + detail));
            return ok;
        }

        static string Key { get { return GameRoot.I != null ? GameRoot.I.sceneKey : ""; } }
        static GamePlayer Player { get { return InteractionUtil.Player(); } }
        static string Clock { get { return RailTimetable.Hhmm(RailStation.Now); } }
        // the scene keys the clock asks for now (FR-2)
        static string TownKey() { return GameScenes.Town(RailTravel.TimeIn()); }
        static string IwatsukiKey() { return GameScenes.Station(RailNames.Iwatsuki, RailTravel.TimeIn()); }
        static string HigashiKey() { return GameScenes.Station(RailNames.Higashi, RailTravel.TimeIn()); }
        static string CarriageKey() { return GameScenes.Train(RailTravel.TimeIn()); }

        Keyboard keys;                               // a virtual keyboard: the bench reads the real actions
        IEnumerator Press(Kb k)
        {
            InputSystem.QueueStateEvent(keys, new KeyboardState(k));
            yield return null; yield return null;
            InputSystem.QueueStateEvent(keys, new KeyboardState());
            yield return null; yield return null;
        }

        /// <summary>Waits until <paramref name="until"/> holds, at most <paramref name="gameSeconds"/> of scaled time. False on timeout.</summary>
        IEnumerator WaitFor(Func<bool> until, float gameSeconds, Action<bool> done)
        {
            float t = 0f;
            while (!SafeTrue(until))
            {
                if (t > gameSeconds) { done(false); yield break; }
                t += Time.unscaledDeltaTime * speed;
                yield return null;
            }
            done(true);
        }
        static bool SafeTrue(Func<bool> f) { try { return f(); } catch (Exception) { return false; } }

        IEnumerator WaitScene(Func<string> key, float gameSeconds, Action<bool> done)
        {
            bool ok = false;
            yield return WaitFor(() => Key == key() && Player != null && !GameSession.IsLoading && GameRoot.I.Mode == GameMode.Playing, gameSeconds, r => ok = r);
            if (ok) { yield return null; yield return null; yield return null; }   // the scene's Starts (RideController waits two frames)
            done(ok);
        }

        IEnumerator Run()
        {
            Log("start, clock " + RailTimetable.Hhmm(RailTimetable.ServiceSeconds(startClock)) + ", speed x" + speed);
            while (GameRoot.I == null || Player == null) yield return null;
            // saves go to a folder of this run (the autosave after a trip is one of the checks); no key hints in between
            string dir = System.IO.Path.Combine(Application.temporaryCachePath, "rail_smoke_saves");
            if (System.IO.Directory.Exists(dir)) System.IO.Directory.Delete(dir, true);
            SaveSystem.DirectoryOverride = dir; FirstHints.Suppressed = true;
            GameSettings.Current.pauseOnFocusLoss = false;
            Application.runInBackground = true;
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) Application.targetFrameRate = 60;

            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            keys = InputSystem.AddDevice<Keyboard>("RailSmokeKeyboard");

            string iw = GameScenes.Station(RailNames.Iwatsuki, "evening");
            if (Key != iw)
            {
                SceneManager.LoadScene(GameScenes.PathOf(iw));
                while (Key != iw || Player == null) yield return null;
                yield return null; yield return null;
            }
            tt = RailStation.Current != null ? RailStation.Current.Timetable : null;
            if (!Check("station scene has a RailStation and a timetable", tt != null, Key)) { yield return Quit(); yield break; }

            // ---- 1. Iwatsuki: next eastbound train at least 3 minutes away; start 150 s before it arrives (the way up and the gate take a minute)
            var eb = tt.Next(RailNames.Iwatsuki, 0, RailTimetable.ServiceSeconds(startClock) + 180.0);
            if (!Check("an eastbound train after the start clock", eb.valid, eb.valid ? "run " + eb.run + " arr " + RailTimetable.Hhmm(eb.arr) + " dep " + RailTimetable.Hhmm(eb.dep) + " to " + eb.dest : "")) { yield return Quit(); yield break; }
            GameState.NewGame(iw, (float)(RailTimetable.ToMinuteOfDay(eb.arr - 150.0)));
            var menus = GameRoot.I.Get<MenuController>();
            if (menus != null) menus.ToolEnterPlay(); else GameRoot.I.SetMode(GameMode.Playing);
            Time.timeScale = speed;
            yield return null;
            Check("new game: card in the pockets", IcCard.HasCard, "balance " + IcCard.Balance);
            int bal0 = IcCard.Balance;
            yield return WalkUp();
            yield return Boards(eb);
            yield return Gate();
            if (!Check("card in at 岩槻", IcCard.Inside)) IcCard.Enter(RailNames.Iwatsuki, GameState.Data.clockMinutes);
            if (!Spawn("island")) { yield return Quit(); yield break; }

            yield return Board(eb, RailNames.Iwatsuki);
            yield return RideTo(eb, RailNames.Higashi, HigashiKey, true);
            int fare;
            var res = IcCard.Exit(RailNames.Higashi, out fare);
            Check("card out at 東岩槻: 157 yen", res == GateResult.Ok && fare == 157 && IcCard.Balance == bal0 - 157, res + " " + fare + ", balance " + IcCard.Balance);

            // ---- 3. back west from Higashi, with the bench
            Check("card in at 東岩槻", IcCard.Enter(RailNames.Higashi, GameState.Data.clockMinutes) == GateResult.Ok);
            var wb = tt.Next(RailNames.Higashi, 1, RailStation.Now + 1.0);
            if (wb.valid && wb.arr - RailStation.Now < 240.0) GameState.Data.clockMinutes = (float)RailTimetable.ToMinuteOfDay(wb.dep + 5.0);   // time for the bench
            yield return Bench(r => wb = r);
            Check("a westbound train back", wb.valid && wb.dir == 1, wb.valid ? "run " + wb.run + " arr " + RailTimetable.Hhmm(wb.arr) : "");
            if (!wb.valid) { yield return Quit(); yield break; }
            if (wb.arr - RailStation.Now > 70.0) GameState.Data.clockMinutes = (float)RailTimetable.ToMinuteOfDay(wb.arr - 60.0);
            if (!Spawn("island")) { yield return Quit(); yield break; }
            yield return Board(wb, RailNames.Higashi);
            yield return RideTo(wb, RailNames.Iwatsuki, IwatsukiKey, false);
            res = IcCard.Exit(RailNames.Iwatsuki, out fare);
            Check("card out at 岩槻: 157 yen", res == GateResult.Ok && fare == 157 && IcCard.Balance == bal0 - 314, res + " " + fare + ", balance " + IcCard.Balance);
            var saved = SaveSystem.LastWritten;                                    // he still stands in the train
            if (Spawn("island")) yield return Autosaved(saved, "the train trip, once he is on the platform", Player.transform.position);

            // ---- 4. station -> town -> station by the edge portals
            yield return WalkInto(true, TownKey, "fromstation");
            yield return WalkInto(false, IwatsukiKey, "fromtown");
            yield return EdgeFromInside();
            yield return TaxiToStation();
            if (GameScenes.IsStation(Key)) yield return WalkInto(true, TownKey, "fromstation");
            GameState.Data.clockMinutes = 20 * 60;
            yield return WalkInto(false, IwatsukiKey, "fromtown");
            Check("20:00: the night station", GameScenes.TimeOf(Key) == "night", Key);
            yield return WalkInto(true, TownKey, "fromstation");
            Check("20:00: the night town", Key == "night", Key);
            SaveData townSave = SaveSystem.Instance.Capture(SaveKind.Manual, 1, "smoke");      // for the load during a pull-out
            GameState.Data.clockMinutes = startClock;
            yield return WalkInto(false, IwatsukiKey, "fromtown");

            // ---- 5. review R1 fixes: the track-bed rescue, no autosave on a train, and the way out of 東岩槻 after the last train
            yield return Rescue();
            yield return LastTrainTaxi();
            yield return Interrupted("loading a save", m => m.StartCoroutine("LoadSave", townSave), () => Key == "night" && GameRoot.I.Mode == GameMode.Playing);
            yield return Interrupted("the way to the title", m => m.ReturnToTitle(), () => Key == "evening" && GameRoot.I.Mode == GameMode.Menu);

            Log("total " + pass + " PASS, " + fail + " FAIL");
            yield return Quit();
        }

        bool Spawn(string id)
        {
            var s = RailSpawn.Find(id);
            if (!Check("spawn '" + id + "' in " + Key, s != null)) return false;
            Player.Teleport(s.transform.position, s.transform.eulerAngles.y, 0f);
            return true;
        }

        /// <summary>Waits for the stop's train to stand with open doors on the expected track, then puts the player in car 2.</summary>
        IEnumerator Board(RailTimetable.Stop stop, string station)
        {
            int track = RailTimetable.TrackOf(station, stop.dir);
            PlatformTrain pt = null;
            bool ok = false;
            yield return WaitFor(() =>
            {
                foreach (var t in PlatformTrain.All)
                    if (t != null && t.Track == track && t.State == PlatformTrain.Phase.Stopped && t.DoorOpen > 0.95f) { pt = t; return true; }
                return false;
            }, 200f, r => ok = r);
            if (!Check(station + ": train on track " + track + " stops with open doors", ok, "clock " + Clock)) yield break;
            Check(station + ": it is run " + stop.run, pt.CurrentRun == stop.run, "run " + pt.CurrentRun);
            double late = RailStation.Now - stop.arr;
            Check(station + ": doors open 1-4 s after the timetabled arrival", late > 0.5 && late < 4.0, late.ToString("0.0") + " s");
            var c = pt.Car(2);
            Player.Teleport(c.position + Vector3.up * RailLayout.CarFloorY, c.eulerAngles.y + 90f, 0f);
            yield return null; yield return null;
            int ci; Vector3 lp; float ly;
            Check(station + ": player counts as aboard", pt.PlayerAboard(out ci, out lp, out ly), "car " + ci);
        }

        IEnumerator Walk(float yaw, Vector2 move, Func<bool> until, float gameSeconds, Action<bool> done)
        {
            var p = Player;
            p.SetLook(yaw, 0f);
            p.useScriptedMove = true; p.scriptedMove = move; p.scriptedSprint = false;
            yield return WaitFor(until, gameSeconds, done);
            if (p != null) { p.useScriptedMove = false; p.scriptedMove = Vector2.zero; }
            yield return null;
        }

        /// <summary>From where the town way ends straight ahead up into the hall, with the forward key alone (finding 06-11).</summary>
        IEnumerator WalkUp()
        {
            if (!Spawn("fromtown")) yield break;
            bool ok = false; float top = 0f;
            yield return Walk(RailLayout.SpawnFromTownYaw, Vector2.up, () => { top = Mathf.Max(top, Player.transform.position.y); return Player.transform.position.y > RailLayout.ConcourseY - 0.2f; }, 60f, r => ok = r);
            Check("straight ahead from the forecourt leads up into the hall", ok, "height " + top.ToString("0.0") + " m, z " + Player.transform.position.z.ToString("0.0"));
        }

        /// <summary>The boards name the train the player is going for, in both languages (finding 06-1).</summary>
        IEnumerator Boards(RailTimetable.Stop s)
        {
            string want = RailTimetable.Hhmm(s.dep), ja = RailNames.DestJa(s.dest), en = RailNames.DestEn(s.dest), seen = ""; int n = 0; bool okJa = false, okEn = false;
            var boards = FindObjectsByType<DepartureBoard>(FindObjectsSortMode.None);
            foreach (var b in boards) if (b.track == 0) n++;
            yield return WaitFor(() =>
            {
                foreach (var b in boards)
                {
                    if (b.track != 0 || b.text == null || !b.text.text.Contains(want)) continue;
                    seen = b.text.text; okJa |= seen.Contains(ja); okEn |= seen.Contains(en);
                }
                return okJa && okEn;
            }, 12f, r => { });
            Check("the hall boards list the next eastbound train, Japanese and English", okJa && okEn, n + " boards, " + want + " " + ja + " " + okJa + " / " + en + " " + okEn);
        }

        /// <summary>A gate as the player uses it: touch, half a step in, back, and through (finding 06-9).</summary>
        IEnumerator Gate()
        {
            GateReader rd = null;
            foreach (var g in FindObjectsByType<GateReader>(FindObjectsSortMode.None)) if (g.entry && g.gate != null && !g.gate.wide && (rd == null || g.gate.lane < rd.gate.lane)) rd = g;
            var who = FindFirstObjectByType<Interactor>();
            if (!Check("a gate reader and the interactor", rd != null && who != null)) yield break;
            var gate = rd.gate; int sign = RailStation.Current.EnterSign;
            float yaw = sign > 0 ? 90f : 270f;
            Func<float> lx = () => gate.transform.InverseTransformPoint(Player.transform.position).x * sign;      // along the way in, 0 = middle of the lane
            Vector3 at = gate.transform.TransformPoint(new Vector3(-(gate.halfLength + 0.8f) * sign, 0f, 0f)); at.y = RailLayout.ConcourseY;
            Player.Teleport(at, yaw, 0f);
            yield return null;
            who.Use(rd);
            Check("touch on the reader opens the gate", IcCard.Inside && gate.IsOpen, "balance " + IcCard.Balance);
            bool ok = false;
            yield return Walk(yaw, Vector2.up, () => lx() > -gate.halfLength + 0.5f, 4f, r => ok = r);
            yield return Walk(yaw, Vector2.down, () => lx() < -gate.halfLength - 0.7f, 4f, r => ok &= r);
            Check("half a step in and back: the gate stays open", ok && gate.IsOpen, "x " + lx().ToString("0.0"));
            yield return Walk(yaw, Vector2.up, () => lx() > gate.halfLength + 0.8f, 6f, r => ok = r);
            yield return null; yield return null;
            Check("through the gate, and it closes behind the player", ok && !gate.IsOpen, "x " + lx().ToString("0.0"));
        }

        /// <summary>The 東岩槻 island bench, on the side of the westbound track (findings 13-3, 01-9, 06-7, 06-8).</summary>
        IEnumerator Bench(Action<RailTimetable.Stop> train)
        {
            var g = GameRoot.I; var who = FindFirstObjectByType<Interactor>();
            BenchWait bench = null; Transform seat = null;
            foreach (var b in FindObjectsByType<BenchWait>(FindObjectsSortMode.None))
                foreach (var s in b.seats) if (s != null && s.forward.z < -0.5f) { bench = b; seat = s; }
            if (!Check("a bench seat towards the westbound track", bench != null && who != null)) yield break;
            Player.Teleport(seat.position + seat.forward * 0.9f + Vector3.down * (seat.position.y - RailLayout.PlatformTopY), seat.eulerAngles.y + 180f, 0f);
            yield return null;
            who.Use(bench);
            yield return null; yield return null; yield return null;
            string line = BenchWait.SeatedLine;
            Check("seated: the prompt names the train", BenchWait.AnySeated && line.Contains("Wait for the") && line.Contains(" train to "), line);

            Func<bool> still = () => BenchWait.AnySeated && !Player.Controller.enabled;
            float c0 = GameState.Data.clockMinutes, t0 = Time.time;
            g.SetPhone(PhoneState.Use); yield return null; yield return Press(Kb.E);       // in the hand E waits, see below (FR-240)
            g.SetPhone(PhoneState.Down);
            g.SetPocketsOpen(true); yield return null; yield return Press(Kb.E); g.SetPocketsOpen(false);
            yield return WaitFor(() => false, 2f, r => { });
            Check("E in the phone close up or in the pockets does not start the wait", still() && g.Mode == GameMode.Playing && GameState.Data.clockMinutes - c0 < (Time.time - t0) / 60f + 0.2f,
                  "clock +" + (GameState.Data.clockMinutes - c0).ToString("0.00") + " min");

            var d = SaveSystem.Instance.Capture(SaveKind.Manual, 1, "smoke");
            c0 = GameState.Data.clockMinutes;
            SaveSystem.Instance.Load(d);
            yield return null; yield return null;
            Check("a load on the bench: standing, walking, same clock", !BenchWait.AnySeated && Player.Controller.enabled && !Player.Crouched && Mathf.Abs(GameState.Data.clockMinutes - c0) < 0.2f,
                  "crouched " + Player.Crouched + ", controller " + Player.Controller.enabled);

            who.Use(bench);
            yield return null; yield return null; yield return null;
            var next = tt.Next(RailNames.Higashi, 1, RailStation.Now + 1.0);
            line = BenchWait.SeatedLine;
            g.SetPhone(PhoneState.InHand); yield return null;                              // the wait starts from the phone in the hand too
            yield return Press(Kb.E);
            bool ok = false;
            yield return WaitFor(() => g.Mode == GameMode.Playing && RailStation.Now > next.arr - 61.0, 20f, r => ok = r);
            Check("the wait ends a minute before the westbound train", ok && next.arr - RailStation.Now > 40.0, "clock " + Clock + ", arr " + RailTimetable.Hhmm(next.arr));
            Check("the prompt named it", line.Contains(RailNames.DestEn(next.dest)), line);
            PlatformTrain pt = null;
            foreach (var t in PlatformTrain.All) if (t != null && t.Track == RailTimetable.TrackOf(RailNames.Higashi, 1)) pt = t;
            yield return WaitFor(() => pt.LastAnnouncedRun == next.run, 5f, r => ok = r);
            Check("the train is announced after the wait", ok, "run " + (pt != null ? pt.LastAnnouncedRun : -1) + ", expected " + next.run);
            Vector3 sat = Player.transform.position;
            yield return Press(Kb.W);
            Vector3 up = Player.transform.position - sat; up.y = 0f;
            Check("a move key stands up, in front of the bench", !BenchWait.AnySeated && Player.Controller.enabled && !Player.Crouched && up.magnitude < 1.2f && Vector3.Dot(up, seat.forward) > 0.2f,
                  "seated " + BenchWait.AnySeated + ", controller " + Player.Controller.enabled + ", crouched " + Player.Crouched + ", " + up.magnitude.ToString("0.00") + " m from the seat");
            train(next);
        }

        /// <summary>Counts how often the level crossing passes the car (finding 06-3).</summary>
        sealed class CrossingCount
        {
            SceneryStrip strip; float last = float.NaN; public int passes;
            public void Step()
            {
                if (strip == null) for (int i = 0; i < SceneryStrip.ActiveCount; i++) { var s = SceneryStrip.Active(i); if (s.blinkRenderer != null) strip = s; }
                if (strip == null) return;
                float x = strip.MarkerX;
                if (!float.IsNaN(last) && Mathf.Abs(x) < 60f && Mathf.Abs(last) < 60f && (x < 0f) != (last < 0f)) passes++;
                last = x;
            }
            public bool Found { get { return strip != null || passes > 0 || !float.IsNaN(last); } }
        }

        IEnumerator RideTo(RailTimetable.Stop stop, string to, Func<string> destKey, bool sit)
        {
            bool ok = false;
            yield return WaitFor(() => RideController.Riding, 120f, r => ok = r);
            Check("pull-out: player locked to the car (walking off)", ok && !Player.Controller.enabled, "clock " + Clock);
            double depAt = RailStation.Now;
            yield return WaitScene(CarriageKey, 60f, r => ok = r);
            if (!Check("pull-out ends in the carriage scene", ok, Key + " " + Clock)) yield break;
            Check("pull-out started at the timetabled departure (+-3 s)", Math.Abs(depAt - stop.dep) < 3.0, (depAt - stop.dep).ToString("0.0") + " s");
            Check("cruise: walking free in the carriage", Player.Controller.enabled && !RideController.Riding);
            var crossing = new CrossingCount();
            yield return WaitFor(() => { crossing.Step(); return false; }, 45f, r => { });                     // mid-cruise
            var rc = RideController.I;
            Check("cruise: carriage ride controller", rc != null && rc.role == RideController.Role.Carriage);
            if (rc != null)
            {
                string l = rc.lcd != null && rc.lcd.Length > 0 && rc.lcd[0] != null ? rc.lcd[0].text : "";
                Check("cruise: LCD shows text", !string.IsNullOrEmpty(l), l.Replace("\n", " | "));
            }
            float v = 0f; foreach (var s in FindObjectsByType<SceneryStrip>(FindObjectsSortMode.None)) v = Mathf.Max(v, Mathf.Abs(s.speed));
            Check("cruise: scenery moving, at the speed of the leg", v > 3f && v < 16.5f, v.ToString("0.0") + " m/s");
            if (sit)
            {
                var seats = FindObjectsByType<TrainSeat>(FindObjectsSortMode.None); var who = FindFirstObjectByType<Interactor>();
                TrainSeat mid = null;                                         // near the middle: room to walk along the car afterwards
                foreach (var s in seats) if (mid == null || Mathf.Abs(s.seat.position.x) < Mathf.Abs(mid.seat.position.x)) mid = s;
                if (mid != null && who != null) who.Use(mid);
                yield return null; yield return null;
                Check("cruise: seated until the train arrives", TrainSeat.AnySeated && !Player.Controller.enabled, seats.Length + " seats");
            }
            var arr = tt.At(stop.run, to);
            yield return WaitScene(() => { crossing.Step(); return destKey(); }, 260f, r => ok = r);
            Check("cruise: the level crossing passes 1-4 times", crossing.Found && crossing.passes >= 1 && crossing.passes <= 4, crossing.passes + " times");
            if (!Check("cruise ends in " + destKey(), ok, "clock " + Clock + ", timetable arr " + RailTimetable.Hhmm(arr.arr))) yield break;
            Check("pull-in: player locked while braking", RideController.Riding);
            yield return WaitFor(() => !RideController.Riding, 60f, r => ok = r);
            double late = RailStation.Now - arr.arr;
            Check("pull-in: unlocked when the doors open, 1-4 s after the timetabled arrival", ok && late > 0.5 && late < 4.0, late.ToString("0.0") + " s, clock " + Clock);
            Check("pull-in: walking free again", Player.Controller.enabled && Player.transform.parent == null || Player.Controller.enabled && Player.transform.parent.GetComponentInParent<PlatformTrain>() == null,
                  Player.transform.parent != null ? Player.transform.parent.name : "root");
            Check("ride state cleared", string.IsNullOrEmpty(IcCard.Rail.rideStage), IcCard.Rail.rideStage);
            if (!sit) yield break;
            Check("arrives standing", !Player.Crouched && Player.Eye.position.y - Player.transform.position.y > 1.45f, "eye " + (Player.Eye.position.y - Player.transform.position.y).ToString("0.00") + " m");
            Vector3 from = Player.transform.position; float t0 = Time.time;
            yield return Walk(90f, Vector2.up, () => Vector3.Distance(Player.transform.position, from) > 2f, 4f, r => ok = r);
            Check("and walks along the car at full speed", ok && Time.time - t0 < 2f, Vector3.Distance(Player.transform.position, from).ToString("0.0") + " m in " + (Time.time - t0).ToString("0.0") + " s");
        }

        /// <summary>Teleports next to a StationEdge and walks into it; checks the scene and the RailSpawn the player arrives at.</summary>
        IEnumerator WalkInto(bool stationToTown, Func<string> destKey, string spawnId)
        {
            StationEdge edge = null;
            foreach (var e in FindObjectsByType<StationEdge>(FindObjectsSortMode.None)) { edge = e; if (e.gameObject.activeInHierarchy) break; }
            if (!Check((stationToTown ? "station" : "town") + " has a StationEdge", edge != null, Key)) yield break;
            yield return WaitFor(() => false, 2f, r => { });                      // edges arm 1.5 s after load
            var p = Player;
            var bc = edge.GetComponent<BoxCollider>();
            Vector3 centre = edge.transform.TransformPoint(bc.center);
            // come from the inner side: the arrival spawn of this scene stands just inside its edge
            var inner = RailSpawn.Find(stationToTown ? "fromtown" : "fromstation");
            Vector3 dir = inner != null ? Vector3.ProjectOnPlane(inner.transform.position - centre, Vector3.up).normalized : -edge.transform.forward;
            Vector3 half = Vector3.Scale(bc.size, edge.transform.lossyScale) * 0.5f;
            Vector3 from = centre + dir * (Mathf.Abs(Vector3.Dot(edge.transform.right, dir)) * half.x + Mathf.Abs(Vector3.Dot(edge.transform.forward, dir)) * half.z + 1.2f);
            from.y = p.transform.position.y;
            RaycastHit hit;
            if (Physics.Raycast(from + Vector3.up * 3f, Vector3.down, out hit, 8f, ~0, QueryTriggerInteraction.Ignore)) from.y = hit.point.y;
            float yaw = Quaternion.LookRotation(Vector3.ProjectOnPlane(centre - from, Vector3.up)).eulerAngles.y;
            p.Teleport(from, yaw, 0f);
            p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f); p.scriptedSprint = false;
            bool ok = false;
            yield return WaitScene(destKey, 30f, r => ok = r);
            var np = Player;
            if (np != null) { np.useScriptedMove = false; np.scriptedMove = Vector2.zero; }
            p.useScriptedMove = false;
            if (!Check("edge -> " + destKey(), ok, Key)) yield break;
            var s = RailSpawn.Find(spawnId);
            float d = s != null && np != null ? Vector3.Distance(np.transform.position, s.transform.position) : -1f;
            Check("arrives at '" + spawnId + "'", s != null && d >= 0f && d < 2.5f, d.ToString("0.00") + " m");
        }

        /// <summary>A player who stands in the band before the edge arms (he turned back at once) still gets to the town (finding 06-14).</summary>
        IEnumerator EdgeFromInside()
        {
            var edge = FindFirstObjectByType<StationEdge>();
            if (!Check("the station has a StationEdge", edge != null, Key)) yield break;
            Vector3 c = edge.transform.TransformPoint(edge.GetComponent<BoxCollider>().center);
            c.y = Player.transform.position.y;
            Player.Teleport(c, 180f, 0f);
            bool ok = false;
            yield return WaitScene(TownKey, 30f, r => ok = r);
            Check("standing in the edge from the start leads to the town too", ok, Key);
        }

        /// <summary>A called taxi from the museum to the station: the ride ends inside it, on the plaza, and its last two minutes reach whoever
        /// listens to skipped time (findings 05-5, 13-2, 03-9). Only the walking to the kerb and the fade of getting in are left out.</summary>
        IEnumerator TaxiToStation()
        {
            GameState.Data.clockMinutes = startClock;                         // the evening town, however long the trains took
            var taxi = TaxiDirector.Current; var pc = PhoneController.Current; PlaceDef from = null; bool ok = false;
            if (pc != null && pc.Places != null) foreach (var pl in pc.Places.places) if (pl != null && pl.id == "museum") from = pl;
            if (!Check("the town has taxis and the museum", taxi != null && from != null, Key)) yield break;
            var at = new Vector3(from.RouteTarget.x, 3f, from.RouteTarget.y);
            RaycastHit hit;
            at.y = Physics.Raycast(at, Vector3.down, out hit, 8f, ~0, QueryTriggerInteraction.Ignore) ? hit.point.y : 0f;
            Player.Teleport(at, 0f, 0f);
            yield return null;
            string why = taxi.Call("station");
            if (!Check("a taxi to the station can be called at the museum", why == null, why ?? "called")) yield break;
            taxi.SkipCallWaitForTests();
            yield return WaitFor(() => taxi.Phase == TaxiPhase.AtPickup, 300f, r => ok = r);
            if (!Check("the taxi comes", ok, taxi.Phase.ToString())) { taxi.Cancel(); yield break; }
            why = taxi.BoardNow() ? taxi.SetDestination("station") : "not seated";
            if (!Check("seated, it takes the way to the station", why == null, why ?? taxi.Phase.ToString())) { taxi.Cancel(); yield break; }
            yield return WaitFor(() => taxi.Phase == TaxiPhase.Arrived, 500f, r => ok = r);
            if (!Check("the ride arrives and is paid", ok && taxi.Pay(), taxi.Phase + ", " + taxi.Fare + " yen")) { taxi.Cancel(); yield break; }
            yield return null;
            float clock0 = GameState.Data.clockMinutes, heard = 0f;
            Action<float> skipped = m => heard += m;
            GameState.Skipped += skipped;
            yield return Press(Kb.E);                                         // "Get out"
            yield return WaitScene(IwatsukiKey, 40f, r => ok = r);
            GameState.Skipped -= skipped;
            if (!Check("getting out leads into the station", ok, Key)) yield break;
            var s = RailSpawn.Find(TaxiDirector.StationSpawn);
            float d = s != null ? Vector3.Distance(Player.transform.position, s.transform.position) : -1f;
            Check("taxi to the station ends on the plaza, on foot", d >= 0f && d < 2.5f && Player.Controller.enabled && !Player.InCar, d.ToString("0.00") + " m");
            float gone = GameState.Data.clockMinutes - clock0;
            Check("the last way takes 2 minutes, and the phone and the scooter hear them", Mathf.Abs(heard - TaxiDirector.StationMinutes) < 0.01f && gone > heard - 0.05f && gone < heard + 1f, "clock +" + gone.ToString("0.0") + ", heard " + heard.ToString("0.0"));
        }

        /// <summary>The pause menu inside the 14 s of a pull-out: what it loads is what the player gets, not the carriage (finding 01-1).</summary>
        IEnumerator Interrupted(string what, Action<MenuController> go, Func<bool> arrived)
        {
            bool ok = false;
            Time.timeScale = speed;
            float clock = 0f;
            RailTravel.Go(GameScenes.Station(RailNames.Iwatsuki, "evening"), "island", d =>
            {
                var e = tt.Next(RailNames.Iwatsuki, 0, RailTimetable.ServiceSeconds(startClock) + 90.0);
                clock = d.clockMinutes = (float)RailTimetable.ToMinuteOfDay(e.arr - 30.0);
            });
            yield return WaitScene(() => GameScenes.Station(RailNames.Iwatsuki, "evening"), 40f, r => ok = r);
            if (!Check(what + ": at 岩槻 again", ok, Key + " " + Clock)) yield break;
            yield return Board(tt.Next(RailNames.Iwatsuki, 0, RailStation.Now), RailNames.Iwatsuki);
            yield return WaitFor(() => RideController.Riding, 120f, r => ok = r);
            yield return WaitFor(() => false, 5f, r => { });
            var m = GameRoot.I.Get<MenuController>();
            m.OpenPause();
            yield return null;
            if (!Check(what + ": paused in the pull-out", ok && GameRoot.I.Mode == GameMode.Paused, GameRoot.I.Mode.ToString())) yield break;
            int trains = 0;
            UnityEngine.Events.UnityAction<Scene, LoadSceneMode> count = (sc, lm) => { if (GameScenes.IsTrain(GameScenes.KeyOf(sc.path))) trains++; };
            SceneManager.sceneLoaded += count;
            go(m);
            for (float t = 0f; t < 20f || (t < 60f && !SafeTrue(arrived)); t += Time.unscaledDeltaTime) yield return null;       // longer than the rest of the pull-out
            SceneManager.sceneLoaded -= count;
            Check(what + " during the pull-out: arrives there, no carriage", SafeTrue(arrived) && trains == 0, Key + " " + (GameRoot.I != null ? GameRoot.I.Mode.ToString() : "?") + ", carriage loads " + trains);
        }

        IEnumerator Rescue()
        {
            var p = Player;
            p.Teleport(new Vector3(10f, RailLayout.RailTopY + 0.05f, RailLayout.Track2Z), 90f, 0f);
            bool ok = false;
            yield return WaitFor(() => Player.transform.position.y > RailLayout.PlatformTopY - 0.2f, 3f, r => ok = r);
            var s = RailSpawn.Find("island");
            float d = s != null ? Vector3.Distance(Player.transform.position, s.transform.position) : -1f;
            Check("a player on the track bed is put back on the platform", ok && d >= 0f && d < 1.5f, d.ToString("0.00") + " m");
        }

        IEnumerator LastTrainTaxi()
        {
            bool ok = false;
            RailTravel.Go(GameScenes.Station(RailNames.Higashi, "night"), "north", d => { d.clockMinutes = 24 * 60 + 58; });   // 00:58, after the last trains both ways (west 00:24, east 00:52)
            yield return WaitScene(HigashiKey, 30f, r => ok = r);
            if (!Check("dev jump to 東岩槻 at 00:58", ok, Key + " " + Clock)) yield break;
            var tt0 = RailStation.Current.Timetable;
            bool over; RailTimetable.Stop nx;
            double t = BenchWait.SkipTarget(tt0, RailNames.Higashi, RailStation.PlatformTracksAt(RailNames.Higashi, 0f), RailStation.Now, 60, 30, out over, out nx);
            Check("bench after the last train skips to the first train of the day", over && !double.IsNaN(t), double.IsNaN(t) ? "NaN" : RailTimetable.Hhmm(nx.dep) + " to " + nx.dest);
            Check("no autosave allowed in the carriage scene rule (riding flag off here)", SaveSystem.Instance == null || !SaveSystem.RideInProgress);
            var taxi = FindFirstObjectByType<TaxiStand>();
            if (!Check("東岩槻 has a taxi stand", taxi != null && taxi.CanInteract)) yield break;
            int cash0 = IcCard.Cash; float clock0 = GameState.Data.clockMinutes;
            var saved = SaveSystem.LastWritten;
            taxi.Interact(null);
            yield return WaitScene(TownKey, 30f, r => ok = r);
            if (!Check("taxi -> the town, at night", ok && Key == "night", Key)) yield break;
            var fade = GameSession.Instance.GetComponent<FtfScreenFade>();
            yield return WaitFor(() => fade.Alpha <= 0f, 20f, r => { });
            yield return null;
            var hud = GameHud.I;
            Check("the taxi line shows once the picture is there", hud != null && hud.toast.text == TaxiStand.ArrivalLine && hud.toastGroup.alpha > 0.9f, hud != null ? hud.toast.text + ", alpha " + hud.toastGroup.alpha.ToString("0.0") : "no HUD");
            var s = RailSpawn.Find("fromstation");
            float dd = s != null ? Vector3.Distance(Player.transform.position, s.transform.position) : -1f;
            Check("taxi drops the player at 'fromstation'", dd >= 0f && dd < 2.5f, dd.ToString("0.00") + " m");
            Check("taxi fare from cash and the drive on the clock", IcCard.Cash == cash0 - TaxiStand.Fare && GameState.Data.clockMinutes > clock0 + TaxiStand.DriveMinutes - 0.5f,
                  "cash " + cash0 + " -> " + IcCard.Cash + ", clock +" + (GameState.Data.clockMinutes - clock0).ToString("0.0") + " min");
            yield return Autosaved(saved, "the taxi", s != null ? s.transform.position : Player.transform.position);
        }

        /// <summary>An autosave follows the end of a trip (R2P-3), made where the player stands then.</summary>
        IEnumerator Autosaved(SaveData before, string trip, Vector3 at)
        {
            bool ok = false; SaveData d = null;
            yield return WaitFor(() => { d = SaveSystem.LastWritten; return d != null && d != before && d.kind == SaveKind.Auto; }, 15f, r => ok = r);
            Check("an autosave follows " + trip, ok && d.scene == Key && Vector3.Distance(d.playerPos, at) < 3f && string.IsNullOrEmpty(d.rail.rideStage), ok ? d.placeName + ", " + d.ClockLabel() + ", " + Vector3.Distance(d.playerPos, at).ToString("0.0") + " m off" : "none");
        }

        IEnumerator Quit()
        {
            Time.timeScale = 1f;
            yield return null;
            Application.Quit(fail == 0 && pass > 0 ? 0 : 1);
        }
    }
}
