// RailSubtitle.cs  -  announcement subtitles of the train ride: the Japanese line (BIZ UDPGothic: the subtitle serif has no Japanese glyphs)
// above the English line (Design/Train/BUILD_PROMPT.md "Announcements": Japanese, with English subtitles, text only, no voices).
// The English line is a normal FtfSubtitle, so the player's subtitle settings (size, sans, white, box, off) style it through
// MenuSettingsApplier; the Japanese line copies its colour, alpha and size every frame it shows (CLAUDE.md UI: #F4E352, no outline) and
// stands on top of the English one, however many lines that takes at the player's text size (FR 02-14).
// ShowMessage is for lines that are no speech (the black card of a ride, with the taxi fare on it): they are drawn with subtitles off too.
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

        const float LineGap = 4f;             // canvas units between the English text and the Japanese line
        bool message;                         // the line on screen came by ShowMessage
        float builtY = float.NaN;             // where RailWiring put the Japanese line: its place above a one-line subtitle
        string fitText; TMP_FontAsset fitFont; float fitSize, fitWidth;

        void Awake() { I = this; if (japanese != null) japanese.enabled = false; }
        void OnDestroy() { if (I == this) I = null; }

        /// <summary>Shows both lines for `seconds` (English via FtfSubtitle timing; the Japanese line follows it).</summary>
        public void Show(string ja, string en, float seconds) { Show(ja, en, seconds, false); }

        /// <summary>The same for something the game has to tell the player: the setting "Subtitles" does not hide it.</summary>
        public void ShowMessage(string ja, string en, float seconds) { Show(ja, en, seconds, true); }

        void Show(string ja, string en, float seconds, bool isMessage)
        {
            message = isMessage;
            if (english != null) english.Show(en, seconds);
            if (japanese != null) { japanese.text = ja ?? ""; japanese.enabled = !string.IsNullOrEmpty(ja); }
            Follow();
        }

        void LateUpdate() { Follow(); }

        void Follow()
        {
            bool on = english != null && english.IsShown;
            if (english != null && english.text != null) Alpha(english.text, GameSettings.Current.subtitles || (on && message));
            if (japanese == null) return;
            if (!on) { if (japanese.enabled) japanese.enabled = false; return; }
            var t = english.text;
            if (t != null)
            {
                if (japanese.color != t.color) japanese.color = t.color;
                float size = t.fontSize * japaneseScale;
                if (!Mathf.Approximately(japanese.fontSize, size)) japanese.fontSize = size;
                Stack(t);
            }
        }

        /// <summary>MenuSettingsApplier hides subtitles by their alpha; a message is drawn all the same, and the setting holds again after it.</summary>
        static void Alpha(TMP_Text t, bool visible)
        {
            var c = t.color; float a = visible ? 1f : 0f;
            if (c.a != a) { c.a = a; t.color = c; }
        }

        /// <summary>Puts the Japanese line above the English text, measured again only when that text, its font, size or width changed.</summary>
        void Stack(TMP_Text t)
        {
            float width = t.rectTransform.rect.width;
            if (ReferenceEquals(t.text, fitText) && t.font == fitFont && t.fontSize == fitSize && width == fitWidth) return;
            fitText = t.text; fitFont = t.font; fitSize = t.fontSize; fitWidth = width;
            var rt = japanese.rectTransform;
            if (float.IsNaN(builtY)) builtY = rt.anchoredPosition.y;
            t.ForceMeshUpdate();
            float top = string.IsNullOrEmpty(t.text) ? 0f : t.rectTransform.anchoredPosition.y + t.textBounds.max.y;      // both lines: same anchors, y from the bottom
            rt.anchoredPosition = new Vector2(rt.anchoredPosition.x, Mathf.Max(builtY, top + LineGap));
        }
    }
}
