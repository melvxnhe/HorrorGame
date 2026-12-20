// GameBuild.cs  -  command-line builds of the game (Phase C, PLAN 1 #2): the three Iwatsuki scenes with GameRuntime, the evening scene
// first (it hosts the main menu). Same report style as IwWorldBuild / LookLabBuild: "FTF-BUILD result=..." and
// Builds/build_game_<target>_report.txt. Product name "Iwatsuki" for the build only (restored afterwards).
//   Game.EditorTools.GameBuild.BuildWindows   -> Builds/Windows-Game/Iwatsuki.exe
//   Game.EditorTools.GameBuild.BuildLinux     -> Builds/Linux-Game/Iwatsuki.x86_64
//   Game.EditorTools.GameBuild.SetBuildSettingsBatch   (puts the three world scenes first in EditorBuildSettings, keeps the others)
// -ftfDev: development build with the scripting define GAME_DEV (the world's dev console exists only then; a release build has none). Run GameAssembler.AssembleAllBatch (and the bakes) first.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Game.EditorTools
{
    public static class GameBuild
    {
        public const string WindowsPath = "Builds/Windows-Game/Iwatsuki.exe";
        public const string LinuxPath = "Builds/Linux-Game/Iwatsuki.x86_64";
        /// <summary>Evening (menu) first, night, day, then the rail scenes (train ride).</summary>
        public static readonly string[] Scenes = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Concat(GameAssembler.ScenePaths, GameAssembler.RailScenePaths));

        [MenuItem("Tools/Game/Build Windows")] static void MenuWindows() { Run(BuildTarget.StandaloneWindows64, WindowsPath, false); }
        public static void BuildWindows() { Run(BuildTarget.StandaloneWindows64, WindowsPath, true); }
        public static void BuildLinux() { Run(BuildTarget.StandaloneLinux64, LinuxPath, true); }
        public static void SetBuildSettingsBatch() { SetBuildSettings(); EditorApplication.Exit(0); }

        static bool HasArg(string a) { return Array.IndexOf(Environment.GetCommandLineArgs(), a) >= 0; }

        /// <summary>World scenes first (evening = index 0), every other enabled scene kept after them.</summary>
        public static void SetBuildSettings()
        {
            var list = new List<EditorBuildSettingsScene>();
            foreach (var s in Scenes) if (File.Exists(s)) list.Add(new EditorBuildSettingsScene(s, true));
            foreach (var s in EditorBuildSettings.scenes) if (!Scenes.Contains(s.path)) list.Add(s);
            EditorBuildSettings.scenes = list.ToArray();
            Debug.Log("FTF-BUILD build settings: " + string.Join(", ", list.Select(x => x.path)));
        }

        static void Run(BuildTarget target, string outPath, bool exit)
        {
            int code = 1;
            string oldProduct = PlayerSettings.productName;
            try { PlayerSettings.productName = "Iwatsuki"; code = Build(target, outPath) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            finally { PlayerSettings.productName = oldProduct; AssetDatabase.SaveAssets(); }
            if (exit) EditorApplication.Exit(code);
        }

        static bool Build(BuildTarget target, string outPath)
        {
            var group = BuildPipeline.GetBuildTargetGroup(target);
            if (!BuildPipeline.IsBuildTargetSupported(group, target)) { Debug.LogError("FTF-BUILD result=Failed, errors=1, build support for " + target + " is not installed"); return false; }
            var fails = FtfProjectSetup.Validate();
            foreach (var f in fails) Debug.LogError("FTF-BUILD project-setup check failed: " + f);
            if (fails.Count > 0) { Debug.LogError("FTF-BUILD result=Failed, errors=" + fails.Count + " (FtfProjectSetup.Validate)"); return false; }
            var scenes = Scenes.Where(File.Exists).ToArray();
            if (scenes.Length == 0 || scenes[0] != Scenes[0]) { Debug.LogError("FTF-BUILD result=Failed, errors=1, the evening scene is missing"); return false; }
            SetBuildSettings();
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            bool dev = HasArg("-ftfDev");
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = scenes, locationPathName = outPath, target = target, targetGroup = group,
                options = dev ? BuildOptions.Development : BuildOptions.None,
                extraScriptingDefines = dev ? new[] { "GAME_DEV" } : null,      // dev console only in -ftfDev builds (PLAN 1 #4, review C1-A #2)
            });
            var sum = report.summary;
            var errors = new List<string>();
            foreach (var step in report.steps) foreach (var m in step.messages)
                if (m.type == LogType.Error || m.type == LogType.Exception || m.type == LogType.Assert) errors.Add(m.content);
            string line = "FTF-BUILD result=" + sum.result + ", errors=" + sum.totalErrors + ", warnings=" + sum.totalWarnings +
                          ", size=" + (sum.totalSize / (1024.0 * 1024.0)).ToString("F1", CultureInfo.InvariantCulture) + " MB, duration=" +
                          sum.totalTime.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s, target=" + target + ", dev=" + dev + ", output=" + sum.outputPath;
            Debug.Log(line);
            foreach (var e in errors) Debug.LogError("FTF-BUILD error: " + e);
            var txt = new StringBuilder(); txt.AppendLine(line); txt.AppendLine("scenes: " + string.Join(", ", scenes));
            foreach (var e in errors) txt.AppendLine("error: " + e);
            Directory.CreateDirectory("Builds");
            File.WriteAllText("Builds/build_game_" + (target == BuildTarget.StandaloneWindows64 ? "windows" : "linux") + "_report.txt", txt.ToString());
            return sum.result == BuildResult.Succeeded;
        }
    }
}
