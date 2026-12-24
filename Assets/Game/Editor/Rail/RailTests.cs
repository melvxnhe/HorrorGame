// RailTests.cs  -  checks of the train-ride data, money, gate, boards, subtitles and the built stations (Design/Train/BUILD_PROMPT.md §7
// "RailTests 0 FAIL"). Batch: Tools/unity/run_method.sh Game.EditorTools.RailTests.RunBatch    (nothing is saved). The last part opens the
// four station scenes one after the other; it needs them as RailScenes.BuildIwatsukiBatch / BuildHigashiBatch write them.
// Lines: FTF-CHECK rail <name>: PASS / FAIL <detail>; exit 0 = no FAIL.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using HL = Game.RailLayout.Higashi;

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
            Texts();
            BoardColumns(tt);
            GateLane();
            WayHome();
            SubtitleStack(); RideCard();
            StationMaterials();
            StationScenes();
            RidesAndWaiting(tt);
            FirstHour(tt);                                                       // FR S
            OverFour();                                                          // review round 3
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

            // R3A-8 / FR-417: the night drone once per game night, on whatever way the player comes into it
            var n = new SaveData { clockMinutes = 19 * 60 + 21, savedUtc = "n1" }; string way = "";
            Action<string, float> go = (key, clock) => { n.clockMinutes = clock; way += SceneAmbience.TakeDrone(n, key) ? "1" : "0"; };
            go("train_night", 19 * 60 + 21); go("st_higashi_iwatsuki_night", 19 * 60 + 25); go("night", 20 * 60); go("night", 26 * 60); go("evening", 42 * 60); go("night", 44 * 60); go("st_iwatsuki_night", 45 * 60);
            Check("night drone: not in the carriage, at the first station or town scene of the night, not again after midnight, the next night again", way == "0100010", way);
            var loaded = JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(n)); bool cont = SceneAmbience.TakeDrone(loaded, "night");
            Func<string, string, SaveData> file = (scene, utc) => SaveSystem.Migrate(JsonUtility.FromJson<SaveData>("{\"saveVersion\":1,\"savedUtc\":\"" + utc + "\",\"scene\":\"" + scene + "\",\"clockMinutes\":1290}"));
            bool oldNight = SceneAmbience.TakeDrone(file("night", "o1"), "night"), first = SceneAmbience.TakeDrone(file("evening", "o2"), "night"), sameFile = SceneAmbience.TakeDrone(file("evening", "o2"), "night");
            Check("night drone: not on Continue or after death, not for an old save of the night town, once for a save made at dusk", !cont && !oldNight && first && !sameFile, cont + "/" + oldNight + "/" + first + "/" + sameFile);
            var night = AssetDatabase.LoadAssetAtPath<FtfAmbienceProfile>(FtfAudio.EditorTools.FtfAudioPresetBuilder.NightProfilePath);
            var heard = SceneAmbience.ProfileFor(night, "night", true); var quiet = SceneAmbience.ProfileFor(night, "night", false); var car = SceneAmbience.ProfileFor(night, "train_night", false);
            Check("night drone: the scene's own profile the first time, then one without it whose bed starts at once; the carriage 10 dB lower", heard == night && night.drone != null && quiet != night && quiet.drone == null && quiet.bedStartDelay == 0f
                  && quiet.bed == night.bed && quiet.bedLoudDb == night.bedLoudDb && car.drone == null && Mathf.Approximately(car.bedLoudDb, night.bedLoudDb - 10f), quiet.name + ", " + car.name);
            UnityEngine.Object.DestroyImmediate(quiet); UnityEngine.Object.DestroyImmediate(car);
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
            bool same = true; foreach (var k in keys) if (GameScenes.IsStation(k)) same &= ReferenceEquals(GameScenes.StationOf(k), RailNames.Get(GameScenes.StationOf(k)).id);
            Check("station of a key: no new string for the built stations (the open map asks every frame, J-C3)", same && GameScenes.StationOf("st_toyoharu_night") == "toyoharu" && GameScenes.StationOf("train_night") == "", same);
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

        // ================================================================== full-game pass, package B (DECISIONS FR-20..FR-24)

        const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        static void SetField(object o, string field, object v) { o.GetType().GetField(field, Any).SetValue(o, v); }
        static void SetStation(RailStation st) { typeof(RailStation).GetProperty("Current", Any).SetValue(null, st, null); }

        /// <summary>Names, amounts and the word for the card in the English lines (14-2, 13-9, 14-14).</summary>
        static void Texts()
        {
            var s = RailNames.Get(RailNames.Shichiri);
            Check("七里 is Nanasato", s.ja == "七里" && s.en == "Nanasato", s.ja + " " + s.en);
            Check("yen in English", IcCard.YenEn(1300) == "1,300 yen" && IcCard.YenEn(0) == "0 yen", IcCard.YenEn(1300));
            var go = new GameObject("rail_test_reader");
            try
            {
                string gate = go.AddComponent<GateReader>().Prompt, charge = go.AddComponent<FareMachine>().Prompt;
                Check("gate and bus use the same word", gate == BusDirector.PTap, gate + " / " + BusDirector.PTap);
                Check("ticket machine verb", charge == "Charge 1,000 yen", charge);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
            // no line builds an amount by hand or tells the player to touch the card
            var bad = new List<string>();
            foreach (var f in new[] { "Rail/TicketGate", "Rail/StaffWindow", "Rail/FareMachine", "Rail/GateReader", "Rail/TaxiStand", "Rail/RideController", "Transit/TransitMath", "Transit/TaxiDirector", "Transit/BusDirector" })
            {
                int n = 0;
                foreach (var line in System.IO.File.ReadAllLines("Assets/Game/Runtime/" + f + ".cs"))
                {
                    n++; if (line.TrimStart().StartsWith("//")) continue;
                    if (line.Contains("+ \" yen") || line.Contains("(\" yen") || line.Contains("\"円\", \" yen\"") || line.Contains("Touch your") || line.Contains("Touch it") || line.Contains("Touch card")) bad.Add(f + ":" + n);
                }
            }
            Check("amounts through YenEn, the card is tapped", bad.Count == 0, string.Join(", ", bad));
        }

        /// <summary>A Japanese font of this test's own: measuring adds glyphs to a dynamic font, the project's asset stays untouched.</summary>
        static TMP_FontAsset TestFont()
        {
            var ttf = AssetDatabase.LoadAssetAtPath<Font>(RailWiring.FontTtfPath);
            return ttf != null ? TMP_FontAsset.CreateFontAsset(ttf, 90, 9, UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic, true) : null;
        }

        /// <summary>Every text a departure board can show fits its column with air to the next one, in both languages (06-1).</summary>
        static void BoardColumns(RailTimetable tt)
        {
            var font = TestFont();
            if (font == null) { Check("board columns", false, "font missing: " + RailWiring.FontTtfPath); return; }
            var go = new GameObject("rail_test_board", typeof(RectTransform));
            try
            {
                var t = go.AddComponent<TextMeshPro>(); t.font = font; t.fontSize = 10f; t.enableAutoSizing = false; t.textWrappingMode = TextWrappingModes.NoWrap;   // size 10: 1 em = 1 unit
                foreach (bool en in new[] { false, true })
                {
                    var cols = en ? DepartureBoard.ColumnsEn : DepartureBoard.ColumnsJa;
                    var cells = new HashSet<string>[5]; for (int c = 0; c < 5; c++) cells[c] = new HashSet<string>();
                    foreach (bool last in new[] { false, true }) foreach (var type in new[] { "local", "section_rapid" }) cells[0].Add(DepartureBoard.TypeText(type, last, en));
                    foreach (var id in new[] { RailNames.Iwatsuki, RailNames.Higashi })
                        for (int i = 0; i < tt.Runs.Count; i++) { var s = tt.At(i, id); if (s.valid) { cells[1].Add(RailTimetable.Hhmm(s.dep)); cells[2].Add(en ? RailNames.DestEn(s.dest) : RailNames.DestJa(s.dest)); } }
                    cells[3].Add(DepartureBoard.CarsText(0, en)); cells[3].Add(DepartureBoard.CarsText(1, en));
                    foreach (var k in new[] { "1", "2", "3" }) cells[4].Add(k);
                    string over = ""; float air = 99f;
                    for (int c = 0; c < 5; c++)
                        foreach (var x in cells[c])
                        {
                            float free = cols[c + 1] - cols[c] - t.GetPreferredValues(x).x;
                            if (c < 4) air = Mathf.Min(air, free);
                            if (free < (c < 4 ? 0.25f : 0f)) over += " " + x + " (" + free.ToString("0.00") + ")";
                        }
                    float whole = t.GetPreferredValues(en ? "Service has ended for today." : "本日の運転は終了しました").x;
                    Check("board columns " + (en ? "English" : "Japanese") + ": no cell reaches the next one", over == "" && whole <= cols[5], "least air " + air.ToString("0.00") + " em" + over);
                }
            }
            finally { UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(font); }
        }

        /// <summary>The lane of a gate: a step back leaves it open, the far side closes it, a second tap on the open lane is harmless (06-9).</summary>
        static void GateLane()
        {
            var go = new GameObject("rail_test_gate");
            try
            {
                SetStation(null);                                             // no station = 岩槻: in is +x
                GameState.NewGame("evening", 18 * 60 + 40);
                var box = go.AddComponent<BoxCollider>(); var g = go.AddComponent<TicketGate>(); g.blocker = box;
                float t = Time.time;
                var r = g.Tap(true);
                Check("gate: a tap opens the lane", r == GateResult.Ok && g.IsOpen && !box.enabled, r);
                Check("gate: a rushed second tap is not read", g.Tap(true) == GateResult.NotRead && g.IsOpen, "ok");
                g.Watch(true, -1.2f, t + 1f); g.Watch(true, -0.4f, t + 1.4f); g.Watch(false, -1.6f, t + 2f);
                Check("gate: a step back leaves it open", g.IsOpen && !box.enabled, g.IsOpen);
                SetField(g, "lastTap", -10f); int bal = IcCard.Balance; r = g.Tap(true);
                Check("gate: a second tap on the open lane keeps it open", r == GateResult.Ok && g.IsOpen && IcCard.Inside && IcCard.Balance == bal, r);
                g.Watch(true, -1.2f, t + 3f); g.Watch(true, 1.2f, t + 3.8f); g.Watch(false, 1.6f, t + 3.9f);
                Check("gate: closes behind the player", !g.IsOpen && box.enabled, g.IsOpen);
                SetField(g, "lastTap", -10f);
                Check("gate: the card is in, a new tap on the closed lane goes to the staff", g.Tap(true) == GateResult.AlreadyInside && !g.IsOpen, "ok");
                IcCard.Rail.inStation = RailNames.Higashi; SetField(g, "lastTap", -10f); r = g.Tap(false);
                g.Watch(true, 1.2f, t + 1f); g.Watch(false, 1.6f, t + 1.5f); bool back = g.IsOpen;
                SetField(g, "lastTap", -10f); bal = IcCard.Balance; var again = g.Tap(false);
                g.Watch(true, 1.2f, t + 2f); g.Watch(true, -1.2f, t + 2.8f); g.Watch(false, -1.6f, t + 2.9f);
                Check("gate: the same on the way out, paid once", r == GateResult.Ok && back && again == GateResult.Ok && IcCard.Balance == bal && !IcCard.Inside && !g.IsOpen, r + " " + again + " " + IcCard.Balance);
                g.Open(0, 8f); g.Watch(false, 2f, t + 7f); bool waits = g.IsOpen;
                g.Watch(true, 0.5f, t + 9f); bool holds = g.IsOpen; g.Watch(false, 1.6f, t + 9.5f);
                Check("gate: the staff's lane waits, holds for someone in it, then times out", waits && holds && !g.IsOpen, waits + " " + holds);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        struct Purse
        {
            public bool higashi, paid; public int card, cash, legs; public string inAt;
            public string Key { get { return (higashi ? "H" : "I") + (paid ? "p" : "f") + card + "/" + cash + "/" + inAt + "/" + legs; } }
            public bool Home { get { return !higashi && !paid; } }
        }

        /// <summary>From the start money, every state of place, card and cash the two stations can lead to has a way back to the street of 岩槻
        /// that needs no taxi and no missed train (13-7). It plays the real windows, machines and card code.</summary>
        static void WayHome()
        {
            var go = new GameObject("rail_test_money");
            try
            {
                GameState.NewGame("evening", 18 * 60 + 40);
                var st = go.AddComponent<RailStation>(); var gate = go.AddComponent<TicketGate>(); var staff = go.AddComponent<StaffWindow>(); staff.wideLane = gate;
                var charge = go.AddComponent<FareMachine>(); var adjust = go.AddComponent<FareMachine>(); adjust.mode = FareMachine.Mode.Adjust;
                SetStation(st);
                float km = RailNames.Km(RailNames.Iwatsuki, RailNames.Higashi);
                Action<Purse> put = p =>
                {
                    st.stationId = p.higashi ? RailNames.Higashi : RailNames.Iwatsuki; staff.paidSide = p.paid;
                    var r = IcCard.Rail; r.icBalance = p.card; r.cash = p.cash; r.inStation = p.inAt; r.rideKm = p.legs * km;
                };
                Func<Purse, Purse> read = p => { var r = IcCard.Rail; p.card = r.icBalance; p.cash = r.cash; p.inAt = r.inStation; if (!IcCard.Inside) p.legs = 0; return p; };
                var next = new Dictionary<string, List<string>>(); var all = new Dictionary<string, Purse>(); var todo = new Queue<Purse>();
                Action<Purse> see = p => { if (!all.ContainsKey(p.Key)) { all[p.Key] = p; todo.Enqueue(p); } };
                see(new Purse { card = RailSave.StartBalance, cash = RailSave.StartCash, inAt = "" });
                bool free = false, settled = false;
                while (todo.Count > 0 && all.Count < 200000)
                {
                    var p = todo.Dequeue(); var to = next[p.Key] = new List<string>();
                    Action<Purse> go2 = q => { to.Add(q.Key); see(q); };
                    Action<Purse> through = q => { go2(q); q.paid = !q.paid; go2(q); };      // the lane opened: the player goes, or lets it close
                    string id = p.higashi ? RailNames.Higashi : RailNames.Iwatsuki; int fare;
                    put(p); if ((p.paid ? IcCard.Exit(id, out fare) : IcCard.Enter(id, 1120f)) == GateResult.Ok) through(read(p));
                    put(p); (p.paid ? adjust : charge).Interact(null); go2(read(p));
                    put(p); staff.Interact(null);
                    var after = read(p);
                    if (gate.IsOpen)
                    {
                        through(after); gate.Watch(false, 0f, float.MaxValue);
                        if (!p.paid) free = true; else if (after.card < p.card) settled = true;
                    }
                    else go2(after);
                    if (p.paid && p.legs < 3) { var q = p; q.higashi = !q.higashi; q.legs++; go2(q); }
                    if (p.higashi)                                                               // the taxi and the missed last train: they lead to more states, not to a way home
                    {
                        var q = p; q.higashi = q.paid = false; q.legs = 0; q.inAt = "";
                        if (!p.paid && p.cash >= TaxiStand.Fare) { q.cash = p.cash - TaxiStand.Fare; see(q); }
                        if (p.paid) { put(p); IcCard.SettleWithoutGate(); q.card = IcCard.Balance; q.cash = Mathf.Max(0, p.cash - TaxiStand.Fare); see(q); }
                    }
                }
                // backwards from the street of 岩槻
                var before = new Dictionary<string, List<string>>();
                foreach (var kv in next) foreach (var b in kv.Value) { List<string> l; if (!before.TryGetValue(b, out l)) before[b] = l = new List<string>(); l.Add(kv.Key); }
                var ok = new HashSet<string>(all.Where(kv => kv.Value.Home).Select(kv => kv.Key)); var back = new Queue<string>(ok);
                while (back.Count > 0) { List<string> l; if (before.TryGetValue(back.Dequeue(), out l)) foreach (var a in l) if (ok.Add(a)) back.Enqueue(a); }
                var stuck = all.Keys.Where(k => !ok.Contains(k)).ToList();
                Check("money: a way home from every state", stuck.Count == 0 && todo.Count == 0, all.Count + " states, " + stuck.Count + " stuck " + string.Join(" ", stuck.Take(5)));
                Check("money: the search met both staff rules", free && settled, "in for nothing " + free + ", out for the rest " + settled);

                put(new Purse { higashi = true, card = 141, cash = 400, inAt = "" }); staff.Interact(null);
                Check("staff: in without the minimum fare at 東岩槻", gate.IsOpen && IcCard.Rail.inStation == RailNames.Higashi && IcCard.Balance == 141 && IcCard.Cash == 400, IcCard.Rail.inStation);
                gate.Watch(false, 0f, float.MaxValue);
                put(new Purse { higashi = true, card = 141, cash = 1000, inAt = "" }); staff.Interact(null);
                Check("staff: not while the player can charge", !gate.IsOpen && !IcCard.Inside, IcCard.Inside);
                put(new Purse { card = 158, cash = 0, paid = true, inAt = RailNames.Iwatsuki, legs = 2 }); staff.Interact(null);
                Check("staff: out for what is on the card", gate.IsOpen && !IcCard.Inside && IcCard.Balance == 0, IcCard.Balance);
                gate.Watch(false, 0f, float.MaxValue);
                put(new Purse { card = 100, cash = 80, paid = true, inAt = RailNames.Iwatsuki, legs = 2 }); staff.Interact(null);
                Check("staff: the machine when the cash is enough for it", !gate.IsOpen && IcCard.Inside && IcCard.Balance == 100, IcCard.AdjustCost(RailNames.Iwatsuki));
            }
            finally { SetStation(null); UnityEngine.Object.DestroyImmediate(go); }
        }

        /// <summary>The two lines of an announcement at every subtitle size, with the box (02-14).</summary>
        static void SubtitleStack()
        {
            var font = TestFont();
            var go = new GameObject("rail_test_subtitle", typeof(RectTransform));
            try
            {
                var root = go.AddComponent<Canvas>(); root.renderMode = RenderMode.WorldSpace; ((RectTransform)go.transform).sizeDelta = FtfUiStyle.HudReference;
                RailWiring.Subtitle(go.transform, font);
                var rs = go.GetComponentInChildren<RailSubtitle>(true); var cr = (RectTransform)rs.transform;
                UnityEngine.Object.DestroyImmediate(rs.GetComponent<UnityEngine.UI.CanvasScaler>());
                rs.GetComponent<Canvas>().renderMode = RenderMode.WorldSpace; cr.sizeDelta = FtfUiStyle.HudReference; cr.localScale = Vector3.one;
                var en = rs.english.text; var ja = rs.japanese; float built = ja.rectTransform.anchoredPosition.y;
                var box = MenuSettingsApplier.MakeBox(en); box.also = ja; box.Set(true, 0.6f);
                var late = typeof(MenuSubtitleBox).GetMethod("LateUpdate", Any);
                var lines = new[] {
                    new[] { "まもなく、2番線に、各駅停車、春日部行きが参ります。危ないですから黄色い線の内側までお下がりください。", "The section express train for Takayanagi will soon arrive at track 2. Please stand behind the yellow line." },
                    new[] { "本日の運転は終了しました。", "You got off at Higashi-Iwatsuki. There are no more trains back tonight, so you took a taxi to Iwatsuki Station (1,300 yen)." },
                    new[] { "ドアが閉まります。", "Doors closing." } };
                foreach (float size in MenuSettingsTable.SubtitleSizes)
                {
                    en.fontSize = size; string bad = ""; float least = 99f;
                    foreach (var l in lines)
                    {
                        rs.Show(l[0], l[1], 5f); late.Invoke(box, null);
                        en.ForceMeshUpdate(); ja.ForceMeshUpdate();
                        Rect a = BoundsIn(cr, en), b = BoundsIn(cr, ja), f = RectIn(cr, (RectTransform)box.transform);
                        least = Mathf.Min(least, b.yMin - a.yMax);
                        if (b.yMin < a.yMax) bad += " overlap " + (a.yMax - b.yMin).ToString("0.0");
                        if (ja.rectTransform.anchoredPosition.y < built - 0.01f) bad += " below its place";
                        foreach (var q in new[] { a, b }) if (q.xMin < f.xMin || q.xMax > f.xMax || q.yMin < f.yMin || q.yMax > f.yMax) bad += " outside the box " + q + " / " + f;
                    }
                    Check("announcement lines at size " + size.ToString("0.0") + ": no overlap, both in the box", bad == "", "least gap " + least.ToString("0.0") + bad);
                }
                rs.english.Hide(); late.Invoke(box, null);
                Check("announcement box goes with the lines", !box.GetComponent<UnityEngine.UI.Image>().enabled, "ok");
            }
            finally { UnityEngine.Object.DestroyImmediate(go); if (font != null) UnityEngine.Object.DestroyImmediate(font); }
        }

        /// <summary>The black card "you got off ..." is a message, not speech: it can be read with subtitles off, the announcements stay off (A-C1).</summary>
        static void RideCard()
        {
            var font = TestFont(); var set = GameSettings.Current; bool subs = set.subtitles;
            var go = new GameObject("rail_test_card", typeof(RectTransform)); var prop = typeof(RailSubtitle).GetProperty("I"); var was = RailSubtitle.I;
            try
            {
                go.AddComponent<Canvas>(); RailWiring.Subtitle(go.transform, font);
                var rs = go.GetComponentInChildren<RailSubtitle>(true); var en = rs.english.text; var ja = rs.japanese;
                prop.GetSetMethod(true).Invoke(null, new object[] { rs });
                var follow = typeof(RailSubtitle).GetMethod("LateUpdate", Any);
                set.subtitles = false; MenuSettingsApplier.StyleSubtitle(en, set, font, font);
                rs.Show("次は、東岩槻です。", "The next station is Higashi-Iwatsuki.", 5f); follow.Invoke(rs, null);
                bool speech = en.color.a == 0f && ja.color.a == 0f;
                var card = (System.Collections.IEnumerator)typeof(RideController).GetMethod("ShowCard", Any).Invoke(null, new object[] { "タクシーで岩槻駅へ戻りました。", "You took a taxi to Iwatsuki Station (" + IcCard.YenEn(1300) + ")." });
                card.MoveNext(); follow.Invoke(rs, null);
                Check("card of a ride: readable with subtitles off", rs.english.IsShown && en.enabled && ja.enabled && en.color.a == 1f && ja.color.a == 1f && en.text.Contains(IcCard.YenEn(1300)), "alpha " + en.color.a + " / " + ja.color.a);
                rs.english.Hide(); follow.Invoke(rs, null); rs.Show("ドアが閉まります。", "Doors closing.", 5f); follow.Invoke(rs, null);
                Check("card of a ride: announcements stay off before and after it", speech && en.color.a == 0f && ja.color.a == 0f, "alpha " + en.color.a + " / " + ja.color.a);
            }
            finally
            {
                set.subtitles = subs; prop.GetSetMethod(true).Invoke(null, new object[] { was });
                UnityEngine.Object.DestroyImmediate(go); if (font != null) UnityEngine.Object.DestroyImmediate(font);
            }
        }

        static Rect BoundsIn(Transform root, TMP_Text t)
        {
            var b = t.textBounds; Vector2 a = root.InverseTransformPoint(t.transform.TransformPoint(b.min)), c = root.InverseTransformPoint(t.transform.TransformPoint(b.max));
            return Rect.MinMaxRect(a.x, a.y, c.x, c.y);
        }
        static Rect RectIn(Transform root, RectTransform t)
        {
            var c = new Vector3[4]; t.GetWorldCorners(c); Vector2 a = root.InverseTransformPoint(c[0]), b = root.InverseTransformPoint(c[2]);
            return Rect.MinMaxRect(a.x, a.y, b.x, b.y);
        }

        /// <summary>Lit panels, lamp heads and signs really emit, and their night twins follow the night gain (06-2, 06-15).</summary>
        static void StationMaterials()
        {
            var by = new Dictionary<string, Material>();
            foreach (var guid in AssetDatabase.FindAssets("t:Material", new[] { "Assets/Iwatsuki/Station/Materials" }))
            { var m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid)); if (m != null && m.HasProperty("_EmissionColor") && m.shader.name != "Iwatsuki/Scenery") by[AssetDatabase.GetAssetPath(m)] = m; }      // the window pictures need no keyword
            var dark = new List<string>(); var wrong = new List<string>(); int lit = 0, pairs = 0;
            foreach (var kv in by)
            {
                float e = kv.Value.GetColor("_EmissionColor").maxColorComponent; if (e < 0.001f) continue;
                lit++; if (!kv.Value.IsKeywordEnabled("_EMISSION")) dark.Add(kv.Value.name);
                Material night; if (!by.TryGetValue(kv.Key.Replace(".mat", "_Night.mat"), out night)) continue;
                if (night.GetTexture("_EmissionMap") != kv.Value.GetTexture("_EmissionMap")) continue;      // the town's facades: fewer windows burn at night, in a picture of its own
                pairs++; float q = night.GetColor("_EmissionColor").maxColorComponent / e;
                if (Mathf.Abs(q - StationBuilder.Cfg.NightLight) > 0.01f) wrong.Add(night.name + " x" + q.ToString("0.00"));
            }
            Check("station: every emissive material emits", lit > 20 && dark.Count == 0, lit + " lit, dark: " + string.Join(", ", dark.Take(8)));
            Check("station: night emission x " + StationBuilder.Cfg.NightLight.ToString("0.00"), pairs > 20 && wrong.Count == 0, pairs + " pairs, wrong: " + string.Join(", ", wrong.Take(8)));
        }

        // ------------------------------------------------------------------ the built stations

        struct Street { public string stairs; public float x, zt, zb; }

        static void StationScenes()
        {
            foreach (var id in new[] { RailNames.Iwatsuki, RailNames.Higashi })
            {
                bool hi = id == RailNames.Higashi;
                var streets = hi
                    ? new[] { new Street { stairs = "Hi_Stair_North", x = HL.NorthStairX.x + StationBuilder.HCfg.NorthStairsW * 0.5f, zt = HL.NorthStairTopZ, zb = HL.NorthStairBottomZ },
                              new Street { stairs = "Hi_Stair_South", x = HL.SouthStairX.x + StationBuilder.HCfg.SouthStairsW * 0.5f, zt = HL.SouthStairTopZ, zb = HL.SouthStairBottomZ } }
                    : new[] { new Street { stairs = "Stair_East", x = 0f, zt = RailLayout.EastStairTopZ, zb = RailLayout.EastStairTopZ - RailLayout.EastStairRun },
                              new Street { stairs = "Stair_West", x = 0f, zt = RailLayout.WestStairTopZ, zb = RailLayout.WestStairTopZ + RailLayout.WestStairRun } };
                var evening = new Dictionary<string, float>();
                foreach (var time in new[] { "evening", "night" })
                {
                    string path = GameScenes.PathOf(GameScenes.Station(id, time)), at = id + " " + time;
                    Scene scene; bool open = SceneManager.GetSceneByPath(path).isLoaded;          // run from the menu with this scene open: leave it
                    try { scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Additive); }
                    catch (Exception e) { Check(at + ": scene opens", false, e.Message); continue; }
                    try
                    {
                        Physics.SyncTransforms();
                        Lamps(scene, at, evening, time == "night");
                        Tubes(scene, at); PlatesAndLamps(scene, at); FencesClosed(scene, at, hi); SkyLight(scene, at); TimeTwins(scene, at, time == "night"); TownKits(scene, at, id); ClosedMachines(scene, at, hi); OwnMaps(scene, at, id); SolidThings(scene, at, hi); TrainLight(scene, at); ProbesFree(scene, at);
                        foreach (var s in streets) StreetStairs(scene, at, s);
                        Boards(scene, at);
                        if (!hi) Entrance(scene, at);
                    }
                    finally { if (!open) EditorSceneManager.CloseScene(scene, true); }
                }
            }
            foreach (bool night in new[] { false, true })                                       // the running train has the same sky
            {
                string path = RailScenes.PathOf(RailScenes.Kind.Train, night), at = "train " + (night ? "night" : "evening"); bool open = SceneManager.GetSceneByPath(path).isLoaded;
                try { var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Additive); try { SkyLight(scene, at); SceneryBlend(scene, at); } finally { if (!open) EditorSceneManager.CloseScene(scene, true); } }
                catch (Exception e) { Check(at + ": scene opens", false, e.Message); }
            }
        }

        static IEnumerable<T> All<T>(Scene s) where T : Component { return s.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<T>(true)); }

        static void Lamps(Scene scene, string at, Dictionary<string, float> evening, bool night)
        {
            var lamps = All<Light>(scene).Where(l => l.transform.parent != null && l.transform.parent.name == StationNames.Lights).ToList();
            if (!night) { foreach (var l in lamps) evening[l.name] = l.intensity; Check(at + ": station lamps", lamps.Count > 20, lamps.Count); return; }
            var bad = lamps.Where(l => { float e; return !evening.TryGetValue(l.name, out e) || Mathf.Abs(l.intensity - e * StationBuilder.Cfg.NightLight * (l.name.StartsWith("Canopy_") ? StationBuilder.Cfg.CanopyNight : l.name.StartsWith("Entrance_") ? StationBuilder.HCfg.EntranceNight : 1f)) > 0.005f; }).ToList();      // FR-486: the platform tubes that burn carry the dark ones
            var names = new HashSet<string>(lamps.Select(l => l.name)); var off = evening.Keys.Where(n => !names.Contains(n)).ToList(); var odd = off.Where(n => !n.StartsWith("Canopy_") && !n.StartsWith("BikePark_") && !n.Contains("Cafe")).ToList();      // FR-361, FR-484: at night only groups of tubes are off
            Check(at + ": every lamp x " + StationBuilder.Cfg.NightLight.ToString("0.00") + " of the evening, platforms x " + (StationBuilder.Cfg.NightLight * StationBuilder.Cfg.CanopyNight).ToString("0.00"), lamps.Count > 20 && bad.Count == 0,
                  lamps.Count + " lamps, wrong: " + string.Join(", ", bad.Take(5).Select(l => l.name + " " + l.intensity)));
            Check(at + ": only tubes of the canopies and the bike park and the café are off", off.Count > 0 && off.Count < evening.Count / 3 && odd.Count == 0, off.Count + " of " + evening.Count + " off, others: " + string.Join(", ", odd.Take(5)));
        }

        /// <summary>World positions of the triangles (their centres) of one material in a mesh.</summary>
        static List<Vector3> Parts(MeshRenderer r, string material)
        {
            var l = new List<Vector3>(); var mesh = r.GetComponent<MeshFilter>().sharedMesh; var v = mesh.vertices; var m = r.sharedMaterials;
            for (int s = 0; s < m.Length; s++)
            {
                if (m[s] == null || (m[s].name != material && m[s].name != material + "_Night")) continue; var t = mesh.GetTriangles(s);
                for (int i = 0; i < t.Length; i += 3) l.Add(r.transform.TransformPoint((v[t[i]] + v[t[i + 1]] + v[t[i + 2]]) / 3f));
            }
            return l;
        }

        /// <summary>R4R-2: a lamp under the canopy or in the bike park hangs under a tube that burns, and tubes that burn have a lamp: evening and night
        /// had written one mesh file, so one of the two scenes showed the other's tubes.</summary>
        static void Tubes(Scene scene, string at)
        {
            var lamps = All<Light>(scene).Where(l => l.name.StartsWith("Canopy_") || l.name.StartsWith("BikePark_")).Select(l => l.transform.position).ToList();
            foreach (var r in All<MeshRenderer>(scene).Where(x => x.name == "Canopy_P1" || x.name == "Canopy_Island" || x.name == "Hi_Canopy" || x.name == "PlazaProps"))
            {
                bool park = r.name == "PlazaProps"; var lit = Parts(r, "Station_LedPanel"); var b = r.bounds; float reach = park ? 1.2f : 2.6f;      // a stretch of canopy is 5 m long with its lamps in the middle
                var mine = lamps.Where(p => p.x > b.min.x && p.x < b.max.x && p.z > b.min.z - 0.5f && p.z < b.max.z + 0.5f && Mathf.Abs(p.y - (park ? p.y : b.center.y)) < 2.5f).ToList();
                Func<Vector3, Vector3, bool> near = (p, q) => Mathf.Abs(p.x - q.x) < reach && Mathf.Abs(p.z - q.z) < 3f && Mathf.Abs(p.y - q.y) < 1.2f;
                int dark = mine.Count(p => !lit.Any(q => near(p, q))), alone = lit.Count(q => !mine.Any(p => near(p, q)));
                Check(at + ": lamps and burning tubes of " + r.name + " belong together", mine.Count > 3 && lit.Count > 0 && dark <= mine.Count * (park ? 0f : 0.2f) && alone <= lit.Count * (park ? 0f : 0.3f),
                      mine.Count + " lamps, " + dark + " under a dark tube; " + lit.Count / 6 + " burning tubes, " + alone / 6 + " without a lamp");                 // some: no lamp beside a departure board, no tube over a stair; the other time's tubes give 50 and 60 %
            }
        }

        /// <summary>C7D-1: no lamp of the canopies hangs in or right beside a plate (7 cm over one it laid a dark band of 2 m over the whole platform and into
        /// the train's light anchors); C7E-2: no rectangle light ends at Unity's 10 m, the baker cuts them hard there.</summary>
        static void PlatesAndLamps(Scene scene, string at)
        {
            var lights = All<Light>(scene).ToList(); var lamps = lights.Where(l => l.name.StartsWith("Canopy_")).ToList(); var bad = new List<string>(); int plates = 0;
            foreach (var r in All<MeshRenderer>(scene).Where(x => x.name.Contains("Sign_") && (x.name.Contains("track_") || x.name.EndsWith("platform_exit"))))      // one mesh per picture: a triangle is half a plate
            {
                var mesh = r.GetComponent<MeshFilter>().sharedMesh; if (mesh == null || !mesh.isReadable) continue; var v = mesh.vertices; var t = mesh.triangles;
                for (int i = 0; i + 2 < t.Length; i += 3)
                {
                    var c = r.transform.TransformPoint((v[t[i]] + v[t[i + 1]] + v[t[i + 2]]) / 3f); plates++;
                    foreach (var l in lamps) { var d = l.transform.position - c; if (Mathf.Abs(d.x) < 0.6f && Mathf.Abs(d.z) < 1.5f && Mathf.Abs(d.y) < 1.2f) bad.Add(r.name + " at x " + c.x.ToString("0.0") + " / " + l.name); }
                }
            }
            Check(at + ": no canopy lamp hangs in a hanging sign", plates > 7 && lamps.Count > 3 && bad.Count == 0, plates / 2 + " faces, " + lamps.Count + " lamps" + (bad.Count > 0 ? "; " + string.Join(", ", bad.Take(4)) : ""));
            var rects = lights.Where(l => l.type == LightType.Rectangle).ToList(); int near = rects.Count(l => l.range < 15f);
            Check(at + ": rectangle lights reach further than Unity's 10 m", rects.Count > 0 && near == 0, rects.Count + " rectangles, " + near + " cut short");
        }

        /// <summary>R4R-1: whoever looks down at the foot of the railway fences sees ground, not sky: an upward face under every point 0.6 m to both sides.</summary>
        static void FencesClosed(Scene scene, string at, bool hi)
        {
            var fences = hi ? new[] { -HL.FenceZ, HL.FenceZ } : new[] { StationBuilder.Cfg.CorridorZ0, RailLayout.NorthFenceZ };
            var tris = fences.Select(z => new List<Vector3>()).ToArray();
            foreach (var f in All<MeshFilter>(scene))
            {
                var r = f.GetComponent<MeshRenderer>(); if (r == null || f.sharedMesh == null || !f.sharedMesh.isReadable) continue; var b = r.bounds;
                if (b.min.y > 1.3f || !fences.Any(z => b.min.z < z + 0.7f && b.max.z > z - 0.7f)) continue;
                var v = f.sharedMesh.vertices.Select(f.transform.TransformPoint).ToArray(); var t = f.sharedMesh.triangles;
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 a = v[t[i]], c = v[t[i + 1]], d = v[t[i + 2]]; if (Vector3.Cross(c - a, d - a).normalized.y < 0.3f || Mathf.Min(a.y, Mathf.Min(c.y, d.y)) > 1.3f) continue;
                    float lo = Mathf.Min(a.z, Mathf.Min(c.z, d.z)), up = Mathf.Max(a.z, Mathf.Max(c.z, d.z));
                    for (int k = 0; k < fences.Length; k++) if (lo < fences[k] + 0.7f && up > fences[k] - 0.7f) { tris[k].Add(a); tris[k].Add(c); tris[k].Add(d); }
                }
            }
            for (int k = 0; k < fences.Length; k++)
            {
                int n = 0, open = 0; string first = ""; var l = tris[k];
                for (float x = RailLayout.LineX0 + 3.1f; x < RailLayout.LineX1; x += 7.3f)
                    for (float dz = -0.6f; dz <= 0.601f; dz += 0.0923f)
                    {
                        var p = new Vector2(x, fences[k] + dz); bool under = false;
                        for (int i = 0; i < l.Count && !under; i += 3)
                        {
                            float s0 = Side(p, l[i], l[i + 1]), s1 = Side(p, l[i + 1], l[i + 2]), s2 = Side(p, l[i + 2], l[i]);
                            under = (s0 >= -1e-5f && s1 >= -1e-5f && s2 >= -1e-5f) || (s0 <= 1e-5f && s1 <= 1e-5f && s2 <= 1e-5f);
                        }
                        n++; if (!under) { open++; if (first == "") first = ", first at x " + x.ToString("0.0") + " z " + p.y.ToString("0.00"); }
                    }
                Check(at + ": no sky under the fence at z " + fences[k].ToString("0.0"), n > 1000 && open == 0, open + " of " + n + " points open" + first);
            }
        }
        static float Side(Vector2 p, Vector3 a, Vector3 b) { return (b.x - a.x) * (p.y - a.z) - (b.z - a.z) * (p.x - a.x); }

        /// <summary>FR-482: the light of the sky is in the lightmap. A sun with hard edges came back as salmon patches (critic of round 2, point 9).</summary>
        static void SkyLight(Scene scene, string at)
        {
            var sky = All<Light>(scene).Where(l => l.type == LightType.Directional && l.isActiveAndEnabled).ToList(); var hard = sky.Where(l => l.lightmapBakeType != LightmapBakeType.Baked).ToList();
            Check(at + ": sun, moon and sky glow are Baked", sky.Count == 2 && hard.Count == 0, string.Join(", ", sky.Select(l => l.name + " " + l.lightmapBakeType)));
        }

        /// <summary>FR-481: what has a file for the night uses it at night and only then (each scene is built in an Editor run of its own, so the build cannot see it).</summary>
        static void TimeTwins(Scene scene, string at, bool night)
        {
            var wrong = new SortedSet<string>(StringComparer.Ordinal); int twins = 0;
            Action<UnityEngine.Object> look = o =>
            {
                string p = o != null ? AssetDatabase.GetAssetPath(o) : ""; if (!p.StartsWith("Assets/Iwatsuki/Station/Meshes/Station/", StringComparison.Ordinal) && !p.StartsWith("Assets/Iwatsuki/Station/Materials/Station/", StringComparison.Ordinal)) return;      // the moving trains have one set for both times
                string stem = p.Substring(0, p.LastIndexOf('.')), ext = p.Substring(stem.Length); bool own = stem.EndsWith("_Night", StringComparison.Ordinal); if (own) twins++;
                if (own ? !night : night && File.Exists(stem + "_Night" + ext)) wrong.Add(Path.GetFileName(p));
            };
            foreach (var f in All<MeshFilter>(scene)) look(f.sharedMesh); foreach (var r in All<MeshRenderer>(scene)) foreach (var m in r.sharedMaterials) look(m);
            Check(at + ": meshes and materials of its own time of day", wrong.Count == 0 && (twins > 5) == night, twins + " night twins in use, wrong: " + string.Join(", ", wrong.Take(5)));
        }

        /// <summary>FR-483: the drinks machines are the street's, each with its materials and one lamp in front; FR-527: and its hum.</summary>
        static void TownKits(Scene scene, string at, string station)
        {
            var root = All<Transform>(scene).FirstOrDefault(t => t.name == StationRoom.Kits); if (root == null) { Check(at + ": town kits", false, "no TownKits"); return; }
            int bare = root.GetComponentsInChildren<MeshRenderer>(true).Count(r => r.sharedMaterials.Any(m => m == null)), machines = 0; foreach (Transform t in root) if (t.name.StartsWith("Vending_")) machines++;
            int lamps = All<Light>(scene).Count(l => l.name.StartsWith("Glow_Vending_"));
            Check(at + ": drinks machines of the street, with materials and a lamp each", machines > 3 && machines == lamps && bare == 0, machines + " machines, " + lamps + " lamps, " + root.childCount + " kits, " + bare + " without a material");
            var snd = All<RailSounds>(scene).FirstOrDefault(); var town = snd != null ? snd.town : null; var hums = StationRoom.Machines(town, root, station); int hall = hums.Count(h => h.wallDb < 0f);
            Check(at + ": every drinks machine hums, one of them in the hall", hums.Length == machines && machines > 3 && hall == 1 && hums.All(h => town.hums[h.hum].clip != null), hums.Length + " of " + machines + " hum, " + hall + " in the hall");
        }

        /// <summary>R5R-2 / FR-526: the area map and the route map in the hall say 現在地 and 当駅 of this station, and the timetable is its own: 東岩槻 had hung
        /// the two maps of 岩槻. Which pictures hang there is read from the texture coordinates of the furniture.</summary>
        static void OwnMaps(Scene scene, string at, string station)
        {
            var uv = new HashSet<Vector2Int>(); Func<Vector2, Vector2Int> px = q => new Vector2Int(Mathf.RoundToInt(q.x * 2048f), Mathf.RoundToInt(q.y * 2048f));
            foreach (var f in All<MeshFilter>(scene)) if (f.name.Contains("Furniture_") && f.sharedMesh != null) foreach (var q in f.sharedMesh.uv) uv.Add(px(q));
            var rects = StationBuilder.StationArtRects(); var here = StationBuilder.MapStations(); string own = RailNames.Get(station).ja, sheet = station == RailNames.Higashi ? "h_timetable" : "timetable";
            var hung = rects.Where(r => uv.Contains(px(r.Value.min)) && uv.Contains(px(r.Value.max))).Select(r => r.Key).ToList(); var maps = hung.Where(here.ContainsKey).ToList(); var sheets = hung.Where(i => i.EndsWith("timetable", StringComparison.Ordinal)).ToList();
            Check(at + ": maps and timetable of its own station", maps.Count == 2 && maps.All(m => here[m] == own) && sheets.Count == 1 && sheets[0] == sheet, string.Join(", ", maps.Select(m => m + " (" + here[m] + ")").Concat(sheets)));
        }

        /// <summary>R5R-1 / FR-525: nothing that one sees lets the player walk through it. First every place where he can stand, from the arrival points on (a grid of
        /// 0.3 m, capsule of 0.3 x 1.8 m, steps up to 0.45 m); then every point of the station's meshes 0.3 to 1.75 m over such a place: a collider must be
        /// within 0.5 m of it (tips of handrails and poster frames are). The town's kits: none stands where the player can stand.</summary>
        static void SolidThings(Scene scene, string at, bool hi)
        {
            const float cell = 0.3f, step = 0.45f; const QueryTriggerInteraction no = QueryTriggerInteraction.Ignore; var stand = new Dictionary<long, List<float>>(); var todo = new Stack<Vector3>(); int places = 0;
            Func<float, float, long> key = (x, z) => ((long)Mathf.RoundToInt(x / cell) << 32) | (uint)Mathf.RoundToInt(z / cell); List<float> on;
            Func<float, float, float, float, bool> free = (x, y, z, r) => !Physics.CheckCapsule(new Vector3(x, y + 0.35f + r, z), new Vector3(x, y + 1.8f - r, z), r, ~0, no);
            Action<float, float, float> go = (x, y, z) =>
            {
                RaycastHit h; x = Mathf.RoundToInt(x / cell) * cell; z = Mathf.RoundToInt(z / cell) * cell;
                if (!Physics.Raycast(new Vector3(x, y + step, z), Vector3.down, out h, step + 0.6f, ~0, no) || h.normal.y < 0.7f) return;
                List<float> l; long k = key(x, z); if (!stand.TryGetValue(k, out l)) stand[k] = l = new List<float>(2);
                foreach (float q in l) if (Mathf.Abs(q - h.point.y) < 0.3f) return;
                if (!free(x, h.point.y, z, 0.3f)) return;
                l.Add(h.point.y); places++; todo.Push(new Vector3(x, h.point.y, z));
            };
            foreach (var s in hi ? new[] { HL.SpawnNorth, HL.SpawnSouth, HL.SpawnIsland } : new[] { RailLayout.SpawnFromTown, new Vector3(0f, RailLayout.PlatformTopY, -10f), new Vector3(0f, RailLayout.ConcourseY, 0f) }) go(s.x, s.y, s.z);
            while (todo.Count > 0) { var p = todo.Pop(); go(p.x + cell, p.y, p.z); go(p.x - cell, p.y, p.z); go(p.x, p.y, p.z + cell); go(p.x, p.y, p.z - cell); }

            float low = stand.Values.SelectMany(l => l).DefaultIfEmpty(0f).Min(); var open = new List<string>(); int meshes = 0;
            foreach (var r in All<MeshRenderer>(scene))
            {
                var f = r.GetComponent<MeshFilter>(); var mesh = f != null ? f.sharedMesh : null; if (mesh == null || !r.enabled || !r.gameObject.activeInHierarchy || !AssetDatabase.GetAssetPath(mesh).StartsWith("Assets/Iwatsuki/Station/Meshes/", StringComparison.Ordinal)) continue;
                var v = mesh.vertices; var t = mesh.triangles; for (int i = 0; i < v.Length; i++) v[i] = r.transform.TransformPoint(v[i]); meshes++; int bad = 0; var first = Vector3.zero;
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 a = v[t[i]], b = v[t[i + 1]] - a, c = v[t[i + 2]] - a; if (Mathf.Max(a.y, Mathf.Max(a.y + b.y, a.y + c.y)) < low + 0.3f) continue;
                    int n = Mathf.Clamp(Mathf.CeilToInt(Mathf.Sqrt(Mathf.Max(b.sqrMagnitude, Mathf.Max(c.sqrMagnitude, (c - b).sqrMagnitude))) / 0.15f), 1, 300);
                    for (int m = 0; m <= n; m++)
                        for (int k = 0; k <= n - m; k++)
                        {
                            var p = a + b * ((float)m / n) + c * ((float)k / n); if (!stand.TryGetValue(key(p.x, p.z), out on)) continue;
                            foreach (float y in on) if (p.y > y + 0.3f && p.y < y + 1.75f && free(p.x, y, p.z, 0.5f)) { if (bad++ == 0) first = p; break; }
                        }
                }
                if (bad > 0) open.Add(r.name + " at " + first.ToString("0.0") + " (" + bad + " points)");
            }
            var kits = All<Transform>(scene).FirstOrDefault(q => q.name == StationRoom.Kits);
            if (kits != null)
                foreach (Transform q in kits)
                {
                    var rs = q.GetComponentsInChildren<MeshRenderer>(true); if (rs.Length == 0) continue; var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
                    if (stand.TryGetValue(key(b.center.x, b.center.z), out on) && on.Any(y => Mathf.Abs(y - b.min.y) < 0.3f)) open.Add(q.name + " at " + b.center.ToString("0.0"));
                }
            Check(at + ": the player cannot walk through anything he sees", places > 30000 && meshes > 20 && open.Count == 0, places + " places, " + meshes + " meshes, open: " + string.Join(", ", open.Take(6)));
        }

        /// <summary>FR-488: one ticket machine of each station works, the others are out of order or asleep and cannot be used.</summary>
        static void ClosedMachines(Scene scene, string at, bool hi)
        {
            var root = All<Transform>(scene).FirstOrDefault(t => t.name == StationNames.TicketMachines); int all = 0, use = 0; string bad = "";
            if (root != null)
                foreach (Transform m in root)
                {
                    bool screen = m.Find(StationNames.Screen) != null, works = m.GetComponentInChildren<FareMachine>(true) != null; all++; if (works) use++;
                    if (screen != works || m.GetComponentInChildren<Collider>(true) == null) bad += " " + m.name;
                }
            Check(at + ": one ticket machine works, the others are closed", all == (hi ? 2 : 3) && use == 1 && bad == "", all + " machines, " + use + " in use" + bad);
        }

        /// <summary>FR-690, FR-692: every car of the platform trains reads the platform's light point by point and throws its own light on the platform.</summary>
        static void TrainLight(Scene scene, string at)
        {
            var bad = new List<string>(); int cars = 0;
            foreach (var pt in All<PlatformTrain>(scene)) if (pt.train != null) foreach (Transform car in pt.train.transform)
                { if (car.Find(CarNames.Body) == null) continue; cars++; string p = CarriageBuilder.PlatformLightProblem(car); if (p != null) bad.Add("track " + pt.track + " " + car.name + " " + p); }
            Check(at + ": cars take the light of the platform and give theirs", cars >= 12 && bad.Count == 0, cars + " cars, wrong: " + string.Join(", ", bad.Take(4)));
        }

        /// <summary>FR-740: no light probe stands inside something solid; it bakes black there and turns the things near it black.</summary>
        static void ProbesFree(Scene scene, string at)
        {
            var bad = new List<string>(); int n = 0;
            var solids = All<BoxCollider>(scene).Where(c => !c.isTrigger && c.GetComponentsInParent<Transform>(true).Any(q => q.name == StationNames.Colliders && q.parent != null && q.parent.name == StationNames.Root)).ToArray();      // not those of the trains
            foreach (var g in All<LightProbeGroup>(scene))
                foreach (var q in g.probePositions) { n++; var p = g.transform.TransformPoint(q); var c = solids.FirstOrDefault(b => StationBuilder.InsideBox(b, p, 0f)); if (c != null) bad.Add(c.name + " " + p.ToString("0.0")); }
            Check(at + ": no light probe inside a solid thing", n > 1000 && solids.Length > 50 && bad.Count == 0, n + " probes, " + solids.Length + " solid boxes, inside: " + bad.Count + " " + string.Join(", ", bad.Take(4)));
        }

        /// <summary>FR-487: the window pictures are blended, drawn from the far one to the near one, all before the panes.</summary>
        static void SceneryBlend(Scene scene, string at)
        {
            int n = 0; string bad = "";
            foreach (var r in All<MeshRenderer>(scene))
            {
                var m = r.sharedMaterial; if (m == null || !m.name.StartsWith("Scn_", StringComparison.Ordinal)) continue;
                string id = m.name.Substring(4); int want = id.StartsWith("far") ? 2900 : id.StartsWith("mid") ? 2910 : id.StartsWith("near") ? 2920 : 0; if (want == 0) continue;
                n++; if (m.shader.name != "Iwatsuki/Scenery" || m.renderQueue != want) bad += " " + m.name + " " + m.shader.name + " " + m.renderQueue;
            }
            Check(at + ": scenery blended, far before mid before near before the panes", n >= 20 && bad == "", n + " pictures" + bad);
        }

        /// <summary>The centre rail stops a player who walks across it (06-11); the roof lies on the walls all the way down (06-12).</summary>
        static void StreetStairs(Scene scene, string at, Street s)
        {
            float dir = Mathf.Sign(s.zb - s.zt), run = Mathf.Abs(s.zb - s.zt); var hits = new List<string>();
            foreach (float q in new[] { 0.2f, 0.5f, 0.8f })                                     // first flight, landing, second flight
            {
                RaycastHit floor, hit; float z = s.zt + dir * run * q; var over = new Vector3(s.x + 1.2f, RailLayout.ConcourseY - (RailLayout.ConcourseY - RailLayout.PlazaY) * q + 2f, z);
                if (!Physics.Raycast(over, Vector3.down, out floor, 4f, ~0, QueryTriggerInteraction.Ignore)) { hits.Add("no floor at " + z); continue; }
                Vector3 a = floor.point + Vector3.up * 0.45f, b = floor.point + Vector3.up * 1.4f;
                bool stops = Physics.CapsuleCast(a, b, 0.3f, Vector3.left, out hit, 2f, ~0, QueryTriggerInteraction.Ignore) && hit.collider.name.Contains("_Rail_");
                if (!stops) hits.Add("open at " + z.ToString("0.0"));
            }
            Check(at + ": centre rail of " + s.stairs + " is solid", hits.Count == 0, string.Join(", ", hits));

            var r = All<MeshRenderer>(scene).FirstOrDefault(m => m.name == s.stairs);
            int sub = r != null ? Array.FindIndex(r.sharedMaterials, m => m != null && m.name == "Station_Ceiling") : -1;
            if (sub < 0) { Check(at + ": roof of " + s.stairs, false, "mesh or its ceiling not found"); return; }
            var mesh = r.GetComponent<MeshFilter>().sharedMesh; var v = mesh.vertices;
            var under = mesh.GetTriangles(sub).Select(i => r.transform.TransformPoint(v[i])).ToList();
            float top = under.Max(p => p.y), low = under.Min(p => p.y); float zTop = under.First(p => p.y == top).z, zLow = under.First(p => p.y == low).z;
            float wt = RailLayout.ConcourseY + RailLayout.ConcourseCeiling + 0.25f, wl = RailLayout.PlazaY + 3.65f, gap = -99f;      // the wall tops (StreetStairShell, HStreetStairs)
            for (int i = 0; i <= 4; i++)
            {
                float z = Mathf.Lerp(s.zt, s.zb, i / 4f);
                gap = Mathf.Max(gap, Mathf.LerpUnclamped(top, low, (z - zTop) / (zLow - zTop)) - Mathf.Lerp(wt, wl, i / 4f));
            }
            Check(at + ": no gap between walls and roof of " + s.stairs, gap <= 0.02f, "largest " + gap.ToString("0.000") + " m");
        }

        /// <summary>The rows fit the height of every board at the letter size that fills its width (06-1).</summary>
        static void Boards(Scene scene, string at)
        {
            int n = 0; float smallest = 99f; string bad = "";
            foreach (var b in All<DepartureBoard>(scene))
            {
                if (b.text == null) { bad += " " + b.name + " without text"; continue; }
                n++;
                foreach (bool en in new[] { false, true })
                {
                    b.FitText(en);
                    int rows = b.track > 0 ? 2 : 4; float em = b.text.fontSize * 0.1f, h = em * (rows + (rows - 1) * b.text.lineSpacing * 0.01f);
                    smallest = Mathf.Min(smallest, em);
                    if (b.text.enableAutoSizing || h > b.text.rectTransform.rect.height + 0.01f) bad += " " + b.name + " " + h.ToString("0.00") + " > " + b.text.rectTransform.rect.height.ToString("0.00");
                }
            }
            Check(at + ": rows fit the departure boards", n > 0 && bad == "", n + " boards, smallest letters " + (smallest * 100f).ToString("0.0") + " cm" + bad);
        }

        /// <summary>岩槻's forecourt: the lit name over the stairs, the warm lamp, and a free straight way from the town side (06-13).</summary>
        static void Entrance(Scene scene, string at)
        {
            var sign = All<MeshRenderer>(scene).FirstOrDefault(m => m.name == "Sign_front_iwatsuki");
            var mat = sign != null ? sign.sharedMaterial : null; var c = sign != null ? sign.bounds.center : Vector3.zero;
            Check(at + ": lit station name over the entrance", mat != null && mat.mainTexture != null && mat.IsKeywordEnabled("_EMISSION") && c.y > 3.5f && c.y < 6f && c.z < -47f, c + " " + (mat != null ? mat.name : "none"));
            Check(at + ": warm lamp at the entrance", All<Light>(scene).Any(l => l.name == "Entrance" && l.color.r > l.color.b * 2f), "ok");
            RaycastHit hit; float x = 1.2f, z = RailLayout.SpawnFromTown.z;                    // beside the centre rail
            bool blocked = Physics.CapsuleCast(new Vector3(x, 0.5f, z), new Vector3(x, 1.4f, z), 0.3f, Vector3.forward, out hit, 27.5f, ~0, QueryTriggerInteraction.Ignore);
            Check(at + ": straight way from the town side to the stairs", !blocked, blocked ? hit.collider.name + " at " + hit.point : "free");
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
            Check("scenery: every tile has its own picture", tiles == 20 && missing == 0 && files.Count == 2 * tiles + 2, shape + files.Count + " files, " + missing + " missing or twice");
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

            string ab = RideController.AboardEn("section_rapid", "kashiwa", RailNames.Toyoharu) + " | " + RideController.AboardEn("local", "omiya", RailNames.Iwatsuki);
            Check("on board: the train's type in small letters, as on the platform (R5U-4)", ab == "This is the section express train bound for Kashiwa. The next station is Toyoharu. | This is the local train bound for Omiya. The next station is Iwatsuki.", ab);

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

        /// <summary>R3F-5: the player stands on the platform over 04:00, where the service day (and the clock of the platform trains) starts again: a
        /// train that stops then stays and leaves in time, and the first train of the new day comes.</summary>
        static void OverFour()
        {
            const System.Reflection.BindingFlags own = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
            var go = new GameObject("rail_test_four"); var body = new GameObject("train"); body.transform.SetParent(go.transform, false);
            float clock0 = GameState.Data.clockMinutes;
            try
            {
                var pt = go.AddComponent<PlatformTrain>(); pt.train = body; pt.announce = false;
                Action<string, object> put = (f, v) => typeof(PlatformTrain).GetField(f, own).SetValue(pt, v);
                put("inited", true); put("lamps", new Renderer[0]);
                var stops = (System.Collections.IList)typeof(PlatformTrain).GetField("stops", own).GetValue(pt); var stop = typeof(PlatformTrain).GetNestedType("StopRef", System.Reflection.BindingFlags.NonPublic);
                foreach (var at in new[] { new[] { 1, Hm(3, 59) + 30.0, 60.0 }, new[] { 2, Hm(5, 5), 30.0 } })
                {
                    var o = Activator.CreateInstance(stop);
                    stop.GetField("run").SetValue(o, (int)at[0]); stop.GetField("arr").SetValue(o, at[1]); stop.GetField("dep").SetValue(o, at[1] + at[2]); stops.Add(o);
                }
                var step = typeof(PlatformTrain).GetMethod("Step", own); string seen = ""; const float dt = 0.1f;
                for (int i = 0; i < 67 * 600; i++)                                         // 3:58:50 to 5:05:50
                {
                    double sec = 3 * 3600 + 58 * 60 + 50 + i * (double)dt; GameState.Data.clockMinutes = (float)(sec / 60.0);
                    step.Invoke(pt, new object[] { dt });
                    string now = pt.CurrentRun + pt.State.ToString()[0].ToString(); if (seen.EndsWith(now, StringComparison.Ordinal)) continue;
                    seen += " " + RailTimetable.Hhmm(sec) + " " + now;
                }
                Check("R3F-5: over 04:00 a standing train stays and leaves, and the first train of the day comes", seen == " 03:58 -1N 03:58 1A 03:59 1S 04:00 1L 04:01 -1N 05:04 2A 05:05 2S 05:05 2L", seen);
            }
            finally { GameState.Data.clockMinutes = clock0; UnityEngine.Object.DestroyImmediate(go); }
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
            // R3A-7 / FR-416: no two joints alike, the same line in every run
            var one1 = new RailJoints(416); var two2 = new RailJoints(416); var seen = new int[RailJoints.Ids.Length]; int prev = -1, again = 0, welded = 0; bool same = true; float lowP = 2f, highP = 0f, lowG = 2f, highG = 0f;
            for (int i = 0; i < 960; i++)
            {
                var h = one1.Next(); var k = two2.Next(); same &= h.variant == k.variant && h.pitch == k.pitch && h.gain == k.gain && h.welded == k.welded;
                seen[h.variant]++; if (h.variant == prev) again++; prev = h.variant; if (h.welded) welded++;
                lowP = Mathf.Min(lowP, h.pitch); highP = Mathf.Max(highP, h.pitch); lowG = Mathf.Min(lowG, h.gain); highG = Mathf.Max(highG, h.gain);
            }
            Check("rail joints: four clips, never one twice running, the worn one rarely, the same line in every run", same && again == 0 && Mathf.Min(seen[0], Mathf.Min(seen[1], seen[2])) > 200 && seen[3] > 40 && seen[3] < 120, string.Join("/", seen) + ", " + again + " repeats");
            Check("rail joints: pitch 0.96-1.04, level +-1.5 dB, one in fifteen welded", lowP >= 0.96f && highP <= 1.04f && highP - lowP > 0.07f && lowG >= 0.841f && highG <= 1.189f && highG - lowG > 0.3f && welded > 30 && welded < 100, lowP + ".." + highP + ", x" + lowG + ".." + highG + ", " + welded + " of 960");
            StationInsects();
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

        /// <summary>R3A-6 / FR-415: a station has the insects of the hour from the town's own profile, fainter on the platforms, without the town's
        /// bell and chime; R5A-3 / FR-527: its own drinks machines hum, not the places of the town; and what the assembler wires is enough for it.</summary>
        static void StationInsects()
        {
            const System.Reflection.BindingFlags own = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
            float plaza = StationRoom.InsectDb(RailLayout.SpawnFromTown + Vector3.up * 1.6f, false), platform = StationRoom.InsectDb(new Vector3(0f, RailLayout.PlatformTopY + 1.6f, 0f), false), hall = StationRoom.InsectDb(new Vector3(0f, RailLayout.ConcourseY + 1.6f, 0f), true);
            Check("station insects: full on the plaza, 8 dB lower on the platform", plaza == 0f && platform == StationRoom.PlatformDb && hall == 0f, plaza + " / " + platform + " / " + hall + " dB");
            var go = new GameObject("rail_test_insects"); var cur = typeof(Iwatsuki.IwTownSoundscape).GetProperty("Current").GetSetMethod(true); var was = Iwatsuki.IwTownSoundscape.Current;
            try
            {
                cur.Invoke(null, new object[] { null });
                RailWiring.Sounds(go.transform); var snd = go.GetComponentInChildren<RailSounds>(true); int clips = 0; foreach (var id in RailJoints.Ids) if (snd.Clip(id) != null) clips++;
                Check("station sounds as the assembler wires them: insects' profile and preset, all rail joints", snd.town != null && snd.townBed != null && clips == RailJoints.Ids.Length, clips + " joints");
                var kits = new GameObject(StationRoom.Kits).transform; kits.SetParent(go.transform, false); var stands = new Dictionary<string, Vector3> { { "Vending_P1_0", new Vector3(-15.9f, RailLayout.PlatformTopY, -12.7f) }, { "Vending_Hall", new Vector3(RailLayout.PassageX.x + 0.6f, RailLayout.ConcourseY, -7.4f) }, { "Bike_0", Vector3.zero } };
                foreach (var s in stands) { var m = new GameObject(s.Key).transform; m.SetParent(kits, false); m.position = s.Value; }
                var room = go.AddComponent<StationRoom>(); var make = typeof(StationRoom).GetMethod("Town", own); var machines = StationRoom.Machines(snd.town, kits, RailNames.Iwatsuki);
                var t = make.Invoke(room, new object[] { snd, machines }) as Iwatsuki.IwTownSoundscape;
                if (t != null) typeof(Iwatsuki.IwTownSoundscape).GetMethod("Awake", own).Invoke(t, null);
                int beds = 0, humming = 0, others = 0; foreach (var s in go.GetComponentsInChildren<AudioSource>(true)) if (s.transform.parent != null && t != null && s.transform.parent == t.transform) { if (s.name.StartsWith("Bed_") && s.loop && s.clip != null) beds++; else if (s.name.StartsWith("Hum") && s.loop) humming++; else if (s.name != "Chime") others++; }
                Check("station insects: the beds of the town, no bell, two voices for the machines", t != null && t.isActiveAndEnabled && t.profile == snd.town && beds >= 5 && others == 0 && humming == Iwatsuki.IwTownHums.Voices && t.Hums != null && t.bellAnchor == null && !t.townPlaces, beds + " beds, " + humming + " for machines, " + others + " others");
                if (t != null && t.Hums != null)
                {
                    // the level at arm's length is the street's, on the platform and in the hall; through the floor of the hall it is HallBedDb lower; no place of the town sounds here
                    float street = FtfAudioMath.DbToLin(snd.town.hums[machines[0].hum].db), indoors = FtfAudioMath.DbToLin(StationRoom.HallBedDb);
                    Func<Vector3, float, string, float> heard = (ear, outside, id) => { t.Hums.Choose(ear); for (int i = 0; i < 30; i++) t.Hums.Step(outside, 1f, 0.1f); float sum = 0f; for (int i = 0; i < Iwatsuki.IwTownHums.Voices; i++) if (id == null || t.Hums.Spot(i) == id) sum += t.Hums.Volume(i); return sum / street; };
                    Vector3 up = Vector3.up * 1.6f, front = Vector3.forward; float p1 = heard(stands["Vending_P1_0"] + up + front, 1f, "Vending_P1_0"), hall1 = heard(stands["Vending_Hall"] + up + front, indoors, "Vending_Hall"), wall = heard(stands["Vending_Hall"] + up + front, 1f, "Vending_Hall"), town = heard(snd.town.humSpots[0].pos, 1f, null);
                    Check("station machines: as loud as in the street on the platform and in the hall, quieter through its walls", machines.Length == 2 && Mathf.Abs(p1 - 1f) < 0.01f && Mathf.Abs(hall1 - 1f) < 0.01f && Mathf.Abs(wall - indoors) < 0.01f && town == 0f,
                          machines.Length + " machines, x " + p1.ToString("0.00") + " / " + hall1.ToString("0.00") + " / " + wall.ToString("0.00") + ", at a place of the town " + town.ToString("0.00"));
                }
                cur.Invoke(null, new object[] { t });
                Check("station insects: one layer only", make.Invoke(room, new object[] { snd, machines }) == null, "ok");
            }
            finally { cur.Invoke(null, new object[] { was }); UnityEngine.Object.DestroyImmediate(go); }
        }

        // ---- FR S
        /// <summary>13-1, 13-18: from New Game (17:58) a train leaves 岩槻 in both directions within a quarter of an hour, and one comes back from
        /// 東岩槻 within half an hour after the arrival there. (The bus of that hour: PhoneTests "bus: at the start of the game".)</summary>
        static void FirstHour(RailTimetable tt)
        {
            double now = RailTimetable.Service(SaveData.StartClock * 60.0);
            var east = tt.Next(RailNames.Iwatsuki, 0, now); var west = tt.Next(RailNames.Iwatsuki, 1, now);
            Check("New Game: a train in both directions within 15 minutes", east.valid && west.valid && east.dep - now <= 900 && west.dep - now <= 900,
                  "from " + RailTimetable.Hhmm(now) + ": " + (east.valid ? RailTimetable.Hhmm(east.dep) : "none") + " east, " + (west.valid ? RailTimetable.Hhmm(west.dep) : "none") + " west");
            var back = tt.Next(RailNames.Higashi, 1, east.dep + 180);
            Check("New Game: and one back from 東岩槻 within 30 minutes of arriving", east.valid && back.valid && back.dep - (east.dep + 180) <= 1800, back.valid ? RailTimetable.Hhmm(back.dep) : "none");
        }
    }
}
