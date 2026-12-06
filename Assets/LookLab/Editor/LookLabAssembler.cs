// LookLabAssembler.cs  -  adds the runtime part of the Look Lab to a set scene, idempotently, under ONE root "LookLabRuntime":
//   Viewer (LookLabViewer + CharacterController + Head) with the Walking rig  at pose WalkLiving (grey-box: RoomWide)
//   Rigs/ FtfRig_Sofa, _Desk, _Bed  at poses Sofa, Desk, Bed;  FtfRig_Menu at pose Menu (else WindowView)   (missing pose: warning, rig stays at the start pose)
//   RigSwitcher (FtfRigSwitcher with the 5 rigs, Walking active, FtfScreenFade), RigInput (LookLabRigInput, keys 1-5),
//   TimeOfDay (LookLabTimeOfDay; night = dark presets, §4.2), UiShowcase (LookLabUiShowcase wired to the 5 UI prefabs, menu bound to the Menu rig),
//   DebugOverlay (LookLabDebugOverlay, F1), AudioListener (one, so that rig switches never leave 0 or 2), and the FtfPostVolume prefab if the scene has no volume.
// The scene's own stand-alone camera (the capture camera) is kept in the scene but set INACTIVE. LookCapture finds its camera with
// FindFirstObjectByType<FtfLookCamera>() (active objects only): after assembly it therefore picks up the Walking rig camera, moves it to the
// pose and renders it into its RenderTexture in edit mode, so the Editor capture keeps working (re-enable the old camera and disable
// LookLabRuntime to get exactly the old setup back). Exactly one active Camera / MainCamera / AudioListener results.
// Also sets EditorBuildSettings.scenes: LookLab_Evening (0), LookLab_Night, GreyBox (only those that exist).
// Batch:  LookLab.EditorTools.LookLabAssembler.AssembleEveningBatch / AssembleNightBatch / AssembleGreyBoxBatch / AssembleAllBatch
// Logs FTF-BUILD (actions) and FTF-CHECK (validation); exit 0 = no FAIL line (WARN lines do not fail), 1 otherwise.
// The UI prefab paths are repeated here (LookLab.Editor does not reference FtfLook.UI.Editor); keep in sync with FtfUiBuilder.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace LookLab.EditorTools
{
    public static class LookLabAssembler
    {
        public const string RootName = "LookLabRuntime";
        public const string EveningPath = "Assets/LookLab/Scenes/LookLab_Evening.unity";
        public const string NightPath = "Assets/LookLab/Scenes/LookLab_Night.unity";
        public const string GreyBoxPath = "Assets/LookLab/Scenes/GreyBox.unity";
        const string RigDir = "Assets/FtfLook/Prefabs/Rigs";
        const string UiDir = "Assets/FtfLook/UI/Prefabs";
        const string PostVolumePath = "Assets/FtfLook/Prefabs/FtfPostVolume.prefab";
        const string PresetDir = "Assets/FtfLook/Presets";
        public static readonly string[] RigNames = { "Walking", "Sofa", "Desk", "Bed", "Menu" };
        static readonly string[] PresetNames =
        {
            "WalkingLit", "WalkingDark", "SeatedLit", "SeatedDarkNoGain", "DrowsyBedLit", "DrowsyBedDark", "AwakeBed", "Menu",
        };

        class Result { public int fails, warns; }

        // ------------------------------------------------------------------ entries

        [MenuItem("Tools/LookLab/Assemble Evening Scene")] static void MenuEvening() { Assemble(EveningPath, false); }
        [MenuItem("Tools/LookLab/Assemble Night Scene")] static void MenuNight() { Assemble(NightPath, true); }
        [MenuItem("Tools/LookLab/Assemble GreyBox Scene")] static void MenuGreyBox() { Assemble(GreyBoxPath, false); }

        public static void AssembleEveningBatch() { Batch(new[] { EveningPath }, new[] { false }); }
        public static void AssembleNightBatch() { Batch(new[] { NightPath }, new[] { true }); }
        public static void AssembleGreyBoxBatch() { Batch(new[] { GreyBoxPath }, new[] { false }); }
        public static void AssembleAllBatch() { Batch(new[] { EveningPath, NightPath, GreyBoxPath }, new[] { false, true, false }); }

        static void Batch(string[] paths, bool[] night)
        {
            int code = 1;
            try
            {
                int fails = 0;
                for (int i = 0; i < paths.Length; i++)
                {
                    // AssembleAll: the night scene is made by the set builder on another branch; skip it quietly while it does not exist (LL9)
                    if (!File.Exists(paths[i]) && paths[i] == NightPath && paths.Length > 1) { Debug.LogWarning("FTF-CHECK WARN " + paths[i] + " does not exist yet: skipped"); continue; }
                    if (!File.Exists(paths[i])) { Debug.LogError("FTF-BUILD scene missing: " + paths[i] + " (run the set builder first)"); fails++; continue; }
                    fails += Assemble(paths[i], night[i]).fails;
                }
                SetBuildSettings();
                Debug.Log("FTF-BUILD LookLabAssembler result " + (fails == 0 ? "PASS" : "FAIL (" + fails + ")"));
                code = fails == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ assemble

        static Result Assemble(string scenePath, bool night)
        {
            var res = new Result();
            var scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            SceneManager.SetActiveScene(scene);
            bool greyBox = scenePath == GreyBoxPath;
            Debug.Log("FTF-BUILD assembling " + scenePath + (night ? " (night)" : "") );

            // idempotent: drop the previous runtime root
            var old = GameObject.Find(RootName);
            if (old != null) { UnityEngine.Object.DestroyImmediate(old); Debug.Log("FTF-BUILD removed previous " + RootName); }

            var poses = GameObject.Find("CapturePoses");
            Transform P(string n) { return poses != null ? poses.transform.Find(n) : null; }
            if (poses == null) Warn(res, "scene has no CapturePoses object: rigs stay at the origin");
            else if (scenePath != GreyBoxPath) SetBuilder.SyncPoses(poses.transform);   // pose definitions + walk-route frames for the player capture (L32)

            // standalone cameras of the scene (not ours): keep, but inactive
            foreach (var c in UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (c.gameObject.activeSelf)
                {
                    c.gameObject.SetActive(false);
                    Debug.Log("FTF-BUILD stand-alone camera '" + c.name + "' set inactive (kept for LookCapture / reference)");
                }
            }
            foreach (var l in UnityEngine.Object.FindObjectsByType<AudioListener>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                if (l.enabled) { l.enabled = false; Debug.Log("FTF-BUILD AudioListener on '" + l.name + "' disabled (one listener under " + RootName + ")"); }

            // Walk mode uses a CharacterController with gravity, but the set scenes carry no colliders (the viewer fell out of the world in the
            // first player run, LL10): give every mesh without a collider a MeshCollider. Idempotent, rendering unchanged.
            int added = 0;
            foreach (var mf in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (mf.sharedMesh == null || mf.GetComponent<Collider>() != null || mf.GetComponent<MeshRenderer>() == null) continue;
                mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh; added++;
            }
            Debug.Log("FTF-BUILD added " + added + " MeshColliders (walk mode needs a floor)");

            var root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(root, scene);

            // poses
            string startName = greyBox ? "RoomWide" : "WalkLiving";
            var start = P(startName);
            if (start == null) Warn(res, "start pose '" + startName + "' missing");
            Transform Pose(string name, string fallback)
            {
                var t = P(name);
                if (t == null && fallback != null) t = P(fallback);
                if (t == null) { Warn(res, "pose '" + name + "'" + (fallback != null ? " (fallback '" + fallback + "')" : "") + " missing: rig stays at the start pose"); t = start; }
                return t;
            }

            // viewer + walking rig
            var viewerGo = new GameObject("Viewer"); viewerGo.transform.SetParent(root.transform, false);
            var cc = viewerGo.AddComponent<CharacterController>();
            var viewer = viewerGo.AddComponent<LookLabViewer>();
            var head = new GameObject("Head").transform; head.SetParent(viewerGo.transform, false); head.localPosition = new Vector3(0f, viewer.eyeHeight, 0f);
            viewer.head = head;
            if (start != null)
            {
                viewerGo.transform.SetPositionAndRotation(start.position - Vector3.up * viewer.eyeHeight, Quaternion.Euler(0f, start.eulerAngles.y, 0f));
                float pitch = start.eulerAngles.x; if (pitch > 180f) pitch -= 360f;
                head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            }

            var rigs = new List<FtfViewpointRig>();
            var rigsRoot = new GameObject("Rigs").transform; rigsRoot.SetParent(root.transform, false);
            foreach (var rn in RigNames)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(RigDir + "/FtfRig_" + rn + ".prefab");
                if (prefab == null) { Debug.LogError("FTF-BUILD rig prefab missing: " + RigDir + "/FtfRig_" + rn + ".prefab (run FtfRigBuilder.BuildBatch)"); res.fails++; continue; }
                bool walking = rn == "Walking";
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, walking ? head : rigsRoot);
                var rig = inst.GetComponent<FtfViewpointRig>();
                if (walking) { inst.transform.localPosition = Vector3.zero; inst.transform.localRotation = Quaternion.identity; viewer.walkingRig = rig; }
                else
                {
                    Transform t = greyBox ? start : (rn == "Menu" ? Pose("Menu", "WindowView") : Pose(rn, null));
                    if (t != null) inst.transform.SetPositionAndRotation(t.position, t.rotation);
                }
                rigs.Add(rig);
            }

            // post volume: reuse the scene's, else add the prefab; point every rig's FtfLookCamera.postVolume at it
            UnityEngine.Rendering.PostProcessing.PostProcessVolume vol = UnityEngine.Object.FindFirstObjectByType<UnityEngine.Rendering.PostProcessing.PostProcessVolume>(FindObjectsInactive.Include);
            if (vol == null)
            {
                var vp = AssetDatabase.LoadAssetAtPath<GameObject>(PostVolumePath);
                if (vp != null)
                {
                    var vgo = (GameObject)PrefabUtility.InstantiatePrefab(vp, root.transform);
                    vol = vgo.GetComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
                    Debug.Log("FTF-BUILD added FtfPostVolume (scene had none)");
                }
                else { Debug.LogError("FTF-BUILD FtfPostVolume prefab missing"); res.fails++; }
            }
            foreach (var r in rigs)
            {
                if (r == null || vol == null) continue;
                var so = new SerializedObject(r.GetComponent<FtfLookCamera>());
                var pv = so.FindProperty("postVolume");
                if (pv != null) { pv.objectReferenceValue = vol; so.ApplyModifiedPropertiesWithoutUndo(); }
            }

            // switcher + fade
            var swGo = new GameObject("RigSwitcher"); swGo.transform.SetParent(root.transform, false);
            var fade = swGo.AddComponent<FtfScreenFade>();
            var sw = swGo.AddComponent<FtfRigSwitcher>();
            sw.rigs = rigs; sw.startIndex = 0; sw.fade = fade;
            for (int i = 1; i < rigs.Count; i++) if (rigs[i] != null) rigs[i].gameObject.SetActive(false);    // Walking active in the saved scene

            // input, time of day, UI, overlay, listener
            var inGo = new GameObject("RigInput"); inGo.transform.SetParent(root.transform, false);
            var input = inGo.AddComponent<LookLabRigInput>(); input.switcher = sw; input.viewer = viewer; input.walkingRig = viewer.walkingRig;

            var todGo = new GameObject("TimeOfDay"); todGo.transform.SetParent(root.transform, false);
            var tod = todGo.AddComponent<LookLabTimeOfDay>(); tod.night = night; tod.rigs = rigs.ToArray();
            if (night) foreach (var r in rigs) { try { if (r != null) r.SetDark(true); } catch (Exception e) { Warn(res, "SetDark failed on " + r.name + ": " + e.Message); } }

            var uiGo = new GameObject("UiShowcase"); uiGo.transform.SetParent(root.transform, false);
            var show = uiGo.AddComponent<LookLabUiShowcase>();
            show.hudPrefab = LoadUi("FtfOverlayHud"); show.notificationPrefab = LoadUi("FtfNotification"); show.titleCardPrefab = LoadUi("FtfTitleCard");
            show.textingPrefab = LoadUi("FtfTextingWindow"); show.menuPrefab = LoadUi("FtfMenuCanvas");
            show.rigSwitcher = sw; show.menuRig = rigs.Count == RigNames.Length ? rigs[4] : null; show.enableDebugKeys = false;

            var ovGo = new GameObject("DebugOverlay"); ovGo.transform.SetParent(root.transform, false);
            var ov = ovGo.AddComponent<LookLabDebugOverlay>();
            ov.switcher = sw; ov.showcase = show; ov.viewer = viewer; ov.timeOfDay = tod;
            var presets = new List<FtfLookPreset>();
            foreach (var pn in PresetNames) presets.Add(AssetDatabase.LoadAssetAtPath<FtfLookPreset>(PresetDir + "/FtfLook_" + pn + ".asset"));
            ov.presets = presets.ToArray();

            var alGo = new GameObject("AudioListener"); alGo.transform.SetParent(root.transform, false); alGo.AddComponent<AudioListener>();

            // audio (Phase B, S§10.1): everything under LookLabRuntime/Audio is rebuilt on every run (assembler trap R9)
            var audioGo = new GameObject("Audio"); audioGo.transform.SetParent(root.transform, false);
            var audioRoot = audioGo.AddComponent<FtfAudioRoot>();
            audioRoot.mixer = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>(FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath);
            if (audioRoot.mixer == null) { Debug.LogError("FTF-BUILD mixer missing: " + FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath + " (run FtfAudioMixerBuilder.BuildBatch)"); res.fails++; }

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, scenePath);
            Debug.Log("FTF-BUILD scene saved " + scenePath);
            SetBuildSettings();
            Validate(res, scenePath, night);
            return res;
        }

        static GameObject LoadUi(string name) { return AssetDatabase.LoadAssetAtPath<GameObject>(UiDir + "/" + name + ".prefab"); }

        static void Warn(Result r, string msg) { r.warns++; Debug.LogWarning("FTF-CHECK WARN " + msg); }

        // ------------------------------------------------------------------ build settings

        public static void SetBuildSettings()
        {
            var list = new List<EditorBuildSettingsScene>();
            foreach (var p in new[] { EveningPath, NightPath, GreyBoxPath })
                if (File.Exists(p)) list.Add(new EditorBuildSettingsScene(p, true));
            EditorBuildSettings.scenes = list.ToArray();
            Debug.Log("FTF-BUILD build settings scenes: " + string.Join(", ", list.ConvertAll(s => s.path).ToArray()));
        }

        // ------------------------------------------------------------------ validation (FTF-CHECK lines)

        static void Check(Result r, string name, bool pass, object actual)
        {
            if (!pass) r.fails++;
            Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + Convert.ToString(actual, CultureInfo.InvariantCulture));
        }

        static void Validate(Result r, string scenePath, bool night)
        {
            string n = System.IO.Path.GetFileNameWithoutExtension(scenePath) + ".";
            int cams = 0, mains = 0, listeners = 0;
            foreach (var c in UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) { cams++; if (c.CompareTag("MainCamera")) mains++; }
            foreach (var l in UnityEngine.Object.FindObjectsByType<AudioListener>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) if (l.enabled) listeners++;
            Check(r, n + "active cameras == 1", cams == 1, cams);
            Check(r, n + "active MainCamera == 1", mains == 1, mains);
            Check(r, n + "active AudioListener <= 1", listeners <= 1, listeners);

            var ar = UnityEngine.Object.FindFirstObjectByType<FtfAudioRoot>(FindObjectsInactive.Include);
            Check(r, n + "audio root LookLabRuntime/Audio with the FtfAudio mixer (S§10.1)", ar != null && ar.mixer != null && ar.transform.parent != null && ar.transform.parent.name == RootName,
                  ar != null && ar.mixer != null ? ar.mixer.name : "null");

            var sw = UnityEngine.Object.FindFirstObjectByType<FtfRigSwitcher>(FindObjectsInactive.Include);
            Check(r, n + "switcher present", sw != null, sw != null);
            if (sw != null)
            {
                Check(r, n + "switcher has 5 rigs", sw.rigs.Count == 5 && !sw.rigs.Contains(null), sw.rigs.Count);
                Check(r, n + "Walking rig active", sw.rigs.Count > 0 && sw.rigs[0] != null && sw.rigs[0].gameObject.activeSelf && sw.rigs[0].rigName == "Walking",
                      sw.rigs.Count > 0 && sw.rigs[0] != null ? sw.rigs[0].rigName + "/" + sw.rigs[0].gameObject.activeSelf : "none");
                foreach (var rig in sw.rigs)
                {
                    if (rig == null) continue;
                    string rn = n + "rig " + rig.rigName + " ";
                    var order = new List<string>(); foreach (var c in rig.GetComponents<Component>()) order.Add(c == null ? "missing" : c.GetType().Name);
                    int iP = order.IndexOf("PostProcessLayer"), iR = order.IndexOf("FtfRecipeLook"), iL = order.IndexOf("FtfLookCamera");
                    Check(r, rn + "PostProcessLayer < FtfRecipeLook < FtfLookCamera", iP >= 0 && iP < iR && iR < iL, string.Join("|", order));
                    var look = rig.GetComponent<FtfRecipeLook>();
                    var so = new SerializedObject(look);
                    var s1 = so.FindProperty("shader"); var s2 = so.FindProperty("extrasShader");
                    Check(r, rn + "look shaders assigned", s1 != null && s2 != null && s1.objectReferenceValue != null && s2.objectReferenceValue != null, "");
                    Check(r, rn + "preset assigned", rig.preset != null, rig.preset != null ? rig.preset.name : "null");
                }
            }
            var show = UnityEngine.Object.FindFirstObjectByType<LookLabUiShowcase>(FindObjectsInactive.Include);
            Check(r, n + "UI showcase wired to 5 prefabs", show != null && show.hudPrefab != null && show.notificationPrefab != null && show.titleCardPrefab != null &&
                  show.textingPrefab != null && show.menuPrefab != null, show != null);
            Check(r, n + "menu canvas bound to the Menu rig", show != null && show.menuRig != null && show.menuRig.rigName == "Menu" && show.rigSwitcher == sw, show != null && show.menuRig != null ? show.menuRig.rigName : "null");
            Check(r, n + "FtfScreenFade + overlay + rig input + time of day",
                  UnityEngine.Object.FindFirstObjectByType<FtfScreenFade>(FindObjectsInactive.Include) != null &&
                  UnityEngine.Object.FindFirstObjectByType<LookLabDebugOverlay>(FindObjectsInactive.Include) != null &&
                  UnityEngine.Object.FindFirstObjectByType<LookLabRigInput>(FindObjectsInactive.Include) != null &&
                  UnityEngine.Object.FindFirstObjectByType<LookLabTimeOfDay>(FindObjectsInactive.Include) != null, "");
            var tod = UnityEngine.Object.FindFirstObjectByType<LookLabTimeOfDay>(FindObjectsInactive.Include);
            Check(r, n + "time of day night=" + night, tod != null && tod.night == night, tod != null ? tod.night.ToString() : "null");
            var ov = UnityEngine.Object.FindFirstObjectByType<LookLabDebugOverlay>(FindObjectsInactive.Include);
            int pc = 0; if (ov != null) foreach (var p in ov.presets) if (p != null) pc++;
            Check(r, n + "overlay has 8 presets", pc == 8, pc);
            foreach (var pn in new[] { "FtfOverlayHud", "FtfNotification", "FtfTitleCard", "FtfTextingWindow", "FtfMenuCanvas" })
                Check(r, n + "UI prefab " + pn, LoadUi(pn) != null, UiDir + "/" + pn + ".prefab");
            var bs = EditorBuildSettings.scenes;
            Check(r, n + "scene in build settings", Array.Exists(bs, s => s.path == scenePath && s.enabled), bs.Length + " scenes");
            if (scenePath == EveningPath) Check(r, n + "Evening is build index 0", bs.Length > 0 && bs[0].path == EveningPath, bs.Length > 0 ? bs[0].path : "none");
            foreach (var pn in new[] { "WalkLiving", "WalkBedroom", "WalkHallway", "WindowView", "Sofa", "Desk", "Bed", "DarkCornerEvening" })
            {
                var poses = GameObject.Find("CapturePoses");
                if (scenePath != GreyBoxPath && (poses == null || poses.transform.Find(pn) == null)) Warn(r, n + "capture pose '" + pn + "' missing (player capture will fail that shot)");
            }
        }
    }
}
