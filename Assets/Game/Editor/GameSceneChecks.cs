// GameSceneChecks.cs  -  are the nine scenes of the game ready for a player build (FR 02-2, 15-1, 15-4)? GameBuild runs this before every
// build and writes no player when something is wrong; the scenes are generated, so a stale one looks fine in the Editor and is wrong in the
// game (keys without a menu row, a dead phone app, lamps without their bake). Per scene, read only:
//   file there and no Git LFS pointer; GameRuntime in it, assembled by the current generator code (AssemblyStamp = GameAssembler.SourceHash);
//   the world under it built by the current world generator (IwWorldStamp, FR-134);
//   every menu option and key row; the four phone apps in key order; LightingData there, every baked light and probe with bake output;
//   town scenes: occlusion data; no café object shares its lightmap texels with another object (IN-4).
// Batch: Tools/unity/run_method.sh Game.EditorTools.GameSceneChecks.RunBatch   Lines: FTF-CHECK build scene <name>: PASS|FAIL. Exit 0 = no FAIL.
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
            try { code = Run(GameBuild.Scenes).Count == 0 ? 0 : 1; }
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

        /// <summary>One line per problem over all scenes; empty = ready to build. Leaves the last scene open.</summary>
        public static List<string> Run(IEnumerable<string> scenes)
        {
            var all = new List<string>();
            string source = GameAssembler.SourceHash();
            foreach (var path in scenes)
            {
                List<string> bad;
                try { bad = Check(path, source); }
                catch (Exception e) { bad = new List<string> { "check stopped: " + e.Message }; }
                string line = "FTF-CHECK build scene " + Path.GetFileNameWithoutExtension(path) + ": " + (bad.Count == 0 ? "PASS" : "FAIL " + string.Join("; ", bad.ToArray()));
                if (bad.Count == 0) Debug.Log(line); else Debug.LogError(line);
                foreach (var b in bad) all.Add(path + ": " + b);
            }
            Debug.Log("FTF-CHECK build scenes done: " + all.Count + " FAIL");
            return all;
        }

        static List<string> Check(string path, string source)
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
            if (GameAssembler.ScenePaths.Contains(path) && StaticOcclusionCulling.umbraDataSize <= 0) bad.Add("no occlusion data (IwWorldBuilder.OcclusionBatch)");
            return bad;
        }

        /// <summary>Café objects whose place on the lightmap page is also used by another object (graphics loop r1, IN-4: that painted dots of foreign
        /// light on the café floor). The place is the uv2 rectangle of the mesh; an overlap of up to two texels is the bake's own border.</summary>
        public static List<string> SharedPages()
        {
            var rects = new List<KeyValuePair<MeshRenderer, Rect>>(); var bounds = new Dictionary<Mesh, Rect>(); var res = new List<string>(); var maps = LightmapSettings.lightmaps;
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var f = r.GetComponent<MeshFilter>(); var m = f != null ? f.sharedMesh : null;
                if (m == null || r.lightmapIndex < 0 || r.lightmapIndex >= maps.Length || maps[r.lightmapIndex].lightmapColor == null) continue;
                Rect b;
                if (!bounds.TryGetValue(m, out b))
                {
                    var uv = new List<Vector2>(); m.GetUVs(1, uv); if (uv.Count == 0) m.GetUVs(0, uv); if (uv.Count == 0) continue;
                    b = Rect.MinMaxRect(uv.Min(u => u.x), uv.Min(u => u.y), uv.Max(u => u.x), uv.Max(u => u.y)); bounds[m] = b;
                }
                var so = r.lightmapScaleOffset; float px = maps[r.lightmapIndex].lightmapColor.width;
                rects.Add(new KeyValuePair<MeshRenderer, Rect>(r, Rect.MinMaxRect((so.z + b.xMin * so.x) * px, (so.w + b.yMin * so.y) * px, (so.z + b.xMax * so.x) * px, (so.w + b.yMax * so.y) * px)));
            }
            foreach (var a in rects)
            {
                var parent = a.Key.transform.parent; if (parent == null || !parent.name.StartsWith("Cafe_", StringComparison.Ordinal) && !a.Key.name.StartsWith("Cafe_", StringComparison.Ordinal)) continue;
                foreach (var b in rects)
                {
                    if (b.Key == a.Key || b.Key.lightmapIndex != a.Key.lightmapIndex) continue;
                    float w = Mathf.Min(a.Value.xMax, b.Value.xMax) - Mathf.Max(a.Value.xMin, b.Value.xMin), h = Mathf.Min(a.Value.yMax, b.Value.yMax) - Mathf.Max(a.Value.yMin, b.Value.yMin);
                    if (w > 2f && h > 2f) { res.Add(a.Key.name + " / " + b.Key.name + " (" + w.ToString("0") + " x " + h.ToString("0") + ")"); break; }
                }
            }
            return res;
        }

        public static bool IsPointer(string path)
        {
            using (var r = new StreamReader(path)) { var b = new char[LfsHead.Length]; int n = r.Read(b, 0, b.Length); return new string(b, 0, n) == LfsHead; }
        }
    }
}
