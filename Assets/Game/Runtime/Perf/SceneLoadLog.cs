// SceneLoadLog.cs  -  one log line per scene change with its duration (FR 12-10): "FTF-LOAD Iwatsuki_Night 6.4 s". The code that starts a load
// calls Begin; the line comes when the new scene has run its Awake calls. A load without Begin is logged without a time.
// Every load of the game runs behind a black picture, so between the two calls Unity may use a whole frame for it (FR-425): as it comes, it puts
// objects in place for 4 ms and hands textures and meshes to the graphics card for 2 ms of each frame, meant for loads that nobody shall notice.
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game
{
    public static class SceneLoadLog
    {
        static float begin = -1f;
        static bool fast; static int slice, buffer; static ThreadPriority priority;
        /// <summary>For a measurement: loads as Unity does them by itself.</summary>
        public static bool Unhurried;

        /// <summary>Call right before SceneManager.LoadScene / LoadSceneAsync, when the picture is black.</summary>
        public static void Begin() { begin = Time.realtimeSinceStartup; if (!Application.isEditor && !Unhurried) Hurry(true); }   // in the Editor it would write into the project's quality settings

        static void Hurry(bool on)
        {
            if (on == fast) return;
            fast = on;
            if (on) { slice = QualitySettings.asyncUploadTimeSlice; buffer = QualitySettings.asyncUploadBufferSize; priority = Application.backgroundLoadingPriority; }
            QualitySettings.asyncUploadTimeSlice = on ? 16 : slice; QualitySettings.asyncUploadBufferSize = on ? 64 : buffer;
            Application.backgroundLoadingPriority = on ? ThreadPriority.High : priority;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            begin = 0f;                                                   // the first scene: seconds since the start of the program
            SceneManager.sceneLoaded -= OnLoaded; SceneManager.sceneLoaded += OnLoaded;
        }

        static void OnLoaded(Scene s, LoadSceneMode mode)
        {
            Debug.Log("FTF-LOAD " + s.name + (begin >= 0f ? " " + (Time.realtimeSinceStartup - begin).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " s" : ""));
            begin = -1f; Hurry(false);
        }
    }
}
