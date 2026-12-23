// SceneAmbience.cs  -  what the ambience controller of a freshly loaded game scene may play (DECISIONS R-21, FR-417).
//   night drone   S§4.2: once, at the start of the night. The profile of the night plays it in every Start of its controller, so Continue,
//                 the death card and every trip brought the 82 s back. Now it belongs to the first arrival in a night scene (town or station,
//                 not the carriage) of each game night; the save remembers the night (SaveData.droneNight). Every other load gets a copy of
//                 the profile without the drone and with the bed starting at once (its 3 s fade-in stays).
//   carriage      the outdoor bed is 10 dB lower behind closed windows (R-21).
// Runs on sceneLoaded: after Awake / OnEnable, before the controller's Start. The state of the player who arrives is still under way then:
// in GameSession (trips) or in the menu's transition (Continue, Load), else it is the live one.
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game
{
    public static class SceneAmbience
    {
        public const float CarriageBedOffsetDb = -10f;

        /// <summary>Save (savedUtc) and night the drone played for last: loading the same file again (made before the night was heard) stays quiet.</summary>
        static string lastSave = "";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Hook() { lastSave = ""; SceneManager.sceneLoaded += OnSceneLoaded; }

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            string key = GameScenes.KeyOf(scene.path);
            if (key == null) return;
            var menu = MenuController.Pending;
            var d = GameSession.Pending ?? (menu != null && menu.load != null ? menu.load : GameState.Data);
            bool drone = TakeDrone(d, key);
            foreach (var root in scene.GetRootGameObjects())
                foreach (var c in root.GetComponentsInChildren<FtfAmbienceController>(true))
                    if (c != null) c.profile = ProfileFor(c.profile, key, drone);
        }

        /// <summary>True when the opening drone may play in this scene for this player; the night then counts as heard.</summary>
        public static bool TakeDrone(SaveData d, string sceneKey)
        {
            if (d == null || GameScenes.TimeOf(sceneKey) != "night" || GameScenes.IsTrain(sceneKey) || d.droneNight == d.NightNow) return false;
            d.droneNight = d.NightNow;
            string save = d.savedUtc + "/" + d.droneNight; bool again = !string.IsNullOrEmpty(d.savedUtc) && save == lastSave;
            lastSave = save;
            return !again;
        }

        /// <summary>The scene's own profile, or a copy of it as this scene needs it.</summary>
        public static FtfAmbienceProfile ProfileFor(FtfAmbienceProfile profile, string sceneKey, bool drone)
        {
            bool carriage = GameScenes.IsTrain(sceneKey);
            if (profile == null || (!carriage && (drone || profile.drone == null))) return profile;
            var p = Object.Instantiate(profile);
            p.name = profile.name + (carriage ? " (carriage)" : " (no drone)");
            p.drone = null; p.bedStartDelay = 0f;
            if (carriage) p.bedLoudDb += CarriageBedOffsetDb;
            return p;
        }
    }
}
