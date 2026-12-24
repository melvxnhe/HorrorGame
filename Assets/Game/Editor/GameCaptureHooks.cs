// Phase C (review C2-B M1): world captures run in edit mode, where Awake never runs, so the café light switches would show
// their lights on even when the scene starts with them off (night). This hook applies each switch's saved start state first.
// -cafeState open: the night scene with the café open and lit, as from 19:20 to 22:00 (package CN); without it, closed as from 22:00.
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    [InitializeOnLoad]
    static class GameCaptureHooks
    {
        static GameCaptureHooks()
        {
            IwWorldCapture.BeforeCapture -= Apply;
            IwWorldCapture.BeforeCapture += Apply;
        }

        static void Apply(IwTimeSet ts)
        {
            int n = 0;
            foreach (var sw in Object.FindObjectsByType<LightSwitch>(FindObjectsInactive.Include, FindObjectsSortMode.None)) { sw.ApplyNow(); n++; }
            Debug.Log("FTF-CAPTURE game start state: " + n + " light switches applied");
            var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-cafeState");
            CafeHours cafe = null;
            if (ts.night && i >= 0 && i + 1 < a.Length)
            {
                cafe = GameAssembler.ShowCafe(a[i + 1] == "open");
                Debug.Log("FTF-CAPTURE café " + (cafe == null ? "has no hours in this scene" : cafe.IsOpen ? "open" : "closed"));
            }
            string key = GameAssembler.KeyOf(UnityEngine.SceneManagement.SceneManager.GetActiveScene().path); bool open = cafe != null && cafe.IsOpen;
            Debug.Log("FTF-CAPTURE café clocks: " + GameAssembler.ShowCafeClocks(key, open) + " at " + System.TimeSpan.FromMinutes(GameAssembler.CafeClockTime(key, open)).ToString(@"hh\:mm"));      // C5D-6
        }
    }
}
