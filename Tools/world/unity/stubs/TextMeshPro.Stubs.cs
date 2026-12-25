// TextMeshPro.Stubs.cs  -  SIGNATURES ONLY of TextMesh Pro (namespace TMPro, in com.unity.ugui 2.0 for Unity 6) as used by FtfLook.UI /
// FtfAudio / LookLab, for the offline compile check (Tools/world/unity/compile_check.sh). Never part of the Unity project. Dummy bodies.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace TMPro
{
    public enum TextAlignmentOptions
    {
        TopLeft = 257, Top = 258, TopRight = 260, TopJustified = 264, Left = 513, Center = 514, Right = 516, Justified = 520,
        BottomLeft = 1025, Bottom = 1026, BottomRight = 1028, BaselineLeft = 2049, Baseline = 2050, MidlineLeft = 4097, Midline = 4098, MidlineRight = 4100,
        CaplineLeft = 8193, Capline = 8194, Converted = 65535,
    }
    public enum HorizontalAlignmentOptions { Left = 1, Center = 2, Right = 4, Justified = 8, Flush = 16, Geometry = 32 }
    public enum VerticalAlignmentOptions { Top = 256, Middle = 512, Bottom = 1024, Baseline = 2048, Geometry = 4096, Capline = 8192 }
    [Flags] public enum FontStyles { Normal = 0, Bold = 1, Italic = 2, Underline = 4, LowerCase = 8, UpperCase = 16, SmallCaps = 32, Strikethrough = 64, Superscript = 128, Subscript = 256, Highlight = 512 }
    public enum TextOverflowModes { Overflow, Ellipsis, Masking, Truncate, ScrollRect, Page, Linked }
    public enum TextWrappingModes { NoWrap, Normal, PreserveWhitespace, PreserveWhitespaceNoWrap }
    public enum AtlasPopulationMode { Static, Dynamic, DynamicOS }
    public enum TextRenderFlags { DontRender = 0, Render = 255 }

    public class TMP_Asset : ScriptableObject { public int hashCode; public Material material; }
    public class FaceInfo_Stub { }
    public class TMP_FontAsset : TMP_Asset
    {
        public UnityEngine.TextCore.FaceInfo faceInfo { get; set; }
        public AtlasPopulationMode atlasPopulationMode { get; set; }
        public Texture2D[] atlasTextures { get; set; }
        public Texture2D atlasTexture { get { return null; } }
        public int atlasWidth { get { return 0; } }
        public int atlasHeight { get { return 0; } }
        public int atlasPadding { get { return 0; } }
        public List<TMP_FontAsset> fallbackFontAssetTable { get; set; }
        public Font sourceFontFile { get { return null; } }
        public bool isMultiAtlasTexturesEnabled { get; set; }
        public List<object> characterTable { get { return null; } }
        public Dictionary<uint, object> characterLookupTable { get { return null; } }
        public static TMP_FontAsset CreateFontAsset(Font font) { return null; }
        public static TMP_FontAsset CreateFontAsset(Font font, int samplingPointSize, int atlasPadding, UnityEngine.TextCore.LowLevel.GlyphRenderMode renderMode, int atlasWidth, int atlasHeight, AtlasPopulationMode atlasPopulationMode = AtlasPopulationMode.Dynamic, bool enableMultiAtlasSupport = true) { return null; }
        public UnityEngine.TextCore.LowLevel.GlyphRenderMode atlasRenderMode { get; set; }
        public bool TryAddCharacters(uint[] unicodes, bool includeFontFeatures = false) { return false; }
        public bool TryAddCharacters(uint[] unicodes, out uint[] missingUnicodes, bool includeFontFeatures = false) { missingUnicodes = null; return false; }
        public bool HasCharacters(string text) { return false; }
        public bool TryAddCharacters(string characters, bool includeFontFeatures = false) { return false; }
        public bool TryAddCharacters(string characters, out string missingCharacters, bool includeFontFeatures = false) { missingCharacters = null; return false; }
        public bool HasCharacter(char character, bool searchFallbacks = false, bool tryAddCharacter = false) { return false; }
        public bool HasCharacters(string text, out List<char> missingCharacters) { missingCharacters = null; return false; }
        public void ClearFontAssetData(bool setAtlasSizeToZero = false) { }
    }
    public static class ShaderUtilities
    {
        public static string Keyword_Outline, Keyword_Underlay, Keyword_Glow, Keyword_Bevel, Keyword_Ratios, Keyword_MASK_SOFT, Keyword_MASK_HARD;
        public static int ID_OutlineWidth, ID_OutlineColor, ID_FaceColor, ID_FaceDilate, ID_UnderlayColor, ID_GlowColor, ID_MainTex, ID_GradientScale, ID_WeightNormal, ID_WeightBold;
    }
    public class TMP_SpriteAsset : TMP_Asset { }
    public class TMP_Settings : ScriptableObject { public static TMP_Settings instance { get { return null; } } public static TMP_FontAsset defaultFontAsset { get; set; } public static System.Collections.Generic.List<TMP_FontAsset> fallbackFontAssets { get; set; } }

    public struct TMP_CharacterInfo { public char character; public int index; public bool isVisible; public Vector3 bottomLeft, topLeft, topRight, bottomRight; public float origin, xAdvance, ascender, descender, baseLine; }
    public struct TMP_LineInfo { public int characterCount, firstCharacterIndex, lastCharacterIndex; }
    public class TMP_TextInfo
    {
        public int characterCount, spriteCount, spaceCount, wordCount, linkCount, lineCount, pageCount, materialCount;
        public TMP_CharacterInfo[] characterInfo;
        public TMP_LineInfo[] lineInfo;
    }

    public abstract class TMP_Text : MaskableGraphic
    {
        public bool isTextTruncated { get { return false; } }
        public virtual string text { get; set; }
        public TMP_FontAsset font { get; set; }
        public virtual Material fontSharedMaterial { get; set; }
        public virtual Material fontMaterial { get; set; }
        public float fontSize { get; set; }
        public bool enableAutoSizing { get; set; }
        public float fontSizeMin { get; set; }
        public float fontSizeMax { get; set; }
        public FontStyles fontStyle { get; set; }
        public TextAlignmentOptions alignment { get; set; }
        public HorizontalAlignmentOptions horizontalAlignment { get; set; }
        public VerticalAlignmentOptions verticalAlignment { get; set; }
        public bool enableWordWrapping { get; set; }
        public TextWrappingModes textWrappingMode { get; set; }
        public TextOverflowModes overflowMode { get; set; }
        public float characterSpacing { get; set; }
        public float lineSpacing { get; set; }
        public float wordSpacing { get; set; }
        public float paragraphSpacing { get; set; }
        public Vector4 margin { get; set; }
        public bool richText { get; set; }
        public bool enableVertexGradient { get; set; }
        public bool isOrthographic { get; set; }
        public bool extraPadding { get; set; }
        public Color32 faceColor { get; set; }
        public Color outlineColor { get; set; }
        public float outlineWidth { get; set; }
        public int maxVisibleCharacters { get; set; }
        public int maxVisibleWords { get; set; }
        public int maxVisibleLines { get; set; }
        public int firstVisibleCharacter { get; set; }
        public TMP_TextInfo textInfo { get { return null; } }
        public float preferredWidth { get { return 0f; } }
        public float preferredHeight { get { return 0f; } }
        public Bounds bounds { get { return default(Bounds); } }
        public Bounds textBounds { get { return default(Bounds); } }
        public bool isTextOverflowing { get { return false; } }
        public bool autoSizeTextContainer { get; set; }
        public void SetText(string sourceText) { }
        public void SetCharArray(char[] sourceText) { }
        public void SetCharArray(char[] sourceText, int start, int length) { }
        public void SetText(string sourceText, bool syncTextInputBox) { }
        public void SetText(string sourceText, float arg0) { }
        public virtual void ForceMeshUpdate(bool ignoreActiveState = false, bool forceTextReparsing = false) { }
        public Vector2 GetPreferredValues() { return default(Vector2); }
        public Vector2 GetPreferredValues(string text) { return default(Vector2); }
        public Vector2 GetPreferredValues(float width, float height) { return default(Vector2); }
        public Vector2 GetPreferredValues(string text, float width, float height) { return default(Vector2); }
        public TMP_TextInfo GetTextInfo(string text) { return null; }
        public virtual void UpdateMeshPadding() { }
        public Vector2 GetRenderedValues() { return default(Vector2); }
        public Vector2 GetRenderedValues(bool onlyVisibleCharacters) { return default(Vector2); }
        public string GetParsedText() { return null; }
    }
    public class TextMeshProUGUI : TMP_Text { }
    public class TextMeshPro : TMP_Text { public Renderer renderer { get { return null; } } public int sortingOrder { get; set; } }
}
