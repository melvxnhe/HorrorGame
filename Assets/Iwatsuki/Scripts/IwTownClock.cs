// IwTownClock.cs  -  the one time-of-day clock the town sounds read (phase T, Design/TownAudio/PLAN.md "Clock"). Static, story-neutral.
//   Minutes      minutes since midnight of the first day; may exceed 1440 (the game clock keeps counting), use MinuteOfDay for the hour.
//   Source       Func<float> installed by a game (Game.GameRoot installs GameState.Data.clockMinutes); Iwatsuki never references Game
//                (assembly rule: Game -> Iwatsuki only), so the game pushes its clock in through this delegate.
//   Setter       Action<float> installed together with Source (the dev console's `clock HH:MM` writes through it).
//   default      without a Source (plain world builds): the scene's start time + seconds since BeginScene / 60. Start times are the
//                game's New Game times (SaveSystem / MenuSaveBridge): evening 18:40, night 23:30, day 10:00.
// The default clock runs on Time.time (scaled game time: a pause with timeScale 0 stops it, like GameClock, which ticks on Time.deltaTime).
// Nothing here allocates per call; Format / TryParse are for the console only.
using System;
using System.Globalization;
using UnityEngine;

namespace Iwatsuki
{
    public static class IwTownClock
    {
        public const float DayMinutes = 24f * 60f;
        /// <summary>New Game start times (minutes), mirrored from Game.SaveSystem.NewGame (C-rows): evening 18:40, night 23:30, day 10:00.</summary>
        public const float EveningStart = 18 * 60 + 40, NightStart = 23 * 60 + 30, DayStart = 10 * 60;

        /// <summary>Clock installed by a game (minutes since midnight, may exceed 1440). Null = the default clock.</summary>
        public static Func<float> Source;
        /// <summary>Writes the installed clock (minutes). Null = writes the default clock's offset.</summary>
        public static Action<float> Setter;

        static float defaultStart = EveningStart, defaultAnchor;
        /// <summary>Counts Set / SetTimeOfDay / BeginScene calls: a listener that sees it change treats the next reading as a jump.</summary>
        public static int Revision { get; private set; }

        public static bool Installed { get { return Source != null; } }
        public static string SourceName { get { return Source != null ? "installed" : "default"; } }

        /// <summary>Minutes since midnight (may exceed 1440).</summary>
        public static float Minutes
        {
            get
            {
                var s = Source;
                if (s != null) return s();
                return defaultStart + (Time.time - defaultAnchor) / 60f;
            }
        }

        /// <summary>Minutes since the last midnight, 0 <= m < 1440.</summary>
        public static float MinuteOfDay { get { return Wrap(Minutes); } }

        public static float Wrap(float minutes) { float m = minutes % DayMinutes; return m < 0f ? m + DayMinutes : m; }

        /// <summary>Start time (minutes) of a world scene by IwTimeOfDay.Name: evening | night | day (unknown = evening).</summary>
        public static float StartMinutesFor(string timeName)
        {
            if (timeName == "night") return NightStart;
            if (timeName == "day") return DayStart;
            return EveningStart;
        }

        /// <summary>Restarts the default clock at a scene's start time (IwTownSoundscape.Awake). The installed Source is not touched.</summary>
        public static void BeginScene(string timeName)
        {
            defaultStart = StartMinutesFor(timeName); defaultAnchor = Time.time; Revision++;
        }

        /// <summary>Sets the clock to `minutes` (absolute, may exceed 1440): through Setter when installed, else the default clock.</summary>
        public static void Set(float minutes)
        {
            var w = Setter;
            if (w != null) w(minutes);
            else { defaultStart = minutes; defaultAnchor = Time.time; }
            Revision++;
        }

        /// <summary>Sets the time of day (0..1440) on the current day: keeps the day count of Minutes (the console's `clock HH:MM`).</summary>
        public static void SetTimeOfDay(float minuteOfDay)
        {
            float day = Mathf.Floor(Minutes / DayMinutes);
            Set(day * DayMinutes + Wrap(minuteOfDay));
        }

        /// <summary>True while a game holds the clock (booting, loading a save: GameState is not the new one yet). IwTownSoundscape fades
        /// out and freezes its schedule while held (review S1).</summary>
        public static bool Held { get; private set; }

        /// <summary>Holds or releases the clock. The release counts as a clock jump (Revision++): the schedule is re-read at the new time.</summary>
        public static void Hold(bool held) { if (Held == held) return; Held = held; if (!held) Revision++; }

        /// <summary>Tells listeners the clock value was replaced (a save adopted, a New Game): the next reading is a jump.</summary>
        public static void MarkJump() { Revision++; }

        /// <summary>Removes an installed clock (a game's teardown). Pass the delegate that was installed: another owner's clock is kept.</summary>
        public static void Uninstall(Func<float> source)
        {
            if (Source == source) { Source = null; Setter = null; Held = false; Revision++; }
        }

        /// <summary>"HH:MM" of a minute count (wrapped to the day).</summary>
        public static string Format(float minutes)
        {
            int m = Mathf.FloorToInt(Wrap(minutes));
            return (m / 60).ToString("00", CultureInfo.InvariantCulture) + ":" + (m % 60).ToString("00", CultureInfo.InvariantCulture);
        }

        /// <summary>Parses "HH:MM", "H:MM", "HHMM" or "HH" (00-24) into minutes since midnight.</summary>
        public static bool TryParse(string text, out float minutes)
        {
            minutes = 0f;
            if (string.IsNullOrEmpty(text)) return false;
            text = text.Trim();
            int h, m = 0, c = text.IndexOf(':');
            if (c >= 0)
            {
                if (!int.TryParse(text.Substring(0, c), NumberStyles.Integer, CultureInfo.InvariantCulture, out h)) return false;
                if (!int.TryParse(text.Substring(c + 1), NumberStyles.Integer, CultureInfo.InvariantCulture, out m)) return false;
            }
            else if (text.Length == 4)
            {
                if (!int.TryParse(text.Substring(0, 2), NumberStyles.Integer, CultureInfo.InvariantCulture, out h)) return false;
                if (!int.TryParse(text.Substring(2), NumberStyles.Integer, CultureInfo.InvariantCulture, out m)) return false;
            }
            else if (!int.TryParse(text, NumberStyles.Integer, CultureInfo.InvariantCulture, out h)) return false;
            if (h < 0 || h > 24 || m < 0 || m > 59 || (h == 24 && m > 0)) return false;
            minutes = h * 60 + m;
            return true;
        }
    }
}
