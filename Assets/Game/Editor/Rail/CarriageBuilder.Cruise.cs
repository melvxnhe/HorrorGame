// CarriageBuilder.Cruise.cs  -  the Train_Interior set (Design/Train/CONTRACT.md, BUILD_PROMPT R5): one static car "Car" at the origin
// (car-local = scene axes), simpler neighbour cars at +-CarLength seen through the gangway glass, scrolling scenery strips on both sides
// (SceneryStrip; far / mid / near layers + ground, textures by Tools/world/station/scenery.py), catenary masts that flick past the
// windows, the other track of the double line, the car's lights (CLAUDE.md "Lighting": baked area lights for the LED ceiling, two Mixed
// points, the time-of-day directional), a light probe group and a baked box-projected reflection probe inside the car, and an invisible
// box so the player cannot leave the car. Scene-level settings (ambient Source Color, LightingSettings, skybox) are the assembler's.
// Side L = +z: the other track runs there (track centres 3.8 m apart, scenery.json otherTrackZ), so its strips stand further out.
using System;
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    public static partial class CarriageBuilder
    {
        // ------------------------------------------------------------------ cruise set numbers
        public const float NearZL = 9.0f, NearZR = 6.5f;      // strip distances from the car's centre line (m)
        public const float MidZL = 28f, MidZR = 26f;
        public const float FarZL = 42f, FarZR = 40f;
        public const float FarParallax = 1f / 6f;               // the far skyline reads six times as far away (FR-487)
        const float FarHalf = 280f, GroundHalf = 280f;
        public const float MastZR = -2.45f, MastZL = 6.0f, MastSpacing = 50f;   // catenary masts every 50 m (BUILD_PROMPT R5)
        // the light of a commuter car (IN-7): 0.2 (CLAUDE.md, the report's room) is 3 % in linear light and left walls and seats at 20-40 of 255;
        // 0.5 = 22 %. At night x StationBuilder.Cfg.NightLight against the stronger gain, as in the stations
        public static readonly Color CarLamp = new Color(0.94f, 1.0f, 0.94f);      // the slightly green white of a commuter car
        public const float AreaIntensity = 0.95f;
        public static readonly Vector2 AreaSize = new Vector2(1.72f, 0.75f);  // CLAUDE.md: 1.2 x 0.75-1.72 m; one under each LED strip (IN-7), so the walls get theirs
        public const float AreaRowZ = 0.62f;
        public const int AreaCount = 8;                          // per row
        // what floor and seats throw back at the ceiling: the bake alone leaves it black between the strips
        public const float BounceIntensity = 0.45f;
        public const float MixedRange = 4.6f;
        // DECISIONS R-17: the white, closed car with 8 baked panels read 69 (evening) / 77 (night, gain x2.0) mean luma at intensity 1;
        // the two Mixed lamps are turned down, the night one by the gain ratio 1.3 / 2.0 on top.
        public const float MixedIntensityEvening = 0.45f, MixedIntensityNight = 0.45f * 0.65f;
        public static readonly Color SceneryEmissionEvening = Color.white, SceneryEmissionNight = Color.white;      // the dusk at 0.85 was a black wall from the aisle (FR-694); scenery_view.py reads these

        public static GameObject BuildCruiseSet(Transform parent, bool night, List<string> log)
        {
            EnsureAssets(log);
            var root = new GameObject(CarNames.CruiseRoot);
            root.transform.SetParent(parent, false);
            var car = BuildCarInternal(root.transform, CarNames.CruiseCar, new CarOptions { cabEnds = CabNone, staticBake = true, night = night, glass = s_mats[night ? "Car_Glass_Night" : "Car_Glass_Evening"] }, log);
            car.transform.localPosition = Vector3.zero;

            var nb = Child(root.transform, "Neighbours");
            var cap = CachedMesh("Car_GangwayCap", GangwayCapMesh, false, log);
            for (int e = -1; e <= 1; e += 2)
            {
                var n = BuildCarInternal(nb.transform, e < 0 ? "CarPrev" : "CarNext", new CarOptions { cabEnds = CabNone, staticBake = false, simple = true }, log);
                n.transform.localPosition = new Vector3(e * RailLayout.CarLength, 0f, 0f);
                // close the far gangway (there is no third car): a dark panel in the far bellows; the mesh sits at +x, turned for CarPrev
                var g = Child(n.transform, "GangwayCap", Vector3.zero, e > 0 ? Quaternion.identity : Quaternion.Euler(0f, 180f, 0f));
                AddRenderer(g, cap, new[] { MatBody }, false, false, false);
            }

            BuildScenery(root.transform, night, log);
            int lights = BuildCruiseLights(root.transform, night, log);
            BuildCruiseProbes(root.transform, log);
            BuildBounds(root.transform);
            Log(log, "BuildCruiseSet (" + (night ? "night" : "evening") + "): " + CountRenderers(root) + " renderers (" + CountRenderers(car) + " in the car), " + lights + " lights");
            return root;
        }

        static MeshKit GangwayCapMesh()
        {
            var k = new MeshKit(1);
            float x = RailLayout.CarLength * 0.5f - 0.01f;
            k.Quad(new Vector3(x, F - 0.05f, -0.6f), new Vector3(x, F - 0.05f, 0.6f), new Vector3(x, F + 2.1f, 0.6f), new Vector3(x, F + 2.1f, -0.6f), UV(Cell.Gangway), Vector3.left);
            return k;
        }

        // ------------------------------------------------------------------ scenery.json (written by scenery.py)
        [Serializable] public class SceneryMarker { public string name; public int tile; public float u; }
        [Serializable] public class SceneryTile { public string evening, night, eveningB, nightB; }     // B = the second picture of a flashing tile
        [Serializable] public class SceneryLayer
        {
            public string id, evening, night;
            public int widthPx, heightPx;
            public float metresPerTile, heightM, y0, groundRow;
            public bool alpha;
            public SceneryTile[] tiles;                 // the pictures of one loop, metresPerTile each; none = the one picture evening / night
            public SceneryMarker[] markers;
        }
        [Serializable] public class SceneryBand { public string name; public int row0, rows; public float z0, z1; }
        [Serializable] public class SceneryGround
        {
            public string id, evening, night;
            public int widthPx, heightPx;
            public float metresPerTile, otherTrackZ;
            public SceneryBand[] bands;
        }
        [Serializable] public class SceneryConfig { public float groundY; public SceneryLayer[] layers; public SceneryGround ground; }

        public static SceneryConfig LoadSceneryConfig(List<string> log)
        {
            string path = SceneryDir + "/scenery.json";
            if (File.Exists(path))
            {
                var c = JsonUtility.FromJson<SceneryConfig>(File.ReadAllText(path));
                if (c != null && c.layers != null && c.layers.Length > 0 && c.ground != null) return c;
                Warn(log, path + " unreadable: using the built-in defaults");
            }
            else Warn(log, path + " missing (run Tools/world/station/scenery.py): using the built-in defaults and grey strips");
            // defaults = scenery.py LAYERS / GROUND (keep in step)
            Func<string, float, float, float, int, int, SceneryLayer> L = (id, tile, h, y0, n, px) =>
            {
                var l = new SceneryLayer
                {
                    id = id, evening = "scenery_" + id + "_evening.png", night = "scenery_" + id + "_night.png", widthPx = 4096, heightPx = px,
                    metresPerTile = tile, heightM = h, y0 = y0, alpha = true, tiles = new SceneryTile[n], markers = new SceneryMarker[0]
                };
                for (int i = 0; i < n; i++) l.tiles[i] = new SceneryTile { evening = "scenery_" + id + "_" + i + "_evening.png", night = "scenery_" + id + "_" + i + "_night.png" };
                return l;
            };
            return new SceneryConfig
            {
                groundY = -0.2f,
                layers = new[] { L("far", 204.8f, 12.8f, -1f, 0, 256), L("mid", 153.6f, 14.4f, -1f, 4, 384), L("near_l", 96f, 9f, -0.5f, 8, 384), L("near_r", 96f, 9f, -0.5f, 8, 384) },
                ground = new SceneryGround
                {
                    id = "ground", evening = "scenery_ground_evening.png", night = "scenery_ground_night.png", widthPx = 1024, heightPx = 512, metresPerTile = 32f, otherTrackZ = 3.8f,
                    bands = new[] { new SceneryBand { name = "near_l", row0 = 0, rows = 128, z0 = 1.6f, z1 = 12f }, new SceneryBand { name = "far_l", row0 = 128, rows = 128, z0 = 12f, z1 = 44f },
                                    new SceneryBand { name = "near_r", row0 = 256, rows = 128, z0 = 1.6f, z1 = 12f }, new SceneryBand { name = "far_r", row0 = 384, rows = 128, z0 = 12f, z1 = 44f } }
                }
            };
        }

        static SceneryLayer FindLayer(SceneryConfig c, string id)
        {
            foreach (var l in c.layers) if (l.id == id) return l;
            return null;
        }

        static SceneryBand FindBand(SceneryConfig c, string name)
        {
            foreach (var b in c.ground.bands) if (b.name == name) return b;
            return null;
        }

        /// <summary>Import settings of a scenery strip: repeat along u (clamp for one tile of a loop: its neighbour is another picture), clamp
        /// along v, mips that keep the alpha-test coverage (thin wires).</summary>
        static Texture2D SceneryTexture(string file, bool alpha, int aniso, List<string> log, TextureWrapMode wrapU = TextureWrapMode.Repeat)
        {
            string path = SceneryDir + "/" + file;
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti == null && File.Exists(path))
            {
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                ti = AssetImporter.GetAtPath(path) as TextureImporter;
            }
            if (ti == null) { Warn(log, "scenery texture " + path + " missing: grey strip"); return null; }
            bool dirty = false;
            if (ti.textureType != TextureImporterType.Default) { ti.textureType = TextureImporterType.Default; dirty = true; }
            if (!ti.sRGBTexture) { ti.sRGBTexture = true; dirty = true; }
            if (ti.wrapModeU != wrapU || ti.wrapModeV != TextureWrapMode.Clamp) { ti.wrapModeU = wrapU; ti.wrapModeV = TextureWrapMode.Clamp; dirty = true; }
            if (!ti.mipmapEnabled) { ti.mipmapEnabled = true; dirty = true; }
            if (ti.mipMapsPreserveCoverage != alpha) { ti.mipMapsPreserveCoverage = alpha; dirty = true; }
            if (alpha && Mathf.Abs(ti.alphaTestReferenceValue - 0.5f) > 1e-4f) { ti.alphaTestReferenceValue = 0.5f; dirty = true; }
            if (ti.alphaIsTransparency != alpha) { ti.alphaIsTransparency = alpha; dirty = true; }
            var src = alpha ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
            if (ti.alphaSource != src) { ti.alphaSource = src; dirty = true; }
            if (ti.maxTextureSize != 4096) { ti.maxTextureSize = 4096; dirty = true; }
            if (ti.anisoLevel != aniso) { ti.anisoLevel = aniso; dirty = true; }
            if (ti.filterMode != FilterMode.Trilinear) { ti.filterMode = FilterMode.Trilinear; dirty = true; }
            if (ti.textureCompression != TextureImporterCompression.Compressed) { ti.textureCompression = TextureImporterCompression.Compressed; dirty = true; }
            if (ti.npotScale != TextureImporterNPOTScale.None) { ti.npotScale = TextureImporterNPOTScale.None; dirty = true; }
            if (dirty) ti.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        /// <summary>Scn_{id}_{Evening|Night}: the picture "as lit". With alpha the blended Iwatsuki/Scenery, drawn far, mid, near after the sky and
        /// before the panes (a cut edge shows its pixels as steps along roofs and wires, FR-487); else an emissive Standard material (black albedo, no
        /// specular, no reflections).</summary>
        static Material SceneryMaterial(string id, bool alpha, bool night, Texture2D tex)
        {
            string name = "Scn_" + id + (night ? "_Night" : "_Evening");
            Material m;
            if (s_mats.TryGetValue(name, out m) && m != null && m.GetTexture("_MainTex") == tex) return m;
            m = MakeMat(name, mm =>
            {
                var blended = alpha && tex != null ? Shader.Find("Iwatsuki/Scenery") : null;
                if (blended != null)
                {
                    mm.shader = blended;
                    mm.SetTexture("_MainTex", tex); mm.SetTexture("_EmissionMap", tex); mm.SetColor("_EmissionColor", night ? SceneryEmissionNight : SceneryEmissionEvening);
                    mm.renderQueue = SceneryQueue(id);
                    return;
                }
                if (alpha) Cutout(mm); else Opaque(mm);
                NoSpecular(mm);
                if (tex != null)
                {
                    mm.color = new Color(0f, 0f, 0f, 1f);
                    mm.SetTexture("_MainTex", tex);
                    Emission(mm, tex, night ? SceneryEmissionNight : SceneryEmissionEvening);
                }
                else
                {
                    mm.color = new Color(0.3f, 0.3f, 0.3f, 1f);
                    Emission(mm, null, new Color(0.08f, 0.08f, 0.09f));
                }
            });
            s_mats[name] = m;
            return m;
        }

        public static int SceneryQueue(string id) { return id.StartsWith("far", StringComparison.Ordinal) ? 2900 : id.StartsWith("mid", StringComparison.Ordinal) ? 2910 : 2920; }

        // ------------------------------------------------------------------ scenery
        static void BuildScenery(Transform root, bool night, List<string> log)
        {
            var cfg = LoadSceneryConfig(log);
            var sc = Child(root, CarNames.Scenery).transform;
            // layer id, side (+1 = L), distance, parallax, half length, phase
            Strip(sc, cfg, "far", +1, FarZL, FarParallax, FarHalf, 0.00f, night, log);
            Strip(sc, cfg, "far", -1, FarZR, FarParallax, FarHalf, 0.47f, night, log);
            TiledLayers(sc, cfg, night, log);
            Ground(sc, cfg, +1, night, log);
            Ground(sc, cfg, -1, night, log);
            Masts(sc, cfg, log);
            OtherTrack(sc, cfg, log);
        }

        static void SetupStripRenderer(MeshRenderer r)
        {
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            r.allowOcclusionWhenDynamic = false;
            GameObjectUtility.SetStaticEditorFlags(r.gameObject, 0);
        }

        static void Strip(Transform parent, SceneryConfig cfg, string id, int side, float dist, float parallax, float half, float phase, bool night, List<string> log)
        {
            var L = FindLayer(cfg, id);
            if (L == null) { Warn(log, "scenery layer " + id + " not in scenery.json"); return; }
            bool mirrored = side < 0;
            string goName = StripName(id, side);
            var mesh = CachedMesh("Scn_Strip_" + id + "_" + CarNames.Side(side), () =>
            {
                var k = new MeshKit(1);
                float z = side * dist, y0 = L.y0, y1 = L.y0 + L.heightM, t = L.metresPerTile;
                float u0 = (mirrored ? half : -half) / t, u1 = (mirrored ? -half : half) / t;
                k.Quad(new Vector3(-half, y0, z), new Vector3(half, y0, z), new Vector3(half, y1, z), new Vector3(-half, y1, z),
                       new Vector2(u0, 0f), new Vector2(u1, 0f), new Vector2(u1, 1f), new Vector2(u0, 1f), new Vector3(0, 0, -side));
                return k;
            }, false, log);
            var texE = SceneryTexture(L.evening, L.alpha, 2, log);
            var texN = SceneryTexture(L.night, L.alpha, 2, log);
            var go = Child(parent, goName);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = SceneryMaterial(id, L.alpha, night, night ? texN : texE);
            SetupStripRenderer(r);
            var st = go.AddComponent<SceneryStrip>();
            st.target = r;
            st.parallax = parallax;
            st.metresPerTile = L.metresPerTile;
            st.mirrored = mirrored;
            st.phase = phase;
            st.eveningTexture = texE; st.nightTexture = texN;
            st.eveningEmission = SceneryEmissionEvening; st.nightEmission = SceneryEmissionNight;
            st.night = night;
            Log(log, "strip " + goName + ": " + id + " at |z| " + dist + " m, " + L.metresPerTile + " m per tile, parallax " + parallax);
        }

        static string StripName(string id, int side)
        {
            return (id.StartsWith("near", StringComparison.Ordinal) ? "Near" : char.ToUpperInvariant(id[0]) + id.Substring(1)) + "_" + CarNames.Side(side);
        }

        /// <summary>The mid and near layers: long loops of several pictures (scenery.py), at their real distance.</summary>
        static void TiledLayers(Transform sc, SceneryConfig cfg, bool night, List<string> log)
        {
            // layer id, side, distance, first tile in front of the car (the two sides of the mid layer do not start in step)
            Tiles(sc, cfg, "mid", +1, MidZL, 0, night, log);
            Tiles(sc, cfg, "mid", -1, MidZR, 1, night, log);
            Tiles(sc, cfg, "near_l", +1, NearZL, 0, night, log);
            Tiles(sc, cfg, "near_r", -1, NearZR, 0, night, log);
        }

        /// <summary>One quad per picture, side by side; one SceneryStrip moves them past the car and wraps them behind it (the flickers of the
        /// catenary masts). From inside the pictures read left to right on both sides, so on the -z side the tiles run along -x. Each tile
        /// material holds the picture of this scene's time of day only.</summary>
        static void Tiles(Transform parent, SceneryConfig cfg, string id, int side, float dist, int first, bool night, List<string> log)
        {
            var L = FindLayer(cfg, id);
            if (L == null || L.tiles == null || L.tiles.Length == 0) { Warn(log, "scenery layer " + id + " has no tiles in scenery.json"); return; }
            int n = L.tiles.Length;
            float t = L.metresPerTile, half = t * 0.5f;
            var mesh = CachedMesh("Scn_Tile_" + id + "_" + CarNames.Side(side), () =>
            {
                var k = new MeshKit(1);
                float z = side * dist, y0 = L.y0, y1 = L.y0 + L.heightM, u0 = side > 0 ? 0f : 1f, u1 = 1f - u0;
                k.Quad(new Vector3(-half, y0, z), new Vector3(half, y0, z), new Vector3(half, y1, z), new Vector3(-half, y1, z),
                       new Vector2(u0, 0f), new Vector2(u1, 0f), new Vector2(u1, 1f), new Vector2(u0, 1f), new Vector3(0, 0, -side));
                return k;
            }, false, log);
            var root = Child(parent, StripName(id, side));
            var st = root.AddComponent<SceneryStrip>();
            st.target = null; st.metresPerTile = 0f; st.parallax = 1f; st.night = night;
            st.flickers = new Transform[n];
            st.flickerWrap = n * t;
            for (int i = 0; i < n; i++)
            {
                var T = L.tiles[i];
                float x = Mathf.Repeat(side * (i - first) * t + st.flickerWrap * 0.5f, st.flickerWrap) - st.flickerWrap * 0.5f;   // around the car, as SceneryStrip wraps them
                var go = Child(root.transform, "Tile" + i, new Vector3(x, 0f, 0f));
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var r = go.AddComponent<MeshRenderer>();
                r.sharedMaterial = SceneryMaterial(id + "_" + i, L.alpha, night, SceneryTexture(night ? T.night : T.evening, L.alpha, 2, log, TextureWrapMode.Clamp));
                SetupStripRenderer(r);
                st.flickers[i] = go.transform;
                string second = night ? T.nightB : T.eveningB;
                if (!string.IsNullOrEmpty(second))
                {
                    st.blinkRenderer = r;
                    st.blinkMaterials = new[] { r.sharedMaterial, SceneryMaterial(id + "_" + i + "b", L.alpha, night, SceneryTexture(second, L.alpha, 2, log, TextureWrapMode.Clamp)) };
                }
                if (L.markers != null)
                    foreach (var m in L.markers)
                        if (m.tile == i) st.marker = Child(go.transform, "Marker_" + m.name, new Vector3(side * (m.u - 0.5f) * t, 0f, side * dist)).transform;
            }
            Log(log, "tiles " + root.name + ": " + id + " at |z| " + dist + " m, " + n + " x " + t + " m" + (st.marker != null ? ", " + st.marker.name : "") + (st.blinkRenderer != null ? ", flashing " + st.blinkRenderer.name : ""));
        }

        /// <summary>Meshes, atlas and materials of the moving trains again, in place: the scenes that use them show the change without a build or a bake.</summary>
        public static bool RebuildTrainAssets()
        {
            UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Single);
            var log = new List<string>(); ResetCache(); var t = BuildTrain(null, "Tmp", 6, false, log, false); UnityEngine.Object.DestroyImmediate(t); AssetDatabase.SaveAssets();
            foreach (var l in log) Debug.Log("FTF-BUILD " + l);
            return !log.Exists(l => l.Contains("WARN"));
        }

        /// <summary>Puts the tiled layers of the current scenery.json into the two carriage scenes and saves them. Nothing here is lightmapped
        /// or occlusion culled, so the baked light of the scenes stays as it is (no bake):
        /// Tools/unity/run_method.sh Game.EditorTools.CarriageBuilder.RebuildTilesBatch</summary>
        public static void RebuildTilesBatch()
        {
            int code = 1;
            try
            {
                bool ok = true;
                foreach (bool night in new[] { false, true })
                {
                    var log = new List<string>();
                    string path = GameScenes.PathOf(GameScenes.Train(night ? "night" : "evening"));
                    var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
                    var root = GameObject.Find(CarNames.CruiseRoot);
                    var sc = root != null ? root.transform.Find(CarNames.Scenery) : null;
                    if (sc == null) { Debug.LogError("FTF-CHECK rail tiles " + scene.name + ": no " + CarNames.CruiseRoot + "/" + CarNames.Scenery + ": FAIL"); ok = false; continue; }
                    foreach (var name in new[] { StripName("far", 1), StripName("far", -1), StripName("mid", 1), StripName("mid", -1), StripName("near_l", 1), StripName("near_r", -1) })
                    {
                        var old = sc.Find(name);
                        if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
                    }
                    var cfg = LoadSceneryConfig(log);
                    Strip(sc, cfg, "far", +1, FarZL, FarParallax, FarHalf, 0.00f, night, log); Strip(sc, cfg, "far", -1, FarZR, FarParallax, FarHalf, 0.47f, night, log);
                    TiledLayers(sc, cfg, night, log);
                    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
                    UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
                    bool clean = !log.Exists(l => l.Contains("WARN"));
                    Debug.Log("FTF-CHECK rail tiles " + scene.name + ": " + log.Count + " layers, no warning: " + (clean ? "PASS" : "FAIL"));
                    ok &= clean;
                }
                AssetDatabase.SaveAssets();
                code = ok ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static void Ground(Transform parent, SceneryConfig cfg, int side, bool night, List<string> log)
        {
            var G = cfg.ground;
            string s = side > 0 ? "l" : "r";
            var near = FindBand(cfg, "near_" + s);
            var far = FindBand(cfg, "far_" + s);
            if (near == null || far == null) { Warn(log, "ground bands for side " + s + " missing"); return; }
            float H = G.heightPx, y = cfg.groundY, t = G.metresPerTile;
            Func<SceneryBand, float, float> V = (b, z) =>
            {
                float f = Mathf.Clamp01((z - b.z0) / (b.z1 - b.z0));
                return 1f - (b.row0 + 0.5f + f * (b.rows - 1)) / H;
            };
            var mesh = CachedMesh("Scn_Ground_" + CarNames.Side(side), () =>
            {
                var k = new MeshKit(1);
                float u0 = -GroundHalf / t, u1 = GroundHalf / t;
                Action<float, float, float, float> band = (z0, z1, v0, v1) =>
                    k.Quad(new Vector3(-GroundHalf, y, side * z0), new Vector3(GroundHalf, y, side * z0), new Vector3(GroundHalf, y, side * z1), new Vector3(-GroundHalf, y, side * z1),
                           new Vector2(u0, v0), new Vector2(u1, v0), new Vector2(u1, v1), new Vector2(u0, v1), Vector3.up);
                band(0f, near.z0, V(near, near.z0), V(near, near.z0));           // under the car: the band's first row
                band(near.z0, near.z1, V(near, near.z0), V(near, near.z1));
                band(far.z0, far.z1, V(far, far.z0), V(far, far.z1));
                return k;
            }, false, log);
            var texE = SceneryTexture(G.evening, false, 8, log);
            var texN = SceneryTexture(G.night, false, 8, log);
            var go = Child(parent, "Ground_" + CarNames.Side(side));
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = SceneryMaterial("ground", false, night, night ? texN : texE);
            SetupStripRenderer(r);
            var st = go.AddComponent<SceneryStrip>();
            st.target = r; st.parallax = 1f; st.metresPerTile = t; st.mirrored = false; st.phase = side > 0 ? 0f : 0.5f;
            st.eveningTexture = texE; st.nightTexture = texN;
            st.eveningEmission = SceneryEmissionEvening; st.nightEmission = SceneryEmissionNight;
            st.night = night;
        }

        static void Masts(Transform parent, SceneryConfig cfg, List<string> log)
        {
            float gy = cfg.groundY;
            var mesh = CachedMesh("Scn_Mast", () =>
            {
                var k = new MeshKit(1);
                Vector2 c = new Vector2(0.5f, 0.5f);
                k.Box(new Vector3(-0.15f, gy, -0.15f), new Vector3(0.15f, 7.4f, 0.15f), c);           // H-beam column (as a box)
                k.Box(new Vector3(-0.06f, 5.75f, 0f), new Vector3(0.06f, 5.9f, 2.6f), c);             // cantilever towards the track
                k.Cyl(new Vector3(0f, 4.95f, 0.12f), new Vector3(0f, 5.78f, 1.6f), 0.04f, 6, c);       // brace
                k.Box(new Vector3(-0.05f, 5.35f, 2.38f), new Vector3(0.05f, 5.75f, 2.48f), c);         // insulator / registration
                k.Box(new Vector3(-0.35f, gy, -0.35f), new Vector3(0.35f, gy + 0.35f, 0.35f), c);     // footing
                return k;
            }, false, log);
            var mat = MakeMat("Scn_Mast", m => { Opaque(m); m.color = new Color(0.36f, 0.37f, 0.38f); m.SetFloat("_Metallic", 0.35f); m.SetFloat("_Glossiness", 0.3f); });
            s_mats["Scn_Mast"] = mat;
            var root = Child(parent, "Masts");
            var list = new List<Transform>();
            // R side (close, arm reaches over our track), L side beyond the other track (arm over it, turned 180)
            float[] rx = { -MastSpacing * 0.5f, MastSpacing * 0.5f }, lx = { 0f, MastSpacing };
            for (int i = 0; i < 2; i++)
            {
                var a = Child(root.transform, "Mast_R" + i, new Vector3(rx[i], 0f, MastZR));
                AddRenderer(a, mesh, new[] { mat }, false, true, false);
                list.Add(a.transform);
                var b = Child(root.transform, "Mast_L" + i, new Vector3(lx[i], 0f, MastZL), Quaternion.Euler(0f, 180f, 0f));
                AddRenderer(b, mesh, new[] { mat }, false, true, false);
                list.Add(b.transform);
            }
            var st = root.AddComponent<SceneryStrip>();
            st.target = null; st.metresPerTile = 0f; st.parallax = 1f;
            st.flickers = list.ToArray();
            st.flickerWrap = MastSpacing * 2f;
        }

        static void OtherTrack(Transform parent, SceneryConfig cfg, List<string> log)
        {
            float oz = cfg.ground.otherTrackZ, h = GroundHalf;
            const float gauge = 0.5335f;
            var mesh = CachedMesh("Scn_OtherTrack", () =>
            {
                var k = new MeshKit(1);
                Vector2 c = new Vector2(0.5f, 0.5f);
                foreach (float s in new[] { -1f, 1f })
                {
                    k.Box(new Vector3(-h, -0.16f, oz + s * gauge - 0.035f), new Vector3(h, -0.02f, oz + s * gauge + 0.035f), c, 1 | 2 | 4 | 16 | 32);
                    k.Box(new Vector3(-h, -0.02f, oz + s * gauge - 0.03f), new Vector3(h, 0f, oz + s * gauge + 0.03f), c, 1 | 2 | 4 | 16 | 32);
                }
                k.Box(new Vector3(-h, 5.0f, oz - 0.006f), new Vector3(h, 5.012f, oz + 0.006f), c);     // contact wire
                k.Box(new Vector3(-h, 5.95f, oz - 0.006f), new Vector3(h, 5.962f, oz + 0.006f), c);    // messenger wire
                return k;
            }, false, log);
            var mat = MakeMat("Scn_Rail", m => { Opaque(m); m.color = new Color(0.24f, 0.23f, 0.22f); m.SetFloat("_Metallic", 0.6f); m.SetFloat("_Glossiness", 0.5f); });
            s_mats["Scn_Rail"] = mat;
            var go = Child(parent, "OtherTrack");
            var r = AddRenderer(go, mesh, new[] { mat }, false, false, false);
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic);
            r.lightProbeUsage = LightProbeUsage.BlendProbes;
        }

        // ------------------------------------------------------------------ lights
        static int BuildCruiseLights(Transform root, bool night, List<string> log)
        {
            var lr = Child(root, "Lights").transform;
            int n = 0;
            float pitch = (RailLayout.DoorX[1] - RailLayout.DoorX[0]) * 0.5f;    // half the door pitch (2.41 m): over every door and bay
            float x0 = -(AreaCount - 1) * 0.5f * pitch;
            float dim = night ? StationBuilder.Cfg.NightLight : 1f;
            Action<string, Vector3, Vector3, Vector2, float> area = (name, at, dir, size, intensity) =>
            {
                // rectangle lights emit along their +z, size x along the car, y across (CLAUDE.md: white 0.2 Baked)
                var l = Child(lr, name, at, Quaternion.LookRotation(dir, Vector3.forward)).AddComponent<Light>();
                l.type = LightType.Rectangle; l.areaSize = size; l.color = CarLamp; l.intensity = intensity;
                l.lightmapBakeType = LightmapBakeType.Baked; l.shadows = LightShadows.Soft; n++;
            };
            for (int i = 0; i < AreaCount; i++)
            {
                foreach (int s in new[] { -1, 1 }) area("Ceiling_" + (s > 0 ? "L" : "R") + i.ToString("00"), new Vector3(x0 + i * pitch, CeilY - 0.035f, s * AreaRowZ), Vector3.down, AreaSize, AreaIntensity * dim);
                area("Bounce_" + i.ToString("00"), new Vector3(x0 + i * pitch, F + 0.50f, 0f), Vector3.up, new Vector2(1.72f, 1.2f), BounceIntensity * dim);
            }
            var mixed = new List<Light>();
            for (int e = -1; e <= 1; e += 2)
            {
                var g = Child(lr, "Mixed_" + (e > 0 ? "P" : "N"), new Vector3(e * Mathf.Abs(RailLayout.DoorX[0] + RailLayout.DoorX[1]) * 0.5f, CeilY - 0.2f, 0f));
                var l = g.AddComponent<Light>();
                l.type = LightType.Point;
                l.color = IwWorldConfig.CoolLamp;
                l.intensity = night ? MixedIntensityNight : MixedIntensityEvening;
                l.range = MixedRange;
                l.shadows = LightShadows.Soft;
                l.lightmapBakeType = LightmapBakeType.Mixed;
                mixed.Add(l);
                n++;
            }
            Vector3 at;
            int overlap = IwWorldBuilder.MaxBoxOverlap(mixed, out at);
            if (overlap > IwWorldConfig.MaxMixedOverlap) Warn(log, "Mixed lights overlap " + overlap + " > " + IwWorldConfig.MaxMixedOverlap);
            var ts = night ? IwWorldConfig.Night : IwWorldConfig.Evening;
            n += RailScenes.AddSky(lr, ts, night ? 0.5f : 1f);      // the moon through the windows made blue patches as bright as the lamps (FR-224)
            Log(log, "cruise lights: 2 x " + AreaCount + " baked area (" + AreaSize.x + " x " + AreaSize.y + " m, " + AreaIntensity + "), " + mixed.Count + " Mixed points (max box overlap " + overlap + "), sky light Baked (FR-482)");
            return n;
        }

        static void BuildCruiseProbes(Transform root, List<string> log)
        {
            var pr = Child(root, "Probes").transform;
            var pts = new List<Vector3>();
            const int nx = 17;
            for (int i = 0; i < nx; i++)
            {
                float x = Mathf.Lerp(-EndInner + 0.2f, EndInner - 0.2f, i / (float)(nx - 1));
                foreach (float z in new[] { -1.0f, 0f, 1.0f })
                    foreach (float y in new[] { F + 0.25f, F + 1.2f, F + 2.15f }) pts.Add(new Vector3(x, y, z));
            }
            foreach (float x in new[] { 12f, 16f, 20f, 24f, 28f })          // neighbour cars (probe lit)
                foreach (float e in new[] { -1f, 1f }) pts.Add(new Vector3(e * x, F + 1.2f, 0f));
            for (float x = -30f; x <= 30.1f; x += 10f)                        // outside: masts, rails
                foreach (float z in new[] { -2.4f, 2.4f, 4.5f, -4.5f, 7f, -7f })
                    foreach (float y in new[] { 0.5f, 3.5f, 6.5f }) pts.Add(new Vector3(x, y, z));
            var lpg = Child(pr, "LightProbes").AddComponent<LightProbeGroup>();
            lpg.probePositions = pts.ToArray();
            var rg = Child(pr, "Reflection", new Vector3(0f, F + RailLayout.CarCeiling * 0.5f, 0f));
            var rp = rg.AddComponent<ReflectionProbe>();
            rp.mode = ReflectionProbeMode.Baked;
            rp.resolution = 512;                     // the night windows show the car itself (IN-6)
            rp.boxProjection = true;
            rp.size = new Vector3(2f * EndInner, RailLayout.CarCeiling + 0.2f, 2f * InW + 0.2f);
            rp.center = Vector3.zero;
            rp.intensity = 1f;
            rp.importance = 1;
            rp.blendDistance = 0.3f;
            rp.hdr = true;
            Log(log, "cruise probes: " + pts.Count + " light probes, 1 baked box-projected reflection probe " + rp.size);
        }

        static void BuildBounds(Transform root)
        {
            var b = Child(root, "Bounds").transform;
            float hx = HalfBody + 0.32f;
            Box(b, "SideL", new Vector3(-hx, 0f, HalfW + 0.02f), new Vector3(hx, 5f, HalfW + 0.32f));
            Box(b, "SideR", new Vector3(-hx, 0f, -HalfW - 0.32f), new Vector3(hx, 5f, -HalfW - 0.02f));
            Box(b, "EndP", new Vector3(HalfBody + 0.02f, 0f, -HalfW), new Vector3(HalfBody + 0.32f, 5f, HalfW));
            Box(b, "EndN", new Vector3(-HalfBody - 0.32f, 0f, -HalfW), new Vector3(-HalfBody - 0.02f, 5f, HalfW));
            Box(b, "Under", new Vector3(-hx, F - 0.45f, -HalfW), new Vector3(hx, F - 0.15f, HalfW));
            Box(b, "Over", new Vector3(-hx, CeilY + 0.15f, -HalfW), new Vector3(hx, CeilY + 0.45f, HalfW));
        }
    }
}
