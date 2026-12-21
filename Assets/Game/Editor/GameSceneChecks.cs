// GameSceneChecks.cs  -  are the nine scenes of the game ready for a player build (FR 02-2, 15-1, 15-4)? GameBuild runs this before every
// build and writes no player when something is wrong; the scenes are generated, so a stale one looks fine in the Editor and is wrong in the
// game (keys without a menu row, a dead phone app, lamps without their bake). Per scene, read only:
//   file there and no Git LFS pointer; GameRuntime in it, assembled by the current generator code (AssemblyStamp = GameAssembler.SourceHash);
//   every menu option and key row; the four phone apps in key order; LightingData there, every baked light and probe with bake output;
//   town scenes: occlusion data.
// Batch: Tools/unity/run_method.sh Game.EditorTools.GameSceneChecks.RunBatch   Lines: FTF-CHECK build scene <name>: PASS|FAIL. Exit 0 = no FAIL.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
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
            if (GameAssembler.ScenePaths.Contains(path) && StaticOcclusionCulling.umbraDataSize <= 0) bad.Add("no occlusion data (IwWorldBuilder.OcclusionBatch)");
            return bad;
        }

        public static bool IsPointer(string path)
        {
            using (var r = new StreamReader(path)) { var b = new char[LfsHead.Length]; int n = r.Read(b, 0, b.Length); return new string(b, 0, n) == LfsHead; }
        }
    }
}
