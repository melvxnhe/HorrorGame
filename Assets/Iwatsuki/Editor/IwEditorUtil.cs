// IwEditorUtil.cs  -  small shared helpers of the Iwatsuki editor tools.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwEditorUtil
    {
        /// <summary>Creates an Assets/... folder path (all levels) through the AssetDatabase.</summary>
        public static void EnsureFolder(string path)
        {
            path = path.Replace('\\', '/').TrimEnd('/');
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            if (!AssetDatabase.IsValidFolder(parent)) EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        /// <summary>Short git commit of the working tree, "-dirty" when tracked files outside Captures/ differ from it (DECISIONS LL17, as the shell
        /// tools); "unknown" when git is not available.</summary>
        public static string GitCommit()
        {
            try
            {
                string head = Run("git", "rev-parse --short HEAD").Trim();
                string status = Run("git", "status --porcelain --untracked-files=no -- . :!Captures").Trim();
                return string.IsNullOrEmpty(head) ? "unknown" : head + (status.Length > 0 ? "-dirty" : "");
            }
            catch (System.Exception) { return "unknown"; }
        }

        static string Run(string exe, string args)
        {
            var psi = new ProcessStartInfo(exe, args) { RedirectStandardOutput = true, UseShellExecute = false, CreateNoWindow = true };
            using (var p = Process.Start(psi)) { string o = p.StandardOutput.ReadToEnd(); p.WaitForExit(10000); return o; }
        }

        /// <summary>Re-applies the scene's baked lighting data synchronously so baked reflection probes are bound before a Camera.Render in a
        /// batch call (HANDOVER trap, DECISIONS LL13; same method as LookLab's EditorLightingBind, repeated here: Iwatsuki never references LookLab).</summary>
        public static void BindLightingNow()
        {
            var lda = Lightmapping.lightingDataAsset;
            if (lda == null || !AssetDatabase.GetAssetPath(lda).StartsWith("Assets/")) return;
            Lightmapping.lightingDataAsset = null;
            Lightmapping.lightingDataAsset = lda;
            UnityEngine.Debug.Log("FTF-CAPTURE baked lighting data re-applied before rendering (DECISIONS LL13): " + AssetDatabase.GetAssetPath(lda));
        }

        /// <summary>Short hash over the text of files (path and content, in path order; line endings do not count). The scene stamps use it (FR-81, FR-134).</summary>
        public static string HashFiles(IEnumerable<string> paths)
        {
            var files = paths.Select(p => p.Replace('\\', '/')).Distinct().OrderBy(p => p, StringComparer.Ordinal);
            using (var sha = System.Security.Cryptography.SHA256.Create())
            {
                var sb = new System.Text.StringBuilder();
                foreach (var f in files)
                    sb.Append(f).Append(' ').Append(Convert.ToBase64String(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(File.ReadAllText(f).Replace("\r\n", "\n"))))).Append('\n');
                return BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(sb.ToString()))).Replace("-", "").Substring(0, 16).ToLowerInvariant();
            }
        }

        /// <summary>Scene path "Root/Child/Leaf" of a transform (checks and logs).</summary>
        public static string PathOf(Transform t)
        {
            string p = t.name; for (var q = t.parent; q != null; q = q.parent) p = q.name + "/" + p;
            return p;
        }

        public static bool NameHasAny(string name, string[] tokens)
        {
            string n = (name ?? "").ToLowerInvariant();
            foreach (var t in tokens) if (n.Contains(t)) return true;
            return false;
        }
    }
}
