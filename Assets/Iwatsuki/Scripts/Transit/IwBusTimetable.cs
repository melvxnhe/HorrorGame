// IwBusTimetable.cs  -  the Iwatsuki community bus timetable (Assets/Iwatsuki/Layout/iwatsuki_buses.json, Tools/town_life/bus_timetable.py;
// Design/Transit/BUILD_PROMPT.md 7.3). Plain C# over the JsonUtility file classes, allocation-free after Load.
// dir 0 = towards 府内一丁目 (westbound through the core), dir 1 = towards 慈恩寺観音 (eastbound). Weekdays only; no holidays, none 29 Dec - 3 Jan.
using System;
using UnityEngine;

namespace Iwatsuki
{
    public class IwBusTimetable
    {
        [Serializable] public class DirRow { public int dir; public string[] listed; public int[] minutes; }
        [Serializable] public class StopRow { public int no; public string id; public string name_ja; public string kana; public string romaji; public DirRow[] departures; }
        [Serializable] public class Service { public int[] weekdays; public bool public_holidays; public string no_service_from; public string no_service_to; }
        [Serializable] public class Fares { public int cash_min, cash_max, ic_min, ic_max, core_cash, core_ic; }
        [Serializable] public class File
        {
            public string note, source, route_ja, public_name_ja; public string[] termini_ja, termini_en, last_core_stop;
            public Service service; public Fares fares; public float dwellSeconds; public StopRow[] stops;
        }

        public readonly File file;
        public IwBusTimetable(File f) { file = f; }
        public static IwBusTimetable FromJson(string json) { return new IwBusTimetable(JsonUtility.FromJson<File>(json)); }

        /// <summary>The shared timetable of the scene: set once from the TextAsset that the world builder / game assembler wires
        /// (IwBusSystem, MapApp); FromAsset keeps the first one parsed for the same asset.</summary>
        public static IwBusTimetable Current { get; private set; }
        static TextAsset currentAsset;
        public static IwBusTimetable FromAsset(TextAsset a)
        {
            if (a == null) return Current;
            if (a != currentAsset || Current == null) { Current = FromJson(a.text); currentAsset = a; }
            return Current;
        }

        public string Terminus(int dir) { return file.termini_ja != null && dir >= 0 && dir < file.termini_ja.Length ? file.termini_ja[dir] : ""; }

        /// <summary>The terminus as the phone writes it (English UI, DECISIONS C-52 / FR-101).</summary>
        public string TerminusEn(int dir) { return file.termini_en != null && dir >= 0 && dir < file.termini_en.Length && !string.IsNullOrEmpty(file.termini_en[dir]) ? file.termini_en[dir] : Terminus(dir); }

        /// <summary>Can the player get on here in this direction? Not at the last stop of the direction inside the town: everyone gets
        /// off there (IwBusSystem LastCorePole, BusDirector).</summary>
        public bool Boardable(string stopId, int dir) { var l = file.last_core_stop; return l == null || dir < 0 || dir >= l.Length || l[dir] != stopId; }

        public StopRow Stop(string id)
        {
            var s = file.stops;
            for (int i = 0; i < s.Length; i++) if (s[i].id == id) return s[i];
            return null;
        }

        /// <summary>Does the bus run on this calendar day? dayOfWeek 0 = Sunday .. 6 = Saturday; holiday = public holiday.</summary>
        public bool Runs(int dayOfWeek, int month, int day, bool holiday)
        {
            if (holiday && !file.service.public_holidays) return false;
            if ((month == 12 && day >= 29) || (month == 1 && day <= 3)) return false;
            var w = file.service.weekdays;
            for (int i = 0; i < w.Length; i++) if (w[i] == dayOfWeek) return true;
            return false;
        }

        /// <summary>Minute of the next departure at or after minuteOfDay at stop/dir, or -1 when no bus is left today.</summary>
        public int Next(string stopId, int dir, float minuteOfDay, bool runsToday)
        {
            if (!runsToday) return -1;
            var s = Stop(stopId); if (s == null) return -1;
            var m = s.departures[dir].minutes;
            for (int i = 0; i < m.Length; i++) if (m[i] >= minuteOfDay) return m[i];
            return -1;
        }

        public int Last(string stopId, int dir)
        {
            var s = Stop(stopId); if (s == null) return -1;
            var m = s.departures[dir].minutes;
            return m.Length > 0 ? m[m.Length - 1] : -1;
        }
    }
}
