// FtfUiBuilder.cs  -  generates and validates the reusable UI look assets of the FtfLook package (report §8.2 "UI and HUD", §10.6):
//   UI/FontAssets/*.asset   static SDF TMP font assets (serif, VT323, Inter Regular/Medium/Bold) with atlas + material as sub-assets
//   UI/Sprites/*.png        our OWN procedurally drawn sprites (FtfUiSpriteDraw): ring, dot, panel, shadow, 14x14 pixel icon, avatar
//   UI/Materials/FtfBackdropBlur.mat   the texting-window blur material (shader FtfLook/UI/BackdropBlur)
//   UI/Prefabs/FtfOverlayHud, FtfNotification, FtfTitleCard, FtfTextingWindow, FtfMenuCanvas   each with its own canvas (§10.6 step 1/2)
//   UI/Prefabs/FtfLevelMeter   microphone level meter of the audio spec (S§8.5): own Overlay canvas, hidden by default
//     (BuildLevelMeterBatch builds only this prefab, so the other assets are not rewritten)
// Idempotent: existing assets keep their GUID and are overwritten in place.
//   Menu  : Tools/FtfLook/UI/Build UI Assets   Tools/FtfLook/UI/Validate UI Assets
//   Batch : -executeMethod FtfLook.EditorTools.FtfUiBuilder.BuildBatch / ValidateBatch   (FTF-BUILD / FTF-CHECK lines)
// Rule 5: no texts, logo or sprites of the original game; placeholder wording and the palette are our own.
// Rule 8: nothing here references Assets/LookLab.
using System;
using System.Collections.Generic;
using System.IO;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;
using UnityEngine.UI;

namespace FtfLook.EditorTools
{
    public static class FtfUiBuilder
    {
        public const string Root = "Assets/FtfLook/UI";
        public const string FontsDir = Root + "/Fonts", FontAssetsDir = Root + "/FontAssets", SpritesDir = Root + "/Sprites",
                            MaterialsDir = Root + "/Materials", PrefabsDir = Root + "/Prefabs";
        // The package expects to live at Assets/FtfLook (builders write there, prefabs reference there): keep the folder name and place.
        public const string RequiredFolder = "Assets/FtfLook";
        // TextMesh Pro Essential Resources are NOT part of this package: the font assets use TMP_SDF-Mobile and CreateFontAsset needs them.
        public const string TmpSdfShaderPath = "Assets/TextMesh Pro/Shaders/TMP_SDF-Mobile.shader";
        public const string TmpHelp = "TextMesh Pro Essential Resources are missing (" + TmpSdfShaderPath + "). Import them first: Window > TextMeshPro > Import TMP Essential Resources.";
        public const string BlurShaderName = "FtfLook/UI/BackdropBlur";
        public const string BlurShaderPath = "Assets/FtfLook/Runtime/UI/Shaders/FtfBackdropBlur.shader";
        public const string BlurMaterialPath = MaterialsDir + "/FtfBackdropBlur.mat";

        // ---- fonts (DECISIONS U2 + U3; CREDITS) -------------------------------------------------------------------------------
        public sealed class FontSpec
        {
            public string key, ttf, asset; public int sampling, padding, atlas; public string extra;
            public FontSpec(string key, string ttf, int sampling, int padding, int atlas, string extra = Latin)
            { this.key = key; this.ttf = FontsDir + "/" + ttf; this.asset = FontAssetsDir + "/" + key + " SDF.asset"; this.sampling = sampling; this.padding = padding; this.atlas = atlas; this.extra = extra; }
        }
        // ASCII is always added; `extra` = accented Latin letters + typographic punctuation we may use in placeholder copy.
        const string Latin = "éèêëàâäôöùûüçñíóúáÉ–—‘’“”•…";
        const string MonoLatin = "éèêëàâäôöùûüçñíóúáÉ·…";                       // "Café" on a card is one font, not two (DECISIONS FR-377)
        public static readonly FontSpec Serif      = new FontSpec("LibreBaskerville-Regular", "LibreBaskerville/LibreBaskerville-VF.ttf", 64, 8, 1024);   // subtitle serif (U3)
        public static readonly FontSpec Mono       = new FontSpec("VT323-Regular", "VT323/VT323-Regular.ttf", 96, 8, 1024, MonoLatin);                       // title cards
        public static readonly FontSpec InterRegular = new FontSpec("Inter-Regular", "Inter/Inter-Regular.ttf", 64, 8, 1024);
        public static readonly FontSpec InterMedium  = new FontSpec("Inter-Medium", "Inter/Inter-Medium.ttf", 64, 8, 1024);
        public static readonly FontSpec InterBold    = new FontSpec("Inter-Bold", "Inter/Inter-Bold.ttf", 64, 8, 1024);
        public static readonly FontSpec[] AllFonts = { Serif, Mono, InterRegular, InterMedium, InterBold };

        // ---- sprites -------------------------------------------------------------------------------------------------------------
        public const string RingPath = SpritesDir + "/FtfCrosshairRing.png", DotPath = SpritesDir + "/FtfCrosshairDot.png",
                            PanelPath = SpritesDir + "/FtfPanel9.png", ShadowPath = SpritesDir + "/FtfShadow9.png",
                            IconPath = SpritesDir + "/FtfMessageIcon14.png", AvatarPath = SpritesDir + "/FtfAvatar.png";

        // ---- prefabs -------------------------------------------------------------------------------------------------------------
        public const string HudPath = PrefabsDir + "/FtfOverlayHud.prefab", NotificationPath = PrefabsDir + "/FtfNotification.prefab",
                            TitleCardPath = PrefabsDir + "/FtfTitleCard.prefab", TextingPath = PrefabsDir + "/FtfTextingWindow.prefab",
                            MenuPath = PrefabsDir + "/FtfMenuCanvas.prefab", LevelMeterPath = PrefabsDir + "/FtfLevelMeter.prefab";
        public static readonly string[] AllPrefabs = { HudPath, NotificationPath, TitleCardPath, TextingPath, MenuPath, LevelMeterPath };

        // ================================================================== build ==================================================================

        [MenuItem("Tools/FtfLook/UI/Build UI Assets")]
        public static void Build()
        {
            if (AssetDatabase.LoadAssetAtPath<Shader>(TmpSdfShaderPath) == null) throw new Exception(TmpHelp);
            if (!AssetDatabase.IsValidFolder(RequiredFolder)) throw new Exception("FtfLook must stay at '" + RequiredFolder + "' (the builders write there). Move it back or adapt the Root constants.");
            EnsureFolder(FontAssetsDir); EnsureFolder(SpritesDir); EnsureFolder(MaterialsDir); EnsureFolder(PrefabsDir);
            AssetDatabase.Refresh();
            foreach (var f in AllFonts) BuildFontAsset(f);
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            BuildSprites();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            BuildBlurMaterial();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            BuildHud(); BuildNotification(); BuildTitleCard(); BuildTexting(); BuildMenu(); BuildLevelMeter();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            Debug.Log("FTF-BUILD ui assets written under " + Root);
        }

