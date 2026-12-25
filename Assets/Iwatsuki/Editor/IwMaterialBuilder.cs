// IwMaterialBuilder.cs  -  merges the material registries Tools/world/materials/*.json (WORLD.md "Materials"; one owner per name) into
// Standard materials at Assets/Iwatsuki/Materials/<Name>.mat. Idempotent: an existing material is edited in place (GUID kept).
//   colour (sRGB 0-1, Gamma project) -> _Color; albedo / normal / emissionTex paths -> _MainTex / _BumpMap (+_NORMALMAP) / _EmissionMap;
//   smoothness -> _Glossiness; metallic -> _Metallic; tiling -> _MainTex scale (Standard uses it for every map); cutout -> Cutout mode
//   (cutoff 0.5 unless "cutoff" is given); emission -> _EMISSION, Global Illumination = Baked (§10.3 step 10).
//   night_only_emission: <Name> gets NO emission and <Name>_Night gets it; the night scene uses the _Night material (IwNightEmissives).
//   night_emission: a factor; <Name> keeps its emission and <Name>_Night gets it times this (the night look has gain x2.0, the evening x1.3: FR-235).
//   Optional extra field "surface": Wood | Carpet | Grass | Paving, used by the world builder for footsteps (else keyword rules).
//   Graphics loop (FR stage 8), all optional: "shader": shader name (default Standard; a missing shader = WARN + Standard); "bumpScale";
//   "reflections": false switches the reflection probe / sky reflection off for this material, true keeps it on where the scene has one;
//   Tools/world/materials/looks/*.json lays such fields over the entries the generators write (IwMaterialLooks, FR-164).
//   "mask": path of a mask picture (R metallic, G corners, B dirt, A smoothness) -> _MaskMap, only for a shader that has one (Iwatsuki/Asset; phase AQ);
//   "props": {"_Name": number | "texture path" | [x, y] vector | [r, g, b(, a)] colour}; "keywords": ["..."].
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
            public string name, owner, albedo, normal, emissionTex, surface, mask;
            public Color color = Color.white;
            public Color? emission;
            public float smoothness = 0.1f, metallic = 0f, cutoff = 0.5f;
            public Vector2 tiling = Vector2.one;
            public bool cutout, nightOnly;
            public float nightEmission = 1f;
            public float transparent = -1f;          // U1 (asset upgrade): "transparent": alpha 0-1 -> Standard Transparent mode (car glass)
            public string shader;                    // graphics loop: null = Standard
            public float bumpScale = 1f;
            public bool? reflections;
            public Dictionary<string, object> props;
            public List<string> keywords = new List<string>();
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
            IwMaterialLooks.Load(problems);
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
                    d = IwMaterialLooks.Over(kv.Key, d);                                             // Tools/world/materials/looks/*.json
                    var s = new Spec { name = kv.Key, owner = owner };
                    s.color = J.Col(J.Get(d, "color")) ?? Color.white;
                    s.albedo = J.S(d, "albedo"); s.normal = J.S(d, "normal"); s.emissionTex = J.S(d, "emissionTex"); s.mask = J.S(d, "mask");
                    s.smoothness = J.F(d, "smoothness", 0.1f); s.metallic = J.F(d, "metallic", 0f);
                    s.emission = J.Col(J.Get(d, "emission"));
                    var t = J.V2(J.Get(d, "tiling")); if (t.HasValue) s.tiling = t.Value;
                    var co = J.Get(d, "cutout"); s.cutout = co is bool ? (bool)co : co is double && (double)co > 0;
                    s.cutoff = J.F(d, "cutoff", co is double ? (float)(double)co : 0.5f);
                    s.nightOnly = J.B(d, "night_only_emission"); s.nightEmission = J.F(d, "night_emission", 1f);
                    s.surface = J.S(d, "surface");
                    s.transparent = J.F(d, "transparent", -1f);
                    s.shader = J.S(d, "shader"); s.bumpScale = J.F(d, "bumpScale", 1f);
                    var re = J.Get(d, "reflections"); if (re is bool) s.reflections = (bool)re;
                    s.props = J.O(J.Get(d, "props"));
                    var kw = J.A(J.Get(d, "keywords")); if (kw != null) s.keywords.AddRange(kw.OfType<string>());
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

        /// <summary>FR-731: marks on walls are drawn with the solid things (last of them, 2500). What is drawn later than that gets no shadow of the sun or of a lamp in
        /// the Built-in pipeline, so a repair in the shade of a tree stood there in full sun (spawn_mound by day: 109 of 255, the wall in the sun 108, the wall round it 50 to 70).</summary>
        const string MarksName = "WallMarks";
        const int MarksQueue = (int)UnityEngine.Rendering.RenderQueue.GeometryLast;

        /// <summary>The light baker sees the marks as before, as something one looks through (queue 3000): call with true before Lightmapping.Bake and with false after it.</summary>
        public static void MarksForBake(bool baking)
        {
            foreach (var guid in AssetDatabase.FindAssets(MarksName + " t:Material", new[] { IwWorldConfig.MaterialsDir }))
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
                if (m == null || !m.name.EndsWith(MarksName, StringComparison.Ordinal)) continue;
                m.renderQueue = baking ? (int)UnityEngine.Rendering.RenderQueue.Transparent : MarksQueue; EditorUtility.SetDirty(m);
            }
        }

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
                var own = string.IsNullOrEmpty(s.shader) ? null : Shader.Find(s.shader);
                if (s.cutout && own != null && !CutsOut(own)) problems.Add("material " + s.name + " is a cut-out, its shader " + s.shader + " is not: the holes of its picture would be drawn (FR-250)");
                if (!string.IsNullOrEmpty(s.mask) && (own == null || own.FindPropertyIndex("_MaskMap") < 0)) problems.Add("material " + s.name + " has a mask picture, its shader " + (s.shader ?? "Standard") + " does not read one (use Iwatsuki/Asset)");
                if (own != null) foreach (var k in s.keywords) if (!own.keywordSpace.FindKeyword(k).isValid) problems.Add("material " + s.name + " asks for " + k + ", its shader " + s.shader + " does not know it (FR-255)");
                warns += Write(s, s.name, !s.nightOnly && s.Emissive, shader);
                made++;
                if (!s.nightOnly && (s.nightEmission == 1f || !s.Emissive)) continue;
                var day = s.emission; if (s.nightEmission != 1f) s.emission = (day ?? Color.white) * s.nightEmission;
                warns += Write(s, s.name + NightSuffix, s.Emissive, shader); nights++; s.emission = day;
            }
            AssetDatabase.SaveAssets();
            float mb = TextureMegabytes(reg.Values);
            Debug.Log("FTF-BUILD IwMaterialBuilder: textures of the registries " + mb.ToString("F1") + " MB");
            if (mb > TextureLimitMb) problems.Add("textures of the registries need " + mb.ToString("F1") + " MB, the limit is " + TextureLimitMb + " MB: IwImportRules.SmallTextures (FR-254)");
            problems.AddRange(Veils());
            foreach (var p in problems) Debug.LogError("FTF-CHECK IwMaterialBuilder registry: FAIL " + p);
            foreach (var u in IwMaterialLooks.Unused()) { warns++; Debug.LogWarning("FTF-CHECK WARN look without a material: " + u); }
            Debug.Log("FTF-BUILD IwMaterialBuilder: " + made + " materials (+" + nights + " night variants) from " + RegistryFiles().Count() +
                      " registry files into " + IwWorldConfig.MaterialsDir + ", " + warns + " warnings");
            Debug.Log("FTF-CHECK IwMaterialBuilder registry: " + (problems.Count == 0 ? "PASS" : "FAIL") + " " + reg.Count + " names, " + problems.Count + " problems");
            return problems.Count == 0;
        }

        /// <summary>Limit of phase AQ (Design/AssetQuality/other/PLAN.md "Budgets"): the 282 MB of 2026-12-24 plus room for the texture sets of the new assets of all three threads (LEAD_DECISIONS.md). Before: 290 (FR-254).</summary>
        const float TextureLimitMb = 480f;

        /// <summary>Video memory of all different textures the registries name, with their mip levels.</summary>
        static float TextureMegabytes(IEnumerable<Spec> specs)
        {
            var paths = new HashSet<string>();
            foreach (var s in specs)
            {
                paths.Add(s.albedo); paths.Add(s.normal); paths.Add(s.emissionTex); paths.Add(s.mask);
                if (s.props != null) foreach (var v in s.props.Values.OfType<string>()) paths.Add(v);
            }
            double sum = 0;
            foreach (var p in paths)
            {
                var t = string.IsNullOrEmpty(p) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(p);
                if (t != null) sum += UnityEngine.Experimental.Rendering.GraphicsFormatUtility.ComputeMipChainSize(t.width, t.height, t.graphicsFormat, t.mipmapCount);
            }
            return (float)(sum / (1024.0 * 1024.0));
        }

        /// <summary>Every material of the game (town, stations, trains, traffic, cafe) that shows a picture in glass mode: where the picture is empty it
        /// still covers 22 % of what is behind it, a dark rectangle on the wall (FR-583).</summary>
        static List<string> Veils()
        {
            var bad = new List<string>();
            foreach (var g in AssetDatabase.FindAssets("t:Material", new[] { "Assets/Iwatsuki", "Assets/Game" }))
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(g));
                if (m != null && m.IsKeywordEnabled("_ALPHAPREMULTIPLY_ON") && m.HasProperty("_MainTex") && m.GetTexture("_MainTex") != null)
                    bad.Add("material " + m.name + " shows the picture " + m.GetTexture("_MainTex").name + " in the mode of glass (premultiplied): it dims the wall where the picture is empty (FR-583)");
            }
            return bad;
        }

        /// <summary>True when a shader can leave out pixels: Standard's keyword, or a shader that always does (leaves).</summary>
        static bool CutsOut(Shader s)
        {
            return s.keywordSpace.FindKeyword("_ALPHATEST_ON").isValid ||
                   s.FindSubshaderTagValue(0, new UnityEngine.Rendering.ShaderTagId("RenderType")).name == "TransparentCutout";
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
            if (!string.IsNullOrEmpty(s.shader))
            {
                var own = Shader.Find(s.shader);
                if (own != null) shader = own; else { warns++; Debug.LogWarning("FTF-CHECK WARN material " + name + ": shader missing: " + s.shader + " (Standard used)"); }
            }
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
            m.SetFloat("_BumpScale", s.bumpScale);
            if (normal != null) m.EnableKeyword("_NORMALMAP");
            var mask = Tex(s.mask, "mask", name, ref warns);                              // the _Night twin gets it too; every other material stays as it was
            if (mask != null && m.HasProperty("_MaskMap")) m.SetTexture("_MaskMap", mask);

            // surface type: opaque or cutout (Standard shader's own property set, as ArtImport.SetCutout)
            m.DisableKeyword("_ALPHATEST_ON"); m.DisableKeyword("_ALPHABLEND_ON"); m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            bool decal = s.transparent >= 0f && !s.cutout && albedo != null;
            if (s.transparent >= 0f && !s.cutout)
            {
                // U1: glass = Standard "Transparent" (premultiplied: reflections stay at full strength where nothing else is). A picture with holes (run-off,
                // oil, contact shadows) = Standard "Fade": in the other mode its empty parts still mirror and cover 22 % of the wall behind them (FR-583)
                var c = m.GetColor("_Color"); c.a = Mathf.Clamp01(s.transparent); m.SetColor("_Color", c);
                m.SetFloat("_Mode", decal ? 2f : 3f); m.SetOverrideTag("RenderType", "Transparent");
                m.SetInt("_SrcBlend", (int)(decal ? UnityEngine.Rendering.BlendMode.SrcAlpha : UnityEngine.Rendering.BlendMode.One)); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha); m.SetInt("_ZWrite", 0);
                m.EnableKeyword(decal ? "_ALPHABLEND_ON" : "_ALPHAPREMULTIPLY_ON");
                m.renderQueue = decal && name.EndsWith(MarksName, StringComparison.Ordinal) ? MarksQueue : (int)UnityEngine.Rendering.RenderQueue.Transparent;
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
            m.SetFloat("_GlossyReflections", s.reflections == false ? 0f : 1f);
            if (s.reflections == false) m.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
            if (s.props != null) foreach (var kv in s.props) warns += SetProp(m, name, kv.Key, kv.Value);
            foreach (var k in s.keywords) m.EnableKeyword(k);
            m.doubleSidedGI = shader.name == "IW/Foliage" || s.keywords.Contains("IW_TWOSIDED");               // GR-4: one card = both sides, also for the light bake
            if (isNew) AssetDatabase.CreateAsset(m, path); else EditorUtility.SetDirty(m);
            return warns;
        }

        static int SetProp(Material m, string mat, string prop, object v)
        {
            if (!m.HasProperty(prop)) { Debug.LogWarning("FTF-CHECK WARN material " + mat + ": " + m.shader.name + " has no property " + prop); return 1; }
            if (v is double) { m.SetFloat(prop, (float)(double)v); return 0; }
            if (v is bool) { m.SetFloat(prop, (bool)v ? 1f : 0f); return 0; }
            var path = v as string;
            if (path != null)
            {
                var t = AssetDatabase.LoadAssetAtPath<Texture>(path);
                if (t == null) { Debug.LogWarning("FTF-CHECK WARN material " + mat + ": " + prop + " texture missing: " + path); return 1; }
                m.SetTexture(prop, t); return 0;
            }
            var a = J.A(v);
            if (a != null && a.Count >= 2 && a.Count <= 4 && a.All(x => x is double))
            {
                var f = a.Select(x => (float)(double)x).ToArray();
                if (f.Length == 2) m.SetVector(prop, new Vector4(f[0], f[1], 0f, 0f));
                else m.SetColor(prop, new Color(f[0], f[1], f[2], f.Length > 3 ? f[3] : 1f));
                return 0;
            }
            Debug.LogWarning("FTF-CHECK WARN material " + mat + ": " + prop + " has a value the builder cannot read"); return 1;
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
