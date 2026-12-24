// IwWorldSecondLight.cs  -  a scene that is baked twice (package CN, FR-263): the café is open in the first hours of the night town and closed later.
// BakeOpenScene (every bake of a town scene: Bake*Batch, RelightBatch, also with -iwBakeQuick) asks SecondLight whether the scene has a second
// state. If so, that state is baked first and its pages, light probes and reflection pictures are copied to <scene>_<state>/ (IwLightState); then the
// scene's own state is baked as always and stays in LightingData.asset. The same objects take part in both bakes, what one state lacks is moved
// deep under the ground for its bake, so every renderer has the same place on the same page in both. That is compared renderer by renderer: a
// difference is a FAIL, a build writes those places into the vertices (static batching) and could show one of the two only.
// A page of the second state that shows nothing of it (the same as the scene's own but for the grain of the bake) is not stored: the asset points
// to the scene's file. Costs: the bake takes twice as long; files: see Design/FullReview/packages/CN_result.md.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>The second state of a scene, given by the assembly that knows what it is (GameAssembler.CafeSecondLight).</summary>
        public sealed class SecondState
        {
            public string name;                          // "Open": the assets lie in <scene>_Open/
            public string source = "";                   // what its lamps are made from (hash), for "re-bake" warnings
            public Action<bool> enter;                   // true: the scene shows the second state, false: its own; what the other one has more lies deep under the ground
            public Action leave;                         // everything as the scene is saved (its own state)
            public ReflectionProbe[] probes = new ReflectionProbe[0];      // whose pictures differ
            public Action<IwLightState> made;            // the finished asset, before the scene is saved
        }

        /// <summary>Set by the game: the second state of the open scene, or null.</summary>
        public static Func<IwTimeSet, Scene, SecondState> SecondLight;

        /// <summary>How far under the ground a thing lies while the state without it is baked.</summary>
        public const float SecondLightDepth = 500f;

        public static string SecondLightDir(string sceneName, string state) { return IwWorldConfig.SceneDir + "/" + sceneName + "_" + state; }
        public static string SecondLightPath(string sceneName, string state) { return SecondLightDir(sceneName, state) + "/" + sceneName + "_" + state + ".asset"; }

        /// <summary>What a bake says about places: renderer -> page and rectangle, page -> size, mixed lamp -> shadowmask channel.</summary>
        public sealed class LightLayout
        {
            public readonly SortedDictionary<string, string> places = new SortedDictionary<string, string>(StringComparer.Ordinal);
            public int renderers, pages;

            public List<string> Differences(LightLayout other)
            {
                var l = new List<string>(); string v;
                foreach (var kv in places) if (!other.places.TryGetValue(kv.Key, out v)) l.Add(kv.Key + ": only in one"); else if (v != kv.Value) l.Add(kv.Key + ": " + kv.Value + " / " + v);
                foreach (var k in other.places.Keys) if (!places.ContainsKey(k)) l.Add(k + ": only in one");
                return l;
            }
        }

        /// <summary>The bake of the open scene: a hash of its page files. All places and lamp channels come from that bake, so a second light fits the scene as long as
        /// these files are the ones it was made with; assembling or patching the scene does not change them.</summary>
        public static string OwnPages()
        {
            using (var sha = SHA1.Create())
            {
                var b = new StringBuilder();
                foreach (var m in LightmapSettings.lightmaps)
                    foreach (var t in new[] { m.lightmapColor, m.lightmapDir, m.shadowMask })
                    { string p = t != null ? AssetDatabase.GetAssetPath(t) : ""; b.Append(File.Exists(p) ? Convert.ToBase64String(sha.ComputeHash(File.ReadAllBytes(p))) : "none").Append(' '); }
                return string.Concat(sha.ComputeHash(Encoding.UTF8.GetBytes(b.ToString())).Take(10).Select(x => x.ToString("x2")).ToArray());
            }
        }

        /// <summary>The layout of the open scene as it is baked now.</summary>
        public static LightLayout ReadLightLayout()
        {
            var x = new LightLayout(); var maps = LightmapSettings.lightmaps; x.pages = maps.Length;
            for (int i = 0; i < maps.Length; i++) x.places["page " + i] = maps[i].lightmapColor != null ? maps[i].lightmapColor.width + "x" + maps[i].lightmapColor.height : "none";
            var rs = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(r => r.lightmapIndex >= 0 && r.lightmapIndex < 0xFFFE).ToArray();
            var ids = new GlobalObjectId[rs.Length]; GlobalObjectId.GetGlobalObjectIdsSlow(rs, ids);                // two objects can have one path
            for (int i = 0; i < rs.Length; i++) x.places[IwEditorUtil.PathOf(rs[i].transform) + " " + ids[i].targetObjectId + "-" + ids[i].targetPrefabId] = Place(rs[i]);
            x.renderers = rs.Length;
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                if (l.lightmapBakeType == LightmapBakeType.Mixed && l.type != LightType.Directional) x.places["lamp " + IwEditorUtil.PathOf(l.transform)] = "channel " + l.bakingOutput.occlusionMaskChannel;
            return x;
        }
        static string Place(MeshRenderer r) { var v = r.lightmapScaleOffset; return r.lightmapIndex + " " + string.Join(" ", new[] { v.x, v.y, v.z, v.w }.Select(f => f.ToString("F6", CultureInfo.InvariantCulture)).ToArray()); }

        static bool BakeLights(string what)
        {
            if (labAreas != null) Lightmapping.lightingDataAsset = null;                       // the lab's copy still points to the bake of the town
            Lightmapping.Clear();
            var sw = System.Diagnostics.Stopwatch.StartNew(); bool ok;
            UnityEngine.Experimental.GlobalIllumination.Lightmapping.SetDelegate(HandOver);     // IwWorldBakeLights.cs: soft street lamps
            IwMaterialBuilder.MarksForBake(true);                                              // FR-731
            try { ok = Lightmapping.Bake(); } finally { UnityEngine.Experimental.GlobalIllumination.Lightmapping.ResetDelegate(); IwMaterialBuilder.MarksForBake(false); }
            Debug.Log("FTF-BAKE Lightmapping.Bake() returned " + ok + " after " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s" + what);
            return ok;
        }

        // ------------------------------------------------------------------ what kind of bake (FR-500, R4L-3)

        /// <summary>Every bake of a town scene. The scene is saved after it, so its world stamp says what light it has.</summary>
        static bool BakeStates(IwTimeSet ts, Scene scene, Result res)
        {
            if (!BakeBoth(ts, scene, res)) return false;
            StampBake(scene, CmdFlag("-iwBakeQuick"), CmdFlag("-iwOneState")); return true;
        }

        static Iwatsuki.IwWorldStamp StampOf(Scene scene) { return scene.GetRootGameObjects().Where(g => g.name == RuntimeRootName).Select(g => g.GetComponent<Iwatsuki.IwWorldStamp>()).FirstOrDefault(s => s != null); }

        /// <summary>Lamps with tried values stay in a saved scene: a full bake of it later is still a trial. Placed again with the values of IwWorldConfig they are not.</summary>
        public static void StampTried(Scene scene, bool tried) { var s = StampOf(scene); if (s != null) { s.triedValues = tried; EditorUtility.SetDirty(s); } }

        /// <summary>GameSceneChecks builds no player with anything but "full".</summary>
        public static void StampBake(Scene scene, bool quick, bool oneState)
        {
            var s = StampOf(scene); if (s == null) return;
            s.bake = quick ? "quick" : s.triedValues || oneState ? "trial" : "full"; EditorUtility.SetDirty(s); Debug.Log("FTF-BAKE " + scene.name + " says: " + s.bake + " bake");
        }

        /// <summary>Lightmapping.Bake for a scene; with a second state both, the scene's own one last.</summary>
        static bool BakeBoth(IwTimeSet ts, Scene scene, Result res)
        {
            var second = SecondLight != null && labAreas == null && !CmdFlag("-iwOneState") ? SecondLight(ts, scene) : null;      // -iwOneState: for judging the town's light, never a final bake
            if (second == null) return BakeLights("");
            string dir = SecondLightDir(ts.sceneName, second.name);
            try
            {
                second.enter(true);
                if (!BakeLights(", state " + second.name) || LightmapSettings.lightmaps.Length == 0) { Debug.LogError("FTF-BAKE no light for the state " + second.name + " (memory?): the scene is not saved, but " + ts.sceneName + "/ holds an unfinished bake now: bake again"); return false; }
                var open = ReadLightLayout();
                CopyLight(dir, SecondLightPath(ts.sceneName, second.name), second);
                WaitForMemory(5000, 60);
                second.enter(false);
                if (!BakeLights(", the scene's own state") || LightmapSettings.lightmaps.Length == 0) { Debug.LogError("FTF-BAKE no light for the scene's own state (memory?): the scene is not saved, but " + ts.sceneName + "/ holds the light of the state " + second.name + " now: bake again"); return false; }
                var own = ReadLightLayout();
                var diff = own.Differences(open);
                Check(res, ts.name + " both states have every renderer in the same place of the same page (" + second.name + ")", diff.Count == 0 && own.renderers > 0,
                      own.renderers + " renderers, " + own.pages + " pages, " + diff.Count + " differ" + (diff.Count > 0 ? ": " + string.Join("; ", diff.Take(6).ToArray()) : ""));
                var asset = AssetDatabase.LoadAssetAtPath<IwLightState>(SecondLightPath(ts.sceneName, second.name));      // read again: unloaded for the second bake
                asset.bake = OwnPages();
                ShareEqualPages(asset, dir);
                EditorUtility.SetDirty(asset); AssetDatabase.SaveAssets();
                Check(res, ts.name + " the second light has pages, light probes and reflection pictures (" + second.name + ")", SecondLightProblem(asset, second.probes) == null, SecondLightProblem(asset, second.probes) ?? asset.pages.Length + " pages, " + asset.probes.count + " light probes, " + asset.reflections.Length + " pictures");
                if (second.made != null) second.made(asset);
                return true;
            }
            finally { second.leave(); }
        }

        /// <summary>What does not fit between a second light and the light of the open scene, or null.</summary>
        public static string SecondLightProblem(IwLightState s, ReflectionProbe[] probes)
        {
            var maps = LightmapSettings.lightmaps; var lp = LightmapSettings.lightProbes;
            if (s == null) return "no second light baked";
            if (s.pages.Length != maps.Length) return s.pages.Length + " pages, the scene has " + maps.Length;
            for (int i = 0; i < maps.Length; i++)
            {
                var a = s.pages[i]; var b = maps[i];
                if (!Same(a.color, b.lightmapColor) || !Same(a.dir, b.lightmapDir) || !Same(a.shadowMask, b.shadowMask)) return "page " + i + " is missing or has another size or format";
            }
            if (s.probes == null || lp == null || s.probes.count != lp.count) return (s.probes != null ? s.probes.count : 0) + " light probes, the scene has " + (lp != null ? lp.count : 0);
            if (s.reflections.Length != probes.Length || s.reflections.Any(t => t == null)) return "a reflection picture is missing";
            return null;
        }
        static bool Same(Texture2D a, Texture2D b) { return a == null ? b == null : b != null && a.width == b.width && a.height == b.height && a.format == b.format; }

        // ---- the copies

        static void CopyLight(string dir, string assetPath, SecondState st)
        {
            IwEditorUtil.EnsureFolder(dir);
            var maps = LightmapSettings.lightmaps; var used = new HashSet<string>(StringComparer.Ordinal) { assetPath };
            Func<Texture, Texture> copy = t => { if (t == null) return null; var p = CopyTexture(AssetDatabase.GetAssetPath(t), dir); used.Add(p); return AssetDatabase.LoadAssetAtPath<Texture>(p); };
            var pages = maps.Select(m => new IwLightState.Page { color = (Texture2D)copy(m.lightmapColor), dir = (Texture2D)copy(m.lightmapDir), shadowMask = (Texture2D)copy(m.shadowMask) }).ToArray();
            var pictures = st.probes.Select(p => copy(p.bakedTexture)).ToArray();
            var a = AssetDatabase.LoadAssetAtPath<IwLightState>(assetPath);
            if (a == null) { a = ScriptableObject.CreateInstance<IwLightState>(); AssetDatabase.CreateAsset(a, assetPath); }
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(assetPath)) if (o is LightProbes) { AssetDatabase.RemoveObjectFromAsset(o); UnityEngine.Object.DestroyImmediate(o, true); }
            var lp = LightmapSettings.lightProbes != null ? UnityEngine.Object.Instantiate(LightmapSettings.lightProbes) : null;
            if (lp != null) { lp.name = "LightProbes"; AssetDatabase.AddObjectToAsset(lp, a); }
            a.pages = pages; a.reflections = pictures; a.probes = lp; a.source = st.source; a.bake = "";
            EditorUtility.SetDirty(a); AssetDatabase.SaveAssets();
            foreach (var f in Directory.GetFiles(dir)) { var p = f.Replace('\\', '/'); if (!p.EndsWith(".meta", StringComparison.Ordinal) && !used.Contains(p)) AssetDatabase.DeleteAsset(p); }      // a page an earlier bake had more
        }

        /// <summary>The file with its import settings under `dir`; its GUID stays from bake to bake.</summary>
        static string CopyTexture(string from, string dir)
        {
            string to = dir + "/" + Path.GetFileName(from), old = File.Exists(to + ".meta") ? Regex.Match(File.ReadAllText(to + ".meta"), "guid: ([0-9a-f]{32})").Groups[1].Value : "";
            File.Copy(from, to, true);
            File.WriteAllText(to + ".meta", Regex.Replace(File.ReadAllText(from + ".meta"), "guid: [0-9a-f]{32}", "guid: " + (old.Length == 32 ? old : Guid.NewGuid().ToString("N"))));
            AssetDatabase.ImportAsset(to, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
            return to;
        }

        /// <summary>A page picture of the second state that differs from the scene's own only by grain: the own one is used, the file goes.</summary>
        static void ShareEqualPages(IwLightState s, string dir)
        {
            var maps = LightmapSettings.lightmaps; int shared = 0, kept = 0; long bytes = 0; var say = new StringBuilder();
            Func<Texture2D, Texture2D, float, Texture2D> pick = (mine, own, grain) =>
            {
                if (mine == null || own == null) return mine;
                float share, mean; Compare(mine, own, grain, out share, out mean);
                bool same = share < SameTexels;
                say.Append(' ').Append(Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(mine)).Replace("Lightmap-", "").Replace("_comp", "")).Append(' ').Append((share * 100f).ToString("F2", CultureInfo.InvariantCulture)).Append("% mean ").Append(mean.ToString("F4", CultureInfo.InvariantCulture)).Append(same ? " shared;" : ";");
                if (!same) { kept++; bytes += new FileInfo(AssetDatabase.GetAssetPath(mine)).Length; return mine; }
                AssetDatabase.DeleteAsset(AssetDatabase.GetAssetPath(mine)); shared++; return own;
            };
            for (int i = 0; i < s.pages.Length && i < maps.Length; i++)
            {
                var p = s.pages[i];
                p.color = pick(p.color, maps[i].lightmapColor, 0.02f); p.dir = pick(p.dir, maps[i].lightmapDir, 0.12f); p.shadowMask = pick(p.shadowMask, maps[i].shadowMask, 0.06f);
                s.pages[i] = p;
            }
            Debug.Log("FTF-BAKE second light: " + kept + " page pictures of its own (" + (bytes / 1048576f).ToString("F1", CultureInfo.InvariantCulture) + " MB of files), " + shared + " shared with the scene; texels that differ:" + say);
        }

        /// <summary>A page picture is the scene's own when fewer of its texels than this differ.</summary>
        const float SameTexels = 0.0005f;

        /// <summary>share = part of the texels that differ by more than `grain` in a channel; mean = mean difference. Read through a blit: the files are not readable.</summary>
        static void Compare(Texture2D a, Texture2D b, float grain, out float share, out float mean)
        {
            var x = Pixels(a); var y = Pixels(b); int n = Mathf.Min(x.Length, y.Length), bad = 0; double sum = 0;
            for (int i = 0; i < n; i++)
            {
                float d = Mathf.Max(Mathf.Abs(x[i].r - y[i].r), Mathf.Abs(x[i].g - y[i].g), Mathf.Abs(x[i].b - y[i].b), Mathf.Abs(x[i].a - y[i].a));
                sum += d; if (d > grain) bad++;
            }
            share = x.Length != y.Length ? 1f : bad / (float)Mathf.Max(1, n); mean = (float)(sum / Mathf.Max(1, n));
        }

        public static Color[] Pixels(Texture2D t)
        {
            var rt = RenderTexture.GetTemporary(t.width, t.height, 0, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear); var was = RenderTexture.active;
            Graphics.Blit(t, rt); RenderTexture.active = rt;
            var c = new Texture2D(t.width, t.height, TextureFormat.RGBAFloat, false, true); c.ReadPixels(new Rect(0, 0, t.width, t.height), 0, 0); c.Apply();
            RenderTexture.active = was; RenderTexture.ReleaseTemporary(rt);
            var p = c.GetPixels(); UnityEngine.Object.DestroyImmediate(c);
            return p;
        }
    }
}
