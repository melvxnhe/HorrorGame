// IwWorldBuilder.cs  -  builds the Iwatsuki street world scenes from scratch (WORLD.md, brief W§8 / W§10; report §7, §10.3):
//   Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity and Iwatsuki_Night.unity (same world; the IwTimeSet in IwWorldConfig differs).
// Steps of Build(ts), all generator code (no hand edits in the scenes; a re-run rebuilds everything):
//   1  materials from the registries (IwMaterialBuilder), FtfLook camera / rig prefabs if missing, the axis self-check (IW_AxisProbe.fbx)
//   2  World/Chunks: every FBX in Assets/Iwatsuki/Art/World under a wrapper at the origin with the axis rotation (WORLD.md), materials
//      replaced by Assets/Iwatsuki/Materials/<name>.mat, static (Contribute GI, Batching, Reflection Probe), lightmapped, MeshColliders with
//      a footstep PhysicsMaterial (S§5.2)
//   3  World/Kit: layout.props as instances of generated kit prefabs (Assets/Iwatsuki/Generated/Kit, one per Art/Kit/<kit>.fbx), total yaw = facing
//   4  World/Vegetation: layout.vegetation -> Tree_* kit pieces scaled to the layout height (ids in nature_baked_ids.json are skipped)
//   5  World/Boundaries: invisible box colliders along layout.boundaries; a safety floor just under street level
//   6  Lighting: sun / moon (Realtime, soft shadows), lamps from layout.lamps (Baked; `mixed: true` -> Mixed, at most 4 overlapping),
//      light probes, reflection probes, ambient Source Color, fog off, sky, LightingSettings (Baked GI, Shadowmask, Directional)
//   7  Night-only emissive materials (IwNightEmissives)
//   8  IwatsukiRuntime: Player (IwWalker + walking rig + FtfFootsteps), FtfPostVolume, RigSwitcher, TimeOfDay, the ONE AudioListener
//      (unparented from any camera, FtfListenerFollower), Audio (FtfAudioRoot, ambience; car spawners off, IwWorldConfig), Spawns (IwSpawnPoint per layout spawn)
//   9  build settings: both scenes added, every other scene kept (LookLabAssembler.SetBuildSettings keeps them too)
// Robust to missing art: a missing FBX / kit / material is a WARN line, never an exception.
// Batch (Tools/unity/run_method.sh Iwatsuki.EditorTools.IwWorldBuilder.<entry>): BuildEveningBatch, BuildNightBatch, BuildAllBatch,
//   BakeEveningBatch, BakeNightBatch, BakeDayBatch (IwWorldBuilder.Lighting.cs), PatchPerfBatch, OcclusionBatch (IwWorldBuilder.Perf.cs). Lines: FTF-BUILD (actions), FTF-CHECK (PASS / FAIL / WARN). Exit 0 = no FAIL.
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
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string WorldRootName = "World";
        public const string RuntimeRootName = "IwatsukiRuntime";

        class Result
        {
            public int fails, warns;
            public readonly List<string> missingKits = new List<string>();
            public readonly HashSet<string> missingMaterials = new HashSet<string>();
            public int chunks, chunkRenderers, meshColliders, kitInstances, vegInstances, vegSkipped, boundarySegments, lampsBaked, lampsMixed, demoted;
        }

        static void Check(Result r, string name, bool pass, object actual)
        {
            if (!pass) r.fails++;
            Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS" : "FAIL") + " " + actual);
        }
        static void Warn(Result r, string msg) { r.warns++; Debug.LogWarning("FTF-CHECK WARN " + msg); }
        static string F(float v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }
        static string V(Vector3 v) { return "(" + F(v.x) + ", " + F(v.y) + ", " + F(v.z) + ")"; }

        // ------------------------------------------------------------------ entries

        [MenuItem("Tools/Iwatsuki/Build Evening Scene")] static void MenuEvening() { ResetGeneratedAssetFlags(); Build(IwWorldConfig.Evening); }
        [MenuItem("Tools/Iwatsuki/Build Night Scene")] static void MenuNight() { ResetGeneratedAssetFlags(); Build(IwWorldConfig.Night); }
        [MenuItem("Tools/Iwatsuki/Build Day Scene")] static void MenuDay() { ResetGeneratedAssetFlags(); Build(IwWorldConfig.Day); }

        /// <summary>The town-life lane graph, vehicle and train prefabs are built once per run (shared by the three scenes); a new run in
        /// the same Editor session builds them again (review M5: the flags used to stay set for the whole session).</summary>
        static void ResetGeneratedAssetFlags() { trafficAssetsDone = false; trainAssetsDone = false; }

        public static void BuildEveningBatch() { RunBatch(() => Build(IwWorldConfig.Evening)); }
        public static void BuildNightBatch() { RunBatch(() => Build(IwWorldConfig.Night)); }
        public static void BuildDayBatch() { RunBatch(() => Build(IwWorldConfig.Day)); }
        public static void BuildAllBatch() { RunBatch(() => Build(IwWorldConfig.Evening) & Build(IwWorldConfig.Night) & Build(IwWorldConfig.Day)); }

        static void RunBatch(Func<bool> a)
        {
            ResetGeneratedAssetFlags();
            int code = 1;
            try { code = a() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ which code built a world (FR-134)

        /// <summary>What shapes a town scene below GameRuntime: this class, its materials and constants, and the layout, lane and stop data. Models,
        /// textures and timetables are linked assets, a change of theirs needs no new build.</summary>
        public static List<string> SourceFiles()
        {
            var files = Directory.GetFiles(IwWorldConfig.Root + "/Editor", "IwWorldBuilder*.cs").Select(f => f.Replace('\\', '/')).ToList();
            foreach (var n in new[] { "IwWorldConfig.cs", "IwMaterialBuilder.cs", "IwLayout.cs" }) files.Add(IwWorldConfig.Root + "/Editor/" + n);
            files.Add(IwWorldConfig.LayoutPath); files.Add(LanesJsonPath); files.Add(TransitLayoutPath); files.Add(SmallLifePath);
            return files;
        }

        /// <summary>Writes the hash of the generator sources on IwatsukiRuntime (town and rail scenes).</summary>
        public static void Stamp(GameObject runtimeRoot, IEnumerable<string> sources)
        {
            var s = runtimeRoot.GetComponent<Iwatsuki.IwWorldStamp>();
            if (s == null) s = runtimeRoot.AddComponent<Iwatsuki.IwWorldStamp>();
            s.source = IwEditorUtil.HashFiles(sources);
        }

        // ------------------------------------------------------------------ build

        static Dictionary<string, Material> matCache;
        static Dictionary<string, IwMaterialBuilder.Spec> registry;

        /// <summary>Builds and saves one world scene. True when no FAIL line was written.</summary>
        public static bool Build(IwTimeSet ts)
        {
            var res = new Result();
            Debug.Log("FTF-BUILD Iwatsuki " + ts.name + ": start");
            AssetDatabase.Refresh();
            foreach (var d in new[] { IwWorldConfig.SceneDir, IwWorldConfig.MaterialsDir, IwWorldConfig.GeneratedDir, IwWorldConfig.KitPrefabDir }) IwEditorUtil.EnsureFolder(d);
            if (!IwMaterialBuilder.Build()) res.fails++;
            registry = IwMaterialBuilder.LoadRegistry();
            matCache = new Dictionary<string, Material>();
            if (AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath) == null) FtfLookAssetBuilder.Build();
            if (AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath("Walking")) == null) FtfRigBuilder.Build();

            IwLayout L;
            try { L = IwLayout.Load(); }
            catch (Exception e) { Debug.LogError("FTF-CHECK layout readable: FAIL " + e.Message); return false; }
            Debug.Log("FTF-BUILD layout v" + L.version + ": " + L.props.Count + " props, " + L.vegetation.Count + " vegetation, " + L.lamps.Count + " lamps, " + L.spawns.Count + " spawns, " +
                      L.boundaries.Count + " boundaries, " + L.roads.Count + " roads");

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            SceneManager.SetActiveScene(scene);
            CheckAxisMapping(res);
            var kitInfo = BuildKitPrefabs(res);

            // §10.2 step 7, §10.3 steps 4, 12, 13
            RenderSettings.fog = IwWorldConfig.Fog;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = ts.ambient;
            EnsureSkies(res);
            var sky = AssetDatabase.LoadAssetAtPath<Material>(ts.skyMaterial);
            if (sky == null) Warn(res, "sky material missing: " + ts.skyMaterial + " (camera clears to the sky colour of an empty skybox)");
            RenderSettings.skybox = sky;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            RenderSettings.reflectionIntensity = ts.reflectionIntensity;

            var world = new GameObject(WorldRootName).transform;
            BuildChunks(res, world);
            BuildKit(res, world, L, kitInfo);
            BuildVegetation(res, world, L, kitInfo);
            BuildPlants(res, world, L, kitInfo);              // more plants than the layout names (IwWorldBuilder.Plants.cs)
            BuildBoundaries(res, world, L);
            var em = BuildNightEmissives(res, world, ts);
            if (ts.day) ApplyDayMaterials(world);
            BuildLighting(res, ts, L);
            BuildProbes(res, ts, L);
            BuildRuntime(res, scene, ts, L, em);
            BuildGroundFx(res, ts, L, world);                 // contact shadows, light of the signals (IwWorldBuilder.LightPools.cs)
            BuildSmallLife(res, ts, L, world);                // cloth in the wind, insects, a dripping hose (IwWorldBuilder.SmallLife.cs)

            ApplyLightingSettings(ts);
            FtfProjectSetup.ApplySceneDefaults(scene);
            string path = IwWorldConfig.ScenePath(ts);
            EditorSceneManager.MarkSceneDirty(scene);
            bool saved = EditorSceneManager.SaveScene(scene, path);
            AssetDatabase.SaveAssets();
            Check(res, ts.name + " scene saved " + path, saved, saved);
            AddScenesToBuildSettings();

            Debug.Log("FTF-BUILD Iwatsuki " + ts.name + " counts: chunks " + res.chunks + " (" + res.chunkRenderers + " renderers, " + res.meshColliders + " MeshColliders), kit instances " + res.kitInstances +
                      ", vegetation " + res.vegInstances + " (+" + res.vegSkipped + " skipped as baked into nature chunks), boundary segments " + res.boundarySegments +
                      ", lamps Baked " + res.lampsBaked + " / Mixed " + res.lampsMixed + (res.demoted > 0 ? " (" + res.demoted + " demoted to Baked)" : "") + ", night-emissive slots " + (em != null ? em.Count : 0));
            if (res.missingKits.Count > 0) Warn(res, "kit FBX missing for " + res.missingKits.Count + " kit names: " + string.Join(", ", res.missingKits.Distinct().OrderBy(x => x).ToArray()));
            if (res.missingMaterials.Count > 0) Warn(res, "materials not in the registry (embedded FBX placeholder kept): " + string.Join(", ", res.missingMaterials.OrderBy(x => x).ToArray()));
            Debug.Log("FTF-BUILD Iwatsuki " + ts.name + " done: " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        // ------------------------------------------------------------------ skies (fix 2026-12-09: world-owned sky materials, §10.3 step 12)

        /// <summary>Writes Assets/Iwatsuki/Generated/Sky_{Dusk,Night,Day}.mat (shader Iwatsuki/Sky) from the pictures of IwWorldConfig.SkyDir and sets
        /// the import settings of those pictures: cube maps, the mirrored ones with the roughness in their mips (specular convolution).</summary>
        static void EnsureSkies(Result res)
        {
            var sh = Shader.Find(IwSky.ShaderName);
            if (sh == null) { Warn(res, "shader " + IwSky.ShaderName + " not found"); return; }
            SkyMat(res, sh, IwWorldConfig.SkyDuskMat, IwWorldConfig.SkyHdrDusk, IwWorldConfig.SkyDuskExposure, IwWorldConfig.SkyReflDusk, IwWorldConfig.ReflDusk, IwWorldConfig.ReflFullAtDusk, IwWorldConfig.Evening.sunAzimuth);
            SkyMat(res, sh, IwWorldConfig.SkyNightMat, IwWorldConfig.SkyHdrNight, IwWorldConfig.SkyNightExposure, IwWorldConfig.SkyReflNight, IwWorldConfig.ReflNight, IwWorldConfig.ReflFullAtNight, IwWorldConfig.Night.sunAzimuth);
            SkyMat(res, sh, IwWorldConfig.SkyDayMat, IwWorldConfig.SkyHdrDay, IwWorldConfig.SkyDayExposure, IwWorldConfig.SkyReflDay, IwWorldConfig.ReflDay, IwWorldConfig.ReflFullAtDay, IwWorldConfig.Day.sunAzimuth);
            AssetDatabase.SaveAssets();
            // C5E-1, R8-3: a dark pane that mirrors the sky as bright as it is, head on, is a blank sheet. The material's share x the largest share a single pane takes of it (Iwatsuki/Window) x
            // the strength of the mirror, against the brightness of the drawn sky
            float most = LargestPaneShare();
            Check(res, "Iwatsuki/Window: largest share of a pane read from the shader", most > 0f, F(most));
            foreach (var g in new[] { "IW_Window_Dark", "IW_Bldg_CivicGlass", "IW_Bldg_ShopGlass" })
            {
                var pane = AssetDatabase.LoadAssetAtPath<Material>(IwWorldConfig.MaterialsDir + "/" + g + ".mat"); if (pane == null || !pane.HasProperty("_MirrorFront")) continue;      // the materials come later in a first build
                float atDusk = most * pane.GetFloat("_MirrorFront") * IwWorldConfig.ReflDusk / IwWorldConfig.SkyDuskExposure, atNight = most * pane.GetFloat("_MirrorFront") * IwWorldConfig.ReflNight / IwWorldConfig.SkyNightExposure;
                Check(res, g + " shows what is behind it, not only the sky", atDusk <= 1f && atNight <= 1f, "head on its brightest pane mirrors " + F(atDusk) + " of the evening sky, " + F(atNight) + " of the night sky (1 at most)");
            }
            // the turn of the sky: none in the town, the station's 43 degrees for a sun turned by as much (RailScenes.AddSun)
            float own = IwSky.TurnFor(IwWorldConfig.Evening.SunForward, IwWorldConfig.Evening.sunAzimuth), rail = IwSky.TurnFor(Quaternion.Euler(0f, 43f, 0f) * IwWorldConfig.Night.SunForward, IwWorldConfig.Night.sunAzimuth);
            Check(res, "sky follows the light", Mathf.Abs(own) < 0.1f && Mathf.Abs(rail - 43f) < 0.1f, "town " + F(own) + ", turned scene " + F(rail) + " degrees");
            var probe = new GameObject(IwDrawDistance.MoonName).AddComponent<Light>(); probe.type = LightType.Directional; IwDrawDistance.Apply(probe); float moon = probe.layerShadowCullDistances[0];
            probe.name = "Sun"; IwDrawDistance.Apply(probe); float sun = probe.layerShadowCullDistances[0]; UnityEngine.Object.DestroyImmediate(probe.gameObject);
            Check(res, "only the moon has a shorter shadow distance", Mathf.Approximately(moon, IwDrawDistance.MoonShadow) && sun == 0f, "moon " + F(moon) + " m, sun " + F(sun) + " (0 = the quality level's)");
            var turn = Shader.GetGlobalVector("_IwSkyTurn"); Shader.SetGlobalVector("_IwSkyTurn", new Vector4(0f, 1f, 0f, 0f));      // as in the town, whatever scene is open
            foreach (var t in IwWorldConfig.All) CheckSkySun(res, t);
            float r43 = 43f * Mathf.Deg2Rad, off; string what; Shader.SetGlobalVector("_IwSkyTurn", new Vector4(Mathf.Sin(r43), Mathf.Cos(r43), 0f, 0f));       // the stations: the picture itself turns with the light, and only with it
            var night = AssetDatabase.LoadAssetAtPath<Material>(IwWorldConfig.SkyNightMat); bool follows = SkySunOk(night, IwWorldConfig.Night, IwWorldConfig.Night.sunAzimuth + 43f, out off, out what);
            Check(res, "the drawn sky turns with the light of the rail scenes", follows && !SkySunOk(night, IwWorldConfig.Night, IwWorldConfig.Night.sunAzimuth, out off, out _), what);
            Shader.SetGlobalVector("_IwSkyTurn", turn); IwSky.Apply();
            Debug.Log("FTF-BUILD skies: " + IwWorldConfig.SkyDuskMat + ", " + IwWorldConfig.SkyNightMat + ", " + IwWorldConfig.SkyDayMat + " (Tools/world/sky/make_skies.py)");
        }

        /// <summary>The largest share of the mirror a pane of Iwatsuki/Window takes, from the line of the shader that deals the shares out (`half share = ...`); 0 = line not found.</summary>
        static float LargestPaneShare()
        {
            var sh = Shader.Find("Iwatsuki/Window"); if (sh == null) return 0f;
            var m = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(AssetDatabase.GetAssetPath(sh)), @"half share = lerp\(([0-9.]+), ([0-9.]+), Wave\(.*?\)\) \+ ([0-9.]+) \* smoothstep\(");
            if (!m.Success) return 0f;
            var n = new float[3]; for (int i = 0; i < 3; i++) n[i] = float.Parse(m.Groups[i + 1].Value, System.Globalization.CultureInfo.InvariantCulture);
            return Mathf.Max(n[0], n[1]) + n[2];
        }

        /// <summary>Bearing and height of the brightest spot of the sky as the camera draws it (the sun, the moon, at dusk a lit cloud): 24 small pictures round the
        /// horizon through the sky's own material. The picture, its import, the shader and the turn of the scene are all in it, so a sun that does not stand where
        /// the light comes from shows whatever the cause (C4G-1: it stood 62 degrees off for two weeks).</summary>
        public static Vector2 BrightestSky(Material sky)
        {
            const int N = 96; var go = new GameObject("SkyProbe") { hideFlags = HideFlags.HideAndDontSave };
            var rt = RenderTexture.GetTemporary(N, N, 0, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear); var tex = new Texture2D(N, N, TextureFormat.RGBAFloat, false, true);
            var old = RenderTexture.active; float best = -1f; var at = Vector3.forward;
            try
            {
                var c = go.AddComponent<Camera>(); c.enabled = false; c.cullingMask = 0; c.clearFlags = CameraClearFlags.Skybox; c.allowHDR = true; c.allowMSAA = false; c.fieldOfView = 45f; c.aspect = 1f; c.targetTexture = rt;
                go.AddComponent<Skybox>().material = sky;
                foreach (float up in new[] { 20f, 55f })
                    for (int k = 0; k < 12; k++)
                    {
                        go.transform.rotation = Quaternion.Euler(-up, k * 30f, 0f); c.Render();
                        RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, N, N), 0, 0); tex.Apply(); var px = tex.GetPixels();
                        for (int i = 0; i < px.Length; i++)
                        {
                            float l = px[i].r * 0.3f + px[i].g * 0.59f + px[i].b * 0.11f; if (l <= best) continue;
                            best = l; at = c.ViewportPointToRay(new Vector3((i % N + 0.5f) / N, (i / N + 0.5f) / N, 0f)).direction;
                        }
                    }
            }
            finally { RenderTexture.active = old; RenderTexture.ReleaseTemporary(rt); UnityEngine.Object.DestroyImmediate(tex); UnityEngine.Object.DestroyImmediate(go); }
            return new Vector2(Mathf.Repeat(Mathf.Atan2(at.x, at.z) * Mathf.Rad2Deg, 360f), Mathf.Asin(Mathf.Clamp(at.y, -1f, 1f)) * Mathf.Rad2Deg);
        }

        /// <summary>The sun and the moon of the sky picture stand where the scene's light comes from. At dusk the sun is down: a lit cloud on its side.</summary>
        static void CheckSkySun(Result res, IwTimeSet ts)
        {
            float off; string what; bool ok = SkySunOk(AssetDatabase.LoadAssetAtPath<Material>(ts.skyMaterial), ts, ts.sunAzimuth, out off, out what); Check(res, ts.name + " sky: its brightest spot stands where the light comes from", ok, what);
        }

        public static bool SkySunOk(Material sky, IwTimeSet ts, float azimuth, out float off, out string what)
        {
            var b = BrightestSky(sky); off = Mathf.Abs(Mathf.DeltaAngle(b.x, azimuth)); what = "bearing " + F(b.x) + ", height " + F(b.y) + ", the light " + F(azimuth) + " / " + F(ts.sunElevation);
            return off <= (ts.day || ts.night ? 3f : 40f) && (!(ts.day || ts.night) || Mathf.Abs(b.y - ts.sunElevation) <= 8f);
        }

        /// <summary>The sky materials alone (after a change of a sky picture or of its values; the scenes show them at once). Batch: exits 0 / 1.</summary>
        public static void SkiesBatch() { RunBatch(() => { var res = new Result(); EnsureSkies(res); return res.fails == 0 && res.warns == 0; }); }

        static void SkyMat(Result res, Shader sh, string matPath, string sky, float exposure, string refl, float strength, float fullAt, float lightAzimuth)
        {
            var cube = SkyCube(res, sky);
            if (cube == null) return;
            var m = AssetDatabase.LoadAssetAtPath<Material>(matPath);
            bool isNew = m == null;
            if (isNew) m = new Material(sh); else m.shader = sh;
            m.SetTexture("_Tex", cube);
            m.SetTexture("_ReflTex", SkyCube(res, refl));
            m.SetFloat("_Exposure", exposure); m.SetColor("_Tint", IwWorldConfig.SkyTint);
            m.SetFloat("_ReflStrength", strength); m.SetFloat("_ReflFullAt", fullAt); m.SetFloat("_LightAzimuth", lightAzimuth); m.SetFloat("_Night", matPath == IwWorldConfig.SkyNightMat ? 1f : 0f);
            if (isNew) AssetDatabase.CreateAsset(m, matPath); else EditorUtility.SetDirty(m);
        }

        /// <summary>The sky picture as a cube; imported again when its settings are not those of SkyImport.</summary>
        static Cubemap SkyCube(Result res, string path)
        {
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti == null) { Warn(res, "sky picture missing: " + path + " (Tools/world/sky/make_skies.py; CREDITS.md)"); return null; }
            if (SkyImport(ti, path)) ti.SaveAndReimport();
            var cube = AssetDatabase.LoadAssetAtPath<Cubemap>(path);
            if (cube == null) Warn(res, "sky picture " + path + " does not import as a cubemap");
            else Debug.Log("FTF-BUILD sky cube " + path + ": " + cube.width + " px, " + cube.format + ", " + cube.mipmapCount + " mips");
            return cube;
        }

        public static bool IsSky(string path) { return path.Replace('\\', '/').StartsWith(IwWorldConfig.SkyDir + "/", System.StringComparison.Ordinal); }

        /// <summary>Import settings of a sky picture (IwImportRules calls this too): a cube without seams and without mips (the sky is always read in full, C4G-5); the mirrored
        /// ones (*_refl) small, with the roughness in their mips. Returns whether anything changed.</summary>
        public static bool SkyImport(TextureImporter ti, string path)
        {
            bool refl = System.IO.Path.GetFileNameWithoutExtension(path).EndsWith("_refl", System.StringComparison.Ordinal); int max = refl ? 256 : 1024;   // of one face
            var conv = refl ? TextureImporterCubemapConvolution.Specular : TextureImporterCubemapConvolution.None;
            var set = new TextureImporterSettings(); ti.ReadTextureSettings(set);
            var std = ti.GetPlatformTextureSettings("Standalone");
            bool same = ti.textureShape == TextureImporterShape.TextureCube && set.cubemapConvolution == conv && ti.maxTextureSize == max && !std.overridden && ti.mipmapEnabled == refl &&
                        ti.wrapMode == TextureWrapMode.Clamp && ti.filterMode == FilterMode.Trilinear && set.seamlessCubemap && !ti.sRGBTexture;
            if (same) return false;
            set.textureType = TextureImporterType.Default; set.textureShape = TextureImporterShape.TextureCube; set.generateCubemap = TextureImporterGenerateCubemap.Cylindrical;
            set.cubemapConvolution = conv; set.seamlessCubemap = true; set.sRGBTexture = false; set.mipmapEnabled = refl; set.readable = false;
            set.filterMode = FilterMode.Trilinear; set.wrapMode = TextureWrapMode.Clamp;
            ti.SetTextureSettings(set);
            ti.maxTextureSize = max; ti.textureCompression = TextureImporterCompression.Compressed;
            return true;
        }

        // ------------------------------------------------------------------ day materials (W33)

        /// <summary>Day scene: every material slot whose clean name starts with one of IwWorldConfig.DayNoEmissionPrefixes gets a generated
        /// copy without emission (Generated/Day/&lt;name&gt;_Day.mat, rebuilt on every run), so lamp heads and lit windows do not glow by day; the
        /// lit house windows become the unlit ones (IwWorldConfig.DayDarkWindows).</summary>
        static void ApplyDayMaterials(Transform world)
        {
            IwEditorUtil.EnsureFolder(IwWorldConfig.DayMaterialsDir);
            var made = new Dictionary<Material, Material>();
            int slots = 0, panes = 0; var dark = RegistryMaterial(IwWorldConfig.DayDarkWindow);
            foreach (var r in world.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    var m = mats[i]; if (m == null) continue;
                    string n = IwMaterialBuilder.CleanName(m.name);
                    if (n.EndsWith("_Day", StringComparison.Ordinal))                       // a scene that has them already (relight): made again from the registry's
                    {
                        n = n.Substring(0, n.Length - 4); var own = RegistryMaterial(n); if (own == null) continue; m = own;
                    }
                    if (!IwWorldConfig.DayNoEmissionPrefixes.Any(p => n.StartsWith(p, StringComparison.Ordinal))) continue;
                    if (dark != null && IwWorldConfig.DayDarkWindows.Contains(n)) { mats[i] = dark; changed = true; panes++; continue; }
                    Material d;
                    if (!made.TryGetValue(m, out d))
                    {
                        string path = IwWorldConfig.DayMaterialsDir + "/" + n + "_Day.mat";
                        d = new Material(m) { name = n + "_Day" };
                        d.DisableKeyword("_EMISSION");
                        d.SetColor("_EmissionColor", Color.black);
                        d.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
                        AssetDatabase.DeleteAsset(path);
                        AssetDatabase.CreateAsset(d, path);
                        made[m] = d;
                    }
                    mats[i] = d; changed = true; slots++;
                }
                if (changed) r.sharedMaterials = mats;
            }
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD day materials: " + made.Count + " materials without emission, " + slots + " slots swapped, " + panes + " lit window slots unlit" + (dark == null ? " (WARN: " + IwWorldConfig.DayDarkWindow + " missing)" : ""));
            foreach (var n in IwWorldConfig.DayDarkWindows) AssetDatabase.DeleteAsset(IwWorldConfig.DayMaterialsDir + "/" + n + "_Day.mat");      // of builds before FR-594
        }

        // ------------------------------------------------------------------ build settings (HANDOVER trap: never drop other scenes)

        /// <summary>Adds (or re-enables) the two world scenes at the end of the build list; every other entry and its order is kept.</summary>
        public static void AddScenesToBuildSettings()
        {
            var list = EditorBuildSettings.scenes.ToList();
            foreach (var p in IwWorldConfig.All.Select(IwWorldConfig.ScenePath))
            {
                if (!File.Exists(p)) continue;
                int i = list.FindIndex(s => s.path == p);
                if (i >= 0) { if (!list[i].enabled) list[i] = new EditorBuildSettingsScene(p, true); }
                else list.Add(new EditorBuildSettingsScene(p, true));
            }
            EditorBuildSettings.scenes = list.ToArray();
            Debug.Log("FTF-BUILD build settings scenes: " + string.Join(", ", list.Select(s => s.path).ToArray()));
        }

        // ------------------------------------------------------------------ materials on imported models

        static Material RegistryMaterial(string cleanName)
        {
            if (string.IsNullOrEmpty(cleanName)) return null;
            Material m;
            if (matCache.TryGetValue(cleanName, out m)) return m;
            m = AssetDatabase.LoadAssetAtPath<Material>(IwMaterialBuilder.MaterialPath(cleanName));
            matCache[cleanName] = m;
            return m;
        }

        /// <summary>Replaces every material slot under `go` by the registry material of the same name (the FBX's embedded ones are placeholders).</summary>
        static void AssignMaterials(Result res, GameObject go)
        {
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    string n = mats[i] != null ? IwMaterialBuilder.CleanName(mats[i].name) : null;
                    var m = RegistryMaterial(n);
                    if (m != null) { if (mats[i] != m) { mats[i] = m; changed = true; } }
                    else if (n != null) res.missingMaterials.Add(n);
                }
                if (changed) r.sharedMaterials = mats;
            }
        }

        // ------------------------------------------------------------------ static flags, lightmap scale

        const StaticEditorFlags WorldFlags = StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic | StaticEditorFlags.OccludeeStatic;

        static void SetStatic(GameObject go, bool lightmapped, float scaleInLightmap)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
            {
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, WorldFlags);
                var mr = t.GetComponent<MeshRenderer>();
                if (mr == null) continue;
                mr.receiveGI = lightmapped ? ReceiveGI.Lightmaps : ReceiveGI.LightProbes;       // kit / vegetation: probe-lit (proposed DECISIONS row)
                mr.shadowCastingMode = ShadowCastingMode.On;
                if (lightmapped && Math.Abs(scaleInLightmap - 1f) > 1e-4f)
                {
                    var so = new SerializedObject(mr);
                    var p = so.FindProperty("m_ScaleInLightmap");
                    if (p != null) { p.floatValue = scaleInLightmap; so.ApplyModifiedPropertiesWithoutUndo(); }
                }
            }
            if (lightmapped) SetLightmapScale(go);                                      // the density table by chunk and distance to the walk routes
        }

        // ------------------------------------------------------------------ 2. world chunks

        static IEnumerable<string> Fbxs(string dir)
        {
            if (!Directory.Exists(dir)) return new string[0];
            return Directory.GetFiles(dir, "*.fbx").Select(p => p.Replace('\\', '/')).OrderBy(p => p, StringComparer.Ordinal);
        }

        static Transform Group(string name, Transform parent)
        {
            var t = new GameObject(name).transform; t.SetParent(parent, false); return t;
        }

        /// <summary>The axis wrapper (WORLD.md): a node whose local rotation maps Blender axes to the world grid.</summary>
        static Transform Wrapper(string name, Transform parent)
        {
            var t = Group(name, parent);
            t.localRotation = Quaternion.Euler(IwWorldConfig.AxisWrapperEuler);
            return t;
        }

        static void BuildChunks(Result res, Transform world)
        {
            var root = Group("Chunks", world);
            chunksRoot = root;                                       // ground snap of kit and vegetation (IwWorldBuilder.Kit.cs SnapY)
            var files = Fbxs(IwWorldConfig.WorldArtDir).ToList();
            if (files.Count == 0) Warn(res, "no world chunk FBX in " + IwWorldConfig.WorldArtDir + " yet (the scene has only kit, vegetation, lights and the safety floor)");
            var surfaceCounts = new Dictionary<string, int>();
            foreach (var f in files)
            {
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(f);
                string name = Path.GetFileNameWithoutExtension(f);
                if (model == null) { Warn(res, "chunk " + f + " did not import (not a model?)"); continue; }
                var wrap = Wrapper(name, root);
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap);
                AssignMaterials(res, inst);
                SetStatic(inst, true, 1f);
                SetChunkPerf(name, inst);
                SetPlantLight(name, inst);
                res.chunks++;
                foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (mf.sharedMesh == null || mf.GetComponent<MeshRenderer>() == null) continue;
                    res.chunkRenderers++;
                    if (IwEditorUtil.NameHasAny(mf.name, IwWorldConfig.NoColliderTokens) || IwEditorUtil.NameHasAny(name, IwWorldConfig.NoColliderTokens)) continue;
                    var mc = mf.GetComponent<MeshCollider>(); if (mc == null) mc = mf.gameObject.AddComponent<MeshCollider>();     // no "??": Unity fake-null
                    mc.sharedMesh = mf.sharedMesh;
                    string surface = SurfaceOf(res, mf);
                    mc.sharedMaterial = SurfaceMaterial(surface);
                    int c; surfaceCounts.TryGetValue(surface, out c); surfaceCounts[surface] = c + 1;
                    res.meshColliders++;
                }
            }
            Debug.Log("FTF-BUILD chunks: " + res.chunks + " FBX, " + res.chunkRenderers + " renderers, " + res.meshColliders + " MeshColliders; surfaces " +
                      string.Join(", ", surfaceCounts.OrderBy(k => k.Key).Select(k => k.Key + " " + k.Value).ToArray()));
        }

        // ------------------------------------------------------------------ footstep surfaces (S§5.2)

        static readonly Dictionary<string, PhysicsMaterial> surfaceMats = new Dictionary<string, PhysicsMaterial>();

        public static PhysicsMaterial SurfaceMaterial(string surface)
        {
            PhysicsMaterial m;
            if (surfaceMats.TryGetValue(surface, out m) && m != null) return m;
            m = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(FtfAudio.EditorTools.FtfAudioPresetBuilder.SurfaceMaterialPath(surface));
            if (m == null) Debug.LogWarning("FTF-CHECK WARN PhysicsMaterial missing: " + surface + " (run FtfAudio.EditorTools.FtfAudioPresetBuilder.BuildBatch)");
            surfaceMats[surface] = m;
            return m;
        }

        /// <summary>Footstep surface of a material name: the registry's optional "surface" field, else the keyword table, else DefaultSurface.</summary>
        public static string SurfaceOfMaterial(string materialName)
        {
            string n = IwMaterialBuilder.CleanName(materialName ?? "");
            IwMaterialBuilder.Spec s;
            if (registry != null && registry.TryGetValue(n, out s) && !string.IsNullOrEmpty(s.surface) && FtfAudio.EditorTools.FtfAudioPresetBuilder.Surfaces.Contains(s.surface)) return s.surface;
            string low = n.ToLowerInvariant();
            foreach (var row in IwWorldConfig.SurfaceKeywords)
                for (int i = 1; i < row.Length; i++) if (low.Contains(row[i])) return row[0];
            return IwWorldConfig.DefaultSurface;
        }

        /// <summary>One collider = one PhysicsMaterial: the surface of the sub-mesh with the most indices decides (index counts are metadata,
        /// so this works on Read/Write-off meshes). A renderer mixing walkable surfaces is a WARN: the owner should split the object.</summary>
        static string SurfaceOf(Result res, MeshFilter mf)
        {
            var mr = mf.GetComponent<MeshRenderer>();
            var mats = mr.sharedMaterials; var mesh = mf.sharedMesh;
            var bySurface = new Dictionary<string, long>();
            for (int i = 0; i < mats.Length && i < mesh.subMeshCount; i++)
            {
                if (mats[i] == null) continue;
                string s = SurfaceOfMaterial(mats[i].name);
                long c; bySurface.TryGetValue(s, out c); bySurface[s] = c + (long)mesh.GetIndexCount(i);
            }
            if (bySurface.Count == 0) return IwWorldConfig.DefaultSurface;
            var best = bySurface.OrderByDescending(k => k.Value).First().Key;
            if (bySurface.ContainsKey("Grass") && bySurface.Count > 1)
                Warn(res, "renderer " + mf.name + " mixes footstep surfaces (" + string.Join(", ", bySurface.Select(k => k.Key + " " + k.Value).ToArray()) + "): collider uses " + best + "; split the object in Blender to fix");
            return best;
        }
    }
}
