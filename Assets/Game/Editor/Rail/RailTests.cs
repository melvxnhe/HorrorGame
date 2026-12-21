// RailTests.cs  -  pure checks of the train-ride data and money code (Design/Train/BUILD_PROMPT.md §7 "RailTests 0 FAIL").
// Batch: Tools/unity/run_method.sh Game.EditorTools.RailTests.RunBatch    (no scene needed; nothing is saved)
// Lines: FTF-CHECK rail <name>: PASS / FAIL <detail>; exit 0 = no FAIL.
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class RailTests
    {
        static int passes, fails;
        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK rail " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK rail exception: FAIL " + e); }
            EditorApplication.Exit(code);
        }

        [MenuItem("Tools/Game/Rail Tests")]
        public static bool Run()
        {
            passes = 0; fails = 0;
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(RailWiring.TimetablePath);
            Check("timetable asset present", json != null, RailWiring.TimetablePath);
            var tt = RailTimetable.Parse(json != null ? json.text : "");
            Timetable(tt);
            Fares();
            Card();
            Saves();
            Scenes();
            Bench(tt);
            Facing();
            RidesAndWaiting(tt);
            GameState.NewGame("evening", 18 * 60 + 40);
            Debug.Log("FTF-CHECK rail total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        static double Hm(int h, int m) { return RailTimetable.Service((h * 60 + m) * 60.0); }

        static void Timetable(RailTimetable tt)
        {
            Check("timetable has trains", tt.Runs.Count > 200, tt.Runs.Count);
            int bad = 0; string firstBad = "";
            foreach (var e in tt.Runs)
            {
                bool ok = (e.track == 1 || e.track == 3) && (e.type == "local" || e.type == "section_rapid") && !string.IsNullOrEmpty(e.dest)
                          && RailNames.DestJa(e.dest) != e.dest && (e.consist == 0 || e.consist == 1) && (e.dir == 0) == (e.track == 3);
                if (!ok) { bad++; if (firstBad == "") firstBad = e.listed + " dir " + e.dir + " track " + e.track + " " + e.type + " " + e.dest; }
            }
            Check("every train has track / type / dest", bad == 0, bad + " bad " + firstBad);
            Check("dwell 30 s", Mathf.Approximately(tt.DwellSeconds, 30f), tt.DwellSeconds);
            Check("service day: 00:22 counts as 24:22", Math.Abs(RailTimetable.Service(22 * 60) - (24 * 3600 + 22 * 60)) < 1e-6, RailTimetable.Service(22 * 60));
            Check("service day: 05:00 stays", Math.Abs(RailTimetable.Service(5 * 3600) - 5 * 3600) < 1e-6, RailTimetable.Service(5 * 3600));
            Check("Hhmm of 24:22 = 00:22", RailTimetable.Hhmm(24 * 3600 + 22 * 60) == "00:22", RailTimetable.Hhmm(24 * 3600 + 22 * 60));

            int east = -1, west = -1;
            for (int i = 0; i < tt.Runs.Count; i++) { if (east < 0 && tt.Runs[i].dir == 0) east = i; if (west < 0 && tt.Runs[i].dir == 1) west = i; }
            if (east >= 0)
            {
                var e = tt.Runs[east]; double ev = RailTimetable.Service(e.@event * 60.0);
                var a = tt.At(east, RailNames.Iwatsuki); var b = tt.At(east, RailNames.Higashi);
                Check("east at Iwatsuki: dep = event, arr = event - 30", Math.Abs(a.dep - ev) < 1e-6 && Math.Abs(a.arr - (ev - 30)) < 1e-6, a.arr + " / " + a.dep);
                Check("east at Higashi: arr = Iwatsuki dep + 3 min, dep = arr + 30", Math.Abs(b.arr - (a.dep + 180)) < 1e-6 && Math.Abs(b.dep - (b.arr + 30)) < 1e-6, b.arr + " / " + b.dep);
                Check("east uses Iwatsuki track 3, Higashi track 2", RailTimetable.TrackOf(RailNames.Iwatsuki, 0) == 3 && RailTimetable.TrackOf(RailNames.Higashi, 0) == 2, "ok");
            }
            if (west >= 0)
            {
                var e = tt.Runs[west]; double ev = RailTimetable.Service(e.@event * 60.0);
                var a = tt.At(west, RailNames.Iwatsuki); var b = tt.At(west, RailNames.Higashi);
                Check("west at Iwatsuki: arr = event, dep = event + 30", Math.Abs(a.arr - ev) < 1e-6 && Math.Abs(a.dep - (ev + 30)) < 1e-6, a.arr + " / " + a.dep);
                Check("west at Higashi: dep = Iwatsuki arr - 3 min, arr = dep - 30", Math.Abs(b.dep - (a.arr - 180)) < 1e-6 && Math.Abs(b.arr - (b.dep - 30)) < 1e-6, b.arr + " / " + b.dep);
                Check("west uses Iwatsuki track 1, Higashi track 1", RailTimetable.TrackOf(RailNames.Iwatsuki, 1) == 1 && RailTimetable.TrackOf(RailNames.Higashi, 1) == 1, "ok");
            }

            double t = Hm(18, 50);
            var n = tt.Next(RailNames.Iwatsuki, 0, t);
            bool minimal = n.valid;
            for (int i = 0; i < tt.Runs.Count && minimal; i++) { if (tt.Runs[i].dir != 0) continue; var s = tt.At(i, RailNames.Iwatsuki); if (s.dep >= t && s.dep < n.dep) minimal = false; }
            Check("Next eastbound after 18:50 is the earliest one", minimal && n.dep >= t, n.valid ? RailTimetable.Hhmm(n.dep) + " " + n.dest : "none");
            var up = new List<RailTimetable.Stop>();
            tt.Upcoming(RailNames.Iwatsuki, -1, t, 4, up);
            bool sorted = up.Count == 4; for (int i = 1; i < up.Count; i++) if (up[i].dep < up[i - 1].dep) sorted = false;
            Check("Upcoming both directions: 4 sorted", sorted, up.Count);
            var last = tt.Last(RailNames.Iwatsuki, 0);
            var after = tt.Next(RailNames.Iwatsuki, 0, last.dep + 1);
            Check("last eastbound train, none after it", last.valid && !after.valid, last.valid ? RailTimetable.Hhmm(last.dep) : "none");
            var first = tt.First(RailNames.Iwatsuki, 1);
            Check("first westbound train after 04:00", first.valid && first.dep >= RailTimetable.ServiceDayStart, first.valid ? RailTimetable.Hhmm(first.dep) : "none");
            var hl = tt.Last(RailNames.Higashi, 1);
            Check("Higashi last westbound exists", hl.valid, hl.valid ? RailTimetable.Hhmm(hl.dep) : "none");
        }

        static void Fares()
        {
            Check("fare Iwatsuki-Higashi 157", RailNames.IcFare(RailNames.Iwatsuki, RailNames.Higashi) == 157, RailNames.IcFare(RailNames.Iwatsuki, RailNames.Higashi));
            Check("fare Iwatsuki-Shichiri 157", RailNames.IcFare(RailNames.Iwatsuki, RailNames.Shichiri) == 157, RailNames.IcFare(RailNames.Iwatsuki, RailNames.Shichiri));
            Check("fare Iwatsuki-Omiya 209 / 210", RailNames.IcFare(RailNames.Iwatsuki, "omiya") == 209 && RailNames.TicketFare(RailNames.Iwatsuki, "omiya") == 210, RailNames.IcFare(RailNames.Iwatsuki, "omiya"));
            Check("fare Iwatsuki-Kasukabe 178 / 180", RailNames.IcFare(RailNames.Iwatsuki, "kasukabe") == 178 && RailNames.TicketFare(RailNames.Iwatsuki, "kasukabe") == 180, RailNames.IcFare(RailNames.Iwatsuki, "kasukabe"));
            Check("next stations", RailNames.Next(RailNames.Iwatsuki, 0) == RailNames.Higashi && RailNames.Next(RailNames.Iwatsuki, 1) == RailNames.Shichiri
                  && RailNames.Next(RailNames.Higashi, 0) == RailNames.Toyoharu && RailNames.Next("omiya", 1) == null, "ok");
        }

        static void Card()
        {
            GameState.NewGame("evening", 18 * 60 + 40);
            Check("new game: card in pockets, placeholder money", IcCard.HasCard && IcCard.Balance == RailSave.StartBalance && IcCard.Cash == RailSave.StartCash && !IcCard.Inside, IcCard.Balance + " / " + IcCard.Cash);
            var r = IcCard.Enter(RailNames.Iwatsuki, 1120f);
            Check("enter Iwatsuki", r == GateResult.Ok && IcCard.Inside && IcCard.Rail.inStation == RailNames.Iwatsuki, r);
            Check("enter twice = already inside", IcCard.Enter(RailNames.Iwatsuki, 1120f) == GateResult.AlreadyInside, "ok");
            int fare;
            Check("exit at the same station refused", IcCard.Exit(RailNames.Iwatsuki, out fare) == GateResult.SameStation && IcCard.Inside, "ok");
            Check("staff window cancels the entry", IcCard.CancelEntry(RailNames.Iwatsuki) && !IcCard.Inside, "ok");
            IcCard.Enter(RailNames.Iwatsuki, 1120f);
            r = IcCard.Exit(RailNames.Higashi, out fare);
            Check("exit Higashi: 157 taken", r == GateResult.Ok && fare == 157 && IcCard.Balance == RailSave.StartBalance - 157 && !IcCard.Inside, r + " " + fare + " -> " + IcCard.Balance);
            Check("exit without entry refused", IcCard.Exit(RailNames.Higashi, out fare) == GateResult.NotEntered, "ok");
            IcCard.Rail.icBalance = 100;
            Check("enter below the minimum fare refused", IcCard.Enter(RailNames.Iwatsuki, 1120f) == GateResult.LowBalance && !IcCard.Inside, "ok");
            int cash = IcCard.Cash;
            Check("charge 1,000 from cash", IcCard.Charge() && IcCard.Balance == 1100 && IcCard.Cash == cash - 1000, IcCard.Balance + " / " + IcCard.Cash);
            IcCard.Rail.icBalance = 200; IcCard.Enter(RailNames.Iwatsuki, 1120f); IcCard.Rail.icBalance = 50;
            Check("shortfall 107 at Higashi", IcCard.Shortfall(RailNames.Higashi) == 107, IcCard.Shortfall(RailNames.Higashi));
            Check("exit short refused", IcCard.Exit(RailNames.Higashi, out fare) == GateResult.LowBalance && IcCard.Inside, "ok");
            int paid; cash = IcCard.Cash;
            Check("fare adjustment pays 110 (10-yen steps)", IcCard.Adjust(RailNames.Higashi, out paid) && paid == 110 && IcCard.Balance == 160 && IcCard.Cash == cash - 110, paid + " -> " + IcCard.Balance);
            Check("then the exit passes", IcCard.Exit(RailNames.Higashi, out fare) == GateResult.Ok && IcCard.Balance == 3, IcCard.Balance);
            IcCard.Rail.icBalance = 19500;
            Check("charge refused past 20,000", !IcCard.Charge(), IcCard.Balance);
            IcCard.Rail.cash = 500; IcCard.Rail.icBalance = 1000;
            Check("charge refused without cash", !IcCard.Charge() && IcCard.Cash == 500, IcCard.Cash);
            GameState.RemoveItem(IcCard.ItemId);
            Check("no card: gate refuses", IcCard.Enter(RailNames.Iwatsuki, 1120f) == GateResult.NoCard, "ok");
            Check("yen format", IcCard.Yen(1240) == "1,240円", IcCard.Yen(1240));
        }

        static void Saves()
        {
            var d = new SaveData();
            IcCard.Lift(d);
            d.rail.icBalance = 777; d.rail.cash = 1234; d.rail.inStation = RailNames.Higashi; d.rail.arriveAt = "p1";
            var back = JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(d));
            Check("rail section survives JSON", back.rail != null && back.rail.icBalance == 777 && back.rail.cash == 1234 && back.rail.inStation == RailNames.Higashi && back.rail.arriveAt == "p1" && back.rail.version == RailSave.CurrentVersion,
                  back.rail != null ? back.rail.icBalance + "/" + back.rail.cash : "null");
            var old = JsonUtility.FromJson<SaveData>("{\"saveVersion\":1,\"savedUtc\":\"2026-08-15T10:00:00Z\",\"scene\":\"evening\",\"pockets\":[\"apron\"]}");
            var lifted = SaveSystem.Migrate(old);
            Check("old save gets the card and the placeholder money", lifted != null && lifted.pockets.Contains(IcCard.ItemId) && lifted.pockets.Contains("apron") && lifted.rail.version == RailSave.CurrentVersion
                  && lifted.rail.icBalance == RailSave.StartBalance && lifted.rail.cash == RailSave.StartCash, lifted != null ? string.Join(",", lifted.pockets) : "null");
            var again = SaveSystem.Migrate(JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(lifted)));
            int cards = 0; foreach (var p in again.pockets) if (p == IcCard.ItemId) cards++;
            Check("migrating twice keeps one card", cards == 1, cards);
        }

        static void Scenes()
        {
            string[] keys = { "evening", "night", "day", "st_iwatsuki_evening", "st_iwatsuki_night", "st_higashi_iwatsuki_evening", "st_higashi_iwatsuki_night", "train_evening", "train_night" };
            int bad = 0; string first = "";
            foreach (var k in keys)
            {
                string p = GameScenes.PathOf(k), back = GameScenes.KeyOf(p);
                if (back != k) { bad++; if (first == "") first = k + " -> " + p + " -> " + back; }
            }
            Check("scene keys round-trip", bad == 0, bad == 0 ? keys.Length + " keys" : first);
            Check("town paths unchanged", GameScenes.PathOf("night") == "Assets/Iwatsuki/Scenes/Iwatsuki_Night.unity" && SaveSystem.ScenePathOf("evening") == "Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity"
                  && MenuController.ScenePath("day") == "Assets/Iwatsuki/Scenes/Iwatsuki_Day.unity", GameScenes.PathOf("night"));
            Check("day maps to the evening station", GameScenes.PathOf(GameScenes.Station(RailNames.Iwatsuki, "day")) == GameScenes.PathOf("st_iwatsuki_evening"), GameScenes.Station(RailNames.Iwatsuki, "day"));
            Check("station of a key", GameScenes.StationOf("st_higashi_iwatsuki_night") == RailNames.Higashi && GameScenes.TimeOf("st_higashi_iwatsuki_night") == "night", GameScenes.StationOf("st_higashi_iwatsuki_night"));
        }

        static void Bench(RailTimetable tt)
        {
            bool over;
            double now = Hm(18, 41);
            double t = BenchWait.SkipTarget(tt, RailNames.Iwatsuki, now, 60, 30, out over);
            bool ok = !double.IsNaN(t) && t > now && !over;
            if (ok)
            {
                double arr = t + 60; bool earliest = true;
                for (int i = 0; i < tt.Runs.Count; i++) { var s = tt.At(i, RailNames.Iwatsuki); if (s.arr >= now && s.arr < arr - 1e-6) earliest = false; }
                ok = earliest;
            }
            Check("bench wait jumps to 60 s before the next arrival", ok || (double.IsNaN(t) && !over), double.IsNaN(t) ? "too soon" : RailTimetable.Hhmm(t));
            double end = Math.Max(tt.Last(RailNames.Iwatsuki, 0).arr, tt.Last(RailNames.Iwatsuki, 1).arr) + 10;
            t = BenchWait.SkipTarget(tt, RailNames.Iwatsuki, end, 60, 30, out over);
            double firstArr = Math.Min(tt.First(RailNames.Iwatsuki, 0).arr, tt.First(RailNames.Iwatsuki, 1).arr);
            Check("bench wait after the last train: skips to the first train of the next day", over && !double.IsNaN(t) && Math.Abs(t + 60 - (firstArr + RailTimetable.Day)) < 1.0,
                  RailTimetable.Hhmm(end) + " -> " + (double.IsNaN(t) ? "NaN" : RailTimetable.Hhmm(t)));
            // platform tracks (review R1 flow #4): P1 serves 1, the island 2 and 3; Higashi's island 1 and 2
            string pt1 = string.Join(",", RailStation.PlatformTracksAt(RailNames.Iwatsuki, RailLayout.Track1Z - 2.5f));
            string pti = string.Join(",", RailStation.PlatformTracksAt(RailNames.Iwatsuki, (RailLayout.Track2Z + RailLayout.Track3Z) * 0.5f));
            string pth = string.Join(",", RailStation.PlatformTracksAt(RailNames.Higashi, 0f));
            Check("bench platform tracks: P1 1, island 2,3, Higashi 1,2", pt1 == "1" && pti == "2,3" && pth == "1,2", pt1 + " / " + pti + " / " + pth);
            RailTimetable.Stop nx;
            double ti = BenchWait.SkipTarget(tt, RailNames.Iwatsuki, new[] { 2, 3 }, now, 60, 30, out over, out nx);
            Check("bench on the island waits for an eastbound train", !double.IsNaN(ti) && nx.dir == 0, double.IsNaN(ti) ? "NaN" : RailTimetable.Hhmm(nx.dep) + " dir " + nx.dir);
            // expresses pass Higashi-Iwatsuki (review R1 flow #6)
            int passing = 0, rapid = 0;
            for (int i = 0; i < tt.Runs.Count; i++) if (tt.Runs[i].type != "local") { rapid++; if (!tt.At(i, RailNames.Higashi).valid && tt.At(i, RailNames.Iwatsuki).valid) passing++; }
            Check("section expresses stop at Iwatsuki and pass Higashi-Iwatsuki", rapid > 0 && passing == rapid, passing + " of " + rapid);
            Check("next stop of a section express eastbound from Iwatsuki is Kasukabe", RailNames.NextStop(RailNames.Iwatsuki, 0, "section_rapid") == "kasukabe", RailNames.NextStop(RailNames.Iwatsuki, 0, "section_rapid"));
            Check("taxi fare Higashi -> Iwatsuki 1,300 yen", TaxiStand.Fare == 1300, TaxiStand.Fare.ToString());
        }

        static void Facing()
        {
            var go = new GameObject("rail_test_screen");
            try
            {
                go.transform.position = new Vector3(0f, 4f, (RailLayout.IslandZ.x + RailLayout.IslandZ.y) * 0.5f);
                go.transform.rotation = Quaternion.LookRotation(Vector3.forward);    // visible side -z -> faces track 2
                int a = RailWiring.FacingTrack(go.transform, RailNames.Iwatsuki);
                go.transform.rotation = Quaternion.LookRotation(Vector3.back);       // visible side +z -> faces track 3
                int b = RailWiring.FacingTrack(go.transform, RailNames.Iwatsuki);
                Check("island board screens face tracks 2 and 3", a == 2 && b == 3, a + "/" + b);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // ---- FR A: the ride, the waits, the scenery and the station sounds (findings in Design/FullReview/packages/A.md)
        static void RidesAndWaiting(RailTimetable tt)
        {
            // 06-3: the leg's own speed covers the leg's own distance; how much of it runs past the window
            float worst = 0f, topMax = 0f; double longest = 0.0; int legs = 0;
            for (int i = 0; i < tt.Runs.Count; i++)
            {
                string from = tt.Runs[i].dir == 0 ? RailNames.Iwatsuki : RailNames.Higashi, to = tt.Runs[i].dir == 0 ? RailNames.Higashi : RailNames.Iwatsuki;
                var a = tt.At(i, from); var b = tt.At(i, to);
                if (!a.valid || !b.valid || b.arr <= a.dep) continue;
                float metres = RailNames.Km(from, to) * 1000f; double T = b.arr - a.dep, sum = 0.0, seen = 0.0;
                float top = RailLayout.CruiseTop(metres, (float)T);
                for (double t = 0.05; t < T; t += 0.1)
                {
                    double d = RailLayout.CruiseSpeed(t, T - t, top) * 0.1; sum += d;
                    if (t > RailLayout.PullOutSeconds && t < T - RailLayout.PullInSeconds) seen += d;
                }
                worst = Mathf.Max(worst, Mathf.Abs((float)sum / metres - 1f)); topMax = Mathf.Max(topMax, top); longest = Math.Max(longest, seen); legs++;
            }
            Check("ride distance = the km of the leg within 3 %", legs > 100 && worst < 0.03f, legs + " legs, worst " + (worst * 100f).ToString("0.00") + " %, top speed " + topMax.ToString("0.0") + " m/s");
            var cfg = CarriageBuilder.LoadSceneryConfig(null);
            var files = new HashSet<string>(); int tiles = 0, missing = 0, crossings = 0; float loop = 0f; string shape = "";
            foreach (var l in cfg.layers)
            {
                if (l.id == "far") continue;
                int n = l.tiles != null ? l.tiles.Length : 0; tiles += n; shape += l.id + " " + n + " x " + l.metresPerTile + " m, ";
                for (int k = 0; k < n; k++)
                    foreach (var f in new[] { l.tiles[k].evening, l.tiles[k].night, l.tiles[k].eveningB, l.tiles[k].nightB })
                        if (!string.IsNullOrEmpty(f)) { if (!files.Add(f) || !System.IO.File.Exists(CarriageBuilder.SceneryDir + "/" + f)) missing++; }
                if (l.id == "near_r") { loop = n * l.metresPerTile; foreach (var m in l.markers) if (m.name == "crossing" && !string.IsNullOrEmpty(l.tiles[m.tile].nightB)) crossings++; }
            }
            Check("scenery: every tile has its own picture", tiles == 15 && missing == 0 && files.Count == 2 * tiles + 2, shape + files.Count + " files, " + missing + " missing or twice");
            Check("scenery: one flashing level crossing per loop, at most 4 passes a ride", crossings == 1 && loop > 0f && Math.Ceiling(longest / loop) <= 4, (longest / Math.Max(1f, loop)).ToString("0.0") + " loops of " + loop + " m in " + longest.ToString("0") + " m");

            // 06-8, 06-17: the seat decides the track, the prompt names the train
            float p1 = RailLayout.P1Z.x + 0.55f, isl = (RailLayout.IslandZ.x + RailLayout.IslandZ.y) * 0.5f;
            Func<string, float, float, string> tracks = (st, z, f) => string.Join(",", BenchWait.TracksFor(tt, st, z + f * 0.32f, f, z));
            string got = tracks(RailNames.Iwatsuki, p1, 1f) + " / " + tracks(RailNames.Iwatsuki, isl, 1f) + " / " + tracks(RailNames.Iwatsuki, isl, -1f) + " / " + tracks(RailNames.Higashi, 0f, 1f) + " / " + tracks(RailNames.Higashi, 0f, -1f);
            Check("bench seats wait for the track they face (岩槻 track 2 has no trains: the platform's tracks)", got == "1 / 3 / 2,3 / 2 / 1", got);
            bool over; RailTimetable.Stop east, west; int wrong = 0;
            for (double now = Hm(5, 30); now < Hm(23, 30); now += 60.0)
            {
                BenchWait.SkipTarget(tt, RailNames.Higashi, new[] { 2 }, now, 60, 30, out over, out east);
                BenchWait.SkipTarget(tt, RailNames.Higashi, new[] { 1 }, now, 60, 30, out over, out west);
                if (east.dir != 0 || west.dir != 1) wrong++;
            }
            Check("東岩槻 bench: the direction the seat faces, all day", wrong == 0, wrong + " wrong");
            var go = new GameObject("rail_test_bench");
            try { string v = go.AddComponent<BenchWait>().Prompt; Check("bench prompt says that one can wait", v.Contains("wait"), v); }
            finally { UnityEngine.Object.DestroyImmediate(go); }
            string l1 = BenchWait.PromptLine(true, false, "Omiya", "F", "LS"), l2 = BenchWait.PromptLine(false, false, "Omiya", "F", "LS"), l3 = BenchWait.PromptLine(true, true, "Kashiwa", "A", "LS");
            Check("seated prompt: key, train, stand up", l1.StartsWith("F  Wait for the next train to Omiya", StringComparison.Ordinal) && l1.EndsWith("LS  Stand up", StringComparison.Ordinal) && !l2.Contains("F  ") && l2.Contains("due soon") && l3.Contains("first train to Kashiwa"), l1 + " | " + l2 + " | " + l3);

            // 06-7: the skip lands 60 s before the train; a frame more or less must not lose the announcement
            double arr = Hm(18, 45) + 30.0;
            Check("approach announcement after the bench skip", !PlatformTrain.AnnounceMissed(arr, 60, arr - 60.0) && !PlatformTrain.AnnounceMissed(arr, 60, arr - 59.98) && PlatformTrain.AnnounceMissed(arr, 60, arr - 54.0), "grace 5 s");

            // 13-2, FR-2: the next scene follows the clock, also over the time a way takes
            GameState.NewGame("evening", 19 * 60 + 19);
            bool ok = RailTravel.TimeIn() == "evening" && RailTravel.TimeIn(2f) == "night";
            GameState.Data.clockMinutes = 24 * 60 + 4 * 60 + 49;
            ok &= RailTravel.TimeIn() == "night" && RailTravel.TimeIn(2f) == "day" && GameScenes.Station(RailNames.Iwatsuki, RailTravel.TimeIn(2f)) == "st_iwatsuki_evening";
            Check("scene time by the clock at 19:20 and 04:50", ok, RailTravel.TimeIn() + " -> " + RailTravel.TimeIn(2f));

            // 01-1, 06-10: who may ask for a scene, and what happens to a refusal
            Check("rides ask for scenes only in play", RailTravel.IsPlay(GameMode.Playing, false) && RailTravel.IsPlay(GameMode.Scripted, false) && !RailTravel.IsPlay(GameMode.Scripted, true)
                  && !RailTravel.IsPlay(GameMode.Paused, false) && !RailTravel.IsPlay(GameMode.Loading, false) && !RailTravel.IsPlay(GameMode.Menu, false) && !RailTravel.IsPlay(GameMode.Boot, false), "Playing, Scripted");
            int failed = 0, asked = 0;
            var it = RideController.Travel(() => { asked++; return true; }, () => failed++); while (it.MoveNext()) { }
            int f1 = failed;
            it = RideController.Travel(() => false, () => failed++); int steps = 0; while (it.MoveNext() && steps < 100000) steps++;
            Check("a refused scene change ends in the fallback, an accepted one does not", asked == 1 && f1 == 0 && failed == 1, asked + " asked, " + failed + " fallbacks");

            // 06-14: the edge looks at where the player stands, not at the moment he enters
            var eg = new GameObject("rail_test_edge");
            try
            {
                eg.transform.position = new Vector3(0f, 1f, -79.25f);
                var bc = eg.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = new Vector3(56f, 3f, 1.5f);
                Physics.SyncTransforms();
                bool inside = StationEdge.Touches(bc, new Vector3(3f, 0f, -79.0f), 0.3f, 1.8f), rim = StationEdge.Touches(bc, new Vector3(3f, 0f, -78.3f), 0.3f, 1.8f), away = StationEdge.Touches(bc, RailLayout.SpawnFromTown, 0.3f, 1.8f);
                Check("station edge: inside and at its rim, not at the arrival point", inside && rim && !away, inside + "/" + rim + "/" + away);
            }
            finally { UnityEngine.Object.DestroyImmediate(eg); }

            StationSounds();
        }

        static void StationSounds()
        {
            // 11-2: M max of the clips (LUFS, BS.1770) with TicketGate's 0.8: all three under the evening bed + 14 (R_E = -31.1)
            Func<string, double, double> level = (id, m) => m + 20.0 * Math.Log10(RailSounds.DefaultGain(id) * 0.8);
            double lo = level("gate_low", -4.6), er = level("gate_error", -7.8), okl = level("gate_ok", -11.2);
            Check("gate sounds 8-14 LU over the evening bed", Math.Max(lo, Math.Max(er, okl)) < -31.1 + 14.0 && Math.Min(lo, Math.Min(er, okl)) > -31.1 + 8.0 && RailSounds.DefaultGain("coin") == 1f,
                  lo.ToString("0.0") + " / " + er.ToString("0.0") + " / " + okl.ToString("0.0") + " LUFS");
            // 11-7: every sound of the station list is used by some runtime code
            var ids = new List<string>(); var src = new System.Text.StringBuilder(); string unused = "";
            foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(System.IO.File.ReadAllText("Assets/Iwatsuki/Station/Audio/sounds.json"), "\"id\"\\s*:\\s*\"([^\"]+)\"")) ids.Add(m.Groups[1].Value);
            foreach (var f in System.IO.Directory.GetFiles("Assets/Game/Runtime/Rail", "*.cs")) src.Append(System.IO.File.ReadAllText(f));
            string code = src.ToString();
            foreach (var id in ids) if (!code.Contains("\"" + id + "\"")) unused += " " + id;
            Check("every station sound is played somewhere", ids.Count > 10 && unused == "", ids.Count + " ids, unused:" + unused);
            foreach (var st in new[] { RailNames.Iwatsuki, RailNames.Higashi })
            {
                bool hi = st == RailNames.Higashi, gate = false, platform = false;
                Vector3 atGate = new Vector3((hi ? RailLayout.Higashi.GateLineX : RailLayout.GateLineX) + 0.9f, RailLayout.ConcourseY + 1.6f, 0f);
                foreach (var b in StationRoom.HallBoxes(st)) { gate |= b.Contains(atGate); foreach (var h in StationRoom.HumPoints(st)) platform |= b.Contains(h) || b.Contains(h + Vector3.down * 1.4f); }
                Check("hall tone " + st + ": in the hall, not on the platforms", gate && !platform, StationRoom.HallBoxes(st).Length + " boxes, " + StationRoom.HumPoints(st).Length + " hum points");
            }
            // 11-6: the two cabin loops are beds around the player
            var go = new GameObject("rail_test_cabin");
            var set = typeof(RailSounds).GetProperty("I").GetSetMethod(true); var was = RailSounds.I;
            try
            {
                set.Invoke(null, new object[] { go.AddComponent<RailSounds>() });
                var rc = go.AddComponent<RideController>(); rc.car = go.transform;
                typeof(RideController).GetMethod("StartSounds", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).Invoke(rc, null);
                var loops = go.GetComponentsInChildren<AudioSource>(true); int flat = 0;
                foreach (var s in loops) if (s.spatialBlend == 0f) flat++;
                float a = RideController.RollVolume(15.3f), b = RideController.RollVolume(RailLayout.VMax), c = RideController.RollVolume(0f);
                Check("cabin roll and motor are 2D beds, full at the usual speed", loops.Length == 2 && flat == 2 && Mathf.Abs(a - 0.63f) < 0.005f && Mathf.Approximately(a, b) && c < 0.05f, flat + " of " + loops.Length + ", roll " + a.ToString("0.00"));
                // 11-11: the motor of a platform train fades, a jump of the clock sets it at once
                var pt = go.AddComponent<PlatformTrain>(); const System.Reflection.BindingFlags own = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
                typeof(PlatformTrain).GetField("train", own | System.Reflection.BindingFlags.Public).SetValue(pt, go); typeof(PlatformTrain).GetField("motor", own).SetValue(pt, loops[1]);
                var step = typeof(PlatformTrain).GetMethod("Loops", own); loops[1].volume = 0f;
                step.Invoke(pt, new object[] { 1f, 0.6f, 0.02f }); float one = loops[1].volume;
                step.Invoke(pt, new object[] { 1f, 0.6f, float.MaxValue }); float full = loops[1].volume;
                Check("platform train: motor fades in and out", one > 0f && one <= 0.0301f && full > 0.55f, one.ToString("0.000") + " after 20 ms, " + full.ToString("0.00") + " after a jump");
            }
            finally { set.Invoke(null, new object[] { was }); UnityEngine.Object.DestroyImmediate(go); }
        }
    }
}
