// PocketsView.cs  -  the pockets list on key I (Phase C, PLAN C2; RESEARCH_PHONE_INTERACTION R6): at most 6 key items, no grid,
// no stacking; each row shows the item name and one line of description (items.json). Selecting a row (click, Enter, E) opens the
// item in the inspect view; putting it back returns to the list. I / RMB / Q / Esc close. Crisp overlay canvas, Inter.
// Rows are built once by GameplayBuild.BuildPockets (6 rows); texts change only when the list opens or the pockets change.
// The gate (GameRoot.SetPocketsOpen(false)) is released in LateUpdate so the closing Esc does not also open the pause menu.
// Review C1-A: frozen while paused (#6), ignores the Esc / Back that resumed the game (#5) and the dev console's typing (#2), and closes
// itself when the game leaves Playing / Paused (death card, loading; #7).
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class PocketsView : MonoBehaviour
    {
        public static PocketsView I { get; private set; }

        [Header("Wiring (GameplayBuild.BuildPockets)")]
        public CanvasGroup group;
        public RectTransform[] rows = new RectTransform[0];
        public Image[] highlights = new Image[0];
        public TextMeshProUGUI[] names = new TextMeshProUGUI[0];
        public TextMeshProUGUI[] lines = new TextMeshProUGUI[0];
        public TextMeshProUGUI emptyText;
        public TextMeshProUGUI footer;
        public Interactor interactor;

        GameUiList list;
        bool open, dirty = true, releaseGate, reopenAfterInspect;
        int openedFrame;

        public bool IsOpen { get { return open; } }
        public int ShownCount { get { return list != null ? list.count : 0; } }

        void Awake()
        {
            I = this;
            if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); }
        }
        void OnEnable() { GameState.PocketsChanged += MarkDirty; GameState.Reset += MarkDirty; Hook(); }
        void OnDisable()
        {
            GameState.PocketsChanged -= MarkDirty; GameState.Reset -= MarkDirty;
            if (hookedRoot != null) { hookedRoot.ModeChanged -= OnModeChanged; hookedRoot = null; }
        }

        GameRoot hookedRoot;
        void Hook()
        {
            var r = GameRoot.I; if (r == hookedRoot) return;
            if (hookedRoot != null) hookedRoot.ModeChanged -= OnModeChanged;
            hookedRoot = r; if (r != null) r.ModeChanged += OnModeChanged;
        }
        void OnModeChanged(GameMode prev, GameMode next) { if (next != GameMode.Playing && next != GameMode.Paused) ForceClose(); }

        /// <summary>Closes now and frees the gate at once, and forgets a pending reopen (a load, a death card, a scene change; C1-A #7).</summary>
        public void ForceClose()
        {
            reopenAfterInspect = false; pendingReopen = false;
            if (!open) return;
            Close(); ReleaseNow();
        }
        void OnDestroy() { if (I == this) I = null; }
        void MarkDirty() { dirty = true; }

        public void Open()
        {
            if (open) return;
            open = true; openedFrame = Time.frameCount;
            if (GameRoot.I != null) GameRoot.I.SetPocketsOpen(true);
            if (group != null) { group.gameObject.SetActive(true); group.alpha = 1f; }
            Refresh();
            if (list == null) list = new GameUiList(rows, highlights);
            list.count = Mathf.Min(GameState.Data.pockets.Count, rows.Length);
            list.Reset(0);
        }

        public void Close()
        {
            pendingReopen = false;                   // a load or a beat that closes the pockets must not reopen them later
            if (!open) return;
            open = false;
            if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); }
            releaseGate = true;
        }

        /// <summary>Fills the rows from GameState.Data.pockets (only when something changed).</summary>
        public void Refresh()
        {
            if (!dirty) return;
            dirty = false;
            var p = GameState.Data.pockets;
            int n = Mathf.Min(p.Count, rows.Length);
            for (int i = 0; i < rows.Length; i++)
            {
                bool on = i < n;
                if (rows[i] != null) rows[i].gameObject.SetActive(on);
                if (!on) continue;
                var d = ItemDatabase.Get(p[i]);
                if (i < names.Length && names[i] != null) names[i].text = d != null ? d.name : p[i];
                if (i < lines.Length && lines[i] != null) lines[i].text = d != null ? d.description : "";
            }
            if (emptyText != null) emptyText.gameObject.SetActive(n == 0);
            if (footer != null)
            {
                GameInput.Ensure();
                footer.text = n + " / " + GameState.PocketLimit + "     " + GameInput.KeyLabel(GameInput.Pockets) + "  Close";
            }
            if (list != null) list.count = n;
        }

        /// <summary>Opens the inspect view for the item in row i (as a click does).</summary>
        public void Select(int i)
        {
            var p = GameState.Data.pockets;
            if (i < 0 || i >= p.Count || InspectView.I == null) return;
            string id = p[i];
            Close();
            ReleaseNow();
            reopenAfterInspect = true;
            InspectView.I.OpenItem(id, OnInspectClosed, interactor != null ? interactor.Eye : null);
        }

        void OnInspectClosed() { if (reopenAfterInspect) { reopenAfterInspect = false; pendingReopen = true; } }
        bool pendingReopen;

        void Update()
        {
            Hook();
            var r = GameRoot.I;
            GameInput.Ensure();
            if (r != null && r.Mode == GameMode.Paused) return;                       // C1-A #6: nothing moves under the pause menu
            if (GameRoot.DevConsoleOpen || MenuController.PauseInputConsumed) return;  // C1-A #2 / #5
            if (pendingReopen && (r == null || !r.Inspecting)) { pendingReopen = false; if (r == null || r.Mode == GameMode.Playing) Open(); return; }
            if (!open)
            {
                if (GameInput.Pockets != null && GameInput.Pockets.WasPressedThisFrame() && (r == null || r.InteractAllowed)) Open();
                return;
            }
            if (dirty) { Refresh(); }
            if (Time.frameCount == openedFrame) return;
            if (GameInput.Pockets.WasPressedThisFrame() || GameInput.Back.WasPressedThisFrame() || GameInput.Pause.WasPressedThisFrame()) { Close(); return; }
            int pick = list != null ? list.Tick() : -1;
            if (pick >= 0) Select(pick);
        }

        void LateUpdate() { if (releaseGate) ReleaseNow(); }
        void ReleaseNow() { releaseGate = false; if (GameRoot.I != null && !open) GameRoot.I.SetPocketsOpen(false); }
    }
}
