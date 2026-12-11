// SavePicker.cs  -  the save-slot picker of a save point (Phase C, PLAN C4; RESEARCH_MENUS C.4): three manual slots with their
// header (in-game date and time, place, play time) and Cancel; a filled slot asks "Overwrite this save?" with No focused. Crisp
// overlay canvas over a flat black panel, Inter (Japanese date through GameplayFonts). Keyboard (arrows / W S, Enter / E) and mouse.
// Holds GameRoot.SetUiModal(true) while open; released in LateUpdate so the closing Esc does not open the pause menu.
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class SavePicker : MonoBehaviour
    {
        [Header("Wiring (GameplayBuild.BuildSavePicker)")]
        public CanvasGroup group;
        public TextMeshProUGUI titleText;
        [Tooltip("Slot 1-3 then Cancel.")] public RectTransform[] rows = new RectTransform[0];
        public Image[] highlights = new Image[0];
        public TextMeshProUGUI[] labels = new TextMeshProUGUI[0];
        public TextMeshProUGUI[] details = new TextMeshProUGUI[0];
        public GameObject confirmPanel;
        [Tooltip("No, Yes.")] public RectTransform[] confirmButtons = new RectTransform[0];
        public Image[] confirmHighlights = new Image[0];

        GameUiList list, confirm;
        SaveSystem system;
        string place;
        bool open, confirming, releaseGate;
        int confirmSlot, openedFrame;
        InputAction cancel;
        TMP_FontAsset detailLatin;

        public bool IsOpen { get { return open; } }
        public bool Confirming { get { return confirming; } }

        void Awake() { if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); } if (confirmPanel != null) confirmPanel.SetActive(false); }

        public void Open(string placeName, SaveSystem s)
        {
            if (open) return;
            system = s; place = placeName; open = true; confirming = false; openedFrame = Time.frameCount;
            if (GameRoot.I != null) GameRoot.I.SetUiModal(true);
            if (group != null) { group.gameObject.SetActive(true); group.alpha = 1f; }
            if (confirmPanel != null) confirmPanel.SetActive(false);
            if (titleText != null) titleText.text = "Rest a while and save?";
            for (int i = 0; i < SaveSystem.ManualSlots && i < details.Length; i++)
            {
                var info = SaveSystem.Info(SaveKind.Manual, i + 1);
                if (i < labels.Length && labels[i] != null) labels[i].text = "Slot " + (i + 1);
                if (details[i] != null) { if (detailLatin == null) detailLatin = details[i].font; GameplayFonts.Set(details[i], info.Detail, detailLatin); }
            }
            if (list == null) list = new GameUiList(rows, highlights);
            list.Reset(0);
            GameInput.Ensure();
            if (cancel == null && GameInput.UiMap != null) cancel = GameInput.UiMap.FindAction("Cancel");
        }

        public void Close()
        {
            if (!open) return;
            open = false; confirming = false;
            if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); }
            if (confirmPanel != null) confirmPanel.SetActive(false);
            releaseGate = true;
        }

        /// <summary>Chooses a row (0-2 slots, 3 Cancel) as a click does. A filled slot opens the overwrite confirmation.</summary>
        public void Choose(int row)
        {
            if (!open) return;
            if (row < 0 || row >= SaveSystem.ManualSlots) { Close(); return; }
            int slot = row + 1;
            if (SaveSystem.Info(SaveKind.Manual, slot).exists)
            {
                confirming = true; confirmSlot = slot;
                if (confirmPanel != null) confirmPanel.SetActive(true);
                if (confirm == null) { confirm = new GameUiList(confirmButtons, confirmHighlights); confirm.horizontal = true; }
                confirm.Reset(0);                                     // "No" focused (RM C.4)
                return;
            }
            Commit(slot);
        }

        /// <summary>Answers the confirmation (false = No, back to the list).</summary>
        public void Confirm(bool yes)
        {
            if (!confirming) return;
            confirming = false;
            if (confirmPanel != null) confirmPanel.SetActive(false);
            if (yes) Commit(confirmSlot); else if (list != null) list.Reset(confirmSlot - 1);
        }

        void Commit(int slot)
        {
            var s = system; string p = place;
            Close();
            if (s != null) s.SaveFromPicker(slot, p);
        }

        bool CancelPressed()
        {
            return (GameInput.Back != null && GameInput.Back.WasPressedThisFrame()) || (GameInput.Pause != null && GameInput.Pause.WasPressedThisFrame())
                || (cancel != null && cancel.WasPressedThisFrame());
        }

        void Update()
        {
            if (!open || Time.frameCount == openedFrame) return;
            if (confirming)
            {
                if (CancelPressed()) { Confirm(false); return; }
                int a = confirm != null ? confirm.Tick() : -1;
                if (a >= 0) Confirm(a == 1);
                return;
            }
            if (CancelPressed()) { Close(); return; }
            int pick = list != null ? list.Tick() : -1;
            if (pick >= 0) Choose(pick);
        }

        void LateUpdate() { if (releaseGate) { releaseGate = false; if (GameRoot.I != null && !open) GameRoot.I.SetUiModal(false); } }
        /// <summary>Releases the modal gate now (edit-mode tests).</summary>
        public void FlushGate() { LateUpdate(); }
    }
}
