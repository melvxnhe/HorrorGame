// MenuPage.cs  -  a vertical list of MenuItems with one focused row (Phase C menus, PLAN C5; RESEARCH_MENUS C.2, C.5, C.6).
// The page stacks its VISIBLE rows itself (hidden entries are removed from the list, not greyed, RM C.2), so no layout group rebuilds
// anything; a page whose rows do not fit scrolls its `content` inside `viewport` so the focused row stays visible.
// Input does not come here directly: MenuController reads the GameInput UI map and calls Move / Step / Submit / Cancel on the top page;
// pointer events come from the rows (MenuRow) and end in PointerFocus / SubmitItem / ValueChanged.
// The wheel moves the list, not the focus, and a pointer that lies still never takes the focus (findings 02-3, 02-4): the UI module sends
// pointer-enter events whenever another row slides under it. A reading page (credits, notices) scrolls with Up / Down as well.
using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;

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
        /// <summary>Opens without a lit row: a press of Submit does nothing until the player has moved to a row (the first card, F34-1).</summary>
        [NonSerialized] public bool opensUnfocused;

        /// <summary>Canvas units the list moves per wheel notch, and per Up / Down on a reading page (about two option rows).</summary>
        public const float ScrollStep = 40f;

        int focus = -1;
        float scroll, contentHeight;
        MenuRow footer;                     // reading page: the row pinned under the viewport (PinFooter)

        public MenuRow Focused { get { return focus >= 0 && focus < items.Count ? items[focus] : null; } }
        public int FocusIndex { get { return focus; } }
        public bool IsOpen { get { return gameObject.activeSelf; } }
        /// <summary>A page of text (credits, notices): Up / Down scroll, Back stays on screen.</summary>
        public bool Reading { get { return footer != null; } }
        public float ScrollY { get { return scroll; } }
        /// <summary>How far the list can scroll (0: everything fits, or the page has no viewport).</summary>
        public float MaxScroll
        {
            get
            {
                float h = viewport != null && content != null ? viewport.rect.height : 0f;
                return h > 0f ? Mathf.Max(0f, contentHeight - h) : 0f;
            }
        }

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
            focus = -1;                                             // before Relayout, which lights the row at `focus`: the last visit's row stayed lit next to the new one (02-3)
            RestPointer();
            Relayout();
            int want = -1;
            if (!string.IsNullOrEmpty(focusId)) { var f = Find(focusId); if (f != null && f.Focusable) want = items.IndexOf(f); }
            if (want < 0 && defaultFocus >= 0 && defaultFocus < items.Count && items[defaultFocus] != null && items[defaultFocus].Focusable) want = defaultFocus;
            if (want < 0 && !opensUnfocused) want = NextFocusable(-1, 1);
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
                var it = items[i]; if (it == null || it == footer || !it.gameObject.activeSelf) continue;
                if (stackRows)
                {
                    var rt = (RectTransform)it.transform;
                    var p = rt.anchoredPosition; p.y = -y; rt.anchoredPosition = p;
                }
                y += it.height + spacing; n++;
            }
            float rowsH = n > 0 ? y - firstRowY - spacing : 0f;
            contentHeight = firstRowY + rowsH;
            FitFrame(rowsH);
            if (Focused != null && Focused != footer) ScrollTo(Focused);
            else if (scroll > 0f) SetScroll(scroll);                // the list may have become shorter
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

        /// <summary>`show`: scroll the row into view. Never for the pointer: the row is under it already, and a list that moves under a still
        /// pointer brings the next row under it.</summary>
        void SetFocus(int index, bool sound, bool show = true)
        {
            if (index == focus) return;
            if (Focused != null) Focused.SetFocused(false);
            focus = index;
            var f = Focused;
            if (f != null) { f.SetFocused(true); if (show && f != footer) ScrollTo(f); }
            if (sound && f != null && owner != null) owner.PlayHover();
        }

        /// <summary>Up (-1) / down (+1); wraps at the ends. A reading page scrolls instead.</summary>
        public void Move(int dir)
        {
            if (dir == 0) return;
            if (Reading) SetScroll(scroll + dir * ScrollStep);
            else MoveFocus(dir, true);
        }

        void MoveFocus(int dir, bool wrap)
        {
            RestPointer();
            int n = NextFocusable(focus, dir);
            if (n < 0 && wrap) n = NextFocusable(dir > 0 ? -1 : items.Count, dir);
            if (n >= 0) SetFocus(n, true);
        }

        /// <summary>Left / right on the focused row.</summary>
        public void Step(int dir)
        {
            if (leftRightMoves) { Move(dir); return; }
            var f = Focused; if (f == null) return;
            RestPointer();                                          // a longer value can wrap and move the rows
            if (f.Step(dir, f.kind == MenuRowKind.Choice && !f.noWrap)) ValueChanged(f);
        }

        public void Submit() { var f = Focused; if (f != null) SubmitItem(f); }

        public void Cancel() { var h = onCancel; if (h != null) { if (owner != null) owner.PlayClick(); h(); } }

        /// <summary>Wheel, up = positive. A list that is longer than its viewport moves and the focus stays where it is (the row that comes to
        /// lie under the pointer takes it); a short list moves the focus by one row and stops at the ends.</summary>
        public void Scroll(float notches)
        {
            if (Mathf.Abs(notches) > 20f) notches /= 120f;          // Windows' own wheel unit, if the Input System is set to keep it
            if (MaxScroll > 0.5f) { pointerRests = false; SetScroll(scroll - Mathf.Clamp(notches, -3f, 3f) * ScrollStep); }
            else if (notches > 0.1f) MoveFocus(-1, false);
            else if (notches < -0.1f) MoveFocus(1, false);
        }

        // ---- pointer (from MenuRow) -------------------------------------------------------------------------------------------------
        // Where the mouse was when a key, the pad or a page change moved the focus: until it has moved from there it takes no focus.
        static Vector2 restPoint; static bool pointerRests;

        static void RestPointer()
        {
            var m = Mouse.current;
            restPoint = m != null ? m.position.ReadValue() : Vector2.zero; pointerRests = true;
        }

        /// <summary>The pointer is over `it` at screen point `point` (enter and move events).</summary>
        public void PointerFocus(MenuRow it, Vector2 point)
        {
            if (pointerRests) { if ((point - restPoint).sqrMagnitude <= 1f) return; pointerRests = false; }
            int i = items.IndexOf(it); if (i >= 0 && i != focus && it.Focusable) SetFocus(i, true, false);
        }

        /// <summary>A mouse button went down on `it`: it has the focus, wherever the pointer was before.</summary>
        public void ClickFocus(MenuRow it) { int i = items.IndexOf(it); if (i >= 0 && i != focus && it.Focusable) SetFocus(i, false, false); }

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
            var rt = (RectTransform)it.transform;
            float top = -rt.anchoredPosition.y, bottom = top + it.height;
            float h = viewport.rect.height; if (h <= 0f) return;
            float y = scroll;
            if (top < y) y = top - 2f;
            else if (bottom > y + h) y = bottom - h + 2f;
            SetScroll(y);
        }

        void SetScroll(float y)
        {
            if (viewport == null || content == null) return;
            CaptureContentRest();
            scroll = Mathf.Clamp(y, 0f, MaxScroll);
            var p = content.anchoredPosition; p.y = contentRestY + scroll; content.anchoredPosition = p;
        }

        /// <summary>Makes this a reading page: `row` (Back) leaves the scrolled list and sits under the viewport, so it is on screen however
        /// long the text is. At run time, because the pages are stored in the scenes; a second call does nothing.</summary>
        public void PinFooter(MenuRow row)
        {
            if (row == null || row == footer || viewport == null) return;
            footer = row;
            var rt = (RectTransform)row.transform;
            rt.SetParent(transform, false);
            float left = viewport.offsetMin.x, right = viewport.offsetMax.x, y = viewport.offsetMin.y;
            rt.anchorMin = Vector2.zero; rt.anchorMax = new Vector2(1f, 0f); rt.pivot = new Vector2(0.5f, 0f);
            rt.offsetMin = new Vector2(left, y); rt.offsetMax = new Vector2(right, y + row.height);
            viewport.offsetMin = new Vector2(left, y + row.height + 6f);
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
