// GameState.cs  -  the live, saveable game state that is not a scene object: story flags, pockets, clock, play time
// (PLAN C0). One static instance per session, filled from a save or by New Game. SaveSystem copies it into / out of SaveData.
// GamePersistentId: the stable id of a saveable scene object (set by generator code, checked for duplicates by GameValidate).
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public static class GameState
    {
        public static SaveData Data { get; private set; } = new SaveData();
        public static event Action<string, int> FlagChanged;
        public static event Action PocketsChanged;
        public static event Action Reset;

        public const int PocketLimit = 6;          // RP R6

        public static void NewGame(string scene, float clockMinutes)
        {
            Data = new SaveData { scene = scene, clockMinutes = clockMinutes };
            IcCard.Lift(Data);                 // the PASMO card and placeholder money (train ride R1)
            var h = Reset; if (h != null) h();
        }

        public static void Adopt(SaveData d) { Data = d ?? new SaveData(); var h = Reset; if (h != null) h(); }

        public static int Flag(string key) { return Data.GetFlag(key); }
        public static void SetFlag(string key, int value = 1)
        {
            if (Data.GetFlag(key, int.MinValue) == value) return;
            Data.SetFlag(key, value);
            var h = FlagChanged; if (h != null) h(key, value);
        }

        public static bool HasItem(string id) { return Data.pockets.Contains(id); }
        /// <summary>The player's own papers (the PASMO, the taxi receipt): the game puts them into the pockets by itself, so they are listed
        /// but take none of the 6 places for found things (13-17, 01-8).</summary>
        public static bool IsOwn(string id) { return id == IcCard.ItemId || id == TaxiReceiptId; }
        public const string TaxiReceiptId = "taxi_receipt";
        public const int OwnItems = 2;
        /// <summary>Found things in the pockets (own papers not counted).</summary>
        public static int FoundCount { get { int n = 0; var p = Data.pockets; for (int i = 0; i < p.Count; i++) if (!IsOwn(p[i])) n++; return n; } }
        public static bool PocketsFull { get { return FoundCount >= PocketLimit; } }
        public static bool AddItem(string id)
        {
            if (string.IsNullOrEmpty(id) || Data.pockets.Contains(id) || (PocketsFull && !IsOwn(id))) return false;
            Data.pockets.Add(id); var h = PocketsChanged; if (h != null) h(); return true;
        }
        public static bool RemoveItem(string id)
        {
            if (!Data.pockets.Remove(id)) return false;
            var h = PocketsChanged; if (h != null) h(); return true;
        }

        /// <summary>Advances the in-game clock (minutes) and play time. Called by GameClock while playing.
        /// The clock adds up in a double and the saved float is rounded from it: a float of about 1100 minutes moves in steps of 1.2e-4
        /// min, so adding one frame (2.8e-4 min at 60 fps) to it ran the clock 12 % slow at 60 fps and fast at 144 fps (review M5; the
        /// trains and the crossing read this clock). A clock set from outside (load, dev console) is picked up again.</summary>
        public static void Tick(float realSeconds, float gameMinutesPerSecond)
        {
            Data.playSeconds += realSeconds;
            if (fineData != Data || Data.clockMinutes != fineSeen) { fineClock = Data.clockMinutes; fineData = Data; }
            fineClock += (double)realSeconds * gameMinutesPerSecond;
            Data.clockMinutes = (float)fineClock;
            fineSeen = Data.clockMinutes;
        }

        /// <summary>Raised when hours are skipped (bench, passed stop, night taxi): the skipped game minutes. Phone messages, reservations and
        /// the scooter meter listen, so waiting things come due (03-9, 04-15).</summary>
        public static event Action<float> Skipped;
        /// <summary>Moves the clock forward by `minutes` in one step and tells the listeners. A backward or zero skip does nothing.</summary>
        public static void SkipMinutes(float minutes)
        {
            if (!(minutes > 0f)) return;
            Data.clockMinutes += minutes;
            var h = Skipped; if (h != null) h(minutes);
        }

        static double fineClock;
        static float fineSeen = float.NaN;
        static SaveData fineData;

        public static string ClockText()
        {
            int m = Mathf.FloorToInt(Data.clockMinutes) % (24 * 60); if (m < 0) m += 24 * 60;
            return (m / 60).ToString("00") + ":" + (m % 60).ToString("00");
        }
    }
}
