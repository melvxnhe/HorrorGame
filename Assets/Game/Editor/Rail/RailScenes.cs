// RailScenes.cs  -  builds the rail scenes from code (Design/Train/BUILD_PROMPT.md R2/R5/R6). Scenes are generator output, never hand-edited.
// Per scene: new empty scene -> render settings (ambient Source Color, skybox, no fog; the town's IwTimeSet for evening / night) ->
// sun or moon and the glow of the sky (AddSky) -> static content (StationBuilder / CarriageBuilder) -> IwatsukiRuntime (player, walking
// rig, post volume, switcher, the ONE AudioListener, FtfAudio root and ambience, footsteps; a copy of the town's runtime essentials so
// GameAssembler works unchanged) -> save -> build settings -> GameAssembler.Assemble (GameRuntime + StepRail) -> bake -> save.
// Lighting settings: one .lighting asset per rail scene next to it (the town's assets are never touched); 5 texels per unit, page 512.
// Batch (one Unity process at a time):
//   Tools/unity/run_method.sh Game.EditorTools.RailScenes.BuildIwatsukiBatch    (evening + night)
//   Tools/unity/run_method.sh Game.EditorTools.RailScenes.BuildHigashiBatch
//   Tools/unity/run_method.sh Game.EditorTools.RailScenes.BuildTrainBatch
//   add -railNoBake to skip the bakes (fast layout passes), -railOnly=evening|night for one time of day
// Lines: FTF-BUILD, FTF-CHECK (PASS / FAIL / WARN), FTF-BAKE. Exit 0 = no FAIL.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using FtfLook.EditorTools;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using AudioPresets = FtfAudio.EditorTools.FtfAudioPresetBuilder;
using Debug = UnityEngine.Debug;

namespace Game.EditorTools
{
    public static class RailScenes
    {
        public const string Dir = "Assets/Iwatsuki/Scenes/Station";
        public const float TexelsPerUnit = 5f;

        public enum Kind { Iwatsuki, Higashi, Train }

        public static string PathOf(Kind k, bool night)
        {
            string t = night ? "Night" : "Evening";
            return Dir + "/" + (k == Kind.Iwatsuki ? "Iwatsuki_Station_" : k == Kind.Higashi ? "Higashi_Station_" : "Train_Interior_") + t + ".unity";
        }

        [MenuItem("Tools/Game/Rail/Build Iwatsuki Station")] static void MenuIwatsuki() { BuildKind(Kind.Iwatsuki); }
        [MenuItem("Tools/Game/Rail/Build Higashi Station")] static void MenuHigashi() { BuildKind(Kind.Higashi); }
        [MenuItem("Tools/Game/Rail/Build Train Interior")] static void MenuTrain() { BuildKind(Kind.Train); }
        public static void BuildIwatsukiBatch() { Batch(() => BuildKind(Kind.Iwatsuki)); }
        public static void BuildHigashiBatch() { Batch(() => BuildKind(Kind.Higashi)); }
        public static void BuildTrainBatch() { Batch(() => BuildKind(Kind.Train)); }
        public static void BuildAllBatch() { Batch(() => BuildKind(Kind.Iwatsuki) & BuildKind(Kind.Higashi) & BuildKind(Kind.Train)); }
        public static void BakeAllBatch() { Batch(() => { bool ok = true; foreach (Kind k in Enum.GetValues(typeof(Kind))) foreach (bool n in Times()) ok &= Bake(PathOf(k, n), n); return ok; }); }

