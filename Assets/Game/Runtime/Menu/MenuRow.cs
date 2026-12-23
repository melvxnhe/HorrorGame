// MenuRow.cs  -  one focusable row of a menu page (Phase C menus, PLAN C5; RESEARCH_MENUS C.2, C.5). Built by MenuBuilder (generator code,
// saved in the scene); its behaviour (what Submit does, which setting a value row reads and writes, when the row is shown) is bound at
// run time by MenuController through the row's `id`, so closures never have to be serialized.
// Kinds: Button (Submit runs the action), Choice (left / right or Submit cycles a list), Slider (left / right steps, click / drag on the
// bar sets it), Rebind (Submit starts an interactive rebind), Text (not focusable, a label only).
// Look (RM C.2): the focused row brightens to `focusColor`; main-menu entries also move `nudge` canvas units (4 to the left), no
// underline, no box. Option rows show a thin focus mark and a faint band instead (they are left-aligned in the panel); their value sits a
// little behind the label while the row rests, a focused choice shows a chevron on each side of its value, a slider has a knob (FR-375).
using System;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Game
{
    public enum MenuRowKind { Button = 0, Choice = 1, Slider = 2, Rebind = 3, Text = 4 }

    [DisallowMultipleComponent]
    public sealed class MenuRow : MonoBehaviour, IPointerEnterHandler, IPointerMoveHandler, IPointerClickHandler, IPointerDownHandler, IDragHandler
    {
        [Tooltip("Binding key, e.g. continue, newgame, brightness, rebind_Move_up (MenuController binds behaviour by id).")]
        public string id;
        public MenuRowKind kind;
        [Header("Parts (MenuBuilder)")]
        public TMP_Text label;
        public TMP_Text value;
        public TMP_Text subLine;
        [Tooltip("Third line of a save row (load page).")]
        public TMP_Text extraLine;
        public RectTransform bar, barFill;
        public Graphic focusMark;
        [Tooltip("Faint band behind the focused row.")]
        public Graphic focusBand;
        [Tooltip("Marks left and right of the value of a focused choice row.")]
        public Graphic chevronLeft, chevronRight;
        [Tooltip("Picture of a save row (load page).")]
        public RawImage picture;
        [Header("Look")]
        public Color normalColor = new Color(0.86f, 0.86f, 0.86f, 1f);
        public Color focusColor = Color.white;
        [Tooltip("Colour of the value while the row rests; alpha 0 = normalColor.")]
        public Color valueColor = new Color(0f, 0f, 0f, 0f);
        [Tooltip("Label offset while focused, canvas units (main menu: (-4, 0), RM C.2).")]
        public Vector2 nudge;
        [Tooltip("Row height in canvas units (MenuPage stacks the visible rows).")]
        public float height = 17f;
        [Header("Fit (UI stress test, DECISIONS C-47)")]
        [Tooltip("Label and value share the row width and wrap; the row grows to fit (option rows, text rows). Off: fixed height.")]
        public bool fitText;
        [Tooltip("Smallest height of a fitted row (canvas units).")]
        public float minHeight;
        [Tooltip("Fitted row without a value column: room kept right of the label (slider bar + number 132, button 8).")]
        public float labelRightInset = 8f;
        [Header("Value range (Choice / Slider)")]
        public float min, max = 1f, step = 0.05f;
        public string[] choices = new string[0];

        // ---- bound at run time (MenuController) --------------------------------------------------------------------------------------
        [NonSerialized] public MenuPage page;
        [NonSerialized] public Func<bool> visibleWhen;
        [NonSerialized] public Func<bool> enabledWhen;
        [NonSerialized] public Action onSubmit;
        [NonSerialized] public Func<float> getValue;
        [NonSerialized] public Action<float> setValue;
        [NonSerialized] public Func<float, string> format;
        [NonSerialized] public Func<string[]> dynamicChoices;
        [NonSerialized] public Func<string> valueText;      // overrides the value column (rebind rows, load rows)
        [NonSerialized] public bool noWrap;                 // Left / Right stop at the ends of the list (resolutions)

        /// <summary>Room beside a value for its chevron (canvas units).</summary>
        public const float ChevronRoom = 14f;

        bool focused, restCaptured;
        Vector2 labelRest;

        public bool Focusable { get { return kind != MenuRowKind.Text && gameObject.activeSelf && (enabledWhen == null || enabledWhen()); } }
        public bool IsFocused { get { return focused; } }
        public string[] Choices { get { var d = dynamicChoices != null ? dynamicChoices() : null; return d ?? choices; } }

        /// <summary>Value the row shows (choice index or slider value).</summary>
        public float Value { get { return getValue != null ? getValue() : 0f; } }

        void CaptureRest()
        {
            if (restCaptured || label == null) return;
            labelRest = label.rectTransform.anchoredPosition; restCaptured = true;
        }

        public void SetFocused(bool f)
        {
            CaptureRest();
            focused = f;
            if (label != null)
            {
                label.color = f ? focusColor : normalColor;
                // only rows that move when focused touch the position: a fitted row's label rect is sized by Fit
                if (nudge != Vector2.zero) label.rectTransform.anchoredPosition = labelRest + (f ? nudge : Vector2.zero);
            }
            if (value != null) value.color = f ? focusColor : valueColor.a > 0f ? valueColor : normalColor;
            if (focusMark != null) focusMark.enabled = f;
            if (focusBand != null) focusBand.enabled = f;
            ShowChevrons();
            if (IsActionChoice) Refresh();                                              // "Load" <-> "<  Load  >"
        }

        /// <summary>A choice row that also runs an action (load page: Load / Delete). While focused it shows its value between arrows, the
        /// only sign that there is a second choice (02-16); a click on an arrow changes the choice, a click elsewhere runs it.</summary>
        bool IsActionChoice { get { return kind == MenuRowKind.Choice && onSubmit != null && valueText == null; } }

        void ShowChevrons()
        {
            if (chevronLeft == null && chevronRight == null) return;
            bool on = false;
            if (focused && kind == MenuRowKind.Choice) { var c = Choices; on = c != null && c.Length > 1; }
            if (chevronLeft != null) chevronLeft.enabled = on;
            if (chevronRight != null) chevronRight.enabled = on;
        }

        /// <summary>-1 / +1 when the event lies on the "&lt;" / "&gt;" of a focused choice, else 0.</summary>
        int ArrowAt(PointerEventData e)
        {
            var c = Choices;
            if (!focused || kind != MenuRowKind.Choice || value == null || c == null || c.Length < 2) return 0;
            Vector2 local;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(value.rectTransform, e.position, e.enterEventCamera, out local)) return 0;
            if (!IsActionChoice)
            {
                if (chevronLeft == null || chevronRight == null) return 0;
                var vr = value.rectTransform.rect;                                       // the chevrons stand outside the value's rect
                return local.x > vr.xMax ? 1 : local.x < vr.xMin && local.x > vr.xMin - ChevronRoom ? -1 : 0;
            }
            return ArrowSide(local.x, value.textBounds.min.x, value.textBounds.max.x);
        }

        /// <summary>Which arrow of "&lt;  Load  &gt;" is at `x`, for a text from `min` to `max` (canvas units).</summary>
        public static int ArrowSide(float x, float min, float max)
        {
            const float Zone = 12f, Outside = 6f;
            if (max - min <= 2f * Zone || x < min - Outside) return 0;
            return x < min + Zone ? -1 : x > max - Zone ? 1 : 0;
        }

        /// <summary>Redraws the value column / bar from getValue (no allocation when nothing changed is not guaranteed: menus only).</summary>
        public void Refresh()
        {
            if (valueText != null) { if (value != null) value.text = valueText(); }
            else if (kind == MenuRowKind.Choice)
            {
                var c = Choices; int i = Mathf.RoundToInt(Value);
                if (value != null)
                {
                    string v = c != null && c.Length > 0 ? c[Mathf.Clamp(i, 0, c.Length - 1)] : "";
                    value.text = focused && IsActionChoice && c != null && c.Length > 1 ? "<  " + v + "  >" : v;
                }
            }
            else if (kind == MenuRowKind.Slider)
            {
                float v = Value;
                if (value != null) value.text = format != null ? format(v) : v.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture);
                if (barFill != null)
                {
                    float t = max > min ? Mathf.Clamp01((v - min) / (max - min)) : 0f;
                    var a = barFill.anchorMax; a.x = t; barFill.anchorMax = a;
                }
            }
            if (fitText)
            {
                float old = height;
                Fit();
                if (Mathf.Abs(old - height) > 0.01f && page != null) page.Restack();     // a longer value wrapped: move the rows below
            }
        }

        /// <summary>Fitted rows (fitText): the value column takes its text's width (at most half the row), the label the rest; both
        /// wrap and the row grows to the taller of the two (never below minHeight). Long labels, long key names and long device names
        /// then stay inside their row instead of running into each other (UI stress test; DECISIONS C-47).</summary>
        public void Fit()
        {
            if (!fitText || label == null) return;
            // a TMP that has never been active has not run Awake and measures 10x too small: fit on Open (MenuPage.Relayout) instead
            if (!label.gameObject.activeInHierarchy) return;
            var rt = (RectTransform)transform;
            float w = rt.rect.width; if (w <= 1f) return;
            if (minHeight <= 0f) minHeight = height;
            bool room = chevronLeft != null || kind == MenuRowKind.Rebind && focusBand != null;                          // every value of a page ends at the same edge
            float Left = focusBand != null ? 10f : 8f, Gap = room ? 10f + ChevronRoom : 10f, ValueInset = room ? ChevronRoom : 4f, MinValue = room ? 10f : 40f; const float Pad = 6f;
            float labelRight = labelRightInset, textH = 0f;
            if (value != null && kind != MenuRowKind.Slider)
            {
                value.textWrappingMode = TextWrappingModes.Normal;
                float half = (w - Left - ValueInset) * 0.5f;
                float pref = string.IsNullOrEmpty(value.text) ? 0f : value.GetPreferredValues(value.text, float.PositiveInfinity, float.PositiveInfinity).x;
                float vw = Mathf.Clamp(Mathf.Ceil(pref) + 2f, MinValue, Mathf.Max(MinValue, half));
                var vr = value.rectTransform; vr.sizeDelta = new Vector2(vw, vr.sizeDelta.y);
                if (!string.IsNullOrEmpty(value.text)) textH = value.GetPreferredValues(value.text, vw, float.PositiveInfinity).y;
                labelRight = ValueInset + vw + Gap;
            }
            label.textWrappingMode = TextWrappingModes.Normal;
            var lr = label.rectTransform;
            lr.offsetMin = new Vector2(Left, lr.offsetMin.y); lr.offsetMax = new Vector2(-labelRight, lr.offsetMax.y);
            float lw = w - Left - labelRight;
            if (lw > 1f && !string.IsNullOrEmpty(label.text)) textH = Mathf.Max(textH, label.GetPreferredValues(label.text, lw, float.PositiveInfinity).y);
            float h = Mathf.Max(minHeight, Mathf.Ceil(textH + Pad));
            height = h;
            rt.sizeDelta = new Vector2(rt.sizeDelta.x, h);
            if (focusMark != null) { var m = focusMark.rectTransform; m.sizeDelta = new Vector2(m.sizeDelta.x, h - 6f); }
        }

        /// <summary>Enter / Space / A / click. True when something happened (click sound).</summary>
        public bool Submit()
        {
            if (!Focusable) return false;
            switch (kind)
            {
                case MenuRowKind.Button:
                case MenuRowKind.Rebind:
                    if (onSubmit != null) { onSubmit(); return true; }
                    return false;
                case MenuRowKind.Choice:
                    if (onSubmit != null) { onSubmit(); return true; }
                    return Step(1, true);
                default: return false;
            }
        }

        /// <summary>Left / right. Choice: previous / next (wraps when `wrap`); slider: one step. True when the value changed.</summary>
        public bool Step(int dir, bool wrap = false)
        {
            if (!Focusable || setValue == null || dir == 0) return false;
            if (kind == MenuRowKind.Choice)
            {
                var c = Choices; int n = c != null ? c.Length : 0; if (n == 0) return false;
                int i = Mathf.RoundToInt(Value), j = i + dir;
                if (wrap) j = ((j % n) + n) % n; else j = Mathf.Clamp(j, 0, n - 1);
                if (j == i) return false;
                setValue(j); Refresh(); return true;
            }
            if (kind == MenuRowKind.Slider)
            {
                float v = Value, s = step > 0f ? step : (max - min) / 20f;
                float nv = Mathf.Clamp(Mathf.Round((v + dir * s - min) / s) * s + min, min, max);
                if (Mathf.Abs(nv - v) < 1e-5f) return false;
                setValue(nv); Refresh(); return true;
            }
            return false;
        }

        /// <summary>Slider: value at a screen point over the bar (click / drag).</summary>
        bool SetFromPointer(PointerEventData e)
        {
            if (kind != MenuRowKind.Slider || bar == null || setValue == null || !Focusable) return false;
            Vector2 local;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(bar, e.position, e.pressEventCamera != null ? e.pressEventCamera : e.enterEventCamera, out local)) return false;
            var r = bar.rect; if (r.width <= 0f) return false;
            float t = Mathf.Clamp01((local.x - r.xMin) / r.width);
            float s = step > 0f ? step : (max - min) / 20f;
            float v = Mathf.Clamp(Mathf.Round((min + t * (max - min) - min) / s) * s + min, min, max);
            if (Mathf.Abs(v - Value) < 1e-5f) return false;
            setValue(v); Refresh(); return true;
        }

        public void OnPointerEnter(PointerEventData e) { if (page != null && Focusable) page.PointerFocus(this, e.position); }

        // a pointer that rested on this row gets no second enter event when it starts to move
        public void OnPointerMove(PointerEventData e) { if (page != null && !focused && Focusable) page.PointerFocus(this, e.position); }

        public void OnPointerDown(PointerEventData e)
        {
            if (e.button != PointerEventData.InputButton.Left || page == null || !Focusable) return;
            if (kind == MenuRowKind.Slider) { page.ClickFocus(this); if (SetFromPointer(e)) page.ValueChanged(this); }
        }

        public void OnDrag(PointerEventData e)
        {
            if (e.button != PointerEventData.InputButton.Left || page == null) return;
            if (SetFromPointer(e)) page.ValueChanged(this);
        }

        public void OnPointerClick(PointerEventData e)
        {
            if (page == null || !Focusable) return;
            if (kind == MenuRowKind.Slider) return;                     // handled on down / drag
            if (e.button == PointerEventData.InputButton.Right && kind == MenuRowKind.Choice) { page.ClickFocus(this); if (Step(-1, !noWrap)) page.ValueChanged(this); return; }
            if (e.button != PointerEventData.InputButton.Left) return;
            int arrow = ArrowAt(e);
            if (arrow != 0) { if (Step(arrow, !noWrap)) { if (page.owner != null) page.owner.PlayClick(); page.ValueChanged(this); } return; }
            page.SubmitItem(this);
        }
    }
}
