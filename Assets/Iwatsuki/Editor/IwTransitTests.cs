// IwTransitTests.cs  -  edit-mode checks of the transit layer (Design/Transit/BUILD_PROMPT.md T0 / B1), no rendering:
//   * taxi meter: the Saitama 2026 table (500 yen to 1027 m, +100 per 213 m, slow time 80 s = one step, night x1.2, pick-up fee 500),
//     day / night window edges, no allocation per tick;
//   * calendar: day 0 = Friday 15 Aug 2025, weekends and public holidays (15 Sep 2025) have no bus, 29 Dec - 3 Jan none;
//   * bus timetable: loads, both stops of the core with both directions, 7 runs each way, the westbound bus reaches 本町三丁目 one minute
//     after the museum and the eastbound bus the museum one minute after 本町三丁目, next / last departures, no allocation per query;
//   * transit layout: 4 poles (2 per stop, one per direction), stop points on the road side of the pole;
//   * every world scene: 4 IwBusStop poles under IwatsukiRuntime/Transit with renderers, colliders and the registry materials; the
//     IwBusSystem wired (timetable, poles, traffic, clips) and the traffic system's taxi / bus types;
//   * X2 / B2 (IwTransitTests.Vehicles.cs): the Veh_Taxi / Veh_Bus prefabs (rigs, cabin seats, hotspots, LODs, no Light) and their rigs
//     posing; no operator names in the transit data; the taxi share in the free spawner; the bus on the timetable (each core pole within
//     30 s of its minute, dwell, doors, HoldDoors, RequestStop, LeftCore, no bus on a Saturday or after the last bus, 0 B per frame).
// Run: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwTransitTests.RunBatch    (exit 0 = no FAIL)
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwTransitTests
    {
        static int fails, passes;
        static void Check(string n, bool ok, object d) { if (ok) passes++; else fails++; Debug.Log("FTF-CHECK transit " + n + ": " + (ok ? "PASS" : "FAIL") + " " + d); }
        static string F(double v) { return v.ToString("0.##", CultureInfo.InvariantCulture); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run(true) ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CHECK transit exception: " + e); }
            EditorApplication.Exit(code);
        }

        /// <summary>Data-only checks (no scenes): for the offline compile / quick runs.</summary>
        public static void RunDataBatch()
        {
            int code = 1;
            try { code = Run(false) ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CHECK transit exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool Run(bool scenes)
        {
            fails = 0; passes = 0;
            Tariff();
            Calendar();
            var tt = Timetable();
            Layout();
            OperatorNames();
            if (scenes)
            {
                Prefabs();
                TrafficAndBus();
                foreach (var ts in IwWorldConfig.All) SceneCheck(ts);
            }
            Debug.Log("FTF-CHECK transit total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        // ------------------------------------------------------------------ taxi meter
        static void Tariff()
        {
            var t = IwTaxiTariffTable.Saitama2026;
            Func<double, int> fare = d => IwTaxiMeter.FareFor(t, d);
            Check("tariff start 500 yen from 0 to 1027 m", fare(0) == 500 && fare(1027) == 500, fare(0) + " / " + fare(1027));
            Check("tariff 600 yen just past 1027 m", fare(1027.01) == 600, fare(1027.01));
            Check("tariff 600 up to 1240 m, 700 just past", fare(1240) == 600 && fare(1240.01) == 700, fare(1240) + " / " + fare(1240.01));
            Check("tariff 3 km = 500 + 10 steps = 1500 yen", fare(3000) == 1500, fare(3000) + " (steps " + F(Math.Floor((3000 - 1027) / 213.0) + 1) + ")");
            // day drive: 2 km at 30 km/h in 0.5 s ticks
            var m = IwTaxiMeter.Create(t); m.Start(false);
            float v = 30f / 3.6f, dt = 0.5f;
            for (float s = 0; s < 2000f; s += v * dt) m.Tick(v * dt, dt, v, 14 * 60);
            Check("meter 2 km by day = 1000 yen, no pick-up fee when hailed", m.MeterYen == 1000 && m.TotalYen == 1000, m.MeterYen + " / " + m.TotalYen + ", day metres " + F(m.dayMetres));
            // slow time: 80 s standing = one 213 m step
            m = IwTaxiMeter.Create(t); m.Start(true);
            for (int i = 0; i < 160; i++) m.Tick(0f, 0.5f, 0f, 14 * 60);
            Check("slow time 80 s = 213 m equivalent", Math.Abs(m.dayMetres - 213.0) < 0.01, F(m.dayMetres));
            Check("called taxi adds the 500 yen pick-up fee", m.TotalYen == m.MeterYen + 500, m.MeterYen + " + 500 = " + m.TotalYen);
            // slow distance does not count twice: creeping at 5 km/h for 80 s counts time only
            m = IwTaxiMeter.Create(t); m.Start(false);
            float vs = 5f / 3.6f;
            for (int i = 0; i < 160; i++) m.Tick(vs * 0.5f, 0.5f, vs, 14 * 60);
            Check("creeping at 5 km/h counts time, not distance", Math.Abs(m.dayMetres - 213.0) < 0.01, F(m.dayMetres));
            // night: 855 m stays 500, 857 m is 600 (856 m = 1027 / 1.2)
            Func<float, float, int> nightFare = (metres, minute) => { var n = IwTaxiMeter.Create(t); n.Start(false); n.Tick(metres, 60f, 10f, minute); return n.MeterYen; };
            Check("night 22:00-05:00: 500 yen to 855 m, 600 at 857 m", nightFare(855f, 23 * 60) == 500 && nightFare(857f, 23 * 60) == 600, nightFare(855f, 23 * 60) + " / " + nightFare(857f, 23 * 60));
            Check("night window edges (21:59 day, 22:00 night, 04:59 night, 05:00 day, 1440+60 night)",
                  !IwTaxiMeter.IsNight(t, 21 * 60 + 59) && IwTaxiMeter.IsNight(t, 22 * 60) && IwTaxiMeter.IsNight(t, 4 * 60 + 59) && !IwTaxiMeter.IsNight(t, 5 * 60) && IwTaxiMeter.IsNight(t, 1440 + 60), "ok");
            Check("night factor on the meter (857 m by day = 500)", nightFare(857f, 12 * 60) == 500, nightFare(857f, 12 * 60));
            // no allocation per tick
            m = IwTaxiMeter.Create(t); m.Start(true);
            for (int i = 0; i < 100; i++) m.Tick(1f, 0.1f, 10f, 600f);
            long a0 = GC.GetAllocatedBytesForCurrentThread(); int sum = 0;
            for (int i = 0; i < 10000; i++) { m.Tick(1f, 0.1f, 10f, 600f + i * 0.01f); sum += m.TotalYen; }
            long a1 = GC.GetAllocatedBytesForCurrentThread();
            Check("meter: 0 bytes allocated over 10000 ticks", a1 - a0 == 0, (a1 - a0) + " B (sum " + sum + ")");
        }

        // ------------------------------------------------------------------ calendar
        static void Calendar()
        {
            var d0 = IwCalendar.Date(0);
            Check("calendar day 0 = Friday 15 Aug 2025", d0.Year == 2025 && d0.Month == 8 && d0.Day == 15 && IwCalendar.DayOfWeek(0) == 5, d0.ToString("yyyy-MM-dd ddd", CultureInfo.InvariantCulture));
            Check("calendar day 1 Saturday, day 2 Sunday, day 3 Monday", IwCalendar.DayOfWeek(1) == 6 && IwCalendar.DayOfWeek(2) == 0 && IwCalendar.DayOfWeek(3) == 1, "ok");
            Check("calendar 15 Sep 2025 (day 31) is a public holiday", IwCalendar.IsHoliday(IwCalendar.Date(31)), IwCalendar.Date(31).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture));
            var prevForced = IwCalendar.ForcedDayIndex; var prevSrc = IwCalendar.DayIndexSource;
            IwCalendar.ForcedDayIndex = -1; IwCalendar.DayIndexSource = () => 4;
            int expect = 4 + Mathf.FloorToInt(IwTownClock.Minutes / IwTownClock.DayMinutes);
            Check("calendar day index = game day + whole days of the town clock", IwCalendar.DayIndex == expect, IwCalendar.DayIndex + " vs " + expect);
            IwCalendar.ForcedDayIndex = prevForced; IwCalendar.DayIndexSource = prevSrc;
        }

        // ------------------------------------------------------------------ bus timetable
        static IwBusTimetable Timetable()
        {
            var a = AssetDatabase.LoadAssetAtPath<TextAsset>(IwWorldBuilder.BusTimetablePath);
            Check("bus timetable " + IwWorldBuilder.BusTimetablePath, a != null, a != null ? "found" : "missing");
            if (a == null) return null;
            var tt = IwBusTimetable.FromAsset(a);
            Check("bus timetable names its source", !string.IsNullOrEmpty(tt.file.source), tt.file.source);
            foreach (var id in new[] { "museum", "honcho3" })
            {
                var s = tt.Stop(id);
                bool ok = s != null && s.departures.Length == 2 && s.departures.All(r => r.minutes.Length == 7 && r.listed.Length == 7);
                Check("bus stop " + id + ": two directions, 7 runs each", ok, s == null ? "missing" : string.Join(" | ", s.departures.Select(r => r.dir + ": " + string.Join(" ", r.listed)).ToArray()));
                if (s != null) Check("bus stop " + id + ": minutes ascending and match the listed times", s.departures.All(r => Enumerable.Range(0, r.minutes.Length).All(i =>
                    r.minutes[i] == int.Parse(r.listed[i].Substring(0, 2)) * 60 + int.Parse(r.listed[i].Substring(3, 2)) && (i == 0 || r.minutes[i] > r.minutes[i - 1]))), "ok");
            }
            var mu = tt.Stop("museum"); var h3 = tt.Stop("honcho3");
            if (mu != null && h3 != null)
            {
                bool west = Enumerable.Range(0, 7).All(i => h3.departures[0].minutes[i] - mu.departures[0].minutes[i] == 1);
                bool east = Enumerable.Range(0, 7).All(i => mu.departures[1].minutes[i] - h3.departures[1].minutes[i] == 1);
                Check("westbound reaches 本町三丁目 1 min after the museum, eastbound the museum 1 min after 本町三丁目", west && east, west + " / " + east);
            }
            Check("weekday runs, Saturday / Sunday / holiday / 30 Dec not", tt.Runs(5, 8, 15, false) && !tt.Runs(6, 8, 16, false) && !tt.Runs(0, 8, 17, false) && !tt.Runs(1, 9, 15, true) && !tt.Runs(2, 12, 30, false), "ok");
            Check("game day 0 (Fri) runs, day 1 (Sat) not, day 31 (holiday Mon) not", IwCalendar.BusRuns(tt, 0) && !IwCalendar.BusRuns(tt, 1) && !IwCalendar.BusRuns(tt, 31), "ok");
            int n1 = tt.Next("honcho3", 0, 18 * 60, true), n2 = tt.Next("honcho3", 0, 18 * 60 + 18, true), n3 = tt.Next("honcho3", 0, 18 * 60 + 18.5f, true);
            Check("next westbound at 本町三丁目 after 18:00 = 18:18, at 18:18 = 18:18, at 18:18:30 none", n1 == 1098 && n2 == 1098 && n3 == -1, n1 + " / " + n2 + " / " + n3);
            Check("last buses: westbound 18:17 / 18:18, eastbound 17:46 / 17:45", tt.Last("museum", 0) == 1097 && tt.Last("honcho3", 0) == 1098 && tt.Last("museum", 1) == 1066 && tt.Last("honcho3", 1) == 1065, "ok");
            Check("no bus on a day without service", tt.Next("museum", 1, 600, false) == -1, "ok");
            tt.Next("museum", 0, 600, true);
            long a0 = GC.GetAllocatedBytesForCurrentThread(); int sum = 0;
            for (int i = 0; i < 2000; i++) { sum += tt.Next(i % 2 == 0 ? "museum" : "honcho3", i & 1, i % 1440, true); sum += IwCalendar.BusRuns(tt, i % 60) ? 1 : 0; }
            long a1 = GC.GetAllocatedBytesForCurrentThread();
            Check("timetable + calendar: 0 bytes allocated over 2000 queries", a1 - a0 == 0, (a1 - a0) + " B (sum " + sum + ")");
            return tt;
        }

        // ------------------------------------------------------------------ transit layout
        static void Layout()
        {
            bool have = File.Exists(IwWorldBuilder.TransitLayoutPath);
            Check("transit layout " + IwWorldBuilder.TransitLayoutPath, have, have ? "found" : "missing");
            if (!have) return;
            var tl = J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath)));
            var poles = J.A(tl, "poles").Select(J.O).ToList();
            bool pairs = poles.Count == 4 && new[] { "museum", "honcho3" }.All(s => poles.Count(p => J.S(p, "stop") == s) == 2 && poles.Any(p => J.S(p, "stop") == s && (int)J.F(p, "dir") == 0) && poles.Any(p => J.S(p, "stop") == s && (int)J.F(p, "dir") == 1));
            Check("4 poles: one per stop and direction", pairs, poles.Count + " poles");
            int roadSide = 0;
            foreach (var p in poles)
            {
                var pos = J.V3(J.Get(p, "pos")).Value; var sp = J.V3(J.Get(p, "stopPoint")).Value;
                float f = J.F(p, "facing") * Mathf.Deg2Rad;
                var front = new Vector2(Mathf.Sin(f), Mathf.Cos(f));                  // the timetable side faces the pavement
                var toStop = new Vector2(sp.x - pos.x, sp.z - pos.z);
                if (Vector2.Dot(front, toStop) < -2f) roadSide++;
            }
            Check("stop points lie on the road side of each pole (behind the timetable side, more than 2 m)", roadSide == poles.Count, roadSide + " of " + poles.Count);
            var bench = poles.Where(p => J.B(p, "bench")).ToList();
            Check("bench only at 本町三丁目 towards 府内 (the only pavement with room)", bench.Count == 1 && J.S(bench[0], "id") == "busstop_honcho3_0", string.Join(",", bench.Select(p => J.S(p, "id")).ToArray()));
        }

        // ------------------------------------------------------------------ scenes
        static void SceneCheck(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Check("scene " + ts.name, false, "missing " + path); return; }
            EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var stops = UnityEngine.Object.FindObjectsByType<IwBusStop>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            Check(ts.name + ": 4 bus-stop poles", stops.Length == 4, stops.Length);
            int good = 0, missingMat = 0;
            foreach (var s in stops)
            {
                var rs = s.GetComponentsInChildren<Renderer>(true);
                bool cols = s.GetComponents<BoxCollider>().Length >= 1;
                foreach (var r in rs) foreach (var m in r.sharedMaterials) if (m == null || !m.name.StartsWith("IW_", StringComparison.Ordinal)) missingMat++;
                bool under = s.transform.parent != null && s.transform.parent.parent != null && s.transform.parent.parent.name == IwWorldBuilder.TransitObjectName;
                bool lit = rs.All(r => r.lightProbeUsage != UnityEngine.Rendering.LightProbeUsage.Off);
                if (rs.Length > 0 && cols && under && lit && Mathf.Abs(s.transform.position.y) < 0.5f) good++;
            }
            Check(ts.name + ": poles have renderers, colliders, probe lighting, sit on the pavement, under Transit/Stops", good == stops.Length && stops.Length > 0, good + " of " + stops.Length);
            Check(ts.name + ": every pole material is a registry material", missingMat == 0, missingMat + " slot(s) without an IW_ material");
            var plates = stops.Select(s => s.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).FirstOrDefault(m => m != null && m.name.StartsWith("IW_Transit_BusSign_", StringComparison.Ordinal))).ToList();
            var bsys = UnityEngine.Object.FindObjectsByType<IwBusSystem>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var b0 = bsys.Length == 1 ? bsys[0] : null;
            Check(ts.name + ": one IwBusSystem wired (timetable, 4 poles, traffic, Positional group, 9 clips)", b0 != null && b0.timetable != null && b0.poles.Length == 4 && b0.poles.All(p => p != null)
                && b0.traffic != null && b0.group != null && new[] { b0.airBrake, b0.kneelClip, b0.doorOpen, b0.doorClose, b0.doorChime, b0.stopChime, b0.pullAway, b0.idleLoop, b0.indicator }.All(c => c != null),
                bsys.Length + " system(s)" + (b0 != null ? ", traffic " + (b0.traffic != null) + ", group " + (b0.group != null) : ""));
            var trs = UnityEngine.Object.FindObjectsByType<IwTrafficSystem>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var tr0 = trs.Length == 1 ? trs[0] : null;
            bool types = tr0 != null && tr0.types.Length == IwTrafficSim.TypeCount && tr0.types[8] != null && tr0.types[9] != null
                && tr0.types[8].prefab != null && tr0.types[8].prefab.GetComponent<IwTaxiRig>() != null && tr0.types[8].pool == 4
                && tr0.types[9].prefab != null && tr0.types[9].prefab.GetComponent<IwBusRig>() != null && tr0.types[9].pool == 2 && tr0.types[9].loop != null && tr0.types[9].loop.name == "Bus_Drive_Loop";
            Check(ts.name + ": traffic types: taxi (pool 4, IwTaxiRig) and bus (pool 2, IwBusRig, Bus_Drive_Loop)", types, tr0 != null ? "taxi " + (tr0.types.Length > 8 && tr0.types[8] != null && tr0.types[8].prefab != null) + ", bus loop " + (tr0.types.Length > 9 && tr0.types[9] != null && tr0.types[9].loop != null ? tr0.types[9].loop.name : "none") : trs.Length + " traffic systems");
            Check(ts.name + ": the bus system's traffic is the scene's traffic system", b0 != null && tr0 != null && b0.traffic == tr0, "ok");
            Check(ts.name + ": each pole shows its own stop plate", plates.All(m => m != null) && stops.All(s => s.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Any(m => m != null && m.name == "IW_Transit_BusSign_" + s.stopId)), "ok");
        }
    }
}
