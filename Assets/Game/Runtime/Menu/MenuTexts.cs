// MenuTexts.cs  -  every text of the menus in one place, our own wording (rule 5; Phase C menus, RESEARCH_MENUS C.1-C.6). The game's name
// on the title is "IWATSUKI". The credits page shows Resources/Credits/credits.txt (written with CREDITS.md; DECISIONS FR-60). Credits,
// notices and the first-launch notice are put into their pages at run time (MenuController.BindAll), so a change here needs no new
// assembly. Dates are English everywhere ("Fri 15 Aug, 21:40"; FR-371): the player reads no Japanese (C-52), the phone's text is English,
// and the title-card font would have drawn the digits next to kanji of another font. JapaneseDates = true brings the old form back.
using System.Globalization;
using TMPro;
using UnityEngine;

namespace Game
{
    public static class MenuTexts
    {
        public const string WorkingTitle = "IWATSUKI";              // wordmark (U9 red)

        // ---- first launch (RM C.1) ---------------------------------------------------------------------------------------------------
        public const string NoticeHeading = "BEFORE YOU PLAY";
        const string NoticeStart =
            "This is a horror game. It deals with fear, isolation and death, and it uses sudden loud sounds.\n\n" +
            "The picture imitates an old video camera. In the menus it flickers and breaks up.\n\n" +
            "Photosensitivity: a small number of people may have seizures when they see flashing lights or patterns. If you have " +
            "epilepsy, or have ever had a seizure, talk to a doctor before playing. Stop at once if you feel dizzy, see changes in " +
            "your vision, or notice twitching of the eyes or muscles.\n\n";
        const string Headphones = "Best played with headphones.";
        /// <summary>Extras > Notices.</summary>
        public const string NoticeBody = NoticeStart +
            "Options > Camera & comfort > Reduce screen effects turns the flicker and tearing off.\n\n" + Headphones;
        /// <summary>The first card: the option itself is the row under this text (R2P-9), before the first picture with the effect.</summary>
        public const string NoticeCard = NoticeStart + Headphones + "\n\n" +
            "The option below turns the flicker and tearing off. It is also in Options > Camera & comfort.";
        public const string BrightnessHeading = "BRIGHTNESS";
        public const string BrightnessBody = "Raise the brightness until the middle mark is just visible and the left one is not.";
        public const string SubtitlesHeading = "SUBTITLES";
        public const string SubtitlesBody = "Choose how spoken lines are shown. You can change this later in Options.";
        public const string SubtitlePreview = "I thought I heard someone at the shutter. It's probably nothing.";
        public const string MicHeading = "SOUND";
        public const string MicBody = "This game can react to your microphone. It stays off unless you turn it on.";     // MenuSettingsTable.MicInUse

        // ---- main menu and dialogs (RM C.2, C.4, C.6) ------------------------------------------------------------------------------
        public const string NewGameConfirm = "Start a new game?\nYour autosaves will be replaced when the new game saves. Your three save slots are kept.";
        public const string DeleteConfirm = "Delete this save? This cannot be undone.";
        public const string NoSaveYet = "No save yet";

        public static string UnsavedLine(string lastSavedLabel)
        {
            return string.IsNullOrEmpty(lastSavedLabel)
                ? "Nothing has been saved in this game yet. All progress will be lost."
                : "Progress since the last save, " + lastSavedLabel + ", will be lost.";
        }

        // "Return to title" and "Quit game" of the pause menu (R2P-3). blocked: SaveSystem.LeaveBlocked, null = the game is saved on the way out
        public const string ToTitleAsk = "Return to the title?", QuitAsk = "Quit the game?";
        public static string LeaveLine(string ask, string blocked, string lastSavedLabel)
        {
            return ask + "\n" + (blocked == null ? "Your progress will be saved." : blocked + " " + UnsavedLine(lastSavedLabel));
        }
        /// <summary>The save on the way out could not be written: asked again before anything is lost.</summary>
        public static string LeaveFailed(string lastSavedLabel) { return "The game could not be saved. Leave anyway?\n" + UnsavedLine(lastSavedLabel); }

