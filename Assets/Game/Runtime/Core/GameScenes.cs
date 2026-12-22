// GameScenes.cs  -  scene keys -> scene files, for saves, the menu and the rail scene changes (Design/Train/BUILD_PROMPT.md R1).
// Keys:
//   evening | night | day                     the town (Assets/Iwatsuki/Scenes/Iwatsuki_<Time>.unity), unchanged from Phase C
//   st_<station>_<time>                       a rail station scene: Assets/Iwatsuki/Scenes/Station/<Station>_Station_<Time>.unity
//                                             station = iwatsuki | higashi_iwatsuki (RailNames)
//   train_<time>                              the carriage interior used for the cruise: .../Station/Train_Interior_<Time>.unity
// <time> is the town time the player came from (evening | night | day); the station scenes are built for evening and night only, so
// day maps to evening there (DECISIONS R-6).
using System;

namespace Game
{
    public static class GameScenes
    {
        public const string TownPrefix = "Assets/Iwatsuki/Scenes/Iwatsuki_";
        public const string RailDir = "Assets/Iwatsuki/Scenes/Station/";

        public static string PathOf(string key)
        {
            string k = string.IsNullOrEmpty(key) ? "evening" : key;
            if (k.StartsWith("st_", StringComparison.Ordinal))
            {
                string time = TimeOf(k), station = StationOf(k);
                return RailDir + StationFile(station) + "_Station_" + Cap(RailTime(time)) + ".unity";
            }
            if (k.StartsWith("train_", StringComparison.Ordinal)) return RailDir + "Train_Interior_" + Cap(RailTime(TimeOf(k))) + ".unity";
            string n = k == "night" ? "Night" : k == "day" ? "Day" : "Evening";
            return TownPrefix + n + ".unity";
        }

        /// <summary>Time of day part of a key: evening | night | day.</summary>
        public static string TimeOf(string key)
        {
            if (string.IsNullOrEmpty(key)) return "evening";
            if (key == "night" || key.EndsWith("_night", StringComparison.Ordinal)) return "night";
            if (key == "day" || key.EndsWith("_day", StringComparison.Ordinal)) return "day";
            return "evening";
        }
        /// <summary>Time of day the town shows for a clock value (DECISIONS FR-2, Melvin 2026-12-21): day 04:50-16:29, evening 16:30-19:19,
        /// night 19:20-04:49. Used at every scene load that happens anyway; a player who stays outdoors keeps the light until the next one.
        /// The evening light is baked for 18:40 with the sunset at 18:32, so 19:20 is about the end of dusk.</summary>
        public const int DayFrom = 4 * 60 + 50, EveningFrom = 16 * 60 + 30, NightFrom = 19 * 60 + 20;
        public static string TimeForClock(float clockMinutes)
        {
            int m = (int)Math.Floor(clockMinutes) % 1440; if (m < 0) m += 1440;
            return m >= NightFrom || m < DayFrom ? "night" : m >= EveningFrom ? "evening" : "day";
        }
        /// <summary>The same place at the time of day of a clock value (FR-2): a save made outdoors in the evening town at 19:30 loads into the
        /// night town. Station and train keys stay station and train keys.</summary>
        public static string AtClock(string key, float clockMinutes)
        {
            string time = TimeForClock(clockMinutes);
            return IsStation(key) ? Station(StationOf(key), time) : IsTrain(key) ? Train(time) : Town(time);
        }
        /// <summary>Station of a st_ key ("" otherwise). The two built stations come back as their constants: the open map asks every frame, so
        /// nothing is cut out of the key for them (J-C3).</summary>
        public static string StationOf(string key)
        {
            if (string.IsNullOrEmpty(key) || !key.StartsWith("st_", StringComparison.Ordinal)) return "";
            int u = key.LastIndexOf('_'), n = (u > 3 ? u : key.Length) - 3;
            if (n == RailNames.Iwatsuki.Length && string.CompareOrdinal(key, 3, RailNames.Iwatsuki, 0, n) == 0) return RailNames.Iwatsuki;
            if (n == RailNames.Higashi.Length && string.CompareOrdinal(key, 3, RailNames.Higashi, 0, n) == 0) return RailNames.Higashi;
            return key.Substring(3, n);
        }
        public static bool IsTown(string key) { return key == "evening" || key == "night" || key == "day" || string.IsNullOrEmpty(key); }
        public static bool IsStation(string key) { return key != null && key.StartsWith("st_", StringComparison.Ordinal); }
        public static bool IsTrain(string key) { return key != null && key.StartsWith("train_", StringComparison.Ordinal); }

        /// <summary>Station scenes exist for evening and night (R-6).</summary>
        public static string RailTime(string time) { return time == "night" ? "night" : "evening"; }
        public static string Station(string station, string time) { return "st_" + station + "_" + RailTime(time); }
        public static string Train(string time) { return "train_" + RailTime(time); }
        public static string Town(string time) { return time == "night" ? "night" : time == "day" ? "day" : "evening"; }

        /// <summary>Scene key of a scene file (GameAssembler, tests). Null for a path that is not a game scene.</summary>
        public static string KeyOf(string path)
        {
            if (string.IsNullOrEmpty(path)) return null;
            string f = System.IO.Path.GetFileNameWithoutExtension(path);
            string time = f.EndsWith("_Night", StringComparison.Ordinal) ? "night" : f.EndsWith("_Day", StringComparison.Ordinal) ? "day" : "evening";
            if (path.StartsWith(TownPrefix, StringComparison.Ordinal)) return Town(time);
            if (path.StartsWith(RailDir, StringComparison.Ordinal))
            {
                if (f.StartsWith("Train_Interior", StringComparison.Ordinal)) return Train(time);
                if (f.StartsWith("Iwatsuki_Station", StringComparison.Ordinal)) return Station(RailNames.Iwatsuki, time);
                if (f.StartsWith("Higashi_Station", StringComparison.Ordinal)) return Station(RailNames.Higashi, time);
            }
            return null;
        }

        static string StationFile(string station) { return station == RailNames.Higashi ? "Higashi" : "Iwatsuki"; }
        static string Cap(string s) { return char.ToUpperInvariant(s[0]) + s.Substring(1); }
    }
}