        static bool s_noBake;                                                    // step "make"
        /// <summary>Several steps in one Editor: -railSeq=build:Train:evening;shot:Train_Interior_Evening;bake:Higashi:night (shot: as -railOnly of
        /// RailCapture, 960 x 540; make: build without the bake; test: RailTests; materials: the town's materials; car: writes meshes and materials of the moving trains again, no bake needed). With -railQuick to judge a change.</summary>
        public static void SeqBatch()
        {
            Batch(() =>
            {
                bool ok = Arg("-railSeq") != null; if (!ok) Debug.LogError("FTF-BUILD no -railSeq=<steps>");
                foreach (var step in (Arg("-railSeq") ?? "").Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
                {
                    var p = step.Split(':'); bool done;
                    if (p[0] == "shot") done = RailCapture.Capture(960, 540, p[1]);
                    else if (p[0] == "car") done = CarriageBuilder.RebuildTrainAssets();
                    else if (p[0] == "test") done = RailTests.Run();
                    else if (p[0] == "materials") done = IwMaterialBuilder.Build();                // the town kits of the stations need them (FR-483)
                    else { var k = (Kind)Enum.Parse(typeof(Kind), p[1]); bool night = p[2] == "night"; s_noBake = p[0] == "make"; done = p[0] == "bake" ? Bake(PathOf(k, night), night) : Build(k, night); s_noBake = false; }
                    Debug.Log("FTF-BUILD rail step " + step + ": " + (done ? "done" : "FAIL")); ok &= done;
                }
                return ok;
            });
        }

        static void Batch(Func<bool> f)
        {
            int code = 1;
            try { code = f() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static string Arg(string name)
        {
            foreach (var a in Environment.GetCommandLineArgs()) if (a.StartsWith(name + "=", StringComparison.Ordinal)) return a.Substring(name.Length + 1);
            return null;
        }
        static bool Has(string name) { return Array.IndexOf(Environment.GetCommandLineArgs(), name) >= 0; }
        /// <summary>-railQuick: a coarse bake (about a quarter of the time) to judge a change by; never for scenes that are kept.</summary>
        static bool Quick { get { return Has("-railQuick"); } }
        static float QuickTexels { get { float t; return float.TryParse(Arg("-railTexels"), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out t) ? t : 2f; } }     // -railTexels=5: steps and thin parts at their real density
        static IEnumerable<bool> Times()
        {
            string only = Arg("-railOnly");
            if (only == null || only == "evening") yield return false;
            if (only == null || only == "night") yield return true;
        }

        public static bool BuildKind(Kind k)
        {
            bool ok = true;
            foreach (bool n in Times()) ok &= Build(k, n);
            GameBuild.SetBuildSettings();
            return ok;
        }

        /// <summary>The generator code of one kind of rail scene (IwWorldStamp, FR-134): this file, the station or the carriage builder, the shared sizes and time sets.</summary>
        public static List<string> SourceFiles(Kind k)
        {
            const string dir = "Assets/Game/Editor/Rail";
            var files = Directory.GetFiles(dir, (k == Kind.Train ? "CarriageBuilder" : "StationBuilder") + "*.cs").Select(f => f.Replace('\\', '/')).ToList();
            files.Add(dir + "/RailScenes.cs"); files.Add("Assets/Game/Runtime/Rail/RailLayout.cs"); files.Add(IwWorldConfig.Root + "/Editor/IwWorldConfig.cs");
            return files;
        }

        // ------------------------------------------------------------------ one scene

        public static bool Build(Kind k, bool night)
        {
            var ts = night ? IwWorldConfig.Night : IwWorldConfig.Evening;
            string path = PathOf(k, night);
            var log = new List<string>();
            int fails = 0;
            RailAssets.Begin(Path.GetFileNameWithoutExtension(path));
            Debug.Log("FTF-BUILD rail scene " + path + ": start");
            Directory.CreateDirectory(Dir);
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            SceneManager.SetActiveScene(scene);

            RenderSettings.fog = false;                                              // §10.3 step 13
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = ts.ambient;
            var sky = AssetDatabase.LoadAssetAtPath<Material>(ts.skyMaterial);
            if (sky == null) Debug.LogWarning("FTF-CHECK WARN sky material missing: " + ts.skyMaterial);
            RenderSettings.skybox = sky;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            RenderSettings.reflectionIntensity = ts.reflectionIntensity;

            var world = new GameObject("RailWorld").transform;
            if (k != Kind.Train) AddSky(world, ts);                                  // the carriage set brings its own (CarriageBuilder.BuildCruiseSet)

            Vector3 spawn; float yaw;
            GameObject content;
            switch (k)
            {
                case Kind.Iwatsuki:
                    content = StationBuilder.BuildIwatsuki(world, night, log);
                    spawn = RailLayout.SpawnFromTown; yaw = RailLayout.SpawnFromTownYaw;
                    break;
                case Kind.Higashi:
                    content = StationBuilder.BuildHigashi(world, night, log);
                    var sp = content != null ? content.transform.Find(StationNames.Higashi.SpawnIsland) : null;
                    spawn = sp != null ? sp.position : new Vector3(0f, RailLayout.PlatformTopY, 0f); yaw = sp != null ? sp.eulerAngles.y : 90f;
                    break;
                default:
                    content = CarriageBuilder.BuildCruiseSet(world, night, log);
                    spawn = new Vector3(0f, RailLayout.CarFloorY, 0f); yaw = 90f;
                    break;
            }
            foreach (var l in log) Debug.Log("FTF-BUILD   " + l);
            Check(ref fails, "content built (" + k + ")", content != null, content != null ? content.name : "null");

            Physics.SyncTransforms();
            var runtime = RailRuntimeBuilder.Build(scene, ts, spawn, yaw, ref fails);
            IwWorldBuilder.Stamp(runtime, SourceFiles(k));                           // FR-134

            EditorSceneManager.SaveScene(scene, path);
            AssetDatabase.SaveAssets();
            GameBuild.SetBuildSettings();
            Debug.Log("FTF-BUILD rail scene saved " + path);

            bool asm = GameAssembler.Assemble(path);
            Check(ref fails, "GameAssembler " + Path.GetFileNameWithoutExtension(path), asm, asm ? "0 FAIL" : "FAIL lines above");
            Check(ref fails, "every corner of every mesh is a number (FR-485)", RailAssets.Broken.Count == 0, string.Join(", ", RailAssets.Broken));
            Check(ref fails, "no asset is shared with another scene that needs it different (R4R-2)", RailAssets.Clashes.Count == 0, RailAssets.Written + " meshes and materials written" + string.Concat(RailAssets.Clashes.Select(c => ", " + c)));

            if (!Has("-railNoBake") && !s_noBake) { if (!Bake(path, night)) fails++; }
            Debug.Log("FTF-BUILD rail scene " + path + ": done, " + fails + " FAIL");
            return fails == 0;
        }

        /// <summary>Sun or moon and the bright side of the sky, as in the town (FR-290, FR-482): Baked and wide at dusk and at night, so the light of the west
        /// has a side but no edge. Until then they were Realtime with hard shadows (§10.3 step 7): salmon patches on walls, steps and seats, although the
        /// sun has set, and in the moving car they stood still while trees and poles went by. The trains take both from the light probes. One time set
        /// (skyAngle 0) still gives the old light. `scale` on both. Returns the number of lights.</summary>
        public static int AddSky(Transform parent, IwTimeSet ts, float scale = 1f)
        {
            bool wide = ts.skyAngle > 0f;
            var sun = SkyLight(parent, ts.night ? Iwatsuki.IwDrawDistance.MoonName : "Sun", ts.sunColor, (wide ? ts.skyIntensity : ts.sunIntensity) * scale, ts.sunAzimuth, wide ? ts.skyElevation : ts.sunElevation, ts.skyAngle);
            RenderSettings.sun = sun;
            if (ts.glowIntensity <= 0f) return 1;
            SkyLight(parent, "SkyGlow", ts.glowColor, ts.glowIntensity * scale, ts.glowAzimuth, ts.glowElevation, ts.glowAngle);
            return 2;
        }

        static Light SkyLight(Transform parent, string name, Color color, float intensity, float azimuth, float elevation, float angle)
        {
            var go = new GameObject(name); go.transform.SetParent(parent, false);
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional; l.color = color; l.intensity = intensity; l.shadows = LightShadows.Soft;
            l.lightmapBakeType = angle > 0f ? LightmapBakeType.Baked : LightmapBakeType.Realtime; if (angle > 0f) l.shadowAngle = angle;
            // station axes: +x = east along the line; the line runs at bearing 47 in the town, so world azimuth a maps to scene a - 47 + 90
            var f = new IwTimeSet { sunAzimuth = azimuth, sunElevation = elevation }.SunForward;
            go.transform.rotation = Quaternion.Euler(0f, 90f - 47f, 0f) * Quaternion.LookRotation(f, Vector3.up);
            Debug.Log("FTF-BUILD " + name + ": " + l.lightmapBakeType + ", intensity " + intensity.ToString("0.00", CultureInfo.InvariantCulture) + ", " + angle.ToString("0", CultureInfo.InvariantCulture) + " degrees wide, forward " + go.transform.forward);
            return l;
        }

        static void Check(ref int fails, string name, bool pass, object actual)
        {
            if (!pass) fails++;
            Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS" : "FAIL") + " " + actual);
        }

        // ------------------------------------------------------------------ bake

        static LightingSettings ApplyLighting(string scenePath, IwTimeSet ts)
        {
            string path = Path.ChangeExtension(scenePath, ".lighting");
            var ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(path);
            bool isNew = ls == null;
            if (isNew) ls = new LightingSettings();
            ls.name = Path.GetFileNameWithoutExtension(scenePath);
            ls.bakedGI = true; ls.realtimeGI = false;                                     // CLAUDE.md lighting: Baked GI on, Realtime GI off
            ls.mixedBakeMode = MixedLightingMode.Shadowmask;
            ls.directionalityMode = LightmapsMode.CombinedDirectional;
            ls.lightmapper = LightingSettings.Lightmapper.ProgressiveCPU;
            ls.lightmapMaxSize = 512;
            ls.lightmapResolution = TexelsPerUnit;
            ls.lightmapPadding = IwWorldConfig.LightmapPadding;
            ls.lightmapCompression = IwWorldConfig.CompressLightmaps ? LightmapCompression.HighQuality : LightmapCompression.None;
            ls.directSampleCount = IwWorldConfig.DirectSamples; ls.indirectSampleCount = IwWorldConfig.IndirectSamples;
            ls.environmentSampleCount = IwWorldConfig.EnvironmentSamples; ls.maxBounces = IwWorldConfig.Bounces;
            if (Quick)
            {
                ls.lightmapResolution = QuickTexels; ls.directSampleCount = 32; ls.indirectSampleCount = 96; ls.environmentSampleCount = 64; ls.maxBounces = 2;
                Debug.LogWarning("FTF-BAKE quick bake (-railQuick): for judging only, bake again without the switch before the scene is used");
            }
            ls.filteringMode = LightingSettings.FilterMode.Auto;
            ls.indirectScale = ts.indirectIntensity;
            ls.ao = false;
            if (isNew) AssetDatabase.CreateAsset(ls, path); else EditorUtility.SetDirty(ls);
            Lightmapping.lightingSettings = ls;
            return ls;
        }

        public static bool Bake(string path, bool night)
        {
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN bake: scene missing " + path); return true; }
            var ts = night ? IwWorldConfig.Night : IwWorldConfig.Evening;
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            SceneManager.SetActiveScene(scene);
            var ls = ApplyLighting(path, ts);
            Debug.Log("FTF-BAKE start " + Path.GetFileNameWithoutExtension(path) + ": " + ls.lightmapResolution + " texels/unit, page " + ls.lightmapMaxSize + ", cores " + SystemInfo.processorCount);
            Lightmapping.Clear();
            var sw = Stopwatch.StartNew();
            bool ok; IwMaterialBuilder.MarksForBake(true);                                     // FR-731
            try { ok = Lightmapping.Bake(); } finally { IwMaterialBuilder.MarksForBake(false); }
            sw.Stop();
            Debug.Log("FTF-BAKE Lightmapping.Bake() returned " + ok + " after " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
            if (!ok) return false;
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            int fails = 0;
            var maps = LightmapSettings.lightmaps;
            Check(ref fails, "bake " + scene.name + ": lightmap pages", maps.Length > 0, maps.Length + " pages");
            var lp = LightmapSettings.lightProbes;
            Check(ref fails, "bake " + scene.name + ": light probes baked", lp != null && lp.count > 0, lp != null ? lp.count : 0);
            var rps = UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None);
            Check(ref fails, "bake " + scene.name + ": reflection probes baked", rps.All(r => r.mode != ReflectionProbeMode.Baked || r.bakedTexture != null), rps.Count(r => r.bakedTexture != null) + " of " + rps.Length);
            return fails == 0;
        }
    }

    /// <summary>Which scene wrote which mesh or material in this Editor run. The evening and the night of a station (and the trains in both stations) share
    /// asset files; if two of them write different things to one path, the scene built last changes the other one: the evening stations showed the
    /// burning tubes of the night (R4R-2, FR-481). Every writer of the station and carriage builders reports here; RailScenes.Build fails on a clash.
    /// It sees what is built in one run: evening and night of a kind are (RailScenes.Times).</summary>
    public static class RailAssets
    {
        static readonly Dictionary<string, KeyValuePair<string, int>> s_seen = new Dictionary<string, KeyValuePair<string, int>>();
        static string s_scene = "?";
        public static readonly List<string> Clashes = new List<string>(), Broken = new List<string>();
        public static int Written { get; private set; }

        public static void Begin(string scene) { s_scene = scene; Clashes.Clear(); Broken.Clear(); Written = 0; }

        public static void Wrote(string path, UnityEngine.Object o)
        {
            int h = o is Mesh ? Hash((Mesh)o) : EditorJsonUtility.ToJson(o).GetHashCode(); KeyValuePair<string, int> was; Written++;
            if (s_seen.TryGetValue(path, out was) && was.Key != s_scene && was.Value != h) Clashes.Add(Path.GetFileNameWithoutExtension(path) + " (" + was.Key + ")");
            s_seen[path] = new KeyValuePair<string, int>(s_scene, h);
            if (o is Mesh && ((Mesh)o).vertices.Any(p => float.IsNaN(p.x + p.y + p.z) || float.IsInfinity(p.x + p.y + p.z))) Broken.Add(Path.GetFileNameWithoutExtension(path));      // its bounds are wrong then: it vanishes at the edge of the picture
        }

        static int Hash(Mesh m)
        {
            unchecked
            {
                int h = 17; foreach (var p in m.vertices) h = h * 31 + p.GetHashCode();
                foreach (var p in m.uv) h = h * 31 + p.GetHashCode();
                for (int s = 0; s < m.subMeshCount; s++) { h = h * 31 + s; foreach (int i in m.GetTriangles(s)) h = h * 31 + i; }
                return h;
            }
        }
    }

    /// <summary>The run-time root of a rail scene, named like the town's ("IwatsukiRuntime") so GameAssembler works unchanged:
    /// Player (CharacterController 1.8 m, IwWalker swapped for GamePlayer by GameAssembler, Head 1.6 m, FtfRig_Walking), FtfPostVolume,
    /// RigSwitcher + FtfScreenFade, TimeOfDay, the ONE AudioListener (audio rule 3), FtfAudioRoot + AudioPlayer + AmbienceController
    /// (evening / night profile, no car spawners), FtfFootsteps on the bob (audio rule 4). Mirrors IwWorldBuilder.BuildRuntime.</summary>
    public static class RailRuntimeBuilder
    {
        static FtfAudioSourcePreset Src(string name, ref int fails)
        {
            var p = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(AudioPresets.SourcePath(name));
            if (p == null) { fails++; Debug.LogError("FTF-CHECK audio source preset " + name + ": FAIL missing"); }
            return p;
        }

        public static GameObject Build(Scene scene, IwTimeSet ts, Vector3 feet, float yaw, ref int fails)
        {
            var root = new GameObject(GameAssembler.IwRuntimeName);
            SceneManager.MoveGameObjectToScene(root, scene);

            var player = new GameObject("Player"); player.transform.SetParent(root.transform, false);
            var cc = player.AddComponent<CharacterController>();
            cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0f, 0.9f, 0f); cc.stepOffset = 0.3f; cc.slopeLimit = 45f;
            var walker = player.AddComponent<Iwatsuki.IwWalker>();
            walker.eyeHeight = 1.6f;
            var head = new GameObject("Head").transform; head.SetParent(player.transform, false); head.localPosition = new Vector3(0f, walker.eyeHeight, 0f);
            walker.head = head;
            player.transform.SetPositionAndRotation(feet + Vector3.up * 0.05f, Quaternion.Euler(0f, yaw, 0f));

            FtfViewpointRig rig = null;
            var rigPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath("Walking"));
            if (rigPrefab == null) { fails++; Debug.LogError("FTF-CHECK walking rig prefab: FAIL missing"); }
            else
            {
                var rigGo = (GameObject)PrefabUtility.InstantiatePrefab(rigPrefab, head);
                rigGo.transform.localPosition = Vector3.zero; rigGo.transform.localRotation = Quaternion.identity;
                rig = rigGo.GetComponent<FtfViewpointRig>();
                walker.walkingRig = rig;
                foreach (var al in rigGo.GetComponentsInChildren<AudioListener>(true))
                {
                    try { UnityEngine.Object.DestroyImmediate(al); }
                    catch (Exception) { PrefabUtility.UnpackPrefabInstance(rigGo, PrefabUnpackMode.OutermostRoot, InteractionMode.AutomatedAction); if (al != null) UnityEngine.Object.DestroyImmediate(al); }
                }
            }

            var vp = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.VolumePrefabPath);
            if (vp == null) { fails++; Debug.LogError("FTF-CHECK FtfPostVolume prefab: FAIL missing"); }
            else
            {
                var vgo = (GameObject)PrefabUtility.InstantiatePrefab(vp, root.transform);
                var vol = vgo.GetComponent("PostProcessVolume");
                var lc = rig != null ? rig.GetComponent<FtfLookCamera>() : null;
                if (lc != null && vol != null)
                {
                    var so = new SerializedObject(lc); var pv = so.FindProperty("postVolume");
                    if (pv != null) { pv.objectReferenceValue = vol; so.ApplyModifiedPropertiesWithoutUndo(); }
                }
            }

            var swGo = new GameObject("RigSwitcher"); swGo.transform.SetParent(root.transform, false);
            var fade = swGo.AddComponent<FtfScreenFade>();
            var sw = swGo.AddComponent<FtfRigSwitcher>();
            sw.rigs = new List<FtfViewpointRig>(); if (rig != null) sw.rigs.Add(rig);
            sw.startIndex = 0; sw.fade = fade;
            var todGo = new GameObject("TimeOfDay"); todGo.transform.SetParent(root.transform, false);
            var tod = todGo.AddComponent<Iwatsuki.IwTimeOfDay>();
            tod.night = ts.night; tod.day = ts.day; tod.rigs = rig != null ? new[] { rig } : new FtfViewpointRig[0]; tod.emissives = null;
            if (rig != null && ts.night) { try { rig.SetDark(true); } catch (Exception) { } }

            var alGo = new GameObject("AudioListener"); alGo.transform.SetParent(root.transform, false);
            alGo.AddComponent<AudioListener>();
            var follower = alGo.AddComponent<FtfListenerFollower>(); follower.switcher = sw;

            var audioGo = new GameObject("Audio"); audioGo.transform.SetParent(root.transform, false);
            var audioRoot = audioGo.AddComponent<FtfAudioRoot>();
            audioRoot.mixer = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>(FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath);
            if (audioRoot.mixer == null) { fails++; Debug.LogError("FTF-CHECK mixer: FAIL missing"); }
            var prof = AssetDatabase.LoadAssetAtPath<FtfAmbienceProfile>(ts.night ? AudioPresets.NightProfilePath : AudioPresets.EveningProfilePath);
            if (prof == null) { fails++; Debug.LogError("FTF-CHECK ambience profile: FAIL missing"); }
            var apGo = new GameObject("AudioPlayer"); apGo.transform.SetParent(audioGo.transform, false);
            var ap = apGo.AddComponent<FtfAudioPlayer>(); ap.poolSize = 16; ap.seed = 12345;
            var droneAnchor = new GameObject("DroneAnchor").transform; droneAnchor.SetParent(audioGo.transform, false);
            droneAnchor.position = feet + new Vector3(0f, 1.5f, 0f);
            var ctlGo = new GameObject("AmbienceController"); ctlGo.transform.SetParent(audioGo.transform, false);
            var ctl = ctlGo.AddComponent<FtfAmbienceController>();
            ctl.profile = prof;
            ctl.bedPreset = Src("Bed2D", ref fails); ctl.underscorePreset = Src("Underscore", ref fails); ctl.humPreset = Src("RoomHum3D", ref fails);
            ctl.propPreset = Src("Prop3D", ref fails); ctl.vehiclePreset = Src("Vehicle3D", ref fails);
            ctl.humAnchor = null; ctl.alarmAnchor = null; ctl.droneAnchor = droneAnchor; ctl.spawners = new FtfVehicleSpawner[0]; ctl.player = ap;

            var map = AssetDatabase.LoadAssetAtPath<FtfSurfaceMap>(IwWorldConfig.SurfaceMapPath) ?? AssetDatabase.LoadAssetAtPath<FtfSurfaceMap>(AudioPresets.SurfaceMapPath);
            var fs = player.AddComponent<FtfFootsteps>();
            fs.headBob = rig != null ? rig.GetComponent<FtfHeadBob>() : null; fs.feet = player.transform;
            fs.map = map; fs.preset = Src("Body2D", ref fails); fs.profile = prof; fs.group = "Footsteps";
            if (fs.headBob == null) { fails++; Debug.LogError("FTF-CHECK footsteps wired to FtfHeadBob: FAIL (no walking rig)"); }
            Debug.Log("FTF-BUILD rail runtime: player at " + feet + " yaw " + yaw + ", profile " + (prof != null ? prof.name : "none"));
            return root;
        }
    }
}
