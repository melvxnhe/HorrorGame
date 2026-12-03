// ArtImport.cs  -  import pipeline for the sourced CC0 art (CREDITS.md): textures, Standard materials, model prefabs, skies.
// Demo only (Assets/LookLab). Report: §10.3 steps 1-3 and 12, §6.1 (textures), §6.3 (materials).
//   Menu  : Tools/LookLab/Import Art
//   Batch : Tools/unity/run_method.sh LookLab.EditorTools.ArtImport.ImportBatch     (FTF-IMPORT lines, exit 0/1)
// Rules (all re-applied on every run, so the project can be rebuilt from the sources):
//  * Textures (§10.3 step 3, §6.1): bilinear, mipmaps on, default (DXT) compression, Repeat wrap, aniso left at the default,
//    max 2048, never downscaled or stylised. Colour maps sRGB; normal maps Normal map type; data maps (roughness, AO,
//    metalness, masks) sRGB off.
//  * Poly Haven normal maps and some roughness maps are .exr: they are read once (uncompressed, readable import) and
//    re-written as 8-bit PNG under Art/Generated/Textures (normals) so that the Normal map importer can take them.
//  * Materials (§10.3 step 2, §6.3): Unity Standard (metallic workflow), opaque (Cutout only for the plant), albedo + normal
//    (+ occlusion where a map exists). Smoothness: a constant 1 - mean(roughness) clamped to 0.2..0.6 (the original left
//    most materials near 0.5, §6.3), except WoodFloor and Metal where a packed metallic(R)/smoothness(A) map is generated.
//  * Models (§10.3 step 1): Generate Lightmap UVs on, no LODs, importer scale chosen so that real-world sizes are right,
//    materials replaced by the Standard materials above, prefabs (variants of the FBX) under Assets/LookLab/Prefabs/Props.
//  * Skies (§10.3 step 12): the two 2K .hdr files as Cube textures + Skybox/Cubemap materials.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class ArtImport
    {
        public const string ArtDir = "Assets/LookLab/Art";
        public const string GenDir = "Assets/LookLab/Art/Generated";
        public const string GenTexDir = GenDir + "/Textures";
        public const string GenMatDir = GenDir + "/Materials";
        public const string GenMeshDir = GenDir + "/Meshes";
        public const string PropDir = "Assets/LookLab/Prefabs/Props";

        // ------------------------------------------------------------------ material specs (ambientCG sets)

        public class MatSpec
        {
            public string key, set, prefix;     // key = material name; set = folder under Art/Textures; prefix = file prefix, e.g. Wallpaper001A_2K-JPG
            public float tile;                  // metres that one texture repeat covers along U (V keeps the texel density: x aspect)
            public bool ao, packSmooth, packMetal;
            public float aspect = 1f;           // height / width of the colour map
            public Color tint = Color.white;    // material _Color: darkens the photo albedo without touching the source texture (M2 tuning, DECISIONS G13)
            public float bumpScale = 1f;        // normal-map strength (G13: the wallpaper relief read as embossed plaster under grazing lamp light)
        }

        // ---- albedo tints (multiply the texture; textures untouched). G29 (walk-mean pass, LIGHTING.md section 13): the effective albedo
        // (tint x texture mean, gamma-encoded values, as §6.1 measured the Episode 1 textures: mean luminance 0.54, median saturation 0.18)
        // is back near the report's level, about 0.5 on the big surfaces, "the darkness is not in them" (§6.1, §7). Tints only darken
        // neutrally (equal R, G, B) so every surface keeps its texture's own hue; no colour-correcting tints (G24's blue shifts removed).
        // Texture mean (Rec.601 luma of the gamma-encoded colour map) -> effective luma in the comment.
        public static Color WallpaperTint = new Color(0.60f, 0.60f, 0.60f);     // Wallpaper001A 0.878 (sat 0.02) -> 0.527
        public static Color PlasterTint = new Color(0.70f, 0.70f, 0.70f);       // PaintedPlaster017 0.745 (sat 0.02) -> 0.522
        public static Color CeilingTint = new Color(0.60f, 0.60f, 0.60f);       // Plaster002 0.839 (sat 0.03) -> 0.503
        public static Color CarpetTint = new Color(0.72f, 0.72f, 0.72f);        // Carpet016 0.691 (sat 0.21) -> 0.498
        public static Color FloorTint = Color.white;                            // WoodFloor070 0.235 (sat 0.85): untinted (darken-only rule; was the blue-shifting (0.50, 0.70, 1.00))
        public static Color TrimTint = Color.white;                             // Wood049 0.407 (sat 0.37): untinted (was (0.60, 0.70, 0.85))
        public static Color DarkWoodTint = Color.white;                         // Wood029 0.243 (sat 0.78): untinted (was (0.60, 0.85, 1.00))
        public static Color SofaTint = new Color(0.62f, 0.62f, 0.55f);        // pink-reading light fabric -> muted grey-olive (0.28, 0.25, 0.20)
        public static Color DuskTintDefault = new Color(0.58f, 0.32f, 0.24f, 0.5f);

        public static readonly MatSpec[] Specs =
        {
            // Tints: neutral darkening to an effective albedo of about 0.5 (G29, §6.1); the wallpaper keeps the G13 normal strength 0.3.
            new MatSpec { key = "Wallpaper", set = "Wallpaper001A", prefix = "Wallpaper001A_2K-JPG", tile = 2.4f, tint = WallpaperTint, bumpScale = 0.3f },
            new MatSpec { key = "Plaster",   set = "PaintedPlaster017", prefix = "PaintedPlaster017_2K-JPG", tile = 2.4f, aspect = 0.5f, tint = PlasterTint },
            new MatSpec { key = "Floor",     set = "WoodFloor070", prefix = "WoodFloor070_2K-JPG", tile = 2.0f, packSmooth = true, tint = FloorTint },
            new MatSpec { key = "Carpet",    set = "Carpet016", prefix = "Carpet016_2K-JPG", tile = 2.0f, ao = true, tint = CarpetTint },
            new MatSpec { key = "Siding",    set = "WoodSiding009", prefix = "WoodSiding009_2K-JPG", tile = 2.4f, ao = true, aspect = 0.5f },
            new MatSpec { key = "Ceiling",   set = "Plaster002", prefix = "Plaster002_1K-JPG", tile = 2.0f, tint = CeilingTint },
            new MatSpec { key = "Trim",      set = "Wood049", prefix = "Wood049_1K-JPG", tile = 1.5f, tint = TrimTint },
            new MatSpec { key = "DarkWood",  set = "Wood029", prefix = "Wood029_1K-JPG", tile = 1.5f, tint = DarkWoodTint },
            new MatSpec { key = "Linen",     set = "Fabric036", prefix = "Fabric036_1K-JPG", tile = 1.2f, ao = true },
            new MatSpec { key = "Blanket",   set = "Fabric040", prefix = "Fabric040_1K-JPG", tile = 1.2f, ao = true },
            new MatSpec { key = "Metal",     set = "Metal009", prefix = "Metal009_1K-JPG", tile = 1.0f, packMetal = true },
            new MatSpec { key = "Grass",     set = "Grass004", prefix = "Grass004_1K-JPG", tile = 3.0f, ao = true },
            new MatSpec { key = "Paving",    set = "Asphalt033", prefix = "Asphalt033_1K-JPG", tile = 2.0f, ao = true },
        };

        public static MatSpec Spec(string key) { return Specs.FirstOrDefault(s => s.key == key); }


        public static float SmoothMin = 0.2f, SmoothMax = 0.6f;     // clamp of the derived constant smoothness

        // ------------------------------------------------------------------ model specs (Poly Haven)

        public class ModelSpec
        {
            public string prefab, fbxDir, fbx;     // prefab name, folder under Art/Models, file name without extension
            public float scale = 1f;               // importer scale on top of the file scale
            public bool cutout;
            public bool gi = true;                 // Contribute GI; plants stay probe-lit: the thin leaf geometry of PottedPlant produced a lattice of artefacts in the lightmap of the whole set (see SetBuilder notes)
            public string fallbackMat = "Metal";   // material key for slots without a texture set
            public Color tint = Color.white;       // _Color of the model's materials (G13)
            public string overrideMat;             // use this environment material for every slot (G13: the coffee table's atlas mapped a stretched X onto the top)
        }

        public static readonly ModelSpec[] Models =
        {
            new ModelSpec { prefab = "Sofa", fbxDir = "Sofa_01", fbx = "Sofa_01_1k", scale = 1.25f, tint = SofaTint },     // 1.57 m -> 1.96 m wide
            new ModelSpec { prefab = "Armchair", fbxDir = "modern_arm_chair_01", fbx = "modern_arm_chair_01_1k", scale = 1.0f },
            new ModelSpec { prefab = "CoffeeTable", fbxDir = "modern_coffee_table_01", fbx = "modern_coffee_table_01_1k", scale = 1.0f, overrideMat = "CoffeeTableWood" },
            new ModelSpec { prefab = "Desk", fbxDir = "WoodenTable_01", fbx = "WoodenTable_01_1k", scale = 1.3f },            // 0.55 m high bench -> 0.71 m, 2.34 m wide
            new ModelSpec { prefab = "DeskChair", fbxDir = "SchoolChair_01", fbx = "SchoolChair_01_1k", scale = 1.0f },
            new ModelSpec { prefab = "Bed", fbxDir = "GothicBed_01", fbx = "GothicBed_01_1k", scale = 1.0f },
            new ModelSpec { prefab = "Nightstand", fbxDir = "ClassicNightstand_01", fbx = "ClassicNightstand_01_1k", scale = 1.0f },
            new ModelSpec { prefab = "Bookshelf", fbxDir = "Shelf_01", fbx = "Shelf_01_1k", scale = 0.9f },
            new ModelSpec { prefab = "DeskLamp", fbxDir = "desk_lamp_arm_01", fbx = "desk_lamp_arm_01_1k", scale = 1.0f, gi = false },
            new ModelSpec { prefab = "PictureFrame", fbxDir = "hanging_picture_frame_02", fbx = "hanging_picture_frame_02_1k", scale = 1.0f },
            new ModelSpec { prefab = "PottedPlant", fbxDir = "potted_plant_04", fbx = "potted_plant_04_1k", scale = 2.6f, gi = false },   // 0.27 m -> 0.7 m
            new ModelSpec { prefab = "Shrub", fbxDir = "anthurium_botany_01", fbx = "anthurium_botany_01_1k", scale = 1.6f, cutout = true, gi = false },
        };

        // ------------------------------------------------------------------ entry points

        [MenuItem("Tools/LookLab/Import Art")]
        public static void ImportMenu() { ImportAll(); }

        public static void ImportBatch()
        {
            int code = 1;
            try { ImportAll(); code = 0; }
            catch (Exception e) { Debug.LogError("FTF-IMPORT exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static void ImportAll()
        {
            var t0 = DateTime.UtcNow;
            Directory.CreateDirectory(GenTexDir); Directory.CreateDirectory(GenMatDir); Directory.CreateDirectory(GenMeshDir); Directory.CreateDirectory(PropDir);
            AssetDatabase.Refresh();
            AssetDatabase.StartAssetEditing();
            try { ImportTextureSettings(); } finally { AssetDatabase.StopAssetEditing(); }
            AssetDatabase.Refresh();
            ConvertExrNormals();
            BuildEnvironmentMaterials();
            ImportModels();
            ImportSkies();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            Debug.Log("FTF-IMPORT done in " + (DateTime.UtcNow - t0).TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
        }

        // ------------------------------------------------------------------ textures

        enum TexKind { Colour, Normal, Data }

        static TexKind KindOf(string path)
        {
            string n = Path.GetFileNameWithoutExtension(path).ToLowerInvariant();
            if (n.Contains("normalgl") || n.Contains("nor_gl")) return TexKind.Normal;
            if (n.EndsWith("_color") || n.Contains("_diff")) return TexKind.Colour;
            return TexKind.Data;                        // roughness, rough, ambientocclusion, metalness, arm, alpha, mask, disp
        }

        static IEnumerable<string> SourceTextures()
        {
            foreach (var root in new[] { ArtDir + "/Textures", ArtDir + "/Models" })
                foreach (var f in Directory.GetFiles(root, "*.*", SearchOption.AllDirectories))
                {
                    string ext = Path.GetExtension(f).ToLowerInvariant();
                    if (ext == ".jpg" || ext == ".png" || ext == ".exr") yield return f.Replace('\\', '/');
                }
        }

        // §10.3 step 3: bilinear, mipmaps, default compression, repeat; nothing lowered, nothing point-filtered.
        static void ApplyCommon(TextureImporter ti)
        {
            ti.filterMode = FilterMode.Bilinear; ti.mipmapEnabled = true; ti.wrapMode = TextureWrapMode.Repeat;
            ti.maxTextureSize = 2048; ti.textureCompression = TextureImporterCompression.Compressed; ti.isReadable = false;
            ti.streamingMipmaps = false; ti.alphaIsTransparency = false; ti.npotScale = TextureImporterNPOTScale.None;
        }

        static void ImportTextureSettings()
        {
            int n = 0;
            foreach (var p in SourceTextures())
            {
                var ti = AssetImporter.GetAtPath(p) as TextureImporter;
                if (ti == null) continue;
                var kind = KindOf(p);
                ti.textureType = kind == TexKind.Normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                ti.sRGBTexture = kind == TexKind.Colour;
                ApplyCommon(ti);
                if (Path.GetExtension(p).ToLowerInvariant() == ".exr")
                {
                    // Source only: becomes an 8-bit PNG below (normals), or just feeds the mean roughness. Not used by any material.
                    ti.textureType = TextureImporterType.Default; ti.sRGBTexture = false; ti.mipmapEnabled = false;
                    ti.textureCompression = TextureImporterCompression.Uncompressed; ti.isReadable = true;
                }
                ti.SaveAndReimport(); n++;
            }
            Debug.Log("FTF-IMPORT texture importers set: " + n);
        }

        // ---- pixel access (8-bit files straight from disk, EXR through the readable import)

        class Img { public int w, h; public Color[] px; }

        static readonly Dictionary<string, Img> imgCache = new Dictionary<string, Img>();

        static Img Load(string path)
        {
            Img img;
            if (imgCache.TryGetValue(path, out img)) return img;
            Color[] px; int w, h;
            if (Path.GetExtension(path).ToLowerInvariant() == ".exr")
            {
                var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (t == null) throw new InvalidOperationException("cannot load " + path);
                px = t.GetPixels(); w = t.width; h = t.height;
            }
            else
            {
                var t = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
                if (!ImageConversion.LoadImage(t, File.ReadAllBytes(path), false)) throw new InvalidOperationException("cannot decode " + path);
                px = t.GetPixels(); w = t.width; h = t.height;
                UnityEngine.Object.DestroyImmediate(t);
            }
            img = new Img { w = w, h = h, px = px };
            imgCache[path] = img;
            return img;
        }

        static float MeanRoughness(string path)
        {
            var im = Load(path); double s = 0;
            for (int i = 0; i < im.px.Length; i++) s += im.px[i].r;
            return (float)(s / im.px.Length);
        }

        static float SmoothFromRoughness(float meanRough) { return Mathf.Clamp(1f - meanRough, SmoothMin, SmoothMax); }

        // Poly Haven nor_gl .exr -> 8-bit PNG (RGB stored as the file holds it: tangent-space xyz * 0.5 + 0.5, OpenGL convention).
        static void ConvertExrNormals()
        {
            foreach (var p in SourceTextures().Where(f => Path.GetExtension(f).ToLowerInvariant() == ".exr" && KindOf(f) == TexKind.Normal))
            {
                string dst = GenTexDir + "/" + Path.GetFileNameWithoutExtension(p) + ".png";
                var im = Load(p);
                WritePng(dst, im.w, im.h, i => { var c = im.px[i]; return new Color(Mathf.Clamp01(c.r), Mathf.Clamp01(c.g), Mathf.Clamp01(c.b), 1f); });
                SetGenImporter(dst, TexKind.Normal);
            }
        }

        static void WritePng(string path, int w, int h, Func<int, Color> px)
        {
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false, true);
            var a = new Color32[w * h];
            for (int i = 0; i < a.Length; i++) a[i] = px(i);
            t.SetPixels32(a); t.Apply();
            File.WriteAllBytes(path, t.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
        }

        static void SetGenImporter(string path, TexKind kind, bool alpha = false)
        {
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            ti.textureType = kind == TexKind.Normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            ti.sRGBTexture = kind == TexKind.Colour;
            ApplyCommon(ti);
            if (alpha) ti.alphaSource = TextureImporterAlphaSource.FromInput;
            ti.SaveAndReimport();
        }

        static Texture2D Tex(string path) { return AssetDatabase.LoadAssetAtPath<Texture2D>(path); }

        // ------------------------------------------------------------------ materials

        public static Material Mat(string key) { return AssetDatabase.LoadAssetAtPath<Material>(GenMatDir + "/" + key + ".mat"); }

        // Creates or updates the material asset in place (keeps the GUID on re-runs).
        public static Material SaveMaterial(Material m, string key)
        {
            string path = GenMatDir + "/" + key + ".mat";
            m.name = key;
            var old = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (old != null) { EditorUtility.CopySerialized(m, old); UnityEngine.Object.DestroyImmediate(m); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        public static Material NewStandard()
        {
            var m = new Material(Shader.Find("Standard"));
            m.SetFloat("_Metallic", 0f); m.SetFloat("_Glossiness", 0.5f);
            return m;
        }

        // §10.3 step 10: emissive Standard material, Global Illumination = Baked so that it reaches the lightmaps. Colour in gamma space; may exceed 1.
        public static Color ShadeEmission { get { return SetLightingConfig.ShadeTint * SetLightingConfig.InteriorShadeEmission; } }     // interior lamp shade 1.2: the only emitter above the bloom threshold (§7)

        public static Material SaveEmissive(string key, Color albedo, Color emission)
        {
            var m = NewStandard();
            m.SetColor("_Color", albedo); m.SetFloat("_Glossiness", 0.3f);
            m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", emission);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            return SaveMaterial(m, key);
        }

        public static void SetNormal(Material m, Texture2D n) { m.SetTexture("_BumpMap", n); m.SetFloat("_BumpScale", 1f); m.EnableKeyword("_NORMALMAP"); }

        public static void SetCutout(Material m, float cutoff)
        {
            m.SetFloat("_Mode", 1f); m.SetOverrideTag("RenderType", "TransparentCutout");
            m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.Zero); m.SetInt("_ZWrite", 1);
            m.EnableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            m.SetFloat("_Cutoff", cutoff); m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest;
        }

        // Transparent (fade-less) Standard pane: subtle glass, no reflection tricks (brief: "leave openings empty or a very subtle pane").
        public static void SetTransparent(Material m, Color c)
        {
            m.SetFloat("_Mode", 3f); m.SetOverrideTag("RenderType", "Transparent");
            m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha); m.SetInt("_ZWrite", 0);
            m.DisableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            m.SetColor("_Color", c); m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
        }

        static void BuildEnvironmentMaterials()
        {
            foreach (var s in Specs)
            {
                string dir = ArtDir + "/Textures/" + s.set + "/" + s.prefix;
                string col = dir + "_Color.jpg", nrm = dir + "_NormalGL.jpg", rgh = dir + "_Roughness.jpg", ao = dir + "_AmbientOcclusion.jpg", met = dir + "_Metalness.jpg";
                var m = NewStandard();
                m.SetTexture("_MainTex", Tex(col)); SetNormal(m, Tex(nrm));
                m.SetColor("_Color", s.tint); m.SetFloat("_BumpScale", s.bumpScale);
                if (s.ao && File.Exists(ao)) { m.SetTexture("_OcclusionMap", Tex(ao)); m.SetFloat("_OcclusionStrength", 1f); }
                float meanRough = MeanRoughness(rgh);
                string note;
                if (s.packSmooth || s.packMetal)
                {
                    // Standard metallic map: R = metallic, A = smoothness (= 1 - roughness). Generated per texel, §10.3 step 2.
                    var r = Load(rgh); Img mt = s.packMetal ? Load(met) : null;
                    string dst = GenTexDir + "/" + s.key + "_MetalSmooth.png";
                    WritePng(dst, r.w, r.h, i => { float mm = mt != null ? mt.px[i].r : 0f; return new Color(mm, mm, mm, Mathf.Clamp01(1f - r.px[i].r)); });
                    SetGenImporter(dst, TexKind.Data, true);
                    m.SetTexture("_MetallicGlossMap", Tex(dst)); m.EnableKeyword("_METALLICGLOSSMAP");
                    m.SetFloat("_GlossMapScale", 1f); m.SetFloat("_SmoothnessTextureChannel", 0f); m.SetFloat("_Metallic", 0f);
                    note = "packed metal/smooth map (mean roughness " + meanRough.ToString("F2", CultureInfo.InvariantCulture) + ")";
                }
                else
                {
                    float sm = SmoothFromRoughness(meanRough);
                    m.SetFloat("_Glossiness", sm);
                    note = "smoothness " + sm.ToString("F2", CultureInfo.InvariantCulture) + " from mean roughness " + meanRough.ToString("F2", CultureInfo.InvariantCulture);
                }
                SaveMaterial(m, s.key);
                Debug.Log("FTF-IMPORT material " + s.key + ": " + note);
            }
            SaveEmissive("BulbEmissive", new Color(0.1f, 0.1f, 0.1f), ShadeEmission);
            // plain stained wood for the coffee table: its texture atlas put a stretched X onto the top (G13)
            var ct = NewStandard(); ct.SetColor("_Color", new Color(0.42f, 0.30f, 0.20f)); ct.SetFloat("_Glossiness", 0.4f); SaveMaterial(ct, "CoffeeTableWood");
            // glass of the picture frame and any window pane
            var glass = NewStandard(); SetTransparent(glass, new Color(0.9f, 0.95f, 1f, 0.05f)); glass.SetFloat("_Glossiness", 0.9f); SaveMaterial(glass, "Glass");
        }

        // ------------------------------------------------------------------ models

        public static GameObject Prop(string prefab) { return AssetDatabase.LoadAssetAtPath<GameObject>(PropDir + "/" + prefab + ".prefab"); }

        static void ImportModels()
        {
            foreach (var spec in Models)
            {
                string fbxPath = ArtDir + "/Models/" + spec.fbxDir + "/" + spec.fbx + ".fbx";
                var mi = (ModelImporter)AssetImporter.GetAtPath(fbxPath);
                mi.globalScale = spec.scale;
                mi.generateSecondaryUV = true;                         // §10.3 step 1: Generate Lightmap UVs
                mi.importCameras = false; mi.importLights = false; mi.importBlendShapes = false; mi.importVisibility = true;
                mi.animationType = ModelImporterAnimationType.None;
                mi.meshCompression = ModelImporterMeshCompression.Off;
                mi.isReadable = false;                                 // no LODs: nothing else to set
                mi.SaveAndReimport();

                var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(fbxPath);
                var slotNames = new List<string>();
                foreach (var r in fbx.GetComponentsInChildren<Renderer>(true))
                    foreach (var m in r.sharedMaterials) if (m != null && !slotNames.Contains(m.name)) slotNames.Add(m.name);
                var mats = new Dictionary<string, Material>();
                foreach (var slot in slotNames) mats[slot] = spec.overrideMat != null ? Mat(spec.overrideMat) : ModelMaterial(spec, slot);

                var inst = (GameObject)PrefabUtility.InstantiatePrefab(fbx);
                inst.name = "Prop_" + spec.prefab;
                var flags = StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic | (spec.gi ? StaticEditorFlags.ContributeGI : 0);   // §10.3 step 1
                float tris = 0; Bounds b = new Bounds(); bool first = true;
                foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
                {
                    var mf0 = r.GetComponent<MeshFilter>();
                    if (mf0 == null || mf0.sharedMesh == null || mf0.sharedMesh.triangles.Length == 0) { r.enabled = false; continue; }   // empty curve/pivot nodes of the FBX
                    var arr = r.sharedMaterials;
                    for (int i = 0; i < arr.Length; i++) arr[i] = arr[i] != null && mats.ContainsKey(arr[i].name) ? mats[arr[i].name] : mats.Values.First();
                    r.sharedMaterials = arr;
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags);
                    var mf = r.GetComponent<MeshFilter>();
                    if (mf != null && mf.sharedMesh != null) tris += mf.sharedMesh.triangles.Length / 3f;
                    if (first) { b = r.bounds; first = false; } else b.Encapsulate(r.bounds);
                }
                GameObjectUtility.SetStaticEditorFlags(inst, flags);
                PrefabUtility.SaveAsPrefabAsset(inst, PropDir + "/" + spec.prefab + ".prefab");
                UnityEngine.Object.DestroyImmediate(inst);
                Debug.Log("FTF-IMPORT model " + spec.prefab + " scale " + spec.scale.ToString("F2", CultureInfo.InvariantCulture) + " size " + b.size.ToString("F2") + " tris " + (int)tris + " slots " + string.Join(",", slotNames.ToArray()));
            }
        }

        static string FindTex(string dir, string stem, params string[] suffixes)
        {
            foreach (var suf in suffixes)
                foreach (var ext in new[] { ".jpg", ".png", ".exr" })
                {
                    string p = dir + "/" + stem + "_" + suf + "_1k" + ext;
                    if (File.Exists(p)) return p;
                }
            return null;
        }

        static Material ModelMaterial(ModelSpec spec, string slot)
        {
            string dir = ArtDir + "/Models/" + spec.fbxDir + "/textures";
            string key = "M_" + slot;
            if (slot.EndsWith("_glass")) return Mat("Glass");
            if (slot.EndsWith("_light")) return Mat("BulbEmissive");
            string diff = FindTex(dir, slot, "diff");
            if (diff == null) return Mat(spec.fallbackMat);                 // e.g. the lamp's "Default-Material" curve nodes
            var m = NewStandard();
            var albedo = Tex(diff);
            string alpha = FindTex(dir, slot, "alpha");
            if (alpha != null)
            {
                // Cutout leaf: RGB = diffuse, A = alpha map (R channel), generated.
                var d = Load(diff); var a = Load(alpha);
                if (a.w != d.w || a.h != d.h) throw new InvalidOperationException("alpha/diffuse size mismatch for " + slot);
                string dst = GenTexDir + "/" + slot + "_diff_alpha.png";
                WritePng(dst, d.w, d.h, i => new Color(d.px[i].r, d.px[i].g, d.px[i].b, a.px[i].r));
                SetGenImporter(dst, TexKind.Colour, true);
                albedo = Tex(dst);
                SetCutout(m, 0.5f);
            }
            m.SetTexture("_MainTex", albedo);
            m.SetColor("_Color", spec.tint);
            string nor = FindTex(dir, slot, "nor_gl");
            if (nor != null)
            {
                string np = nor.EndsWith(".exr") ? GenTexDir + "/" + Path.GetFileNameWithoutExtension(nor) + ".png" : nor;
                SetNormal(m, Tex(np));
            }
            string rgh = FindTex(dir, slot, "rough", "roughness");
            float mean = rgh != null ? MeanRoughness(rgh) : 0.5f;
            m.SetFloat("_Glossiness", SmoothFromRoughness(mean));
            return SaveMaterial(m, key);
        }

        // ------------------------------------------------------------------ skies (§10.3 step 12, DECISIONS G1)

        public const string DuskSkyMat = GenMatDir + "/Sky_Dusk.mat", NightSkyMat = GenMatDir + "/Sky_Night.mat";
        public static Color DuskTint = DuskTintDefault, NightTint = new Color(0.32f, 0.40f, 0.55f, 0.5f);   // G22: cold night (fig 4 "Cold Night"), was neutral
        public static float DuskExposure = 0.22f, NightExposure = 0.35f, DuskRotation = 180f, NightRotation = 0f;

        static void ImportSkies()
        {
            foreach (var pair in new[] { new[] { "glasshouse_sunset_2k", "Sky_Dusk" }, new[] { "rogland_clear_night_2k", "Sky_Night" } })
            {
                string p = ArtDir + "/Skies/" + pair[0] + ".hdr";
                var ti = (TextureImporter)AssetImporter.GetAtPath(p);
                ti.textureShape = TextureImporterShape.TextureCube;
                ti.generateCubemap = TextureImporterGenerateCubemap.Cylindrical;           // lat-long layout
                ti.sRGBTexture = false; ti.mipmapEnabled = true; ti.filterMode = FilterMode.Bilinear; ti.wrapMode = TextureWrapMode.Clamp;
                ti.maxTextureSize = 2048; ti.textureCompression = TextureImporterCompression.Compressed; ti.isReadable = false;
                ti.SaveAndReimport();
                var cube = AssetDatabase.LoadAssetAtPath<Cubemap>(p);
                var m = new Material(Shader.Find("Skybox/Cubemap"));
                m.SetTexture("_Tex", cube);
                bool dusk = pair[1] == "Sky_Dusk";
                m.SetFloat("_Exposure", dusk ? DuskExposure : NightExposure);
                m.SetFloat("_Rotation", dusk ? DuskRotation : NightRotation);
                m.SetColor("_Tint", dusk ? DuskTint : NightTint);                       // dusk: pushed towards dull red-orange (G1)
                SaveMaterial(m, pair[1]);
                Debug.Log("FTF-IMPORT sky " + pair[1] + " cube=" + (cube != null) + " exposure " + (dusk ? DuskExposure : NightExposure));
            }
        }

        public static void SkyBatch()
        {
            int code = 1;
            try { ImportSkies(); AssetDatabase.SaveAssets(); code = 0; } catch (Exception e) { Debug.LogError("FTF-IMPORT exception: " + e); }
            EditorApplication.Exit(code);
        }
    }
}
