// GreyBoxBuilder.cs  -  builds Assets/LookLab/Scenes/GreyBox.unity (demo only): a 6 x 4 x 2.6 m test room plus a lit-
// independently chart bay, to prove the look (§10.12) before any environment work. Primitives, Standard shader, realtime
// lights, no downloaded assets, fog off, ambient colour (0.158, 0.162, 0.165) (§10.3 step 4).
//   Menu  : Tools/LookLab/Build GreyBox Scene
//   Batch : -executeMethod LookLab.EditorTools.GreyBoxBuilder.BuildBatch   (logs FTF-BUILD lines, exit 0/1)
// Uses the look package only through its prefabs (FtfLookCamera, FtfPostVolume), never the other way round (rule 8).
using System;
using System.IO;
using FtfLook.EditorTools;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace LookLab.EditorTools
{
    public static class GreyBoxBuilder
    {
        public const string ScenePath = "Assets/LookLab/Scenes/GreyBox.unity";
        const string MatDir = "Assets/LookLab/Materials";
        const string ArtDir = "Assets/LookLab/Art/GreyBox";
        const string LightingPath = "Assets/LookLab/Scenes/GreyBox.lighting";

        static readonly Color LampColor = new Color(0.91f, 0.55f, 0.35f);          // §10.3 step 6
        static readonly Vector3 Bay = new Vector3(40f, 0f, 0f);                    // chart bay origin, far from the room
        static Transform roomRoot, bayRoot, roiRoot;
        static GreyBoxLighting lighting;

        // ---- exposure of the two lighting variants (tuned with LookTune to §10.12 item 4: evening walking ~23-24/255
        //      after x1.3, night walking ~12.5/255 after x2.0). Lamp light values stay those of §10.3 step 6.
        public static float WallAlbedo = 0.06f;                 // dark wall paint (was 0.20: evening mean 43/255; tuned with LookTune)
        public static float CeilingAlbedo = 0.07f;
        public static float FloorTint = 0.35f;                  // multiplies the grid texture (0.12 / 0.30)
        public static float ShadeEmission = 1.6f;               // lamp shade emission (x LampColor), above the bloom knee
        public static float ShadeDiameter = 0.2f;              // smaller shades: less blown area in frame
        public static float WindowEmission = 1.05f;              // evening window glow (§10.3 step 10, bloom demo)
        public static Vector3 WindowSize = new Vector3(0.45f, 0.7f, 0.04f);
        public static Color NightWindow = new Color(0.10f, 0.15f, 0.24f);     // moonlit window, below the bloom knee
        public static float NightFillIntensity = 0.14f;         // dim cool fill (night): no lamp is on
        public static Color NightFillColor = new Color(0.55f, 0.68f, 0.90f);
        public static Color NightAmbient = new Color(0.158f, 0.162f, 0.165f);   // §10.3 step 4 (same ambient, lamps off)
        public static float TargetEmission = 0.4f;              // self-lit edge targets (red panel, shelf, detail board), evening
        public static float NightTargetEmission = 0.3f;         // ... at night (they stand in for lamp-lit objects)
        public static float PillarAlbedo = 0.35f;
        public static float RedEmission = 0.75f, NightRedEmission = 0.75f;

        [MenuItem("Tools/LookLab/Build GreyBox Scene")]
        public static void Build()
        {
            if (!TmpSetup.Ready) TmpSetup.Import();
            Directory.CreateDirectory(MatDir); Directory.CreateDirectory(ArtDir);
            AssetDatabase.Refresh();

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            SceneManager.SetActiveScene(scene);

            // §10.2 step 7, §10.3 step 4: fog off, ambient = Color source (0.158, 0.162, 0.165). No skybox seen indoors.
            RenderSettings.fog = false;
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.158f, 0.162f, 0.165f);
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.reflectionIntensity = 0f;

            roomRoot = new GameObject("Room").transform;
            bayRoot = new GameObject("ChartBay").transform;
            roiRoot = new GameObject("Rois").transform;

            var grid = MakeTexture("grid.png", 128, 128, (x, y) => (x % 64 < 2 || y % 64 < 2) ? 0.30f : 0.12f);
            var stripes = MakeTexture("stripes.png", 256, 256, (x, y) =>
                ((x % 16 < 8) ? 0.85f : 0.12f) * ((y % 32 < 2) ? 0.55f : 1f));

            lighting = new GameObject("Lighting").AddComponent<GreyBoxLighting>();
            lighting.eveningAmbient = RenderSettings.ambientLight; lighting.nightAmbient = NightAmbient;
            BuildRoom(grid, stripes);
            BuildChartBay();
            var poses = BuildPoses();
            BuildRois();
            var camGo = BuildCameraAndVolume(poses);
            BuildUi(camGo.GetComponent<Camera>());

            // Realtime-only lighting for this scene: no bake needed (grey-box purpose).
            var ls = new LightingSettings { name = "GreyBox", bakedGI = false, realtimeGI = false, autoGenerate = false };
            AssetDatabase.CreateAsset(ls, LightingPath);
            Lightmapping.lightingSettings = ls;
            Lightmapping.giWorkflowMode = Lightmapping.GIWorkflowMode.OnDemand;

            FtfProjectSetup.ApplySceneDefaults(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD scene saved " + ScenePath);
        }

        public static void BuildBatch()
        {
            int code = 1;
            try
            {
                // Make sure the look package assets exist first (prefabs).
                if (AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath) == null) FtfLookAssetBuilder.Build();
                Build();
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ materials and textures

        static Texture2D MakeTexture(string file, int w, int h, Func<int, int, float> v)
        {
            string path = ArtDir + "/" + file;
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false, false);
            var px = new Color32[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++) { byte b = (byte)Mathf.RoundToInt(Mathf.Clamp01(v(x, y)) * 255f); px[y * w + x] = new Color32(b, b, b, 255); }
            t.SetPixels32(px); t.Apply();
            File.WriteAllBytes(path, t.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);   // default import: bilinear, mipmaps (§10.3 step 3)
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        static Material SaveMat(Material m, string name)
        {
            string path = MatDir + "/GB_" + name + ".mat";
            m.name = "GB_" + name;
            var old = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (old != null) { EditorUtility.CopySerialized(m, old); UnityEngine.Object.DestroyImmediate(m); return old; }
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        // Standard (metallic), smoothness 0.3; emission colour may exceed 1 (HDR) so that bloom reacts (§10.3 step 10).
        static Material Std(string name, Color albedo, Color emission = default(Color), Texture albedoTex = null, Texture emissionTex = null, Vector2? tiling = null)
        {
            var m = new Material(Shader.Find("Standard"));
            m.SetColor("_Color", albedo); m.SetFloat("_Metallic", 0f); m.SetFloat("_Glossiness", 0.3f);
            if (albedoTex != null) { m.SetTexture("_MainTex", albedoTex); if (tiling.HasValue) m.SetTextureScale("_MainTex", tiling.Value); }
            if (emission.maxColorComponent > 0f)
            {
                m.EnableKeyword("_EMISSION");
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                m.SetColor("_EmissionColor", emission);
                if (emissionTex != null) m.SetTexture("_EmissionMap", emissionTex);
            }
            return SaveMat(m, name);
        }

        static Material Unlit(string name, Color c)
        {
            var m = new Material(Shader.Find("Unlit/Color")); m.SetColor("_Color", c);
            return SaveMat(m, name);
        }

        static GameObject Cube(string name, Transform parent, Vector3 center, Vector3 size, Material mat, bool castShadow = true)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name; go.transform.SetParent(parent, false);
            go.transform.position = center; go.transform.localScale = size;
            UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>());
            var r = go.GetComponent<MeshRenderer>(); r.sharedMaterial = mat;
            if (!castShadow) r.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        // ------------------------------------------------------------------ room (x -3..3, y 0..2.6, z 0..4)

        static void BuildRoom(Texture2D grid, Texture2D stripes)
        {
            var wall = Std("Wall", new Color(WallAlbedo, WallAlbedo, WallAlbedo));
            var ceil = Std("Ceiling", new Color(CeilingAlbedo, CeilingAlbedo, CeilingAlbedo));
            var floor = Std("Floor", new Color(FloorTint, FloorTint, FloorTint), default(Color), grid, null, new Vector2(6f, 4f));
            const float t = 0.2f;
            Cube("Floor", roomRoot, new Vector3(0, -t / 2, 2), new Vector3(6 + 2 * t, t, 4 + 2 * t), floor);
            Cube("Ceiling", roomRoot, new Vector3(0, 2.6f + t / 2, 2), new Vector3(6 + 2 * t, t, 4 + 2 * t), ceil);
            Cube("WallFar", roomRoot, new Vector3(0, 1.3f, 4 + t / 2), new Vector3(6 + 2 * t, 2.6f, t), wall);
            Cube("WallNear", roomRoot, new Vector3(0, 1.3f, -t / 2), new Vector3(6 + 2 * t, 2.6f, t), wall);
            Cube("WallLeft", roomRoot, new Vector3(-3 - t / 2, 1.3f, 2), new Vector3(t, 2.6f, 4), wall);
            Cube("WallRight", roomRoot, new Vector3(3 + t / 2, 1.3f, 2), new Vector3(t, 2.6f, 4), wall);

            // Strong VERTICAL edges on the far wall (z = 4), bright against the dark wall (§10.12 check b).
            var window = Std("Window", Color.black, new Color(1.00f, 0.97f, 0.90f) * WindowEmission);   // emissive window-like panel: the bloom demo (§10.3 step 10); not used for edge ROIs
            var windowGo = Cube("Window", roomRoot, new Vector3(-1.35f, 1.4f, 3.96f), WindowSize, window, false);
            Swap(windowGo.GetComponent<Renderer>(), window, Std("WindowNight", Color.black, NightWindow));
            // Night: a dim cool fill near the window (moonlight stand-in; the room is closed, so no directional light reaches in).
            var fill = new GameObject("NightFill").AddComponent<Light>(); fill.transform.SetParent(roomRoot, false);
            fill.transform.position = new Vector3(-1.35f, 1.6f, 3.3f);
            fill.type = LightType.Point; fill.color = NightFillColor; fill.intensity = NightFillIntensity; fill.range = 6f;
            fill.shadows = LightShadows.Soft; fill.lightmapBakeType = LightmapBakeType.Realtime; fill.enabled = false;
            lighting.nightLights = new[] { fill };
            var pillar = Std("Pillar", new Color(PillarAlbedo, PillarAlbedo, PillarAlbedo), Color.black);                    // white pillar, lit by the lamps; below the bloom knee so its edges stay measurable
            Cube("Pillar", roomRoot, new Vector3(1.0f, 1.3f, 3.8f), new Vector3(0.4f, 2.6f, 0.4f), pillar);
            // The red panel keeps more emission than the other targets: its luma step must stay above look_check's 20-level edge minimum.
            var red = Std("RedPanel", Color.black, new Color(0.45f, 0.02f, 0.02f) * RedEmission);           // saturated colour panel, below the bloom knee (0.5)
            var redGo = Cube("RedPanel", roomRoot, new Vector3(2.2f, 1.3f, 3.96f), new Vector3(0.8f, 1.2f, 0.04f), red, false);
            Swap(redGo.GetComponent<Renderer>(), red, Std("RedPanelNight", Color.black, new Color(0.45f, 0.02f, 0.02f) * NightRedEmission));
            // Strong HORIZONTAL edges: bright shelf slab.
            // A thin panel flush with the wall: a deeper box showed its top face and an AO crease as a second step, which made the
            // horizontal edge 3.9 px wide at 1440p even with every look layer off (look_check b, M1 fix round).
            var shelf = Std("ShelfBar", Color.black, new Color(0.45f, 0.40f, 0.30f) * TargetEmission);           // below the bloom knee: horizontal edges stay measurable
            var shelfGo = Cube("ShelfBar", roomRoot, new Vector3(-0.25f, 1.15f, 3.97f), new Vector3(0.7f, 0.4f, 0.02f), shelf, false);
            Swap(shelfGo.GetComponent<Renderer>(), shelf, Std("ShelfBarNight", Color.black, new Color(0.45f, 0.40f, 0.30f) * NightTargetEmission));
            // Fine detail (stripes + grid lines) on the right wall: the comb / bleed is easiest to see here.
            var detail = Std("Detail", Color.white, new Color(0.5f, 0.5f, 0.5f) * TargetEmission, stripes, stripes, new Vector2(4f, 4f));
            var detailGo = Cube("DetailBoard", roomRoot, new Vector3(2.96f, 1.3f, 3.35f), new Vector3(0.04f, 1.0f, 0.9f), detail, false);
            Swap(detailGo.GetComponent<Renderer>(), detail, Std("DetailNight", Color.white, new Color(0.5f, 0.5f, 0.5f) * NightTargetEmission, stripes, stripes, new Vector2(4f, 4f)));

            // Three warm practical lamps with emissive shades (§10.3 step 6, step 10). Left half stays dark (dark corner, flat wall).
            var lamps = new System.Collections.Generic.List<Light>();
            lamps.Add(Lamp("LampA", new Vector3(0.3f, 2.0f, 2.9f), 3.2f));
            lamps.Add(Lamp("LampB", new Vector3(2.1f, 2.0f, 2.6f), 4.0f));
            lamps.Add(Lamp("LampC", new Vector3(1.0f, 2.1f, 1.2f), 4.6f));
            lighting.eveningLights = lamps.ToArray();

            BuildDeathCorner();
        }

        static void Swap(Renderer r, Material evening, Material night)
        {
            var l = new System.Collections.Generic.List<GreyBoxLighting.MaterialSwap>(lighting.swaps);
            l.Add(new GreyBoxLighting.MaterialSwap { renderer = r, evening = evening, night = night });
            lighting.swaps = l.ToArray();
        }

        // Death / jumpscare test corner (fig 6): a dark figure stand-in 1.3 m in front of the DeathView pose, a blown
        // light in the "doorway" behind it, half hidden by the figure (emission 1.4 on the near wall, behind every other pose's camera).
        static void BuildDeathCorner()
        {
            var figMat = Std("Figure", new Color(0.05f, 0.05f, 0.05f));
            // The figure lives under "DeathProps", saved inactive: LookCapture shows it only for death captures (it would
            // otherwise stand in the RoomWide view).
            var props = new GameObject("DeathProps"); props.transform.SetParent(roomRoot, false);
            var body = GameObject.CreatePrimitive(PrimitiveType.Capsule); body.name = "DeathFigure";
            body.transform.SetParent(props.transform, false); body.transform.position = new Vector3(-1.2f, 0.95f, 1.5f); body.transform.localScale = new Vector3(0.42f, 0.95f, 0.3f);
            UnityEngine.Object.DestroyImmediate(body.GetComponent<Collider>()); body.GetComponent<Renderer>().sharedMaterial = figMat;
            var head = GameObject.CreatePrimitive(PrimitiveType.Sphere); head.name = "DeathFigureHead";
            head.transform.SetParent(body.transform.parent, false); head.transform.position = new Vector3(-1.2f, 2.05f, 1.5f); head.transform.localScale = Vector3.one * 0.3f;
            UnityEngine.Object.DestroyImmediate(head.GetComponent<Collider>()); head.GetComponent<Renderer>().sharedMaterial = figMat;
            props.SetActive(false);
            var door = Std("DoorwayLight", Color.black, new Color(1.0f, 0.95f, 0.85f) * 1.4f);
            Cube("DoorwayLight", roomRoot, new Vector3(-0.75f, 0.95f, 0.02f), new Vector3(0.7f, 1.9f, 0.04f), door, false);
        }

        static Light Lamp(string name, Vector3 pos, float range)
        {
            var root = new GameObject(name).transform; root.SetParent(roomRoot, false); root.position = pos;
            var shadeMat = Std(name + "Shade", new Color(0.1f, 0.1f, 0.1f), LampColor * ShadeEmission);   // emission above 1.0 so bloom reacts
            var shade = GameObject.CreatePrimitive(PrimitiveType.Cylinder); shade.name = "Shade";
            shade.transform.SetParent(root, false); shade.transform.localPosition = Vector3.zero; shade.transform.localScale = new Vector3(ShadeDiameter, 0.10f, ShadeDiameter);
            UnityEngine.Object.DestroyImmediate(shade.GetComponent<Collider>());
            var r = shade.GetComponent<MeshRenderer>(); r.sharedMaterial = shadeMat; r.shadowCastingMode = ShadowCastingMode.Off;
            Swap(r, shadeMat, Std("LampShadeOff", new Color(0.1f, 0.1f, 0.1f)));                              // night: lamp off
            var cord = Cube("Cord", root, pos + new Vector3(0, (2.6f - pos.y) / 2 + 0.06f, 0), new Vector3(0.015f, 2.6f - pos.y, 0.015f), Std("Cord", Color.black), false);
            var lg = new GameObject("Light"); lg.transform.SetParent(root, false); lg.transform.localPosition = new Vector3(0, -0.12f, 0);
            var l = lg.AddComponent<Light>();
            l.type = LightType.Point; l.color = LampColor; l.intensity = 1f; l.range = range;
            l.shadows = LightShadows.Soft; l.lightmapBakeType = LightmapBakeType.Realtime;
            return l;
        }

        // ------------------------------------------------------------------ chart bay (Unlit, lit independently of the room)

        static void BuildChartBay()
        {
            var back = Unlit("ChartBlack", Color.black);
            var white = Unlit("ChartWhite", new Color(0.45f, 0.45f, 0.45f));      // below the bloom knee (0.5) so bars are measured without a halo
            var grey = Unlit("ChartGrey", new Color(0.5f, 0.5f, 0.5f));          // mid grey, flat field
            var dark = Unlit("ChartDark", new Color(0.03f, 0.03f, 0.03f));        // 7.7/255, about 10/255 after the x1.3 gain

            Cube("FlatGreyCard", bayRoot, Bay + new Vector3(0, 1.5f, 0), new Vector3(16, 9, 0.02f), grey, false);
            Cube("DarkFlatCard", bayRoot, Bay + new Vector3(0, 11.5f, 0), new Vector3(16, 9, 0.02f), dark, false);
            // Mid-grey card (0.25 = 64/255): stays below clipping at x2.0 so LookVerify can measure every preset's gain ratio.
            Cube("MidGreyCard", bayRoot, Bay + new Vector3(0, 31.5f, 0), new Vector3(16, 9, 0.02f), Unlit("ChartMidGrey", new Color(0.25f, 0.25f, 0.25f)), false);

            // Bars chart at y = 21.5: top row colour bars, bottom left vertical b/w bars, bottom right horizontal b/w bars.
            Vector3 o = Bay + new Vector3(0, 21.5f, 0);
            Cube("BarsBack", bayRoot, o, new Vector3(16, 9, 0.02f), back, false);
            Color[] cols = { new Color(.45f, .45f, .45f), new Color(.45f, .45f, 0), new Color(0, .45f, .45f), new Color(0, .45f, 0), new Color(.45f, 0, .45f), new Color(.45f, 0, 0), new Color(0, 0, .45f) };
            for (int i = 0; i < 7; i++)
                Cube("ColorBar" + i, bayRoot, o + new Vector3(-2.7f + i * 0.9f, 1.0f, -0.01f), new Vector3(0.9f, 1.8f, 0.02f), Unlit("ChartCol" + i, cols[i]), false);
            for (int i = 0; i < 3; i++)                                             // vertical bars: 0.5 m wide, 0.5 m gap
                Cube("VBar" + i, bayRoot, o + new Vector3(-2.6f + i * 1.0f, -1.0f, -0.01f), new Vector3(0.5f, 1.8f, 0.02f), white, false);
            Cube("HBar0", bayRoot, o + new Vector3(1.8f, -0.45f, -0.01f), new Vector3(2.4f, 0.5f, 0.02f), white, false);   // y -0.7..-0.2
            Cube("HBar1", bayRoot, o + new Vector3(1.8f, -1.55f, -0.01f), new Vector3(2.4f, 0.5f, 0.02f), white, false);   // y -1.8..-1.3
        }

        // ------------------------------------------------------------------ capture poses

        static Transform BuildPoses()
        {
            var root = new GameObject("CapturePoses").transform;
            Pose(root, "RoomWide", new Vector3(0f, 1.5f, 0.25f), Vector3.zero);
            Pose(root, "LampEdge", new Vector3(1.5f, 1.5f, 1.0f), Vector3.zero);
            Pose(root, "DarkCorner", new Vector3(-0.5f, 1.4f, 1.3f), new Vector3(0, -42f, 0));
            Pose(root, "ChartFlatGrey", Bay + new Vector3(0, 1.5f, -3.0f), Vector3.zero);
            Pose(root, "ChartDarkFlat", Bay + new Vector3(0, 11.5f, -3.0f), Vector3.zero);
            Pose(root, "ChartBars", Bay + new Vector3(0, 21.5f, -3.6f), Vector3.zero);
            Pose(root, "ChartMidGrey", Bay + new Vector3(0, 31.5f, -3.0f), Vector3.zero);
            Pose(root, "DeathView", new Vector3(-1.2f, 1.6f, 2.8f), new Vector3(6f, 180f, 0));   // looks at the near wall: figure 1.3 m ahead, doorway light behind; walls, floor, ceiling >= 2.2 m
            return root;
        }

        static void Pose(Transform root, string name, Vector3 pos, Vector3 euler)
        {
            var t = new GameObject(name).transform; t.SetParent(root, false); t.position = pos; t.eulerAngles = euler;
        }

        // ------------------------------------------------------------------ ROI markers (projected to pixels by LookCapture)

        static void Roi(RoiKind kind, string pose, string name, Vector3 center, Vector3 size)
        {
            var go = new GameObject(kind + "_" + name); go.transform.SetParent(roiRoot, false); go.transform.position = center;
            var m = go.AddComponent<LookRoiMarker>(); m.kind = kind; m.pose = pose; m.size = size;
        }

        static void BuildRois()
        {
            // Edges need >= 70 px of flat surface on both sides (Tools/README.md).
            // RoomWide: window right edge, pillar left edge, red panel left edge, shelf top and bottom edges.
            Roi(RoiKind.VerticalEdge, "RoomWide", "PillarLeft", new Vector3(0.80f, 1.0f, 3.60f), new Vector3(0.50f, 0.6f, 0.02f));
            Roi(RoiKind.VerticalEdge, "RoomWide", "RedLeft", new Vector3(1.80f, 1.3f, 3.95f), new Vector3(0.60f, 0.6f, 0.02f));
            Roi(RoiKind.HorizontalEdge, "RoomWide", "ShelfTop", new Vector3(-0.25f, 1.35f, 3.9f), new Vector3(0.5f, 0.6f, 0.02f));
            Roi(RoiKind.HorizontalEdge, "RoomWide", "ShelfBottom", new Vector3(-0.25f, 0.95f, 3.9f), new Vector3(0.5f, 0.6f, 0.02f));
            // LampEdge (closer): pillar and red panel edges, shelf edges.
            Roi(RoiKind.VerticalEdge, "LampEdge", "PillarLeft", new Vector3(0.80f, 1.0f, 3.60f), new Vector3(0.50f, 0.6f, 0.02f));
            Roi(RoiKind.VerticalEdge, "LampEdge", "PillarRight", new Vector3(1.20f, 1.0f, 3.60f), new Vector3(0.50f, 0.6f, 0.02f));
            Roi(RoiKind.VerticalEdge, "LampEdge", "RedLeft", new Vector3(1.80f, 1.3f, 3.95f), new Vector3(0.60f, 0.6f, 0.02f));
            Roi(RoiKind.HorizontalEdge, "LampEdge", "ShelfTop", new Vector3(-0.25f, 1.35f, 3.9f), new Vector3(0.5f, 0.6f, 0.02f));
            // DarkCorner: dark flat wall patches away from every lamp (left wall, far wall left part).
            Roi(RoiKind.DarkFlat, "DarkCorner", "LeftWall", new Vector3(-3.0f, 1.2f, 2.7f), new Vector3(0.02f, 1.0f, 1.2f));
            Roi(RoiKind.DarkFlat, "DarkCorner", "FarWallLeft", new Vector3(-2.2f, 1.2f, 4.0f), new Vector3(1.2f, 1.0f, 0.02f));
            // RoomWide: far wall gap left of the window.
            Roi(RoiKind.DarkFlat, "RoomWide", "FarWallLeft", new Vector3(-2.3f, 1.3f, 4.0f), new Vector3(1.0f, 1.2f, 0.02f));
            // Charts.
            Roi(RoiKind.FlatField, "ChartFlatGrey", "Card", Bay + new Vector3(0, 1.5f, 0), new Vector3(6.0f, 3.3f, 0.02f));
            Roi(RoiKind.DarkFlat, "ChartDarkFlat", "LeftThird", Bay + new Vector3(-2.2f, 11.5f, 0), new Vector3(1.5f, 3.2f, 0.02f));
            // Bars chart: left half vertical bars (bar 0 spans x -2.85..-2.35), right half horizontal bar 0 (top edge y -0.2).
            Vector3 o = Bay + new Vector3(0, 21.5f, 0);
            Roi(RoiKind.VerticalEdge, "ChartBars", "VBar0Right", o + new Vector3(-2.35f, -1.0f, 0), new Vector3(0.7f, 1.2f, 0.02f));
            Roi(RoiKind.VerticalEdge, "ChartBars", "VBar0Left", o + new Vector3(-2.85f, -1.0f, 0), new Vector3(0.6f, 1.2f, 0.02f));
            Roi(RoiKind.HorizontalEdge, "ChartBars", "HBar0Top", o + new Vector3(1.8f, -0.2f, 0), new Vector3(1.4f, 0.7f, 0.02f));
        }

        // ------------------------------------------------------------------ camera, volume

        static GameObject BuildCameraAndVolume(Transform poses)
        {
            var camPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath);
            var volPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.VolumePrefabPath);
            if (camPrefab == null || volPrefab == null) throw new InvalidOperationException("FtfLook prefabs missing: run Tools/FtfLook/Build Look Assets");
            var cam = (GameObject)PrefabUtility.InstantiatePrefab(camPrefab);
            var vol = (GameObject)PrefabUtility.InstantiatePrefab(volPrefab);
            cam.transform.SetPositionAndRotation(poses.Find("RoomWide").position, poses.Find("RoomWide").rotation);
            vol.transform.position = Vector3.zero;
            var fc = cam.GetComponent<FtfLookCamera>();
            var so = new SerializedObject(fc);
            so.FindProperty("postVolume").objectReferenceValue = vol.GetComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
            so.ApplyModifiedPropertiesWithoutUndo();
            return cam;
        }

        // ------------------------------------------------------------------ UI test (check c, §10.6)

        static void BuildUi(Camera cam)
        {
            var root = new GameObject("UiDemo");
            var demo = root.AddComponent<LookUiDemo>();

            // Overlay canvas: Screen Space - Overlay, Scale With Screen Size 800 x 600, Match 0 (width) (§10.6 step 1).
            var ov = NewCanvas("OverlayCanvas", root.transform, RenderMode.ScreenSpaceOverlay, null);
            demo.overlayCanvas = ov;
            var o1 = NewText(ov.transform, "OverlayWhite", "Overlay UI: white text, crisp", Color.white, 0.46f, 0.55f);
            var o2 = NewText(ov.transform, "OverlayYellow", "Subtitle yellow #F4E352, crisp", new Color32(0xF4, 0xE3, 0x52, 255), 0.36f, 0.45f);
            demo.overlayTexts = new TMP_Text[] { o1, o2 };

            // Menu-style canvas: Screen Space - Camera, plane just beyond the near plane (near 0.1 -> 0.14) (§10.6 step 2).
            var cc = NewCanvas("CameraCanvas", root.transform, RenderMode.ScreenSpaceCamera, cam);
            cc.planeDistance = 0.14f;
            demo.cameraCanvas = cc;
            var c1 = NewText(cc.transform, "MenuWhite", "Menu UI: white text, smeared", Color.white, 0.46f, 0.55f);
            demo.cameraTexts = new TMP_Text[] { c1 };

            demo.SetMode(UiMode.None);
        }

        static Canvas NewCanvas(string name, Transform parent, RenderMode mode, Camera cam)
        {
            var go = new GameObject(name, typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            go.transform.SetParent(parent, false);
            go.layer = 5;                                                   // UI layer: the capture's UI camera renders only this layer
            var c = go.GetComponent<Canvas>(); c.renderMode = mode; if (cam != null) c.worldCamera = cam;
            var s = go.GetComponent<CanvasScaler>();
            s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            s.referenceResolution = new Vector2(800, 600); s.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight; s.matchWidthOrHeight = 0f;
            return c;
        }

        // Text spans 35 %..97 % of the screen width; lines sit between the given vertical anchors; centred, no outline or shadow.
        static TMP_Text NewText(Transform parent, string name, string text, Color color, float yMin, float yMax)
        {
            var go = new GameObject(name, typeof(RectTransform)); go.layer = 5; go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = new Vector2(0.30f, yMin); rt.anchorMax = new Vector2(0.97f, yMax); rt.offsetMin = rt.offsetMax = Vector2.zero;
            var t = go.AddComponent<TextMeshProUGUI>();
            t.text = text; t.color = color; t.fontSize = 26; t.fontStyle = FontStyles.Bold;
            t.alignment = TextAlignmentOptions.Center; t.textWrappingMode = TextWrappingModes.NoWrap; t.raycastTarget = false;
            return t;
        }
    }
}
