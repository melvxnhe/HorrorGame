// IwImportRules.cs  -  import settings for everything under Assets/Iwatsuki/Art/** (WORLD.md "Materials" and "Coordinates"; report §10.3).
//   FBX (World chunks, Kit pieces): global scale 1 (Blender exports FBX_SCALE_ALL), bakeAxisConversion OFF (the builder's yaw-180 wrapper
//     does the axis fix, WORLD.md), no cameras / lights / animation / blend shapes, Read/Write off, mesh compression off, Generate
//     Lightmap UVs on (§10.3 step 1), normals imported, tangents calculated. Colliders: none here (the builder adds them).
//     Materials: imported as embedded placeholders named after the Blender material (ImportViaMaterialDescription, InPrefab). The builder
//     replaces every slot by Assets/Iwatsuki/Materials/<name>.mat. (Import mode None would drop the material names, and the builder needs
//     them to know which slot is which: deviation from the brief's "None", same result - no generated material is ever used.)
//     Exception: IW_AxisProbe.fbx is Read/Write ON, so the builder can read its tip vertex.
//   Textures (*.png / *.jpg / *.tga): bilinear, mipmaps, repeat, default compression, aniso 1 (the quality level forces anisotropy, §10.3 step 3,
//     §10.2 step 6), max size 1024 unless the file itself is 2048 (then 2048) or it is one of SmallTextures; *_Normal.* as Normal map (linear), everything else sRGB.
//     Textures/Town/Town_*: the painted maps of IW/Town, BC7, up to 4096 (graphics loop r1).
//     Textures/Asset_*/: the texture sets of phase AQ (assetlib.py), ApplyAssetSet: BC7 colour and mask, BC5 normal, the size of the file (512 to 2048).
//     Skies (Art/Skies/): cube maps, IwWorldBuilder.SkyImport.
// Re-import after a rule change: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwImportRules.ReimportBatch
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public class IwImportRules : AssetPostprocessor
    {
        public const int Version = 2;
        /// <summary>World chunks whose second UV layer comes from Blender. Keep in step with ground_uv2.FILES.</summary>
        static readonly string[] PlanLightmapUv = { "Streets_Roads_R122", "Streets_Roads_Pref2", "Streets_Roads_Lanes", "Streets_Markings", "Streets_Ground_Lots", "Streets_GroundBase",
                                                    "Streets_Backdrop", "Streets_Edges", "Nature_Ground" };
        /// <summary>Textures (by folder) that are about twice as fine as the screen can show, or finer, at the nearest place anyone sees them from (FR-254: 1080p, FOV 60,
        /// 935 / distance pixels per metre, along the coarser axis of the picture): imported at half size, the same picture in a quarter of the memory.
        /// The .meta files hold the same sizes, so a pull re-imports just these.</summary>
        static readonly System.Collections.Generic.Dictionary<int, string[]> SmallTextures = new System.Collections.Generic.Dictionary<int, string[]>
        {
            { 1024, new[] { "Nature_LeafAtlas", "Nature_StreetLeafAtlas", "Nature_PlantAtlas" } },
            { 512, new[] { "Bldg_RoofSlate", "Bldg_RoofTile", "Cafe_Mosaic", "Streets_ChainLink", "Streets_Fill_ABoard", "Streets_Fill_Clock",
                          "Streets_Fill_Smoking", "Streets_Fill_Warn", "Streets_GutterLid", "Streets_Manhole", "Streets_PedSig_Green",
                          "Streets_PedSig_Red", "Streets_Roadworks_Lamp", "Streets_Sign_Address2", "Streets_Sign_Address3",
                          "Streets_Sign_Address6", "Streets_Sign_Store", "Transit_TaxiCabinCard", "Transit_TaxiDashSign", "Transit_TaxiDigits",
                          "Transit_TaxiLace", "Transit_TaxiSticker" } },
            { 256, new[] { "Bldg_Grille" } },
        };

        static bool Ours(string path) { return path.Replace('\\', '/').StartsWith(IwWorldConfig.ArtDir + "/", StringComparison.Ordinal); }

        public override uint GetVersion() { return (uint)Version; }

        void OnPreprocessModel()
        {
            if (!Ours(assetPath)) return;
            var mi = assetImporter as ModelImporter;
            if (mi == null) return;
            ApplyModel(mi, Path.GetFileNameWithoutExtension(assetPath) == Path.GetFileNameWithoutExtension(IwWorldConfig.AxisProbePath));
            // Café kit pieces are probe-lit and move (phase C, café report §6 #8), so they need no lightmap UVs; the unwrap
            // also fails on the smallest ones ("Could not pack uvs") and leaves an empty mesh. The night shutters stay lightmapped.
            string file = Path.GetFileNameWithoutExtension(assetPath);
            if (assetPath.Replace('\\', '/').Contains("/Kit/Cafe_") && !file.StartsWith("Cafe_Shutter", StringComparison.Ordinal))
                mi.generateSecondaryUV = false;
            // Flat ground: the generator writes the lightmap UVs itself, the plan of the town (graphics loop r1, Tools/world/blender/ground_uv2.py FILES)
            if (Array.IndexOf(PlanLightmapUv, file) >= 0) mi.generateSecondaryUV = false;
            // Buildings and block walls: IwLightmapUv lays the charts out after the import (OnPostprocessModel)
            else if (IwLightmapUv.GapFor(file) > 0f && WorldChunk) mi.generateSecondaryUV = false;
            // Living Iwatsuki traffic (TL M3) and trains (TL M4): moving vehicles are probe-lit, never lightmapped
            if (assetPath.Replace('\\', '/').Contains("/Art/Traffic/") || assetPath.Replace('\\', '/').Contains("/Art/Trains/")) mi.generateSecondaryUV = false;
        }

        bool WorldChunk { get { return assetPath.Replace('\\', '/').StartsWith(IwWorldConfig.WorldArtDir + "/", StringComparison.Ordinal); } }

        /// <summary>Lightmap UVs of buildings and walls (graphics loop r1, LI-14; DECISIONS FR-186): whole wall fronts instead of one chart per facet.</summary>
        void OnPostprocessModel(GameObject root)
        {
            string file = Path.GetFileNameWithoutExtension(assetPath); float gap = Ours(assetPath) && WorldChunk ? IwLightmapUv.GapFor(file) : 0f; if (gap <= 0f) return;
            int charts = 0, had = 0, has = 0; float area = 0f, page = 0f; var done = new System.Collections.Generic.HashSet<Mesh>();
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
            {
                if (mf.sharedMesh == null || !done.Add(mf.sharedMesh)) continue;
                if (IwWorldBuilder.IsColliderMesh(mf.name)) continue;                                          // only a collider (IwWorldBuilder.Lods.cs)
                if (mf.name.EndsWith(IwWorldBuilder.WindowRimSuffix, StringComparison.Ordinal)) continue;      // window rims have no lightmap; their second UVs are those of the wall (FR-562)
                var st = IwLightmapUv.Apply(mf.sharedMesh, mf.transform.localToWorldMatrix, gap); charts += st.sheets; had += st.before; has += st.vertices; area += st.area; page += st.page;
            }
            Debug.Log("FTF-BUILD lightmap UVs " + file + ": " + done.Count + " meshes, " + charts + " charts, " + area.ToString("F0") + " m2 on " + page.ToString("F0") + " m2 of page, " + had + " -> " + has + " vertices");
        }

        public static void ApplyModel(ModelImporter mi, bool readable)
        {
            mi.globalScale = 1f;
            mi.useFileScale = true;
            mi.bakeAxisConversion = false;
            mi.importCameras = false;
            mi.importLights = false;
            mi.importVisibility = false;
            mi.importBlendShapes = false;
            mi.importAnimation = false;
            mi.animationType = ModelImporterAnimationType.None;
            mi.isReadable = readable;
            mi.meshCompression = ModelImporterMeshCompression.Off;
            mi.addCollider = false;
            mi.importNormals = ModelImporterNormals.Import;
            mi.importTangents = ModelImporterTangents.CalculateMikk;
            mi.generateSecondaryUV = true;                                                  // §10.3 step 1
            mi.secondaryUVMarginMethod = ModelImporterSecondaryUVMarginMethod.Calculate;    // margin from the real lightmap density below
            mi.secondaryUVMinLightmapResolution = IwWorldConfig.UnwrapMinTexels;
            mi.secondaryUVMinObjectScale = 1f;
            mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        }

        void OnPreprocessTexture()
        {
            if (!Ours(assetPath)) return;
            var ti = assetImporter as TextureImporter;
            if (ti == null) return;
            if (IwWorldBuilder.IsSky(assetPath)) { IwWorldBuilder.SkyImport(ti, assetPath); return; }
            bool normal = Path.GetFileNameWithoutExtension(assetPath).EndsWith("_Normal", StringComparison.OrdinalIgnoreCase);
            ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            ti.sRGBTexture = !normal;
            ti.filterMode = FilterMode.Bilinear;                                            // §10.3 step 3: never point
            if (CalmMips.ContainsKey(Path.GetFileName(assetPath).Replace("_Normal.", "_Color."))) ti.filterMode = FilterMode.Trilinear; // FR-571: else a line across the pavement where the mip level changes
            ti.mipmapEnabled = true;
            ti.wrapMode = TextureWrapMode.Repeat;
            ti.anisoLevel = 1;                                                              // quality level forces anisotropy on (§10.2 step 6)
            ti.textureCompression = TextureImporterCompression.Compressed;                  // DXT1 / DXT5 (§10.3 step 3)
            ti.isReadable = false;
            ti.streamingMipmaps = false;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.maxTextureSize = PngOrJpgSize(assetPath) >= 2048 ? 2048 : 1024;               // WORLD.md: 1024, 2048 only for large surfaces
            string folder = Path.GetFileName(Path.GetDirectoryName(assetPath));
            foreach (var kv in SmallTextures) if (Array.IndexOf(kv.Value, folder) >= 0) ti.maxTextureSize = kv.Key;
            if (assetPath.EndsWith("_Pack.png", StringComparison.Ordinal) && folder == "People")      // figures (FR-330): normal x, y and the hair's cut-out in one map
            {
                ti.sRGBTexture = false; ti.alphaIsTransparency = false; ti.mipMapsPreserveCoverage = true; ti.alphaTestReferenceValue = 0.45f;
            }
            if (assetPath.Replace('\\', '/').Contains("/Textures/Town/Town_"))
            {
                // the painted maps of the town (graphics loop r1, FR-180): four unrelated channels = BC7, not DXT5; one map covers 512 x 256 m
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.maxTextureSize = 4096;
                if (!assetPath.EndsWith("_Noise.png", StringComparison.Ordinal)) ti.wrapMode = TextureWrapMode.Clamp;
            }
            if (folder != null && folder.StartsWith("Asset_", StringComparison.Ordinal)) ApplyAssetSet(ti, assetPath, normal);
        }

        /// <summary>Texture sets of single assets (phase AQ, Tools/world/blender/assetlib.py: Textures/Asset_&lt;Set&gt;/Asset_&lt;Set&gt;_Color or _ColorMark, _Normal, _Mask, _Emission).
        /// Size = the file's own (512, 1024, 2048): the generator chose it by the pixels per metre. Formats by quality per MB, all of them 1 byte per pixel except the emission:
        ///   colour BC7, not DXT1 (half the memory): DXT1 keeps 5 / 6 / 5 bits per end colour, so grey enamel and concrete get green and violet blocks, and the look lifts the
        ///     dark by x1.3 to x2.0; BC7 costs 0.67 MB more per 1024 picture. The same size as DXT5, so cut-outs lose nothing;
        ///   normal BC5: two free channels of 8 steps per block, for the long flat waves of sheet metal;
        ///   mask BC7: four channels that have nothing to do with each other, DXT5 would put three of them on one line per block;
        ///   emission DXT1: mostly black.
        /// Trilinear is not needed, wrap stays Repeat (all UVs lie inside the picture). Asset_Detail/*_Pack: the tiling detail maps of Iwatsuki/Asset, linear.</summary>
        static void ApplyAssetSet(TextureImporter ti, string path, bool normal)
        {
            string file = Path.GetFileNameWithoutExtension(path);
            bool data = normal || file.EndsWith("_Mask", StringComparison.Ordinal) || file.EndsWith("_Pack", StringComparison.Ordinal), glow = file.EndsWith("_Emission", StringComparison.Ordinal);
            ti.sRGBTexture = !data;
            if (!normal) ti.alphaIsTransparency = false;                                       // the generator has filled the colour under the holes; alpha of a mask is smoothness
            // _Color with alpha: holes, whose share must not shrink in the small mips. _ColorMark: the alpha is a number per pixel (Iwatsuki/Asset) and is averaged like the rest
            if (file.EndsWith("_Color", StringComparison.Ordinal) && ti.DoesSourceTextureHaveAlpha()) { ti.mipMapsPreserveCoverage = true; ti.alphaTestReferenceValue = 0.5f; }
            ti.mipmapFilter = TextureImporterMipFilter.KaiserFilter;                           // prints and thin edges stay sharp one level longer
            int size = Mathf.Clamp(PngOrJpgSize(path), 32, 2048);
            ti.maxTextureSize = size;
            ti.textureCompression = glow ? TextureImporterCompression.Compressed : TextureImporterCompression.CompressedHQ;
            ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings
            {
                name = "Standalone", overridden = true, maxTextureSize = size, textureCompression = ti.textureCompression, compressionQuality = 100,
                format = normal ? TextureImporterFormat.BC5 : glow ? TextureImporterFormat.DXT1 : TextureImporterFormat.BC7,
            });
        }

        /// <summary>Paving whose pattern stays strong at one's feet and calms down with distance (FR-571): share of the contrast that each mip level keeps (the last value holds for
        /// the rest). 1080p, FOV 60: level 2 is read from 7 m on, level 3 from 15 m. The mean colour of every level stays.</summary>
        static readonly System.Collections.Generic.Dictionary<string, float[]> CalmMips = new System.Collections.Generic.Dictionary<string, float[]>
        {
            { "TownRoad_Blocks_Color.png", new[] { 1f, 1f, 0.93f, 0.64f, 0.52f, 0.45f, 0.4f } },
        };

        void OnPostprocessTexture(Texture2D t)
        {
            float[] keep; if (!Ours(assetPath) || !CalmMips.TryGetValue(Path.GetFileName(assetPath), out keep) || t.mipmapCount < 2) return;
            Color mean = t.GetPixels(t.mipmapCount - 1)[0];
            for (int m = 0; m < t.mipmapCount; m++)
            {
                float k = keep[Math.Min(m, keep.Length - 1)]; if (k >= 1f) continue;
                var c = t.GetPixels(m); for (int i = 0; i < c.Length; i++) c[i] = Color.LerpUnclamped(mean, c[i], k);
                t.SetPixels(c, m);
            }
            t.Apply(false);
        }

        /// <summary>Largest side of a PNG (IHDR) or JPEG (SOF) file in pixels, 0 when unknown.</summary>
        public static int PngOrJpgSize(string path)
        {
            try
            {
                var b = File.ReadAllBytes(path);
                if (b.Length > 24 && b[0] == 0x89 && b[1] == 0x50)          // PNG: width / height big endian at 16 / 20
                {
                    int w = (b[16] << 24) | (b[17] << 16) | (b[18] << 8) | b[19], h = (b[20] << 24) | (b[21] << 16) | (b[22] << 8) | b[23];
                    return Math.Max(w, h);
                }
                if (b.Length > 4 && b[0] == 0xFF && b[1] == 0xD8)             // JPEG: walk the segments to the first SOFn
                {
                    int i = 2;
                    while (i + 9 < b.Length)
                    {
                        if (b[i] != 0xFF) { i++; continue; }
                        int marker = b[i + 1], len = (b[i + 2] << 8) | b[i + 3];
                        if (marker >= 0xC0 && marker <= 0xCF && marker != 0xC4 && marker != 0xC8 && marker != 0xCC)
                            return Math.Max((b[i + 5] << 8) | b[i + 6], (b[i + 7] << 8) | b[i + 8]);
                        i += 2 + len;
                    }
                }
            }
            catch (Exception) { }
            return 0;
        }

        /// <summary>Re-imports the world chunks alone (after a change of a lightmap UV rule; two minutes instead of the whole Art folder). Batch: exits 0.</summary>
        public static void ReimportChunksBatch()
        {
            foreach (var f in Directory.GetFiles(IwWorldConfig.WorldArtDir, "*.fbx")) AssetDatabase.ImportAsset(f.Replace('\\', '/'), ImportAssetOptions.ForceUpdate);
            Debug.Log("FTF-BUILD IwImportRules re-imported the chunks under " + IwWorldConfig.WorldArtDir);
            EditorApplication.Exit(0);
        }

        /// <summary>Re-imports every model and texture under Assets/Iwatsuki/Art (after a rule change). Batch: exits 0.</summary>
        public static void ReimportBatch()
        {
            int code = 1;
            try
            {
                int n = 0;
                foreach (var guid in AssetDatabase.FindAssets("t:Model t:Texture2D", new[] { IwWorldConfig.ArtDir }))
                {
                    AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(guid), ImportAssetOptions.ForceUpdate); n++;
                }
                Debug.Log("FTF-BUILD IwImportRules re-imported " + n + " assets under " + IwWorldConfig.ArtDir);
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }
    }
}
