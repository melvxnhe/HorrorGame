// CarriageBuilder.Materials.cs  -  the car atlas (generated PNGs) and the Standard-shader materials of the car and the cruise set.
// Atlas 2048 x 1024 (Materials/Car/Car_Atlas*.png) = the pictures and surfaces of Tools/world/station/station_art.py (Art/CarArt.png, art.json:
// seats, floor, wall, door leaves, adverts, stickers, screens) + two regions filled here: "cells" with 32 px colour cells (UV = cell centre, so
// mip levels down to 4 px stay clean) and "wood", the grain of the end walls (60000: wood-grain end walls). Four maps share the layout, the last three at half size:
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
        public static readonly Color LedEmissionBaked = new Color(0.80f, 0.84f, 0.82f);   // LED strips of the cruise car (look only, GI none): just white after the gain of 1.3, no wide halo (IN-7)
        public static readonly Color DestEmission = new Color(0.75f, 0.75f, 0.75f);       // destination displays of the body
        public static readonly Color LcdEmission = new Color(0.60f, 0.62f, 0.62f);        // screens over the doors: x the picture
        public static readonly Color InteriorEmissionLit = new Color(0.86f, 0.90f, 0.86f);   // moving cars: x the EmitLit map
        public static readonly Color GlassTint = new Color(0.62f, 0.74f, 0.70f, 0.20f);  // premultiplied transparent, green-tinted
        // the panes of the ride (IN-6): white base, so metallic is the share they mirror; alpha only a breath of dirt (a grey veil lifts the night)
        public static readonly Color CruiseGlassEvening = new Color(0.80f, 0.94f, 0.88f, 0.07f), CruiseGlassNight = new Color(0.90f, 1.00f, 0.95f, 0.02f);
        const float MirrorEvening = 0.09f, MirrorNight = 0.50f;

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
            d[(int)Cell.Stainless] = D(0.66f, 0.68f, 0.70f, 0.35f, 0.60f, 0f);
            d[(int)Cell.StainlessDark] = D(0.50f, 0.52f, 0.53f, 0.30f, 0.50f, 0.25f);
            d[(int)Cell.BandBlue] = D(0.00f, 0.36f, 0.68f, 0.25f, 0.60f, 0f);
            d[(int)Cell.BandGreen] = D(0.52f, 0.76f, 0.14f, 0.25f, 0.60f, 0f);
            d[(int)Cell.Underfloor] = D(0.13f, 0.13f, 0.14f, 0.30f, 0.25f, 0f);
            d[(int)Cell.Bogie] = D(0.08f, 0.08f, 0.085f, 0.40f, 0.30f, 0f);
            d[(int)Cell.Rubber] = D(0.035f, 0.035f, 0.04f, 0f, 0.30f, 0f);
            d[(int)Cell.RoofGrey] = D(0.42f, 0.43f, 0.44f, 0.30f, 0.30f, 0f);
            d[(int)Cell.CabBlack] = D(0.02f, 0.022f, 0.026f, 0.10f, 0.85f, 0f);
            d[(int)Cell.DestLed] = D(0.05f, 0.05f, 0.05f, 0f, 0.70f, 0f);
            d[(int)Cell.WallWhite] = D(0.88f, 0.90f, 0.87f, 0f, 0.45f, 0.55f);
            d[(int)Cell.CeilingWhite] = D(0.93f, 0.95f, 0.93f, 0f, 0.30f, 0.75f);
            d[(int)Cell.Floor] = D(0.42f, 0.41f, 0.40f, 0f, 0.25f, 0.30f);
            d[(int)Cell.SeatBlue] = D(0.13f, 0.27f, 0.50f, 0f, 0.08f, 0.40f);
            d[(int)Cell.SeatBrown] = D(0.52f, 0.28f, 0.13f, 0f, 0.08f, 0.40f);
            d[(int)Cell.PoleYellow] = D(0.95f, 0.74f, 0.05f, 0.10f, 0.60f, 0.35f);
            d[(int)Cell.SteelRail] = D(0.78f, 0.80f, 0.80f, 0.35f, 0.75f, 0.25f);
            d[(int)Cell.Partition] = D(0.80f, 0.80f, 0.78f, 0f, 0.50f, 0.50f);
            d[(int)Cell.Led] = D(1f, 1f, 1f, 0f, 0.50f, 1f);
            d[(int)Cell.StrapBelt] = D(0.55f, 0.55f, 0.56f, 0f, 0.30f, 0.30f);
            d[(int)Cell.StrapRing] = D(0.92f, 0.92f, 0.90f, 0f, 0.50f, 0.40f);
            d[(int)Cell.SeatDark] = D(0.10f, 0.10f, 0.11f, 0.20f, 0.30f, 0.10f);
            d[(int)Cell.DoorWarn] = D(0.85f, 0.70f, 0.10f, 0f, 0.30f, 0.30f);
            d[(int)Cell.AdPaper] = D(0.88f, 0.86f, 0.80f, 0f, 0.20f, 0.60f);
            d[(int)Cell.LuggageRack] = D(0.62f, 0.64f, 0.64f, 0.20f, 0.50f, 0.30f);
            d[(int)Cell.CabBlind] = D(0.10f, 0.11f, 0.12f, 0f, 0.40f, 0.10f);
            d[(int)Cell.HeadLens] = D(0.85f, 0.85f, 0.80f, 0f, 0.90f, 0f);
            d[(int)Cell.TailLens] = D(0.45f, 0.05f, 0.05f, 0f, 0.90f, 0f);
            d[(int)Cell.DoorInner] = D(0.73f, 0.75f, 0.74f, 0.15f, 0.55f, 0.40f);
            d[(int)Cell.Gangway] = D(0.14f, 0.14f, 0.15f, 0f, 0.30f, 0.05f);
            return d;
        }

        const int CellPx = 32, CellCols = 8;
        const float WoodLit = 0.45f;
        /// <summary>Share of its glow that a room without lamps (the trains at the platforms) keeps: it was 1.7 to 3.7 times as bright as the same car in the ride, and its ceiling as white
        /// as the tubes in it (FR-747). Not for the lamps, and not for the floor, which was right. 0.45 for all was too little: from the platform the train looked switched off (FR-757).</summary>
        const float RoomGlow = 0.8f, CeilingGlow = 0.6f;

        /// <summary>What the pictures of CarArt.png are made of: metallic, smoothness, self-glow factor of the moving-car interior. Not listed: paper.</summary>
        static readonly Dictionary<string, Vector3> Surfaces = new Dictionary<string, Vector3>
        {
            { "floor", new Vector3(0f, 0.66f, 0.30f) }, { "door_edge", new Vector3(0f, 0.35f, 0.35f) }, { "wall", new Vector3(0f, 0.50f, 0.55f) }, { "grille", new Vector3(0.10f, 0.40f, 0.50f) },
            { "seat_blue", new Vector3(0f, 0.06f, 0.40f) }, { "seat_priority", new Vector3(0f, 0.06f, 0.40f) }, { "leaf", new Vector3(0.15f, 0.62f, 0.40f) }, { "heater", new Vector3(0.10f, 0.35f, 0.15f) },
            { "side", new Vector3(0.22f, 0.56f, 0f) }, { "cab_front", new Vector3(0.12f, 0.66f, 0f) }, { "partition", new Vector3(0f, 0.55f, 0.50f) }, { "tube", new Vector3(0f, 0.40f, 1f) }, { "dest_led", new Vector3(0f, 0.70f, 0f) },
            { "newspaper", new Vector3(0f, 0.05f, 0.40f) }, { "st_hand", new Vector3(0f, 0.45f, 0.5f) }, { "st_priority", new Vector3(0f, 0.45f, 0.5f) }, { "st_sos", new Vector3(0f, 0.45f, 0.5f) }, { "st_car", new Vector3(0f, 0.45f, 0.5f) },
        };
        static readonly Vector3 PaperSurface = new Vector3(0f, 0.25f, 0.55f);

        static Dictionary<string, Rect> s_rects;
        /// <summary>uv rectangle of a picture of the atlas.</summary>
        static Rect ArtRect(string id)
        {
            if (s_rects == null) s_rects = StationBuilder.CarArtRects();
            Rect r; if (!s_rects.TryGetValue(id, out r)) { Warn(null, "no picture '" + id + "' in art.json"); r = s_rects["cells"]; }
            return r;
        }

        static Vector2 UV(Cell c)
        {
            int i = (int)c, cx = i % CellCols, cy = i / CellCols; var r = ArtRect("cells");
            return new Vector2(r.xMin + r.width * (cx + 0.5f) / CellCols, r.yMax - r.width * AtlasW / AtlasH * (cy + 0.5f) / CellCols);
        }
        const int AtlasW = 2048, AtlasH = 1024;

        /// <summary>Point u, v (0..1, v up) of a picture, half a pixel inside its edge.</summary>
        static Vector2 ArtUV(string id, float u, float v)
        {
            var r = ArtRect(id); const float px = 0.5f / AtlasW, py = 0.5f / AtlasH;
            return new Vector2(Mathf.Lerp(r.xMin + px, r.xMax - px, u), Mathf.Lerp(r.yMin + py, r.yMax - py, v));
        }

        /// <summary>Wood panel: u, v in 0..1 over the panel.</summary>
        static Vector2 WoodUV(float u, float v) { return ArtUV("wood", Mathf.Clamp01(u), Mathf.Clamp01(v)); }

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
            foreach (var key in new[] { "Car_Body", "Car_Interior_Baked", "Car_Interior_Lit", "Car_Glass", "Car_Glass_Evening", "Car_Glass_Night", "Car_Interior_Night", "Car_Interior_Lit_Night", "Car_Lcd_Night", "Car_Lcd", "Car_HeadLamp", "Car_TailLamp" })
            {
                Material m;
                if (!s_mats.TryGetValue(key, out m) || m == null) ok = false;
            }
            if (ok && s_texturesDone) return;
            IwEditorUtil.EnsureFolder(MeshDir);
            IwEditorUtil.EnsureFolder(MatDir);
            var tex = BuildAtlas(log);
            s_texturesDone = true;
            s_mats["Car_Body"] = MakeMat("Car_Body", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[2], DestEmission); });
            s_mats["Car_Interior_Baked"] = MakeMat("Car_Interior_Baked", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[2], LedEmissionBaked); });
            s_mats["Car_Interior_Night"] = MakeMat("Car_Interior_Night", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[2], LedEmissionBaked * StationBuilder.Cfg.NightLight); });
            s_mats["Car_Interior_Lit"] = MakeMat("Car_Interior_Lit", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[3], InteriorEmissionLit); });
            s_mats["Car_Interior_Lit_Night"] = MakeMat("Car_Interior_Lit_Night", m => { Opaque(m); Atlas(m, tex); Emission(m, tex[3], InteriorEmissionLit * StationBuilder.Cfg.NightLight); });
            s_mats["Car_Glass"] = MakeMat("Car_Glass", m => { Transparent(m); m.color = GlassTint; m.SetFloat("_Glossiness", 0.95f); m.SetFloat("_Metallic", 0f); });
            s_mats["Car_Glass_Evening"] = MakeMat("Car_Glass_Evening", m => { Transparent(m); m.color = CruiseGlassEvening; m.SetFloat("_Glossiness", 0.97f); m.SetFloat("_Metallic", MirrorEvening); });
            s_mats["Car_Glass_Night"] = MakeMat("Car_Glass_Night", m => { Transparent(m); m.color = CruiseGlassNight; m.SetFloat("_Glossiness", 0.97f); m.SetFloat("_Metallic", MirrorNight); });
            s_mats["Car_Lcd"] = MakeMat("Car_Lcd", m => { Opaque(m); m.color = new Color(0.02f, 0.03f, 0.04f); m.SetFloat("_Glossiness", 0.8f); Emission(m, tex[0], LcdEmission); });
            s_mats["Car_Lcd_Night"] = MakeMat("Car_Lcd_Night", m => { Opaque(m); m.color = new Color(0.02f, 0.03f, 0.04f); m.SetFloat("_Glossiness", 0.8f); Emission(m, tex[0], LcdEmission * StationBuilder.Cfg.NightLight); });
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
            m.enableInstancing = true; RailAssets.Wrote(path, m);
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
            s_rects = null;
            var defs = CellDefs(); int W = AtlasW, H = AtlasH;
            var art = new Texture2D(2, 2, TextureFormat.RGBA32, false); string file = StationBuilder.ArtDir + "/CarArt.png";
            if (!File.Exists(file) || !art.LoadImage(File.ReadAllBytes(file)) || art.width != W || art.height != H) { Warn(log, file + " missing or not " + W + " x " + H + " (Tools/world/station/station_art.py)"); art = new Texture2D(W, H, TextureFormat.RGBA32, false); }
            var alb = art.GetPixels32(); UnityEngine.Object.DestroyImmediate(art);
            var met = new Color[W * H]; var led = new Color[W * H]; var lit = new Color[W * H];
            for (int i = 0; i < met.Length; i++) { met[i] = new Color(0f, 0f, 0f, 0.3f); led[i] = lit[i] = Color.black; }
            foreach (var name in new List<string>(StationBuilder.CarArtRects().Keys))
            {
                var r = ArtRect(name); int x0 = Mathf.RoundToInt(r.xMin * W), y0 = Mathf.RoundToInt(r.yMin * H), w = Mathf.RoundToInt(r.width * W), h = Mathf.RoundToInt(r.height * H);
                Vector3 sf; if (!Surfaces.TryGetValue(name, out sf)) sf = PaperSurface;
                bool cells = name == "cells", wood = name == "wood", floor = name == "floor", light = name == "tube" || name == "dest_led"; const int pad = 4;      // the frame round a picture is made of the same stuff (mip maps)
                for (int y = -pad; y < h + pad; y++) for (int x = -pad; x < w + pad; x++)
                {
                    int px = x0 + x, py = y0 + y; if (px < 0 || py < 0 || px >= W || py >= H) continue; int idx = py * W + px;
                    Color a = alb[idx]; float mt = sf.x, sm = sf.y, k = sf.z, room = RoomGlow; Color e = Color.black;
                    if (cells)
                    {
                        int ci = Mathf.Clamp((h - 1 - y) / CellPx, 0, h / CellPx - 1) * CellCols + Mathf.Clamp(x / CellPx, 0, CellCols - 1);
                        if (ci >= defs.Length) continue;
                        var d = defs[ci]; a = d.c; mt = d.metal; sm = d.smooth; k = d.lit; if (ci == (int)Cell.CeilingWhite) room = CeilingGlow; if (ci == (int)Cell.Led) { e = Color.white; k = 1f; }
                    }
                    else if (wood) { a = WoodColour(Mathf.Max(0, x), Mathf.Max(0, y)); sm = 0.40f; k = WoodLit; }
                    else if (floor) sm *= Mathf.Lerp(0.72f, 1.06f, Mathf.Clamp01(a.grayscale * 1.7f));               // trodden dirt is dull
                    if (!light && !floor && !(cells && e.r > 0f)) k *= room;
                    if (light) e = a;                                                                              // its colour is its light
                    a.a = 1f; alb[idx] = a; met[idx] = new Color(mt, 0f, 0f, sm); led[idx] = e; lit[idx] = new Color(a.r * k, a.g * k, a.b * k, 1f);
                }
            }
            var res = new Texture2D[4];
            res[0] = WriteTexture("Car_Atlas", alb, W, H, true, log);
            res[1] = WriteTexture("Car_AtlasMetal", Half(met, W, H), W / 2, H / 2, false, log);
            res[2] = WriteTexture("Car_AtlasEmitLed", Half(led, W, H), W / 2, H / 2, true, log);
            res[3] = WriteTexture("Car_AtlasEmitLit", Half(lit, W, H), W / 2, H / 2, true, log);
            return res;
        }

        static Color32[] Half(Color[] p, int W, int H)
        {
            var r = new Color32[W / 2 * (H / 2)];
            for (int y = 0; y < H / 2; y++) for (int x = 0; x < W / 2; x++) { int i = 2 * y * W + 2 * x; r[y * (W / 2) + x] = (p[i] + p[i + 1] + p[i + W] + p[i + W + 1]) * 0.25f; }
            return r;
        }

        static Texture2D WriteTexture(string name, Color32[] px, int w, int h, bool srgb, List<string> log)
        {
            string path = MatDir + "/" + name + ".png";
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false);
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
                if (ti.filterMode != FilterMode.Trilinear) { ti.filterMode = FilterMode.Trilinear; dirty = true; }
                if (ti.anisoLevel != 4) { ti.anisoLevel = 4; dirty = true; }
                if (ti.maxTextureSize != AtlasW) { ti.maxTextureSize = AtlasW; dirty = true; }
                if (ti.alphaSource != TextureImporterAlphaSource.FromInput) { ti.alphaSource = TextureImporterAlphaSource.FromInput; dirty = true; }
                var tc = srgb && w == AtlasW ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Compressed;     // letters: BC7
                if (ti.textureCompression != tc) { ti.textureCompression = tc; dirty = true; }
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
