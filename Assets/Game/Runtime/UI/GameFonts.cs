// GameFonts.cs  -  Japanese text for every TextMesh Pro label of the game (PLAN C3 step 1). The look package's font assets
// (Inter, Libre Baskerville, VT323 in Assets/FtfLook/UI/FontAssets/) have Latin glyphs only. At boot this creates ONE dynamic TMP
// font asset from Noto Sans CJK JP (Assets/Game/UI/Fonts/Resources/NotoSansCJKjp-Regular-JIS.otf, a JIS X 0208 subset made by
// Tools/game/map/extract_jp_font.py; SIL OFL 1.1) and adds it as a fallback to every loaded TMP font asset and to the global TMP
// fallback list, so a Japanese character in any TMP text renders, without touching the FtfLook assets on disk: the change lives
// in memory only, and in the Editor it is taken out again when play mode ends (the assets are never saved with it).
// Glyphs are rasterised on demand into a 2048 atlas (multi-atlas on): the first use of a new kanji costs one glyph render.
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TextCore.LowLevel;

namespace Game
{
    public static class GameFonts
    {
        public const string ResourcePath = "NotoSansCJKjp-Regular-JIS";
        static TMP_FontAsset jp;
        static readonly List<TMP_FontAsset> patched = new List<TMP_FontAsset>();
        static bool hooked;

        /// <summary>The Japanese fallback font asset (created on first use), or null when the font file is missing.</summary>
        public static TMP_FontAsset Japanese { get { Ensure(); return jp; } }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            Ensure();
            PatchLoaded();
            if (!hooked) { hooked = true; SceneManager.sceneLoaded += OnSceneLoaded; }
#if UNITY_EDITOR
            UnityEditor.EditorApplication.playModeStateChanged -= OnPlayMode;
            UnityEditor.EditorApplication.playModeStateChanged += OnPlayMode;
#endif
        }

        static void OnSceneLoaded(Scene s, LoadSceneMode m) { PatchLoaded(); }

        static void Ensure()
        {
            if (jp != null) return;
            var font = Resources.Load<Font>(ResourcePath);
            if (font == null) { Debug.LogWarning("GameFonts: Resources/" + ResourcePath + " missing; Japanese text will show as boxes"); return; }
            jp = TMP_FontAsset.CreateFontAsset(font, 64, 6, GlyphRenderMode.SDFAA, 2048, 2048, AtlasPopulationMode.Dynamic, true);
            if (jp == null) { Debug.LogWarning("GameFonts: could not create the Japanese font asset"); return; }
            jp.name = "NotoSansCJKjp (runtime fallback)";
            jp.hideFlags = HideFlags.DontSave;
            if (jp.material != null) jp.material.hideFlags = HideFlags.DontSave;
            if (jp.atlasTextures != null) foreach (var t in jp.atlasTextures) if (t != null) t.hideFlags = HideFlags.DontSave;
        }

        /// <summary>Adds the Japanese fallback to every TMP font asset that is loaded now (called at boot and per scene load;
        /// call it again after loading a font asset by hand).</summary>
        public static void PatchLoaded()
        {
            if (jp == null) return;
            var global = TMP_Settings.fallbackFontAssets;
            if (global != null && !global.Contains(jp)) global.Add(jp);
            foreach (var fa in Resources.FindObjectsOfTypeAll<TMP_FontAsset>()) Patch(fa);
        }

        /// <summary>Adds the Japanese fallback to one font asset (in memory).</summary>
        public static void Patch(TMP_FontAsset fa)
        {
            if (fa == null || jp == null || fa == jp) return;
            if (fa.fallbackFontAssetTable == null) fa.fallbackFontAssetTable = new List<TMP_FontAsset>();
            if (fa.fallbackFontAssetTable.Contains(jp)) return;
            fa.fallbackFontAssetTable.Add(jp);
            patched.Add(fa);
        }

#if UNITY_EDITOR
        static void OnPlayMode(UnityEditor.PlayModeStateChange s)
        {
            if (s != UnityEditor.PlayModeStateChange.ExitingPlayMode) return;
            foreach (var fa in patched) if (fa != null && fa.fallbackFontAssetTable != null) fa.fallbackFontAssetTable.Remove(jp);
            patched.Clear();
            var global = TMP_Settings.fallbackFontAssets;
            if (global != null && jp != null) global.Remove(jp);
            jp = null;
        }
#endif
    }
}
