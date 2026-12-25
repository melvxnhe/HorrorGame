// IwWorldValidate.cs  -  read-only checks of the built (and, when baked, lit) world scenes. No rendering; one `FTF-CHECK <name>: PASS|FAIL`
// line per check, WARN lines for things that are allowed but worth a look, exit code 0 only when nothing FAILs.
//   hard rules: no fog, flat ambient (§10.3), exactly one AudioListener, not under a camera or rig, with FtfListenerFollower (audio rule 3),
//   no light under the player (no flashlight, §10.3 step 13), one FtfLookCamera with FtfRecipeLook + PostProcessLayer, footsteps on the
//   walking rig's FtfHeadBob (audio rule 4), Iwatsuki asmdefs free of LookLab (rule 8 analogue)
//   lighting: lamps on/off per time set, Mixed overlap <= 4 (§10.3 step 10), lightmaps <= 512 when baked (WARN when not baked yet), every
//   Baked / Mixed light and baked reflection probe of a baked scene has its bake output (UnbakedLights)
//   rendering: occlusion data, flat chunks without shadows, small kit pieces on their layer, no zero-intensity probe (CheckPerf, CheckKitLayers)
//   shadow casters of a player build: shared between scenes, never those of an older build (CheckCasters)
//   kit props wear the material swaps of Prop_Instances.json; the Player object stands clear of every driving line (CheckStart, FR 07-1)
//   walkability: ground under every spawn and every 2 m of walk_route and walk_route_2, no step over 0.35 m between samples, no boundary
//   crossed, and a capsule sweep (r 0.3, h 1.8, the CharacterController size) along each route: any blocking collider is a FAIL
//   build settings: the world scenes listed and enabled, the evening scene (it hosts the main menu) first, no Look Lab scene between
//   the scenes of the game
//   town audio (phase T): one IwTownSoundscape, mixer groups Beds / Positional, profile clips present, hotspots = layout cicadas
//   emitters, bell anchor at em_bell, no listener or spatializer under it, voice cap 7 (CheckTown)
// Entry: Iwatsuki.EditorTools.IwWorldValidate.ValidateBatch
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static class IwWorldValidate
    {
        static int fails, warns;
        static string F(float v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }
        static void Check(string name, bool pass, object actual)
        {
            if (!pass) fails++;
            var msg = "FTF-CHECK " + name + ": " + (pass ? "PASS" : "FAIL") + " " + actual;
            if (pass) Debug.Log(msg); else Debug.LogError(msg);
        }
        static void Warn(string msg) { warns++; Debug.LogWarning("FTF-CHECK WARN " + msg); }

        [MenuItem("Tools/Iwatsuki/Validate World Scenes")] static void Menu() { Validate(); }

        public static void ValidateBatch()
        {
            bool ok = false;
            try { ok = Validate(); }
            catch (Exception e) { Debug.LogError("FTF-CHECK validate exception: " + e); }
            EditorApplication.Exit(ok ? 0 : 1);
        }

        public static bool Validate()
        {
            fails = 0; warns = 0;
            CheckAssemblies();
            CheckBuildSettings();
            CheckKitLayers();
            CheckCasters(); CheckTrim(); CheckMarks();
            foreach (var ts in IwWorldConfig.All)
            {
                string path = IwWorldConfig.ScenePath(ts);
                if (!File.Exists(path)) { Check(ts.name + " scene exists", false, path + " (run IwWorldBuilder.BuildAllBatch)"); continue; }
                EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                ValidateScene(ts);
            }
            Debug.Log("FTF-CHECK validate done: " + fails + " FAIL, " + warns + " WARN");
            return fails == 0;
        }

        static void CheckAssemblies()
        {
            foreach (var p in new[] { "Assets/Iwatsuki/Scripts/Iwatsuki.asmdef", "Assets/Iwatsuki/Editor/Iwatsuki.Editor.asmdef" })
                Check("asmdef " + Path.GetFileName(p) + " without LookLab", File.Exists(p) && !File.ReadAllText(p).Contains("LookLab"), File.Exists(p) ? "ok" : "missing");
        }

        static void CheckBuildSettings()
        {
            var list = EditorBuildSettings.scenes.ToList();
            int lastWorld = -1, firstLookLab = -1;
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].path.StartsWith("Assets/LookLab/") && firstLookLab < 0) firstLookLab = i;
                if (list[i].path.StartsWith("Assets/Iwatsuki/")) lastWorld = i;
            }
            foreach (var p in IwWorldConfig.All.Select(IwWorldConfig.ScenePath))
                Check("build settings list " + p, list.Any(s => s.path == p && s.enabled), list.Count + " scenes");
            // the list GameBuild.SetBuildSettings writes: the game's scenes first (index 0 = the start of the game), then the demo's
            var first = list.FirstOrDefault(s => s.enabled);
            string start = IwWorldConfig.ScenePath(IwWorldConfig.Evening);
            Check("build settings: first enabled scene hosts the main menu", first != null && first.path == start, first == null ? "none enabled" : first.path);
            Check("build settings: game scenes before the Look Lab scenes", lastWorld >= 0 && (firstLookLab < 0 || lastWorld < firstLookLab), "last game index " + lastWorld + ", first Look Lab index " + firstLookLab);
        }

        /// <summary>Lights that should come from the bake but have no bake output (Unity draws a Baked one as a realtime light on top of the
        /// lightmaps, without an error) and baked reflection probes without a texture, active ones only. Rebuilt objects get new file IDs and
        /// drop out of LightingData.asset this way (GameAssembler.TakeBaked, FR-80). Batch callers run IwEditorUtil.BindLightingNow first.</summary>
        public static List<string> UnbakedLights()
        {
            var bad = new List<string>();
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.enabled && l.lightmapBakeType != LightmapBakeType.Realtime && !l.bakingOutput.isBaked) bad.Add(IwEditorUtil.PathOf(l.transform));
            foreach (var p in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None))
                if (p.enabled && p.mode == ReflectionProbeMode.Baked && p.bakedTexture == null) bad.Add(IwEditorUtil.PathOf(p.transform));
            bad.Sort(StringComparer.Ordinal);
            return bad;
        }

        const string OcclusionModule = "com.unity.modules.umbra";
        const int OcclusionMinKB = 250;                 // a town is 2.6 MB of data, the result of a scene without occluders a few KB

        /// <summary>What is wrong with the occlusion data a saved town scene points to, null when it is fine; kb = its size.
        /// StaticOcclusionCulling.umbraDataSize reads 0 in a batch run (FR-150), so the files are judged: the asset the scene names, computed
        /// for this scene, with a town's worth of data. A scene built again names none. And a player leaves the data out when the engine module is
        /// not in Packages/manifest.json; the Editor culls without it too, so only this check or the build log shows it (FR-155).</summary>
        public static string OcclusionProblem(string scenePath, out int kb)
        {
            const string run = " (IwWorldBuilder.OcclusionBatch, after the bakes)";
            kb = 0;
            if (!UnityEditor.PackageManager.PackageInfo.GetAllRegisteredPackages().Any(p => p.name == OcclusionModule)) return OcclusionModule + " is not in Packages/manifest.json: a player has no occlusion culling";
            string line = File.ReadLines(scenePath).Take(60).FirstOrDefault(l => l.Contains("m_OcclusionCullingData:"));
            var guid = System.Text.RegularExpressions.Regex.Match(line ?? "", "guid: ([0-9a-f]{32})");
            if (!guid.Success) return "no occlusion data" + run;
            string asset = AssetDatabase.GUIDToAssetPath(guid.Groups[1].Value);
            if (string.IsNullOrEmpty(asset) || !File.Exists(asset)) return "the occlusion data of the scene is missing" + run;
            bool own = false; string scene = "  scene: " + AssetDatabase.AssetPathToGUID(scenePath);
            foreach (var l in File.ReadLines(asset))
            {
                if (l.StartsWith("version https://git-lfs", StringComparison.Ordinal)) return asset + " is a Git LFS pointer (git lfs pull)";
                if (l.StartsWith("  m_PVSData:", StringComparison.Ordinal)) kb = (l.Length - 13) / 2048;                    // two hex digits a byte
                own |= l.TrimEnd().EndsWith(scene, StringComparison.Ordinal);
                if (l.StartsWith("  m_StaticRenderers:", StringComparison.Ordinal)) break;
            }
            if (!own) return asset + " was computed for another scene" + run;
            return kb >= OcclusionMinKB ? null : "nearly empty occlusion data, " + kb + " KB" + run;
        }

        static void ValidateScene(IwTimeSet ts)
        {
            string n = ts.name + " ";
            // ---- render settings (§10.3 steps 4, 12, 13)
            Check(n + "fog off", !RenderSettings.fog, RenderSettings.fog);
            Check(n + "ambient flat " + ts.ambient, RenderSettings.ambientMode == AmbientMode.Flat && ((Vector4)(RenderSettings.ambientLight - ts.ambient)).magnitude < 0.002f,
                  RenderSettings.ambientMode + " " + RenderSettings.ambientLight);

            // ---- listener (audio rule 3)
            var listeners = UnityEngine.Object.FindObjectsByType<AudioListener>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            Check(n + "exactly one AudioListener", listeners.Length == 1, listeners.Length);
            foreach (var al in listeners)
            {
                bool underCam = false;
                for (var t = al.transform; t != null; t = t.parent) if (t.GetComponent<Camera>() != null || t.GetComponent<FtfViewpointRig>() != null) underCam = true;
                Check(n + "AudioListener not on a camera or rig, with FtfListenerFollower", !underCam && al.GetComponent<FtfListenerFollower>() != null && al.GetComponent<FtfListenerFollower>().switcher != null, al.name);
            }

            // ---- player, rig, look chain
            var walkers = UnityEngine.Object.FindObjectsByType<IwWalker>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            // Phase C (DECISIONS C-1): after Game.EditorTools.GameAssembler the player carries Game.GamePlayer instead of IwWalker;
            // Iwatsuki cannot reference Game, so the game player is matched by type name.
            var gamePlayers = UnityEngine.Object.FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                .Where(b => b != null && b.GetType().FullName == "Game.GamePlayer").ToArray();
            if (walkers.Length == 0 && gamePlayers.Length > 0)
                Check(n + "one player (Game.GamePlayer) with CharacterController and walking rig", gamePlayers.Length == 1 && gamePlayers[0].GetComponent<CharacterController>() != null && gamePlayers[0].GetComponentInChildren<FtfViewpointRig>(true) != null, gamePlayers.Length);
            else
            Check(n + "one IwWalker with CharacterController, head and rig", walkers.Length == 1 && walkers[0].GetComponent<CharacterController>() != null && walkers[0].head != null && walkers[0].walkingRig != null, walkers.Length);
            // Phase C: the evening scene also hosts the main menu rig (FtfRig_Menu, its own FtfLookCamera without a post volume, §10.5).
            System.Func<Component, bool> isMenuRig = cmp =>
            {
                var vr = cmp.GetComponentInParent<FtfViewpointRig>(true);
                return vr != null && (vr.name == "MenuRig" || vr.name.StartsWith("FtfRig_Menu", StringComparison.Ordinal));     // GameAssembler.Menus names it MenuRig
            };
            var allLooks = UnityEngine.Object.FindObjectsByType<FtfLookCamera>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var looks = allLooks.Where(l => !isMenuRig(l)).ToArray();
            if (allLooks.Length != looks.Length) Check(n + "at most one menu rig camera", allLooks.Length - looks.Length == 1, allLooks.Length - looks.Length);
            Check(n + "one FtfLookCamera with FtfRecipeLook and PostProcessLayer", looks.Length == 1 && looks[0].GetComponent<FtfRecipeLook>() != null && looks[0].GetComponent("PostProcessLayer") != null, looks.Length);
            // PPv2 types stay out of this assembly (no Unity.Postprocessing.Runtime reference): read the field through serialization
            var pv = looks.Length == 1 ? new SerializedObject(looks[0]).FindProperty("postVolume") : null;
            Check(n + "FtfLookCamera.postVolume set", pv != null && pv.objectReferenceValue != null, pv != null && pv.objectReferenceValue != null ? pv.objectReferenceValue.name : "null");
            if (walkers.Length == 0 && gamePlayers.Length == 1)
            {
                int gpLights = gamePlayers[0].GetComponentsInChildren<Light>(true).Length;
                Check(n + "no light on the player (no flashlight, §10.3 step 13)", gpLights == 0, gpLights);
            }
            if (walkers.Length == 1)
            {
                int playerLights = walkers[0].GetComponentsInChildren<Light>(true).Length;
                Check(n + "no light on the player (no flashlight, §10.3 step 13)", playerLights == 0, playerLights);
                var fs = walkers[0].GetComponent<FtfFootsteps>();
                Check(n + "footsteps from the walking rig's FtfHeadBob", fs != null && fs.headBob != null && fs.map != null && fs.preset != null, fs == null ? "no FtfFootsteps" : (fs.headBob == null ? "headBob null" : fs.map == null ? "map null" : fs.preset == null ? "preset null" : "ok"));
            }
            var tod = UnityEngine.Object.FindFirstObjectByType<IwTimeOfDay>();
            Check(n + "IwTimeOfDay night flag", tod != null && tod.night == ts.night, tod == null ? "missing" : tod.night.ToString());
            var em = UnityEngine.Object.FindFirstObjectByType<IwNightEmissives>();
            if (em == null || em.Count == 0) Warn(n + "no night-emissive slots (no *_Night materials in the registry, or no FBX uses them yet)");
            var amb = UnityEngine.Object.FindFirstObjectByType<FtfAmbienceController>();
            Check(n + "ambience controller with profile", amb != null && amb.profile != null, amb == null ? "missing" : amb.profile == null ? "profile null" : amb.profile.name);
            var cams = UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(cm => !isMenuRig(cm)).ToArray();
            if (cams.Length != 1) Warn(n + cams.Length + " cameras in the scene (expected the walking rig's only)");

            // ---- lamps (§10.3 steps 9-11, IwWorldConfig time sets)
            var lampsRoot = GameObject.Find(IwWorldBuilder.LightsRootName + "/Lamps");
            if (lampsRoot == null) Warn(n + "no Lamps group");
            else
            {
                var lamps = lampsRoot.GetComponentsInChildren<Light>(true);
                int on = lamps.Count(l => l.gameObject.activeInHierarchy);
                Check(n + "lamps " + (ts.lampsOn ? "on" : "off"), ts.lampsOn ? on == lamps.Length : on == 0, on + " of " + lamps.Length + " active");
                Vector3 at;
                var mixedOn = lamps.Where(l => l.gameObject.activeInHierarchy && l.lightmapBakeType == LightmapBakeType.Mixed).ToList();
                int ov = IwWorldBuilder.MaxBoxOverlap(mixedOn, out at);
                Check(n + "Mixed overlap <= " + IwWorldConfig.MaxMixedOverlap, ov <= IwWorldConfig.MaxMixedOverlap, ov + " (" + mixedOn.Count + " Mixed)");
            }
            var dirs = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.type == LightType.Directional).ToArray();
            Check(n + (ts.skyAngle > 0f ? "sun or moon and the glow of the sky are Baked (FR-290)" : "one directional light, " + IwWorldBuilder.SunMode(ts)), RenderSettings.sun != null && dirs.Contains(RenderSettings.sun) && dirs.Length == (ts.skyAngle > 0f && ts.glowIntensity > 0f ? 2 : 1) &&
                  dirs.All(l => l.lightmapBakeType == IwWorldBuilder.SunMode(ts)), dirs.Length);
            float off; string where = "no sun or no sky"; IwSky.Apply();
            Check(n + "the sun or moon of the sky stands where the light comes from (C4G-1)", RenderSettings.sun != null && RenderSettings.skybox != null &&
                  IwWorldBuilder.SkySunOk(RenderSettings.skybox, ts, Quaternion.LookRotation(-RenderSettings.sun.transform.forward).eulerAngles.y, out off, out where), where);

            if (ts.day)
            {
                var glow = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(r => IwEditorUtil.PathOf(r.transform).StartsWith(IwWorldBuilder.WorldRootName + "/", StringComparison.Ordinal)).SelectMany(r => r.sharedMaterials.Where(m => m != null).Select(m => new { r, m, clean = IwMaterialBuilder.CleanName(m.name) }))
                    .Where(x => IwWorldConfig.DayDarkWindows.Any(w => x.clean == w || x.clean == w + "_Day") || IwWorldConfig.DayNoEmissionPrefixes.Any(q => x.clean.StartsWith(q, StringComparison.Ordinal)) && x.m.IsKeywordEnabled("_EMISSION")).ToList();
                Check(n + "no window, lamp or lamp-lit board is lit by day (C4G-4, C4G-7)", glow.Count == 0, glow.Count + (glow.Count > 0 ? " slots: " + string.Join(", ", glow.Select(x => x.r.name + " " + x.m.name).Distinct().Take(6).ToArray()) : " slots"));
            }

            // ---- bake state
            var maps = LightmapSettings.lightmaps;
            if (maps == null || maps.Length == 0) Warn(n + "not baked yet (no lightmaps): run IwWorldBuilder.Bake" + ts.name + "Batch");
            else
            {
                int big = maps.Count(m => m.lightmapColor != null && (m.lightmapColor.width > IwWorldConfig.LightmapMaxSize || m.lightmapColor.height > IwWorldConfig.LightmapMaxSize));
                Check(n + "lightmap pages <= " + IwWorldConfig.LightmapMaxSize, big == 0, maps.Length + " pages, " + big + " too big");
                bool anyMask = maps.Any(m => m.shadowMask != null);
                bool anyMixed = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Any(l => l.lightmapBakeType == LightmapBakeType.Mixed);
                anyMixed &= IwWorldBuilder.MixedMode(ts) == MixedLightingMode.Shadowmask;            // by day only the bounced light is baked (FR-593)
                Check(n + "shadowmask written iff active Mixed lamps", anyMask == anyMixed, "shadowmask " + anyMask + ", Mixed " + anyMixed);
                IwEditorUtil.BindLightingNow();
                var unbaked = UnbakedLights();
                Check(n + "every baked light and probe has bake output", unbaked.Count == 0, unbaked.Count == 0 ? "all" : unbaked.Count + " without: " + string.Join(", ", unbaked.Take(8).ToArray()));
            }

            // ---- light in the town (graphics loop r1)
            var src = GameObject.Find(IwWorldBuilder.LightsRootName + "/" + IwWorldBuilder.SourcesRootName);
            int srcN = src != null ? src.GetComponentsInChildren<Light>(true).Length : 0;
            Check(n + "windows, signs, machines and doors give light", src != null && (ts.lampsOn ? srcN >= 40 : srcN == 0), src == null ? "no group" : srcN + " baked sources");
            var fxRoot = GameObject.Find(IwWorldBuilder.WorldRootName + "/" + IwWorldBuilder.GroundFxRootName);
            Check(n + "contact shadows on the ground", fxRoot != null && fxRoot.transform.Find("ContactShadows") != null && fxRoot.transform.Find("ContactShadows").childCount > 20, fxRoot == null ? "missing" : "present");
            if (maps != null && maps.Length > 0)
            {
                int looked; var black = IwWorldBuilder.BlackProbes(IwLayout.Load(), 12f, out looked);
                Check(n + "no black light probes beside the roads", looked > 0 && black.Count <= looked * 0.01f, black.Count + " of " + looked);
            }

            CheckPerf(n, IwWorldConfig.ScenePath(ts));
            var bare = IwWorldBuilder.PropsWithoutSwaps();
            Check(n + "kit props wear the materials of Prop_Instances.json", bare != null && bare.Count == 0, bare == null ? "no World/Kit" : bare.Count + " without" + (bare.Count > 0 ? " (IwWorldBuilder.PatchPropsBatch): " + string.Join(", ", bare.Take(8).Select(g => g.name).ToArray()) : ""));

            // ---- walkability
            Physics.SyncTransforms();
            CheckStart(n);
            foreach (var sp in UnityEngine.Object.FindObjectsByType<IwSpawnPoint>(FindObjectsSortMode.None))
            {
                bool real; var g = IwWorldBuilder.GroundAt(new Vector2(sp.transform.position.x, sp.transform.position.z), out real, sp.transform.position.y + 2f);
                Check(n + "ground under spawn " + sp.id, g != null, g == null ? "none" : F(g.Value) + (real ? "" : " (safety floor)"));
                if (g != null && !real) Warn(n + "spawn " + sp.id + " stands on the safety floor only");
            }
            IwLayout L = null;
            try { L = IwLayout.Load(); } catch (Exception e) { Warn("layout not readable: " + e.Message); }
            if (L != null)
                foreach (var route in L.WalkRoutes()) CheckRoute(n, route.Key, route.Value);

            CheckTown(n, L);

            // ---- materials
            int defaultMats = 0, nullMats = 0;
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in r.sharedMaterials) { if (m == null) nullMats++; else if (m.name.StartsWith("Default-")) defaultMats++; }
            if (nullMats + defaultMats > 0) Warn(n + nullMats + " empty and " + defaultMats + " default material slots");
        }

        /// <summary>Half a car (0.9 m), its mirror and the player's radius (0.3 m) fit into this distance from a driving line.</summary>
        public const float StartClear = 1.5f;

        /// <summary>FR 07-1: a new game starts where the Player object of the scene stands, so that object is measured, not the layout's spawn.</summary>
        static void CheckStart(string n)
        {
            var rt = GameObject.Find(IwWorldBuilder.RuntimeRootName);
            var player = rt != null ? rt.transform.Find("Player") : null;
            var graph = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            string at = ""; float d = player != null && graph != null && graph.SegCount > 0 ? DrivingLineDistance(graph, player.position, out at) : 0f;
            Check(n + "the Player stands " + F(StartClear) + " m or more from every driving line", d >= StartClear, player == null ? "no Player" : graph == null || graph.SegCount == 0 ? "no lane graph" : F(d) + " m from " + at);
        }

        /// <summary>Distance on the ground plane from a point to the nearest driving line; `at` = the segment. MaxValue for an empty graph.</summary>
        public static float DrivingLineDistance(IwLaneGraph graph, Vector3 pos, out string at)
        {
            float best = float.MaxValue; at = "";
            var p = new Vector2(pos.x, pos.z);
            foreach (var seg in graph.segs)
                for (int i = seg.ptStart + 1; i < seg.ptStart + seg.ptCount; i++)
                {
                    var a = new Vector2(graph.pts[i - 1].x, graph.pts[i - 1].z); var ab = new Vector2(graph.pts[i].x, graph.pts[i].z) - a;
                    float t = ab.sqrMagnitude > 1e-9f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude) : 0f;
                    float d = (p - (a + ab * t)).magnitude;
                    if (d < best) { best = d; at = seg.id; }
                }
            return best;
        }

        /// <summary>What the renderer may skip (IwWorldBuilder.Perf.cs): occlusion data present, flat chunks without shadows, zero-intensity street
        /// probes gone.</summary>
        static void CheckPerf(string n, string scenePath)
        {
            int kb; string occlusion = OcclusionProblem(scenePath, out kb);
            Check(n + "occlusion data", occlusion == null, occlusion ?? kb + " KB");
            var casting = new List<string>(); int flat = 0;
            foreach (var chunk in IwWorldBuilder.ChunksOf(UnityEngine.SceneManagement.SceneManager.GetActiveScene()))
                foreach (var r in chunk.GetComponentsInChildren<MeshRenderer>(true))
                    if (IwWorldBuilder.IsFlat(chunk.name, r.name)) { flat++; if (r.shadowCastingMode != ShadowCastingMode.Off) casting.Add(r.name); }
            Check(n + "flat chunks cast no shadow", flat > 0 && casting.Count == 0, flat + " flat renderers" + (casting.Count > 0 ? ", casting: " + string.Join(", ", casting.Take(6).ToArray()) + " (IwWorldBuilder.PatchPerfBatch)" : ""));
            var far = new List<string>(); int fars = 0;
            foreach (var chunk in IwWorldBuilder.ChunksOf(UnityEngine.SceneManagement.SceneManager.GetActiveScene()))
                foreach (var r in chunk.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (IwWorldBuilder.WantsFar(r.name)) { fars++; var g = r.GetComponent<LODGroup>(); var t = r.transform.Find(r.name + IwWorldBuilder.FarSuffix); if (g == null || g.lodCount != 2 || t == null || t.GetComponent<MeshFilter>().sharedMesh == null) far.Add(r.name); }
                    else if (IwWorldBuilder.WantsCells(r.name)) { fars++; if (r.enabled || r.transform.childCount == 0) far.Add(r.name); }
                }
            Check(n + "far versions and roof cells", fars > 0 && far.Count == 0, fars + " renderers" + (far.Count > 0 ? ", missing: " + string.Join(", ", far.Take(6).ToArray()) + " (IwWorldBuilder.PatchPerfBatch)" : ""));
            var levels = new List<string>(); int things = 0;
            foreach (var chunk in IwWorldBuilder.ChunksOf(UnityEngine.SceneManagement.SceneManager.GetActiveScene())) { int k; levels.AddRange(IwWorldBuilder.LodProblems(chunk, out k)); things += k; }
            Check(n + "things with levels of detail in the chunks", levels.Count == 0, things + " things" + (levels.Count > 0 ? "; " + string.Join("; ", levels.Take(6).ToArray()) : ""));
            var plants = new List<string>(); int weeds = 0;
            foreach (var chunk in IwWorldBuilder.ChunksOf(UnityEngine.SceneManagement.SceneManager.GetActiveScene()))
                foreach (var r in chunk.GetComponentsInChildren<MeshRenderer>(true)) if (r.name.StartsWith("Nature_Weeds", StringComparison.Ordinal)) { weeds++; var w = IwWorldBuilder.PlantLightProblem(r); if (w != null) plants.Add(w); }
            Check(n + "weeds and shrubs take the light above the ground round themselves (FR-550, FR-551)", weeds > 0 && plants.Count == 0, weeds + " renderers" + (plants.Count > 0 ? ", " + plants.Count + " wrong: " + string.Join(", ", plants.Take(6).ToArray()) + " (IwWorldBuilder.PatchPerfBatch)" : ""));
            var machines = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects().Where(g => g.name == IwWorldBuilder.WorldRootName).SelectMany(g => IwWorldBuilder.Machines(g.transform)).ToList();
            var free = machines.Where(IwWorldBuilder.BackIsFree).ToList(); var glow = free.Where(m => !IwWorldBuilder.HasMachineLight(m)).Select(m => m.name).ToList();
            Check(n + "vending machines with a back that can be seen have a light of their own there (FR-553)", glow.Count == 0, free.Count + " of " + machines.Count + " stand free" + (glow.Count > 0 ? ", without: " + string.Join(", ", glow.ToArray()) + " (IwWorldBuilder.PatchPerfBatch)" : ""));
            var trees = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects().Where(g => g.name == IwWorldBuilder.WorldRootName).SelectMany(g => IwWorldBuilder.TreesOverLight(g.transform)).ToList();
            var even = trees.Select(IwWorldBuilder.TreeLightProblem).Where(w => w != null).ToList();
            Check(n + "street trees beside a phone box or a drinks machine are lit from below, not evenly (FR-650)", trees.Count > 0 && even.Count == 0, trees.Count + " trees" + (even.Count > 0 ? ", " + string.Join(", ", even.ToArray()) + " (IwWorldBuilder.PatchPerfBatch)" : ""));
            int idle = UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsInactive.Include, FindObjectsSortMode.None).Count(p => p.intensity <= 0f);
            Check(n + "no reflection probe with intensity 0", idle == 0, idle);
        }

        /// <summary>Kit prefabs on the layers SmallProp and LowProp (IwDrawDistance): exactly those IwWorldBuilder.KitLayer names, and never an object with a collider.</summary>
        static void CheckKitLayers()
        {
            foreach (var l in new[] { new KeyValuePair<int, string>(IwDrawDistance.SmallPropLayer, IwDrawDistance.SmallPropLayerName), new KeyValuePair<int, string>(IwDrawDistance.LowPropLayer, IwDrawDistance.LowPropLayerName) })
                Check("layer " + l.Key + " = " + l.Value, LayerMask.LayerToName(l.Key) == l.Value, LayerMask.LayerToName(l.Key));
            var wrong = new List<string>(); int small = 0, low = 0;
            foreach (var path in IwWorldBuilder.KitPrefabFiles())
            {
                var pf = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (pf == null) continue;
                int layer = IwWorldBuilder.KitLayer(pf);
                if (layer == IwDrawDistance.SmallPropLayer) small++; else if (layer == IwDrawDistance.LowPropLayer) low++;
                foreach (var r in pf.GetComponentsInChildren<MeshRenderer>(true))
                {
                    int has = r.gameObject.layer, want = r.GetComponent<Collider>() == null ? layer : 0;
                    if (has != want && (want != 0 || has == IwDrawDistance.SmallPropLayer || has == IwDrawDistance.LowPropLayer)) { wrong.Add(pf.name); break; }
                }
            }
            Check("small kit prefabs on the layers " + IwDrawDistance.SmallPropLayerName + " / " + IwDrawDistance.LowPropLayerName + ", no collider on them", small > 0 && low > 0 && wrong.Count == 0, small + " / " + low + (wrong.Count > 0 ? ", wrong: " + string.Join(", ", wrong.Take(8).ToArray()) + " (IwWorldBuilder.PatchPerfBatch)" : ""));
        }

        /// <summary>Town sound layer (phase T, Design/TownAudio/PLAN.md): exactly one IwTownSoundscape under IwatsukiRuntime/Audio, a profile
        /// with every clip present, routed to the Beds / Positional groups of the scene's mixer, a bell anchor at em_bell, one hotspot per
        /// layout `cicadas` emitter (max 2), no AudioListener under it (audio rule 3), no AudioSource with a spatializer, voice cap 7.</summary>
        static void CheckTown(string n, IwLayout L)
        {
            var all = UnityEngine.Object.FindObjectsByType<IwTownSoundscape>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            Check(n + "exactly one IwTownSoundscape", all.Length == 1, all.Length);
            if (all.Length != 1) return;
            var sc = all[0];
            var parent = sc.transform.parent;
            Check(n + "town under IwatsukiRuntime/Audio", parent != null && parent.name == "Audio" && parent.parent != null && parent.parent.name == IwWorldBuilder.RuntimeRootName,
                  parent == null ? "root" : parent.name);
            Check(n + "town no AudioListener under it (audio rule 3)", sc.GetComponentsInChildren<AudioListener>(true).Length == 0, sc.GetComponentsInChildren<AudioListener>(true).Length);
            int spat = 0; foreach (var a in sc.GetComponentsInChildren<AudioSource>(true)) if (a.spatialize) spat++;
            Check(n + "town no spatializer (audio rule 8)", spat == 0, spat);
            var root = sc.audioRoot;
            Check(n + "town mixer groups " + sc.bedsGroup + " / " + sc.positionalGroup,
                  root != null && root.mixer != null && root.Group(sc.bedsGroup) != null && root.Group(sc.positionalGroup) != null && root.Group(sc.bedsGroup).name == sc.bedsGroup && root.Group(sc.positionalGroup).name == sc.positionalGroup,
                  root == null ? "no FtfAudioRoot" : root.mixer == null ? "no mixer" : "checked");
            Check(n + "town Bed2D preset", sc.bedPreset != null, sc.bedPreset != null ? sc.bedPreset.name : "null");
            Check(n + "town listener wired", sc.listener != null && sc.listener.GetComponent<AudioListener>() != null, sc.listener != null ? sc.listener.name : "null");
            var p = sc.profile;
            Check(n + "town profile", p != null, p != null ? p.name + (p.placeholder ? " [placeholder data]" : "") : "null");
            int hs = sc.hotspotAnchors != null ? sc.hotspotAnchors.Count(t => t != null) : 0;
            int voices = IwTownSoundscape.PlannedMaxVoices(p, hs);
            Check(n + "town voices <= " + IwTownSoundscape.MaxVoices, voices <= IwTownSoundscape.MaxVoices, voices);
            if (L != null)
            {
                int cic = L.EmittersOf("cicadas").Count, bells = L.EmittersOf("bell").Count;
                Check(n + "town hotspots = layout cicadas emitters (max " + IwWorldBuilder.MaxTownHotspots + ")", hs == Mathf.Min(cic, IwWorldBuilder.MaxTownHotspots), hs + " of " + cic);
                Check(n + "town bell anchor at the layout bell emitter", bells == 0 ? sc.bellAnchor == null : sc.bellAnchor != null && (sc.bellAnchor.position - L.EmittersOf("bell")[0].pos).magnitude < 0.01f,
                      sc.bellAnchor != null ? sc.bellAnchor.name : "none");
            }
            if (p == null) return;
            int missing = 0, total = 0;
            var names = new List<string>();
            foreach (var sp in p.species ?? new IwTownSoundProfile.Species[0])
            {
                if (sp == null) continue;
                total++; if (!sp.HasClip) { missing++; names.Add(sp.id); }
                if (sp.atHotspots && sp.HotspotClip == null) Warn(n + "town species " + sp.id + " may play at hotspots but has no clip");
            }
            total += 2;
            if (p.bellClip == null) { missing++; names.Add("bell"); }
            if (p.chimeClip == null) { missing++; names.Add("chime"); }
            foreach (var k in p.hums) { total++; if (k.clip == null) { missing++; names.Add(k.id); } }
            Check(n + "town clips present", missing == 0, (total - missing) + " of " + total + (missing > 0 ? ", missing: " + string.Join(", ", names.ToArray()) : ""));
            Check(n + "town profile is the one of town_sound.json (else run BuildTownProfileBatch)", IwWorldBuilder.TownProfileCurrent(), p.name);
            if (p.bellTimes == null || p.bellTimes.Length == 0) Warn(n + "town: no bell times");
            if (p.chimeTimes == null || p.chimeTimes.Length == 0) Warn(n + "town: no chime times");
        }

        /// <summary>Walkability of one layout walk route: ground every 2 m, steps, boundary crossings, and a CharacterController-sized capsule
        /// sweep (radius 0.3, height 1.8, lifted 0.35 m over the ground for kerbs) whose every blocking hit is a FAIL (fix 2026-12-09: kit
        /// bounding boxes made invisible walls under signal arms). Hits on near-horizontal surfaces (ground, steps, kerb tops) are ignored.</summary>
        static void CheckRoute(string n, string key, List<Vector2> route)
        {
            var samples = IwLayout.Sample(route, 2f);
            int none = 0, safety = 0, steps = 0, crossings = 0; float? prev = null; Vector3 prevP = Vector3.zero; var stepAt = new List<string>();
            var blocked = new SortedDictionary<string, string>(StringComparer.Ordinal);
            float r = IwWorldConfig.SweepRadius, lift = IwWorldConfig.SweepLift, hh = IwWorldConfig.SweepHeight;
            for (int i = 0; i < samples.Count; i++)
            {
                var p = samples[i].Key; bool real; var g = IwWorldBuilder.GroundAt(p, out real);
                if (g == null) { none++; prev = null; continue; }
                if (!real) safety++;
                var cur = new Vector3(p.x, g.Value, p.y);
                // capsule from lift to the full height over this sample's ground: overlap at the sample ...
                Vector3 bot = cur + Vector3.up * (lift + r), top = cur + Vector3.up * Mathf.Max(lift + r, hh - r);
                foreach (var c in Physics.OverlapCapsule(bot, top, r, ~0, QueryTriggerInteraction.Ignore))
                    if (Blocks(c, null)) Note(blocked, c, cur);
                if (prev != null)
                {
                    if (Mathf.Abs(g.Value - prev.Value) > 0.35f) { steps++; if (stepAt.Count < 5) stepAt.Add("(" + F(p.x) + ", " + F(p.y) + ")"); }
                    var a = prevP + Vector3.up; var b = cur + Vector3.up;
                    foreach (var h in Physics.RaycastAll(a, (b - a).normalized, (b - a).magnitude, ~0, QueryTriggerInteraction.Ignore))
                        if (IwWorldBuilder.IsBoundaryWall(h.collider)) { crossings++; break; }
                    // ... and swept from the previous sample (at the higher of the two grounds, so a kerb is not a wall)
                    float gy = Mathf.Max(prev.Value, g.Value);
                    Vector3 from = new Vector3(prevP.x, gy, prevP.z), to = new Vector3(cur.x, gy, cur.z), d = to - from;
                    if (d.magnitude > 1e-3f)
                        foreach (var h in Physics.CapsuleCastAll(from + Vector3.up * (lift + r), from + Vector3.up * Mathf.Max(lift + r, hh - r), r, d.normalized, d.magnitude, ~0, QueryTriggerInteraction.Ignore))
                            if (Blocks(h.collider, h)) Note(blocked, h.collider, h.point == Vector3.zero ? from : h.point);
                }
                prev = g; prevP = cur;
            }
            string tag = n + key + " ";
            Check(tag + "ground under the route (" + samples.Count + " samples every 2 m)", none == 0, none + " without ground");
            Check(tag + "crosses no boundary", crossings == 0, crossings);
            Check(tag + "capsule sweep r " + F(r) + " h " + F(hh) + " unblocked", blocked.Count == 0,
                  blocked.Count == 0 ? "0 blocking colliders" : blocked.Count + " blocking colliders: " + string.Join("; ", blocked.Take(12).Select(k => k.Key + " at " + k.Value).ToArray()));
            if (safety > 0) Warn(tag + safety + " of " + samples.Count + " samples stand on the safety floor only (chunks missing or with gaps)");
            if (steps > 0) Warn(tag + steps + " steps > 0.35 m (CharacterController step 0.3): " + string.Join(" ", stepAt.ToArray()));
        }

        /// <summary>A hit that would stop the walker: not the safety floor, not a trigger, not a walkable near-horizontal face (sweep hits only).</summary>
        static bool Blocks(Collider c, RaycastHit? h)
        {
            if (c == null || c.isTrigger || c.name == "SafetyGround" || c.GetComponentInParent<IwWalker>() != null || c.GetComponentInParent<CharacterController>() != null) return false;
            if (h.HasValue && h.Value.normal.y > 0.7f) return false;
            return true;
        }

        static void Note(SortedDictionary<string, string> blocked, Collider c, Vector3 at)
        {
            string path = c.name; for (var t = c.transform.parent; t != null && path.Length < 80; t = t.parent) path = t.name + "/" + path;
            if (!blocked.ContainsKey(path)) blocked[path] = "(" + F(at.x) + ", " + F(at.y) + ", " + F(at.z) + ")";
        }

        // ---- FR FIX7: shared shadow casters, prints of a build, distance of low things
        /// <summary>A small town in a scene of its own: two scenes with the same house share one caster (FR-420); another mesh, another material or a killed build is noticed (FR-421).</summary>
        static void CheckCasters()
        {
            foreach (var d in new[] { new Vector2(200f, 100f), new Vector2(120f, 60f), new Vector2(60f, 60f), new Vector2(0f, 0f) })     // High, Medium, Low, no limit
                Check("low things end at " + F(d.y) + " m when small ones end at " + F(d.x) + " m", Mathf.Approximately(IwDrawDistance.LowDistance(d.x), d.y), F(IwDrawDistance.LowDistance(d.x)));
            var solid = new[] { new Material(Shader.Find("Standard")) { name = "a" }, new Material(Shader.Find("Standard")) { name = "b" } }; var made = new List<Mesh>();
            Func<float, int, string, Dictionary<string, Mesh>, string> town = (height, queue, name, casters) =>
            {
                var scene = EditorSceneManager.NewPreviewScene(); var world = new GameObject(IwWorldBuilder.WorldRootName); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(world, scene);
                var chunks = new GameObject("Chunks").transform; chunks.SetParent(world.transform, false); var house = new GameObject("b_test"); house.transform.SetParent(chunks, false);
                var m = new Mesh { vertices = new[] { Vector3.zero, Vector3.right, new Vector3(0f, height, 0f), Vector3.forward }, normals = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up }, subMeshCount = 2 }; made.Add(m);
                m.SetTriangles(new[] { 0, 1, 2 }, 0); m.SetTriangles(new[] { 1, 2, 3 }, 1); solid[1].renderQueue = queue;
                house.AddComponent<MeshFilter>().sharedMesh = m; house.AddComponent<MeshRenderer>().sharedMaterials = solid; GameObjectUtility.SetStaticEditorFlags(house, StaticEditorFlags.BatchingStatic);
                int n = IwShadowMerge.Merge(scene, casters, true); string print = n + ": " + IwShadowMerge.Print(scene); EditorSceneManager.ClosePreviewScene(scene); return print;
            };
            var all = new Dictionary<string, Mesh>(); string old = IwShadowMerge.Records; IwShadowMerge.Records = "Temp/IwShadowCastersTest"; if (Directory.Exists(IwShadowMerge.Records)) Directory.Delete(IwShadowMerge.Records, true);
            try
            {
                string one = town(3f, -1, "one", all), two = town(3f, -1, "two", all); int same = all.Count;
                Check("two scenes with the same house share its shadow caster", one.StartsWith("1: ", StringComparison.Ordinal) && one == two && same == 1 && all.Values.All(m => (m.hideFlags & HideFlags.DontSave) == HideFlags.DontSave), one + " / " + two + ", " + same + " meshes, flags " + all.Values.First().hideFlags);
                string higher = town(4f, -1, "one", all), holes = town(3f, (int)RenderQueue.AlphaTest, "one", all);
                Check("another mesh or material gives another print", higher != one && holes != one && higher != holes, higher + " / " + holes);
                var now = new Dictionary<string, string> { { "s", one } }; Func<string, bool, List<string>> build = (print, ok) =>
                {
                    File.WriteAllText(IwShadowMerge.Open + "/s.txt", print); return IwShadowMerge.Built("test", now, ok);
                };
                bool first = IwShadowMerge.Changed("test", now); int bad = build(one, true).Count; bool again = IwShadowMerge.Changed("test", now); bad += IwShadowMerge.Built("test", now, true).Count;      // the second build kept the scene
                now["s"] = higher; bool other = IwShadowMerge.Changed("test", now); int kept = IwShadowMerge.Built("test", now, true).Count;      // a build that kept the old casters all the same
                now["s"] = one; IwShadowMerge.Changed("test", now); bool killed = IwShadowMerge.Changed("test", now);                              // no Built: the build was killed
                Check("the cache of a build is used only when its casters are the prepared ones", first && !again && other && killed && bad == 0 && kept == 1, "first " + first + ", unchanged " + again + ", changed " + other + ", killed " + killed + ", old casters found " + kept);
                // R4_build: the file of the casters is made again (deleted, or other casters in between): the same meshes, the same print, but other ids
                now["s"] = one; string file = IwShadowMerge.SharedFile; IwShadowMerge.SharedFile = "Assets/ShadowCastersTest.asset"; AssetDatabase.DeleteAsset(IwShadowMerge.SharedFile);
                Func<string> store = () => { var set = new Dictionary<string, Mesh>(); town(3f, -1, "one", set); IwShadowMerge.Store(set); return IwShadowMerge.Ids(); };
                try
                {
                    string a = store(); IwShadowMerge.Changed("ids", now); File.WriteAllText(IwShadowMerge.Open + "/s.txt", one); IwShadowMerge.Built("ids", now, true); string b = store(); bool sameFile = !IwShadowMerge.Changed("ids", now); IwShadowMerge.Built("ids", now, true);
                    AssetDatabase.DeleteAsset(IwShadowMerge.SharedFile); string c = store(); bool newFile = IwShadowMerge.Changed("ids", now); IwShadowMerge.Built("ids", now, true);
                    Check("casters in a file that was made again: the scenes of the last build are not used", a == b && a != c && sameFile && newFile, a + " / " + b + " / " + c + ", same file " + sameFile + ", new file " + newFile);
                }
                finally { AssetDatabase.DeleteAsset(IwShadowMerge.SharedFile); IwShadowMerge.SharedFile = file; }
            }
            finally
            {
                if (Directory.Exists(IwShadowMerge.Records)) Directory.Delete(IwShadowMerge.Records, true); IwShadowMerge.Records = old;
                foreach (var m in all.Values.Concat(made)) UnityEngine.Object.DestroyImmediate(m); foreach (var m in solid) UnityEngine.Object.DestroyImmediate(m);
            }
        }

        /// <summary>IwMeshTrim takes away only what no shader reads (FR-426): its table against the sources of the shaders, and a mesh with and without need of its tangents and lightmap coordinates.</summary>
        static void CheckTrim()
        {
            string wrong = "";
            foreach (var s in IwMeshTrim.Shaders)
            {
                var shader = Shader.Find(s.Key); string path = AssetDatabase.GetAssetPath(shader); if (shader == null) { wrong += s.Key + " is gone; "; continue; }
                if (!path.StartsWith("Assets/", StringComparison.Ordinal)) continue;               // Standard: both only behind the keywords and LIGHTMAP_ON
                string code = System.Text.RegularExpressions.Regex.Replace(File.ReadAllText(path), "//[^\n]*", "");
                string always = s.Value && code.Contains("shader_feature_local _NORMALMAP") ? System.Text.RegularExpressions.Regex.Replace(code, "#ifdef _NORMALMAP[^#]*#endif", "") : code;      // what is there without a normal map
                if (System.Text.RegularExpressions.Regex.IsMatch(always, @"tangent|UnpackNormal|UnpackScaleNormal|\bo\.Normal\s*=(?!\s*s\.Normal)", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) wrong += s.Key + " reads tangents; ";      // a surface shader that writes o.Normal does (R4B-1)
                if (System.Text.RegularExpressions.Regex.IsMatch(code, "texcoord1|uv2_|uv1_", System.Text.RegularExpressions.RegexOptions.IgnoreCase)) wrong += s.Key + " reads the second coordinates; ";
            }
            Check("the shaders whose meshes lose vertex data in a player do not read it", wrong == "", wrong == "" ? IwMeshTrim.Shaders.Count + " shaders" : wrong);
            var go = new GameObject("trim_test") { hideFlags = HideFlags.HideAndDontSave }; var plain = new Material(Shader.Find("Standard")); var bumpy = new Material(Shader.Find("Standard")); bumpy.EnableKeyword("_NORMALMAP"); var other = new Material(Shader.Find("Iwatsuki/LightPool"));
            var three = new[] { Vector3.zero, Vector3.up, Vector3.right }; var flat = new Vector2[3];
            var m = new Mesh { vertices = three, normals = three, tangents = new Vector4[3], uv = flat, uv2 = flat }; m.SetTriangles(new[] { 0, 1, 2 }, 0); Mesh c = null;
            try
            {
                go.AddComponent<MeshFilter>().sharedMesh = m; var r = go.AddComponent<MeshRenderer>(); GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic);
                Func<Material, IwMeshTrim.Drop> with = x => { r.sharedMaterials = new[] { plain, x }; return IwMeshTrim.Unused(r); }; const IwMeshTrim.Drop both = IwMeshTrim.Drop.Tangents | IwMeshTrim.Drop.Lightmap;
                var a = with(plain); var b = with(bumpy); var o = with(other); GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic | StaticEditorFlags.ContributeGI); r.receiveGI = ReceiveGI.Lightmaps; var lit = with(plain); GameObjectUtility.SetStaticEditorFlags(go, 0); var moves = with(plain);
                Check("a static mesh keeps the tangents of a normal map and the coordinates of a lightmap, and only those", a == both && b == IwMeshTrim.Drop.Lightmap && lit == IwMeshTrim.Drop.Tangents && o == IwMeshTrim.Drop.None && moves == IwMeshTrim.Drop.None, a + " / " + b + " / " + lit + " / " + o + " / " + moves);
                c = IwMeshTrim.Copy(m, both);
                Check("the trimmed copy lacks nothing else", !c.HasVertexAttribute(VertexAttribute.Tangent) && !c.HasVertexAttribute(VertexAttribute.TexCoord1) && c.HasVertexAttribute(VertexAttribute.Normal) && c.HasVertexAttribute(VertexAttribute.TexCoord0) && c.vertexCount == 3 && c.GetIndexCount(0) == 3 && m.HasVertexAttribute(VertexAttribute.Tangent), string.Join(", ", c.GetVertexAttributes().Select(x => x.attribute.ToString())));
            }
            finally { foreach (var x in new UnityEngine.Object[] { go, plain, bumpy, other, m, c }) if (x != null) UnityEngine.Object.DestroyImmediate(x); }
            CheckCoordinates();
        }

        /// <summary>C9D-1, FR-755: the marks on walls are drawn at 2500, so that they get the shadow of the wall, and Unity leaves them there when it imports the file (it put
        /// Standard's back to 3000 without a word: the repair of FR-731 was in no picture).</summary>
        static void CheckMarks()
        {
            string wrong = ""; int n = 0;
            foreach (var g in AssetDatabase.FindAssets("WallMarks t:Material", new[] { IwWorldConfig.MaterialsDir }))
            {
                string path = AssetDatabase.GUIDToAssetPath(g); AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate); var m = AssetDatabase.LoadAssetAtPath<Material>(path); n++;
                if (m.shader.name != "Iwatsuki/WallMark" || m.renderQueue != (int)RenderQueue.GeometryLast || !File.ReadAllText(path).Contains("m_CustomRenderQueue: " + (int)RenderQueue.GeometryLast)) wrong += m.name + ": " + m.shader.name + " at " + m.renderQueue + "; ";
            }
            Check("marks on walls lie in the shade like the wall", n >= 2 && wrong == "", wrong == "" ? n + " materials at " + (int)RenderQueue.GeometryLast : wrong);
        }

        /// <summary>R4B-2, FR-502: the texture coordinates of a player lie near 0, moved by whole repeats of every texture on the piece, and only where the shader repeats.</summary>
        static void CheckCoordinates()
        {
            string wrong = "";
            foreach (var n in IwMeshTrim.Repeating)
            {
                string path = AssetDatabase.GetAssetPath(Shader.Find(n)); if (!path.StartsWith("Assets/", StringComparison.Ordinal)) continue;
                string code = System.Text.RegularExpressions.Regex.Replace(File.ReadAllText(path), "//[^\n]*", ""); code = System.Text.RegularExpressions.Regex.Replace(code, @"float2 uv_MainTex;|tex2D\(_\w+, IN\.uv_MainTex\)", "");
                if (code.Contains("uv_MainTex") || code.IndexOf("texcoord", StringComparison.OrdinalIgnoreCase) >= 0) wrong += n + " uses the coordinates for more than reading a texture; ";
            }
            var all = AssetDatabase.FindAssets("t:Material", new[] { IwWorldConfig.Root + "/Materials" }).Select(AssetDatabase.GUIDToAssetPath).Select(AssetDatabase.LoadAssetAtPath<Material>).Where(x => x != null).GroupBy(x => x.name).ToDictionary(x => x.Key, x => x.First()); int twins = 0;
            foreach (var x in all.Values) foreach (var end in new[] { "_Night", "_Late", "_Day" })
            {
                Material own; if (!x.name.EndsWith(end, StringComparison.Ordinal) || !all.TryGetValue(x.name.Substring(0, x.name.Length - end.Length), out own)) continue;
                twins++; if (own.HasProperty("_MainTex") && x.HasProperty("_MainTex") && own.mainTextureScale != x.mainTextureScale) wrong += x.name + " has another scale than " + own.name + "; ";      // swapped at run time
            }
            Check("shaders and materials whose texture coordinates are moved in a player only repeat", wrong == "" && twins > 0, wrong == "" ? IwMeshTrim.Repeating.Length + " shaders, " + twins + " twins" : wrong);

            var tex = new Texture2D(2, 2) { wrapMode = TextureWrapMode.Repeat }; var edge = new Texture2D(2, 2) { wrapMode = TextureWrapMode.Clamp }; var go = new GameObject("uv_test") { hideFlags = HideFlags.HideAndDontSave };
            Func<string, Texture, float, Material> mat = (sh, t, scale) => new Material(Shader.Find(sh)) { mainTexture = t, mainTextureScale = new Vector2(scale, scale) };
            var a = mat("Standard", tex, 0.4f); var b = mat("Standard", tex, 0.25f); var clamp = mat("Standard", edge, 1f); var pane = mat("Iwatsuki/Window", tex, 1f);
            // four pieces: 0 with a, 1 with a and b (they share a corner), 2 with the clamped texture, 3 with the window; and 4 near 0
            var uv = new List<Vector2>(); foreach (float u in new[] { 361.239f, 361.239f, 300f, 300f, 0.3f }) { uv.Add(new Vector2(u, -170.02f)); uv.Add(new Vector2(u + 0.106f, -170.02f)); uv.Add(new Vector2(u, -169.9f)); uv.Add(new Vector2(u + 0.106f, -169.9f)); }
            for (int i = 16; i < 20; i++) uv[i] = new Vector2(uv[i].x, 0.5f);
            var m = new Mesh { vertices = uv.Select(x => new Vector3(x.x, x.y, 0f)).ToArray(), uv = uv.ToArray(), subMeshCount = 4 }; Func<int, int[]> quad = k => new[] { 4 * k, 4 * k + 2, 4 * k + 1, 4 * k + 1, 4 * k + 2, 4 * k + 3 };
            m.SetTriangles(quad(0).Concat(quad(1).Take(3)).Concat(quad(4)).ToArray(), 0); m.SetTriangles(quad(1).Skip(3).ToArray(), 1); m.SetTriangles(quad(2), 2); m.SetTriangles(quad(3), 3);
            try
            {
                var mats = new[] { a, b, clamp, pane }; var at = IwMeshTrim.Rebased(m, mats); string said = ""; var off = new Vector2[5]; bool together = true;
                for (int k = 0; k < 5; k++) { off[k] = uv[4 * k] - at[4 * k]; for (int i = 1; i < 4; i++) together &= (uv[4 * k + i] - at[4 * k + i] - off[k]).magnitude < 1e-3f; said += off[k].x + "," + off[k].y + "  "; }
                Func<float, float, bool> whole = (x, step) => Mathf.Abs(x / step - Mathf.Round(x / step)) < 1e-4f;
                bool repeats = whole(off[0].x, 5f) && whole(off[0].y, 5f) && whole(off[1].x, 20f) && whole(off[1].y, 20f), stay = off[2] == Vector2.zero && off[3] == Vector2.zero && off[4] == Vector2.zero;
                float before = IwMeshTrim.Error(uv.Take(8).ToArray()), after = IwMeshTrim.Error(at.Take(8).ToArray());
                Check("a piece of a street far from the origin is moved by whole repeats, all its corners together, its 16-bit error is gone", together && repeats && stay && before > 0.05f && after < 0.006f, said + "error " + before.ToString("0.000") + " -> " + after.ToString("0.000"));
                go.AddComponent<MeshFilter>().sharedMesh = m; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterials = mats; string loose = IwMeshTrim.Steps(r); GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic); string word = IwMeshTrim.Steps(r); r.sharedMaterials = new[] { pane }; string none = IwMeshTrim.Steps(r);
                Check("only a mesh of a static batch with a texture that repeats gets other coordinates", loose == "" && word == "5,5 4,4 0,0 0,0" && none == "", "'" + loose + "' / '" + word + "' / '" + none + "'");
            }
            finally { foreach (var x in new UnityEngine.Object[] { go, m, a, b, clamp, pane, tex, edge }) if (x != null) UnityEngine.Object.DestroyImmediate(x); }
        }
    }
}
