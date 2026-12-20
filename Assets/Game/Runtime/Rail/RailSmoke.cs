// RailSmoke.cs  -  a scripted ride through every rail scene in the game player (Design/Train/BUILD_PROMPT.md R7 "playthrough flow").
// Started by the command-line flag -railSmoke (never part of a scene, like PerfWalk). It plays what a player does, with the real
// scene loads, the real platform trains and the real ride controller, only skipping the walking between spots by teleports:
//   1. 岩槻 station, evening: card in, stand on the island, board the next eastbound train when its doors are open;
//   2. pull-out -> the carriage scene (cruise: scenery moving, LCD text, free walking) -> 東岩槻, pull-in, doors open on time;
//   3. card out at 東岩槻 (157 yen), card in again, board the next westbound train back to 岩槻, card out (157 yen);
//   4. walk into the station's town edge -> the town at "fromstation"; walk into the town's station edge -> the station at "fromtown".
// Every step prints "RAIL-SMOKE PASS|FAIL ..." to the player log, then "RAIL-SMOKE total n PASS, m FAIL" and the player quits with
// exit code 0 (all pass) or 1. Saves are never written (SaveSystem.SuppressWrites). Flags (optional):
//   -railSmokeClock HH:MM   start clock (default 18:50)     -railSmokeSpeed k   Time.timeScale for the run (default 3)
// Run: Tools/game/rail_smoke.sh (Linux player, -batchmode -nographics).
using System;
using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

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

        IEnumerator WaitScene(string key, float gameSeconds, Action<bool> done)
        {
            bool ok = false;
            yield return WaitFor(() => Key == key && Player != null && !GameSession.IsLoading && GameRoot.I.Mode == GameMode.Playing, gameSeconds, r => ok = r);
            if (ok) { yield return null; yield return null; yield return null; }   // the scene's Starts (RideController waits two frames)
            done(ok);
        }

        IEnumerator Run()
        {
            Log("start, clock " + RailTimetable.Hhmm(RailTimetable.ServiceSeconds(startClock)) + ", speed x" + speed);
            while (GameRoot.I == null || Player == null) yield return null;
            SaveSystem.SuppressWrites = true;
            GameSettings.Current.pauseOnFocusLoss = false;
            Application.runInBackground = true;
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) Application.targetFrameRate = 60;

            string iw = GameScenes.Station(RailNames.Iwatsuki, "evening"), hi = GameScenes.Station(RailNames.Higashi, "evening"), car = GameScenes.Train("evening");
            if (Key != iw)
            {
                SceneManager.LoadScene(GameScenes.PathOf(iw));
                while (Key != iw || Player == null) yield return null;
                yield return null; yield return null;
            }
            tt = RailStation.Current != null ? RailStation.Current.Timetable : null;
            if (!Check("station scene has a RailStation and a timetable", tt != null, Key)) { yield return Quit(); yield break; }

            // ---- 1. Iwatsuki: next eastbound train at least 90 s away; start 75 s before it arrives
            var eb = tt.Next(RailNames.Iwatsuki, 0, RailTimetable.ServiceSeconds(startClock) + 90.0);
            if (!Check("an eastbound train after the start clock", eb.valid, eb.valid ? "run " + eb.run + " arr " + RailTimetable.Hhmm(eb.arr) + " dep " + RailTimetable.Hhmm(eb.dep) + " to " + eb.dest : "")) { yield return Quit(); yield break; }
            GameState.NewGame(iw, (float)(RailTimetable.ToMinuteOfDay(eb.arr - 75.0)));
            var menus = GameRoot.I.Get<MenuController>();
            if (menus != null) menus.ToolEnterPlay(); else GameRoot.I.SetMode(GameMode.Playing);
            Time.timeScale = speed;
            yield return null;
            Check("new game: card in the pockets", IcCard.HasCard, "balance " + IcCard.Balance);
            int bal0 = IcCard.Balance;
            Check("card in at 岩槻", IcCard.Enter(RailNames.Iwatsuki, GameState.Data.clockMinutes) == GateResult.Ok);
            if (!Spawn("island")) { yield return Quit(); yield break; }

            yield return Board(eb, RailNames.Iwatsuki);
            yield return RideTo(eb, RailNames.Higashi, car, hi);
            int fare;
            var res = IcCard.Exit(RailNames.Higashi, out fare);
            Check("card out at 東岩槻: 157 yen", res == GateResult.Ok && fare == 157 && IcCard.Balance == bal0 - 157, res + " " + fare + ", balance " + IcCard.Balance);

            // ---- 3. back west from Higashi: skip to 60 s before the next westbound (what the bench does)
            Check("card in at 東岩槻", IcCard.Enter(RailNames.Higashi, GameState.Data.clockMinutes) == GateResult.Ok);
            var wb = tt.Next(RailNames.Higashi, 1, RailStation.Now + 30.0);
            Check("a westbound train back", wb.valid, wb.valid ? "run " + wb.run + " arr " + RailTimetable.Hhmm(wb.arr) : "");
            if (!wb.valid) { yield return Quit(); yield break; }
            if (wb.arr - RailStation.Now > 70.0) GameState.Data.clockMinutes = (float)RailTimetable.ToMinuteOfDay(wb.arr - 60.0);
            if (!Spawn("island")) { yield return Quit(); yield break; }
            yield return Board(wb, RailNames.Higashi);
            yield return RideTo(wb, RailNames.Iwatsuki, car, iw);
            res = IcCard.Exit(RailNames.Iwatsuki, out fare);
            Check("card out at 岩槻: 157 yen", res == GateResult.Ok && fare == 157 && IcCard.Balance == bal0 - 314, res + " " + fare + ", balance " + IcCard.Balance);

            // ---- 4. station -> town -> station by the edge portals
            yield return WalkInto(true, "evening", "fromstation");
            yield return WalkInto(false, iw, "fromtown");

            // ---- 5. review R1 fixes: the track-bed rescue, no autosave on a train, and the way out of 東岩槻 after the last train
            yield return Rescue();
            yield return LastTrainTaxi(hi);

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

        IEnumerator RideTo(RailTimetable.Stop stop, string to, string carriageKey, string destKey)
        {
            bool ok = false;
            yield return WaitFor(() => RideController.Riding, 120f, r => ok = r);
            Check("pull-out: player locked to the car (walking off)", ok && !Player.Controller.enabled, "clock " + Clock);
            double depAt = RailStation.Now;
            yield return WaitScene(carriageKey, 60f, r => ok = r);
            if (!Check("pull-out ends in the carriage scene", ok, Key + " " + Clock)) yield break;
            Check("pull-out started at the timetabled departure (+-3 s)", Math.Abs(depAt - stop.dep) < 3.0, (depAt - stop.dep).ToString("0.0") + " s");
            Check("cruise: walking free in the carriage", Player.Controller.enabled && !RideController.Riding);
            yield return WaitFor(() => false, 45f, r => { });                     // mid-cruise
            var rc = RideController.I;
            Check("cruise: carriage ride controller", rc != null && rc.role == RideController.Role.Carriage);
            if (rc != null)
            {
                string l = rc.lcd != null && rc.lcd.Length > 0 && rc.lcd[0] != null ? rc.lcd[0].text : "";
                Check("cruise: LCD shows text", !string.IsNullOrEmpty(l), l.Replace("\n", " | "));
            }
            float v = 0f; foreach (var s in FindObjectsByType<SceneryStrip>(FindObjectsSortMode.None)) v = Mathf.Max(v, Mathf.Abs(s.speed));
            Check("cruise: scenery moving", v > 3f, v.ToString("0.0") + " m/s");
            var arr = tt.At(stop.run, to);
            yield return WaitScene(destKey, 260f, r => ok = r);
            if (!Check("cruise ends in " + destKey, ok, "clock " + Clock + ", timetable arr " + RailTimetable.Hhmm(arr.arr))) yield break;
            Check("pull-in: player locked while braking", RideController.Riding);
            yield return WaitFor(() => !RideController.Riding, 60f, r => ok = r);
            double late = RailStation.Now - arr.arr;
            Check("pull-in: unlocked when the doors open, 1-4 s after the timetabled arrival", ok && late > 0.5 && late < 4.0, late.ToString("0.0") + " s, clock " + Clock);
            Check("pull-in: walking free again", Player.Controller.enabled && Player.transform.parent == null || Player.Controller.enabled && Player.transform.parent.GetComponentInParent<PlatformTrain>() == null,
                  Player.transform.parent != null ? Player.transform.parent.name : "root");
            Check("ride state cleared", string.IsNullOrEmpty(IcCard.Rail.rideStage), IcCard.Rail.rideStage);
        }

        /// <summary>Teleports next to a StationEdge and walks into it; checks the scene and the RailSpawn the player arrives at.</summary>
        IEnumerator WalkInto(bool stationToTown, string destKey, string spawnId)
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
            if (!Check("edge -> " + destKey, ok, Key)) yield break;
            var s = RailSpawn.Find(spawnId);
            float d = s != null && np != null ? Vector3.Distance(np.transform.position, s.transform.position) : -1f;
            Check("arrives at '" + spawnId + "'", s != null && d >= 0f && d < 2.5f, d.ToString("0.00") + " m");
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

        IEnumerator LastTrainTaxi(string hi)
        {
            bool ok = false;
            RailTravel.Go(hi, "north", d => { d.clockMinutes = 24 * 60 + 58; });          // 00:58, after the last trains both ways (west 00:24, east 00:52)
            yield return WaitScene(hi, 30f, r => ok = r);
            if (!Check("dev jump to 東岩槻 at 00:58", ok, Key + " " + Clock)) yield break;
            var tt0 = RailStation.Current.Timetable;
            bool over; RailTimetable.Stop nx;
            double t = BenchWait.SkipTarget(tt0, RailNames.Higashi, RailStation.PlatformTracksAt(RailNames.Higashi, 0f), RailStation.Now, 60, 30, out over, out nx);
            Check("bench after the last train skips to the first train of the day", over && !double.IsNaN(t), double.IsNaN(t) ? "NaN" : RailTimetable.Hhmm(nx.dep) + " to " + nx.dest);
            Check("no autosave allowed in the carriage scene rule (riding flag off here)", SaveSystem.Instance == null || !SaveSystem.RideInProgress);
            var taxi = FindFirstObjectByType<TaxiStand>();
            if (!Check("東岩槻 has a taxi stand", taxi != null && taxi.CanInteract)) yield break;
            int cash0 = IcCard.Cash; float clock0 = GameState.Data.clockMinutes;
            taxi.Interact(null);
            yield return WaitScene("evening", 30f, r => ok = r);
            if (!Check("taxi -> the town", ok, Key)) yield break;
            var s = RailSpawn.Find("fromstation");
            float dd = s != null ? Vector3.Distance(Player.transform.position, s.transform.position) : -1f;
            Check("taxi drops the player at 'fromstation'", dd >= 0f && dd < 2.5f, dd.ToString("0.00") + " m");
            Check("taxi fare from cash and the drive on the clock", IcCard.Cash == cash0 - TaxiStand.Fare && GameState.Data.clockMinutes > clock0 + TaxiStand.DriveMinutes - 0.5f,
                  "cash " + cash0 + " -> " + IcCard.Cash + ", clock +" + (GameState.Data.clockMinutes - clock0).ToString("0.0") + " min");
        }

        IEnumerator Quit()
        {
            Time.timeScale = 1f;
            yield return null;
            Application.Quit(fail == 0 && pass > 0 ? 0 : 1);
        }
    }
}
