// GameUiList.cs  -  keyboard + mouse selection for the small game lists (pockets, save-slot picker, confirm box) without an
// EventSystem (Phase C, PLAN C2/C4): arrows / W S move, Enter / Space / E (Interact without the click) activate, mouse hover selects and a left click
// activates. Reads GameInput actions only (UI map Navigate / Point / Submit, Player map Move / Drag / Interact). No allocation per frame.
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Game
{
    public sealed class GameUiList
    {
        public RectTransform[] rows;
        public Graphic[] highlights;
        public int count;                 // rows in use (<= rows.Length)
        public int selected;
        public bool horizontal;           // left / right navigation (confirm box) instead of up / down
        public Color normal = new Color(1f, 1f, 1f, 0f), hover = new Color(1f, 1f, 1f, 0.11f);
        Graphic[] marks;                  // child "Mark" of a highlight: the thin bar at the left of the selected row, as in the menus (FR-375)

        InputAction navigate, point, submit;
        float lastAxis; Vector2 lastPoint; bool havePoint; int shown = -2;

        public GameUiList(RectTransform[] rows, Graphic[] highlights)
        {
            this.rows = rows; this.highlights = highlights; count = rows != null ? rows.Length : 0;
            marks = new Graphic[highlights != null ? highlights.Length : 0];
            for (int i = 0; i < marks.Length; i++)
            {
                var m = highlights[i] != null ? highlights[i].transform.Find("Mark") : null;
                if (m != null) marks[i] = m.GetComponent<Graphic>();
            }
            GameInput.Ensure();
            if (GameInput.UiMap != null)
            {
                navigate = GameInput.UiMap.FindAction("Navigate");
                point = GameInput.UiMap.FindAction("Point");
                submit = GameInput.UiMap.FindAction("Submit");
            }
        }

        /// <summary>Call when the list opens: keyboard focus on `index`, mouse must move before it hovers, and a direction that is held already (the
        /// player was walking) moves nothing until it has been let go (R3F-4).</summary>
        public void Reset(int index)
        {
            selected = Mathf.Clamp(index, 0, Mathf.Max(0, count - 1)); lastAxis = Axis(); havePoint = false; shown = -2; Refresh();
        }

        float Axis()
        {
            Vector2 nav = navigate != null ? navigate.ReadValue<Vector2>() : Vector2.zero;
            if (GameInput.Move != null) { var m = GameInput.Move.ReadValue<Vector2>(); if (m.sqrMagnitude > nav.sqrMagnitude) nav = m; }
            return horizontal ? nav.x : -nav.y;
        }

        /// <summary>Index activated this frame, or -1.</summary>
        public int Tick()
        {
            if (count <= 0) return -1;
            // keyboard navigation (edge-triggered)
            float axis = Axis();
            if (Mathf.Abs(axis) > 0.5f && Mathf.Abs(lastAxis) <= 0.5f) selected = (selected + (axis > 0f ? 1 : -1) + count) % count;
            lastAxis = axis;
            // mouse hover / click
            int under = -1;
            if (point != null)
            {
                Vector2 p = point.ReadValue<Vector2>();
                for (int i = 0; i < count; i++)
                    if (rows[i] != null && rows[i].gameObject.activeInHierarchy && RectTransformUtility.RectangleContainsScreenPoint(rows[i], p, null)) { under = i; break; }
                if (!havePoint) { lastPoint = p; havePoint = true; }
                else if ((p - lastPoint).sqrMagnitude > 1f) { lastPoint = p; if (under >= 0) selected = under; }
            }
            Refresh();
            if (GameInput.Drag != null && GameInput.Drag.WasPressedThisFrame() && under >= 0) { selected = under; Refresh(); return under; }
            if (submit != null && submit.WasPressedThisFrame() && !GameInput.WindowsKey) return selected;
            if (GameInput.PressedBeside(GameInput.Interact, GameInput.Drag)) return selected;      // a click is the line above (R3F-1)
            return -1;
        }

        public void Refresh()
        {
            if (shown == selected || highlights == null) return;
            shown = selected;
            for (int i = 0; i < highlights.Length; i++)
            {
                if (highlights[i] != null) highlights[i].color = i == selected ? hover : normal;
                if (marks[i] != null) marks[i].enabled = i == selected;
            }
        }
    }
}
