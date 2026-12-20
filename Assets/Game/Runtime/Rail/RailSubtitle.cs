// RailSubtitle.cs  -  announcement subtitles of the train ride: the Japanese line (BIZ UDPGothic: the subtitle serif has no Japanese glyphs)
// above the English line (Design/Train/BUILD_PROMPT.md "Announcements": Japanese, with English subtitles, text only, no voices).
// The English line is a normal FtfSubtitle, so the player's subtitle settings (size, sans, white, box, off) style it through
// MenuSettingsApplier; the Japanese line copies its colour, alpha and size every frame it shows (CLAUDE.md UI: #F4E352, no outline).
// Built by RailWiring on an Overlay canvas (§10.6: subtitles are crisp overlay UI).
using TMPro;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class RailSubtitle : MonoBehaviour
    {
        public static RailSubtitle I { get; private set; }
        public FtfSubtitle english;
        public TMP_Text japanese;
        [Tooltip("Japanese size relative to the English line.")] public float japaneseScale = 0.92f;

        void Awake() { I = this; if (japanese != null) japanese.enabled = false; }
        void OnDestroy() { if (I == this) I = null; }

        /// <summary>Shows both lines for `seconds` (English via FtfSubtitle timing; the Japanese line follows it).</summary>
        public void Show(string ja, string en, float seconds)
        {
            if (english != null) english.Show(en, seconds);
            if (japanese != null) { japanese.text = ja ?? ""; japanese.enabled = !string.IsNullOrEmpty(ja); }
            Follow();
        }

        void LateUpdate() { Follow(); }

        void Follow()
        {
            if (japanese == null) return;
            bool on = english != null && english.IsShown;
            if (!on) { if (japanese.enabled) japanese.enabled = false; return; }
            var t = english.text;
            if (t != null)
            {
                if (japanese.color != t.color) japanese.color = t.color;
                float size = t.fontSize * japaneseScale;
                if (!Mathf.Approximately(japanese.fontSize, size)) japanese.fontSize = size;
            }
        }
    }
}
