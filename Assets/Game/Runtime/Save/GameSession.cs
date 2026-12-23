// GameSession.cs  -  the one object that survives scene loads (Phase C, PLAN C4): carries a SaveData from the scene that asked for a
// load to the scene that was loaded (DontDestroyOnLoad), runs the async load and holds the screen black meanwhile (its own
// FtfScreenFade: IMGUI, on top of everything and not part of the camera picture). The SaveSystem of the new scene takes the pending
// save in its Start and applies it, then the session fades in. The menu system can read HasPending in its boot code to skip the
// main menu when a load is under way, and Loading / Loaded to show its loading card.
using System;
using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class GameSession : MonoBehaviour
    {
        static GameSession instance;
        static SaveData pending;

        /// <summary>A save is waiting for its scene (true from the load request until the new scene's SaveSystem applied it).</summary>
        public static bool HasPending { get { return pending != null; } }
        /// <summary>That save, only to look at (the café in the night town needs its clock before the first frame, FR-262); null = none.</summary>
        public static SaveData Pending { get { return pending; } }
        public static bool IsLoading { get; private set; }
        /// <summary>How black this object's own fade is now, 0..1 (WorldSound).</summary>
        public static float Black { get { return instance != null && instance.fade != null ? instance.fade.Alpha : 0f; } }
        /// <summary>(scene path) when an async load starts.</summary>
        public static event Action<string> Loading;
        /// <summary>(the applied save) after the new scene's SaveSystem restored it.</summary>
        public static event Action<SaveData> Loaded;

        public float fadeOutSeconds = 0.6f, fadeInSeconds = 1f;
        FtfScreenFade fade;
        bool applied;

        public static GameSession Instance
        {
            get
            {
                if (instance == null)
                {
                    var go = new GameObject("GameSession");
                    DontDestroyOnLoad(go);
                    instance = go.AddComponent<GameSession>();
                    instance.fade = go.AddComponent<FtfScreenFade>();
                }
                return instance;
            }
        }

        void OnDestroy() { if (instance == this) instance = null; }

        /// <summary>Takes the pending save (once). Called by SaveSystem.Start of the newly loaded scene.</summary>
        public static SaveData TakePending()
        {
            var d = pending; pending = null;
            return d;
        }

        public static void NotifyApplied(SaveData d)
        {
            if (instance != null) instance.applied = true;
            var h = Loaded; if (h != null) h(d);
        }

        /// <summary>Loads `scenePath` (must be in the build settings) and applies `data` there. When that cannot start, the game goes back to
        /// `back` in the old scene (01-15).</summary>
        public void LoadAndApply(string scenePath, SaveData data, GameMode back = GameMode.Playing)
        {
            if (IsLoading) { Debug.LogWarning("GameSession: a load is already running"); return; }
            pending = data; applied = false;
            StartCoroutine(Run(scenePath, back));
        }

        IEnumerator Run(string scenePath, GameMode back)
        {
            IsLoading = true;
            var h = Loading; if (h != null) h(scenePath);
            for (float t = 0f; t < fadeOutSeconds; t += Time.unscaledDeltaTime) { fade.Alpha = t / fadeOutSeconds; yield return null; }
            fade.Alpha = 1f;
            AsyncOperation op = null;
            int index = SceneUtility.GetBuildIndexByScenePath(scenePath);
            if (index >= 0) { SceneLoadLog.Begin(); op = SceneManager.LoadSceneAsync(index, LoadSceneMode.Single); }
            if (op == null)
            {
                Debug.LogError("GameSession: scene not in the build settings: " + scenePath);
                pending = null; IsLoading = false; fade.Alpha = 0f;
                var r = GameRoot.I;
                if (r != null && (r.Mode == GameMode.Loading || r.Mode == GameMode.Scripted)) r.SetMode(back == GameMode.Loading || back == GameMode.Boot ? GameMode.Playing : back);
                yield break;
            }
            while (!op.isDone) yield return null;
            for (int i = 0; i < 120 && !applied; i++) yield return null;    // the new SaveSystem applies it in Start
            if (!applied) { Debug.LogWarning("GameSession: the loaded scene has no SaveSystem; save not applied"); pending = null; }
            IsLoading = false;
            for (float t = 0f; t < fadeInSeconds; t += Mathf.Min(Time.unscaledDeltaTime, 0.1f)) { fade.Alpha = 1f - t / fadeInSeconds; yield return null; }
            fade.Alpha = 0f;
        }
    }
}
