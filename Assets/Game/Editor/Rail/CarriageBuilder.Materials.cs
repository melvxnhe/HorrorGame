// CarriageBuilder.Materials.cs  -  the car atlas (generated PNGs) and the Standard-shader materials of the car and the cruise set.
// Atlas 512 x 512 (Materials/Car/Car_Atlas*.png): the left half holds 32 px colour cells (UV = cell centre, so mip levels down to 4 px
// stay clean), the top-right quarter a wood-grain panel for the end walls (60000: wood-grain end walls). Four maps share the layout:
//   Car_Atlas.png         albedo (sRGB)
//   Car_AtlasMetal.png    R = metallic, A = smoothness (linear; Standard _METALLICGLOSSMAP)
//   Car_AtlasEmitLed.png  emission of the baked car: only the LED strips (the light itself comes from the set's baked lights)
//   Car_AtlasEmitLit.png  emission of moving cars: LED strips + a faint self-glow of every interior surface (no lights on moving cars)
// Materials (Standard, Built-in RP, CLAUDE.md rule 1): Car_Body, Car_Interior_Baked, Car_Interior_Lit, Car_Glass (Transparent,
// green-tinted like the 60000's UV-cut glass), Car_Lcd, Car_HeadLamp, Car_TailLamp; scenery: Scn_* (emissive, painted "as lit").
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
        public const string MeshDir = "Assets/Iwatsuki/Station/Meshes/Car";
        public const string MatDir = "Assets/Iwatsuki/Station/Materials/Car";
        public const string SceneryDir = "Assets/Iwatsuki/Station/Scenery";

        // tuning (look): emission strengths
        public static readonly Color LedEmissionBaked = new Color(1.5f, 1.55f, 1.6f);     // LED strips of the cruise car (look only, GI none)
        public static readonly Color InteriorEmissionLit = new Color(1.0f, 1.0f, 1.0f);   // moving cars: x the EmitLit map
        public static readonly Color GlassTint = new Color(0.62f, 0.74f, 0.70f, 0.20f);  // premultiplied transparent, green-tinted

        enum Cell
        {
            Stainless, StainlessDark, BandBlue, BandGreen, Underfloor, Bogie, Rubber, RoofGrey,
            CabBlack, DestLed, WallWhite, CeilingWhite, Floor, SeatBlue, SeatBrown, PoleYellow,
            SteelRail, Partition, Led, StrapBelt, StrapRing, SeatDark, DoorWarn, AdPaper,
            LuggageRack, CabBlind, HeadLens, TailLens, DoorInner, Gangway,
            Count
        }

        struct CellDef { public Color c; public float metal, smooth, lit; }

        static CellDef D(float r, float g, float b, float metal, float smooth, float lit) { return new CellDef { c = new Color(r, g, b), metal = metal, smooth = smooth, lit = lit }; }

        /// <summary>Cell colours (sRGB), metallic, smoothness, self-glow factor of the moving-car interior. Future Blue / Bright Green are our
        /// own approximations of the Urban Park Line stripes (no official values used).</summary>
        static CellDef[] CellDefs()
        {
            var d = new CellDef[(int)Cell.Count];
            d[(int)Cell.Stainless] = D(0.72f, 0.74f, 0.76f, 0.75f, 0.55f, 0f);
            d[(int)Cell.StainlessDark] = D(0.48f, 0.50f, 0.52f, 0.70f, 0.45f, 0.25f);
            d[(int)Cell.BandBlue] = D(0.00f, 0.36f, 0.68f, 0.25f, 0.60f, 0f);
            d[(int)Cell.BandGreen] = D(0.52f, 0.76f, 0.14f, 0.25f, 0.60f, 0f);
            d[(int)Cell.Underfloor] = D(0.13f, 0.13f, 0.14f, 0.30f, 0.25f, 0f);
            d[(int)Cell.Bogie] = D(0.08f, 0.08f, 0.085f, 0.40f, 0.30f, 0f);
            d[(int)Cell.Rubber] = D(0.035f, 0.035f, 0.04f, 0f, 0.30f, 0f);
            d[(int)Cell.RoofGrey] = D(0.42f, 0.43f, 0.44f, 0.30f, 0.30f, 0f);
            d[(int)Cell.CabBlack] = D(0.02f, 0.022f, 0.026f, 0.10f, 0.85f, 0f);
            d[(int)Cell.DestLed] = D(0.05f, 0.05f, 0.05f, 0f, 0.70f, 0f);
            d[(int)Cell.WallWhite] = D(0.86f, 0.86f, 0.83f, 0f, 0.45f, 0.55f);
            d[(int)Cell.CeilingWhite] = D(0.92f, 0.92f, 0.92f, 0f, 0.30f, 0.75f);
            d[(int)Cell.Floor] = D(0.42f, 0.41f, 0.40f, 0f, 0.25f, 0.30f);
            d[(int)Cell.SeatBlue] = D(0.10f, 0.25f, 0.56f, 0f, 0.08f, 0.40f);
            d[(int)Cell.SeatBrown] = D(0.42f, 0.25f, 0.14f, 0f, 0.08f, 0.40f);
            d[(int)Cell.PoleYellow] = D(0.95f, 0.74f, 0.05f, 0.10f, 0.60f, 0.35f);
            d[(int)Cell.SteelRail] = D(0.76f, 0.77f, 0.79f, 0.85f, 0.70f, 0.25f);
            d[(int)Cell.Partition] = D(0.80f, 0.80f, 0.78f, 0f, 0.50f, 0.50f);
            d[(int)Cell.Led] = D(1f, 1f, 1f, 0f, 0.50f, 1f);
            d[(int)Cell.StrapBelt] = D(0.55f, 0.55f, 0.56f, 0f, 0.30f, 0.30f);
            d[(int)Cell.StrapRing] = D(0.92f, 0.92f, 0.90f, 0f, 0.50f, 0.40f);
            d[(int)Cell.SeatDark] = D(0.10f, 0.10f, 0.11f, 0.20f, 0.30f, 0.10f);
            d[(int)Cell.DoorWarn] = D(0.85f, 0.70f, 0.10f, 0f, 0.30f, 0.30f);
            d[(int)Cell.AdPaper] = D(0.88f, 0.86f, 0.80f, 0f, 0.20f, 0.60f);
            d[(int)Cell.LuggageRack] = D(0.55f, 0.56f, 0.58f, 0.60f, 0.50f, 0.25f);
            d[(int)Cell.CabBlind] = D(0.10f, 0.11f, 0.12f, 0f, 0.40f, 0.10f);
            d[(int)Cell.HeadLens] = D(0.85f, 0.85f, 0.80f, 0f, 0.90f, 0f);
            d[(int)Cell.TailLens] = D(0.45f, 0.05f, 0.05f, 0f, 0.90f, 0f);
            d[(int)Cell.DoorInner] = D(0.70f, 0.71f, 0.72f, 0.60f, 0.50f, 0.40f);
            d[(int)Cell.Gangway] = D(0.14f, 0.14f, 0.15f, 0f, 0.30f, 0.05f);
            return d;
        }

        const int AtlasSize = 512, CellPx = 32, CellCols = 8;
        const float WoodLit = 0.45f;

        static Vector2 UV(Cell c)
        {
            int i = (int)c, cx = i % CellCols, cy = i / CellCols;
            return new Vector2((cx * CellPx + CellPx * 0.5f) / AtlasSize, 1f - (cy * CellPx + CellPx * 0.5f) / AtlasSize);
        }

        /// <summary>Wood panel: u, v in 0..1 over the panel (top-right quarter of the atlas, 2 px inset).</summary>
        static Vector2 WoodUV(float u, float v)
        {
            const float inset = 2f / AtlasSize;
            return new Vector2(Mathf.Lerp(0.5f + inset, 1f - inset, Mathf.Clamp01(u)), Mathf.Lerp(0.5f + inset, 1f - inset, Mathf.Clamp01(v)));
        }

        static Color WoodColour(int x, int y)
        {
            // vertical grain: stretched noise along y, a few darker growth lines, slight board joints every 64 px
            float n = Mathf.PerlinNoise(x * 0.045f, y * 0.004f) * 0.6f + Mathf.PerlinNoise(x * 0.18f, y * 0.012f) * 0.4f;
            float lines = Mathf.Pow(Mathf.Abs(Mathf.Sin((x + n * 24f) * 0.35f)), 8f);
            Color baseC = new Color(0.66f, 0.50f, 0.34f), dark = new Color(0.50f, 0.36f, 0.23f);
            Color c = Color.Lerp(baseC, dark, n * 0.55f + lines * 0.35f);
            if (x % 64 == 0) c *= 0.82f;
            c.a = 1f;
            return c;
        }

        // ------------------------------------------------------------------ assets
        static readonly Dictionary<string, Material> s_mats = new Dictionary<string, Material>();
        static bool s_texturesDone;

        static Material MatBody { get { return s_mats["Car_Body"]; } }
        static Material MatInteriorBaked { get { return s_mats["Car_Interior_Baked"]; } }
        static Material MatInteriorLit { get { return s_mats["Car_Interior_Lit"]; } }
        static Material MatGlass { get { return s_mats["Car_Glass"]; } }
        static Material MatLcd { get { return s_mats["Car_Lcd"]; } }
        static Material MatHeadLamp { get { return s_mats["Car_HeadLamp"]; } }
        static Material MatTailLamp { get { return s_mats["Car_TailLamp"]; } }

        static void EnsureAssets(List<string> log)
        {
            bool ok = true;
            foreach (var key in new[] { "Car_Body", "Car_Interior_Baked", "Car_Interior_Lit", "Car_Glass", "Car_Lcd", "Car_HeadLamp", "Car_TailLamp" })
            {
                Material m;
                if (!s_mats.TryGetValue(key, out m) || m == null) ok = false;
            }
            if (ok && s_texturesDone) return;
            IwEditorUtil.EnsureFolder(MeshDir);
            IwEditorUtil.EnsureFolder(MatDir);
            var tex = BuildAtlas(log);
            s_texturesDone = true;
            s_mats["Car_Body"] = MakeMat("Car_Body", m => { Opaque(m); Atlas(m, tex); });
            s_mats["Car_Interior_Baked"] = MakeMat("Car_Interior_Baked", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[2], LedEmissionBaked); });
            s_mats["Car_Interior_Lit"] = MakeMat("Car_Interior_Lit", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[3], InteriorEmissionLit); });
            s_mats["Car_Glass"] = MakeMat("Car_Glass", m => { Transparent(m); m.color = GlassTint; m.SetFloat("_Glossiness", 0.95f); m.SetFloat("_Metallic", 0f); });
            s_mats["Car_Lcd"] = MakeMat("Car_Lcd", m => { Opaque(m); m.color = new Color(0.02f, 0.03f, 0.05f); m.SetFloat("_Glossiness", 0.8f); Emission(m, null, new Color(0.03f, 0.05f, 0.09f)); });
            s_mats["Car_HeadLamp"] = MakeMat("Car_HeadLamp", m => { Opaque(m); m.color = new Color(0.95f, 0.95f, 0.9f); Emission(m, null, new Color(2.4f, 2.35f, 2.1f)); });
            s_mats["Car_TailLamp"] = MakeMat("Car_TailLamp", m => { Opaque(m); m.color = new Color(0.8f, 0.05f, 0.04f); Emission(m, null, new Color(1.6f, 0.06f, 0.04f)); });
            AssetDatabase.SaveAssets();
            Log(log, "materials: " + s_mats.Count + " in " + MatDir);
        }

        static Material MakeMat(string name, Action<Material> setup)
        {
            string path = MatDir + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            var sh = Shader.Find("Standard");
            if (m == null) { m = new Material(sh) { name = name }; AssetDatabase.CreateAsset(m, path); }
            m.shader = sh;
            m.shaderKeywords = new string[0];
            m.SetTexture("_MainTex", null); m.SetTexture("_EmissionMap", null); m.SetTexture("_MetallicGlossMap", null);
            m.SetColor("_EmissionColor", Color.black);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            m.SetFloat("_SpecularHighlights", 1f); m.SetFloat("_GlossyReflections", 1f);
            setup(m);
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        static void Opaque(Material m)
        {
            m.SetOverrideTag("RenderType", "");
            m.SetFloat("_Mode", 0f);
            m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.Zero); m.SetInt("_ZWrite", 1);
            m.renderQueue = -1;
        }

        static void Cutout(Material m)
        {
            m.SetOverrideTag("RenderType", "TransparentCutout");
            m.SetFloat("_Mode", 1f);
            m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.Zero); m.SetInt("_ZWrite", 1);
            m.EnableKeyword("_ALPHATEST_ON");
            m.SetFloat("_Cutoff", 0.5f);
            m.renderQueue = (int)RenderQueue.AlphaTest;
        }

        static void Transparent(Material m)
        {
            // Standard "Transparent" (premultiplied): reflections stay, the view shows through
            m.SetOverrideTag("RenderType", "Transparent");
            m.SetFloat("_Mode", 3f);
            m.SetInt("_SrcBlend", (int)BlendMode.One); m.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha); m.SetInt("_ZWrite", 0);
            m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            m.renderQueue = (int)RenderQueue.Transparent;
        }

        static void Atlas(Material m, Texture2D[] tex)
        {
            m.color = Color.white;
            m.SetTexture("_MainTex", tex[0]);
            m.SetTexture("_MetallicGlossMap", tex[1]);
            m.EnableKeyword("_METALLICGLOSSMAP");
            m.SetFloat("_GlossMapScale", 1f);
            m.SetFloat("_SmoothnessTextureChannel", 0f);
        }

        static void Emission(Material m, Texture tex, Color c)
        {
            m.EnableKeyword("_EMISSION");
            m.SetTexture("_EmissionMap", tex);
            m.SetColor("_EmissionColor", c);
            // None (not EmissiveIsBlack): the Standard shader GUI reads EmissiveIsBlack as "emission off" and drops _EMISSION (IwWorldBuilder note).
            // Realtime GI is off and these never bake light: the set's lights do (CLAUDE.md lighting).
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
        }

        static void NoSpecular(Material m)
        {
            m.SetFloat("_Glossiness", 0f); m.SetFloat("_Metallic", 0f);
            m.SetFloat("_SpecularHighlights", 0f); m.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
            m.SetFloat("_GlossyReflections", 0f); m.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
        }

        // ------------------------------------------------------------------ atlas textures
        static Texture2D[] BuildAtlas(List<string> log)
        {
            var defs = CellDefs();
            int n = AtlasSize;
            var alb = new Color32[n * n]; var met = new Color32[n * n]; var led = new Color32[n * n]; var lit = new Color32[n * n];
            for (int y = 0; y < n; y++)          // y = image row from the top
                for (int x = 0; x < n; x++)
                {
                    int idx = (n - 1 - y) * n + x;   // Texture2D rows start at the bottom
                    Color a = new Color(0.5f, 0.5f, 0.5f), e1 = Color.black, e2 = Color.black; float mt = 0f, sm = 0.3f;
                    if (x < n / 2)
                    {
                        int ci = (y / CellPx) * CellCols + x / CellPx;
                        if (ci < defs.Length)
                        {
                            var d = defs[ci];
                            a = d.c; mt = d.metal; sm = d.smooth;
                            e1 = ci == (int)Cell.Led ? Color.white : Color.black;
                            e2 = ci == (int)Cell.Led ? Color.white : d.c * d.lit;
                        }
                    }
                    else if (y < n / 2)
                    {
                        a = WoodColour(x - n / 2, y);
                        sm = 0.35f;
                        e2 = a * WoodLit;
                    }
                    alb[idx] = (Color32)new Color(a.r, a.g, a.b, 1f);
                    met[idx] = (Color32)new Color(mt, 0f, 0f, sm);
                    led[idx] = (Color32)new Color(e1.r, e1.g, e1.b, 1f);
                    lit[idx] = (Color32)new Color(e2.r, e2.g, e2.b, 1f);
                }
            var res = new Texture2D[4];
            res[0] = WriteTexture("Car_Atlas", alb, true, log);
            res[1] = WriteTexture("Car_AtlasMetal", met, false, log);
            res[2] = WriteTexture("Car_AtlasEmitLed", led, true, log);
            res[3] = WriteTexture("Car_AtlasEmitLit", lit, true, log);
            return res;
        }

        static Texture2D WriteTexture(string name, Color32[] px, bool srgb, List<string> log)
        {
            string path = MatDir + "/" + name + ".png";
            var t = new Texture2D(AtlasSize, AtlasSize, TextureFormat.RGBA32, false);
            t.SetPixels32(px);
            t.Apply(false);
            byte[] png = t.EncodeToPNG();
            UnityEngine.Object.DestroyImmediate(t);
            bool same = File.Exists(path) && SameBytes(File.ReadAllBytes(path), png);
            if (!same) File.WriteAllBytes(path, png);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var ti = AssetImporter.GetAtPath(path) as TextureImporter;
            if (ti != null)
            {
                bool dirty = false;
                if (ti.sRGBTexture != srgb) { ti.sRGBTexture = srgb; dirty = true; }
                if (!ti.mipmapEnabled) { ti.mipmapEnabled = true; dirty = true; }
                if (ti.wrapMode != TextureWrapMode.Clamp) { ti.wrapMode = TextureWrapMode.Clamp; dirty = true; }
                if (ti.filterMode != FilterMode.Bilinear) { ti.filterMode = FilterMode.Bilinear; dirty = true; }
                if (ti.maxTextureSize != AtlasSize) { ti.maxTextureSize = AtlasSize; dirty = true; }
                if (ti.alphaSource != TextureImporterAlphaSource.FromInput) { ti.alphaSource = TextureImporterAlphaSource.FromInput; dirty = true; }
                if (ti.textureCompression != TextureImporterCompression.Compressed) { ti.textureCompression = TextureImporterCompression.Compressed; dirty = true; }   // DXT blocks (4 px) never cross a 32 px cell
                if (dirty) ti.SaveAndReimport();
            }
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (tex == null) Warn(log, "texture " + path + " did not import");
            return tex;
        }

        static bool SameBytes(byte[] a, byte[] b)
        {
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }
    }
}
