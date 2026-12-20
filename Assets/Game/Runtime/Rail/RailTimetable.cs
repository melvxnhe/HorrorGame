// RailTimetable.cs  -  the one timetable every rail scene reads (Design/Train/BUILD_PROMPT.md R1). Pure C#: no scene, testable in batch.
// Source: Assets/Iwatsuki/Layout/iwatsuki_trains.json (Tools/world/trains/timetable.py; the town's IwTrainSystem reads the same file),
// fields dir, listed, event, consist, track, type, dest, nextArr, prevDep.
// Times here are "service seconds": seconds after midnight of the service day, which starts at 04:00 (a train listed 00:22 belongs to
// the evening before and counts as 24:22 = 87 720 s). The game clock (GameState.Data.clockMinutes, may exceed 1440) maps to it
// with ServiceSeconds().
// Stop times (one rule per built station; dwell = the file's dwellSeconds, 30 s):
//   Iwatsuki        east: arr = event - dwell, dep = event.        west: arr = event, dep = event + dwell.
//                   (event is the moment the eastbound train leaves / the westbound train reaches the stop, as the town schedule uses it)
//   Higashi-Iwatsuki east: arr = Iwatsuki dep + nextArr min, dep = arr + dwell.
//                   west: dep = Iwatsuki arr + prevDep min (prevDep < 0), arr = dep - dwell.
// Other stations are not built; RideController handles them (DECISIONS R-1).
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public sealed class RailTimetable
    {
        [Serializable] public class Entry { public int dir; public string listed; public float @event; public int consist; public int track; public string type; public string dest; public float nextArr = 3f; public float prevDep = -3f; }
        [Serializable] class FileData { public float dwellSeconds = 30f; public Entry[] trains; public string source; }

        /// <summary>One train at one station.</summary>
        public struct Stop
        {
            public int run;            // index into Runs
            public string station;
            public int dir, track, consist;
            public string type, dest, listed;
            public double arr, dep;    // service seconds
            public bool valid;
        }

        public const double ServiceDayStart = 4 * 3600;     // 04:00
        public const double Day = 24 * 3600;

        public readonly List<Entry> Runs = new List<Entry>();
        public float DwellSeconds { get; private set; } = 30f;
        public string Source { get; private set; } = "";

        public static RailTimetable Parse(string json)
        {
            var t = new RailTimetable();
            var f = string.IsNullOrEmpty(json) ? null : JsonUtility.FromJson<FileData>(json);
            if (f == null || f.trains == null) return t;
            t.DwellSeconds = f.dwellSeconds > 0f ? f.dwellSeconds : 30f;
            t.Source = f.source ?? "";
            foreach (var e in f.trains)
            {
                if (e == null) continue;
                if (string.IsNullOrEmpty(e.type)) e.type = "local";
                if (string.IsNullOrEmpty(e.dest)) e.dest = e.dir == 0 ? "kashiwa" : "omiya";
                if (e.track == 0) e.track = e.dir == 0 ? 3 : 1;
                t.Runs.Add(e);
            }
            // order by service time at Iwatsuki so "next" searches are a forward walk
            t.Runs.Sort((a, b) => Service(a.@event * 60.0).CompareTo(Service(b.@event * 60.0)));
            return t;
        }

        static RailTimetable cached; static int cachedId; static bool cachedSet;
        /// <summary>Parses once per TextAsset (the scenes share one). Keyed on the asset instance, never on .text: TextAsset.text builds a
        /// new 52 KB string on every read (review R1 code #3: the boards read the timetable several times a second).</summary>
        public static RailTimetable From(TextAsset asset)
        {
            int id = asset != null ? asset.GetInstanceID() : 0;
            if (!cachedSet || cached == null || id != cachedId) { cached = Parse(asset != null ? asset.text : ""); cachedId = id; cachedSet = true; }
            return cached;
        }

        /// <summary>Seconds of the day (0..86400) to service seconds (04:00 .. 28:00).</summary>
        public static double Service(double secondsOfDay)
        {
            double s = secondsOfDay % Day; if (s < 0) s += Day;
            return s < ServiceDayStart ? s + Day : s;
        }
        /// <summary>The game clock (minutes, may exceed 1440) in service seconds.</summary>
        public static double ServiceSeconds(double clockMinutes) { return Service(clockMinutes * 60.0); }
        /// <summary>Service seconds back to clock minutes after midnight (0..1440).</summary>
        public static double ToMinuteOfDay(double service) { double s = service % Day; return s / 60.0; }
        public static string Hhmm(double service)
        {
            int m = (int)Math.Floor(service / 60.0 + 1e-6) % (24 * 60);
            return (m / 60).ToString("00") + ":" + (m % 60).ToString("00");
        }

        /// <summary>Arrival and departure of run <paramref name="i"/> at a built station. valid = false where the train does not stop.</summary>
        public Stop At(int i, string station)
        {
            var e = Runs[i];
            var s = new Stop { run = i, station = station, dir = e.dir, track = e.track, consist = e.consist, type = e.type, dest = e.dest, listed = e.listed };
            double ev = Service(e.@event * 60.0), dw = DwellSeconds;
            double iwArr = e.dir == 0 ? ev - dw : ev, iwDep = e.dir == 0 ? ev : ev + dw;
            if (station == RailNames.Iwatsuki) { s.arr = iwArr; s.dep = iwDep; s.valid = true; }
            else if (station == RailNames.Higashi)
            {
                // a train that ends before Higashi-Iwatsuki going east does not exist in the data; westbound all start further east
                if (e.dir == 0) { s.arr = iwDep + e.nextArr * 60.0; s.dep = s.arr + dw; }
                else { s.dep = iwArr + e.prevDep * 60.0; s.arr = s.dep - dw; }
                s.valid = RailNames.StopsAt(e.type, station);                     // expresses pass Higashi-Iwatsuki (review R1 flow #6)
            }
            else
            {
                // unbuilt stations: time by distance from Iwatsuki at the Iwatsuki-Higashi pace (2.4 km in 3 min), for the LCD only
                float km = RailNames.Get(station).km - RailNames.Get(RailNames.Iwatsuki).km;
                bool ahead = e.dir == 0 ? km > 0 : km < 0;
                double travel = Math.Abs(km) / 2.4 * e.nextArr * 60.0 + (Math.Abs(km) > 2.5f ? dw : 0);
                if (ahead) { s.arr = iwDep + travel; s.dep = s.arr + dw; }
                else { s.dep = iwArr - travel; s.arr = s.dep - dw; }
                s.valid = RailNames.IndexOf(station) >= 0 && RailNames.StopsAt(e.type, station);
            }
            return s;
        }

        sealed class DepComparer : IComparer<Stop> { public int Compare(Stop a, Stop b) { return a.dep.CompareTo(b.dep); } }
        static readonly DepComparer ByDep = new DepComparer();

        /// <summary>The next stops at a station in a direction (-1 = both) that leave at or after <paramref name="fromService"/>.</summary>
        public void Upcoming(string station, int dir, double fromService, int count, List<Stop> into)
        {
            into.Clear();
            if (count <= 0) return;
            for (int i = 0; i < Runs.Count && into.Count < count; i++)
            {
                if (dir >= 0 && Runs[i].dir != dir) continue;
                var s = At(i, station);
                if (s.valid && s.dep >= fromService) into.Add(s);
            }
            into.Sort(ByDep);
        }

        /// <summary>The first stop at or after the time; valid = false when the service is over (last train gone).</summary>
        public Stop Next(string station, int dir, double fromService)
        {
            Stop best = default; best.valid = false; double bt = double.MaxValue;
            for (int i = 0; i < Runs.Count; i++)
            {
                if (Runs[i].dir != dir) continue;
                var s = At(i, station);
                if (s.valid && s.dep >= fromService && s.dep < bt) { best = s; bt = s.dep; }
            }
            return best;
        }

        /// <summary>The last stop of the service day at a station in a direction.</summary>
        public Stop Last(string station, int dir)
        {
            Stop best = default; best.valid = false; double bt = double.MinValue;
            for (int i = 0; i < Runs.Count; i++)
            {
                if (Runs[i].dir != dir) continue;
                var s = At(i, station);
                if (s.valid && s.dep > bt) { best = s; bt = s.dep; }
            }
            return best;
        }

        /// <summary>The first stop of the service day (after the night break).</summary>
        public Stop First(string station, int dir) { return Next(station, dir, ServiceDayStart); }

        /// <summary>Which platform track a direction uses at a station: Iwatsuki 1 west / 3 east (island 2/3); Higashi-Iwatsuki 1 west / 2 east
        /// (research higashi_iwatsuki.md: track 1 south, to Omiya; track 2 north, to Kashiwa).</summary>
        public static int TrackOf(string station, int dir)
        {
            if (station == RailNames.Higashi) return dir == 0 ? 2 : 1;
            return dir == 0 ? 3 : 1;
        }
    }
}