        /// <summary>Keep / Revert box after a resolution or window-mode change (review C1-A #10).</summary>
        public static string DisplayKeep(int seconds)
        {
            return "Keep these display settings?\nThey go back in " + seconds + " s if you do not answer.";
        }

        public const string NoticesHeading = "Notices";
        public const string CreditsHeading = "Credits";
        /// <summary>Resources path of the credits page's text (plain text, English; the CC BY credits are a licence condition).</summary>
        public const string CreditsResource = "Credits/credits";
        /// <summary>Shown only when credits.txt is missing (MenuTests fails then): short, but every CC BY author is in it.</summary>
        public const string CreditsFallback =
            "Made with Unity (Built-in render pipeline), Post Processing v2, Input System and TextMesh Pro.\n\n" +
            "Picture: our own camcorder look, written for this game.\n" +
            "Textures, people and skies: with material from ambientCG, MakeHuman and Poly Haven (CC0).\n" +
            "Fonts: Inter, VT323, Libre Baskerville, Noto Sans CJK JP, BIZ UDPGothic, Klee One (SIL Open Font License 1.1).\n" +
            "Sounds: our own synthesis, CC0 recordings from Freesound, and some voices and effects generated with ElevenLabs.\n" +
            "Cicada recordings, edited: Timur Kalininsky (iNaturalist 342841041, 242775973), Yoshihiro Tokue (iNaturalist 382684717), " +
            "WATANABE Hitoshi (iNaturalist 293262504), IMORI MIHO (iNaturalist 293320827), \u03A364 (Wikimedia Commons, Tanna japonensis v01), " +
            "all CC BY 4.0; \u03A364 (Wikimedia Commons, Hyalessa maculaticollis v01), CC BY 3.0. creativecommons.org/licenses/by/4.0 and /by/3.0\n" +
            "The town is our own model inspired by Iwatsuki, Saitama.\n\n" +
            "The full list with sources and licence texts is in the Licences folder next to the game.";

        public static string CreditsBody
        {
            get
            {
                var t = Resources.Load<TextAsset>(CreditsResource);
                string s = t != null ? t.text.Replace("\r\n", "\n").Trim() : "";
                return s.Length > 0 ? s : CreditsFallback;
            }
        }

        public const string MicPageHint = "Say something: the bar shows your level, the mark is the trigger level.";
        public const string RebindHint = "Press a key  (Esc or pad B cancels)";
        // the hint line under the panel, for the device in use (GameInput.PadActive)
        /// <summary>"Esc  Back" with the key in a lighter grey: for a text with rich text on, in the menu grey.</summary>
        public static string Key(string key, string does) { return "<color=#D6D6D6>" + key + "</color>  " + does; }
        public const string Gap = "      ";
        public static string NavHint(bool pad) { return pad ? Key("A", "Select") + Gap + Key("B", "Back") + Gap + Key("Left / Right", "Change") : Key("Enter", "Select") + Gap + Key("Esc", "Back") + Gap + Key("Left / Right", "Change"); }
        public static string LoadHint(bool pad)
        {
            return pad ? Key("A", "Select") + Gap + Key("B", "Back") + Gap + Key("Left / Right", "Load / Delete")
                       : Key("Enter", "Select") + "    " + Key("Esc", "Back") + "    " + Key("Left / Right, right click", "Load / Delete");
        }
        /// <summary>In place of the keys on the options pages while the settings file cannot be written (R3F-7).</summary>
        public const string SettingsNotSaved = "Settings are not saved: disk full or folder write-protected.";
        public static string ReadHint(bool pad) { return pad ? Key("B", "Back") + Gap + Key("Up / Down", "Scroll") : Key("Esc", "Back") + Gap + Key("Up / Down, mouse wheel", "Scroll"); }

