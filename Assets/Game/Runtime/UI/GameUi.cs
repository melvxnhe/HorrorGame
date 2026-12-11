// GameUi.cs  -  small uGUI / TextMesh Pro construction helpers shared by the game's code-built UI (phone now; menus may use
// them too). Used in edit mode by the assemblers (the built objects are saved in the scene) and at run time for dynamic rows
// (message bubbles, list rows). No layout groups: callers position things themselves, which keeps rebuilds cheap.
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    public static class GameUi
    {
        /// <summary>Reference of the game's own HUD / menu canvases: 800 x 450 with Expand (DECISIONS C-46). At 16:9 this is exactly
        /// the FtfLook 800 x 600 match-width scale (800 x 450 units); at 4:3 and 5:4 the canvas is 800 wide (600 / 640 high) as before,
        /// and on ultra-wide screens it is 450 high instead of 335, so nothing runs off the bottom (UI stress test, 3440 x 1440).</summary>
        public static readonly Vector2 ScreenReference = new Vector2(800f, 450f);

        public static void ConfigureScaler(CanvasScaler s)
        {
            s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            s.referenceResolution = ScreenReference;
            s.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
        }

        public static RectTransform Rect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.layer = parent != null ? parent.gameObject.layer : 5;
            var rt = (RectTransform)go.transform;
            rt.SetParent(parent, false);
            return rt;
        }

        /// <summary>Anchors and pivot at one point (0-1 of the parent), the given position and size.</summary>
        public static RectTransform Place(RectTransform rt, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            rt.anchorMin = rt.anchorMax = anchor; rt.pivot = pivot; rt.anchoredPosition = pos; rt.sizeDelta = size;
            return rt;
        }

        /// <summary>Stretch to the parent with insets (left, bottom, right, top).</summary>
        public static RectTransform Stretch(RectTransform rt, float left = 0f, float bottom = 0f, float right = 0f, float top = 0f)
        {
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one; rt.pivot = new Vector2(0.5f, 0.5f);
            rt.offsetMin = new Vector2(left, bottom); rt.offsetMax = new Vector2(-right, -top);
            return rt;
        }

        /// <summary>Full width strip at the top (height h, inset from the top by y).</summary>
        public static RectTransform TopStrip(RectTransform rt, float y, float h)
        {
            rt.anchorMin = new Vector2(0f, 1f); rt.anchorMax = new Vector2(1f, 1f); rt.pivot = new Vector2(0.5f, 1f);
            rt.offsetMin = new Vector2(0f, -y - h); rt.offsetMax = new Vector2(0f, -y);
            return rt;
        }

        /// <summary>Full width strip at the bottom (height h, inset from the bottom by y).</summary>
        public static RectTransform BottomStrip(RectTransform rt, float y, float h)
        {
            rt.anchorMin = new Vector2(0f, 0f); rt.anchorMax = new Vector2(1f, 0f); rt.pivot = new Vector2(0.5f, 0f);
            rt.offsetMin = new Vector2(0f, y); rt.offsetMax = new Vector2(0f, y + h);
            return rt;
        }

        public static Image Image(string name, Transform parent, Sprite sprite, Color color, bool raycast = false)
        {
            var rt = Rect(name, parent);
            rt.gameObject.AddComponent<CanvasRenderer>();
            var im = rt.gameObject.AddComponent<Image>();
            im.sprite = sprite; im.color = color; im.raycastTarget = raycast;
            if (sprite != null && sprite.border.sqrMagnitude > 0f) im.type = UnityEngine.UI.Image.Type.Sliced;
            return im;
        }

        public static RawImage Raw(string name, Transform parent, Texture tex, Color color, bool raycast = false)
        {
            var rt = Rect(name, parent);
            rt.gameObject.AddComponent<CanvasRenderer>();
            var ri = rt.gameObject.AddComponent<RawImage>();
            ri.texture = tex; ri.color = color; ri.raycastTarget = raycast;
            return ri;
        }

        public static TextMeshProUGUI Text(string name, Transform parent, TMP_FontAsset font, float size, Color color, TextAlignmentOptions align, string text = "")
        {
            var rt = Rect(name, parent);
            rt.gameObject.AddComponent<CanvasRenderer>();
            var t = rt.gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) t.font = font;
            t.fontSize = size; t.color = color; t.alignment = align; t.text = text;
            t.raycastTarget = false; t.richText = false; t.enableWordWrapping = true; t.overflowMode = TextOverflowModes.Ellipsis;
            t.margin = Vector4.zero;
            return t;
        }

        /// <summary>A Button on an Image (the image is the hit area and the target graphic).</summary>
        public static Button Button(string name, Transform parent, Sprite sprite, Color color)
        {
            var im = Image(name, parent, sprite, color, true);
            var b = im.gameObject.AddComponent<Button>();
            b.targetGraphic = im;
            var cb = b.colors; cb.highlightedColor = new Color(0.92f, 0.92f, 0.92f, 1f); cb.pressedColor = new Color(0.8f, 0.8f, 0.8f, 1f);
            cb.fadeDuration = 0.05f; b.colors = cb;
            // automatic navigation: a gamepad player moves between the phone's buttons with the d-pad / left stick (review C1-A #3);
            // the mouse never keeps a selection (PhoneController clears it when the pad is not in use)
            var nav = b.navigation; nav.mode = Navigation.Mode.Automatic; b.navigation = nav;
            return b;
        }

        public static Color Hex(string hex) { Color c; return ColorUtility.TryParseHtmlString(hex, out c) ? c : Color.magenta; }

        public static float EaseOutCubic(float t) { t = Mathf.Clamp01(t); float u = 1f - t; return 1f - u * u * u; }
        public static float EaseInOut(float t) { t = Mathf.Clamp01(t); return t * t * (3f - 2f * t); }
    }
}
