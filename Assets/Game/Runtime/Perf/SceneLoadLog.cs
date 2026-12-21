// SceneLoadLog.cs  -  one log line per scene change with its duration (FR 12-10): "FTF-LOAD Iwatsuki_Night 6.4 s". The code that starts a load
// calls Begin; the line comes when the new scene has run its Awake calls. A load without Begin is logged without a time.
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game
{
    public static class SceneLoadLog
    {
        static float begin = -1f;

        /// <summary>Call right before SceneManager.LoadScene / LoadSceneAsync.</summary>
        public static void Begin() { begin = Time.realtimeSinceStartup; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            begin = 0f;                                                   // the first scene: seconds since the start of the program
            SceneManager.sceneLoaded -= OnLoaded; SceneManager.sceneLoaded += OnLoaded;
        }

        static void OnLoaded(Scene s, LoadSceneMode mode)
        {
            Debug.Log("FTF-LOAD " + s.name + (begin >= 0f ? " " + (Time.realtimeSinceStartup - begin).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " s" : ""));
            begin = -1f;
        }
    }
}
