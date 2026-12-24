// TransitMenu.cs  -  the taxi's destination list (Design/Transit/BUILD_PROMPT.md 10.4, answer 2: the driver is silent, the destination is
// chosen from an on-screen list). A small panel at the right with up to MaxRows rows, built by GameAssembler.Transit (generator code); keyboard
// / mouse / pad through GameUiList (no EventSystem). While open it is a modal UI for the game (GameRoot.SetUiModal: cursor free, no look,
// no interact, no autosave). Back / Esc closes it without a choice. No allocation per frame (the row texts are set once per Open).
using System;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class TransitMenu : MonoBehaviour
    {
        public const int MaxRows = 9;

        [Header("Built objects (GameAssembler.Transit)")]
        public CanvasGroup group;
        public RectTransform panel;
        public TextMeshProUGUI title, footer;
        public RectTransform[] rows = new RectTransform[0];
        public Image[] highlights = new Image[0];
        public TextMeshProUGUI[] labels = new TextMeshProUGUI[0];
        [Tooltip("Row pitch in canvas units (the panel grows with the rows).")] public float rowHeight = 30f, headHeight = 42f, footHeight = 28f;

        GameUiList list;
        Action<int> onPick;
        bool open;
        int openedFrame = -1, count;

        public bool IsOpen { get { return open; } }
        public int Count { get { return count; } }

        void Awake() { if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); } }

        /// <summary>Opens the list with `n` rows from `texts` (constant strings); pick(index) on a choice, pick(-1) on Back.</summary>
        public void Open(string heading, string[] texts, int n, Action<int> pick)
        {
            count = Mathf.Clamp(n, 0, Mathf.Min(Mathf.Min(MaxRows, rows.Length), texts != null ? texts.Length : 0));
            onPick = pick;
            if (title != null) title.text = heading;
            for (int i = 0; i < rows.Length; i++)
            {
                bool on = i < count;
                if (rows[i] != null) rows[i].gameObject.SetActive(on);
                if (on && i < labels.Length && labels[i] != null) labels[i].text = texts[i];
            }
            if (panel != null) panel.sizeDelta = new Vector2(panel.sizeDelta.x, headHeight + count * rowHeight + footHeight);
            WriteFooter();
            if (list == null) list = new GameUiList(rows, highlights);
            list.count = count;
            list.Reset(0);
            open = true; openedFrame = Time.frameCount;
            if (group != null) { group.gameObject.SetActive(true); group.alpha = 1f; }
            if (GameRoot.I != null) GameRoot.I.SetUiModal(true);
        }

        /// <summary>The key of "Close"; written again when the player changes between keyboard and pad (01-10) or binds a key in the pause menu over it (R5U-2).</summary>
        void WriteFooter() { if (footer != null) { GameInput.Ensure(); footer.text = GameInput.KeyLabel(GameInput.Back) + "  Close"; } }

        public void Close()
        {
            if (!open) return;
            open = false; onPick = null;
            if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); }
            if (GameRoot.I != null) GameRoot.I.SetUiModal(false);
        }

        /// <summary>Chooses row i now (tests; the list does the same on a click).</summary>
        public void Choose(int i)
        {
            var h = onPick;
            Close();
            if (h != null) h(i);
        }

        void Update()
        {
            if (!open) return;
            var r = GameRoot.I;
            if (r != null && r.Mode == GameMode.Paused) return;
            if (r != null && r.Mode != GameMode.Playing && r.Mode != GameMode.Scripted) { Choose(-1); return; }
            if (GameRoot.DevConsoleOpen || GameRoot.InputConsumedThisFrame || Time.frameCount == openedFrame) return;
            GameInput.Ensure();
            if ((GameInput.Back != null && GameInput.Back.WasPressedThisFrame()) || (GameInput.Pause != null && GameInput.Pause.WasPressedThisFrame())) { PickFromInput(-1); return; }
            int pick = list != null ? list.Tick() : -1;
            if (pick >= 0 && pick < count) PickFromInput(pick);
        }

        /// <summary>A row (or -1, Back) chosen by a press of this frame: the press is consumed (GameRoot.UiConsumedFrame) before the choice
        /// is reported, so the same E / pad A / click is not also "Stop here" whatever the script order (review R1 #1). Tests call it as
        /// the input path does.</summary>
        public void PickFromInput(int i)
        {
            if (!open) return;
            GameRoot.UiConsumedFrame = Time.frameCount;
            Choose(i);
        }

        void OnEnable() { GameInput.DeviceChanged += WriteFooter; GameSettings.Changed += WriteFooter; }
        void OnDisable() { GameInput.DeviceChanged -= WriteFooter; GameSettings.Changed -= WriteFooter; if (open) Close(); }
    }
}