        // ---- dates (in-game) -------------------------------------------------------------------------------------------------------
        public static readonly bool JapaneseDates = false;
        static readonly string[] JaDaysLong = { "日曜日", "月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日" };      // DayOfWeek order

        /// <summary>True when dates are to be Japanese and the font (or its fallbacks) can draw them.</summary>
        public static bool CanDrawJapanese(TMP_FontAsset font)
        {
            if (!JapaneseDates || font == null) return false;
            try { return font.HasCharacter('月', true, false) && font.HasCharacter('日', true, false); } catch { return false; }
        }

        static string Clock(float minutes)
        {
            int m = Mathf.FloorToInt(minutes) % (24 * 60); if (m < 0) m += 24 * 60;
            return (m / 60).ToString("00", CultureInfo.InvariantCulture) + ":" + (m % 60).ToString("00", CultureInfo.InvariantCulture);
        }

        /// <summary>Short date line (Continue entry, load rows): "8月15日 (金) 21:40" or "Fri 15 Aug, 21:40".</summary>
        public static string ShortDate(SaveData d, TMP_FontAsset font)
        {
            if (d == null) return "";
            if (CanDrawJapanese(font)) return d.ClockLabel();
            return d.DateNow.ToString("ddd d MMM", CultureInfo.InvariantCulture) + ", " + Clock(d.clockMinutes);
        }

        /// <summary>Loading / title card first line (RM C.3): "8月15日 金曜日 21:38" or "Friday 15 August, 21:38".</summary>
        public static string LongDate(SaveData d, TMP_FontAsset font)
        {
            if (d == null) return "";
            var date = d.DateNow;       // the calendar day of the clock, past midnight too (01-7, 14-5)
            if (CanDrawJapanese(font)) return date.Month + "月" + date.Day + "日 " + JaDaysLong[(int)date.DayOfWeek] + " " + Clock(d.clockMinutes);
            return date.ToString("dddd d MMMM", CultureInfo.InvariantCulture) + ", " + Clock(d.clockMinutes);
        }

        /// <summary>Place line of the loading card: the save's place, else the town district (placeholder).</summary>
        public static string Place(SaveData d, TMP_FontAsset font)
        {
            if (d != null && !string.IsNullOrEmpty(d.placeName)) return d.placeName;
            return CanDrawJapanese(font) ? "岩槻 本町" : "Iwatsuki, Honcho";
        }

        /// <summary>Place line of the loading card, smaller than the date above it.</summary>
        public static string CardPlace(SaveData d, TMP_FontAsset font) { return "<size=62%>" + Place(d, font) + "</size>"; }

        /// <summary>What a save header says in one line: "Fri 15 Aug, 21:40 · Café staff room".</summary>
        public static string When(SaveData d, TMP_FontAsset font) { return d == null ? "" : ShortDate(d, font) + (string.IsNullOrEmpty(d.placeName) ? "" : " · " + d.placeName); }

        public static string PlayTime(double seconds)
        {
            int s = Mathf.Max(0, (int)seconds); int h = s / 3600, m = (s / 60) % 60;
            return h > 0 ? h + " h " + m.ToString("00", CultureInfo.InvariantCulture) + " min" : m + " min";
        }

        public static string KindName(SaveData d)
        {
            if (d == null) return "";
            if (d.kind == SaveKind.Auto) return d.slot == 0 ? "Autosave" : "Previous autosave";
            if (d.kind == SaveKind.Chapter) return "Chapter start";
            return "Slot " + d.slot;
        }

        /// <summary>Real date of a save ("2026-12-11 21:40"), from SaveData.savedUtc (ISO 8601), local time.</summary>
        public static string RealDate(SaveData d)
        {
            if (d == null || string.IsNullOrEmpty(d.savedUtc)) return "";
            System.DateTime t;
            if (System.DateTime.TryParse(d.savedUtc, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out t))
                return t.ToLocalTime().ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture);
            return d.savedUtc;
        }
    }
}
