// IwWorldBuild.cs  -  command-line player builds of the Iwatsuki street world (DECISIONS W32).
//   Iwatsuki.EditorTools.IwWorldBuild.BuildWindows   StandaloneWindows64 -> Builds/Windows-Iwatsuki/Iwatsuki.exe
//   Iwatsuki.EditorTools.IwWorldBuild.BuildLinux     StandaloneLinux64   -> Builds/Linux-Iwatsuki/Iwatsuki.x86_64 (to test a player here)
// Scenes: Iwatsuki_Evening (start), Iwatsuki_Night, Iwatsuki_Day (W33); key N cycles them, the dev console (^ / F1) has `time` (IwDevConsole). Same order and report as LookLabBuild:
// FtfProjectSetup.Validate() (§10.2) -> BuildPipeline.BuildPlayer -> "FTF-BUILD result=..." -> Builds/build_iwatsuki_<target>_report.txt.
// The product name is "Iwatsuki" for this build only and is restored afterwards, so ProjectSettings keep the Look Lab identity.
// -ftfDev: development build; -ftfSkipValidate: continue despite failed setting checks. Builds/ is git-ignored.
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

namespace Iwatsuki.EditorTools
{
    public static class IwWorldBuild
    {
        public const string WindowsPath = "Builds/Windows-Iwatsuki/Iwatsuki.exe";
        public const string LinuxPath = "Builds/Linux-Iwatsuki/Iwatsuki.x86_64";
        public const string ProductName = "Iwatsuki";
        static readonly string[] Scenes = { "Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity", "Assets/Iwatsuki/Scenes/Iwatsuki_Night.unity", "Assets/Iwatsuki/Scenes/Iwatsuki_Day.unity" };

        [MenuItem("Tools/Iwatsuki/Build Windows")] static void MenuWindows() { Run(BuildTarget.StandaloneWindows64, WindowsPath, "windows", false); }
        [MenuItem("Tools/Iwatsuki/Build Linux")] static void MenuLinux() { Run(BuildTarget.StandaloneLinux64, LinuxPath, "linux", false); }

        public static void BuildWindows() { Run(BuildTarget.StandaloneWindows64, WindowsPath, "windows", true); }
        public static void BuildLinux() { Run(BuildTarget.StandaloneLinux64, LinuxPath, "linux", true); }

        static bool HasArg(string a) { return Array.IndexOf(Environment.GetCommandLineArgs(), a) >= 0; }

        static void Run(BuildTarget target, string outPath, string label, bool exit)
        {
            int code = 1;
            string oldProduct = PlayerSettings.productName;
            try { PlayerSettings.productName = ProductName; code = Build(target, outPath, label) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            finally { PlayerSettings.productName = oldProduct; AssetDatabase.SaveAssets(); }
            if (exit) EditorApplication.Exit(code);
        }

        static bool Build(BuildTarget target, string outPath, string label)
        {
            var sw = System.Diagnostics.Stopwatch.StartNew();
            var group = BuildPipeline.GetBuildTargetGroup(target);
            if (!BuildPipeline.IsBuildTargetSupported(group, target))
            {
                Debug.LogError("FTF-BUILD result=Failed, errors=1, build support for " + target + " is not installed");
                return false;
            }

            var fails = FtfProjectSetup.Validate();   // §10.2 settings
            foreach (var f in fails) Debug.LogError("FTF-BUILD project-setup check failed: " + f);
            if (fails.Count > 0 && !HasArg("-ftfSkipValidate")) { Debug.LogError("FTF-BUILD result=Failed, errors=" + fails.Count + " (FtfProjectSetup.Validate)"); return false; }

            var missing = Scenes.Where(s => !File.Exists(s)).ToArray();
            if (missing.Length > 0) { Debug.LogError("FTF-BUILD result=Failed, errors=" + missing.Length + ", missing scene(s): " + string.Join(", ", missing) + " (run IwWorldBuilder)"); return false; }
            Debug.Log("FTF-BUILD scenes: " + string.Join(", ", Scenes));

            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            bool dev = HasArg("-ftfDev");
            var opts = new BuildPlayerOptions
            {
                scenes = Scenes, locationPathName = outPath, target = target, targetGroup = group,
                options = dev ? BuildOptions.Development : BuildOptions.None,
            };
            BuildReport report = BuildPipeline.BuildPlayer(opts);
            var sum = report.summary;

            var errors = new List<string>(); var warnings = new List<string>();
            foreach (var step in report.steps)
                foreach (var m in step.messages)
                {
                    if (m.type == LogType.Error || m.type == LogType.Exception || m.type == LogType.Assert) errors.Add(m.content);
                    else if (m.type == LogType.Warning) warnings.Add(m.content);
                }
            string size = (sum.totalSize / (1024.0 * 1024.0)).ToString("F1", CultureInfo.InvariantCulture) + " MB";
            string dur = sum.totalTime.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s";
            string line = "FTF-BUILD result=" + sum.result + ", errors=" + sum.totalErrors + ", warnings=" + sum.totalWarnings + ", size=" + size + ", duration=" + dur +
                          ", target=" + target + ", dev=" + dev + ", output=" + sum.outputPath;
            Debug.Log(line);
            foreach (var e in errors) Debug.LogError("FTF-BUILD error: " + e);
            foreach (var w in warnings.Take(50)) Debug.LogWarning("FTF-BUILD warning: " + w);

            var txt = new StringBuilder();
            txt.AppendLine(line);
            txt.AppendLine("scenes: " + string.Join(", ", Scenes));
            txt.AppendLine("wall time of this method: " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
            txt.AppendLine(); txt.AppendLine("ERRORS (" + errors.Count + ")"); foreach (var e in errors) txt.AppendLine("  " + e);
            txt.AppendLine(); txt.AppendLine("WARNINGS (" + warnings.Count + ")"); foreach (var w in warnings) txt.AppendLine("  " + w);
            Directory.CreateDirectory("Builds");
            File.WriteAllText("Builds/build_iwatsuki_" + label + "_report.txt", txt.ToString());
            return sum.result == BuildResult.Succeeded;
        }
    }
}
