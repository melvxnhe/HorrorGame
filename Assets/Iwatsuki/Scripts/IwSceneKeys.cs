// IwSceneKeys.cs  -  debug scene switching of the world player (DECISIONS W32, W33). Visual debug tooling only (CLAUDE.md: triggers are
// debug keys, not game systems); story-neutral.
//   Key N cycles Evening -> Night -> Day -> Evening (not in the game: Suppressed). IwDevConsole's `time` command calls Load(). The player keeps its place: position,
//   facing, fly mode and speed carry over to the new scene, so the same view can be compared at another time of day.
// The dev console is added only in the Editor, development builds and builds with the define GAME_DEV (Phase C review C1-A #2).
// Created at start-up by RuntimeInitializeOnLoadMethod, so the generated scenes need no hand edit (scenes are builder output). Does nothing
// unless the world scenes are in the build list (Look Lab players do not pack them, so it never appears there).
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace Iwatsuki
{
    public sealed class IwSceneKeys : MonoBehaviour
    {
        public static readonly string[] Times = { "evening", "night", "day" };
        public static string ScenePath(string time) { return "Assets/Iwatsuki/Scenes/Iwatsuki_" + char.ToUpperInvariant(time[0]) + time.Substring(1) + ".unity"; }

        struct Carry { public bool has; public Vector3 pos; public float yaw, pitch, speed; public bool fly; }
        static Carry carry;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (SceneUtility.GetBuildIndexByScenePath(ScenePath("evening")) < 0) return;
            var go = new GameObject("IwDebugTools");
            DontDestroyOnLoad(go);
            go.AddComponent<IwSceneKeys>();
#if GAME_DEV || DEVELOPMENT_BUILD || UNITY_EDITOR
            go.AddComponent<IwDevConsole>();          // the console only in development builds / GAME_DEV (Phase C review C1-A #2, PLAN 1 #4)
#endif
            SceneManager.sceneLoaded += OnLoaded;
        }

        /// <summary>"evening", "night" or "day" of the active scene; null outside the world.</summary>
        public static string CurrentTime()
        {
            string p = SceneManager.GetActiveScene().path;
            foreach (var t in Times) if (p == ScenePath(t)) return t;
            return null;
        }

        public static bool Available(string time) { return SceneUtility.GetBuildIndexByScenePath(ScenePath(time)) >= 0; }

        /// <summary>Loads the world scene of that time of day, keeping the player's place. False when it is not in this build.</summary>
        public static bool Load(string time)
        {
            if (!Available(time)) return false;
            if (Suppressed) return GameSwitch != null && GameSwitch(time);   // the game owns scene loads: only through its own save/load path (dev builds)
            var w = FindFirstObjectByType<IwWalker>();
            carry = w == null ? default(Carry) : new Carry { has = true, pos = w.transform.position, yaw = w.Yaw, pitch = w.Pitch, speed = w.speedScale, fly = w.fly };
            SceneManager.LoadScene(SceneUtility.GetBuildIndexByScenePath(ScenePath(time)), LoadSceneMode.Single);
            return true;
        }

        static void OnLoaded(Scene s, LoadSceneMode mode)
        {
            if (!carry.has) return;
            var w = FindFirstObjectByType<IwWalker>();
            if (w != null) { w.TeleportTo(carry.pos, carry.yaw, carry.pitch); w.speedScale = carry.speed; w.fly = carry.fly; }
            carry.has = false;
        }

        /// <summary>True = key N and Load() do nothing. Set by the game (Phase C, Game.GameRoot): a scene switch outside the game's save and
        /// menu flow would boot the evening scene into the main menu or move the player behind the save system (review C1-A #2).</summary>
        public static bool Suppressed;

        /// <summary>Set by the game in development builds only: switches the time of day through the game's own save/load flow (the
        /// player keeps place, state and phone). Load() calls it while Suppressed; null = no switch. Key N stays off in the game.</summary>
        public static System.Func<string, bool> GameSwitch;

        void Update()
        {
            if (Suppressed) return;
            var kb = Keyboard.current;
            if (kb == null || IwDevConsole.IsOpen || !kb.nKey.wasPressedThisFrame) return;
            string cur = CurrentTime();
            int i = cur == null ? -1 : System.Array.IndexOf(Times, cur);
            for (int k = 1; k <= Times.Length; k++)
            {
                string next = Times[(i + k + Times.Length) % Times.Length];
                if (Available(next)) { Load(next); return; }
            }
        }
    }
}
