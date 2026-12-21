// DepartureBoard.cs  -  LED departure board (発車標) (Design/Train/BUILD_PROMPT.md R4).
//   Concourse boards (track = 0): the next 2 trains per direction.   Platform boards (track > 0): the next 2 trains on that track.
// Row: 種別 (普通 / 区間急行; the last train of the day: 終電), time HH:MM, destination, cars (6両 / 5両), track. Japanese and English
// alternate every 4 s. Fixed columns in em per language and a letter size that fits the whole row into the board (FR 06-1).
// After the last train of the service day: 本日の運転は終了しました / "Service has ended for today." until the first train (04:00 day start).
// Reads the shared timetable through RailStation and the game clock; rebuilds its text only when the content changes (a few times a
// minute), so no allocation per frame.
using System.Collections.Generic;
using System.Text;
using TMPro;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class DepartureBoard : MonoBehaviour
    {
        public TMP_Text text;
        [Tooltip("0 = concourse board (both directions); 1-3 = a platform board for that track.")] public int track;
        public float alternateSeconds = 4f;
        public static readonly Color Amber = new Color(1f, 0.62f, 0.12f), Green = new Color(0.35f, 1f, 0.35f), Red = new Color(1f, 0.25f, 0.18f);

        // where each column starts, in em, and the end of the row: type | time | destination | cars | track. Each column holds its widest text
        // (BIZ UDPGothic: 区間急行 4.00, Sec.Exp 4.36, 00:00 3.35, 春日部 3.00, Takayanagi 6.23, 6両 1.76, 6c 1.40, track 0.76) + 0.3 em.
        public static readonly float[] ColumnsJa = { 0f, 4.3f, 7.95f, 11.25f, 13.35f, 14.15f }, ColumnsEn = { 0f, 4.7f, 8.35f, 14.9f, 16.6f, 17.4f };
        static readonly string[] PosJa = PosTags(ColumnsJa), PosEn = PosTags(ColumnsEn);
        const float PlatformLineSpacing = 60f;      // 1/100 em: the two rows of a platform board spread over the board's height

        readonly List<RailTimetable.Stop> buf = new List<RailTimetable.Stop>(8);
        readonly List<RailTimetable.Stop> rows = new List<RailTimetable.Stop>(4);
        readonly StringBuilder sb = new StringBuilder(512);
        int lastKey = int.MinValue;
        float nextCheck;
        int trackUsed = -1;                    // -1 unknown, 0 no run of the timetable uses this board's track, 1 some do

        void Update()
        {
            if (text == null || Time.time < nextCheck) return;
            nextCheck = Time.time + 0.25f;
            var st = RailStation.Current; if (st == null) return;
            if (track > 0 && trackUsed < 0) trackUsed = TrackUsed(st) ? 1 : 0;
            if (trackUsed == 0) { if (text.text.Length > 0) text.text = ""; return; }   // e.g. 岩槻 track 2: no train uses it, board dark (R1 flow #2)
            double now = RailStation.Now;
            bool english = Mathf.FloorToInt(Time.time / Mathf.Max(0.5f, alternateSeconds)) % 2 == 1;
            Collect(st, now);
            int key = english ? 1 : 0;
            unchecked { for (int i = 0; i < rows.Count; i++) key = key * 31 + rows[i].run * 7 + 1; key = key * 31 + rows.Count; }
            if (key == lastKey) return;
            lastKey = key;
            FitText(english);
            text.text = Compose(st, english);
        }

        static string[] PosTags(float[] columns)
        {
            var t = new string[columns.Length - 1];
            for (int i = 0; i < t.Length; i++) t[i] = "<pos=" + columns[i].ToString("0.##", System.Globalization.CultureInfo.InvariantCulture) + "em>";
            return t;
        }

        /// <summary>The letter size at which a whole row fills the board's width (3D text: size 10 = 1 m per em). TMP's auto-size is off: it
        /// does not see columns that run into each other.</summary>
        public void FitText(bool english)
        {
            var cols = english ? ColumnsEn : ColumnsJa;
            text.enableAutoSizing = false;
            text.fontSize = 10f * text.rectTransform.rect.width / cols[cols.Length - 1];
            text.lineSpacing = track > 0 ? PlatformLineSpacing : 0f;
        }

        public static string TypeText(string type, bool last, bool english)
        {
            if (last) return english ? "Last" : "終電";                              // the last train of the day (R1 flow #20)
            return english ? (type == "section_rapid" ? "Sec.Exp" : "Local") : RailNames.TypeJa(type);
        }
        public static string CarsText(int consist, bool english) { return consist == 1 ? (english ? "5c" : "5両") : (english ? "6c" : "6両"); }

        bool TrackUsed(RailStation st)
        {
            var tt = st.Timetable; if (tt == null) return true;
            for (int i = 0; i < tt.Runs.Count; i++) if (tt.At(i, st.stationId).valid && st.TrackOfRun(tt.Runs[i]) == track) return true;
            return false;
        }

        void Collect(RailStation st, double now)
        {
            rows.Clear();
            var tt = st.Timetable; if (tt == null) return;
            // a train still standing at the platform stays on the board until it leaves
            if (track > 0)
            {
                tt.Upcoming(st.stationId, -1, now, 40, buf);
                for (int i = 0; i < buf.Count && rows.Count < 2; i++)
                    if (st.TrackOfRun(tt.Runs[buf[i].run]) == track) rows.Add(buf[i]);
            }
            else
            {
                for (int dir = 1; dir >= 0; dir--)            // west (Omiya) first, as the boards list 上り first
                {
                    tt.Upcoming(st.stationId, dir, now, 2, buf);
                    for (int i = 0; i < buf.Count; i++) rows.Add(buf[i]);
                }
            }
        }

        string Compose(RailStation st, bool english)
        {
            sb.Length = 0;
            if (rows.Count == 0)
            {
                sb.Append(RedTag);
                sb.Append(english ? "Service has ended for today." : "本日の運転は終了しました");
                sb.Append("</color>");
                return sb.ToString();
            }
            for (int i = 0; i < rows.Count; i++)
            {
                var r = rows[i];
                if (i > 0) sb.Append('\n');
                bool last = st.Timetable.Last(st.stationId, r.dir).run == r.run;
                Append(sb, r, last, st.TrackOfRun(st.Timetable.Runs[r.run]), english);
            }
            return sb.ToString();
        }

        static readonly string AmberTag = "<color=#" + ColorUtility.ToHtmlStringRGB(Amber) + ">", GreenTag = "<color=#" + ColorUtility.ToHtmlStringRGB(Green) + ">",
                               RedTag = "<color=#" + ColorUtility.ToHtmlStringRGB(Red) + ">";

        /// <summary>One row: the five cells at their columns.</summary>
        static void Append(StringBuilder sb, RailTimetable.Stop r, bool last, int onTrack, bool english)
        {
            var pos = english ? PosEn : PosJa;
            sb.Append(last || r.type == "section_rapid" ? RedTag : GreenTag).Append(TypeText(r.type, last, english)).Append("</color>");
            sb.Append(AmberTag).Append(pos[1]).Append(RailTimetable.Hhmm(r.dep));
            sb.Append(pos[2]).Append(english ? RailNames.DestEn(r.dest) : RailNames.DestJa(r.dest));
            sb.Append(pos[3]).Append(CarsText(r.consist, english));
            sb.Append(pos[4]).Append(onTrack).Append("</color>");
        }
    }
}
