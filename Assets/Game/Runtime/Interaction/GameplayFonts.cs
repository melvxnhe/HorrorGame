// GameplayFonts.cs  -  Japanese glyphs for the gameplay overlay texts (Phase C, PLAN C2/C4). The FtfLook UI font assets (Inter,
// Libre Baskerville, VT323) are Latin only; a text that contains Japanese (an item's 日本語 name in the inspect title, the save
// header "8月15日 (金) 21:40") switches to a dynamic TMP font asset made once from Assets/Game/UI/Fonts/Resources/
// NotoSansCJKjp-Regular-JIS.otf (Resources name below). Missing font = the text keeps its Latin font (boxes for the kana).
using TMPro;
using UnityEngine;

namespace Game
{
    public static class GameplayFonts
    {
        public const string CjkResource = "NotoSansCJKjp-Regular-JIS";
        
        /// <summary>The game's one Japanese fallback atlas (GameFonts, phone report request 3): no second dynamic atlas.</summary>
        public static TMP_FontAsset Cjk { get { return GameFonts.Japanese; } }

        public static bool NeedsCjk(string s)
        {
            if (string.IsNullOrEmpty(s)) return false;
            for (int i = 0; i < s.Length; i++) { char c = s[i]; if (c >= 0x3000 && c <= 0x9FFF || c >= 0xFF00 && c <= 0xFFEF) return true; }
            return false;
        }

        /// <summary>Sets the text; uses the CJK font for it when it contains Japanese, else `latin` (the text's built font).</summary>
        public static void Set(TMP_Text t, string s, TMP_FontAsset latin)
        {
            if (t == null) return;
            var want = NeedsCjk(s) && Cjk != null ? Cjk : latin;
            if (want != null && t.font != want) { t.font = want; t.fontSharedMaterial = want.material; }
            t.text = s ?? "";
        }
    }
}
