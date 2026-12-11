// MenuPage.cs  -  a vertical list of MenuItems with one focused row (Phase C menus, PLAN C5; RESEARCH_MENUS C.2, C.5, C.6).
// The page stacks its VISIBLE rows itself (hidden entries are removed from the list, not greyed, RM C.2), so no layout group rebuilds
// anything; a page whose rows do not fit scrolls its `content` inside `viewport` so the focused row stays visible.
// Input does not come here directly: MenuController reads the GameInput UI map and calls Move / Step / Submit / Cancel on the top page;
// pointer events come from the rows (MenuRow) and end in PointerFocus / SubmitItem / ValueChanged.
using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class MenuPage : MonoBehaviour
    {
        [Tooltip("Page key: main, load, options, opt_display, ..., pause, confirm, fl_notice, ...")]
        public string pageId;
        public TMP_Text title;
        public List<MenuRow> items = new List<MenuRow>();
        [Tooltip("Parent of the rows; moved for scrolling. Null = rows are laid out where they are.")]
        public RectTransform content;
        [Tooltip("Visible window of the rows (RectMask2D). Null = no scrolling.")]
        public RectTransform viewport;
        [Tooltip("y of the first row in content (canvas units, downwards from the top).")]
        public float firstRowY;
        [Tooltip("Space between rows.")]
        public float spacing;
        [Tooltip("Lay the visible rows out on open (false: rows keep their built positions).")]
        public bool stackRows = true;
        [Tooltip("Left / right move the focus instead of changing values (button rows side by side).")]
        public bool leftRightMoves;
        [Tooltip("Which overlay this page uses: 0 = none (main menu, camera canvas), 1 = options panel (right 45 %), 2 = black card.")]
        public int layer;

        [Header("Auto size (cards, dialog; DECISIONS C-48)")]
        [Tooltip("Text above the rows: it gets its preferred height and the rows move below it. Null = nothing above the rows.")]
        public TMP_Text fitBody;
        [Tooltip("Rect that grows to top + body + gap + rows + bottom (the card page, the dialog box). Null = fixed size.")]
        public RectTransform fitFrame;
        [Tooltip("y of the body's top in fitFrame (canvas units, downwards).")]
        public float fitBodyTop;
        public float fitGap = 10f, fitBottom;

        [NonSerialized] public MenuController owner;
        [NonSerialized] public Action onCancel;
        [NonSerialized] public Action onOpened;
        [NonSerialized] public int defaultFocus = -1;

        int focus = -1;
        float scroll;

        public MenuRow Focused { get { return focus >= 0 && focus < items.Count ? items[focus] : null; } }
        public int FocusIndex { get { return focus; } }
        public bool IsOpen { get { return gameObject.activeSelf; } }

        public MenuRow Find(string id)
        {
            for (int i = 0; i < items.Count; i++) if (items[i] != null && items[i].id == id) return items[i];
            return null;
        }

        /// <summary>Shows the page: rows re-evaluated (visibleWhen), values redrawn, focus on `focusId`, else defaultFocus, else the first row.</summary>
        public void Open(string focusId = null)
        {
            gameObject.SetActive(true);
            foreach (var it in items) if (it != null) it.page = this;
            Relayout();
            int want = -1;
            if (!string.IsNullOrEmpty(focusId)) { var f = Find(focusId); if (f != null && f.Focusable) want = items.IndexOf(f); }
            if (want < 0 && defaultFocus >= 0 && defaultFocus < items.Count && items[defaultFocus] != null && items[defaultFocus].Focusable) want = defaultFocus;
            if (want < 0) want = NextFocusable(-1, 1);
            focus = -1;
            SetFocus(want, false);
            var h = onOpened; if (h != null) h();
        }

        /// <summary>Focus a row by id without re-opening the page (no sound).</summary>
        public void FocusId(string id) { var f = Find(id); if (f != null && f.Focusable) SetFocus(items.IndexOf(f), false); }

        public void Close()
        {
            if (Focused != null) Focused.SetFocused(false);
            gameObject.SetActive(false);
        }

        /// <summary>Re-applies visibleWhen, stacks the visible rows and redraws every value.</summary>
        public void Relayout()
        {
            layingOut = true;
            for (int i = 0; i < items.Count; i++)
            {
                var it = items[i]; if (it == null) continue;
                bool vis = it.visibleWhen == null || it.visibleWhen();
                if (it.gameObject.activeSelf != vis) it.gameObject.SetActive(vis);
                if (!vis) continue;
                it.SetFocused(i == focus);
                it.Refresh();                                       // fitted rows take their height here (MenuRow.Fit)
            }
            layingOut = false;
            Restack();
            if (focus >= 0 && (focus >= items.Count || items[focus] == null || !items[focus].Focusable)) { int f = NextFocusable(focus, 1); if (f < 0) f = NextFocusable(items.Count, -1); focus = -1; SetFocus(f, false); }
        }

        bool layingOut;

        /// <summary>Re-measures the fitted rows (MenuRow.Fit) and restacks; values are not redrawn. MenuController calls it when the
        /// options panel is shown after the page was filled (the pause page's last-saved line is written in onOpened, the panel is
        /// shown after, and a TMP under an inactive parent cannot be measured).</summary>
        public void Refit()
        {
            layingOut = true;
            for (int i = 0; i < items.Count; i++) { var it = items[i]; if (it != null && it.gameObject.activeSelf) it.Fit(); }
            layingOut = false;
            Restack();
        }

        /// <summary>Stacks the visible rows at their current heights and sizes the frame (cards, dialog); keeps the focus in view.</summary>
        public void Restack()
        {
            if (layingOut) return;
            float y = firstRowY; int n = 0;
            for (int i = 0; i < items.Count; i++)
            {
                var it = items[i]; if (it == null || !it.gameObject.activeSelf) continue;
                if (stackRows)
                {
                    var rt = (RectTransform)it.transform;
                    var p = rt.anchoredPosition; p.y = -y; rt.anchoredPosition = p;
                }
                y += it.height + spacing; n++;
            }
            float rowsH = n > 0 ? y - firstRowY - spacing : 0f;
            FitFrame(rowsH);
            if (Focused != null) ScrollTo(Focused);
        }

        /// <summary>Cards and the dialog: body at its preferred height, rows right below it, the frame around both (DECISIONS C-48).
        /// Replaces the fixed body heights that let a longer text (or a larger screen font) run under the buttons.</summary>
        void FitFrame(float rowsH)
        {
            if (fitFrame == null || !gameObject.activeInHierarchy) return;      // measured on Open (TMP needs to be awake)
            float bodyH = 0f;
            if (fitBody != null)
            {
                var br = fitBody.rectTransform;
                float w = br.rect.width;
                if (w > 1f && !string.IsNullOrEmpty(fitBody.text)) bodyH = Mathf.Ceil(fitBody.GetPreferredValues(fitBody.text, w, float.PositiveInfinity).y);
                br.sizeDelta = new Vector2(br.sizeDelta.x, bodyH);
                br.anchoredPosition = new Vector2(br.anchoredPosition.x, -fitBodyTop);
            }
            float rowsTop = fitBodyTop + bodyH + fitGap;
            if (content != null && content != transform)
            {
                var p = content.anchoredPosition; p.y = -rowsTop; content.anchoredPosition = p;
                content.sizeDelta = new Vector2(content.sizeDelta.x, rowsH);
            }
            fitFrame.sizeDelta = new Vector2(fitFrame.sizeDelta.x, rowsTop + rowsH + fitBottom);
        }

        public void RefreshValues() { foreach (var it in items) if (it != null && it.gameObject.activeSelf) it.Refresh(); }

        int NextFocusable(int from, int dir)
        {
            for (int i = from + dir; i >= 0 && i < items.Count; i += dir) if (items[i] != null && items[i].Focusable) return i;
            return -1;
        }

        void SetFocus(int index, bool sound)
        {
            if (index == focus) return;
            if (Focused != null) Focused.SetFocused(false);
            focus = index;
            var f = Focused;
            if (f != null) { f.SetFocused(true); ScrollTo(f); }
            if (sound && f != null && owner != null) owner.PlayHover();
        }

        /// <summary>Up (-1) / down (+1); wraps at the ends.</summary>
        public void Move(int dir)
        {
            if (dir == 0) return;
            int n = NextFocusable(focus, dir);
            if (n < 0) n = NextFocusable(dir > 0 ? -1 : items.Count, dir);
            if (n >= 0) SetFocus(n, true);
        }

        /// <summary>Left / right on the focused row.</summary>
        public void Step(int dir)
        {
            if (leftRightMoves) { Move(dir); return; }
            var f = Focused; if (f == null) return;
            if (f.Step(dir, f.kind == MenuRowKind.Choice)) ValueChanged(f);
        }

        public void Submit() { var f = Focused; if (f != null) SubmitItem(f); }

        public void Cancel() { var h = onCancel; if (h != null) { if (owner != null) owner.PlayClick(); h(); } }

        /// <summary>Wheel: moves the focus (rows are short, one notch = one row).</summary>
        public void Scroll(float notches) { if (notches > 0.1f) Move(-1); else if (notches < -0.1f) Move(1); }

        // ---- pointer (from MenuRow) -------------------------------------------------------------------------------------------------
        public void PointerFocus(MenuRow it) { int i = items.IndexOf(it); if (i >= 0 && i != focus && it.Focusable) SetFocus(i, true); }

        public void SubmitItem(MenuRow it)
        {
            int i = items.IndexOf(it); if (i < 0) return;
            if (i != focus) SetFocus(i, false);
            bool choice = it.kind == MenuRowKind.Choice && it.onSubmit == null;
            if (it.Submit())
            {
                if (owner != null) owner.PlayClick();
                if (choice) ValueChanged(it);
            }
        }

        public void ValueChanged(MenuRow it)
        {
            if (owner != null) owner.OnItemValueChanged(this, it);
        }

        // Scrolling moves `content` inside `viewport` only. A page without a viewport (main menu list, cards, dialog) has its rows'
        // parent placed by the builder (often the page itself): it is never moved (UI stress test: ResetScroll used to set its y to 0,
        // which dropped the main menu's Quit below the screen and put the card / dialog buttons on top of their text).
        float contentRestY; bool restCaptured;

        void CaptureContentRest()
        {
            if (restCaptured || content == null) return;
            contentRestY = content.anchoredPosition.y; restCaptured = true;
        }

        void ScrollTo(MenuRow it)
        {
            if (viewport == null || content == null) return;
            CaptureContentRest();
            var rt = (RectTransform)it.transform;
            float top = -rt.anchoredPosition.y, bottom = top + it.height;
            float h = viewport.rect.height; if (h <= 0f) return;
            if (top < scroll) scroll = top - 2f;
            else if (bottom > scroll + h) scroll = bottom - h + 2f;
            if (scroll < 0f) scroll = 0f;
            var p = content.anchoredPosition; p.y = contentRestY + scroll; content.anchoredPosition = p;
        }

        public void ResetScroll()
        {
            scroll = 0f;
            if (viewport == null || content == null) return;
            CaptureContentRest();
            var p = content.anchoredPosition; p.y = contentRestY; content.anchoredPosition = p;
        }
    }
}
