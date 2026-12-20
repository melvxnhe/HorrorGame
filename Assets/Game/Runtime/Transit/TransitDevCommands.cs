// TransitDevCommands.cs  -  "taxi" and "bus" commands for the developer console (playtest help, Design/Transit/BUILD_PROMPT.md 14). Debug
// tooling only: the console exists in the Editor, development and GAME_DEV builds (IwDevConsole); the release build never shows it.
//   taxi call            calls a taxi to the player now (the 3-8 game minute wait is skipped)
//   taxi cancel          cancels a call or a hail that has not started
//   taxi info            phase, sign, fare
//   bus next             sets the town clock 2 minutes before the next bus reaches its first pole in town (either direction, today)
//   bus info             today's service, the next buses at both stops, the buses running now
// Registered into IwDevConsole.Extra after the first scene load (Iwatsuki never references the game).
using System.Collections.Generic;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public static class TransitDevCommands
    {
        static bool added;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        public static void Register()
        {
            if (added) return;
            added = true;
            IwDevConsole.Extra.Add(Run);
            IwDevConsole.ExtraHelp.Add("taxi call|cancel|info  call a taxi now, cancel, state");
            IwDevConsole.ExtraHelp.Add("bus next|info  jump the clock to 2 min before the next bus, timetable state");
        }

        /// <summary>(verb, rest) -> lines, or null when the verb is not ours. Public for the tests.</summary>
        public static string[] Run(string verb, string rest)
        {
            string a = (rest ?? "").Trim().ToLowerInvariant();
            if (verb == "taxi") return Taxi(a.Length == 0 ? "info" : a);
            if (verb == "bus") return Bus(a.Length == 0 ? "info" : a);
            return null;
        }

        static string[] Taxi(string a)
        {
            var d = TaxiDirector.Current;
            if (d == null) return new[] { "no taxi director in this scene" };
            switch (a)
            {
                case "call":
                {
                    string why = d.Call(null);
                    if (why != null) return new[] { "taxi: " + why };
                    d.SkipCallWaitForTests();
                    return new[] { "taxi called; it is sent now and comes from out of view" };
                }
                case "cancel": d.Cancel(); return new[] { "taxi: cancelled (" + d.Phase + ")" };
                default:
                    return new[] { "taxi: " + d.Phase + (d.Rig != null ? ", sign " + d.Rig.Sign : "") + ", fare " + d.Fare + " yen" };
            }
        }

        static string DayName() { return ((System.DayOfWeek)IwCalendar.DayOfWeek(IwCalendar.DayIndex)).ToString() + " (game day " + IwCalendar.DayIndex + ")"; }

        static string[] Bus(string a)
        {
            var s = IwBusSystem.Current;
            if (s == null || s.Timetable == null) return new[] { "no bus system in this scene" };
            var tt = s.Timetable;
            bool runs = IwCalendar.BusRuns(tt, IwCalendar.DayIndex);
            float now = IwTownClock.MinuteOfDay;
            if (a == "next")
            {
                if (!runs) return new[] { "no buses today (" + DayName() + "; weekdays only, not on holidays or 29 Dec - 3 Jan)" };
                int best = -1;
                for (int dir = 0; dir < 2; dir++)
                {
                    var p = s.CorePole(dir, 0);
                    if (p == null) continue;
                    int m = tt.Next(p.stopId, dir, now + 2.5f, true);
                    if (m >= 0 && (best < 0 || m < best)) best = m;
                }
                if (best < 0) return new[] { "no more buses today" };
                IwTownClock.SetTimeOfDay(best - 2f);
                return new[] { "clock " + IwTownClock.Format(IwTownClock.Minutes) + ": the next bus is due at " + IwTownClock.Format(best) };
            }
            var lines = new List<string>();
            lines.Add("bus: " + DayName() + (runs ? ", service today" : ", no service today") + ", clock " + IwTownClock.Format(now));
            for (int dir = 0; dir < 2; dir++)
                for (int i = 0; i < s.CorePoleCount(dir); i++)
                {
                    var p = s.CorePole(dir, i);
                    int m = tt.Next(p.stopId, dir, now, runs);
                    lines.Add("  " + p.stopId + " dir " + dir + " (to " + tt.Terminus(dir) + "): next " + (m >= 0 ? IwTownClock.Format(m) : "none"));
                }
            lines.Add("  running: " + s.ActiveCount);
            return lines.ToArray();
        }
    }
}
