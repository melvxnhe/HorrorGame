// DepartureBoard.cs  -  LED departure board (発車標) (Design/Train/BUILD_PROMPT.md R4).
//   Concourse boards (track = 0): the next 2 trains per direction.   Platform boards (track > 0): the next 2 trains on that track.
// Row: 種別 (普通 / 区間急行), time HH:MM, destination, cars (6両 / 5両), track. Japanese and English alternate every 4 s.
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
            text.text = Compose(st, english);
        }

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
                sb.Append("<color=#").Append(ColorUtility.ToHtmlStringRGB(Red)).Append('>');
                sb.Append(english ? "Service has ended for today." : "本日の運転は終了しました");
                sb.Append("</color>");
                return sb.ToString();
            }
            for (int i = 0; i < rows.Count; i++)
            {
                var r = rows[i];
                if (i > 0) sb.Append('\n');
                bool rapid = r.type == "section_rapid";
                sb.Append("<color=#").Append(ColorUtility.ToHtmlStringRGB(rapid ? Red : Green)).Append('>');
                sb.Append(english ? (rapid ? "Sec.Exp" : "Local") : RailNames.TypeJa(r.type)).Append("</color>");
                sb.Append("<pos=24%><color=#").Append(ColorUtility.ToHtmlStringRGB(Amber)).Append('>');
                sb.Append(RailTimetable.Hhmm(r.dep));
                sb.Append("<pos=44%>").Append(english ? RailNames.DestEn(r.dest) : RailNames.DestJa(r.dest));
                if (st.Timetable.Last(st.stationId, r.dir).run == r.run)      // the last train of the day (R1 flow #20)
                    sb.Append("<color=#").Append(ColorUtility.ToHtmlStringRGB(Red)).Append(english ? "> Last" : "> 終電").Append("</color><color=#").Append(ColorUtility.ToHtmlStringRGB(Amber)).Append('>');
                sb.Append("<pos=76%>").Append(r.consist == 1 ? (english ? "5 cars" : "5両") : (english ? "6 cars" : "6両"));
                int tr = st.TrackOfRun(st.Timetable.Runs[r.run]);
                sb.Append("<pos=92%>").Append(tr).Append("</color>");
            }
            return sb.ToString();
        }
    }
}
