// LookLabBuild.cs  -  command-line player builds of the Look Lab (PLAN M5).
//   LookLab.EditorTools.LookLabBuild.BuildWindows   StandaloneWindows64 -> Builds/Windows/LookLab.exe   (the human's Direct3D 11 check, D9)
//   LookLab.EditorTools.LookLabBuild.BuildLinux     StandaloneLinux64   -> Builds/Linux/LookLab.x86_64  (only to test a real player in this container)
// Order: FtfProjectSetup.Validate() (§10.2 settings) + LookLabProjectIdentity.Validate() (company/product name) -> BuildPipeline.BuildPlayer with the enabled scenes of the build settings ->
// "FTF-BUILD result=..., errors=N, warnings=N, size=..., duration=..." -> every error and the first 50 warnings from BuildReport.steps[].messages ->
// Builds/build_<target>_report.txt. Exit 0 only on BuildResult.Succeeded. Development build is OFF unless the argument -ftfDev is given.
// -ftfSkipValidate continues despite failed project-setting checks (logged). Builds/ is git-ignored.
// Needs the platform's build-support module in the Editor install (Windows: "windows-mono" module; Linux: "linux-mono").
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

namespace LookLab.EditorTools
{
    public static class LookLabBuild
    {
        public const string WindowsPath = "Builds/Windows/LookLab.exe";
        public const string LinuxPath = "Builds/Linux/LookLab.x86_64";

        [MenuItem("Tools/LookLab/Build Windows")] static void MenuWindows() { Run(BuildTarget.StandaloneWindows64, WindowsPath, "windows", false); }
        [MenuItem("Tools/LookLab/Build Linux")] static void MenuLinux() { Run(BuildTarget.StandaloneLinux64, LinuxPath, "linux", false); }

        public static void BuildWindows() { Run(BuildTarget.StandaloneWindows64, WindowsPath, "windows", true); }
        public static void BuildLinux() { Run(BuildTarget.StandaloneLinux64, LinuxPath, "linux", true); }

        static bool HasArg(string a) { return Array.IndexOf(Environment.GetCommandLineArgs(), a) >= 0; }

        static void Run(BuildTarget target, string outPath, string label, bool exit)
        {
            int code = 1;
            try { code = Build(target, outPath, label) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            if (exit) EditorApplication.Exit(code);
        }

        static bool Build(BuildTarget target, string outPath, string label)
        {
            var sw = System.Diagnostics.Stopwatch.StartNew();
            var group = BuildPipeline.GetBuildTargetGroup(target);
            if (!BuildPipeline.IsBuildTargetSupported(group, target))
            {
                Debug.LogError("FTF-BUILD result=Failed, errors=1, build support for " + target + " is not installed (unity install-modules: " +
                               (target == BuildTarget.StandaloneWindows64 ? "windows-mono" : "linux-mono") + ")");
                return false;
            }

            // 1. project settings (§10.2) must hold before a build
            var fails = LookLabProjectIdentity.ValidateAll();   // §10.2 settings + demo identity
            foreach (var f in fails) Debug.LogError("FTF-BUILD project-setup check failed: " + f);
            if (fails.Count > 0 && !HasArg("-ftfSkipValidate")) { Debug.LogError("FTF-BUILD result=Failed, errors=" + fails.Count + " (FtfProjectSetup.Validate; fix with LookLabProjectIdentity.ApplyBatch or pass -ftfSkipValidate)"); return false; }
            Debug.Log("FTF-BUILD project setup checks " + (fails.Count == 0 ? "PASS" : "skipped (-ftfSkipValidate), " + fails.Count + " failing"));

            // 2. scenes from the build settings: the Look Lab's own only (the build list also holds the Iwatsuki world scenes since phase W;
            //    Look Lab and audio-render players must not pack them)
            var scenes = EditorBuildSettings.scenes.Where(s => s.enabled && File.Exists(s.path) && s.path.StartsWith("Assets/LookLab/", StringComparison.Ordinal)).Select(s => s.path).ToArray();
            if (scenes.Length == 0) { Debug.LogError("FTF-BUILD result=Failed, errors=1, no enabled scene in the build settings (run LookLabAssembler)"); return false; }
            Debug.Log("FTF-BUILD scenes: " + string.Join(", ", scenes));

            // 3. build
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            bool dev = HasArg("-ftfDev");
            var opts = new BuildPlayerOptions
            {
                scenes = scenes, locationPathName = outPath, target = target, targetGroup = group,
                options = dev ? BuildOptions.Development : BuildOptions.None,
            };
            BuildReport report = BuildPipeline.BuildPlayer(opts);
            var sum = report.summary;

            // 4. report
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
            if (warnings.Count > 50) Debug.Log("FTF-BUILD ... " + (warnings.Count - 50) + " more warnings in the report file");

            var txt = new StringBuilder();
            txt.AppendLine(line);
            txt.AppendLine("scenes: " + string.Join(", ", scenes));
            txt.AppendLine("wall time of this method: " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
            txt.AppendLine(); txt.AppendLine("ERRORS (" + errors.Count + ")"); foreach (var e in errors) txt.AppendLine("  " + e);
            txt.AppendLine(); txt.AppendLine("WARNINGS (" + warnings.Count + "; first 50 shown in the log)"); foreach (var w in warnings) txt.AppendLine("  " + w);
            File.WriteAllText("Builds/build_" + label + "_report.txt", txt.ToString());
            return sum.result == BuildResult.Succeeded;
        }
    }
}
