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
            FillProbeVolumes();
        }

        delegate void LoopStep();

        /// <summary>Fills the light probe volumes (weeds, shrubs, the wood on the mound) as the running game does. The engine fills them in a step of its player loop
        /// that a batch call never reaches: until 2026-12-23 every picture showed each cell of plants in one light, that of the middle of the cell (black tufts on lit
        /// ground, shrubs that glow evenly), and nobody saw what the game shows (FR-554). Again after the probes or a volume have changed. Returns how many are filled.</summary>
        public static int FillProbeVolumes()
        {
            var all = UnityEngine.Object.FindObjectsByType<LightProbeProxyVolume>(FindObjectsSortMode.None).Where(v => v.isActiveAndEnabled).ToArray();
            if (all.Length == 0) return 0;
            foreach (var v in all) v.Update();
            var step = UnityEngine.LowLevel.PlayerLoop.GetDefaultPlayerLoop().subSystemList.SelectMany(s => s.subSystemList ?? new UnityEngine.LowLevel.PlayerLoopSystem[0])
                .FirstOrDefault(s => s.type == typeof(UnityEngine.PlayerLoop.PostLateUpdate.UpdateLightProbeProxyVolumes));
            var f = step.updateFunction == IntPtr.Zero ? IntPtr.Zero : System.Runtime.InteropServices.Marshal.ReadIntPtr(step.updateFunction);
            if (f != IntPtr.Zero) System.Runtime.InteropServices.Marshal.GetDelegateForFunctionPointer<LoopStep>(f)();
            int filled = all.Count(v => v.boundsGlobal.size.sqrMagnitude > 0f);
            if (filled < all.Length) UnityEngine.Debug.LogError("FTF-CAPTURE light probe volumes: " + filled + " of " + all.Length + " filled, plants in the pictures have a wrong light");
            else UnityEngine.Debug.Log("FTF-CAPTURE light probe volumes: " + filled + " filled");
            return filled;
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

        /// <summary>Writes a mesh over an old asset (same GUID). Not EditorUtility.CopySerialized: the graphics card then keeps the old index buffer for the
        /// rest of the Editor run, and pictures and reflection probes of that run show wrong triangles (FR-227, FR-251). Every UV set keeps its size:
        /// the contact shadows hold four numbers per vertex in the second one.</summary>
        public static void CopyMesh(Mesh from, Mesh to)
        {
            to.Clear(false); to.name = from.name; to.indexFormat = from.indexFormat;
            to.vertices = from.vertices; to.normals = from.normals; to.tangents = from.tangents; to.colors32 = from.colors32;
            for (int ch = 0; ch < 8; ch++)
            {
                var attr = UnityEngine.Rendering.VertexAttribute.TexCoord0 + ch;
                if (!from.HasVertexAttribute(attr)) continue;
                int dim = from.GetVertexAttributeDimension(attr);
                if (dim <= 2) { var l = new List<Vector2>(); from.GetUVs(ch, l); to.SetUVs(ch, l); }
                else if (dim == 3) { var l = new List<Vector3>(); from.GetUVs(ch, l); to.SetUVs(ch, l); }
                else { var l = new List<Vector4>(); from.GetUVs(ch, l); to.SetUVs(ch, l); }
            }
            to.subMeshCount = from.subMeshCount;
            for (int i = 0; i < from.subMeshCount; i++) to.SetIndices(from.GetIndices(i), from.GetTopology(i), i, false);
            to.bounds = from.bounds; to.UploadMeshData(false);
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
