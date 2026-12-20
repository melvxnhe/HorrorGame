// IwCalendar.cs  -  the calendar day of the town (Design/Transit/BUILD_PROMPT.md answer 1): day 0 of the game is Friday 15 August 2025
// (the placeholder date of SaveData / MenuTexts); the bus timetable runs on weekdays that are not Japanese public holidays and not
// 29 Dec - 3 Jan. The game pushes its day counter in (DayIndexSource = SaveData.dayIndex); a clock that runs past midnight
// (IwTownClock.Minutes >= 1440) adds whole days. Iwatsuki never references Game. Allocation-free (DateTime is a struct).
using System;
using UnityEngine;

namespace Iwatsuki
{
    public static class IwCalendar
    {
        public const int StartYear = 2025, StartMonth = 8, StartDay = 15;

        /// <summary>The game's saved day counter (0 = the first day). Null = 0 (the world scenes on their own).</summary>
        public static Func<int> DayIndexSource;

        /// <summary>Test / dev override of the day (-1 = none).</summary>
        public static int ForcedDayIndex = -1;

        public static int DayIndex
        {
            get
            {
                if (ForcedDayIndex >= 0) return ForcedDayIndex;
                int d = DayIndexSource != null ? DayIndexSource() : 0;
                return d + Mathf.FloorToInt(IwTownClock.Minutes / IwTownClock.DayMinutes);
            }
        }

        public static DateTime Date(int dayIndex) { return new DateTime(StartYear, StartMonth, StartDay).AddDays(dayIndex); }

        /// <summary>0 = Sunday .. 6 = Saturday.</summary>
        public static int DayOfWeek(int dayIndex) { return (int)Date(dayIndex).DayOfWeek; }

        // Japanese public holidays (国民の祝日, Cabinet Office list) of the years the story can reach, as yyyymmdd.
        static readonly int[] Holidays =
        {
            20250101, 20250113, 20250211, 20250223, 20250224, 20250320, 20250429, 20250503, 20250504, 20250505, 20250506, 20250721,
            20250811, 20250915, 20250923, 20251013, 20251103, 20251123, 20251124,
            20260101, 20260112, 20260211, 20260223, 20260320, 20260429, 20260503, 20260504, 20260505, 20260506, 20260720, 20260811,
            20260921, 20260922, 20260923, 20261012, 20261103, 20261123,
        };

        public static bool IsHoliday(DateTime d)
        {
            int k = d.Year * 10000 + d.Month * 100 + d.Day;
            for (int i = 0; i < Holidays.Length; i++) if (Holidays[i] == k) return true;
            return false;
        }

        /// <summary>Does the community bus run on game day `dayIndex`?</summary>
        public static bool BusRuns(IwBusTimetable tt, int dayIndex)
        {
            if (tt == null) return false;
            var d = Date(dayIndex);
            return tt.Runs((int)d.DayOfWeek, d.Month, d.Day, IsHoliday(d));
        }
    }
}
