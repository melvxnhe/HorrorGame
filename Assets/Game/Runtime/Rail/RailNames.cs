// RailNames.cs  -  stations of the Tobu Urban Park Line that the train ride knows, their signs and the fares between them
// (Design/Train/BUILD_PROMPT.md R1; research /mnt/project-files/travel/train/research_notes/station_and_line.md).
// Real facts: station numbers and km from Omiya (W-NODA): Omiya 0.0, Nanasato 5.6, Iwatsuki 8.5, Higashi-Iwatsuki 10.9,
// Toyoharu 12.2, Kasukabe 15.2. Fares from Iwatsuki (Yahoo route search 2026-12-18, ticket / IC): Omiya 210 / 209, Kasukabe 180 / 178,
// Higashi-Iwatsuki 160 / 157, Nanasato 160 / 157. The band edges between those four fares are an estimate (DECISIONS R-3).
// Only Iwatsuki and Higashi-Iwatsuki are built as scenes (R-1); the others exist as names on boards, the LCD and the fare chart.
// Story-neutral: no business names, no Tobu logo (W§5a).
using System;

namespace Game
{
    public static class RailNames
    {
        // "shichiri" is only the key of 七里 (Nanasato), another reading of the same kanji: saves may hold it, so it stays (FR 14-2)
        public const string Iwatsuki = "iwatsuki", Higashi = "higashi_iwatsuki", Shichiri = "shichiri", Toyoharu = "toyoharu";

        [Serializable]
        public struct Station
        {
            public string id, ja, kana, en, number;
            public float km;            // from Omiya
            public bool built;          // has a scene
            public Station(string id, string ja, string kana, string en, string number, float km, bool built)
            { this.id = id; this.ja = ja; this.kana = kana; this.en = en; this.number = number; this.km = km; this.built = built; }
        }

        /// <summary>Line order, Omiya (car 1 end) first.</summary>
        public static readonly Station[] Line =
        {
            new Station("omiya",      "大宮",     "おおみや",     "Omiya",            "TD-01", 0.0f,  false),
            new Station("kitaomiya",  "北大宮",   "きたおおみや", "Kita-Omiya",       "TD-02", 1.2f,  false),
            new Station("omiyakoen",  "大宮公園", "おおみやこうえん", "Omiya-koen",   "TD-03", 2.2f,  false),
            new Station("owada",      "大和田",   "おおわだ",     "Owada",            "TD-04", 4.0f,  false),
            new Station(Shichiri,     "七里",     "ななさと",     "Nanasato",         "TD-05", 5.6f,  false),
            new Station(Iwatsuki,     "岩槻",     "いわつき",     "Iwatsuki",         "TD-06", 8.5f,  true),
            new Station(Higashi,      "東岩槻",   "ひがしいわつき", "Higashi-Iwatsuki", "TD-07", 10.9f, true),
            new Station(Toyoharu,     "豊春",     "とよはる",     "Toyoharu",         "TD-08", 12.2f, false),
            new Station("yagisaki",   "八木崎",   "やぎさき",     "Yagisaki",         "TD-09", 14.1f, false),
            new Station("kasukabe",   "春日部",   "かすかべ",     "Kasukabe",         "TD-10", 15.2f, false),
        };

        /// <summary>Destinations a train can show (timetable "dest"); ja for boards and the LCD, en for subtitles.</summary>
        public static string DestJa(string dest)
        {
            switch (dest)
            {
                case "omiya": return "大宮";
                case "kashiwa": return "柏";
                case "kasukabe": return "春日部";
                case "nanakodai": return "七光台";
                case "nodashi": return "野田市";
                case "takayanagi": return "高柳";
                default: { int i = IndexOf(dest); return i >= 0 ? Line[i].ja : dest; }
            }
        }
        public static string DestEn(string dest)
        {
            switch (dest)
            {
                case "omiya": return "Omiya";
                case "kashiwa": return "Kashiwa";
                case "kasukabe": return "Kasukabe";
                case "nanakodai": return "Nanakodai";
                case "nodashi": return "Nodashi";
                case "takayanagi": return "Takayanagi";
                default: { int i = IndexOf(dest); return i >= 0 ? Line[i].en : dest; }
            }
        }
        public static string TypeJa(string type) { return type == "section_rapid" ? "区間急行" : type == "rapid" ? "急行" : "普通"; }
        public static string TypeEn(string type) { return type == "section_rapid" ? "Section Express" : type == "rapid" ? "Express" : "Local"; }

        public static int IndexOf(string id)
        {
            for (int i = 0; i < Line.Length; i++) if (Line[i].id == id) return i;
            return -1;
        }
        public static Station Get(string id) { int i = IndexOf(id); return i >= 0 ? Line[i] : Line[5]; }
        public static bool IsBuilt(string id) { int i = IndexOf(id); return i >= 0 && Line[i].built; }

        /// <summary>Does a train of this type stop here? Locals stop everywhere; 急行 / 区間急行 stop only at Omiya, Iwatsuki and Kasukabe
        /// between Omiya and Kasukabe (research station_and_line.md section 3; review R1 flow #6).</summary>
        public static bool StopsAt(string type, string id)
        {
            if (string.IsNullOrEmpty(type) || type == "local") return true;
            return id == "omiya" || id == Iwatsuki || id == "kasukabe";
        }
        /// <summary>The type name as announced (Tobu calls a local 各駅停車 in announcements; the boards keep 普通; review R1 flow #7).</summary>
        public static string TypeAnnounceJa(string type) { return type == "section_rapid" || type == "rapid" ? TypeJa(type) : "各駅停車"; }

        /// <summary>The next station where run type <paramref name="type"/> stops, after <paramref name="id"/> in a direction. Null at the line end.</summary>
        public static string NextStop(string id, int dir, string type)
        {
            string s = Next(id, dir);
            while (s != null && !StopsAt(type, s)) s = Next(s, dir);
            return s;
        }

        /// <summary>The next station from <paramref name="id"/> in a direction (0 = east, towards Kasukabe; 1 = west, towards Omiya). Null at the line end.</summary>
        public static string Next(string id, int dir)
        {
            int i = IndexOf(id); if (i < 0) return null;
            int j = dir == 0 ? i + 1 : i - 1;
            return j >= 0 && j < Line.Length ? Line[j].id : null;
        }

        /// <summary>The minimum fare (IC) at every station of the line: what a card needs to pass an entry gate (Kanto rule).</summary>
        public const int MinIcFare = 157, MinTicketFare = 160;

        /// <summary>IC fare in yen between two stations (1-yen fares). Bands fitted to the four fares from Iwatsuki (R-3, estimate).</summary>
        public static int IcFare(string from, string to) { return IcFareKm(Math.Abs(Get(from).km - Get(to).km)); }
        /// <summary>IC fare for a distance ridden (km).</summary>
        public static int IcFareKm(float km)
        {
            if (km <= 4f) return 157;
            if (km <= 7f) return 178;
            if (km <= 10f) return 209;
            return 241;                 // beyond Omiya-Kasukabe distances (not reached by the built stations; estimate)
        }
        /// <summary>Ticket fare (10-yen fares), used by the fare adjustment machine rounding and the fare chart.</summary>
        public static float Km(string from, string to) { return Math.Abs(Get(from).km - Get(to).km); }
        public static int TicketFare(string from, string to)
        {
            int ic = IcFare(from, to);
            return ic == 157 ? 160 : ic == 178 ? 180 : ic == 209 ? 210 : 250;
        }
    }
}
