// IwSceneKeys.cs  -  debug key N: switch between Iwatsuki_Evening and Iwatsuki_Night (DECISIONS W32).
// Visual-only debug key in the spirit of the Look Lab (CLAUDE.md: triggers are debug keys, not game systems); story-neutral.
// Created at start-up by RuntimeInitializeOnLoadMethod, so the generated scenes need no hand edit (W-rule: scenes are builder output).
// Does nothing unless both world scenes are in the build list (Look Lab players do not pack them, so it never appears there).
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace Iwatsuki
{
    public sealed class IwSceneKeys : MonoBehaviour
    {
        public const string EveningPath = "Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity";
        public const string NightPath = "Assets/Iwatsuki/Scenes/Iwatsuki_Night.unity";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (SceneUtility.GetBuildIndexByScenePath(EveningPath) < 0 || SceneUtility.GetBuildIndexByScenePath(NightPath) < 0) return;
            var go = new GameObject("IwSceneKeys");
            DontDestroyOnLoad(go);
            go.AddComponent<IwSceneKeys>();
        }

        void Update()
        {
            var kb = Keyboard.current;
            if (kb == null || !kb.nKey.wasPressedThisFrame) return;
            string next = SceneManager.GetActiveScene().path == NightPath ? EveningPath : NightPath;
            SceneManager.LoadScene(SceneUtility.GetBuildIndexByScenePath(next), LoadSceneMode.Single);
        }
    }
}
