// RailTravel.cs  -  moves the player between the town, the station scenes and the carriage (Design/Train/BUILD_PROMPT.md R2/R5).
// One path for every switch: capture the live game into a SaveData (not written to disk), set its scene key and the RailSpawn id
// the next scene should put the player at, and hand it to GameSession.LoadAndApply (single-scene load under a fade, 0.6 s out / 1 s in).
// The new scene's SaveSystem applies it in Start; RailSpawn then moves the player (SaveSystem.Restored). The game clock, the phone,
// pockets, flags and the card travel with the save. DECISIONS R-9: a plain scene load replaces the plan's 0.3-0.5 s dip.
using UnityEngine;

namespace Game
{
    public static class RailTravel
    {
        public static bool Busy { get { return GameSession.IsLoading; } }

        /// <summary>Loads <paramref name="sceneKey"/> and puts the player at the RailSpawn <paramref name="spawnId"/> there.
        /// <paramref name="prepare"/> may change the save before the load (ride state). False when a load already runs or there is no save system.</summary>
        public static bool Go(string sceneKey, string spawnId, System.Action<SaveData> prepare = null)
        {
            if (GameSession.IsLoading) return false;
            var ss = SaveSystem.Instance;
            if (ss == null) { Debug.LogWarning("RailTravel: no SaveSystem in this scene"); return false; }
            var d = ss.Capture(SaveKind.Auto, 0, "");
            d.scene = sceneKey;
            IcCard.Lift(d);
            d.rail.arriveAt = spawnId ?? "";
            if (prepare != null) prepare(d);
            var r = GameRoot.I;
            if (r != null && r.Mode == GameMode.Playing) r.SetMode(GameMode.Scripted);      // no input under the fade; ApplyInPlace returns to Playing
            Debug.Log("RailTravel: " + (r != null ? r.sceneKey : "?") + " -> " + sceneKey + " at '" + spawnId + "'");
            GameSession.Instance.LoadAndApply(GameScenes.PathOf(sceneKey), d);
            return true;
        }

        /// <summary>The town time of the scene the player is in (evening | night | day).</summary>
        public static string CurrentTime { get { var r = GameRoot.I; return GameScenes.TimeOf(r != null ? r.sceneKey : "evening"); } }
    }
}
