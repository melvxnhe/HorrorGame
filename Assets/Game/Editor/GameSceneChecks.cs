// GameSceneChecks.cs  -  are the nine scenes of the game ready for a player build (FR 02-2, 15-1, 15-4)? GameBuild runs this before every
// build and writes no player when something is wrong; the scenes are generated, so a stale one looks fine in the Editor and is wrong in the
// game (keys without a menu row, a dead phone app, lamps without their bake). Per scene, read only:
//   file there and no Git LFS pointer; GameRuntime in it, assembled by the current generator code (AssemblyStamp = GameAssembler.SourceHash);
//   the world under it built by the current world generator (IwWorldStamp, FR-134), its light no quick bake and no trial (FR-500);
//   every menu option and key row; the four phone apps in key order; LightingData there, every baked light and probe with bake output;
//   town scenes: occlusion data; no café object shares its lightmap texels with another object (IN-4).
// Batch: Tools/unity/run_method.sh Game.EditorTools.GameSceneChecks.RunBatch   Lines: FTF-CHECK build scene <name>: PASS|FAIL. Exit 0 = no FAIL.
//        With -iwBakeQuick (rebuild_all.sh --quick) a quick bake is a WARN there; GameBuild always refuses it.
//        Tools/unity/run_method.sh Game.EditorTools.GameSceneChecks.ConfirmWorldBatch   writes the current world hash into the scenes without
//        building anything: only for scenes that ARE up to date (built before the stamp existed, a comment-only edit, or the patch batch of the
//        changed part has run). Keeps the bakes.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Game.EditorTools
{
    public static class GameSceneChecks
    {
        const string LfsHead = "version https://git-lfs";

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run(GameBuild.Scenes, Array.IndexOf(Environment.GetCommandLineArgs(), "-iwBakeQuick") >= 0).Count == 0 ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK build scenes exception: " + e); }
            EditorApplication.Exit(code);
        }

        /// <summary>The person at the keyboard says the worlds are up to date: every scene gets the current hash (see the head of the file).</summary>
        public static void ConfirmWorldBatch()
        {
            int code = 1;
            try { code = ConfirmWorld(GameBuild.Scenes) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK confirm world exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool ConfirmWorld(IEnumerable<string> scenes)
        {
            bool ok = true;
            foreach (var path in scenes)
            {
                string name = Path.GetFileNameWithoutExtension(path);
                if (!File.Exists(path) || IsPointer(path)) { ok = false; Debug.LogError("FTF-CHECK confirm world " + name + ": FAIL no scene file (git lfs pull)"); continue; }
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == GameAssembler.IwRuntimeName);
                if (root == null) { ok = false; Debug.LogError("FTF-CHECK confirm world " + name + ": FAIL no " + GameAssembler.IwRuntimeName); continue; }
                var had = root.GetComponent<IwWorldStamp>(); string old = had != null ? had.source : "no stamp", now = IwEditorUtil.HashFiles(WorldSources(path));
                if (old != now)
                {
                    IwWorldBuilder.Stamp(root, WorldSources(path));
                    EditorSceneManager.MarkSceneDirty(scene);
                    ok &= EditorSceneManager.SaveScene(scene);
                }
                Debug.Log("FTF-CHECK confirm world " + name + ": " + (old != now ? old + " -> " + now : "already " + now));
            }
            return ok;
        }

        /// <summary>The world generator files of a scene: IwWorldBuilder for the town, RailScenes for the stations and the train.</summary>
        public static List<string> WorldSources(string path)
        {
            foreach (RailScenes.Kind k in Enum.GetValues(typeof(RailScenes.Kind)))
                foreach (bool night in new[] { false, true }) if (RailScenes.PathOf(k, night) == path) return RailScenes.SourceFiles(k);
            return IwWorldBuilder.SourceFiles();
        }

        /// <summary>What is wrong with the world stamp of a scene; null = built by the current generator code.</summary>
        public static string WorldProblem(string path, string stamped)
        {
            string now = IwEditorUtil.HashFiles(WorldSources(path));
            if (stamped == now) return null;
            return "world built by other generator code (" + (string.IsNullOrEmpty(stamped) ? "no stamp" : stamped) + ", now " + now + "): build and bake it again (" +
                   (GameAssembler.ScenePaths.Contains(path) ? "IwWorldBuilder.BuildAllBatch" : "RailScenes.BuildAllBatch") + "), or GameSceneChecks.ConfirmWorldBatch when nothing in the scene changed";
        }

        /// <summary>What is wrong with the kind of bake a scene has; null = a full one, or a town scene from before FR-500 that says nothing (unknown).
        /// A town scene says it itself, a rail scene keeps the settings of its last bake.</summary>
        public static string BakeProblem(IwWorldStamp s, bool town, LightingSettings ls, out bool unknown)
        {
            string bake = s != null ? s.bake : null; unknown = town && string.IsNullOrEmpty(bake);
            if (ls != null && ls.indirectSampleCount < IwWorldConfig.IndirectSamples) bake = "quick";
            if (s != null && s.triedValues) bake = "trial";
            if (string.IsNullOrEmpty(bake) || bake == "full") return null;
            unknown = false;
            return bake + " bake, only for judging light: " + (!town ? "build and bake it again without -railQuick" : s.triedValues ? "place the lamps with the values of IwWorldConfig (RelightBatch without -iwBalance)" : "bake it again without -iwBakeQuick / -iwOneState");
        }

        /// <summary>One line per problem over all scenes; empty = ready to build. Leaves the last scene open.</summary>
        public static List<string> Run(IEnumerable<string> scenes, bool quickBakes = false)
        {
            var all = new List<string>();
            string source = GameAssembler.SourceHash();
            foreach (var path in scenes)
            {
                List<string> bad;
                try { bad = Check(path, source, quickBakes); }
                catch (Exception e) { bad = new List<string> { "check stopped: " + e.Message }; }
                string line = "FTF-CHECK build scene " + Path.GetFileNameWithoutExtension(path) + ": " + (bad.Count == 0 ? "PASS" : "FAIL " + string.Join("; ", bad.ToArray()));
                if (bad.Count == 0) Debug.Log(line); else Debug.LogError(line);
                foreach (var b in bad) all.Add(path + ": " + b);
            }
            Debug.Log("FTF-CHECK build scenes done: " + all.Count + " FAIL");
            return all;
        }

        static List<string> Check(string path, string source, bool quickBakes)
        {
            var bad = new List<string>();
            if (!File.Exists(path)) { bad.Add("scene file missing"); return bad; }
            if (IsPointer(path)) { bad.Add("a Git LFS pointer, not a scene (git lfs pull)"); return bad; }
            string baked = path.Substring(0, path.Length - ".unity".Length) + "/LightingData.asset";
            if (!File.Exists(baked)) bad.Add("not baked (" + baked + " missing)");
            else if (IsPointer(baked)) bad.Add("LightingData.asset is a Git LFS pointer (git lfs pull)");

            EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var stamp = Object.FindFirstObjectByType<AssemblyStamp>(FindObjectsInactive.Include);
            if (Object.FindFirstObjectByType<GameRoot>(FindObjectsInactive.Include) == null) { bad.Add("no GameRuntime (GameAssembler.AssembleAllBatch)"); return bad; }
            if (stamp == null || stamp.source != source)
                bad.Add("assembled by other generator code (" + (stamp == null ? "no stamp" : stamp.source) + ", now " + source + "): run GameAssembler.AssembleAllBatch");
            var world = Object.FindFirstObjectByType<IwWorldStamp>(FindObjectsInactive.Include);
            string stale = WorldProblem(path, world != null ? world.source : null);
            if (stale != null) bad.Add(stale);
            LightingSettings ls; bool unknown; if (!Lightmapping.TryGetLightingSettings(out ls)) ls = null;
            string light = BakeProblem(world, GameAssembler.ScenePaths.Contains(path), ls, out unknown);
            if (light != null && !(quickBakes && light.StartsWith("quick", StringComparison.Ordinal))) bad.Add(light);
            else if (light != null || unknown) Debug.LogWarning("FTF-CHECK WARN build scene " + Path.GetFileNameWithoutExtension(path) + ": " + (light ?? "does not say whether its bake is a full one (baked before FR-500)"));

            var rows = new HashSet<string>(Object.FindObjectsByType<MenuRow>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(r => r.id), StringComparer.Ordinal);
            var missing = MenuSettingsTable.All.Select(d => d.id).Concat(MenuSettingsTable.Rebinds.Select(d => d.id)).Where(id => !rows.Contains(id)).ToArray();
            if (missing.Length > 0) bad.Add("menu rows missing: " + string.Join(", ", missing));

            var phone = Object.FindFirstObjectByType<PhoneController>(FindObjectsInactive.Include);
            if (phone == null || phone.apps == null || phone.apps.Length != 4 || !(phone.apps[3] is ShareApp)) bad.Add("phone without its four apps (ShareApp on key 4)");

            if (File.Exists(baked))
            {
                IwEditorUtil.BindLightingNow();
                var unbaked = IwWorldValidate.UnbakedLights();
                if (unbaked.Count > 0) bad.Add(unbaked.Count + " baked lights / probes without bake output: " + string.Join(", ", unbaked.Take(4).ToArray()));
            }
            if (GameAssembler.ScenePaths.Contains(path)) { var shared = SharedPages(); if (shared.Count > 0) bad.Add(shared.Count + " café objects share lightmap texels: " + string.Join(", ", shared.Take(4).ToArray())); }
            if (path == GameAssembler.ScenePaths[1]) { var cafe = CafeProblem(); if (cafe != null) bad.Add(cafe); }
            if (GameAssembler.ScenePaths.Contains(path)) { var mirror = CafeMirrorProblem(); if (mirror != null) bad.Add(mirror); }
            int kb; string occlusion = GameAssembler.ScenePaths.Contains(path) ? IwWorldValidate.OcclusionProblem(path, out kb) : null;
            if (occlusion != null) bad.Add(occlusion);
            return bad;
        }

        /// <summary>The café that is open until 22:00 in the night scene (package CN): its component and its own baked light are there, and that light fits the
        /// scene: same pages, same light probes, and made in the same run as the scene's own bake (that run compares every renderer). Null = fine.</summary>
        public static string CafeProblem()
        {
            var h = Object.FindFirstObjectByType<CafeHours>(FindObjectsInactive.Include);
            if (h == null) return "the café has no opening hours (GameAssembler.AssembleAllBatch)";
            if (!GameAssembler.CafeOpensAtNight) return null;
            string dir = Path.GetDirectoryName(GameAssembler.CafeOpenLightPath);
            var pointers = Directory.Exists(dir) ? Directory.GetFiles(dir).Where(f => !f.EndsWith(".meta", StringComparison.Ordinal) && IsPointer(f)).ToArray() : new string[0];
            if (pointers.Length > 0) return pointers.Length + " files of the open café's light are Git LFS pointers (git lfs pull)";
            string bad = IwWorldBuilder.SecondLightProblem(h.openLight, h.probes);
            if (bad == null && IwWorldBuilder.OwnPages() != h.openLight.bake) bad = "the scene was baked again without it, its objects lie elsewhere on the pages";
            if (bad != null) return "light of the open café: " + bad + " (IwWorldBuilder.BakeNightBatch)";
            return null;
        }

        /// <summary>FR-266, FR-294: a world patch or a new ground cell can bring the lit room back onto things of the town. Null = fine.</summary>
        public static string CafeMirrorProblem()
        {
            var cafe = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None).FirstOrDefault(t => t.name == GameAssembler.CafeRootName && t.parent != null && t.parent.name == GameAssembler.RootName);
            if (cafe == null) return null;
            var outside = GameAssembler.CafeMirroredOutside(cafe);
            return outside.Count == 0 ? null : outside.Count + " things of the town take the reflection of the lit café, e.g. " + outside[0].name + " (GameAssembler.AssembleAllBatch)";
        }

        /// <summary>Café objects whose texels on the lightmap page are also used by another object (graphics loop r1, IN-4: that painted dots of foreign
        /// light on the café floor). Draws the uv2 triangles of every object on the pages of the café and counts texel centres with two owners;
        /// the rectangles of two objects may overlap, the packer fits their charts into each other.</summary>
        public static List<string> SharedPages()
        {
            var maps = LightmapSettings.lightmaps; var on = new Dictionary<int, List<MeshRenderer>>(); var pages = new HashSet<int>(); var res = new List<string>();
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (r.lightmapIndex < 0 || r.lightmapIndex >= maps.Length || maps[r.lightmapIndex].lightmapColor == null) continue;
                List<MeshRenderer> l; if (!on.TryGetValue(r.lightmapIndex, out l)) on[r.lightmapIndex] = l = new List<MeshRenderer>();
                l.Add(r); if (IsCafe(r)) pages.Add(r.lightmapIndex);
            }
            var uv = new List<Vector2>();
            foreach (int page in pages)
            {
                int w = maps[page].lightmapColor.width, h = maps[page].lightmapColor.height; var owner = new int[w * h]; var list = on[page]; var hits = new Dictionary<long, int>();
                for (int k = 0; k < list.Count; k++)
                {
                    var f = list[k].GetComponent<MeshFilter>(); var m = f != null ? f.sharedMesh : null; if (m == null) continue;
                    m.GetUVs(1, uv); if (uv.Count == 0) m.GetUVs(0, uv); if (uv.Count == 0) continue;
                    var so = list[k].lightmapScaleOffset; var t = m.triangles;
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        Vector2 a = Texel(uv[t[i]], so, w, h), b = Texel(uv[t[i + 1]], so, w, h), c = Texel(uv[t[i + 2]], so, w, h);
                        float d = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); if (Mathf.Abs(d) < 1e-6f) continue;
                        int x0 = Mathf.Max(0, Mathf.CeilToInt(Mathf.Min(a.x, b.x, c.x))), x1 = Mathf.Min(w - 1, Mathf.FloorToInt(Mathf.Max(a.x, b.x, c.x)));
                        int y0 = Mathf.Max(0, Mathf.CeilToInt(Mathf.Min(a.y, b.y, c.y))), y1 = Mathf.Min(h - 1, Mathf.FloorToInt(Mathf.Max(a.y, b.y, c.y)));
                        for (int y = y0; y <= y1; y++)
                            for (int x = x0; x <= x1; x++)
                            {
                                float u = ((x - a.x) * (c.y - a.y) - (y - a.y) * (c.x - a.x)) / d, v = ((b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x)) / d;
                                if (u < 0f || v < 0f || u + v > 1f) continue;
                                int at = y * w + x, had = owner[at] - 1; owner[at] = k + 1;
                                if (had >= 0 && had != k && (IsCafe(list[k]) || IsCafe(list[had]))) { long key = had * 100000L + k; int n; hits.TryGetValue(key, out n); hits[key] = n + 1; }
                            }
                    }
                }
                foreach (var p in hits) if (p.Value > 4) res.Add(list[(int)(p.Key / 100000L)].name + " / " + list[(int)(p.Key % 100000L)].name + " (" + p.Value + " texels, page " + page + ")");
            }
            return res;
        }
        static Vector2 Texel(Vector2 uv, Vector4 so, int w, int h) { return new Vector2((so.z + uv.x * so.x) * w - 0.5f, (so.w + uv.y * so.y) * h - 0.5f); }
        static bool IsCafe(Component r) { var p = r.transform.parent; return r.name.StartsWith("Cafe_", StringComparison.Ordinal) || p != null && p.name.StartsWith("Cafe_", StringComparison.Ordinal); }

        public static bool IsPointer(string path)
        {
            using (var r = new StreamReader(path)) { var b = new char[LfsHead.Length]; int n = r.Read(b, 0, b.Length); return new string(b, 0, n) == LfsHead; }
        }
    }
}
