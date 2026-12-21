// MenuSubtitleBox.cs  -  the optional black box behind a subtitle line (Options > Subtitles & text > Background "Box", RESEARCH_MENUS C.5).
// Off by default (§10.6: no outline, shadow or box). Lives on its own GameObject placed just BEFORE the subtitle text under the same
// parent (so it draws behind it) and follows the text's bounds; the bounds are only re-measured when the text string changes.
// A second line of the same subtitle (the Japanese one of the station announcements, RailSubtitle) shares the box through `also` (FR 02-14).
// FtfLook is not touched: the box is created at run time by MenuSettingsApplier next to each FtfSubtitle it finds.
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [RequireComponent(typeof(Image))]
    [DisallowMultipleComponent]
    public sealed class MenuSubtitleBox : MonoBehaviour
    {
        public TMP_Text target;
        [Tooltip("Optional second line in the same box, while it is enabled.")] public TMP_Text also;
        public bool on;
        [Range(0f, 1f)] public float opacity = 0.6f;
        public Vector2 padding = new Vector2(6f, 3f);

        Image img;
        string lastText;
        float lastSize = -1f;
        string lastAlso; float lastAlsoSize; Vector2 lastAlsoAt;

        void Awake() { img = GetComponent<Image>(); img.raycastTarget = false; img.enabled = false; }

        public void Set(bool enabled, float alpha) { on = enabled; opacity = alpha; lastText = null; }

        void LateUpdate()
        {
            if (img == null) img = GetComponent<Image>();
            bool show = on && target != null && target.enabled && target.gameObject.activeInHierarchy && target.color.a > 0.01f && !string.IsNullOrEmpty(target.text);
            if (!show) { if (img.enabled) img.enabled = false; lastText = null; return; }
            string second = also != null && also.enabled && also.gameObject.activeInHierarchy && !string.IsNullOrEmpty(also.text) ? also.text : null;
            if (!ReferenceEquals(target.text, lastText) || target.fontSize != lastSize || !ReferenceEquals(second, lastAlso)
                || (second != null && (also.fontSize != lastAlsoSize || also.rectTransform.anchoredPosition != lastAlsoAt)))
            {
                lastText = target.text; lastSize = target.fontSize;
                target.ForceMeshUpdate();
                var b = target.textBounds;
                lastAlso = second;
                if (second != null)
                {
                    lastAlsoSize = also.fontSize; lastAlsoAt = also.rectTransform.anchoredPosition;
                    also.ForceMeshUpdate();
                    var a = also.textBounds;
                    b.Encapsulate(target.transform.InverseTransformPoint(also.transform.TransformPoint(a.min)));
                    b.Encapsulate(target.transform.InverseTransformPoint(also.transform.TransformPoint(a.max)));
                }
                var rt = (RectTransform)transform;
                rt.position = target.transform.TransformPoint(b.center);
                rt.sizeDelta = new Vector2(b.size.x + 2f * padding.x, b.size.y + 2f * padding.y);
            }
            var c = new Color(0f, 0f, 0f, opacity);
            if (img.color != c) img.color = c;
            if (!img.enabled) img.enabled = true;
        }
    }
}
