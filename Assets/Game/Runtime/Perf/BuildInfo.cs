// BuildInfo.cs  -  which build is running (FR 15-6): GameBuild writes version, commit, date and kind to StreamingAssets/build.json of the
// player folder; the menu and the save header show Label, the player log has one line. In the Editor there is no such file.
using System;
using System.IO;
using UnityEngine;

namespace Game
{
    public static class BuildInfo
    {
        public const string FileName = "build.json";

        [Serializable]
        public sealed class Data { public string version = "", commit = "", date = "", kind = ""; }

        static Data data;
        static string label;

        public static Data Current
        {
            get
            {
                if (data != null) return data;
                data = new Data { version = Application.version, kind = Application.isEditor ? "editor" : "" };
                try
                {
                    string path = Path.Combine(Application.streamingAssetsPath, FileName);
                    if (!Application.isEditor && File.Exists(path)) JsonUtility.FromJsonOverwrite(File.ReadAllText(path), data);
                }
                catch (Exception e) { Debug.LogWarning("BuildInfo: " + FileName + " not readable: " + e.Message); }
                return data;
            }
        }

        /// <summary>"v0.2.0 (a1b2c3d)"; without a commit (Editor, an unpacked player without the file) only "v0.2.0".</summary>
        public static string Label
        {
            get
            {
                if (label == null) label = "v" + Current.version + (string.IsNullOrEmpty(Current.commit) ? "" : " (" + Current.commit + ")");
                return label;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Log()
        {
            if (!Application.isEditor) Debug.Log("FTF-BUILDINFO " + Label + " " + Current.kind + " " + Current.date);
        }
    }
}
