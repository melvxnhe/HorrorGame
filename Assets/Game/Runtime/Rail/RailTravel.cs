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
        /// <summary>placeName of a travel capture: never written to disk, and SaveSystem keeps the pause menu's "last saved" line.</summary>
        public const string TravelPlace = "__travel";

        /// <summary>Loads <paramref name="sceneKey"/> and puts the player at the RailSpawn <paramref name="spawnId"/> there.
        /// <paramref name="prepare"/> may change the save before the load (ride state). False when a load already runs or there is no save system.</summary>
        public static bool Go(string sceneKey, string spawnId, System.Action<SaveData> prepare = null)
        {
            if (GameSession.IsLoading) return false;
            var ss = SaveSystem.Instance;
            if (ss == null) { Debug.LogWarning("RailTravel: no SaveSystem in this scene"); return false; }
            var d = ss.Capture(SaveKind.Auto, 0, TravelPlace);
            d.scene = sceneKey;
            IcCard.Lift(d);
            d.rail.arriveAt = spawnId ?? "";
            if (prepare != null) prepare(d);
            var r = GameRoot.I;
            if (r != null && r.Mode == GameMode.Playing) r.SetMode(GameMode.Scripted);      // no input under the fade; ApplyInPlace returns to Playing
            Debug.Log("RailTravel: " + (r != null ? r.sceneKey : "?") + " -> " + sceneKey + " at '" + spawnId + "'");
            arrivingPath = GameScenes.PathOf(sceneKey);
            SaveSystem.CarryForTravel();
            GameSession.Instance.LoadAndApply(arrivingPath, d);
            return true;
        }

        // ------------------------------------------------------------------ ambience after a travel load (review R1 code #9)
        // S§4.2: the night opening drone plays once, at the start of the game, and the bed starts 5.5 s later. A ride loads three scenes,
        // and each scene's FtfAmbienceController would play the drone again. After a RailTravel load the controller gets a copy of its
        // profile without the drone and with the bed starting at once (its 3 s fade-in stays); in the carriage the outdoor bed is 10 dB
        // lower (closed windows, DECISIONS R-21). Runs on sceneLoaded: after Awake / OnEnable, before the controller's Start.
        static string arrivingPath;
        public const float CarriageBedOffsetDb = -10f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Hook() { UnityEngine.SceneManagement.SceneManager.sceneLoaded += OnSceneLoaded; }

        static void OnSceneLoaded(UnityEngine.SceneManagement.Scene scene, UnityEngine.SceneManagement.LoadSceneMode mode)
        {
            if (string.IsNullOrEmpty(arrivingPath)) return;
            bool mine = scene.path == arrivingPath;
            arrivingPath = null;                                              // one load only, whatever it was (review R2 #4)
            if (!mine) return;
            bool carriage = GameScenes.IsTrain(GameScenes.KeyOf(scene.path));
            foreach (var root in scene.GetRootGameObjects())
                foreach (var c in root.GetComponentsInChildren<FtfAmbienceController>(true))
                {
                    if (c == null || c.profile == null) continue;
                    var p = Object.Instantiate(c.profile);
                    p.name = c.profile.name + " (after travel)";
                    p.drone = null;
                    p.bedStartDelay = 0f;
                    if (carriage) p.bedLoudDb += CarriageBedOffsetDb;
                    c.profile = p;
                }
        }

        /// <summary>The town time of the scene the player is in (evening | night | day).</summary>
        public static string CurrentTime { get { var r = GameRoot.I; return GameScenes.TimeOf(r != null ? r.sceneKey : "evening"); } }
    }
}
