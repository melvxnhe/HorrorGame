// IwWorldValidate.cs  -  read-only checks of the built (and, when baked, lit) world scenes. No rendering; one `FTF-CHECK <name>: PASS|FAIL`
// line per check, WARN lines for things that are allowed but worth a look, exit code 0 only when nothing FAILs.
//   hard rules: no fog, flat ambient (§10.3), exactly one AudioListener, not under a camera or rig, with FtfListenerFollower (audio rule 3),
//   no light under the player (no flashlight, §10.3 step 13), one FtfLookCamera with FtfRecipeLook + PostProcessLayer, footsteps on the
//   walking rig's FtfHeadBob (audio rule 4), Iwatsuki asmdefs free of LookLab (rule 8 analogue)
//   lighting: lamps on/off per time set, Mixed overlap <= 4 (§10.3 step 10), lightmaps <= 512 when baked (WARN when not baked yet)
//   walkability: ground under every spawn and every 2 m of the walk route, no step over 0.35 m between samples, the route crosses no boundary
//   build settings: both world scenes listed and enabled, after the Look Lab scenes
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
            foreach (var ts in new[] { IwWorldConfig.Evening, IwWorldConfig.Night })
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
            int firstWorld = int.MaxValue, lastLookLab = -1;
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].path.StartsWith("Assets/LookLab/")) lastLookLab = i;
                if (list[i].path.StartsWith("Assets/Iwatsuki/") && i < firstWorld) firstWorld = i;
            }
            foreach (var p in new[] { IwWorldConfig.EveningScenePath, IwWorldConfig.NightScenePath })
                Check("build settings list " + p, list.Any(s => s.path == p && s.enabled), list.Count + " scenes");
            Check("build settings: Look Lab scenes first", lastLookLab < firstWorld, "last Look Lab index " + lastLookLab + ", first world index " + (firstWorld == int.MaxValue ? -1 : firstWorld));
        }

        static void ValidateScene(IwTimeSet ts)
        {
            string n = ts.name + " ";
            // ---- render settings (§10.3 steps 4, 12, 13)
            Check(n + "fog off", !RenderSettings.fog, RenderSettings.fog);
            Check(n + "ambient flat " + IwWorldConfig.Ambient, RenderSettings.ambientMode == AmbientMode.Flat && ((Vector4)(RenderSettings.ambientLight - IwWorldConfig.Ambient)).magnitude < 0.002f,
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
            Check(n + "one IwWalker with CharacterController, head and rig", walkers.Length == 1 && walkers[0].GetComponent<CharacterController>() != null && walkers[0].head != null && walkers[0].walkingRig != null, walkers.Length);
            var looks = UnityEngine.Object.FindObjectsByType<FtfLookCamera>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            Check(n + "one FtfLookCamera with FtfRecipeLook and PostProcessLayer", looks.Length == 1 && looks[0].GetComponent<FtfRecipeLook>() != null && looks[0].GetComponent("PostProcessLayer") != null, looks.Length);
            // PPv2 types stay out of this assembly (no Unity.Postprocessing.Runtime reference): read the field through serialization
            var pv = looks.Length == 1 ? new SerializedObject(looks[0]).FindProperty("postVolume") : null;
            Check(n + "FtfLookCamera.postVolume set", pv != null && pv.objectReferenceValue != null, pv != null && pv.objectReferenceValue != null ? pv.objectReferenceValue.name : "null");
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
            var cams = UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None);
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
            Check(n + "one directional light, Realtime", dirs.Length == 1 && dirs[0].lightmapBakeType == LightmapBakeType.Realtime, dirs.Length);

            // ---- bake state
            var maps = LightmapSettings.lightmaps;
            if (maps == null || maps.Length == 0) Warn(n + "not baked yet (no lightmaps): run IwWorldBuilder.Bake" + ts.name + "Batch");
            else
            {
                int big = maps.Count(m => m.lightmapColor != null && (m.lightmapColor.width > IwWorldConfig.LightmapMaxSize || m.lightmapColor.height > IwWorldConfig.LightmapMaxSize));
                Check(n + "lightmap pages <= " + IwWorldConfig.LightmapMaxSize, big == 0, maps.Length + " pages, " + big + " too big");
                bool anyMask = maps.Any(m => m.shadowMask != null);
                bool anyMixed = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Any(l => l.lightmapBakeType == LightmapBakeType.Mixed);
                Check(n + "shadowmask written iff active Mixed lamps", anyMask == anyMixed, "shadowmask " + anyMask + ", Mixed " + anyMixed);
            }

            // ---- walkability
            Physics.SyncTransforms();
            foreach (var sp in UnityEngine.Object.FindObjectsByType<IwSpawnPoint>(FindObjectsSortMode.None))
            {
                bool real; var g = IwWorldBuilder.GroundAt(new Vector2(sp.transform.position.x, sp.transform.position.z), out real, sp.transform.position.y + 2f);
                Check(n + "ground under spawn " + sp.id, g != null, g == null ? "none" : F(g.Value) + (real ? "" : " (safety floor)"));
                if (g != null && !real) Warn(n + "spawn " + sp.id + " stands on the safety floor only");
            }
            IwLayout L = null;
            try { L = IwLayout.Load(); } catch (Exception e) { Warn("layout not readable: " + e.Message); }
            if (L != null && L.walkRoute.Count > 1)
            {
                var samples = IwLayout.Sample(L.walkRoute, 2f);
                int none = 0, safety = 0, steps = 0, crossings = 0; float? prev = null; Vector3 prevP = Vector3.zero; var stepAt = new List<string>();
                for (int i = 0; i < samples.Count; i++)
                {
                    var p = samples[i].Key; bool real; var g = IwWorldBuilder.GroundAt(p, out real);
                    if (g == null) { none++; prev = null; continue; }
                    if (!real) safety++;
                    var cur = new Vector3(p.x, g.Value, p.y);
                    if (prev != null)
                    {
                        if (Mathf.Abs(g.Value - prev.Value) > 0.35f) { steps++; if (stepAt.Count < 5) stepAt.Add("(" + F(p.x) + ", " + F(p.y) + ")"); }
                        var a = prevP + Vector3.up; var b = cur + Vector3.up;
                        foreach (var h in Physics.RaycastAll(a, (b - a).normalized, (b - a).magnitude, ~0, QueryTriggerInteraction.Ignore))
                            if (IwWorldBuilder.IsBoundaryWall(h.collider)) { crossings++; break; }
                    }
                    prev = g; prevP = cur;
                }
                Check(n + "ground under the walk route (" + samples.Count + " samples every 2 m)", none == 0, none + " without ground");
                Check(n + "walk route crosses no boundary", crossings == 0, crossings);
                if (safety > 0) Warn(n + safety + " of " + samples.Count + " walk-route samples stand on the safety floor only (chunks missing or with gaps)");
                if (steps > 0) Warn(n + steps + " steps > 0.35 m along the walk route (CharacterController step 0.3): " + string.Join(" ", stepAt.ToArray()));
            }

            // ---- materials
            int defaultMats = 0, nullMats = 0;
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                foreach (var m in r.sharedMaterials) { if (m == null) nullMats++; else if (m.name.StartsWith("Default-")) defaultMats++; }
            if (nullMats + defaultMats > 0) Warn(n + nullMats + " empty and " + defaultMats + " default material slots");
        }
    }
}
