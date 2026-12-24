// ItemModelBuilder.cs  -  the close-up models of the seven pocket items (graphics loop r1, IN-15; DECISIONS FR-214).
// Tools/world/cafe/cafe_items.py writes Assets/Game/Art/Items/ (one FBX with an object per item id, one 1024 atlas, one metallic / smoothness
// map); this file imports them and builds one material and one prefab per item into Assets/Game/Resources/Items/<id>.prefab, the path
// items.json names as inspectModel. Shown by InspectView; nothing of it stands in a scene, so scenes, bakes and draw calls do not change.
using System;
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class ItemModelBuilder
    {
        public const string ArtDir = "Assets/Game/Art/Items", PrefabDir = "Assets/Game/Resources/Items", Material = ArtDir + "/Items.mat";

        /// <summary>Batch entry. Exit code 0 = all models of items.json built.</summary>
        public static void BuildBatch()
        {
            int code = 1;
            try { code = Build() ? 0 : 1; } catch (Exception e) { Debug.LogException(e); }
            EditorApplication.Exit(code);
        }

        /// <summary>Import settings of Art/Items, kept in the .meta files. Not an AssetPostprocessor: a new one makes Unity import every texture and
        /// model of the project again.</summary>
        static void ImportSettings()
        {
            foreach (bool gloss in new[] { false, true })
            {
                var ti = (TextureImporter)AssetImporter.GetAtPath(ArtDir + (gloss ? "/Items_Gloss.png" : "/Items_Color.png"));
                ti.textureType = TextureImporterType.Default; ti.sRGBTexture = !gloss; ti.alphaSource = gloss ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
                ti.maxTextureSize = gloss ? 1024 : 2048; ti.mipmapEnabled = true; ti.anisoLevel = 8; ti.wrapMode = TextureWrapMode.Clamp;
                ti.textureCompression = gloss ? TextureImporterCompression.Compressed : TextureImporterCompression.CompressedHQ;      // small print must stay sharp
                if (EditorUtility.IsDirty(ti)) ti.SaveAndReimport();
            }
            var mi = (ModelImporter)AssetImporter.GetAtPath(ArtDir + "/Items.fbx");
            IwImportRules.ApplyModel(mi, false); mi.generateSecondaryUV = false;
            if (EditorUtility.IsDirty(mi)) mi.SaveAndReimport();
        }

        const float SelfLight = 0.1f;

        public static bool Build()
        {
            AssetDatabase.Refresh();
            ImportSettings();
            var mat = AssetDatabase.LoadAssetAtPath<Material>(Material);
            if (mat == null) { mat = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(mat, Material); }
            mat.mainTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(ArtDir + "/Items_Color.png");
            mat.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(ArtDir + "/Items_Gloss.png"));
            mat.EnableKeyword("_METALLICGLOSSMAP"); mat.SetFloat("_GlossMapScale", 1f); mat.color = Color.white;
            // a faint light of its own print: the inspect view must show the thing in a dark room too, and there is no lamp in it
            mat.SetTexture("_EmissionMap", mat.mainTexture); mat.SetColor("_EmissionColor", Color.white * SelfLight);
            mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(mat);
            var meshes = new Dictionary<string, Mesh>();
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(ArtDir + "/Items.fbx")) { var f = (o as GameObject) != null ? ((GameObject)o).GetComponent<MeshFilter>() : null; if (f != null) meshes[f.name] = f.sharedMesh; }
            Directory.CreateDirectory(PrefabDir);
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Game/Content/items.json"); ItemDatabase.Load(ta.text);
            bool ok = true;
            foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(ta.text, "\"id\": \"(\\w+)\""))
            {
                string id = m.Groups[1].Value; Mesh mesh;
                if (!meshes.TryGetValue(id, out mesh)) { Debug.LogError("FTF-ITEMS " + id + ": no mesh in Items.fbx (run Tools/world/cafe/cafe_items.py)"); ok = false; continue; }
                var go = new GameObject(id);
                var src = AssetDatabase.LoadAssetAtPath<GameObject>(ArtDir + "/Items.fbx").transform.Find(id);
                var part = new GameObject("Model"); part.transform.SetParent(go.transform, false);
                if (src != null) { part.transform.localRotation = src.localRotation; part.transform.localScale = src.localScale; }
                part.AddComponent<MeshFilter>().sharedMesh = mesh; part.AddComponent<MeshRenderer>().sharedMaterial = mat;
                PrefabUtility.SaveAsPrefabAsset(go, PrefabDir + "/" + id + ".prefab"); UnityEngine.Object.DestroyImmediate(go);
                Debug.Log("FTF-ITEMS " + id + ": " + mesh.triangles.Length / 3 + " triangles, " + mesh.bounds.size.ToString("F3"));
            }
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-ITEMS " + (ok ? "done" : "FAILED"));
            return ok;
        }
    }
}
