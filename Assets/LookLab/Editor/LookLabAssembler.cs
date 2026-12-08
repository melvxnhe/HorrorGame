// LookLabAssembler.cs  -  adds the runtime part of the Look Lab to a set scene, idempotently, under ONE root "LookLabRuntime":
//   Viewer (LookLabViewer + CharacterController + Head) with the Walking rig  at pose WalkLiving (grey-box: RoomWide)
//   Rigs/ FtfRig_Sofa, _Desk, _Bed  at poses Sofa, Desk, Bed;  FtfRig_Menu at pose Menu (else WindowView)   (missing pose: warning, rig stays at the start pose)
//   RigSwitcher (FtfRigSwitcher with the 5 rigs, Walking active, FtfScreenFade), RigInput (LookLabRigInput, keys 1-5),
//   TimeOfDay (LookLabTimeOfDay; night = dark presets, §4.2), UiShowcase (LookLabUiShowcase wired to the 5 UI prefabs, menu bound to the Menu rig),
//   DebugOverlay (LookLabDebugOverlay, F1), AudioListener (one, unparented, + FtfListenerFollower: rig switches never leave 0 or 2 listeners, S§10.2),
//   Audio (S§10.1: FtfAudioRoot + AmbienceController, Zones, RoomHum, AlarmClock, LocatedEmitter, Cars, Surfaces, AudioPlayer, AudioKeys; Footsteps on the Viewer; Phase B AM1, AM2;
//   AM3d StingDirector, UiAudio, Voice, AudioGlue; AM3e MicInput + MicMeter (FtfLevelMeter prefab, onMeter -> SetLevel as a persistent call, S§8)),
//   and the FtfPostVolume prefab if the scene has no volume.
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

            // the ONE AudioListener: never reparented, never inactive; FtfListenerFollower copies the active rig's pose (S§10.2)
            var alGo = new GameObject("AudioListener"); alGo.transform.SetParent(root.transform, false); alGo.AddComponent<AudioListener>();
            var follower = alGo.AddComponent<FtfListenerFollower>(); follower.switcher = sw;

            // audio (Phase B, S§10.1): everything under LookLabRuntime/Audio is rebuilt on every run (assembler trap R9)
            var audioGo = new GameObject("Audio"); audioGo.transform.SetParent(root.transform, false);
            var audioRoot = audioGo.AddComponent<FtfAudioRoot>();
            audioRoot.mixer = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>(FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath);
            if (audioRoot.mixer == null) { Debug.LogError("FTF-BUILD mixer missing: " + FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath + " (run FtfAudioMixerBuilder.BuildBatch)"); res.fails++; }
            if (!greyBox) BuildAudio(res, audioGo.transform, night, ov);

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, scenePath);
            Debug.Log("FTF-BUILD scene saved " + scenePath);
            SetBuildSettings();
            Validate(res, scenePath, night);
            return res;
        }

        // ------------------------------------------------------------------ audio step (S§10.1, AM1)

        static FtfAudioSourcePreset SrcPreset(string name) { return AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(FtfAudio.EditorTools.FtfAudioPresetBuilder.SourcePath(name)); }

        static Transform Node(Transform parent, string name, Vector3 pos)
        {
            var t = new GameObject(name).transform; t.SetParent(parent, false); t.position = pos; return t;
        }

        /// <summary>S§10.1 positions (S§4.3): Quiet_Bedroom x 12.2-16.4, z 0-4, y 0-2.6; room hum (1.0, 0.9, 5.0); alarm clock (13.5, 0.75, 3.77);
        /// located emitter (10.7, 1.2, 0.3); car line x -60..+80 at z -14, y 0.5 (S§4.4).</summary>
        static void BuildAudio(Result res, Transform audio, bool night, LookLabDebugOverlay ov)
        {
            var prof = AssetDatabase.LoadAssetAtPath<FtfAmbienceProfile>(night ? FtfAudio.EditorTools.FtfAudioPresetBuilder.NightProfilePath : FtfAudio.EditorTools.FtfAudioPresetBuilder.EveningProfilePath);
            if (prof == null) { Debug.LogError("FTF-BUILD ambience profile missing (run FtfAudioPresetBuilder.BuildBatch)"); res.fails++; }

            var playerGo = new GameObject("AudioPlayer"); playerGo.transform.SetParent(audio, false);
            var player = playerGo.AddComponent<FtfAudioPlayer>(); player.poolSize = 16; player.seed = 12345;

            var zones = new GameObject("Zones").transform; zones.SetParent(audio, false);
            var qz = Node(zones, "Quiet_Bedroom", new Vector3(14.3f, 1.3f, 2.0f)).gameObject.AddComponent<FtfAudioZone>();
            qz.level = FtfZoneLevel.Quiet; qz.size = new Vector3(4.2f, 2.6f, 4.0f);
            var lz = Node(zones, "Loud_House", new Vector3(5.6f, 1.3f, 2.5f)).gameObject.AddComponent<FtfAudioZone>();
            lz.level = FtfZoneLevel.Loud; lz.size = new Vector3(12.4f, 2.6f, 6.0f);              // marker: loud is the default everywhere outside Quiet

            var hum = Node(audio, "RoomHum", new Vector3(1.0f, 0.9f, 5.0f));
            var alarm = Node(audio, "AlarmClock", new Vector3(13.5f, 0.75f, 3.77f));
            var emitter = Node(audio, "LocatedEmitter", new Vector3(10.7f, 1.2f, 0.3f));                // the located events (key U) sound here (S§10.1)

            var spawners = new List<FtfVehicleSpawner>();
            if (!night)
            {
                var cars = new GameObject("Cars").transform; cars.SetParent(audio, false);
                foreach (var n in new[] { "Spawner_A", "Spawner_B" })
                {
                    var sp = new GameObject(n).AddComponent<FtfVehicleSpawner>(); sp.transform.SetParent(cars, false);
                    sp.lineStart = new Vector3(-60f, 0.5f, -14f); sp.lineEnd = new Vector3(80f, 0.5f, -14f);
                    spawners.Add(sp);
                }
            }

            var ctlGo = new GameObject("AmbienceController"); ctlGo.transform.SetParent(audio, false);
            var ctl = ctlGo.AddComponent<FtfAmbienceController>();
            ctl.profile = prof;
            ctl.bedPreset = SrcPreset("Bed2D"); ctl.underscorePreset = SrcPreset("Underscore"); ctl.humPreset = SrcPreset("RoomHum3D");
            ctl.propPreset = SrcPreset("Prop3D"); ctl.vehiclePreset = SrcPreset("Vehicle3D");
            ctl.humAnchor = hum; ctl.alarmAnchor = alarm; ctl.spawners = spawners.ToArray(); ctl.player = player;

            // surfaces (S§5.2): PhysicsMaterials on the shell colliders (outside LookLabRuntime, so they are set on EVERY run), carpet triggers per rug
            var wood = LoadSurface("Wood"); var carpet = LoadSurface("Carpet"); var grass = LoadSurface("Grass"); var paving = LoadSurface("Paving");
            foreach (var shell in new[] { "Shell_Living", "Shell_Hall", "Shell_Bedroom" }) SetShellMaterial(res, shell, wood);
            SetShellMaterial(res, "Ground", grass);                                            // exterior ground (unreachable, set for reuse)
            foreach (var pn in new[] { "Path", "Street" }) SetShellMaterial(res, pn, paving, true);   // path / street: none in the set today
            var surfaces = new GameObject("Surfaces").transform; surfaces.SetParent(audio, false);
            foreach (var rug in SetBuilder.Rugs)
            {
                var go = new GameObject(rug.name); go.transform.SetParent(surfaces, false);
                var bc = go.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.sharedMaterial = carpet;
                // footprint = the rug rectangle, y 0 to 0.05 m (S§5.2); the box is in world axes, the transform stays at the origin
                go.transform.position = new Vector3((rug.min.x + rug.max.x) * 0.5f, 0.025f, (rug.min.z + rug.max.z) * 0.5f);
                bc.size = new Vector3(rug.max.x - rug.min.x, 0.05f, rug.max.z - rug.min.z);
            }

            // footsteps on the viewer, wired to the walking rig's FtfHeadBob (S§10.1, S§5.1)
            var map = AssetDatabase.LoadAssetAtPath<FtfSurfaceMap>(FtfAudio.EditorTools.FtfAudioPresetBuilder.SurfaceMapPath);
            FtfFootsteps fs = null;
            if (ov.viewer != null && ov.viewer.walkingRig != null)
            {
                fs = ov.viewer.gameObject.AddComponent<FtfFootsteps>();
                fs.headBob = ov.viewer.walkingRig.GetComponent<FtfHeadBob>(); fs.feet = ov.viewer.transform;
                fs.map = map; fs.preset = SrcPreset("Body2D"); fs.profile = prof; fs.group = "Footsteps";
            }
            else { Debug.LogError("FTF-BUILD no viewer / walking rig for the footsteps"); res.fails++; }

            var keys = new GameObject("AudioKeys"); keys.transform.SetParent(audio, false);
            var ak = keys.AddComponent<LookLabAudioKeys>(); ak.ambience = ctl; ak.footsteps = fs;
            ov.ambience = ctl; ov.footsteps = fs;

            // ---- AM3d: stings, UI sounds, options, voice (S§6, S§7, S§10.1); cues from FtfAudioPresetBuilder
            FtfAudioCue Cue(string name) { var c = AssetDatabase.LoadAssetAtPath<FtfAudioCue>(FtfAudio.EditorTools.FtfAudioPresetBuilder.CuePath(name)); if (c == null) { Debug.LogError("FTF-BUILD cue missing: " + name + " (run FtfAudioPresetBuilder.BuildBatch)"); res.fails++; } return c; }
            AudioClip Clip(string path) { var c = AssetDatabase.LoadAssetAtPath<AudioClip>(path); if (c == null) { Debug.LogError("FTF-BUILD clip missing: " + path); res.fails++; } return c; }
            var dirGo = new GameObject("StingDirector"); dirGo.transform.SetParent(audio, false);
            var dir = dirGo.AddComponent<FtfStingDirector>();
            dir.player = player; dir.night = night; dir.locatedEmitter = emitter; dir.doorbellRepeat = false;
            dir.bigSting = Cue("FtfCue_StingBig"); dir.softSting = Cue("FtfCue_StingSoft"); dir.lowHit = Cue("FtfCue_StingLowHit"); dir.dogDistant = Cue("FtfCue_DogDistant");
            dir.windowKnock = Cue("FtfCue_WindowKnock"); dir.glassBreak = Cue("FtfCue_GlassBreak"); dir.doorbell = Cue("FtfCue_Doorbell"); dir.glitch = Cue("FtfCue_Glitch"); dir.heartbeat = Cue("FtfCue_Heartbeat");

            var uiAudioGo = new GameObject("UiAudio"); uiAudioGo.transform.SetParent(audio, false);
            var uia = uiAudioGo.AddComponent<FtfUiAudio>();
            uia.player = player; uia.switcher = ov.switcher; uia.menuRig = ov.showcase != null ? ov.showcase.menuRig : null;
            uia.notification = Cue("FtfCue_Notification"); uia.hover = Cue("FtfCue_UiHover"); uia.click = Cue("FtfCue_UiClick");
            uia.menuDrone = Clip(FtfAudio.EditorTools.FtfAudioPresetBuilder.MenuDronePath); uia.dronePreset = SrcPreset("Bed2D"); uia.menuDroneDb = FtfAudio.EditorTools.FtfAudioPresetBuilder.MenuDroneDb;
            // options: the package defaults stay (DECISIONS A106: T1 on, T2 0 dB); not set here, so the demo follows the package

            var voiceGo = new GameObject("Voice"); voiceGo.transform.SetParent(audio, false);
            var voice = voiceGo.AddComponent<FtfVoicePlayer>();
            voice.narrationPreset = SrcPreset("Narration2D"); voice.bodyPreset = SrcPreset("Body2D");
            voice.narrationDb = FtfAudio.EditorTools.FtfAudioPresetBuilder.NarrationDb; voice.phoneDb = FtfAudio.EditorTools.FtfAudioPresetBuilder.PhoneDb; voice.bodyDb = FtfAudio.EditorTools.FtfAudioPresetBuilder.BodyDb;
            const string V = "Assets/FtfAudio/Audio/Voice/";
            voice.narration = new[] {
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfNarr_01.wav"), text = "The house is quieter than I remember. Just the hum of the fridge, and the clock in the hall." },
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfNarr_02.wav"), text = "It's getting dark early. I should close the curtains before it gets late." },
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfNarr_03.wav"), text = "Someone left the porch light on again. I'll switch it off before bed." },
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfNarr_04.wav"), text = "Strange. I'm sure I locked the back door earlier this evening." } };
            voice.phone = new[] {
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfPhone_01.wav"), text = "Hi, it's me. Just checking you got home all right. Call me back when you can, okay?" },
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfPhone_02.wav"), text = "Hey, sorry to call so late. Did you hear anything strange outside tonight?" } };
            voice.body = new[] {
                new FtfVoicePlayer.Line { clip = Clip(V + "FtfBody_Breath.wav") }, new FtfVoicePlayer.Line { clip = Clip(V + "FtfBody_Gasp.wav") }, new FtfVoicePlayer.Line { clip = Clip(V + "FtfBody_Hmm.wav") } };

            var glueGo = new GameObject("AudioGlue"); glueGo.transform.SetParent(audio, false);
            var glue = glueGo.AddComponent<LookLabAudioGlue>();
            glue.showcase = ov.showcase; glue.director = dir; glue.ui = uia; glue.voice = voice;
            ak.director = dir; ak.ui = uia; ak.glue = glue;

            // ---- AM3e: microphone + meter (S§8, S§10.1 "MicInput + the meter instance"): closed by default, suspended on the menu rig (S§8.2 #5); the meter is the
            // FtfLook.UI prefab, hidden by default, fed by a PERSISTENT call FtfMicInput.onMeter -> FtfLevelMeter.SetLevel (S§8.3: no assembly reference between them)
            var micGo = new GameObject("MicInput"); micGo.transform.SetParent(audio, false);
            var mic = micGo.AddComponent<FtfMicInput>();
            mic.openOnEnable = false; mic.sensitivityDb = 0f; mic.minBlocks = 1; mic.switcher = ov.switcher; mic.menuRig = ov.showcase != null ? ov.showcase.menuRig : null;
            var meterPrefab = LoadUi("FtfLevelMeter");
            FtfLevelMeter meter = null;
            if (meterPrefab == null) { Debug.LogError("FTF-BUILD prefab missing: " + UiDir + "/FtfLevelMeter.prefab (run FtfLook.EditorTools.FtfUiBuilder.BuildLevelMeterBatch)"); res.fails++; }
            else
            {
                var mgo = (GameObject)PrefabUtility.InstantiatePrefab(meterPrefab, audio);
                mgo.name = "MicMeter";
                meter = mgo.GetComponent<FtfLevelMeter>();
                UnityEditor.Events.UnityEventTools.AddPersistentListener(mic.onMeter, meter.SetLevel);
            }
            ak.mic = mic; ak.meter = meter;
        }

        static PhysicsMaterial LoadSurface(string surface)
        {
            var m = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(FtfAudio.EditorTools.FtfAudioPresetBuilder.SurfaceMaterialPath(surface));
            if (m == null) Debug.LogError("FTF-BUILD PhysicsMaterial missing: " + surface + " (run FtfAudioPresetBuilder.BuildBatch)");
            return m;
        }

        /// <summary>S§5.2: sets `m` on the Collider(s) of every scene object called `name` (MeshColliders added above). `optional`: none found is fine.</summary>
        static void SetShellMaterial(Result res, string name, PhysicsMaterial m, bool optional = false)
        {
            int n = 0;
            foreach (var c in UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (c.gameObject.name == name && c.gameObject.scene.IsValid() && !(c is CharacterController)) { c.sharedMaterial = m; n++; }
            if (n == 0 && !optional) { Debug.LogError("FTF-BUILD no collider on '" + name + "' (surface " + (m != null ? m.name : "null") + " not set)"); res.fails++; }
        }

        static GameObject LoadUi(string name) { return AssetDatabase.LoadAssetAtPath<GameObject>(UiDir + "/" + name + ".prefab"); }

        static void Warn(Result r, string msg) { r.warns++; Debug.LogWarning("FTF-CHECK WARN " + msg); }

        // ------------------------------------------------------------------ build settings

        /// <summary>Look Lab scenes first, in this order (Evening = index 0); every other scene already in the list (e.g. the Iwatsuki world
        /// scenes) is kept after them, unchanged, in its old order and enabled state.</summary>
        public static void SetBuildSettings()
        {
            var ours = new[] { EveningPath, NightPath, GreyBoxPath };
            var list = new List<EditorBuildSettingsScene>();
            foreach (var p in ours)
                if (File.Exists(p)) list.Add(new EditorBuildSettingsScene(p, true));
            foreach (var s in EditorBuildSettings.scenes)
                if (Array.IndexOf(ours, s.path) < 0 && !list.Exists(x => x.path == s.path)) list.Add(s);
            EditorBuildSettings.scenes = list.ToArray();
            Debug.Log("FTF-BUILD build settings scenes: " + string.Join(", ", list.ConvertAll(s => s.path).ToArray()));
        }

        // ------------------------------------------------------------------ validation (FTF-CHECK lines)

        static void Check(Result r, string name, bool pass, object actual)
        {
            if (!pass) r.fails++;
            Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + Convert.ToString(actual, CultureInfo.InvariantCulture));
        }

        static bool Near(Vector3 a, Vector3 b) { return (a - b).sqrMagnitude < 1e-6f; }

        /// <summary>FTF-CHECK lines for every object of the audio step (S§10.1, S§4.3, S§4.4).</summary>
        static void ValidateAudio(Result r, string n, bool night)
        {
            Transform T(string path) { var ar = UnityEngine.Object.FindFirstObjectByType<FtfAudioRoot>(FindObjectsInactive.Include); return ar != null ? ar.transform.Find(path) : null; }
            var ctl = UnityEngine.Object.FindFirstObjectByType<FtfAmbienceController>(FindObjectsInactive.Include);
            Check(r, n + "AmbienceController with the " + (night ? "Night" : "Evening") + " profile and the five S§3 presets",
                  ctl != null && ctl.profile != null && ctl.profile.name == (night ? "FtfAmbience_Night" : "FtfAmbience_Evening") && ctl.bedPreset != null && ctl.underscorePreset != null &&
                  ctl.humPreset != null && ctl.propPreset != null && ctl.vehiclePreset != null, ctl != null && ctl.profile != null ? ctl.profile.name : "null");
            var qz = T("Zones/Quiet_Bedroom") != null ? T("Zones/Quiet_Bedroom").GetComponent<FtfAudioZone>() : null;
            Check(r, n + "Zones/Quiet_Bedroom: Quiet box x 12.2-16.4, z 0-4, y 0-2.6 (S§4.3)",
                  qz != null && qz.level == FtfZoneLevel.Quiet && qz.Contains(new Vector3(12.21f, 0.01f, 0.01f)) && qz.Contains(new Vector3(16.39f, 2.59f, 3.99f)) &&
                  !qz.Contains(new Vector3(12.19f, 1f, 2f)) && !qz.Contains(new Vector3(16.41f, 1f, 2f)) && !qz.Contains(new Vector3(14f, 2.61f, 2f)) && !qz.Contains(new Vector3(14f, 1f, -0.01f)) && !qz.Contains(new Vector3(14f, 1f, 4.01f)),
                  qz != null ? qz.WorldCenter + " " + qz.size : "null");
            var lz = T("Zones/Loud_House") != null ? T("Zones/Loud_House").GetComponent<FtfAudioZone>() : null;
            Check(r, n + "Zones/Loud_House marker (Loud)", lz != null && lz.level == FtfZoneLevel.Loud, lz != null);
            Check(r, n + "Bed rig (14.7, 1.25, 3.1) is in the Quiet zone; Walking start (0.5, 1.6, 0.6) and Menu (3.0, 1.5, -4.0) are not (S§4.3)",
                  qz != null && qz.Contains(new Vector3(14.7f, 1.25f, 3.1f)) && !qz.Contains(new Vector3(0.5f, 1.6f, 0.6f)) && !qz.Contains(new Vector3(3f, 1.5f, -4f)), "");
            var hum = T("RoomHum"); var alarm = T("AlarmClock"); var loc = T("LocatedEmitter");
            Check(r, n + "RoomHum at (1.0, 0.9, 5.0) (S§4.3)", hum != null && Near(hum.position, new Vector3(1f, 0.9f, 5f)) && ctl != null && ctl.humAnchor == hum, hum != null ? hum.position.ToString() : "null");
            Check(r, n + "AlarmClock at (13.5, 0.75, 3.77) (S§4.3)", alarm != null && Near(alarm.position, new Vector3(13.5f, 0.75f, 3.77f)) && ctl != null && ctl.alarmAnchor == alarm, alarm != null ? alarm.position.ToString() : "null");
            Check(r, n + "LocatedEmitter at (10.7, 1.2, 0.3) (S§4.3, S§10.1: the key U events sound here)", loc != null && Near(loc.position, new Vector3(10.7f, 1.2f, 0.3f)) && loc.childCount == 0, loc != null ? loc.position.ToString() : "null");
            var ca = T("Cars/Spawner_A"); var cb = T("Cars/Spawner_B");
            if (night) Check(r, n + "no Cars spawners at night (S§4.2)", T("Cars") == null && ctl != null && ctl.spawners.Length == 0, ctl != null ? ctl.spawners.Length : -1);
            else Check(r, n + "Cars/Spawner_A and _B on the line x -60..80, z -14, y 0.5, wired to the controller (S§4.4)",
                       ca != null && cb != null && ctl != null && ctl.spawners.Length == 2 && ca.GetComponent<FtfVehicleSpawner>() != null && cb.GetComponent<FtfVehicleSpawner>() != null &&
                       Near(ca.GetComponent<FtfVehicleSpawner>().lineStart, new Vector3(-60f, 0.5f, -14f)) && Near(cb.GetComponent<FtfVehicleSpawner>().lineEnd, new Vector3(80f, 0.5f, -14f)), ctl != null ? ctl.spawners.Length : -1);
            var ap = T("AudioPlayer") != null ? T("AudioPlayer").GetComponent<FtfAudioPlayer>() : null;
            Check(r, n + "AudioPlayer pool of 16, wired to the controller", ap != null && ap.poolSize == 16 && ctl != null && ctl.player == ap, ap != null ? ap.poolSize : -1);
            var ak = T("AudioKeys") != null ? T("AudioKeys").GetComponent<LookLabAudioKeys>() : null;
            Check(r, n + "AudioKeys (R, 6, 7, 8) wired to the controller; overlay shows the audio lines", ak != null && ctl != null && ak.ambience == ctl &&
                  UnityEngine.Object.FindFirstObjectByType<LookLabDebugOverlay>(FindObjectsInactive.Include).ambience == ctl, "");
            // surfaces and footsteps (S§5.2, S§10.1): one line per collider, per trigger and for the footsteps component
            string[] surfNames = { "Shell_Living", "Shell_Hall", "Shell_Bedroom", "Ground" };
            string[] surfWant = { "FtfSurface_Wood", "FtfSurface_Wood", "FtfSurface_Wood", "FtfSurface_Grass" };
            for (int i = 0; i < surfNames.Length; i++)
            {
                var cs = new List<Collider>();
                foreach (var c in UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsInactive.Include, FindObjectsSortMode.None)) if (c.gameObject.name == surfNames[i]) cs.Add(c);
                bool allOk = cs.Count > 0; foreach (var c in cs) allOk &= c.sharedMaterial != null && c.sharedMaterial.name == surfWant[i];
                Check(r, n + "collider(s) of " + surfNames[i] + " carry " + surfWant[i] + " (S§5.2)", allOk, cs.Count + " collider(s)" + (cs.Count > 0 && cs[0].sharedMaterial != null ? " " + cs[0].sharedMaterial.name : ""));
            }
            var rugs = SetBuilder.Rugs;
            foreach (var rug in rugs)
            {
                var rt = T("Surfaces/" + rug.name); var bc = rt != null ? rt.GetComponent<BoxCollider>() : null;
                Vector3 want = new Vector3((rug.min.x + rug.max.x) * 0.5f, 0.025f, (rug.min.z + rug.max.z) * 0.5f);
                Check(r, n + "Surfaces/" + rug.name + ": trigger box over the rug rectangle x " + rug.min.x + "-" + rug.max.x + ", z " + rug.min.z + "-" + rug.max.z + ", y 0-0.05, FtfSurface_Carpet (S§5.2)",
                      bc != null && bc.isTrigger && bc.sharedMaterial != null && bc.sharedMaterial.name == "FtfSurface_Carpet" && Near(rt.position, want) &&
                      Mathf.Abs(bc.size.x - (rug.max.x - rug.min.x)) < 1e-4f && Mathf.Abs(bc.size.z - (rug.max.z - rug.min.z)) < 1e-4f && Mathf.Abs(bc.size.y - 0.05f) < 1e-5f && Near(bc.center, Vector3.zero),
                      bc != null ? "centre " + rt.position.ToString("F3") + " size " + bc.size.ToString("F3") : "null");
            }
            var fsv = UnityEngine.Object.FindFirstObjectByType<LookLabViewer>(FindObjectsInactive.Include);
            var fst = fsv != null ? fsv.GetComponent<FtfFootsteps>() : null;
            Check(r, n + "Footsteps (FtfFootsteps) on the Viewer, wired to the walking rig's FtfHeadBob, surface map, Body2D, profile, leaf Footsteps (S§10.1)",
                  fst != null && fsv.walkingRig != null && fst.headBob == fsv.walkingRig.GetComponent<FtfHeadBob>() && fst.headBob != null && fst.feet == fsv.transform && fst.map != null &&
                  fst.map.defaultSet != null && fst.map.defaultSet.surface == "Wood" && fst.preset != null && fst.preset.name == "FtfSource_Body2D" && fst.profile == ctl.profile && fst.group == "Footsteps" && !fst.ep1Exact,
                  fst != null ? (fst.profile != null ? fst.profile.name : "no profile") : "null");
            Check(r, n + "FtfFootsteps step gain " + (night ? "-10.4" : "0") + " dB from the profile (S§5.5)", fst != null && fst.profile != null && Mathf.Abs(fst.profile.stepGainDb - (night ? -10.4f : 0f)) < 1e-4f, fst != null && fst.profile != null ? fst.profile.stepGainDb : float.NaN);
            Check(r, n + "AudioKeys + overlay wired to the footsteps (key 8, F1 line)", ak != null && ak.footsteps == fst && UnityEngine.Object.FindFirstObjectByType<LookLabDebugOverlay>(FindObjectsInactive.Include).footsteps == fst, "");
            // AM3d: stings, UI sounds, options, voice, glue (S§6, S§7, S§10.1, S§10.3)
            var dir = T("StingDirector") != null ? T("StingDirector").GetComponent<FtfStingDirector>() : null;
            Check(r, n + "StingDirector (" + (night ? "night" : "evening") + "): player, emitter, nine cues wired, doorbell repeat off (S§6.1, S§6.3)",
                  dir != null && dir.player == ap && dir.night == night && dir.locatedEmitter == loc && dir.bigSting != null && dir.softSting != null && dir.lowHit != null && dir.dogDistant != null &&
                  dir.windowKnock != null && dir.glassBreak != null && dir.doorbell != null && dir.glitch != null && dir.heartbeat != null && !dir.doorbellRepeat &&
                  Mathf.Abs(dir.preDipSeconds - 4.5f) < 1e-6f && Mathf.Abs(dir.restoreAfterSeconds - 10f) < 1e-6f && Mathf.Abs(dir.restoreSeconds - 2f) < 1e-6f && Mathf.Abs(dir.preScareSeconds - 0.02f) < 1e-6f,
                  dir != null ? "night " + dir.night : "null");
            var uia = T("UiAudio") != null ? T("UiAudio").GetComponent<FtfUiAudio>() : null;
            var showc = UnityEngine.Object.FindFirstObjectByType<LookLabUiShowcase>(FindObjectsInactive.Include);
            var swc = UnityEngine.Object.FindFirstObjectByType<FtfRigSwitcher>(FindObjectsInactive.Include);
            Check(r, n + "UiAudio: switcher, menu rig, notification / hover / click cues, menu drone clip; options at the package defaults (A106: T1 on, T2 0 dB)",
                  uia != null && uia.switcher == swc && showc != null && uia.menuRig == showc.menuRig && uia.menuRig != null && uia.menuRig.rigName == "Menu" && uia.notification != null && uia.hover != null && uia.click != null &&
                  uia.menuDrone != null && uia.incomingMessageSound && uia.titleCardBedFade && uia.rigSwitchDuckDb == 0f, uia != null ? uia.menuRig != null ? uia.menuRig.rigName : "no menu rig" : "null");
            var vo = T("Voice") != null ? T("Voice").GetComponent<FtfVoicePlayer>() : null;
            Check(r, n + "Voice (S§7): 4 narration + 2 phone lines with text, 3 body clips, Narration2D / Body2D presets",
                  vo != null && vo.narration.Length == 4 && vo.phone.Length == 2 && vo.body.Length == 3 && vo.narration[0].clip != null && !string.IsNullOrEmpty(vo.narration[3].text) && !string.IsNullOrEmpty(vo.phone[1].text) &&
                  vo.narrationPreset != null && vo.narrationPreset.name == "FtfSource_Narration2D" && vo.bodyPreset != null && vo.bodyPreset.name == "FtfSource_Body2D", vo != null ? vo.narration.Length + "/" + vo.phone.Length + "/" + vo.body.Length : "null");
            var gl = T("AudioGlue") != null ? T("AudioGlue").GetComponent<LookLabAudioGlue>() : null;
            Check(r, n + "AudioGlue wired to the showcase, StingDirector, UiAudio and Voice; AudioKeys (K, Y, U, 9, 0) wired to the director and the UI audio",
                  gl != null && gl.showcase == showc && gl.director == dir && gl.ui == uia && gl.voice == vo && ak != null && ak.director == dir && ak.ui == uia, "");
            Check(r, n + "key table has K, Y, U, 9, 0 (S§10.3) and R, 6, 7, 8, free of clashes (LL16)", LookLabKeyMap.FindConflicts().Count == 0 && LookLabKeyMap.Find(LookLabAction.AudioBigSting).HasValue &&
                  LookLabKeyMap.Find(LookLabAction.AudioSoftSting).HasValue && LookLabKeyMap.Find(LookLabAction.AudioLocated).HasValue && LookLabKeyMap.Find(LookLabAction.AudioOptionT1).HasValue &&
                  LookLabKeyMap.Find(LookLabAction.AudioOptionT2).HasValue, string.Join("; ", LookLabKeyMap.FindConflicts().ToArray()));
            // AM3e: microphone and meter (S§8.2 #5, S§8.3, S§8.4, S§8.5, S§10.1)
            var mic = T("MicInput") != null ? T("MicInput").GetComponent<FtfMicInput>() : null;
            Check(r, n + "MicInput (FtfMicInput): closed by default, sensitivity 0 dB, minBlocks 1, suspended on the Menu rig (S§8.2 #5)",
                  mic != null && !mic.openOnEnable && mic.sensitivityDb == 0f && mic.minBlocks == 1 && mic.switcher == swc && showc != null && mic.menuRig == showc.menuRig && mic.menuRig != null && mic.menuRig.rigName == "Menu",
                  mic != null ? "openOnEnable " + mic.openOnEnable : "null");
            var mm = T("MicMeter") != null ? T("MicMeter").GetComponent<FtfLevelMeter>() : null;
            bool meterPrefab = mm != null && PrefabUtility.GetCorrespondingObjectFromSource(mm.gameObject) != null &&
                               AssetDatabase.GetAssetPath(PrefabUtility.GetCorrespondingObjectFromSource(mm.gameObject)) == UiDir + "/FtfLevelMeter.prefab";
            Check(r, n + "MicMeter: FtfLevelMeter prefab instance, Overlay canvas, hidden by default (S§8.5)",
                  meterPrefab && !mm.Visible && mm.canvas != null && !mm.canvas.enabled && mm.canvas.renderMode == RenderMode.ScreenSpaceOverlay, mm != null ? "visible " + mm.Visible : "null");
            bool wired = mic != null && mm != null && mic.onMeter.GetPersistentEventCount() == 1 && mic.onMeter.GetPersistentTarget(0) == mm && mic.onMeter.GetPersistentMethodName(0) == "SetLevel" &&
                         mic.onMeter.GetPersistentListenerState(0) == UnityEngine.Events.UnityEventCallState.RuntimeOnly;
            Check(r, n + "MicInput.onMeter -> MicMeter.SetLevel: one persistent call, runtime only (S§8.3)", wired, mic != null ? mic.onMeter.GetPersistentEventCount() + " call(s)" : "null");
            Check(r, n + "AudioKeys (V, I) wired to MicInput and MicMeter; key table has V and I free of clashes (S§8.4, S§10.3)",
                  ak != null && ak.mic == mic && ak.meter == mm && mic != null && LookLabKeyMap.FindConflicts().Count == 0 &&
                  LookLabKeyMap.Find(LookLabAction.AudioMicMeter).HasValue && LookLabKeyMap.Find(LookLabAction.AudioMicMeter).Value.Key == "V" &&
                  LookLabKeyMap.Find(LookLabAction.AudioMicInject).HasValue && LookLabKeyMap.Find(LookLabAction.AudioMicInject).Value.Key == "I", string.Join("; ", LookLabKeyMap.FindConflicts().ToArray()));
            Check(r, n + "AudioKeys key - (Minus) wired to the glue; key table has it free of clashes (AM4c RB-9)",
                  ak != null && ak.glue == gl && gl != null && LookLabKeyMap.FindConflicts().Count == 0 && LookLabKeyMap.Find(LookLabAction.AudioNextVoice).HasValue &&
                  LookLabKeyMap.Find(LookLabAction.AudioNextVoice).Value.Key == "Minus", string.Join("; ", LookLabKeyMap.FindConflicts().ToArray()));
            Check(r, n + "key table has R, 6, 7, 8 free of clashes (LL16)", LookLabKeyMap.FindConflicts().Count == 0 && LookLabKeyMap.Find(LookLabAction.AudioAlarm).HasValue &&
                  LookLabKeyMap.Find(LookLabAction.AudioCar).HasValue && LookLabKeyMap.Find(LookLabAction.AudioForceLevel).HasValue &&
                  LookLabKeyMap.Find(LookLabAction.AudioEp1Exact).HasValue, string.Join("; ", LookLabKeyMap.FindConflicts().ToArray()));
        }

        static void Validate(Result r, string scenePath, bool night)
        {
            string n = System.IO.Path.GetFileNameWithoutExtension(scenePath) + ".";
            int cams = 0, mains = 0, listeners = 0;
            foreach (var c in UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) { cams++; if (c.CompareTag("MainCamera")) mains++; }
            foreach (var l in UnityEngine.Object.FindObjectsByType<AudioListener>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) if (l.enabled) listeners++;
            Check(r, n + "active cameras == 1", cams == 1, cams);
            Check(r, n + "active MainCamera == 1", mains == 1, mains);
            Check(r, n + "active AudioListener == 1 (S§10.1)", listeners == 1, listeners);
            var lis = UnityEngine.Object.FindFirstObjectByType<AudioListener>(FindObjectsInactive.Include);
            var fol = lis != null ? lis.GetComponent<FtfListenerFollower>() : null;
            Check(r, n + "listener unparented under " + RootName + ", active, FtfListenerFollower wired to the rig switcher (S§10.2)",
                  lis != null && lis.gameObject.activeInHierarchy && lis.transform.parent != null && lis.transform.parent.name == RootName && fol != null &&
                  fol.switcher != null && fol.switcher == UnityEngine.Object.FindFirstObjectByType<FtfRigSwitcher>(FindObjectsInactive.Include), lis != null ? lis.name : "null");

            var ar = UnityEngine.Object.FindFirstObjectByType<FtfAudioRoot>(FindObjectsInactive.Include);
            Check(r, n + "audio root LookLabRuntime/Audio with the FtfAudio mixer (S§10.1)", ar != null && ar.mixer != null && ar.transform.parent != null && ar.transform.parent.name == RootName,
                  ar != null && ar.mixer != null ? ar.mixer.name : "null");

            if (scenePath != GreyBoxPath) ValidateAudio(r, n, night);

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
