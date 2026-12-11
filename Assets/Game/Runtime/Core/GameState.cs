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
        public static bool PocketsFull { get { return Data.pockets.Count >= PocketLimit; } }
        public static bool AddItem(string id)
        {
            if (string.IsNullOrEmpty(id) || Data.pockets.Contains(id) || PocketsFull) return false;
            Data.pockets.Add(id); var h = PocketsChanged; if (h != null) h(); return true;
        }
        public static bool RemoveItem(string id)
        {
            if (!Data.pockets.Remove(id)) return false;
            var h = PocketsChanged; if (h != null) h(); return true;
        }

        /// <summary>Advances the in-game clock (minutes) and play time. Called by GameClock while playing.</summary>
        public static void Tick(float realSeconds, float gameMinutesPerSecond)
        {
            Data.playSeconds += realSeconds;
            Data.clockMinutes += realSeconds * gameMinutesPerSecond;
        }

        public static string ClockText()
        {
            int m = Mathf.FloorToInt(Data.clockMinutes) % (24 * 60); if (m < 0) m += 24 * 60;
            return (m / 60).ToString("00") + ":" + (m % 60).ToString("00");
        }
    }
}