        public static void BuildBatch()
        {
            int code = 1;
            try
            {
                Build();
                var fails = Validate();
                foreach (var f in fails) Debug.LogError("FTF-BUILD validation failed: " + f);
                Debug.Log("FTF-BUILD ui result " + (fails.Count == 0 ? "PASS" : "FAIL"));
                code = fails.Count == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        /// <summary>Builds only FtfLevelMeter.prefab (audio spec S§8.5) and validates all UI assets; the fonts, sprites and the other prefabs are left as they are.</summary>
        public static void BuildLevelMeterBatch()
        {
            int code = 1;
            try
            {
                EnsureFolder(PrefabsDir);
                BuildLevelMeter();
                AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
                var fails = Validate();
                foreach (var f in fails) Debug.LogError("FTF-BUILD validation failed: " + f);
                Debug.Log("FTF-BUILD level meter result " + (fails.Count == 0 ? "PASS" : "FAIL"));
                code = fails.Count == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ---- fonts -----------------------------------------------------------------------------------------------------------------

        static uint[] Charset(string extra)
        {
            var l = new List<uint>();
            for (uint c = 32; c <= 126; c++) l.Add(c);
            foreach (char ch in extra) l.Add(ch);
            return l.ToArray();
        }

        static TMP_FontAsset BuildFontAsset(FontSpec spec)
        {
            var font = AssetDatabase.LoadAssetAtPath<Font>(spec.ttf);
            if (font == null) throw new Exception("font file missing or not imported: " + spec.ttf);
            var imp = AssetImporter.GetAtPath(spec.ttf) as TrueTypeFontImporter;
            if (imp != null && !imp.includeFontData) { imp.includeFontData = true; imp.SaveAndReimport(); font = AssetDatabase.LoadAssetAtPath<Font>(spec.ttf); }

            var existing = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(spec.asset);
            if (existing != null && IsGoodFontAsset(existing, spec)) { Debug.Log("FTF-BUILD font asset kept " + spec.asset); AddMissing(existing, spec); return existing; }
            if (existing != null) AssetDatabase.DeleteAsset(spec.asset);

            // Dynamic asset -> populate the character set once -> freeze as Static (no source font needed at run time, safe for builds).
            var fa = TMP_FontAsset.CreateFontAsset(font, spec.sampling, spec.padding, GlyphRenderMode.SDFAA, spec.atlas, spec.atlas, AtlasPopulationMode.Dynamic, false);
            if (fa == null) throw new Exception("TMP_FontAsset.CreateFontAsset returned null for " + spec.ttf);
            uint[] missing;
            fa.TryAddCharacters(Charset(spec.extra), out missing, true);      // true: also import kerning (serif subtitle quality)
            fa.atlasPopulationMode = AtlasPopulationMode.Static;
            fa.name = spec.key + " SDF";
            AssetDatabase.CreateAsset(fa, spec.asset);
            var atlas = fa.atlasTextures[0]; atlas.name = spec.key + " Atlas";
            fa.material.name = spec.key + " Material";
            AssetDatabase.AddObjectToAsset(atlas, fa);
            AssetDatabase.AddObjectToAsset(fa.material, fa);
            EditorUtility.SetDirty(fa);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD font asset " + spec.asset + " glyphs=" + fa.characterTable.Count + " missing=" + (missing == null ? 0 : missing.Length));
            return fa;
        }

        /// <summary>Characters of the spec that a kept font asset does not have yet are drawn into the free room of its atlas: the asset keeps its
        /// id and every glyph it had, so nothing that uses it changes. Returns how many were added.</summary>
        static int AddMissing(TMP_FontAsset fa, FontSpec spec)
        {
            var want = new List<uint>();
            foreach (uint c in Charset(spec.extra)) if (!fa.characterLookupTable.ContainsKey(c)) want.Add(c);
            if (want.Count == 0) return 0;
            int had = fa.characterTable.Count; uint[] missing;
            fa.atlasPopulationMode = AtlasPopulationMode.Dynamic;                       // takes the source font from the asset's own reference
            fa.TryAddCharacters(want.ToArray(), out missing, true);
            fa.atlasPopulationMode = AtlasPopulationMode.Static;
            foreach (var t in fa.atlasTextures) if (t != null) EditorUtility.SetDirty(t);
            EditorUtility.SetDirty(fa);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD font asset " + spec.asset + " added " + (fa.characterTable.Count - had) + " of " + want.Count + " characters");
            return fa.characterTable.Count - had;
        }

        /// <summary>Only the step above, for all five font assets (batch).</summary>
        public static void AddMissingCharacters()
        {
            foreach (var f in AllFonts)
            {
                var fa = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(f.asset);
                if (fa != null && IsGoodFontAsset(fa, f)) AddMissing(fa, f);
            }
        }

        static bool IsGoodFontAsset(TMP_FontAsset fa, FontSpec spec)
        {
            return fa.atlasPopulationMode == AtlasPopulationMode.Static && fa.characterTable.Count >= 90
                && fa.atlasTextures != null && fa.atlasTextures.Length > 0 && fa.atlasTextures[0] != null && fa.material != null
                && fa.HasCharacter('A') && fa.HasCharacter('g');
        }

        // ---- sprites ---------------------------------------------------------------------------------------------------------------

        static string FullPath(string assetPath) { return Path.GetFullPath(Path.Combine(Application.dataPath, "..", assetPath)); }

        static bool WritePng(string assetPath, FtfUiSpriteDraw.Image im)
        {
            var tex = new Texture2D(im.w, im.h, TextureFormat.RGBA32, false);
            var px = new Color32[im.w * im.h];
            for (int i = 0; i < px.Length; i++) px[i] = new Color32(im.rgba[i * 4], im.rgba[i * 4 + 1], im.rgba[i * 4 + 2], im.rgba[i * 4 + 3]);
            tex.SetPixels32(px); tex.Apply(false);
            byte[] png = tex.EncodeToPNG();
            UnityEngine.Object.DestroyImmediate(tex);
            string full = FullPath(assetPath);
            if (File.Exists(full)) { var old = File.ReadAllBytes(full); if (Same(old, png)) return false; }
            File.WriteAllBytes(full, png);
            return true;
        }

        static bool Same(byte[] a, byte[] b)
        {
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }

        static void Sprite(string path, FtfUiSpriteDraw.Image im, FilterMode filter, bool mips, Vector4 border)
        {
            bool wrote = WritePng(path, im);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var t = (TextureImporter)AssetImporter.GetAtPath(path);
            t.textureType = TextureImporterType.Sprite;
            t.spriteImportMode = SpriteImportMode.Single;
            t.spritePixelsPerUnit = 100f;
            t.spriteBorder = border;
            t.mipmapEnabled = mips;
            t.filterMode = filter;
            t.wrapMode = TextureWrapMode.Clamp;
            t.alphaIsTransparency = true;
            t.sRGBTexture = true;
            t.isReadable = false;
            t.npotScale = TextureImporterNPOTScale.None;
            t.textureCompression = TextureImporterCompression.Uncompressed;
            t.maxTextureSize = 256;
            var s = new TextureImporterSettings();
            t.ReadTextureSettings(s);
            s.spriteMeshType = SpriteMeshType.FullRect;
            t.SetTextureSettings(s);
            t.SaveAndReimport();
            Debug.Log("FTF-BUILD sprite " + path + (wrote ? " written" : " unchanged") + " " + filter);
        }

        static void BuildSprites()
        {
            Sprite(RingPath, FtfUiSpriteDraw.Ring(128, 0.075f), FilterMode.Bilinear, true, Vector4.zero);
            Sprite(DotPath, FtfUiSpriteDraw.Dot(32), FilterMode.Bilinear, true, Vector4.zero);
            Sprite(PanelPath, FtfUiSpriteDraw.RoundedRect(64, 14f), FilterMode.Bilinear, false, new Vector4(16, 16, 16, 16));
            Sprite(ShadowPath, FtfUiSpriteDraw.SoftShadow(128, 40f, 12f, 14f), FilterMode.Bilinear, false, new Vector4(56, 56, 56, 56));
            var a = FtfUiStyle.Accent;
            Sprite(IconPath, FtfUiSpriteDraw.MessageIcon(a.r, a.g, a.b), FilterMode.Point, false, Vector4.zero);     // §8.2: the one pixelated element
            Sprite(AvatarPath, FtfUiSpriteDraw.Avatar(64), FilterMode.Bilinear, true, Vector4.zero);
        }

        static void BuildBlurMaterial()
        {
            var sh = Shader.Find(BlurShaderName);
            if (sh == null) throw new Exception("shader not found: " + BlurShaderName + " (" + BlurShaderPath + ")");
            var m = AssetDatabase.LoadAssetAtPath<Material>(BlurMaterialPath);
            bool create = m == null;
            if (create) m = new Material(sh);
            m.shader = sh;
            m.SetFloat("_Tint", FtfUiStyle.BackdropTint);          // §5 / §8.2: tint 0.557
            m.SetFloat("_BlurRadius", 10f);
            m.SetColor("_TintColor", Color.white);
            if (create) AssetDatabase.CreateAsset(m, BlurMaterialPath); else EditorUtility.SetDirty(m);
            Debug.Log("FTF-BUILD material " + BlurMaterialPath);
        }

        // ---- UI construction helpers ----------------------------------------------------------------------------------------------

        static TMP_FontAsset F(FontSpec s) { return AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(s.asset); }
        static Sprite Spr(string path) { return AssetDatabase.LoadAssetAtPath<Sprite>(path); }

        static RectTransform Rect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        static void Stretch(RectTransform r, float l = 0, float b = 0, float rt = 0, float t = 0)
        {
            r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = new Vector2(l, b); r.offsetMax = new Vector2(-rt, -t);
        }

        static void Anchor(RectTransform r, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            r.anchorMin = r.anchorMax = anchor; r.pivot = pivot; r.anchoredPosition = pos; r.sizeDelta = size;
        }

        static Image Img(RectTransform r, Sprite sprite, Color color, bool sliced = false, float ppuMul = 1f)
        {
            var i = r.gameObject.AddComponent<Image>();
            i.sprite = sprite; i.color = color; i.raycastTarget = false;
            if (sliced && sprite != null) { i.type = Image.Type.Sliced; i.pixelsPerUnitMultiplier = ppuMul; }
            return i;
        }

        static TextMeshProUGUI Txt(RectTransform r, string text, FontSpec font, float size, Color color, TextAlignmentOptions align, bool wrap = false)
        {
            var t = r.gameObject.AddComponent<TextMeshProUGUI>();
            t.font = F(font);
            t.fontSharedMaterial = t.font.material;          // the font's own material (no outline/underlay features)
            t.fontSize = size; t.enableAutoSizing = false;
            t.color = color; t.alignment = align;
            t.textWrappingMode = wrap ? TextWrappingModes.Normal : TextWrappingModes.NoWrap;
            t.overflowMode = TextOverflowModes.Overflow;
            t.raycastTarget = false; t.richText = false;
            t.text = text;
            return t;
        }

        static Canvas MakeCanvas(GameObject root, RenderMode mode, Vector2 reference, CanvasScaler.ScreenMatchMode match, float matchValue, int sortingOrder)
        {
            var c = root.AddComponent<Canvas>();
            c.renderMode = mode; c.sortingOrder = sortingOrder; c.pixelPerfect = false;
            var s = root.AddComponent<CanvasScaler>();
            s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            s.referenceResolution = reference;
            s.screenMatchMode = match;
            s.matchWidthOrHeight = matchValue;
            return c;
        }

        static GameObject NewRoot(string name) { return new GameObject(name, typeof(RectTransform)); }

        static void SavePrefab(GameObject root, string path)
        {
            PrefabUtility.SaveAsPrefabAsset(root, path);
            UnityEngine.Object.DestroyImmediate(root);
            Debug.Log("FTF-BUILD prefab written " + path);
        }

        // ---- FtfOverlayHud (§8.2 canvas setup, crosshair, subtitles; §10.6 steps 1, 3) -------------------------------------------------

        static void BuildHud()
        {
            var root = NewRoot("FtfOverlayHud");
            MakeCanvas(root, RenderMode.ScreenSpaceOverlay, FtfUiStyle.HudReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.HudMatch, 10);

            // crosshair: ring about 24 px at 1920 wide = 10 units; grey dot 7 px
            var ch = Rect("Crosshair", root.transform);
            Anchor(ch, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(FtfUiStyle.CrosshairRingSize, FtfUiStyle.CrosshairRingSize));
            var ring = Rect("Ring", ch); Stretch(ring); var ringImg = Img(ring, Spr(RingPath), FtfUiStyle.CrosshairRingColor);
            var dot = Rect("Dot", ch);
            Anchor(dot, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(FtfUiStyle.CrosshairDotSize, FtfUiStyle.CrosshairDotSize));
            var dotImg = Img(dot, Spr(DotPath), FtfUiStyle.CrosshairDotColor); dotImg.enabled = false;
            var xh = ch.gameObject.AddComponent<FtfCrosshair>(); xh.ring = ringImg; xh.dot = dotImg;

            // interaction prompt: static style sample (Inter Bold, white, lower centre)
            var pr = Rect("InteractionPrompt", root.transform);
            Anchor(pr, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0, -52), new Vector2(300, 26));
            Txt(pr, "[E]  Open", InterBold, 16f, FtfUiStyle.PromptColor, TextAlignmentOptions.Center);

            // subtitle: serif, #F4E352, no outline/shadow/box, bottom centre, instant on/off
            var sub = Rect("Subtitle", root.transform);
            sub.anchorMin = new Vector2(0, 0); sub.anchorMax = new Vector2(1, 0); sub.pivot = new Vector2(0.5f, 0);
            sub.anchoredPosition = new Vector2(0, 26); sub.sizeDelta = new Vector2(-80, 56);
            var st = Txt(sub, "", Serif, FtfUiStyle.SubtitleSize, (Color)FtfUiStyle.SubtitleColor, TextAlignmentOptions.Bottom, true);
            var fs = sub.gameObject.AddComponent<FtfSubtitle>(); fs.text = st;
            SavePrefab(root, HudPath);
        }


        // ---- FtfNotification (§8.2: white rounded banner alpha 0.77, blurred shadow, 14 x 14 point icon; 1024 x 768 Expand) -------------------------

        static void BuildNotification()
        {
            var root = NewRoot("FtfNotification");
            MakeCanvas(root, RenderMode.ScreenSpaceOverlay, FtfUiStyle.NotificationReference, CanvasScaler.ScreenMatchMode.Expand, 0f, 20);

            var banner = Rect("Banner", root.transform);
            Anchor(banner, new Vector2(1, 1), new Vector2(1, 1), new Vector2(-16, -16), new Vector2(340, 92));

            var shadow = Rect("Shadow", banner);           // blurred shadow: 9-slice, 40 units wider on every side, nudged down
            shadow.anchorMin = Vector2.zero; shadow.anchorMax = Vector2.one;
            shadow.offsetMin = new Vector2(-40, -48); shadow.offsetMax = new Vector2(40, 32);
            Img(shadow, Spr(ShadowPath), new Color(0, 0, 0, 0.38f), true);

            var panel = Rect("Panel", banner); Stretch(panel);
            Img(panel, Spr(PanelPath), new Color(1, 1, 1, FtfUiStyle.NotificationAlpha), true);

            var icon = Rect("Icon", banner);               // 14 x 14 art shown at exactly 2x
            Anchor(icon, new Vector2(0, 1), new Vector2(0, 1), new Vector2(16, -14), new Vector2(28, 28));
            Img(icon, Spr(IconPath), Color.white);

            var label = Rect("Label", banner);
            Anchor(label, new Vector2(0, 1), new Vector2(0, 1), new Vector2(52, -20), new Vector2(160, 16));
            Txt(label, "LOOK LAB", InterMedium, 9f, FtfUiStyle.InkSoft, TextAlignmentOptions.Left);
            var time = Rect("Time", banner);
            Anchor(time, new Vector2(1, 1), new Vector2(1, 1), new Vector2(-16, -20), new Vector2(80, 16));
            Txt(time, "now", InterRegular, 9f, FtfUiStyle.InkSoft, TextAlignmentOptions.Right);

            var title = Rect("Title", banner);
            Anchor(title, new Vector2(0, 1), new Vector2(0, 1), new Vector2(16, -48), new Vector2(308, 20));
            var tt = Txt(title, "Contact name", InterBold, 15f, FtfUiStyle.InkDark, TextAlignmentOptions.Left);
            var body = Rect("Body", banner);
            Anchor(body, new Vector2(0, 1), new Vector2(0, 1), new Vector2(16, -68), new Vector2(308, 18));
            var bt = Txt(body, "Placeholder message text", InterRegular, 12f, FtfUiStyle.InkSoft, TextAlignmentOptions.Left);

            var nb = root.AddComponent<FtfNotificationBanner>();
            nb.banner = banner; nb.titleText = tt; nb.bodyText = bt;
            nb.slideIn = FtfUiStyle.NotificationSlideIn; nb.hold = FtfUiStyle.NotificationHold; nb.slideOut = FtfUiStyle.NotificationSlideOut;
            nb.restPosition = banner.anchoredPosition; nb.captureRest = false;
            SavePrefab(root, NotificationPath);
        }

        // ---- FtfTitleCard (§8.2: size 69.5 / 0.05 s per char; time caption 23.4 / 0.2 s per char; white on black) --------------------------------

        static void BuildTitleCard()
        {
            var root = NewRoot("FtfTitleCard");
            MakeCanvas(root, RenderMode.ScreenSpaceOverlay, FtfUiStyle.HudReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.HudMatch, 100);

            var content = Rect("Content", root.transform); Stretch(content);
            var bg = Rect("Black", content); Stretch(bg);
            Img(bg, null, Color.black);

            var title = Rect("Title", content); Stretch(title, 30, 30, 30, 30);
            var tt = Txt(title, "", Mono, FtfUiStyle.TitleCardSize, Color.white, TextAlignmentOptions.Center, true);
            tt.characterSpacing = FtfUiStyle.TitleCharacterSpacing;
            var tw = title.gameObject.AddComponent<FtfTypewriterText>(); tw.text = tt; tw.secondsPerChar = FtfUiStyle.TitleSecondsPerChar;

            var cap = Rect("TimeCaption", content); Stretch(cap, 30, 30, 30, 30);
            var ct = Txt(cap, "", Mono, FtfUiStyle.TimeCaptionSize, Color.white, TextAlignmentOptions.Center, true);
            ct.characterSpacing = FtfUiStyle.TitleCharacterSpacing;
            var cw = cap.gameObject.AddComponent<FtfTypewriterText>(); cw.text = ct; cw.secondsPerChar = FtfUiStyle.TimeCaptionSecondsPerChar;

            var card = root.AddComponent<FtfTitleCard>(); card.content = content.gameObject; card.title = tw; card.caption = cw;
            content.gameObject.SetActive(false);
            SavePrefab(root, TitleCardPath);
        }

        // ---- FtfTextingWindow: OUR OWN static mock (§8.2 idea only: floating message window + bubbles over a blurred, darkened picture) ------------

        struct Msg { public string text; public bool sent; public Msg(string t, bool s) { text = t; sent = s; } }

        static void BuildTexting()
        {
            var root = NewRoot("FtfTextingWindow");
            MakeCanvas(root, RenderMode.ScreenSpaceOverlay, FtfUiStyle.PhoneReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.PhoneMatch, 30);

            var win = Rect("Window", root.transform);
            Anchor(win, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(380, 470));

            var shadow = Rect("Shadow", win);
            shadow.anchorMin = Vector2.zero; shadow.anchorMax = Vector2.one;
            shadow.offsetMin = new Vector2(-40, -52); shadow.offsetMax = new Vector2(40, 28);
            Img(shadow, Spr(ShadowPath), new Color(0, 0, 0, 0.45f), true);

            // frosted glass: the FtfBackdropBlur shader blurs and darkens (x0.557) the picture behind; the panel sprite gives the rounded shape
            var glass = Rect("Glass", win); Stretch(glass);
            var gi = Img(glass, Spr(PanelPath), Color.white, true, 0.7f);
            gi.material = AssetDatabase.LoadAssetAtPath<Material>(BlurMaterialPath);
            var sheen = Rect("Sheen", win); Stretch(sheen);
            Img(sheen, Spr(PanelPath), new Color(0.96f, 0.93f, 0.86f, 0.10f), true, 0.7f);

            // title bar: avatar + contact name (placeholder), NO window-button dots
            var bar = Rect("TitleBar", win);
            bar.anchorMin = new Vector2(0, 1); bar.anchorMax = new Vector2(1, 1); bar.pivot = new Vector2(0.5f, 1);
            bar.anchoredPosition = new Vector2(0, -8); bar.sizeDelta = new Vector2(-16, 46);
            Img(bar, Spr(PanelPath), new Color(0, 0, 0, 0.28f), true, 0.8f);
            var av = Rect("Avatar", bar); Anchor(av, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(12, 0), new Vector2(30, 30));
            Img(av, Spr(AvatarPath), FtfUiStyle.Accent);
            var nm = Rect("ContactName", bar); Anchor(nm, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(52, 0), new Vector2(260, 22));
            Txt(nm, "Contact name", InterBold, 14f, FtfUiStyle.AccentText, TextAlignmentOptions.Left);

            // chat column: absolute positions, sizes measured from the real text
            var col = Rect("Chat", win);
            col.pivot = new Vector2(0.5f, 1f);          // BEFORE Stretch: setting the pivot afterwards rewrites the offsets (first bubble ended up over the title bar, DECISIONS LL12)
            Stretch(col, 14, 62, 14, 62);
            var stamp = Rect("Stamp", col); Anchor(stamp, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -4), new Vector2(200, 14));
            Txt(stamp, "Today", InterMedium, 10f, new Color(1, 1, 1, 0.55f), TextAlignmentOptions.Center);
            var msgs = new[]
            {
                new Msg("Are you free later today?", false),
                new Msg("Yes, after five. Where should we meet?", true),
                new Msg("The café by the station works for me.", false),
                new Msg("Perfect. I will bring the notebook.", true),
                new Msg("Great, see you there.", false),
            };
            float y = -28f; const float maxText = 220f, padX = 12f, padY = 7f, gap = 8f;
            int n = 0;
            foreach (var m in msgs)
            {
                var b = Rect("Bubble" + (++n) + (m.sent ? "_Sent" : "_Received"), col);
                var tr = Rect("Text", b);
                var t = Txt(tr, m.text, InterRegular, 13f, m.sent ? FtfUiStyle.AccentText : FtfUiStyle.NeutralText, TextAlignmentOptions.Left, true);
                Vector2 pv = t.GetPreferredValues(m.text, maxText, 0f);
                if (pv.x < 1f || pv.y < 1f) pv = new Vector2(Mathf.Min(maxText, m.text.Length * 7f), 16f * Mathf.Ceil(m.text.Length * 7f / maxText));
                float w = Mathf.Ceil(Mathf.Min(pv.x, maxText)) + 2f * padX, h = Mathf.Max(30f, Mathf.Ceil(pv.y) + 2f * padY);
                Vector2 a = m.sent ? new Vector2(1, 1) : new Vector2(0, 1);
                Anchor(b, a, a, new Vector2(0, y), new Vector2(w, h));
                Img(b, Spr(PanelPath), m.sent ? FtfUiStyle.Accent : FtfUiStyle.Neutral, true);
                Stretch(tr, padX, padY, padX, padY);
                y -= h + gap;
            }

            // decorative input row (no input field component)
            var inp = Rect("InputBar", win);
            inp.anchorMin = new Vector2(0, 0); inp.anchorMax = new Vector2(1, 0); inp.pivot = new Vector2(0.5f, 0);
            inp.anchoredPosition = new Vector2(0, 12); inp.sizeDelta = new Vector2(-24, 36);
            Img(inp, Spr(PanelPath), new Color(1, 1, 1, 0.14f), true, 1.1f);
            var ph = Rect("Placeholder", inp); Stretch(ph, 14, 0, 44, 0);
            Txt(ph, "Message", InterRegular, 13f, new Color(1, 1, 1, 0.55f), TextAlignmentOptions.Left);
            var send = Rect("SendDot", inp); Anchor(send, new Vector2(1, 0.5f), new Vector2(1, 0.5f), new Vector2(-7, 0), new Vector2(22, 22));
            Img(send, Spr(DotPath), FtfUiStyle.Accent);
            SavePrefab(root, TextingPath);
        }

        // ---- FtfMenuCanvas: Screen Space - CAMERA (smeared with the picture, §8.2, §10.6 step 2) -----------------------------------------------------

        static void BuildMenu()
        {
            var root = NewRoot("FtfMenuCanvas");
            MakeCanvas(root, RenderMode.ScreenSpaceCamera, FtfUiStyle.HudReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.HudMatch, 0);
            root.AddComponent<FtfMenuCanvasBinder>();           // Render Camera + plane distance (near + 0.04) are set at run time

            var title = Rect("Title", root.transform);
            Anchor(title, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(60, 70), new Vector2(420, 70));
            // §8.2: the menu title is a saturated colour (pink logo in the game), so the right-only bleed trails red behind it (fig 5);
            // our own wording and our own red (DECISIONS U9).
            var tt = Txt(title, "LOOK LAB", InterBold, 54f, new Color(0.86f, 0.27f, 0.36f, 1f), TextAlignmentOptions.Left);
            tt.characterSpacing = 8f;
            var sub = Rect("Subtitle", root.transform);
            Anchor(sub, new Vector2(0, 0.5f), new Vector2(0, 0.5f), new Vector2(62, 22), new Vector2(420, 26));
            Txt(sub, "Visual test build", InterMedium, 16f, new Color(0.80f, 0.78f, 0.72f, 1f), TextAlignmentOptions.Left);

            string[] items = { "Play", "Options", "Credits", "Quit" };
            for (int i = 0; i < items.Length; i++)
            {
                var e = Rect("Entry_" + items[i], root.transform);
                Anchor(e, new Vector2(1, 0.5f), new Vector2(1, 0.5f), new Vector2(-170, 66 - i * 40), new Vector2(240, 32));
                Txt(e, items[i], InterBold, 22f, Color.white, TextAlignmentOptions.Right);
            }
            SavePrefab(root, MenuPath);
        }

        // ---- FtfLevelMeter (audio spec S§8.5: Overlay, vertical 8 x 140 px at 1080p at the right edge, fill white 0.77, track black 0.35, 2 px tick at 0.714, hidden) ----

        static void BuildLevelMeter()
        {
            var root = NewRoot("FtfLevelMeter");
            var canvas = MakeCanvas(root, RenderMode.ScreenSpaceOverlay, FtfUiStyle.MeterReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.MeterMatch, 30);
            var track = Rect("Track", root.transform);
            Anchor(track, new Vector2(1, 0.5f), new Vector2(1, 0.5f), new Vector2(-FtfUiStyle.MeterRightMargin, 0), new Vector2(FtfUiStyle.MeterWidth, FtfUiStyle.MeterHeight));
            Img(track, null, new Color(0, 0, 0, FtfUiStyle.MeterTrackAlpha));
            var fill = Rect("Fill", track);                                   // bottom-anchored; FtfLevelMeter moves its top anchor to the level
            fill.anchorMin = new Vector2(0, 0); fill.anchorMax = new Vector2(1, 0); fill.pivot = new Vector2(0.5f, 0); fill.offsetMin = Vector2.zero; fill.offsetMax = Vector2.zero;
            Img(fill, null, new Color(1, 1, 1, FtfUiStyle.MeterFillAlpha));
            var tick = Rect("Tick", track);                                   // the -10 dBFS trigger level
            tick.anchorMin = tick.anchorMax = new Vector2(0.5f, FtfUiStyle.MeterTickLevel); tick.pivot = new Vector2(0.5f, 0.5f);
            tick.anchoredPosition = Vector2.zero; tick.sizeDelta = new Vector2(FtfUiStyle.MeterTickWidth, FtfUiStyle.MeterTickHeight);
            Img(tick, null, Color.white);
            var lm = root.AddComponent<FtfLevelMeter>(); lm.canvas = canvas; lm.fill = fill;
            canvas.enabled = false;                                           // hidden by default (Ep 1 never shows its meter, M§1)
            SavePrefab(root, LevelMeterPath);
        }

        static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            if (!AssetDatabase.IsValidFolder(parent)) EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        // ================================================================== validate ==================================================================

        public sealed class Check { public string Name; public bool Pass; public string Actual; }

        [MenuItem("Tools/FtfLook/UI/Validate UI Assets")]
        public static void ValidateMenu()
        {
            var fails = Validate();
            if (fails.Count == 0) Debug.Log("FTF-VALIDATE ui assets: all checks pass.");
            else Debug.LogError("FTF-VALIDATE ui assets: " + fails.Count + " failure(s):\n" + string.Join("\n", fails));
        }

        public static void ValidateBatch()
        {
            int code = 1;
            try
            {
                bool all = true;
                foreach (var r in RunChecks())
                {
                    Debug.Log("FTF-CHECK " + r.Name + ": " + (r.Pass ? "PASS " : "FAIL ") + r.Actual);
                    all &= r.Pass;
                }
                Debug.Log("FTF-RESULT " + (all ? "PASS" : "FAIL"));
                code = all ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static List<string> Validate()
        {
            var fails = new List<string>();
            foreach (var r in RunChecks()) if (!r.Pass) fails.Add(r.Name + ": " + r.Actual);
            return fails;
        }

        static List<Check> list;
        static void Add(string name, bool pass, string actual) { list.Add(new Check { Name = name, Pass = pass, Actual = actual }); }
        static bool Near(float a, float b, float tol) { return Mathf.Abs(a - b) <= tol; }

        public static List<Check> RunChecks()
        {
            list = new List<Check>();
            bool tmp = AssetDatabase.LoadAssetAtPath<Shader>(TmpSdfShaderPath) != null;
            Add("TMP Essential Resources (TMP_SDF-Mobile shader)", tmp, tmp ? "present" : TmpHelp);
            bool folder = AssetDatabase.IsValidFolder(RequiredFolder);
            Add("Package folder=" + RequiredFolder, folder, folder ? "ok" : "FtfLook must stay at '" + RequiredFolder + "' (builders and validators use this path)");
            CheckFonts(); CheckSprites(); CheckShader();
            foreach (var p in AllPrefabs) if (AssetDatabase.LoadAssetAtPath<GameObject>(p) == null) Add("prefab " + Path.GetFileName(p), false, "missing");
            CheckHud(); CheckNotification(); CheckTitleCard(); CheckTexting(); CheckMenu(); CheckLevelMeter();
            CheckAllText();
            return list;
        }

        static void CheckFonts()
        {
            foreach (var f in AllFonts)
            {
                var fa = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(f.asset);
                if (fa == null) { Add("font " + f.key, false, "font asset missing " + f.asset); continue; }
                bool subs = fa.atlasTextures != null && fa.atlasTextures.Length > 0 && fa.atlasTextures[0] != null
                            && AssetDatabase.IsSubAsset(fa.atlasTextures[0]) && fa.material != null && AssetDatabase.IsSubAsset(fa.material);
                Add("font " + f.key + " static SDF", fa.atlasPopulationMode == AtlasPopulationMode.Static && fa.atlasRenderMode == GlyphRenderMode.SDFAA && subs,
                    fa.atlasPopulationMode + " " + fa.atlasRenderMode + " atlas+material sub-assets=" + subs + " glyphs=" + fa.characterTable.Count);
                Add("font " + f.key + " has ASCII", fa.characterTable.Count >= 95 && fa.HasCharacters("The quick brown fox jumps over the lazy dog 0123456789 [E] !?.,:;'\"()-"),
                    "glyphs=" + fa.characterTable.Count);
            }
        }

        static void CheckSprites()
        {
            string[] all = { RingPath, DotPath, PanelPath, ShadowPath, IconPath, AvatarPath };
            foreach (var p in all)
            {
                var imp = AssetImporter.GetAtPath(p) as TextureImporter;
                if (imp == null) { Add("sprite " + Path.GetFileName(p), false, "missing"); continue; }
                bool isIcon = p == IconPath;
                FilterMode want = isIcon ? FilterMode.Point : FilterMode.Bilinear;
                Add("sprite " + Path.GetFileName(p) + " filter " + want, imp.filterMode == want && imp.textureType == TextureImporterType.Sprite, imp.filterMode + " " + imp.textureType);
            }
            var icon = AssetDatabase.LoadAssetAtPath<Texture2D>(IconPath);
            Add("icon is 14 x 14 (§8.2)", icon != null && icon.width == 14 && icon.height == 14, icon == null ? "null" : icon.width + "x" + icon.height);
            var panel = AssetImporter.GetAtPath(PanelPath) as TextureImporter;
            var shadow = AssetImporter.GetAtPath(ShadowPath) as TextureImporter;
            Add("panel and shadow are 9-slice", panel != null && shadow != null && panel.spriteBorder.x > 0 && shadow.spriteBorder.x > 0, "borders " + (panel != null ? panel.spriteBorder.ToString() : "?") + " " + (shadow != null ? shadow.spriteBorder.ToString() : "?"));
        }

        static void CheckShader()
        {
            var sh = Shader.Find(BlurShaderName);
            Add("shader " + BlurShaderName, sh != null && sh.isSupported && !ShaderUtil.ShaderHasError(sh), sh == null ? "not found" : "supported=" + sh.isSupported + " error=" + ShaderUtil.ShaderHasError(sh));
            var m = AssetDatabase.LoadAssetAtPath<Material>(BlurMaterialPath);
            Add("blur material tint 0.557 (§5/§8.2)", m != null && m.shader == sh && Near(m.GetFloat("_Tint"), 0.557f, 1e-4f), m == null ? "missing" : "_Tint=" + m.GetFloat("_Tint"));
        }

        static GameObject Load(string path) { return AssetDatabase.LoadAssetAtPath<GameObject>(path); }

        static void CheckCanvas(string label, GameObject go, RenderMode mode, Vector2 refRes, CanvasScaler.ScreenMatchMode match, float matchValue)
        {
            if (go == null) return;
            var c = go.GetComponent<Canvas>(); var s = go.GetComponent<CanvasScaler>();
            if (c == null || s == null) { Add(label + " canvas", false, "Canvas/CanvasScaler missing on root"); return; }
            // Canvas.renderMode reads back as ScreenSpaceOverlay for a prefab asset whose Render Camera is still empty (bound at run time by
            // FtfMenuCanvasBinder); the serialized value is what the prefab really stores, so read that.
            var storedMode = (RenderMode)new SerializedObject(c).FindProperty("m_RenderMode").intValue;
            Add(label + " canvas mode " + mode, storedMode == mode, storedMode.ToString());
            Add(label + " scaler ScaleWithScreenSize " + refRes.x + "x" + refRes.y,
                s.uiScaleMode == CanvasScaler.ScaleMode.ScaleWithScreenSize && s.referenceResolution == refRes, s.uiScaleMode + " " + s.referenceResolution);
            bool ok = s.screenMatchMode == match && (match == CanvasScaler.ScreenMatchMode.Expand || Near(s.matchWidthOrHeight, matchValue, 1e-4f));
            Add(label + " match " + match + (match == CanvasScaler.ScreenMatchMode.Expand ? "" : " " + matchValue), ok, s.screenMatchMode + " " + s.matchWidthOrHeight);
        }

        static TMP_Text FindText(GameObject root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<TMP_Text>(true)) if (t.name == name) return t;
            return null;
        }

        static Transform Find(GameObject root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }

        static void CheckHud()
        {
            var go = Load(HudPath); if (go == null) return;
            CheckCanvas("hud", go, RenderMode.ScreenSpaceOverlay, FtfUiStyle.HudReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.HudMatch);
            var sub = FindText(go, "Subtitle");
            if (sub == null) { Add("hud subtitle", false, "missing"); return; }
            Color32 c = sub.color;
            Add("subtitle colour exactly #F4E352 (§8.2)", c.r == 0xF4 && c.g == 0xE3 && c.b == 0x52 && c.a == 255, c.r.ToString("X2") + c.g.ToString("X2") + c.b.ToString("X2") + c.a.ToString("X2"));
            Add("subtitle font size 33/2.4 canvas units (§8.2 width-matched, DECISIONS U3)", Near(sub.fontSize, FtfUiStyle.SubtitleSize, 0.01f), sub.fontSize.ToString("0.0000"));
            Add("subtitle serif font", sub.font != null && sub.font.name == Serif.key + " SDF", sub.font != null ? sub.font.name : "null");
            var mat = sub.fontSharedMaterial;
            bool noFx = mat != null && !mat.IsKeywordEnabled(ShaderUtilities.Keyword_Outline) && !mat.IsKeywordEnabled(ShaderUtilities.Keyword_Underlay)
                        && !mat.IsKeywordEnabled(ShaderUtilities.Keyword_Glow)
                        && (!mat.HasProperty(ShaderUtilities.ID_OutlineWidth) || mat.GetFloat(ShaderUtilities.ID_OutlineWidth) == 0f);
            Add("subtitle: no outline/underlay/glow material features", noFx, mat == null ? "null material" : mat.shader.name);
            bool plain = sub.GetComponent<Shadow>() == null && sub.GetComponentInParent<Image>() == null && sub.GetComponentInChildren<Image>() == null && !sub.enableVertexGradient;
            Add("subtitle: no shadow component, no backing box, no gradient", plain, plain ? "plain" : "has Shadow/Outline, Image or gradient");
            Add("subtitle component FtfSubtitle, default 3 s", sub.GetComponent<FtfSubtitle>() != null && Near(sub.GetComponent<FtfSubtitle>().defaultSeconds, 3f, 1e-4f), "");
            var ch = Find(go, "Crosshair");
            var xh = ch != null ? ch.GetComponent<FtfCrosshair>() : null;
            var rt = ch as RectTransform;
            Add("crosshair ring 10 units = 24 px at 1920 (§8.2)", xh != null && rt != null && Near(rt.sizeDelta.x, 10f, 0.01f) && xh.ring != null && xh.dot != null && !xh.dot.enabled, rt != null ? rt.sizeDelta.ToString() : "missing");
            var prompt = FindText(go, "InteractionPrompt");
            Add("prompt in Inter", prompt != null && prompt.font != null && prompt.font.name.StartsWith("Inter"), prompt != null && prompt.font != null ? prompt.font.name : "null");
        }

        static void CheckNotification()
        {
            var go = Load(NotificationPath); if (go == null) return;
            CheckCanvas("notification", go, RenderMode.ScreenSpaceOverlay, FtfUiStyle.NotificationReference, CanvasScaler.ScreenMatchMode.Expand, 0f);
            var nb = go.GetComponent<FtfNotificationBanner>();
            Add("notification timings 1 / 5 / 1 s (§8.2)", nb != null && Near(nb.slideIn, 1f, 1e-4f) && Near(nb.hold, 5f, 1e-4f) && Near(nb.slideOut, 1f, 1e-4f), nb == null ? "no component" : nb.slideIn + "/" + nb.hold + "/" + nb.slideOut);
            var panel = Find(go, "Panel"); var pi = panel != null ? panel.GetComponent<Image>() : null;
            Add("banner panel white, alpha 0.77 (§8.2)", pi != null && Near(pi.color.a, 0.77f, 1e-3f) && pi.color.r > 0.99f && pi.color.g > 0.99f && pi.color.b > 0.99f, pi != null ? pi.color.ToString() : "missing");
            var icon = Find(go, "Icon"); var ii = icon != null ? icon.GetComponent<Image>() : null;
            Add("banner icon sprite is the point-filtered 14x14", ii != null && ii.sprite != null && ii.sprite.texture.filterMode == FilterMode.Point && ii.sprite.texture.width == 14, ii != null && ii.sprite != null ? ii.sprite.texture.filterMode.ToString() : "missing");
            var shadow = Find(go, "Shadow");
            Add("banner has a (blurred) shadow sprite", shadow != null && shadow.GetComponent<Image>() != null && shadow.GetComponent<Image>().sprite != null, "");
        }

        static void CheckTitleCard()
        {
            var go = Load(TitleCardPath); if (go == null) return;
            CheckCanvas("titlecard", go, RenderMode.ScreenSpaceOverlay, FtfUiStyle.HudReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.HudMatch);
            var t = FindText(go, "Title"); var c = FindText(go, "TimeCaption");
            if (t == null || c == null) { Add("titlecard texts", false, "missing"); return; }
            Add("title text size 69.5, white, VT323 (§8.2)", Near(t.fontSize, 69.5f, 1e-3f) && t.color == Color.white && t.font.name == Mono.key + " SDF", t.fontSize + " " + t.color + " " + t.font.name);
            Add("time caption size 23.4, white, VT323 (§8.2)", Near(c.fontSize, 23.4f, 1e-3f) && c.color == Color.white && c.font.name == Mono.key + " SDF", c.fontSize + " " + c.color);
            Add("typewriter 0.05 and 0.2 s/char (§8.2)", Near(t.GetComponent<FtfTypewriterText>().secondsPerChar, 0.05f, 1e-5f) && Near(c.GetComponent<FtfTypewriterText>().secondsPerChar, 0.2f, 1e-5f), "");
            var bg = Find(go, "Black"); var bi = bg != null ? bg.GetComponent<Image>() : null;
            Add("card background full black", bi != null && bi.color == Color.black && bi.sprite == null, bi != null ? bi.color.ToString() : "missing");
            var card = go.GetComponent<FtfTitleCard>();
            Add("FtfTitleCard wired", card != null && card.content != null && card.title != null && card.caption != null, "");
        }

        static void CheckTexting()
        {
            var go = Load(TextingPath); if (go == null) return;
            CheckCanvas("texting", go, RenderMode.ScreenSpaceOverlay, FtfUiStyle.PhoneReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.PhoneMatch);
            var glass = Find(go, "Glass"); var gi = glass != null ? glass.GetComponent<Image>() : null;
            Add("texting backdrop uses FtfBackdropBlur", gi != null && gi.material != null && gi.material.shader != null && gi.material.shader.name == BlurShaderName, gi != null && gi.material != null ? gi.material.shader.name : "missing");
            int sent = 0, recv = 0; bool inter13 = true, ownPalette = true;
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
            {
                if (!t.name.StartsWith("Bubble")) continue;
                var img = t.GetComponent<Image>(); var txt = t.GetComponentInChildren<TMP_Text>();
                if (t.name.EndsWith("_Sent")) sent++; else recv++;
                inter13 &= txt != null && Near(txt.fontSize, 13f, 1e-3f) && txt.font.name.StartsWith("Inter");
                Color32 c = img.color;                               // not the original's #0980FF / #F3F3F3 (rule 5)
                ownPalette &= !(c.r == 0x09 && c.g == 0x80 && c.b == 0xFF) && !(c.r == 0xF3 && c.g == 0xF3 && c.b == 0xF3);
            }
            Add("texting has 5 placeholder bubbles (sent + received)", sent >= 2 && recv >= 2 && sent + recv == 5, sent + " sent, " + recv + " received");
            Add("bubble text Inter 13", inter13, "");
            Add("palette is our own (not #0980FF / #F3F3F3)", ownPalette, "");
            bool dots = false;
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) { string n = t.name.ToLowerInvariant(); if (n.Contains("traffic") || n.Contains("close") || n.Contains("minimi")) dots = true; }
            Add("no window-button dots in title bar", !dots, "");
        }

        static void CheckMenu()
        {
            var go = Load(MenuPath); if (go == null) return;
            CheckCanvas("menu", go, RenderMode.ScreenSpaceCamera, FtfUiStyle.HudReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.HudMatch);
            Add("menu has FtfMenuCanvasBinder", go.GetComponent<FtfMenuCanvasBinder>() != null && Near(go.GetComponent<FtfMenuCanvasBinder>().beyondNear, 0.04f, 1e-5f), "");
            int entries = 0; bool right = true, bold = true;
            foreach (var t in go.GetComponentsInChildren<TMP_Text>(true))
                if (t.name.StartsWith("Entry_")) { entries++; right &= t.alignment == TextAlignmentOptions.Right; bold &= t.font.name == InterBold.key + " SDF"; }
            Add("menu: 4 right-aligned Inter Bold entries", entries == 4 && right && bold, entries + " entries");
        }

        static void CheckLevelMeter()
        {
            var go = Load(LevelMeterPath); if (go == null) return;
            CheckCanvas("level meter", go, RenderMode.ScreenSpaceOverlay, FtfUiStyle.MeterReference, CanvasScaler.ScreenMatchMode.MatchWidthOrHeight, FtfUiStyle.MeterMatch);
            var lm = go.GetComponent<FtfLevelMeter>(); var c = go.GetComponent<Canvas>();
            Add("level meter: FtfLevelMeter wired, hidden by default (canvas off)", lm != null && lm.canvas == c && lm.fill != null && !lm.Visible && c != null && !c.enabled, lm != null ? "visible " + lm.Visible : "missing");
            var track = go.transform.Find("Track") as RectTransform;
            Add("level meter: track 8 x 140 at the right edge", track != null && track.sizeDelta == new Vector2(FtfUiStyle.MeterWidth, FtfUiStyle.MeterHeight) && track.anchorMin.x == 1f, track != null ? track.sizeDelta.ToString() : "missing");
        }

        static void CheckAllText()
        {
            foreach (var p in AllPrefabs)
            {
                var go = Load(p); if (go == null) continue;
                bool fontsOk = true, charsOk = true; string note = "";
                foreach (var t in go.GetComponentsInChildren<TMP_Text>(true))
                {
                    string fp = t.font != null ? AssetDatabase.GetAssetPath(t.font) : "";
                    if (t.font == null || !fp.StartsWith(FontAssetsDir) || t.font.name.Contains("Liberation")) { fontsOk = false; note += " [" + t.name + ": " + (t.font != null ? t.font.name : "null") + "]"; }
                    else
                    {
                        if (!t.font.HasCharacters(t.text)) { charsOk = false; note += " [" + t.name + ": missing glyphs]"; }
                        if (t.fontSharedMaterial == null || t.fontSharedMaterial.mainTexture != t.font.atlasTexture) { fontsOk = false; note += " [" + t.name + ": material is not the font's]"; }
                    }
                }
                Add(Path.GetFileName(p) + ": every text uses our font assets (no LiberationSans)", fontsOk, note);
                Add(Path.GetFileName(p) + ": every glyph of the sample text exists in its font", charsOk, note);
                bool camcorder = false;
                foreach (var t in go.GetComponentsInChildren<TMP_Text>(true)) { string s = t.text.ToUpperInvariant(); if (s.Contains("REC") && s.Trim().Length <= 4 || s.Contains("BATT")) camcorder = true; }
                Add(Path.GetFileName(p) + ": no camcorder HUD text (§10.11)", !camcorder, "");
            }
        }
    }
}
