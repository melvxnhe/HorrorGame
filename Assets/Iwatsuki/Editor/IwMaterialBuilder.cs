// IwMaterialBuilder.cs  -  merges the material registries Tools/world/materials/*.json (WORLD.md "Materials"; one owner per name) into
// Standard materials at Assets/Iwatsuki/Materials/<Name>.mat. Idempotent: an existing material is edited in place (GUID kept).
//   colour (sRGB 0-1, Gamma project) -> _Color; albedo / normal / emissionTex paths -> _MainTex / _BumpMap (+_NORMALMAP) / _EmissionMap;
//   smoothness -> _Glossiness; metallic -> _Metallic; tiling -> _MainTex scale (Standard uses it for every map); cutout -> Cutout mode
//   (cutoff 0.5 unless "cutoff" is given); emission -> _EMISSION, Global Illumination = Baked (§10.3 step 10).
//   night_only_emission: <Name> gets NO emission and <Name>_Night gets it; the night scene uses the _Night material (IwNightEmissives).
//   Optional extra field "surface": Wood | Carpet | Grass | Paving, used by the world builder for footsteps (else keyword rules).
// Batch: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch   (FTF-BUILD / FTF-CHECK lines; exit 0 = no FAIL)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static class IwMaterialBuilder
    {
        public class Spec
        {
            public string name, owner, albedo, normal, emissionTex, surface;
            public Color color = Color.white;
            public Color? emission;
            public float smoothness = 0.1f, metallic = 0f, cutoff = 0.5f;
            public Vector2 tiling = Vector2.one;
            public bool cutout, nightOnly;
            public float transparent = -1f;          // U1 (asset upgrade): "transparent": alpha 0-1 -> Standard Transparent mode (car glass)
            public bool Emissive { get { return emission.HasValue || !string.IsNullOrEmpty(emissionTex); } }
        }

        public const string NightSuffix = "_Night";
        public static string MaterialPath(string name) { return IwWorldConfig.MaterialsDir + "/" + name + ".mat"; }

        /// <summary>All registry entries by material name (files in name order; a name in two files: the first wins, FAIL line).</summary>
        /// <summary>Registry files: Tools/world/materials/*.json except data files named *_ids.json (e.g. nature_baked_ids.json). Same rule as
        /// wlib.load_material_registry (Blender side).</summary>
        public static IEnumerable<string> RegistryFiles()
        {
            if (!Directory.Exists(IwWorldConfig.RegistryDir)) return new string[0];
            return Directory.GetFiles(IwWorldConfig.RegistryDir, "*.json")
                .Where(f => !Path.GetFileName(f).EndsWith("_ids.json", StringComparison.OrdinalIgnoreCase))
                .OrderBy(f => f, StringComparer.Ordinal);
        }

        public static Dictionary<string, Spec> LoadRegistry(List<string> problems = null)
        {
            var reg = new Dictionary<string, Spec>();
            foreach (var file in RegistryFiles())
            {
                Dictionary<string, object> root;
                try { root = J.O(IwJson.Parse(File.ReadAllText(file))); }
                catch (Exception e) { problems?.Add("registry " + file + " unreadable: " + e.Message); continue; }
                if (root == null) continue;
                string owner = Path.GetFileNameWithoutExtension(file);
                foreach (var kv in root)
                {
                    if (!kv.Key.StartsWith("IW_", StringComparison.Ordinal)) continue;            // other top-level keys (e.g. ids lists) are not materials
                    var d = J.O(kv.Value); if (d == null) continue;
                    if (reg.ContainsKey(kv.Key)) { problems?.Add("material " + kv.Key + " listed by " + reg[kv.Key].owner + " and " + owner + " (one owner per name, WORLD.md)"); continue; }
                    var s = new Spec { name = kv.Key, owner = owner };
                    s.color = J.Col(J.Get(d, "color")) ?? Color.white;
                    s.albedo = J.S(d, "albedo"); s.normal = J.S(d, "normal"); s.emissionTex = J.S(d, "emissionTex");
                    s.smoothness = J.F(d, "smoothness", 0.1f); s.metallic = J.F(d, "metallic", 0f);
                    s.emission = J.Col(J.Get(d, "emission"));
                    var t = J.V2(J.Get(d, "tiling")); if (t.HasValue) s.tiling = t.Value;
                    var co = J.Get(d, "cutout"); s.cutout = co is bool ? (bool)co : co is double && (double)co > 0;
                    s.cutoff = J.F(d, "cutoff", co is double ? (float)(double)co : 0.5f);
                    s.nightOnly = J.B(d, "night_only_emission");
                    s.surface = J.S(d, "surface");
                    s.transparent = J.F(d, "transparent", -1f);
                    reg[kv.Key] = s;
                }
            }
            return reg;
        }

        public static void BuildBatch()
        {
            int code = 1;
            try { code = Build() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        [MenuItem("Tools/Iwatsuki/Build Materials")]
        public static void BuildMenu() { Build(); }

        /// <summary>Writes every registry material. False when a registry problem was found (FAIL lines); missing textures only WARN.</summary>
        public static bool Build()
        {
            AssetDatabase.Refresh();
            IwEditorUtil.EnsureFolder(IwWorldConfig.MaterialsDir);
            var problems = new List<string>();
            var reg = LoadRegistry(problems);
            int made = 0, nights = 0, warns = 0;
            var shader = Shader.Find("Standard");
            if (shader == null) { Debug.LogError("FTF-CHECK IwMaterialBuilder Standard shader: FAIL (Built-in pipeline expected, CLAUDE.md rule 1)"); return false; }
            foreach (var s in reg.Values.OrderBy(x => x.name, StringComparer.Ordinal))
            {
                warns += Write(s, s.name, !s.nightOnly && s.Emissive, shader);
                made++;
                if (s.nightOnly) { warns += Write(s, s.name + NightSuffix, s.Emissive, shader); nights++; }
            }
            AssetDatabase.SaveAssets();
            foreach (var p in problems) Debug.LogError("FTF-CHECK IwMaterialBuilder registry: FAIL " + p);
            Debug.Log("FTF-BUILD IwMaterialBuilder: " + made + " materials (+" + nights + " night variants) from " + RegistryFiles().Count() +
                      " registry files into " + IwWorldConfig.MaterialsDir + ", " + warns + " warnings");
            Debug.Log("FTF-CHECK IwMaterialBuilder registry: " + (problems.Count == 0 ? "PASS" : "FAIL") + " " + reg.Count + " names, " + problems.Count + " problems");
            return problems.Count == 0;
        }

        static Texture2D Tex(string path, string what, string mat, ref int warns)
        {
            if (string.IsNullOrEmpty(path)) return null;
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t == null) { warns++; Debug.LogWarning("FTF-CHECK WARN material " + mat + ": " + what + " texture missing: " + path); }
            return t;
        }

        static int Write(Spec s, string name, bool emissive, Shader shader)
        {
            int warns = 0;
            string path = MaterialPath(name);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            bool isNew = m == null;
            if (isNew) m = new Material(shader);
            m.shader = shader;
            m.shaderKeywords = new string[0];
            m.SetOverrideTag("RenderType", "");
            m.SetColor("_Color", s.color);
            m.SetFloat("_Glossiness", s.smoothness);
            m.SetFloat("_Metallic", s.metallic);
            var albedo = Tex(s.albedo, "albedo", name, ref warns);
            m.SetTexture("_MainTex", albedo);
            m.SetTextureScale("_MainTex", s.tiling);
            m.SetTextureOffset("_MainTex", Vector2.zero);
            var normal = Tex(s.normal, "normal", name, ref warns);
            m.SetTexture("_BumpMap", normal);
            m.SetFloat("_BumpScale", 1f);
            if (normal != null) m.EnableKeyword("_NORMALMAP");

            // surface type: opaque or cutout (Standard shader's own property set, as ArtImport.SetCutout)
            m.DisableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            if (s.transparent >= 0f && !s.cutout)
            {
                // U1: Standard "Transparent" mode (premultiplied: reflections stay at full strength, as real glass)
                var c = m.GetColor("_Color"); c.a = Mathf.Clamp01(s.transparent); m.SetColor("_Color", c);
                m.SetFloat("_Mode", 3f); m.SetOverrideTag("RenderType", "Transparent");
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha); m.SetInt("_ZWrite", 0);
                m.EnableKeyword("_ALPHAPREMULTIPLY_ON"); m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            }
            else if (s.cutout)
            {
                m.SetFloat("_Mode", 1f); m.SetOverrideTag("RenderType", "TransparentCutout");
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.Zero); m.SetInt("_ZWrite", 1);
                m.EnableKeyword("_ALPHATEST_ON"); m.SetFloat("_Cutoff", s.cutoff); m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest;
            }
            else
            {
                m.SetFloat("_Mode", 0f);
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.Zero); m.SetInt("_ZWrite", 1);
                m.renderQueue = -1;
            }

            var etex = emissive ? Tex(s.emissionTex, "emission", name, ref warns) : null;
            if (emissive)
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", s.emission ?? Color.white);
                m.SetTexture("_EmissionMap", etex);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;      // §10.3 step 10: reaches the lightmaps
            }
            else
            {
                m.SetColor("_EmissionColor", Color.black);
                m.SetTexture("_EmissionMap", null);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            }
            m.enableInstancing = false;
            if (isNew) AssetDatabase.CreateAsset(m, path); else EditorUtility.SetDirty(m);
            return warns;
        }

        /// <summary>Material name as Unity imported it from the FBX -> registry name: drops " (Instance)" and Blender's ".001" suffixes.</summary>
        public static string CleanName(string n)
        {
            if (string.IsNullOrEmpty(n)) return n;
            n = n.Replace(" (Instance)", "");
            int dot = n.LastIndexOf('.');
            if (dot > 0 && dot < n.Length - 1 && n.Substring(dot + 1).All(char.IsDigit)) n = n.Substring(0, dot);
            return n.Trim();
        }
    }
}
