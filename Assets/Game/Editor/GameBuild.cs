// GameBuild.cs  -  the player builds of the game, the only ones (Phase C, PLAN 1 #2; FR-87): the three Iwatsuki scenes with GameRuntime, the
// evening scene first (it hosts the main menu), then the rail scenes. "FTF-BUILD result=..." and Builds/build_game_<target>_report.txt
// (with the ten largest assets per type). Product name "Iwatsuki" for the build only (restored afterwards; it and the company name are the
// save folder: never change them).
//   Game.EditorTools.GameBuild.BuildWindows   -> Builds/Windows-Game/Iwatsuki.exe
//   Game.EditorTools.GameBuild.BuildLinux     -> Builds/Linux-Game/Iwatsuki.x86_64
//   Game.EditorTools.GameBuild.SetBuildSettingsBatch   (puts the nine game scenes first in EditorBuildSettings, keeps the others)
// -ftfDev: development build with the scripting define GAME_DEV (the world's dev console exists only then; a release build has none).
// -ftfZip: for zip files (Tools/unity/zip_split.py): the data stays in many files instead of one of 800 MB that fits in no part (FR-758).
// Before the build: FtfProjectSetup.Validate, GameSceneChecks (all nine scenes assembled by the current code, fully baked, with occlusion data) and
// the licence files. Any FAIL = no player and exit code 1; -allowIncomplete turns the scene FAILs into warnings (development only).
// After it: <player folder>/Licences/ (CREDITS.md and every font licence) and StreamingAssets/build.json (BuildInfo).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using FtfLook.EditorTools;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.Build;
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

        /// <summary>Shipped next to the executable: the credits and the licence text of every font in the game (OFL 1.1 asks for it).</summary>
        static readonly string[][] Licences =
        {
            new[] { "CREDITS.md", "CREDITS.md" },
            new[] { "Assets/FtfLook/UI/Fonts/Inter/OFL.txt", "Inter-OFL.txt" },
            new[] { "Assets/FtfLook/UI/Fonts/VT323/OFL.txt", "VT323-OFL.txt" },
            new[] { "Assets/FtfLook/UI/Fonts/LibreBaskerville/OFL.txt", "LibreBaskerville-OFL.txt" },
            new[] { "Assets/Game/Fonts/BIZUDPGothic-OFL.txt", "BIZUDPGothic-OFL.txt" },
            new[] { "Assets/TextMesh Pro/Fonts/LiberationSans - OFL.txt", "LiberationSans-OFL.txt" },
            new[] { "Tools/world/textures/fonts/KleeOne-OFL.txt", "KleeOne-OFL.txt" },
            new[] { "Assets/Game/UI/Fonts/OFL.txt", "NotoSansCJK-OFL.txt" },
        };
        public const string LicenceDir = "Licences", IconPath = "Assets/Game/UI/AppIcon.png";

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

        static string commit;

        static void Run(BuildTarget target, string outPath, bool exit)
        {
            int code = 1;
            string oldProduct = PlayerSettings.productName;
            commit = Iwatsuki.EditorTools.IwEditorUtil.GitCommit();                 // before the build touches ProjectSettings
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
            var problems = LicenceProblems();
            foreach (var p in problems) Debug.LogError("FTF-BUILD licence file: " + p);
            if (problems.Count > 0) { Debug.LogError("FTF-BUILD result=Failed, errors=" + problems.Count + " (licence files)"); return false; }
            var stale = GameSceneChecks.Run(Scenes);
            if (stale.Count > 0 && !HasArg("-allowIncomplete")) { Debug.LogError("FTF-BUILD result=Failed, errors=" + stale.Count + " (GameSceneChecks, see above; -allowIncomplete builds anyway)"); return false; }
            var scenes = Scenes.Where(File.Exists).ToArray();
            if (scenes.Length == 0 || scenes[0] != Scenes[0]) { Debug.LogError("FTF-BUILD result=Failed, errors=1, the evening scene is missing"); return false; }
            SetBuildSettings();
            EnsureIcon();
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            bool dev = HasArg("-ftfDev"); string kind = target + (dev ? "-dev" : "");
            var casters = IwShadowMerge.Prepare(); bool clean = IwShadowMerge.Changed(kind, casters);           // one set of shadow casters for the three town scenes (FR-420)
            if (clean) Debug.Log("FTF-BUILD without the cache of the last build: other shadow casters or trimmed meshes, or no finished build of this kind yet (FR-421)");
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = scenes, locationPathName = outPath, target = target, targetGroup = group,
                options = (dev ? BuildOptions.Development : 0) | (HasArg("-ftfZip") ? 0 : dev ? BuildOptions.CompressWithLz4 : BuildOptions.CompressWithLz4HC) | (clean ? BuildOptions.CleanBuildCache : 0),      // LZ4: smaller, and faster to load from a hard disk
                extraScriptingDefines = dev ? new[] { "GAME_DEV" } : null,      // dev console only in -ftfDev builds (PLAN 1 #4, review C1-A #2)
            });
            var sum = report.summary;
            foreach (var s in IwShadowMerge.Built(kind, casters, sum.result == BuildResult.Succeeded)) Debug.LogWarning("FTF-BUILD WARN " + s + ": the player has other shadow casters or meshes than those prepared for it");
            var errors = new List<string>();
            foreach (var step in report.steps) foreach (var m in step.messages)
                if (m.type == LogType.Error || m.type == LogType.Exception || m.type == LogType.Assert) errors.Add(m.content);
            string line = "FTF-BUILD result=" + sum.result + ", errors=" + sum.totalErrors + ", warnings=" + sum.totalWarnings +
                          ", size=" + (sum.totalSize / (1024.0 * 1024.0)).ToString("F1", CultureInfo.InvariantCulture) + " MB, duration=" +
                          sum.totalTime.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s, target=" + target + ", dev=" + dev + ", output=" + sum.outputPath;
            Debug.Log(line);
            foreach (var e in errors) Debug.LogError("FTF-BUILD error: " + e);
            var txt = new StringBuilder(); txt.AppendLine(line); txt.AppendLine("scenes: " + string.Join(", ", scenes));
            foreach (var s in stale) txt.AppendLine("incomplete: " + s);
            foreach (var e in errors) txt.AppendLine("error: " + e);
            if (sum.result == BuildResult.Succeeded) { AddFilesNextToPlayer(outPath, dev, stale.Count > 0); LargestAssets(report, txt); LargestFiles(report, txt); }
            Directory.CreateDirectory("Builds");
            File.WriteAllText("Builds/build_game_" + (target == BuildTarget.StandaloneWindows64 ? "windows" : "linux") + "_report.txt", txt.ToString());
            return sum.result == BuildResult.Succeeded;
        }

        // ------------------------------------------------------------------ files next to the player (FR 14-1, 15-6)

        static List<string> LicenceProblems()
        {
            var bad = new List<string>();
            foreach (var l in Licences)
            {
                if (!File.Exists(l[0])) { bad.Add(l[0] + " missing"); continue; }
                // the OFL has to be shipped as its full text, a note about it is not enough
                if (l[1].EndsWith("OFL.txt", StringComparison.Ordinal))
                {
                    string t = File.ReadAllText(l[0]);
                    if (t.IndexOf("SIL OPEN FONT LICENSE", StringComparison.OrdinalIgnoreCase) < 0 || t.IndexOf("PERMISSION & CONDITIONS", StringComparison.OrdinalIgnoreCase) < 0) bad.Add(l[0] + " is not the full licence text");
                }
            }
            return bad;
        }

        static void AddFilesNextToPlayer(string outPath, bool dev, bool incomplete)
        {
            string dir = Path.GetDirectoryName(outPath), lic = dir + "/" + LicenceDir;
            if (Directory.Exists(lic)) Directory.Delete(lic, true);
            Directory.CreateDirectory(lic);
            foreach (var l in Licences) File.Copy(l[0], lic + "/" + l[1], true);
            string data = dir + "/" + Path.GetFileNameWithoutExtension(outPath) + "_Data/StreamingAssets";
            Directory.CreateDirectory(data);
            var info = new BuildInfo.Data
            {
                version = PlayerSettings.bundleVersion, commit = commit,
                date = DateTime.UtcNow.ToString("yyyy-MM-dd HH:mm 'UTC'", CultureInfo.InvariantCulture), kind = (dev ? "dev" : "release") + (incomplete ? " INCOMPLETE" : ""),
            };
            File.WriteAllText(data + "/" + BuildInfo.FileName, JsonUtility.ToJson(info, true) + "\n");
            Debug.Log("FTF-BUILD next to the player: " + LicenceDir + "/ with " + Licences.Length + " files, " + BuildInfo.FileName + " v" + info.version + " " + info.commit + " " + info.kind);
        }

        /// <summary>The ten largest assets of every type, so a build that grew shows what grew.</summary>
        static void LargestAssets(BuildReport report, StringBuilder txt)
        {
            var assets = report.packedAssets.SelectMany(p => p.contents).GroupBy(a => a.sourceAssetPath + "|" + a.type.Name)
                .Select(g => new { g.First().type, path = g.First().sourceAssetPath, size = g.Sum(a => (long)a.packedSize) });
            foreach (var t in assets.GroupBy(a => a.type).OrderByDescending(g => g.Sum(a => a.size)))
            {
                txt.AppendLine(t.Key.Name + ": " + Mb(t.Sum(a => a.size)) + " MB in " + t.Count() + " assets");
                foreach (var a in t.OrderByDescending(a => a.size).Take(10)) txt.AppendLine("  " + Mb(a.size) + " MB  " + (string.IsNullOrEmpty(a.path) ? "(built in)" : a.path));
            }
        }
        /// <summary>The largest files of the player: what stands in a scene itself (static batches, casters) is in no list of assets.</summary>
        static void LargestFiles(BuildReport report, StringBuilder txt)
        {
            txt.AppendLine("Files before compression:");
            foreach (var f in report.packedAssets.Select(p => new { path = p.shortPath, size = p.contents.Sum(c => (long)c.packedSize) }).OrderByDescending(f => f.size).Take(12)) txt.AppendLine("  " + Mb(f.size) + " MB  " + f.path);
        }
        static string Mb(long bytes) { return (bytes / (1024.0 * 1024.0)).ToString("F2", CultureInfo.InvariantCulture); }

        /// <summary>The game's own icon (Tools/unity/make_icon.py); ProjectSettings names it already, this only repairs a lost link.</summary>
        static void EnsureIcon()
        {
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(IconPath);
            if (tex == null) { Debug.LogWarning("FTF-CHECK WARN build: icon missing: " + IconPath); return; }
            if (PlayerSettings.GetIcons(NamedBuildTarget.Unknown, IconKind.Any).Any(i => i != null)) return;
            PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new[] { tex }, IconKind.Any);
        }
    }
}
